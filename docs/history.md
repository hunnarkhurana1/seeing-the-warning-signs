# How the project got here

Every iteration, what it changed, what it showed, and what was decided because of it. Result
tables live in `results/<date>_<name>/`. Dates are 2026.

## 0. Setup (late Sep - 21 Oct)

- Problem framing from NCRB and field studies: in 2020, 95.6% of rape accused were known to the
  victim, so street cameras cannot prevent most rapes; the target is the **public precursors**
  of harassment (following, grabbing, surrounding, snatching). Lucknow's AI cameras reportedly
  give about 90% false alerts, so the evaluation is built around a **false-alarm budget**.
- Starter kit built and tested on synthetic scenes only: pose extraction, interaction features,
  windows, rule baseline, GNN, MIL baseline, metrics (ActEV-style alarms), synthetic scenes with
  6 precursor and 9 look-alike types.
- The course asked for no new datasets, so own filming was dropped; all results use public data.

## 1. Review 1 (26 Oct): first real numbers on CHAD

`results/2026-10-26_review1`. CHAD's released skeletons, split 2 (162 test videos, 74 incidents).

| Method | Window AUC | AP | Recall at the validation line |
|---|---|---|---|
| Hand-written rules | 0.626 | 0.093 | 0 (whenever they fire: ≥654 false alarms per camera-day) |
| Interaction GNN (CHAD only, 15 epochs, CPU) | 0.789 | 0.479 | 0.23 (17/74) at 11.9 false alarms per camera-day |

Learned: the pair model can catch at most 70% of CHAD incidents, because the rest involve a single
person. Pose speed on a 24 GB slice: 82 fps at 960 px.

## 2. Better skeletons (26-29 Oct)

- **Damage test** (`results/2026-10-28_pose_check`): losing joints, missing detections or broken
  tracks cost little AUC; **position noise** is the danger: at 5% of body height the threshold
  misfires and false alarms jump from 12 to 250 per day. Our real jitter is about 10x smaller.
- **Detector bake-off** (`results/2026-10-28_det_bakeoff`): pose model at 1280 px finds 76/50/41%
  of labelled people (BEHAVE / MOT17 / MOT20) against 71/42/30% at 960 px; tiles and bigger models
  cost more for little gain; yolo26m was worse. Switched to 1280 px, confidence 0.1.
- **Tracker comparison** (`results/2026-10-28_track_cmp`): stitching cuts ID switches 30-40%
  everywhere; OC-SORT with low-confidence boxes finds the most people; appearance-based trackers
  gave no gain on low-resolution footage and halved speed. Switched to OC-SORT + stitching.
- **Stitching on CHAD** (`results/2026-10-28_stitch_chad`): AUC 0.789 → 0.799; every stitched
  seed beat every original seed, but seed noise is about the size of the gain.
- **ST-GCN pre-trained on NTU RGB+D 120**: top-1 0.779 (published ST-GCN joint model: 0.801 after
  80 epochs on 8 GPUs), two-person classes 0.847, "follow other person" 0.944.
- **VLM alone** (Qwen2.5-VL-7B, every 4 s window): BEHAVE AUC 0.959 inside labelled spans;
  Snatch 1.0 window AUC 0.869, but quiet following gets low P(yes) (0.25 on average).
- Pixel baseline blocked: the public UCF-Crime I3D features gave AUC 0.32 (train and test features
  do not share the abnormal direction).

## 3. Review 2 feedback (7-10 Nov)

The reviewer asked for (1) a dataset with a human baseline for detecting harassment, (2) the
pre-trained ST-GCN as the GNN's person encoder, (3) crowded against isolated places.
For (1), no public harassment video dataset reports human detection rates (searched 10 Nov);
the human baseline was later dropped by the team.

## 4. Review 3 runs (12 Nov): ST-GCN encoder, crowds, transfer to ExtrAnom

`results/2026-11-12_review3`. CHAD test, 3 seeds each:

| Encoder | Window AUC | AP |
|---|---|---|
| Small encoder (from Review 1) | 0.790 | 0.472 |
| ST-GCN, pre-trained + fine-tuned | **0.810** | **0.595** |
| ST-GCN, pre-trained, frozen | 0.789 | 0.459 |
| ST-GCN from scratch | 0.799 | 0.498 |

- Every pre-trained seed beat every small-encoder seed; pre-training gives most of the AP gain.
- **Crowded vs isolated** (train on isolated / crowded / mixed, same size): crowded scenes are
  detected well (CHAD 0.81-0.86, ExtrAnom 0.92-0.94), isolated scenes stay hard whatever the
  training (0.59-0.63). Training on crowded or mixed is as good or better everywhere.
- **Transfer**: trained on CHAD, never on ExtrAnom: ExtrAnom clip AUC 0.675. Trained on our
  ExtrAnom training split: 0.724 (63/100 caught at the 10% validation line, 5/59 normals flagged).
- **Thresholds do not transfer**: a CHAD-validation line gives 94-236 false alarms per camera-day
  on MEVA + Snatch. Per-camera lines bring this to about 52, still far above 1.

## 5. Review 4 (13-14 Nov): nine improvements, kept only if validation improves

`results/2026-11-14_review4`. Diagnosis first: 170 of 793 ExtrAnom clips had no pair to score
(115 because the second person was in view under 30% of the window). Each improvement was trained
with 3 seeds; the rule, fixed in advance, kept an item if its mean validation clip AUC beat the base.

| Item | Validation / test clip AUC |
|---|---|
| Base (Review 3 setting retrained) | 0.815 / 0.731 |
| Top-k pooling + ranking loss | 0.907 / 0.862 (kept) |
| Relaxed pairing rules | 0.889 / 0.818 (kept) |
| Vehicles as actors | 0.892 / 0.780 (kept) |
| Re-detection of small or dark people | 0.851 / 0.758 (kept) |
| 2/4/8/16 s windows fused | 0.829 / - (kept, narrowly) |
| NTU action prior | 0.813 / 0.715 |
| NTU two-person pre-training of the whole GNN | 0.807 / 0.719 |
| ST-GCN++ encoder | 0.807 / 0.725 |
| MEVA hard negatives | 0.791 / 0.713 (worse) |

Combined model on ExtrAnom test (159 clips): average clip AUC 0.735 → 0.852; with the VLM gate
0.878; summed score 0.880. Isolated clips 0.606 → 0.726 → 0.813 (with the VLM).

**False-alarm filters** (persistence, agreement across window lengths, pair-count correction,
VLM floor) did not cut false alarms on MEVA 12 Mar. The project then moved from one operating
point to the **budget curve** (section 6).

## 6. Recall at a false-alarm budget (14 Nov)

One line for all cameras per budget, set on MEVA 12 Mar; pipeline chosen per budget on ExtrAnom
validation (the summed score won at every budget); test reported once.

| Budget (per camera-day) | 1 | 5 | 10 | 20 |
|---|---|---|---|---|
| ExtrAnom test incidents caught (of 100) | 29 | 53 | 60 | 71 |
| Snatch thefts caught (of 36) | 8 | 17 | 20 | 24 |
| Measured on test footage (MEVA 13 Mar + Snatch, per day) | 1.7 | 14.3 | 25.3 | 58.9 |

- Skeleton-only lines hold from MEVA 12 Mar to 13 Mar (0-1.1 per day at budget 1) but explode on
  the busy Snatch street (245-504 per day). With the VLM the lines transfer: **the VLM check is
  what makes an alarm line hold on new footage** (research question 2).
- Lines overshoot their targets 2-3x on test, worst on Snatch.
- 19 of 100 test incidents never reach the VLM: 6 have no pair at all, 13 have a pair below the gate.
- Context: the best ActEV 2022 system had 37% recall at 144 false alarms per day.

## 7. VLM check version 2 (15 Nov, rerun 24 Nov)

Three changes, chosen on validation only: IITB-Corridor as second validation footage; lower gates
plus a lone-person branch; a better VLM (questions, crops, more frames, larger models).

- First run (15-16 Nov) stopped early: the shortcut that asks six questions with one image pass
  differed from a full pass by up to 0.031 in bfloat16 against a 0.03 tolerance, so every question
  got a full pass and the fixed cost rule stopped the chain.
- Rerun (24 Nov): tolerance per answer 0.1 and mean 0.03 over 5 windows; every single question
  became a candidate; lowest gate 80th percentile; cost cap 7 GPU-hours.

Stage A results (70 validation incidents; line = 98th percentile of 600 normal windows from MEVA
12 Mar and IITB):

| Setting | Caught | AUC | Validation normals flagged |
|---|---|---|---|
| Qwen2.5-VL-7B, whole frame, combined question (Review 4) | 43/70 | 0.799 | 2/29 |
| Qwen2.5-VL-7B, whole frame, "snatching" question | 51/70 | 0.838 | 4/29 |
| Qwen2.5-VL-7B, crop around the pair, "snatching" | 47/70 | 0.823 | 2/29 |
| Qwen2.5-VL-7B, highest of the five specific questions | 19/70 | 0.676 | 2/29 |
| Qwen2.5-VL-7B, 16 s clips, "snatching" (over the cost cap) | 55/70 | 0.828 | 3/29 |
| **Qwen3.5-9B, whole frame, "snatching" (chosen)** | **57/70** | **0.865** | **1/29** |
| Qwen3.6-27B-FP8 | did not run (FP8 kernel package missing) | | |

Stage B (24 Nov, 3.3 GPU-hours, 0.6 s per window, 18 GB): the chosen VLM checked every window
the pipelines may need on validation (MEVA 12 Mar 2,269, IITB 658, ExtrAnom validation) and then,
once, on test (ExtrAnom test 816, MEVA 13 Mar 3,459, Snatch 11,713). The budget curve then picked
one pipeline per budget on validation; lines must keep MEVA 12 Mar and IITB within the budget.
`_s` = with the lone-person branch; `g9`/`g8` = gate at the 90th/80th percentile.

| Budget per camera-day | 1 | 5 | 10 | 14.4 | 20 |
|---|---|---|---|---|---|
| Chosen on validation | new sum g9 | new gate g9 s | new sum g9 s | new sum g8 s | new sum g9 s |
| ExtrAnom test caught (of 100) | 36 | 61 | 71 | 79 | 79 |
| Review 4 sum, same budget | 29 | 53 | 60 | 68 | 71 |
| ExtrAnom test normals flagged (of 59) | 0 | 1 | 1 | 1 | 1 |
| Snatch thefts caught (of 36) | 21 | 23 | 26 | 28 | 29 |
| Review 4 sum, same budget | 8 | 17 | 20 | 23 | 24 |
| MEVA 13 Mar false alarms per day (21.7 h) | 2.2 | 14.3 | 25.4 | 34.2 | 50.8 |
| Review 4 sum, same budget | 2.2 | 11.0 | 17.7 | 24.3 | 35.3 |
| Snatch normal footage false alarms per day (6.8 h) | 177.5 | 397.5 | 535.9 | 567.9 | 301.7 |
| Review 4 sum, same budget | 0.0 | 24.8 | 49.7 | 78.1 | 134.9 |

What this shows:

- The new check catches more at every budget: +7 to +11 ExtrAnom test incidents, and Snatch
  thefts 21 vs 8 at budget 1 (+5 or +6 at the looser budgets). With the lower gate and the lone-person branch, up to 83/100 test incidents are
  caught (new sum g8 s at budget 20), above the Review 4 ceiling of 81 (incidents that reached the
  VLM at all).
- The lone-person branch adds up to 13 validation and up to 4 test incidents and no false alarms
  on any footage.
- Lines still transfer to MEVA 13 Mar (same campus, next day) with the usual 1.5-2.5x overshoot.
- **Lines do not transfer to the busy Indian street (Snatch normal footage).** At the budget-1
  line the new pipelines raise 50 false alarms in 6.8 h (177 per day), where Review 4's question
  raised none. The "snatching" question says yes far more often when bikes and pedestrians pass
  close to each other, and neither validation footage (a US campus and an Indian college
  corridor) contains such scenes, so the line cannot account for it. The Review 4 question with
  the 7B model stays the most specific on new footage.
- Run summary: `results/2026-11-24_vlm2/summary.md`; curve: `curve/curve.md`; per-source split:
  `curve/curve.json` (`test_meva`, `test_snatch`).

### 7b. Street footage in validation, and two questions that must agree (24 Nov evening)

Both changes were made **after the test results above were seen** (disclosed below). No GPU: every
score already existed (one CPU job, 8 s; `bash hpc/vlm2.sh street`).

1. Snatch's normal street videos were split by video: `snatch_s_1` ... `snatch_s_15` (14 videos,
   2.7 h; the lower half of the numbering, fixed before any per-video score was looked at) joined
   validation, so a line must now keep MEVA 12 Mar, IITB-Corridor **and** this street within the
   budget. The test keeps `snatch_s_16` ... `snatch_s_30` (15 videos, 3.8 h) and all 36 theft
   clips.
2. "Agree" pipelines: a flagged pair window counts only as much as the less confident of the two
   answers (the new "snatching" question and Review 4's general question), so an alarm needs both
   to say yes. Review 4's VLM only checked windows above the 90th-percentile gate, so agreement
   exists only there; lone-person windows keep the new question alone.

Test, street test half (4.0 h incl. theft clips) and MEVA 13 Mar; chosen on validation:

| Budget per camera-day | 1 | 5 | 10 | 14.4 | 20 |
|---|---|---|---|---|---|
| Chosen on validation | agree gate g9 s | agree gate g9 s | agree sum g9 s | agree sum g9 s | agree sum g9 s |
| ExtrAnom test caught (of 100) | 45 | 45 | 51 | 51 | 56 |
| ExtrAnom test normals flagged (of 59) | 0 | 0 | 0 | 0 | 0 |
| Snatch thefts caught (of 36) | 18 | 18 | 17 | 17 | 19 |
| MEVA 13 Mar false alarms per day | 4.4 | 4.4 | 5.5 | 5.5 | 5.5 |
| Street test half: false alarms (per day) | 4 (23.9) | 4 (23.9) | 4 (23.9) | 4 (23.9) | 5 (29.8) |

The same street test half under the two earlier settings:

| Budget per camera-day | 1 | 5 | 10 | 14.4 | 20 |
|---|---|---|---|---|---|
| Morning choice (new question alone, lines without the street): ExtrAnom / thefts | 36 / 21 | 61 / 23 | 71 / 26 | 79 / 28 | 79 / 29 |
| Morning choice: street false alarms (per day) | 33 (197) | 63 (376) | 73 (436) | 74 (442) | 52 (310) |
| Review 4 sum, lines with the street: ExtrAnom / thefts | 29 / 8 | 29 / 8 | 30 / 8 | 30 / 8 | 45 / 14 |
| Review 4 sum, lines with the street: street false alarms (per day) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 3 (17.9) |

What this shows:

- Agreement plus street validation cuts false alarms on the street test half from 33-74 to 4-5
  (8-18 times fewer), and no ExtrAnom normal clip is flagged at any budget.
- At the strict budgets (1 and 5) it catches 45/100 incidents (Review 4: 29; morning: 36) and
  18/36 thefts (Review 4: 8; morning: 21).
- Looser budgets now buy little: 2.7 h of street footage only allows 0 false alarms up to budget
  5 and 1 up to budget 20, so the street decides the line, budgets 1 and 5 get the same line, and
  recall at budget 20 is 56 instead of the morning's 79.
- Still not within budget on test: 4.4-5.5 per day on MEVA 13 Mar and 24-30 per day on the
  street test half. With 2.7 h of street validation, 0 false alarms only shows a rate below
  26 per day: a 1/day line on streets needs about 72 h of normal street footage.
- Agreement gives up the 80th-percentile gate (no Review 4 answers below the 90th), so fewer
  incidents can reach the alarm.
- Caveats: split by video, not by camera (Snatch has no camera information; the fifteen
  8.3-minute videos `snatch_s_4` ... `snatch_s_18` may be pieces of one recording, three of
  which sit in the test half); 15 IITB windows above the gate were never asked Review 4's
  question and count as "no" (this affects the Review 4 pipelines in the same way).
- Tables: `results/2026-11-24_vlm2/street/curve/curve.md` (lines with the street) and
  `street/curve_nostreet/curve.md` (lines without it, same test half).

### 7c. Target of 30 false alarms per camera-day, without following; three fixes (24 Nov night)

The team set the working target at **30 false alarms per camera-day** and left **following**
(ExtrAnom "stalking": 5 validation and 7 test clips) out of the evaluation, because no public
dataset has long clips or one scene filmed by several cameras. This leaves 65 validation and 93
test incidents. Both decisions came after the test results above were seen. One CPU job, 1.5 min,
no GPU (`bash hpc/vlm2.sh fixes`, job 16752). A local rerun from copied score files gave identical
one-line tables.

1. **Softer agreement**: the two answers joined by their mean, their geometric mean, or
   min(new, old + D) with D = 0.1/0.2/0.3, besides min (both must say yes). Lone-person branch on.
2. **Crowd bands**: people per frame of every window (`scripts/crowd_counts.py`: people with any
   keypoint, averaged over the window), median over the 2 minutes before a window, cut at 2 and
   4 people per frame (quiet, medium, busy). Every pipeline got a "+crowd" version with one line
   per band, each set on that band's validation footage (`budget_curve.py --crowd`).
3. **Street folds**: fold A has street videos 1-15 in validation (as in 7b), fold B has 16-30.
   Each fold chooses on its own validation data, and every street video is tested once.

Share of windows per crowd band (quiet / medium / busy): MEVA 0.86 / 0.05 / 0.09, IITB-Corridor
0.57 / 0.23 / 0.21, Snatch street 0.20 / 0.20 / 0.60, ExtrAnom 0.63 / 0.26 / 0.11. The street halves
differ: half A (videos 1-15) is busy throughout, while half B has 1.5 h quiet and 0.8 h medium.

**One line for all footage** (fixes 1 and 3), budget 30, chosen on validation:

| | Fold A | Fold B | Both folds |
|---|---|---|---|
| Chosen | agree gate g9 s (both must agree) | agree gate g9 s | |
| ExtrAnom test caught (of 93) | 55 | 52 | 53.5 (mean) |
| ExtrAnom normals flagged (of 59) | 0 | 0 | 0 |
| Snatch thefts caught (of 36) | 20 | 18 | 19 (mean) |
| MEVA 13 Mar false alarms per day | 8.8 | 6.6 | 7.7 (mean) |
| Street test half false alarms | 4 in 4.0 h | 3 in 3.0 h | 7 in 7.0 h = 24 per day |

**Crowd bands** (fix 2), budget 30, chosen on validation:

| | Fold A | Fold B | Both folds |
|---|---|---|---|
| Chosen | agree gate g9 s geo + crowd | agree sum g9 s + crowd | |
| ExtrAnom validation caught (of 65) | 49 (one line: 42) | 43 (one line: 39) | |
| ExtrAnom test caught (of 93) | 71 | 61 | 66 (mean) |
| Snatch thefts caught (of 36) | 27 | 18 | 22.5 (mean) |
| MEVA 13 Mar false alarms per day | 78.4 | 8.8 | 43.6 (mean) |
| Street test half false alarms | 21 in 4.0 h | 0 in 3.0 h | 21 in 7.0 h = 72 per day |

What this shows:

- **Fix 3**: the one-line result holds when the street halves are swapped: 52-55 of 93 caught,
  18-20 thefts, no normal clip flagged, and about 24 street and 8 campus false alarms per day,
  under the target of 30.
- **Fix 1**: on validation the softer rules tie with min or catch 1-4 fewer, so min stays chosen
  at budget 30. On test the geometric mean catches 2-3 more (58 and 55) and 1-2 more thefts, but
  in fold A it raised 6 street false alarms in 4 h (36 per day). This is not adopted: test
  differences of 2-3 clips are within noise.
- **Fix 2 fails on new footage.** Validation picks the crowd versions at every budget because they
  catch more there, but their lines do not hold on test:
  - In fold A the quiet-band line was set on MEVA 12 Mar alone (21 false alarms in 17.8 h, 28 per
    day). On MEVA 13 Mar the same line gave 81 per day.
  - In fold A no street footage in validation fell in the quiet or medium band, so those bands'
    lines came from the campus and the corridor. On the street test half they raised 20 of its
    21 false alarms (quiet 145 per day, medium 330 per day); the busy band held (16 per day).
  - Fold B, whose street validation half covers all three bands, held: 8.8 per day on the campus,
    0 on the street, 61 of 93 caught.
  - So people per frame alone does not describe how alarm-prone a scene is: quiet stretches of a
    street behave unlike a quiet campus. One day of campus footage per band is also too little to
    set a line near the budget (the 2-3 times overshoot seen since 14 Nov).
- **Best setup at 30 per day: unchanged.** One line, both questions must agree, lone-person branch
  (agree gate g9 s).
- Tables: `results/2026-11-24_vlm2/fixes/folds_one_line.md`, `folds_crowd.md`, `folds_all.md`,
  and per fold `fixes/foldA/curve.md`, `fixes/foldB/curve.md`.

## Decisions changed after seeing validation results (disclosed)

- 14 Nov: the selection rule for false-alarm filters ("lose at most 2 incidents") was replaced by
  the budget curve after stage-2 validation results were seen; the max4+persist test numbers had
  been looked at once before.
- 24 Nov: single questions were added as stage A candidates after the first stage A1 run showed
  the "snatching" question doing well.
- 24 Nov: the lowest gate (70th percentile) was dropped and the cost cap raised from 4.5 to 7
  GPU-hours, for budget reasons.
- 24 Nov evening, after the test results: half of Snatch's normal street videos moved from test
  to validation, and "agree" pipelines (both questions must say yes) were added as candidates.
- 24 Nov night, after the test results: the target became 30 false alarms per camera-day;
  following (stalking) was left out; softer agreement rules, crowd bands and a second street fold
  were added.

## Dropped along the way

Own filming (course rule), the human-rating baseline, crops for the VLM, "highest of several
questions", MEVA hard negatives, ST-GCN++, the pixel MIL baseline on public I3D features.
