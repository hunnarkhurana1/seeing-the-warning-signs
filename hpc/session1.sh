#!/usr/bin/env bash
# HPC session 1 (Mon 26 Oct), approved by Hunnar in chat. Runs on the login node inside screen, so it
# keeps going when the laptop closes:
#   screen -dmS ws bash hpc/session1.sh          (SKIP_SETUP=1 once setup_env.sh has succeeded)
#   watch: tail -f logs/session1.log        stop: screen -S ws -X quit; scancel <job id from the log>
# 1. environment; 2. downloads one dataset at a time, submitting each job as soon as its data is in
# place: CHAD -> Review 1 job (CPU) and the tests (CPU), BEHAVE -> pose-speed benchmark (GPU, 1 h
# limit), UCF-Crime I3D -> MIL baseline (CPU); then Bus Violence and HuVAD for later sessions.
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p logs
exec >> logs/session1.log 2>&1
source configs/paths.env
step() { echo; echo "== $(date '+%H:%M:%S') $*"; }
get() {   # one dataset per call, so one failed download does not stop the others
  step "download $1"
  if bash hpc/download_data.sh "$1" > "logs/dl_$1.log" 2>&1; then echo "$1 ok"; tail -2 "logs/dl_$1.log"
  else echo "$1 FAILED (logs/dl_$1.log)"; tail -5 "logs/dl_$1.log"; return 1; fi
}

if [ "${SKIP_SETUP:-0}" != 1 ]; then
  step "setup_env.sh"
  if ! bash hpc/setup_env.sh > logs/setup_env.log 2>&1; then
    echo "setup FAILED (logs/setup_env.log)"; tail -20 logs/setup_env.log; exit 1
  fi
  tail -4 logs/setup_env.log
fi

if get chad_meta; then
  step "Review 1 job (CPU)"
  sbatch --job-name=ws-review1 --cpus-per-task=32 --mem=64G --time=04:00:00 hpc/cpu.sbatch bash hpc/review1_chad.sh
fi

step "tests (CPU job)"
sbatch --job-name=ws-tests --time=00:20:00 --cpus-per-task=4 --mem=8G hpc/cpu.sbatch python -m pytest tests -q

get behave
vids=() wts=()
[ -f "$RAW/behave/1-11200.avi" ] && vids+=("$RAW/behave/1-11200.avi")
bus=$(find "$RAW/bus_violence" -type f \( -iname '*.mp4' -o -iname '*.avi' \) 2>/dev/null | sort | head -1)
[ -n "$bus" ] && vids+=("$bus")
for w in yolo11m-pose yolo26m-pose; do [ -f "$WEIGHTS/$w.pt" ] && wts+=("$WEIGHTS/$w.pt"); done
if [ ${#vids[@]} -gt 0 ] && [ ${#wts[@]} -gt 0 ]; then
  step "pose-speed benchmark (GPU)"
  sbatch --job-name=ws-bench --time=01:00:00 --cpus-per-task=8 --mem=32G hpc/run.sbatch \
      python scripts/bench_pose.py --videos "${vids[@]}" --weights "${wts[@]}" --imgsz 640 960
fi

if get ucf_i3d; then
  step "MIL baseline (CPU)"
  sbatch --job-name=ws-mil hpc/cpu.sbatch python scripts/train_mil.py --features "$FEAT/ucf_crime_i3d" \
      --gt-json "$FEAT/ucf_crime_i3d/ground_truth.json" --save-scores --out "$RUNS/mil"
fi

get bus_violence
get huvad
step "all steps done"; squeue -u "$USER"
