**chad-trained_ens_stgcn_pretrained**: 159 clips, 59 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 5 | 0.758 | 1/5 = 0.20 [0.04-0.62] | 2/5 = 0.40 [0.12-0.77] |
| chain_snatching | 35 | 0.591 | 7/35 = 0.20 [0.10-0.36] | 10/35 = 0.29 [0.16-0.45] |
| harassment | 38 | 0.784 | 17/38 = 0.45 [0.30-0.60] | 20/38 = 0.53 [0.37-0.68] |
| kidnapping | 15 | 0.615 | 3/15 = 0.20 [0.07-0.45] | 7/15 = 0.47 [0.25-0.70] |
| stalking | 7 | 0.446 | 1/7 = 0.14 [0.03-0.51] | 2/7 = 0.29 [0.08-0.64] |
| any incident | 100 | 0.666 | 29/100 = 0.29 [0.21-0.39] | 41/100 = 0.41 [0.32-0.51] |
| normal (wrongly flagged) | 59 | - | 3/59 = 0.05 [0.02-0.14] | 5/59 = 0.08 [0.04-0.18] |

**chad-trained_ens_stgcn_pretrained, isolated clips**: 71 clips, 18 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 1 | 0.250 | 0/1 = 0.00 [0.00-0.79] | 0/1 = 0.00 [0.00-0.79] |
| chain_snatching | 17 | 0.466 | 3/17 = 0.18 [0.06-0.41] | 3/17 = 0.18 [0.06-0.41] |
| harassment | 18 | 0.699 | 8/18 = 0.44 [0.25-0.66] | 8/18 = 0.44 [0.25-0.66] |
| kidnapping | 11 | 0.543 | 1/11 = 0.09 [0.02-0.38] | 4/11 = 0.36 [0.15-0.65] |
| stalking | 6 | 0.444 | 0/6 = 0.00 [0.00-0.39] | 1/6 = 0.17 [0.03-0.56] |
| any incident | 53 | 0.555 | 12/53 = 0.23 [0.13-0.36] | 16/53 = 0.30 [0.20-0.44] |
| normal (wrongly flagged) | 18 | - | 2/18 = 0.11 [0.03-0.33] | 3/18 = 0.17 [0.06-0.39] |

**chad-trained_ens_stgcn_pretrained, crowded clips**: 88 clips, 41 normal

| class | clips | clip AUC vs normal | caught at 5% of validation normal clips flagged | caught at 10% of validation normal clips flagged |
|---|---|---|---|---|
| assassination | 4 | 0.957 | 1/4 = 0.25 [0.05-0.70] | 2/4 = 0.50 [0.15-0.85] |
| chain_snatching | 18 | 0.814 | 4/18 = 0.22 [0.09-0.45] | 7/18 = 0.39 [0.20-0.61] |
| harassment | 20 | 0.868 | 9/20 = 0.45 [0.26-0.66] | 12/20 = 0.60 [0.39-0.78] |
| kidnapping | 4 | 0.951 | 2/4 = 0.50 [0.15-0.85] | 3/4 = 0.75 [0.30-0.95] |
| stalking | 1 | 1.000 | 1/1 = 1.00 [0.21-1.00] | 1/1 = 1.00 [0.21-1.00] |
| any incident | 47 | 0.865 | 17/47 = 0.36 [0.24-0.50] | 25/47 = 0.53 [0.39-0.67] |
| normal (wrongly flagged) | 41 | - | 1/41 = 0.02 [0.00-0.13] | 2/41 = 0.05 [0.01-0.16] |

