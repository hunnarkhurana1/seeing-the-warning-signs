**Best of the look_mean2 pipelines (gate, smoothing chosen on validation)**

| budget | fold | chosen on validation | ExtrAnom val caught | ExtrAnom test caught | test normals flagged | thefts caught | MEVA 13 Mar false alarms (per day) | street test half false alarms (hours, per day) |
|---|---|---|---|---|---|---|---|---|
| 10 | A | look_mean2_g8 | 46/65 | 72/93 | 0/59 | 20/36 | 3 (3.3) | 0 (4.0 h, 0.0) |
| 10 | B | look_mean2_g8 | 49/65 | 82/93 | 2/59 | 28/36 | 16 (17.7) | 19 (3.0 h, 153.7) |
| 10 | **both** | | | 77.0/93 (mean) | 1.0 (mean) | 24.0/36 (mean) | 10.5 per day (mean) | 19 in 7.0 h = 65.3 per day |
| 20 | A | look_mean2_g8 | 46/65 | 76/93 | 1/59 | 21/36 | 4 (4.4) | 0 (4.0 h, 0.0) |
| 20 | B | look_mean2_g8 | 50/65 | 83/93 | 2/59 | 28/36 | 17 (18.8) | 20 (3.0 h, 161.8) |
| 20 | **both** | | | 79.5/93 (mean) | 1.5 (mean) | 24.5/36 (mean) | 11.6 per day (mean) | 20 in 7.0 h = 68.7 per day |
| 30 | A | look_mean2_g8 | 46/65 | 77/93 | 1/59 | 21/36 | 4 (4.4) | 0 (4.0 h, 0.0) |
| 30 | B | look_mean2_g8 | 52/65 | 83/93 | 2/59 | 28/36 | 21 (23.2) | 27 (3.0 h, 218.4) |
| 30 | **both** | | | 80.0/93 (mean) | 1.5 (mean) | 24.5/36 (mean) | 13.8 per day (mean) | 27 in 7.0 h = 92.7 per day |
