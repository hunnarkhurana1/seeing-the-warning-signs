"""Quality of skeleton files when no hand-labelled keypoints exist (CCTV datasets).

  python scripts/pose_quality.py --out quality.md chad=$POSES/chad snatch=$POSES/snatch meva=$POSES/meva

Per dataset: hours, people per frame, how many detections are small (box height in pixels), keypoint
confidence and the share of unsure keypoints (confidence < 0.3) by person size, how often tracks break
(tracks shorter than 1 s, tracks per hour) and jitter (median second difference of the hip centre, in
body heights; smooth walking gives values near 0, noisy keypoints give larger ones).
"""
import argparse
import pathlib

import numpy as np

BINS = [(0, 50), (50, 100), (100, 200), (200, 1e9)]
HIPS = [11, 12]


def summarise(folder):
    files = sorted(pathlib.Path(folder).rglob("*.npz"))
    hours = frames_seen = 0.0
    heights, confs, tracks_len, jit = [], [], [], []
    n_tracks = 0
    for f in files:
        d = np.load(f)
        if len(d["frame"]) == 0:
            continue
        fps = float(d["fps"])
        n_frames = float(d["n_frames"]) or float(d["frame"].max() + 1)
        hours += n_frames / fps / 3600
        frames = np.unique(d["frame"])
        frames_seen += len(frames)
        stride = int(np.min(np.diff(frames))) if len(frames) > 1 else 1
        box, kc, kpt, tid, fr = d["box"], d["kpt_conf"], d["kpt"], d["track_id"], d["frame"]
        h = box[:, 3] - box[:, 1]
        heights.append(h)
        confs.append(kc)
        for t in np.unique(tid):
            m = np.where(tid == t)[0]
            m = m[np.argsort(fr[m])]
            n_tracks += 1
            tracks_len.append((fr[m].max() - fr[m].min() + stride) / fps)
            if len(m) >= 3:
                hip = np.nanmean(kpt[m][:, HIPS, :], axis=1)              # (n, 2)
                step = np.diff(fr[m])
                ok = (step[:-1] == stride) & (step[1:] == stride)        # three consecutive frames
                acc = np.linalg.norm(hip[2:] - 2 * hip[1:-1] + hip[:-2], axis=1)
                hh = np.maximum(h[m][1:-1], 1.0)
                v = (acc / hh)[ok]
                jit.append(v[np.isfinite(v)])
    if not heights:
        return None
    h = np.concatenate(heights)
    kc = np.concatenate(confs)
    tl = np.array(tracks_len)
    row = dict(files=len(files), hours=hours, people_per_frame=len(h) / max(frames_seen, 1),
               tracks_per_hour=n_tracks / max(hours, 1e-9), short_tracks=float(np.mean(tl < 1.0)),
               median_track_s=float(np.median(tl)),
               jitter=float(np.median(np.concatenate(jit))) if jit else float("nan"),
               conf=float(kc.mean()), unsure=float(np.mean(kc < 0.3)))
    for lo, hi in BINS:
        m = (h >= lo) & (h < hi)
        row[f"share_{lo}"] = float(m.mean())
        row[f"conf_{lo}"] = float(kc[m].mean()) if m.any() else float("nan")
        row[f"unsure_{lo}"] = float(np.mean(kc[m] < 0.3)) if m.any() else float("nan")
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("datasets", nargs="+", help="name=folder")
    ap.add_argument("--out")
    a = ap.parse_args()
    lines = ["| dataset | files | hours | people/frame | detections <50 / 50-100 / 100-200 / >200 px "
             "| mean keypoint confidence (all; by size) | unsure keypoints (<0.3) | tracks <1 s "
             "| median track (s) | jitter (body heights) |", "|" + "---|" * 10]
    for spec in a.datasets:
        name, folder = spec.split("=", 1)
        r = summarise(folder)
        if r is None:
            lines.append(f"| {name} | no files | | | | | | | | |")
            continue
        sizes = " / ".join(f"{100 * r[f'share_{lo}']:.0f}%" for lo, _ in BINS)
        by_size = " / ".join(f"{r[f'conf_{lo}']:.2f}" for lo, _ in BINS)
        lines.append(f"| {name} | {r['files']} | {r['hours']:.1f} | {r['people_per_frame']:.1f} | {sizes} "
                     f"| {r['conf']:.2f}; {by_size} | {100 * r['unsure']:.0f}% | {100 * r['short_tracks']:.0f}% "
                     f"| {r['median_track_s']:.1f} | {r['jitter']:.3f} |")
    text = "\n".join(lines)
    print(text)
    if a.out:
        pathlib.Path(a.out).write_text(text + "\n")


if __name__ == "__main__":
    main()
