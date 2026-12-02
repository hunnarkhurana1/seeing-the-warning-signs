Crowded against isolated places: {'iso': 3, 'crowd': 3, 'mixed': 3} seeds; mean ± spread (standard deviation) over seeds.
Test sets: iso 26 incidents in 2.07 h, crowd 48 incidents in 1.97 h, mixed 72 incidents in 3.94 h

**Window AUC** (rows: trained on; columns: tested on)

| trained on | tested on iso | tested on crowd | tested on mixed |
|---|---|---|---|
| iso | 0.620 ± 0.002 | 0.706 ± 0.012 | 0.724 ± 0.005 |
| crowd | 0.622 ± 0.005 | 0.832 ± 0.013 | 0.786 ± 0.008 |
| mixed | 0.622 ± 0.001 | 0.738 ± 0.019 | 0.737 ± 0.009 |

**Window AP** (rows: trained on; columns: tested on)

| trained on | tested on iso | tested on crowd | tested on mixed |
|---|---|---|---|
| iso | 0.106 ± 0.014 | 0.228 ± 0.015 | 0.189 ± 0.012 |
| crowd | 0.171 ± 0.010 | 0.517 ± 0.047 | 0.419 ± 0.036 |
| mixed | 0.159 ± 0.020 | 0.310 ± 0.027 | 0.257 ± 0.017 |

**Clip AUC (whole clips: incident clip or normal clip)** (rows: trained on; columns: tested on)

| trained on | tested on iso | tested on crowd | tested on mixed |
|---|---|---|---|
| iso | 0.561 ± 0.021 | 0.537 ± 0.005 | 0.568 ± 0.013 |
| crowd | 0.622 ± 0.032 | 0.741 ± 0.032 | 0.691 ± 0.030 |
| mixed | 0.613 ± 0.037 | 0.587 ± 0.028 | 0.613 ± 0.012 |

**Recall at the validation threshold for 5 false alarms per camera-day** (rows: trained on; columns: tested on)

| trained on | tested on iso | tested on crowd | tested on mixed |
|---|---|---|---|
| iso | 0.01 ± 0.02 (0.0 ± 0.0 FA/day) | 0.03 ± 0.01 (4.1 ± 5.8 FA/day) | 0.02 ± 0.01 (2.0 ± 2.9 FA/day) |
| crowd | 0.31 ± 0.05 (92.9 ± 16.4 FA/day) | 0.42 ± 0.05 (154.7 ± 25.1 FA/day) | 0.38 ± 0.04 (126.0 ± 20.7 FA/day) |
| mixed | 0.13 ± 0.05 (7.7 ± 10.9 FA/day) | 0.13 ± 0.05 (24.4 ± 34.5 FA/day) | 0.13 ± 0.05 (16.3 ± 23.0 FA/day) |

**Recall at the validation threshold for 14.4 false alarms per camera-day** (rows: trained on; columns: tested on)

| trained on | tested on iso | tested on crowd | tested on mixed |
|---|---|---|---|
| iso | 0.01 ± 0.02 (0.0 ± 0.0 FA/day) | 0.03 ± 0.01 (4.1 ± 5.8 FA/day) | 0.02 ± 0.01 (2.0 ± 2.9 FA/day) |
| crowd | 0.31 ± 0.05 (92.9 ± 16.4 FA/day) | 0.42 ± 0.05 (154.7 ± 25.1 FA/day) | 0.38 ± 0.04 (126.0 ± 20.7 FA/day) |
| mixed | 0.13 ± 0.05 (7.7 ± 10.9 FA/day) | 0.13 ± 0.05 (24.4 ± 34.5 FA/day) | 0.13 ± 0.05 (16.3 ± 23.0 FA/day) |

