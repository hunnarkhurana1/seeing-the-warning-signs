#!/usr/bin/env bash
# HPC session 2 (Tue 27 Oct), approved by Hunnar in chat; Karthik's MEVA part runs on Hunnar's account.
# Two chains, each in its own screen on the login node (they download from different servers):
#   screen -dmS ws2a bash hpc/session2.sh main     # pose jobs for BEHAVE + Bus Violence; HuVAD, Snatch 1.0, IITB
#   screen -dmS ws2b bash hpc/session2.sh meva     # MEVA 2018-03-13, then its pose job
#   watch: tail -f logs/session2-*.log      stop: screen -S ws2a -X quit; scancel <job id from the log>
# Pose jobs: YOLO11m-pose at 960 px, one 1g.24gb slice each, one GPU at a time (the course limit).
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p logs
chain=${1:?main or meva}
exec >> "logs/session2-$chain.log" 2>&1
source configs/paths.env
step() { echo; echo "== $(date '+%H:%M:%S') $*"; }
get() {   # one dataset per call, so one failed download does not stop the others
  step "download $1"
  if bash hpc/download_data.sh "$1" > "logs/dl_$1.log" 2>&1; then echo "$1 ok"; tail -2 "logs/dl_$1.log"
  else echo "$1 FAILED (logs/dl_$1.log)"; tail -5 "logs/dl_$1.log"; return 1; fi
}
pose() {  # name videos out stride shards
  step "pose job: $1 (stride $4, $5 shard(s))"
  sbatch --job-name="pose-$1" --array="0-$(($5 - 1))%1" \
      --export=ALL,VIDEOS="$2",OUT="$3",STRIDE="$4" hpc/extract_pose.sbatch
}

if [ "$chain" = main ]; then
  pose behave "$RAW/behave" "$POSES/behave" 1 1
  pose bus "$RAW/bus_violence" "$POSES/bus_violence" 1 1
  get huvad
fi
if [ "$chain" = main ] || [ "$chain" = rest ]; then   # rest: restart after the first pose jobs
  get snatch && pose snatch "$PRIVATE/snatch" "$POSES/snatch" 1 2
  get iitb_corridor            # password-protected archives: unpacked next session
elif [ "$chain" = meva ]; then
  export MEVA_DATE=2018-03-13 MEVA_EXCLUDE="G474 G475 G476 G479"
  get meva && pose meva-0313 "$RAW/meva/2018-03-13" "$POSES/meva/2018-03-13" 2 4
fi
step "chain $chain done"; squeue -u "$USER"
