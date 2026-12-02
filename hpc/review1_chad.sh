#!/usr/bin/env bash
# First real numbers for Review 1 (Mon 26 Oct), CPU only, so no GPU-hours:
# CHAD's released skeletons -> windows -> rules (d) and the interaction GNN -> recall at a
# false-alarm budget on CHAD's test split, plus synthetic look-alike flag rates.
# Submit once CHAD_Meta is downloaded (download_data.sh chad_meta):
#   sbatch --cpus-per-task=32 --mem=64G --time=04:00:00 hpc/cpu.sbatch bash hpc/review1_chad.sh
# Results: $RUNS/eval_review1/compare.md (copy it to the Mac for the slides).
# CHAD labels mark any anomaly (including running or falling), not only our precursors:
# present these as first numbers on real CCTV skeletons, not as the final evaluation.
# Prof. Sobti (23 Oct): no new datasets. So the GNN trains on CHAD only and the synthetic scenes
# are only a code check (SYNTH_TRAIN=1 adds them to training).
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/paths.env
W=${SLURM_CPUS_PER_TASK:-8}
CHAD="$DATA_ROOT/poses_public/chad"
ANN=$(find "$CHAD" -path '*/__MACOSX' -prune -o -type d -name annotations -print | head -1)
LAB=$(find "$CHAD" -path '*/__MACOSX' -prune -o -type d -name anomaly_labels -print | head -1)
SPL=$(find "$CHAD" -path '*/__MACOSX' -prune -o -type d -name splits -print | head -1)
L="$DATA_ROOT/labels"
mkdir -p "$L"
echo "annotations: $ANN | labels: $LAB | splits: $SPL"
[ -n "$ANN" ] && [ -n "$LAB" ] && [ -n "$SPL" ] || { echo "CHAD_Meta folders not found under $CHAD"; exit 1; }

echo "== 1. skeletons and incidents"
python scripts/convert_poses.py tecsar --annotations "$ANN" --labels-dir "$LAB" \
    --out "$POSES/chad" --prefix chad_ --fps 30
python scripts/make_incidents.py frames --labels-dir "$LAB" --fps 30 --prefix chad_ --out "$L/chad"

echo "== 2. splits: CHAD split 2 (anomalies in train and test); every 5th training video -> validation"
ids() { sed -e 's#.*/##' -e 's/\.[A-Za-z0-9]*$//' -e '/^\s*$/d' -e 's/^/chad_/' "$1"; }
ids "$SPL/train_split_2.txt" > "$L/chad_trainval.txt"
awk 'NR % 5 == 0' "$L/chad_trainval.txt" > "$L/chad_val.txt"
awk 'NR % 5 != 0' "$L/chad_trainval.txt" > "$L/chad_train.txt"
ids "$SPL/test_split_2.txt" > "$L/chad_test.txt"
wc -l "$L"/chad_train.txt "$L"/chad_val.txt "$L"/chad_test.txt
found=$(ls "$POSES/chad" | sed 's/\.npz$//' | sort | comm -12 - <(sort "$L/chad_test.txt") | wc -l)
echo "test ids with converted poses: $found"

echo "== 3. synthetic scenes (code check: look-alike flag rates)"
python scripts/make_synthetic.py --out "$POSES/synth" --labels "$L" --n 60

echo "== 4. windows"
python scripts/build_windows.py --poses "$POSES/chad" --out "$WINDOWS/chad" \
    --labels "$L/chad_incidents.csv" --workers "$W"
python scripts/build_windows.py --poses "$POSES/synth" --out "$WINDOWS/synth" \
    --labels "$L/synth_incidents.csv" --workers "$W"

echo "== 5. rules (d)"
for s in val test; do
  python scripts/run_heuristic.py --windows "$WINDOWS/chad" --ids "$L/chad_$s.txt" --top 0 \
      --save "$RUNS/rules/chad_$s.pkl"
done
python scripts/run_heuristic.py --windows "$WINDOWS/synth" --ids "$L/synth_test.txt" --top 0 \
    --save "$RUNS/rules/synth_test.pkl"

echo "== 6. interaction GNN on CHAD train (SYNTH_TRAIN=1 adds synthetic train)"
cp "$L/chad_train.txt" "$L/gnn_train.txt"
if [ "${SYNTH_TRAIN:-0}" = 1 ]; then cat "$L/synth_train.txt" >> "$L/gnn_train.txt"; fi
python scripts/train_gnn.py --windows "$WINDOWS/chad" "$WINDOWS/synth" --train-ids "$L/gnn_train.txt" \
    --val-ids "$L/chad_val.txt" --test-ids "$L/chad_test.txt" --epochs 15 \
    --out "$RUNS/gnn_chad" --save-scores
python scripts/score_gnn.py --ckpt "$RUNS/gnn_chad/gnn_seed0.pt" --windows "$WINDOWS/synth" \
    --ids "$L/synth_test.txt" --out "$RUNS/gnn_chad/synth_test.pkl"

echo "== 7. evaluation"
python scripts/evaluate.py --name rules --scores "$RUNS/rules/chad_test.pkl" \
    --labels "$L/chad_incidents.csv" --val-scores "$RUNS/rules/chad_val.pkl" \
    --out "$RUNS/eval_review1/rules"
python scripts/evaluate.py --name gnn --scores "$RUNS/gnn_chad/test_scores.pkl" \
    --labels "$L/chad_incidents.csv" --val-scores "$RUNS/gnn_chad/val_scores.pkl" \
    --out "$RUNS/eval_review1/gnn"
for m in rules gnn; do   # look-alike flag rates on synthetic test scenes (oracle thresholds)
  f="$RUNS/rules/synth_test.pkl"; [ "$m" = gnn ] && f="$RUNS/gnn_chad/synth_test.pkl"
  python scripts/evaluate.py --name "${m}_synthetic" --scores "$f" --labels "$L/synth_incidents.csv" \
      --lookalikes "$L/synth_lookalikes.csv" --budgets 50 200 1000 --out "$RUNS/eval_synth/$m"
done
python scripts/evaluate.py --compare "$RUNS/eval_review1"
echo "done: $RUNS/eval_review1/compare.md and $RUNS/eval_synth/*/summary.json"
