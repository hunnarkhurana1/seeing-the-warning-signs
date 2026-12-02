#!/usr/bin/env bash
# VLM check, version 2 (15 Nov; user: "do all this"). Three changes to the Review 4 cascade, chosen on
# validation only, then one test:
#   1 lines that hold on busy footage: IITB-Corridor (Indian campus corridor; train videos + the normal parts
#     of the test videos, labelled anomalies ignored) joins MEVA 12 Mar as validation footage, and a line
#     must keep BOTH within the budget (scripts/budget_curve.py --val-footage)
#   2 more incidents reach the VLM: lower skeleton gates (90th, 80th, 70th percentile of ExtrAnom validation
#     normal windows) and a single-person branch (lone people moving fast: scripts/vlm_targets.py)
#   3 a better VLM: zoomed crops, five behaviour questions, 4 frames/s and 16 s clips, newer/larger models
#     (scripts/vlm_check.py, scripts/vlm_mix.py)
# Validation incidents: ExtrAnom validation clips + ExtrAnom training clips in which nobody was ever paired
# (the skeleton model learnt nothing from them; the VLM trains on nothing).
#
# Stage A (VLM settings; rule fixed 15 Nov in scripts/vlm_select.py: the cheapest candidate within 1 incident
# of the most caught at the line where 2% of sampled normal windows pass):
#   A1 Qwen2.5-VL-7B, whole frame vs crop (std clip), questions: combined / best specific / best of all
#   A2 the chosen view with fast (4 frames/s) and long (16 s) clips, and 'matched' (each question on its clip)
#   A3 the chosen recipe with Qwen3.5-9B (24 GB slice) and Qwen3.6-27B-FP8 (48 GB slice); the full runs
#      still to do must fit in $CAP GPU-h
# Stage B (per false-alarm budget, rule as in Review 4: most validation incidents caught): skeleton only,
#   Review 4 cascade (gate/sum), and the new VLM (gate/sum) x gates 90/80/70 x single-person branch off/on.
# Test once: ExtrAnom test, MEVA 13 Mar, Snatch (same as Review 4).
#
# Run from ~/warning-signs on the login node; ask before each line:
#   bash hpc/download_data.sh vlm2      # login node: Qwen3.5-9B (~19 GB) + Qwen3.6-27B-FP8 (~31 GB) -> $WEIGHTS
#   bash hpc/vlm2.sh submit             # 7 jobs (cancel: the scancel line it prints; never scancel -u)
#     v2-prep  CPU  IITB labels, windows, skeleton scores; targets for every set; gates; counts; fake-VLM check
#     v2-A24   GPU  1g.24gb: A1, A2 (7B), A3 (9B)
#     v2-A48   GPU  2g.48gb: A3 (27B)
#     v2-selA  CPU  A3 selection; cancels whichever B job is not needed
#     v2-B24 / v2-B48  GPU  the chosen VLM on all validation windows, the Review 4 VLM on IITB, the test sets
#     v2-curve CPU  every pipeline, recall at a budget, summary -> $V2/summary.md
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/paths.env
type module >/dev/null 2>&1 || { [ -f /etc/profile.d/lmod.sh ] && source /etc/profile.d/lmod.sh; } || true
set +u; module load python 2>/dev/null || true; source "$VENV/bin/activate"; set -u
L=$DATA_ROOT/labels
R=$RUNS/review4; F=$R/final; FL=$R/filters
C=$WINDOWS/r4/c; P4=$POSES/r4
V2=${V2:-$RUNS/vlm2}
A=$V2/A; P=$V2/pipes; SK=$V2/skel          # IITB skeleton scores live in $SK (Review 4 folders stay as they are)
S1=$FL/cand/$(cat "$FL/select1/chosen.txt" 2>/dev/null || echo max4+persist); CB=$FL/cand/max4+none
SEEDS="0 1 2"
CPUS=${SLURM_CPUS_PER_TASK:-4}
RELAX="--min-visible 0.15 --min-covis 0.1 --radius 6"
CAP=${CAP:-7}                           # GPU-h allowed for the full validation + test runs of the chosen VLM
                                        # (24 Nov: 4.5 -> 7, lowest gate 70th -> 80th percentile; user: "run it")
NSAMPLE=${NSAMPLE:-300}                 # sampled normal windows per footage set in stage A
FAKE=${FAKE:-0}                         # 1 = check mode: a fake VLM on a few windows per set (CPU, prep's last step)
MODEL_OPT() { if [ "$FAKE" = 1 ] || [ "$1" = fake ]; then echo "--fake --sample ${CHECK_SAMPLE:-12}"; else echo "--model $(mp "$1")"; fi; }
mp() { case $1 in q7b) echo "$WEIGHTS/qwen2.5-vl-7b" ;; q9b) echo "$WEIGHTS/qwen3.5-9b" ;; q27b) echo "$WEIGHTS/qwen3.6-27b-fp8" ;; esac; }
sl() { case $1 in q27b) echo 48 ;; *) echo 24 ;; esac; }       # GB slice each model needs
have() { case $1 in q7b) [ -f "$(mp q7b)/config.json" ] ;; *) [ -f "$(mp "$1")/.complete" ] ;; esac; }   # fully downloaded
CK="$F/c_w4_seed0/gnn_seed0.pt $F/c_w4_seed1/gnn_seed1.pt $F/c_w4_seed2/gnn_seed2.pt"
FAIL=0
mkdir -p logs "$V2/logs" "$V2/targets" "$P"
[ -f "$V2/gates.env" ] && source "$V2/gates.env"

gpu() { sbatch --parsable --job-name="$1" --time="$2" --gres="gpu:$3:1" --cpus-per-task=8 --mem="$4" $DEP ${HOLD:+--hold} \
  hpc/run.sbatch "${@:5}"; }
cpu() { sbatch --parsable --job-name="$1" --time="$2" --cpus-per-task="${CPU_N:-32}" --mem="${CPU_MEM:-96G}" --exclude=cn04 \
  $DEP hpc/cpu.sbatch "${@:3}"; }
scale_opts() {
  case $1 in
    2) echo "--win 2 --hop 1 --t-fix 32" ;; 4) echo "--win 4 --hop 2 --t-fix 32" ;;
    8) echo "--win 8 --hop 4 --t-fix 48 --max-lag 4" ;; 16) echo "--win 16 --hop 8 --t-fix 64 --max-lag 8" ;;
  esac
}
src() {   # footage set -> vlm_check video options
  case $1 in
    extranom*) echo "--videos $PRIVATE/extranom --video-prefix ex_ --folder-in-id" ;;
    meva0312) echo "--videos $RAW/meva/2018-03-12 --video-prefix meva_" ;;
    meva) echo "--videos $RAW/meva/2018-03-13_people --video-prefix meva_" ;;
    iitb) echo "--videos $PRIVATE/iitb_corridor --video-prefix iitb_" ;;
    snatch) echo "--videos $PRIVATE/snatch --video-prefix snatch_" ;;
  esac
}
tgt() { case $1 in extranom*) echo "$V2/targets/extranom.pkl" ;; *) echo "$V2/targets/$1.pkl" ;; esac; }
vc() {    # model set out [vlm_check options]: one VLM run, log in $V2/logs
  local m=$1 set=$2 out=$3
  shift 3
  python -u scripts/vlm_check.py $(MODEL_OPT "$m") --targets "$(tgt "$set")" \
    $(src "$set") --out "$out" "$@" > "$V2/logs/$(echo "$out" | sed "s|$V2/||; s|/|_|g").log" 2>&1 \
    || { echo "vlm_check FAILED: $m $set -> $out (see $V2/logs)"; return 1; }
  tail -1 "$V2/logs/$(echo "$out" | sed "s|$V2/||; s|/|_|g").log"
}
ALLW="--min-score=-1e9 --single-min-motion=-1e9"                 # every pair and lone-person window
valset() { echo "--ids $L/extranom_val.txt $V2/extra_ids.txt $ALLW"; }
sample() { echo "--min-score=$G8 --single-min-motion=$MG --sample $NSAMPLE --seed 0"; }
line() {   # set out [options]: one --plan line of vlm_check.py (one footage set)
  local set=$1 out=$2
  shift 2
  echo "--targets $(tgt "$set") $(src "$set") --out $out $*"
}
vcp() {   # model name plan-file [options for every line]: several footage sets, one model load
  local m=$1 name=$2 plan=$3
  shift 3
  python -u scripts/vlm_check.py $(MODEL_OPT "$m") --plan "$plan" "$@" \
    > "$V2/logs/$name.log" 2>&1 || { echo "vlm_check FAILED: $m $name (see $V2/logs/$name.log)"; return 1; }
  grep -E "^done:|^nothing left|^box view:|cache check FAILED|cached pass failed" "$V2/logs/$name.log" | tail -12
}
stageA() {   # model out-root hours variants... : the stage A windows (validation incidents + normal samples).
  # hours caps the normal samples (a capped run has checked a random subset of their videos), so the job ends
  # before its Slurm limit; the validation incidents always run to the end; a rerun continues (--reuse).
  local m=$1 root=$2 h=$3
  shift 3
  local pl=$V2/plans/A_${m}_$(echo "$*" | tr ' :' '_-').txt
  mkdir -p "$V2/plans"
  { line extranom "$root/extranom" $(valset) --reuse "$root/extranom"
    line meva0312 "$root/meva0312" $(sample) --hours "$h" --reuse "$root/meva0312"
    line iitb "$root/iitb" $(sample) --hours "$h" --reuse "$root/iitb"; } > "$pl"
  vcp "$m" "$(basename "$pl" .txt)" "$pl" --variants "$@"
}
select_a() {  # out candidates... : vlm_select with the stage A settings
  local out=$1
  shift
  python scripts/vlm_select.py --cand "$@" --targets "$V2/targets/extranom.pkl" --labels "$L/extranom_incidents.csv" \
    --val-ids "$L/extranom_val.txt" "$V2/extra_ids.txt" --gate "$G8" --motion-gate "$MG" \
    --test-windows "${NREM:-0}" --max-test-hours "$CAP" --out "$out" | tail -2
}
recipes() {   # label root view_plan: the question recipes of one view x plan (24 Nov: + each question alone,
  # added after the 16 Nov exploratory look at stage A1, so all five single questions compete, not one)
  local r
  for r in combined max_specific max_all following contact surrounding snatching chasing; do echo "$1=$2::$3/$r"; done
}
nrem() {   # windows the chosen VLM still checks after stage A: pairs at or above the 80th-percentile gate and
  # lone people at or above the motion line (validation + test footage), minus the stage A samples, plus
  # every ExtrAnom test window
  python - "$V2" "$L" "$G8" "$MG" "$NSAMPLE" <<'PY'
import pathlib, pickle, sys
import numpy as np
sys.path.insert(0, "scripts")
from vlm_targets import eligible, PAIR, SINGLE
V2, L = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); G8, MG = float(sys.argv[3]), float(sys.argv[4])
NS, n = int(sys.argv[5]), 0
for s in ("meva0312", "iitb", "meva", "snatch"):
    k = sum(int(eligible(t, G8, MG).sum()) for t in pickle.load(open(V2 / f"targets/{s}.pkl", "rb")))
    n += k - (min(NS, k) if s in ("meva0312", "iitb") else 0)
test = {l.strip() for l in open(L / "extranom_test.txt") if l.strip()}
n += sum(int(np.isin(np.asarray(t["kind"]), [PAIR, SINGLE]).sum())
         for t in pickle.load(open(V2 / "targets/extranom.pkl", "rb")) if t["video"] in test)
print(n)
PY
}

# score files of each part (street-run, fixes-run): Review 4's general question, the chosen new VLM ($M), targets
oldvlm() { case $1 in val_scores|test_scores) echo "$F/vlm_extranom.pkl" ;; meva0312) echo "$FL/vlm_meva0312.pkl" ;;
                      iitb) echo "$V2/B/old/iitb/full_std/combined.pkl" ;; *) echo "$F/vlm_$1.pkl" ;; esac; }
newdir() { case $1 in val_scores) echo "$V2/B/$M/extranom" ;; test_scores) echo "$V2/T/$M/extranom_test" ;;
                      meva0312|iitb) echo "$V2/B/$M/$1" ;; *) echo "$V2/T/$M/$1" ;; esac; }
ptgt() { case $1 in val_scores|test_scores) echo "$V2/targets/extranom.pkl" ;; *) echo "$V2/targets/$1.pkl" ;; esac; }
bpose() { case $1 in extranom) echo "$P4/extranom_rescue" ;; meva0312) echo "$POSES/meva_1280/2018-03-12" ;;    # pose root
                     iitb) echo "$POSES/iitb_corridor_1280" ;; snatch) echo "$POSES/snatch_1280" ;; esac; }       # of a set

case "${1:-}" in
# ----------------------------------------------------------------------------------------------- submit
submit)
  DEP=""; J1=$(cpu v2-prep 05:00:00 bash hpc/vlm2.sh prep-run)
  # A24 and A48 start held; `release` (in screen on the login node) frees each when its model is downloaded
  DEP="--dependency=afterok:$J1"; J2=$(HOLD=1 gpu v2-A24 03:00:00 1g.24gb 32G bash hpc/vlm2.sh stageA-run 24)
  DEP="--dependency=afterany:$J2"; J3=$(HOLD=1 gpu v2-A48 02:00:00 2g.48gb 48G bash hpc/vlm2.sh stageA-run 48)
  DEP="--dependency=afterany:$J3"; J4=$(CPU_N=4 CPU_MEM=16G cpu v2-selA 00:30:00 bash hpc/vlm2.sh selA-run)
  DEP="--dependency=afterok:$J4"; J5=$(gpu v2-B24 05:00:00 1g.24gb 32G bash hpc/vlm2.sh stageB-run 24)
  J6=$(gpu v2-B48 05:00:00 2g.48gb 48G bash hpc/vlm2.sh stageB-run 48)
  DEP="--dependency=afterany:$J5:$J6"; J7=$(CPU_N=16 CPU_MEM=32G cpu v2-curve 01:30:00 bash hpc/vlm2.sh curve-run)
  printf 'B24=%s\nB48=%s\nA24=%s\nA48=%s\n' "$J5" "$J6" "$J2" "$J3" > "$V2/jobs.env"
  screen -dmS vlm2rel bash -c "bash hpc/vlm2.sh release $J2 $J3 > logs/vlm2_release.log 2>&1"
  echo "v2-prep $J1, v2-A24 $J2 (held), v2-A48 $J3 (held), v2-selA $J4, v2-B24 $J5, v2-B48 $J6, v2-curve $J7"
  echo "cancel: scancel $J1 $J2 $J3 $J4 $J5 $J6 $J7; screen -S vlm2rel -X quit"
  ;;
resubmit)   # 24 Nov: rerun from stage A (prep is done, models downloaded): CPU check first, then the GPU chain
  DEP=""; J0=$(CPU_N=8 CPU_MEM=32G cpu v2-check 01:00:00 bash hpc/vlm2.sh check-run)
  DEP="--dependency=afterok:$J0"; J2=$(gpu v2-A24 03:00:00 1g.24gb 32G bash hpc/vlm2.sh stageA-run 24)
  DEP="--dependency=afterany:$J2"; J3=$(gpu v2-A48 02:00:00 2g.48gb 48G bash hpc/vlm2.sh stageA-run 48)
  DEP="--dependency=afterany:$J3"; J4=$(CPU_N=4 CPU_MEM=16G cpu v2-selA 00:30:00 bash hpc/vlm2.sh selA-run)
  DEP="--dependency=afterok:$J4"; J5=$(gpu v2-B24 08:00:00 1g.24gb 32G bash hpc/vlm2.sh stageB-run 24)
  J6=$(gpu v2-B48 08:00:00 2g.48gb 48G bash hpc/vlm2.sh stageB-run 48)
  DEP="--dependency=afterany:$J5:$J6"; J7=$(CPU_N=16 CPU_MEM=32G cpu v2-curve 01:30:00 bash hpc/vlm2.sh curve-run)
  printf 'B24=%s\nB48=%s\nA24=%s\nA48=%s\n' "$J5" "$J6" "$J2" "$J3" > "$V2/jobs.env"
  echo "v2-check $J0, v2-A24 $J2, v2-A48 $J3, v2-selA $J4, v2-B24 $J5, v2-B48 $J6, v2-curve $J7"
  echo "cancel: scancel $J0 $J2 $J3 $J4 $J5 $J6 $J7"
  ;;
street)     # 24 Nov evening (user: "do both of these"): one CPU job, no GPU, reuses every score already made
  DEP=""; J=$(CPU_N=16 CPU_MEM=32G cpu v2-street 01:30:00 bash hpc/vlm2.sh street-run)
  echo "v2-street $J (cancel: scancel $J)"
  ;;
street-run)
  # Changed after the 24 Nov test results were seen (disclosed): the lines did not hold on Snatch's busy street.
  #  1 Snatch normal videos snatch_s_1 ... snatch_s_15 (14 videos, 2.7 h; rule fixed before looking at any
  #    per-video score: the lower half of the numbering, so neighbouring pieces of one recording mostly stay
  #    together) join validation; lines must keep MEVA 12 Mar, IITB-Corridor AND this street within the budget.
  #    The test keeps snatch_s_16 ... snatch_s_30 (15 videos, 3.8 h) and all 36 theft clips.
  #  2 "agree" pipelines: a flagged pair window counts only as much as the less confident of the new question
  #    (chosen VLM recipe) and Review 4's general question (7B, whole frame), so an alarm needs both to say yes.
  #    Review 4's VLM only checked windows above the 90th-percentile gate, so agreement exists only there;
  #    lone-person windows (the _s branch) keep the new question alone.
  source "$V2/gates.env"
  CH=$(cat "$V2/select/A3/chosen.txt"); M=${CH%%::*}; RC=${CH#*::}
  ST=$V2/street; mkdir -p "$ST"
  python - "$P/skeleton/snatch.pkl" "$L/snatch_incidents.csv" "$ST/snatch_val_ids.txt" <<'PY'
import csv, pickle, re, sys
inc = {r[0] for r in csv.reader(open(sys.argv[2])) if r and r[0] != "video"}
ids = sorted(v["video"] for v in pickle.load(open(sys.argv[1], "rb"))
             if v["video"] not in inc and int(re.search(r"(\d+)$", v["video"]).group(1)) <= 15)
open(sys.argv[3], "w").write("\n".join(ids) + "\n")
print(len(ids), "Snatch normal videos join validation:", " ".join(ids))
PY
  PARTS="val_scores test_scores meva0312 iitb meva snatch"
  pipes=(--pipeline "skeleton=$P/skeleton" --pipeline "combined=$P/combined")
  for mode in gate sum; do
    pipes+=(--pipeline "r4_$mode=$P/old_$mode")
    for q in 9 8; do for br in "" _s; do pipes+=(--pipeline "new_${mode}_g$q$br=$P/new_${mode}_g$q$br"); done; done
    for br in "" _s; do
      o=$P/agree_${mode}_g9$br; mkdir -p "$o"; pipes+=(--pipeline "agree_${mode}_g9$br=$o")
      for part in $PARTS; do
        python scripts/combine_scores.py --skeleton "$P/skeleton/$part.pkl" --vlm "$(newdir $part)" --vlm-recipe "$RC" \
          --vlm2 "$(oldvlm $part)" --gate "$G9" --mode $mode --ref "$S1/val_scores.pkl" \
          ${br:+--targets "$(ptgt $part)" --single-min-motion "$MG"} --out "$o/$part.pkl" | grep -v "without a second" || FAIL=1
      done
    done
  done
  for p in "${pipes[@]}"; do [ "$p" = --pipeline ] || [ -f "${p#*=}/snatch.pkl" ] || { echo "missing ${p#*=}/snatch.pkl"; FAIL=1; }; done
  common=(--labels "$L/extranom_incidents.csv" --test-ids "$L/extranom_test.txt" --snatch-labels "$L/snatch_incidents.csv"
          --budgets 1 5 10 14.4 20 --n-top 30000 --val-ids "$L/extranom_val.txt" "$V2/extra_ids.txt")
  echo "== lines on MEVA 12 Mar + IITB-Corridor + Snatch street (validation half); every set must hold"
  python scripts/budget_curve.py "${pipes[@]}" "${common[@]}" --val-footage meva0312 "iitb=$L/iitb_ignore.csv" \
    --snatch-val-ids "$ST/snatch_val_ids.txt" --out "$ST/curve" > /dev/null || FAIL=1
  echo "== the same lines without the street (as this morning), test on the same Snatch half, for comparison"
  python scripts/budget_curve.py "${pipes[@]}" "${common[@]}" --val-footage meva0312 "iitb=$L/iitb_ignore.csv" \
    --snatch-val-ids "$ST/snatch_val_ids.txt" --snatch-val-report-only --out "$ST/curve_nostreet" > /dev/null || FAIL=1
  cat "$ST/curve/curve.md"
  [ "$FAIL" = 0 ]
  ;;
fixes)      # 24 Nov night (user: "go ahead with these fixes"; target 30 false alarms per camera-day, no following)
  DEP=""; J=$(CPU_N=8 CPU_MEM=32G cpu v2-fixes 01:30:00 bash hpc/vlm2.sh fixes-run)
  echo "v2-fixes $J (cancel: scancel $J)"
  ;;
fixes-run)
  # Decided after the 24 Nov test results were seen (disclosed). Following (ExtrAnom "stalking": 5 validation,
  # 7 test clips) is left out everywhere (user: no long or multi-camera clips for it). Three fixes:
  #  1 softer agreement: the two questions joined by the mean, the geometric mean or min(new, old + D) with
  #    D = 0.1/0.2/0.3, besides min (both must say yes); lone-person branch on (it has never cost a false alarm)
  #  2 crowd bands: every pipeline also gets one line per crowd band (people per frame over the 2 min before a
  #    window: < 2, 2-4, >= 4), each set on that band's validation footage (budget_curve.py --crowd)
  #  3 street folds: A = street videos 1-15 in validation (as before), B = 16-30; each fold chooses on its own
  #    validation data; the two test halves together give one street estimate
  # Every pipeline is chosen per budget on validation; test is only reported.
  source "$V2/gates.env"
  CH=$(cat "$V2/select/A3/chosen.txt"); M=${CH%%::*}; RC=${CH#*::}
  FX=$V2/fixes; mkdir -p "$FX/ids"
  echo "== people per frame of every window (window files of the combined model)"
  python scripts/crowd_counts.py --windows "$C/w4/extranom" "$C/w4/iitb" "$C/w4/meva0312" "$C/w4/meva" "$C/w4/snatch" \
    --out "$FX/crowd_counts.pkl" --workers "$CPUS" || FAIL=1
  python scripts/fix_ids.py --labels "$L/extranom_incidents.csv" --ids "$L/extranom_val.txt" "$V2/extra_ids.txt" \
    "$L/extranom_test.txt" --snatch "$P/skeleton/snatch.pkl" --snatch-labels "$L/snatch_incidents.csv" \
    --crowd "$FX/crowd_counts.pkl" --out "$FX/ids" || FAIL=1
  PARTS="val_scores test_scores meva0312 iitb meva snatch"
  pipes=(--pipeline "skeleton=$P/skeleton" --pipeline "combined=$P/combined")
  for mode in gate sum; do
    pipes+=(--pipeline "r4_$mode=$P/old_$mode")
    for q in 9 8; do for br in "" _s; do pipes+=(--pipeline "new_${mode}_g$q$br=$P/new_${mode}_g$q$br"); done; done
    for br in "" _s; do pipes+=(--pipeline "agree_${mode}_g9$br=$P/agree_${mode}_g9$br"); done
    for how in mean geo shift:0.1 shift:0.2 shift:0.3; do
      tag=${how/:/}; o=$P/agree_${mode}_g9_s_$tag; mkdir -p "$o"; pipes+=(--pipeline "agree_${mode}_g9_s_$tag=$o")
      for part in $PARTS; do
        python scripts/combine_scores.py --skeleton "$P/skeleton/$part.pkl" --vlm "$(newdir $part)" --vlm-recipe "$RC" \
          --vlm2 "$(oldvlm $part)" --agree "$how" --gate "$G9" --mode $mode --ref "$S1/val_scores.pkl" \
          --targets "$(ptgt $part)" --single-min-motion "$MG" --out "$o/$part.pkl" | grep -v "without a second" || FAIL=1
      done
    done
  done
  common=(--labels "$L/extranom_incidents.csv" --snatch-labels "$L/snatch_incidents.csv" --budgets 10 20 30
          --n-top 30000 --test-ids "$FX/ids/extranom_test_nostalk.txt"
          --val-ids "$FX/ids/extranom_val_nostalk.txt" "$FX/ids/extra_ids_nostalk.txt"
          --val-footage meva0312 "iitb=$L/iitb_ignore.csv" --crowd "$FX/crowd_counts.pkl")
  for f in A B; do
    echo "== fold $f: lines on MEVA 12 Mar + IITB-Corridor + street half $f (every set must hold); one line, and per crowd band"
    python scripts/budget_curve.py "${pipes[@]}" "${common[@]}" --snatch-val-ids "$FX/ids/snatch_val_$f.txt" \
      --out "$FX/fold$f" > /dev/null || FAIL=1
  done
  fs=(--fold "A=$FX/foldA/curve.json" --fold "B=$FX/foldB/curve.json")
  python scripts/fold_summary.py "${fs[@]}" --title "**All pipelines** (one line or crowd bands)" --out "$FX/folds_all.md" || FAIL=1
  python scripts/fold_summary.py "${fs[@]}" --exclude +crowd --title "**One line for all footage** (fixes 1 and 3)" \
    --out "$FX/folds_one_line.md" > /dev/null || FAIL=1
  python scripts/fold_summary.py "${fs[@]}" --family +crowd --title "**Crowd bands only** (fix 2)" \
    --out "$FX/folds_crowd.md" > /dev/null || FAIL=1
  cat "$FX/folds_one_line.md" "$FX/folds_crowd.md"
  [ "$FAIL" = 0 ]
  ;;
missed)     # 25 Nov (user: "show me the pictures of the incidents that are not being caught ... blur the faces")
  DEP=""; J=$(CPU_N=4 CPU_MEM=8G cpu v2-missed 00:30:00 bash hpc/vlm2.sh missed-run)
  echo "v2-missed $J (cancel: scancel $J)"
  ;;
missed-run)
  # Stills of every incident the target-30 setup misses (agree_gate_g9_s at LINE, fold A: 0.407), faces blurred
  # from the pose heads (tracked + untracked detections) and, if the file is there, OpenCV's YuNet face detector.
  # Only the blurred sheets and facts.json in $PRIVATE/missed_examples are meant to be copied off the HPC.
  FX=$V2/fixes; FM=$WEIGHTS/face_detection_yunet_2023mar.onnx; FACE=(); [ -f "$FM" ] && FACE=(--face-model "$FM")
  rm -rf "$PRIVATE/missed_examples"
  python scripts/render_missed.py --pipes "$P" --line "${LINE:-0.407}" --labels "$L/extranom_incidents.csv" \
    --val-ids "$FX/ids/extranom_val_nostalk.txt" "$FX/ids/extra_ids_nostalk.txt" \
    --test-ids "$FX/ids/extranom_test_nostalk.txt" --snatch-labels "$L/snatch_incidents.csv" \
    --videos "$PRIVATE/extranom" --poses "$POSES/r4/extranom_rescue_tracked" "$POSES/r4/extranom_rescue" \
    "$POSES/extranom_1280" "$POSES/untracked/extranom_1280" --snatch-videos "$PRIVATE/snatch" \
    --snatch-poses "$POSES/snatch_1280" "$POSES/untracked/snatch_1280" "${FACE[@]}" \
    --out "$PRIVATE/missed_examples" || FAIL=1
  [ "$FAIL" = 0 ]
  ;;
box)        # 25 Nov (user: "Do 5"): red boxes on the flagged people; a pilot on validation data only
  DEP=""; J1=$(CPU_N=32 CPU_MEM=64G cpu v2-boxprep 02:30:00 bash hpc/vlm2.sh boxprep-run)
  DEP="--dependency=afterok:$J1"; J2=$(gpu v2-box 01:30:00 1g.24gb 32G bash hpc/vlm2.sh box-run)
  echo "v2-boxprep $J1 (CPU), v2-box $J2 (GPU; cancel: scancel $J1 $J2)"
  ;;
boxprep-run)
  # Item 5 of the 25 Nov list: the chosen VLM sees the whole frame with a red rectangle on each flagged person
  # (vlm_check.py view "box"), with the same question and with one that mentions the rectangles.
  # Decided after the 24 Nov test results were seen (disclosed); judged on validation data only:
  #   incidents  ExtrAnom validation + the no-pair training clips, without stalking (65)
  #   normal     NBOX sampled windows each from MEVA 12 Mar, IITB-Corridor and the street's validation half
  #              (Snatch normal videos 1-15, fold A). Stage A's sample had no street windows, and the snatching
  #              question answers 0.2 or more on half of them: that is what keeps the alarm line high.
  # Rule (fixed before any box result): the box replaces the whole frame only if it catches at least 2 more of
  # the incidents at the line where 2% of the pooled normal sample pass (vlm_select.py --baseline full).
  # The whole-frame answers exist already (stage B) and are copied, so the GPU only works on the box view.
  # This step (CPU): the target files again, now with the ids of the flagged people, for this footage only.
  source "$V2/gates.env"; FX=$V2/fixes; BT=$V2/box/targets; mkdir -p "$BT"
  export OMP_NUM_THREADS=$(( CPUS >= 8 ? CPUS / 4 : 1 ))
  pids=()
  python -u scripts/vlm_targets.py --windows "$C/w4/extranom" --scores "$S1/val_scores.pkl" "$S1/test_scores.pkl" --all \
    --ckpts $CK --poses "$(bpose extranom)" --prefix ex_ --folder-in-id \
    --ids "$FX/ids/extranom_val_nostalk.txt" "$FX/ids/extra_ids_nostalk.txt" --out "$BT/extranom.pkl" \
    > "$V2/logs/boxprep_extranom.log" 2>&1 & pids+=($!)
  for set in meva0312 iitb snatch; do
    case $set in iitb) pf=iitb_; sco=$SK/max4+persist/iitb.pkl; ex=(--ignore "$L/iitb_ignore.csv") ;;
                 snatch) pf=snatch_; sco=$S1/snatch.pkl; ex=(--ids "$FX/ids/snatch_val_A.txt") ;;
                 *) pf=meva_; sco=$S1/$set.pkl; ex=() ;; esac
    python -u scripts/vlm_targets.py --windows "$C/w4/$set" --scores "$sco" --gate "$G8" --ckpts $CK ${ex[@]+"${ex[@]}"} \
      --poses "$(bpose $set)" --prefix "$pf" --out "$BT/$set.pkl" > "$V2/logs/boxprep_$set.log" 2>&1 & pids+=($!)
  done
  for pid in "${pids[@]}"; do wait "$pid" || FAIL=1; done
  for set in extranom meva0312 iitb snatch; do echo "$set: $(tail -1 "$V2/logs/boxprep_$set.log")"; done
  [ "$FAIL" = 0 ] || { echo "boxprep failed (logs: $V2/logs/boxprep_*.log): the GPU job will not start"; exit 1; }
  echo "== check: the box run and its table with a fake VLM on a few windows (CPU), before any GPU time is spent"
  rm -rf "$V2/box/check"
  FAKE=1 NBOX=20 BX=$V2/box/check bash hpc/vlm2.sh box-run > "$V2/logs/box_fakecheck.log" 2>&1 \
    || { echo "CHECK FAILED:"; tail -25 "$V2/logs/box_fakecheck.log"; exit 1; }
  grep -E "^box view:|^chosen" "$V2/logs/box_fakecheck.log" | tail -6; echo "CHECK PASSED (fake VLM)"
  ;;
box-run)
  source "$V2/gates.env"; FX=$V2/fixes; BT=$V2/box/targets; export BX=${BX:-$V2/box}; NBOX=${NBOX:-600}
  CH=$(cat "$V2/select/A3/chosen.txt"); M=${CH%%::*}; RC=${CH#*::}; VP=${RC%%/*}; PL=${VP#*_}; Q=${RC#*/}
  [ "${VP%%_*}" = full ] || { echo "the chosen recipe ($RC) is not a whole-frame one: nothing to compare the box with"; exit 1; }
  smp="--min-score=$G8 --single-min-motion=$MG --sample $NBOX --seed 0"
  tag=box_$(basename "$BX"); mkdir -p "$V2/plans" "$BX"; pl=$V2/plans/$tag.txt
  { echo "--targets $BT/extranom.pkl $(src extranom) --poses $(bpose extranom) --out $BX/$M/extranom $ALLW --reuse $V2/B/$M/extranom $A/$M/extranom $BX/$M/extranom"
    echo "--targets $BT/meva0312.pkl $(src meva0312) --poses $(bpose meva0312) --out $BX/$M/meva0312 $smp --reuse $V2/B/$M/meva0312 $BX/$M/meva0312"
    echo "--targets $BT/iitb.pkl $(src iitb) --poses $(bpose iitb) --out $BX/$M/iitb $smp --reuse $V2/B/$M/iitb $BX/$M/iitb"
    echo "--targets $BT/snatch.pkl $(src snatch) --poses $(bpose snatch) --out $BX/$M/snatch $smp --reuse $V2/T/$M/snatch $BX/$M/snatch"; } > "$pl"
  echo "== $M on $NBOX sampled normal windows per set and every validation incident window: whole frame (copied) and box"
  vcp "$M" "$tag" "$pl" --variants "full:$PL" "box:$PL" --questions "$Q" "${Q}_box" || FAIL=1
  bash hpc/vlm2.sh boxsel-run || FAIL=1
  [ "$FAIL" = 0 ]
  ;;
boxsel-run)
  source "$V2/gates.env"; FX=$V2/fixes; BT=$V2/box/targets; BX=${BX:-$V2/box}
  CH=$(cat "$V2/select/A3/chosen.txt"); M=${CH%%::*}; RC=${CH#*::}; VP=${RC%%/*}; PL=${VP#*_}; Q=${RC#*/}
  sel() { python scripts/vlm_select.py --cand "full=$BX/$M::full_$PL/$Q" "box=$BX/$M::box_$PL/$Q" \
            "box_pointed=$BX/$M::box_$PL/${Q}_box" --targets "$BT/extranom.pkl" --labels "$L/extranom_incidents.csv" \
            --val-ids "$FX/ids/extranom_val_nostalk.txt" "$FX/ids/extra_ids_nostalk.txt" --gate "$G8" --motion-gate "$MG" \
            --baseline full --min-gain 2 --share-at 0.2 0.3 "$@" > /dev/null; }
  sel --normal-sets meva0312 iitb snatch --out "$BX/select/pooled" || FAIL=1
  sel --normal-sets snatch --out "$BX/select/street" || FAIL=1
  { echo "# Red boxes on the flagged people: pilot on validation data (25 Nov)"; echo
    echo "full = the whole frame as now ($M, $RC); box = the same frames with a red rectangle on each flagged person;"
    echo "box_pointed = box with the question that mentions the rectangles."; echo
    echo "## The rule: line on the pooled normal sample (campus, corridor, street)"; cat "$BX/select/pooled/selection.md"; echo
    echo "chosen: $(cat "$BX/select/pooled/chosen.txt")"; echo
    echo "## Reported only: line on the street sample alone"; cat "$BX/select/street/selection.md"
    echo; for f in "$BX/$M"/*/timing_*.json; do if [ -f "$f" ]; then python -c "
import json, sys
t = json.load(open(sys.argv[1])); b = t.get('box_view', {})
print(sys.argv[1].split('/')[-2] + ':', t['windows'], 'windows asked,', round(t['s_per_window'], 2), 's each; box view:', b.get('unmarked', '-'), 'of', b.get('windows', '-'), 'windows had no rectangle')" "$f"; fi; done
  } > "$BX/summary.md"
  cat "$BX/summary.md"
  [ "$FAIL" = 0 ]
  ;;
pilot3)     # 26 Nov (user: "try whatever you want under the budget ... I want the results to be better"): which view
  # should the second look get? A CPU check with a fake VLM first, then one GPU job; validation data only.
  DEP=""; J1=$(CPU_N=4 CPU_MEM=16G cpu v3-pcheck 00:20:00 bash hpc/vlm2.sh pcheck3-run)
  DEP="--dependency=afterok:$J1"; J2=$(gpu v3-pilot 02:00:00 1g.24gb 32G bash hpc/vlm2.sh pilot3-run)
  echo "v3-pcheck $J1 (CPU), v3-pilot $J2 (GPU; cancel: scancel $J1 $J2)"
  ;;
pcheck3-run)
  rm -rf "$V2/look/check_pilot"
  FAKE=1 NSMP=40 LKP=$V2/look/check_pilot bash hpc/vlm2.sh pilot3-run > "$V2/logs/pilot3_fakecheck.log" 2>&1 \
    || { echo "CHECK FAILED:"; tail -25 "$V2/logs/pilot3_fakecheck.log"; exit 1; }
  grep -E "^--min-prev|^done:|^View chosen" "$V2/logs/pilot3_fakecheck.log" | tail -12; echo "CHECK PASSED (fake VLM)"
  ;;
pilot3-run)
  # The second look (decided after the 24 Nov test results were seen: disclosed). The quick look (24 Nov recipe:
  # whole frame, 4 s, 2 frames/s, 448 px, snatching question) has answered every window; windows it answers at
  # TAU or more get a second look. Candidates for it, on the box pilot's windows (every validation incident
  # window, 600 sampled normal windows each from MEVA 12 Mar, IITB-Corridor and the street's validation half):
  #   full_std  the same frames, six questions (three new ones: snatch_contrast, assault, ordinary)
  #   full_long 16 s around the window at 1 frame/s
  #   hi_std    the 4 s window at twice the frame size (896 px)
  # Rule fixed before any answer (scripts/look_select.py): full_std stays unless another view catches at least
  # 2 more validation incidents at the 98% line of the pooled normal sample and is not behind at the 99% line.
  source "$V2/gates.env"; FX=$V2/fixes; BT=$V2/box/targets; LKP=${LKP:-$V2/look/pilot}; NSMP=${NSMP:-600}; TAU=${TAU:-0.2}
  CH=$(cat "$V2/select/A3/chosen.txt"); M=${CH%%::*}; RC=${CH#*::}
  [ "$RC" = full_std/snatching ] || { echo "the quick look is $RC, not full_std/snatching: adapt this step first"; exit 1; }
  smp="--min-score=$G8 --single-min-motion=$MG --sample $NSMP --seed 0"
  tag=pilot3_$(basename "$LKP"); mkdir -p "$V2/plans" "$LKP"; pl=$V2/plans/$tag.txt
  { echo "--targets $BT/extranom.pkl $(src extranom) --out $LKP/$M/extranom $ALLW --reuse $V2/box/$M/extranom $LKP/$M/extranom --prev $V2/box/$M/extranom"
    for s in meva0312 iitb snatch; do
      echo "--targets $BT/$s.pkl $(src $s) --out $LKP/$M/$s $smp --reuse $V2/box/$M/$s $LKP/$M/$s --prev $V2/box/$M/$s"
    done; } > "$pl"
  echo "== $M, second look on windows the quick look answered at $TAU or more: full_std, full_long, hi_std; six questions"
  vcp "$M" "$tag" "$pl" --variants full:std full:long hi:std \
    --questions snatching snatch_contrast combined contact assault ordinary --feats combined snatching \
    --min-prev "full_std/snatching:$TAU" || FAIL=1
  grep -E "prompt tokens|^--min-prev" "$V2/logs/$tag.log" | sort -u | head -12 || true
  python scripts/look_select.py --root "$LKP/$M" --quick-root "$V2/box/$M" --quick full_std/snatching --tau "$TAU" \
    --views full_std full_long hi_std --normal-sets meva0312 iitb snatch --targets "$BT/extranom.pkl" \
    --labels "$L/extranom_incidents.csv" --val-ids "$FX/ids/extranom_val_nostalk.txt" "$FX/ids/extra_ids_nostalk.txt" \
    --gate "$G8" --motion-gate "$MG" --out "$LKP/select" || FAIL=1
  for f in "$LKP/$M"/*/timing_*.json; do if [ -f "$f" ]; then python -c "
import json, sys
t = json.load(open(sys.argv[1]))
print(sys.argv[1].split('/')[-2] + ':', t['windows'], 'windows,', round(t['s_per_window'], 2), 's each; model s per view', {k: round(v, 2) for k, v in t.get('model_s_per_view', {}).items()}, 'tokens', t.get('tokens_per_view'), 'peak GB', round(t.get('peak_gb', 0), 1), 'failures', t.get('model_failures'))" "$f"; fi; done
  [ "$FAIL" = 0 ]
  ;;
look3)      # 26 Nov: the second look on every window the quick look did not reject + our training clips (GPU),
  # then the read-outs and the curve (CPU). VIEW = the pilot's choice unless given; LOOK_LIMIT = the GPU time limit.
  DEP=""; J1=$(CPU_N=8 CPU_MEM=32G cpu v3-lcheck 00:45:00 bash hpc/vlm2.sh lcheck3-run)
  DEP="--dependency=afterok:$J1"; J2=$(gpu v3-look "${LOOK_LIMIT:-06:00:00}" 1g.24gb 32G bash hpc/vlm2.sh look3-run)
  DEP="--dependency=afterany:$J2"; J3=$(CPU_N=16 CPU_MEM=64G cpu v3-curve 02:00:00 bash hpc/vlm2.sh curve3-run)
  echo "v3-lcheck $J1 (CPU), v3-look $J2 (GPU), v3-curve $J3 (CPU); cancel: scancel $J1 $J2 $J3"
  ;;
lcheck3-run)
  # the whole chain with a fake VLM on a few windows of every set, on the real files, before any GPU hour is spent
  K=$V2/look/check_full; rm -rf "$K"
  export FAKE=1 CHECK_SAMPLE=120 LKF=$K P3=$K/pipes CV3=$K/curve
  bash hpc/vlm2.sh look3-run > "$V2/logs/look3_fakecheck.log" 2>&1 \
    || { echo "CHECK FAILED (look3-run):"; tail -25 "$V2/logs/look3_fakecheck.log"; exit 1; }
  bash hpc/vlm2.sh curve3-run > "$V2/logs/curve3_fakecheck.log" 2>&1 \
    || { echo "CHECK FAILED (curve3-run):"; tail -40 "$V2/logs/curve3_fakecheck.log"; exit 1; }
  grep -E "^done:|^nothing left" "$V2/logs/look3_fakecheck.log" | tail -9
  grep -E "^training clips|^normal CCTV|^level|^\| 30 " "$V2/logs/curve3_fakecheck.log" | tail -14; echo "CHECK PASSED (fake VLM)"
  ;;
look3-run)
  # Decided after the 24 Nov test results were seen (disclosed). The second look of the chosen VLM, in the view the
  # pilot chose (scripts/look_select.py), with six questions and the hidden state of two of them, on:
  #   every window of the validation and test data that the quick look answered at TAU or more (pairs at or above
  #   the 80th-percentile gate, lone people at or above the motion line; ExtrAnom: every pair and lone window);
  #   our ExtrAnom training clips (no stalking, not the 20 no-pair clips that are validation): the quick look on
  #   every window, the second look on incident clips' windows at TAU or more and on normal clips' windows at
  #   TAUN (0.1) or more (the read-out is trained only on windows the quick look found at least a little suspicious).
  # Order: validation first, then the test sets, then the training clips; a rerun continues (--reuse).
  source "$V2/gates.env"; FX=$V2/fixes; LK=$V2/look; LKF=${LKF:-$LK/full}; TAU=${TAU:-0.2}; TAUN=${TAUN:-0.1}; T=$V2/targets
  CH=$(cat "$V2/select/A3/chosen.txt"); M=${CH%%::*}
  VIEW=${VIEW:-$(cat "$LK/pilot/select/chosen_view.txt")}; VV=${VIEW/_/:}
  mkdir -p "$LKF" "$V2/plans"; echo "$VIEW" > "$LKF/view.txt"
  python - "$L" "$V2" "$LKF" <<'PY'
import csv, pathlib, sys
L, V2, LKF = map(pathlib.Path, sys.argv[1:4])
cls = {r[0]: (r[3] if len(r) > 3 and r[3] else "incident").lower() for r in csv.reader(open(L / "extranom_incidents.csv")) if r and r[0] != "video"}
ids = lambda f: [l.strip() for l in open(f) if l.strip()]
extra = set(ids(V2 / "extra_ids.txt"))
train = [v for v in ids(L / "extranom_train.txt") if v not in extra and cls.get(v, "normal") != "stalking"]
inc, nor = [v for v in train if v in cls], [v for v in train if v not in cls]
(LKF / "train_inc.txt").write_text("\n".join(inc) + "\n"); (LKF / "train_nor.txt").write_text("\n".join(nor) + "\n")
print(f"training clips: {len(inc)} incident, {len(nor)} normal (no stalking, not the {len(extra)} no-pair clips in validation)")
PY
  ex="--targets $T/extranom.pkl $(src extranom)"; gm="--min-score=$G8 --single-min-motion=$MG"
  PR=$LK/pilot/$M; [ "$FAKE" = 1 ] && PR=$LKF/no_pilot      # the fake check must not mix in the pilot's real answers
  tag=look3_$(basename "$LKF"); pl=$V2/plans/$tag.txt
  { echo "$ex --ids $FX/ids/extranom_val_nostalk.txt $FX/ids/extra_ids_nostalk.txt $ALLW --prev $V2/B/$M/extranom --reuse $PR/extranom $LKF/$M/extranom --out $LKF/$M/extranom"
    for s in meva0312 iitb; do
      echo "--targets $T/$s.pkl $(src $s) $gm --prev $V2/B/$M/$s --reuse $PR/$s $LKF/$M/$s --out $LKF/$M/$s"; done
    echo "--targets $T/snatch.pkl $(src snatch) $gm --prev $V2/T/$M/snatch --reuse $PR/snatch $LKF/$M/snatch --out $LKF/$M/snatch"
    echo "$ex --ids $FX/ids/extranom_test_nostalk.txt $ALLW --prev $V2/T/$M/extranom_test --reuse $LKF/$M/extranom_test --out $LKF/$M/extranom_test"
    echo "--targets $T/meva.pkl $(src meva) $gm --prev $V2/T/$M/meva --reuse $LKF/$M/meva --out $LKF/$M/meva"
    echo "$ex --ids $LKF/train_inc.txt $LKF/train_nor.txt $ALLW --variants full:std --questions snatching --feats --min-prev none --reuse $LKF/$M/trainq --out $LKF/$M/trainq"
    echo "$ex --ids $LKF/train_inc.txt $ALLW --prev $LKF/$M/trainq --reuse $LKF/$M/train_inc --out $LKF/$M/train_inc"
    echo "$ex --ids $LKF/train_nor.txt $ALLW --min-prev full_std/snatching:$TAUN --prev $LKF/$M/trainq --reuse $LKF/$M/train_nor --out $LKF/$M/train_nor"; } > "$pl"
  echo "== $M, second look ($VIEW) on windows the quick look answered at $TAU or more; then the training clips"
  vcp "$M" "$tag" "$pl" --variants "$VV" --questions snatching snatch_contrast combined contact assault ordinary \
    --feats combined snatching --min-prev "full_std/snatching:$TAU" || FAIL=1
  grep -E "^--min-prev|^done:|^nothing left|model failed" "$V2/logs/$tag.log" | cut -c1-200 | tail -40 || true
  [ "$FAIL" = 0 ]
  ;;
curve3-run)
  # Read-outs (scripts/vlm_readout.py), pipelines, smoothing, and recall at 10/20/30 false alarms per camera-day
  # for both street folds. Every pipeline, old and new, competes on validation; test is only reported.
  # Fixed before any full-run result (look_notord and look_mean2 after the pilot's validation table): the pipelines listed here; smoothing (scripts/smooth_scores.py) as a second version
  # of each new pipeline and of the current best; a pipeline may be chosen only if its line flags at most 3 of
  # the 29 validation normal clips (budget_curve.py --max-val-normals).
  source "$V2/gates.env"; FX=$V2/fixes; LK=$V2/look; LKF=${LKF:-$LK/full}; TAU=${TAU:-0.2}
  P3=${P3:-$P}; CV3=${CV3:-$LK/curve}; SC=$LKF/scores
  CH=$(cat "$V2/select/A3/chosen.txt"); M=${CH%%::*}; VIEW=$(cat "$LKF/view.txt")
  PARTS="val_scores test_scores meva0312 iitb meva snatch"
  lookdir() { case $1 in val_scores) echo "$LKF/$M/extranom" ;; test_scores) echo "$LKF/$M/extranom_test" ;; *) echo "$LKF/$M/$1" ;; esac; }
  mkdir -p "$P3" "$CV3"
  for f in A B; do
    echo "== read-outs, street fold $f"
    python scripts/vlm_readout.py --view "$VIEW" $(for p in $PARTS; do echo "--part $p=$(lookdir $p):$(newdir $p)"; done) \
      --train "$LKF/$M/train_inc" "$LKF/$M/train_nor" --train-quick "$LKF/$M/trainq" --labels "$L/extranom_incidents.csv" \
      --train-ids "$LKF/train_inc.txt" "$LKF/train_nor.txt" --snatch-labels "$L/snatch_incidents.csv" \
      --snatch-val-ids "$FX/ids/snatch_val_$f.txt" --iitb-ignore "$L/iitb_ignore.csv" --tau "$TAU" --tau-neg "${TAUN:-0.1}" \
      --fold $f --out "$SC" || FAIL=1
  done
  echo "== pipelines: skeleton gate (90th / 80th percentile) + lone-person branch, each also smoothed"
  made=()
  for n in look_snatch look_contrast look_agree look_notord look_mean2 read1x read2x read1_fA read1_fB read2_fA read2_fB; do
    [ -f "$SC/$n/snatch.pkl" ] || { echo "no scores for $n: left out"; continue; }
    for q in 9 8; do
      g=G$q; o=$P3/${n}_g$q; mkdir -p "$o"
      for part in $PARTS; do
        python scripts/combine_scores.py --skeleton "$P/skeleton/$part.pkl" --vlm "$SC/$n/$part.pkl" --gate "${!g}" --mode gate \
          --targets "$(ptgt $part)" --single-min-motion "$MG" --out "$o/$part.pkl" > /dev/null || FAIL=1
      done
      python scripts/smooth_scores.py --in "$o" --out "${o}_sm" > /dev/null || FAIL=1
      made+=("${n}_g$q")
    done
  done
  python scripts/smooth_scores.py --in "$P/agree_gate_g9_s" --out "$P3/agree_gate_g9_s_sm" > /dev/null || FAIL=1
  old=(--pipeline "skeleton=$P/skeleton" --pipeline "combined=$P/combined")
  for mode in gate sum; do
    old+=(--pipeline "r4_$mode=$P/old_$mode")
    for q in 9 8; do for br in "" _s; do old+=(--pipeline "new_${mode}_g$q$br=$P/new_${mode}_g$q$br"); done; done
    for br in "" _s; do old+=(--pipeline "agree_${mode}_g9$br=$P/agree_${mode}_g9$br"); done
    for tg in mean geo shift0.1 shift0.2 shift0.3; do old+=(--pipeline "agree_${mode}_g9_s_$tg=$P/agree_${mode}_g9_s_$tg"); done
  done
  old+=(--pipeline "agree_gate_g9_s_sm=$P3/agree_gate_g9_s_sm")
  common=(--labels "$L/extranom_incidents.csv" --snatch-labels "$L/snatch_incidents.csv" --budgets 10 20 30
          --n-top 30000 --test-ids "$FX/ids/extranom_test_nostalk.txt" --max-val-normals 3
          --val-ids "$FX/ids/extranom_val_nostalk.txt" "$FX/ids/extra_ids_nostalk.txt"
          --val-footage meva0312 "iitb=$L/iitb_ignore.csv")
  for f in A B; do
    new=()
    for m in "${made[@]}"; do
      case $m in *_f[AB]_*) [ "${m/_f$f/}" != "$m" ] || continue; nm=${m/_f$f/} ;; *) nm=$m ;; esac
      new+=(--pipeline "$nm=$P3/$m" --pipeline "${nm}_sm=$P3/${m}_sm")
    done
    echo "== fold $f: lines on MEVA 12 Mar + IITB-Corridor + street half $f (every set must hold)"
    python scripts/budget_curve.py "${old[@]}" "${new[@]}" "${common[@]}" --snatch-val-ids "$FX/ids/snatch_val_$f.txt" \
      --out "$CV3/fold$f" > /dev/null || FAIL=1
  done
  fs=(--fold "A=$CV3/foldA/curve.json" --fold "B=$CV3/foldB/curve.json")
  { python scripts/fold_summary.py "${fs[@]}" --title "**Chosen on validation, every pipeline competing** (second look: $VIEW)" --out "$CV3/chosen.md"
    echo; python scripts/fold_summary.py "${fs[@]}" --only agree_gate_g9_s --title "**The best before today (agree_gate_g9_s)**" --out "$CV3/before.md"
    for fam in look_snatch look_contrast look_agree look_notord look_mean2 read1x read2x read1_ read2_; do
      echo; python scripts/fold_summary.py "${fs[@]}" --family "$fam" --title "**Best of the $fam pipelines (gate, smoothing chosen on validation)**" --out "$CV3/family_$fam.md"
    done; } > "$CV3/summary.md" || FAIL=1
  cat "$CV3/summary.md"
  [ "$FAIL" = 0 ]
  ;;
curve4)     # 26 Nov: the scorer also trained on harmless close interactions (CPU job, 0 GPU-hours)
  DEP=; J=$(CPU_N=16 CPU_MEM=64G cpu v4-curve 01:00:00 bash hpc/vlm2.sh curve4-both)
  echo "v4-curve $J (CPU; cancel: scancel $J); results: $V2/look/friendly/summary.md"
  ;;
curve4-both) # first the whole step on the fake-checker answers of the dry runs, then the real one
  LKF=$V2/look/check_full FRA=${SHARED:-/scratch/$USER/ws-shared}/runs/vlm2/unseen/friendly/check UNSUB=/check \
    O4=$V2/look/friendly_check bash hpc/vlm2.sh curve4-run > "$V2/logs/curve4_fakecheck.log" 2>&1 \
    || { echo "CHECK FAILED (curve4-run on fake answers):"; tail -40 "$V2/logs/curve4_fakecheck.log"; exit 1; }
  echo "CHECK PASSED (fake answers)"; tail -6 "$V2/logs/curve4_fakecheck.log" | cut -c1-200
  bash hpc/vlm2.sh curve4-run
  ;;
curve4-run)
  # The trained scorer raised false alarms on BEHAVE while people met, walked together and split up (26 Nov).
  # Here it gets a third kind of training negative: harmless close interactions from AIRTLab and CAVIAR, the "fit"
  # half of scripts/friendly_setup.py (vlm_readout.py --extra-neg: read1f / read2f). Everything else is as in
  # curve3-run: same training clips, same validation footage for the lines, same budgets, both street folds.
  # Decided after test results were seen (BEHAVE, UCF-Crime and the ExtrAnom / street test): disclose.
  # Fixed here, before any result with the friendly clips:
  #   - one setting only: the friendly negatives carry a third of the negative weight (no value is tried and picked)
  #   - read2f_g8 replaces read2_g8 as the final scorer only if, at 30 false alarms per camera-day, it catches at
  #     most 2 fewer validation incidents than read2_g8 in BOTH folds (validation has no friendly footage, so it
  #     can only show what the change costs)
  #   - what the change buys is then only reported: false alarms on the friendly "held" half (never trained on),
  #     on BEHAVE (already seen: not a clean test any more), on UCF-Crime and on the usual test sets
  source "$V2/gates.env"; FX=$V2/fixes; LK=$V2/look; LKF=${LKF:-$LK/full}; TAU=${TAU:-0.2}
  WS=${SHARED:-/scratch/$USER/ws-shared}; FR=${FR:-$WS/runs/vlm2/unseen/friendly}
  O4=${O4:-$LK/friendly}; SC=$O4/scores; PN=$O4/pipes; CV4=$O4/curve; CV3=${CV3:-$LK/curve}
  CH=$(cat "$V2/select/A3/chosen.txt"); M=${CH%%::*}; VIEW=$(cat "$LKF/view.txt")
  PARTS="val_scores test_scores meva0312 iitb meva snatch"
  lookdir() { case $1 in val_scores) echo "$LKF/$M/extranom" ;; test_scores) echo "$LKF/$M/extranom_test" ;; *) echo "$LKF/$M/$1" ;; esac; }
  udir() { case $1 in friendly) echo "${FRA:-$FR}" ;; *) echo "${UNROOT:-$V2/unseen}/$1${UNSUB:-}" ;; esac; }   # answers of an unseen set
  utgt() { case $1 in friendly) echo "$FR/targets.pkl" ;; *) echo "$V2/unseen/$1/targets.pkl" ;; esac; }
  USETS=; for u in ucf behave friendly; do [ -d "$(udir $u)/$M/look" ] && USETS="$USETS $u"; done
  case " $USETS " in *" friendly "*) ;; *) echo "no checker answers for the friendly clips yet ($(udir friendly)/$M/look)"; exit 1 ;; esac
  mkdir -p "$O4/logs" "$CV4"
  for f in A B; do
    echo "== read-outs with and without the friendly negatives, street fold $f"
    python scripts/vlm_readout.py --view "$VIEW" $(for p in $PARTS; do echo "--part $p=$(lookdir $p):$(newdir $p)"; done) \
      $(for u in $USETS; do echo "--part $u=$(udir $u)/$M/look:$(udir $u)/$M/quick"; done) \
      --extra-neg friendly --extra-neg-ids "$FR/ids_fit.txt" \
      --train "$LKF/$M/train_inc" "$LKF/$M/train_nor" --train-quick "$LKF/$M/trainq" --labels "$L/extranom_incidents.csv" \
      --train-ids "$LKF/train_inc.txt" "$LKF/train_nor.txt" --snatch-labels "$L/snatch_incidents.csv" \
      --snatch-val-ids "$FX/ids/snatch_val_$f.txt" --iitb-ignore "$L/iitb_ignore.csv" --tau "$TAU" --tau-neg "${TAUN:-0.1}" \
      --fold $f --out "$SC" > "$O4/logs/readout_$f.log" 2>&1 || { echo "read-out failed: $O4/logs/readout_$f.log"; FAIL=1; }
    grep -E "^extra harmless|with the extra harmless|WARNING" "$O4/logs/readout_$f.log" | cut -c1-260 || true
  done
  [ "$FAIL" = 0 ] || exit 1
  python - "$SC" "$LKF/scores" <<'PY' || FAIL=1
import pathlib, pickle, sys
import numpy as np
new, old = map(pathlib.Path, sys.argv[1:3]); bad = 0
for n in ("read2_fA", "read2_fB"):
    for part in ("val_scores", "test_scores", "meva", "snatch"):
        if not (old / n / f"{part}.pkl").exists():
            print(f"no earlier {n}/{part} scores in {old}: not compared"); continue
        a, b = (pickle.load(open(d / n / f"{part}.pkl", "rb")) for d in (new, old))
        bad += sum(not np.allclose(x["scores"], y["scores"], equal_nan=True, atol=1e-6) for x, y in zip(a, b)) + (len(a) != len(b))
print("the scorer without friendly negatives reproduces the 26 Nov scores" if not bad else f"WARNING: {bad} videos differ from the 26 Nov read2 scores")
PY
  echo "== pipelines at the 80th-percentile gate (+ lone-person branch)"
  for n in read2_fA read2_fB read2f_fA read2f_fB read1f_fA read1f_fB; do
    o=$PN/${n}_g8; mkdir -p "$o" "${o}_un"
    for part in $PARTS; do
      python scripts/combine_scores.py --skeleton "$P/skeleton/$part.pkl" --vlm "$SC/$n/$part.pkl" --gate "$G8" --mode gate \
        --targets "$(ptgt $part)" --single-min-motion "$MG" --out "$o/$part.pkl" > /dev/null || FAIL=1
    done
    for u in $USETS; do
      python scripts/combine_scores.py --skeleton "$SK/max4+persist/$u.pkl" --vlm "$SC/$n/$u.pkl" --gate "$G8" --mode gate \
        --targets "$(utgt $u)" --single-min-motion "$MG" --out "${o}_un/$u.pkl" > /dev/null || FAIL=1
    done
  done
  # every pipeline of the 26 Nov curve competes again (their score files are untouched), plus the two new ones
  old=(--pipeline "skeleton=$P/skeleton" --pipeline "combined=$P/combined")
  for mode in gate sum; do
    old+=(--pipeline "r4_$mode=$P/old_$mode")
    for q in 9 8; do for br in "" _s; do old+=(--pipeline "new_${mode}_g$q$br=$P/new_${mode}_g$q$br"); done; done
    for br in "" _s; do old+=(--pipeline "agree_${mode}_g9$br=$P/agree_${mode}_g9$br"); done
    for tg in mean geo shift0.1 shift0.2 shift0.3; do old+=(--pipeline "agree_${mode}_g9_s_$tg=$P/agree_${mode}_g9_s_$tg"); done
  done
  old+=(--pipeline "agree_gate_g9_s_sm=${P3:-$P}/agree_gate_g9_s_sm")
  common=(--labels "$L/extranom_incidents.csv" --snatch-labels "$L/snatch_incidents.csv" --budgets 10 20 30
          --n-top 30000 --test-ids "$FX/ids/extranom_test_nostalk.txt" --max-val-normals 3
          --val-ids "$FX/ids/extranom_val_nostalk.txt" "$FX/ids/extra_ids_nostalk.txt"
          --val-footage meva0312 "iitb=$L/iitb_ignore.csv")
  for f in A B; do
    new=()
    for n in look_snatch look_contrast look_agree look_notord look_mean2 read1x read2x read1_f$f read2_f$f; do
      for q in 9 8; do
        m=${n}_g$q; nm=${m/_f$f/}; [ -d "${P3:-$P}/$m" ] || continue
        new+=(--pipeline "$nm=${P3:-$P}/$m"); [ -d "${P3:-$P}/${m}_sm" ] && new+=(--pipeline "${nm}_sm=${P3:-$P}/${m}_sm")
      done
    done
    new+=(--pipeline "read2f_g8=$PN/read2f_f${f}_g8" --pipeline "read1f_g8=$PN/read1f_f${f}_g8")
    echo "== fold $f: lines on MEVA 12 Mar + IITB-Corridor + street half $f (every set must hold)"
    python scripts/budget_curve.py "${old[@]}" "${new[@]}" "${common[@]}" --snatch-val-ids "$FX/ids/snatch_val_$f.txt" \
      --out "$CV4/fold$f" > /dev/null || FAIL=1
  done
  [ "$FAIL" = 0 ] || exit 1
  fs=(--fold "A=$CV4/foldA/curve.json" --fold "B=$CV4/foldB/curve.json")
  rows() { for f in A B; do for n in read2 read2f; do    # set : the two scorers at their own lines, both folds
      echo "--row"; echo "$([ $n = read2 ] && echo "trained scorer" || echo "+ friendly negatives") (${n}_g8)|${n}_g8|$f|$PN/${n}_f${f}_g8_un/$1.pkl"; done; done; }
  { python scripts/fold_summary.py "${fs[@]}" --only read2_g8 --title "**Trained scorer as on 26 Nov (read2_g8)**" --out "$CV4/read2.md"
    echo; python scripts/fold_summary.py "${fs[@]}" --only read2f_g8 --title "**Trained scorer + friendly negatives (read2f_g8)**" --out "$CV4/read2f.md"
    echo; python scripts/fold_summary.py "${fs[@]}" --title "**Chosen on validation by the usual rule, every pipeline competing**" --out "$CV4/chosen.md"
    echo; python - "$CV4" <<'PY'
import json, sys
print("**The rule fixed in advance** (read2f_g8 replaces read2_g8 only if it catches at most 2 fewer validation incidents at 30 per camera-day in both folds):")
ok = True
for f in "AB":
    rows = {r["pipeline"]: r for r in json.load(open(f"{sys.argv[1]}/fold{f}/curve.json"))["rows"] if r["budget"] == 30.0}
    a, b = rows["read2_g8"], rows["read2f_g8"]
    ca, cb = a["val_ex"].get("caught"), b["val_ex"].get("caught")
    print(f"- fold {f}: validation incidents caught {ca} -> {cb} (lines {a['line']:.3f} -> {b['line']:.3f}; eligible: {a['eligible']} -> {b['eligible']})")
    ok = ok and cb is not None and ca is not None and cb >= ca - 2 and b["eligible"]
print("- outcome: read2f_g8 " + ("REPLACES read2_g8" if ok else "does NOT replace read2_g8"))
PY
    IFS=$'\n'
    for u in $(echo $USETS | tr ' ' '\n'); do
      echo; echo "### Unseen set: $u"; echo
      r=($(rows $u))
      case $u in
        behave) python scripts/unseen_timed.py "${r[@]}" --curve "A=$CV4/foldA/curve.json" --curve "B=$CV4/foldB/curve.json" \
                  --budget 30 --incidents "$L/behave_incidents.csv" --lookalikes "$L/behave_lookalikes.csv" --leave-out following \
                  --out "$O4/unseen_$u.md" ;;
        friendly) python scripts/unseen_table.py "${r[@]}" --curve "A=$CV4/foldA/curve.json" --curve "B=$CV4/foldB/curve.json" \
                  --budget 30 --prefix fr_ --all-ids "$FR/ids_held.txt" --out "$O4/unseen_$u.md" ;;
        *) python scripts/unseen_table.py "${r[@]}" --curve "A=$CV4/foldA/curve.json" --curve "B=$CV4/foldB/curve.json" \
                  --budget 30 --prefix ${u}_ --all-ids "$V2/unseen/$u/all_ids.txt" --out "$O4/unseen_$u.md" ;;
      esac
    done; unset IFS; } > "$O4/summary.md" || FAIL=1
  cat "$O4/summary.md"
  [ "$FAIL" = 0 ]
  ;;
release)
  # Login node, in screen: release v2-A24 once Qwen3.5-9B is complete and v2-A48 once Qwen3.6-27B is; when the
  # download ends without a model, release A24 anyway (it skips the 9B) and cancel A48 (selA then goes on).
  A24=$2; A48=$3; log=logs/vlm2_download.log; r24=0; r48=0
  for i in $(seq 1 600); do                               # up to 10 h, one check a minute
    ended=0; grep -q "^EXIT" "$log" 2>/dev/null && ended=1
    if ! have q9b && { grep -q "^Qwen/Qwen3.6-27B-FP8:" "$log" 2>/dev/null || [ $ended = 1 ]; }; then
      python hpc/hf_fetch.py Qwen/Qwen3.5-9B "$(mp q9b)" | tail -1    # 9B run ended: re-check sizes, write .complete
    fi
    if [ $r24 = 0 ] && { have q9b || [ $ended = 1 ]; }; then
      scontrol release "$A24" && r24=1 && echo "$(date) released v2-A24 $A24 (9B complete: $(have q9b && echo yes || echo no))"; fi
    if [ $r48 = 0 ] && have q27b; then scontrol release "$A48" && r48=1 && echo "$(date) released v2-A48 $A48"; fi
    if [ $r48 = 0 ] && [ $ended = 1 ] && ! have q27b; then
      scancel "$A48" && r48=1 && echo "$(date) 27B download incomplete: cancelled v2-A48 $A48"; fi
    [ $r24 = 1 ] && [ $r48 = 1 ] && break
    sleep 60
  done
  ;;
# ------------------------------------------------------------------------------------------------- prep
prep-run)
  echo "== 1 IITB-Corridor: anomaly spans of the test videos (ignored), windows as the combined model's"
  python scripts/iitb_labels.py --annotations "$PRIVATE/iitb_corridor/Test_IITB-Corridor/Test_Annotation/Annotation" \
    --out "$L/iitb_ignore.csv" || FAIL=1
  for s in 2 4 8 16; do
    python scripts/build_windows.py --poses "$POSES/iitb_corridor_1280" --out "$C/w$s/iitb" --prefix iitb_ \
      --workers "$CPUS" $RELAX $(scale_opts $s) | tail -1 || FAIL=1
  done
  echo "== IITB skeleton scores: 12 runs (4 lengths x 3 seeds), max over lengths, average of seeds, persistence"
  export OMP_NUM_THREADS=$CPUS
  for s in 2 4 8 16; do for k in $SEEDS; do
    m=$SK/c_w${s}_seed$k; mkdir -p "$m"; [ -f "$m/iitb.pkl" ] || python scripts/score_gnn.py \
      --ckpt "$F/c_w${s}_seed$k/gnn_seed$k.pt" --windows "$C/w$s/iitb" --out "$m/iitb.pkl" | tail -1 || FAIL=1
  done; done
  for k in $SEEDS; do       # same steps and validation references as the Review 4 max4 scores (review4.sh filters)
    sc=(); for s in 2 4 8 16; do sc+=(--scale "$SK/c_w${s}_seed$k/iitb.pkl:$F/c_w${s}_seed$k/val_scores.pkl"); done
    mkdir -p "$SK/var/max4_seed$k"
    python scripts/multiscale_scores.py --base "$SK/c_w4_seed$k/iitb.pkl" "${sc[@]}" --combine max \
      --out "$SK/var/max4_seed$k/iitb.pkl" | tail -1 || FAIL=1
  done
  mkdir -p "$SK/max4+none" "$SK/max4+persist"
  python scripts/ensemble_scores.py --runs $(for k in $SEEDS; do echo "$FL/var/max4_seed$k"; done) \
    --scores "$SK/var/{name}/iitb.pkl" --out "$SK/max4+none/iitb.pkl" | tail -1 || FAIL=1
  python scripts/postfilter.py --make-counts --windows "$C/w4/iitb" --out "$SK/counts_iitb.pkl" | tail -1 || FAIL=1
  python scripts/postfilter.py --scores "$SK/max4+none/iitb.pkl" --counts "$SK/counts_iitb.pkl" --persist \
    --out "$SK/max4+persist/iitb.pkl" | tail -1 || FAIL=1
  echo "== gates: 90th (Review 4), 80th and 70th percentile of the skeleton scores of ExtrAnom validation normal windows"
  { echo "G9=$(cat "$FL/gate.txt")"                    # exactly the Review 4 gate (same rule)
    for q in 8 7; do
      echo "G$q=$(python scripts/combine_scores.py --print-gate --gate-ref "$S1/val_scores.pkl" --gate-quantile 0.$q \
        --gate-labels "$L/extranom_incidents.csv")"
    done; } > "$V2/gates.env"
  source "$V2/gates.env"; cat "$V2/gates.env"
  echo "== 2 targets: windows the VLM may check (pairs at or above the 70th-percentile gate, lone people), with crop boxes"
  python -u scripts/vlm_targets.py --windows "$C/w4/extranom" --scores "$S1/val_scores.pkl" "$S1/test_scores.pkl" --all \
    --ckpts $CK --poses "$P4/extranom_rescue" --prefix ex_ --folder-in-id --out "$V2/targets/extranom.pkl" | tail -1 || FAIL=1
  for set in meva0312 iitb meva snatch; do
    case $set in meva0312) po=$POSES/meva_1280/2018-03-12; pf=meva_ ;; meva) po=$POSES/meva_1280/2018-03-13; pf=meva_ ;;
                 iitb) po=$POSES/iitb_corridor_1280; pf=iitb_ ;; snatch) po=$POSES/snatch_1280; pf=snatch_ ;; esac
    sco=$S1/$set.pkl; ign=(); [ "$set" = iitb ] && { sco=$SK/max4+persist/iitb.pkl; ign=(--ignore "$L/iitb_ignore.csv"); }
    python -u scripts/vlm_targets.py --windows "$C/w4/$set" --scores "$sco" --gate "$G7" --ckpts $CK ${ign[@]+"${ign[@]}"} \
      --poses "$po" --prefix "$pf" --out "$V2/targets/$set.pkl" | tail -1 || FAIL=1
  done
  MG=$(python scripts/vlm_targets.py --print-motion-gate --targets "$V2/targets/meva0312.pkl" "$V2/targets/iitb.pkl" --quantile 0.9)
  echo "MG=$MG" >> "$V2/gates.env"; echo "motion line (90th percentile of lone-person windows, MEVA 12 Mar + IITB): $MG"
  echo "== validation extras, pipeline folders for the skeleton-only scores, window counts"
  python - "$V2" "$L" "$S1" "$CB" "$MG" "$G9" "$G8" "$G7" "$NSAMPLE" "$SK" <<'PY'
import csv, pathlib, pickle, sys
import numpy as np
sys.path.insert(0, "scripts")
from vlm_targets import eligible, PAIR, SINGLE
V2, L, S1, CB = map(pathlib.Path, sys.argv[1:5]); MG, G9, G8, G7 = map(float, sys.argv[5:9]); NS = int(sys.argv[9])
SK = pathlib.Path(sys.argv[10])
cls = {}
for r in csv.DictReader(open(L / "extranom_incidents.csv")):
    cls[r["video"]] = r.get("behaviour", "") or "incident"
train = {l.strip() for l in open(L / "extranom_train.txt") if l.strip()}
ex = pickle.load(open(V2 / "targets/extranom.pkl", "rb"))
extra = [t for t in ex if t["video"] in train and t["video"] in cls and not (np.asarray(t["kind"]) == PAIR).any()]
(V2 / "extra_ids.txt").write_text("".join(t["video"] + "\n" for t in extra))
print(f"{len(extra)} ExtrAnom training incident clips with no pair in any window join the validation incidents:",
      dict(zip(*np.unique([cls[t['video']] for t in extra], return_counts=True))) if extra else {})
add = [dict(video=t["video"], t0=np.asarray(t["t0"]), t1=np.asarray(t["t1"]), scores=np.full(len(t["t0"]), -10.0)) for t in extra]
for name, src in (("skeleton", S1), ("combined", CB)):
    d = V2 / "pipes" / name; d.mkdir(parents=True, exist_ok=True)
    for part in ("val_scores", "test_scores", "meva0312", "iitb", "meva", "snatch"):
        f = (SK / src.name / "iitb.pkl") if part == "iitb" else (src / f"{part}.pkl")
        v = pickle.load(open(f, "rb"))
        pickle.dump(v + add if part == "val_scores" else v, open(d / f"{part}.pkl", "wb"))
lines = ["| set | pair windows >= gate 90 / 80 / 70 | lone-person windows >= motion line | sampled in stage A |", "|---|---|---|---|"]
tot, sampled = {}, {}
for s in ("meva0312", "iitb", "meva", "snatch"):
    T = pickle.load(open(V2 / f"targets/{s}.pkl", "rb"))
    k = lambda g, kinds=(PAIR,): sum(int(eligible(t, g, MG, kinds).sum()) for t in T)
    n9, n8, n7, ns = k(G9), k(G8), k(G7), k(-1e9, (SINGLE,))
    tot[s], sampled[s] = n7 + ns, (min(NS, n8 + ns) if s in ("meva0312", "iitb") else 0)
    lines.append(f"| {s} | {n9} / {n8} / {n7} | {ns} | {sampled[s] if s in ('meva0312', 'iitb') else '-'} |")
test_ids = {l.strip() for l in open(L / "extranom_test.txt") if l.strip()}
val_ids = {l.strip() for l in open(L / "extranom_val.txt") if l.strip()} | {t["video"] for t in extra}
nex = lambda ids: sum(int(np.isin(np.asarray(t["kind"]), [PAIR, SINGLE]).sum()) for t in ex if t["video"] in ids)
lines.append(f"| ExtrAnom validation + extras / test (every pair and lone-person window) | {nex(val_ids)} / {nex(test_ids)} | | |")
nrem = sum(tot[s] - sampled[s] for s in tot) + nex(test_ids)
lines.append(f"\nWindows the chosen VLM still checks after stage A (full validation + test): {nrem}")
(V2 / "counts.md").write_text("\n".join(lines) + "\n")
open(V2 / "gates.env", "a").write(f"NREM={nrem}\n")
print("\n".join(lines))
PY
  [ "$FAIL" = 0 ] || { echo "prep failed: GPU jobs will not start"; exit 1; }
  echo "== check: the whole chain with a fake VLM on a few windows (CPU), so GPU hours are not spent on a broken path"
  bash hpc/vlm2.sh check-run
  ;;
check-run)
  # The whole chain (stage A, the choices, stage B, the curve) with a fake VLM on a few windows of every set,
  # on the real files, in $V2/check: a broken path fails here, on the CPU, before any GPU hour is spent.
  REAL=$V2; K=$V2/check; rm -rf "$K"; mkdir -p "$K/pipes"
  for m in q7b q9b q27b; do have "$m" || echo "note: $m not (yet) fully downloaded at $(mp "$m")"; done
  for x in targets gates.env extra_ids.txt counts.md skel; do ln -sfn "$REAL/$x" "$K/$x"; done
  for x in skeleton combined; do ln -sfn "$REAL/pipes/$x" "$K/pipes/$x"; done
  for step in "stageA-run 24" "stageA-run 48" "selA-run" "stageB-run 24" "stageB-run 48" "curve-run"; do
    log=$K/$(echo "$step" | tr ' ' _).log
    V2=$K FAKE=1 NSAMPLE=20 bash hpc/vlm2.sh $step > "$log" 2>&1 || { echo "CHECK FAILED at $step:"; tail -25 "$log"; exit 1; }
  done
  grep -c "^| " "$K/curve/curve.md" > /dev/null && echo "CHECK PASSED (fake VLM; tables in $K)" || { echo "CHECK FAILED: no curve table"; exit 1; }
  ;;
# ---------------------------------------------------------------------------------------------- stage A
stageA-run)
  source "$V2/gates.env"; NREM=$(nrem)
  if [ "$2" = 24 ]; then
    echo "== A1: Qwen2.5-VL-7B, whole frame vs crop (4 s, 2 frames/s), every question"
    stageA q7b "$A/q7b" 0.25 full:std crop:std || exit 1
    select_a "$V2/select/A1" $(recipes q7b "$A/q7b" full_std) $(recipes q7b "$A/q7b" crop_std) || exit 1
    R1=$(sed 's/^[^:]*:://' "$V2/select/A1/chosen.txt"); VIEW=${R1%%_*}
    echo "== A2: $VIEW with 4 frames/s and 16 s clips (chosen so far: $R1)"
    stageA q7b "$A/q7b" 0.3 "$VIEW:fast" "$VIEW:long" || exit 1
    select_a "$V2/select/A2" $(recipes q7b "$A/q7b" "${VIEW}_std") $(recipes q7b "$A/q7b" "${VIEW}_fast") \
      $(recipes q7b "$A/q7b" "${VIEW}_long") "q7b=$A/q7b::$VIEW/matched" || exit 1
  fi
  R2=$(sed 's/^[^:]*:://' "$V2/select/A2/chosen.txt")
  VARS=$(python scripts/vlm_mix.py --recipe "$R2" --variants-of)
  for m in q9b q27b; do
    [ "$(sl "$m")" = "$2" ] || continue
    have "$m" || [ "$FAKE" = 1 ] || { echo "$m not (fully) downloaded: skipped"; continue; }
    echo "== A3: $m on $R2 ($VARS)"
    stageA "$m" "$A/$m" "$([ "$m" = q27b ] && echo 0.55 || echo 0.3)" $VARS || echo "$m failed: left out of the choice"
  done
  ;;
selA-run)
  source "$V2/gates.env"; NREM=$(nrem)
  R2=$(sed 's/^[^:]*:://' "$V2/select/A2/chosen.txt")
  echo "== A3: model choice on $R2 (the full runs still to do: $NREM windows, at most $CAP GPU-h)"
  select_a "$V2/select/A3" "q7b=$A/q7b::$R2" "q9b=$A/q9b::$R2" "q27b=$A/q27b::$R2" || exit 1
  M=$(sed 's/::.*//' "$V2/select/A3/chosen.txt")
  if [ "$FAKE" != 1 ]; then
    source "$V2/jobs.env"
    if [ "$(sl "$M")" = 24 ]; then scancel "$B48" 2>/dev/null || true; else scancel "$B24" 2>/dev/null || true; fi
  fi
  echo "chosen model $M ($(sl "$M") GB slice); the other stage B job is cancelled (or exits when it starts)"
  ;;
# ---------------------------------------------------------------------------------------------- stage B
stageB-run)
  source "$V2/gates.env"
  CH=$(cat "$V2/select/A3/chosen.txt"); M=${CH%%::*}; RC=${CH#*::}
  [ "$(sl "$M")" = "$2" ] || { echo "chosen $M runs on the $(sl "$M") GB slice: nothing to do here"; exit 0; }
  VARS=$(python scripts/vlm_mix.py --recipe "$RC" --variants-of)
  echo "== validation (every window the pipelines may need), then the test, once: $M, $RC ($VARS)"
  mkdir -p "$V2/plans"; pl=$V2/plans/B_$M.txt
  { for s in meva0312 iitb; do
      line $s "$V2/B/$M/$s" --min-score="$G8" --single-min-motion="$MG" --reuse "$A/$M/$s" "$V2/B/$M/$s"; done
    line extranom "$V2/B/$M/extranom" $(valset) --reuse "$A/$M/extranom"
    line extranom "$V2/T/$M/extranom_test" --ids "$L/extranom_test.txt" $ALLW --reuse "$V2/T/$M/extranom_test"
    for s in meva snatch; do
      line $s "$V2/T/$M/$s" --min-score="$G8" --single-min-motion="$MG" --reuse "$V2/T/$M/$s"; done; } > "$pl"
  QS=$(python scripts/vlm_mix.py --recipe "$RC" --questions-of)       # only the questions the recipe uses
  vcp "$M" "B_$M" "$pl" --variants $VARS --questions $QS || FAIL=1
  echo "== the Review 4 VLM (7B, whole frame, combined question) on IITB windows above the Review 4 gate"
  vc q7b iitb "$V2/B/old/iitb" --variants full:std --questions combined --min-score="$G9" \
    --reuse "$A/q7b/iitb" "$V2/B/q7b/iitb" "$V2/B/old/iitb" || FAIL=1
  [ "$FAIL" = 0 ]
  ;;
# ------------------------------------------------------------------------------------------------ curve
curve-run)
  source "$V2/gates.env"
  CH=$(cat "$V2/select/A3/chosen.txt"); M=${CH%%::*}; RC=${CH#*::}
  PARTS="val_scores test_scores meva0312 iitb meva snatch"
  pipes=(--pipeline "skeleton=$P/skeleton" --pipeline "combined=$P/combined")
  for mode in gate sum; do
    o=$P/old_$mode; mkdir -p "$o"; pipes+=(--pipeline "r4_$mode=$o")
    for part in $PARTS; do
      python scripts/combine_scores.py --skeleton "$P/skeleton/$part.pkl" --vlm "$(oldvlm $part)" --gate "$G9" --mode $mode \
        --ref "$S1/val_scores.pkl" --out "$o/$part.pkl" | head -1 || FAIL=1
    done
    for q in 9 8; do for br in "" _s; do
      g=G$q; o=$P/new_${mode}_g$q$br; mkdir -p "$o"; pipes+=(--pipeline "new_${mode}_g$q$br=$o")
      for part in $PARTS; do
        python scripts/combine_scores.py --skeleton "$P/skeleton/$part.pkl" --vlm "$(newdir $part)" --vlm-recipe "$RC" \
          --gate "${!g}" --mode $mode --ref "$S1/val_scores.pkl" ${br:+--targets "$(ptgt $part)" --single-min-motion "$MG"} \
          --out "$o/$part.pkl" > /dev/null || FAIL=1
      done
    done; done
  done
  common=(--labels "$L/extranom_incidents.csv" --test-ids "$L/extranom_test.txt" --snatch-labels "$L/snatch_incidents.csv"
          --budgets 1 5 10 14.4 20 --n-top 30000)
  echo "== recall at a false-alarm budget: lines on MEVA 12 Mar + IITB-Corridor (both must hold)"
  python scripts/budget_curve.py "${pipes[@]}" "${common[@]}" --val-ids "$L/extranom_val.txt" "$V2/extra_ids.txt" \
    --val-footage meva0312 "iitb=$L/iitb_ignore.csv" --out "$V2/curve" > /dev/null || FAIL=1
  echo "== the same with lines on MEVA 12 Mar only (Review 4's footage), to show what IITB-Corridor adds"
  python scripts/budget_curve.py "${pipes[@]}" "${common[@]}" --val-ids "$L/extranom_val.txt" "$V2/extra_ids.txt" \
    --val-footage meva0312 --out "$V2/curve_12mar" > /dev/null || FAIL=1
  { echo "# VLM check, version 2 (15 Nov)"; echo
    echo "Gates: 90th $G9 (Review 4), 80th $G8 (the 70th, $G7, was dropped on 24 Nov to fit the GPU budget); motion line $MG. Chosen VLM: $CH"; echo
    echo "## Windows"; cat "$V2/counts.md"; echo
    for s in A1 A2 A3; do echo "## Stage $s"; cat "$V2/select/$s/selection.md"; echo; done
    echo "## Recall at a false-alarm budget, lines on MEVA 12 Mar + IITB-Corridor"; cat "$V2/curve/curve.md"; echo
    echo "## The same pipelines, lines on MEVA 12 Mar only"; cat "$V2/curve_12mar/curve.md"
    echo; echo "VLM timing:"; for f in "$V2"/B/*/*/timing_*.json "$V2"/T/*/*/timing_*.json; do
      [ -f "$f" ] && python -c "import json,sys; t=json.load(open(sys.argv[1])); print(sys.argv[1].split('vlm2/')[1], t['windows'], 'windows', round(t['s_per_window'],2), 's each, cache', t['cache'])" "$f"; done
  } > "$V2/summary.md"
  cat "$V2/summary.md"
  [ "$FAIL" = 0 ]
  ;;
*)
  echo "usage: $0 submit | resubmit | street | fixes | missed | box | pilot3 | look3 | curve4   (internal: the *-run steps)"; exit 1 ;;
esac
