# Method

The system looks for the public precursors of harassment (following, grabbing, surrounding,
snatching, chasing, kidnapping) in fixed CCTV footage. It is built so that the learned part sees
**skeletons only**, never faces or pixels, and so that a control room receives a fixed, small
number of false alarms per camera per day.

```
video ─► 1. detect + pose ─► 2. track + stitch ─► 3. windows + interaction graph ─► 4. graph network
                                                                                         │ skeleton score
                                                     operator ◄── 6. alarm line ◄── 5. VLM check (gated)
```

## 1. Detection and pose

- Model: YOLO11m-pose (Ultralytics 8.4.174), 17 COCO keypoints per person.
- Input size 1280 px, confidence 0.1. The detector bake-off (`results/2026-10-28_det_bakeoff`)
  showed 1280 px finds 76% of labelled people on BEHAVE against 61% at 960 px, at about 1.7x the
  GPU cost; larger pose models (yolo11x) and the newer yolo26m did not help.
- **Re-detection** of small or dark people (Review 4): clips where no pair of people could be
  formed are run again with contrast enhancement (CLAHE + gamma) and four overlapping tiles (each
  60% of the frame) at 960 px, merged by non-maximum suppression (IoU 0.6), confidence 0.1.
- Code: `src/warning_signs/pose_extract.py`, `scripts/bench_pose.py`, `scripts/detector_bakeoff.py`.

## 2. Tracking and stitching

- OC-SORT on CPU (BoxMOT), using low-confidence boxes, chosen in a tracker comparison on MOT17,
  MOT20 and BEHAVE (`results/2026-10-28_track_cmp`).
- **Stitching** joins broken tracks afterwards (gap up to a few seconds, position and size must
  agree). It cut identity switches by 30-40% at no GPU cost.
- Code: `src/warning_signs/tracking.py`, `scripts/track_poses.py`, `scripts/stitch_poses.py`.

## 3. Windows and the interaction graph

Each video is cut into sliding windows (4 s by default; 2, 8 and 16 s for the multi-scale model).
In each window:

- **Nodes** are the people in view (32 frames of 17 keypoints each, normalised by body height),
  and, since Review 4, **vehicles** (YOLO11m COCO detector + ByteTrack), so that a snatch from a
  motorbike becomes a person-vehicle edge.
- **Edges** join pairs that are close enough and visible together long enough. Review 4 relaxed
  these rules (minimum visible share 0.30 → 0.15, minimum co-visible share 0.25 → 0.10, radius
  4 → 6 body heights), because 170 of 793 ExtrAnom clips had no pair at all.
- **Edge features** (hand-crafted, `src/warning_signs/features.py`): distance, closing speed,
  heading alignment, follow lag, wrist-to-torso contact, encirclement, and `on_vehicle`.

## 4. Graph network

- **Person encoder**: an ST-GCN (`src/warning_signs/models/stgcn.py`) pre-trained on the 2D
  skeletons of NTU RGB+D 120 (cross-subject top-1 0.779 after 30 epochs; "follow other person"
  class 0.944), then fine-tuned at 0.1x the learning rate.
- **Interaction layers**: attention message passing between people (pure PyTorch,
  `src/warning_signs/models/interaction_gnn.py`), then a pair head $f_\theta(i,j)$ on each edge.
- **Window score** = the most suspicious pair (multiple-instance learning):

$$ s(w) = \max_{(i,j)\in \text{pairs}(w)} f_\theta(i,j) $$

- **Clip-level training** for datasets that only label whole clips (ExtrAnom): a clip is a bag of
  windows; Review 4 pools the top 25% of window scores instead of the single maximum and adds a
  ranking hinge loss (margin 1, weight 0.5) so that every incident clip scores above every normal
  clip in the batch.
- **Multi-scale**: models for 2, 4, 8 and 16 s windows are z-scored on validation and fused by
  the maximum ("max4").

## 5. Video-language check (VLM)

Windows whose skeleton score passes a **gate** $g$ (a percentile of validation normal windows) are
shown to a video-language model, which answers a yes/no question; we read $p_\text{yes}$, the
probability of the token "yes", in one forward pass (no text generation).

- Review 4: Qwen2.5-VL-7B, whole frame, 8 frames over 4 s, one combined question, gate = 90th
  percentile.
- VLM check version 2 (Nov 15-24, `scripts/vlm_check.py`): whole frame or a crop around the
  flagged pair, clip plans (4 s at 2 fps, 4 s at 4 fps, 16 s at 1 fps), five behaviour-specific
  questions plus the combined one (asked with one shared image pass via a cached prefix), and
  larger models (Qwen3.5-9B; Qwen3.6-27B-FP8 on a 48 GB slice). Lower gates (80th percentile) and
  a branch for lone, fast-moving people (no pair to score) are also tried.

Two ways to combine the scores:

$$ s_\text{gate}(w) = \begin{cases} p_\text{yes}(w) & s(w) \ge g \\ -1 & \text{otherwise} \end{cases}
\qquad
s_\text{sum}(w) = \frac{s(w)-\mu}{\sigma} + \log\frac{p_\text{yes}(w)}{1-p_\text{yes}(w)} \quad (s(w)\ge g) $$

where $\mu,\sigma$ are the mean and spread of skeleton scores on validation windows.

## 6. Alarm line

An alarm is raised when a window's score crosses a **line**. The line is set on long normal footage
(validation only) so that the number of alarms per camera-day stays within a chosen budget
(see `docs/evaluation.md`). Since VLM check version 2, the line must keep **every** validation
footage set (MEVA 12 Mar and IITB-Corridor) within the budget.

## What is deliberately not used

No face recognition, no identity re-identification across cameras, no emotion recognition and
no gender classification as a trigger. The VLM stage does see pixels, but only for the short
windows the skeleton stage has already flagged.
