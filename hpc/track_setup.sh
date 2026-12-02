#!/usr/bin/env bash
# Tracker comparison, step 1 (28 Oct): installs and downloads on the login node, inside screen:
#   screen -dmS trk bash hpc/track_setup.sh        watch: tail -f logs/track_setup.log
# Then hpc/track_cmp.sh (quick test, GPU detections, CPU comparison).
# Packages go in one at a time: one pip call with all of them hung for 15 min on 28 Oct, while one at a
# time took 1-2 s each. BoxMOT is installed WITHOUT its dependencies: its own list pins opencv-python
# 4.11, which would replace our headless OpenCV 5.0; only the pieces its trackers need are added.
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p logs
exec >> logs/track_setup.log 2>&1
source configs/paths.env
type module >/dev/null 2>&1 || source /etc/profile.d/lmod.sh
set +u; module load python; source "$VENV/bin/activate"; set -u
step() { echo; echo "== $(date '+%H:%M:%S') $*"; }
C="$DATA_ROOT/.constraints.txt"
pipi() { for i in 1 2 3; do pip install -q -c "$C" "$@" && return 0; echo "pip failed (try $i)"; sleep 5; done; return 1; }

step "pip: scoring tool and tracker dependencies"
for p in scipy scikit-learn filterpy lapcpp timm xmltodict motmetrics; do pipi "$p"; done
pipi --no-deps boxmot==26.0.0
python -c "import boxmot, motmetrics; print('boxmot', boxmot.__version__, '| motmetrics', motmetrics.__version__)"

step "BEHAVE ground-truth boxes (ViPER .xgtf)"
u=https://groups.inf.ed.ac.uk/vision/DATASETS/BEHAVEDATA/INTERACTIONS
for f in 1-11200.xgtf 18000-23700F.xgtf 24300-35200F.xgtf 35450-47160F.xgtf 47300-58400F.xgtf \
         59800-66750F.xgtf 67210-76800F.xgtf; do
  wget -c -q -O "$RAW/behave/$f" "$u/$f" || echo "failed: $f"
done
ls -la "$RAW/behave"/*.xgtf

step "MOT20 (5.0 GB) and MOT17 (5.9 GB)"
M="$RAW/mot"; mkdir -p "$M"
wget -c -q -O "$M/MOT20.zip" https://motchallenge.net/data/MOT20.zip &
wget -c -q -O "$M/MOT17.zip" https://motchallenge.net/data/MOT17.zip &
wait
unzip -q -o "$M/MOT20.zip" "MOT20/train/*" -d "$M" && echo "MOT20 train unpacked"
# MOT17: only the three sequences filmed by a fixed camera, like CCTV (02, 04, 09)
unzip -q -o "$M/MOT17.zip" "MOT17/train/MOT17-02-FRCNN/*" "MOT17/train/MOT17-04-FRCNN/*" \
  "MOT17/train/MOT17-09-FRCNN/*" -d "$M" && echo "MOT17 fixed-camera sequences unpacked"
du -sh "$M"

step "appearance (ReID) weights: OSNet x0.25 trained on MSMT17, 3 MB"
# BoxMOT's own download calls gdown with an option gdown 6 removed (fuzzy), so wget the Drive file.
# BoxMOT 26 looks for the weights in ./models/ under the working directory (the repo, for our jobs).
mkdir -p models "$WEIGHTS/reid"
wget -c -q -O "$WEIGHTS/reid/osnet_x0_25_msmt17.pt" \
  "https://drive.usercontent.google.com/download?id=1sSwXSUlj4_tHZequ_iZ8w_Jh0VaRQMqF&export=download&confirm=t"
cp "$WEIGHTS/reid/osnet_x0_25_msmt17.pt" models/
ls -la models
step "done"
