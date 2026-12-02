Crowd level = people in view per frame, over frames with anyone in view. Training median 1.83; isolated <= 1.83, crowded >= 1.83; seed 0.

| people per frame | 0-1 | 1-2 | 2-3 | 3-5 | 5-8 | 8-12 | over 12 | none |
|---|---|---|---|---|---|---|---|---|
| train videos | 21 | 96 | 58 | 17 | 1 | 0 | 0 | 7 |
| val videos | 4 | 27 | 15 | 3 | 0 | 0 | 0 | 1 |
| test videos | 13 | 75 | 54 | 12 | 1 | 0 | 0 | 7 |

| set | part | videos | hours | windows | incident windows | videos with an incident | incidents | mean crowd level |
|---|---|---|---|---|---|---|---|---|
| iso | train | 96 | 2.38 | 4191 | 213 | 26 | 37 | 1.28 |
| crowd | train | 96 | 2.54 | 4481 | 337 | 38 | 52 | 2.55 |
| mixed | train | 96 | 2.31 | 4064 | 215 | 32 | 39 | 1.91 |
| iso | val | 23 | 0.69 | 1225 | 45 | 5 | 6 | 1.28 |
| crowd | val | 23 | 0.58 | 1014 | 59 | 10 | 11 | 2.38 |
| mixed | val | 23 | 0.69 | 1222 | 54 | 7 | 8 | 1.85 |
| iso | test | 84 | 2.07 | 3638 | 129 | 23 | 25 | 1.24 |
| crowd | test | 78 | 1.97 | 3459 | 355 | 29 | 46 | 2.60 |
| mixed | test | 156 | 3.94 | 6931 | 478 | 50 | 69 | 1.92 |
| all | test | 162 | 4.03 | 7097 | 484 | 52 | 71 | 1.90 |
