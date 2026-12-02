"""Id lists for the 24 Nov fixes: ExtrAnom lists without stalking, the two street folds, crowd levels per footage.

  --ids FILE...   each list is written again as <name>_nostalk.txt without the "stalking" clips (following is left
                  out: no long or multi-camera clips for it)
  --snatch        Snatch score file: its normal videos are split by number, 1-15 (snatch_val_A.txt, fold A
                  validation) and 16-30 (snatch_val_B.txt, fold B validation)
  --crowd         crowd_counts.py output: prints the share of windows in each crowd band per footage set

  python scripts/fix_ids.py --labels $L/extranom_incidents.csv --ids $L/extranom_val.txt $V2/extra_ids.txt \
      $L/extranom_test.txt --snatch $P/skeleton/snatch.pkl --snatch-labels $L/snatch_incidents.csv \
      --crowd $FX/crowd_counts.pkl --out $FX/ids
"""
import argparse
import csv
import pathlib
import pickle
import re

import numpy as np


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--ids", nargs="+", required=True)
    ap.add_argument("--snatch", required=True)
    ap.add_argument("--snatch-labels", required=True)
    ap.add_argument("--crowd")
    ap.add_argument("--edges", nargs="+", type=float, default=[2.0, 4.0])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cls = {r[0]: r[3] for r in csv.reader(open(a.labels)) if r and r[0] != "video"}
    for f in a.ids:
        ids = [l.strip() for l in open(f) if l.strip()]
        keep = [i for i in ids if cls.get(i, "normal").lower() != "stalking"]
        (out / (pathlib.Path(f).stem + "_nostalk.txt")).write_text("\n".join(keep) + "\n")
        print(f"{pathlib.Path(f).name}: {len(ids)} clips, {len(ids) - len(keep)} stalking left out")
    inc = {r[0] for r in csv.reader(open(a.snatch_labels)) if r and r[0] != "video"}
    vids = [v["video"] for v in pickle.load(open(a.snatch, "rb")) if v["video"] not in inc]

    def num(v):
        return int(re.search(r"(\d+)$", v).group(1))
    (out / "snatch_val_A.txt").write_text("\n".join(sorted(v for v in vids if num(v) <= 15)) + "\n")
    (out / "snatch_val_B.txt").write_text("\n".join(sorted(v for v in vids if num(v) >= 16)) + "\n")
    print(f"street fold A validation: {sum(num(v) <= 15 for v in vids)} videos; fold B: {sum(num(v) >= 16 for v in vids)}")
    if a.crowd:
        c = pickle.load(open(a.crowd, "rb"))
        e = a.edges
        for pre in ("meva_", "iitb_", "snatch_", "ex_"):
            x = np.array([y for k, d in c.items() if k.startswith(pre) for y in d.values()])
            if len(x):
                cuts = np.searchsorted(e, x, side="right")
                share = ", ".join(f"band {b}: {np.mean(cuts == b):.2f}" for b in range(len(e) + 1))
                print(f"people per frame, {pre}*: {len(x)} windows, median {np.median(x):.2f}; {share}")


if __name__ == "__main__":
    main()
