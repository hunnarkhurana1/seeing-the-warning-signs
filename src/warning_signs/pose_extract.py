"""Stages 1+2: detect, track and estimate pose for every person in a video.

One YOLO-pose model does detection + 17 keypoints; ByteTrack links people across frames.
Only numbers are saved -- no pixels, no faces.

Output: one .npz per video with one row per (frame, person):
  frame     (N,)       int    frame index in the original video
  track_id  (N,)       int    tracker ID, stable while the person stays visible (-1 with --tracker none)
  box       (N, 4)     float  x1, y1, x2, y2 in pixels
  box_conf  (N,)       float
  kpt       (N, 17, 2) float  keypoint x, y in pixels (COCO-17 order)
  kpt_conf  (N, 17)    float
  fps, width, height, n_frames   scalars
  stride, n_processed            frame step, and how many frames were processed
  skipped_empty                  1 if --skip-empty saw nobody and the video was not processed

--tracker none keeps every box without tracking; scripts/track_poses.py then tracks on CPU, so the
tracker can change later without spending GPU time again. --skip-empty S first looks at one frame
every S seconds and skips videos where nobody is seen (MEVA has hours of empty scenes).

Re-detection for clips where nobody could be paired (item 5, 13 Nov; needs --tracker none):
  --enhance   brighten each frame first: contrast-limited histogram equalisation (CLAHE) of the
              brightness, plus a gamma lift when the frame is dark (night footage)
  --tiles     also look at 4 overlapping quarter-size tiles (60% of the width and height each) at
              --tile-imgsz, so small, distant people are seen larger; boxes cut by an inner tile edge
              are dropped (the whole person is found elsewhere) and duplicates removed (NMS, IoU 0.6).
              Costs about 3-5x the GPU time of the plain pass (detector bake-off, 28 Oct).
  --only FILE only the videos named in FILE (file names without extension, or relative paths)

Run on the HPC, not a laptop:
  python -m warning_signs.pose_extract --videos $RAW/bus_violence --out $POSES/bus_violence
Split across a Slurm array with --shard / --num-shards (see hpc/extract_pose.sbatch).
"""
import argparse
import pathlib
import sys
import time

import numpy as np

VIDEO_EXTS = {".mp4", ".avi", ".mkv", ".mov", ".mpg", ".mpeg", ".webm"}


def video_meta(path):
    import cv2

    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    return float(fps), width, height, n_frames


def anyone_there(model, video, fps, n_frames, every_s, imgsz, device, conf=0.25, batch=8):
    """Look at one frame every `every_s` seconds: is anyone there (a box >= conf, enough to start a
    track)? Stops at the first person found, so busy videos cost a frame or two."""
    import cv2

    cap = cv2.VideoCapture(str(video))
    step = max(1, int(round(every_s * fps)))
    imgs, n_read = [], 0
    try:
        for f in range(0, max(n_frames, 1), step):
            cap.set(cv2.CAP_PROP_POS_FRAMES, f)
            ok, img = cap.read()
            if ok:
                imgs.append(img)
                n_read += 1
            if imgs and (len(imgs) == batch or f + step >= n_frames):
                rs = model.predict(imgs, classes=[0], conf=conf, imgsz=imgsz, device=device, verbose=False)
                if any(r.boxes is not None and len(r.boxes) for r in rs):
                    return True
                imgs = []
    finally:
        cap.release()
    return n_read == 0          # nothing readable this way: let the full pass decide


_MODELS = {}


def enhance_frame(img, dark=90.0):
    """CLAHE on the brightness channel; a gamma lift as well when the frame is dark."""
    import cv2

    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    light = lab[..., 0]
    mean = float(light.mean())
    lab[..., 0] = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(light)
    out = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    if mean < dark:
        lut = (np.linspace(0, 1, 256) ** 0.6 * 255).astype(np.uint8)
        out = cv2.LUT(out, lut)
    return out


def detect_frame(model, img, imgsz, conf, device, tiles=False, tile_imgsz=960):
    """Boxes, scores, keypoints (n, 17, 2) and keypoint confidences of one frame, full frame plus tiles."""
    import torch
    import torchvision

    kw = dict(classes=[0], conf=conf, device=device, verbose=False, max_det=1000)
    parts = []

    def take(r, x=0, y=0, cut=None):
        if r.boxes is None or not len(r.boxes):
            return
        b = r.boxes.xyxy.cpu().numpy().astype(np.float32)
        s = r.boxes.conf.cpu().numpy().astype(np.float32)
        k = r.keypoints.xy.cpu().numpy().astype(np.float32)
        kc = r.keypoints.conf.cpu().numpy().astype(np.float32) if r.keypoints.conf is not None \
            else np.ones((len(b), 17), np.float32)
        if cut is not None:
            tw, th, w, h = cut
            drop = (((b[:, 0] < 2) & (x > 0)) | ((b[:, 1] < 2) & (y > 0)) |
                    ((b[:, 2] > tw - 2) & (x + tw < w)) | ((b[:, 3] > th - 2) & (y + th < h)))
            b, s, k, kc = b[~drop], s[~drop], k[~drop], kc[~drop]
        b[:, [0, 2]] += x
        b[:, [1, 3]] += y
        k[..., 0] += x
        k[..., 1] += y
        parts.append((b, s, k, kc))

    take(model.predict(img, imgsz=imgsz, **kw)[0])
    if tiles:
        h, w = img.shape[:2]
        tw, th = int(w * 0.6), int(h * 0.6)
        spots = [(x, y) for y in (0, h - th) for x in (0, w - tw)]
        for (x, y), r in zip(spots, model.predict([img[y:y + th, x:x + tw] for x, y in spots],
                                                  imgsz=tile_imgsz, **kw)):
            take(r, x, y, (tw, th, w, h))
    if not parts:
        return None
    b, s, k, kc = (np.concatenate(z) for z in zip(*parts))
    if tiles and len(b) > 1:
        keep = torchvision.ops.nms(torch.from_numpy(b), torch.from_numpy(s), 0.6).numpy()
        b, s, k, kc = b[keep], s[keep], k[keep], kc[keep]
    return b, s, k, kc


def extract_frames(model, video, stride, imgsz, conf, device, enhance, tiles, tile_imgsz, rows):
    """Frame-by-frame pass (for --enhance / --tiles): returns the number of frames processed."""
    import cv2

    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise RuntimeError("cannot open video")
    i, n_done = 0, 0
    while True:
        if i % stride:
            if not cap.grab():
                break
            i += 1
            continue
        ok, img = cap.read()
        if not ok:
            break
        n_done += 1
        if enhance:
            img = enhance_frame(img)
        found = detect_frame(model, img, imgsz, conf, device, tiles, tile_imgsz)
        if found is not None:
            b, s, k, kc = found
            rows["frame"].append(np.full(len(b), i, np.int32))
            rows["track_id"].append(np.full(len(b), -1, np.int32))
            rows["box"].append(b)
            rows["box_conf"].append(s)
            rows["kpt"].append(k)
            rows["kpt_conf"].append(kc)
        i += 1
    cap.release()
    return n_done


def extract(video, weights="yolo11m-pose.pt", tracker="bytetrack.yaml",
            stride=1, imgsz=960, conf=0.25, device=None, skip_empty=0.0,
            enhance=False, tiles=False, tile_imgsz=960):
    """Return a dict of arrays for one video (see module docstring)."""
    from ultralytics import YOLO

    track = tracker != "none"
    if (enhance or tiles) and track:
        raise ValueError("--enhance / --tiles need --tracker none (track afterwards with track_poses.py)")
    # A fresh model per tracked video so the tracker state never leaks between videos. Without
    # tracking there is no state, so one model serves every video (1,400 short Bus Violence clips).
    if track or weights not in _MODELS:
        _MODELS[weights] = YOLO(weights)
    model = _MODELS[weights]
    fps, width, height, n_frames = video_meta(video)

    rows = {"frame": [], "track_id": [], "box": [], "box_conf": [], "kpt": [], "kpt_conf": []}
    n_done, skipped = 0, int(bool(skip_empty) and not anyone_there(
        model, video, fps, n_frames, skip_empty, imgsz, device))
    if not skipped and (enhance or tiles):
        n_done = extract_frames(model, video, stride, imgsz, conf, device, enhance, tiles, tile_imgsz, rows)
    elif not skipped:
        kw = dict(source=str(video), stream=True, classes=[0], conf=conf, imgsz=imgsz,
                  vid_stride=stride, device=device, verbose=False)
        results = model.track(persist=True, tracker=tracker, **kw) if track else model.predict(**kw)
        for i, r in enumerate(results):
            n_done = i + 1
            if r.boxes is None or len(r.boxes) == 0 or (track and r.boxes.id is None):
                continue
            n = len(r.boxes)
            rows["frame"].append(np.full(n, i * stride, dtype=np.int32))
            rows["track_id"].append(r.boxes.id.int().cpu().numpy() if track
                                    else np.full(n, -1, dtype=np.int32))
            rows["box"].append(r.boxes.xyxy.cpu().numpy().astype(np.float32))
            rows["box_conf"].append(r.boxes.conf.cpu().numpy().astype(np.float32))
            rows["kpt"].append(r.keypoints.xy.cpu().numpy().astype(np.float32))
            kc = r.keypoints.conf
            rows["kpt_conf"].append(
                kc.cpu().numpy().astype(np.float32) if kc is not None
                else np.ones((n, 17), dtype=np.float32))

    empty = {"frame": (0,), "track_id": (0,), "box": (0, 4), "box_conf": (0,),
             "kpt": (0, 17, 2), "kpt_conf": (0, 17)}
    out = {k: (np.concatenate(v) if v else np.zeros(empty[k], dtype=np.float32))
           for k, v in rows.items()}
    out["frame"] = out["frame"].astype(np.int32)
    out["track_id"] = out["track_id"].astype(np.int32)
    out.update(fps=fps, width=width, height=height, n_frames=n_frames, stride=stride,
               n_processed=n_done, skipped_empty=skipped)
    return out


def list_videos(root):
    root = pathlib.Path(root)
    if root.is_file():
        return [root]
    return sorted(p for p in root.rglob("*") if p.suffix.lower() in VIDEO_EXTS)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--videos", required=True, help="video file or folder (searched recursively)")
    ap.add_argument("--out", required=True, help="output folder for .npz files")
    ap.add_argument("--weights", default="yolo11m-pose.pt")
    ap.add_argument("--tracker", default="bytetrack.yaml", help='"none": keep every box, track later on CPU')
    ap.add_argument("--stride", type=int, default=1, help="process every k-th frame")
    ap.add_argument("--imgsz", type=int, default=960, help="larger helps small, distant people")
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--device", default=None)
    ap.add_argument("--skip-empty", type=float, default=0.0,
                    help="look at one frame every S seconds first; skip the video if nobody is seen")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--num-shards", type=int, default=1)
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--enhance", action="store_true", help="brighten frames first (CLAHE, gamma when dark)")
    ap.add_argument("--tiles", action="store_true", help="also detect on 4 overlapping tiles")
    ap.add_argument("--tile-imgsz", type=int, default=960)
    ap.add_argument("--only", help="only these videos: names without extension or relative paths, one per line")
    args = ap.parse_args(argv)

    root = pathlib.Path(args.videos)
    out_root = pathlib.Path(args.out)
    videos = list_videos(root)
    if args.only:
        names = [l.strip() for l in open(args.only) if l.strip()]
        rels = {str(pathlib.Path(n).with_suffix("")) for n in names}
        stems = {pathlib.Path(n).stem for n in names if "/" not in n}
        videos = [v for v in videos if (root.is_dir() and str(v.relative_to(root).with_suffix("")) in rels)
                  or v.stem in stems]
    videos = videos[args.shard::args.num_shards]
    print(f"shard {args.shard}/{args.num_shards}: {len(videos)} videos", flush=True)

    total_frames, total_s = 0, 0.0
    for k, video in enumerate(videos):
        rel = video.relative_to(root) if root.is_dir() else pathlib.Path(video.name)
        dst = (out_root / rel).with_suffix(".npz")
        if dst.exists() and not args.overwrite:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        start = time.perf_counter()
        try:
            arrays = extract(video, args.weights, args.tracker, args.stride,
                             args.imgsz, args.conf, args.device, args.skip_empty,
                             args.enhance, args.tiles, args.tile_imgsz)
        except Exception as e:  # keep going; one broken file shouldn't kill the job
            print(f"FAILED {video}: {e}", file=sys.stderr, flush=True)
            continue
        tmp = dst.with_name(dst.stem + ".part.npz")         # a job stopped mid-write leaves no broken file
        np.savez_compressed(tmp, **arrays)
        tmp.replace(dst)
        secs = time.perf_counter() - start
        done = arrays["n_processed"]                       # frames actually processed
        total_frames, total_s = total_frames + done, total_s + secs
        if arrays["skipped_empty"]:
            print(f"[{k + 1}/{len(videos)}] {rel}: nobody seen, skipped ({secs:.1f} s)", flush=True)
            continue
        tracks = "untracked" if args.tracker == "none" else f"{len(np.unique(arrays['track_id']))} tracks"
        print(f"[{k + 1}/{len(videos)}] {rel}: {len(arrays['frame'])} person-frames, "
              f"{tracks}, {done} frames in {secs:.1f} s "
              f"({done / max(secs, 1e-9):.1f} fps)", flush=True)
    if total_s:   # the number that sets the GPU budget (docs/plan_to_december.md)
        print(f"TOTAL {total_frames} frames in {total_s / 60:.1f} min = "
              f"{total_frames / total_s:.1f} frames/s, "
              f"{total_s / 3600 / max(total_frames, 1) * 1e6:.2f} GPU-hours per million frames",
              flush=True)


if __name__ == "__main__":
    main()
