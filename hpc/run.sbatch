#!/bin/bash
# Run any command on one GPU slice (charged to the course account: ~30 GPU-hours a month):
#   sbatch hpc/run.sbatch python scripts/train_mil.py --features $FEAT/ucf_crime_i3d --gt-json $FEAT/ucf_crime_i3d/ground_truth.json
#   sbatch hpc/run.sbatch python -m pytest tests
# 48 GB slice instead (same GPU-hour cost on the course account, only 2 exist). The 48 GB slices are on
# cn02, which had no Python install on 26 Oct (/opt/ohpc/pub/apps missing): check before using them.
#   sbatch --gres=gpu:2g.48gb:1 hpc/run.sbatch ...
# Course limits (checked 2026-10-07): 36 h per job, 1 GPU in use at a time, 2 running jobs.
# Compute nodes cannot load the python module ("unknown module", 26 Oct; the nse_alpha jobs hit it
# too), but the venv's python links to /opt/ohpc/pub/apps/python/3.13.5 and works without it.
#SBATCH --job-name=ws
#SBATCH --partition=rtx
#SBATCH --gres=gpu:1g.24gb:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=logs/%x-%j.out

set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
source configs/paths.env
type module >/dev/null 2>&1 || source /etc/profile.d/lmod.sh
set +u; module load python 2>/dev/null || true; set -u
set +u; source "$VENV/bin/activate"; set -u
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"
export HF_HUB_OFFLINE=1                 # compute nodes have no internet; use the login-node cache
echo "job $SLURM_JOB_ID on $(hostname), started $(date)"
nvidia-smi --query-gpu=name,memory.total --format=csv || true
"$@"
echo "finished $(date)"
