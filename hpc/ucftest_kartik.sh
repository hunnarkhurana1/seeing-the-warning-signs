#!/usr/bin/env bash
# Run from Kartik's cluster account, by Kartik (they type their own password; no keys, no shared logins):
#   ssh -o PubkeyAuthentication=no <teammate>@<cluster-host> 'bash -l -s' < hpc/ucftest_kartik.sh
# The official UCF-Crime test set (hpc/ucftest.sh): a waiting loop in screen `wsucf` submits ONE GPU job as soon as
# the videos are downloaded: skeletons of the 140 anomaly and 150 normal videos, then the checker on each set once
# Hunnar's CPU prep of that set has passed (one 24 GB slice, limit 18 h, expected about 12 GPU-hours).
# Cancel: scancel $(cat /scratch/$USER/ws-shared/runs/vlm2/unseen/ucftest_job.txt); screen -S wsucf -X quit
set -euo pipefail
SHARED=/scratch/$USER/ws-shared
T=$SHARED/runs/vlm2/unseen/ucftest
echo "account: $(whoami) on $(hostname), $(date)"
cd "$SHARED/warning-signs" || { echo "CANNOT OPEN the shared folder"; exit 1; }
[ -r "$SHARED/weights/qwen3.5-9b/config.json" ] && [ -r "$SHARED/weights/yolo11m-pose.pt" ] || { echo "CANNOT READ the models"; exit 1; }
[ -x "$SHARED/venv/bin/python" ] || { echo "CANNOT USE the shared environment"; exit 1; }
mkdir -p "$T" && touch "logs/.write_test_$(whoami)" "$T/.write_test_$(whoami)" || { echo "CANNOT WRITE into the shared folder"; exit 1; }
echo "shared folder: read and write OK"
sshare -U -n -P -o Account,GrpTRESRaw 2>/dev/null | grep -o "gres/gpu=[0-9]*" | head -1 | sed 's/^/GPU-minutes used this month on this account: /' || true
if squeue -h -u "$(whoami)" -o %j 2>/dev/null | grep -q "^un-ucftest$"; then
  echo "an un-ucftest job is already queued or running: nothing new is submitted"; squeue -u "$(whoami)"; exit 0
fi
screen -S wsucf -X quit >/dev/null 2>&1 || true
screen -dmS wsucf bash -lc "cd $SHARED/warning-signs && source configs/shared.env && { for i in \$(seq 1 720); do [ -f $T/.fetch_ok ] && break; sleep 20; done; if [ -f $T/.fetch_ok ]; then SETS='ucftA ucftN' JOBNAME=un-ucftest JOBFILE=ucftest_job.txt GPU_LIMIT=${GPU_LIMIT:-18:00:00} WAIT_MIN=240 bash hpc/unseen.sh submit-multi; else echo 'gave up: the videos were not downloaded within 4 hours'; fi; } > logs/ucftest_chain.log 2>&1"
sleep 1; screen -ls | grep wsucf || echo "WARNING: the waiting loop did not start"
[ -f "$T/.fetch_ok" ] && echo "videos already downloaded: the job is submitted within 20 s" || echo "videos still downloading: the job is submitted as soon as they are complete"
echo "DONE (log: $SHARED/warning-signs/logs/ucftest_chain.log)"
