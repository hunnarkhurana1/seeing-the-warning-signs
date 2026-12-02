"""Which windows the VLM checks, and where it should look (15 Nov: VLM plan items 2 and 3).

For one footage set, from the 4 s window files of the combined model ($W4/c/w4/<set>):
  pair    windows with at least one pair whose skeleton score reaches --gate (the lowest gate considered;
          higher gates are applied later). Where to look: the two people of the window's most suspicious
          pair (the pair with the highest 'any incident' logit, averaged over the --ckpts models).
  single  windows with at least one person but no pair (the single-person branch: a snatcher alone in
          view, a victim the detector missed). Where to look: the fastest person. motion = that person's
          top speed in body heights per second (node feature speed_max); the branch later keeps only
          windows above a motion line set on validation normal footage (--print-motion-gate).
  nobody  windows with nobody in view (kept only with --all).
--all keeps every window, whatever its score (ExtrAnom clips: the VLM sees every window once and gates are
applied afterwards, as in Review 4).

The crop box is the union of the people's detection boxes over the window (box) and over the window plus
--long-pad seconds either side (box_long, for the 16 s clips), widened by --margin (pair) or 2 x --margin
(single), at least --min-frac of the frame height, with the frame's own shape so a crop costs the VLM as
many tokens as the whole frame.

Output (pickle, one dict per video): video, t0, t1, skel, kind (0 pair, 1 single, 2 nobody), motion, box,
box_long (x0, y0, x1, y1 pixels), who (the track ids of the flagged people: the two of the pair, or the lone
person and -1; added 25 Nov so vlm_check.py can draw a box on them in every frame), width, height. Pixels
never leave the HPC; this file holds only numbers.

  python scripts/vlm_targets.py --windows $W4/c/w4/meva0312 --scores $S1/meva0312.pkl --gate -0.661 \
      --ckpts $F/c_w4_seed{0,1,2}/gnn_seed*.pt --poses $POSES/meva_1280/2018-03-12 --prefix meva_ \
      --out $V2/targets/meva0312.pkl
  python scripts/vlm_targets.py --print-motion-gate --targets $V2/targets/meva0312.pkl $V2/targets/iitb.pkl \
      --quantile 0.9
"""
import argparse
import pathlib
import pickle
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
from warning_signs.features import NODE_FEATURES, VEHICLE_ID_OFFSET  # noqa: E402

EMPTY = -10.0 + 1e-6
PAIR, SINGLE, NOBODY = 0, 1, 2
SPEED = NODE_FEATURES.index("speed_max")


def pose_index(root, prefix, folder_in_id=False):
    """{video id: pose file}, named as build_windows.py names them (prefix + file name; ExtrAnom:
    prefix + lower-case class folder + _ + file name)."""
    out = {}
    for p in sorted(pathlib.Path(root).rglob("*.npz")):
        if p.name.endswith(".part.npz"):
            continue
        out[(f"{prefix}{p.parent.name.lower()}_" if folder_in_id else prefix) + p.stem] = p
    return out


def crop_box(boxes, width, height, margin=1.5, min_frac=0.3):
    """Union of boxes (N, 4), widened by `margin`, at least min_frac of the frame height, with the frame's
    aspect ratio, shifted inside the frame. No boxes -> the whole frame."""
    W, H = float(width), float(height)
    b = np.asarray(boxes, float).reshape(-1, 4)
    b = b[np.isfinite(b).all(1)]
    if not len(b) or W <= 0 or H <= 0:
        return np.array([0.0, 0.0, W, H])
    x0, y0, x1, y1 = b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max()
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    h = max((y1 - y0) * margin, (x1 - x0) * margin * H / W, min_frac * H)
    h = min(h, H)
    w = h * W / H
    x0 = min(max(cx - w / 2, 0.0), W - w)
    y0 = min(max(cy - h / 2, 0.0), H - h)
    return np.array([x0, y0, x0 + w, y0 + h])


def track_boxes(poses, ids, a, b):
    """Detection boxes of person tracks `ids` in [a, b] seconds (vehicle ids are skipped)."""
    ids = [int(i) for i in ids if 0 <= int(i) < VEHICLE_ID_OFFSET]
    if not ids or not len(poses["frame"]):
        return np.zeros((0, 4))
    t = poses["frame"] / poses["fps"]
    m = np.isin(poses["track_id"], ids) & (t >= a) & (t <= b)
    return poses["box"][m]


def top_pairs(models, wins, dev):
    """Per window: (id a, id b) of the pair with the highest mean 'any incident' logit over the models."""
    import torch
    from train_gnn import normalise
    from warning_signs.models.interaction_gnn import collate

    logits = None
    for model, ckpt in models:
        ws = normalise([dict(w) for w in wins], ckpt["edge_stats"], ckpt["node_stats"])
        out = []
        with torch.no_grad():
            for i in range(0, len(ws), 64):
                skel, node, ei, ef, _, _ = collate(ws[i:i + 64], dev)
                out.append(model(skel, node, ei, ef)[:, -1].float().cpu().numpy() if ei.shape[1] else np.zeros(0))
        lg = np.concatenate(out) if out else np.zeros(0)
        logits = lg if logits is None else logits + lg
    pairs, k = [], 0
    for w in wins:
        n = w["edge_index"].shape[1]
        j = int(np.argmax(logits[k:k + n]))
        s, d = w["edge_index"][:, j]
        pairs.append((int(w["ids"][s]), int(w["ids"][d])))
        k += n
    return pairs


def video_targets(wins, score_of, gate, keep_all, pair_ids, poses, long_pad, margin, min_frac, ignore=()):
    W, H = poses["width"], poses["height"]
    rows = []
    for w in wins:
        if any(w["t0"] < e and w["t1"] > s for s, e, *_ in ignore):     # never counted: not worth a VLM call
            continue
        n_edges = w["edge_index"].shape[1]
        kind_arr = np.asarray(w.get("kind", np.zeros(len(w["ids"]))))
        people = np.flatnonzero(kind_arr == 0)
        s = score_of(w["t0"])
        if n_edges:
            kind = PAIR
            if not (keep_all or s >= gate):
                continue
        elif len(people):
            kind = SINGLE
        elif keep_all:
            kind = NOBODY
        else:
            continue
        rows.append((w, kind, s))
    if not rows:
        return None
    need = [w for w, k, _ in rows if k == PAIR]
    pairs = dict(zip([id(w) for w in need], pair_ids(need))) if need else {}
    out = dict(video=wins[0]["video"], t0=[], t1=[], skel=[], kind=[], motion=[], box=[], box_long=[], who=[],
               width=int(W), height=int(H))
    for w, kind, s in rows:
        kind_arr = np.asarray(w.get("kind", np.zeros(len(w["ids"]))))
        motion, who, m = 0.0, [], margin
        if kind == PAIR:
            who = list(pairs[id(w)])
        elif kind == SINGLE:
            people = np.flatnonzero(kind_arr == 0)
            sp = np.asarray(w["node_feat"])[people, SPEED] if len(w["node_feat"]) else np.zeros(len(people))
            i = people[int(np.argmax(sp))]
            who, motion, m = [w["ids"][i]], float(np.max(sp)), 2 * margin
        t0, t1 = float(w["t0"]), float(w["t1"])
        out["t0"].append(t0)
        out["t1"].append(t1)
        out["skel"].append(float(s) if kind == PAIR else -10.0)
        out["kind"].append(kind)
        out["motion"].append(motion)
        out["who"].append(([int(i) for i in who] + [-1, -1])[:2])
        out["box"].append(crop_box(track_boxes(poses, who, t0, t1), W, H, m, min_frac))
        out["box_long"].append(crop_box(track_boxes(poses, who, t0 - long_pad, t1 + long_pad), W, H, m, min_frac))
    for k in ("t0", "t1", "skel", "motion"):
        out[k] = np.asarray(out[k], float)
    out["kind"] = np.asarray(out["kind"], np.int8)
    out["who"] = np.asarray(out["who"], np.int64).reshape(-1, 2)
    out["box"], out["box_long"] = np.asarray(out["box"], np.float32), np.asarray(out["box_long"], np.float32)
    return out


def eligible(t, gate, motion_gate, kinds=(PAIR, SINGLE)):
    """Windows the VLM would check at this gate and motion line."""
    k = np.asarray(t["kind"])
    ok = np.zeros(len(k), bool)
    if PAIR in kinds:
        ok |= (k == PAIR) & (np.asarray(t["skel"]) >= gate)
    if SINGLE in kinds:
        ok |= (k == SINGLE) & (np.asarray(t["motion"]) >= motion_gate)
    if NOBODY in kinds:
        ok |= k == NOBODY
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--windows", help="4 s window folder of the combined model")
    ap.add_argument("--scores", nargs="*", default=[], help="skeleton scores on the same windows (for --gate)")
    ap.add_argument("--gate", type=float, default=float("-inf"), help="lowest gate considered")
    ap.add_argument("--all", action="store_true", help="every window (ExtrAnom: gates applied later)")
    ap.add_argument("--ckpts", nargs="*", default=[], help="w4 checkpoints that pick the top pair")
    ap.add_argument("--poses", help="pose root of this set")
    ap.add_argument("--prefix", default="")
    ap.add_argument("--folder-in-id", action="store_true", help="ExtrAnom: ids carry the class folder")
    ap.add_argument("--ids", nargs="*", default=[], help="only these video ids (files, one per line)")
    ap.add_argument("--long-pad", type=float, default=6.0, help="seconds either side for the 16 s clips")
    ap.add_argument("--margin", type=float, default=1.5)
    ap.add_argument("--min-frac", type=float, default=0.3)
    ap.add_argument("--ignore", help="CSV of 'no score' spans (IITB-Corridor anomalies): windows there are left out")
    ap.add_argument("--out")
    ap.add_argument("--print-motion-gate", action="store_true")
    ap.add_argument("--targets", nargs="*", default=[], help="--print-motion-gate: target files")
    ap.add_argument("--quantile", type=float, default=0.9)
    a = ap.parse_args()

    if a.print_motion_gate:
        m = np.concatenate([np.asarray(t["motion"])[np.asarray(t["kind"]) == SINGLE]
                            for f in a.targets for t in pickle.load(open(f, "rb"))] or [np.zeros(0)])
        print(f"{float(np.quantile(m, a.quantile)) if len(m) else float('inf'):.6f}")
        return

    import torch
    from warning_signs.evaluation import load_scores, read_spans
    from warning_signs.models.interaction_gnn import build_model

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    models = []
    for c in a.ckpts:
        ck = torch.load(c, map_location=dev, weights_only=False)
        models.append((build_model(ck).to(dev).eval(), ck))
    if not models:
        sys.exit("--ckpts: at least one checkpoint is needed to pick the top pair")
    scores = load_scores(a.scores) if a.scores else {}
    keep = {l.strip() for f in a.ids for l in open(f) if l.strip()} or None
    poses_of = pose_index(a.poses, a.prefix, a.folder_in_id)
    ignore = read_spans([a.ignore]) if a.ignore else {}
    from warning_signs.features import load_poses

    out, n_kind, missing = [], np.zeros(3, int), 0
    files = sorted(pathlib.Path(a.windows).rglob("*.pkl"))
    for k, f in enumerate(files):
        wins = pickle.load(open(f, "rb"))
        if not wins or (keep is not None and wins[0]["video"] not in keep):
            continue
        vid = wins[0]["video"]
        if vid not in poses_of:
            missing += 1
            continue
        sv = scores.get(vid)
        by_t = {round(float(t), 2): float(s) for t, s in zip(sv["t0"], sv["scores"])} if sv else {}
        tv = video_targets(wins, lambda t: by_t.get(round(float(t), 2), -10.0), a.gate, a.all,
                           lambda ws: top_pairs(models, ws, dev), load_poses(poses_of[vid]), a.long_pad,
                           a.margin, a.min_frac, ignore.get(vid, ()))
        if tv is not None:
            out.append(tv)
            n_kind += np.bincount(tv["kind"], minlength=3)
        if (k + 1) % 100 == 0:
            print(f"[{k + 1}/{len(files)}] {int(n_kind.sum())} windows so far", flush=True)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "wb") as fh:
        pickle.dump(out, fh)
    print(f"{len(out)} videos, {n_kind[PAIR]} pair windows (gate {a.gate:.4f}{', all' if a.all else ''}), "
          f"{n_kind[SINGLE]} single-person windows, {n_kind[NOBODY]} with nobody"
          + (f"; {missing} videos without a pose file" if missing else "") + f" -> {a.out}")


if __name__ == "__main__":
    main()
