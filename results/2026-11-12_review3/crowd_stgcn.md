Crowded against isolated places: {'iso': 3, 'crowd': 3, 'mixed': 3} seeds; mean ± spread (standard deviation) over seeds.
Test sets: iso 26 incidents in 2.07 h, crowd 48 incidents in 1.97 h, mixed 72 incidents in 3.94 h

**Window AUC** (rows: trained on; columns: tested on)

| trained on | tested on iso | tested on crowd | tested on mixed |
|---|---|---|---|
| iso | 0.626 ± 0.001 | 0.814 ± 0.018 | 0.780 ± 0.009 |
| crowd | 0.628 ± 0.002 | 0.862 ± 0.008 | 0.803 ± 0.003 |
| mixed | 0.629 ± 0.002 | 0.843 ± 0.004 | 0.794 ± 0.002 |

**Window AP** (rows: trained on; columns: tested on)

| trained on | tested on iso | tested on crowd | tested on mixed |
|---|---|---|---|
| iso | 0.142 ± 0.023 | 0.473 ± 0.048 | 0.374 ± 0.040 |
| crowd | 0.224 ± 0.004 | 0.678 ± 0.015 | 0.560 ± 0.010 |
| mixed | 0.213 ± 0.015 | 0.579 ± 0.028 | 0.470 ± 0.025 |

**Clip AUC (whole clips: incident clip or normal clip)** (rows: trained on; columns: tested on)

| trained on | tested on iso | tested on crowd | tested on mixed |
|---|---|---|---|
| iso | 0.602 ± 0.024 | 0.661 ± 0.029 | 0.651 ± 0.022 |
| crowd | 0.703 ± 0.012 | 0.847 ± 0.013 | 0.789 ± 0.002 |
| mixed | 0.691 ± 0.013 | 0.787 ± 0.044 | 0.756 ± 0.023 |

**Recall at the validation threshold for 5 false alarms per camera-day** (rows: trained on; columns: tested on)

| trained on | tested on iso | tested on crowd | tested on mixed |
|---|---|---|---|
| iso | 0.13 ± 0.05 (15.5 ± 14.5 FA/day) | 0.19 ± 0.03 (32.6 ± 15.2 FA/day) | 0.17 ± 0.01 (24.4 ± 13.2 FA/day) |
| crowd | 0.24 ± 0.05 (7.7 ± 5.5 FA/day) | 0.32 ± 0.08 (24.4 ± 26.4 FA/day) | 0.30 ± 0.07 (16.3 ± 15.2 FA/day) |
| mixed | 0.32 ± 0.04 (38.7 ± 23.8 FA/day) | 0.38 ± 0.03 (48.9 ± 10.0 FA/day) | 0.37 ± 0.02 (44.7 ± 11.5 FA/day) |

**Recall at the validation threshold for 14.4 false alarms per camera-day** (rows: trained on; columns: tested on)

| trained on | tested on iso | tested on crowd | tested on mixed |
|---|---|---|---|
| iso | 0.13 ± 0.05 (15.5 ± 14.5 FA/day) | 0.19 ± 0.03 (32.6 ± 15.2 FA/day) | 0.17 ± 0.01 (24.4 ± 13.2 FA/day) |
| crowd | 0.24 ± 0.05 (7.7 ± 5.5 FA/day) | 0.32 ± 0.08 (24.4 ± 26.4 FA/day) | 0.30 ± 0.07 (16.3 ± 15.2 FA/day) |
| mixed | 0.32 ± 0.04 (38.7 ± 23.8 FA/day) | 0.38 ± 0.03 (48.9 ± 10.0 FA/day) | 0.37 ± 0.02 (44.7 ± 11.5 FA/day) |

