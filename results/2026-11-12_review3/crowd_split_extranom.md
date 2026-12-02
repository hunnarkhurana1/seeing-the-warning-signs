Crowd level = people in view per frame, over frames with anyone in view. Training median 1.94; isolated <= 1.94, crowded >= 1.94; seed 0.

| people per frame | 0-1 | 1-2 | 2-3 | 3-5 | 5-8 | 8-12 | over 12 | none |
|---|---|---|---|---|---|---|---|---|
| train videos | 91 | 201 | 113 | 84 | 33 | 6 | 5 | 21 |
| val videos | 8 | 26 | 17 | 13 | 4 | 4 | 2 | 4 |
| test videos | 24 | 53 | 30 | 21 | 17 | 5 | 5 | 4 |

| set | part | videos | hours | windows | incident windows | videos with an incident | incidents | mean crowd level |
|---|---|---|---|---|---|---|---|---|
| iso | train | 263 | 1.24 | 1982 | 1523 | 182 | 182 | 1.25 |
| crowd | train | 263 | 0.82 | 1239 | 741 | 147 | 147 | 3.70 |
| mixed | train | 263 | 0.97 | 1495 | 1071 | 165 | 165 | 2.48 |
| iso | val | 34 | 0.15 | 232 | 177 | 24 | 24 | 1.17 |
| crowd | val | 34 | 0.10 | 151 | 83 | 19 | 19 | 4.26 |
| mixed | val | 34 | 0.13 | 195 | 128 | 22 | 22 | 2.33 |
| iso | test | 71 | 0.24 | 358 | 280 | 53 | 53 | 1.22 |
| crowd | test | 88 | 0.32 | 504 | 304 | 47 | 47 | 4.55 |
| mixed | test | 142 | 0.47 | 720 | 486 | 91 | 91 | 2.79 |
| all | test | 159 | 0.56 | 862 | 584 | 100 | 100 | 3.06 |
