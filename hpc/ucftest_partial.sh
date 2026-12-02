#!/usr/bin/env bash
# Partial table of the official UCF-Crime test set (27 Nov): the 140 anomaly videos only, as soon as the checker has
# answered them (the 150 normal videos are still on the GPU, so no false-alarm rate yet). Same systems, same lines
# (our validation data, 30 false alarms per camera-day, folds A/B) and same rules as hpc/ucftest.sh table-run; the
# final table-run recomputes everything. Separate script so that the running driver's hpc/ucftest.sh is not touched.
#   sbatch ... hpc/cpu.sbatch bash hpc/ucftest_partial.sh      (CPU, a few minutes, 0 GPU-hours)
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/paths.env
type module >/dev/null 2>&1 || { [ -f /etc/profile.d/lmod.sh ] && source /etc/profile.d/lmod.sh; } || true
set +u; module load python 2>/dev/null || true; source "$VENV/bin/activate"; set -u
WS=${SHARED:-/scratch/$USER/ws-shared}
T=$WS/runs/vlm2/unseen/ucftest; IX=$T/index; P=$T/partialA; UA=$WS/runs/vlm2/unseen/ucftA
CV=$RUNS/vlm2/look/curve
mkdir -p "$P"
python - "$IX/Temporal_Anomaly_Annotation.txt" "$WS/raw/ucf_test/A" "$P" <<'PY'
import csv, pathlib, sys
import cv2
ann, root, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
files = {p.name: p for p in root.rglob("*.mp4")}
rows, ids = [], []
for line in open(ann):
    f = line.split()
    if not f or f[1] == "Normal":
        continue
    name, cls = f[0], f[1]
    ids.append("uct_" + pathlib.Path(name).stem)
    cap = cv2.VideoCapture(str(files[name])); fps = cap.get(cv2.CAP_PROP_FPS) or 30.0; cap.release()
    for a, b in ((f[2], f[3]), (f[4], f[5])):
        if int(a) >= 0 and int(b) > int(a):
            rows.append(("uct_" + pathlib.Path(name).stem, round(int(a) / fps, 2), round(int(b) / fps, 2), cls))
with open(out / "incidents.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["video", "start_s", "end_s", "behaviour"]); w.writerows(rows)
(out / "all_ids.txt").write_text("".join(i + "\n" for i in sorted(ids)))
print(f"{len(rows)} labelled incidents in {len({r[0] for r in rows})} anomaly videos")
PY
echo "== ucftA: read-outs and pipelines"
SET=ucftA NO_BEFORE=1 ONLY_PIPES=1 bash hpc/unseen.sh table-run | grep -E "chosen|failed|pipeline score" || true
rows=()
for f in A B; do
  new=$(python -c "import json,sys; print(json.load(open(sys.argv[1]))['chosen']['30.0'])" "$CV/fold$f/curve.json")
  first=1
  for nm in $new read2_g8 look_notord_g8 look_mean2_g8; do
    [ "$first" = 0 ] && [ "$nm" = "$new" ] && continue
    file=$UA/pipes/${nm}_f$f/ucftA.pkl
    if [ -f "$file" ]; then
      if [ "$first" = 1 ]; then rows+=(--row "chosen on validation ($nm)|$nm|$f|$file"); else rows+=(--row "also ($nm)|$nm|$f|$file"); fi
    else echo "no scores for $nm in fold $f"; fi
    first=0
  done
done
python scripts/unseen_timed.py "${rows[@]}" --curve "A=$CV/foldA/curve.json" --curve "B=$CV/foldB/curve.json" --budget 30 \
  --incidents "$P/incidents.csv" --leave-out --normal-whole --out "$P/summary_timed_A.md" > /dev/null
python scripts/unseen_table.py "${rows[@]}" --curve "A=$CV/foldA/curve.json" --curve "B=$CV/foldB/curve.json" --budget 30 \
  --prefix uct_ --all-ids "$P/all_ids.txt" --out "$P/summary_videos_A.md" > /dev/null
head -12 "$P/summary_timed_A.md"; echo; head -14 "$P/summary_videos_A.md"
echo "PARTIAL OK"
