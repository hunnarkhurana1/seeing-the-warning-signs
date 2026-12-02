# Review 4: combined model (chosen: x2_relaxed x4_vehicles x5_redetect x8_multiscale x13_topk_rank ; window lengths 2 4 8 16)

VLM gate: 0.175867 (90th percentile of the combined model's ExtrAnom validation normal windows)

**b0_average**: 159 clips, 59 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 5 | 0.805 | 4/5 = 0.80 [0.38-0.96] | 4/5 = 0.80 [0.38-0.96] |
| chain_snatching | 35 | 0.663 | 18/35 = 0.51 [0.36-0.67] | 18/35 = 0.51 [0.36-0.67] |
| harassment | 38 | 0.866 | 28/38 = 0.74 [0.58-0.85] | 28/38 = 0.74 [0.58-0.85] |
| kidnapping | 15 | 0.677 | 9/15 = 0.60 [0.36-0.80] | 9/15 = 0.60 [0.36-0.80] |
| stalking | 7 | 0.462 | 3/7 = 0.43 [0.16-0.75] | 3/7 = 0.43 [0.16-0.75] |
| any incident | 100 | 0.735 | 62/100 = 0.62 [0.52-0.71] | 62/100 = 0.62 [0.52-0.71] |
| normal (wrongly flagged) | 59 | - | 3/59 = 0.05 [0.02-0.14] | 3/59 = 0.05 [0.02-0.14] |

**b0_average, isolated clips**: 71 clips, 18 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 1 | 0.250 | 0/1 = 0.00 [0.00-0.79] | 0/1 = 0.00 [0.00-0.79] |
| chain_snatching | 17 | 0.462 | 5/17 = 0.29 [0.13-0.53] | 5/17 = 0.29 [0.13-0.53] |
| harassment | 18 | 0.798 | 12/18 = 0.67 [0.44-0.84] | 12/18 = 0.67 [0.44-0.84] |
| kidnapping | 11 | 0.619 | 5/11 = 0.45 [0.21-0.72] | 5/11 = 0.45 [0.21-0.72] |
| stalking | 6 | 0.472 | 2/6 = 0.33 [0.10-0.70] | 2/6 = 0.33 [0.10-0.70] |
| any incident | 53 | 0.606 | 24/53 = 0.45 [0.33-0.59] | 24/53 = 0.45 [0.33-0.59] |
| normal (wrongly flagged) | 18 | - | 2/18 = 0.11 [0.03-0.33] | 2/18 = 0.11 [0.03-0.33] |

**b0_average, crowded clips**: 88 clips, 41 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 4 | 1.000 | 4/4 = 1.00 [0.51-1.00] | 4/4 = 1.00 [0.51-1.00] |
| chain_snatching | 18 | 0.984 | 13/18 = 0.72 [0.49-0.88] | 13/18 = 0.72 [0.49-0.88] |
| harassment | 20 | 0.939 | 16/20 = 0.80 [0.58-0.92] | 16/20 = 0.80 [0.58-0.92] |
| kidnapping | 4 | 1.000 | 4/4 = 1.00 [0.51-1.00] | 4/4 = 1.00 [0.51-1.00] |
| stalking | 1 | 1.000 | 1/1 = 1.00 [0.21-1.00] | 1/1 = 1.00 [0.21-1.00] |
| any incident | 47 | 0.968 | 38/47 = 0.81 [0.67-0.90] | 38/47 = 0.81 [0.67-0.90] |
| normal (wrongly flagged) | 41 | - | 1/41 = 0.02 [0.00-0.13] | 1/41 = 0.02 [0.00-0.13] |


**combined_average**: 159 clips, 59 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 5 | 0.966 | 5/5 = 1.00 [0.57-1.00] | 5/5 = 1.00 [0.57-1.00] |
| chain_snatching | 35 | 0.785 | 21/35 = 0.60 [0.44-0.74] | 22/35 = 0.63 [0.46-0.77] |
| harassment | 38 | 0.895 | 31/38 = 0.82 [0.67-0.91] | 32/38 = 0.84 [0.70-0.93] |
| kidnapping | 15 | 0.896 | 14/15 = 0.93 [0.70-0.99] | 14/15 = 0.93 [0.70-0.99] |
| stalking | 7 | 0.768 | 4/7 = 0.57 [0.25-0.84] | 4/7 = 0.57 [0.25-0.84] |
| any incident | 100 | 0.852 | 75/100 = 0.75 [0.66-0.82] | 77/100 = 0.77 [0.68-0.84] |
| normal (wrongly flagged) | 59 | - | 8/59 = 0.14 [0.07-0.25] | 10/59 = 0.17 [0.09-0.28] |

**combined_average, isolated clips**: 71 clips, 18 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 1 | 0.889 | 1/1 = 1.00 [0.21-1.00] | 1/1 = 1.00 [0.21-1.00] |
| chain_snatching | 17 | 0.631 | 10/17 = 0.59 [0.36-0.78] | 11/17 = 0.65 [0.41-0.83] |
| harassment | 18 | 0.796 | 15/18 = 0.83 [0.61-0.94] | 15/18 = 0.83 [0.61-0.94] |
| kidnapping | 11 | 0.818 | 10/11 = 0.91 [0.62-0.98] | 10/11 = 0.91 [0.62-0.98] |
| stalking | 6 | 0.593 | 3/6 = 0.50 [0.19-0.81] | 3/6 = 0.50 [0.19-0.81] |
| any incident | 53 | 0.726 | 39/53 = 0.74 [0.60-0.84] | 40/53 = 0.75 [0.62-0.85] |
| normal (wrongly flagged) | 18 | - | 6/18 = 0.33 [0.16-0.56] | 8/18 = 0.44 [0.25-0.66] |

**combined_average, crowded clips**: 88 clips, 41 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 4 | 0.994 | 4/4 = 1.00 [0.51-1.00] | 4/4 = 1.00 [0.51-1.00] |
| chain_snatching | 18 | 0.950 | 11/18 = 0.61 [0.39-0.80] | 11/18 = 0.61 [0.39-0.80] |
| harassment | 20 | 0.920 | 16/20 = 0.80 [0.58-0.92] | 17/20 = 0.85 [0.64-0.95] |
| kidnapping | 4 | 0.988 | 4/4 = 1.00 [0.51-1.00] | 4/4 = 1.00 [0.51-1.00] |
| stalking | 1 | 1.000 | 1/1 = 1.00 [0.21-1.00] | 1/1 = 1.00 [0.21-1.00] |
| any incident | 47 | 0.945 | 36/47 = 0.77 [0.63-0.86] | 37/47 = 0.79 [0.65-0.88] |
| normal (wrongly flagged) | 41 | - | 2/41 = 0.05 [0.01-0.16] | 2/41 = 0.05 [0.01-0.16] |


**combined+vlm_gate**: 159 clips, 59 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 5 | 0.986 | 5/5 = 1.00 [0.57-1.00] | 5/5 = 1.00 [0.57-1.00] |
| chain_snatching | 35 | 0.830 | 18/35 = 0.51 [0.36-0.67] | 25/35 = 0.71 [0.55-0.84] |
| harassment | 38 | 0.891 | 25/38 = 0.66 [0.50-0.79] | 31/38 = 0.82 [0.67-0.91] |
| kidnapping | 15 | 0.955 | 13/15 = 0.87 [0.62-0.96] | 14/15 = 0.93 [0.70-0.99] |
| stalking | 7 | 0.801 | 3/7 = 0.43 [0.16-0.75] | 5/7 = 0.71 [0.36-0.92] |
| any incident | 100 | 0.878 | 64/100 = 0.64 [0.54-0.73] | 80/100 = 0.80 [0.71-0.87] |
| normal (wrongly flagged) | 59 | - | 2/59 = 0.03 [0.01-0.12] | 6/59 = 0.10 [0.05-0.20] |

**combined+vlm_gate, isolated clips**: 71 clips, 18 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 1 | 1.000 | 1/1 = 1.00 [0.21-1.00] | 1/1 = 1.00 [0.21-1.00] |
| chain_snatching | 17 | 0.721 | 8/17 = 0.47 [0.26-0.69] | 11/17 = 0.65 [0.41-0.83] |
| harassment | 18 | 0.863 | 12/18 = 0.67 [0.44-0.84] | 15/18 = 0.83 [0.61-0.94] |
| kidnapping | 11 | 0.924 | 9/11 = 0.82 [0.52-0.95] | 10/11 = 0.91 [0.62-0.98] |
| stalking | 6 | 0.694 | 2/6 = 0.33 [0.10-0.70] | 4/6 = 0.67 [0.30-0.90] |
| any incident | 53 | 0.813 | 32/53 = 0.60 [0.47-0.72] | 41/53 = 0.77 [0.64-0.87] |
| normal (wrongly flagged) | 18 | - | 1/18 = 0.06 [0.01-0.26] | 4/18 = 0.22 [0.09-0.45] |

**combined+vlm_gate, crowded clips**: 88 clips, 41 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 4 | 0.988 | 4/4 = 1.00 [0.51-1.00] | 4/4 = 1.00 [0.51-1.00] |
| chain_snatching | 18 | 0.895 | 10/18 = 0.56 [0.34-0.75] | 14/18 = 0.78 [0.55-0.91] |
| harassment | 20 | 0.906 | 13/20 = 0.65 [0.43-0.82] | 16/20 = 0.80 [0.58-0.92] |
| kidnapping | 4 | 1.000 | 4/4 = 1.00 [0.51-1.00] | 4/4 = 1.00 [0.51-1.00] |
| stalking | 1 | 0.976 | 1/1 = 1.00 [0.21-1.00] | 1/1 = 1.00 [0.21-1.00] |
| any incident | 47 | 0.918 | 32/47 = 0.68 [0.54-0.80] | 39/47 = 0.83 [0.70-0.91] |
| normal (wrongly flagged) | 41 | - | 1/41 = 0.02 [0.00-0.13] | 2/41 = 0.05 [0.01-0.16] |


**combined+vlm_sum**: 159 clips, 59 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 5 | 0.990 | 5/5 = 1.00 [0.57-1.00] | 5/5 = 1.00 [0.57-1.00] |
| chain_snatching | 35 | 0.831 | 22/35 = 0.63 [0.46-0.77] | 26/35 = 0.74 [0.58-0.86] |
| harassment | 38 | 0.895 | 30/38 = 0.79 [0.64-0.89] | 32/38 = 0.84 [0.70-0.93] |
| kidnapping | 15 | 0.955 | 14/15 = 0.93 [0.70-0.99] | 14/15 = 0.93 [0.70-0.99] |
| stalking | 7 | 0.804 | 3/7 = 0.43 [0.16-0.75] | 5/7 = 0.71 [0.36-0.92] |
| any incident | 100 | 0.880 | 74/100 = 0.74 [0.65-0.82] | 82/100 = 0.82 [0.73-0.88] |
| normal (wrongly flagged) | 59 | - | 2/59 = 0.03 [0.01-0.12] | 8/59 = 0.14 [0.07-0.25] |

**combined+vlm_sum, isolated clips**: 71 clips, 18 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 1 | 1.000 | 1/1 = 1.00 [0.21-1.00] | 1/1 = 1.00 [0.21-1.00] |
| chain_snatching | 17 | 0.725 | 11/17 = 0.65 [0.41-0.83] | 11/17 = 0.65 [0.41-0.83] |
| harassment | 18 | 0.866 | 15/18 = 0.83 [0.61-0.94] | 15/18 = 0.83 [0.61-0.94] |
| kidnapping | 11 | 0.927 | 10/11 = 0.91 [0.62-0.98] | 10/11 = 0.91 [0.62-0.98] |
| stalking | 6 | 0.694 | 2/6 = 0.33 [0.10-0.70] | 4/6 = 0.67 [0.30-0.90] |
| any incident | 53 | 0.817 | 39/53 = 0.74 [0.60-0.84] | 41/53 = 0.77 [0.64-0.87] |
| normal (wrongly flagged) | 18 | - | 1/18 = 0.06 [0.01-0.26] | 6/18 = 0.33 [0.16-0.56] |

**combined+vlm_sum, crowded clips**: 88 clips, 41 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 4 | 0.994 | 4/4 = 1.00 [0.51-1.00] | 4/4 = 1.00 [0.51-1.00] |
| chain_snatching | 18 | 0.900 | 11/18 = 0.61 [0.39-0.80] | 15/18 = 0.83 [0.61-0.94] |
| harassment | 20 | 0.909 | 15/20 = 0.75 [0.53-0.89] | 17/20 = 0.85 [0.64-0.95] |
| kidnapping | 4 | 1.000 | 4/4 = 1.00 [0.51-1.00] | 4/4 = 1.00 [0.51-1.00] |
| stalking | 1 | 1.000 | 1/1 = 1.00 [0.21-1.00] | 1/1 = 1.00 [0.21-1.00] |
| any incident | 47 | 0.922 | 35/47 = 0.74 [0.60-0.85] | 41/47 = 0.87 [0.75-0.94] |
| normal (wrongly flagged) | 41 | - | 1/41 = 0.02 [0.00-0.13] | 2/41 = 0.05 [0.01-0.16] |


**vlm_alone**: 159 clips, 59 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 5 | 0.937 | 2/5 = 0.40 [0.12-0.77] | 2/5 = 0.40 [0.12-0.77] |
| chain_snatching | 35 | 0.845 | 4/35 = 0.11 [0.05-0.26] | 15/35 = 0.43 [0.28-0.59] |
| harassment | 38 | 0.888 | 8/38 = 0.21 [0.11-0.36] | 18/38 = 0.47 [0.32-0.63] |
| kidnapping | 15 | 0.972 | 5/15 = 0.33 [0.15-0.58] | 12/15 = 0.80 [0.55-0.93] |
| stalking | 7 | 0.895 | 1/7 = 0.14 [0.03-0.51] | 3/7 = 0.43 [0.16-0.75] |
| any incident | 100 | 0.888 | 20/100 = 0.20 [0.13-0.29] | 50/100 = 0.50 [0.40-0.60] |
| normal (wrongly flagged) | 59 | - | 0/59 = 0.00 [0.00-0.06] | 2/59 = 0.03 [0.01-0.12] |

**vlm_alone, isolated clips**: 71 clips, 18 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 1 | 0.944 | 0/1 = 0.00 [0.00-0.79] | 0/1 = 0.00 [0.00-0.79] |
| chain_snatching | 17 | 0.864 | 1/17 = 0.06 [0.01-0.27] | 7/17 = 0.41 [0.22-0.64] |
| harassment | 18 | 0.932 | 6/18 = 0.33 [0.16-0.56] | 10/18 = 0.56 [0.34-0.75] |
| kidnapping | 11 | 0.975 | 2/11 = 0.18 [0.05-0.48] | 8/11 = 0.73 [0.43-0.90] |
| stalking | 6 | 0.889 | 1/6 = 0.17 [0.03-0.56] | 2/6 = 0.33 [0.10-0.70] |
| any incident | 53 | 0.915 | 10/53 = 0.19 [0.11-0.31] | 27/53 = 0.51 [0.38-0.64] |
| normal (wrongly flagged) | 18 | - | 0/18 = 0.00 [0.00-0.18] | 0/18 = 0.00 [0.00-0.18] |

**vlm_alone, crowded clips**: 88 clips, 41 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 4 | 0.942 | 2/4 = 0.50 [0.15-0.85] | 2/4 = 0.50 [0.15-0.85] |
| chain_snatching | 18 | 0.839 | 3/18 = 0.17 [0.06-0.39] | 8/18 = 0.44 [0.25-0.66] |
| harassment | 20 | 0.852 | 2/20 = 0.10 [0.03-0.30] | 8/20 = 0.40 [0.22-0.61] |
| kidnapping | 4 | 0.997 | 3/4 = 0.75 [0.30-0.95] | 4/4 = 1.00 [0.51-1.00] |
| stalking | 1 | 0.951 | 0/1 = 0.00 [0.00-0.79] | 1/1 = 1.00 [0.21-1.00] |
| any incident | 47 | 0.869 | 10/47 = 0.21 [0.12-0.35] | 23/47 = 0.49 [0.35-0.63] |
| normal (wrongly flagged) | 41 | - | 0/41 = 0.00 [0.00-0.09] | 2/41 = 0.05 [0.01-0.16] |


**b0_average: per-camera thresholds** (25 cameras; each line set on the first half of that camera's normal footage, 13.3 h in all; evaluated on the rest)

| threshold | evaluation hours | false alarms | per camera-day | upper 95% | incidents |
|---|---|---|---|---|---|
| each camera its own | 15.2 | 10 | 15.7 | 26.7 | 0/36 caught |


**combined_average: per-camera thresholds** (25 cameras; each line set on the first half of that camera's normal footage, 13.3 h in all; evaluated on the rest)

| threshold | evaluation hours | false alarms | per camera-day | upper 95% | incidents |
|---|---|---|---|---|---|
| each camera its own | 15.2 | 19 | 29.9 | 43.9 | 0/36 caught |


**combined+normality: per-camera thresholds** (21 cameras; each line set on the first half of that camera's normal footage, 12.0 h in all; evaluated on the rest)

| threshold | evaluation hours | false alarms | per camera-day | upper 95% | incidents |
|---|---|---|---|---|---|
| one threshold for all (5.9) | 13.7 | 1 | 1.7 | 8.3 | 0/36 caught |
| each camera its own | 13.7 | 7 | 12.2 | 23.0 | 0/36 caught |

**combined+vlm: per-camera thresholds** (25 cameras; each line set on the first half of that camera's normal footage, 13.3 h in all; evaluated on the rest)

| threshold | evaluation hours | false alarms | per camera-day | upper 95% | incidents |
|---|---|---|---|---|---|
| each camera its own | 15.2 | 15 | 23.6 | 36.4 | 9/36 caught |


