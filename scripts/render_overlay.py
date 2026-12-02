"""Draw the 17 detected body points on real video frames, to judge pose quality by eye.

  python scripts/render_overlay.py --poses $POSES/behave/1-11200.npz --videos $RAW/behave/1-11200.avi \
      --out overlays/behave --frames 6 --clip 10
  python scripts/render_overlay.py --poses $POSES/meva/2018-03-13 --videos $RAW/meva/2018-03-13 --out overlays/meva

--poses can be a folder: then the clip with the most people in one frame is used, and its video is
found under --videos by the same relative path. Writes OUT_sheet.png (the frames with the most
people, in a grid) and, with --clip S, OUT_clip.mp4 (S seconds around the busiest moment; OpenCV writes MPEG-4 Part 2, which many players cannot
play: re-encode with `ffmpeg -i X_clip.mp4 -c:v libx264 -pix_fmt yuv420p X_h264.mp4`).
Body points: filled dot = sure (confidence >= 0.5), small dot = medium (0.3-0.5), ring = unsure
(< 0.3). Bones join two points that are both >= 0.3. Each tracked person has its own colour and ID.
--blur-heads blurs every head before drawing (for footage of real, identifiable people).
"""
import argparse
import pathlib

import numpy as np

BONES = [(0, 1), (0, 2), (1, 3), (2, 4), (5, 6), (5, 7), (7, 9), (6, 8), (8, 10), (5, 11), (6, 12),
         (11, 12), (11, 13), (13, 15), (12, 14), (14, 16)]
PALETTE = [(75, 25, 230), (75, 180, 60), (25, 225, 255), (200, 130, 0), (48, 130, 245), (180, 30, 145),
           (240, 240, 70), (230, 50, 240), (60, 245, 210), (212, 190, 250)]          # BGR


def busiest(poses_dir, videos):
    best = None
    for f in sorted(pathlib.Path(poses_dir).rglob("*.npz")):
        fr = np.load(f)["frame"]
        if len(fr):
            n = np.bincount(fr).max()
            if best is None or n > best[0]:
                best = (n, f)
    rel = str(best[1].relative_to(poses_dir))[:-len(".npz")]      # names can contain dots (MEVA)
    for ext in (".avi", ".mp4", ".mpg", ".mkv", ".AVI", ".MP4"):
        v = pathlib.Path(videos) / (rel + ext)
        if v.exists():
            return best[1], v
    raise SystemExit(f"no video for {rel} under {videos}")


def blur_head(img, box, kp, kc):
    import cv2
    head = [j for j in range(5) if kc[j] >= 0.3 and np.isfinite(kp[j]).all()]
    h = box[3] - box[1]
    if head:
        cx, cy = kp[head].mean(0)
    else:
        cx, cy = (box[0] + box[2]) / 2, box[1] + 0.09 * h
    r = int(max(0.12 * h, 6))
    x0, y0 = max(int(cx) - r, 0), max(int(cy) - r, 0)
    x1, y1 = min(int(cx) + r, img.shape[1]), min(int(cy) + r, img.shape[0])
    if x1 > x0 and y1 > y0:
        k = max(3, (r // 2) * 2 + 1)
        img[y0:y1, x0:x1] = cv2.GaussianBlur(img[y0:y1, x0:x1], (k, k), 0)


def draw(img, d, rows, blur):
    import cv2
    t = max(1, round(img.shape[0] / 360))
    if blur:
        for i in rows:
            blur_head(img, d["box"][i], d["kpt"][i], d["kpt_conf"][i])
    for i in rows:
        box, kp, kc, tid = d["box"][i], d["kpt"][i], d["kpt_conf"][i], int(d["track_id"][i])
        col = PALETTE[tid % len(PALETTE)]
        cv2.rectangle(img, (int(box[0]), int(box[1])), (int(box[2]), int(box[3])), col, 1)
        cv2.putText(img, f"#{tid}", (int(box[0]), max(int(box[1]) - 4, 10)), cv2.FONT_HERSHEY_SIMPLEX,
                    0.4 * t, col, t)
        ok = np.isfinite(kp).all(1)
        for a, b in BONES:
            if ok[a] and ok[b] and kc[a] >= 0.3 and kc[b] >= 0.3:
                cv2.line(img, tuple(map(int, kp[a])), tuple(map(int, kp[b])), col, t)
        for j in range(17):
            if not ok[j]:
                continue
            p = tuple(map(int, kp[j]))
            if kc[j] >= 0.5:
                cv2.circle(img, p, 2 * t + 1, col, -1)
            elif kc[j] >= 0.3:
                cv2.circle(img, p, t + 1, col, -1)
            else:
                cv2.circle(img, p, 2 * t + 1, col, 1)
    cv2.putText(img, "filled = sure   small = medium   ring = unsure", (8, img.shape[0] - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4 * t, (255, 255, 255), t)


def main():
    import cv2
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--poses", required=True)
    ap.add_argument("--videos", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", type=int, default=6)
    ap.add_argument("--clip", type=float, default=0.0, help="seconds of video to write (0 = none)")
    ap.add_argument("--blur-heads", action="store_true")
    a = ap.parse_args()
    poses, video = pathlib.Path(a.poses), pathlib.Path(a.videos)
    if poses.is_dir():
        poses, video = busiest(poses, video)
    d = dict(np.load(poses))
    fps = float(d["fps"])
    frames = d["frame"]
    seen = np.unique(frames)
    by_frame = {f: np.where(frames == f)[0] for f in seen}
    counts = np.array([len(by_frame[f]) for f in seen])
    picked = []
    gap = min(2 * fps, (seen.max() - seen.min()) / max(a.frames, 1))   # short clips: closer frames
    for f in seen[np.argsort(-counts, kind="stable")]:
        if all(abs(int(f) - g) > gap for g in picked):
            picked.append(int(f))
        if len(picked) == a.frames:
            break
    picked.sort()
    cap = cv2.VideoCapture(str(video))
    tiles = []
    for f in picked:
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, img = cap.read()
        if not ok:
            continue
        draw(img, d, by_frame[f], a.blur_heads)
        cv2.putText(img, f"{video.name}  t={f / fps:.1f}s  people={len(by_frame[f])}", (8, 18),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        s = 640 / img.shape[1]
        tiles.append(cv2.resize(img, (640, int(img.shape[0] * s))))
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if tiles:
        h = max(t.shape[0] for t in tiles)
        tiles = [np.pad(t, ((0, h - t.shape[0]), (0, 0), (0, 0))) for t in tiles]
        cols = 2 if len(tiles) <= 4 else 3
        tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % cols)
        sheet = np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)])
        cv2.imwrite(str(out.with_name(out.name + "_sheet.png")), sheet)
    if a.clip > 0 and picked:
        centre = picked[int(np.argmax([len(by_frame[f]) for f in picked]))]
        start = max(0, int(centre - a.clip / 2 * fps))
        cap.set(cv2.CAP_PROP_POS_FRAMES, start)
        ok, img = cap.read()
        s = min(1.0, 960 / img.shape[1])
        size = (int(img.shape[1] * s), int(img.shape[0] * s))
        vw = cv2.VideoWriter(str(out.with_name(out.name + "_clip.mp4")), cv2.VideoWriter_fourcc(*"mp4v"),
                             fps, size)
        f = start
        while ok and f < start + a.clip * fps:
            past = seen[seen <= f]
            if len(past):
                draw(img, d, by_frame[past[-1]], a.blur_heads)
            vw.write(cv2.resize(img, size))
            ok, img = cap.read()
            f += 1
        vw.release()
    print(f"{video.name}: frames {picked} -> {out}_sheet.png" + (f", {out}_clip.mp4" if a.clip else ""))


if __name__ == "__main__":
    main()
