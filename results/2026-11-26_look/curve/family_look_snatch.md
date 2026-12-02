**Best of the look_snatch pipelines (gate, smoothing chosen on validation)**

| budget | fold | chosen on validation | ExtrAnom val caught | ExtrAnom test caught | test normals flagged | thefts caught | MEVA 13 Mar false alarms (per day) | street test half false alarms (hours, per day) |
|---|---|---|---|---|---|---|---|---|
| 10 | A | look_snatch_g9 | 19/65 | 34/93 | 0/59 | 15/36 | 0 (0.0) | 0 (4.0 h, 0.0) |
| 10 | B | look_snatch_g8 | 31/65 | 54/93 | 0/59 | 17/36 | 1 (1.1) | 8 (3.0 h, 64.7) |
| 10 | **both** | | | 44.0/93 (mean) | 0.0 (mean) | 16.0/36 (mean) | 0.6 per day (mean) | 8 in 7.0 h = 27.5 per day |
| 20 | A | look_snatch_g9 | 22/65 | 40/93 | 0/59 | 15/36 | 0 (0.0) | 0 (4.0 h, 0.0) |
| 20 | B | look_snatch_g8 | 36/65 | 61/93 | 0/59 | 22/36 | 6 (6.6) | 18 (3.0 h, 145.6) |
| 20 | **both** | | | 50.5/93 (mean) | 0.0 (mean) | 18.5/36 (mean) | 3.3 per day (mean) | 18 in 7.0 h = 61.8 per day |
| 30 | A | look_snatch_g9 | 27/65 | 43/93 | 0/59 | 15/36 | 0 (0.0) | 0 (4.0 h, 0.0) |
| 30 | B | look_snatch_g8 | 36/65 | 61/93 | 0/59 | 22/36 | 6 (6.6) | 18 (3.0 h, 145.6) |
| 30 | **both** | | | 52.0/93 (mean) | 0.0 (mean) | 18.5/36 (mean) | 3.3 per day (mean) | 18 in 7.0 h = 61.8 per day |
