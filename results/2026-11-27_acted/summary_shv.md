**Unseen videos** (lines set on our validation data for 30 false alarms per camera-day; nothing set on these videos). caught = a window of the video reaches the line.

| system | fold | line | incident videos caught | harassment | incident videos that reach the checker | normal videos flagged | false alarms on the normal videos |
|---|---|---|---|---|---|---|---|
| chosen on validation (read2_g8) | A | 0.477 | 3/282 | 3/282 | 76/282 | 1/318 | 1 in 0.39 h = 2.6 per hour (61 per camera-day) |
| also (look_notord_g8) | A | 0.731 | 7/282 | 7/282 | 76/282 | 5/318 | 5 in 0.39 h = 12.8 per hour (307 per camera-day) |
| also (look_mean2_g8) | A | 0.608 | 3/282 | 3/282 | 76/282 | 2/318 | 2 in 0.39 h = 5.1 per hour (123 per camera-day) |
| chosen on validation (look_mean2_g8) | B | 0.335 | 8/282 | 8/282 | 76/282 | 6/318 | 6 in 0.39 h = 15.3 per hour (368 per camera-day) |
| also (read2_g8) | B | 0.513 | 3/282 | 3/282 | 76/282 | 1/318 | 1 in 0.39 h = 2.6 per hour (61 per camera-day) |
| also (look_notord_g8) | B | 0.500 | 10/282 | 10/282 | 76/282 | 9/318 | 9 in 0.39 h = 23.0 per hour (552 per camera-day) |

Videos with no window at all (nobody tracked): 0 of 600.
