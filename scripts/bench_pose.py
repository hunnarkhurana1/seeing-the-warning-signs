"""Measure pose-extraction speed on one GPU slice before running big datasets.

On the first --frames frames of each video it times:
  decode      OpenCV decoding alone (CPU), to see whether decoding is the bottleneck
  pose+track  YOLO-pose + ByteTrack for every weights x image-size combination
and prints frames per second and the GPU-hours one million frames would cost.

  sbatch --time=01:00:00 hpc/run.sbatch python scripts/bench_pose.py \
      --videos <one 1080p file> <one 720p file> \
      --weights $WEIGHTS/yolo11m-pose.pt $WEIGHTS/yolo26m-pose.pt --imgsz 640 960
"""
import argparse
import pathlib
import time


def decode_speed(video, max_frames):
    import cv2

    cap = cv2.VideoCapture(str(video))
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    n, start = 0, time.perf_counter()
    while n < max_frames:
        ok, _ = cap.read()
        if not ok:
            break
        n += 1
    cap.release()
    return n, time.perf_counter() - start, f"{w}x{h}"


def pose_speed(video, weights, imgsz, max_frames, warmup=20, device=None,
               tracker="bytetrack.yaml"):
    """Frames/s after `warmup` frames (model loading and CUDA start-up are excluded)."""
    from ultralytics import YOLO

    model = YOLO(weights)
    n, start, persons = 0, None, 0
    for r in model.track(source=str(video), stream=True, persist=True, tracker=tracker,
                         classes=[0], imgsz=imgsz, device=device, verbose=False):
        n += 1
        if n == warmup:
            start = time.perf_counter()
        elif n > warmup and r.boxes is not None:
            persons += len(r.boxes)
        if n >= max_frames:
            break
    if start is None:
        return 0, float("nan"), 0.0
    timed = n - warmup
    return timed, time.perf_counter() - start, persons / max(timed, 1)


def gpu_memory_gb():
    try:
        import torch
        return torch.cuda.max_memory_allocated() / 1e9 if torch.cuda.is_available() else 0.0
    except ImportError:
        return 0.0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--videos", nargs="+", required=True)
    ap.add_argument("--weights", nargs="+", required=True)
    ap.add_argument("--imgsz", nargs="+", type=int, default=[960])
    ap.add_argument("--frames", type=int, default=600, help="frames timed per video and setting")
    ap.add_argument("--device", default=None)
    args = ap.parse_args()

    print("video | setting | frames | seconds | frames/s | GPU-h per 1M frames | people/frame")
    for v in args.videos:
        name = pathlib.Path(v).name
        n, secs, size = decode_speed(v, args.frames)
        print(f"{name} | decode only ({size}) | {n} | {secs:.1f} | {n / max(secs, 1e-9):.0f} | - | -",
              flush=True)
        for w in args.weights:
            for sz in args.imgsz:
                n, secs, ppl = pose_speed(v, w, sz, args.frames, device=args.device)
                fps = n / secs if secs and secs == secs else float("nan")
                cost = 1e6 / fps / 3600 if fps == fps and fps > 0 else float("nan")
                print(f"{name} | {pathlib.Path(w).stem} @ {sz} | {n} | {secs:.1f} | {fps:.1f} | "
                      f"{cost:.2f} | {ppl:.1f}", flush=True)
    print(f"peak GPU memory: {gpu_memory_gb():.1f} GB")


if __name__ == "__main__":
    main()
