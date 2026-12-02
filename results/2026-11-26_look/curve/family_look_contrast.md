**Best of the look_contrast pipelines (gate, smoothing chosen on validation)**

| budget | fold | chosen on validation | ExtrAnom val caught | ExtrAnom test caught | test normals flagged | thefts caught | MEVA 13 Mar false alarms (per day) | street test half false alarms (hours, per day) |
|---|---|---|---|---|---|---|---|---|
| 10 | A | look_contrast_g9 | 19/65 | 29/93 | 0/59 | 10/36 | 0 (0.0) | 0 (4.0 h, 0.0) |
| 10 | B | look_contrast_g8 | 30/65 | 54/93 | 0/59 | 15/36 | 3 (3.3) | 5 (3.0 h, 40.4) |
| 10 | **both** | | | 41.5/93 (mean) | 0.0 (mean) | 12.5/36 (mean) | 1.7 per day (mean) | 5 in 7.0 h = 17.2 per day |
| 20 | A | look_contrast_g9 | 19/65 | 36/93 | 0/59 | 12/36 | 0 (0.0) | 0 (4.0 h, 0.0) |
| 20 | B | look_contrast_g8 | 34/65 | 58/93 | 0/59 | 19/36 | 6 (6.6) | 9 (3.0 h, 72.8) |
| 20 | **both** | | | 47.0/93 (mean) | 0.0 (mean) | 15.5/36 (mean) | 3.3 per day (mean) | 9 in 7.0 h = 30.9 per day |
| 30 | A | look_contrast_g9 | 28/65 | 46/93 | 0/59 | 14/36 | 0 (0.0) | 0 (4.0 h, 0.0) |
| 30 | B | look_contrast_g8 | 34/65 | 58/93 | 0/59 | 19/36 | 6 (6.6) | 9 (3.0 h, 72.8) |
| 30 | **both** | | | 52.0/93 (mean) | 0.0 (mean) | 16.5/36 (mean) | 3.3 per day (mean) | 9 in 7.0 h = 30.9 per day |
