#!/usr/bin/env bash
# Detector bake-off (28 Oct), one GPU job (about 30-40 min on a 24 GB slice, about 0.6 GPU-h):
#   sbatch --job-name=det-bake --time=01:30:00 hpc/run.sbatch bash hpc/det_bakeoff.sh
# Weights first, on the login node (compute nodes have no internet):
#   for m in yolo11x-pose yolo11m; do wget -c -q -O $WEIGHTS/$m.pt \
#     https://github.com/ultralytics/assets/releases/download/v8.3.0/$m.pt; done
# A 3-frame pass runs the whole script before the full run. Results: $RUNS/det_bakeoff/results.md
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/paths.env
R=$RUNS/det_bakeoff
args=(--weights "$WEIGHTS" --mot "$RAW/mot" --behave "$RAW/behave")
mkdir -p "$R"
echo "== quick pass: 3 frames per sequence"
python scripts/detector_bakeoff.py "${args[@]}" --out "$R/smoke" --max-frames 3 | tail -12
echo "== full run"
python scripts/detector_bakeoff.py "${args[@]}" --out "$R"
