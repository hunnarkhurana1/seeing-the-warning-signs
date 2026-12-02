#!/usr/bin/env bash
# A test on data no part of the system has seen (26 Nov; user: "test our model on a dataset that it has never
# seen ... just to see the results", "UCF-Crime part only", "Run the existing model ... and then the new model").
#
# UCF-Crime (Sultani et al., CVPR 2018; real CCTV, 320x240, 30 frames/s). Nothing here was ever trained, chosen or
# tuned on it. Subset fixed before any result (configs/ucf_crime_picks, made from the zips' indexes): per class
# the 25 lowest-numbered videos of at most 40 MB (about 3 minutes) of Abuse, Assault, Fighting and Robbery, and
# the 60 lowest-numbered such videos of the official normal test videos: 160 videos, 2.4 GB, about 3.3 hours.
# The videos go through the same steps as IITB-Corridor did (hpc/vlm2.sh prep-run): poses at 1280 px on every
# second frame, OC-SORT + stitching, windows at 2/4/8/16 s (relaxed pairing, no vehicle or re-detection step),
# the combined skeleton model (12 runs, max over lengths, mean of seeds, persistence), VLM targets.
# Two systems are scored, each with the alarm line it was given on OUR validation data (30 false alarms per
# camera-day, street folds A and B); nothing is set on UCF-Crime:
#   before  agree_gate_g9_s: quick look (Qwen3.5-9B, snatching question) and Review 4's general question
#           (Qwen2.5-VL-7B) must both say yes, windows above the 90th-percentile gate, lone-person branch
#   new     whatever hpc/vlm2.sh curve3-run chose on validation (second look at 896 px; trained read-outs)
# A video counts as caught / flagged when one window reaches the line (UCF-Crime's incident videos are untrimmed
# and only its official test videos have incident times, so "caught" does not check the time of the alarm).
#
#   bash hpc/unseen.sh fetch                 # login node: 160 videos out of four zips on Hugging Face (2.4 GB)
#   AFTER=<gpu job> CURVE=<curve job> bash hpc/unseen.sh submit     # un-pose (GPU), un-prep (CPU), un-vlm (GPU), un-table (CPU)
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/paths.env
type module >/dev/null 2>&1 || { [ -f /etc/profile.d/lmod.sh ] && source /etc/profile.d/lmod.sh; } || true
set +u; module load python 2>/dev/null || true; source "$VENV/bin/activate"; set -u
L=$DATA_ROOT/labels
R=$RUNS/review4; F=$R/final; FL=$R/filters
C=$WINDOWS/r4/c
V2=$RUNS/vlm2; P=$V2/pipes; SK=$V2/skel; LK=$V2/look; FX=$V2/fixes
# SET picks the footage (default ucf). behave (26 Nov; user: one camera, a long continuous clip with incidents):
# BEHAVE, 49 minutes from one camera in 8 files, acted fights and chases with times; its skeletons were made in
# October, nothing was ever trained, chosen or tuned on it, and its table checks the time of every alarm.
SET=${SET:-ucf}; TIMED=0
WS=${SHARED:-/scratch/$USER/ws-shared}
case $SET in
  ucf)    PF=ucf_; VID=$PRIVATE/ucf_crime; PO=$POSES/ucf_crime_1280; RAWPO=$POSES/untracked/ucf_crime_1280 ;;
  behave) PF=behave_; VID=$RAW/behave; PO=$POSES/behave_1280; RAWPO=$POSES/untracked/behave_1280; TIMED=1
          INC=$L/behave_incidents.csv; LOOKALIKE=$L/behave_lookalikes.csv ;;
  # friendly (26 Nov): AIRTLab + CAVIAR, harmless close interactions and staged fights (scripts/friendly_setup.py).
  # Its videos, targets and answers are in the shared workspace ($WS: readable and writable by a teammate's
  # account too), so the checker (GPU) can run from that account: see submit-pose and submit-vlm.
  friendly) PF=fr_; VID=$WS/raw/friendly; PO=$POSES/friendly_1280; RAWPO=$WS/poses/untracked/friendly_1280
          UN=${UN:-$WS/runs/vlm2/unseen/friendly}; LOOKMIN_SET=0.1 ;;
  # ucftA / ucftN (27 Nov): the official UCF-Crime test set (Sultani et al.: 290 videos with incident times),
  # split into its 140 anomaly videos (A) and 150 normal videos (N) so that one GPU job can find the skeletons of
  # both and run the checker on A while the CPU prep of N runs (hpc/ucftest.sh). Videos, skeletons, targets and
  # answers are in the shared workspace.
  ucftA|ucftN) PF=uct_; VID=$WS/raw/ucf_test/${SET#ucft}; PO=$POSES/${SET}_1280; RAWPO=$WS/poses/untracked/${SET}_1280
          UN=${UN:-$WS/runs/vlm2/unseen/$SET} ;;
  # shv / utint (27 Nov): acted or staged harassment-style test sets (hpc/acted.sh): the extended Sexual Harassment
  # Video dataset (600 YouTube clips of 1-3 s, harassment vs hugging, talking, walking) and UT-Interaction (20
  # one-minute videos from a fixed camera, acted push/kick/punch among handshakes, hugs and pointing, with times).
  shv)   PF=shv_; VID=$WS/raw/shv/flat; PO=$POSES/shv_1280; RAWPO=$WS/poses/untracked/shv_1280; UN=${UN:-$WS/runs/vlm2/unseen/shv} ;;
  utint) PF=ut_; VID=$WS/raw/utint/flat; PO=$POSES/utint_1280; RAWPO=$WS/poses/untracked/utint_1280; UN=${UN:-$WS/runs/vlm2/unseen/utint} ;;
  *) echo "unknown SET=$SET (ucf | behave | friendly | ucftA | ucftN | shv | utint)"; exit 1 ;;
esac
UN=${UN:-$V2/unseen/$SET}                # targets and results of this set
UO=${UO:-$UN}                            # VLM answers and tables (the fake check writes to $UN/check)
LKF=${LKF:-$LK/full}; CV=${CV:-$LK/curve}
SEEDS="0 1 2"; CPUS=${SLURM_CPUS_PER_TASK:-4}
RELAX="--min-visible 0.15 --min-covis 0.1 --radius 6"
CK="$F/c_w4_seed0/gnn_seed0.pt $F/c_w4_seed1/gnn_seed1.pt $F/c_w4_seed2/gnn_seed2.pt"
FAKE=${FAKE:-0}; FAIL=0; TAU=${TAU:-0.2}; TAUN=${TAUN:-0.1}; BUDGET=${BUDGET:-30}
# The second look is asked where the quick look said LOOKMIN or more: TAU, except on a set whose harmless clips
# may become training negatives of the scorer (those are windows at TAUN or more, as for the normal training clips).
LOOKMIN=${LOOKMIN:-${LOOKMIN_SET:-$TAU}}
source "$V2/gates.env"
CH=$(cat "$V2/select/A3/chosen.txt"); M=${CH%%::*}
mp() { case $1 in q7b) echo "$WEIGHTS/qwen2.5-vl-7b" ;; q9b) echo "$WEIGHTS/qwen3.5-9b" ;; esac; }
MODEL_OPT() { if [ "$FAKE" = 1 ]; then echo "--fake --sample ${CHECK_SAMPLE:-150}"; else echo "--model $(mp "$1")"; fi; }
scale_opts() {
  case $1 in
    2) echo "--win 2 --hop 1 --t-fix 32" ;; 4) echo "--win 4 --hop 2 --t-fix 32" ;;
    8) echo "--win 8 --hop 4 --t-fix 48 --max-lag 4" ;; 16) echo "--win 16 --hop 8 --t-fix 64 --max-lag 8" ;;
  esac
}
newdir() { case $1 in val_scores) echo "$V2/B/$M/extranom" ;; test_scores) echo "$V2/T/$M/extranom_test" ;;
                      meva0312|iitb) echo "$V2/B/$M/$1" ;; *) echo "$V2/T/$M/$1" ;; esac; }
lookdir() { case $1 in val_scores) echo "$LKF/$M/extranom" ;; test_scores) echo "$LKF/$M/extranom_test" ;; *) echo "$LKF/$M/$1" ;; esac; }
QD=$UO/$M/quick; LD=$UO/$M/look; OD=$UO/old
mkdir -p logs "$UN" "$UO/logs"

case "${1:-}" in
fetch)      # login node: only the picked videos are read out of the zips (hpc/zip_pick.py)
  U=https://huggingface.co/datasets/jinmang2/ucf_crime/resolve/main
  mkdir -p "$VID"; chmod 700 "$VID"
  for z in Anomaly-Videos-Part-1 Anomaly-Videos-Part-2 Anomaly-Videos-Part-3 Testing_Normal_Videos; do
    python hpc/zip_pick.py "$U/$z.zip" --pick "configs/ucf_crime_picks/$z.txt" --out "$VID" --connections "${CONN:-8}" \
      > "$UN/fetch_$z.log" 2>&1 || FAIL=1
    tail -1 "$UN/fetch_$z.log"
  done
  rmdir "$VID/.parts" 2>/dev/null || true
  echo "$(find "$VID" -name '*.mp4' | wc -l) videos, $(du -sh "$VID" | cut -f1) in $VID"
  [ "$FAIL" = 0 ]
  ;;
submit)
  J1=$(sbatch --parsable --job-name=un-pose --array=0-0 --time=01:30:00 ${AFTER:+--dependency=afterany:$AFTER} \
    --export=ALL,VIDEOS="$VID",OUT="$POSES/untracked/ucf_crime_1280",STRIDE=2,IMGSZ=1280,CONF=0.1,TRACKER=none \
    hpc/extract_pose.sbatch)
  J2=$(sbatch --parsable --job-name=un-prep --dependency=afterok:"$J1" --time=03:00:00 --cpus-per-task=32 --mem=64G \
    --exclude=cn04 hpc/cpu.sbatch bash hpc/unseen.sh prep-run)
  J3=$(sbatch --parsable --job-name=un-vlm --dependency=afterok:"$J2" --time=02:00:00 --gres=gpu:1g.24gb:1 \
    --cpus-per-task=8 --mem=32G hpc/run.sbatch bash hpc/unseen.sh vlm-run)
  J4=$(sbatch --parsable --job-name=un-table --dependency=afterok:"$J3"${CURVE:+,afterany:$CURVE} --time=01:00:00 \
    --cpus-per-task=16 --mem=64G --exclude=cn04 hpc/cpu.sbatch bash hpc/unseen.sh table-run)
  echo "un-pose $J1 (GPU), un-prep $J2 (CPU), un-vlm $J3 (GPU), un-table $J4 (CPU); cancel: scancel $J1 $J2 $J3 $J4"
  ;;
submit-set) # a set whose skeletons are on the cluster already (SET=behave bash hpc/unseen.sh submit-set):
  # prep (CPU, ends with a fake-VLM check of the next two steps) -> checker (GPU) -> table (CPU). Only the new
  # system by default (STEPS=new, NO_BEFORE=1: the before system needs Review 4's 7B answers too). LOOK_HOURS
  # stops the quick look and the second look after that long each, with everything saved, so the GPU job ends
  # inside GPU_LIMIT (Slurm starts a GPU job only if its whole limit fits in the month's GPU-minutes left).
  E="env SET=$SET NO_BEFORE=${NO_BEFORE:-1} STEPS=${STEPS:-new} LOOK_HOURS=${LOOK_HOURS:-0.5}"
  J2=$(sbatch --parsable --job-name="un-$SET-prep" --time=02:00:00 --cpus-per-task=32 --mem=64G --exclude=cn04 \
    hpc/cpu.sbatch $E bash hpc/unseen.sh prep-run)
  J3=$(sbatch --parsable --job-name="un-$SET-vlm" --dependency=afterok:"$J2" --time="${GPU_LIMIT:-00:55:00}" \
    --gres="${GRES:-gpu:1}" --exclude=cn04 --cpus-per-task=8 --mem=32G hpc/run.sbatch $E bash hpc/unseen.sh vlm-run)
  J4=$(sbatch --parsable --job-name="un-$SET-table" --dependency=afterok:"$J3" --time=00:30:00 --cpus-per-task=16 \
    --mem=64G --exclude=cn04 hpc/cpu.sbatch $E bash hpc/unseen.sh table-run)
  echo "un-$SET-prep $J2 (CPU), un-$SET-vlm $J3 (GPU), un-$SET-table $J4 (CPU); cancel: scancel $J2 $J3 $J4"
  ;;
submit-pose) # a new set whose videos are in $VID (SET=friendly): skeletons (GPU, short) -> prep (CPU, ends with the
  # fake-VLM check). POSE_LIMIT must fit in the month's GPU-minutes left. The checker is a separate step: submit-vlm.
  [ -n "$(find "$VID" -type f 2>/dev/null | head -1)" ] || { echo "no videos in $VID"; exit 1; }
  J1=$(sbatch --parsable --job-name="un-$SET-pose" --array=0-0 --time="${POSE_LIMIT:-00:20:00}" \
    --export=ALL,VIDEOS="$VID",OUT="$RAWPO",STRIDE=2,IMGSZ=1280,CONF=0.1,TRACKER=none hpc/extract_pose.sbatch)
  echo "$J1" > "$UN/pose_job.txt"
  # POSE_ONLY=1: from a teammate's account. The prep needs the first account's windows and models: submit-prep there.
  if [ "${POSE_ONLY:-0}" = 1 ]; then echo "un-$SET-pose $J1 (GPU); cancel: scancel $J1"; exit 0; fi
  J2=$(sbatch --parsable --job-name="un-$SET-prep" --dependency=afterok:"$J1" --time=02:00:00 --cpus-per-task=32 --mem=64G \
    --exclude=cn04 hpc/cpu.sbatch env SET=$SET NO_BEFORE=1 STEPS=new bash hpc/unseen.sh prep-run)
  echo "un-$SET-pose $J1 (GPU), un-$SET-prep $J2 (CPU); cancel: scancel $J1 $J2"
  ;;
submit-all) # ONE GPU job that keeps its slice from the skeletons to the last checker answer (26 Nov; user: "once we start
  # on the GPU, we don't end until we have everything": a second GPU job would go back into the queue). See all-run.
  J=$(sbatch --parsable --job-name="un-$SET-all" --time="${GPU_LIMIT:-02:15:00}" --gres="${GRES:-gpu:1}" --exclude=cn04 ${DEP:-} \
    --cpus-per-task=8 --mem=32G hpc/run.sbatch env SET=$SET NO_BEFORE=1 STEPS=new LOOK_HOURS=0 WAIT_MIN="${WAIT_MIN:-30}" \
    bash hpc/unseen.sh all-run)
  echo "$J" > "$UN/all_job.txt"
  echo "un-$SET-all $J (GPU, limit ${GPU_LIMIT:-02:15:00}); cancel: scancel $J; log: logs/un-$SET-all-$J.out"
  ;;
all-run)    # GPU: skeletons -> wait (slice held, GPU idle) while the first account's CPU prep runs -> checker
  bash hpc/unseen.sh pose-run && bash hpc/unseen.sh waitvlm-run
  ;;
pose-run)   # GPU: skeletons of the set; .pose_ok tells the first account's driver to start the CPU prep
  rm -f "$UN/.pose_ok" "$UN/.prep_failed"
  mkdir -p "$UN"
  echo "== $SET: skeletons (videos that have a file already are skipped): $(date)"
  python -m warning_signs.pose_extract --videos "$VID" --out "$RAWPO" --weights "$WEIGHTS/yolo11m-pose.pt" \
    --shard 0 --num-shards 1 --imgsz 1280 --stride 2 --conf 0.1 --tracker none --skip-empty 0 || { echo "pose extraction FAILED"; exit 1; }
  echo "skeleton files: $(find "$RAWPO" -name '*.npz' | grep -v -c '\.part\.npz') of $(find "$VID" -type f | wc -l) videos"
  date > "$UN/.pose_ok"
  ;;
waitvlm-run) # GPU: wait for the set's prep (a .prep_ok written after this set's .pose_ok), then the checker
  ready() { [ -f "$UN/.prep_ok" ] && [ "$UN/.prep_ok" -nt "$UN/.pose_ok" ]; }
  echo "== $SET: waiting for the prep, at most ${WAIT_MIN:-30} minutes: $(date)"
  for i in $(seq 1 $(( ${WAIT_MIN:-30} * 6 ))); do
    ready && break
    [ -f "$UN/.prep_failed" ] && { echo "the prep of $SET FAILED: no checker run"; exit 1; }
    sleep 10
  done
  ready || { echo "no prep of $SET after ${WAIT_MIN:-30} minutes: stopping, so the slice is not held any longer"; exit 1; }
  echo "== $SET: checker: $(date)"
  STEPS=new bash hpc/unseen.sh vlm-run
  ;;
multi-run)  # GPU: skeletons of every set in SETS, then for each set: wait for its prep, then the checker
  for S in $SETS; do SET=$S UN= bash hpc/unseen.sh pose-run || exit 1; done
  for S in $SETS; do SET=$S UN= bash hpc/unseen.sh waitvlm-run || exit 1; done
  echo "== all sets done: $(date)"
  ;;
submit-multi) # ONE GPU job for several sets (SETS="ucftA ucftN"); its id goes to $WS/runs/vlm2/unseen/<JOBFILE>
  J=$(sbatch --parsable --job-name="${JOBNAME:-un-multi}" --time="${GPU_LIMIT:-18:00:00}" --gres="${GRES:-gpu:1}" --exclude=cn04 \
    --cpus-per-task=8 --mem=32G hpc/run.sbatch env SETS="$SETS" NO_BEFORE=1 STEPS=new LOOK_HOURS=0 WAIT_MIN="${WAIT_MIN:-240}" \
    bash hpc/unseen.sh multi-run)
  echo "$J" > "$WS/runs/vlm2/unseen/${JOBFILE:-multi_job.txt}"
  echo "${JOBNAME:-un-multi} $J (GPU, limit ${GPU_LIMIT:-18:00:00}, sets: $SETS); cancel: scancel $J; log: logs/${JOBNAME:-un-multi}-$J.out"
  ;;
submit-prep) # the prep alone (CPU), once the skeletons are there
  J2=$(sbatch --parsable --job-name="un-$SET-prep" --time="${PREP_LIMIT:-02:00:00}" --cpus-per-task=32 --mem=64G \
    --exclude=cn04 hpc/cpu.sbatch env SET=$SET NO_BEFORE=1 STEPS=new bash hpc/unseen.sh prep-run)
  echo "un-$SET-prep $J2 (CPU); cancel: scancel $J2"
  ;;
submit-vlm) # the checker alone (GPU): quick look + second look on the set's targets. From a teammate's account, inside
  # the shared workspace (code, environment, model, videos, targets and answers are all there):
  #   cd /scratch/$USER/ws-shared/warning-signs && source configs/shared.env && SET=friendly bash hpc/unseen.sh submit-vlm
  [ -f "$UN/targets.pkl" ] || { echo "no targets yet ($UN/targets.pkl): the prep job has not finished"; exit 1; }
  J3=$(sbatch --parsable --job-name="un-$SET-vlm" --time="${GPU_LIMIT:-01:30:00}" --gres="${GRES:-gpu:1}" --exclude=cn04 \
    --cpus-per-task=8 --mem=32G hpc/run.sbatch env SET=$SET NO_BEFORE=1 STEPS=new LOOK_HOURS="${LOOK_HOURS:-0}" bash hpc/unseen.sh vlm-run)
  echo "un-$SET-vlm $J3 (GPU, limit ${GPU_LIMIT:-01:30:00}); cancel: scancel $J3; log: logs/un-$SET-vlm-$J3.out"
  ;;
prep-run)   # CPU: tracks, windows, skeleton scores and targets, exactly as for IITB-Corridor (hpc/vlm2.sh prep-run)
  rm -f "$UN/.prep_ok" "$UN/.prep_failed"      # .prep_ok is written once the checker may start (all-run waits for it)
  if [ "$SET" != ucf ] && [ -n "$(find "$PO" -name '*.npz' 2>/dev/null | head -1)" ]; then
    echo "== tracks: $PO is there already ($(find "$PO" -name '*.npz' | wc -l) files, OC-SORT + stitching): kept as it is"
  else
    echo "== tracks (OC-SORT + stitching)"
    python scripts/track_poses.py --poses "$RAWPO" --out "$PO" --workers 16 | tail -2 || FAIL=1
  fi
  echo "== windows at 2/4/8/16 s"
  for s in 2 4 8 16; do
    python scripts/build_windows.py --poses "$PO" --out "$C/w$s/$SET" --prefix $PF --workers "$CPUS" $RELAX $(scale_opts $s) | tail -1 || FAIL=1
  done
  echo "== skeleton scores: 12 runs (4 lengths x 3 seeds), max over lengths, average of seeds, persistence"
  export OMP_NUM_THREADS=$CPUS
  for s in 2 4 8 16; do for k in $SEEDS; do
    m=$SK/c_w${s}_seed$k; mkdir -p "$m"; [ -f "$m/$SET.pkl" ] || python scripts/score_gnn.py \
      --ckpt "$F/c_w${s}_seed$k/gnn_seed$k.pt" --windows "$C/w$s/$SET" --out "$m/$SET.pkl" | tail -1 || FAIL=1
  done; done
  for k in $SEEDS; do
    sc=(); for s in 2 4 8 16; do sc+=(--scale "$SK/c_w${s}_seed$k/$SET.pkl:$F/c_w${s}_seed$k/val_scores.pkl"); done
    mkdir -p "$SK/var/max4_seed$k"
    python scripts/multiscale_scores.py --base "$SK/c_w4_seed$k/$SET.pkl" "${sc[@]}" --combine max \
      --out "$SK/var/max4_seed$k/$SET.pkl" | tail -1 || FAIL=1
  done
  mkdir -p "$SK/max4+none" "$SK/max4+persist"
  python scripts/ensemble_scores.py --runs $(for k in $SEEDS; do echo "$FL/var/max4_seed$k"; done) \
    --scores "$SK/var/{name}/$SET.pkl" --out "$SK/max4+none/$SET.pkl" | tail -1 || FAIL=1
  python scripts/postfilter.py --make-counts --windows "$C/w4/$SET" --out "$SK/counts_$SET.pkl" | tail -1 || FAIL=1
  python scripts/postfilter.py --scores "$SK/max4+none/$SET.pkl" --counts "$SK/counts_$SET.pkl" --persist \
    --out "$SK/max4+persist/$SET.pkl" | tail -1 || FAIL=1
  echo "== targets: windows the VLM may check"
  python -u scripts/vlm_targets.py --windows "$C/w4/$SET" --scores "$SK/max4+persist/$SET.pkl" --gate "$G7" --ckpts $CK \
    --poses "$PO" --prefix $PF --out "$UN/targets.pkl" | tail -1 || FAIL=1
  [ "$FAIL" = 0 ] || { echo "prep failed: the GPU job will not start"; exit 1; }
  python - "$UN/targets.pkl" "$G9" "$G8" "$MG" <<'PY'
import pickle, sys
import numpy as np
sys.path.insert(0, "scripts")
from vlm_targets import eligible, PAIR, SINGLE
T = pickle.load(open(sys.argv[1], "rb")); G9, G8, MG = map(float, sys.argv[2:5])
k = lambda g, kinds: sum(int(eligible(t, g, MG, kinds).sum()) for t in T)
print(f"{len(T)} videos with windows; pair windows at or above the 90th / 80th percentile gate: {k(G9, (PAIR,))} / {k(G8, (PAIR,))}; "
      f"lone-person windows at or above the motion line: {k(-1e9, (SINGLE,))}; "
      f"videos with no window the VLM may check: {sum(1 for t in T if not eligible(t, G8, MG).any())}")
PY
  echo "== check: the VLM step and the table with a fake VLM (CPU), before any GPU time is spent"
  rm -rf "$UN/check"
  FAKE=1 UO=$UN/check bash hpc/unseen.sh vlm-run > "$UN/logs/fake_vlm.log" 2>&1 \
    || { echo "CHECK FAILED (vlm-run):"; tail -25 "$UN/logs/fake_vlm.log"; exit 1; }
  date > "$UN/.prep_ok"                        # targets are there and the checker step passed its dry run: the checker may start
  echo "CHECK PASSED (fake VLM step): $(date)"
  FAKE=1 UO=$UN/check LKF=$LK/check_full CV=$LK/check_full/curve bash hpc/unseen.sh table-run > "$UN/logs/fake_table.log" 2>&1 \
    || { echo "CHECK FAILED (table-run):"; tail -40 "$UN/logs/fake_table.log"; exit 1; }
  tail -12 "$UN/logs/fake_table.log"; echo "CHECK PASSED (fake table)"
  ;;
vlm-run)    # GPU: the quick look and the second look (Qwen3.5-9B), then Review 4's general question (Qwen2.5-VL-7B)
  tg="--targets $UN/targets.pkl --videos $VID --video-prefix $PF"; gm="--min-score=$G8 --single-min-motion=$MG"
  pl=$UO/plan_$M.txt
  { echo "$tg $gm --variants full:std --questions snatching --feats --min-prev none --reuse $QD --out $QD"
    echo "$tg $gm --prev $QD --reuse $LD --out $LD"; } > "$pl"
  VIEW=$(cat "$LKF/view.txt" 2>/dev/null || echo hi_std)
  # STEPS picks the parts (default both): "new" = quick + second look, "old" = Review 4's question. Each part
  # continues where an earlier job stopped (--reuse). LOOK_HOURS / OLD_HOURS stop a part early with everything
  # saved (for a job whose time limit may be too short); the job then fails, so the table does not run on half
  # the answers. Logs get the job id in their name, so a later job does not overwrite an earlier one's.
  STEPS=${STEPS:-new old}; tag=${SLURM_JOB_ID:+_$SLURM_JOB_ID}
  case " $STEPS " in *" new "*)
  echo "== $M: quick look on every window the gate lets through, then the second look ($VIEW) where it said $LOOKMIN or more"
  python -u scripts/vlm_check.py $(MODEL_OPT "$M") --plan "$pl" --variants "${VIEW/_/:}" \
    --questions snatching snatch_contrast combined contact assault ordinary --feats combined snatching \
    --hours "${LOOK_HOURS:-0}" --feat-every 1 \
    --min-prev "full_std/snatching:$LOOKMIN" > "$UO/logs/$M$tag.log" 2>&1 || { echo "vlm_check FAILED ($M): $UO/logs/$M$tag.log"; FAIL=1; }
  grep -E "^--min-prev|^done:|^nothing left|model failed|cache check FAILED|copied from|^time budget" "$UO/logs/$M$tag.log" | cut -c1-200 | tail -10 || true
  grep -q "^time budget" "$UO/logs/$M$tag.log" && { echo "NOT COMPLETE ($M): stopped by LOOK_HOURS, run the step again"; FAIL=1; }
  ;; esac
  case " $STEPS " in *" old "*)
  echo "== Review 4's VLM (7B, whole frame, general question) on windows above the 90th-percentile gate"
  # Asked only where the new answer is at least OLDMIN: the before system alarms on min(new answer, this answer),
  # and its lines (0.407 and 0.438) are above OLDMIN, so a window left out could not have alarmed (it counts as no).
  python -u scripts/vlm_check.py $(MODEL_OPT q7b) $tg --min-score="$G9" --variants full:std --questions combined \
    --prev "$QD" --min-prev "full_std/snatching:${OLDMIN:-0.4}" --hours "${OLD_HOURS:-0}" \
    --reuse "$OD" --out "$OD" > "$UO/logs/q7b$tag.log" 2>&1 || { echo "vlm_check FAILED (q7b): $UO/logs/q7b$tag.log"; FAIL=1; }
  grep -E "^--min-prev|^done:|^nothing left|model failed|cache check FAILED|copied from|^time budget" "$UO/logs/q7b$tag.log" | cut -c1-200 | tail -6 || true
  grep -q "^time budget" "$UO/logs/q7b$tag.log" && { echo "NOT COMPLETE (q7b): stopped by OLD_HOURS, run the step again"; FAIL=1; }
  ;; esac
  [ "$FAIL" = 0 ]
  ;;
table-run)  # CPU: both systems at their own validation lines (folds A and B), on the unseen videos
  VIEW=$(cat "$LKF/view.txt"); PARTS="val_scores test_scores meva0312 iitb meva snatch"; PD=$UO/pipes; SC=$UO/scores
  skel=$SK/max4+persist/$SET.pkl
  sfx=; [ "${ONLY_BEFORE:-0}" = 1 ] && sfx=_before
  # Shown beside the pipeline the rule chose in each fold (their lines too come from that fold's validation curve):
  # the trained read-out, and the two answers that need no training.
  ALSO=${ALSO-read2_g8 look_notord_g8 look_mean2_g8}
  gate_pipe() {   # out-dir vlm-score-file gate : skeleton gate + lone-person branch, as hpc/vlm2.sh curve3-run
    mkdir -p "$1"
    python scripts/combine_scores.py --skeleton "$skel" --vlm "$2" --gate "$3" --mode gate --targets "$UN/targets.pkl" \
      --single-min-motion "$MG" --out "$1/$SET.pkl" > /dev/null
  }
  if [ "${NO_BEFORE:-0}" != 1 ]; then          # NO_BEFORE=1: Review 4's question was not asked on this set
    echo "== before: agree_gate_g9_s"
    mkdir -p "$PD/agree_gate_g9_s"
    python scripts/combine_scores.py --skeleton "$skel" --vlm "$QD" --vlm-recipe full_std/snatching \
      --vlm2 "$OD/full_std/combined.pkl" --gate "$G9" --mode gate --targets "$UN/targets.pkl" --single-min-motion "$MG" \
      --out "$PD/agree_gate_g9_s/$SET.pkl" | head -1 || FAIL=1
  fi
  rows=()
  for f in A B; do
    [ "${NO_BEFORE:-0}" = 1 ] || rows+=(--row "before (agree_gate_g9_s)|agree_gate_g9_s|$f|$PD/agree_gate_g9_s/$SET.pkl")
    [ "${ONLY_BEFORE:-0}" = 1 ] && continue      # the second look is not finished yet: the before system only
    new=$(python -c "import json,sys; print(json.load(open(sys.argv[1]))['chosen'][f'{float(sys.argv[2])}'])" "$CV/fold$f/curve.json" "$BUDGET")
    echo "== fold $f: chosen on validation at $BUDGET per day: $new"
    list="$new $ALSO"
    if [ "$new" = agree_gate_g9_s ]; then
      echo "   (the same as before: nothing new to score)"
      [ "${NO_BEFORE:-0}" = 1 ] || continue
      list=$ALSO                                 # the before system was not run on this set: only the ALSO pipelines
    fi
    if [ ! -f "$SC/.done_$f" ]; then            # the read-outs, trained exactly as in curve3-run, also score this set
      python scripts/vlm_readout.py --view "$VIEW" $(for p in $PARTS; do echo "--part $p=$(lookdir $p):$(newdir $p)"; done) \
        --part "$SET=$LD:$QD" --train "$LKF/$M/train_inc" "$LKF/$M/train_nor" --train-quick "$LKF/$M/trainq" \
        --labels "$L/extranom_incidents.csv" --train-ids "$LKF/train_inc.txt" "$LKF/train_nor.txt" \
        --snatch-labels "$L/snatch_incidents.csv" --snatch-val-ids "$FX/ids/snatch_val_$f.txt" \
        --iitb-ignore "$L/iitb_ignore.csv" --tau "$TAU" --tau-neg "$TAUN" --fold $f --out "$SC" > "$UO/logs/readout_$f.log" 2>&1 \
        && touch "$SC/.done_$f" || { echo "read-out failed: $UO/logs/readout_$f.log"; FAIL=1; }
    fi
    first=1
    for nm in $list; do                          # the pipeline chosen on validation, then the ones in ALSO
      [ "$first" = 0 ] && [ "$nm" = "$new" ] && continue
      base=${nm%_sm}; o=$PD/${base}_f$f; ok=1
      case $base in
        agree_gate_g9_s) mkdir -p "$o"; cp "$PD/agree_gate_g9_s/$SET.pkl" "$o/$SET.pkl" ;;
        new_gate_g[89]_s) q=${base#new_gate_g}; q=${q%_s}; g=G$q; mkdir -p "$o"
          python scripts/combine_scores.py --skeleton "$skel" --vlm "$QD" --vlm-recipe full_std/snatching --gate "${!g}" \
            --mode gate --targets "$UN/targets.pkl" --single-min-motion "$MG" --out "$o/$SET.pkl" > /dev/null || FAIL=1 ;;
        read[12]_g[89]) g=G${base##*_g}; n=${base%_g*}; gate_pipe "$o" "$SC/${n}_f$f/$SET.pkl" "${!g}" || FAIL=1 ;;
        look_*_g[89]|read[12]x_g[89]) g=G${base##*_g}; n=${base%_g*}; gate_pipe "$o" "$SC/$n/$SET.pkl" "${!g}" || FAIL=1 ;;
        *) echo "   pipeline $nm is not built for the unseen set: left out for fold $f"; ok=0 ;;
      esac
      if [ "$ok" = 1 ]; then
        file=$o/$SET.pkl
        if [ "$nm" != "$base" ]; then python scripts/smooth_scores.py --in "$o" --out "${o}_sm" > /dev/null || FAIL=1; file=${o}_sm/$SET.pkl; fi
        if [ "$first" = 1 ] && [ "$nm" = "$new" ]; then rows+=(--row "new, chosen on validation ($nm)|$nm|$f|$file")
        else rows+=(--row "also ($nm)|$nm|$f|$file"); fi
      fi
      first=0
    done
  done
  if [ -f "$UN/ids_held.txt" ]; then cp "$UN/ids_held.txt" "$UN/all_ids.txt"     # a set with a split: the held-out clips only
  else find "$VID" \( -name "*.mp4" -o -name "*.avi" \) | sed "s#.*/##; s#\.[a-z0-9]*\$##; s#^#$PF#" | sort > "$UN/all_ids.txt"; fi
  if [ "${ONLY_PIPES:-0}" = 1 ]; then echo "pipeline score files only: $UO/pipes"; [ "$FAIL" = 0 ]; exit; fi
  if [ "$TIMED" = 1 ]; then                    # labelled incident times: every alarm's time is checked
    python scripts/unseen_timed.py "${rows[@]}" --curve "A=$CV/foldA/curve.json" --curve "B=$CV/foldB/curve.json" \
      --budget "$BUDGET" --incidents "$INC" --lookalikes "$LOOKALIKE" --leave-out following \
      --out "$UO/summary$sfx.md" || FAIL=1
  else
    python scripts/unseen_table.py "${rows[@]}" --curve "A=$CV/foldA/curve.json" --curve "B=$CV/foldB/curve.json" \
      --budget "$BUDGET" --prefix $PF --all-ids "$UN/all_ids.txt" --out "$UO/summary$sfx.md" || FAIL=1
  fi
  [ "$FAIL" = 0 ]
  ;;
stills)     # 26 Nov (user: a PDF of a few frames per class: what the new model caught, missed, and the normal clips it flagged)
  J=$(sbatch --parsable --job-name=un-stills --time=00:20:00 --cpus-per-task=4 --mem=8G --exclude=cn04 \
    hpc/cpu.sbatch bash hpc/unseen.sh stills-run)
  echo "un-stills $J (CPU; cancel: scancel $J)"
  ;;
stills-run) # CPU: blurred stills of PIPE (fold FOLD's line) into $PRIVATE/unseen_examples; only those and facts.json leave the HPC
  PIPE=${PIPE:-read2_g8}; FOLD=${FOLD:-A}; EX=${EX:-$PRIVATE/unseen_examples}
  FM=$WEIGHTS/face_detection_yunet_2023mar.onnx; FACE=(); [ -f "$FM" ] && FACE=(--face-model "$FM")
  rm -rf "$EX"
  python scripts/render_unseen.py --scores "$UO/pipes/${PIPE}_f$FOLD/$SET.pkl" --curve "$CV/fold$FOLD/curve.json" \
    --pipeline "$PIPE" --budget "$BUDGET" --quick "$QD" --skeleton "$SK/max4+persist/$SET.pkl" \
    --all-ids "$UN/all_ids.txt" --prefix $PF --videos "$VID" --poses "$PO" "$RAWPO" \
    "${FACE[@]}" --per-class "${PER_CLASS:-3}" --out "$EX" || FAIL=1
  [ "$FAIL" = 0 ]
  ;;
*)
  echo "usage: $0 fetch | submit | stills | submit-set (SET=behave) | submit-pose, submit-vlm (SET=friendly) | submit-multi, submit-prep (SETS/SET=ucftA ucftN)   (internal: prep-run, vlm-run, table-run, stills-run, pose-run, waitvlm-run, multi-run)"; exit 1 ;;
esac
