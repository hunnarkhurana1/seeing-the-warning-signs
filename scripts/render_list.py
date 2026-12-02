"""Blurred stills of a fixed list of windows (27 Nov, for the review slides): one contact sheet per item.

Uses the same sheet and face blurring as scripts/render_missed.py (heads from the pose files and OpenCV YuNet
faces; nothing is recognised or stored). Runs on the HPC; only the blurred JPEGs and facts.json leave it.

  python scripts/render_list.py --face-model $WEIGHTS/face_detection_yunet_2023mar.onnx --out $PRIVATE/review_examples \
      --item "behave_fight|$RAW/behave/47300-58400.avi|137|150|$POSES/behave_1280/47300-58400.npz,..." --frames 6
"""
import argparse
import json
import pathlib
import sys

import cv2

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import render_missed as rm  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--item", action="append", required=True, help="name|video file|t0|t1|pose files (comma-separated)")
    ap.add_argument("--frames", type=int, default=6)
    ap.add_argument("--face-model")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.face_model and pathlib.Path(a.face_model).exists():
        rm.YUNET["det"] = cv2.FaceDetectorYN.create(str(a.face_model), "", (320, 320), 0.5, 0.3, 5000)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    facts, bad = {}, 0
    for spec in a.item:
        name, video, t0, t1, poses = spec.split("|")
        pose_files = [pathlib.Path(p) for p in poses.split(",") if p and pathlib.Path(p).exists()]
        r = rm.sheet(pathlib.Path(video), pose_files, float(t0), float(t1), a.frames, out / f"{name}.jpg")
        if r is None:
            print(f"{name}: no frame could be read from {video}")
            bad += 1
            continue
        facts[name] = dict(video=pathlib.Path(video).name, t0=float(t0), t1=float(t1), **r)
        print(f"{name}: {len(r['times'])} stills, {r['blurred_boxes']} boxes blurred, {r['faces_found']} faces found, "
              f"pose files {r['pose_files']}, largest blurred share {max(r['blurred_share']):.2f}")
    (out / "facts.json").write_text(json.dumps(facts, indent=1))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
