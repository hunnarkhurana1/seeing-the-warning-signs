# Scripts

Every script is a command-line tool (`python scripts/<name>.py --help`). They add `src/` to the
import path themselves, so they run from the repository root without installing the package.
All methods write scores in one shared format (`src/warning_signs/evaluation.py`), so any score
file can go into `evaluate.py`, `combine_scores.py` or `budget_curve.py`.

## 1. Skeletons from video

| Script | Purpose |
|---|---|
| `bench_pose.py` | Pose-extraction speed on one GPU slice (sets the GPU budget) |
| `detector_bakeoff.py` | Which detector / input size finds the most labelled people, at what cost |
| `convert_poses.py` | CHAD / HuVAD released skeletons → our pose format (no GPU) |
| `detect_cache.py` | Detections + appearance vectors once per sequence, for tracker comparison |
| `track_poses.py` | Track IDs for untracked pose files on CPU (OC-SORT), then stitching |
| `stitch_poses.py` | Join broken tracks in existing pose files |
| `track_compare.py` | Replay trackers on cached detections, score against ground truth |
| `score_poses_gt.py` | Score tracked pose files against BEHAVE's hand-drawn boxes |
| `detect_vehicles.py` | Find and track vehicles, so they can join the interaction graph |
| `pose_quality.py` | Keypoint confidence, track lengths, jitter when no keypoint labels exist |
| `corrupt_poses.py` | Damage skeletons on purpose (lost joints, noise, broken tracks) |
| `inspect_poses.py` | Quick summary of pose files |

Pose extraction itself is `python -m warning_signs.pose_extract` (see `hpc/extract_pose.sbatch`).

## 2. Labels and windows

| Script | Purpose |
|---|---|
| `make_incidents.py` | Each dataset's labels → incident CSV (`video,start_s,end_s,behaviour`) |
| `iitb_labels.py` | IITB-Corridor anomalies → "no score" spans |
| `make_synthetic.py` | Synthetic precursor and look-alike scenes (tests, hard negatives) |
| `build_windows.py` | Pose files → window graph samples (pairing rules, vehicles, window length) |
| `mask_windows.py` | Mark windows outside the labelled stretch of a video as unknown |
| `density_exp.py` | Crowd level per video; isolated / crowded / mixed splits; the 3x3 table |
| `ntu_pairs.py` | Window samples from NTU RGB+D 120 two-person actions (pre-training) |
| `diagnose_pairs.py` | Why a clip has no pair to score |

## 3. Models

| Script | Purpose |
|---|---|
| `run_heuristic.py` | Rule-based baseline (d) |
| `train_stgcn.py` | Pre-train ST-GCN (or ST-GCN++) on NTU RGB+D 120 |
| `train_gnn.py` | Train the interaction GNN (encoders, clip bags, top-k pooling, ranking loss, hard negatives) |
| `score_gnn.py` | Score any window set with a trained GNN checkpoint |
| `multiscale_scores.py` | Fuse models trained on 2/4/8/16 s windows |
| `ensemble_scores.py` | Average several seeds (z-scored on validation) |
| `camera_normality.py` | Per-camera history of what is normal (kNN on pair features) |
| `train_mil.py` | Pixel baseline (a): MIL on UCF-Crime I3D features |

## 4. Video-language check

| Script | Purpose |
|---|---|
| `vlm_score.py` | Review 4 check: P(yes) of Qwen2.5-VL for windows (baseline (c) when run on all windows) |
| `vlm_targets.py` | Version 2: which windows to check (gate, lone-person branch), crop boxes and the ids of the flagged people |
| `vlm_check.py` | Version 2: views (whole frame, crop, red box on the flagged people) x clip plans x questions x model, one cached image pass for all questions |
| `vlm_mix.py` | Per-question score files → one score per window (a "recipe") |
| `vlm_select.py` | Stage A: choose view, clip plan, question and model on validation under a cost cap; `--baseline` keeps the current setting unless another catches clearly more |
| `combine_scores.py` | Skeleton + VLM → gate or summed score (and the lone-person branch); two questions joined by `--agree` |

## 5. Evaluation and tables

| Script | Purpose |
|---|---|
| `evaluate.py` | Recall at 0.1 / 1 / 5 / 14.4 false alarms per camera-day, CIs; `--compare` table |
| `budget_curve.py` | Recall at each budget; line set on validation footage (every set must hold); `--crowd` adds one line per crowd band |
| `crowd_counts.py` | People per frame of every window (for crowd bands) |
| `fix_ids.py` | Id lists without stalking, the two street folds, crowd-band shares per footage set |
| `fold_summary.py` | The two street folds side by side and combined |
| `eval_clips.py` | Clip AUC and share caught per class, and for isolated / crowded clips |
| `calibrate_cameras.py`, `calib_summary.py` | Per-camera alarm lines from each camera's earlier footage |
| `postfilter.py`, `filter_select.py` | Post-model false-alarm filters and their validation choice |
| `ablation_table.py` | Review 4 ablation table and the keep/drop rule |

## 6. Pictures

| Script | Purpose |
|---|---|
| `render_skeletons.py` | Stick-figure video with pair risk colours (no original pixels) |
| `render_overlay.py` | Keypoints drawn on real frames (stays on the HPC) |
| `render_examples.py` | Review stills with faces blurred (stays on the HPC, never in git) |
| `render_missed.py` | One sheet of blurred stills per missed incident, with why it was missed (HPC; never in git) |
| `missed_report.py` | Plain LaTeX report from those sheets |
