**Unseen videos** (lines set on our validation data for 30 false alarms per camera-day; nothing set on these videos). caught = a window of the video reaches the line.

| system | fold | line | incident videos caught | Abuse | Assault | Fighting | Robbery | incident videos that reach the checker | normal videos flagged | false alarms on the normal videos |
|---|---|---|---|---|---|---|---|---|---|---|
| trained scorer (read2_g8) | A | 0.477 | 83/100 | 13/25 | 25/25 | 23/25 | 22/25 | 98/100 | 2/60 | 2 in 1.13 h = 1.8 per hour (42 per camera-day) |
| + friendly negatives (read2f_g8) | A | 0.678 | 69/100 | 11/25 | 21/25 | 20/25 | 17/25 | 98/100 | 1/60 | 1 in 1.13 h = 0.9 per hour (21 per camera-day) |
| trained scorer (read2_g8) | B | 0.513 | 83/100 | 13/25 | 25/25 | 23/25 | 22/25 | 98/100 | 2/60 | 2 in 1.13 h = 1.8 per hour (42 per camera-day) |
| + friendly negatives (read2f_g8) | B | 0.517 | 78/100 | 13/25 | 22/25 | 22/25 | 21/25 | 98/100 | 1/60 | 1 in 1.13 h = 0.9 per hour (21 per camera-day) |

Videos with no window at all (nobody tracked): 0 of 160.
