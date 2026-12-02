#!/usr/bin/env bash
# The Python environment of the shared workspace (26 Nov): a second venv INSIDE the shared folder with exactly the
# packages of the first one (its `pip freeze`, installed with --no-deps), so jobs of either account run the same
# code on the same packages. Login node, a few minutes, no GPU. Run it from the shared copy of the repo:
#   cd /scratch/$USER/ws-shared/warning-signs && bash hpc/shared_env.sh
# Do NOT run hpc/setup_env.sh with DATA_ROOT set to the shared folder: its `chmod 700 $DATA_ROOT` resets the mask
# of the folder's access list and locks the other account out.
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/shared.env
SRC_VENV=${SRC_VENV:-$HOME/envs/warning-signs}
type module >/dev/null 2>&1 || source /etc/profile.d/lmod.sh
set +u; module load python; set -u      # Lmod scripts trip over `set -u`

pins() { "$1" -m pip freeze --local | grep -v -E '^(-e |#)' | sort; }
LOCK=$SHARED/requirements.lock
pins "$SRC_VENV/bin/python" > "$LOCK"
echo "$(wc -l < "$LOCK") pinned packages from $SRC_VENV -> $LOCK"

[ -d "$VENV" ] || python3 -m venv --system-site-packages "$VENV"
set +u; source "$VENV/bin/activate"; set -u
export PIP_CACHE_DIR=$SHARED/.pip_cache
# Lustre: a write occasionally fails with "OSError: [Errno 14] Bad address"; the same install succeeds when repeated.
pipi() {
  for i in 1 2 3; do pip install --no-deps "$@" && return 0; echo "pip failed (try $i), retrying"; sleep 5; done
  return 1
}
pipi -r "$LOCK"
pipi -e .

python - <<'EOF'
import sys
import cv2, numpy, torch, torchvision, transformers, ultralytics
import warning_signs
print("python", sys.version.split()[0], "| torch", torch.__version__, "| torchvision", torchvision.__version__,
      "| numpy", numpy.__version__, "| cv2", cv2.__version__, "| ultralytics", ultralytics.__version__,
      "| transformers", transformers.__version__)
print("warning_signs from", warning_signs.__file__)
assert not torch.__file__.startswith(sys.prefix), f"a second torch is inside the venv ({torch.__file__})"
assert warning_signs.__file__.startswith(sys.prefix.rsplit("/", 1)[0]), "the package is not the shared copy"
boxes = torch.tensor([[0, 0, 10, 10], [1, 1, 11, 11]], dtype=torch.float)
torchvision.ops.nms(boxes, torch.tensor([0.9, 0.8]), 0.5)   # fails if torchvision does not match torch
EOF
if diff <(pins "$SRC_VENV/bin/python") <(pins python) > /dev/null; then echo "SAME PACKAGES as $SRC_VENV"
else echo "PACKAGES DIFFER:"; diff <(pins "$SRC_VENV/bin/python") <(pins python) || true; exit 1; fi
du -sh "$VENV"
echo "shared environment ready: $VENV"
