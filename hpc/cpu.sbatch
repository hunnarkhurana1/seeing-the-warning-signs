#!/bin/bash
# Run any command on CPUs only. No GPU is requested, so it does not use the 30 GPU-hours a month
# (CPU and memory are not billed on the course account; confirm with the admins).
#   sbatch hpc/cpu.sbatch python scripts/build_windows.py --poses ... --out ... --workers 16
#   sbatch --cpus-per-task=32 --mem=64G hpc/cpu.sbatch python scripts/train_gnn.py ...
# There is no cpu partition: CPU-only jobs go to rtx without --gres.
# Compute nodes cannot load the python module ("unknown module", 26 Oct; the nse_alpha jobs hit it
# too), but the venv's python links to /opt/ohpc/pub/apps/python/3.13.5 and works without it.
#SBATCH --job-name=ws-cpu
#SBATCH --partition=rtx
# cn02 has no /opt/ohpc/pub/apps (no Python install, checked 26 Oct): every job there dies at once.
# cn04 came back on 28 Oct and killed job 6273 in 1 s without writing a log: excluded too.
#SBATCH --exclude=cn02,cn04
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G
#SBATCH --time=08:00:00
#SBATCH --output=logs/%x-%j.out

set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
source configs/paths.env
type module >/dev/null 2>&1 || source /etc/profile.d/lmod.sh
set +u; module load python 2>/dev/null || true; set -u
set +u; source "$VENV/bin/activate"; set -u
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"
export HF_HUB_OFFLINE=1                 # compute nodes have no internet
export CUDA_VISIBLE_DEVICES=""          # make sure nothing tries to use a GPU
echo "job $SLURM_JOB_ID on $(hostname) (CPU only, $SLURM_CPUS_PER_TASK cores), started $(date)"
"$@"
echo "finished $(date)"
