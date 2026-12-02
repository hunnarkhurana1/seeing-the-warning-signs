**Long footage from one camera, alarm times checked** (lines set on our validation data for 30 false alarms per camera-day; nothing set on this footage). An event is caught when a window at or above the line lies on it (2 s before to 10 s after). False alarms are counted on the normal videos only: 358.2 of 613.0 minutes.

| system | fold | line | events caught | Abuse | Arrest | Arson | Assault | Burglary | Explosion | Fighting | RoadAccidents | Robbery | Shooting | Shoplifting | Stealing | Vandalism | events sent to the checker | false alarms in the labelled footage | look-alike spans flagged | alerts not judged |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| chosen on validation (read2_g8) | A | 0.477 | 76/155 | 0/2 | 3/5 | 3/10 | 4/4 | 3/14 | 8/22 | 5/5 | 9/23 | 5/5 | 20/25 | 9/25 | 4/7 | 3/8 | 134/155 | 23 in 358 min = 3.9 per hour (92 per camera-day; 95% upper bound 131) | 0/0 | 25 |
| also (look_notord_g8) | A | 0.731 | 92/155 | 0/2 | 5/5 | 5/10 | 4/4 | 5/14 | 10/22 | 5/5 | 11/23 | 5/5 | 21/25 | 12/25 | 4/7 | 5/8 | 134/155 | 25 in 358 min = 4.2 per hour (101 per camera-day; 95% upper bound 140) | 0/0 | 29 |
| also (look_mean2_g8) | A | 0.608 | 79/155 | 0/2 | 4/5 | 5/10 | 4/4 | 4/14 | 9/22 | 5/5 | 8/23 | 5/5 | 20/25 | 9/25 | 3/7 | 3/8 | 134/155 | 14 in 358 min = 2.3 per hour (56 per camera-day; 95% upper bound 88) | 0/0 | 27 |
| chosen on validation (look_mean2_g8) | B | 0.335 | 94/155 | 0/2 | 5/5 | 5/10 | 4/4 | 5/14 | 10/22 | 5/5 | 14/23 | 5/5 | 21/25 | 12/25 | 4/7 | 4/8 | 134/155 | 40 in 358 min = 6.7 per hour (161 per camera-day; 95% upper bound 209) | 0/0 | 32 |
| also (read2_g8) | B | 0.513 | 72/155 | 0/2 | 3/5 | 3/10 | 3/4 | 3/14 | 8/22 | 5/5 | 9/23 | 5/5 | 20/25 | 7/25 | 3/7 | 3/8 | 134/155 | 20 in 358 min = 3.4 per hour (80 per camera-day; 95% upper bound 117) | 0/0 | 22 |
| also (look_notord_g8) | B | 0.500 | 96/155 | 0/2 | 5/5 | 5/10 | 4/4 | 6/14 | 10/22 | 5/5 | 13/23 | 5/5 | 21/25 | 13/25 | 4/7 | 5/8 | 134/155 | 44 in 358 min = 7.4 per hour (177 per camera-day; 95% upper bound 227) | 0/0 | 38 |

**Every event** (highest score of a window on the event; -1 = no window was sent to the checker, 0 = the quick look said no, so there was no second look):

| video | seconds | behaviour | chosen on validation (read2_g8), fold A (line 0.48) | also (look_notord_g8), fold A (line 0.73) | also (look_mean2_g8), fold A (line 0.61) | chosen on validation (look_mean2_g8), fold B (line 0.33) | also (read2_g8), fold B (line 0.51) | also (look_notord_g8), fold B (line 0.50) |
|---|---|---|---|---|---|---|---|---|
| uct_Abuse028_x264 | 5.5-8 | Abuse | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Abuse030_x264 | 42.5-45.3 | Abuse | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Arrest001_x264 | 39.5-49.5 | Arrest | 0.97 caught | 1.00 caught | 0.98 caught | 0.98 caught | 0.96 caught | 1.00 caught |
| uct_Arrest007_x264 | 51-72 | Arrest | 0.07 missed | 0.87 caught | 0.41 missed | 0.41 caught | 0.04 missed | 0.87 caught |
| uct_Arrest024_x264 | 33.5-103.5 | Arrest | 0.39 missed | 1.00 caught | 0.87 caught | 0.87 caught | 0.33 missed | 1.00 caught |
| uct_Arrest030_x264 | 184.5-240 | Arrest | 0.91 caught | 1.00 caught | 0.97 caught | 0.97 caught | 0.90 caught | 1.00 caught |
| uct_Arrest039_x264 | 240.5-344.5 | Arrest | 0.89 caught | 1.00 caught | 0.95 caught | 0.95 caught | 0.86 caught | 1.00 caught |
| uct_Arson007_x264 | 75-190 | Arson | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Arson009_x264 | 7.3-10.5 | Arson | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Arson010_x264 | 29.5-41 | Arson | 0.88 caught | 0.98 caught | 0.92 caught | 0.92 caught | 0.88 caught | 0.98 caught |
| uct_Arson011_x264 | 5-14 | Arson | 0.38 missed | 0.99 caught | 0.81 caught | 0.81 caught | 0.39 missed | 0.99 caught |
| uct_Arson011_x264 | 22.7-42.2 | Arson | 0.38 missed | 0.99 caught | 0.81 caught | 0.81 caught | 0.39 missed | 0.99 caught |
| uct_Arson016_x264 | 33.3-59.9 | Arson | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Arson018_x264 | 9-20 | Arson | 0.82 caught | 0.96 caught | 0.87 caught | 0.87 caught | 0.78 caught | 0.96 caught |
| uct_Arson022_x264 | 116.7-133.3 | Arson | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_Arson035_x264 | 20-30 | Arson | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Arson041_x264 | 71-120.5 | Arson | 0.59 caught | 0.99 caught | 0.89 caught | 0.89 caught | 0.65 caught | 0.99 caught |
| uct_Assault006_x264 | 39.5-269.9 | Assault | 0.99 caught | 1.00 caught | 0.99 caught | 0.99 caught | 0.99 caught | 1.00 caught |
| uct_Assault010_x264 | 377.7-389.3 | Assault | 0.50 caught | 1.00 caught | 0.83 caught | 0.83 caught | 0.50 missed | 1.00 caught |
| uct_Assault010_x264 | 408.7-431 | Assault | 0.70 caught | 1.00 caught | 0.90 caught | 0.90 caught | 0.65 caught | 1.00 caught |
| uct_Assault011_x264 | 12.5-32 | Assault | 0.98 caught | 1.00 caught | 0.97 caught | 0.97 caught | 0.98 caught | 1.00 caught |
| uct_Burglary005_x264 | 157-168 | Burglary | 0.81 caught | 0.96 caught | 0.73 caught | 0.73 caught | 0.82 caught | 0.96 caught |
| uct_Burglary017_x264 | 5-20 | Burglary | 0.03 missed | 0.62 missed | 0.15 missed | 0.15 missed | 0.02 missed | 0.62 caught |
| uct_Burglary018_x264 | 24-35 | Burglary | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Burglary021_x264 | 2-6.7 | Burglary | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Burglary021_x264 | 28-44.7 | Burglary | 0.43 missed | 0.99 caught | 0.72 caught | 0.72 caught | 0.35 missed | 0.99 caught |
| uct_Burglary024_x264 | 2-41 | Burglary | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Burglary032_x264 | 43-123 | Burglary | 0.75 caught | 0.97 caught | 0.79 caught | 0.79 caught | 0.75 caught | 0.97 caught |
| uct_Burglary033_x264 | 2-11 | Burglary | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Burglary035_x264 | 0-58 | Burglary | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Burglary037_x264 | 8-60 | Burglary | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Burglary061_x264 | 140-190 | Burglary | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Burglary076_x264 | 53-143.3 | Burglary | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Burglary079_x264 | 258.3-357 | Burglary | 0.99 caught | 1.00 caught | 0.98 caught | 0.98 caught | 0.99 caught | 1.00 caught |
| uct_Burglary092_x264 | 8-14 | Burglary | 0.47 missed | 0.91 caught | 0.58 missed | 0.58 caught | 0.46 missed | 0.91 caught |
| uct_Explosion002_x264 | 50-70 | Explosion | 0.69 caught | 0.96 caught | 0.72 caught | 0.72 caught | 0.64 caught | 0.96 caught |
| uct_Explosion004_x264 | 2.5-7.5 | Explosion | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Explosion007_x264 | 53-76 | Explosion | 0.25 missed | 0.88 caught | 0.55 missed | 0.55 caught | 0.23 missed | 0.88 caught |
| uct_Explosion008_x264 | 33.5-41.5 | Explosion | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_Explosion010_x264 | 9.5-36 | Explosion | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_Explosion011_x264 | 26.5-31.5 | Explosion | 0.04 missed | 0.22 missed | 0.09 missed | 0.09 missed | 0.04 missed | 0.22 missed |
| uct_Explosion013_x264 | 84-99 | Explosion | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Explosion016_x264 | 6-15 | Explosion | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_Explosion017_x264 | 33-48 | Explosion | 0.69 caught | 0.99 caught | 0.87 caught | 0.87 caught | 0.65 caught | 0.99 caught |
| uct_Explosion020_x264 | 2-9 | Explosion | 0.94 caught | 1.00 caught | 0.98 caught | 0.98 caught | 0.92 caught | 1.00 caught |
| uct_Explosion021_x264 | 4.5-9 | Explosion | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Explosion022_x264 | 74.3-80.7 | Explosion | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_Explosion025_x264 | 8.7-14 | Explosion | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_Explosion027_x264 | 3.5-6 | Explosion | 0.87 caught | 0.98 caught | 0.84 caught | 0.84 caught | 0.84 caught | 0.98 caught |
| uct_Explosion028_x264 | 9.3-23.3 | Explosion | 0.76 caught | 0.91 caught | 0.71 caught | 0.71 caught | 0.78 caught | 0.91 caught |
| uct_Explosion029_x264 | 61-67.3 | Explosion | 0.32 missed | 0.92 caught | 0.64 caught | 0.64 caught | 0.40 missed | 0.92 caught |
| uct_Explosion033_x264 | 32.3-45 | Explosion | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Explosion033_x264 | 51.7-105.2 | Explosion | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_Explosion035_x264 | 8.3-11.7 | Explosion | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_Explosion036_x264 | 65-69 | Explosion | 0.87 caught | 0.99 caught | 0.88 caught | 0.88 caught | 0.86 caught | 0.99 caught |
| uct_Explosion039_x264 | 2-5 | Explosion | 0.87 caught | 0.99 caught | 0.84 caught | 0.84 caught | 0.80 caught | 0.99 caught |
| uct_Explosion043_x264 | 148.7-153.3 | Explosion | 0.80 caught | 0.99 caught | 0.89 caught | 0.89 caught | 0.79 caught | 0.99 caught |
| uct_Fighting003_x264 | 60.7-103.4 | Fighting | 0.97 caught | 1.00 caught | 0.98 caught | 0.98 caught | 0.97 caught | 1.00 caught |
| uct_Fighting018_x264 | 2.7-14 | Fighting | 0.83 caught | 1.00 caught | 0.95 caught | 0.95 caught | 0.84 caught | 1.00 caught |
| uct_Fighting033_x264 | 19-28 | Fighting | 0.86 caught | 1.00 caught | 0.97 caught | 0.97 caught | 0.84 caught | 1.00 caught |
| uct_Fighting042_x264 | 9.7-40 | Fighting | 0.98 caught | 1.00 caught | 0.98 caught | 0.98 caught | 0.98 caught | 1.00 caught |
| uct_Fighting047_x264 | 6.7-61 | Fighting | 0.94 caught | 1.00 caught | 0.97 caught | 0.97 caught | 0.90 caught | 1.00 caught |
| uct_RoadAccidents001_x264 | 7-10 | RoadAccidents | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_RoadAccidents002_x264 | 8-10 | RoadAccidents | 0.13 missed | 0.44 missed | 0.28 missed | 0.28 missed | 0.11 missed | 0.44 missed |
| uct_RoadAccidents004_x264 | 4.7-6.3 | RoadAccidents | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_RoadAccidents009_x264 | 7-8 | RoadAccidents | 0.89 caught | 0.98 caught | 0.91 caught | 0.91 caught | 0.87 caught | 0.98 caught |
| uct_RoadAccidents010_x264 | 7.7-9 | RoadAccidents | 0.40 missed | 0.88 caught | 0.45 missed | 0.45 caught | 0.35 missed | 0.88 caught |
| uct_RoadAccidents011_x264 | 8.7-10 | RoadAccidents | 0.43 missed | 0.68 missed | 0.36 missed | 0.36 caught | 0.42 missed | 0.68 caught |
| uct_RoadAccidents012_x264 | 8.3-13 | RoadAccidents | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_RoadAccidents016_x264 | 17.7-24 | RoadAccidents | 0.67 caught | 0.91 caught | 0.64 caught | 0.64 caught | 0.67 caught | 0.91 caught |
| uct_RoadAccidents017_x264 | 2-4.3 | RoadAccidents | 0.59 caught | 0.89 caught | 0.41 missed | 0.41 caught | 0.54 caught | 0.89 caught |
| uct_RoadAccidents019_x264 | 25-30 | RoadAccidents | 0.77 caught | 0.99 caught | 0.83 caught | 0.83 caught | 0.78 caught | 0.99 caught |
| uct_RoadAccidents020_x264 | 20.3-24.3 | RoadAccidents | 0.78 caught | 0.95 caught | 0.61 caught | 0.61 caught | 0.79 caught | 0.95 caught |
| uct_RoadAccidents021_x264 | 1-3 | RoadAccidents | 0.94 caught | 0.83 caught | 0.78 caught | 0.78 caught | 0.93 caught | 0.83 caught |
| uct_RoadAccidents022_x264 | 4-7.3 | RoadAccidents | 0.63 caught | 0.96 caught | 0.67 caught | 0.67 caught | 0.63 caught | 0.96 caught |
| uct_RoadAccidents121_x264 | 11-13 | RoadAccidents | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_RoadAccidents122_x264 | 10-12 | RoadAccidents | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_RoadAccidents123_x264 | 4.3-7 | RoadAccidents | 0.25 missed | 0.47 missed | 0.39 missed | 0.39 caught | 0.33 missed | 0.47 missed |
| uct_RoadAccidents124_x264 | 8.3-14 | RoadAccidents | 0.36 missed | 0.95 caught | 0.58 missed | 0.58 caught | 0.35 missed | 0.95 caught |
| uct_RoadAccidents125_x264 | 16.3-20 | RoadAccidents | 0.12 missed | 0.65 missed | 0.35 missed | 0.35 caught | 0.11 missed | 0.65 caught |
| uct_RoadAccidents127_x264 | 72-76.7 | RoadAccidents | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_RoadAccidents128_x264 | 3-6.7 | RoadAccidents | 0.80 caught | 0.99 caught | 0.84 caught | 0.84 caught | 0.75 caught | 0.99 caught |
| uct_RoadAccidents131_x264 | 6-8 | RoadAccidents | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_RoadAccidents132_x264 | 7.3-10.7 | RoadAccidents | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_RoadAccidents133_x264 | 9-15 | RoadAccidents | 0.75 caught | 0.98 caught | 0.77 caught | 0.77 caught | 0.81 caught | 0.98 caught |
| uct_Robbery048_x264 | 15-31 | Robbery | 0.95 caught | 1.00 caught | 0.95 caught | 0.95 caught | 0.96 caught | 1.00 caught |
| uct_Robbery050_x264 | 16.5-47 | Robbery | 0.94 caught | 0.97 caught | 0.90 caught | 0.90 caught | 0.94 caught | 0.97 caught |
| uct_Robbery102_x264 | 36-52 | Robbery | 1.00 caught | 1.00 caught | 0.99 caught | 0.99 caught | 1.00 caught | 1.00 caught |
| uct_Robbery106_x264 | 16-20 | Robbery | 0.82 caught | 0.92 caught | 0.73 caught | 0.73 caught | 0.84 caught | 0.92 caught |
| uct_Robbery137_x264 | 4.5-65 | Robbery | 0.75 caught | 1.00 caught | 0.92 caught | 0.92 caught | 0.75 caught | 1.00 caught |
| uct_Shooting002_x264 | 34-36.7 | Shooting | 0.81 caught | 0.99 caught | 0.94 caught | 0.94 caught | 0.71 caught | 0.99 caught |
| uct_Shooting004_x264 | 16.7-22 | Shooting | 0.85 caught | 1.00 caught | 0.90 caught | 0.90 caught | 0.82 caught | 1.00 caught |
| uct_Shooting007_x264 | 1.5-5.5 | Shooting | 0.66 caught | 0.95 caught | 0.72 caught | 0.72 caught | 0.63 caught | 0.95 caught |
| uct_Shooting008_x264 | 2.5-10.5 | Shooting | 0.98 caught | 1.00 caught | 0.98 caught | 0.98 caught | 0.98 caught | 1.00 caught |
| uct_Shooting010_x264 | 36.5-42 | Shooting | 0.99 caught | 1.00 caught | 0.98 caught | 0.98 caught | 1.00 caught | 1.00 caught |
| uct_Shooting011_x264 | 49.3-58.3 | Shooting | 0.71 caught | 1.00 caught | 0.93 caught | 0.93 caught | 0.70 caught | 1.00 caught |
| uct_Shooting013_x264 | 28.7-31.5 | Shooting | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Shooting015_x264 | 28.5-57.2 | Shooting | 0.62 caught | 0.98 caught | 0.80 caught | 0.80 caught | 0.60 caught | 0.98 caught |
| uct_Shooting018_x264 | 10.5-16 | Shooting | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_Shooting019_x264 | 34-48.5 | Shooting | 0.95 caught | 1.00 caught | 0.97 caught | 0.97 caught | 0.95 caught | 1.00 caught |
| uct_Shooting021_x264 | 16-21 | Shooting | 0.92 caught | 1.00 caught | 0.92 caught | 0.92 caught | 0.90 caught | 1.00 caught |
| uct_Shooting022_x264 | 95-110 | Shooting | 0.91 caught | 1.00 caught | 0.98 caught | 0.98 caught | 0.87 caught | 1.00 caught |
| uct_Shooting024_x264 | 24-43.5 | Shooting | 0.57 caught | 0.98 caught | 0.68 caught | 0.68 caught | 0.65 caught | 0.98 caught |
| uct_Shooting026_x264 | 6.5-20 | Shooting | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Shooting028_x264 | 9.5-18.5 | Shooting | 0.68 caught | 1.00 caught | 0.94 caught | 0.94 caught | 0.66 caught | 1.00 caught |
| uct_Shooting032_x264 | 266.5-273.5 | Shooting | 0.93 caught | 1.00 caught | 0.93 caught | 0.93 caught | 0.92 caught | 1.00 caught |
| uct_Shooting033_x264 | 56-66.7 | Shooting | 0.99 caught | 1.00 caught | 0.99 caught | 0.99 caught | 0.99 caught | 1.00 caught |
| uct_Shooting034_x264 | 32-35 | Shooting | 0.62 caught | 0.98 caught | 0.72 caught | 0.72 caught | 0.57 caught | 0.98 caught |
| uct_Shooting037_x264 | 4.7-8.7 | Shooting | 0.13 missed | 0.83 caught | 0.59 missed | 0.59 caught | 0.15 missed | 0.83 caught |
| uct_Shooting043_x264 | 31.5-41 | Shooting | 0.95 caught | 1.00 caught | 0.97 caught | 0.97 caught | 0.96 caught | 1.00 caught |
| uct_Shooting046_x264 | 133.5-141 | Shooting | 0.81 caught | 1.00 caught | 0.97 caught | 0.97 caught | 0.85 caught | 1.00 caught |
| uct_Shooting046_x264 | 158.7-169.6 | Shooting | 0.94 caught | 1.00 caught | 0.98 caught | 0.98 caught | 0.94 caught | 1.00 caught |
| uct_Shooting047_x264 | 72-130 | Shooting | 0.94 caught | 0.98 caught | 0.91 caught | 0.91 caught | 0.92 caught | 0.98 caught |
| uct_Shooting047_x264 | 162-220 | Shooting | 0.99 caught | 1.00 caught | 0.98 caught | 0.98 caught | 0.99 caught | 1.00 caught |
| uct_Shooting048_x264 | 47-57.7 | Shooting | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Shoplifting001_x264 | 51.7-66.7 | Shoplifting | 0.51 caught | 0.88 caught | 0.68 caught | 0.68 caught | 0.50 missed | 0.88 caught |
| uct_Shoplifting004_x264 | 73.3-163.3 | Shoplifting | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Shoplifting005_x264 | 24-31 | Shoplifting | 0.95 caught | 0.91 caught | 0.90 caught | 0.90 caught | 0.94 caught | 0.91 caught |
| uct_Shoplifting007_x264 | 18.3-25.3 | Shoplifting | 0.61 caught | 0.68 missed | 0.48 missed | 0.48 caught | 0.61 caught | 0.68 caught |
| uct_Shoplifting007_x264 | 154.3-164 | Shoplifting | 0.21 missed | 0.32 missed | 0.20 missed | 0.20 missed | 0.15 missed | 0.32 missed |
| uct_Shoplifting010_x264 | 25-30.7 | Shoplifting | 0.50 caught | 0.95 caught | 0.71 caught | 0.71 caught | 0.49 missed | 0.95 caught |
| uct_Shoplifting010_x264 | 51.7-65.7 | Shoplifting | 0.58 caught | 0.87 caught | 0.45 missed | 0.45 caught | 0.53 caught | 0.87 caught |
| uct_Shoplifting015_x264 | 67-72 | Shoplifting | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Shoplifting016_x264 | 21-24 | Shoplifting | 0.03 missed | 0.87 caught | 0.32 missed | 0.32 missed | 0.03 missed | 0.87 caught |
| uct_Shoplifting017_x264 | 12-14 | Shoplifting | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Shoplifting020_x264 | 78-82 | Shoplifting | 0.89 caught | 0.95 caught | 0.83 caught | 0.83 caught | 0.86 caught | 0.95 caught |
| uct_Shoplifting021_x264 | 69-74 | Shoplifting | 0.65 caught | 0.99 caught | 0.74 caught | 0.74 caught | 0.72 caught | 0.99 caught |
| uct_Shoplifting022_x264 | 9-14 | Shoplifting | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Shoplifting022_x264 | 48-52 | Shoplifting | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Shoplifting027_x264 | 36-38.7 | Shoplifting | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_Shoplifting027_x264 | 49-57 | Shoplifting | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Shoplifting028_x264 | 19-28 | Shoplifting | 0.21 missed | 0.87 caught | 0.52 missed | 0.52 caught | 0.25 missed | 0.87 caught |
| uct_Shoplifting029_x264 | 34-49 | Shoplifting | 0.75 caught | 0.83 caught | 0.78 caught | 0.78 caught | 0.74 caught | 0.83 caught |
| uct_Shoplifting031_x264 | 4-11 | Shoplifting | 0.64 caught | 0.95 caught | 0.82 caught | 0.82 caught | 0.67 caught | 0.95 caught |
| uct_Shoplifting033_x264 | 21-25 | Shoplifting | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_Shoplifting034_x264 | 245-249 | Shoplifting | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Shoplifting037_x264 | 38-40 | Shoplifting | 0.32 missed | 0.89 caught | 0.64 caught | 0.64 caught | 0.33 missed | 0.89 caught |
| uct_Shoplifting039_x264 | 73-78 | Shoplifting | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_Shoplifting044_x264 | 369-375 | Shoplifting | 0.43 missed | 0.87 caught | 0.71 caught | 0.71 caught | 0.49 missed | 0.87 caught |
| uct_Shoplifting049_x264 | 34-45 | Shoplifting | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_Stealing019_x264 | 91-93 | Stealing | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_Stealing019_x264 | 139-145 | Stealing | 0.51 caught | 0.99 caught | 0.77 caught | 0.77 caught | 0.45 missed | 0.99 caught |
| uct_Stealing036_x264 | 42-53 | Stealing | 0.67 caught | 0.76 caught | 0.50 missed | 0.50 caught | 0.64 caught | 0.76 caught |
| uct_Stealing058_x264 | 19-122 | Stealing | 0.91 caught | 1.00 caught | 0.98 caught | 0.98 caught | 0.88 caught | 1.00 caught |
| uct_Stealing062_x264 | 12-35 | Stealing | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Stealing079_x264 | 85-107 | Stealing | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed | -1.00 missed |
| uct_Stealing079_x264 | 117-150 | Stealing | 0.90 caught | 0.99 caught | 0.83 caught | 0.83 caught | 0.87 caught | 0.99 caught |
| uct_Vandalism007_x264 | 8-25 | Vandalism | 0.81 caught | 0.97 caught | 0.83 caught | 0.83 caught | 0.75 caught | 0.97 caught |
| uct_Vandalism015_x264 | 67-90 | Vandalism | 0.23 missed | 0.83 caught | 0.38 missed | 0.38 caught | 0.21 missed | 0.83 caught |
| uct_Vandalism017_x264 | 9-11 | Vandalism | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Vandalism017_x264 | 26-28 | Vandalism | 0.09 missed | 0.93 caught | 0.28 missed | 0.28 missed | 0.07 missed | 0.93 caught |
| uct_Vandalism028_x264 | 61-66 | Vandalism | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Vandalism028_x264 | 80-89 | Vandalism | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed | 0.00 missed |
| uct_Vandalism036_x264 | 18-26 | Vandalism | 0.97 caught | 1.00 caught | 0.94 caught | 0.94 caught | 0.96 caught | 1.00 caught |
| uct_Vandalism036_x264 | 33-36 | Vandalism | 0.88 caught | 0.88 caught | 0.62 caught | 0.62 caught | 0.86 caught | 0.88 caught |

**chosen on validation (read2_g8), fold A: alerts that are not on an event**
- false alarm: uct_Normal_Videos_168_x264 28-46 s, highest score 0.66 (no label at that time)
- false alarm: uct_Normal_Videos_175_x264 60-64 s, highest score 0.62 (no label at that time)
- false alarm: uct_Normal_Videos_175_x264 106-134 s, highest score 0.53 (no label at that time)
- false alarm: uct_Normal_Videos_210_x264 20-24 s, highest score 0.53 (no label at that time)
- false alarm: uct_Normal_Videos_576_x264 274-278 s, highest score 0.62 (no label at that time)
- false alarm: uct_Normal_Videos_606_x264 6-10 s, highest score 0.86 (no label at that time)
- false alarm: uct_Normal_Videos_782_x264 134-138 s, highest score 0.49 (no label at that time)
- false alarm: uct_Normal_Videos_877_x264 52-126 s, highest score 0.69 (no label at that time)
- false alarm: uct_Normal_Videos_877_x264 218-228 s, highest score 0.69 (no label at that time)
- false alarm: uct_Normal_Videos_877_x264 286-332 s, highest score 0.94 (no label at that time)
- false alarm: uct_Normal_Videos_884_x264 60-66 s, highest score 0.75 (no label at that time)
- false alarm: uct_Normal_Videos_884_x264 132-138 s, highest score 0.74 (no label at that time)
- false alarm: uct_Normal_Videos_896_x264 62-68 s, highest score 0.72 (no label at that time)
- false alarm: uct_Normal_Videos_899_x264 32-44 s, highest score 0.56 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 348-354 s, highest score 0.68 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 392-408 s, highest score 0.69 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 450-456 s, highest score 0.65 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 964-968 s, highest score 0.50 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1554-1574 s, highest score 0.72 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 318-324 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 1954-1960 s, highest score 0.88 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 3276-3280 s, highest score 0.70 (no label at that time)
- false alarm: uct_Normal_Videos_938_x264 122-132 s, highest score 0.57 (no label at that time)
- not judged, in an incident video, away from its labelled incident: uct_Arrest007_x264 0-4 s, highest score 0.93
- not judged, in an incident video, away from its labelled incident: uct_Arrest007_x264 90-98 s, highest score 0.61
- not judged, in an incident video, away from its labelled incident: uct_Arrest024_x264 10-16 s, highest score 0.63
- not judged, in an incident video, away from its labelled incident: uct_Arrest030_x264 46-66 s, highest score 0.63
- not judged, in an incident video, away from its labelled incident: uct_Arrest030_x264 282-288 s, highest score 0.72
- not judged, in an incident video, away from its labelled incident: uct_Arrest039_x264 380-386 s, highest score 0.56
- not judged, in an incident video, away from its labelled incident: uct_Burglary017_x264 62-66 s, highest score 0.56
- not judged, in an incident video, away from its labelled incident: uct_Burglary032_x264 190-196 s, highest score 0.80
- not judged, in an incident video, away from its labelled incident: uct_Burglary079_x264 444-450 s, highest score 0.92
- not judged, in an incident video, away from its labelled incident: uct_Explosion007_x264 0-4 s, highest score 0.63
- not judged, in an incident video, away from its labelled incident: uct_Explosion007_x264 178-282 s, highest score 0.66
- not judged, in an incident video, away from its labelled incident: uct_Explosion007_x264 320-324 s, highest score 0.53
- not judged, in an incident video, away from its labelled incident: uct_Explosion007_x264 436-460 s, highest score 0.51
- not judged, in an incident video, away from its labelled incident: uct_Explosion035_x264 42-94 s, highest score 0.66
- not judged, in an incident video, away from its labelled incident: uct_Explosion043_x264 50-90 s, highest score 0.63
- not judged, in an incident video, away from its labelled incident: uct_RoadAccidents121_x264 38-56 s, highest score 0.65
- not judged, in an incident video, away from its labelled incident: uct_Shooting010_x264 76-88 s, highest score 0.93
- not judged, in an incident video, away from its labelled incident: uct_Shooting019_x264 80-90 s, highest score 0.78
- not judged, in an incident video, away from its labelled incident: uct_Shooting024_x264 58-64 s, highest score 0.95
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 640-672 s, highest score 0.77
- not judged, in an incident video, away from its labelled incident: uct_Shooting046_x264 4-10 s, highest score 0.63
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting015_x264 12-18 s, highest score 0.76
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting028_x264 4-10 s, highest score 0.86
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting034_x264 76-84 s, highest score 0.81
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting049_x264 0-26 s, highest score 0.94

**also (look_notord_g8), fold A: alerts that are not on an event**
- false alarm: uct_Normal_Videos_019_x264 40-44 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_175_x264 60-64 s, highest score 0.78 (no label at that time)
- false alarm: uct_Normal_Videos_224_x264 52-58 s, highest score 0.88 (no label at that time)
- false alarm: uct_Normal_Videos_224_x264 190-194 s, highest score 0.91 (no label at that time)
- false alarm: uct_Normal_Videos_365_x264 170-174 s, highest score 0.87 (no label at that time)
- false alarm: uct_Normal_Videos_606_x264 6-10 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_874_x264 108-112 s, highest score 0.78 (no label at that time)
- false alarm: uct_Normal_Videos_877_x264 296-300 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_884_x264 34-94 s, highest score 0.98 (no label at that time)
- false alarm: uct_Normal_Videos_884_x264 126-166 s, highest score 1.00 (no label at that time)
- false alarm: uct_Normal_Videos_884_x264 264-280 s, highest score 0.78 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 216-224 s, highest score 0.91 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 344-456 s, highest score 1.00 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 692-710 s, highest score 0.85 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 748-766 s, highest score 0.92 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 928-932 s, highest score 0.92 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 964-1016 s, highest score 0.91 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1100-1106 s, highest score 0.93 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1204-1208 s, highest score 0.78 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1342-1346 s, highest score 0.80 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1392-1426 s, highest score 0.93 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1552-1574 s, highest score 0.97 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 3546-3550 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 318-322 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_938_x264 122-142 s, highest score 0.80 (no label at that time)
- not judged, in an incident video, away from its labelled incident: uct_Arrest007_x264 0-10 s, highest score 0.87
- not judged, in an incident video, away from its labelled incident: uct_Arrest030_x264 22-72 s, highest score 1.00
- not judged, in an incident video, away from its labelled incident: uct_Assault010_x264 26-30 s, highest score 0.73
- not judged, in an incident video, away from its labelled incident: uct_Assault010_x264 76-80 s, highest score 0.80
- not judged, in an incident video, away from its labelled incident: uct_Burglary005_x264 220-224 s, highest score 0.92
- not judged, in an incident video, away from its labelled incident: uct_Burglary017_x264 42-68 s, highest score 0.99
- not judged, in an incident video, away from its labelled incident: uct_Burglary032_x264 190-196 s, highest score 0.97
- not judged, in an incident video, away from its labelled incident: uct_Burglary032_x264 312-316 s, highest score 0.83
- not judged, in an incident video, away from its labelled incident: uct_Burglary076_x264 280-284 s, highest score 0.76
- not judged, in an incident video, away from its labelled incident: uct_Burglary079_x264 444-450 s, highest score 1.00
- not judged, in an incident video, away from its labelled incident: uct_Explosion007_x264 94-542 s, highest score 0.98
- not judged, in an incident video, away from its labelled incident: uct_Explosion029_x264 6-12 s, highest score 0.83
- not judged, in an incident video, away from its labelled incident: uct_Explosion035_x264 34-94 s, highest score 0.99
- not judged, in an incident video, away from its labelled incident: uct_RoadAccidents001_x264 28-32 s, highest score 0.89
- not judged, in an incident video, away from its labelled incident: uct_RoadAccidents121_x264 30-60 s, highest score 0.99
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 374-378 s, highest score 0.87
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 554-560 s, highest score 0.85
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 640-674 s, highest score 0.95
- not judged, in an incident video, away from its labelled incident: uct_Shooting046_x264 4-14 s, highest score 0.99
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting004_x264 48-52 s, highest score 0.73
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting004_x264 192-210 s, highest score 0.95
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting007_x264 36-40 s, highest score 0.85
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting020_x264 180-184 s, highest score 0.73
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting034_x264 76-84 s, highest score 0.89
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting044_x264 36-50 s, highest score 0.82
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting044_x264 118-126 s, highest score 0.78
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting044_x264 186-190 s, highest score 0.80
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting049_x264 0-26 s, highest score 0.99
- not judged, in an incident video, away from its labelled incident: uct_Stealing058_x264 134-138 s, highest score 0.93

**also (look_mean2_g8), fold A: alerts that are not on an event**
- false alarm: uct_Normal_Videos_365_x264 170-174 s, highest score 0.68 (no label at that time)
- false alarm: uct_Normal_Videos_606_x264 6-10 s, highest score 0.65 (no label at that time)
- false alarm: uct_Normal_Videos_877_x264 296-300 s, highest score 0.68 (no label at that time)
- false alarm: uct_Normal_Videos_884_x264 34-92 s, highest score 0.81 (no label at that time)
- false alarm: uct_Normal_Videos_884_x264 130-140 s, highest score 0.94 (no label at that time)
- false alarm: uct_Normal_Videos_896_x264 64-68 s, highest score 0.64 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 344-456 s, highest score 0.92 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 694-698 s, highest score 0.65 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 964-968 s, highest score 0.80 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1100-1104 s, highest score 0.65 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1392-1396 s, highest score 0.72 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1552-1574 s, highest score 0.87 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 318-324 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 1954-1958 s, highest score 0.67 (no label at that time)
- not judged, in an incident video, away from its labelled incident: uct_Arrest007_x264 0-8 s, highest score 0.87
- not judged, in an incident video, away from its labelled incident: uct_Arrest007_x264 90-98 s, highest score 0.84
- not judged, in an incident video, away from its labelled incident: uct_Arrest024_x264 10-18 s, highest score 0.83
- not judged, in an incident video, away from its labelled incident: uct_Arrest030_x264 24-66 s, highest score 0.94
- not judged, in an incident video, away from its labelled incident: uct_Burglary017_x264 42-68 s, highest score 0.84
- not judged, in an incident video, away from its labelled incident: uct_Burglary032_x264 190-196 s, highest score 0.80
- not judged, in an incident video, away from its labelled incident: uct_Burglary079_x264 444-450 s, highest score 0.91
- not judged, in an incident video, away from its labelled incident: uct_Explosion007_x264 0-16 s, highest score 0.79
- not judged, in an incident video, away from its labelled incident: uct_Explosion007_x264 156-354 s, highest score 0.86
- not judged, in an incident video, away from its labelled incident: uct_Explosion007_x264 386-542 s, highest score 0.79
- not judged, in an incident video, away from its labelled incident: uct_Explosion035_x264 40-94 s, highest score 0.88
- not judged, in an incident video, away from its labelled incident: uct_Explosion043_x264 50-54 s, highest score 0.64
- not judged, in an incident video, away from its labelled incident: uct_RoadAccidents121_x264 30-56 s, highest score 0.77
- not judged, in an incident video, away from its labelled incident: uct_Shooting010_x264 78-88 s, highest score 0.79
- not judged, in an incident video, away from its labelled incident: uct_Shooting018_x264 36-42 s, highest score 0.91
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 556-560 s, highest score 0.62
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 640-672 s, highest score 0.81
- not judged, in an incident video, away from its labelled incident: uct_Shooting046_x264 4-12 s, highest score 0.91
- not judged, in an incident video, away from its labelled incident: uct_Shooting047_x264 234-268 s, highest score 0.85
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting004_x264 192-196 s, highest score 0.69
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting007_x264 36-40 s, highest score 0.64
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting028_x264 4-10 s, highest score 0.83
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting034_x264 76-84 s, highest score 0.80
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting044_x264 118-122 s, highest score 0.61
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting049_x264 0-12 s, highest score 0.93
- not judged, in an incident video, away from its labelled incident: uct_Stealing036_x264 34-38 s, highest score 0.61
- not judged, in an incident video, away from its labelled incident: uct_Stealing058_x264 134-138 s, highest score 0.62

**chosen on validation (look_mean2_g8), fold B: alerts that are not on an event**
- false alarm: uct_Normal_Videos_019_x264 40-44 s, highest score 0.39 (no label at that time)
- false alarm: uct_Normal_Videos_051_x264 2-6 s, highest score 0.35 (no label at that time)
- false alarm: uct_Normal_Videos_063_x264 4-8 s, highest score 0.34 (no label at that time)
- false alarm: uct_Normal_Videos_175_x264 56-64 s, highest score 0.55 (no label at that time)
- false alarm: uct_Normal_Videos_175_x264 106-170 s, highest score 0.56 (no label at that time)
- false alarm: uct_Normal_Videos_175_x264 222-244 s, highest score 0.36 (no label at that time)
- false alarm: uct_Normal_Videos_224_x264 52-58 s, highest score 0.53 (no label at that time)
- false alarm: uct_Normal_Videos_224_x264 176-194 s, highest score 0.58 (no label at that time)
- false alarm: uct_Normal_Videos_365_x264 166-174 s, highest score 0.68 (no label at that time)
- false alarm: uct_Normal_Videos_365_x264 216-220 s, highest score 0.39 (no label at that time)
- false alarm: uct_Normal_Videos_606_x264 6-10 s, highest score 0.65 (no label at that time)
- false alarm: uct_Normal_Videos_782_x264 64-68 s, highest score 0.35 (no label at that time)
- false alarm: uct_Normal_Videos_783_x264 184-188 s, highest score 0.35 (no label at that time)
- false alarm: uct_Normal_Videos_874_x264 108-114 s, highest score 0.52 (no label at that time)
- false alarm: uct_Normal_Videos_877_x264 52-92 s, highest score 0.42 (no label at that time)
- false alarm: uct_Normal_Videos_877_x264 294-302 s, highest score 0.68 (no label at that time)
- false alarm: uct_Normal_Videos_884_x264 34-174 s, highest score 0.94 (no label at that time)
- false alarm: uct_Normal_Videos_884_x264 264-280 s, highest score 0.44 (no label at that time)
- false alarm: uct_Normal_Videos_896_x264 62-68 s, highest score 0.64 (no label at that time)
- false alarm: uct_Normal_Videos_899_x264 38-42 s, highest score 0.41 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 216-220 s, highest score 0.36 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 344-468 s, highest score 0.92 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 692-698 s, highest score 0.65 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 748-766 s, highest score 0.56 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 928-932 s, highest score 0.52 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 964-1016 s, highest score 0.80 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1100-1106 s, highest score 0.65 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1204-1212 s, highest score 0.41 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1392-1426 s, highest score 0.72 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1552-1574 s, highest score 0.87 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 3546-3550 s, highest score 0.53 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 318-324 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 724-730 s, highest score 0.44 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 1178-1182 s, highest score 0.36 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 1954-1960 s, highest score 0.67 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 2860-2890 s, highest score 0.42 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 3276-3280 s, highest score 0.55 (no label at that time)
- false alarm: uct_Normal_Videos_936_x264 18-22 s, highest score 0.36 (no label at that time)
- false alarm: uct_Normal_Videos_937_x264 18-22 s, highest score 0.36 (no label at that time)
- false alarm: uct_Normal_Videos_938_x264 122-142 s, highest score 0.53 (no label at that time)
- not judged, in an incident video, away from its labelled incident: uct_Arrest007_x264 0-10 s, highest score 0.87
- not judged, in an incident video, away from its labelled incident: uct_Arrest030_x264 22-72 s, highest score 0.94
- not judged, in an incident video, away from its labelled incident: uct_Arson007_x264 26-30 s, highest score 0.35
- not judged, in an incident video, away from its labelled incident: uct_Assault010_x264 26-30 s, highest score 0.47
- not judged, in an incident video, away from its labelled incident: uct_Assault010_x264 76-80 s, highest score 0.58
- not judged, in an incident video, away from its labelled incident: uct_Burglary005_x264 220-224 s, highest score 0.36
- not judged, in an incident video, away from its labelled incident: uct_Burglary017_x264 42-68 s, highest score 0.84
- not judged, in an incident video, away from its labelled incident: uct_Burglary032_x264 190-196 s, highest score 0.80
- not judged, in an incident video, away from its labelled incident: uct_Burglary076_x264 280-284 s, highest score 0.42
- not judged, in an incident video, away from its labelled incident: uct_Burglary079_x264 444-450 s, highest score 0.91
- not judged, in an incident video, away from its labelled incident: uct_Explosion007_x264 94-542 s, highest score 0.86
- not judged, in an incident video, away from its labelled incident: uct_Explosion029_x264 6-12 s, highest score 0.42
- not judged, in an incident video, away from its labelled incident: uct_Explosion035_x264 34-94 s, highest score 0.88
- not judged, in an incident video, away from its labelled incident: uct_RoadAccidents001_x264 28-32 s, highest score 0.45
- not judged, in an incident video, away from its labelled incident: uct_RoadAccidents121_x264 30-60 s, highest score 0.77
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 150-156 s, highest score 0.56
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 374-378 s, highest score 0.41
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 554-674 s, highest score 0.81
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 706-714 s, highest score 0.38
- not judged, in an incident video, away from its labelled incident: uct_Shooting046_x264 4-14 s, highest score 0.91
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting001_x264 120-136 s, highest score 0.36
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting004_x264 192-210 s, highest score 0.69
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting015_x264 14-18 s, highest score 0.36
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting017_x264 6-10 s, highest score 0.42
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting020_x264 178-184 s, highest score 0.48
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting034_x264 72-102 s, highest score 0.80
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting034_x264 218-238 s, highest score 0.55
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting034_x264 270-286 s, highest score 0.55
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting044_x264 96-136 s, highest score 0.61
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting044_x264 186-190 s, highest score 0.47
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting049_x264 0-26 s, highest score 0.93
- not judged, in an incident video, away from its labelled incident: uct_Stealing058_x264 134-138 s, highest score 0.62

**also (read2_g8), fold B: alerts that are not on an event**
- false alarm: uct_Normal_Videos_168_x264 28-46 s, highest score 0.65 (no label at that time)
- false alarm: uct_Normal_Videos_175_x264 60-64 s, highest score 0.54 (no label at that time)
- false alarm: uct_Normal_Videos_210_x264 20-24 s, highest score 0.58 (no label at that time)
- false alarm: uct_Normal_Videos_576_x264 274-278 s, highest score 0.63 (no label at that time)
- false alarm: uct_Normal_Videos_606_x264 6-10 s, highest score 0.88 (no label at that time)
- false alarm: uct_Normal_Videos_877_x264 52-92 s, highest score 0.67 (no label at that time)
- false alarm: uct_Normal_Videos_877_x264 220-228 s, highest score 0.59 (no label at that time)
- false alarm: uct_Normal_Videos_877_x264 294-332 s, highest score 0.93 (no label at that time)
- false alarm: uct_Normal_Videos_884_x264 60-66 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_884_x264 132-138 s, highest score 0.74 (no label at that time)
- false alarm: uct_Normal_Videos_896_x264 62-68 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 348-354 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 392-408 s, highest score 0.76 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 450-456 s, highest score 0.63 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 964-968 s, highest score 0.56 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1554-1574 s, highest score 0.76 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 318-324 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 1954-1960 s, highest score 0.85 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 3276-3280 s, highest score 0.68 (no label at that time)
- false alarm: uct_Normal_Videos_938_x264 122-132 s, highest score 0.57 (no label at that time)
- not judged, in an incident video, away from its labelled incident: uct_Arrest007_x264 0-4 s, highest score 0.94
- not judged, in an incident video, away from its labelled incident: uct_Arrest007_x264 92-98 s, highest score 0.60
- not judged, in an incident video, away from its labelled incident: uct_Arrest024_x264 10-14 s, highest score 0.57
- not judged, in an incident video, away from its labelled incident: uct_Arrest030_x264 46-64 s, highest score 0.64
- not judged, in an incident video, away from its labelled incident: uct_Arrest030_x264 284-288 s, highest score 0.72
- not judged, in an incident video, away from its labelled incident: uct_Burglary017_x264 62-66 s, highest score 0.54
- not judged, in an incident video, away from its labelled incident: uct_Burglary032_x264 190-196 s, highest score 0.77
- not judged, in an incident video, away from its labelled incident: uct_Burglary079_x264 444-450 s, highest score 0.89
- not judged, in an incident video, away from its labelled incident: uct_Explosion007_x264 0-4 s, highest score 0.56
- not judged, in an incident video, away from its labelled incident: uct_Explosion007_x264 264-282 s, highest score 0.59
- not judged, in an incident video, away from its labelled incident: uct_Explosion035_x264 42-94 s, highest score 0.62
- not judged, in an incident video, away from its labelled incident: uct_RoadAccidents121_x264 42-46 s, highest score 0.52
- not judged, in an incident video, away from its labelled incident: uct_Shooting010_x264 76-88 s, highest score 0.94
- not judged, in an incident video, away from its labelled incident: uct_Shooting019_x264 82-90 s, highest score 0.80
- not judged, in an incident video, away from its labelled incident: uct_Shooting024_x264 58-64 s, highest score 0.95
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 640-670 s, highest score 0.73
- not judged, in an incident video, away from its labelled incident: uct_Shooting046_x264 4-8 s, highest score 0.64
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting001_x264 10-48 s, highest score 0.70
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting015_x264 14-18 s, highest score 0.70
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting028_x264 4-10 s, highest score 0.88
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting034_x264 76-84 s, highest score 0.83
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting049_x264 0-24 s, highest score 0.92

**also (look_notord_g8), fold B: alerts that are not on an event**
- false alarm: uct_Normal_Videos_019_x264 38-44 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_019_x264 84-88 s, highest score 0.56 (no label at that time)
- false alarm: uct_Normal_Videos_051_x264 2-6 s, highest score 0.59 (no label at that time)
- false alarm: uct_Normal_Videos_056_x264 4-8 s, highest score 0.56 (no label at that time)
- false alarm: uct_Normal_Videos_175_x264 56-64 s, highest score 0.78 (no label at that time)
- false alarm: uct_Normal_Videos_175_x264 130-170 s, highest score 0.71 (no label at that time)
- false alarm: uct_Normal_Videos_175_x264 222-226 s, highest score 0.50 (no label at that time)
- false alarm: uct_Normal_Videos_224_x264 16-58 s, highest score 0.88 (no label at that time)
- false alarm: uct_Normal_Videos_224_x264 162-194 s, highest score 0.91 (no label at that time)
- false alarm: uct_Normal_Videos_246_x264 88-92 s, highest score 0.68 (no label at that time)
- false alarm: uct_Normal_Videos_365_x264 168-174 s, highest score 0.87 (no label at that time)
- false alarm: uct_Normal_Videos_365_x264 216-220 s, highest score 0.68 (no label at that time)
- false alarm: uct_Normal_Videos_606_x264 6-10 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_783_x264 16-20 s, highest score 0.56 (no label at that time)
- false alarm: uct_Normal_Videos_783_x264 132-136 s, highest score 0.50 (no label at that time)
- false alarm: uct_Normal_Videos_783_x264 184-188 s, highest score 0.53 (no label at that time)
- false alarm: uct_Normal_Videos_866_x264 4-8 s, highest score 0.53 (no label at that time)
- false alarm: uct_Normal_Videos_874_x264 32-36 s, highest score 0.53 (no label at that time)
- false alarm: uct_Normal_Videos_874_x264 108-134 s, highest score 0.78 (no label at that time)
- false alarm: uct_Normal_Videos_877_x264 52-92 s, highest score 0.62 (no label at that time)
- false alarm: uct_Normal_Videos_877_x264 296-302 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_884_x264 34-176 s, highest score 1.00 (no label at that time)
- false alarm: uct_Normal_Videos_884_x264 246-280 s, highest score 0.78 (no label at that time)
- false alarm: uct_Normal_Videos_896_x264 64-68 s, highest score 0.68 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 216-224 s, highest score 0.91 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 344-468 s, highest score 1.00 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 506-512 s, highest score 0.65 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 598-602 s, highest score 0.68 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 692-710 s, highest score 0.85 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 748-766 s, highest score 0.92 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 928-1020 s, highest score 0.92 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1100-1150 s, highest score 0.93 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1204-1212 s, highest score 0.78 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1342-1346 s, highest score 0.80 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1386-1426 s, highest score 0.93 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 1550-1574 s, highest score 0.97 (no label at that time)
- false alarm: uct_Normal_Videos_924_x264 3546-3550 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 318-324 s, highest score 0.73 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 724-728 s, highest score 0.59 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 1178-1182 s, highest score 0.62 (no label at that time)
- false alarm: uct_Normal_Videos_935_x264 1954-1958 s, highest score 0.65 (no label at that time)
- false alarm: uct_Normal_Videos_938_x264 52-56 s, highest score 0.50 (no label at that time)
- false alarm: uct_Normal_Videos_938_x264 120-142 s, highest score 0.80 (no label at that time)
- false alarm: uct_Normal_Videos_943_x264 4-10 s, highest score 0.50 (no label at that time)
- not judged, in an incident video, away from its labelled incident: uct_Arrest007_x264 0-10 s, highest score 0.87
- not judged, in an incident video, away from its labelled incident: uct_Arrest030_x264 22-72 s, highest score 1.00
- not judged, in an incident video, away from its labelled incident: uct_Arson007_x264 26-30 s, highest score 0.65
- not judged, in an incident video, away from its labelled incident: uct_Assault010_x264 14-30 s, highest score 0.73
- not judged, in an incident video, away from its labelled incident: uct_Assault010_x264 76-80 s, highest score 0.80
- not judged, in an incident video, away from its labelled incident: uct_Burglary005_x264 220-224 s, highest score 0.92
- not judged, in an incident video, away from its labelled incident: uct_Burglary032_x264 190-196 s, highest score 0.97
- not judged, in an incident video, away from its labelled incident: uct_Burglary032_x264 312-316 s, highest score 0.83
- not judged, in an incident video, away from its labelled incident: uct_Burglary076_x264 280-284 s, highest score 0.76
- not judged, in an incident video, away from its labelled incident: uct_Burglary079_x264 444-450 s, highest score 1.00
- not judged, in an incident video, away from its labelled incident: uct_Explosion007_x264 94-542 s, highest score 0.98
- not judged, in an incident video, away from its labelled incident: uct_Explosion029_x264 6-12 s, highest score 0.83
- not judged, in an incident video, away from its labelled incident: uct_Explosion035_x264 34-94 s, highest score 0.99
- not judged, in an incident video, away from its labelled incident: uct_RoadAccidents001_x264 28-32 s, highest score 0.89
- not judged, in an incident video, away from its labelled incident: uct_RoadAccidents002_x264 0-4 s, highest score 0.50
- not judged, in an incident video, away from its labelled incident: uct_RoadAccidents019_x264 0-4 s, highest score 0.53
- not judged, in an incident video, away from its labelled incident: uct_RoadAccidents121_x264 30-60 s, highest score 0.99
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 70-74 s, highest score 0.53
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 150-166 s, highest score 0.59
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 374-378 s, highest score 0.87
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 438-442 s, highest score 0.68
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 552-674 s, highest score 0.95
- not judged, in an incident video, away from its labelled incident: uct_Shooting032_x264 706-714 s, highest score 0.62
- not judged, in an incident video, away from its labelled incident: uct_Shooting046_x264 4-14 s, highest score 0.99
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting004_x264 48-52 s, highest score 0.73
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting004_x264 188-210 s, highest score 0.95
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting017_x264 4-10 s, highest score 0.59
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting020_x264 178-184 s, highest score 0.73
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting034_x264 72-84 s, highest score 0.89
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting034_x264 218-238 s, highest score 0.53
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting034_x264 272-286 s, highest score 0.68
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting044_x264 36-64 s, highest score 0.82
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting044_x264 96-146 s, highest score 0.78
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting044_x264 182-190 s, highest score 0.80
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting044_x264 416-420 s, highest score 0.53
- not judged, in an incident video, away from its labelled incident: uct_Shoplifting049_x264 0-26 s, highest score 0.99
- not judged, in an incident video, away from its labelled incident: uct_Stealing058_x264 134-138 s, highest score 0.93
- not judged, in an incident video, away from its labelled incident: uct_Stealing079_x264 56-60 s, highest score 0.62
