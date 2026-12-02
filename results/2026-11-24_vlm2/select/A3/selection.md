Validation incidents: 70 (ExtrAnom validation + training clips with no pair). Line = the 98% point of each candidate's scores on the normal sample; windows shown: pairs at or above gate -0.1783, lone people at or above motion 1.560. Rule: the cheapest candidate within 1 incident(s) of the most caught; the full validation and test runs still to do must fit in 7 GPU-h.

| candidate | caught at 95% line | caught at 98% line | caught at 99% line | AUC (clips vs normal windows) | val normal clips flagged | s per window | est. GPU-h of the full runs |
|---|---|---|---|---|---|---|---|
| q7b::full_std/snatching | 54/70 | 51/70 | 50/70 | 0.838 | 4/29 | 0.78 | 4.1 |
| q9b::full_std/snatching **(chosen)** | 60/70 | 57/70 | 52/70 | 0.865 | 1/29 | 0.93 | 4.9 |
| q27b::full_std/snatching | - | - | - | missing | - | - | - |
