Validation incidents: 70 (ExtrAnom validation + training clips with no pair). Line = the 98% point of each candidate's scores on the normal sample; windows shown: pairs at or above gate -0.1783, lone people at or above motion 1.560. Rule: the cheapest candidate within 1 incident(s) of the most caught; the full validation and test runs still to do must fit in 7 GPU-h.

| candidate | caught at 95% line | caught at 98% line | caught at 99% line | AUC (clips vs normal windows) | val normal clips flagged | s per window | est. GPU-h of the full runs |
|---|---|---|---|---|---|---|---|
| q7b::full_std/combined | 47/70 | 43/70 | 36/70 | 0.799 | 2/29 | 0.78 | 4.1 |
| q7b::full_std/max_specific | 27/70 | 19/70 | 14/70 | 0.676 | 2/29 | 0.78 | 4.1 |
| q7b::full_std/max_all | 28/70 | 23/70 | 15/70 | 0.697 | 2/29 | 0.78 | 4.1 |
| q7b::full_std/following | 17/70 | 6/70 | 4/70 | 0.614 | 1/29 | 0.78 | 4.1 |
| q7b::full_std/contact | 48/70 | 42/70 | 38/70 | 0.818 | 2/29 | 0.78 | 4.1 |
| q7b::full_std/surrounding | 21/70 | 14/70 | 12/70 | 0.641 | 2/29 | 0.78 | 4.1 |
| q7b::full_std/snatching **(chosen)** | 54/70 | 51/70 | 50/70 | 0.838 | 4/29 | 0.78 | 4.1 |
| q7b::full_std/chasing | 34/70 | 31/70 | 29/70 | 0.760 | 1/29 | 0.78 | 4.1 |
| q7b::full_fast/combined (over the cost cap) | 48/70 | 41/70 | 37/70 | 0.791 | 2/29 | 1.56 | 8.2 |
| q7b::full_fast/max_specific (over the cost cap) | 24/70 | 20/70 | 13/70 | 0.623 | 2/29 | 1.56 | 8.2 |
| q7b::full_fast/max_all (over the cost cap) | 27/70 | 21/70 | 13/70 | 0.640 | 2/29 | 1.56 | 8.2 |
| q7b::full_fast/following (over the cost cap) | 8/70 | 2/70 | 2/70 | 0.568 | 1/29 | 1.56 | 8.2 |
| q7b::full_fast/contact (over the cost cap) | 46/70 | 41/70 | 37/70 | 0.805 | 3/29 | 1.56 | 8.2 |
| q7b::full_fast/surrounding (over the cost cap) | 19/70 | 18/70 | 15/70 | 0.653 | 2/29 | 1.56 | 8.2 |
| q7b::full_fast/snatching (over the cost cap) | 55/70 | 52/70 | 52/70 | 0.835 | 3/29 | 1.56 | 8.2 |
| q7b::full_fast/chasing (over the cost cap) | 33/70 | 27/70 | 19/70 | 0.749 | 1/29 | 1.56 | 8.2 |
| q7b::full_long/combined (over the cost cap) | 49/70 | 44/70 | 38/70 | 0.806 | 2/29 | 1.56 | 8.2 |
| q7b::full_long/max_specific (over the cost cap) | 31/70 | 20/70 | 19/70 | 0.708 | 2/29 | 1.56 | 8.2 |
| q7b::full_long/max_all (over the cost cap) | 35/70 | 22/70 | 20/70 | 0.727 | 2/29 | 1.56 | 8.2 |
| q7b::full_long/following (over the cost cap) | 16/70 | 10/70 | 6/70 | 0.610 | 2/29 | 1.56 | 8.2 |
| q7b::full_long/contact (over the cost cap) | 51/70 | 47/70 | 42/70 | 0.809 | 3/29 | 1.56 | 8.2 |
| q7b::full_long/surrounding (over the cost cap) | 21/70 | 17/70 | 12/70 | 0.619 | 1/29 | 1.56 | 8.2 |
| q7b::full_long/snatching (over the cost cap) | 57/70 | 55/70 | 55/70 | 0.828 | 3/29 | 1.56 | 8.2 |
| q7b::full_long/chasing (over the cost cap) | 35/70 | 27/70 | 24/70 | 0.773 | 2/29 | 1.56 | 8.2 |
| q7b::full/matched (over the cost cap) | 35/70 | 24/70 | 19/70 | 0.711 | 2/29 | 3.91 | 20.5 |
