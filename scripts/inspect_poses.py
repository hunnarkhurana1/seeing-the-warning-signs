"""Week-1 sanity check: summarise pose files so you can see whether extraction worked.

  python scripts/inspect_poses.py $POSES/bus_violence --limit 20

Prints per video: duration, people-frames, number of tracks, median track length (s),
share of low-confidence keypoints, median person height in pixels. Red flags:
  - many very short tracks      -> tracker losing people (ID switches)
  - median height < 40 px       -> people too small for reliable pose; try --imgsz 1280
  - low-confidence share > 40%  -> night / blur / occlusion; expect weak pose features
"""
import argparse
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.features import load_poses  # noqa: E402


def summarise(path):
    p = load_poses(path)
    dur = p["n_frames"] / p["fps"] if p["fps"] else 0.0
    if len(p["frame"]) == 0:
        return f"{path.stem:40s} {dur:6.1f}s  NO PEOPLE DETECTED"
    ids, counts = np.unique(p["track_id"], return_counts=True)
    track_s = counts * p["stride"] / p["fps"]
    low = (p["kpt_conf"] < 0.3).mean()
    h = np.median(p["box"][:, 3] - p["box"][:, 1])
    return (f"{path.stem:40s} {dur:6.1f}s  {len(p['frame']):6d} person-frames  "
            f"{len(ids):3d} tracks  median track {np.median(track_s):5.1f}s  "
            f"low-conf {low:4.0%}  median height {h:5.0f}px")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("poses")
    ap.add_argument("--limit", type=int, default=50)
    args = ap.parse_args()
    root = pathlib.Path(args.poses)
    files = [root] if root.is_file() else sorted(root.rglob("*.npz"))
    for f in files[:args.limit]:
        print(summarise(f))
    print(f"\n{len(files)} files total")


if __name__ == "__main__":
    main()
