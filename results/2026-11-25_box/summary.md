# Red boxes on the flagged people: pilot on validation data (25 Nov)

full = the whole frame as now (q9b, full_std/snatching); box = the same frames with a red rectangle on each flagged person;
box_pointed = box with the question that mentions the rectangles.

## The rule: line on the pooled normal sample (campus, corridor, street)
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

chosen: full::full_std/snatching

## Reported only: line on the street sample alone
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

extranom: 366 windows asked, 0.77 s each; box view: 0 of 366 windows had no rectangle
iitb: 600 windows asked, 0.63 s each; box view: 0 of 600 windows had no rectangle
meva0312: 600 windows asked, 0.64 s each; box view: 0 of 600 windows had no rectangle
snatch: 600 windows asked, 0.68 s each; box view: 0 of 600 windows had no rectangle
