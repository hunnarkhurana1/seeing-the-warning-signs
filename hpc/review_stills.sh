#!/usr/bin/env bash
# Stills for the 27 Nov review slides (CPU, a few seconds): BEHAVE (a fight caught; people walking together that
# the trained scorer flagged and the scorer with friendly negatives did not) and one AIRTLab staged fight that the
# quick look dropped (the lowest-numbered held-out fight clip with a quick answer of 0.1-0.2 and a second-look
# assault answer of 0.5 or more). Faces blurred. Output: $PRIVATE/review_examples (only these JPEGs leave the HPC).
#   sbatch --time=00:15:00 --cpus-per-task=4 --mem=8G --exclude=cn04 hpc/cpu.sbatch bash hpc/review_stills.sh
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/paths.env
WS=/scratch/$USER/ws-shared
B=$RAW/behave; BP=$POSES/behave_1280; BU=$POSES/untracked/behave_1280
F=$WS/raw/friendly; FP=$POSES/friendly_1280; FU=$WS/poses/untracked/friendly_1280
OUT=$PRIVATE/review_examples; rm -rf "$OUT"
python scripts/render_list.py --face-model "$WEIGHTS/face_detection_yunet_2023mar.onnx" --out "$OUT" --frames 6 \
  --item "behave_fight_caught|$B/47300-58400.avi|137|150|$BP/47300-58400.npz,$BU/47300-58400.npz" \
  --item "behave_walk_flagged|$B/18000-23700.avi|52|62|$BP/18000-23700.npz,$BU/18000-23700.npz" \
  --item "behave_split_flagged|$B/1-11200.avi|232|238|$BP/1-11200.npz,$BU/1-11200.npz" \
  --item "airtlab_fight_dropped|$F/air_v_c1_011.mp4|0|5|$FP/air_v_c1_011.npz,$FU/air_v_c1_011.npz"
chmod -R go-rwx "$OUT"; ls -la "$OUT"
