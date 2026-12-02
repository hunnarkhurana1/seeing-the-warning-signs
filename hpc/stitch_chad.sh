#!/usr/bin/env bash
# Stitching on CHAD (28 Oct), one CPU job (no GPU-hours):
#   sbatch --job-name=ws-stitch --cpus-per-task=8 --mem=32G --time=01:00:00 hpc/cpu.sbatch bash hpc/stitch_chad.sh
# Joins broken tracks in CHAD's released skeletons (src/warning_signs/tracking.py; the tracker comparison
# of 28 Oct found it cuts ID switches 30-40%), rebuilds the windows, then
#   (a) scores the stitched validation and test videos with the Review 1 graph model, and
#   (b) retrains the graph model with seeds 0-2 on the original and on the stitched windows,
#       so a difference is not just training noise.
# Thresholds always come from validation. Results: $RUNS/stitch_chad/eval/compare.md
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/paths.env
W=${SLURM_CPUS_PER_TASK:-8}
L="$DATA_ROOT/labels"; R="$RUNS/stitch_chad"
mkdir -p "$R/eval"

echo "== 1. stitch CHAD's tracks, rebuild windows"
python scripts/stitch_poses.py --poses "$POSES/chad" --out "$POSES/chad_stitched" --workers "$W"
python scripts/build_windows.py --poses "$POSES/chad_stitched" --out "$WINDOWS/chad_stitched" \
    --labels "$L/chad_incidents.csv" --workers "$W" > "$R/build_windows.log"
tail -2 "$R/build_windows.log"

ev() {   # name, test scores, validation scores
  python scripts/evaluate.py --name "$1" --scores "$2" --labels "$L/chad_incidents.csv" \
      --val-scores "$3" --out "$R/eval/$1"
}

echo "== 2. Review 1 model on stitched validation and test"
for s in val test; do
  python scripts/score_gnn.py --ckpt "$RUNS/gnn_chad/gnn_seed0.pt" --windows "$WINDOWS/chad_stitched" \
      --ids "$L/chad_$s.txt" --out "$R/review1_model_$s.pkl"
done
ev review1-model-original "$RUNS/gnn_chad/test_scores.pkl" "$RUNS/gnn_chad/val_scores.pkl"
ev review1-model-stitched "$R/review1_model_test.pkl" "$R/review1_model_val.pkl"

echo "== 3. retrain on original and stitched windows, seeds 0-2"
for s in 0 1 2; do
  for v in original stitched; do
    win="$WINDOWS/chad"; [ "$v" = stitched ] && win="$WINDOWS/chad_stitched"
    echo "-- $v, seed $s"
    python scripts/train_gnn.py --windows "$win" --train-ids "$L/chad_train.txt" --val-ids "$L/chad_val.txt" \
        --test-ids "$L/chad_test.txt" --epochs 15 --seed "$s" --out "$R/gnn_${v}_s$s" --save-scores | tail -4
    ev "retrained-$v-seed$s" "$R/gnn_${v}_s$s/test_scores.pkl" "$R/gnn_${v}_s$s/val_scores.pkl"
  done
done
python scripts/evaluate.py --compare "$R/eval"
echo "done: $R/eval/compare.md"
