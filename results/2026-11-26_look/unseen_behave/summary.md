**Long footage from one camera, alarm times checked** (lines set on our validation data for 30 false alarms per camera-day; nothing set on this footage). An event is caught when a window at or above the line lies on it (2 s before to 10 s after). False alarms are counted in the labelled part of the footage only: 19.6 of 49.0 minutes.

| system | fold | line | events caught | chasing | chasing + fighting | fighting | events sent to the checker | false alarms in the labelled footage | look-alike spans flagged | alerts not judged |
|---|---|---|---|---|---|---|---|---|---|---|
| new, chosen on validation (read2_g8) | A | 0.477 | 7/7 | 1/1 | 2/2 | 4/4 | 7/7 | 6 in 20 min = 18.4 per hour (441 per camera-day; 95% upper bound 869) | 11/82 | 13 |
| also (look_notord_g8) | A | 0.731 | 7/7 | 1/1 | 2/2 | 4/4 | 7/7 | 0 in 20 min = 0.0 per hour (0 per camera-day; 95% upper bound 220) | 0/82 | 6 |
| also (look_mean2_g8) | A | 0.608 | 7/7 | 1/1 | 2/2 | 4/4 | 7/7 | 1 in 20 min = 3.1 per hour (73 per camera-day; 95% upper bound 348) | 2/82 | 6 |
| new, chosen on validation (look_mean2_g8) | B | 0.335 | 7/7 | 1/1 | 2/2 | 4/4 | 7/7 | 4 in 20 min = 12.2 per hour (294 per camera-day; 95% upper bound 672) | 7/82 | 9 |
| also (read2_g8) | B | 0.513 | 7/7 | 1/1 | 2/2 | 4/4 | 7/7 | 6 in 20 min = 18.4 per hour (441 per camera-day; 95% upper bound 869) | 10/82 | 14 |
| also (look_notord_g8) | B | 0.500 | 7/7 | 1/1 | 2/2 | 4/4 | 7/7 | 4 in 20 min = 12.2 per hour (294 per camera-day; 95% upper bound 672) | 7/82 | 8 |

**Every event** (highest score of a window on the event; -1 = no window was sent to the checker, 0 = the quick look said no, so there was no second look):

| video | seconds | behaviour | new, chosen on validation (read2_g8), fold A (line 0.48) | also (look_notord_g8), fold A (line 0.73) | also (look_mean2_g8), fold A (line 0.61) | new, chosen on validation (look_mean2_g8), fold B (line 0.33) | also (read2_g8), fold B (line 0.51) | also (look_notord_g8), fold B (line 0.50) |
|---|---|---|---|---|---|---|---|---|
| behave_35450-47160 | 291.3-293.7 | chasing | 0.98 caught | 0.89 caught | 0.73 caught | 0.73 caught | 0.98 caught | 0.89 caught |
| behave_35450-47160 | 357.2-365 | chasing + fighting | 1.00 caught | 1.00 caught | 0.98 caught | 0.98 caught | 0.99 caught | 1.00 caught |
| behave_35450-47160 | 434.9-446.5 | chasing + fighting | 0.99 caught | 1.00 caught | 0.97 caught | 0.97 caught | 0.99 caught | 1.00 caught |
| behave_47300-58400 | 137.1-150 | fighting | 0.99 caught | 1.00 caught | 0.96 caught | 0.96 caught | 0.99 caught | 1.00 caught |
| behave_47300-58400 | 198.7-218.3 | fighting | 0.95 caught | 0.99 caught | 0.89 caught | 0.89 caught | 0.95 caught | 0.99 caught |
| behave_47300-58400 | 296.6-308.2 | fighting | 0.99 caught | 1.00 caught | 0.97 caught | 0.97 caught | 0.99 caught | 1.00 caught |
| behave_59800-66750 | 24.9-35.6 | fighting | 1.00 caught | 1.00 caught | 0.98 caught | 0.98 caught | 1.00 caught | 1.00 caught |

**new, chosen on validation (read2_g8), fold A: alerts that are not on an event**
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

**also (look_notord_g8), fold A: alerts that are not on an event**
- not judged, outside the labelled footage: behave_35450-47160 46-76 s, highest score 0.83
- not judged, outside the labelled footage: behave_47300-58400 374-412 s, highest score 0.87
- not judged, outside the labelled footage: behave_59800-66750 140-156 s, highest score 1.00
- not judged, outside the labelled footage: behave_67210-76800 20-46 s, highest score 1.00
- not judged, outside the labelled footage: behave_67210-76800 156-178 s, highest score 1.00
- not judged, outside the labelled footage: behave_67210-76800 232-236 s, highest score 0.73

**also (look_mean2_g8), fold A: alerts that are not on an event**
- false alarm: behave_1-11200 234-238 s, highest score 0.62 (labelled: split, walktogether)
- not judged, outside the labelled footage: behave_35450-47160 46-50 s, highest score 0.72
- not judged, outside the labelled footage: behave_47300-58400 408-412 s, highest score 0.79
- not judged, outside the labelled footage: behave_59800-66750 140-152 s, highest score 0.97
- not judged, outside the labelled footage: behave_67210-76800 20-46 s, highest score 0.98
- not judged, outside the labelled footage: behave_67210-76800 156-178 s, highest score 0.99
- not judged, outside the labelled footage: behave_67210-76800 232-236 s, highest score 0.61

**new, chosen on validation (look_mean2_g8), fold B: alerts that are not on an event**
- false alarm: behave_1-11200 234-238 s, highest score 0.62 (labelled: split, walktogether)
- false alarm: behave_11500-17450 66-70 s, highest score 0.35 (labelled: ingroup, split, walktogether)
- false alarm: behave_18000-23700 6-10 s, highest score 0.41 (labelled: walktogether)
- false alarm: behave_18000-23700 56-60 s, highest score 0.48 (labelled: walktogether)
- not judged, outside the labelled footage: behave_24300-35200 12-18 s, highest score 0.35
- not judged, outside the labelled footage: behave_24300-35200 228-238 s, highest score 0.52
- not judged, outside the labelled footage: behave_35450-47160 6-80 s, highest score 0.72
- not judged, outside the labelled footage: behave_47300-58400 10-14 s, highest score 0.34
- not judged, outside the labelled footage: behave_47300-58400 372-440 s, highest score 0.79
- not judged, outside the labelled footage: behave_59800-66750 140-156 s, highest score 0.97
- not judged, outside the labelled footage: behave_59800-66750 256-260 s, highest score 0.34
- not judged, outside the labelled footage: behave_67210-76800 20-88 s, highest score 0.98
- not judged, outside the labelled footage: behave_67210-76800 156-236 s, highest score 0.99

**also (read2_g8), fold B: alerts that are not on an event**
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

**also (look_notord_g8), fold B: alerts that are not on an event**
- false alarm: behave_1-11200 234-238 s, highest score 0.71 (labelled: split, walktogether)
- false alarm: behave_11500-17450 66-70 s, highest score 0.50 (labelled: ingroup, split, walktogether)
- false alarm: behave_18000-23700 6-16 s, highest score 0.59 (labelled: walktogether)
- false alarm: behave_18000-23700 56-60 s, highest score 0.62 (labelled: walktogether)
- not judged, outside the labelled footage: behave_24300-35200 230-234 s, highest score 0.59
- not judged, outside the labelled footage: behave_35450-47160 6-80 s, highest score 0.83
- not judged, outside the labelled footage: behave_47300-58400 66-70 s, highest score 0.50
- not judged, outside the labelled footage: behave_47300-58400 372-440 s, highest score 0.87
- not judged, outside the labelled footage: behave_59800-66750 140-156 s, highest score 1.00
- not judged, outside the labelled footage: behave_67210-76800 20-88 s, highest score 1.00
- not judged, outside the labelled footage: behave_67210-76800 156-184 s, highest score 1.00
- not judged, outside the labelled footage: behave_67210-76800 230-236 s, highest score 0.73
