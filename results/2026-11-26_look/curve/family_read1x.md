**Best of the read1x pipelines (gate, smoothing chosen on validation)**

| budget | fold | chosen on validation | ExtrAnom val caught | ExtrAnom test caught | test normals flagged | thefts caught | MEVA 13 Mar false alarms (per day) | street test half false alarms (hours, per day) |
|---|---|---|---|---|---|---|---|---|
| 10 | A | read1x_g8 | 42/65 | 70/93 | 0/59 | 20/36 | 2 (2.2) | 0 (4.0 h, 0.0) |
| 10 | B | read1x_g8 | 47/65 | 77/93 | 0/59 | 26/36 | 6 (6.6) | 10 (3.0 h, 80.9) |
| 10 | **both** | | | 73.5/93 (mean) | 0.0 (mean) | 23.0/36 (mean) | 4.4 per day (mean) | 10 in 7.0 h = 34.3 per day |
| 20 | A | read1x_g8 | 43/65 | 72/93 | 0/59 | 20/36 | 4 (4.4) | 0 (4.0 h, 0.0) |
| 20 | B | read1x_g8 | 48/65 | 78/93 | 0/59 | 28/36 | 7 (7.7) | 15 (3.0 h, 121.3) |
| 20 | **both** | | | 75.0/93 (mean) | 0.0 (mean) | 24.0/36 (mean) | 6.1 per day (mean) | 15 in 7.0 h = 51.5 per day |
| 30 | A | read1x_g8 | 43/65 | 72/93 | 0/59 | 20/36 | 4 (4.4) | 0 (4.0 h, 0.0) |
| 30 | B | read1x_g8 | 48/65 | 79/93 | 1/59 | 28/36 | 8 (8.8) | 19 (3.0 h, 153.7) |
| 30 | **both** | | | 75.5/93 (mean) | 0.5 (mean) | 24.0/36 (mean) | 6.6 per day (mean) | 19 in 7.0 h = 65.3 per day |
