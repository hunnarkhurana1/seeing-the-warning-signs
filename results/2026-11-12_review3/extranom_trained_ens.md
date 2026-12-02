**extranom-trained_ens**: 159 clips, 59 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 5 | 0.788 | 3/5 = 0.60 [0.23-0.88] | 3/5 = 0.60 [0.23-0.88] |
| chain_snatching | 35 | 0.653 | 18/35 = 0.51 [0.36-0.67] | 19/35 = 0.54 [0.38-0.70] |
| harassment | 38 | 0.850 | 28/38 = 0.74 [0.58-0.85] | 28/38 = 0.74 [0.58-0.85] |
| kidnapping | 15 | 0.674 | 9/15 = 0.60 [0.36-0.80] | 10/15 = 0.67 [0.42-0.85] |
| stalking | 7 | 0.458 | 3/7 = 0.43 [0.16-0.75] | 3/7 = 0.43 [0.16-0.75] |
| any incident | 100 | 0.724 | 61/100 = 0.61 [0.51-0.70] | 63/100 = 0.63 [0.53-0.72] |
| normal (wrongly flagged) | 59 | - | 3/59 = 0.05 [0.02-0.14] | 5/59 = 0.08 [0.04-0.18] |

**extranom-trained_ens, isolated clips**: 71 clips, 18 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 1 | 0.250 | 0/1 = 0.00 [0.00-0.79] | 0/1 = 0.00 [0.00-0.79] |
| chain_snatching | 17 | 0.456 | 5/17 = 0.29 [0.13-0.53] | 5/17 = 0.29 [0.13-0.53] |
| harassment | 18 | 0.755 | 12/18 = 0.67 [0.44-0.84] | 12/18 = 0.67 [0.44-0.84] |
| kidnapping | 11 | 0.614 | 5/11 = 0.45 [0.21-0.72] | 6/11 = 0.55 [0.28-0.79] |
| stalking | 6 | 0.463 | 2/6 = 0.33 [0.10-0.70] | 2/6 = 0.33 [0.10-0.70] |
| any incident | 53 | 0.587 | 24/53 = 0.45 [0.33-0.59] | 25/53 = 0.47 [0.34-0.60] |
| normal (wrongly flagged) | 18 | - | 3/18 = 0.17 [0.06-0.39] | 4/18 = 0.22 [0.09-0.45] |

**extranom-trained_ens, crowded clips**: 88 clips, 41 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 4 | 0.988 | 3/4 = 0.75 [0.30-0.95] | 3/4 = 0.75 [0.30-0.95] |
| chain_snatching | 18 | 0.974 | 13/18 = 0.72 [0.49-0.88] | 14/18 = 0.78 [0.55-0.91] |
| harassment | 20 | 0.940 | 16/20 = 0.80 [0.58-0.92] | 16/20 = 0.80 [0.58-0.92] |
| kidnapping | 4 | 1.000 | 4/4 = 1.00 [0.51-1.00] | 4/4 = 1.00 [0.51-1.00] |
| stalking | 1 | 1.000 | 1/1 = 1.00 [0.21-1.00] | 1/1 = 1.00 [0.21-1.00] |
| any incident | 47 | 0.964 | 37/47 = 0.79 [0.65-0.88] | 38/47 = 0.81 [0.67-0.90] |
| normal (wrongly flagged) | 41 | - | 0/41 = 0.00 [0.00-0.09] | 1/41 = 0.02 [0.00-0.13] |

