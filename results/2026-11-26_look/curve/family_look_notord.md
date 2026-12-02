**Best of the look_notord pipelines (gate, smoothing chosen on validation)**

| budget | fold | chosen on validation | ExtrAnom val caught | ExtrAnom test caught | test normals flagged | thefts caught | MEVA 13 Mar false alarms (per day) | street test half false alarms (hours, per day) |
|---|---|---|---|---|---|---|---|---|
| 10 | A | look_notord_g8 | 47/65 | 77/93 | 1/59 | 23/36 | 5 (5.5) | 0 (4.0 h, 0.0) |
| 10 | B | look_notord_g8 | 49/65 | 84/93 | 2/59 | 27/36 | 14 (15.5) | 6 (3.0 h, 48.5) |
| 10 | **both** | | | 80.5/93 (mean) | 1.5 (mean) | 25.0/36 (mean) | 10.5 per day (mean) | 6 in 7.0 h = 20.6 per day |
| 20 | A | look_notord_g8 | 47/65 | 77/93 | 1/59 | 23/36 | 5 (5.5) | 0 (4.0 h, 0.0) |
| 20 | B | look_notord_g8 | 50/65 | 84/93 | 2/59 | 28/36 | 18 (19.9) | 12 (3.0 h, 97.1) |
| 20 | **both** | | | 80.5/93 (mean) | 1.5 (mean) | 25.5/36 (mean) | 12.7 per day (mean) | 12 in 7.0 h = 41.2 per day |
| 30 | A | look_notord_g8 | 47/65 | 77/93 | 1/59 | 24/36 | 5 (5.5) | 0 (4.0 h, 0.0) |
| 30 | B | look_notord_g8 | 51/65 | 84/93 | 2/59 | 28/36 | 19 (21.0) | 13 (3.0 h, 105.1) |
| 30 | **both** | | | 80.5/93 (mean) | 1.5 (mean) | 26.0/36 (mean) | 13.2 per day (mean) | 13 in 7.0 h = 44.6 per day |
