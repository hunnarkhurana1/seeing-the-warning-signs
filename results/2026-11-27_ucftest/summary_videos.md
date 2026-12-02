**Unseen videos** (lines set on our validation data for 30 false alarms per camera-day; nothing set on these videos). caught = a window of the video reaches the line.

| system | fold | line | incident videos caught | Abuse | Arrest | Arson | Assault | Burglary | Explosion | Fighting | RoadAccidents | Robbery | Shooting | Shoplifting | Stealing | Vandalism | incident videos that reach the checker | normal videos flagged | false alarms on the normal videos |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| chosen on validation (read2_g8) | A | 0.477 | 81/140 | 0/2 | 5/5 | 3/9 | 3/3 | 4/13 | 10/21 | 5/5 | 10/23 | 5/5 | 18/23 | 12/21 | 4/5 | 2/5 | 131/140 | 13/150 | 23 in 5.97 h = 3.9 per hour (92 per camera-day) |
| also (look_notord_g8) | A | 0.731 | 96/140 | 0/2 | 5/5 | 4/9 | 3/3 | 7/13 | 11/21 | 5/5 | 13/23 | 5/5 | 20/23 | 15/21 | 4/5 | 4/5 | 131/140 | 11/150 | 25 in 5.97 h = 4.2 per hour (101 per camera-day) |
| also (look_mean2_g8) | A | 0.608 | 86/140 | 0/2 | 5/5 | 4/9 | 3/3 | 5/13 | 11/21 | 5/5 | 9/23 | 5/5 | 19/23 | 14/21 | 4/5 | 2/5 | 131/140 | 7/150 | 14 in 5.97 h = 2.3 per hour (56 per camera-day) |
| chosen on validation (look_mean2_g8) | B | 0.335 | 100/140 | 0/2 | 5/5 | 5/9 | 3/3 | 7/13 | 11/21 | 5/5 | 16/23 | 5/5 | 20/23 | 16/21 | 4/5 | 3/5 | 131/140 | 19/150 | 40 in 5.97 h = 6.7 per hour (161 per camera-day) |
| also (read2_g8) | B | 0.513 | 80/140 | 0/2 | 5/5 | 3/9 | 3/3 | 4/13 | 10/21 | 5/5 | 10/23 | 5/5 | 18/23 | 12/21 | 3/5 | 2/5 | 131/140 | 11/150 | 20 in 5.97 h = 3.4 per hour (80 per camera-day) |
| also (look_notord_g8) | B | 0.500 | 101/140 | 0/2 | 5/5 | 5/9 | 3/3 | 7/13 | 11/21 | 5/5 | 16/23 | 5/5 | 20/23 | 16/21 | 4/5 | 4/5 | 131/140 | 18/150 | 44 in 5.97 h = 7.4 per hour (177 per camera-day) |

Videos with no window at all (nobody tracked): 0 of 290.
