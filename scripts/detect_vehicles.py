"""Item 4 (13 Nov): find and track the vehicles in each video, so the interaction graph can have them as
actors (half of ExtrAnom's test incidents are chain snatchings and kidnappings, where the offender is often
on a motorbike or in a car that the pose model ignores).

YOLO11m (COCO detector) keeps bicycles, cars, motorcycles, buses and trucks, at --sample-fps frames a
second (vehicles are big and move smoothly; 5 a second is plenty for 4 s windows), tracked with ByteTrack.
Only numbers are saved, no pixels: one .npz per video, at the same relative path as the video,
  frame (N,) int (frame index in the video), track_id (N,), box (N, 4) x1 y1 x2 y2 pixels, box_conf (N,),
  cls (N,) COCO class (1 bicycle, 2 car, 3 motorcycle, 5 bus, 7 truck), fps, width, height, n_frames,
  stride, n_processed.
build_windows.py --vehicles <out> joins them to the pose files by file name.

  python scripts/detect_vehicles.py --videos $PRIVATE/extranom --out $DATA_ROOT/vehicles/extranom \
      --weights $WEIGHTS/yolo11m.pt --device 0
On CPU (unbilled; slower): --device cpu --workers 16 (each worker runs its own model on --threads cores).
--only FILE limits it to videos whose name (no extension) is listed; --hours stops between videos.
"""
import argparse
import os
import pathlib
import sys
import time
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.pose_extract import list_videos, video_meta  # noqa: E402

VEHICLES = [1, 2, 3, 5, 7]
ARGS = None


def detect(video, a):
    from ultralytics import YOLO

    if a.device == "cpu":   # ultralytics resets torch to min(8, cores - 1) threads when it picks the CPU,
        import ultralytics.utils.torch_utils as tu   # which oversubscribed the 13 Nov MEVA job 4x: keep ours
        tu.NUM_THREADS = a.threads
    model = YOLO(a.weights)                    # fresh model per video: tracker state never leaks
    fps, width, height, n_frames = video_meta(video)
    stride = max(1, int(round(fps / a.sample_fps)))
    rows = {"frame": [], "track_id": [], "box": [], "box_conf": [], "cls": []}
    n_done = 0
    for i, r in enumerate(model.track(source=str(video), stream=True, persist=True, tracker="bytetrack.yaml",
                                      classes=VEHICLES, conf=a.conf, imgsz=a.imgsz, vid_stride=stride,
                                      device=a.device, verbose=False)):
        n_done = i + 1
        if r.boxes is None or len(r.boxes) == 0 or r.boxes.id is None:
            continue
        n = len(r.boxes)
        rows["frame"].append(np.full(n, i * stride, np.int32))
        rows["track_id"].append(r.boxes.id.int().cpu().numpy())
        rows["box"].append(r.boxes.xyxy.cpu().numpy().astype(np.float32))
        rows["box_conf"].append(r.boxes.conf.cpu().numpy().astype(np.float32))
        rows["cls"].append(r.boxes.cls.int().cpu().numpy())
    empty = {"frame": (0,), "track_id": (0,), "box": (0, 4), "box_conf": (0,), "cls": (0,)}
    out = {k: (np.concatenate(v) if v else np.zeros(empty[k], np.float32)) for k, v in rows.items()}
    for k in ("frame", "track_id", "cls"):
        out[k] = out[k].astype(np.int32)
    out.update(fps=fps, width=width, height=height, n_frames=n_frames, stride=stride, n_processed=n_done)
    return out


def one(job):
    video, dst = job
    a = ARGS
    if a.device == "cpu":
        import torch
        torch.set_num_threads(a.threads)
    start = time.perf_counter()
    try:
        arrays = detect(video, a)
    except Exception as e:                     # one broken file should not stop the rest
        return f"FAILED {video}: {e}", 0, 0.0
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.stem + ".part.npz")          # a stopped job leaves no half-written file
    np.savez_compressed(tmp, **arrays)
    os.replace(tmp, dst)
    secs = time.perf_counter() - start
    n = int(arrays["n_processed"])
    return (f"{video.name}: {len(np.unique(arrays['track_id']))} vehicle tracks, {n} frames in {secs:.0f} s "
            f"({n / max(secs, 1e-9):.1f} frames/s)"), n, secs


def _init(a):
    global ARGS
    ARGS = a


def main():
    global ARGS
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--videos", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--weights", default="yolo11m.pt")
    ap.add_argument("--imgsz", type=int, default=960)
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--sample-fps", type=float, default=5.0)
    ap.add_argument("--device", default=None, help="0 for the GPU, cpu for CPU")
    ap.add_argument("--workers", type=int, default=1, help="CPU only: videos processed side by side")
    ap.add_argument("--threads", type=int, default=2, help="CPU only: cores per worker")
    ap.add_argument("--only", help="file with video names (no extension) to process")
    ap.add_argument("--hours", type=float, default=0.0, help="stop starting new videos after this long")
    ap.add_argument("--shard", type=int, default=int(os.environ.get("SLURM_ARRAY_TASK_ID", 0)))
    ap.add_argument("--num-shards", type=int, default=int(os.environ.get("SLURM_ARRAY_TASK_COUNT", 1)))
    ARGS = ap.parse_args()
    root, out = pathlib.Path(ARGS.videos), pathlib.Path(ARGS.out)
    videos = list_videos(root)
    if ARGS.only:          # names as listed: MEVA names contain dots (....G423.r13), so no suffix is cut
        keep = {l.strip() for l in open(ARGS.only) if l.strip()}
        videos = [v for v in videos if v.stem in keep or v.name in keep]
    jobs = [(v, (out / (v.relative_to(root) if root.is_dir() else v.name)).with_suffix(".npz"))
            for v in videos[ARGS.shard::ARGS.num_shards]]
    todo = [j for j in jobs if not j[1].exists()]
    print(f"{len(jobs)} videos, {len(todo)} to do on {ARGS.device or 'default device'}", flush=True)
    start, frames, busy = time.perf_counter(), 0, 0.0

    def report(k, msg, n, s):
        nonlocal frames, busy
        frames, busy = frames + n, busy + s
        print(f"[{k + 1}/{len(todo)}] {msg}", flush=True)

    if ARGS.device == "cpu" and ARGS.workers > 1:
        with Pool(ARGS.workers, initializer=_init, initargs=(ARGS,)) as pool:
            for k, (msg, n, s) in enumerate(pool.imap_unordered(one, todo)):
                report(k, msg, n, s)
                if ARGS.hours and time.perf_counter() - start > ARGS.hours * 3600:
                    print(f"time budget of {ARGS.hours} h reached; the rest stays to do", flush=True)
                    pool.terminate()
                    break
    else:
        for k, job in enumerate(todo):
            if ARGS.hours and time.perf_counter() - start > ARGS.hours * 3600:
                print(f"time budget of {ARGS.hours} h reached; {len(todo) - k} videos stay to do", flush=True)
                break
            report(k, *one(job))
    el = time.perf_counter() - start
    print(f"TOTAL {frames} frames processed in {el / 60:.1f} min ({frames / max(el, 1e-9):.1f} frames/s overall)")


if __name__ == "__main__":
    main()
