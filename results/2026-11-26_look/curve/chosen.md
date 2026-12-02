**Chosen on validation, every pipeline competing** (second look: hi_std)

| budget | fold | chosen on validation | ExtrAnom val caught | ExtrAnom test caught | test normals flagged | thefts caught | MEVA 13 Mar false alarms (per day) | street test half false alarms (hours, per day) |
|---|---|---|---|---|---|---|---|---|
| 10 | A | read2_g8 | 51/65 | 79/93 | 0/59 | 27/36 | 11 (12.1) | 0 (4.0 h, 0.0) |
| 10 | B | read2_g8 | 50/65 | 79/93 | 0/59 | 26/36 | 4 (4.4) | 0 (3.0 h, 0.0) |
| 10 | **both** | | | 79.0/93 (mean) | 0.0 (mean) | 26.5/36 (mean) | 8.3 per day (mean) | 0 in 7.0 h = 0.0 per day |
| 20 | A | read2_g8 | 52/65 | 81/93 | 0/59 | 28/36 | 13 (14.3) | 1 (4.0 h, 6.0) |
| 20 | B | read2_g8 | 51/65 | 81/93 | 0/59 | 28/36 | 8 (8.8) | 1 (3.0 h, 8.1) |
| 20 | **both** | | | 81.0/93 (mean) | 0.0 (mean) | 28.0/36 (mean) | 11.6 per day (mean) | 2 in 7.0 h = 6.9 per day |
| 30 | A | read2_g8 | 52/65 | 81/93 | 0/59 | 28/36 | 13 (14.3) | 2 (4.0 h, 11.9) |
| 30 | B | look_mean2_g8 | 52/65 | 83/93 | 2/59 | 28/36 | 21 (23.2) | 27 (3.0 h, 218.4) |
| 30 | **both** | | | 82.0/93 (mean) | 1.0 (mean) | 28.0/36 (mean) | 18.8 per day (mean) | 29 in 7.0 h = 99.6 per day |
