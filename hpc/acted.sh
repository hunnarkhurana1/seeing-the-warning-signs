#!/usr/bin/env bash
# Acted / staged harassment-style test sets (27 Nov; user: "can we have actually harassment dataset like maybe not
# real but acted upon, and test our model on that as well", then "queue both of them right after the things finish").
#   shv    extended Sexual Harassment Video dataset (Zenodo 10.5281/zenodo.22653003, CC BY 4.0): 600 YouTube clips of
#          1-3 s, 282 harassment and 318 non-harassment (hugging, talking, walking). Video level: a clip is caught /
#          flagged when one window reaches the line (clips this short have one window at most).
#   utint  UT-Interaction (Ryoo and Aggarwal, ICPR SDHA 2010): 20 one-minute videos from a fixed camera (parking lot,
#          lawn), acted pushing, kicking and punching (76 executions, the incidents) among handshakes, hugs and
#          pointing (86, the look-alikes), with frame times. Timed table as for BEHAVE (scripts/unseen_timed.py).
# Nothing was trained, chosen or tuned on either set. Fixed before any result: the final system read2_g8 and the
# other rows of 26 Nov, each at the line our validation data gave it for 30 false alarms per camera-day, folds A/B.
#
#   bash hpc/acted.sh setup     # Hunnar, login node: unpack, flat links with ids, label lists, then .data_ok
#   ssh <teammate>@<cluster-host> 'bash -l -s' < hpc/acted_kartik.sh   # Kartik: one GPU job after UCF-Crime
#   bash hpc/acted.sh driver    # Hunnar, login node, in screen: CPU preps as skeletons arrive, then the table job
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/paths.env
type module >/dev/null 2>&1 || { [ -f /etc/profile.d/lmod.sh ] && source /etc/profile.d/lmod.sh; } || true
set +u; module load python 2>/dev/null || true; source "$VENV/bin/activate"; set -u
WS=${SHARED:-/scratch/$USER/ws-shared}
A=$WS/runs/vlm2/unseen/acted; R=$WS/raw
LK=$RUNS/vlm2/look; CV=$LK/curve
mkdir -p "$A" logs

case "${1:-}" in
setup)      # login node: unpack both sets into flat folders of links with our ids
  [ -s "$R/shv/shv.zip" ] && [ -s "$R/utint/ut-interaction_set2.zip" ] || { echo "downloads not finished"; exit 1; }
  ( cd "$R/shv" && rm -rf x && mkdir x && unzip -q shv.zip -d x )
  ( cd "$R/utint" && rm -rf x && mkdir x && unzip -q ut-interaction_set1.zip -d x && unzip -q ut-interaction_set2.zip -d x )
  python - "$R" "$WS/runs/vlm2/unseen" <<'PY'
import os, pathlib, re, sys
R, U = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
EXT = {".mp4", ".avi", ".mkv", ".mov", ".webm", ".mpg", ".mpeg"}
def flat(dst):
    dst.mkdir(parents=True, exist_ok=True)
    for p in dst.iterdir():
        p.unlink()
    return dst
# SHV: class and split from the path (".../Harassment/..." or ".../Non-Harassment/...", ".../train/..." or ".../test/...")
vids = sorted(p for p in (R / "shv" / "x").rglob("*") if p.suffix.lower() in EXT and not p.name.startswith("._"))
out, rows, n = flat(R / "shv" / "flat"), [], {"h": 0, "n": 0}
for p in vids:
    parts = [x.lower() for x in p.relative_to(R / "shv" / "x").parts[:-1]]
    joined = "/".join(parts)
    if re.search(r"non[ _-]?harass", joined):
        k = "n"
    elif "harass" in joined:
        k = "h"
    else:
        print("no class for", p); continue
    split = "test" if "test" in joined else "train" if "train" in joined else "?"
    n[k] += 1
    vid = f"shv_{k}_{n[k]:04d}"
    os.link(p, out / f"{vid}{p.suffix.lower()}")
    rows.append((vid, split, str(p.relative_to(R / "shv" / "x"))))
(U / "shv").mkdir(parents=True, exist_ok=True)
(U / "shv" / "map.tsv").write_text("".join("\t".join(r) + "\n" for r in rows))
(U / "shv" / "all_ids.txt").write_text("".join(r[0] + "\n" for r in rows))
print(f"SHV: {len(rows)} clips, harassment {n['h']}, non-harassment {n['n']}, test split {sum(r[1] == 'test' for r in rows)}")
# UT-Interaction: the 20 continuous sequences seq1 ... seq20
out, k = flat(R / "utint" / "flat"), 0
for p in sorted((R / "utint" / "x").rglob("*")):
    m = re.fullmatch(r"seq(\d+)", p.stem)
    if p.suffix.lower() in EXT and m:
        os.link(p, out / f"ut_seq{int(m.group(1))}{p.suffix.lower()}"); k += 1
print(f"UT-Interaction: {k} sequences")
PY
  [ -f "$WS/runs/vlm2/unseen/utint/utint_incidents.csv" ] || { echo "the UT label lists are missing (copied from the Mac)"; exit 1; }
  ns=$(ls "$R/shv/flat" | wc -l); nu=$(ls "$R/utint/flat" | wc -l)
  [ "$ns" -ge 590 ] && [ "$nu" = 20 ] || { echo "unexpected counts: SHV $ns, UT $nu"; exit 1; }
  date > "$A/.data_ok"; echo "DATA OK"
  ;;
driver)     # login node, in screen: prep of each set when its skeletons are there, then the table job
  stamp=$A/.driver_start; date > "$stamp"
  state() { sacct -n -X -j "$1" -o State 2>/dev/null | head -1 | tr -d ' '; }
  done_() { case "$1" in COMPLETED*|FAILED*|CANCELLED*|TIMEOUT*|OUT_OF_ME*|NODE_FAIL*) return 0 ;; *) return 1 ;; esac; }
  for S in shv utint; do
    UNS=$WS/runs/vlm2/unseen/$S
    echo "== $S: waiting for its skeletons ($(date))"
    for i in $(seq 1 5400); do [ -f "$UNS/.pose_ok" ] && [ "$UNS/.pose_ok" -nt "$stamp" ] && break; sleep 30; done
    [ -f "$UNS/.pose_ok" ] && [ "$UNS/.pose_ok" -nt "$stamp" ] || { echo "no skeletons for $S"; exit 1; }
    out=$(SET=$S PREP_LIMIT=02:00:00 bash hpc/unseen.sh submit-prep); echo "$out"
    J=$(echo "$out" | grep -o 'prep [0-9]*' | grep -o '[0-9]*'); [ -n "$J" ] || { date > "$UNS/.prep_failed"; exit 1; }
    echo "$J" > "$UNS/prep_job.txt"
  done
  for S in shv utint; do
    UNS=$WS/runs/vlm2/unseen/$S; J=$(cat "$UNS/prep_job.txt")
    until st=$(state "$J"); done_ "$st"; do sleep 30; done
    echo "== prep of $S ($J): $st ($(date))"; tail -6 "logs/un-$S-prep-$J.out" | cut -c1-200
    if [ ! -f "$UNS/.prep_ok" ] || [ ! "$UNS/.prep_ok" -nt "$UNS/.pose_ok" ]; then date > "$UNS/.prep_failed"; echo "PREP OF $S FAILED"; exit 1; fi
  done
  G=$(cat "$WS/runs/vlm2/unseen/acted_job.txt"); echo "== waiting for the GPU job $G ($(date))"
  gone=0; for i in $(seq 1 4000); do
    if [ -z "$(squeue -h -j "$G" -o %T 2>/dev/null)" ]; then gone=$((gone + 1)); else gone=0; fi
    [ "$gone" -ge 2 ] && break; sleep 30
  done
  grep -q "^== all sets done" "$WS/warning-signs/logs/un-acted-$G.out" 2>/dev/null || { echo "THE GPU JOB DID NOT FINISH BOTH SETS"; tail -15 "$WS/warning-signs/logs/un-acted-$G.out" 2>/dev/null; exit 1; }
  J=$(sbatch --parsable --job-name=acted-table --time=01:00:00 --cpus-per-task=16 --mem=64G --exclude=cn04 \
    hpc/cpu.sbatch bash hpc/acted.sh table-run)
  echo "acted-table $J (CPU)"; until st=$(state "$J"); done_ "$st"; do sleep 30; done
  echo "== table $J: $st ($(date))"; date > "$A/.table_$st"
  ;;
table-run)  # CPU: read-outs and pipelines per set, then the tables
  for S in shv utint; do
    echo "== $S: read-outs and pipelines"
    SET=$S NO_BEFORE=1 ONLY_PIPES=1 bash hpc/unseen.sh table-run | grep -E "chosen|failed|pipeline score" || true
  done
  rows() {   # set : the chosen pipeline per fold and the 26 Nov rows, at their own validation lines
    local S=$1 f new nm first file
    for f in A B; do
      new=$(python -c "import json,sys; print(json.load(open(sys.argv[1]))['chosen']['30.0'])" "$CV/fold$f/curve.json"); first=1
      for nm in $new read2_g8 look_notord_g8 look_mean2_g8; do
        [ "$first" = 0 ] && [ "$nm" = "$new" ] && continue
        file=$WS/runs/vlm2/unseen/$S/pipes/${nm}_f$f/$S.pkl
        if [ -f "$file" ]; then
          if [ "$first" = 1 ]; then echo "--row"; echo "chosen on validation ($nm)|$nm|$f|$file"; else echo "--row"; echo "also ($nm)|$nm|$f|$file"; fi
        fi
        first=0
      done
    done
  }
  IFS=$'\n'
  r=($(rows shv)); python scripts/unseen_table.py "${r[@]}" --curve "A=$CV/foldA/curve.json" --curve "B=$CV/foldB/curve.json" \
    --budget 30 --prefix shv_ --all-ids "$WS/runs/vlm2/unseen/shv/all_ids.txt" --out "$A/summary_shv.md" > /dev/null
  U=$WS/runs/vlm2/unseen/utint
  r=($(rows utint)); python scripts/unseen_timed.py "${r[@]}" --curve "A=$CV/foldA/curve.json" --curve "B=$CV/foldB/curve.json" \
    --budget 30 --incidents "$U/utint_incidents.csv" --lookalikes "$U/utint_lookalikes.csv" --leave-out --join 0 \
    --out "$A/summary_utint.md" > /dev/null
  unset IFS
  head -12 "$A/summary_shv.md"; echo; head -14 "$A/summary_utint.md"
  ;;
*)
  echo "usage: $0 setup | driver   (internal: table-run)"; exit 1 ;;
esac
