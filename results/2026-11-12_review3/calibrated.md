**ExtrAnom test clips** (100 incident clips, 59 normal). AUC needs no line. 'Caught' uses a line set so that 10% of normal clips outside the test set are flagged (CHAD-trained: 235 such clips; ExtrAnom-trained: its 29 validation normal clips); 'normal flagged' is what that line does to the 59 test normal clips.

| model | clip AUC, any incident | harassment AUC | crowded AUC | isolated AUC | caught at the line | harassment caught | normal flagged |
|---|---|---|---|---|---|---|---|
| chad-trained_ens_small | 0.661 | 0.800 | 0.841 | 0.593 | 0.38 | 0.53 | 0.10 |
| chad-trained_ens_stgcn_pretrained | 0.666 | 0.784 | 0.865 | 0.555 | 0.41 | 0.53 | 0.08 |
| chad-trained_small_seed0 | 0.618 | 0.747 | 0.768 | 0.583 | 0.31 | 0.39 | 0.14 |
| chad-trained_small_seed1 | 0.695 | 0.842 | 0.886 | 0.603 | 0.54 | 0.74 | 0.08 |
| chad-trained_small_seed2 | 0.622 | 0.751 | 0.807 | 0.587 | 0.34 | 0.47 | 0.17 |
| chad-trained_stgcn_pretrained_seed0 | 0.676 | 0.795 | 0.889 | 0.558 | 0.46 | 0.55 | 0.07 |
| chad-trained_stgcn_pretrained_seed1 | 0.678 | 0.790 | 0.887 | 0.574 | 0.48 | 0.58 | 0.05 |
| chad-trained_stgcn_pretrained_seed2 | 0.616 | 0.740 | 0.765 | 0.547 | 0.30 | 0.50 | 0.10 |
| extranom-trained_ens | 0.724 | 0.850 | 0.964 | 0.587 | 0.63 | 0.74 | 0.08 |
| extranom-trained_stgcn_pretrained_seed0 | 0.715 | 0.832 | 0.955 | 0.577 | 0.64 | 0.74 | 0.05 |
| extranom-trained_stgcn_pretrained_seed1 | 0.730 | 0.870 | 0.970 | 0.584 | 0.60 | 0.74 | 0.10 |
| extranom-trained_stgcn_pretrained_seed2 | 0.726 | 0.855 | 0.958 | 0.603 | 0.62 | 0.76 | 0.05 |

**MEVA + Snatch normal footage, and Snatch's 36 thefts**: one CHAD-validation line for every camera, against each camera's own line (set on the first half of its normal footage, evaluated on the second half).

| model | evaluation hours | false alarms/day, one line | thefts caught, one line | false alarms/day, own line (upper 95%) | thefts caught, own line |
|---|---|---|---|---|---|
| ens_small | 15.2 | 240.9 | 25/36 | 53.5 (71.3) | 0/36 |
| ens_stgcn_pretrained | 15.2 | 141.7 | 2/36 | 52.0 (69.5) | 0/36 |
| small_seed0 | 15.2 | 149.6 | 11/36 | 44.1 (60.5) | 0/36 |
| small_seed1 | 15.2 | 233.1 | 23/36 | 59.8 (78.4) | 0/36 |
| small_seed2 | 15.2 | 240.9 | 25/36 | 48.8 (65.9) | 0/36 |
| stgcn_pretrained_seed0 | 15.2 | 152.8 | 11/36 | 50.4 (67.7) | 0/36 |
| stgcn_pretrained_seed1 | 15.2 | 107.1 | 0/36 | 34.6 (49.5) | 0/36 |
| stgcn_pretrained_seed2 | 15.2 | 126.0 | 2/36 | 42.5 (58.6) | 0/36 |

**CHAD test, three runs averaged** (74 incidents in 4.03 h; line from CHAD validation)

| model | window AUC | window AP | caught | false alarms in 4 h |
|---|---|---|---|---|
| ens_small | 0.796 | 0.498 | 26/74 | 7 |
| ens_stgcn_pretrained | 0.814 | 0.620 | 22/74 | 0 |
