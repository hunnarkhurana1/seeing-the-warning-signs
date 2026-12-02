#!/usr/bin/env bash
# Run from a TEAMMATE'S cluster account, by its owner (they type their own password; no keys, no shared logins):
#   ssh <their user>@<cluster-host> 'bash -l -s' < hpc/shared_start.sh
# Everything it touches is in the shared workspace (AGENTS.md, Compute): code, environment, models, videos, results.
# It starts ONE GPU job for the friendly-footage set on that account's GPU budget (hpc/unseen.sh all-run; one slice,
# limit 2 h 15 min, expected about 1.5 h): skeletons, then the slice is held (GPU idle, at most 30 minutes) while the
# first account's CPU prep writes the targets and passes its dry run, then the checker (quick look + second look).
# Cancel: scancel <the job id printed below>
set -euo pipefail
SHARED=/scratch/$USER/ws-shared
UN=$SHARED/runs/vlm2/unseen/friendly
echo "account: $(whoami) on $(hostname), $(date)"
cd "$SHARED/warning-signs" || { echo "CANNOT OPEN the shared folder ($SHARED): ask its owner to check the access list"; exit 1; }
[ -r "$SHARED/weights/qwen3.5-9b/config.json" ] && [ -r "$SHARED/weights/yolo11m-pose.pt" ] || { echo "CANNOT READ the models"; exit 1; }
[ -x "$SHARED/venv/bin/python" ] || { echo "CANNOT USE the shared environment"; exit 1; }
touch logs/.write_test_$(whoami) "$UN/.write_test_$(whoami)" || { echo "CANNOT WRITE into the shared folder"; exit 1; }
echo "shared folder: read and write OK; $(ls "$SHARED/raw/friendly" | wc -l) videos"
source configs/shared.env
sshare -U -n -P -o Account,GrpTRESRaw 2>/dev/null | grep -o "gres/gpu=[0-9]*" | head -1 | sed 's/^/GPU-minutes used this month on this account: /' || true
# an earlier start of this script on this account: its skeleton job is kept (the new job follows it and skips
# the videos it finished), its waiting loop is stopped
old=$(cat "$UN/pose_job.txt" 2>/dev/null || true)
if squeue -h -u "$(whoami)" -o %j 2>/dev/null | grep -q -E "^un-friendly-(vlm|all)$"; then
  echo "a checker job of this account is already queued or running: nothing new is submitted"; squeue -u "$(whoami)"; exit 0
fi
DEP=
if [ -n "$old" ] && squeue -h -u "$(whoami)" -j "$old" -o %i 2>/dev/null | grep -q .; then
  DEP="--dependency=afterany:$old"; echo "the earlier skeleton job $old is still queued or running: the new job starts right after it"
fi
screen -S wsvlm -X quit >/dev/null 2>&1 && echo "stopped the earlier waiting loop" || true
SET=friendly DEP="$DEP" GPU_LIMIT=${GPU_LIMIT:-02:15:00} bash hpc/unseen.sh submit-all
sleep 2
squeue -u "$(whoami)" -o "%.10i %.18j %.9T %.12r %.8l %S"
echo "DONE: one GPU job is queued (skeletons -> wait for the prep -> checker)"
