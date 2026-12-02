**All pipelines** (one line or crowd bands)

| budget | fold | chosen on validation | ExtrAnom val caught | ExtrAnom test caught | test normals flagged | thefts caught | MEVA 13 Mar false alarms (per day) | street test half false alarms (hours, per day) |
|---|---|---|---|---|---|---|---|---|
| 10 | A | agree_gate_g9_s_mean+crowd | 46/65 | 67/93 | 1/59 | 24/36 | 27 (29.8) | 23 (4.0 h, 137.3) |
| 10 | B | agree_gate_g9_s_mean+crowd | 34/65 | 44/93 | 0/59 | 18/36 | 4 (4.4) | 0 (3.0 h, 0.0) |
| 10 | **both** | | | 55.5/93 (mean) | 0.5 (mean) | 21.0/36 (mean) | 17.1 per day (mean) | 23 in 7.0 h = 79.0 per day |
| 20 | A | agree_gate_g9_s_mean+crowd | 48/65 | 70/93 | 1/59 | 28/36 | 45 (49.7) | 33 (4.0 h, 197.0) |
| 20 | B | agree_sum_g9_s+crowd | 43/65 | 59/93 | 0/59 | 17/36 | 8 (8.8) | 0 (3.0 h, 0.0) |
| 20 | **both** | | | 64.5/93 (mean) | 0.5 (mean) | 22.5/36 (mean) | 29.2 per day (mean) | 33 in 7.0 h = 113.3 per day |
| 30 | A | agree_gate_g9_s_geo+crowd | 49/65 | 71/93 | 0/59 | 27/36 | 71 (78.4) | 21 (4.0 h, 125.4) |
| 30 | B | agree_sum_g9_s+crowd | 43/65 | 61/93 | 0/59 | 18/36 | 8 (8.8) | 0 (3.0 h, 0.0) |
| 30 | **both** | | | 66.0/93 (mean) | 0.0 (mean) | 22.5/36 (mean) | 43.6 per day (mean) | 21 in 7.0 h = 72.1 per day |
