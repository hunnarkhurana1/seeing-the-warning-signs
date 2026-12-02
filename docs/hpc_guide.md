# Working on the Plaksha HPC from a small laptop

Official guide: `plakshahpc-user-guide.pdf` (v1.0, 9 Aug 2026). The limits below were read from the
scheduler on 2026-10-07 and differ from the guide in places; where they differ, these are correct.

## The cluster

| Node | Partition | GPU request | What it is |
|---|---|---|---|
| cn03 | `rtx` (default) | `--gres=gpu:1g.24gb:1` | 4 slices of 24 GB |
| cn02 | `rtx` | `--gres=gpu:2g.48gb:1` | 2 slices of 48 GB |
| cn01 | `h200` | `--gres=gpu:h200:1` | 2 whole H200 cards. **Faculty and paid accounts only.** |

Each node has 128 CPU threads and 500 GB of memory. There is no `cpu` partition (the official guide's
example is wrong): CPU-only jobs go to `rtx` without `--gres`. If a job does not set them, the defaults
are 1 hour and 8 GB of memory per CPU.

## Our limits (course account, the default)

| Limit | Value |
|---|---|
| Time per job | 36 h (the official guide says 4 h) |
| GPUs in use at once | 1 |
| Jobs | 2 running, 10 queued |
| GPU budget | 30 GPU-hours a month on any slice size, reset monthly. Over-limit jobs are rejected at submit. |

- A 48 GB slice uses the budget at the same rate as a 24 GB slice. Take whichever is free.
- CPU and memory are not billed, so CPU-only jobs appear not to use the budget (confirm with the admins).
- Every teammate has their own account and budget. Never share accounts.
- Each account also has a `general` account (`--account=general --qos=general`): 12 h, 1 GPU,
  lowest priority, can be stopped and requeued by higher-priority jobs, and no GPU-minute cap is
  visible. Ask the admins before relying on it, and checkpoint often if you use it.
- Check usage: `sshare -l -u $USER` (GrpTRESMins shows the caps; the course cap is 1800 GPU-minutes).

## Storage

| Place | Size | Use for |
|---|---|---|
| `/home/$USER` | 10 GB (hard limit 11 GB), no file-count limit; backup status unknown | the venv (`~/envs/warning-signs`), code, `$KEEP` (final results) |
| `/scratch/$USER` (`$SCRATCH`) | no per-user quota (202 TB free); **not backed up, old files purged** | datasets, poses, caches, checkpoints (`$DATA_ROOT`) |

Layout: `configs/paths.env`. After each pose run, archive the small outputs into `$KEEP`, e.g.
`tar czf $KEEP/poses_snatch.tgz -C $POSES snatch`.

## Software

- `module load python` gives Python 3.13.5, torch 2.13.0 (CUDA 13.0) and numpy. It has no
  torchvision or OpenCV; `hpc/setup_env.sh` adds them to a venv without touching torch.
- Never `pip install torch`. Also available as modules: `conda/miniforge3`, `jupyter/shared`, `cmake`.
- No `tmux`; use `screen` for long login-node sessions (downloads). No `ffmpeg` on the system.
  `scrontab` is disabled.
- Internet: the login node reaches PyPI, Hugging Face and GitHub (`download.pytorch.org` does not).
  **Compute nodes have no internet** (DNS fails), so download data and weights on the login node
  first. Our job scripts set `HF_HUB_OFFLINE=1`.

## Known gotchas

- `np.save` / `.tofile()` of large arrays fails on `/scratch` with "N requested and 0 written".
  Use `np.savez_compressed` (what `pose_extract.py` uses; it writes through a zip stream), parquet or
  `torch.save`.
- Hugging Face caches store weights as links into `hub/blobs/`. To copy a model, copy the whole hub
  folder or use `cp -L`, or the copy breaks.
- The folder in `#SBATCH --output` must exist before you submit, or the job fails with no visible
  error. `setup_env.sh` creates `logs/`. Use `$HOME`, not `~`, in `export` lines of job scripts.
- Smoke-test on a tiny subset before submitting a long job.

## Daily use

1. **Connect:** `ssh <username>@<cluster-host>` (campus network; usernames look like `firstname.lastname.ug24`). Each teammate uses their own.
2. **Edit code on the cluster from your laptop:** VS Code → install "Remote - SSH" → *Connect to Host*
   → open `~/warning-signs`. Files stay on the cluster; your laptop only shows them.
3. **Code sync:** use git on the cluster (clone the private repo there). Commit small, push often.
4. **Never run heavy work on the login node** (anything over a minute or two). Submit jobs:
   - `sbatch hpc/run.sbatch <command>` for one-off GPU jobs
   - `sbatch --export=ALL,VIDEOS=...,OUT=... hpc/extract_pose.sbatch` for pose extraction
   - `squeue -u $USER` to see jobs, `scancel <id>` to stop, logs in `logs/`
   - `sacct -j <id> --format=JobID,State,Elapsed,MaxRSS` afterwards, to size the next request
   - Short interactive GPU session: `srun -p rtx --gres=gpu:1g.24gb:1 --cpus-per-task=4 --mem=16G --time=1:00:00 --pty bash`
5. **Look at results without downloading videos:** render stick-figure videos
   (`scripts/render_skeletons.py`) and copy just those small mp4s or plots to your laptop with
   `scp <username>@<cluster-host>:<path> .`
6. **Budget GPU time.** Pose extraction is the only heavy step; run it once per dataset and reuse
   the `.npz` files. Training the graph model takes minutes, not hours.

Still to ask the admins: the scratch purge age, whether `/home` is backed up, whether students may
use the `general` account for GPU jobs, and a shared team folder (each user's folders are private,
so teammates cannot read each other's data).
