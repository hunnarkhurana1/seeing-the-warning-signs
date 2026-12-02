"""Copy window files, marking windows outside the labelled stretch of each video as unknown (label -1).

BEHAVE's markup.txt covers only part of its footage (28 Oct: several "false alarms" were real fights in
unannotated parts). For training (items 10 and 15, 13 Nov) only the stretch from the first to the last
label of each video is used: incidents there are positives, the look-alikes (walking together, meeting,
approaching) are the hard negatives. Videos with no label at all become entirely unknown.

  python scripts/mask_windows.py --windows $WINDOWS/behave_1280 --spans $L/behave_incidents.csv \
      $L/behave_lookalikes.csv --out $WINDOWS/behave_1280_labelled
"""
import argparse
import pathlib
import pickle
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import read_spans  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--windows", required=True)
    ap.add_argument("--spans", nargs="+", required=True, help="CSV(s) of labelled spans (video,start_s,end_s,...)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    spans = read_spans(a.spans)
    root, out = pathlib.Path(a.windows), pathlib.Path(a.out)
    kept = total = 0
    for f in sorted(root.rglob("*.pkl")):
        wins = pickle.load(open(f, "rb"))
        if not wins:
            continue
        sp = spans.get(wins[0]["video"], [])
        lo, hi = (min(s for s, _, _ in sp), max(e for _, e, _ in sp)) if sp else (0.0, -1.0)
        for w in wins:
            total += 1
            if w["t1"] <= lo or w["t0"] >= hi:
                w["label"] = -1
            else:
                kept += 1
        dst = out / f.relative_to(root)
        dst.parent.mkdir(parents=True, exist_ok=True)
        with open(dst, "wb") as fh:
            pickle.dump(wins, fh)
    print(f"{kept} of {total} windows inside a labelled stretch -> {out}")


if __name__ == "__main__":
    main()
