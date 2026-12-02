**Best of the look_agree pipelines (gate, smoothing chosen on validation)**

| budget | fold | chosen on validation | ExtrAnom val caught | ExtrAnom test caught | test normals flagged | thefts caught | MEVA 13 Mar false alarms (per day) | street test half false alarms (hours, per day) |
|---|---|---|---|---|---|---|---|---|
| 10 | A | look_agree_g9 | 24/65 | 44/93 | 0/59 | 14/36 | 0 (0.0) | 0 (4.0 h, 0.0) |
| 10 | B | look_agree_g9 | 26/65 | 51/93 | 0/59 | 17/36 | 2 (2.2) | 2 (3.0 h, 16.2) |
| 10 | **both** | | | 47.5/93 (mean) | 0.0 (mean) | 15.5/36 (mean) | 1.1 per day (mean) | 2 in 7.0 h = 6.9 per day |
| 20 | A | look_agree_g9 | 25/65 | 49/93 | 0/59 | 16/36 | 0 (0.0) | 0 (4.0 h, 0.0) |
| 20 | B | look_agree_g8 | 37/65 | 70/93 | 0/59 | 23/36 | 6 (6.6) | 13 (3.0 h, 105.1) |
| 20 | **both** | | | 59.5/93 (mean) | 0.0 (mean) | 19.5/36 (mean) | 3.3 per day (mean) | 13 in 7.0 h = 44.6 per day |
| 30 | A | look_agree_g9 | 25/65 | 49/93 | 0/59 | 16/36 | 0 (0.0) | 0 (4.0 h, 0.0) |
| 30 | B | look_agree_g8 | 38/65 | 71/93 | 0/59 | 23/36 | 7 (7.7) | 17 (3.0 h, 137.5) |
| 30 | **both** | | | 60.0/93 (mean) | 0.0 (mean) | 19.5/36 (mean) | 3.9 per day (mean) | 17 in 7.0 h = 58.4 per day |
