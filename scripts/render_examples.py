"""Example stills for a review (16 Nov): caught, missed, vehicles as actors, and before/after for two improvements.

Runs on the HPC (raw videos never leave it). For each example window it cuts three stills from the video and
  - blurs every face: the head of every detected person (pose keypoints, +-2 frames) and any face OpenCV's
    face detector finds (frontal + profile), so people the pose model missed are blurred too;
  - draws each person's skeleton (17 COCO joints): coloured for the people the model kept in the window,
    grey for people detected but seen too briefly; vehicles kept as actors get a yellow box and a label;
  - draws a white line for every pair the model scored (person-person or person-vehicle).
Only these blurred JPEGs (max 560 px) and a facts.json leave the HPC.

  python scripts/render_examples.py --spec spec.json --out $PRIVATE/review_examples \
      --windows $WINDOWS/r4/c/w4/extranom --old-windows $WINDOWS/extranom_1280 --poses $POSES/r4/extranom_rescue \
      --old-poses $POSES/extranom_1280 --vehicles $DATA_ROOT/vehicles/extranom --videos $PRIVATE/extranom \
      --ids $L/extranom_val.txt $L/extranom_test.txt
spec.json: {"caught": [{"vid", "t0", "note"}], "missed": [...], "caught_ids": [...]}; vehicles and before/after
examples are found here (vehicles: windows of caught clips with the most person-vehicle pairs; re-detection: the
clip whose window gained the most people; pairing: a window with no pair under the old rules and pairs now).
"""
import argparse
import json
import pathlib
import pickle
import sys

import cv2
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.features import VEHICLE_ID_OFFSET, load_poses, load_vehicles  # noqa: E402

BONES = [(5, 6), (5, 7), (7, 9), (6, 8), (8, 10), (5, 11), (6, 12), (11, 12), (11, 13), (13, 15), (12, 14), (14, 16),
         (0, 5), (0, 6)]
COLS = [(40, 120, 230), (30, 170, 60), (220, 60, 50), (150, 80, 200), (230, 140, 20), (20, 170, 190), (200, 60, 150),
        (110, 110, 30)]                                      # RGB
GREY, YELLOW, WHITE = (150, 150, 150), (255, 210, 0), (255, 255, 255)
MAXS = 560
try:
    CASCADES = [c for c in (cv2.CascadeClassifier(cv2.data.haarcascades + n) for n in
                ("haarcascade_frontalface_default.xml", "haarcascade_profileface.xml")) if not c.empty()]
except Exception:                                          # no cascade files: pose heads only
    CASCADES = []


def index(root, folder_in_id=True, ext=".npz"):
    out = {}
    for p in pathlib.Path(root).rglob(f"*{ext}"):
        out[f"ex_{p.parent.name.lower()}_{p.stem}"] = p
    return out


def videos(root):
    out = {}
    for p in pathlib.Path(root).rglob("*"):
        if p.suffix.lower() in {".mp4", ".avi", ".mkv", ".mov", ".webm"}:
            out[f"ex_{p.parent.name.lower()}_{p.stem}"] = p
    return out


def head_boxes(P, f, W, H):
    out = []
    for k in np.flatnonzero(np.abs(P["frame"] - f) <= 2):
        b, kp, kc = P["box"][k], P["kpt"][k], P["kpt_conf"][k]
        bh, bw = max(b[3] - b[1], 1.0), max(b[2] - b[0], 1.0)
        head = kc[:5] > 0.2
        if head.sum():
            c = kp[:5][head].mean(0)
            r = max(0.13 * bh, 0.35 * bw, 6.0)
            if kc[5] > 0.2 and kc[6] > 0.2:
                r = max(r, 0.6 * np.linalg.norm(kp[5] - kp[6]))
            x0, y0, x1, y1 = c[0] - r, c[1] - 1.2 * r, c[0] + r, c[1] + r
        else:
            x0, y0, x1, y1 = b[0], b[1] - 0.05 * bh, b[2], b[1] + 0.28 * bh
        out.append((x0, y0, x1, y1))
    return out


def face_boxes(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    out = []
    for c in CASCADES:
        for flip in (False, True):
            gg = cv2.flip(g, 1) if flip else g
            for x, y, w, h in c.detectMultiScale(gg, 1.1, 4, minSize=(12, 12)):
                if flip:
                    x = g.shape[1] - x - w
                out.append((x - 0.25 * w, y - 0.3 * h, x + 1.25 * w, y + 1.25 * h))
    return out


def blur(img, boxes):
    H, W = img.shape[:2]
    for x0, y0, x1, y1 in boxes:
        x0, y0, x1, y1 = int(max(0, x0)), int(max(0, y0)), int(min(W, x1)), int(min(H, y1))
        if x1 - x0 < 2 or y1 - y0 < 2:
            continue
        roi = img[y0:y1, x0:x1]
        h, w = roi.shape[:2]
        small = cv2.resize(roi, (max(1, w // 10), max(1, h // 10)), interpolation=cv2.INTER_AREA)
        roi = cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)
        k = max(3, (min(w, h) // 3) | 1)
        img[y0:y1, x0:x1] = cv2.GaussianBlur(roi, (k, k), 0)
    return img


def bgr(c):
    return (c[2], c[1], c[0])


def anchor_person(P, k):
    kp, kc = P["kpt"][k], P["kpt_conf"][k]
    if kc[11] > 0.2 and kc[12] > 0.2:
        return (kp[11] + kp[12]) / 2
    b = P["box"][k]
    return np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2])


def draw(img, P, V, f, win, show_pairs=True):
    """Skeletons, vehicles and pairs at frame f. Returns counts for the caption."""
    M = max(img.shape[:2])
    th, r = max(2, int(M / 300)), max(3, int(M / 220))
    ids = [int(i) for i in win["ids"]] if win is not None else []
    kind = list(np.asarray(win.get("kind", np.zeros(len(ids))))) if win is not None else []
    kept_p = [i for i, k in zip(ids, kind) if k == 0]
    kept_v = [i - VEHICLE_ID_OFFSET for i, k in zip(ids, kind) if k != 0]
    col = {t: COLS[n % len(COLS)] for n, t in enumerate(kept_p)}
    pos = {}
    for k in np.flatnonzero(P["frame"] == f):
        t = int(P["track_id"][k])
        c = col.get(t, GREY)
        kp, kc = P["kpt"][k], P["kpt_conf"][k]
        for a, b in BONES:
            if kc[a] > 0.3 and kc[b] > 0.3:
                cv2.line(img, tuple(int(v) for v in kp[a]), tuple(int(v) for v in kp[b]), bgr(c), th if t in col else max(1, th // 2))
        for j in range(17):
            if kc[j] > 0.3 and j not in (1, 2, 3, 4):
                cv2.circle(img, tuple(int(v) for v in kp[j]), r if t in col else max(2, r // 2), bgr(c), -1)
        if t in col:
            pos[t] = anchor_person(P, k)
    nveh = 0
    if V is not None and kept_v:
        for k in np.flatnonzero(np.abs(V["frame"] - f) <= 1):
            t = int(V["track_id"][k])
            if t not in kept_v or (t + VEHICLE_ID_OFFSET) in pos:
                continue
            x0, y0, x1, y1 = [int(v) for v in V["box"][k]]
            cv2.rectangle(img, (x0, y0), (x1, y1), bgr(YELLOW), th + 1)
            lab = "two-wheeler" if int(V["cls"][k]) in (1, 3) else "vehicle"
            cv2.putText(img, lab, (x0, max(18, y0 - 6)), cv2.FONT_HERSHEY_SIMPLEX, M / 900, bgr(YELLOW), max(1, th - 1))
            pos[t + VEHICLE_ID_OFFSET] = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
            nveh += 1
    npairs, seen = 0, set()
    if show_pairs and win is not None:
        ei = np.asarray(win["edge_index"])
        for e in range(ei.shape[1]):
            a, b = ids[ei[0, e]], ids[ei[1, e]]
            key = tuple(sorted((a, b)))
            if key in seen:
                continue
            seen.add(key)
            if a in pos and b in pos:
                cv2.line(img, tuple(int(v) for v in pos[a]), tuple(int(v) for v in pos[b]), bgr(WHITE), th)
                npairs += 1
    return dict(people_drawn=int((P["frame"] == f).sum()), kept=len(kept_p), vehicles=nveh, pairs_drawn=npairs)


def still(cap, f):
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(f))
    ok, img = cap.read()
    return img if ok else None


def shrink(img):
    H, W = img.shape[:2]
    s = MAXS / max(H, W)
    return cv2.resize(img, (int(W * s), int(H * s)), interpolation=cv2.INTER_AREA) if s < 1 else img


def three_frames(P, t0, t1):
    fr = np.unique(P["frame"])
    fps = P["fps"]
    want = [t0 + 0.15 * (t1 - t0), (t0 + t1) / 2, t1 - 0.15 * (t1 - t0)]
    if not len(fr):
        return [int(round(t * fps)) for t in want]
    return [int(fr[np.argmin(np.abs(fr - t * fps))]) for t in want]


def window_at(wins, t0):
    return min(wins, key=lambda w: abs(float(w["t0"]) - t0)) if wins else None


def render(name, vid, t0, out, paths, pose_file, win, V=None, frames=None, pairs=True):
    P = load_poses(pose_file)
    cap = cv2.VideoCapture(str(paths["video"][vid]))
    t1 = float(win["t1"]) if win is not None else t0 + 4
    fr = frames or three_frames(P, t0, t1)
    files, facts = [], []
    for n, f in enumerate(fr):
        img = still(cap, f)
        if img is None:
            continue
        H, W = img.shape[:2]
        img = blur(img, head_boxes(P, f, W, H) + face_boxes(img))     # blur first, on the clean frame
        info = draw(img, P, V, f, win, pairs)
        img = shrink(img)
        p = out / f"{name}_{n}.jpg"
        cv2.imwrite(str(p), img, [cv2.IMWRITE_JPEG_QUALITY, 85])
        files.append(p.name)
        facts.append(dict(frame=int(f), t=round(f / P["fps"], 1), **info))
    cap.release()
    return files, facts, fr


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("spec", "out", "windows", "old_windows", "poses", "old_poses", "vehicles", "videos"):
        ap.add_argument("--" + k.replace("_", "-"), required=True)
    ap.add_argument("--ids", nargs="+", required=True, help="clips the automatic picks may use (validation + test)")
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    paths = dict(video=videos(a.videos), pose=index(a.poses), old_pose=index(a.old_poses),
                 veh=index(a.vehicles), win={}, old_win={})
    for key, root in (("win", a.windows), ("old_win", a.old_windows)):
        for p in pathlib.Path(root).rglob("*.pkl"):
            paths[key][p.stem] = p
    allowed = {l.strip() for f in a.ids for l in open(f) if l.strip()}
    wins = lambda key, vid: pickle.load(open(paths[key][vid], "rb")) if vid in paths[key] else []
    facts = {}

    def one(name, ex, mode="given"):
        vid = ex["vid"]
        W = wins("win", vid)
        if mode == "busiest":           # no pair anywhere: the window with the most people in view
            P = load_poses(paths["pose"][vid])
            best = max(W, key=lambda w: len(np.unique(P["track_id"][(P["frame"] >= w["t0"] * P["fps"]) & (P["frame"] < w["t1"] * P["fps"])])), default=None)
            ex["t0"] = float(best["t0"]) if best else ex["t0"]
        w = window_at(W, ex["t0"])
        V = load_vehicles(paths["veh"][vid]) if vid in paths["veh"] else None
        files, ff, _ = render(name, vid, ex["t0"], out, paths, paths["pose"][vid], w, V)
        facts[name] = dict(ex, files=files, frames=ff, t1=float(w["t1"]) if w else None,
                           window_people=int(len(w["ids"])) if w else 0,
                           window_pairs=int(w["edge_index"].shape[1] // 2) if w else 0)
        print(name, vid, files, flush=True)

    for n, ex in enumerate(spec["caught"]):
        one(f"caught_{n}", ex)
    for n, ex in enumerate(spec["missed"]):
        one(f"missed_{n}", ex, "busiest" if ex.get("reason") == "no pair at all" else "given")

    # vehicles as actors: windows (caught clips first) with the most person-vehicle pairs
    cand = []
    caught = set(spec.get("caught_ids", []))
    for vid in sorted(allowed & set(paths["win"]) & set(paths["veh"])):
        for w in wins("win", vid):
            kind = np.asarray(w.get("kind", np.zeros(len(w["ids"]))))
            ei = np.asarray(w["edge_index"])
            pv = sum(1 for e in range(ei.shape[1]) if (kind[ei[0, e]] == 0) != (kind[ei[1, e]] == 0))
            if pv:
                cand.append((vid in caught, "chain" in vid or "kidnap" in vid, pv, vid, float(w["t0"])))
    cand.sort(reverse=True)
    done = set()
    for c in cand:
        if c[3] in done or len(done) == 3:
            continue
        done.add(c[3])
        one(f"vehicle_{len(done) - 1}", dict(vid=c[3], t0=c[4], caught=c[0], person_vehicle_pairs=c[2]))

    # re-detection: the window that gained the most people (same frame, old poses vs re-detected poses)
    best = None
    for vid in sorted(allowed & set(paths["old_pose"]) & set(paths["pose"])):
        po, pn = paths["old_pose"][vid], paths["pose"][vid]
        if po.resolve() == pn.resolve():
            continue
        Po, Pn = load_poses(po), load_poses(pn)
        if Po["n_frames"] != Pn["n_frames"]:
            continue
        fr = np.intersect1d(np.unique(Pn["frame"]), np.unique(Po["frame"]) if len(Po["frame"]) else np.unique(Pn["frame"]))
        for f in fr[:: max(1, len(fr) // 40)]:
            gain = int((Pn["frame"] == f).sum()) - int((Po["frame"] == f).sum())
            if best is None or gain > best[0]:
                best = (gain, vid, int(f))
    if best and best[0] > 0:
        gain, vid, f = best
        for tag, key in (("before", "old_pose"), ("after", "pose")):
            P = load_poses(paths[key][vid])
            files, ff, _ = render(f"redetect_{tag}", vid, f / P["fps"], out, paths, paths[key][vid], None, frames=[f], pairs=False)
            facts[f"redetect_{tag}"] = dict(vid=vid, files=files, frames=ff, gain=gain)
        print("redetect", vid, gain, flush=True)

    # relaxed pairing: a window with no pair under the old rules and pairs now (same window, same frame)
    best = None
    for vid in sorted(allowed & set(paths["old_win"]) & set(paths["win"])):
        old = {round(float(w["t0"]), 1): w for w in wins("old_win", vid)}
        for w in wins("win", vid):
            o = old.get(round(float(w["t0"]), 1))
            if o is None or o["edge_index"].shape[1]:
                continue
            gain = int(w["edge_index"].shape[1])
            same = vid in paths["old_pose"] and paths["old_pose"][vid].resolve() == paths["pose"][vid].resolve()
            if gain and (best is None or (same, vid in caught, gain) > best[:3]):
                best = (same, vid in caught, gain, vid, float(w["t0"]))
    if best:
        _, _, gain, vid, t0 = best
        o = window_at(wins("old_win", vid), t0)
        w = window_at(wins("win", vid), t0)
        P = load_poses(paths["pose"][vid])
        fr = three_frames(P, t0, float(w["t1"]))[1:2]
        po = paths["old_pose"].get(vid, paths["pose"][vid])
        for tag, ww, pf in (("before", o, po), ("after", w, paths["pose"][vid])):
            files, ff, _ = render(f"pairing_{tag}", vid, t0, out, paths, pf, ww, frames=fr)
            facts[f"pairing_{tag}"] = dict(vid=vid, t0=t0, files=files, frames=ff, pairs=int(ww["edge_index"].shape[1] // 2),
                                           people=int(len(ww["ids"])))
        print("pairing", vid, gain, flush=True)

    (out / "facts.json").write_text(json.dumps(facts, indent=1, default=float))
    print(f"done -> {out} ({len(list(out.glob('*.jpg')))} stills)")


if __name__ == "__main__":
    main()
