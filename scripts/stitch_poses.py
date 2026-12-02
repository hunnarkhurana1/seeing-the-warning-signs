"""Join broken tracks in pose files (src/warning_signs/tracking.py) and write stitched copies.

  python scripts/stitch_poses.py --poses $POSES/chad --out $POSES/chad_stitched --workers 16

Only track_id changes; every other array is copied as it is, so the stitched folder drops in
wherever the original one was used (build_windows.py, pose_quality.py). Prints how many tracks
there were before and after, the share shorter than 1 s, and the median track length.
"""
import argparse
import pathlib
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.tracking import stitch  # noqa: E402


def track_seconds(frame, tid, fps):
    """Seconds from the first to the last frame of each track."""
    if len(tid) == 0:
        return np.zeros(0)
    order = np.lexsort((frame, tid))
    t, f = tid[order], frame[order]
    cuts = np.flatnonzero(np.diff(t)) + 1
    first, last = np.r_[0, cuts], np.r_[cuts - 1, len(t) - 1]
    return (f[last] - f[first] + 1) / fps


def stitch_file(job):
    src, dst = job
    z = dict(np.load(src))
    fps = float(z["fps"])
    old = z["track_id"]
    new = stitch(z["frame"], old, z["box"], fps).astype(old.dtype) if len(old) else old
    z["track_id"] = new
    dst.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(dst, **z)
    return track_seconds(z["frame"], old, fps), track_seconds(z["frame"], new, fps)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--poses", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args()
    root, out = pathlib.Path(a.poses), pathlib.Path(a.out)
    jobs = [(f, out / f.relative_to(root)) for f in sorted(root.rglob("*.npz"))]
    with Pool(a.workers) as pool:
        res = pool.map(stitch_file, jobs, chunksize=4)
    before, after = np.concatenate([r[0] for r in res]), np.concatenate([r[1] for r in res])
    for name, s in (("before", before), ("after", after)):
        print(f"{name}: {len(s)} tracks, {np.mean(s < 1):.0%} shorter than 1 s, median {np.median(s):.1f} s")
    print(f"{len(jobs)} files -> {out}; {len(before) - len(after)} tracks joined to others "
          f"({1 - len(after) / max(len(before), 1):.0%} fewer)")


if __name__ == "__main__":
    main()
