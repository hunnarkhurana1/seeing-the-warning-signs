"""Compare trackers (and stitching) on the same cached detections, scored against human ground truth.

  python scripts/track_compare.py --dets $RUNS/track_cmp/dets --mot $RAW/mot --behave $RAW/behave \
      --out $RUNS/track_cmp/results.md --jobs 4 [--only NAME ...] [--strides 1 2]

Detections come from scripts/detect_cache.py (one .npz per sequence). Ground truth: MOT17/MOT20
gt/gt.txt (pedestrians, class 1, consider-flag 1; tracker boxes on static people, people on
vehicles, distractors or reflections are dropped, as in the official MOT evaluation) and BEHAVE's
ViPER .xgtf files. Each setting runs on every frame and on every 2nd frame (as our long-footage
pose runs do), with and without stitching (src/warning_signs/tracking.py). Scores per dataset with
py-motmetrics: IDF1 (how consistently each person keeps one ID), MOTA, ID switches, how many tracker
IDs each real person was split into, and tracking speed (frames per second on one CPU core).
"""
import argparse
import multiprocessing
import os
import pathlib
import re
import time
import xml.etree.ElementTree as ET
from types import SimpleNamespace

import numpy as np

import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.tracking import stitch  # noqa: E402

HIGH, LOW = 0.25, 0.1          # first-pass and new-track threshold; floor for low-box second passes

# conf: boxes below it never reach the tracker. buffer: frames a lost track is kept (as pose_extract.py
# does: Ultralytics' bytetrack.yaml, 30 tracker updates); memory: the same in seconds. The first row is
# the pose pipeline today. Every other tracker gets the tuned operating point (HIGH/LOW, 4 s), so the
# differences come from the method, not its settings. Camera-motion compensation is off: fixed cameras.
CONFIGS = [
    dict(name="ByteTrack, current settings", kind="ul-bytetrack", conf=HIGH, buffer=30),
    dict(name="ByteTrack, low boxes only", kind="ul-bytetrack", conf=LOW, buffer=30),
    dict(name="ByteTrack, 4 s memory only", kind="ul-bytetrack", conf=HIGH, memory=4.0),
    dict(name="ByteTrack, tuned (both)", kind="ul-bytetrack", conf=LOW, memory=4.0),
    dict(name="OC-SORT", kind="ocsort", conf=LOW, memory=4.0),
    dict(name="BoT-SORT, motion only", kind="botsort", conf=LOW, memory=4.0),
    dict(name="BoT-SORT + appearance", kind="botsort", conf=LOW, memory=4.0, reid=True),
    dict(name="Deep OC-SORT (appearance)", kind="deepocsort", conf=HIGH, memory=4.0, reid=True),
    dict(name="StrongSORT (appearance)", kind="strongsort", conf=HIGH, memory=4.0, reid=True),
]
METRICS = ["idtp", "num_objects", "num_predictions", "num_misses", "num_false_positives", "num_switches"]
# BEHAVE's 1-11200.xgtf (the only ground-truth file without the F suffix) drifts against its video: for
# moving people the boxes match best 15 frames early at the start and 60 frames early by frame 8,000
# (checked 28 Oct). The six F files line up at offset 0. So that sequence is left out.
SKIP = {"behave_1-11200"}


# ---------------------------------------------------------------- data
def load_mot_gt(seq_dir):
    """MOT gt.txt rows: frame (from 1), id, x, y, w, h, consider flag, class, visibility."""
    g = np.loadtxt(pathlib.Path(seq_dir) / "gt" / "gt.txt", delimiter=",", ndmin=2)
    frame, gid, box = g[:, 0].astype(int) - 1, g[:, 1].astype(int), g[:, 2:6].copy()
    box[:, 2:] += box[:, :2]                                              # x y w h -> x1 y1 x2 y2
    valid = (g[:, 6] == 1) & (g[:, 7] == 1)
    distractors = [2, 7, 8, 12] + ([6] if "MOT20" in str(seq_dir) else [])
    ignore = np.isin(g[:, 7].astype(int), distractors)
    return dict(frame=frame[valid], id=gid[valid], box=box[valid], vis=g[valid, 8],
                ig_frame=frame[ignore], ig_box=box[ignore])


def load_viper_gt(xgtf, n_frames):
    """BEHAVE ground truth: ViPER XML with one object per person and bbox values per frame span."""
    root = ET.parse(xgtf).getroot()
    rows = []
    for obj in root.iter():
        if not obj.tag.endswith("object"):
            continue
        oid = int(obj.get("id", -1))
        for attr in obj:
            if not attr.tag.endswith("attribute"):
                continue
            for bb in attr:
                if not bb.tag.endswith("bbox"):
                    continue
                x, y = float(bb.get("x")), float(bb.get("y"))
                w, h = float(bb.get("width")), float(bb.get("height"))
                for span in bb.get("framespan", "").split():
                    a, b = (int(v) for v in span.split(":"))
                    for f in range(a, b + 1):
                        rows.append((f, oid, x, y, x + w, y + h))
    g = np.array(rows, float).reshape(-1, 6)
    frame = g[:, 0].astype(int)
    m = re.match(r"(\d+)-(\d+)", pathlib.Path(xgtf).stem)
    if m and len(frame) and frame.min() >= int(m.group(1)) > 1:               # spans in whole-sequence numbers
        frame = frame - int(m.group(1))
    else:
        frame = frame - 1                                                     # ViPER frames start at 1
    keep = (frame >= 0) & (frame < n_frames)
    return dict(frame=frame[keep], id=g[keep, 1].astype(int), box=g[keep, 2:6],
                ig_frame=np.zeros(0, int), ig_box=np.zeros((0, 4)))


def load_gt(src, n_frames):
    kind, path = src
    if kind == "viper":
        return load_viper_gt(path, n_frames)
    g = load_mot_gt(path)
    k, i = g["frame"] < n_frames, g["ig_frame"] < n_frames
    return dict(frame=g["frame"][k], id=g["id"][k], box=g["box"][k], vis=g["vis"][k],
                ig_frame=g["ig_frame"][i], ig_box=g["ig_box"][i])


def load_dets(path, reid):
    z = np.load(path)
    return {k: z[k] for k in ("frame", "box", "conf", "fps", "width", "height", "n_frames") + (("emb",) if reid else ())}


def group(frame, n):
    """Row indices for each frame 0..n-1, from one sort (a scan per frame is far too slow on BEHAVE)."""
    order = np.argsort(frame, kind="stable")
    cuts = np.searchsorted(frame[order], np.arange(n + 1))
    return [order[cuts[i]:cuts[i + 1]] for i in range(n)]


# ---------------------------------------------------------------- trackers
class _Dets:
    """Minimal stand-in for Ultralytics' Boxes: boolean indexing plus conf/xywh/cls."""

    def __init__(self, xyxy, conf):
        self.xyxy, self.conf = xyxy, conf
        self.xywh = np.c_[(xyxy[:, :2] + xyxy[:, 2:]) / 2, xyxy[:, 2:] - xyxy[:, :2]]
        self.cls = np.zeros(len(conf))

    def __getitem__(self, m):
        return _Dets(self.xyxy[m], self.conf[m])

    def __len__(self):
        return len(self.conf)


class ULByte:
    """The Ultralytics ByteTrack our pose extraction uses, run on cached detections."""

    def __init__(self, lost_frames):
        from ultralytics.trackers.byte_tracker import BYTETracker
        args = SimpleNamespace(tracker_type="bytetrack", track_high_thresh=HIGH, track_low_thresh=LOW,
                               new_track_thresh=HIGH, track_buffer=lost_frames, match_thresh=0.8, fuse_score=True)
        self.t = BYTETracker(args)

    def update(self, box, conf, emb=None):
        out = self.t.update(_Dets(box.reshape(-1, 4), conf))
        out = np.asarray(out).reshape(-1, 8) if len(out) else np.zeros((0, 8))
        return out[:, :4], out[:, 4].astype(np.int64)


def boxmot_config(kind, lost_frames, reid):
    import boxmot
    if kind == "ocsort":
        return boxmot.OcSortConfig(det_thresh=HIGH, use_byte=True, min_conf=LOW, max_age=lost_frames, use_cmc=False)
    if kind == "botsort":
        return boxmot.BotSortConfig(track_high_thresh=HIGH, track_low_thresh=LOW, new_track_thresh=HIGH, det_thresh=LOW,
                                    max_lost_frames=lost_frames, use_embeddings=reid, use_cmc=False)
    if kind == "deepocsort":
        return boxmot.DeepOcSortConfig(det_thresh=HIGH, max_age=lost_frames, use_embeddings=True, use_cmc=False)
    return boxmot.StrongSortConfig(min_conf=HIGH, det_thresh=HIGH, max_age=lost_frames, use_cmc=False)


class BoxMOT:
    """BoxMOT 26 trackers; appearance trackers get the cached OSNet vectors, so no pixels are needed."""

    def __init__(self, kind, lost_frames, width, height, reid=False):
        import boxmot
        import torch
        enc = None
        if reid:                                        # used only for boxes without a vector (none, with the cache)
            from boxmot.reid import ReIDConfig, create_reid_encoder
            enc = create_reid_encoder(ReIDConfig(model="osnet-x0-25-msmt17", device="cpu", allow_download=False))
        self.t = boxmot.create_tracker(kind, config=boxmot_config(kind, lost_frames, reid), reid=enc)
        self.reid, self.n = reid, 0
        self.img = torch.zeros((3, height, width), dtype=torch.uint8)   # fixed cameras: pixels are never used

    def update(self, box, conf, emb=None):
        import torch
        import boxmot.structures as S
        sid = str(self.n)                                # a frame and its detections must share one sample_id
        det = S.Detections(geometry=S.Boxes(torch.as_tensor(box, dtype=torch.float32).reshape(-1, 4)),
                           scores=torch.as_tensor(conf, dtype=torch.float32),
                           class_ids=torch.zeros(len(conf), dtype=torch.long), sample_id=sid)
        if self.reid:
            det = det.with_embeddings(torch.as_tensor(np.asarray(emb, np.float32)))
        out = self.t.update(det, S.Frame(image=self.img, sample_id=sid, frame_index=self.n))
        self.n += 1
        ids = np.asarray(out.track_ids, dtype=np.int64).reshape(-1)
        boxes = out.geometry.values.detach().numpy().reshape(-1, 4) if len(ids) else np.zeros((0, 4))
        return boxes, ids


def run(cfg, det):
    """Track one sequence: the frames used, then frame, track ID and box per output box, and seconds taken."""
    stride, n = cfg.get("stride", 1), int(det["n_frames"])
    lost = cfg["buffer"] if "buffer" in cfg else max(1, round(cfg["memory"] * float(det["fps"]) / stride))
    if cfg["kind"] == "ul-bytetrack":
        tr = ULByte(lost)
    else:
        tr = BoxMOT(cfg["kind"], lost, int(det["width"]), int(det["height"]), cfg.get("reid", False))
    keep = np.flatnonzero(det["conf"] >= cfg["conf"])
    rows = group(det["frame"][keep], n)
    frames = np.arange(0, n, stride)
    hf, hi, hb = [], [], []
    t0 = time.perf_counter()
    for f in frames:
        m = keep[rows[f]]
        box, tid = tr.update(det["box"][m], det["conf"][m], det["emb"][m] if "emb" in det else None)
        hf.append(np.full(len(tid), f)), hi.append(tid), hb.append(box)
    secs = time.perf_counter() - t0
    return frames, np.concatenate(hf), np.concatenate(hi).astype(np.int64), np.concatenate(hb).reshape(-1, 4), secs


# ---------------------------------------------------------------- scoring
def iou(a, b):
    tl = np.maximum(a[:, None, :2], b[None, :, :2])
    br = np.minimum(a[:, None, 2:], b[None, :, 2:])
    inter = np.prod(np.clip(br - tl, 0, None), 2)
    area = lambda x: np.prod(x[:, 2:] - x[:, :2], 1)                          # noqa: E731
    return inter / (area(a)[:, None] + area(b)[None, :] - inter + 1e-9)


def accumulate(gt, hyp_frame, hyp_id, hyp_box, frames, n):
    import motmetrics as mm
    acc = mm.MOTAccumulator(auto_id=False)
    g, h, ig = group(gt["frame"], n), group(hyp_frame, n), group(gt["ig_frame"], n)
    for f in frames:
        gb, hb, hid = gt["box"][g[f]], hyp_box[h[f]], hyp_id[h[f]]
        if len(ig[f]) and len(hb):                                            # drop boxes on ignored people
            best_ig = iou(hb, gt["ig_box"][ig[f]]).max(1)
            best_ok = iou(hb, gb).max(1) if len(gb) else np.zeros(len(hb))
            keep = ~((best_ig >= 0.5) & (best_ig > best_ok))
            hb, hid = hb[keep], hid[keep]
        d = 1 - iou(gb, hb) if len(gb) and len(hb) else np.zeros((len(gb), len(hb)))
        d[d > 0.5] = np.nan
        acc.update(gt["id"][g[f]], hid, d, frameid=int(f))
    return acc


def ids_per_person(acc):
    """How many different tracker IDs each matched real person received (1 = never split)."""
    ev = acc.mot_events
    m = ev[ev["Type"].isin(["MATCH", "SWITCH"])]
    return m.groupby("OId")["HId"].nunique().to_numpy()


def coverage(det, gt, offsets=(-25, -5, 0, 5, 25), n_sample=300):
    """Share of ground-truth boxes overlapped (IoU >= 0.5) by a detection when the ground truth is moved
    by k frames. The peak should be at 0; elsewhere, the ground truth's frame numbering is off."""
    n = int(det["n_frames"])
    keep = np.flatnonzero(det["conf"] >= HIGH)
    d, g = group(det["frame"][keep], n), group(gt["frame"], n)
    frames = [f for f in range(n) if len(g[f])]
    frames = frames[::max(1, len(frames) // n_sample)]
    out = []
    for k in offsets:
        hit = tot = 0
        for f in frames:
            gb = gt["box"][g[f]]
            tot += len(gb)
            if 0 <= f + k < n and len(d[f + k]):
                hit += int((iou(gb, det["box"][keep[d[f + k]]]).max(1) >= 0.5).sum())
        out.append(hit / max(tot, 1))
    return out


def evaluate(cfg, seqs):
    """One tracker setting on every sequence, with and without stitching: one table row per dataset each."""
    import motmetrics as mm
    import torch
    torch.set_num_threads(1)
    mh = mm.metrics.create()
    tot = {}
    for ds, path, src in seqs:
        det = load_dets(path, cfg.get("reid", False))
        n = int(det["n_frames"])
        gt = load_gt(src, n)
        frames, hf, hi, hb, secs = run(cfg, det)
        t0 = time.perf_counter()
        hs = stitch(hf, hi, hb, float(det["fps"]))                      # frame numbers count original frames
        for stitched, ids, s in ((False, hi, secs), (True, hs, secs + time.perf_counter() - t0)):
            acc = accumulate(gt, hf, ids, hb, frames, n)
            m = mh.compute(acc, metrics=METRICS, return_dataframe=False)
            t = tot.setdefault((stitched, ds), dict.fromkeys(METRICS + ["frames", "secs"], 0) | {"split": []})
            for k in METRICS:
                t[k] += m[k]
            t["frames"] += len(frames)
            t["secs"] += s
            t["split"].append(ids_per_person(acc))
    rows = []
    for (stitched, ds), t in sorted(tot.items()):
        split = np.concatenate(t["split"])
        matched = t["num_objects"] - t["num_misses"]
        rows.append(dict(dataset=ds, name=cfg["name"] + (" + stitching" if stitched else ""),
                         idf1=2 * t["idtp"] / max(t["num_objects"] + t["num_predictions"], 1),
                         idr=t["idtp"] / max(t["num_objects"], 1), recall=matched / max(t["num_objects"], 1),
                         mota=1 - (t["num_misses"] + t["num_false_positives"] + t["num_switches"])
                         / max(t["num_objects"], 1),
                         switches=int(t["num_switches"]), per_k=1000 * t["num_switches"] / max(matched, 1),
                         split=float(split.mean()) if len(split) else float("nan"),
                         fps=t["frames"] / max(t["secs"], 1e-9)))
    return cfg["name"], rows


def _evaluate(task):
    cfg, seqs = task
    try:
        return evaluate(cfg, seqs)
    except Exception as e:                              # one broken tracker must not lose the others' results
        import traceback
        traceback.print_exc()
        return cfg["name"], [dict(dataset="error", name=cfg["name"], error=repr(e)[:300])]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dets", required=True)
    ap.add_argument("--mot")
    ap.add_argument("--behave")
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", nargs="*", help="run only settings whose name starts with one of these")
    ap.add_argument("--strides", type=int, nargs="+", default=[1, 2])
    ap.add_argument("--jobs", type=int, default=1)
    a = ap.parse_args()

    seqs, notes = [], []                                                     # (dataset, detections, ground truth)
    for p in sorted(pathlib.Path(a.dets).glob("*.npz")):
        if p.stem in SKIP:
            notes.append(f"{p.stem}: left out (its ground truth drifts against the video)")
            continue
        if p.stem.startswith("MOT"):
            ds = p.stem.split("-")[0]
            src = ("mot", pathlib.Path(a.mot) / ds / "train" / p.stem)
        else:
            x = sorted(pathlib.Path(a.behave).glob(p.stem.split("_", 1)[1] + "*.xgtf"))
            if not x:
                continue
            ds, src = "BEHAVE", ("viper", x[0])
        det = load_dets(p, False)
        gt = load_gt(src, int(det["n_frames"]))
        notes.append(f"{ds} {p.stem}: {int(det['n_frames'])} frames, {len(np.unique(gt['id']))} people, "
                     f"{len(gt['frame'])} boxes; share covered by a detection with the ground truth moved "
                     "-25/-5/0/+5/+25 frames: " + " ".join(f"{c:.2f}" for c in coverage(det, gt)))
        print(notes[-1], flush=True)
        seqs.append((ds, p, src))

    base = [c for c in CONFIGS if not a.only or any(c["name"].startswith(o) for o in a.only)]
    configs = [dict(c, stride=s, name=c["name"] + ("" if s == 1 else f", 1 frame in {s}"))
               for s in a.strides for c in base]
    todo = sorted(configs, key=lambda c: (not c.get("reid"), c["stride"]))  # slowest first
    os.environ.update(OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")  # one core per worker
    done = {}
    with multiprocessing.get_context("spawn").Pool(a.jobs) as pool:
        for name, rows in pool.imap_unordered(_evaluate, [(c, seqs) for c in todo]):
            done[name] = rows
            print(f"done: {name}", flush=True)

    # BEHAVE labels only the actors, not bystanders, so its IDF1 and MOTA count real people as false
    # alarms; ID recall, found, switches per 1k and IDs per person ignore unlabelled boxes.
    out = [f"Tracker comparison ({time.strftime('%Y-%m-%d %H:%M')})", ""] + [f"- {s}" for s in notes] + [
        "", "found: share of labelled boxes matched by a tracked box. ID recall: share matched by the "
        "person's main ID. Both ignore boxes on unlabelled people.", "",
        "| dataset | tracker | IDF1 | ID recall | found | MOTA | ID switches | switches per 1k found | "
        "IDs per person | frames/s |", "|---|---|---|---|---|---|---|---|---|---|"]
    for ds in sorted({r["dataset"] for rows in done.values() for r in rows}):
        for c in configs:
            for r in done.get(c["name"], []):
                if r["dataset"] != ds:
                    continue
                if ds == "error":
                    out.append(f"| error | {r['name']} | {r['error']} | | | | | | | |")
                else:
                    out.append(f"| {ds} | {r['name']} | {r['idf1']:.3f} | {r['idr']:.3f} | {r['recall']:.3f} | "
                               f"{r['mota']:.3f} | {r['switches']} | {r['per_k']:.1f} | {r['split']:.2f} | "
                               f"{r['fps']:.0f} |")
    text = "\n".join(out)
    print(text)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.out).write_text(text + "\n")


if __name__ == "__main__":
    main()
