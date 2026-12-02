Validation incidents: 65 (ExtrAnom validation + training clips with no pair). Line = the 98% point of each candidate's scores on the normal sample; windows shown: pairs at or above gate -0.1783, lone people at or above motion 1.560. Normal sample: snatch. Rule: full stays unless another candidate catches at least 2 more incidents at the line.

| candidate | caught at 95% line | caught at 98% line | caught at 99% line | AUC (clips vs normal windows) | val normal clips flagged | s per window | est. GPU-h of the full runs |
|---|---|---|---|---|---|---|---|
| full::full_std/snatching **(chosen)** | 43/65 | 40/65 | 22/65 | 0.792 | 0/29 | 0.72 | nan |
| box::box_std/snatching | 17/65 | 9/65 | 7/65 | 0.551 | 0/29 | 0.72 | nan |
| box_pointed::box_std/snatching_box | 5/65 | 1/65 | 1/65 | 0.405 | 0/29 | 0.72 | nan |

Share of the sampled normal windows answered at or above a value (windows in the sample: snatch 600):

| candidate | snatch >= 0.2 | snatch >= 0.3 |
|---|---|---|
| full::full_std/snatching | 51.3% | 21.2% |
| box::box_std/snatching | 92.0% | 71.8% |
| box_pointed::box_std/snatching_box | 92.7% | 80.7% |
