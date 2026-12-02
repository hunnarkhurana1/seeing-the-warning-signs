#!/usr/bin/env bash
# Pose accuracy check (28 Oct), one CPU job (no GPU-hours):
#   sbatch --job-name=ws-posecheck --cpus-per-task=32 --mem=64G --time=03:00:00 hpc/cpu.sbatch bash hpc/pose_check.sh
# Part 1, do pose errors pile up? Damage the CHAD test skeletons on purpose (lost joints, position
#   noise, missed detections, broken tracks), rebuild the windows and score them with the trained graph
#   model, using thresholds from the clean validation set. Compare with the clean run.
# Part 2, quality of our own skeletons (BEHAVE, Bus Violence, Snatch 1.0, MEVA) next to CHAD's released ones.
# Results: $RUNS/pose_check/eval/compare.md and $RUNS/pose_check/quality.md
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/paths.env
W=${SLURM_CPUS_PER_TASK:-8}
L="$DATA_ROOT/labels"; R="$RUNS/pose_check"; CK="$RUNS/gnn_chad/gnn_seed0.pt"
mkdir -p "$R/eval"

python scripts/evaluate.py --name clean --scores "$RUNS/gnn_chad/test_scores.pkl" \
    --labels "$L/chad_incidents.csv" --val-scores "$RUNS/gnn_chad/val_scores.pkl" --out "$R/eval/clean"

damage() {   # name, then corrupt_poses.py options
  local name=$1; shift
  echo "== $name: $*"
  python scripts/corrupt_poses.py --poses "$POSES/chad" --ids "$L/chad_test.txt" \
      --out "$POSES/chad_corrupt/$name" "$@"
  python scripts/build_windows.py --poses "$POSES/chad_corrupt/$name" --out "$WINDOWS/chad_corrupt/$name" \
      --labels "$L/chad_incidents.csv" --workers "$W"
  python scripts/score_gnn.py --ckpt "$CK" --windows "$WINDOWS/chad_corrupt/$name" \
      --ids "$L/chad_test.txt" --out "$R/$name.pkl"
  python scripts/evaluate.py --name "$name" --scores "$R/$name.pkl" --labels "$L/chad_incidents.csv" \
      --val-scores "$RUNS/gnn_chad/val_scores.pkl" --out "$R/eval/$name"
}
damage lost-joints-10 --drop-joints 0.1
damage lost-joints-30 --drop-joints 0.3
damage noise-5pct --jitter 0.05
damage noise-15pct --jitter 0.15
damage missed-10 --miss 0.1
damage missed-30 --miss 0.3
damage tracks-break-10s --break-every 10
damage tracks-break-3s --break-every 3
python scripts/evaluate.py --compare "$R/eval"

echo "== skeleton quality"
python scripts/pose_quality.py --out "$R/quality.md" chad-released="$POSES/chad" behave="$POSES/behave" \
    bus-violence="$POSES/bus_violence" snatch="$POSES/snatch" meva="$POSES/meva/2018-03-13"
echo "done: $R/eval/compare.md, $R/quality.md"
