"""Train and evaluate the interaction GNN on window samples (from build_windows.py).

Split files list video ids (one per line). Split by scene/actor/camera, never randomly
(docs/label_guide.md). Windows are labelled 1 if they overlap an incident.

  python scripts/train_gnn.py --windows $WINDOWS/chad \
      --train-ids splits/train.txt --val-ids splits/val.txt --test-ids splits/test.txt \
      --out $RUNS/gnn --save-scores

Video ids can come from several datasets: every .pkl under the --windows folders is found by its id
(e.g. --windows $WINDOWS/chad $WINDOWS/synth). An id with two window files is an error.
Reports window-level AUC/AP and recall at 1 false alarm per camera-day on the test split
(the threshold is chosen on validation, never on test). The checkpoint stores the feature
normalisation, so scripts/score_gnn.py can score any other window set (e.g. long normal
footage); --save-scores writes val/test scores for scripts/evaluate.py.

Person encoder (--encoder): "small" is trained from scratch; "stgcn" is the ST-GCN, with
--stgcn-ckpt $RUNS/stgcn_ntu120/best.pt it starts from the NTU RGB+D 120 pre-training
(scripts/train_stgcn.py) and is fine-tuned at --encoder-lr-scale times the learning rate
(default 0.1 with a checkpoint), or kept fixed with --freeze-encoder. Without --stgcn-ckpt the
ST-GCN starts from random weights: the comparison that shows what the pre-training adds.
The checkpoint says whether it holds ST-GCN or ST-GCN++ (train_stgcn.py --arch); the encoder follows.

Bags (--bag-windows): 1 = every window is its own bag (labels with start and end times, CHAD).
N > 1 = N consecutive windows of a video form one bag whose score is the highest window score:
for clips that only have a clip-level label (ExtrAnom: "something happens in this clip"), so the
model is not told that every moment of an incident clip is an incident. 0 = the whole video is one bag.
--bag-prefix ex_ applies the bags only to videos whose id starts with ex_ (mixed training, item 15: CHAD
and BEHAVE keep window labels, ExtrAnom gets bags); the epoch is then picked on the mean of the
window-level AP (other videos) and the clip-level AP (bagged videos) of the validation list.

Added on 13 Nov (the numbers are the items of the improvement list):
  --bag-pool topk --topk-frac F   (13) bag score = mean of the top F share of its windows, not the max
  --rank-weight W                 (13) adds W x a ranking loss: incident bags above normal bags
  --negatives DIR [DIR ...]       (10) footage with no incident at all (MEVA 2018-03-12, another day than
        the 03-13 test footage): every window is a normal example. --neg-per-epoch N of their windows join
        each epoch; with --hard-frac H, H x N of them are the highest-scoring ones of a fresh random pool
        (hard-negative mining: the look-alikes the model currently gets wrong), the rest random.
  --init-gnn CKPT                 (6) start from a train_gnn.py checkpoint, e.g. the model pre-trained on
        NTU RGB+D 120's two-person actions (scripts/ntu_pairs.py): every weight whose shape matches.
  --prior-ckpt CKPT               (7) a frozen NTU classifier adds each person's action probabilities
        (falling, punching, following, ...) to the node inputs (models/interaction_gnn.ActionPrior).
"""
import argparse
import pathlib
import pickle
import sys
import time

import numpy as np
import torch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import save_scores  # noqa: E402
from warning_signs.features import EDGE_FEATURES, NODE_FEATURES, fit_width  # noqa: E402
from warning_signs.metrics import average_precision, fa_curve, recall_at_budget, roc_auc  # noqa: E402
from warning_signs.models.interaction_gnn import (InteractionGNN, bag_scores, ckpt_arch, collate,  # noqa: E402
                                                  ranking_loss, window_scores)


def window_files(roots):
    paths = sorted(p for r in roots for p in pathlib.Path(r).rglob("*.pkl"))
    by_id = {p.stem: p for p in paths}
    dup = set()
    if len(by_id) < len(paths):               # e.g. damaged or stitched copies of the same videos
        seen = set()
        for p in paths:
            (dup if p.stem in seen else seen).add(p.stem)
    return by_id, dup


def load(roots, ids):
    by_id, dup = window_files(roots)
    dup = sorted(dup & set(ids))
    if dup:
        raise SystemExit(f"{len(dup)} video ids have more than one window file under {' '.join(roots)} "
                         f"(e.g. {dup[0]}): point --windows at the folders holding one copy")
    out = {}
    for v in ids:
        if v in by_id:
            out[v] = pickle.load(open(by_id[v], "rb"))
        else:
            print(f"warning: no windows for {v}")
    return out


def feature_stats(videos):
    ef = np.concatenate([fit_width(s["edge_feat"], len(EDGE_FEATURES)) for w in videos.values() for s in w
                         if len(s["edge_feat"])])
    nf = np.concatenate([fit_width(s["node_feat"], len(NODE_FEATURES)) for w in videos.values() for s in w
                         if len(s["node_feat"])])
    return (np.nanmean(ef, 0), np.nanstd(ef, 0) + 1e-6), (np.nanmean(nf, 0), np.nanstd(nf, 0) + 1e-6)


def normalise(samples, es, ns):
    # Real skeletons have missing joints (NaN; 0.5% of CHAD's values). One NaN turns every weight
    # into NaN after the first step, so missing values become 0: hip centre, confidence 0.
    # Feature columns are fitted to the statistics' width first (older files have fewer columns, an older
    # checkpoint knows fewer): see features.fit_width.
    for s in samples:
        s["skel"] = np.nan_to_num(np.asarray(s["skel"], dtype=np.float32), nan=0.0, posinf=0.0, neginf=0.0)
        ef, nf = fit_width(s["edge_feat"], len(es[0])), fit_width(s["node_feat"], len(ns[0]))
        s["edge_feat"] = np.nan_to_num((ef - es[0]) / es[1]).astype(np.float32)
        s["node_feat"] = np.nan_to_num((nf - ns[0]) / ns[1]).astype(np.float32)
    return samples


@torch.no_grad()
def score_windows(model, wins, dev, batch=64):
    model.eval()
    scores = []
    for i in range(0, len(wins), batch):
        chunk = wins[i:i + batch]
        skel, node, ei, ef, win, _ = collate(chunk, dev)
        if ei.shape[1] == 0:
            scores += [-10.0] * len(chunk)
            continue
        scores += window_scores(model(skel, node, ei, ef), win, len(chunk)).float().cpu().tolist()
    return scores


@torch.no_grad()
def score_videos(model, videos, dev, batch=64):
    out = []
    for vid, wins in videos.items():
        scores = score_windows(model, wins, dev, batch)
        out.append(dict(video=vid, scores=np.array(scores),
                        labels=np.array([w["label"] for w in wins]),
                        t0=np.array([w["t0"] for w in wins]), t1=np.array([w["t1"] for w in wins])))
    return out


def clip_level(scored):
    """One label and one score per video: is any window labelled, and the highest window score."""
    keep = [v for v in scored if len(v["scores"])]
    return np.array([v["labels"].max() for v in keep]), np.array([v["scores"].max() for v in keep])


def to_events(scored, incidents_from_labels=True):
    """Rebuild incidents as merged runs of positive windows (good enough for staged data;
    use the incident CSV directly for final numbers)."""
    for v in scored:
        inc, cur = [], None
        for lab, a, b in zip(v["labels"], v["t0"], v["t1"]):
            if lab == 1:
                cur = [a, b] if cur is None else [cur[0], b]
            elif cur is not None:
                inc.append(tuple(cur))
                cur = None
        if cur is not None:
            inc.append(tuple(cur))
        v["incidents"] = inc
        v["hours"] = (v["t1"].max() if len(v["t1"]) else 0.0) / 3600
    return scored


def bagged(vid, prefixes):
    return not prefixes or any(vid.startswith(p) for p in prefixes)


def make_bags(videos, n, prefixes):
    """Training bags: lists of windows with a known label (>= 0)."""
    bags = []
    for vid, wins in videos.items():
        wins = [s for s in wins if s["label"] >= 0]
        if n != 1 and bagged(vid, prefixes):
            step = n if n > 0 else max(len(wins), 1)
            bags += [wins[i:i + step] for i in range(0, len(wins), step)]
        else:
            bags += [[s] for s in wins]
    return [b for b in bags if b]


def val_metric(val, mode, prefixes):
    """(AUC, AP) used to pick the epoch: window level, clip level, or the mean of both (mixed)."""
    def window(vs):
        if not vs:
            return float("nan"), float("nan")
        y = np.concatenate([v["labels"] for v in vs])
        s = np.concatenate([v["scores"] for v in vs])
        k = y >= 0
        return roc_auc(y[k], s[k]), average_precision(y[k], s[k])

    def clip(vs):
        if not vs:
            return float("nan"), float("nan")
        y, s = clip_level(vs)
        return roc_auc(y, s), average_precision(y, s)

    if mode == "window":
        return window(val)
    if mode == "clip":
        return clip(val)
    a = window([v for v in val if not bagged(v["video"], prefixes)])
    b = clip([v for v in val if bagged(v["video"], prefixes)])
    return float(np.nanmean([a[0], b[0]])), float(np.nanmean([a[1], b[1]]))


def load_init(model, path):
    """Copy every weight of a train_gnn.py checkpoint whose name and shape match (item 6)."""
    sd = torch.load(path, map_location="cpu", weights_only=False)["state_dict"]
    own = model.state_dict()
    take = {k: v for k, v in sd.items() if k in own and own[k].shape == v.shape}
    model.load_state_dict(take, strict=False)
    skipped = sorted(set(own) - set(take))
    return len(take), skipped


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--windows", required=True, nargs="+", help="one or more window folders")
    ap.add_argument("--train-ids", required=True, nargs="+", help="one or more id lists")
    ap.add_argument("--val-ids", required=True, nargs="+")
    ap.add_argument("--test-ids", required=True, nargs="+")
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--budget", type=float, default=1.0, help="false alarms per camera-day")
    ap.add_argument("--out", default="runs/gnn")
    ap.add_argument("--save-scores", action="store_true",
                    help="write <out>/val_scores.pkl and <out>/test_scores.pkl for evaluate.py")
    ap.add_argument("--no-pair-features", action="store_true",
                    help="ablation: zero the hand-crafted pair features (skeleton encoder only)")
    ap.add_argument("--encoder", default="small", choices=["small", "stgcn"])
    ap.add_argument("--stgcn-ckpt", help="pre-trained ST-GCN (train_stgcn.py best.pt); omit for random weights")
    ap.add_argument("--stgcn-arch", default=None, choices=["stgcn", "stgcnpp"],
                    help="without --stgcn-ckpt: which network to start from random weights (default stgcn)")
    ap.add_argument("--stgcn-frames", type=int, default=96, help="frames the ST-GCN sees per window (0 = as stored)")
    ap.add_argument("--freeze-encoder", action="store_true", help="keep the ST-GCN fixed")
    ap.add_argument("--encoder-lr-scale", type=float, default=None,
                    help="encoder learning rate as a share of --lr (default 0.1 with --stgcn-ckpt, else 1)")
    ap.add_argument("--bag-windows", type=int, default=1,
                    help="consecutive windows per training bag (1 = window labels; 16 for clip-level labels; "
                         "0 = the whole video)")
    ap.add_argument("--bag-prefix", nargs="*", default=[], help="bags only for ids starting with these")
    ap.add_argument("--val-mode", default="auto", choices=["auto", "window", "clip", "mixed"])
    ap.add_argument("--bag-pool", default="max", choices=["max", "topk"])
    ap.add_argument("--topk-frac", type=float, default=0.25)
    ap.add_argument("--rank-weight", type=float, default=0.0)
    ap.add_argument("--negatives", nargs="*", default=[], help="window folders of footage with no incident")
    ap.add_argument("--neg-ids", nargs="*", default=[], help="only these videos of --negatives (id lists)")
    ap.add_argument("--neg-per-epoch", type=int, default=0, help="negative windows per epoch (0 = as many as bags)")
    ap.add_argument("--hard-frac", type=float, default=0.5, help="share of them picked as the hardest")
    ap.add_argument("--init-gnn", help="start from this train_gnn.py checkpoint (matching weights)")
    ap.add_argument("--prior-ckpt", help="frozen NTU classifier (train_stgcn.py best.pt) for action probabilities")
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    rng = np.random.default_rng(args.seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    ids = {k: [l.strip() for f in getattr(args, f"{k}_ids") for l in open(f) if l.strip()]
           for k in ("train", "val", "test")}
    data = {k: load(args.windows, list(dict.fromkeys(v))) for k, v in ids.items()}
    es, ns = feature_stats(data["train"])
    if args.no_pair_features:          # mean 0 after normalising; only who-is-near-whom remains
        es = (es[0], np.full_like(es[1], np.inf))
    for split in data.values():
        for wins in split.values():
            normalise(wins, es, ns)

    negatives = []
    if args.negatives:
        by_id, _ = window_files(args.negatives)
        keep = {l.strip() for f in args.neg_ids for l in open(f) if l.strip()} if args.neg_ids else set(by_id)
        used = set(ids["train"]) | set(ids["val"]) | set(ids["test"])
        for vid in sorted(keep & set(by_id)):
            if vid in used:
                raise SystemExit(f"{vid} is both a negative and in a split list")
            wins = [s for s in pickle.load(open(by_id[vid], "rb")) if s["edge_index"].shape[1]]
            for s in wins:
                s["label"] = 0
            negatives += normalise(wins, es, ns)
        print(f"negatives: {len(negatives)} windows with a pair, from {len(keep & set(by_id))} videos")

    prefixes = args.bag_prefix
    bags = make_bags(data["train"], args.bag_windows, prefixes)
    n_win = sum(len(b) for b in bags)
    bag_y = [float(max(s["label"] for s in b)) for b in bags]
    print(f"train: {n_win} windows in {len(bags)} bags ({int(sum(bag_y))} positive)")
    n_neg = (args.neg_per_epoch or len(bags)) if negatives else 0
    n_neg = min(n_neg, len(negatives))
    val_mode = args.val_mode
    if val_mode == "auto":
        val_mode = "window" if args.bag_windows == 1 else ("mixed" if prefixes else "clip")
    if args.bag_windows > 1 and not prefixes:       # as up to Review 3, so old runs are reproduced
        per_step = max(1, args.batch // args.bag_windows)
    else:                                           # about --batch windows per step
        per_step = max(1, int(round(args.batch * len(bags) / max(n_win, 1))))

    model_args = dict(encoder=args.encoder, encoder_kw=None, prior_kw=None)
    if args.encoder == "stgcn":
        arch = args.stgcn_arch or "stgcn"
        if args.stgcn_ckpt:
            arch = ckpt_arch(torch.load(args.stgcn_ckpt, map_location="cpu", weights_only=False))
        model_args["encoder_kw"] = dict(frames=args.stgcn_frames, freeze=args.freeze_encoder, arch=arch)
    if args.prior_ckpt:
        model_args["prior_kw"] = dict(arch=ckpt_arch(torch.load(args.prior_ckpt, map_location="cpu",
                                                                weights_only=False)))
    model = InteractionGNN(len(NODE_FEATURES), len(EDGE_FEATURES), **model_args)
    if args.stgcn_ckpt:
        if args.encoder != "stgcn":
            raise SystemExit("--stgcn-ckpt needs --encoder stgcn")
        info = model.person.load_pretrained(args.stgcn_ckpt)
        print(f"{model_args['encoder_kw']['arch']} weights from {args.stgcn_ckpt}: epoch {info['epoch']}, {info['val']}")
    if args.prior_ckpt:
        info = model.prior.load_pretrained(args.prior_ckpt)
        print(f"action prior ({len(model.prior.classes)} NTU actions) from {args.prior_ckpt}: epoch {info['epoch']}")
    if args.init_gnn:
        n, skipped = load_init(model, args.init_gnn)
        print(f"started from {args.init_gnn}: {n} weights copied"
              + (f", {len(skipped)} kept new (e.g. {skipped[:3]})" if skipped else ""))
    model.to(dev)
    scale = args.encoder_lr_scale if args.encoder_lr_scale is not None else (0.1 if args.stgcn_ckpt else 1.0)
    backbone = [p for n, p in model.named_parameters() if n.startswith("person.net.") and p.requires_grad]
    rest = [p for n, p in model.named_parameters() if not n.startswith("person.net.") and p.requires_grad]
    groups = [dict(params=rest)] + ([dict(params=backbone, lr=args.lr * scale)] if backbone else [])
    opt = torch.optim.AdamW(groups, lr=args.lr, weight_decay=1e-4)
    n_par = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"encoder {args.encoder}: {n_par / 1e6:.2f} M trainable weights, {sum(p.numel() for p in backbone) / 1e6:.2f} M "
          f"in the ST-GCN at learning rate x{scale if backbone else 0}, device {dev}, val metric {val_mode}, "
          f"bag pool {args.bag_pool}, rank weight {args.rank_weight}, negatives per epoch {n_neg}")
    bag_pos = sum(bag_y)
    pos_weight = torch.tensor((len(bags) + n_neg - bag_pos) / max(bag_pos, 1), device=dev)
    lossf = torch.nn.BCEWithLogitsLoss(pos_weight=pos_weight)

    best_ap, out = -1.0, pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for ep in range(args.epochs):
        t_ep = time.time()
        ep_bags, ep_y = list(bags), list(bag_y)
        if n_neg:                       # negatives of this epoch: the hardest of a fresh pool, plus random ones
            n_hard = int(round(args.hard_frac * n_neg)) if ep > 0 else 0
            pool = rng.choice(len(negatives), min(len(negatives), max(4 * n_hard, n_neg)), replace=False)
            if n_hard:
                sc = np.array(score_windows(model, [negatives[i] for i in pool], dev))
                hard = pool[np.argsort(-sc)[:n_hard]]
                rest_pool = np.setdiff1d(np.arange(len(negatives)), hard)
                picked = np.r_[hard, rng.choice(rest_pool, n_neg - n_hard, replace=False)]
            else:
                picked = pool[:n_neg]
            ep_bags += [[negatives[i]] for i in picked]
            ep_y += [0.0] * len(picked)
        model.train()
        order = rng.permutation(len(ep_bags))
        total = 0.0
        for i in range(0, len(order), per_step):
            picked = order[i:i + per_step]
            chunk = [s for j in picked for s in ep_bags[j]]
            skel, node, ei, ef, win, _ = collate(chunk, dev)
            if ei.shape[1] == 0:
                continue
            s = window_scores(model(skel, node, ei, ef), win, len(chunk))
            owner = torch.tensor([k for k, j in enumerate(picked) for _ in ep_bags[j]], device=dev)
            s = bag_scores(s, owner, len(picked), args.bag_pool, args.topk_frac)
            y = torch.tensor([ep_y[j] for j in picked], device=dev, dtype=s.dtype)
            loss = lossf(s, y)
            if args.rank_weight:
                loss = loss + args.rank_weight * ranking_loss(s, y)
            opt.zero_grad()
            loss.backward()
            opt.step()
            total += loss.item() * len(picked)
        val = score_videos(model, data["val"], dev)
        auc_val, ap_val = val_metric(val, val_mode, prefixes)
        print(f"epoch {ep + 1}: loss {total / max(len(ep_bags), 1):.3f}, val AUC {auc_val:.3f} AP {ap_val:.3f} "
              f"({time.time() - t_ep:.0f} s)", flush=True)
        if ap_val != ap_val and ep == 0:
            print("warning: the validation list has no incident (or nothing else): the last epoch is kept, "
                  "and thresholds picked on it mean little", flush=True)
        if ap_val > best_ap or ap_val != ap_val:       # NaN: no way to pick an epoch, so keep the latest
            best_ap = max(best_ap, ap_val) if ap_val == ap_val else best_ap
            torch.save({"state_dict": model.state_dict(), "edge_stats": es, "node_stats": ns,
                        "edge_features": EDGE_FEATURES, "node_features": NODE_FEATURES,
                        "model_args": model_args, "epoch": ep + 1, "val_ap": ap_val, "val_auc": auc_val,
                        "train_args": vars(args)},
                       out / f"gnn_seed{args.seed}.pt")

    ckpt = torch.load(out / f"gnn_seed{args.seed}.pt", weights_only=False)
    model.load_state_dict(ckpt["state_dict"])
    print(f"kept epoch {ckpt['epoch']} (val AUC {ckpt.get('val_auc', float('nan')):.3f}, AP {ckpt['val_ap']:.3f})")
    val = to_events(score_videos(model, data["val"], dev))
    _, thr = recall_at_budget(fa_curve(val), args.budget)
    test = to_events(score_videos(model, data["test"], dev))
    if args.save_scores:
        save_scores(out / "val_scores.pkl", val)
        save_scores(out / "test_scores.pkl", test)
        print(f"scores -> {out}/val_scores.pkl, {out}/test_scores.pkl")
    y = np.concatenate([v["labels"] for v in test])
    s = np.concatenate([v["scores"] for v in test])
    k = y >= 0
    rows = fa_curve(test, thresholds=[thr] if thr is not None else None)
    print(f"TEST window AUC {roc_auc(y[k], s[k]):.3f}  AP {average_precision(y[k], s[k]):.3f}")
    yc, sc = clip_level(test)
    if 0 < yc.sum() < len(yc):
        print(f"TEST clip AUC {roc_auc(yc, sc):.3f}  AP {average_precision(yc, sc):.3f} "
              f"({int(yc.sum())} incident clips, {int(len(yc) - yc.sum())} normal)")
    if thr is not None:
        print(f"TEST at val threshold {thr:.3f}: recall {rows[0][1]:.2f}, "
              f"false alarms/camera-day {rows[0][2]:.2f}")


if __name__ == "__main__":
    main()
