#!/usr/bin/env bash
# The official UCF-Crime test set (27 Nov; user: "run the ucf official test set on kartik's account. now").
# 290 videos (Sultani et al., CVPR 2018): 140 anomaly videos of 13 classes with incident times
# (Temporal_Anomaly_Annotation.txt) and 150 normal videos, about 11 h. Nothing was ever trained, chosen or tuned
# on UCF-Crime (60 of the normal videos and a few anomaly videos were also in the 26 Nov subset test).
# Fixed before any result: the final system (read2_g8) and the other two rows of 26 Nov (look_notord_g8,
# look_mean2_g8) plus the pipeline the 30-per-day rule chose in each fold, each at its own validation line;
# headline = the person-on-person classes we built the system for (Abuse, Assault, Fighting, Robbery), the
# other 9 classes reported separately; false alarms counted on the 150 normal videos; events checked in time
# (2 s before to 10 s after), and video-level numbers as on 26 Nov.
#
# Who runs what (the GPU work on Kartik's account, the CPU work on Hunnar's; everything in the shared workspace):
#   bash hpc/ucftest.sh fetch            # Hunnar, login node, in screen: 290 videos out of the zips (about 8 GB)
#   ssh <teammate>@<cluster-host> 'bash -l -s' < hpc/ucftest_kartik.sh   # Kartik types their own password:
#                                        # one GPU job (skeletons of A and N, then checker on A, then on N)
#   bash hpc/ucftest.sh driver           # Hunnar, login node, in screen: CPU preps as skeletons arrive, then the table
#   (internal) table-run                 # CPU job: read-outs, pipelines, merge of A and N, tables
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/paths.env
type module >/dev/null 2>&1 || { [ -f /etc/profile.d/lmod.sh ] && source /etc/profile.d/lmod.sh; } || true
set +u; module load python 2>/dev/null || true; source "$VENV/bin/activate"; set -u
WS=${SHARED:-/scratch/$USER/ws-shared}
T=$WS/runs/vlm2/unseen/ucftest; IX=$T/index
LK=$RUNS/vlm2/look; CV=$LK/curve
mkdir -p "$T" logs

case "${1:-}" in
fetch)      # login node: the 290 videos by byte range (hpc/zip_pick.py); index and pick lists were made on 27 Nov
  U=https://huggingface.co/datasets/jinmang2/ucf_crime/resolve/main; FAIL=0
  for z in Anomaly-Videos-Part-1 Anomaly-Videos-Part-2 Anomaly-Videos-Part-3 Anomaly-Videos-Part-4; do
    python hpc/zip_pick.py "$U/$z.zip" --pick "$IX/pick_$z.txt" --out "$WS/raw/ucf_test/A" --connections 8 > "$T/fetch_$z.log" 2>&1 || FAIL=1
    tail -1 "$T/fetch_$z.log"
  done
  python hpc/zip_pick.py "$U/Testing_Normal_Videos.zip" --pick "$IX/pick_Testing_Normal_Videos.txt" --out "$WS/raw/ucf_test/N" \
    --connections 8 > "$T/fetch_normal.log" 2>&1 || FAIL=1
  tail -1 "$T/fetch_normal.log"
  rm -rf "$WS/raw/ucf_test/A/.parts" "$WS/raw/ucf_test/N/.parts"
  na=$(find "$WS/raw/ucf_test/A" -name '*.mp4' | wc -l); nn=$(find "$WS/raw/ucf_test/N" -name '*.mp4' | wc -l)
  echo "anomaly videos $na of 140, normal videos $nn of 150, $(du -sh "$WS/raw/ucf_test" | cut -f1)"
  if [ "$FAIL" = 0 ] && [ "$na" = 140 ] && [ "$nn" = 150 ]; then date > "$T/.fetch_ok"; echo "FETCH OK"; else echo "FETCH INCOMPLETE"; exit 1; fi
  ;;
driver)     # login node, in screen: prep of each set as soon as its skeletons are there, then the table job
  stamp=$T/.driver_start; date > "$stamp"
  jobfile=$WS/runs/vlm2/unseen/ucftest_job.txt
  state() { sacct -n -X -j "$1" -o State 2>/dev/null | head -1 | tr -d ' '; }
  for S in ucftA ucftN; do
    UNS=$WS/runs/vlm2/unseen/$S
    echo "== $S: waiting for its skeletons ($(date))"
    for i in $(seq 1 2400); do [ -f "$UNS/.pose_ok" ] && [ "$UNS/.pose_ok" -nt "$stamp" ] && break; sleep 30; done
    [ -f "$UNS/.pose_ok" ] && [ "$UNS/.pose_ok" -nt "$stamp" ] || { echo "no skeletons for $S after 20 h"; exit 1; }
    out=$(SET=$S PREP_LIMIT=04:00:00 bash hpc/unseen.sh submit-prep); echo "$out"
    J=$(echo "$out" | grep -o 'prep [0-9]*' | grep -o '[0-9]*'); [ -n "$J" ] || { date > "$UNS/.prep_failed"; exit 1; }
    echo "$J" > "$UNS/prep_job.txt"
  done
  for S in ucftA ucftN; do              # a failed prep tells the GPU job to stop waiting for it
    UNS=$WS/runs/vlm2/unseen/$S; J=$(cat "$UNS/prep_job.txt")
    until st=$(state "$J"); case "$st" in COMPLETED*|FAILED*|CANCELLED*|TIMEOUT*|OUT_OF_ME*|NODE_FAIL*) true ;; *) false ;; esac; do sleep 30; done
    echo "== prep of $S ($J): $st ($(date))"; tail -6 "logs/un-$S-prep-$J.out" | cut -c1-200
    if [ ! -f "$UNS/.prep_ok" ] || [ ! "$UNS/.prep_ok" -nt "$UNS/.pose_ok" ]; then date > "$UNS/.prep_failed"; echo "PREP OF $S FAILED"; exit 1; fi
  done
  G=$(cat "$jobfile"); echo "== waiting for the GPU job $G ($(date))"
  gone=0; for i in $(seq 1 4000); do
    if [ -z "$(squeue -h -j "$G" -o %T 2>/dev/null)" ]; then gone=$((gone + 1)); else gone=0; fi
    [ "$gone" -ge 2 ] && break; sleep 30
  done
  echo "== GPU job $G has ended ($(date))"
  grep -q "^== all sets done" "$WS/warning-signs/logs/un-ucftest-$G.out" 2>/dev/null || { echo "THE GPU JOB DID NOT FINISH BOTH SETS: no table"; tail -15 "$WS/warning-signs/logs/un-ucftest-$G.out" 2>/dev/null; exit 1; }
  J=$(sbatch --parsable --job-name=ucftest-table --time=02:00:00 --cpus-per-task=16 --mem=64G --exclude=cn04 \
    hpc/cpu.sbatch bash hpc/ucftest.sh table-run)
  echo "ucftest-table $J (CPU)"; until st=$(state "$J"); case "$st" in COMPLETED*|FAILED*|CANCELLED*|TIMEOUT*|OUT_OF_ME*|NODE_FAIL*) true ;; *) false ;; esac; do sleep 30; done
  echo "== table $J: $st ($(date))"; date > "$T/.table_$st"
  ;;
table-run)  # CPU: incident times, read-outs and pipelines per set, merge of the two sets, the tables
  python - "$IX/Temporal_Anomaly_Annotation.txt" "$WS/raw/ucf_test" "$T" <<'PY'
import csv, pathlib, sys
import cv2
ann, root, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
files = {p.name: p for p in root.rglob("*.mp4")}
rows, ids = [], []
for line in open(ann):
    f = line.split()
    if not f:
        continue
    name, cls = f[0], f[1]
    ids.append("uct_" + pathlib.Path(name).stem)
    if cls == "Normal":
        continue
    cap = cv2.VideoCapture(str(files[name])); fps = cap.get(cv2.CAP_PROP_FPS) or 30.0; cap.release()
    for a, b in ((f[2], f[3]), (f[4], f[5])):
        if int(a) >= 0 and int(b) > int(a):
            rows.append(("uct_" + pathlib.Path(name).stem, round(int(a) / fps, 2), round(int(b) / fps, 2), cls))
with open(out / "incidents.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["video", "start_s", "end_s", "behaviour"]); w.writerows(rows)
(out / "all_ids.txt").write_text("".join(i + "\n" for i in sorted(ids)))
print(f"{len(rows)} labelled incidents in {len({r[0] for r in rows})} videos; {len(ids)} videos in all")
PY
  for S in ucftA ucftN; do
    echo "== $S: read-outs and pipelines"
    SET=$S NO_BEFORE=1 ONLY_PIPES=1 bash hpc/unseen.sh table-run | grep -E "chosen|failed|pipeline score" || true
  done
  python - "$WS/runs/vlm2/unseen" "$T/pipes" <<'PY'
import pathlib, pickle, sys
src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
a, n = src / "ucftA" / "pipes", src / "ucftN" / "pipes"
for d in sorted(a.iterdir()):
    fa, fn = d / "ucftA.pkl", n / d.name / "ucftN.pkl"
    if not (fa.exists() and fn.exists()):
        continue
    rows = pickle.load(open(fa, "rb")) + pickle.load(open(fn, "rb"))
    (out / d.name).mkdir(parents=True, exist_ok=True)
    pickle.dump(rows, open(out / d.name / "ucftest.pkl", "wb"))
    print(f"{d.name}: {len(rows)} videos")
PY
  rows=()
  for f in A B; do
    new=$(python -c "import json,sys; print(json.load(open(sys.argv[1]))['chosen']['30.0'])" "$CV/fold$f/curve.json")
    first=1
    for nm in $new read2_g8 look_notord_g8 look_mean2_g8; do
      [ "$first" = 0 ] && [ "$nm" = "$new" ] && continue
      file=$T/pipes/${nm}_f$f/ucftest.pkl
      if [ -f "$file" ]; then
        if [ "$first" = 1 ]; then rows+=(--row "chosen on validation ($nm)|$nm|$f|$file"); else rows+=(--row "also ($nm)|$nm|$f|$file"); fi
      else echo "no scores for $nm in fold $f"; fi
      first=0
    done
  done
  python scripts/unseen_timed.py "${rows[@]}" --curve "A=$CV/foldA/curve.json" --curve "B=$CV/foldB/curve.json" --budget 30 \
    --incidents "$T/incidents.csv" --leave-out --normal-whole --out "$T/summary_timed.md" > /dev/null
  python scripts/unseen_table.py "${rows[@]}" --curve "A=$CV/foldA/curve.json" --curve "B=$CV/foldB/curve.json" --budget 30 \
    --prefix uct_ --all-ids "$T/all_ids.txt" --out "$T/summary_videos.md" > /dev/null
  head -12 "$T/summary_timed.md"; echo; head -14 "$T/summary_videos.md"
  ;;
*)
  echo "usage: $0 fetch | driver   (internal: table-run)"; exit 1 ;;
esac
