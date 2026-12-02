"""Detector bake-off (28 Oct): which detector finds the most labelled people, and at what GPU cost.

  python scripts/detector_bakeoff.py --weights $WEIGHTS --mot $RAW/mot --behave $RAW/behave \
      --out $RUNS/det_bakeoff [--behave-every 8] [--mot-every 2] [--max-frames N]

Variants (people only, boxes down to confidence 0.1 kept):
  pose-960     yolo11m-pose, input 960 (what the pipeline uses today)
  pose-1280    yolo11m-pose, input 1280 (small people get 1.8x the pixels)
  pose-tiles   yolo11m-pose, input 960 on the full frame plus 2x2 overlapping tiles (SAHI-style)
  posex-960    yolo11x-pose, input 960 (bigger model)
  pose26-960   yolo26m-pose, input 960 (newer model)
  det-1280     yolo11m plain detector (no keypoints), input 1280: how many people a detector finds
  det-1280+crops  two steps: the det-1280 boxes, then yolo11m-pose on each box plus a 25% margin, input 320
Choose with --variants (default: all). Every variant sees the same frames: the 6 BEHAVE videos whose ground truth lines up (every 8th
frame) and MOT17-02/04/09, MOT20-01/02 (every 2nd frame). Scores: share of labelled people found
(IoU >= 0.5, one box per person) overall, by height and, on MOT, for people at least half visible;
"skeleton": found with a usable skeleton (at least 8 of 17 keypoints with confidence >= 0.3);
precision on MOT (share of boxes on a labelled person; boxes on distractors are ignored); GPU-hours
per million frames (model time only, decoding excluded; for det-1280+crops both steps). BEHAVE
labels only the actors, so it has no precision.
"""
import argparse
import itertools
import pathlib
import sys
import time

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from track_compare import SKIP, iou, load_mot_gt, load_viper_gt  # noqa: E402

VARIANTS = [  # name, weights file, input size, mode: full frame, 2x2 tiles, or pose on each detector box
    ("pose-960", "yolo11m-pose.pt", 960, "full"),
    ("pose-1280", "yolo11m-pose.pt", 1280, "full"),
    ("pose-tiles", "yolo11m-pose.pt", 960, "tiles"),
    ("posex-960", "yolo11x-pose.pt", 960, "full"),
    ("pose26-960", "yolo26m-pose.pt", 960, "full"),
    ("det-1280", "yolo11m.pt", 1280, "full"),
    ("det-1280+crops", "yolo11m.pt", 1280, "crops"),
]
CROP_POSE, CROP_SIZE, CROP_PAD = "yolo11m-pose.pt", 320, 0.25   # second step of det-1280+crops
KPT_CONF, MIN_KPTS = 0.3, 8                                     # a usable skeleton
CONF = 0.1
BINS = [("<50 px", 0, 50), ("50-100 px", 50, 100), ("100-200 px", 100, 200), (">=200 px", 200, 1e9)]
MOT_SEQS = ["MOT17/train/MOT17-02-FRCNN", "MOT17/train/MOT17-04-FRCNN", "MOT17/train/MOT17-09-FRCNN",
            "MOT20/train/MOT20-01", "MOT20/train/MOT20-02"]


# ---------------------------------------------------------------- frames
def mot_sources(root, every, cap):
    import cv2
    for seq in MOT_SEQS:
        d = pathlib.Path(root) / seq
        files = sorted((d / "img1").glob("*.jpg"))
        frames = list(range(0, len(files), every))[:cap or None]

        def read(files=files, frames=frames):                          # bound now, not at iteration time
            for f in frames:
                yield f, cv2.imread(str(files[f]))
        yield seq.split("/")[0], d.name, load_mot_gt(d), read()


def behave_sources(root, every, cap):
    import cv2
    for x in sorted(pathlib.Path(root).glob("*.xgtf")):
        stem = x.stem.rstrip("F")
        if "behave_" + stem in SKIP:
            continue
        video = cv2.VideoCapture(str(x.with_name(stem + ".avi")))

        def read(video=video):
            f = kept = 0
            while video.grab() and (not cap or kept < cap):
                if f % every == 0:
                    ok, img = video.retrieve()
                    if ok:
                        kept += 1
                        yield f, img
                f += 1
            video.release()
        yield "BEHAVE", "behave_" + stem, load_viper_gt(x, 10 ** 7), read()


# ---------------------------------------------------------------- detectors
def kconf(r):
    """Keypoint confidences (n, 17) of one result, or None for a plain detector."""
    k = getattr(r, "keypoints", None)
    return None if k is None or k.conf is None else k.conf.cpu().numpy()


def pose_on_crops(pose_model, img, boxes, device, batch=64):
    """Keypoint confidences for each detector box: the pose model on the box plus a margin, keeping the
    pose whose box overlaps the detector box most (IoU >= 0.3; otherwise no skeleton)."""
    h, w = img.shape[:2]
    kc = np.zeros((len(boxes), 17), np.float32)
    bw, bh = boxes[:, 2] - boxes[:, 0], boxes[:, 3] - boxes[:, 1]
    x0 = np.clip(boxes[:, 0] - CROP_PAD * bw, 0, w).astype(int)
    y0 = np.clip(boxes[:, 1] - CROP_PAD * bh, 0, h).astype(int)
    x1 = np.clip(boxes[:, 2] + CROP_PAD * bw, 0, w).astype(int)
    y1 = np.clip(boxes[:, 3] + CROP_PAD * bh, 0, h).astype(int)
    idx = np.flatnonzero((x1 - x0 >= 4) & (y1 - y0 >= 4))
    for k in range(0, len(idx), batch):
        part = idx[k:k + batch]
        res = pose_model.predict([img[y0[i]:y1[i], x0[i]:x1[i]] for i in part], imgsz=CROP_SIZE, conf=CONF,
                                 classes=[0], device=device, verbose=False)
        for i, r in zip(part, res):
            if r.keypoints is None or r.keypoints.conf is None or not len(r.boxes):
                continue
            pb = r.boxes.xyxy.cpu().numpy()
            pb[:, [0, 2]] += x0[i]
            pb[:, [1, 3]] += y0[i]
            o = iou(boxes[i:i + 1], pb)[0]
            j = int(np.argmax(o))
            if o[j] >= 0.3:
                kc[i] = r.keypoints.conf[j].cpu().numpy()
    return kc


def predict(model, img, imgsz, mode, device, pose_model=None):
    """Person boxes (x1 y1 x2 y2), scores and keypoint confidences (None without keypoints) for one frame.
    mode "tiles" adds 2x2 overlapping crops; "crops" runs pose_model on each box (two steps)."""
    import torch
    import torchvision
    kw = dict(imgsz=imgsz, conf=CONF, classes=[0], max_det=1000, device=device, verbose=False)
    r = model.predict(img, **kw)[0]
    b0, s0, k0 = r.boxes.xyxy.cpu().numpy(), r.boxes.conf.cpu().numpy(), kconf(r)
    if mode == "full":
        return b0, s0, k0
    if mode == "crops":
        return b0, s0, pose_on_crops(pose_model, img, b0, device)
    boxes, scores, kcs = [torch.from_numpy(b0)], [torch.from_numpy(s0)], [k0]
    h, w = img.shape[:2]
    tw, th = int(w * 0.6), int(h * 0.6)                                   # 2x2 tiles, 20% overlap
    spots = [(x, y) for y in (0, h - th) for x in (0, w - tw)]
    for (x, y), rt in zip(spots, model.predict([img[y:y + th, x:x + tw] for x, y in spots], **kw)):
        b, s, kc = rt.boxes.xyxy.cpu().clone(), rt.boxes.conf.cpu(), kconf(rt)
        cut = (((b[:, 0] < 2) & (x > 0)) | ((b[:, 1] < 2) & (y > 0)) |
               ((b[:, 2] > tw - 2) & (x + tw < w)) | ((b[:, 3] > th - 2) & (y + th < h)))
        b, s = b[~cut], s[~cut]                    # someone cut by an inner tile edge is found whole elsewhere
        b[:, [0, 2]] += x
        b[:, [1, 3]] += y
        boxes.append(b), scores.append(s), kcs.append(None if kc is None else kc[~cut.numpy()])
    b, s = torch.cat(boxes), torch.cat(scores)
    keep = torchvision.ops.nms(b, s, 0.6)                                 # the same person seen twice
    return b[keep].numpy(), s[keep].numpy(), None if k0 is None else np.concatenate(kcs)[keep.numpy()]


# ---------------------------------------------------------------- scoring
def match(gb, db):
    """Greedy one-to-one matching at IoU >= 0.5: which labelled boxes and detections matched, and the pairs."""
    gh, dh, pairs = np.zeros(len(gb), bool), np.zeros(len(db), bool), []
    if len(gb) and len(db):
        m = iou(gb, db)
        while True:
            i, j = np.unravel_index(np.argmax(m), m.shape)
            if m[i, j] < 0.5:
                break
            gh[i] = dh[j] = True
            pairs.append((i, j))
            m[i, :] = -1
            m[:, j] = -1
    return gh, dh, pairs


def score(gt, dets, thr):
    """dets: {frame: (boxes, scores, keypoint confidences or None)}. Per labelled box: found, and found with
    a usable skeleton; detection counts for precision."""
    frames = np.array(sorted(dets))
    sel = np.isin(gt["frame"], frames)
    g_frame, g_box = gt["frame"][sel], gt["box"][sel]
    found, skel = np.zeros(len(g_frame), bool), np.zeros(len(g_frame), bool)
    kpts = any(dets[f][2] is not None for f in frames)
    tp = fp = n_boxes = 0
    for f in frames:
        gi = np.flatnonzero(g_frame == f)
        b, s, kc = dets[f]
        b = b[s >= thr]
        usable = np.zeros(len(b), bool) if kc is None else (kc[s >= thr] >= KPT_CONF).sum(1) >= MIN_KPTS
        n_boxes += len(b)
        gh, dh, pairs = match(g_box[gi], b)
        found[gi] = gh
        for i, j in pairs:
            skel[gi[i]] = usable[j]
        rest = b[~dh]
        im = gt["ig_frame"] == f
        if len(rest) and im.any():                                       # boxes on distractors: ignored
            rest = rest[iou(rest, gt["ig_box"][im]).max(1) < 0.5]
        tp, fp = tp + int(dh.sum()), fp + len(rest)
    h = g_box[:, 3] - g_box[:, 1]
    vis = gt["vis"][sel] if "vis" in gt else None
    return dict(found=found, skel=skel, kpts=kpts, h=h, vis=vis, tp=tp, fp=fp, boxes=n_boxes, frames=len(frames))


def summarise(parts):
    found = np.concatenate([p["found"] for p in parts])
    skel = np.concatenate([p["skel"] for p in parts]) if parts[0]["kpts"] else np.full(len(found), np.nan)
    h = np.concatenate([p["h"] for p in parts])
    out = dict(found=found.mean(), skeleton=skel.mean(), n=len(found), frames=sum(p["frames"] for p in parts),
               boxes=sum(p["boxes"] for p in parts))
    for label, lo, hi in BINS:
        m = (h >= lo) & (h < hi)
        out[label] = found[m].mean() if m.sum() >= 50 else np.nan
        out["skeleton " + label] = skel[m].mean() if m.sum() >= 50 else np.nan
    if parts[0]["vis"] is not None:
        v = np.concatenate([p["vis"] for p in parts])
        out["visible"] = found[v >= 0.5].mean()
        out["skeleton visible"] = skel[v >= 0.5].mean()
        tp, fp = sum(p["tp"] for p in parts), sum(p["fp"] for p in parts)
        out["precision"] = tp / max(tp + fp, 1)
    return out


def pct(x):
    return "-" if x is None or np.isnan(x) else f"{100 * x:.0f}%"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--weights", required=True)
    ap.add_argument("--mot", required=True)
    ap.add_argument("--behave", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--behave-every", type=int, default=8)
    ap.add_argument("--mot-every", type=int, default=2)
    ap.add_argument("--max-frames", type=int, default=0, help="per sequence, for a quick test")
    ap.add_argument("--device", default="0")
    ap.add_argument("--variants", nargs="+", default=[v[0] for v in VARIANTS], choices=[v[0] for v in VARIANTS])
    a = ap.parse_args()
    from ultralytics import YOLO
    out = pathlib.Path(a.out)
    (out / "dets").mkdir(parents=True, exist_ok=True)

    blank = np.zeros((480, 640, 3), np.uint8)
    variants, models, crop_pose = [], {}, None                            # one model object per variant
    for vname, wf, imgsz, mode in (v for v in VARIANTS if v[0] in a.variants):
        try:
            models[vname] = YOLO(str(pathlib.Path(a.weights) / wf))
            if mode == "crops" and crop_pose is None:
                crop_pose = YOLO(str(pathlib.Path(a.weights) / CROP_POSE))
                crop_pose.predict(blank, imgsz=CROP_SIZE, device=a.device, verbose=False)
            predict(models[vname], blank, imgsz, mode, a.device, crop_pose)  # warm-up: not timed
            variants.append((vname, wf, imgsz, mode))
        except Exception as e:                                            # a missing model must not stop the rest
            print(f"skipping {vname}: {e!r}", flush=True)

    secs = {(v[0], k): 0.0 for v in variants for k in ("BEHAVE", "MOT")}
    nfr = {"BEHAVE": 0, "MOT": 0}
    results = {}                                                          # (variant, dataset) -> parts per thr
    sources = itertools.chain(behave_sources(a.behave, a.behave_every, a.max_frames),
                              mot_sources(a.mot, a.mot_every, a.max_frames))
    for ds, name, gt, frames in sources:
        kind = "BEHAVE" if ds == "BEHAVE" else "MOT"
        dets = {v[0]: {} for v in variants}
        t_seq = time.time()
        for f, img in frames:
            nfr[kind] += 1
            for vname, wf, imgsz, mode in variants:
                t0 = time.perf_counter()
                dets[vname][f] = predict(models[vname], img, imgsz, mode, a.device, crop_pose)
                secs[(vname, kind)] += time.perf_counter() - t0
        for vname in dets:
            d = dets[vname]
            fr = np.array(sorted(d), np.int32)
            kc = {} if d[fr[0]][2] is None else dict(kpt_conf=np.concatenate([d[f][2] for f in fr]).reshape(-1, 17))
            np.savez_compressed(out / "dets" / f"{vname}__{name}.npz", frame=np.repeat(fr, [len(d[f][1]) for f in fr]),
                                box=np.concatenate([d[f][0] for f in fr]).reshape(-1, 4),
                                conf=np.concatenate([d[f][1] for f in fr]), **kc)
            for thr in (0.1, 0.25):
                results.setdefault((vname, ds, thr), []).append(score(gt, d, thr))
        print(f"{name}: {len(dets[variants[0][0]])} frames, {time.time() - t_seq:.0f} s", flush=True)

    lines = [f"Detector bake-off ({time.strftime('%Y-%m-%d %H:%M')}): BEHAVE every {a.behave_every}th frame "
             f"({nfr['BEHAVE']} frames, 640x480), MOT every {a.mot_every}nd frame ({nfr['MOT']} frames, mostly 1080p).",
             "found: labelled people with a box at IoU >= 0.5. skeleton: found with a usable skeleton (at least "
             f"{MIN_KPTS} of 17 keypoints with confidence >= {KPT_CONF}). visible: people at least half visible. precision: "
             "share of boxes on a labelled person (MOT only; boxes on distractors ignored). GPU-h: model time per "
             "million frames on one 24 GB slice, decoding excluded.", ""]
    for thr in (0.1, 0.25):
        lines += [f"Boxes with confidence >= {thr}:", "",
                  "| variant | GPU-h per 1M frames (BEHAVE / MOT) | BEHAVE found | BEHAVE skeleton | BEHAVE 50-100 px | "
                  "MOT17 found | MOT17 skeleton | MOT17 visible | MOT17 precision | MOT20 found | MOT20 skeleton | "
                  "MOT20 visible | MOT20 precision |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for vname, *_ in variants:
            gh = [secs[(vname, k)] / max(nfr[k], 1) * 1e6 / 3600 for k in ("BEHAVE", "MOT")]
            b, m17, m20 = (summarise(results[(vname, ds, thr)]) for ds in ("BEHAVE", "MOT17", "MOT20"))
            lines.append(f"| {vname} | {gh[0]:.1f} / {gh[1]:.1f} | {pct(b['found'])} | {pct(b['skeleton'])} | "
                         f"{pct(b['50-100 px'])} | {pct(m17['found'])} | {pct(m17['skeleton'])} | {pct(m17['visible'])} | "
                         f"{pct(m17['precision'])} | {pct(m20['found'])} | {pct(m20['skeleton'])} | {pct(m20['visible'])} | "
                         f"{pct(m20['precision'])} |")
        lines.append("")
    lines += ["Found by person height (confidence >= 0.1):", "",
              "| dataset | variant | " + " | ".join(b[0] for b in BINS) + " |", "|---|---|" + "---|" * len(BINS)]
    for ds in ("BEHAVE", "MOT17", "MOT20"):
        for vname, *_ in variants:
            s = summarise(results[(vname, ds, 0.1)])
            lines.append(f"| {ds} | {vname} | " + " | ".join(pct(s[b[0]]) for b in BINS) + " |")
    lines += ["", "Found with a usable skeleton, by person height (confidence >= 0.1):", "",
              "| dataset | variant | " + " | ".join(b[0] for b in BINS) + " |", "|---|---|" + "---|" * len(BINS)]
    for ds in ("BEHAVE", "MOT17", "MOT20"):
        for vname, *_ in variants:
            s = summarise(results[(vname, ds, 0.1)])
            lines.append(f"| {ds} | {vname} | " + " | ".join(pct(s["skeleton " + b[0]]) for b in BINS) + " |")
    text = "\n".join(lines)
    print(text)
    (out / "results.md").write_text(text + "\n")


if __name__ == "__main__":
    main()
