#!/usr/bin/env bash
# Download datasets straight onto the HPC login node (never onto a laptop). Run inside `screen`.
#   bash hpc/download_data.sh ucf_i3d bus_violence ntu120
#   MEVA_DATE=2018-03-07 bash hpc/download_data.sh meva_ls
# Read each dataset's licence first. Sizes and links were checked on 2026-10-08; see
# reports/Warning signs deep dive - solutions, data and collection.md (section 6).
# Dropped: RWF-2000 (videos withdrawn by the authors) and the CosmicAstro UCF-Crime X3D
# features (undocumented: one fixed-size tensor per video).
set -euo pipefail
cd "$(dirname "$0")/.."
source configs/paths.env
type module >/dev/null 2>&1 || source /etc/profile.d/lmod.sh
set +u; module load python; set -u
set +u; source "$VENV/bin/activate"; set -u             # for `hf`, `gdown`, `aws`
# Lustre (/scratch, /home) fails some writes with "Bad address" (os error 14): the Hugging Face Xet
# downloader hit it every time on 26 Oct, so use plain HTTP (wget for the big files).
export HF_HUB_DISABLE_XET=1

hf_get() {   # repo_id  local_dir  [extra args]
  local repo=$1 dir=$2; shift 2
  if command -v hf >/dev/null 2>&1; then hf download "$repo" --repo-type dataset --local-dir "$dir" "$@"
  else huggingface-cli download "$repo" --repo-type dataset --local-dir "$dir" "$@"; fi
}

pwget() {   # [n] : stdin lines "path<TAB>url"; resumable wget, n downloads at a time (one connection is
  # slow from here: ~1 MB/s from Zenodo and ~2.5 MB/s from MEVA's S3 bucket on 27 Oct)
  local n=${1:-4} running=0
  while IFS=$'\t' read -r path url; do
    mkdir -p "$(dirname "$path")"
    wget -c -q -O "$path" "$url" || echo "failed: $path" &
    running=$((running + 1))
    if [ "$running" -ge "$n" ]; then wait -n; running=$((running - 1)); fi
  done
  wait
}

zenodo_get() {   # record_id  local_dir : every file in a Zenodo record, resumable, 4 at a time
  mkdir -p "$2"
  python - "$1" "$2" <<'EOF' | pwget 4
import json, sys, urllib.request
rec = json.load(urllib.request.urlopen(f"https://zenodo.org/api/records/{sys.argv[1]}"))
for f in rec["files"]:
    print(f"{sys.argv[2]}/{f['key']}\t{f['links']['self']}")
EOF
}

gdrive_url() {   # file id -> direct Google Drive download URL for wget. Python downloaders (gdown, the
  # Hugging Face Xet client) hit "[Errno 14] Bad address" writing large files to Lustre; wget has not.
  echo "https://drive.usercontent.google.com/download?id=$1&export=download&confirm=t"
}

unzip_all() {    # dir : unzip every .zip in dir, then delete the zip (and macOS metadata folders)
  for z in "$1"/*.zip; do [ -e "$z" ] || continue; unzip -q -o "$z" -d "$1" && rm "$z"; done
  rm -rf "$1/__MACOSX"
}

ucf_i3d() {
  # Baseline (a). UCF-Crime I3D ten-crop features (jinmang2, ~9.9 GB; no licence stated).
  # Layout checked 2026-10-08: train/<Video>_x264_i3d.npy = (10 crops, 32 segments, 2048);
  # test/<Video>_x264_i3d.npy = (T clips, 10 crops, 2048), 16 frames per clip;
  # ground_truth.json = per-frame 0/1 labels for every test video.
  local d="$FEAT/ucf_crime_i3d" u=https://huggingface.co/datasets/jinmang2/ucf_crime_tencrop_i3d_seg32/resolve/main
  mkdir -p "$d"
  for f in ground_truth.json train.zip test.zip; do wget -c -q -O "$d/$f" "$u/$f"; done
  for s in train test; do
    [ -f "$d/$s.zip" ] && { mkdir -p "$d/$s"; unzip -q -o "$d/$s.zip" -d "$d/$s" && rm "$d/$s.zip"; }
  done
  ls "$d/train" | wc -l; ls "$d/test" | wc -l     # expect 1610 and 290
}

ucf_raw() {
  # Raw UCF-Crime videos, only for pose extraction on Abuse, Assault, Fighting, Robbery and the
  # 150 test normals. Hugging Face mirror jinmang2/ucf_crime (103 GB in total). Checked 2026-10-08:
  # Abuse+Assault are in Part-1, Fighting in Part-2, Robbery in Part-3, so we fetch ~23 GB of zips
  # one at a time, keep ~12 GB of videos (350 anomaly + 150 normal), and delete each zip.
  local d="$RAW/ucf_crime"; mkdir -p "$d"
  for z in Anomaly-Videos-Part-1.zip Anomaly-Videos-Part-2.zip Anomaly-Videos-Part-3.zip Testing_Normal_Videos.zip; do
    hf_get jinmang2/ucf_crime "$d" --include "$z"
    unzip -q -o "$d/$z" "*Abuse*" "*Assault*" "*Fighting*" "*Robbery*" "*Normal*" -d "$d" || true
    rm -f "$d/$z"
  done
  hf_get jinmang2/ucf_crime "$d" --include "UCF_Crimes-Train-Test-Split/*"
  find "$d" -name "*.mp4" | sed 's#.*/##; s#[0-9]*_x264.mp4##' | sort | uniq -c   # check the classes
}

bus_violence() {
  # Bus Violence (Zenodo 7044203, 0.45 GB; Zenodo says CC BY 4.0, the description says
  # non-commercial). Staged with actors: the first real-video test of pose_extract.py.
  zenodo_get 7044203 "$RAW/bus_violence"; unzip_all "$RAW/bus_violence"
}

snatch() {
  # Snatch 1.0, Hyderabad CCTV (Zenodo 10812645, 7 zips, 12.55 GB, CC BY-SA 4.0). Real, identifiable
  # people: kept in $PRIVATE. The authors confirmed (D. Roy, 21 Oct 2026): the 35 snatch clips were NOT
  # cut from the long videos, so the long "Normal" videos are normal footage as they are; videos are
  # crowdsourced (no camera information); the only labels are "snatch" and "normal".
  zenodo_get 10812645 "$PRIVATE/snatch"; unzip_all "$PRIVATE/snatch"; chmod -R go-rwx "$PRIVATE/snatch"
}

iitb_corridor() {
  # IITB-Corridor (15.1 GB, research use only). Two password-protected Google Drive archives; the links and
  # the password are on the project page (checked 26 Oct 2026):
  #   https://rodrigues-royston.github.io/Multi-timescale_Trajectory_Prediction/
  # Extract later with that password (IITB_PASSWORD=... and `7z x -p"$IITB_PASSWORD"` or `unzip -P`).
  local d="$PRIVATE/iitb_corridor"; mkdir -p "$d"
  wget -c -q -O "$d/Train_IITB_Corridor.zip" "$(gdrive_url 1HZZjINXIgWnq1FYuVTTBsfJiWsXy1uU5)"   # 10.0 GB
  wget -c -q -O "$d/Test_IITB-Corridor.zip" "$(gdrive_url 1F0m6kRcVKAvDIhGLgOY4QJ-oFdTmkzPI)"    # 6.1 GB
  chmod -R go-rwx "$d"; ls -la "$d"
}

behave() {
  # BEHAVE interactions (Edinburgh; free research use with citation, Blunsden and Fisher 2010).
  # The 8 AVI subclips of clip 1 (~0.1 GB) plus the frame-range labels (Following, Chase, ...).
  local d="$RAW/behave" u=https://groups.inf.ed.ac.uk/vision/DATASETS/BEHAVEDATA/INTERACTIONS
  mkdir -p "$d"
  for f in markup.txt 1-11200.avi 11500-17450.avi 18000-23700.avi 24300-35200.avi \
           35450-47160.avi 47300-58400.avi 59800-66750.avi 67210-76800.avi; do
    wget -c -O "$d/$f" "$u/$f"
  done
}

huvad() {
  # HuVAD poses only (Annotations.zip, ~1.5 GB; repo Apache-2.0, no separate data licence).
  # About 46 h from 7 cameras: normal footage for false alarms per camera-day. The Dropbox link returns a
  # 200 KB page, so we use the Google Drive mirror from the README (1.6 GB).
  local d="$DATA_ROOT/poses_public/huvad"; mkdir -p "$d"
  rm -f "$d"/Annotations.zip*.part                     # gdown leftovers
  [ "$(stat -c %s "$d/Annotations.zip" 2>/dev/null || echo 0)" -lt 1000000 ] && rm -f "$d/Annotations.zip"
  wget -c -q -O "$d/Annotations.zip" "$(gdrive_url 1Hiqn2kZXxGv9WGlysyEtT7ozBzLGHyIR)"
  unzip -tq "$d/Annotations.zip" || { echo "HuVAD: Annotations.zip is not a valid zip"; return 1; }
  unzip_all "$d"
}

chad_meta() {
  # CHAD_Meta: poses, boxes, IDs, frame labels and splits (~0.25 GB; repo Apache-2.0).
  # The 82 GB CHAD videos are not needed.
  local d="$DATA_ROOT/poses_public/chad"; mkdir -p "$d"
  # gdown 6 dropped --fuzzy: pass the Drive file id.
  gdown 1g01Ay86cuPmKGsrfxddxwA1uG_7bFFmu -O "$d/" || gdown 1K3g_6irFJrhj93LFcOEN3TUCptB1KCQq -O "$d/"
  unzip_all "$d"
}

ntu120() {
  # NTU RGB+D 120 2D skeletons (COCO-17, HRNet), pre-processed by PySKL: 1.24 GB.
  # NTU's terms (ROSE Lab, non-commercial, no derived datasets) apply: submit the ROSE Lab
  # request first (docs/emails.md). Two-person classes include A116 "follow other person".
  mkdir -p "$RAW/ntu120"
  wget -c -P "$RAW/ntu120" https://download.openmmlab.com/mmaction/pyskl/data/nturgbd/ntu120_hrnet.pkl
}

meva_keys() {   # one date's videos as "url<TAB>path<TAB>bytes", skipping cameras listed in MEVA_EXCLUDE
  # MEVA KF1 (CC BY 4.0) is a public S3 bucket; plain HTTPS listing, so no awscli is needed.
  python - "${MEVA_DATE:?set MEVA_DATE}" "${MEVA_EXCLUDE:-}" <<'PY'
import re, sys, urllib.parse, urllib.request
date, skip = sys.argv[1], set(sys.argv[2].split())
base, tok = "https://mevadata-public-01.s3.amazonaws.com/", None
while True:
    q = f"?list-type=2&prefix=drops-123-r13/{date}/"
    if tok:
        q += "&continuation-token=" + urllib.parse.quote(tok)
    x = urllib.request.urlopen(base + q, timeout=60).read().decode()
    for key, size in re.findall(r"<Key>([^<]+)</Key><LastModified>[^<]+</LastModified><ETag>[^<]+</ETag><Size>(\d+)</Size>", x):
        cam = re.search(r"\.(G\d+)\.", key)
        if key.endswith((".avi", ".mp4")) and not (cam and cam.group(1) in skip):
            print(f"{base}{key}\t{key.split(date + '/', 1)[1]}\t{size}")
    m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", x)
    if not m:
        break
    tok = m.group(1)
PY
}

meva_ls() {
  # Size one date before downloading: MEVA_DATE=2018-03-13 bash hpc/download_data.sh meva_ls
  meva_keys | awk -F'\t' '{n++; s+=$3} END {printf "%d videos, %.1f GB\n", n, s/1e9}'
}

meva() {
  # One date of MEVA into $RAW/meva/<date> (5-minute clips). Do one date at a time: extract poses, then
  # delete the video. Sizes (checked 27 Oct): 03-13 62.7 GB, 03-11 90.3 GB, 03-07 134.6 GB; 28 cameras.
  # G474-G479 are tiny low-resolution feeds: MEVA_EXCLUDE="G474 G475 G476 G479".
  local d="$RAW/meva/$MEVA_DATE"
  meva_keys | awk -F'\t' -v d="$d" '{print d "/" $2 "\t" $1}' | pwget 8
  du -sh "$d"
}

ubi_fights() {
  # UBI-Fights (8.12 GB zip; 1,000 videos, 80 h, 216 real fights + 784 normal, frame-level labels;
  # research use, cite Degardin & Proenca 2020). File names flag the camera: N/F_id_env_camera_color,
  # camera 0 = fixed. Use fixed-camera normal videos as extra false-alarm footage; fights as positives.
  # The site's TLS certificate had expired on 2026-10-08, hence --no-check-certificate.
  mkdir -p "$RAW/ubi_fights"
  wget -c --no-check-certificate -P "$RAW/ubi_fights" https://socia-lab.di.ubi.pt/EventDetection/UBI_FIGHTS.zip
  unzip_all "$RAW/ubi_fights"
}

airtlab() {
  # AIRTLab violence dataset (~1 GB; 350 staged 1080p clips, 2 cameras; free for research and
  # education, cite Bianculli et al., Data in Brief 2020). The 120 non-violent clips are look-alikes
  # recorded on purpose: hugs, high fives, clapping, exulting, gesticulating.
  mkdir -p "$RAW/airtlab"
  wget -c -O "$RAW/airtlab/airtlab.zip" \
    https://github.com/airtlab/A-Dataset-for-Automatic-Violence-Detection-in-Videos/archive/refs/heads/master.zip
  unzip_all "$RAW/airtlab"
}

caviar() {
  # CAVIAR INRIA lobby clips (CC BY-SA; small MPEG files, 384x288, fixed wide-angle camera):
  # Fight_Chase, Fight_RunAway1/2, Fight_OneManDown (positives); Meet_WalkTogether1/2,
  # Meet_WalkSplit, Meet_Split_3rdGuy, Meet_Crowd (look-alikes); Walk/Browse/Rest/LeftBag (normal).
  local d="$RAW/caviar" u=https://homepages.inf.ed.ac.uk/rbf/CAVIARDATA1
  mkdir -p "$d"
  python - "$u/" <<'EOF' | while read -r rel; do wget -c -P "$d" "$u/$rel"; done
import re, sys, urllib.request
page = urllib.request.urlopen(sys.argv[1]).read().decode("latin1")
for rel in sorted(set(re.findall(r'href="([A-Za-z_0-9]+/[A-Za-z_0-9]+\.mpg)"', page))):
    print(rel)
EOF
  ls "$d" | wc -l
}

vlm() {
  # Qwen2.5-VL-7B-Instruct (Apache-2.0), ~16.6 GB in bf16, for baseline (c) and the verifier.
  # Runs on a 2g.48gb slice (same GPU-hour cost as 1g.24gb on the course account).
  # Plain wget per file: Python downloaders hit "Bad address" on Lustre for big files (see gdrive_url).
  local d="$WEIGHTS/qwen2.5-vl-7b" repo=Qwen/Qwen2.5-VL-7B-Instruct
  mkdir -p "$d"
  python - "$repo" "$d" <<'EOF' | pwget 5
import json, sys, urllib.request
repo, d = sys.argv[1], sys.argv[2]
info = json.load(urllib.request.urlopen(f"https://huggingface.co/api/models/{repo}", timeout=60))
for s in info["siblings"]:
    f = s["rfilename"]
    if not f.startswith(".") and f != "README.md":
        print(f"{d}/{f}\thttps://huggingface.co/{repo}/resolve/main/{f}")
EOF
  du -sh "$d"
}

hf_repo() {   # repo local-dir : every file of a Hugging Face model repo (plain wget, as vlm above)
  local repo=$1 d=$2
  mkdir -p "$d"
  python - "$repo" "$d" <<'EOF' | pwget 5
import json, sys, urllib.request
repo, d = sys.argv[1], sys.argv[2]
info = json.load(urllib.request.urlopen(f"https://huggingface.co/api/models/{repo}", timeout=60))
for s in info["siblings"]:
    f = s["rfilename"]
    if not f.startswith(".") and f != "README.md":
        print(f"{d}/{f}\t" + f"https://huggingface.co/{repo}/resolve/main/{f}")
EOF
  du -sh "$d"
}

vlm2() {
  # 15 Nov, VLM check version 2 (both Apache-2.0; transformers 5.20.1 has their classes, qwen3_5):
  #   Qwen3.5-9B        ~19 GB bf16, fits a 1g.24gb slice (newer than Qwen2.5-VL-7B, about the same cost)
  #   Qwen3.6-27B-FP8   ~31 GB (FP8 weights; Blackwell runs FP8), needs a 2g.48gb slice
  # One connection gives ~0.75 MB/s from the login node (15 Nov): hf_fetch.py uses 24 at once (byte ranges).
  python hpc/hf_fetch.py Qwen/Qwen3.5-9B "$WEIGHTS/qwen3.5-9b" --connections 24
  python hpc/hf_fetch.py Qwen/Qwen3.6-27B-FP8 "$WEIGHTS/qwen3.6-27b-fp8" --connections 24
  du -sh "$WEIGHTS/qwen3.5-9b" "$WEIGHTS/qwen3.6-27b-fp8"
}

xd_violence() {
  # XD-Violence: use features only if needed. Links on https://roc-ng.github.io/XD-Violence/
  echo "See https://roc-ng.github.io/XD-Violence/ (features first; raw video is ~85 GB)."
}

extranom() {
  # ExtrAnom (IIT Bhubaneswar + KIST): research only, cite the paper; test-only; stored ONLY under
  # $PRIVATE/extranom. The authors shared a private Google Drive folder by email (1 Nov 2026, see
  # docs/emails.md), so its id is passed in and never committed:
  #   EXTRANOM_DRIVE_ID=<folder id> bash hpc/download_data.sh extranom
  # Six class folders of mp4 clips (793 files on 1 Nov). gdown stops at 50 files per folder, so the
  # embedded folder view lists every file and wget fetches each one (resumable).
  [ -n "${EXTRANOM_DRIVE_ID:-}" ] || { echo "set EXTRANOM_DRIVE_ID (folder id from the 1 Nov email)"; return 1; }
  mkdir -p "$PRIVATE/extranom"; chmod 700 "$PRIVATE/extranom"
  python - "$PRIVATE/extranom" <<'EOF' | pwget 4
import html, os, re, sys, urllib.request
ENTRY = re.compile(r'<div class="flip-entry" id="entry-([^"]+)".*?href="([^"]+)".*?'
                   r'<div class="flip-entry-title">([^<]*)</div>', re.S)
def walk(folder, prefix):
    req = urllib.request.Request(f"https://drive.google.com/embeddedfolderview?id={folder}",
                                 headers={"User-Agent": "Mozilla/5.0"})
    page = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    for fid, href, title in ENTRY.findall(page):
        title = html.unescape(title).strip()
        if "/folders/" in href:
            walk(fid, f"{prefix}/{title}")
        else:
            print(f"{prefix}/{title}\thttps://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t")
walk(os.environ["EXTRANOM_DRIVE_ID"], sys.argv[1])   # from the environment, so it is not in `ps`
EOF
  # A failed wget leaves an empty file (1 of 793 on 1 Nov): delete it so a re-run fetches it again.
  find "$PRIVATE/extranom" -name "*.mp4" -empty -print -delete
  find "$PRIVATE/extranom" -name "*.mp4" -size -100k | while read -r f; do   # error pages saved as .mp4
    if head -c 1 "$f" | grep -q "<"; then echo "not a video, removed: $f"; rm "$f"; fi
  done
  # 1 Nov: 790 of 793 clips open in OpenCV (3.2 h, 0.43 M frames); Kidnapping v2, v3 and v6 are AV1,
  # which this OpenCV build cannot decode.
  chmod -R go-rwx "$PRIVATE/extranom"
  echo "ExtrAnom: $(find "$PRIVATE/extranom" -name "*.mp4" | wc -l) videos, $(du -sh "$PRIVATE/extranom" | cut -f1)"
}

usage="usage: $0 {ucf_i3d|ucf_raw|bus_violence|snatch|iitb_corridor|behave|huvad|chad_meta|ntu120|meva_ls|meva|ubi_fights|airtlab|caviar|vlm|vlm2|xd_violence|extranom} ..."
[ $# -eq 0 ] && { echo "$usage"; exit 1; }
for d in "$@"; do "$d"; done
df -h "$DATA_ROOT" | tail -1
