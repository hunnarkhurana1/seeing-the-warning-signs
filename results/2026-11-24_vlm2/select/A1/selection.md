Validation incidents: 70 (ExtrAnom validation + training clips with no pair). Line = the 98% point of each candidate's scores on the normal sample; windows shown: pairs at or above gate -0.1783, lone people at or above motion 1.560. Rule: the cheapest candidate within 1 incident(s) of the most caught; the full validation and test runs still to do must fit in 7 GPU-h.

| candidate | caught at 95% line | caught at 98% line | caught at 99% line | AUC (clips vs normal windows) | val normal clips flagged | s per window | est. GPU-h of the full runs |
|---|---|---|---|---|---|---|---|
| q7b::full_std/combined | 47/70 | 43/70 | 36/70 | 0.799 | 2/29 | 0.91 | 4.8 |
| q7b::full_std/max_specific | 27/70 | 19/70 | 14/70 | 0.676 | 2/29 | 0.91 | 4.8 |
| q7b::full_std/max_all | 28/70 | 23/70 | 15/70 | 0.697 | 2/29 | 0.91 | 4.8 |
| q7b::full_std/following | 17/70 | 6/70 | 4/70 | 0.614 | 1/29 | 0.91 | 4.8 |
| q7b::full_std/contact | 48/70 | 42/70 | 38/70 | 0.818 | 2/29 | 0.91 | 4.8 |
| q7b::full_std/surrounding | 21/70 | 14/70 | 12/70 | 0.641 | 2/29 | 0.91 | 4.8 |
| q7b::full_std/snatching **(chosen)** | 54/70 | 51/70 | 50/70 | 0.838 | 4/29 | 0.91 | 4.8 |
| q7b::full_std/chasing | 34/70 | 31/70 | 29/70 | 0.760 | 1/29 | 0.91 | 4.8 |
| q7b::crop_std/combined | 43/70 | 33/70 | 18/70 | 0.792 | 1/29 | 0.91 | 4.8 |
| q7b::crop_std/max_specific | 26/70 | 15/70 | 12/70 | 0.650 | 2/29 | 0.91 | 4.8 |
| q7b::crop_std/max_all | 28/70 | 16/70 | 13/70 | 0.675 | 2/29 | 0.91 | 4.8 |
| q7b::crop_std/following | 14/70 | 9/70 | 0/70 | 0.583 | 1/29 | 0.91 | 4.8 |
| q7b::crop_std/contact | 42/70 | 30/70 | 28/70 | 0.811 | 2/29 | 0.91 | 4.8 |
| q7b::crop_std/surrounding | 18/70 | 11/70 | 10/70 | 0.634 | 1/29 | 0.91 | 4.8 |
| q7b::crop_std/snatching | 52/70 | 47/70 | 43/70 | 0.823 | 2/29 | 0.91 | 4.8 |
| q7b::crop_std/chasing | 29/70 | 19/70 | 17/70 | 0.741 | 1/29 | 0.91 | 4.8 |
