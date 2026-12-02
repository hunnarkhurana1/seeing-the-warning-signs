"""Score window samples with the rule-based baseline (d) and (if labelled) report metrics.

  python scripts/run_heuristic.py --windows $WINDOWS/behave --top 15
  python scripts/run_heuristic.py --windows $WINDOWS/huvad --save $RUNS/rules/huvad.pkl

--save writes the shared score format read by scripts/evaluate.py.
"""
import argparse
import pathlib
import pickle
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import save_scores  # noqa: E402
from warning_signs.heuristic import window_score  # noqa: E402
from warning_signs.metrics import average_precision, roc_auc  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--windows", required=True)
    ap.add_argument("--top", type=int, default=15, help="print the highest-scoring windows")
    ap.add_argument("--save", help="write scores (.pkl) for scripts/evaluate.py")
    ap.add_argument("--ids", help="only videos listed in this file (one id per line)")
    args = ap.parse_args()

    keep = set(l.strip() for l in open(args.ids) if l.strip()) if args.ids else None
    rows, videos = [], []
    for f in sorted(pathlib.Path(args.windows).rglob("*.pkl")):
        wins = pickle.load(open(f, "rb"))
        if not wins or (keep is not None and wins[0]["video"] not in keep):
            continue
        scored = [window_score(s) for s in wins]
        videos.append(dict(video=wins[0]["video"], t0=[s["t0"] for s in wins],
                           t1=[s["t1"] for s in wins], scores=[sc for sc, _ in scored]))
        for s, (score, why) in zip(wins, scored):
            rows.append((score, s["label"], s["video"], s["t0"], s["t1"], why))
    rows.sort(key=lambda r: -r[0])
    for r in rows[:args.top]:
        print(f"{r[0]:.2f}  label={r[1]:>2}  {r[2]}  {r[3]:6.1f}-{r[4]:6.1f}s  {r[5]}")
    lab = [r for r in rows if r[1] >= 0]
    if lab:
        y, s = np.array([r[1] for r in lab]), np.array([r[0] for r in lab])
        if 0 < y.sum() < len(y):
            print(f"\nwindows {len(lab)}  positives {int(y.sum())}  "
                  f"AUC {roc_auc(y, s):.3f}  AP {average_precision(y, s):.3f}")
    if args.save:
        pathlib.Path(args.save).parent.mkdir(parents=True, exist_ok=True)
        save_scores(args.save, videos)
        print(f"{len(videos)} videos -> {args.save}")


if __name__ == "__main__":
    main()
