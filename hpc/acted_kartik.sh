#!/usr/bin/env bash
# Run from Kartik's cluster account, by Kartik (they type their own password; no keys, no shared logins):
#   ssh -o PubkeyAuthentication=no <teammate>@<cluster-host> 'bash -l -s' < hpc/acted_kartik.sh
# Two acted / staged harassment-style test sets (27 Nov; user: "queue both of them right after the things finish"):
# the extended SHV dataset (600 short clips, harassment vs hugging/talking/walking) and UT-Interaction (20 one-minute
# videos, acted push/kick/punch among handshakes/hugs/pointing). A waiting loop in screen `wsacted` submits ONE GPU
# job (`un-acted`: skeletons of both sets, then the checker once Hunnar's CPU prep of each set has passed; one slice,
# limit 3 h, expected about 1-1.5 GPU-hours) as soon as the UCF-Crime job (17632) has left the queue and the data
# are ready. It gives up after 30 hours.
# Cancel: scancel $(cat /scratch/$USER/ws-shared/runs/vlm2/unseen/acted_job.txt); screen -S wsacted -X quit
set -euo pipefail
SHARED=/scratch/$USER/ws-shared
A=$SHARED/runs/vlm2/unseen/acted
AFTER=${AFTER:-17632}
echo "account: $(whoami) on $(hostname), $(date)"
cd "$SHARED/warning-signs" || { echo "CANNOT OPEN the shared folder"; exit 1; }
[ -r "$SHARED/weights/qwen3.5-9b/config.json" ] || { echo "CANNOT READ the models"; exit 1; }
mkdir -p "$A" && touch "logs/.write_test_$(whoami)" "$A/.write_test_$(whoami)" || { echo "CANNOT WRITE into the shared folder"; exit 1; }
echo "shared folder: read and write OK"
sshare -U -n -P -o Account,GrpTRESRaw 2>/dev/null | grep -o "gres/gpu=[0-9]*" | head -1 | sed 's/^/GPU-minutes used this month on this account: /' || true
squeue -u "$(whoami)" -o "%.10i %.14j %.9T %.10M %.10l" || true
if squeue -h -u "$(whoami)" -o %j 2>/dev/null | grep -q "^un-acted$"; then echo "an un-acted job is already queued or running: nothing new"; exit 0; fi
screen -S wsacted -X quit >/dev/null 2>&1 || true
screen -dmS wsacted bash -lc "cd $SHARED/warning-signs && source configs/shared.env && { for i in \$(seq 1 5400); do if [ -z \"\$(squeue -h -j $AFTER -o %T 2>/dev/null)\" ] && [ -f $A/.data_ok ]; then break; fi; sleep 20; done; if [ -z \"\$(squeue -h -j $AFTER -o %T 2>/dev/null)\" ] && [ -f $A/.data_ok ]; then SETS='shv utint' JOBNAME=un-acted JOBFILE=acted_job.txt GPU_LIMIT=${GPU_LIMIT:-03:00:00} WAIT_MIN=120 bash hpc/unseen.sh submit-multi; else echo 'gave up after 30 hours'; fi; } > logs/acted_chain.log 2>&1"
sleep 1; screen -ls | grep wsacted || echo "WARNING: the waiting loop did not start"
echo "DONE: the job is submitted by itself once job $AFTER has finished and the data are ready (log: $SHARED/warning-signs/logs/acted_chain.log)"
