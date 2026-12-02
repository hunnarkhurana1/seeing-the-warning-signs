"""Damage skeleton files on purpose, to measure how pose errors carry into the graph model.

  python scripts/corrupt_poses.py --poses $POSES/chad --ids $DATA_ROOT/labels/chad_test.txt \
      --out $POSES/chad_corrupt/drop30 --drop-joints 0.3

Output files keep the pose_extract.py format. Damage types (combinable):
  --drop-joints p   each keypoint is lost (no position, confidence 0) with probability p
  --jitter s        Gaussian noise with a spread of s body heights on keypoints and box corners
  --miss p          each person-frame detection is dropped with probability p
  --break-every s   every track is cut into pieces of about s seconds with new IDs (identity loss)
"""
import argparse
import pathlib

import numpy as np

ROW_KEYS = ("frame", "track_id", "box", "box_conf", "kpt", "kpt_conf")


def corrupt(d, rng, drop_joints=0.0, jitter=0.0, miss=0.0, break_every=0.0):
    n = len(d["frame"])
    keep = rng.random(n) >= miss if miss > 0 else np.ones(n, bool)
    out = {k: (np.array(v[keep]) if k in ROW_KEYS else v) for k, v in d.items()}
    kpt = out["kpt"].astype(np.float32)
    kconf = out["kpt_conf"].astype(np.float32)
    box = out["box"].astype(np.float32)
    h = np.maximum(box[:, 3] - box[:, 1], 1.0)              # body height in pixels
    if jitter > 0:
        kpt = kpt + rng.normal(0, jitter, kpt.shape).astype(np.float32) * h[:, None, None]
        box = box + rng.normal(0, jitter, box.shape).astype(np.float32) * h[:, None]
    if drop_joints > 0:
        lost = rng.random(kconf.shape) < drop_joints
        kconf[lost] = 0.0
        kpt[lost] = np.nan
    tid = out["track_id"].astype(np.int64)
    if break_every > 0 and len(tid):
        frames_per_piece = max(break_every * float(d["fps"]), 1.0)
        new = np.empty_like(tid)
        for t in np.unique(tid):
            m = tid == t
            f = out["frame"][m]
            phase = rng.random()                              # pieces do not all start at frame 0
            piece = np.floor((f - f.min()) / frames_per_piece + phase).astype(np.int64)
            new[m] = t * 10000 + piece
        tid = new
    out.update(kpt=kpt, kpt_conf=kconf, box=box, track_id=tid)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--poses", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", help="only these video ids (file stems), one per line")
    ap.add_argument("--drop-joints", type=float, default=0.0)
    ap.add_argument("--jitter", type=float, default=0.0)
    ap.add_argument("--miss", type=float, default=0.0)
    ap.add_argument("--break-every", type=float, default=0.0)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    files = sorted(pathlib.Path(a.poses).rglob("*.npz"))
    if a.ids:
        keep = {l.strip() for l in open(a.ids) if l.strip()}
        files = [f for f in files if f.stem in keep]
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for f in files:
        d = dict(np.load(f))
        np.savez_compressed(out / f.name, **corrupt(d, rng, a.drop_joints, a.jitter, a.miss, a.break_every))
    print(f"{len(files)} files -> {out}")


if __name__ == "__main__":
    main()
