# Reproducing the pipeline

Everything heavy runs on a Slurm cluster; a laptop only holds the code. Commands are run from the
repository root on the cluster.

## 0. Environment and paths

```bash
bash hpc/setup_env.sh                 # once: venv on top of the cluster's Python + PyTorch module
source configs/paths.env              # $DATA_ROOT, $RAW, $POSES, $WINDOWS, $RUNS, $WEIGHTS, $PRIVATE
python tests/test_pipeline.py         # unit tests on synthetic scenes (torch/cv2 tests skip if missing)
```

## 1. Data and weights (login node, inside `screen`)

```bash
bash hpc/download_data.sh chad_meta behave snatch iitb_corridor meva ntu120 vlm
bash hpc/download_data.sh vlm2        # Qwen3.5-9B and Qwen3.6-27B-FP8 (about 50 GB)
```

ExtrAnom is shared by its authors on request; its download needs the folder id from them
(`EXTRANOM_DRIVE_ID=<id> bash hpc/download_data.sh extranom`).

## 2. Skeletons

```bash
# 1280 px poses, untracked, then CPU tracking + stitching
sbatch --export=ALL,VIDEOS=$PRIVATE/extranom,OUT=$POSES/untracked/extranom hpc/extract_pose.sbatch
sbatch hpc/cpu.sbatch python scripts/track_poses.py --poses $POSES/untracked/extranom --out $POSES/extranom_1280
# CHAD's released skeletons need no GPU
python scripts/convert_poses.py tecsar --annotations <CHAD_Meta>/annotations \
    --labels-dir <CHAD_Meta>/anomaly_labels --out $POSES/chad --prefix chad_ --fps 30
```

## 3. Windows, models, scores

```bash
python scripts/make_incidents.py ...                     # dataset labels -> incident CSV
python scripts/build_windows.py --poses $POSES/<set> --out $WINDOWS/<set> --prefix <set>_
sbatch hpc/run.sbatch python scripts/train_stgcn.py ...  # NTU-120 pre-training
sbatch hpc/run.sbatch python scripts/train_gnn.py --windows $WINDOWS/<set> --encoder stgcn \
    --stgcn-ckpt $RUNS/stgcn_ntu120/best.pt --save-scores --out $RUNS/<run>
python scripts/score_gnn.py --ckpt $RUNS/<run>/best.pt --windows $WINDOWS/<other set> --out <scores.pkl>
```

The exact arguments of every published run are in the experiment drivers (`hpc/review3.sh`,
`hpc/review4.sh`, `hpc/vlm2.sh`); for example `bash hpc/review4.sh submit` reruns the whole
Review 4 chain and `bash hpc/vlm2.sh submit` the VLM check version 2.

## 4. Evaluation

```bash
python scripts/evaluate.py --name <method> --scores <test scores> --labels <incident CSVs> \
    --val-scores <val scores> --out $RUNS/eval/<method>
python scripts/budget_curve.py --pipeline name=<folder> ... --val-footage meva0312 iitb=<ignore.csv> \
    --budgets 1 5 10 20 --out $RUNS/curve
```

## GPU cost (measured on a 24 GB slice)

| Step | Speed | Cost |
|---|---|---|
| Pose at 1280 px | 61-65 fps | 4.4-4.9 GPU-hours per million frames |
| ST-GCN pre-training, 30 epochs on NTU-120 | about 2 min per epoch | about 1 GPU-hour |
| GNN training (CHAD, ExtrAnom) | minutes per seed | well under 1 GPU-hour per setting |
| Qwen2.5-VL-7B, one question per 4 s window | 0.8-0.9 s | about 15-16 GB of GPU memory |
| Qwen3.5-9B, one question per 4 s window | 0.6-0.9 s | about 18 GB of GPU memory |
