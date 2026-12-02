"""Stills of what one system caught, missed and wrongly flagged on the unseen videos (26 Nov), faces blurred.

Runs on the HPC (raw videos never leave it). The videos are picked by a fixed rule, not by eye: in every incident
class the --per-class lowest-numbered videos the system caught and the --per-class lowest-numbered it missed, and
every normal video it flagged (at most --max-normal). "Caught" is the table's definition (scripts/unseen_table.py):
one window of the video reaches the alarm line the system was given on OUR validation data.

Each video gets one sheet of --frames stills from a single 4-second window:
  caught, flagged   the window with the highest score (the one that raises the alarm)
  missed            the window that came closest: the highest score; if the checker's second look was never asked,
                    the window with the highest quick answer; if the checker never saw the video, the window with
                    the highest skeleton score. UCF-Crime gives no incident times for these videos, so the stills
                    of a missed video show the moment the system found most suspicious, which may not be the incident.
Why a video is missed (scores as scripts/combine_scores.py --mode gate and scripts/vlm_readout.py write them):
  never reached the checker    no window passed the skeleton gate or the lone-person branch (every score is -1)
  quick look said no           windows reached the checker, but its quick answer stayed under 0.2 (score 0)
  second look below the line   the second look was asked and its score stayed under the line
Faces are blurred exactly as in scripts/render_missed.py (pose heads + YuNet). Only the blurred JPEGs and
facts.json leave the HPC.

  python scripts/render_unseen.py --scores $UO/pipes/read2_g8_fA/ucf.pkl --curve $CV/foldA/curve.json \
      --pipeline read2_g8 --budget 30 --quick $UO/q9b/quick --skeleton $SK/max4+persist/ucf.pkl \
      --all-ids $UN/all_ids.txt --prefix ucf_ --videos $PRIVATE/ucf_crime \
      --poses $POSES/ucf_crime_1280 $POSES/untracked/ucf_crime_1280 \
      --face-model $WEIGHTS/face_detection_yunet_2023mar.onnx --out $PRIVATE/unseen_examples
"""
import argparse
import json
import pathlib
import sys

import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import render_missed as RM  # noqa: E402
from unseen_table import klass  # noqa: E402
from vlm_score import find_videos  # noqa: E402
from warning_signs.evaluation import load_scores  # noqa: E402

REASONS = ["never reached the checker", "quick look said no", "second look below the line"]


def by_start(v):
    return {round(float(t), 2): float(s) for t, s in zip(v["t0"], v["scores"])}


def pick_window(v, quick, skel):
    """Index of the window to show: highest score, ties broken by the quick answer, then the skeleton score."""
    s = np.nan_to_num(np.asarray(v["scores"], float), nan=-np.inf)
    key = [(round(float(x), 6), np.nan_to_num(quick.get(round(float(t), 2), np.nan), nan=-1.0),
            np.nan_to_num(skel.get(round(float(t), 2), np.nan), nan=-99.0)) for x, t in zip(s, v["t0"])]
    return max(range(len(key)), key=lambda i: key[i])


def reason(best):
    return REASONS[0] if best < 0 else REASONS[1] if best == 0 else REASONS[2]


def video_seconds(path):
    cap = cv2.VideoCapture(str(path))
    fps, n = cap.get(cv2.CAP_PROP_FPS) or 0.0, cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0
    cap.release()
    return float(n / fps) if fps else 0.0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scores", required=True, help="the system's score file for the unseen videos")
    ap.add_argument("--line", type=float, help="alarm line (or --curve, --pipeline and --budget)")
    ap.add_argument("--curve", help="curve.json of the fold: the line of --pipeline at --budget is read from it")
    ap.add_argument("--pipeline", default="read2_g8")
    ap.add_argument("--budget", type=float, default=30.0)
    ap.add_argument("--label", default="second look with the trained read-out")
    ap.add_argument("--quick", help="scripts/vlm_check.py folder of the quick look (ties, and shown under a still)")
    ap.add_argument("--quick-recipe", default="full_std/snatching")
    ap.add_argument("--skeleton", help="skeleton score file (ties, and shown under a still)")
    ap.add_argument("--all-ids", required=True)
    ap.add_argument("--prefix", default="ucf_")
    ap.add_argument("--videos", required=True)
    ap.add_argument("--poses", nargs="+", required=True)
    ap.add_argument("--per-class", type=int, default=3)
    ap.add_argument("--max-normal", type=int, default=6)
    ap.add_argument("--frames", type=int, default=3)
    ap.add_argument("--face-model", help="YuNet ONNX file; faces it finds are blurred as well as the pose heads")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    line = a.line
    if line is None:
        if not a.curve:
            sys.exit("--line or --curve is needed")
        rows = json.load(open(a.curve))["rows"]
        line = next((r["line"] for r in rows if r["pipeline"] == a.pipeline and r["budget"] == a.budget), None)
        if line is None:
            sys.exit(f"no line for {a.pipeline} at {a.budget:g} per day in {a.curve}")
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    detector = "none"
    if a.face_model:
        try:
            RM.YUNET["det"] = cv2.FaceDetectorYN.create(str(a.face_model), "", (320, 320), 0.5, 0.3, 5000)
            RM.yunet_boxes(np.zeros((240, 320, 3), np.uint8))
            detector = "yunet"
        except Exception as e:                               # stills are still blurred from the pose heads
            RM.YUNET.clear()
            print(f"face model not usable ({type(e).__name__}: {e}); pose heads only")
    sc = load_scores([a.scores])
    skel = {k: by_start(v) for k, v in load_scores([a.skeleton]).items()} if a.skeleton else {}
    quick = {}
    if a.quick:
        from vlm_mix import mix
        quick = {v["video"]: by_start(v) for v in mix(a.quick, a.quick_recipe)}
    ids = [x.strip() for x in open(a.all_ids) if x.strip()]
    vids = find_videos(a.videos, a.prefix)
    pidx = RM.pose_index(a.poses, a.prefix, False)

    best = {}
    for v in ids:
        s = np.asarray(sc[v]["scores"], float) if v in sc else np.zeros(0)
        s = s[np.isfinite(s)]
        best[v] = float(s.max()) if len(s) else -1.0
    classes = sorted({klass(v, a.prefix) for v in ids} - {"normal"})
    per = {c: sorted(v for v in ids if klass(v, a.prefix) == c) for c in classes + ["normal"]}
    summary, chosen = {}, []
    for c in classes:
        hit = [v for v in per[c] if best[v] >= line]
        miss = [v for v in per[c] if best[v] < line]
        summary[c] = dict(videos=len(per[c]), caught=len(hit), missed=len(miss),
                          **{r: sum(reason(best[v]) == r for v in miss) for r in REASONS})
        chosen += [(v, c, "caught") for v in hit[:a.per_class]] + [(v, c, "missed") for v in miss[:a.per_class]]
    flagged = [v for v in per["normal"] if best[v] >= line]
    summary["normal"] = dict(videos=len(per["normal"]), flagged=len(flagged))
    chosen += [(v, "normal", "flagged") for v in flagged[:a.max_normal]]

    facts = []
    for n, (v, c, group) in enumerate(chosen):
        rec = dict(video=v, klass=c, group=group, best=round(best[v], 3))
        if group == "missed":
            rec["reason"] = reason(best[v])
        if v not in vids:
            facts.append(dict(rec, sheet=None))
            continue
        secs = video_seconds(vids[v])
        if v in sc and len(sc[v]["scores"]):
            i = pick_window(sc[v], quick.get(v, {}), skel.get(v, {}))
            t0, t1 = float(sc[v]["t0"][i]), float(sc[v]["t1"][i])
            score = float(np.nan_to_num(np.asarray(sc[v]["scores"], float)[i], nan=-1.0))
        else:                                                # no window at all: the middle of the video
            t0, t1, score = max(secs / 2 - 2, 0.0), max(secs / 2 - 2, 0.0) + 4.0, -1.0
        q, k = quick.get(v, {}).get(round(t0, 2), np.nan), skel.get(v, {}).get(round(t0, 2), np.nan)
        rec.update(t0=round(t0, 1), t1=round(t1, 1), seconds=round(secs, 1), score=round(score, 3),
                   quick=round(float(q), 3) if np.isfinite(q) else None,
                   skeleton=round(float(k), 2) if np.isfinite(k) and k > -9 else None)
        name = f"{group}_{c.lower()}_{n:02d}.jpg"
        info = RM.sheet(vids[v], pidx.get(v, []), t0, t1, a.frames, out / name)
        rec.update(sheet=name, **info) if info else rec.update(sheet=None)
        facts.append(rec)
    json.dump(dict(pipeline=a.pipeline, label=a.label, line=line, budget=a.budget, face_detector=detector,
                   per_class=a.per_class, summary=summary, videos=facts), open(out / "facts.json", "w"), indent=1)
    for c, t in summary.items():
        print(c, t)
    print(f"{sum(1 for f in facts if f['sheet'])} sheets of {len(facts)} picked videos -> {out}")


if __name__ == "__main__":
    main()
