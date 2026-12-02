"""Generate synthetic pose scenes (src/warning_signs/synth.py) for tests and RQ3.

Writes, for --n scenes of every scenario:
  <out>/synth_<scenario>_<k>.npz       pose files in the pose_extract format
  <labels>/synth_incidents.csv         video,start_s,end_s,behaviour (positives only)
  <labels>/synth_manifest.csv          video,scenario,kind (kind = positive or lookalike)
  <labels>/synth_{train,val,test}.txt  60/20/20 split of every scenario

CPU only, a few seconds per hundred scenes:
  python scripts/make_synthetic.py --out $POSES/synth --labels $DATA_ROOT/labels --n 60
"""
import argparse
import csv
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.synth import LOOKALIKES, POSITIVES, make_scene, render  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, help="folder for the .npz pose files")
    ap.add_argument("--labels", required=True, help="folder for the CSV and split files")
    ap.add_argument("--n", type=int, default=60, help="scenes per scenario")
    ap.add_argument("--scenarios", nargs="*", default=POSITIVES + LOOKALIKES)
    ap.add_argument("--duration", type=float, default=24.0, help="seconds per scene")
    ap.add_argument("--fps", type=float, default=10.0)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    out, lab = pathlib.Path(args.out), pathlib.Path(args.labels)
    out.mkdir(parents=True, exist_ok=True)
    lab.mkdir(parents=True, exist_ok=True)
    incidents, manifest, splits = [], [], {"train": [], "val": [], "test": []}
    for s_idx, name in enumerate(args.scenarios):
        for k in range(args.n):
            rng = np.random.default_rng([args.seed, s_idx, k])
            vid = f"synth_{name}_{k:04d}"
            sc = make_scene(name, rng, args.duration, args.fps)
            np.savez_compressed(out / f"{vid}.npz", **render(sc, rng))
            for s, e, beh in sc.incidents:
                incidents.append((vid, f"{s:.2f}", f"{e:.2f}", beh))
            manifest.append((vid, name, sc.kind))
            part = "train" if k < 0.6 * args.n else ("val" if k < 0.8 * args.n else "test")
            splits[part].append(vid)
        print(f"{name}: {args.n} scenes", flush=True)

    with open(lab / "synth_incidents.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["video", "start_s", "end_s", "behaviour"])
        w.writerows(incidents)
    with open(lab / "synth_manifest.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["video", "scenario", "kind"])
        w.writerows(manifest)
    with open(lab / "synth_lookalikes.csv", "w", newline="") as f:   # for flag rates
        w = csv.writer(f)
        w.writerow(["video", "start_s", "end_s", "label"])
        w.writerows((v, "0.00", f"{args.duration:.2f}", name) for v, name, kind in manifest
                    if kind == "lookalike")
    for part, vids in splits.items():
        (lab / f"synth_{part}.txt").write_text("\n".join(vids) + "\n")
    print(f"{len(manifest)} scenes, {len(incidents)} incidents -> {out}, {lab}")


if __name__ == "__main__":
    main()
