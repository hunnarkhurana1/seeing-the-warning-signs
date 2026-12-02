#!/usr/bin/env bash
# One-time setup on the Plaksha HPC login node:  bash hpc/setup_env.sh   (safe to re-run)
# Follows the cluster guide: use the module's Python + PyTorch in a venv with
# --system-site-packages, and never pip-install torch.
# Checked 2026-10-07: `module load python` gives Python 3.13.5, torch 2.13.0 (CUDA 13.0) and numpy,
# but no torchvision or OpenCV. PyPI, Hugging Face and GitHub are reachable from the login node;
# download.pytorch.org is not.
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/paths.env

mkdir -p "$RAW" "$FEAT" "$POSES" "$WINDOWS" "$RUNS" "$WEIGHTS" "$HF_HOME" "$YOLO_CONFIG_DIR" \
         "$PIP_CACHE_DIR" "$PRIVATE" "$KEEP" logs
chmod 700 "$DATA_ROOT" "$PRIVATE"

type module >/dev/null 2>&1 || source /etc/profile.d/lmod.sh
set +u; module load python; set -u      # Lmod scripts trip over `set -u`
[ -d "$VENV" ] || python3 -m venv --system-site-packages "$VENV"
set +u; source "$VENV/bin/activate"; set -u
python -m pip install --upgrade pip

# Pin the module's torch and numpy, so pip fails loudly instead of installing a second torch.
# (An unpinned `pip install ultralytics` picks the newest torchvision, which requires a newer torch.)
CONSTRAINTS="$DATA_ROOT/.constraints.txt"
python - > "$CONSTRAINTS" <<'EOF'
import numpy, torch
print(f"torch=={torch.__version__.split('+')[0]}")
print(f"numpy=={numpy.__version__}")
EOF
cat "$CONSTRAINTS"
# /home is Lustre: a write occasionally fails with "OSError: [Errno 14] Bad address" (seen 26 Oct);
# the same install succeeds when repeated.
pipi() {
  for i in 1 2 3; do pip install -c "$CONSTRAINTS" "$@" && return 0; echo "pip failed (try $i), retrying"; sleep 5; done
  return 1
}

# torchvision 0.(N+15) pairs with torch 2.N (2.13 -> 0.28; see github.com/pytorch/vision).
TV="0.$(python -c "import torch; print(int(torch.__version__.split('.')[1]) + 15)").*"
pipi "torchvision==$TV"
pipi -r env/requirements.txt
# ultralytics pulls in opencv-python (needs a display library); swap it for the headless build.
pip uninstall -y opencv-python >/dev/null 2>&1 || true
pipi --force-reinstall --no-deps opencv-python-headless
pipi -e .

# Download pose weights now, in case compute nodes have no internet (untested).
if [ ! -f "$WEIGHTS/yolo11m-pose.pt" ]; then
  wget -q -O "$WEIGHTS/yolo11m-pose.pt.part" \
    https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11m-pose.pt \
    && mv "$WEIGHTS/yolo11m-pose.pt.part" "$WEIGHTS/yolo11m-pose.pt" \
    || echo "WARNING: weight download failed; get yolo11m-pose.pt into $WEIGHTS by hand."
fi
# YOLO26-pose for the speed/accuracy comparison (scripts/bench_pose.py); ultralytics knows its URL.
python - "$WEIGHTS" <<'EOF' || echo "WARNING: could not fetch yolo26m-pose.pt (only needed for the benchmark)."
import pathlib, sys
from ultralytics.utils.downloads import attempt_download_asset
print("weights:", attempt_download_asset(pathlib.Path(sys.argv[1]) / "yolo26m-pose.pt"))
EOF

python - <<'EOF'
import sys
import cv2, numpy, torch, torchvision, ultralytics
print("python", sys.version.split()[0], "| torch", torch.__version__, "| torchvision", torchvision.__version__,
      "| numpy", numpy.__version__, "| cv2", cv2.__version__, "| ultralytics", ultralytics.__version__)
assert not torch.__file__.startswith(sys.prefix), \
    f"pip installed a second torch into the venv ({torch.__file__}); delete the venv and re-run"
boxes = torch.tensor([[0, 0, 10, 10], [1, 1, 11, 11]], dtype=torch.float)
torchvision.ops.nms(boxes, torch.tensor([0.9, 0.8]), 0.5)   # fails if torchvision does not match torch
print("CUDA visible on this node:", torch.cuda.is_available())
EOF
du -sh "$VENV"
echo "Done. CUDA is False on the login node; check inside a GPU job: sbatch hpc/run.sbatch python -m pytest tests"
