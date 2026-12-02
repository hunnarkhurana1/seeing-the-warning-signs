#!/usr/bin/env bash
# Pose overlays to check the 17 body points by eye (28 Oct), one CPU job, no GPU-hours:
#   sbatch --job-name=ws-overlays --cpus-per-task=4 --mem=8G --time=00:30:00 hpc/cpu.sbatch bash hpc/overlays.sh
# Actor datasets as they are; Snatch 1.0 (real, identifiable people) only with every head blurred.
# For each dataset: the clip with the most people, 6 frames in a grid and a 10-second video.
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/paths.env
O="$RUNS/overlays"
mkdir -p "$O"
python scripts/render_overlay.py --poses "$POSES/behave" --videos "$RAW/behave" --out "$O/behave" --clip 10
python scripts/render_overlay.py --poses "$POSES/bus_violence/Violence" --videos "$RAW/bus_violence/Violence" \
    --out "$O/bus_violence" --clip 10
python scripts/render_overlay.py --poses "$POSES/meva/2018-03-13" --videos "$RAW/meva/2018-03-13" \
    --out "$O/meva" --clip 10
python scripts/render_overlay.py --poses "$POSES/snatch" --videos "$PRIVATE/snatch" \
    --out "$O/snatch_heads_blurred" --clip 10 --blur-heads
ls -la "$O"
