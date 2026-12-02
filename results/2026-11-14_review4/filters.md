# False-alarm filters (14 Nov): chosen on ExtrAnom validation + MEVA 12 Mar, then one test

## Stage 1: skeleton score variant x filter
**Filter choice on validation only** (ExtrAnom validation: 49 incidents, 29 normal clips, line flags 10% of the normal clips; MEVA 12 Mar, each camera its own line). Bar: at least 41 incidents caught (reference max4+none: 43, minus 2).

| candidate | val clip AUC | val caught | val normals flagged | 12 Mar false alarms | hours | per camera-day | upper 95% | eligible |
|---|---|---|---|---|---|---|---|---|
| max4+persist | 0.968 | 43/49 | 3/29 | 8 | 10.8 | 17.7 | 32.0 | **chosen** |
| max4+none | 0.964 | 43/49 | 3/29 | 8 | 10.8 | 17.7 | 32.0 | yes |
| max4+pairs0.5+persist | 0.937 | 43/49 | 3/29 | 9 | 10.8 | 19.9 | 34.8 | yes |
| mean4+pairs1 | 0.863 | 31/49 | 3/29 | 9 | 10.8 | 19.9 | 34.8 | no |
| w4+none | 0.982 | 45/49 | 3/29 | 10 | 10.8 | 22.2 | 37.6 | yes |
| w4+pairs0.5 | 0.970 | 47/49 | 3/29 | 10 | 10.8 | 22.2 | 37.6 | yes |
| mean4+persist | 0.951 | 39/49 | 3/29 | 10 | 10.8 | 22.2 | 37.6 | no |
| mean4+pairs0.5 | 0.919 | 41/49 | 3/29 | 10 | 10.8 | 22.2 | 37.6 | yes |
| max4+pairs1 | 0.866 | 27/49 | 3/29 | 11 | 10.8 | 24.4 | 40.3 | no |
| w8+pairs0.5 | 0.975 | 48/49 | 3/29 | 12 | 10.8 | 26.6 | 43.1 | yes |
| w8+pairs1 | 0.961 | 47/49 | 3/29 | 12 | 10.8 | 26.6 | 43.1 | yes |
| w4+pairs1 | 0.952 | 42/49 | 3/29 | 12 | 10.8 | 26.6 | 43.1 | yes |
| max4+pairs0.5 | 0.934 | 43/49 | 3/29 | 12 | 10.8 | 26.6 | 43.1 | yes |
| w4+pairs0.5+persist | 0.958 | 45/49 | 3/29 | 13 | 10.8 | 28.8 | 45.8 | yes |
| mean4+none | 0.956 | 40/49 | 3/29 | 13 | 10.8 | 28.8 | 45.8 | no |
| second4+pairs0.5 | 0.943 | 46/49 | 3/29 | 13 | 10.8 | 28.8 | 45.8 | yes |
| mean4+pairs0.5+persist | 0.917 | 41/49 | 3/29 | 13 | 10.8 | 28.8 | 45.8 | yes |
| second4+persist | 0.984 | 46/49 | 3/29 | 14 | 10.8 | 31.0 | 48.5 | yes |
| w4+pairs1+persist | 0.936 | 44/49 | 3/29 | 14 | 10.8 | 31.0 | 48.5 | yes |
| second4+pairs1 | 0.889 | 38/49 | 3/29 | 14 | 10.8 | 31.0 | 48.5 | no |
| w8+pairs0.5+persist | 0.975 | 48/49 | 3/29 | 15 | 10.8 | 33.2 | 51.2 | yes |
| w8+pairs1+persist | 0.958 | 47/49 | 3/29 | 15 | 10.8 | 33.2 | 51.2 | yes |
| mean4+pairs1+persist | 0.877 | 38/49 | 3/29 | 15 | 10.8 | 33.2 | 51.2 | no |
| second4+none | 0.985 | 46/49 | 3/29 | 16 | 10.8 | 35.4 | 53.8 | yes |
| w8+none | 0.981 | 46/49 | 3/29 | 16 | 10.8 | 35.4 | 53.8 | yes |
| second4+pairs0.5+persist | 0.944 | 47/49 | 3/29 | 16 | 10.8 | 35.4 | 53.8 | yes |
| max4+pairs1+persist | 0.892 | 38/49 | 3/29 | 16 | 10.8 | 35.4 | 53.8 | no |
| w8+persist | 0.981 | 46/49 | 3/29 | 17 | 10.8 | 37.7 | 56.5 | yes |
| second4+pairs1+persist | 0.899 | 39/49 | 3/29 | 18 | 10.8 | 39.9 | 59.1 | no |
| w4+persist | 0.968 | 45/49 | 3/29 | 19 | 10.8 | 42.1 | 61.8 | yes |

## Stage 2: VLM check (gate 0.175867 = 90th percentile of the chosen scores on validation normal windows)
**Filter choice on validation only** (ExtrAnom validation: 49 incidents, 29 normal clips, line flags 10% of the normal clips; MEVA 12 Mar, each camera its own line). Bar: at least 41 incidents caught (reference reference: 43, minus 2).

| candidate | val clip AUC | val caught | val normals flagged | 12 Mar false alarms | hours | per camera-day | upper 95% | eligible |
|---|---|---|---|---|---|---|---|---|
| vlm_floor | 0.888 | 31/49 | 2/29 | 0 | 10.8 | 0.0 | 6.6 | no |
| skeleton | 0.968 | 43/49 | 3/29 | 8 | 10.8 | 17.7 | 32.0 | **chosen** |
| reference | 0.964 | 43/49 | 3/29 | 8 | 10.8 | 17.7 | 32.0 | yes |
| vlm | 0.888 | 39/49 | 3/29 | 10 | 10.8 | 22.2 | 37.6 | no |

## Test: max4+persist
**max4+persist**: 159 clips, 59 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 5 | 0.942 | 5/5 = 1.00 [0.57-1.00] | 5/5 = 1.00 [0.57-1.00] |
| chain_snatching | 35 | 0.794 | 22/35 = 0.63 [0.46-0.77] | 22/35 = 0.63 [0.46-0.77] |
| harassment | 38 | 0.898 | 32/38 = 0.84 [0.70-0.93] | 32/38 = 0.84 [0.70-0.93] |
| kidnapping | 15 | 0.894 | 14/15 = 0.93 [0.70-0.99] | 14/15 = 0.93 [0.70-0.99] |
| stalking | 7 | 0.770 | 5/7 = 0.71 [0.36-0.92] | 5/7 = 0.71 [0.36-0.92] |
| any incident | 100 | 0.854 | 78/100 = 0.78 [0.69-0.85] | 78/100 = 0.78 [0.69-0.85] |
| normal (wrongly flagged) | 59 | - | 10/59 = 0.17 [0.09-0.28] | 10/59 = 0.17 [0.09-0.28] |

**max4+persist, isolated clips**: 71 clips, 18 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 1 | 0.722 | 1/1 = 1.00 [0.21-1.00] | 1/1 = 1.00 [0.21-1.00] |
| chain_snatching | 17 | 0.634 | 11/17 = 0.65 [0.41-0.83] | 11/17 = 0.65 [0.41-0.83] |
| harassment | 18 | 0.784 | 15/18 = 0.83 [0.61-0.94] | 15/18 = 0.83 [0.61-0.94] |
| kidnapping | 11 | 0.803 | 10/11 = 0.91 [0.62-0.98] | 10/11 = 0.91 [0.62-0.98] |
| stalking | 6 | 0.583 | 4/6 = 0.67 [0.30-0.90] | 4/6 = 0.67 [0.30-0.90] |
| any incident | 53 | 0.716 | 41/53 = 0.77 [0.64-0.87] | 41/53 = 0.77 [0.64-0.87] |
| normal (wrongly flagged) | 18 | - | 8/18 = 0.44 [0.25-0.66] | 8/18 = 0.44 [0.25-0.66] |

**max4+persist, crowded clips**: 88 clips, 41 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 4 | 0.988 | 4/4 = 1.00 [0.51-1.00] | 4/4 = 1.00 [0.51-1.00] |
| chain_snatching | 18 | 0.959 | 11/18 = 0.61 [0.39-0.80] | 11/18 = 0.61 [0.39-0.80] |
| harassment | 20 | 0.926 | 17/20 = 0.85 [0.64-0.95] | 17/20 = 0.85 [0.64-0.95] |
| kidnapping | 4 | 0.988 | 4/4 = 1.00 [0.51-1.00] | 4/4 = 1.00 [0.51-1.00] |
| stalking | 1 | 1.000 | 1/1 = 1.00 [0.21-1.00] | 1/1 = 1.00 [0.21-1.00] |
| any incident | 47 | 0.951 | 37/47 = 0.79 [0.65-0.88] | 37/47 = 0.79 [0.65-0.88] |
| normal (wrongly flagged) | 41 | - | 2/41 = 0.05 [0.01-0.16] | 2/41 = 0.05 [0.01-0.16] |


**max4+persist: per-camera thresholds** (25 cameras; each line set on the first half of that camera's normal footage, 13.3 h in all; evaluated on the rest)

| threshold | evaluation hours | false alarms | per camera-day | upper 95% | incidents |
|---|---|---|---|---|---|
| each camera its own | 15.2 | 21 | 33.1 | 47.6 | 0/36 caught |

