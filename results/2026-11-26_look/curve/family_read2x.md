**Best of the read2x pipelines (gate, smoothing chosen on validation)**

| budget | fold | chosen on validation | ExtrAnom val caught | ExtrAnom test caught | test normals flagged | thefts caught | MEVA 13 Mar false alarms (per day) | street test half false alarms (hours, per day) |
|---|---|---|---|---|---|---|---|---|
| 10 | A | read2x_g8 | 35/65 | 68/93 | 0/59 | 24/36 | 0 (0.0) | 0 (4.0 h, 0.0) |
| 10 | B | read2x_g8 | 43/65 | 72/93 | 0/59 | 24/36 | 0 (0.0) | 3 (3.0 h, 24.3) |
| 10 | **both** | | | 70.0/93 (mean) | 0.0 (mean) | 24.0/36 (mean) | 0.0 per day (mean) | 3 in 7.0 h = 10.3 per day |
| 20 | A | read2x_g8 | 42/65 | 72/93 | 0/59 | 24/36 | 0 (0.0) | 0 (4.0 h, 0.0) |
| 20 | B | read2x_g8 | 45/65 | 75/93 | 0/59 | 26/36 | 0 (0.0) | 7 (3.0 h, 56.6) |
| 20 | **both** | | | 73.5/93 (mean) | 0.0 (mean) | 25.0/36 (mean) | 0.0 per day (mean) | 7 in 7.0 h = 24.0 per day |
| 30 | A | read2x_g8 | 42/65 | 72/93 | 0/59 | 24/36 | 0 (0.0) | 0 (4.0 h, 0.0) |
| 30 | B | read2x_g8 | 46/65 | 76/93 | 0/59 | 26/36 | 0 (0.0) | 7 (3.0 h, 56.6) |
| 30 | **both** | | | 74.0/93 (mean) | 0.0 (mean) | 25.0/36 (mean) | 0.0 per day (mean) | 7 in 7.0 h = 24.0 per day |
