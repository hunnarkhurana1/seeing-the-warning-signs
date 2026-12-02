#!/bin/bash
# Pose extraction as a Slurm array of shards:
#   sbatch --export=ALL,VIDEOS=$RAW/bus_violence,OUT=$POSES/bus_violence hpc/extract_pose.sbatch
#   (add STRIDE=2 to process every 2nd frame, and --array=0-0 for a single shard)
# Settings from the detector bake-off and tracker comparison (28 Oct): IMGSZ=1280 CONF=0.1 TRACKER=none
# (every box kept untracked; scripts/track_poses.py tracks on CPU afterwards). SKIP_EMPTY=5 looks at one
# frame every 5 s first and skips videos where nobody is seen. EXTRA_ARGS is passed on as it is
# (13 Nov: "--enhance --tiles --only FILE" for the re-detection of item 5).
# The course account allows only 1 GPU in use at a time, so shards run one after another (%1).
# Sharding still helps: a failed or timed-out shard can be resubmitted alone
# (sbatch --array=2 ...), and finished videos are skipped on re-runs.
# Time the first shard before running a big dataset; each GPU-hour comes out of ~30 a month.
# Compute nodes cannot load the python module ("unknown module", 26 Oct; the nse_alpha jobs hit it
# too), but the venv's python links to /opt/ohpc/pub/apps/python/3.13.5 and works without it.
#SBATCH --job-name=pose
#SBATCH --partition=rtx
#SBATCH --gres=gpu:1g.24gb:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --array=0-3%1
#SBATCH --output=logs/%x-%A_%a.out

set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
source configs/paths.env
type module >/dev/null 2>&1 || source /etc/profile.d/lmod.sh
set +u; module load python 2>/dev/null || true; set -u
set +u; source "$VENV/bin/activate"; set -u
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"
export HF_HUB_OFFLINE=1                 # compute nodes have no internet; weights come from $WEIGHTS
nvidia-smi --query-gpu=name,memory.total --format=csv || true

python -m warning_signs.pose_extract --videos "$VIDEOS" --out "$OUT" \
  --weights "$WEIGHTS/yolo11m-pose.pt" \
  --shard "$SLURM_ARRAY_TASK_ID" --num-shards "$SLURM_ARRAY_TASK_COUNT" --imgsz "${IMGSZ:-960}" \
  --stride "${STRIDE:-1}" --conf "${CONF:-0.25}" --tracker "${TRACKER:-bytetrack.yaml}" --skip-empty "${SKIP_EMPTY:-0}" \
  ${EXTRA_ARGS:-}
