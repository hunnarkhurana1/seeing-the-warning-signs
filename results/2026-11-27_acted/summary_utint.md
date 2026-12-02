**Long footage from one camera, alarm times checked** (lines set on our validation data for 30 false alarms per camera-day; nothing set on this footage). An event is caught when a window at or above the line lies on it (2 s before to 10 s after). False alarms are counted in the labelled part of the footage only: 10.3 of 22.7 minutes.

| system | fold | line | events caught | kicking | kicking + pushing | punching | pushing | pushing + kicking | events sent to the checker | false alarms in the labelled footage | look-alike spans flagged | alerts not judged |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| chosen on validation (read2_g8) | A | 0.477 | 20/68 | 6/20 | 0/1 | 5/22 | 9/24 | 0/1 | 42/68 | 0 in 10 min = 0.0 per hour (0 per camera-day; 95% upper bound 418) | 0/86 | 2 |
| also (look_notord_g8) | A | 0.731 | 15/68 | 3/20 | 0/1 | 4/22 | 8/24 | 0/1 | 42/68 | 0 in 10 min = 0.0 per hour (0 per camera-day; 95% upper bound 418) | 0/86 | 0 |
| also (look_mean2_g8) | A | 0.608 | 9/68 | 2/20 | 0/1 | 1/22 | 6/24 | 0/1 | 42/68 | 0 in 10 min = 0.0 per hour (0 per camera-day; 95% upper bound 418) | 0/86 | 1 |
| chosen on validation (look_mean2_g8) | B | 0.335 | 18/68 | 5/20 | 0/1 | 5/22 | 8/24 | 0/1 | 42/68 | 0 in 10 min = 0.0 per hour (0 per camera-day; 95% upper bound 418) | 0/86 | 2 |
| also (read2_g8) | B | 0.513 | 18/68 | 5/20 | 0/1 | 5/22 | 8/24 | 0/1 | 42/68 | 0 in 10 min = 0.0 per hour (0 per camera-day; 95% upper bound 418) | 0/86 | 2 |
| also (look_notord_g8) | B | 0.500 | 20/68 | 6/20 | 0/1 | 5/22 | 9/24 | 0/1 | 42/68 | 0 in 10 min = 0.0 per hour (0 per camera-day; 95% upper bound 418) | 0/86 | 1 |

**Every event** (highest score of a window on the event; -1 = no window was sent to the checker, 0 = the quick look said no, so there was no second look):

| video | seconds | behaviour | chosen on validation (read2_g8), fold A (line 0.48) | also (look_notord_g8), fold A (line 0.73) | also (look_mean2_g8), fold A (line 0.61) | chosen on validation (look_mean2_g8), fold B (line 0.33) | also (read2_g8), fold B (line 0.51) | also (look_notord_g8), fold B (line 0.50) |
|---|---|---|---|---|---|---|---|---|
| ut_ut_seq1 | 25.4-28 | punching | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq1 | 30.6-33.6 | kicking | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq1 | 53.1-55.8 | pushing | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq10 | 17-22.3 | punching | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq10 | 24.1-26 | pushing | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq10 | 28.7-37.6 | pushing + kicking | 0.08 missed | 0.22 missed | 0.09 missed | 0.09 missed | 0.06 missed | 0.22 missed |
| ut_ut_seq11 | 5.3-7.5 | punching | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq11 | 10.9-13 | kicking | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq11 | 14.5-16.3 | pushing | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq12 | 51.3-53.8 | pushing | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq12 | 68.8-69.6 | punching | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq12 | 75.9-77.3 | kicking | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq13 | 30.7-32.3 | punching | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq13 | 35.2-37 | kicking | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq13 | 54.5-56.3 | pushing | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq14 | 49.3-51.8 | pushing | 0.90 caught | 0.95 caught | 0.83 caught | 0.83 caught | 0.93 caught | 0.95 caught |
| ut_ut_seq14 | 58.6-60.8 | punching | 0.85 caught | 0.85 caught | 0.56 missed | 0.56 caught | 0.91 caught | 0.85 caught |
| ut_ut_seq14 | 62.7-64.2 | kicking | 0.88 caught | 0.85 caught | 0.62 caught | 0.62 caught | 0.89 caught | 0.85 caught |
| ut_ut_seq15 | 42-44 | punching | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq15 | 46-47.7 | kicking | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq15 | 60.5-62.8 | pushing | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq16 | 27-28.5 | punching | 0.36 missed | 0.47 missed | 0.22 missed | 0.22 missed | 0.37 missed | 0.47 missed |
| ut_ut_seq16 | 33.3-35.8 | kicking | 0.90 caught | 0.95 caught | 0.73 caught | 0.73 caught | 0.92 caught | 0.95 caught |
| ut_ut_seq16 | 45.3-48.2 | pushing | 0.90 caught | 0.95 caught | 0.73 caught | 0.73 caught | 0.92 caught | 0.95 caught |
| ut_ut_seq17 | 35.3-37.5 | pushing | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq17 | 45.3-47.2 | punching | 0.54 caught | 0.71 missed | 0.36 missed | 0.36 caught | 0.57 caught | 0.71 caught |
| ut_ut_seq17 | 50.5-53.7 | kicking | 0.54 caught | 0.71 missed | 0.36 missed | 0.36 caught | 0.57 caught | 0.71 caught |
| ut_ut_seq17 | 55.7-57.3 | kicking | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq18 | 7.3-9.5 | kicking | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq18 | 10.5-12.8 | punching | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq18 | 24-28.7 | pushing | 0.88 caught | 0.99 caught | 0.83 caught | 0.83 caught | 0.89 caught | 0.99 caught |
| ut_ut_seq18 | 31.2-33.2 | pushing | 0.63 caught | 0.88 caught | 0.55 missed | 0.55 caught | 0.69 caught | 0.88 caught |
| ut_ut_seq19 | 18.8-20.7 | punching | 0.71 caught | 0.93 caught | 0.67 caught | 0.67 caught | 0.70 caught | 0.93 caught |
| ut_ut_seq19 | 21.8-24.3 | pushing | 0.71 caught | 0.93 caught | 0.67 caught | 0.67 caught | 0.70 caught | 0.93 caught |
| ut_ut_seq19 | 25.8-28 | pushing | 0.71 caught | 0.93 caught | 0.67 caught | 0.67 caught | 0.70 caught | 0.93 caught |
| ut_ut_seq19 | 31-33.6 | kicking | 0.55 caught | 0.65 missed | 0.42 missed | 0.42 caught | 0.56 caught | 0.65 caught |
| ut_ut_seq2 | 14-16.4 | punching | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq2 | 21-23.3 | pushing | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq2 | 30.8-32.9 | kicking | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq20 | 27.4-29.7 | pushing | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq20 | 31.3-33.7 | pushing | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq20 | 42.3-44.2 | punching | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq20 | 46.3-47.8 | punching | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq20 | 50.2-52.2 | kicking | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq3 | 37.3-39.5 | punching | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq3 | 41.7-44 | kicking | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq3 | 53.9-57.7 | pushing | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq4 | 4.9-7.4 | punching | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq4 | 14.5-17.5 | kicking | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq4 | 28.7-31.3 | pushing | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq5 | 26.2-27.2 | punching | 0.59 caught | 0.88 caught | 0.38 missed | 0.38 caught | 0.57 caught | 0.88 caught |
| ut_ut_seq5 | 31.1-32.7 | kicking | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| ut_ut_seq5 | 48.4-50.9 | pushing | 0.91 caught | 0.98 caught | 0.83 caught | 0.83 caught | 0.92 caught | 0.98 caught |
| ut_ut_seq6 | 6.3-8.3 | kicking | 0.51 caught | 0.68 missed | 0.23 missed | 0.23 missed | 0.48 missed | 0.68 caught |
| ut_ut_seq6 | 10.8-13.9 | pushing | 0.51 caught | 0.68 missed | 0.23 missed | 0.23 missed | 0.48 missed | 0.68 caught |
| ut_ut_seq6 | 29.7-36.4 | pushing | 0.20 missed | 0.47 missed | 0.26 missed | 0.26 missed | 0.14 missed | 0.47 missed |
| ut_ut_seq7 | 31.2-33.8 | pushing | 0.75 caught | 0.83 caught | 0.41 missed | 0.41 caught | 0.78 caught | 0.83 caught |
| ut_ut_seq7 | 36.3-39 | punching | 0.75 caught | 0.83 caught | 0.41 missed | 0.41 caught | 0.78 caught | 0.83 caught |
| ut_ut_seq7 | 39.8-41.9 | kicking | 0.75 caught | 0.83 caught | 0.41 missed | 0.41 caught | 0.78 caught | 0.83 caught |
| ut_ut_seq8 | 41.9-44.1 | kicking | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq8 | 45.8-47.7 | punching | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq8 | 51.9-52.9 | punching | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq8 | 54.5-56.9 | pushing | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq9 | 87.2-91.3 | punching | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq9 | 95.8-100 | kicking + pushing | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq9 | 100-102 | kicking | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq9 | 103.6-106.4 | punching | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| ut_ut_seq9 | 106.7-112.2 | pushing | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |

**chosen on validation (read2_g8), fold A: alerts that are not on an event**
- not judged, outside the labelled footage: ut_ut_seq12 28-34 s, highest score 0.62
- not judged, outside the labelled footage: ut_ut_seq14 8-12 s, highest score 0.66

**also (look_notord_g8), fold A: alerts that are not on an event**
None.

**also (look_mean2_g8), fold A: alerts that are not on an event**
- not judged, outside the labelled footage: ut_ut_seq7 14-18 s, highest score 0.61

**chosen on validation (look_mean2_g8), fold B: alerts that are not on an event**
- not judged, outside the labelled footage: ut_ut_seq12 28-34 s, highest score 0.47
- not judged, outside the labelled footage: ut_ut_seq14 8-12 s, highest score 0.44

**also (read2_g8), fold B: alerts that are not on an event**
- not judged, outside the labelled footage: ut_ut_seq12 28-34 s, highest score 0.66
- not judged, outside the labelled footage: ut_ut_seq14 8-12 s, highest score 0.72

**also (look_notord_g8), fold B: alerts that are not on an event**
- not judged, outside the labelled footage: ut_ut_seq12 28-32 s, highest score 0.65
