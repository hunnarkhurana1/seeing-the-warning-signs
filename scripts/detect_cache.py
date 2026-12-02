"""Run the pose model once per sequence and save every detection (no tracking), so many trackers
can be compared on exactly the same detections (scripts/track_compare.py).

  python scripts/detect_cache.py --weights $WEIGHTS/yolo11m-pose.pt --out $RUNS/track_cmp/dets --embed \
      $RAW/mot/MOT20/train/MOT20-01 $RAW/behave/1-11200.avi

A source is a MOT-style folder (img1/ frames + seqinfo.ini) or a video file. Saved per sequence
(<name>.npz): frame (0-based), box (x1 y1 x2 y2), conf, kpt (17 x 2), kpt_conf, plus fps, width,
height, n_frames (frames actually read). Detections down to confidence 0.1 are kept, so trackers that
use low-confidence boxes (ByteTrack's second matching step) can be tested; a stricter tracker simply
filters. With --embed, each box also gets a 512-number appearance vector (float16) from BoxMOT's
OSNet ReID model (weights in ./models/), so appearance-based trackers can later run on CPU without
the images. --device cpu --max-frames 5 makes a quick test run.
"""
import argparse
import configparser
import pathlib
import time

import numpy as np


def describe(src):
    src = pathlib.Path(src)
    if src.is_dir():
        ini = configparser.ConfigParser()
        ini.read(src / "seqinfo.ini")
        s = ini["Sequence"]
        return dict(name=src.name, source=str(src / s.get("imDir", "img1")), fps=float(s["frameRate"]),
                    width=int(s["imWidth"]), height=int(s["imHeight"]))
    import cv2
    cap = cv2.VideoCapture(str(src))
    meta = dict(name=f"{src.parent.name}_{src.stem}", source=str(src), fps=cap.get(cv2.CAP_PROP_FPS) or 25.0,
                width=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), height=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    cap.release()
    return meta


def main():
    from ultralytics import YOLO
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sources", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--weights", required=True)
    ap.add_argument("--imgsz", type=int, default=960)
    ap.add_argument("--conf", type=float, default=0.1)
    ap.add_argument("--device", default="0", help="GPU index, or cpu")
    ap.add_argument("--max-frames", type=int, default=0, help="stop each sequence after this many frames (0 = all)")
    ap.add_argument("--embed", action="store_true",
                    help="add a BoxMOT OSNet appearance vector per box (weights in ./models/)")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    model = YOLO(a.weights)
    enc = None
    if a.embed:                                    # BoxMOT 26: encoder looks for ./models/osnet_x0_25_msmt17.pt
        import torch
        import boxmot.structures as S
        from boxmot.reid import ReIDConfig, create_reid_encoder
        enc = create_reid_encoder(ReIDConfig(model="osnet-x0-25-msmt17", allow_download=False,
                                             device="cpu" if a.device == "cpu" else f"cuda:{a.device}"))
    for src in a.sources:
        meta = describe(src)
        rows = {k: [] for k in ("frame", "box", "conf", "kpt", "kpt_conf", "emb")}
        t0, n_read = time.time(), 0
        for i, r in enumerate(model.predict(meta["source"], stream=True, conf=a.conf, imgsz=a.imgsz, max_det=1000,
                                            classes=[0], device=a.device, verbose=False)):
            if a.max_frames and i == a.max_frames:
                break
            n_read = i + 1
            n = len(r.boxes)
            if n == 0:
                continue
            box = r.boxes.xyxy.cpu().numpy().astype(np.float32)
            conf = r.boxes.conf.cpu().numpy().astype(np.float32)          # copies: BoxMOT wants contiguous arrays
            rows["frame"].append(np.full(n, i, np.int32))
            rows["box"].append(box)
            rows["conf"].append(conf)
            rows["kpt"].append(r.keypoints.xy.cpu().numpy().astype(np.float32))
            kc = r.keypoints.conf
            rows["kpt_conf"].append(kc.cpu().numpy().astype(np.float32) if kc is not None
                                    else np.ones((n, 17), np.float32))
            if enc is not None:
                img = torch.from_numpy(np.ascontiguousarray(r.orig_img[:, :, ::-1])).permute(2, 0, 1)  # BGR -> RGB
                det = S.Detections(geometry=S.Boxes(torch.from_numpy(box)), scores=torch.from_numpy(conf),
                                   class_ids=torch.zeros(n, dtype=torch.long), sample_id=str(i))
                e = enc.encode([S.Frame(image=img.contiguous(), sample_id=str(i))], [det])[0]
                rows["emb"].append(e.float().cpu().numpy().astype(np.float16))
        empty = {"frame": (0,), "box": (0, 4), "conf": (0,), "kpt": (0, 17, 2), "kpt_conf": (0, 17), "emb": (0, 512)}
        arrays = {k: np.concatenate(v) if v else np.zeros(empty[k], np.float16 if k == "emb" else np.float32)
                  for k, v in rows.items() if v or k != "emb" or enc is not None}
        arrays["frame"] = arrays["frame"].astype(np.int32)
        arrays.update(fps=meta["fps"], width=meta["width"], height=meta["height"], n_frames=n_read)
        np.savez_compressed(out / f"{meta['name']}.npz", **arrays)
        print(f"{meta['name']}: {n_read} frames, {len(arrays['frame'])} detections, {time.time() - t0:.0f} s",
              flush=True)


if __name__ == "__main__":
    main()
