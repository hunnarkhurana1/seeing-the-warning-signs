"""Give the people in untracked pose files track IDs on CPU (OC-SORT), then join broken tracks.

  python scripts/track_poses.py --poses $POSES/untracked/behave_1280 --out $POSES/behave_1280 --workers 16

Input: pose files from pose_extract.py --tracker none (every box >= 0.1, track_id -1). OC-SORT (BoxMOT 26)
runs at the operating point of the tracker comparison (results/2026-10-28_track_cmp): boxes >= 0.25 start
and match tracks, boxes from 0.1 to 0.25 only continue them, and a lost track is kept for 4 s. Boxes that no
track takes are dropped, as online tracking does. Then stitch() (src/warning_signs/tracking.py) joins broken
tracks. The output has the same arrays as pose_extract.py, so it drops in wherever pose files are used
(build_windows.py, stitch_poses.py, pose_quality.py).
"""
import argparse
import pathlib
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.tracking import stitch  # noqa: E402

HIGH, LOW, MEMORY_S = 0.25, 0.1, 4.0
ROWS = ("frame", "track_id", "box", "box_conf", "kpt", "kpt_conf")


def ocsort_ids(z):
    """Track ID for every row of one untracked pose file; -1 for boxes no track took."""
    import boxmot
    import boxmot.structures as S
    import torch

    stride = int(z["stride"]) if "stride" in z else 1
    n = int(z["n_processed"]) if "n_processed" in z else -(-int(z["n_frames"]) // stride)
    cfg = boxmot.OcSortConfig(det_thresh=HIGH, use_byte=True, min_conf=LOW, use_cmc=False,
                              max_age=max(1, round(MEMORY_S * float(z["fps"]) / stride)))
    tracker = boxmot.create_tracker("ocsort", config=cfg)
    img = torch.zeros((3, int(z["height"]), int(z["width"])), dtype=torch.uint8)  # pixels are never used
    frame = z["frame"]
    order = np.argsort(frame, kind="stable")                  # rows of processed frame i: frame == i * stride
    cuts = np.searchsorted(frame[order], np.arange(n + 1) * stride)
    ids = np.full(len(frame), -1, np.int64)
    for i in range(n):
        m = order[cuts[i]:cuts[i + 1]]
        sid = str(i)                                          # a frame and its detections share one sample_id
        det = S.Detections(geometry=S.Boxes(torch.as_tensor(z["box"][m], dtype=torch.float32).reshape(-1, 4)),
                           scores=torch.as_tensor(z["box_conf"][m], dtype=torch.float32),
                           class_ids=torch.zeros(len(m), dtype=torch.long), sample_id=sid)
        out = tracker.update(det, S.Frame(image=img, sample_id=sid, frame_index=i))
        di = out.detection_indices.numpy().reshape(-1)
        ok = di >= 0
        ids[m[di[ok]]] = np.asarray(out.track_ids, dtype=np.int64).reshape(-1)[ok]
    return ids


def track_file(job):
    import torch
    torch.set_num_threads(1)                                  # one core per worker
    src, dst = job
    z = dict(np.load(src))
    ids = ocsort_ids(z) if len(z["frame"]) else np.zeros(0, np.int64)
    keep = ids >= 0
    out = {k: (v[keep] if k in ROWS else v) for k, v in z.items()}
    out["track_id"] = ids[keep].astype(np.int32)
    if keep.any():
        out["track_id"] = stitch(out["frame"], out["track_id"], out["box"], float(z["fps"])).astype(np.int32)
    dst.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(dst, **out)
    return len(ids), int(keep.sum()), len(np.unique(out["track_id"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--poses", required=True, help="folder of untracked pose files (searched recursively)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args()
    root, out = pathlib.Path(a.poses), pathlib.Path(a.out)
    jobs = [(f, out / f.relative_to(root)) for f in sorted(root.rglob("*.npz")) if not f.name.endswith(".part.npz")]
    todo = [j for j in jobs if a.overwrite or not j[1].exists()]
    print(f"{len(jobs)} pose files, {len(todo)} to track", flush=True)
    with Pool(a.workers) as pool:
        res = pool.map(track_file, todo, chunksize=1)
    if res:
        boxes, kept, tracks = (sum(r[i] for r in res) for i in range(3))
        print(f"done: {kept}/{boxes} boxes kept by a track ({kept / max(boxes, 1):.0%}), "
              f"{tracks} tracks after stitching -> {out}")


if __name__ == "__main__":
    main()
