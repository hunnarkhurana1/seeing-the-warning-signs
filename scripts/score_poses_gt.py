"""Score tracked pose files against BEHAVE's hand-drawn boxes (the measures of scripts/track_compare.py).

  python scripts/score_poses_gt.py --behave $RAW/behave --out $RUNS/behave_gt/results.md \
      old-960-bytetrack=$POSES/behave new-1280-ocsort=$POSES/behave_1280

Each name=folder is one pose set (pose_extract.py, or track_poses.py output). Only frames the set
processed are scored. Measures: found (labelled boxes matched by a tracked box at IoU >= 0.5), ID
recall (matched by the person's main ID), IDF1, ID switches (also per 1,000 found boxes) and how many
IDs each labelled person was split into. BEHAVE labels only the actors, so boxes on bystanders count
against IDF1; compare found, ID recall, switches and IDs per person. 1-11200.xgtf is left out (its
ground truth drifts against the video).
"""
import argparse
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from track_compare import METRICS, SKIP, accumulate, ids_per_person, load_viper_gt  # noqa: E402


def score(folder, xgtfs):
    import motmetrics as mm
    mh = mm.metrics.create()
    t, split, n_seq = dict.fromkeys(METRICS, 0), [], 0
    for x in xgtfs:
        p = pathlib.Path(folder) / (x.stem.rstrip("F") + ".npz")
        if not p.exists():
            continue
        z = np.load(p)
        n = int(z["n_frames"])
        stride = int(z["stride"]) if "stride" in z.files else 1
        gt = load_viper_gt(x, n)
        acc = accumulate(gt, z["frame"], z["track_id"].astype(np.int64), z["box"], np.arange(0, n, stride), n)
        m = mh.compute(acc, metrics=METRICS, return_dataframe=False)
        for k in METRICS:
            t[k] += m[k]
        split.append(ids_per_person(acc))
        n_seq += 1
    found = t["num_objects"] - t["num_misses"]
    split = np.concatenate(split) if split else np.zeros(0)
    return dict(seqs=n_seq, found=found / max(t["num_objects"], 1), idr=t["idtp"] / max(t["num_objects"], 1),
                idf1=2 * t["idtp"] / max(t["num_objects"] + t["num_predictions"], 1),
                switches=int(t["num_switches"]), per_k=1000 * t["num_switches"] / max(found, 1),
                split=float(split.mean()) if len(split) else float("nan"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sets", nargs="+", help="name=folder")
    ap.add_argument("--behave", required=True, help="folder with BEHAVE's .xgtf files")
    ap.add_argument("--out")
    a = ap.parse_args()
    xgtfs = [x for x in sorted(pathlib.Path(a.behave).glob("*.xgtf")) if "behave_" + x.stem.rstrip("F") not in SKIP]
    lines = ["| pose set | videos | found | ID recall | IDF1 | ID switches | switches per 1k found | IDs per person |",
             "|---|---|---|---|---|---|---|---|"]
    for spec in a.sets:
        name, folder = spec.split("=", 1)
        r = score(folder, xgtfs)
        lines.append(f"| {name} | {r['seqs']} | {r['found']:.3f} | {r['idr']:.3f} | {r['idf1']:.3f} | {r['switches']} | "
                     f"{r['per_k']:.1f} | {r['split']:.2f} |")
    text = "\n".join(lines)
    print(text)
    if a.out:
        pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(a.out).write_text(text + "\n")


if __name__ == "__main__":
    main()
