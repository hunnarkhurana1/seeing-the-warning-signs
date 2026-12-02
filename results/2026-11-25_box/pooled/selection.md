Validation incidents: 65 (ExtrAnom validation + training clips with no pair). Line = the 98% point of each candidate's scores on the normal sample; windows shown: pairs at or above gate -0.1783, lone people at or above motion 1.560. Normal sample: meva0312, iitb, snatch. Rule: full stays unless another candidate catches at least 2 more incidents at the line.

| candidate | caught at 95% line | caught at 98% line | caught at 99% line | AUC (clips vs normal windows) | val normal clips flagged | s per window | est. GPU-h of the full runs |
|---|---|---|---|---|---|---|---|
| full::full_std/snatching **(chosen)** | 49/65 | 44/65 | 43/65 | 0.834 | 0/29 | 0.67 | nan |
| box::box_std/snatching | 20/65 | 17/65 | 13/65 | 0.742 | 0/29 | 0.67 | nan |
| box_pointed::box_std/snatching_box | 12/65 | 6/65 | 4/65 | 0.680 | 0/29 | 0.67 | nan |

Share of the sampled normal windows answered at or above a value (windows in the sample: meva0312 600, iitb 600, snatch 600):

| candidate | meva0312 >= 0.2 | meva0312 >= 0.3 | iitb >= 0.2 | iitb >= 0.3 | snatch >= 0.2 | snatch >= 0.3 |
|---|---|---|---|---|---|---|
| full::full_std/snatching | 3.3% | 1.2% | 1.2% | 0.5% | 51.3% | 21.2% |
| box::box_std/snatching | 15.5% | 4.5% | 8.7% | 3.8% | 92.0% | 71.8% |
| box_pointed::box_std/snatching_box | 17.5% | 6.2% | 13.8% | 6.5% | 92.7% | 80.7% |
