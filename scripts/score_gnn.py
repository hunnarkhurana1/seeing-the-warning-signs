"""Score any window set with a trained interaction GNN (checkpoint from train_gnn.py).

Used for footage the model never trained on: long normal footage for the false-alarm rate
(HuVAD, CHAD normal videos, MEVA), and the transfer test sets (Snatch 1.0, IITB-Corridor,
ExtrAnom, our staged clips). Writes the shared score format for scripts/evaluate.py.

  python scripts/score_gnn.py --ckpt $RUNS/gnn/gnn_seed0.pt --windows $WINDOWS/huvad \
      --out $RUNS/gnn/huvad.pkl [--ids list.txt]
"""
import argparse
import pathlib
import pickle
import sys

import torch

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
from train_gnn import normalise, score_videos  # noqa: E402
from warning_signs.evaluation import save_scores  # noqa: E402
from warning_signs.models.interaction_gnn import build_model  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--windows", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", help="only these video ids (one per line)")
    args = ap.parse_args()

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    ckpt = torch.load(args.ckpt, map_location=dev, weights_only=False)
    model = build_model(ckpt).to(dev)

    # Windows built after the checkpoint's features were fixed may have more columns; normalise() keeps the
    # checkpoint's own (features.fit_width), so old models still score new window files.
    keep = set(l.strip() for l in open(args.ids) if l.strip()) if args.ids else None
    videos = {}
    for f in sorted(pathlib.Path(args.windows).rglob("*.pkl")):
        wins = pickle.load(open(f, "rb"))
        if wins and (keep is None or wins[0]["video"] in keep):
            videos[wins[0]["video"]] = normalise(wins, ckpt["edge_stats"], ckpt["node_stats"])
    scored = score_videos(model, videos, dev)
    pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    save_scores(args.out, scored)
    hours = sum(float(v["t1"].max()) for v in scored if len(v["t1"])) / 3600
    print(f"{len(scored)} videos ({hours:.1f} h) -> {args.out}")


if __name__ == "__main__":
    main()
