# Results

Each folder holds the tables (Markdown) and job logs of one round of HPC runs, copied from
`$RUNS` on the cluster. Paths in the logs refer to the HPC layout in `configs/paths.env`. No
footage, poses or images are kept here. The story behind each folder is in `docs/history.md`.

| Folder | What it answers | Main tables |
|---|---|---|
| `2026-10-26_review1` | Rules vs interaction GNN on CHAD | `eval_review1/*/summary.json`, `ws-review1-5754.out` |
| `2026-10-28_det_bakeoff` | Which detector and input size find the most people, at what GPU cost | `results.md` |
| `2026-10-28_track_cmp` | Which tracker (and stitching) keeps identities best | `results.md` |
| `2026-10-28_stitch_chad` | Does stitching help the GNN on CHAD | `compare.md` |
| `2026-10-28_pose_check` | How pose errors carry into scores and false alarms; skeleton quality | `compare.md`, `quality.md` |
| `2026-11-12_review3` | ST-GCN encoder; crowded vs isolated; transfer to ExtrAnom; per-camera lines | `encoders.md`, `crowd_*.md`, `extranom_*.md`, `calibrated.md`, `transfer_false_alarms.md` |
| `2026-11-14_review4` | Diagnosis of missing pairs; nine improvements; combined model; filters; budget curve | `diagnose*.md`, `ablation.md`, `final.md`, `filters.md`, `curve.md` |
| `2026-11-16_review` | Two-page review summary (PDF and LaTeX source) | `review_summary.pdf` |
| `2026-11-24_vlm2` | VLM check version 2: views, clip plans, questions, models (stage A); full validation and test (stage B); budget curve with IITB-Corridor as second validation footage | `summary.md`, `select/A*/selection.md`, `curve/curve.md`, `curve_12mar/curve.md`; street validation and two-question agreement: `street/curve/curve.md`, `street/curve_nostreet/curve.md`; target 30 per day without following (softer agreement, crowd bands, two street folds): `fixes/folds_one_line.md`, `fixes/folds_crowd.md`, `fixes/fold*/curve.md` |
