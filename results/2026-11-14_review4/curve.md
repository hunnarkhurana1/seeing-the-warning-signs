**Recall at a false-alarm budget** (one line for all cameras, set on MEVA 12 Mar, 21.0 h of normal footage: with 0 false alarms the 95% upper bound is 3.4 per camera-day). Validation picks the pipeline per budget; test is only reported.

| pipeline | point | line | 12 Mar false alarms (per day, upper 95%) | ExtrAnom val caught | val normals flagged | ExtrAnom test caught | test normals flagged | MEVA 13 Mar + Snatch false alarms per day (upper 95%) | Snatch thefts caught |
|---|---|---|---|---|---|---|---|---|---|
| combined | budget 1 | 1.171 | 0 (0.0, 3.4) | 5/49 | 0/29 | 8/100 | 0/59 | 58.9 (71.9) | 1/36 |
| combined | budget 5 | 1.033 | 4 (4.6, 10.5) | 17/49 | 0/29 | 30/100 | 1/59 | 124.6 (142.8) | 9/36 |
| combined | budget 10 | 0.977 | 8 (9.1, 16.5) | 22/49 | 0/29 | 36/100 | 1/59 | 122.1 (140.1) | 14/36 |
| combined | budget 20 | 0.928 | 17 (19.4, 29.1) | 24/49 | 0/29 | 42/100 | 1/59 | 127.1 (145.5) | 15/36 |
| skeleton | budget 1 | 1.153 | 0 (0.0, 3.4) | 6/49 | 0/29 | 9/100 | 0/59 | 58.9 (71.9) | 1/36 |
| skeleton | budget 5 | 1.033 | 4 (4.6, 10.5) | 13/49 | 0/29 | 26/100 | 1/59 | 117.9 (135.6) | 7/36 |
| skeleton | budget 10 | 0.977 | 8 (9.1, 16.5) | 16/49 | 0/29 | 34/100 | 1/59 | 120.4 (138.3) | 10/36 |
| skeleton | budget 20 | 0.855 | 17 (19.4, 29.1) | 26/49 | 0/29 | 42/100 | 2/59 | 123.8 (141.9) | 16/36 |
| gate | budget 1 | 0.755 | 0 (0.0, 3.4) | 8/49 | 1/29 | 9/100 | 0/59 | 0.8 (4.0) | 4/36 |
| gate | budget 5 | 0.593 | 2 (2.3, 7.2) | 26/49 | 1/29 | 37/100 | 1/59 | 5.1 (10.0) | 14/36 |
| gate | budget 10 | 0.500 | 7 (8.0, 15.0) | 31/49 | 2/29 | 52/100 | 1/59 | 11.8 (18.4) | 17/36 |
| gate | budget 20 | 0.438 | 16 (18.3, 27.8) | 34/49 | 2/29 | 60/100 | 2/59 | 32.8 (42.9) | 20/36 |
| gate | line 0.3 | 0.300 | 35 (40.0, 53.0) | 38/49 | 2/29 | 74/100 | 2/59 | 96.0 (112.1) | 24/36 |
| gate | line 0.5 | 0.500 | 7 (8.0, 15.0) | 31/49 | 2/29 | 52/100 | 1/59 | 11.8 (18.4) | 17/36 |
| gate | line 0.7 | 0.700 | 1 (1.1, 5.4) | 13/49 | 1/29 | 18/100 | 0/59 | 1.7 (5.3) | 9/36 |
| sum **(chosen)** | budget 1 | 1.445 | 0 (0.0, 3.4) | 17/49 | 1/29 | 29/100 | 0/59 | 1.7 (5.3) | 8/36 |
| sum **(chosen)** | budget 5 | 0.702 | 4 (4.6, 10.5) | 31/49 | 1/29 | 53/100 | 1/59 | 14.3 (21.5) | 17/36 |
| sum **(chosen)** | budget 10 | 0.432 | 8 (9.1, 16.5) | 34/49 | 1/29 | 60/100 | 2/59 | 25.3 (34.3) | 20/36 |
| sum **(chosen)** | budget 20 | 0.100 | 17 (19.4, 29.1) | 37/49 | 2/29 | 71/100 | 2/59 | 58.9 (71.9) | 24/36 |

Chosen on validation, per budget: 1/day: sum; 5/day: sum; 10/day: sum; 20/day: sum
