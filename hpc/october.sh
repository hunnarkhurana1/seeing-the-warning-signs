#!/usr/bin/env bash
# Use October's remaining GPU-hours (28 Oct): six jobs, one GPU job at a time (the course limit).
#   bash hpc/october.sh test       # login node: submits one ~15 min GPU job that tries every new step
#   bash hpc/october.sh test-run   # (inside that job)
#   SNATCH_H=4 EPOCHS=30 bash hpc/october.sh queue   # after the test: every job below, in this order
#   bash hpc/october.sh meva0312   # once the MEVA 03-12 download (screen dl_meva) has finished
# Jobs: IITB-Corridor poses; the VLM on every window of BEHAVE, Bus Violence and Snatch 1.0 (baseline (c),
# and the scores RQ2 needs); ST-GCN on NTU RGB+D 120; the two-step detector test; poses again at 1280
# for BEHAVE, Bus Violence, Snatch and the MEVA 03-13 clips with people; MEVA 03-12 poses. Pose jobs
# keep every box untracked (1280 px, confidence >= 0.1); a CPU job then tracks them (OC-SORT +
# stitching, scripts/track_poses.py) into $POSES/<name>. Only one GPU job runs at a time, so they run
# in order of submission; what does not fit in October's GPU-hours waits for the 1 Nov reset.
# Cancel everything: scancel -u $USER
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/paths.env
type module >/dev/null 2>&1 || source /etc/profile.d/lmod.sh
set +u; module load python 2>/dev/null || true; source "$VENV/bin/activate"; set -u
T=$RUNS/oct_test

sub() {    # name time-limit command... : one GPU job
  local name=$1 t=$2
  shift 2
  echo "$name: job $(sbatch --parsable --job-name="$name" --time="$t" --cpus-per-task=8 --mem=48G hpc/run.sbatch "$@")"
}
pose() {   # name videos out-name stride shards time-limit-per-shard [skip-empty seconds] : GPU array, then CPU tracking
  local j k
  j=$(sbatch --parsable --job-name="pose-$1" --array=0-$(($5 - 1))%1 --time="$6" \
    --export=ALL,VIDEOS="$2",OUT="$POSES/untracked/$3",STRIDE="$4",IMGSZ=1280,CONF=0.1,TRACKER=none,SKIP_EMPTY="${7:-0}" \
    hpc/extract_pose.sbatch)
  k=$(sbatch --parsable --job-name="track-$1" --dependency=afterok:"$j" --cpus-per-task=16 --mem=32G --time=02:00:00 \
    hpc/cpu.sbatch python scripts/track_poses.py --poses "$POSES/untracked/$3" --out "$POSES/$3" --workers 16)
  echo "pose-$1: GPU job $j ($5 shard(s), $6 each), then tracking job $k -> $POSES/$3"
}

case "${1:-}" in
test)
  mkdir -p logs
  sbatch --job-name=oct-test --time=00:45:00 --cpus-per-task=8 --mem=48G hpc/run.sbatch bash hpc/october.sh test-run
  ;;
test-run)
  rm -rf "$T"; mkdir -p "$T/videos"
  echo "== tests"; python -m pytest tests -q 2>&1 | tail -3
  echo "== pose sample: 2 MEVA clips (one empty at 960), a Snatch theft clip, an IITB test video"
  python - "$T/videos" <<'PY'
import os, pathlib, sys
import numpy as np
P, R, V = pathlib.Path(os.environ["POSES"]), pathlib.Path(os.environ["RAW"]), pathlib.Path(sys.argv[1])
meva = sorted((P / "meva/2018-03-13").rglob("*.npz"))
empty = next(f for f in meva if len(np.load(f)["frame"]) == 0)
busy = next(f for f in meva if len(np.load(f)["frame"]) > 0)
videos = lambda root: sorted(p for p in root.rglob("*") if p.suffix.lower() in {".mp4", ".avi", ".mkv", ".mov"})
picks = [next((R / "meva/2018-03-13").rglob(f.stem + ".*")) for f in (empty, busy)]
picks.append(next(p for p in videos(pathlib.Path(os.environ["PRIVATE"]) / "snatch") if "Snatch Theft" in str(p)))
picks += [p for p in videos(pathlib.Path(os.environ["PRIVATE"]) / "iitb_corridor") if "/Test/" in str(p)][:1]
for i, p in enumerate(picks):
    print(p, p.exists())
    (V / f"{i}_{p.name}").symlink_to(p)
PY
  python -m warning_signs.pose_extract --videos "$T/videos" --out "$T/untracked" --weights "$WEIGHTS/yolo11m-pose.pt" \
    --imgsz 1280 --conf 0.1 --tracker none --stride 2 --skip-empty 5
  python scripts/track_poses.py --poses "$T/untracked" --out "$T/poses" --workers 4
  echo "== VLM: 20 BEHAVE windows"
  python scripts/vlm_score.py --model "$WEIGHTS/qwen2.5-vl-7b" --videos "$RAW/behave" --video-prefix behave_ \
    --max-windows 20 --out "$T/vlm_behave.pkl"
  echo "== ST-GCN: 1 epoch on 4096 NTU samples"
  python scripts/train_stgcn.py --data "$RAW/ntu120/ntu120_hrnet.pkl" --out "$T/stgcn" --epochs 1 \
    --max-samples 4096 --eval-every 1
  echo "== two-step detector: 3 frames per sequence"
  python scripts/detector_bakeoff.py --weights "$WEIGHTS" --mot "$RAW/mot" --behave "$RAW/behave" --out "$T/bakeoff" \
    --variants pose-960 pose-1280 det-1280+crops --max-frames 3 | tail -14
  ;;
queue)
  mkdir -p logs "$RUNS/vlm"
  # MEVA 03-13: only the 271 clips where the 960 px pass saw anyone (the other 150 are empty scenes).
  python - <<'PY'
import os, pathlib
import numpy as np
P, R = pathlib.Path(os.environ["POSES"]) / "meva/2018-03-13", pathlib.Path(os.environ["RAW"]) / "meva/2018-03-13"
dst, n = R.with_name("2018-03-13_people"), 0
for f in sorted(P.rglob("*.npz")):
    if len(np.load(f)["frame"]):
        v = next(R.rglob(f.stem + ".*"))
        link = dst / v.relative_to(R)
        link.parent.mkdir(parents=True, exist_ok=True)
        if not link.exists():
            link.symlink_to(v)
        n += 1
print(f"{n} MEVA 03-13 clips with people linked in {dst}")
PY
  M="$WEIGHTS/qwen2.5-vl-7b"
  pose iitb "$PRIVATE/iitb_corridor" iitb_corridor_1280 2 2 02:30:00
  sub vlm 06:30:00 bash -c "
    python scripts/vlm_score.py --model $M --videos $RAW/behave --video-prefix behave_ --out $RUNS/vlm/behave.pkl
    python scripts/vlm_score.py --model $M --videos $RAW/bus_violence --video-prefix bus_ --out $RUNS/vlm/bus.pkl
    python scripts/vlm_score.py --model $M --videos $PRIVATE/snatch --video-prefix snatch_ --hours ${SNATCH_H:-4} \
      --out $RUNS/vlm/snatch.pkl"
  sub stgcn 03:00:00 python scripts/train_stgcn.py --data "$RAW/ntu120/ntu120_hrnet.pkl" --out "$RUNS/stgcn_ntu120" \
    --epochs "${EPOCHS:-30}" --hours 2.6
  sub det-bake2 01:30:00 python scripts/detector_bakeoff.py --weights "$WEIGHTS" --mot "$RAW/mot" --behave "$RAW/behave" \
    --out "$RUNS/det_bakeoff2" --variants pose-960 pose-1280 det-1280+crops
  pose behave "$RAW/behave" behave_1280 1 1 01:30:00
  pose bus "$RAW/bus_violence" bus_violence_1280 1 1 01:30:00
  pose snatch "$PRIVATE/snatch" snatch_1280 1 2 02:30:00
  pose meva0313 "$RAW/meva/2018-03-13_people" meva_1280/2018-03-13 2 4 02:30:00
  squeue -u "$USER"
  ;;
meva0312)
  pose meva0312 "$RAW/meva/2018-03-12" meva_1280/2018-03-12 2 4 03:00:00 5
  ;;
feed)   # bash hpc/october.sh feed <bus pose job id>, in screen: the rest of the queue as it drains
  # The course QOS allows 10 queued jobs per user (each array task counts), so the queue step stopped at
  # Bus Violence (28 Oct, 21:30). This submits the rest in order whenever enough slots are free.
  slots() { while [ "$(squeue -u "$USER" -h -r | wc -l)" -gt $((10 - $1)) ]; do sleep 120; done; }
  slots 3; pose snatch "$PRIVATE/snatch" snatch_1280 1 2 02:30:00
  slots 5; pose meva0313 "$RAW/meva/2018-03-13_people" meva_1280/2018-03-13 2 4 02:30:00
  slots 5; pose meva0312 "$RAW/meva/2018-03-12" meva_1280/2018-03-12 2 4 03:00:00 5
  while squeue -h -j "$2" 2>/dev/null | grep -q .; do sleep 120; done      # Bus Violence poses finished
  slots 1; sbatch --job-name=track-bus --cpus-per-task=16 --mem=32G --time=02:00:00 hpc/cpu.sbatch \
    python scripts/track_poses.py --poses "$POSES/untracked/bus_violence_1280" --out "$POSES/bus_violence_1280" --workers 16
  echo "feed done $(date)"
  ;;
*)
  echo "usage: $0 test|test-run|queue|meva0312|feed"; exit 1 ;;
esac
