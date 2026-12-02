"""Item 12 (13 Nov): give each camera a sense of what is normal there.

The false alarms on MEVA and Snatch (Review 3) were ordinary moments for that camera: people walking up the
same stairs one behind the other, crossing on the same path, motorbikes passing pedestrians on the same road.
Here every camera learns, from its own earlier footage, which pair movements it sees all the time:
  - the camera's videos without an incident are split as in calibrate_cameras.py (in id order, which for
    MEVA is time order): the first half is its history, the second half is evaluation footage; incident
    clips (Snatch thefts) are only ever evaluated;
  - each pair (edge) is described by its hand-crafted pair features (distance, closing speed, following,
    contact, ...), standardised with the camera's history;
  - novelty of a pair = mean distance to its k nearest pairs in the camera's history; novelty of a window =
    its most novel pair. History windows are measured against the history of the other videos only
    (leave one video out), since overlapping windows of one video are near copies;
  - both the model's score and the novelty are standardised with the camera's history windows, and the
    fused score is  model z + --weight x novelty z. A pair the model finds suspicious but the camera sees
    every day is pulled down; an unusual one is pushed up.
Writes three score files (same windows as --scores): camz.pkl (model score, standardised per camera),
novelty.pkl, fused.pkl, and lines.json with one line for all cameras (the highest fused score in any
camera's history: no alarm on history footage), which calibrate_cameras.py --fixed can use next to its
per-camera lines.

  python scripts/camera_normality.py --windows $WINDOWS/meva_1280 $WINDOWS/snatch_1280 \
      --scores $T/meva_1280.pkl $T/snatch_1280.pkl --group '\\.(G[0-9]+)\\.' '^(snatch)_' \
      --labels $L/snatch_incidents.csv --out $R/normality/stgcn
"""
import argparse
import json
import pathlib
import pickle
import re
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import load_scores, read_spans, save_scores  # noqa: E402
from warning_signs.features import EDGE_FEATURES, fit_width  # noqa: E402

EMPTY = -10.0 + 1e-6


def group_of(vid, patterns):
    for p in patterns:
        m = re.search(p, vid)
        if m:
            return m.group(1) if m.groups() else m.group(0)
    return "other"


def knn_mean_dist(q, ref, k, q_vid=None, ref_vid=None, max_elems=2e7):
    """Mean distance from each row of q to its k nearest rows of ref (skipping rows of the same video).

    Queries go in chunks so that one chunk's distance matrix holds about max_elems float32 numbers (80 MB);
    the 14 Nov final job was killed at 48 GB with a fixed 2048-row chunk against Snatch's whole history."""
    import torch

    out = np.full(len(q), np.nan)
    if not len(ref) or not len(q):
        return out
    R = torch.from_numpy(np.ascontiguousarray(ref, np.float32))
    rn = (R * R).sum(1)
    rv = torch.from_numpy(np.asarray(ref_vid)) if ref_vid is not None else None
    chunk = int(max(1, min(4096, max_elems // len(ref))))
    kk = min(k, len(ref))
    for i in range(0, len(q), chunk):
        Q = torch.from_numpy(np.ascontiguousarray(q[i:i + chunk], np.float32))
        d = (Q * Q).sum(1, keepdim=True) + rn[None, :] - 2 * (Q @ R.T)
        d.clamp_(min=0)
        if q_vid is not None:
            d[torch.from_numpy(np.asarray(q_vid[i:i + chunk]))[:, None] == rv[None, :]] = float("inf")
        part = torch.topk(d, kk, dim=1, largest=False).values.sqrt()
        part[~torch.isfinite(part)] = float("nan")
        out[i:i + len(Q)] = torch.nanmean(part, 1).double().numpy()
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--windows", nargs="+", required=True, help="window folders the scores were made from")
    ap.add_argument("--scores", nargs="+", required=True)
    ap.add_argument("--group", nargs="+", default=[r"\.(G[0-9]+)\."])
    ap.add_argument("--labels", nargs="*", default=[])
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--weight", type=float, default=1.0)
    ap.add_argument("--max-history", type=int, default=50000,
                    help="at most this many history pairs per camera (random sample, seed 0) as the reference")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    scores = load_scores(a.scores)
    incident = set(read_spans(a.labels))
    files = {p.stem: p for r in a.windows for p in pathlib.Path(r).rglob("*.pkl")}
    groups = {}
    for vid in scores:
        groups.setdefault(group_of(vid, a.group), []).append(vid)

    out = {name: [] for name in ("camz", "novelty", "fused")}
    lines, top_history = [], -np.inf
    for g, vids in sorted(groups.items()):
        normal = sorted(v for v in vids if v not in incident)
        history = set(normal[:len(normal) // 2])
        if not history or len(history) == len(vids):
            print(f"{g}: too little footage to split; left out")
            continue
        feats, owner = {}, []                          # per video: edge features and their window index
        for vid in vids:
            if vid not in files:
                sys.exit(f"no windows for {vid}")
            wins = pickle.load(open(files[vid], "rb"))
            if len(wins) != len(scores[vid]["scores"]) or not np.allclose([w["t0"] for w in wins], scores[vid]["t0"]):
                sys.exit(f"{vid}: the windows and the scores do not line up (different window settings?)")
            ef = [fit_width(w["edge_feat"], len(EDGE_FEATURES)) for w in wins]
            feats[vid] = (np.concatenate(ef) if ef else np.zeros((0, len(EDGE_FEATURES))),
                          np.concatenate([np.full(len(e), i) for i, e in enumerate(ef)]) if ef else np.zeros(0, int))
        hist_rows = [(vid, *feats[vid]) for vid in sorted(history)]
        H = np.concatenate([f for _, f, _ in hist_rows]) if hist_rows else np.zeros((0, len(EDGE_FEATURES)))
        H_vid = np.concatenate([np.full(len(f), j) for j, (_, f, _) in enumerate(hist_rows)])
        mu, sd = np.nanmean(H, 0), np.nanstd(H, 0) + 1e-6
        Hn = np.clip(np.nan_to_num((H - mu) / sd), -5, 5)
        if len(Hn) > a.max_history:     # a fixed random sample of the history pairs keeps memory and time bounded
            keep = np.sort(np.random.default_rng(0).choice(len(Hn), a.max_history, replace=False))
            Hn, H_vid = Hn[keep], H_vid[keep]
        vid_index = {vid: j for j, (vid, _, _) in enumerate(hist_rows)}

        nov, model = {}, {}
        for vid in vids:
            f, win = feats[vid]
            q = np.clip(np.nan_to_num((f - mu) / sd), -5, 5)
            if vid in history:          # leave this video out of its own history
                d = knn_mean_dist(q, Hn, a.k, np.full(len(q), vid_index[vid]), H_vid)
            else:
                d = knn_mean_dist(q, Hn, a.k)
            n_win = len(scores[vid]["scores"])
            w_nov = np.full(n_win, np.nan)
            for i in range(n_win):
                m = win == i
                if m.any() and np.isfinite(d[m]).any():
                    w_nov[i] = np.nanmax(d[m])
            nov[vid] = w_nov
            model[vid] = np.asarray(scores[vid]["scores"], float)
        hs = np.concatenate([model[v] for v in history])
        hs = hs[hs > EMPTY]
        hn = np.concatenate([nov[v] for v in history])
        hn = hn[np.isfinite(hn)]
        if not len(hs) or not len(hn):
            print(f"{g}: no pair in its history footage; left out")
            continue
        s_mu, s_sd, n_mu, n_sd = hs.mean(), hs.std() + 1e-9, hn.mean(), hn.std() + 1e-9
        for vid in vids:
            live = model[vid] > EMPTY
            z = np.where(live, (model[vid] - s_mu) / s_sd, -10.0)
            zn = np.where(live & np.isfinite(nov[vid]), (np.nan_to_num(nov[vid]) - n_mu) / n_sd, -10.0)
            fused = np.where(live, z + a.weight * np.where(zn > -10.0 + 1e-6, zn, 0.0), -10.0)
            base = scores[vid]
            for name, s in (("camz", z), ("novelty", zn), ("fused", fused)):
                out[name].append(dict(video=vid, t0=base["t0"], t1=base["t1"], scores=s, hours=base.get("hours")))
            if vid in history:
                top_history = max(top_history, float(fused.max()))
        lines.append(dict(camera=g, history_videos=len(history), history_pairs=int(len(H)), reference_pairs=int(len(Hn)),
                          model_mean=float(s_mu), model_sd=float(s_sd), novelty_mean=float(n_mu),
                          novelty_sd=float(n_sd)))
        print(f"{g}: history {len(history)} videos, {len(H)} pairs ({len(Hn)} as reference); "
              f"evaluated {len(vids) - len(history)} videos", flush=True)
    dst = pathlib.Path(a.out)
    dst.mkdir(parents=True, exist_ok=True)
    for name, vs in out.items():
        save_scores(dst / f"{name}.pkl", vs)
    (dst / "lines.json").write_text(json.dumps(dict(one_line_fused=top_history + 1e-6, weight=a.weight, k=a.k,
                                                    cameras=lines), indent=1))
    print(f"-> {dst}/camz.pkl, novelty.pkl, fused.pkl; one line for every camera (fused): {top_history + 1e-6:.3f}")


if __name__ == "__main__":
    main()
