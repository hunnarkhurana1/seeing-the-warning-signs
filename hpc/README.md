# HPC scripts (Slurm)

Written for the Plaksha HPC (Slurm partition `rtx`: 24 GB and 48 GB MIG slices of an RTX PRO 6000
Blackwell; compute nodes have no internet). They should work on any Slurm cluster after editing
the `#SBATCH` lines and `configs/paths.env`. See `docs/hpc_guide.md` for the cluster rules.

## General tools

| File | Purpose |
|---|---|
| `setup_env.sh` | One-time venv on top of `module load python` (torch from the module, pinned extras) |
| `download_data.sh` | Download datasets and model weights on the login node (`bash hpc/download_data.sh <name> ...`) |
| `hf_fetch.py` | Parallel ranged download of large Hugging Face models (24 connections) |
| `run.sbatch` | Run any command on one 24 GB GPU slice |
| `cpu.sbatch` | Run any command on CPUs only (not billed against GPU-hours) |
| `extract_pose.sbatch` | Pose extraction for a folder of videos, as an array of shards |

## Experiment drivers, in the order they were run

Each one is a record of exactly what ran for one round of results (see `docs/history.md`).

| File | Round | Results |
|---|---|---|
| `session1.sh`, `review1_chad.sh` | Review 1 (26 Oct): environment, CHAD, rules vs GNN | `results/2026-10-26_review1` |
| `session2.sh` | 27 Oct: pose jobs and downloads (BEHAVE, Bus Violence, Snatch, IITB, MEVA) | - |
| `pose_check.sh`, `overlays.sh` | 28 Oct: pose damage test, keypoint overlays | `results/2026-10-28_pose_check` |
| `track_setup.sh`, `track_cmp.sh` | 28 Oct: tracker comparison | `results/2026-10-28_track_cmp` |
| `stitch_chad.sh` | 28 Oct: stitching on CHAD | `results/2026-10-28_stitch_chad` |
| `det_bakeoff.sh` | 28 Oct: detector bake-off | `results/2026-10-28_det_bakeoff` |
| `october.sh` | 28-29 Oct: 1280 px poses, ST-GCN on NTU-120, VLM on BEHAVE and Snatch | `docs/history.md` section 2 |
| `review3.sh` | 12 Nov: ST-GCN encoder, crowds, ExtrAnom | `results/2026-11-12_review3` |
| `review4.sh` | 13-14 Nov: diagnosis, nine improvements, combined model, filters, curve | `results/2026-11-14_review4` |
| `vlm2.sh` | 15-24 Nov: VLM check version 2 (stages A and B, budget curve) | `results/2026-11-24_vlm2` |

Most drivers have modes (`submit`, `prep`, `smoke`, ...) and chain their jobs with Slurm
dependencies; read the header comment of each file before running it.
