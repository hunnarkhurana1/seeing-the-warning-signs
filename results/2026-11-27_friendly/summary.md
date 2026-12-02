**Trained scorer as on 26 Nov (read2_g8)**

| budget | fold | chosen on validation | ExtrAnom val caught | ExtrAnom test caught | test normals flagged | thefts caught | MEVA 13 Mar false alarms (per day) | street test half false alarms (hours, per day) |
|---|---|---|---|---|---|---|---|---|
| 10 | A | read2_g8 | 51/65 | 79/93 | 0/59 | 27/36 | 11 (12.1) | 0 (4.0 h, 0.0) |
| 10 | B | read2_g8 | 50/65 | 79/93 | 0/59 | 26/36 | 4 (4.4) | 0 (3.0 h, 0.0) |
| 10 | **both** | | | 79.0/93 (mean) | 0.0 (mean) | 26.5/36 (mean) | 8.3 per day (mean) | 0 in 7.0 h = 0.0 per day |
| 20 | A | read2_g8 | 52/65 | 81/93 | 0/59 | 28/36 | 13 (14.3) | 1 (4.0 h, 6.0) |
| 20 | B | read2_g8 | 51/65 | 81/93 | 0/59 | 28/36 | 8 (8.8) | 1 (3.0 h, 8.1) |
| 20 | **both** | | | 81.0/93 (mean) | 0.0 (mean) | 28.0/36 (mean) | 11.6 per day (mean) | 2 in 7.0 h = 6.9 per day |
| 30 | A | read2_g8 | 52/65 | 81/93 | 0/59 | 28/36 | 13 (14.3) | 2 (4.0 h, 11.9) |
| 30 | B | read2_g8 | 51/65 | 81/93 | 0/59 | 28/36 | 8 (8.8) | 1 (3.0 h, 8.1) |
| 30 | **both** | | | 81.0/93 (mean) | 0.0 (mean) | 28.0/36 (mean) | 11.6 per day (mean) | 3 in 7.0 h = 10.3 per day |

**Trained scorer + friendly negatives (read2f_g8)**

| budget | fold | chosen on validation | ExtrAnom val caught | ExtrAnom test caught | test normals flagged | thefts caught | MEVA 13 Mar false alarms (per day) | street test half false alarms (hours, per day) |
|---|---|---|---|---|---|---|---|---|
| 10 | A | read2f_g8 | 49/65 | 79/93 | 0/59 | 26/36 | 0 (0.0) | 0 (4.0 h, 0.0) |
| 10 | B | read2f_g8 | 50/65 | 79/93 | 0/59 | 26/36 | 1 (1.1) | 4 (3.0 h, 32.4) |
| 10 | **both** | | | 79.0/93 (mean) | 0.0 (mean) | 26.0/36 (mean) | 0.6 per day (mean) | 4 in 7.0 h = 13.7 per day |
| 20 | A | read2f_g8 | 49/65 | 79/93 | 0/59 | 26/36 | 0 (0.0) | 0 (4.0 h, 0.0) |
| 20 | B | read2f_g8 | 50/65 | 80/93 | 0/59 | 26/36 | 2 (2.2) | 5 (3.0 h, 40.4) |
| 20 | **both** | | | 79.5/93 (mean) | 0.0 (mean) | 26.0/36 (mean) | 1.1 per day (mean) | 5 in 7.0 h = 17.2 per day |
| 30 | A | read2f_g8 | 49/65 | 79/93 | 0/59 | 26/36 | 0 (0.0) | 0 (4.0 h, 0.0) |
| 30 | B | read2f_g8 | 51/65 | 80/93 | 0/59 | 26/36 | 2 (2.2) | 6 (3.0 h, 48.5) |
| 30 | **both** | | | 79.5/93 (mean) | 0.0 (mean) | 26.0/36 (mean) | 1.1 per day (mean) | 6 in 7.0 h = 20.6 per day |

**Chosen on validation by the usual rule, every pipeline competing**

| budget | fold | chosen on validation | ExtrAnom val caught | ExtrAnom test caught | test normals flagged | thefts caught | MEVA 13 Mar false alarms (per day) | street test half false alarms (hours, per day) |
|---|---|---|---|---|---|---|---|---|
| 10 | A | read2_g8 | 51/65 | 79/93 | 0/59 | 27/36 | 11 (12.1) | 0 (4.0 h, 0.0) |
| 10 | B | read2_g8 | 50/65 | 79/93 | 0/59 | 26/36 | 4 (4.4) | 0 (3.0 h, 0.0) |
| 10 | **both** | | | 79.0/93 (mean) | 0.0 (mean) | 26.5/36 (mean) | 8.3 per day (mean) | 0 in 7.0 h = 0.0 per day |
| 20 | A | read2_g8 | 52/65 | 81/93 | 0/59 | 28/36 | 13 (14.3) | 1 (4.0 h, 6.0) |
| 20 | B | read2_g8 | 51/65 | 81/93 | 0/59 | 28/36 | 8 (8.8) | 1 (3.0 h, 8.1) |
| 20 | **both** | | | 81.0/93 (mean) | 0.0 (mean) | 28.0/36 (mean) | 11.6 per day (mean) | 2 in 7.0 h = 6.9 per day |
| 30 | A | read2_g8 | 52/65 | 81/93 | 0/59 | 28/36 | 13 (14.3) | 2 (4.0 h, 11.9) |
| 30 | B | look_mean2_g8 | 52/65 | 83/93 | 2/59 | 28/36 | 21 (23.2) | 27 (3.0 h, 218.4) |
| 30 | **both** | | | 82.0/93 (mean) | 1.0 (mean) | 28.0/36 (mean) | 18.8 per day (mean) | 29 in 7.0 h = 99.6 per day |

**The rule fixed in advance** (read2f_g8 replaces read2_g8 only if it catches at most 2 fewer validation incidents at 30 per camera-day in both folds):
- fold A: validation incidents caught 52 -> 49 (lines 0.477 -> 0.678; eligible: True -> True)
- fold B: validation incidents caught 51 -> 51 (lines 0.513 -> 0.517; eligible: True -> True)
- outcome: read2f_g8 does NOT replace read2_g8

### Unseen set: ucf

**Unseen videos** (lines set on our validation data for 30 false alarms per camera-day; nothing set on these videos). caught = a window of the video reaches the line.

| system | fold | line | incident videos caught | Abuse | Assault | Fighting | Robbery | incident videos that reach the checker | normal videos flagged | false alarms on the normal videos |
|---|---|---|---|---|---|---|---|---|---|---|
| trained scorer (read2_g8) | A | 0.477 | 83/100 | 13/25 | 25/25 | 23/25 | 22/25 | 98/100 | 2/60 | 2 in 1.13 h = 1.8 per hour (42 per camera-day) |
| + friendly negatives (read2f_g8) | A | 0.678 | 69/100 | 11/25 | 21/25 | 20/25 | 17/25 | 98/100 | 1/60 | 1 in 1.13 h = 0.9 per hour (21 per camera-day) |
| trained scorer (read2_g8) | B | 0.513 | 83/100 | 13/25 | 25/25 | 23/25 | 22/25 | 98/100 | 2/60 | 2 in 1.13 h = 1.8 per hour (42 per camera-day) |
| + friendly negatives (read2f_g8) | B | 0.517 | 78/100 | 13/25 | 22/25 | 22/25 | 21/25 | 98/100 | 1/60 | 1 in 1.13 h = 0.9 per hour (21 per camera-day) |

Videos with no window at all (nobody tracked): 0 of 160.

### Unseen set: behave

**Long footage from one camera, alarm times checked** (lines set on our validation data for 30 false alarms per camera-day; nothing set on this footage). An event is caught when a window at or above the line lies on it (2 s before to 10 s after). False alarms are counted in the labelled part of the footage only: 19.6 of 49.0 minutes.

| system | fold | line | events caught | chasing | chasing + fighting | fighting | events sent to the checker | false alarms in the labelled footage | look-alike spans flagged | alerts not judged |
|---|---|---|---|---|---|---|---|---|---|---|
| trained scorer (read2_g8) | A | 0.477 | 7/7 | 1/1 | 2/2 | 4/4 | 7/7 | 6 in 20 min = 18.4 per hour (441 per camera-day; 95% upper bound 869) | 11/82 | 13 |
| + friendly negatives (read2f_g8) | A | 0.678 | 7/7 | 1/1 | 2/2 | 4/4 | 7/7 | 1 in 20 min = 3.1 per hour (73 per camera-day; 95% upper bound 348) | 2/82 | 8 |
| trained scorer (read2_g8) | B | 0.513 | 7/7 | 1/1 | 2/2 | 4/4 | 7/7 | 6 in 20 min = 18.4 per hour (441 per camera-day; 95% upper bound 869) | 10/82 | 14 |
| + friendly negatives (read2f_g8) | B | 0.517 | 7/7 | 1/1 | 2/2 | 4/4 | 7/7 | 3 in 20 min = 9.2 per hour (220 per camera-day; 95% upper bound 569) | 6/82 | 9 |

**Every event** (highest score of a window on the event; -1 = no window was sent to the checker, 0 = the quick look said no, so there was no second look):

| video | seconds | behaviour | trained scorer (read2_g8), fold A (line 0.48) | + friendly negatives (read2f_g8), fold A (line 0.68) | trained scorer (read2_g8), fold B (line 0.51) | + friendly negatives (read2f_g8), fold B (line 0.52) |
|---|---|---|---|---|---|---|
| behave_35450-47160 | 291.3-293.7 | chasing | 0.98 caught | 0.91 caught | 0.98 caught | 0.91 caught |
| behave_35450-47160 | 357.2-365 | chasing + fighting | 1.00 caught | 0.99 caught | 0.99 caught | 0.98 caught |
| behave_35450-47160 | 434.9-446.5 | chasing + fighting | 0.99 caught | 0.98 caught | 0.99 caught | 0.97 caught |
| behave_47300-58400 | 137.1-150 | fighting | 0.99 caught | 0.98 caught | 0.99 caught | 0.97 caught |
| behave_47300-58400 | 198.7-218.3 | fighting | 0.95 caught | 0.85 caught | 0.95 caught | 0.83 caught |
| behave_47300-58400 | 296.6-308.2 | fighting | 0.99 caught | 0.97 caught | 0.99 caught | 0.97 caught |
| behave_59800-66750 | 24.9-35.6 | fighting | 1.00 caught | 1.00 caught | 1.00 caught | 0.99 caught |

**trained scorer (read2_g8), fold A: alerts that are not on an event**
- false alarm: behave_1-11200 232-238 s, highest score 0.96 (labelled: ingroup, split, walktogether)
- false alarm: behave_1-11200 436-440 s, highest score 0.55 (labelled: split, walktogether)
- false alarm: behave_11500-17450 6-10 s, highest score 0.64 (labelled: walktogether)
- false alarm: behave_11500-17450 64-70 s, highest score 0.90 (labelled: ingroup, split, walktogether)
- false alarm: behave_18000-23700 4-18 s, highest score 0.84 (labelled: walktogether)
- false alarm: behave_18000-23700 52-62 s, highest score 0.89 (labelled: walktogether)
- not judged, outside the labelled footage: behave_18000-23700 184-226 s, highest score 0.91
- not judged, outside the labelled footage: behave_24300-35200 12-60 s, highest score 0.92
- not judged, outside the labelled footage: behave_24300-35200 96-106 s, highest score 0.82
- not judged, outside the labelled footage: behave_24300-35200 228-246 s, highest score 0.90
- not judged, outside the labelled footage: behave_24300-35200 316-324 s, highest score 0.87
- not judged, outside the labelled footage: behave_35450-47160 6-80 s, highest score 0.97
- not judged, outside the labelled footage: behave_47300-58400 0-14 s, highest score 0.70
- not judged, outside the labelled footage: behave_47300-58400 88-94 s, highest score 0.66
- not judged, outside the labelled footage: behave_47300-58400 370-444 s, highest score 0.98
- not judged, outside the labelled footage: behave_59800-66750 106-156 s, highest score 0.99
- not judged, outside the labelled footage: behave_59800-66750 256-262 s, highest score 0.78
- not judged, outside the labelled footage: behave_67210-76800 18-96 s, highest score 1.00
- not judged, outside the labelled footage: behave_67210-76800 156-248 s, highest score 1.00

**+ friendly negatives (read2f_g8), fold A: alerts that are not on an event**
- false alarm: behave_1-11200 234-238 s, highest score 0.83 (labelled: split, walktogether)
- not judged, outside the labelled footage: behave_24300-35200 14-18 s, highest score 0.70
- not judged, outside the labelled footage: behave_24300-35200 230-234 s, highest score 0.69
- not judged, outside the labelled footage: behave_35450-47160 8-76 s, highest score 0.89
- not judged, outside the labelled footage: behave_47300-58400 378-412 s, highest score 0.93
- not judged, outside the labelled footage: behave_59800-66750 140-152 s, highest score 0.98
- not judged, outside the labelled footage: behave_67210-76800 20-46 s, highest score 0.99
- not judged, outside the labelled footage: behave_67210-76800 156-184 s, highest score 0.99
- not judged, outside the labelled footage: behave_67210-76800 230-236 s, highest score 0.74

**trained scorer (read2_g8), fold B: alerts that are not on an event**
- false alarm: behave_1-11200 234-238 s, highest score 0.95 (labelled: split, walktogether)
- false alarm: behave_1-11200 436-440 s, highest score 0.52 (labelled: split, walktogether)
- false alarm: behave_11500-17450 6-10 s, highest score 0.60 (labelled: walktogether)
- false alarm: behave_11500-17450 66-70 s, highest score 0.90 (labelled: ingroup, split, walktogether)
- false alarm: behave_18000-23700 4-18 s, highest score 0.80 (labelled: walktogether)
- false alarm: behave_18000-23700 52-62 s, highest score 0.87 (labelled: walktogether)
- not judged, outside the labelled footage: behave_18000-23700 184-188 s, highest score 0.74
- not judged, outside the labelled footage: behave_18000-23700 220-226 s, highest score 0.90
- not judged, outside the labelled footage: behave_24300-35200 12-60 s, highest score 0.91
- not judged, outside the labelled footage: behave_24300-35200 96-104 s, highest score 0.78
- not judged, outside the labelled footage: behave_24300-35200 228-246 s, highest score 0.88
- not judged, outside the labelled footage: behave_24300-35200 316-324 s, highest score 0.83
- not judged, outside the labelled footage: behave_35450-47160 6-80 s, highest score 0.96
- not judged, outside the labelled footage: behave_47300-58400 0-14 s, highest score 0.71
- not judged, outside the labelled footage: behave_47300-58400 90-94 s, highest score 0.59
- not judged, outside the labelled footage: behave_47300-58400 370-444 s, highest score 0.98
- not judged, outside the labelled footage: behave_59800-66750 106-156 s, highest score 0.98
- not judged, outside the labelled footage: behave_59800-66750 256-262 s, highest score 0.72
- not judged, outside the labelled footage: behave_67210-76800 18-94 s, highest score 1.00
- not judged, outside the labelled footage: behave_67210-76800 156-246 s, highest score 1.00

**+ friendly negatives (read2f_g8), fold B: alerts that are not on an event**
- false alarm: behave_1-11200 234-238 s, highest score 0.81 (labelled: split, walktogether)
- false alarm: behave_11500-17450 66-70 s, highest score 0.59 (labelled: ingroup, split, walktogether)
- false alarm: behave_18000-23700 56-60 s, highest score 0.59 (labelled: walktogether)
- not judged, outside the labelled footage: behave_18000-23700 222-226 s, highest score 0.63
- not judged, outside the labelled footage: behave_24300-35200 12-18 s, highest score 0.69
- not judged, outside the labelled footage: behave_24300-35200 228-238 s, highest score 0.65
- not judged, outside the labelled footage: behave_35450-47160 8-78 s, highest score 0.86
- not judged, outside the labelled footage: behave_47300-58400 374-444 s, highest score 0.93
- not judged, outside the labelled footage: behave_59800-66750 140-156 s, highest score 0.97
- not judged, outside the labelled footage: behave_67210-76800 20-94 s, highest score 0.98
- not judged, outside the labelled footage: behave_67210-76800 156-184 s, highest score 1.00
- not judged, outside the labelled footage: behave_67210-76800 230-236 s, highest score 0.71

### Unseen set: friendly

**Unseen videos** (lines set on our validation data for 30 false alarms per camera-day; nothing set on these videos). caught = a window of the video reaches the line.

| system | fold | line | incident videos caught | AIRTLab staged fights | CAVIAR fights | incident videos that reach the checker | normal videos flagged | false alarms on the normal videos |
|---|---|---|---|---|---|---|---|---|
| trained scorer (read2_g8) | A | 0.477 | 4/234 | 1/230 | 3/4 | 113/234 | 3/69 | 3 in 0.18 h = 16.7 per hour (400 per camera-day) |
| + friendly negatives (read2f_g8) | A | 0.678 | 1/234 | 0/230 | 1/4 | 113/234 | 0/69 | 0 in 0.18 h = 0.0 per hour (0 per camera-day) |
| trained scorer (read2_g8) | B | 0.513 | 4/234 | 1/230 | 3/4 | 113/234 | 1/69 | 1 in 0.18 h = 5.6 per hour (133 per camera-day) |
| + friendly negatives (read2f_g8) | B | 0.517 | 2/234 | 0/230 | 2/4 | 113/234 | 0/69 | 0 in 0.18 h = 0.0 per hour (0 per camera-day) |

Videos with no window at all (nobody tracked): 0 of 303.

---

**Notes (27 Nov, 00:10; added by hand after the run)**

- Decided after test results were seen (BEHAVE, UCF-Crime, the ExtrAnom and street tests): disclose. The rule above was fixed in `hpc/vlm2.sh` (curve4-run) before any result with the friendly clips; it says read2f_g8 does not replace read2_g8 (fold A validation 52 -> 49), so the final scorer stays read2_g8.
- Few friendly training windows: only 9 of the 70 "fit" clips (29 windows) had a quick answer of 0.1 or more and a second look. The quick look already says no to most hugs and high fives (4 of 120 AIRTLab harmless clips got a second look), so the new scorer learnt mostly from CAVIAR meeting and walking scenes; its line rose (fold A 0.477 -> 0.678).
- AIRTLab staged fights are almost never caught (1 of 230 at read2_g8's lines). Recount on the login node from the answer files: 121 of the 230 clips (about 5 s each) have no window that passes the skeleton gate; 109 get a quick look, whose snatching question answers 0.15 at median (best window per clip; 76 at 0.1 or more, 1 at 0.5 or more). The windows count for the alarm only from a quick answer of 0.2, so almost all are dropped there, although the second look on the 76 asked clips says assault >= 0.5 on 53 and contact >= 0.5 on all 76, and P(ordinary) is 0.07 at median. The quick look's single snatching question is the weak spot for fights (as in the ExtrAnom misses of 25 Nov). AIRTLab is staged, indoor, short and 1080p; UCF-Crime's real fights were caught (23 of 25).
- GPU: skeletons 13 min and checker 18 min on Kartik's account (jobs 17563, 17574); retrain and tables on Hunnar's account, CPU (17569 prep, 17589 curve4).
