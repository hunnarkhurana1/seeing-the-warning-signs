# Evaluation protocol

## Headline metric: recall at a false-alarm budget

A control room can only act on a few alarms per camera per day. So the main number is not AUC but
**how many incidents are caught when the alarm line is set to allow a fixed number of false alarms
per camera-day** (the budget: 1, 5, 10 or 20).

With $F$ false alarms in $H$ hours of normal footage from one camera (or summed over cameras):

$$ \text{false alarms per camera-day} = \frac{24\,F}{H} $$

With zero alarms the rate is not zero but unknown: the one-sided 95% Poisson upper bound is

$$ \text{FA}_\text{upper} = \frac{3.0 \times 24}{H} $$

so 21 h of validation footage can only show that a rate is below about 3.4 per day. Rates below
that are extrapolated, never measured.

## Alarms (ActEV-style)

`src/warning_signs/metrics.py`:

- Consecutive windows above the line are merged into one alarm if they are less than 30 s apart.
- An alarm counts as a hit if it overlaps the incident widened by 2 s before and 10 s after,
  by at least 1 s (or half the incident if shorter); incidents and alarms are matched one-to-one.
  Every alarm that matches no incident is a false alarm.
- Labelled "no score" spans (for example anomalies in IITB-Corridor, unlabelled parts of BEHAVE)
  are ignored; a warm-up at the start of each video is ignored.

## Choosing things without peeking

- All thresholds, gates, recipes and pipelines are chosen on **validation** data only: ExtrAnom
  validation clips (49 incidents, 29 normal; 70 incidents once training clips with no pair are
  added for the lone-person branch), MEVA 2018-03-12 (21 h) and IITB-Corridor (about 4 h of
  normal footage).
- **Test** data is scored once per pipeline and only reported: ExtrAnom test (100 incidents,
  59 normal clips), MEVA 2018-03-13 (21.7 h), Snatch 1.0 (36 thefts, 6.8 h of normal footage).
- Selection rules are written before results are seen (for example: "the cheapest VLM setting
  within one incident of the best, and its full runs must fit in 7 GPU-hours"). Every place where a
  rule was changed after seeing validation results is listed in `docs/history.md`.
- Training runs use 3 seeds; tables give mean $\pm$ spread.

## Other measures

- **Clip AUC** for datasets of short clips with one label each (ExtrAnom): clip score = highest
  window score; reported per class and for isolated vs crowded clips (`scripts/eval_clips.py`).
- **Window AUC / AP** on CHAD (frame-level labels).
- **Look-alike flag rate**: how often couples, friends and people running for a bus are flagged
  (BEHAVE look-alike spans, synthetic look-alike scenes).
- Tracking: identity recall, people found, ID switches, IDs per person against hand-drawn boxes
  (`scripts/track_compare.py`, `scripts/score_poses_gt.py`).

## Caveats that apply to every number

- Our ExtrAnom copy has 793 of the paper's 1,001 clips and uses our own 70/10/20 split per class
  (seed 0); the authors' test list and frame-level times were not available. Published ExtrAnom
  AUCs are on a different split and probably frame-level, so they are not directly comparable.
- ExtrAnom clips are mixed web and phone video, not only fixed CCTV.
- MEVA is a US campus, not an Indian street; Snatch 1.0 and IITB-Corridor are Indian.
