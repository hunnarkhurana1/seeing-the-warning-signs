#!/usr/bin/env bash
# Tables of the acted sets again (27 Nov). The first acted-table job (17740) ran, but its tables were empty: the window
# ids carry the set's prefix twice (shv_shv_h_0001, ut_ut_seq1), so SHV clips got no class and the UT-Interaction
# label lists (ut_seq1) matched no video. Same score files, same systems, same lines, same rules as hpc/acted.sh
# table-run; only the ids are matched. unseen_table.py now strips a repeated prefix; the UT label lists are written again
# with the window ids. Nothing is retrained or rescored.
#   sbatch --job-name=acted-table2 --time=00:20:00 --cpus-per-task=4 --mem=16G --exclude=cn04 hpc/cpu.sbatch bash hpc/acted_table2.sh
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/paths.env
type module >/dev/null 2>&1 || { [ -f /etc/profile.d/lmod.sh ] && source /etc/profile.d/lmod.sh; } || true
set +u; module load python 2>/dev/null || true; source "$VENV/bin/activate"; set -u
WS=${SHARED:-/scratch/$USER/ws-shared}
A=$WS/runs/vlm2/unseen/acted; CV=$RUNS/vlm2/look/curve; U=$WS/runs/vlm2/unseen/utint
for k in incidents lookalikes; do
  awk -F, 'NR == 1 {print; next} {print "ut_" $0}' "$U/utint_$k.csv" > "$U/utint_${k}_ids.csv"
done
python - "$U/pipes/read2_g8_fA/utint.pkl" "$U/utint_incidents_ids.csv" <<'PY'
import csv, sys
sys.path.insert(0, "src")
from warning_signs.evaluation import load_scores
ids = set(load_scores([sys.argv[1]]))
lab = {r["video"] for r in csv.DictReader(open(sys.argv[2]))}
print(f"UT-Interaction: {len(ids)} scored videos, {len(lab)} labelled, {len(ids & lab)} matched")
assert lab <= ids, sorted(lab - ids)[:5]
PY
rows() {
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
r=($(rows utint)); python scripts/unseen_timed.py "${r[@]}" --curve "A=$CV/foldA/curve.json" --curve "B=$CV/foldB/curve.json" \
  --budget 30 --incidents "$U/utint_incidents_ids.csv" --lookalikes "$U/utint_lookalikes_ids.csv" --leave-out --join 0 \
  --out "$A/summary_utint.md" > /dev/null
unset IFS
head -12 "$A/summary_shv.md"; echo; head -14 "$A/summary_utint.md"
echo "TABLE2 OK"
