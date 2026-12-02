# Storage plan

The laptop holds **code and documents only**.

## Sizes (checked 2026-10-08 unless marked; download commands in `hpc/download_data.sh`)

| Data | Size | Needed for | Keep after processing? |
|---|---|---|---|
| UCF-Crime I3D ten-crop features (jinmang2) | 9.9 GB | MIL baseline (a) | yes |
| UCF-Crime raw videos: Abuse, Assault, Fighting, Robbery + 150 test normals | ~12 GB kept (~23 GB of zips, fetched one at a time) | pose extraction | delete after poses |
| Bus Violence | 0.45 GB | first pose-pipeline test | delete after poses |
| Snatch 1.0 (Hyderabad CCTV) | 12.55 GB | RQ1 test, Indian false-alarm footage | in `$PRIVATE` (real people) |
| IITB-Corridor | 15.1 GB | RQ1 test (Indian campus) | in `$PRIVATE` |
| BEHAVE (AVI subclips) | ~0.1 GB | following and chase features | yes |
| HuVAD poses / CHAD_Meta poses | 1.5 GB / 0.25 GB | normal footage, GNN training | yes |
| NTU RGB+D 120 2D skeletons (PySKL pickle) | 1.24 GB | encoder pre-training | yes |
| MEVA, 13 fixed outdoor cameras | 290.5 GB in total; ~40-50 GB per date | false alarms per camera-day | delete each date after poses |
| ExtrAnom | unknown (estimate under 5 GB) | held-out test | yes, in `$PRIVATE` |
| Our footage (staged + normal) | ~10-40 GB (estimate) | training, false-alarm test | yes, in `$PRIVATE`, until the ethics retention date |
| Poses + windows (derived), float16 | ~24-210 MB per video-hour | everything downstream | yes, archive to `$KEEP` |

Peak on `/scratch` is about 190 GB if MEVA is processed one date at a time. `/scratch` has no
per-user quota. Dropped: RWF-2000 (withdrawn) and the CosmicAstro X3D features (undocumented).

## Layout on the HPC (`configs/paths.env`)

Checked 2026-10-07: `/home` is only 10 GB per user (backup status unknown); `/scratch` has no
per-user quota but is not backed up and purges old files. See `docs/hpc_guide.md`.

```
/scratch/$USER/warning-signs-data/   = $DATA_ROOT (big, fast, purged)
  raw/          original videos (deletable once poses exist)
  features/     pre-extracted clip features
  poses/        pose_extract output (.npz)
  windows/      build_windows output (.pkl)
  private/      our footage + ExtrAnom   (chmod 700)
  runs/         checkpoints, logs, plots while training
  weights/      downloaded model weights
  .hf_cache/ .ultralytics/ .pip_cache/

/home/$USER/                          (10 GB)
  envs/warning-signs/      Python venv
  warning-signs/           this repo
  warning-signs-keep/      = $KEEP: final checkpoints, metrics, tarballs of poses/ and windows/
```

Each user's folders are private, so a team-shared folder has to come from the admins.

## Rules

1. Download directly on the HPC (`hpc/download_data.sh`). Nothing large passes through a laptop.
2. Filmed footage: phone → HPC `private/` the same day (via `scp`/`rsync`), then delete from the phone.
   Not Google Drive, not WhatsApp.
3. Shared Google Drive folder: slides, reports, result tables, figures only.
4. GitHub: code only (`.gitignore` blocks videos, arrays, checkpoints).
5. Backup of `private/` (optional): an encrypted external SSD kept by the team lead.
6. `/scratch` is purged (age not published yet; ask the admins). After each pose or training run,
   copy the small outputs to `$KEEP` in `/home`. `private/` sits on scratch for now because `/home`
   is too small; until the purge age is known, the encrypted SSD backup in rule 5 is not optional.
