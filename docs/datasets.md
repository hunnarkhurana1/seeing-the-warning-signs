# Datasets

Only existing public datasets are used (the course asks for no new datasets). Nothing is stored in
this repository: everything is downloaded straight onto the HPC by `hpc/download_data.sh`, and
footage of real people stays in a private folder there (`$PRIVATE`, `chmod 700`).

| Dataset | What it is | Size used | Role here |
|---|---|---|---|
| [ExtrAnom](https://arxiv.org/abs/2605.25806) | Indian women-centric anomaly clips (harassment, stalking, chain snatching, kidnapping, assassination, normal) | 793 clips, 3.2 h (normal 294 clips) | Main target: train / validation / test split 70/10/20 per class; test = 100 incidents + 59 normal clips. Obtained from the authors. |
| [CHAD](https://arxiv.org/abs/2212.09258) | Charlotte anomaly dataset, released skeletons with frame labels | 412 videos, 10.7 h, 189 incidents | First real training and test set (Review 1-3); crowded vs isolated experiment |
| [NTU RGB+D 120](https://arxiv.org/abs/1905.04757) | Action recognition, 2D HRNet skeletons (PYSKL release) | 1.24 GB pickle | Pre-training of the ST-GCN person encoder |
| [MEVA](https://arxiv.org/abs/2012.00914) | Fixed outdoor cameras, US campus | 2018-03-12 (21 h with people), 2018-03-13 (21.7 h) | Long normal footage: 12 Mar = validation, 13 Mar = test false alarms |
| [IITB-Corridor](https://arxiv.org/abs/1908.04321) | Indian campus corridor, single camera | 358 videos, 5.3 h (about 4 h normal; anomalies ignored) | Second validation footage for alarm lines (busy, Indian) |
| [Snatch 1.0](https://zenodo.org/records/10812645) | Crowdsourced Indian street CCTV: snatch clips + long normal videos | 36 theft clips, 6.8 h normal | Test: thefts caught and false alarms on a busy street |
| [BEHAVE](https://groups.inf.ed.ac.uk/vision/DATASETS/BEHAVEDATA/INTERACTIONS/) | Staged interactions (fights, chases, following) with hand-drawn boxes | 6 videos used | Tracker and pose checks; look-alike spans |
| [Bus Violence](https://zenodo.org/records/7044203) | Staged violence in a bus | 1.4 s clips | First pose test; VLM sanity check |
| [MOT17 / MOT20](https://motchallenge.net/) | Pedestrian tracking benchmarks | train sequences | Detector and tracker comparison |

Prepared in `hpc/download_data.sh` but not used in results so far: UCF-Crime (raw and I3D features,
for the pixel baseline), HuVAD, UBI-Fights, AIRTLab, CAVIAR, XD-Violence. RWF-2000 was withdrawn by
its authors.

## Notes per dataset

- **ExtrAnom**: clip-level labels only (no start and end times), so window-level precision is not
  measurable; mixed web and phone video (many portrait, 30/60 fps). 3 Kidnapping clips are AV1 and
  do not open in OpenCV. Crowd split: median 1.94 people per frame; "crowded" clips 3.7-4.6.
- **CHAD**: split 2 gives 200 train / 50 validation / 162 test videos (4.03 h, 74 incidents).
  "Crowded" in CHAD means only 2.55 vs 1.28 people per frame.
- **MEVA 2018-03-13**: 150 of 421 clips (12.3 h, all 15:00-18:00) contain nobody.
- **Snatch 1.0**: the authors confirmed the theft clips were not cut from the long videos, so the
  long videos are normal footage as they are; no camera information.
- **BEHAVE**: `markup.txt` covers only part of the footage, so it is scored only inside the
  labelled stretch of each video (some top "false alarms" were real, unlabelled fights).
- **IITB-Corridor**: the labelled anomalies of its test videos (145 spans, 1.3 h) become
  "no score" spans (`scripts/iitb_labels.py`), so they cannot count as false alarms.

## Skeleton quality on these datasets

Mean keypoint confidence 0.65-0.70 (people under 50 px: 0.31-0.57); 20-25% of keypoints are unsure
(confidence < 0.3); 33-43% of tracks are shorter than 1 s (Snatch worst, 5.6 people per frame).
People under 50 px are almost never found by any detector setting we tried.
