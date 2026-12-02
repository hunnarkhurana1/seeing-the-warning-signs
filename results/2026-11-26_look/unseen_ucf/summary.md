**Unseen videos** (lines set on our validation data for 30 false alarms per camera-day; nothing set on these videos). caught = a window of the video reaches the line.

| system | fold | line | incident videos caught | Abuse | Assault | Fighting | Robbery | incident videos that reach the checker | normal videos flagged | false alarms on the normal videos |
|---|---|---|---|---|---|---|---|---|---|---|
| before (agree_gate_g9_s) | A | 0.407 | 70/100 | 10/25 | 23/25 | 22/25 | 15/25 | 96/100 | 1/60 | 1 in 1.13 h = 0.9 per hour (21 per camera-day) |
| new, chosen on validation (read2_g8) | A | 0.477 | 83/100 | 13/25 | 25/25 | 23/25 | 22/25 | 98/100 | 2/60 | 2 in 1.13 h = 1.8 per hour (42 per camera-day) |
| also (look_notord_g8) | A | 0.731 | 92/100 | 20/25 | 25/25 | 25/25 | 22/25 | 98/100 | 4/60 | 5 in 1.13 h = 4.4 per hour (106 per camera-day) |
| also (look_mean2_g8) | A | 0.608 | 91/100 | 19/25 | 25/25 | 25/25 | 22/25 | 98/100 | 2/60 | 2 in 1.13 h = 1.8 per hour (42 per camera-day) |
| before (agree_gate_g9_s) | B | 0.438 | 68/100 | 10/25 | 23/25 | 22/25 | 13/25 | 96/100 | 1/60 | 1 in 1.13 h = 0.9 per hour (21 per camera-day) |
| new, chosen on validation (look_mean2_g8) | B | 0.335 | 92/100 | 20/25 | 25/25 | 25/25 | 22/25 | 98/100 | 6/60 | 8 in 1.13 h = 7.1 per hour (170 per camera-day) |
| also (read2_g8) | B | 0.513 | 83/100 | 13/25 | 25/25 | 23/25 | 22/25 | 98/100 | 2/60 | 2 in 1.13 h = 1.8 per hour (42 per camera-day) |
| also (look_notord_g8) | B | 0.500 | 94/100 | 21/25 | 25/25 | 25/25 | 23/25 | 98/100 | 6/60 | 9 in 1.13 h = 8.0 per hour (191 per camera-day) |

Videos with no window at all (nobody tracked): 0 of 160.
