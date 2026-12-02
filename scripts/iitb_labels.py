"""IITB-Corridor as normal validation footage (15 Nov): its labelled anomalies become "no score" spans.

IITB-Corridor (an Indian campus corridor, 25 frames per second) has 208 training videos with no anomalies and
150 test videos whose frames are labelled 0/1 (Test_Annotation/Annotation/<id>/<id>.npy; anomalies include
fighting, chasing, cycling, sudden running, protest, loitering, bag exchange). We never test on IITB-Corridor:
both parts only help set the alarm lines on busier footage than MEVA. Every labelled anomaly, padded by --pad
seconds either side, is written as an ignore span (no false alarm can come from it, and its time is taken off
the footage hours by scripts/budget_curve.py).

  python scripts/iitb_labels.py --annotations $PRIVATE/iitb_corridor/Test_IITB-Corridor/Test_Annotation/Annotation \
      --out $L/iitb_ignore.csv
"""
import argparse
import csv
import pathlib

import numpy as np


def spans(lab, fps, pad):
    lab = np.asarray(lab).astype(bool).ravel()
    if not lab.any():
        return []
    d = np.diff(np.r_[0, lab.astype(int), 0])
    starts, ends = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    out = []
    for s, e in zip(starts, ends):
        a, b = max(0.0, s / fps - pad), e / fps + pad
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--annotations", required=True)
    ap.add_argument("--prefix", default="iitb_")
    ap.add_argument("--fps", type=float, default=25.0)
    ap.add_argument("--pad", type=float, default=2.0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows, total, anom = [], 0.0, 0.0
    for f in sorted(pathlib.Path(a.annotations).rglob("*.npy")):
        lab = np.load(f)
        total += len(lab) / a.fps
        for s, e in spans(lab, a.fps, a.pad):
            e = min(e, len(lab) / a.fps)
            rows.append((a.prefix + f.stem, round(s, 2), round(e, 2), "iitb_anomaly"))
            anom += e - s
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["video", "start_s", "end_s", "behaviour"])
        w.writerows(rows)
    print(f"{len(rows)} anomaly spans; test videos {total / 3600:.2f} h, of which {anom / 3600:.2f} h ignored "
          f"(anomalies +- {a.pad:g} s) -> {a.out}")


if __name__ == "__main__":
    main()
