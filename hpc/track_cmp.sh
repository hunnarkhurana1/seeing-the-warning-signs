#!/usr/bin/env bash
# Tracker comparison (28 Oct): which tracker settings keep each person's ID best, scored against
# MOT17/MOT20 and BEHAVE ground truth (scripts/detect_cache.py, then scripts/track_compare.py).
#   quick test (login node, CPU, about 1 min):  bash hpc/track_cmp.sh smoke
#   GPU (about 30 min): detections + appearance vectors, two processes sharing one 24 GB slice
#     sbatch --job-name=trk-det --time=01:30:00 hpc/run.sbatch bash hpc/track_cmp.sh detect
#   CPU (unbilled; waits for the GPU job):
#     sbatch --job-name=trk-cmp --cpus-per-task=4 --time=03:00:00 --dependency=afterok:JOBID \
#         hpc/cpu.sbatch bash hpc/track_cmp.sh compare
# Outputs in $RUNS/track_cmp: dets/*.npz (detections, about 2 GB) and results.md.
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/paths.env
D=$RUNS/track_cmp
M=$RAW/mot
MOT=("$M"/MOT17/train/MOT17-0{2,4,9}-FRCNN "$M"/MOT20/train/MOT20-0{1,2,3,5})
BEHAVE=()                                       # the 7 BEHAVE videos that have ground truth
for x in "$RAW"/behave/*.xgtf; do b=$(basename "$x" .xgtf); BEHAVE+=("$RAW/behave/${b%F}.avi"); done
det() { python scripts/detect_cache.py --weights "$WEIGHTS/yolo11m-pose.pt" --embed "$@"; }

case "${1:-}" in
smoke)
  type module >/dev/null 2>&1 || source /etc/profile.d/lmod.sh
  set +u; module load python 2>/dev/null || true; source "$VENV/bin/activate"; set -u
  export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4      # login node: stay small
  rm -rf "$D/smoke"
  det --device cpu --max-frames 5 --out "$D/smoke/dets" "$M/MOT17/train/MOT17-09-FRCNN" "${BEHAVE[0]}"
  python scripts/track_compare.py --dets "$D/smoke/dets" --mot "$M" --behave "$RAW/behave" \
      --out "$D/smoke/results.md" --jobs 2
  python tests/test_pipeline.py
  ;;
detect)
  OMP_NUM_THREADS=2 det --out "$D/dets" "${MOT[@]}" > logs/trk-det-mot.log 2>&1 &
  p=$!
  OMP_NUM_THREADS=2 det --out "$D/dets" "${BEHAVE[@]}"
  wait $p || { cat logs/trk-det-mot.log; echo "MOT detection failed"; exit 1; }
  cat logs/trk-det-mot.log
  du -sh "$D/dets"
  ;;
compare)
  python scripts/track_compare.py --dets "$D/dets" --mot "$M" --behave "$RAW/behave" \
      --out "$D/results.md" --jobs "${SLURM_CPUS_PER_TASK:-4}"
  ;;
*)
  echo "usage: bash hpc/track_cmp.sh smoke|detect|compare"; exit 2 ;;
esac
