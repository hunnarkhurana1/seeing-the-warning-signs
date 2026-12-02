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

**The best before today (agree_gate_g9_s)**

| budget | fold | chosen on validation | ExtrAnom val caught | ExtrAnom test caught | test normals flagged | thefts caught | MEVA 13 Mar false alarms (per day) | street test half false alarms (hours, per day) |
|---|---|---|---|---|---|---|---|---|
| 10 | A | agree_gate_g9_s | 36/65 | 44/93 | 0/59 | 18/36 | 4 (4.4) | 4 (4.0 h, 23.9) |
| 10 | B | agree_gate_g9_s | 11/65 | 16/93 | 0/59 | 8/36 | 0 (0.0) | 0 (3.0 h, 0.0) |
| 10 | **both** | | | 30.0/93 (mean) | 0.0 (mean) | 13.0/36 (mean) | 2.2 per day (mean) | 4 in 7.0 h = 13.7 per day |
| 20 | A | agree_gate_g9_s | 36/65 | 44/93 | 0/59 | 18/36 | 4 (4.4) | 4 (4.0 h, 23.9) |
| 20 | B | agree_gate_g9_s | 17/65 | 20/93 | 0/59 | 8/36 | 0 (0.0) | 0 (3.0 h, 0.0) |
| 20 | **both** | | | 32.0/93 (mean) | 0.0 (mean) | 13.0/36 (mean) | 2.2 per day (mean) | 4 in 7.0 h = 13.7 per day |
| 30 | A | agree_gate_g9_s | 42/65 | 55/93 | 0/59 | 20/36 | 8 (8.8) | 4 (4.0 h, 23.9) |
| 30 | B | agree_gate_g9_s | 39/65 | 52/93 | 0/59 | 18/36 | 6 (6.6) | 3 (3.0 h, 24.3) |
| 30 | **both** | | | 53.5/93 (mean) | 0.0 (mean) | 19.0/36 (mean) | 7.7 per day (mean) | 7 in 7.0 h = 24.0 per day |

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

**Best of the read1_ pipelines (gate, smoothing chosen on validation)**

| budget | fold | chosen on validation | ExtrAnom val caught | ExtrAnom test caught | test normals flagged | thefts caught | MEVA 13 Mar false alarms (per day) | street test half false alarms (hours, per day) |
|---|---|---|---|---|---|---|---|---|
| 10 | A | read1_g8 | 43/65 | 70/93 | 0/59 | 20/36 | 2 (2.2) | 0 (4.0 h, 0.0) |
| 10 | B | read1_g8 | 47/65 | 78/93 | 0/59 | 27/36 | 6 (6.6) | 10 (3.0 h, 80.9) |
| 10 | **both** | | | 74.0/93 (mean) | 0.0 (mean) | 23.5/36 (mean) | 4.4 per day (mean) | 10 in 7.0 h = 34.3 per day |
| 20 | A | read1_g8 | 46/65 | 73/93 | 0/59 | 20/36 | 4 (4.4) | 0 (4.0 h, 0.0) |
| 20 | B | read1_g8 | 48/65 | 79/93 | 1/59 | 28/36 | 8 (8.8) | 19 (3.0 h, 153.7) |
| 20 | **both** | | | 76.0/93 (mean) | 0.5 (mean) | 24.0/36 (mean) | 6.6 per day (mean) | 19 in 7.0 h = 65.3 per day |
| 30 | A | read1_g8 | 46/65 | 73/93 | 0/59 | 21/36 | 4 (4.4) | 0 (4.0 h, 0.0) |
| 30 | B | read1_g8 | 48/65 | 79/93 | 1/59 | 28/36 | 8 (8.8) | 19 (3.0 h, 153.7) |
| 30 | **both** | | | 76.0/93 (mean) | 0.5 (mean) | 24.5/36 (mean) | 6.6 per day (mean) | 19 in 7.0 h = 65.3 per day |

**Best of the read2_ pipelines (gate, smoothing chosen on validation)**

| budget | fold | chosen on validation | ExtrAnom val caught | ExtrAnom test caught | test normals flagged | thefts caught | MEVA 13 Mar false alarms (per day) | street test half false alarms (hours, per day) |
|---|---|---|---|---|---|---|---|---|
| 10 | A | read2_g8 | 51/65 | 79/93 | 0/59 | 27/36 | 11 (12.1) | 0 (4.0 h, 0.0) |
| 10 | B | read2_g8 | 50/65 | 79/93 | 0/59 | 26/36 | 4 (4.4) | 0 (3.0 h, 0.0) |
| 10 | **both** | | | 79.0/93 (mean) | 0.0 (mean) | 26.5/36 (mean) | 8.3 per day (mean) | 0 in 7.0 h = 0.0 per day |
| 20 | A | read2_g8 | 52/65 | 81/93 | 0/59 | 28/36 | 13 (14.3) | 1 (4.0 h, 6.0) |
| 20 | B | read2_g8 | 51/65 | 81/93 | 0/59 | 28/36 | 8 (8.8) | 1 (3.0 h, 8.1) |
| 20 | **both** | | | 81.0/93 (mean) | 0.0 (mean) | 28.0/36 (mean) | 11.6 per day (mean) | 2 in 7.0 h = 6.9 per day |
| 30 | A | read2_g8 | 52/65 | 81/93 | 0/59 | 28/36 | 13 (14.3) | 2 (4.0 h, 11.9) |
| 30 | B | read2_g8 | 51/65 | 81/93 | 0/59 | 28/36 | 8 (8.8) | 1 (3.0 h, 8.1) |
| 30 | **both** | | | 81.0/93 (mean) | 0.0 (mean) | 28.0/36 (mean) | 11.6 per day (mean) | 3 in 7.0 h = 10.3 per day |
