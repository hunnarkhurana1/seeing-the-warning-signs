"""Baseline (a): MIL on pre-extracted UCF-Crime clip features (no raw video needed).

Default input: the jinmang2 UCF-Crime I3D ten-crop release (`bash hpc/download_data.sh ucf_i3d`):
  <features>/train/<Video>_x264_i3d.npy   (10 crops, 32 segments, 2048)   1,610 videos
  <features>/test/<Video>_x264_i3d.npy    (T clips, 10 crops, 2048)       290 videos, 16 frames/clip
  <features>/ground_truth.json            per-frame 0/1 labels for every test video
Crops are averaged. Without split lists, every .npy in train/ and test/ is used.

  python scripts/train_mil.py --features $FEAT/ucf_crime_i3d \
      --gt-json $FEAT/ucf_crime_i3d/ground_truth.json

Other feature sets: one (T, D) .npy per video, split lists with one relative path per line,
and UCF's Temporal_Anomaly_Annotation_for_Testing_Videos.txt via --annotations
  "Abuse028_x264.mp4  Abuse  165  240  -1  -1"  (start/end frame pairs, -1 = none).
Videos whose name contains "Normal" are label 0, everything else label 1.
"""
import argparse
import json
import pathlib
import re
import sys

import numpy as np
import torch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import save_scores  # noqa: E402
from warning_signs.metrics import average_precision, roc_auc  # noqa: E402
from warning_signs.models.mil import MILScorer, average_crops, mil_ranking_loss, to_segments  # noqa: E402


def read_list(path):
    return [l.strip() for l in open(path) if l.strip()]


def split_files(root, split, list_path):
    if list_path:
        return read_list(list_path)
    return sorted(str(p.relative_to(root)) for p in (root / split).glob("*.npy"))


L2 = True


def load(root, rel):
    """Crop-averaged features, each vector scaled to unit length (Sultani et al. normalise every
    feature). Without it the model separated the training bags by feature size alone (abnormal
    2.16 vs normal 2.44 on average) and scored test videos at chance (26 Oct)."""
    f = average_crops(np.load(root / rel))
    return f / (np.linalg.norm(f, axis=-1, keepdims=True) + 1e-6) if L2 else f


def align(scores, n_frames, fpf):
    """Repeat clip scores to frames and trim or pad (with the last score) to n_frames."""
    s = np.repeat(scores, fpf)
    return s[:n_frames] if len(s) >= n_frames else np.pad(s, (0, n_frames - len(s)), mode="edge")


def is_normal(rel):
    return "normal" in rel.lower()


def read_annotations(path):
    ann = {}
    for line in open(path):
        parts = line.split()
        if len(parts) < 6:
            continue
        name = pathlib.Path(parts[0]).stem
        spans = [(int(parts[i]), int(parts[i + 1])) for i in (2, 4) if int(parts[i]) >= 0]
        ann[name] = spans
    return ann


def frame_labels_and_scores(feats, scores, spans, fpf):
    n = len(feats) * fpf
    y = np.zeros(n, np.int8)
    for s, e in spans:
        y[s:e + 1] = 1
    return y, np.repeat(scores, fpf)[:n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--features", required=True)
    ap.add_argument("--train-list", help="default: every .npy in <features>/train")
    ap.add_argument("--test-list", help="default: every .npy in <features>/test")
    ap.add_argument("--gt-json", help="per-frame test labels {file name: [0/1, ...]}")
    ap.add_argument("--annotations", help="UCF temporal annotation .txt (instead of --gt-json)")
    ap.add_argument("--frames-per-feature", type=int, default=16,
                    help="16 for the jinmang2 I3D release (checked against ground_truth.json)")
    ap.add_argument("--epochs", type=int, default=50)
    ap.add_argument("--batch", type=int, default=30)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="runs/mil")
    ap.add_argument("--save-scores", action="store_true",
                    help="write <out>/test_scores.pkl (clip scores) for scripts/evaluate.py")
    ap.add_argument("--fps", type=float, default=30.0, help="video frame rate (UCF-Crime: 30)")
    ap.add_argument("--video-prefix", default="ucf_", help="must match make_incidents.py ucf")
    ap.add_argument("--no-l2", action="store_true", help="do not scale features to unit length")
    args = ap.parse_args()
    if not (args.gt_json or args.annotations):
        ap.error("give --gt-json or --annotations for the test labels")
    global L2
    L2 = not args.no_l2

    torch.manual_seed(args.seed)
    rng = np.random.default_rng(args.seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    root = pathlib.Path(args.features)

    train = split_files(root, "train", args.train_list)
    abn = [to_segments(load(root, r)) for r in train if not is_normal(r)]
    nrm = [to_segments(load(root, r)) for r in train if is_normal(r)]
    abn, nrm = torch.tensor(np.stack(abn)), torch.tensor(np.stack(nrm))
    print(f"train: {len(abn)} abnormal, {len(nrm)} normal, feature dim {abn.shape[-1]}")

    model = MILScorer(abn.shape[-1]).to(dev)
    opt = torch.optim.Adagrad(model.parameters(), lr=args.lr, weight_decay=1e-3)
    steps = max(len(abn), len(nrm)) // args.batch
    for ep in range(args.epochs):
        model.train()
        tot = 0.0
        for _ in range(steps):
            a = abn[rng.integers(0, len(abn), args.batch)].to(dev)
            n = nrm[rng.integers(0, len(nrm), args.batch)].to(dev)
            loss = mil_ranking_loss(model(a), model(n))
            opt.zero_grad()
            loss.backward()
            opt.step()
            tot += loss.item()
        if (ep + 1) % 10 == 0:
            print(f"epoch {ep + 1}: loss {tot / max(steps, 1):.4f}", flush=True)

    # Frame-level evaluation (UCF-Crime convention): score every clip, repeat to frames.
    gt = json.load(open(args.gt_json)) if args.gt_json else None
    ann = read_annotations(args.annotations) if args.annotations else None
    model.eval()
    ys, ss, gaps, per_video = [], [], [], []
    clip_s = args.frames_per_feature / args.fps
    with torch.no_grad():
        for r in split_files(root, "test", args.test_list):
            feats = load(root, r)
            feats = feats[None] if feats.ndim == 1 else feats
            sc = model(torch.tensor(feats, dtype=torch.float32, device=dev)).cpu().numpy()
            vid = args.video_prefix + re.sub(r"_i3d$", "", pathlib.Path(r).stem)
            per_video.append(dict(video=vid, t0=np.arange(len(sc)) * clip_s,
                                  t1=(np.arange(len(sc)) + 1) * clip_s, scores=sc))
            if gt is not None:
                y = np.asarray(gt[pathlib.Path(r).name]).astype(np.int8)
                s = align(sc, len(y), args.frames_per_feature)
                gaps.append(abs(len(y) - len(sc) * args.frames_per_feature) / args.frames_per_feature)
            else:
                y, s = frame_labels_and_scores(feats, sc, ann.get(pathlib.Path(r).stem, []),
                                               args.frames_per_feature)
            ys.append(y)
            ss.append(s)
    if gaps:   # large gaps mean --frames-per-feature does not match the features
        print(f"label/feature length gap: median {np.median(gaps):.1f}, max {np.max(gaps):.1f} clips")
    y, s = np.concatenate(ys), np.concatenate(ss)
    print(f"frame-level AUC {roc_auc(y, s):.4f}   AP {average_precision(y, s):.4f}")
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), out / f"mil_seed{args.seed}.pt")
    if args.save_scores:   # clip scores in the shared format, ids matching make_incidents.py ucf
        save_scores(out / "test_scores.pkl", per_video)
        print(f"{len(per_video)} videos -> {out}/test_scores.pkl")


if __name__ == "__main__":
    main()
