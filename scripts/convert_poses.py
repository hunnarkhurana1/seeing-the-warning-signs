"""Convert released skeleton annotations into our pose .npz format (see pose_extract.py),
so they go through build_windows / heuristic / GNN / evaluation without any GPU time.

  tecsar   CHAD and HuVAD (UNC Charlotte TeCSAR lab): one .pkl per video holding
           {frame_number: {person_id: [box XYWH, keypoints XYC]}} (COCO-17, HRNet poses).
           Optional --labels-dir with the per-frame anomaly .npy files gives n_frames.

  python scripts/convert_poses.py tecsar --annotations $DATA_ROOT/poses_public/chad/CHAD_Meta/annotations \
      --labels-dir $DATA_ROOT/poses_public/chad/CHAD_Meta/anomaly_labels \
      --out $POSES/chad --prefix chad_ --fps 30
  python scripts/convert_poses.py tecsar --annotations $DATA_ROOT/poses_public/huvad --out $POSES/huvad \
      --prefix huvad_ --fps 30 --width 1280 --height 720

Output files are named <prefix><stem>.npz. Use the same prefix in make_incidents.py and
build_windows.py --prefix "" (the prefix is already in the file name).
"""
import argparse
import pathlib
import pickle

import numpy as np


def _key_int(k):
    try:
        return int(k)
    except (TypeError, ValueError):
        return int(float(str(k).strip()))


def tecsar_to_arrays(ann, fps, width, height, n_frames=None):
    """{frame: {pid: [box_xywh, kpts_xyc]}} -> dict in the pose_extract format."""
    ids = {}
    rows = {k: [] for k in ("frame", "track_id", "box", "box_conf", "kpt", "kpt_conf")}
    max_frame = -1
    for fk in sorted(ann, key=_key_int):
        f = _key_int(fk)
        people = ann[fk] or {}
        for pid, val in people.items():
            box = np.asarray(val[0], np.float32).ravel()[:4]
            kp = np.asarray(val[1], np.float32).ravel()
            if box.size < 4 or kp.size < 51:
                continue
            kp = kp[:51].reshape(17, 3)
            tid = ids.setdefault(pid, len(ids) + 1)
            x, y, w, h = box
            rows["frame"].append(f)
            rows["track_id"].append(tid)
            rows["box"].append([x, y, x + w, y + h])
            rows["kpt"].append(kp[:, :2])
            rows["kpt_conf"].append(kp[:, 2])
            rows["box_conf"].append(float(kp[:, 2].mean()))
            max_frame = max(max_frame, f)
    out = {
        "frame": np.asarray(rows["frame"], np.int32),
        "track_id": np.asarray(rows["track_id"], np.int32),
        "box": np.asarray(rows["box"], np.float32).reshape(-1, 4),
        "box_conf": np.asarray(rows["box_conf"], np.float32),
        "kpt": np.asarray(rows["kpt"], np.float32).reshape(-1, 17, 2),
        "kpt_conf": np.asarray(rows["kpt_conf"], np.float32).reshape(-1, 17),
    }
    out.update(fps=float(fps), width=int(width), height=int(height),
               n_frames=int(n_frames if n_frames else max_frame + 1))
    return out


def cmd_tecsar(a):
    root, out = pathlib.Path(a.annotations), pathlib.Path(a.out)
    labels = {}
    if a.labels_dir:
        labels = {p.stem: p for p in pathlib.Path(a.labels_dir).rglob("*.npy")}
    files = sorted(p for p in root.rglob("*") if p.suffix in (".pkl", ".pickle"))
    print(f"{len(files)} annotation files under {root}")
    total = 0
    for k, f in enumerate(files):
        dst = out / f"{a.prefix}{f.stem}.npz"
        if dst.exists() and not a.overwrite:
            continue
        with open(f, "rb") as fh:
            ann = pickle.load(fh)
        n = len(np.load(labels[f.stem])) if f.stem in labels else None
        arr = tecsar_to_arrays(ann, a.fps, a.width, a.height, n)
        dst.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(dst, **arr)
        total += arr["n_frames"]
        if k < 3 or (k + 1) % 50 == 0:
            print(f"[{k + 1}/{len(files)}] {dst.name}: {len(arr['frame'])} person-frames, "
                  f"{len(np.unique(arr['track_id']))} tracks, {arr['n_frames']} frames", flush=True)
    print(f"done: {total} frames = {total / a.fps / 3600:.1f} hours of footage")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tecsar")
    t.add_argument("--annotations", required=True)
    t.add_argument("--labels-dir", default=None)
    t.add_argument("--out", required=True)
    t.add_argument("--prefix", default="")
    t.add_argument("--fps", type=float, default=30.0)
    t.add_argument("--width", type=int, default=1920)
    t.add_argument("--height", type=int, default=1080)
    t.add_argument("--overwrite", action="store_true")
    a = ap.parse_args()
    {"tecsar": cmd_tecsar}[a.cmd](a)


if __name__ == "__main__":
    main()
