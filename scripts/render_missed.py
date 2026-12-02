"""Stills of the incidents the chosen pipeline misses (25 Nov), faces blurred: a private look at what is missed.

Runs on the HPC (raw videos never leave it). For every incident of the validation and test lists and every
Snatch theft clip that raises no alarm at --line, it writes one contact sheet of --frames stills spread evenly
over the incident (3 x 2 for landscape video, 6 x 1 for portrait). Every face is blurred twice over: the head
of every person in the pose files (tracked and untracked detections within +-0.2 s, and tracked people who drop out for up to 2 s; the head size
comes from the head and shoulder keypoints and the body height, so a false or huge person box cannot blur the
whole frame) and every face found by OpenCV's YuNet face detector at 1x, 2x and 3x size (--face-model;
detection only, nothing is recognised or stored). OpenCV 5 no longer ships the Haar face detector
render_examples.py tried, so without --face-model only the pose heads are blurred. facts.json records how much
of each still is blurred. Nothing is drawn on the stills except the time in the corner.
Only these blurred JPEGs and facts.json (why each incident was missed) leave the HPC.

Why an incident is missed (the split of docs/history.md 7c):
  never sent: no pair          no pair in any window, and the lone-person branch did not send it either
  never sent: pair below gate  a pair was scored, but under the gate
  new question said no         the new question's answer stayed under the line
  old question vetoed          the new question passed the line, the second question did not

  python scripts/render_missed.py --pipes $RUNS/vlm2/pipes --line 0.407 --labels $L/extranom_incidents.csv \
      --val-ids $FX/ids/extranom_val_nostalk.txt $FX/ids/extra_ids_nostalk.txt \
      --test-ids $FX/ids/extranom_test_nostalk.txt --snatch-labels $L/snatch_incidents.csv \
      --videos $PRIVATE/extranom --poses $POSES/r4/extranom_rescue_tracked $POSES/extranom_1280 \
      --snatch-videos $PRIVATE/snatch --snatch-poses $POSES/snatch_1280 $POSES/untracked/snatch_1280 \
      --face-model $WEIGHTS/face_detection_yunet_2023mar.onnx --out $PRIVATE/missed_examples
"""
import argparse
import csv
import json
import pathlib
import pickle
import sys

import cv2
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from render_examples import blur  # noqa: E402
from vlm_score import find_videos  # noqa: E402
from warning_signs.features import load_poses  # noqa: E402

YUNET = {}


def yunet_boxes(img):
    """Faces from YuNet at full size and enlarged (small faces); [] if no model was loaded."""
    if "det" not in YUNET:
        return []
    out = []
    H, W = img.shape[:2]
    for scale, least in ((1.0, 0.5), (2.0, 0.5), (3.0, 0.6)):
        if scale != 1 and max(H, W) * scale > (2600 if scale == 2 else 2000):
            continue
        im = img if scale == 1 else cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
        YUNET["det"].setInputSize((im.shape[1], im.shape[0]))
        faces = YUNET["det"].detect(im)[1]
        for f in ([] if faces is None else np.asarray(faces)):
            x, y, w, h = f[:4] / scale
            if f[-1] < least or (w * h > 0.1 * W * H and f[-1] < 0.85):   # a face filling the frame: be sure of it
                continue
            out.append((x - 0.2 * w, y - 0.3 * h, x + 1.2 * w, y + 1.2 * h))
    return out


def head_of(P, k, W, H):
    """Blur boxes for the head of detection k. The head's half-width is the largest of three estimates (spread
    of the head keypoints, a third of the shoulder width, body height / 13) and never more than half the smaller
    side of the person's box, so no box can blur the whole frame."""
    b, kp, kc = P["box"][k], P["kpt"][k], P["kpt_conf"][k]
    bh, bw = max(b[3] - b[1], 1.0), max(b[2] - b[0], 1.0)
    big = bh * bw > 0.15 * W * H
    if big and "box_conf" in P and P["box_conf"][k] < 0.25:  # a large low-confidence box is rarely a person
        return []
    head = kc[:5] > 0.2
    upright = not big and bw <= 1.5 * bh
    out = []
    if head.sum():
        c = kp[:5][head].mean(0)
        r = 1.6 * float(np.linalg.norm(kp[:5][head] - c, axis=1).max())
        if kc[5] > 0.2 and kc[6] > 0.2:
            r = max(r, 0.33 * float(np.linalg.norm(kp[5] - kp[6])))
        r = max(r, 0.075 * bh if bh >= 1.3 * bw else 0.15 * min(bh, bw))
        r = max(min(r, 0.5 * min(bh, bw)), 5.0)
        out.append((c[0] - r, c[1] - 1.3 * r, c[0] + r, c[1] + 1.1 * r))
        if upright:                                          # and the top of the box, should the keypoints be off
            out.append((b[0] + 0.15 * bw, b[1] - 0.03 * bh, b[2] - 0.15 * bw, b[1] + 0.2 * bh))
    elif upright:                                            # no head keypoints: the top of an upright box
        out.append((b[0], b[1] - 0.03 * bh, b[2], b[1] + 0.2 * bh))
    elif bh * bw < 0.02 * W * H:                             # a small lying or cut-off person: the whole box
        out.append(tuple(b))
    return out


def heads(P, t, W, H, span=0.2, gap=2.0):
    """Head boxes of everyone detected within +-span seconds of time t (one pose file), and of tracked people who
    are missing at t but seen up to `gap` seconds apart before and after it (detections flicker on poor video):
    their boxes are moved along the straight line between the two sightings."""
    tt = P["frame"] / P["fps"]
    span = max(span, 0.75 * P["stride"] / P["fps"])
    out = [b for k in np.flatnonzero(np.abs(tt - t) <= span) for b in head_of(P, k, W, H)]
    ids = P.get("track_id")
    if ids is None or len(np.unique(np.stack([P["frame"], ids], 1), axis=0)) < len(ids):
        return out                                           # ids repeat within a frame: not a tracked file
    for i in np.unique(ids[ids >= 0]):
        k = np.flatnonzero(ids == i)
        if (np.abs(tt[k] - t) <= span).any():
            continue
        before, after = k[tt[k] < t], k[tt[k] > t]
        if not len(before) or not len(after):
            continue
        kb, ka = before[np.argmax(tt[before])], after[np.argmin(tt[after])]
        if tt[ka] - tt[kb] > gap:
            continue
        w = (t - tt[kb]) / (tt[ka] - tt[kb])
        cb, ca = (P["box"][kb][:2] + P["box"][kb][2:]) / 2, (P["box"][ka][:2] + P["box"][ka][2:]) / 2
        for kk, shift in ((kb, w * (ca - cb)), (ka, (w - 1) * (ca - cb))):
            out += [(x0 + shift[0], y0 + shift[1], x1 + shift[0], y1 + shift[1])
                    for x0, y0, x1, y1 in head_of(P, kk, W, H)]
    return out


REASONS = ["never sent: no pair", "never sent: pair below gate", "new question said no", "old question vetoed"]
SHEET_W, GAP = 1272, 6


def spans(path):
    out = {}
    for r in csv.DictReader(open(path)):
        out.setdefault(r["video"], []).append((float(r["start_s"]), float(r["end_s"]), r["behaviour"]))
    return out


def ids(paths):
    return [x.strip() for p in paths or [] for x in open(p) if x.strip()]


def scores(pipes, name, part):
    return {v["video"]: v for v in pickle.load(open(pathlib.Path(pipes) / name / f"{part}.pkl", "rb"))}


def pose_index(roots, prefix, folder_in_id):
    out = {}
    for root in roots or []:
        for p in pathlib.Path(root).rglob("*.npz"):
            out.setdefault((f"{prefix}{p.parent.name.lower()}_" if folder_in_id else prefix) + p.stem, []).append(p)
    return out


def why(vid, S, line):
    """None if the incident raises an alarm, else (reason, numbers)."""
    arr = {k: np.nan_to_num(np.asarray(S[k][vid]["scores"], float), nan=-1.0) for k in S}
    if arr["agree"].max() >= line:
        return None
    sk, pn, po, lo = arr["skeleton"], arr["new"], arr["old"], arr["new_low"]
    if not (pn >= 0).any():
        reason = REASONS[0] if sk.max() <= -9 else REASONS[1]
    elif pn.max() < line:
        reason = REASONS[2]
    else:
        reason = REASONS[3]
    passed = pn >= line
    new_max = float(max(pn.max(), lo.max()))                 # the lower gate shows what a lower gate would see
    old_max = float(po[passed].max() if passed.any() else po.max())
    return reason, dict(windows=int(len(sk)), skeleton_max=round(float(sk.max()), 2),
                        new_max=round(new_max, 3) if new_max >= 0 else None,
                        old_max=round(old_max, 3) if old_max >= 0 else None)


def sheet(video, pose_files, t0, t1, n, out_file):
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if total:
        t1 = min(t1, total / fps)
    n = n if t1 - t0 >= 3 else max(3, n // 2)
    poses = [load_poses(p) for p in pose_files]
    cells, times, boxes, faces, frac, frac_face = [], [], 0, 0, [], []
    for t in t0 + (np.arange(n) + 0.5) / n * max(t1 - t0, 0.1):
        f = int(round(t * fps))
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, img = cap.read()
        if not ok:
            continue
        H, W = img.shape[:2]
        nf = yunet_boxes(img)
        faces += len(nf)
        bx = nf + [b for P in poses if len(P["frame"]) for b in heads(P, t, W, H)]
        share = []
        for group in (bx, nf):                               # all boxes, and the face detector's alone
            mask = np.zeros((H, W), bool)
            for x0, y0, x1, y1 in group:
                mask[int(max(0, y0)):int(max(0, min(H, y1))), int(max(0, x0)):int(max(0, min(W, x1)))] = True
            share.append(round(float(mask.mean()), 3))
        frac.append(share[0])
        frac_face.append(share[1])
        img = blur(img, bx)
        boxes += len(bx)
        cells.append(img)
        times.append(round(float(t), 1))
    cap.release()
    if not cells:
        return None
    H, W = cells[0].shape[:2]
    cols = len(cells) if H > W else min(3, len(cells))
    cw = (SHEET_W - (cols - 1) * GAP) // cols
    ch = int(round(cw * H / W))
    rows = []
    for r in range(0, len(cells), cols):
        row = []
        for img, t in zip(cells[r:r + cols], times[r:r + cols]):
            c = cv2.resize(img, (cw, ch), interpolation=cv2.INTER_AREA)
            lab = f"{t:g} s"
            tw = cv2.getTextSize(lab, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)[0][0]
            cv2.rectangle(c, (0, 0), (tw + 12, 24), (0, 0, 0), -1)
            cv2.putText(c, lab, (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
            row += [c, np.full((ch, GAP, 3), 255, np.uint8)]
        row = np.hstack(row[:-1])
        if row.shape[1] < SHEET_W:
            row = np.hstack([row, np.full((ch, SHEET_W - row.shape[1], 3), 255, np.uint8)])
        rows += [row, np.full((GAP, SHEET_W, 3), 255, np.uint8)]
    cv2.imwrite(str(out_file), np.vstack(rows[:-1]), [cv2.IMWRITE_JPEG_QUALITY, 82])
    return dict(times=times, blurred_boxes=boxes, faces_found=faces, blurred_share=frac, face_share=frac_face,
                pose_files=len(poses),
                portrait=bool(H > W), size=[int(W), int(H)])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pipes", required=True, help="folder with one sub-folder of score files per pipeline")
    ap.add_argument("--agree", default="agree_gate_g9_s", help="the pipeline whose misses are shown")
    ap.add_argument("--new", default="new_gate_g9_s")
    ap.add_argument("--new-low", default="new_gate_g8_s", help="the new question at the lower gate (reported only)")
    ap.add_argument("--old", default="old_gate")
    ap.add_argument("--skeleton", default="skeleton")
    ap.add_argument("--line", type=float, required=True)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--val-ids", nargs="+", required=True)
    ap.add_argument("--test-ids", nargs="+", required=True)
    ap.add_argument("--videos", required=True)
    ap.add_argument("--poses", nargs="+", required=True)
    ap.add_argument("--snatch-labels")
    ap.add_argument("--snatch-videos")
    ap.add_argument("--snatch-poses", nargs="+")
    ap.add_argument("--frames", type=int, default=6)
    ap.add_argument("--face-model", help="YuNet ONNX file (OpenCV model zoo); faces it finds are blurred as well")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    detector = "none"
    if a.face_model:
        try:
            YUNET["det"] = cv2.FaceDetectorYN.create(str(a.face_model), "", (320, 320), 0.5, 0.3, 5000)
            yunet_boxes(np.zeros((240, 320, 3), np.uint8))   # fail here, not on the first video
            detector = "yunet"
        except Exception as e:                               # stills are still blurred from the pose heads
            YUNET.clear()
            print(f"face model not usable ({type(e).__name__}: {e}); pose heads only")
    names = dict(agree=a.agree, new=a.new, new_low=a.new_low, old=a.old, skeleton=a.skeleton)
    jobs = [("validation", "val_scores", ids(a.val_ids), spans(a.labels), find_videos(a.videos, "ex_", True),
             pose_index(a.poses, "ex_", True)),
            ("test", "test_scores", ids(a.test_ids), spans(a.labels), find_videos(a.videos, "ex_", True),
             pose_index(a.poses, "ex_", True))]
    if a.snatch_labels:
        sp = spans(a.snatch_labels)
        jobs.append(("theft", "snatch", sorted(sp), sp, find_videos(a.snatch_videos, "snatch_"),
                     pose_index(a.snatch_poses, "snatch_", False)))
    facts, summary = [], {}
    for part, file, keep, lab, vids, pidx in jobs:
        S = {k: scores(a.pipes, n, file) for k, n in names.items()}
        tally = dict(incidents=0, caught=0, **{r: 0 for r in REASONS})
        for vid in keep:
            if vid not in lab or vid not in S["agree"]:
                continue
            tally["incidents"] += 1
            w = why(vid, S, a.line)
            if w is None:
                tally["caught"] += 1
                continue
            tally[w[0]] += 1
            t0, t1, cls = min(s[0] for s in lab[vid]), max(s[1] for s in lab[vid]), lab[vid][0][2]
            rec = dict(video=vid, part=part, behaviour=cls, reason=w[0], seconds=round(t1 - t0, 1), **w[1])
            name = f"{part}_{len(facts):03d}.jpg"
            info = sheet(vids[vid], pidx.get(vid, []), t0, t1, a.frames, out / name) if vid in vids else None
            if info:
                rec.update(sheet=name, **info)
            else:
                rec["sheet"] = None                           # video missing or unreadable (three AV1 clips)
            facts.append(rec)
        summary[part] = tally
        print(part, tally)
    json.dump(dict(pipeline=a.agree, line=a.line, face_detector=detector, summary=summary, incidents=facts),
              open(out / "facts.json", "w"), indent=1)
    print(f"{sum(1 for f in facts if f['sheet'])} sheets of {len(facts)} missed incidents -> {out}")


if __name__ == "__main__":
    main()
