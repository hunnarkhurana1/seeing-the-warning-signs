# VLM check, version 2 (15 Nov)

Gates: 90th 0.175867 (Review 4), 80th -0.178260 (the 70th, -0.661481, was dropped on 24 Nov to fit the GPU budget); motion line 1.559835. Chosen VLM: q9b::full_std/snatching

## Windows
| set | pair windows >= gate 90 / 80 / 70 | lone-person windows >= motion line | sampled in stage A |
|---|---|---|---|
| meva0312 | 911 / 2376 / 4462 | 193 | 300 |
| iitb | 293 / 787 / 1660 | 171 | 300 |
| meva | 1678 / 3270 / 5104 | 189 | - |
| snatch | 11327 / 11698 / 11886 | 15 | - |
| ExtrAnom validation + extras / test (every pair and lone-person window) | 411 / 816 | | |

Windows the chosen VLM still checks after stage A (full validation + test): 23896

## Stage A1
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

## Stage A2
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

## Stage A3
Validation incidents: 70 (ExtrAnom validation + training clips with no pair). Line = the 98% point of each candidate's scores on the normal sample; windows shown: pairs at or above gate -0.1783, lone people at or above motion 1.560. Rule: the cheapest candidate within 1 incident(s) of the most caught; the full validation and test runs still to do must fit in 7 GPU-h.

| candidate | caught at 95% line | caught at 98% line | caught at 99% line | AUC (clips vs normal windows) | val normal clips flagged | s per window | est. GPU-h of the full runs |
|---|---|---|---|---|---|---|---|
| q7b::full_std/snatching | 54/70 | 51/70 | 50/70 | 0.838 | 4/29 | 0.78 | 4.1 |
| q9b::full_std/snatching **(chosen)** | 60/70 | 57/70 | 52/70 | 0.865 | 1/29 | 0.93 | 4.9 |
| q27b::full_std/snatching | - | - | - | missing | - | - | - |

## Recall at a false-alarm budget, lines on MEVA 12 Mar + IITB-Corridor
**Recall at a false-alarm budget** (one line for all cameras, set on normal validation footage: MEVA 12 Mar (21.0 h: 0 false alarms bounds the rate below 3.4 per camera-day) and IITB-Corridor (4.0 h: 0 false alarms bounds the rate below 18.0 per camera-day); every set must stay within the budget). Validation picks the pipeline per budget; test is only reported.

| pipeline | point | line | MEVA 12 Mar false alarms (per day, upper 95%) | IITB-Corridor false alarms (per day, upper 95%) | ExtrAnom val caught | val normals flagged | ExtrAnom test caught | test normals flagged | MEVA 13 Mar + Snatch false alarms per day (upper 95%) | Snatch thefts caught |
|---|---|---|---|---|---|---|---|---|---|---|
| skeleton | budget 1 | 1.153 | 0 (0.0, 3.4) | 0 (0.0, 18.0) | 6/70 | 0/29 | 9/100 | 0/59 | 58.9 (71.9) | 1/36 |
| skeleton | budget 5 | 1.033 | 4 (4.6, 10.5) | 0 (0.0, 18.0) | 13/70 | 0/29 | 26/100 | 1/59 | 117.9 (135.6) | 7/36 |
| skeleton | budget 10 | 1.025 | 4 (4.6, 10.5) | 1 (6.0, 28.5) | 13/70 | 0/29 | 29/100 | 1/59 | 118.7 (136.5) | 7/36 |
| skeleton | budget 14.4 | 0.962 | 10 (11.4, 19.4) | 2 (12.0, 37.8) | 20/70 | 0/29 | 35/100 | 1/59 | 119.6 (137.4) | 10/36 |
| skeleton | budget 20 | 0.940 | 13 (14.9, 23.6) | 3 (18.0, 46.5) | 21/70 | 0/29 | 35/100 | 1/59 | 126.3 (144.6) | 10/36 |
| combined | budget 1 | 1.171 | 0 (0.0, 3.4) | 0 (0.0, 18.0) | 5/70 | 0/29 | 8/100 | 0/59 | 58.9 (71.9) | 1/36 |
| combined | budget 5 | 1.033 | 4 (4.6, 10.5) | 0 (0.0, 18.0) | 17/70 | 0/29 | 30/100 | 1/59 | 124.6 (142.8) | 9/36 |
| combined | budget 10 | 1.025 | 4 (4.6, 10.5) | 1 (6.0, 28.5) | 17/70 | 0/29 | 30/100 | 1/59 | 126.3 (144.6) | 9/36 |
| combined | budget 14.4 | 0.962 | 12 (13.7, 22.2) | 2 (12.0, 37.8) | 23/70 | 0/29 | 38/100 | 1/59 | 122.1 (140.1) | 14/36 |
| combined | budget 20 | 0.940 | 16 (18.3, 27.8) | 3 (18.0, 46.5) | 23/70 | 0/29 | 42/100 | 1/59 | 126.3 (144.6) | 14/36 |
| r4_gate | budget 1 | 0.755 | 0 (0.0, 3.4) | 0 (0.0, 18.0) | 8/70 | 1/29 | 9/100 | 0/59 | 0.8 (4.0) | 4/36 |
| r4_gate | budget 5 | 0.593 | 2 (2.3, 7.2) | 0 (0.0, 18.0) | 26/70 | 1/29 | 37/100 | 1/59 | 5.1 (10.0) | 14/36 |
| r4_gate | budget 10 | 0.500 | 7 (8.0, 15.0) | 0 (0.0, 18.0) | 31/70 | 2/29 | 52/100 | 1/59 | 11.8 (18.4) | 17/36 |
| r4_gate | budget 14.4 | 0.469 | 12 (13.7, 22.2) | 0 (0.0, 18.0) | 33/70 | 2/29 | 54/100 | 1/59 | 20.2 (28.4) | 20/36 |
| r4_gate | budget 20 | 0.438 | 16 (18.3, 27.8) | 1 (6.0, 28.5) | 34/70 | 2/29 | 60/100 | 2/59 | 32.8 (42.9) | 20/36 |
| new_gate_g9 | budget 1 | 0.798 | 0 (0.0, 3.4) | 0 (0.0, 18.0) | 11/70 | 0/29 | 20/100 | 0/59 | 16.0 (23.5) | 13/36 |
| new_gate_g9 | budget 5 | 0.562 | 4 (4.6, 10.5) | 0 (0.0, 18.0) | 31/70 | 0/29 | 58/100 | 1/59 | 105.2 (122.1) | 23/36 |
| new_gate_g9 | budget 10 | 0.469 | 8 (9.1, 16.5) | 0 (0.0, 18.0) | 34/70 | 0/29 | 64/100 | 1/59 | 134.7 (153.6) | 26/36 |
| new_gate_g9 | budget 14.4 | 0.438 | 9 (10.3, 17.9) | 0 (0.0, 18.0) | 35/70 | 0/29 | 67/100 | 1/59 | 140.6 (159.9) | 26/36 |
| new_gate_g9 | budget 20 | 0.321 | 16 (18.3, 27.8) | 2 (12.0, 37.8) | 37/70 | 1/29 | 72/100 | 1/59 | 154.9 (175.1) | 27/36 |
| new_gate_g9_s | budget 1 | 0.798 | 0 (0.0, 3.4) | 0 (0.0, 18.0) | 13/70 | 0/29 | 20/100 | 0/59 | 16.0 (23.5) | 13/36 |
| new_gate_g9_s **(chosen)** | budget 5 | 0.562 | 4 (4.6, 10.5) | 0 (0.0, 18.0) | 40/70 | 0/29 | 61/100 | 1/59 | 105.2 (122.1) | 23/36 |
| new_gate_g9_s | budget 10 | 0.469 | 8 (9.1, 16.5) | 0 (0.0, 18.0) | 44/70 | 0/29 | 67/100 | 1/59 | 134.7 (153.6) | 26/36 |
| new_gate_g9_s | budget 14.4 | 0.438 | 9 (10.3, 17.9) | 0 (0.0, 18.0) | 46/70 | 0/29 | 70/100 | 1/59 | 140.6 (159.9) | 26/36 |
| new_gate_g9_s | budget 20 | 0.321 | 16 (18.3, 27.8) | 2 (12.0, 37.8) | 50/70 | 1/29 | 75/100 | 1/59 | 154.9 (175.1) | 27/36 |
| new_gate_g8 | budget 1 | 0.798 | 0 (0.0, 3.4) | 0 (0.0, 18.0) | 11/70 | 0/29 | 20/100 | 0/59 | 16.8 (24.5) | 13/36 |
| new_gate_g8 | budget 5 | 0.622 | 4 (4.6, 10.5) | 0 (0.0, 18.0) | 26/70 | 0/29 | 55/100 | 0/59 | 91.8 (107.6) | 24/36 |
| new_gate_g8 | budget 10 | 0.562 | 6 (6.9, 13.5) | 0 (0.0, 18.0) | 33/70 | 0/29 | 64/100 | 1/59 | 106.9 (123.9) | 24/36 |
| new_gate_g8 | budget 14.4 | 0.500 | 12 (13.7, 22.2) | 0 (0.0, 18.0) | 35/70 | 0/29 | 67/100 | 1/59 | 132.2 (150.9) | 26/36 |
| new_gate_g8 | budget 20 | 0.407 | 17 (19.4, 29.1) | 1 (6.0, 28.5) | 38/70 | 0/29 | 74/100 | 2/59 | 150.7 (170.6) | 28/36 |
| new_gate_g8_s | budget 1 | 0.798 | 0 (0.0, 3.4) | 0 (0.0, 18.0) | 13/70 | 0/29 | 20/100 | 0/59 | 16.8 (24.5) | 13/36 |
| new_gate_g8_s | budget 5 | 0.622 | 4 (4.6, 10.5) | 0 (0.0, 18.0) | 33/70 | 0/29 | 57/100 | 0/59 | 91.8 (107.6) | 24/36 |
| new_gate_g8_s | budget 10 | 0.562 | 6 (6.9, 13.5) | 0 (0.0, 18.0) | 42/70 | 0/29 | 66/100 | 1/59 | 106.9 (123.9) | 24/36 |
| new_gate_g8_s | budget 14.4 | 0.500 | 12 (13.7, 22.2) | 0 (0.0, 18.0) | 45/70 | 0/29 | 71/100 | 1/59 | 132.2 (150.9) | 26/36 |
| new_gate_g8_s | budget 20 | 0.407 | 17 (19.4, 29.1) | 1 (6.0, 28.5) | 50/70 | 0/29 | 77/100 | 2/59 | 150.7 (170.6) | 28/36 |
| r4_sum | budget 1 | 1.445 | 0 (0.0, 3.4) | 0 (0.0, 18.0) | 17/70 | 1/29 | 29/100 | 0/59 | 1.7 (5.3) | 8/36 |
| r4_sum | budget 5 | 0.702 | 4 (4.6, 10.5) | 0 (0.0, 18.0) | 31/70 | 1/29 | 53/100 | 1/59 | 14.3 (21.5) | 17/36 |
| r4_sum | budget 10 | 0.432 | 8 (9.1, 16.5) | 0 (0.0, 18.0) | 34/70 | 1/29 | 60/100 | 2/59 | 25.3 (34.3) | 20/36 |
| r4_sum | budget 14.4 | 0.301 | 12 (13.7, 22.2) | 0 (0.0, 18.0) | 36/70 | 1/29 | 68/100 | 2/59 | 37.0 (47.6) | 23/36 |
| r4_sum | budget 20 | 0.100 | 17 (19.4, 29.1) | 0 (0.0, 18.0) | 37/70 | 2/29 | 71/100 | 2/59 | 58.9 (71.9) | 24/36 |
| new_sum_g9 **(chosen)** | budget 1 | 1.736 | 0 (0.0, 3.4) | 0 (0.0, 18.0) | 18/70 | 0/29 | 36/100 | 0/59 | 43.8 (55.2) | 21/36 |
| new_sum_g9 | budget 5 | 0.724 | 4 (4.6, 10.5) | 0 (0.0, 18.0) | 32/70 | 0/29 | 64/100 | 1/59 | 126.3 (144.6) | 26/36 |
| new_sum_g9 | budget 10 | 0.358 | 8 (9.1, 16.5) | 0 (0.0, 18.0) | 36/70 | 0/29 | 69/100 | 1/59 | 146.5 (166.1) | 26/36 |
| new_sum_g9 | budget 14.4 | -0.016 | 12 (13.7, 22.2) | 0 (0.0, 18.0) | 37/70 | 0/29 | 73/100 | 1/59 | 149.9 (169.7) | 27/36 |
| new_sum_g9 | budget 20 | -0.449 | 17 (19.4, 29.1) | 0 (0.0, 18.0) | 39/70 | 1/29 | 76/100 | 1/59 | 110.3 (127.5) | 29/36 |
| new_sum_g9_s | budget 1 | 1.736 | 0 (0.0, 3.4) | 0 (0.0, 18.0) | 18/70 | 0/29 | 36/100 | 0/59 | 43.8 (55.2) | 21/36 |
| new_sum_g9_s | budget 5 | 0.724 | 4 (4.6, 10.5) | 0 (0.0, 18.0) | 38/70 | 0/29 | 66/100 | 1/59 | 126.3 (144.6) | 26/36 |
| new_sum_g9_s **(chosen)** | budget 10 | 0.358 | 8 (9.1, 16.5) | 0 (0.0, 18.0) | 45/70 | 0/29 | 71/100 | 1/59 | 146.5 (166.1) | 26/36 |
| new_sum_g9_s | budget 14.4 | -0.016 | 12 (13.7, 22.2) | 0 (0.0, 18.0) | 47/70 | 0/29 | 76/100 | 1/59 | 149.9 (169.7) | 27/36 |
| new_sum_g9_s **(chosen)** | budget 20 | -0.449 | 17 (19.4, 29.1) | 0 (0.0, 18.0) | 52/70 | 1/29 | 79/100 | 1/59 | 110.3 (127.5) | 29/36 |
| new_sum_g8 | budget 1 | 1.736 | 0 (0.0, 3.4) | 0 (0.0, 18.0) | 18/70 | 0/29 | 36/100 | 0/59 | 44.6 (56.1) | 21/36 |
| new_sum_g8 | budget 5 | 0.724 | 4 (4.6, 10.5) | 0 (0.0, 18.0) | 34/70 | 0/29 | 66/100 | 1/59 | 125.4 (143.7) | 27/36 |
| new_sum_g8 | budget 10 | 0.380 | 8 (9.1, 16.5) | 0 (0.0, 18.0) | 38/70 | 0/29 | 72/100 | 1/59 | 147.3 (167.0) | 27/36 |
| new_sum_g8 | budget 14.4 | 0.157 | 12 (13.7, 22.2) | 0 (0.0, 18.0) | 39/70 | 0/29 | 77/100 | 1/59 | 160.8 (181.3) | 28/36 |
| new_sum_g8 | budget 20 | -0.182 | 17 (19.4, 29.1) | 0 (0.0, 18.0) | 40/70 | 0/29 | 80/100 | 1/59 | 133.0 (151.8) | 29/36 |
| new_sum_g8_s | budget 1 | 1.736 | 0 (0.0, 3.4) | 0 (0.0, 18.0) | 18/70 | 0/29 | 36/100 | 0/59 | 44.6 (56.1) | 21/36 |
| new_sum_g8_s | budget 5 | 0.724 | 4 (4.6, 10.5) | 0 (0.0, 18.0) | 37/70 | 0/29 | 68/100 | 1/59 | 125.4 (143.7) | 27/36 |
| new_sum_g8_s | budget 10 | 0.380 | 8 (9.1, 16.5) | 0 (0.0, 18.0) | 45/70 | 0/29 | 74/100 | 1/59 | 147.3 (167.0) | 27/36 |
| new_sum_g8_s **(chosen)** | budget 14.4 | 0.157 | 12 (13.7, 22.2) | 0 (0.0, 18.0) | 48/70 | 0/29 | 79/100 | 1/59 | 160.8 (181.3) | 28/36 |
| new_sum_g8_s | budget 20 | -0.182 | 17 (19.4, 29.1) | 0 (0.0, 18.0) | 50/70 | 0/29 | 83/100 | 1/59 | 133.0 (151.8) | 29/36 |

Chosen on validation, per budget: 1/day: new_sum_g9; 5/day: new_gate_g9_s; 10/day: new_sum_g9_s; 14.4/day: new_sum_g8_s; 20/day: new_sum_g9_s

## The same pipelines, lines on MEVA 12 Mar only
**Recall at a false-alarm budget** (one line for all cameras, set on normal validation footage: MEVA 12 Mar (21.0 h: 0 false alarms bounds the rate below 3.4 per camera-day)). Validation picks the pipeline per budget; test is only reported.

| pipeline | point | line | MEVA 12 Mar false alarms (per day, upper 95%) | ExtrAnom val caught | val normals flagged | ExtrAnom test caught | test normals flagged | MEVA 13 Mar + Snatch false alarms per day (upper 95%) | Snatch thefts caught |
|---|---|---|---|---|---|---|---|---|---|
| skeleton | budget 1 | 1.153 | 0 (0.0, 3.4) | 6/70 | 0/29 | 9/100 | 0/59 | 58.9 (71.9) | 1/36 |
| skeleton | budget 5 | 1.033 | 4 (4.6, 10.5) | 13/70 | 0/29 | 26/100 | 1/59 | 117.9 (135.6) | 7/36 |
| skeleton | budget 10 | 0.977 | 8 (9.1, 16.5) | 16/70 | 0/29 | 34/100 | 1/59 | 120.4 (138.3) | 10/36 |
| skeleton | budget 14.4 | 0.942 | 12 (13.7, 22.2) | 21/70 | 0/29 | 35/100 | 1/59 | 123.8 (141.9) | 10/36 |
| skeleton | budget 20 | 0.855 | 17 (19.4, 29.1) | 26/70 | 0/29 | 42/100 | 2/59 | 123.8 (141.9) | 16/36 |
| combined | budget 1 | 1.171 | 0 (0.0, 3.4) | 5/70 | 0/29 | 8/100 | 0/59 | 58.9 (71.9) | 1/36 |
| combined | budget 5 | 1.033 | 4 (4.6, 10.5) | 17/70 | 0/29 | 30/100 | 1/59 | 124.6 (142.8) | 9/36 |
| combined | budget 10 | 0.977 | 8 (9.1, 16.5) | 22/70 | 0/29 | 36/100 | 1/59 | 122.1 (140.1) | 14/36 |
| combined | budget 14.4 | 0.954 | 12 (13.7, 22.2) | 23/70 | 0/29 | 38/100 | 1/59 | 122.9 (141.0) | 14/36 |
| combined | budget 20 | 0.928 | 17 (19.4, 29.1) | 24/70 | 0/29 | 42/100 | 1/59 | 127.1 (145.5) | 15/36 |
| r4_gate | budget 1 | 0.755 | 0 (0.0, 3.4) | 8/70 | 1/29 | 9/100 | 0/59 | 0.8 (4.0) | 4/36 |
| r4_gate | budget 5 | 0.593 | 2 (2.3, 7.2) | 26/70 | 1/29 | 37/100 | 1/59 | 5.1 (10.0) | 14/36 |
| r4_gate | budget 10 | 0.500 | 7 (8.0, 15.0) | 31/70 | 2/29 | 52/100 | 1/59 | 11.8 (18.4) | 17/36 |
| r4_gate | budget 14.4 | 0.469 | 12 (13.7, 22.2) | 33/70 | 2/29 | 54/100 | 1/59 | 20.2 (28.4) | 20/36 |
| r4_gate | budget 20 | 0.438 | 16 (18.3, 27.8) | 34/70 | 2/29 | 60/100 | 2/59 | 32.8 (42.9) | 20/36 |
| new_gate_g9 | budget 1 | 0.798 | 0 (0.0, 3.4) | 11/70 | 0/29 | 20/100 | 0/59 | 16.0 (23.5) | 13/36 |
| new_gate_g9 | budget 5 | 0.562 | 4 (4.6, 10.5) | 31/70 | 0/29 | 58/100 | 1/59 | 105.2 (122.1) | 23/36 |
| new_gate_g9 | budget 10 | 0.469 | 8 (9.1, 16.5) | 34/70 | 0/29 | 64/100 | 1/59 | 134.7 (153.6) | 26/36 |
| new_gate_g9 | budget 14.4 | 0.438 | 9 (10.3, 17.9) | 35/70 | 0/29 | 67/100 | 1/59 | 140.6 (159.9) | 26/36 |
| new_gate_g9 | budget 20 | 0.321 | 16 (18.3, 27.8) | 37/70 | 1/29 | 72/100 | 1/59 | 154.9 (175.1) | 27/36 |
| new_gate_g9_s | budget 1 | 0.798 | 0 (0.0, 3.4) | 13/70 | 0/29 | 20/100 | 0/59 | 16.0 (23.5) | 13/36 |
| new_gate_g9_s **(chosen)** | budget 5 | 0.562 | 4 (4.6, 10.5) | 40/70 | 0/29 | 61/100 | 1/59 | 105.2 (122.1) | 23/36 |
| new_gate_g9_s | budget 10 | 0.469 | 8 (9.1, 16.5) | 44/70 | 0/29 | 67/100 | 1/59 | 134.7 (153.6) | 26/36 |
| new_gate_g9_s | budget 14.4 | 0.438 | 9 (10.3, 17.9) | 46/70 | 0/29 | 70/100 | 1/59 | 140.6 (159.9) | 26/36 |
| new_gate_g9_s | budget 20 | 0.321 | 16 (18.3, 27.8) | 50/70 | 1/29 | 75/100 | 1/59 | 154.9 (175.1) | 27/36 |
| new_gate_g8 | budget 1 | 0.798 | 0 (0.0, 3.4) | 11/70 | 0/29 | 20/100 | 0/59 | 16.8 (24.5) | 13/36 |
| new_gate_g8 | budget 5 | 0.622 | 4 (4.6, 10.5) | 26/70 | 0/29 | 55/100 | 0/59 | 91.8 (107.6) | 24/36 |
| new_gate_g8 | budget 10 | 0.562 | 6 (6.9, 13.5) | 33/70 | 0/29 | 64/100 | 1/59 | 106.9 (123.9) | 24/36 |
| new_gate_g8 | budget 14.4 | 0.500 | 12 (13.7, 22.2) | 35/70 | 0/29 | 67/100 | 1/59 | 132.2 (150.9) | 26/36 |
| new_gate_g8 | budget 20 | 0.407 | 17 (19.4, 29.1) | 38/70 | 0/29 | 74/100 | 2/59 | 150.7 (170.6) | 28/36 |
| new_gate_g8_s | budget 1 | 0.798 | 0 (0.0, 3.4) | 13/70 | 0/29 | 20/100 | 0/59 | 16.8 (24.5) | 13/36 |
| new_gate_g8_s | budget 5 | 0.622 | 4 (4.6, 10.5) | 33/70 | 0/29 | 57/100 | 0/59 | 91.8 (107.6) | 24/36 |
| new_gate_g8_s | budget 10 | 0.562 | 6 (6.9, 13.5) | 42/70 | 0/29 | 66/100 | 1/59 | 106.9 (123.9) | 24/36 |
| new_gate_g8_s | budget 14.4 | 0.500 | 12 (13.7, 22.2) | 45/70 | 0/29 | 71/100 | 1/59 | 132.2 (150.9) | 26/36 |
| new_gate_g8_s | budget 20 | 0.407 | 17 (19.4, 29.1) | 50/70 | 0/29 | 77/100 | 2/59 | 150.7 (170.6) | 28/36 |
| r4_sum | budget 1 | 1.445 | 0 (0.0, 3.4) | 17/70 | 1/29 | 29/100 | 0/59 | 1.7 (5.3) | 8/36 |
| r4_sum | budget 5 | 0.702 | 4 (4.6, 10.5) | 31/70 | 1/29 | 53/100 | 1/59 | 14.3 (21.5) | 17/36 |
| r4_sum | budget 10 | 0.432 | 8 (9.1, 16.5) | 34/70 | 1/29 | 60/100 | 2/59 | 25.3 (34.3) | 20/36 |
| r4_sum | budget 14.4 | 0.301 | 12 (13.7, 22.2) | 36/70 | 1/29 | 68/100 | 2/59 | 37.0 (47.6) | 23/36 |
| r4_sum | budget 20 | 0.100 | 17 (19.4, 29.1) | 37/70 | 2/29 | 71/100 | 2/59 | 58.9 (71.9) | 24/36 |
| new_sum_g9 **(chosen)** | budget 1 | 1.736 | 0 (0.0, 3.4) | 18/70 | 0/29 | 36/100 | 0/59 | 43.8 (55.2) | 21/36 |
| new_sum_g9 | budget 5 | 0.724 | 4 (4.6, 10.5) | 32/70 | 0/29 | 64/100 | 1/59 | 126.3 (144.6) | 26/36 |
| new_sum_g9 | budget 10 | 0.358 | 8 (9.1, 16.5) | 36/70 | 0/29 | 69/100 | 1/59 | 146.5 (166.1) | 26/36 |
| new_sum_g9 | budget 14.4 | -0.016 | 12 (13.7, 22.2) | 37/70 | 0/29 | 73/100 | 1/59 | 149.9 (169.7) | 27/36 |
| new_sum_g9 | budget 20 | -0.449 | 17 (19.4, 29.1) | 39/70 | 1/29 | 76/100 | 1/59 | 110.3 (127.5) | 29/36 |
| new_sum_g9_s | budget 1 | 1.736 | 0 (0.0, 3.4) | 18/70 | 0/29 | 36/100 | 0/59 | 43.8 (55.2) | 21/36 |
| new_sum_g9_s | budget 5 | 0.724 | 4 (4.6, 10.5) | 38/70 | 0/29 | 66/100 | 1/59 | 126.3 (144.6) | 26/36 |
| new_sum_g9_s **(chosen)** | budget 10 | 0.358 | 8 (9.1, 16.5) | 45/70 | 0/29 | 71/100 | 1/59 | 146.5 (166.1) | 26/36 |
| new_sum_g9_s | budget 14.4 | -0.016 | 12 (13.7, 22.2) | 47/70 | 0/29 | 76/100 | 1/59 | 149.9 (169.7) | 27/36 |
| new_sum_g9_s **(chosen)** | budget 20 | -0.449 | 17 (19.4, 29.1) | 52/70 | 1/29 | 79/100 | 1/59 | 110.3 (127.5) | 29/36 |
| new_sum_g8 | budget 1 | 1.736 | 0 (0.0, 3.4) | 18/70 | 0/29 | 36/100 | 0/59 | 44.6 (56.1) | 21/36 |
| new_sum_g8 | budget 5 | 0.724 | 4 (4.6, 10.5) | 34/70 | 0/29 | 66/100 | 1/59 | 125.4 (143.7) | 27/36 |
| new_sum_g8 | budget 10 | 0.380 | 8 (9.1, 16.5) | 38/70 | 0/29 | 72/100 | 1/59 | 147.3 (167.0) | 27/36 |
| new_sum_g8 | budget 14.4 | 0.157 | 12 (13.7, 22.2) | 39/70 | 0/29 | 77/100 | 1/59 | 160.8 (181.3) | 28/36 |
| new_sum_g8 | budget 20 | -0.182 | 17 (19.4, 29.1) | 40/70 | 0/29 | 80/100 | 1/59 | 133.0 (151.8) | 29/36 |
| new_sum_g8_s | budget 1 | 1.736 | 0 (0.0, 3.4) | 18/70 | 0/29 | 36/100 | 0/59 | 44.6 (56.1) | 21/36 |
| new_sum_g8_s | budget 5 | 0.724 | 4 (4.6, 10.5) | 37/70 | 0/29 | 68/100 | 1/59 | 125.4 (143.7) | 27/36 |
| new_sum_g8_s | budget 10 | 0.380 | 8 (9.1, 16.5) | 45/70 | 0/29 | 74/100 | 1/59 | 147.3 (167.0) | 27/36 |
| new_sum_g8_s **(chosen)** | budget 14.4 | 0.157 | 12 (13.7, 22.2) | 48/70 | 0/29 | 79/100 | 1/59 | 160.8 (181.3) | 28/36 |
| new_sum_g8_s | budget 20 | -0.182 | 17 (19.4, 29.1) | 50/70 | 0/29 | 83/100 | 1/59 | 133.0 (151.8) | 29/36 |

Chosen on validation, per budget: 1/day: new_sum_g9; 5/day: new_gate_g9_s; 10/day: new_sum_g9_s; 14.4/day: new_sum_g8_s; 20/day: new_sum_g9_s

VLM timing:
B/old/iitb/timing_full_std.json 213 windows 0.68 s each, cache True
B/q9b/iitb/timing_full_std.json 658 windows 0.56 s each, cache True
B/q9b/meva0312/timing_full_std.json 2269 windows 0.6 s each, cache True
T/q9b/extranom_test/timing_full_std.json 816 windows 0.64 s each, cache True
T/q9b/meva/timing_full_std.json 3459 windows 0.59 s each, cache True
T/q9b/snatch/timing_full_std.json 11713 windows 0.64 s each, cache True
