Crowded against isolated places: {'iso': 3, 'crowd': 3, 'mixed': 3} seeds; mean ± spread (standard deviation) over seeds.
Test sets: iso 53 incidents in 0.24 h, crowd 47 incidents in 0.32 h, mixed 91 incidents in 0.47 h

**Window AUC** (rows: trained on; columns: tested on)

| trained on | tested on iso | tested on crowd | tested on mixed |
|---|---|---|---|
| iso | 0.524 ± 0.001 | 0.835 ± 0.032 | 0.550 ± 0.014 |
| crowd | 0.521 ± 0.001 | 0.854 ± 0.016 | 0.554 ± 0.010 |
| mixed | 0.526 ± 0.003 | 0.875 ± 0.012 | 0.569 ± 0.006 |

**Window AP** (rows: trained on; columns: tested on)

| trained on | tested on iso | tested on crowd | tested on mixed |
|---|---|---|---|
| iso | 0.821 ± 0.003 | 0.908 ± 0.031 | 0.802 ± 0.014 |
| crowd | 0.818 ± 0.002 | 0.924 ± 0.005 | 0.805 ± 0.004 |
| mixed | 0.827 ± 0.006 | 0.939 ± 0.008 | 0.821 ± 0.005 |

**Clip AUC (whole clips: incident clip or normal clip)** (rows: trained on; columns: tested on)

| trained on | tested on iso | tested on crowd | tested on mixed |
|---|---|---|---|
| iso | 0.593 ± 0.004 | 0.920 ± 0.039 | 0.676 ± 0.027 |
| crowd | 0.593 ± 0.008 | 0.937 ± 0.008 | 0.687 ± 0.002 |
| mixed | 0.604 ± 0.007 | 0.939 ± 0.009 | 0.697 ± 0.005 |

**Recall at the validation threshold for 5 false alarms per camera-day** (rows: trained on; columns: tested on)

| trained on | tested on iso | tested on crowd | tested on mixed |
|---|---|---|---|
| iso | 0.45 ± 0.04 (372.6 ± 126.8 FA/day) | 0.93 ± 0.04 (961.1 ± 515.7 FA/day) | 0.65 ± 0.03 (658.7 ± 298.3 FA/day) |
| crowd | 0.16 ± 0.08 (101.6 ± 83.0 FA/day) | 0.57 ± 0.12 (147.9 ± 60.4 FA/day) | 0.33 ± 0.11 (152.0 ± 71.7 FA/day) |
| mixed | 0.43 ± 0.06 (338.8 ± 47.9 FA/day) | 0.80 ± 0.12 (369.6 ± 313.7 FA/day) | 0.58 ± 0.08 (354.7 ± 215.0 FA/day) |

**Recall at the validation threshold for 14.4 false alarms per camera-day** (rows: trained on; columns: tested on)

| trained on | tested on iso | tested on crowd | tested on mixed |
|---|---|---|---|
| iso | 0.45 ± 0.04 (372.6 ± 126.8 FA/day) | 0.93 ± 0.04 (961.1 ± 515.7 FA/day) | 0.65 ± 0.03 (658.7 ± 298.3 FA/day) |
| crowd | 0.16 ± 0.08 (101.6 ± 83.0 FA/day) | 0.57 ± 0.12 (147.9 ± 60.4 FA/day) | 0.33 ± 0.11 (152.0 ± 71.7 FA/day) |
| mixed | 0.43 ± 0.06 (338.8 ± 47.9 FA/day) | 0.80 ± 0.12 (369.6 ± 313.7 FA/day) | 0.58 ± 0.08 (354.7 ± 215.0 FA/day) |

