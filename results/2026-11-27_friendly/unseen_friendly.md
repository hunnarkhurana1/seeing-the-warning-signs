**Unseen videos** (lines set on our validation data for 30 false alarms per camera-day; nothing set on these videos). caught = a window of the video reaches the line.

| system | fold | line | incident videos caught | AIRTLab staged fights | CAVIAR fights | incident videos that reach the checker | normal videos flagged | false alarms on the normal videos |
|---|---|---|---|---|---|---|---|---|
| trained scorer (read2_g8) | A | 0.477 | 4/234 | 1/230 | 3/4 | 113/234 | 3/69 | 3 in 0.18 h = 16.7 per hour (400 per camera-day) |
| + friendly negatives (read2f_g8) | A | 0.678 | 1/234 | 0/230 | 1/4 | 113/234 | 0/69 | 0 in 0.18 h = 0.0 per hour (0 per camera-day) |
| trained scorer (read2_g8) | B | 0.513 | 4/234 | 1/230 | 3/4 | 113/234 | 1/69 | 1 in 0.18 h = 5.6 per hour (133 per camera-day) |
| + friendly negatives (read2f_g8) | B | 0.517 | 2/234 | 0/230 | 2/4 | 113/234 | 0/69 | 0 in 0.18 h = 0.0 per hour (0 per camera-day) |

Videos with no window at all (nobody tracked): 0 of 303.
