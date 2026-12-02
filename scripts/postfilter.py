"""Filters applied after the model, to cut false alarms on long busy footage without retraining (14 Nov).

Why: the combined Review 4 model gave more false alarms per camera-day on MEVA + Snatch than the base model,
although it caught more ExtrAnom incidents. A window's score is its most suspicious pair, so footage with
many pairs per window (busy streets, long recordings) gets many chances to throw up one high score.

  --pair-penalty C   subtract C * sqrt(2 ln n) from each window's score, n = the number of pairs (edges) in
                     the window: the typical highest of n unrelated standard scores grows like sqrt(2 ln n),
                     so a window with 500 pairs must stand out more than one with 3. Needs the scores on a
                     standardised scale (ensemble_scores.py / multiscale_scores.py output) and --counts.
  --persist          a window keeps its score only as far as a neighbouring window (2 s before or after)
                     also reaches it: score = min(own, max(previous, next)). Incidents last; one-window
                     blips do not. A video with a single window keeps it.
Windows with no pair (score -10) stay at -10.

Pair counts come from the window files once per footage set:
  python scripts/postfilter.py --make-counts --windows $W4/c/w4/meva --out $FL/counts/meva.pkl
  python scripts/postfilter.py --scores ens/meva.pkl --counts $FL/counts/meva.pkl --pair-penalty 0.5 \
      --persist --out cand/meva.pkl
"""
import argparse
import pathlib
import pickle
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import load_scores, save_scores  # noqa: E402

EMPTY = -10.0 + 1e-6


def make_counts(folders):
    out = {}
    for r in folders:
        for p in sorted(pathlib.Path(r).rglob("*.pkl")):
            if p.name.endswith(".part.pkl"):
                continue
            wins = pickle.load(open(p, "rb"))
            if not isinstance(wins, list) or (wins and "t0" not in wins[0]):
                continue                              # id lists, configs and other files
            if p.stem in out:
                sys.exit(f"{p.stem} appears twice in the window folders")
            out[p.stem] = {round(float(w["t0"]), 2): int(len(w["edge_feat"])) for w in wins}
    return out


def pair_penalty(v, counts, c):
    s = np.asarray(v["scores"], float).copy()
    cv = counts.get(v["video"])
    if cv is None:
        sys.exit(f"no pair counts for {v['video']}")
    n = np.array([cv.get(round(float(t), 2), 0) for t in v["t0"]], float)
    live = s > EMPTY
    s[live] -= c * np.sqrt(2 * np.log(np.maximum(n[live], 1)))
    s[live] = np.maximum(s[live], -9.0)           # stay above the no-pair value
    return s


def persist(t0, s):
    order = np.argsort(t0)
    x = s[order].copy()
    if len(x) < 2:
        return s.copy()
    prev = np.r_[-np.inf, x[:-1]]
    nxt = np.r_[x[1:], -np.inf]
    y = np.minimum(x, np.maximum(prev, nxt))
    y = np.where(x > EMPTY, np.maximum(y, -9.0), x)   # a scored window without a scored neighbour sinks to -9
    out = np.empty_like(s)
    out[order] = y
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--make-counts", action="store_true")
    ap.add_argument("--windows", nargs="+", help="--make-counts: window folders")
    ap.add_argument("--scores", nargs="+")
    ap.add_argument("--counts", nargs="*", default=[])
    ap.add_argument("--pair-penalty", type=float, default=0.0)
    ap.add_argument("--persist", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if a.make_counts:
        counts = make_counts(a.windows or [])
        pickle.dump(counts, open(out, "wb"))
        n = sum(len(v) for v in counts.values())
        tot = sum(sum(v.values()) for v in counts.values())
        print(f"{len(counts)} videos, {n} windows, {tot / max(n, 1):.1f} pairs per window -> {out}")
        return
    counts = {}
    for p in a.counts:
        counts.update(pickle.load(open(p, "rb")))
    if a.pair_penalty and not counts:
        sys.exit("--pair-penalty needs --counts")
    res = []
    for vid, v in load_scores(a.scores).items():
        s = np.asarray(v["scores"], float)
        if a.pair_penalty:
            s = pair_penalty(v, counts, a.pair_penalty)
        if a.persist:
            s = persist(np.asarray(v["t0"], float), s)
        res.append(dict(video=vid, t0=v["t0"], t1=v["t1"], scores=s, hours=v.get("hours")))
    save_scores(out, res)
    print(f"{len(res)} videos -> {out}")


if __name__ == "__main__":
    main()
