Validation incidents: 65. Normal sample: 1800 windows (meva0312 600, iitb 600, snatch 600); the second look saw the windows the quick look answered at 0.2 or more. Line = the 98% point of a candidate's scores on the normal sample (a window never looked at again counts as no). Rule: full_std stays unless another view's best rule recipe catches at least 2 more at the line and is not behind at the 99% line.

| second look | recipe | caught at 95% line | caught at 98% line | caught at 99% line | AUC | val normal clips flagged | model s per window |
|---|---|---|---|---|---|---|---|
| quick look alone (as now) | snatching | 49/65 | 44/65 | 43/65 | 0.834 | 0/29 | - |
| full_std | snatching | 49/65 | 44/65 | 43/65 | 0.878 | 0/29 | 1.04 |
| full_std | snatch_contrast | 47/65 | 42/65 | 42/65 | 0.876 | 0/29 | 1.04 |
| full_std | agree | 49/65 | 47/65 | 44/65 | 0.878 | 0/29 | 1.04 |
| full_std | combined (info) | 49/65 | 47/65 | 45/65 | 0.879 | 0/29 | 1.04 |
| full_std | contact (info) | 49/65 | 44/65 | 42/65 | 0.880 | 1/29 | 1.04 |
| full_std | assault (info) | 51/65 | 45/65 | 44/65 | 0.882 | 0/29 | 1.04 |
| full_std | not_ordinary (info) | 51/65 | 50/65 | 49/65 | 0.888 | 1/29 | 1.04 |
| full_std | snatch_and_not_ordinary (info) | 51/65 | 47/65 | 44/65 | 0.885 | 0/29 | 1.04 |
| full_std | either (info) | 51/65 | 47/65 | 42/65 | 0.882 | 1/29 | 1.04 |
| full_std | either3 (info) | 51/65 | 47/65 | 42/65 | 0.882 | 1/29 | 1.04 |
| full_long | snatching | 49/65 | 46/65 | 44/65 | 0.881 | 1/29 | 1.34 |
| full_long | snatch_contrast | 50/65 | 46/65 | 43/65 | 0.881 | 0/29 | 1.34 |
| full_long | agree | 49/65 | 46/65 | 43/65 | 0.879 | 0/29 | 1.34 |
| full_long | combined (info) | 49/65 | 47/65 | 44/65 | 0.880 | 0/29 | 1.34 |
| full_long | contact (info) | 49/65 | 46/65 | 46/65 | 0.885 | 1/29 | 1.34 |
| full_long | assault (info) | 52/65 | 49/65 | 49/65 | 0.887 | 0/29 | 1.34 |
| full_long | not_ordinary (info) | 53/65 | 51/65 | 50/65 | 0.889 | 1/29 | 1.34 |
| full_long | snatch_and_not_ordinary (info) | 51/65 | 49/65 | 45/65 | 0.885 | 1/29 | 1.34 |
| full_long | either (info) | 51/65 | 50/65 | 49/65 | 0.887 | 1/29 | 1.34 |
| full_long | either3 (info) | 51/65 | 50/65 | 49/65 | 0.887 | 1/29 | 1.34 |
| hi_std | snatching | 52/65 | 50/65 | 46/65 | 0.886 | 0/29 | 2.57 |
| hi_std **(view chosen)** | snatch_contrast | 53/65 | 50/65 | 47/65 | 0.887 | 0/29 | 2.57 |
| hi_std | agree | 49/65 | 48/65 | 48/65 | 0.884 | 0/29 | 2.57 |
| hi_std | combined (info) | 49/65 | 49/65 | 49/65 | 0.884 | 0/29 | 2.57 |
| hi_std | contact (info) | 50/65 | 48/65 | 46/65 | 0.885 | 1/29 | 2.57 |
| hi_std | assault (info) | 53/65 | 47/65 | 46/65 | 0.887 | 0/29 | 2.57 |
| hi_std | not_ordinary (info) | 53/65 | 53/65 | 52/65 | 0.890 | 1/29 | 2.57 |
| hi_std | snatch_and_not_ordinary (info) | 52/65 | 52/65 | 49/65 | 0.888 | 1/29 | 2.57 |
| hi_std | either (info) | 52/65 | 51/65 | 48/65 | 0.888 | 1/29 | 2.57 |
| hi_std | either3 (info) | 52/65 | 51/65 | 48/65 | 0.888 | 1/29 | 2.57 |

View chosen for the second look: hi_std (best rule recipe: snatch_contrast, 50/65; baseline full_std: 47/65).
