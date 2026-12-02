Tracker comparison (2026-10-28 15:55)

- MOT17 MOT17-02-FRCNN: 600 frames, 62 people, 18581 boxes; share covered by a detection with the ground truth moved -25/-5/0/+5/+25 frames: 0.07 0.17 0.20 0.17 0.07
- MOT17 MOT17-04-FRCNN: 1050 frames, 83 people, 47557 boxes; share covered by a detection with the ground truth moved -25/-5/0/+5/+25 frames: 0.24 0.40 0.41 0.41 0.24
- MOT17 MOT17-09-FRCNN: 525 frames, 26 people, 5325 boxes; share covered by a detection with the ground truth moved -25/-5/0/+5/+25 frames: 0.28 0.66 0.78 0.64 0.27
- MOT20 MOT20-01: 429 frames, 74 people, 19870 boxes; share covered by a detection with the ground truth moved -25/-5/0/+5/+25 frames: 0.09 0.25 0.28 0.25 0.10
- MOT20 MOT20-02: 2782 frames, 270 people, 154742 boxes; share covered by a detection with the ground truth moved -25/-5/0/+5/+25 frames: 0.08 0.23 0.26 0.25 0.08
- MOT20 MOT20-03: 2405 frames, 702 people, 313658 boxes; share covered by a detection with the ground truth moved -25/-5/0/+5/+25 frames: 0.01 0.06 0.06 0.06 0.01
- MOT20 MOT20-05: 3315 frames, 1169 people, 646344 boxes; share covered by a detection with the ground truth moved -25/-5/0/+5/+25 frames: 0.02 0.04 0.05 0.05 0.02
- behave_1-11200: left out (its ground truth drifts against the video)
- BEHAVE behave_18000-23700: 5701 frames, 8 people, 16447 boxes; share covered by a detection with the ground truth moved -25/-5/0/+5/+25 frames: 0.37 0.52 0.64 0.51 0.37
- BEHAVE behave_24300-35200: 10901 frames, 2 people, 512 boxes; share covered by a detection with the ground truth moved -25/-5/0/+5/+25 frames: 0.00 0.55 0.96 0.42 0.00
- BEHAVE behave_35450-47160: 11711 frames, 5 people, 4909 boxes; share covered by a detection with the ground truth moved -25/-5/0/+5/+25 frames: 0.27 0.48 0.67 0.45 0.23
- BEHAVE behave_47300-58400: 11101 frames, 5 people, 9042 boxes; share covered by a detection with the ground truth moved -25/-5/0/+5/+25 frames: 0.34 0.59 0.69 0.56 0.32
- BEHAVE behave_59800-66750: 7410 frames, 5 people, 5375 boxes; share covered by a detection with the ground truth moved -25/-5/0/+5/+25 frames: 0.23 0.48 0.57 0.46 0.21
- BEHAVE behave_67210-76800: 9591 frames, 5 people, 5382 boxes; share covered by a detection with the ground truth moved -25/-5/0/+5/+25 frames: 0.22 0.57 0.71 0.55 0.20

found: share of labelled boxes matched by a tracked box. ID recall: share matched by the person's main ID. Both ignore boxes on unlabelled people.

| dataset | tracker | IDF1 | ID recall | found | MOTA | ID switches | switches per 1k found | IDs per person | frames/s |
|---|---|---|---|---|---|---|---|---|---|
| BEHAVE | ByteTrack, current settings | 0.179 | 0.304 | 0.595 | -1.210 | 251 | 10.1 | 8.63 | 2843 |
| BEHAVE | ByteTrack, current settings + stitching | 0.188 | 0.320 | 0.595 | -1.208 | 175 | 7.1 | 5.90 | 2833 |
| BEHAVE | ByteTrack, low boxes only | 0.177 | 0.314 | 0.629 | -1.286 | 228 | 8.7 | 8.13 | 2525 |
| BEHAVE | ByteTrack, low boxes only + stitching | 0.181 | 0.320 | 0.629 | -1.285 | 163 | 6.2 | 5.77 | 2517 |
| BEHAVE | ByteTrack, 4 s memory only | 0.180 | 0.305 | 0.595 | -1.213 | 253 | 10.2 | 8.50 | 2883 |
| BEHAVE | ByteTrack, 4 s memory only + stitching | 0.187 | 0.317 | 0.595 | -1.211 | 190 | 7.7 | 6.17 | 2874 |
| BEHAVE | ByteTrack, tuned (both) | 0.177 | 0.314 | 0.629 | -1.288 | 228 | 8.7 | 8.03 | 2698 |
| BEHAVE | ByteTrack, tuned (both) + stitching | 0.178 | 0.314 | 0.629 | -1.287 | 171 | 6.5 | 5.93 | 2689 |
| BEHAVE | OC-SORT | 0.171 | 0.313 | 0.651 | -1.368 | 208 | 7.7 | 6.73 | 751 |
| BEHAVE | OC-SORT + stitching | 0.175 | 0.320 | 0.651 | -1.368 | 193 | 7.1 | 6.03 | 751 |
| BEHAVE | BoT-SORT, motion only | 0.193 | 0.314 | 0.558 | -1.138 | 115 | 4.9 | 4.90 | 904 |
| BEHAVE | BoT-SORT, motion only + stitching | 0.194 | 0.315 | 0.558 | -1.138 | 101 | 4.3 | 4.41 | 904 |
| BEHAVE | BoT-SORT + appearance | 0.177 | 0.319 | 0.647 | -1.311 | 211 | 7.8 | 7.53 | 742 |
| BEHAVE | BoT-SORT + appearance + stitching | 0.179 | 0.323 | 0.647 | -1.310 | 169 | 6.3 | 5.77 | 741 |
| BEHAVE | Deep OC-SORT (appearance) | 0.189 | 0.313 | 0.569 | -1.180 | 171 | 7.2 | 6.13 | 690 |
| BEHAVE | Deep OC-SORT (appearance) + stitching | 0.189 | 0.313 | 0.569 | -1.180 | 151 | 6.4 | 5.27 | 690 |
| BEHAVE | StrongSORT (appearance) | 0.192 | 0.330 | 0.609 | -1.224 | 290 | 11.4 | 6.10 | 618 |
| BEHAVE | StrongSORT (appearance) + stitching | 0.193 | 0.331 | 0.609 | -1.224 | 284 | 11.2 | 5.80 | 618 |
| BEHAVE | ByteTrack, current settings, 1 frame in 2 | 0.182 | 0.304 | 0.577 | -1.209 | 222 | 18.5 | 8.03 | 2913 |
| BEHAVE | ByteTrack, current settings, 1 frame in 2 + stitching | 0.192 | 0.321 | 0.577 | -1.205 | 142 | 11.8 | 5.20 | 2898 |
| BEHAVE | ByteTrack, low boxes only, 1 frame in 2 | 0.180 | 0.313 | 0.610 | -1.274 | 203 | 16.0 | 7.47 | 2749 |
| BEHAVE | ByteTrack, low boxes only, 1 frame in 2 + stitching | 0.189 | 0.329 | 0.610 | -1.271 | 139 | 10.9 | 5.23 | 2737 |
| BEHAVE | ByteTrack, 4 s memory only, 1 frame in 2 | 0.182 | 0.304 | 0.577 | -1.209 | 221 | 18.4 | 7.97 | 2788 |
| BEHAVE | ByteTrack, 4 s memory only, 1 frame in 2 + stitching | 0.192 | 0.321 | 0.577 | -1.206 | 145 | 12.1 | 5.27 | 2776 |
| BEHAVE | ByteTrack, tuned (both), 1 frame in 2 | 0.180 | 0.313 | 0.610 | -1.275 | 204 | 16.0 | 7.47 | 2706 |
| BEHAVE | ByteTrack, tuned (both), 1 frame in 2 + stitching | 0.189 | 0.329 | 0.610 | -1.272 | 143 | 11.2 | 5.37 | 2693 |
| BEHAVE | OC-SORT, 1 frame in 2 | 0.179 | 0.324 | 0.635 | -1.353 | 175 | 13.2 | 6.07 | 823 |
| BEHAVE | OC-SORT, 1 frame in 2 + stitching | 0.182 | 0.330 | 0.635 | -1.353 | 160 | 12.1 | 5.47 | 823 |
| BEHAVE | BoT-SORT, motion only, 1 frame in 2 | 0.197 | 0.310 | 0.512 | -1.132 | 96 | 9.0 | 4.28 | 956 |
| BEHAVE | BoT-SORT, motion only, 1 frame in 2 + stitching | 0.201 | 0.317 | 0.512 | -1.131 | 83 | 7.8 | 3.79 | 955 |
| BEHAVE | BoT-SORT + appearance, 1 frame in 2 | 0.180 | 0.320 | 0.631 | -1.305 | 209 | 15.9 | 7.70 | 756 |
| BEHAVE | BoT-SORT + appearance, 1 frame in 2 + stitching | 0.189 | 0.335 | 0.631 | -1.303 | 156 | 11.9 | 5.67 | 755 |
| BEHAVE | Deep OC-SORT (appearance), 1 frame in 2 | 0.187 | 0.305 | 0.551 | -1.169 | 136 | 11.8 | 5.30 | 679 |
| BEHAVE | Deep OC-SORT (appearance), 1 frame in 2 + stitching | 0.188 | 0.308 | 0.551 | -1.168 | 124 | 10.8 | 4.83 | 679 |
| BEHAVE | StrongSORT (appearance), 1 frame in 2 | 0.195 | 0.332 | 0.596 | -1.222 | 176 | 14.2 | 5.30 | 631 |
| BEHAVE | StrongSORT (appearance), 1 frame in 2 + stitching | 0.195 | 0.331 | 0.596 | -1.222 | 172 | 13.9 | 5.13 | 631 |
| MOT17 | ByteTrack, current settings | 0.431 | 0.296 | 0.350 | 0.323 | 101 | 4.0 | 2.00 | 784 |
| MOT17 | ByteTrack, current settings + stitching | 0.434 | 0.298 | 0.350 | 0.323 | 64 | 2.6 | 1.58 | 776 |
| MOT17 | ByteTrack, low boxes only | 0.451 | 0.317 | 0.375 | 0.343 | 88 | 3.3 | 1.87 | 777 |
| MOT17 | ByteTrack, low boxes only + stitching | 0.456 | 0.321 | 0.375 | 0.343 | 57 | 2.1 | 1.52 | 771 |
| MOT17 | ByteTrack, 4 s memory only | 0.431 | 0.296 | 0.350 | 0.323 | 93 | 3.7 | 1.91 | 799 |
| MOT17 | ByteTrack, 4 s memory only + stitching | 0.428 | 0.295 | 0.350 | 0.324 | 62 | 2.5 | 1.55 | 793 |
| MOT17 | ByteTrack, tuned (both) | 0.452 | 0.318 | 0.375 | 0.343 | 85 | 3.2 | 1.83 | 715 |
| MOT17 | ByteTrack, tuned (both) + stitching | 0.449 | 0.316 | 0.375 | 0.344 | 62 | 2.3 | 1.56 | 710 |
| MOT17 | OC-SORT | 0.487 | 0.348 | 0.395 | 0.362 | 82 | 2.9 | 1.73 | 225 |
| MOT17 | OC-SORT + stitching | 0.471 | 0.336 | 0.395 | 0.363 | 65 | 2.3 | 1.53 | 224 |
| MOT17 | BoT-SORT, motion only | 0.418 | 0.275 | 0.300 | 0.283 | 44 | 2.1 | 1.51 | 429 |
| MOT17 | BoT-SORT, motion only + stitching | 0.401 | 0.264 | 0.300 | 0.283 | 34 | 1.6 | 1.32 | 428 |
| MOT17 | BoT-SORT + appearance | 0.481 | 0.340 | 0.385 | 0.354 | 97 | 3.5 | 1.87 | 347 |
| MOT17 | BoT-SORT + appearance + stitching | 0.458 | 0.324 | 0.385 | 0.355 | 77 | 2.8 | 1.61 | 338 |
| MOT17 | Deep OC-SORT (appearance) | 0.446 | 0.304 | 0.343 | 0.322 | 86 | 3.5 | 1.77 | 241 |
| MOT17 | Deep OC-SORT (appearance) + stitching | 0.440 | 0.300 | 0.343 | 0.323 | 70 | 2.9 | 1.59 | 236 |
| MOT17 | StrongSORT (appearance) | 0.459 | 0.317 | 0.356 | 0.331 | 68 | 2.7 | 1.47 | 144 |
| MOT17 | StrongSORT (appearance) + stitching | 0.459 | 0.317 | 0.356 | 0.331 | 66 | 2.6 | 1.45 | 143 |
| MOT17 | ByteTrack, current settings, 1 frame in 2 | 0.439 | 0.301 | 0.344 | 0.316 | 79 | 6.4 | 1.79 | 765 |
| MOT17 | ByteTrack, current settings, 1 frame in 2 + stitching | 0.416 | 0.285 | 0.344 | 0.317 | 56 | 4.6 | 1.54 | 757 |
| MOT17 | ByteTrack, low boxes only, 1 frame in 2 | 0.466 | 0.326 | 0.368 | 0.336 | 72 | 5.5 | 1.73 | 719 |
| MOT17 | ByteTrack, low boxes only, 1 frame in 2 + stitching | 0.445 | 0.311 | 0.368 | 0.336 | 56 | 4.3 | 1.53 | 712 |
| MOT17 | ByteTrack, 4 s memory only, 1 frame in 2 | 0.441 | 0.302 | 0.345 | 0.317 | 82 | 6.7 | 1.81 | 760 |
| MOT17 | ByteTrack, 4 s memory only, 1 frame in 2 + stitching | 0.420 | 0.288 | 0.345 | 0.317 | 62 | 5.0 | 1.58 | 753 |
| MOT17 | ByteTrack, tuned (both), 1 frame in 2 | 0.467 | 0.326 | 0.369 | 0.337 | 71 | 5.4 | 1.72 | 700 |
| MOT17 | ByteTrack, tuned (both), 1 frame in 2 + stitching | 0.450 | 0.315 | 0.369 | 0.337 | 57 | 4.3 | 1.57 | 694 |
| MOT17 | OC-SORT, 1 frame in 2 | 0.505 | 0.357 | 0.388 | 0.358 | 66 | 4.8 | 1.59 | 250 |
| MOT17 | OC-SORT, 1 frame in 2 + stitching | 0.479 | 0.339 | 0.388 | 0.358 | 59 | 4.3 | 1.52 | 249 |
| MOT17 | BoT-SORT, motion only, 1 frame in 2 | 0.414 | 0.271 | 0.295 | 0.280 | 37 | 3.5 | 1.46 | 420 |
| MOT17 | BoT-SORT, motion only, 1 frame in 2 + stitching | 0.407 | 0.266 | 0.295 | 0.281 | 29 | 2.7 | 1.35 | 419 |
| MOT17 | BoT-SORT + appearance, 1 frame in 2 | 0.493 | 0.347 | 0.382 | 0.352 | 66 | 4.8 | 1.65 | 340 |
| MOT17 | BoT-SORT + appearance, 1 frame in 2 + stitching | 0.480 | 0.338 | 0.382 | 0.353 | 51 | 3.7 | 1.47 | 321 |
| MOT17 | Deep OC-SORT (appearance), 1 frame in 2 | 0.453 | 0.307 | 0.336 | 0.317 | 66 | 5.5 | 1.62 | 230 |
| MOT17 | Deep OC-SORT (appearance), 1 frame in 2 + stitching | 0.442 | 0.299 | 0.336 | 0.317 | 56 | 4.7 | 1.46 | 229 |
| MOT17 | StrongSORT (appearance), 1 frame in 2 | 0.456 | 0.314 | 0.354 | 0.331 | 49 | 3.9 | 1.41 | 146 |
| MOT17 | StrongSORT (appearance), 1 frame in 2 + stitching | 0.449 | 0.309 | 0.354 | 0.331 | 47 | 3.7 | 1.39 | 146 |
| MOT20 | ByteTrack, current settings | 0.119 | 0.064 | 0.073 | 0.072 | 582 | 7.0 | 1.67 | 733 |
| MOT20 | ByteTrack, current settings + stitching | 0.108 | 0.058 | 0.073 | 0.072 | 373 | 4.5 | 1.42 | 723 |
| MOT20 | ByteTrack, low boxes only | 0.147 | 0.081 | 0.095 | 0.093 | 477 | 4.4 | 1.55 | 595 |
| MOT20 | ByteTrack, low boxes only + stitching | 0.134 | 0.074 | 0.095 | 0.093 | 327 | 3.0 | 1.37 | 589 |
| MOT20 | ByteTrack, 4 s memory only | 0.121 | 0.065 | 0.074 | 0.072 | 572 | 6.8 | 1.64 | 695 |
| MOT20 | ByteTrack, 4 s memory only + stitching | 0.111 | 0.060 | 0.074 | 0.072 | 393 | 4.7 | 1.42 | 686 |
| MOT20 | ByteTrack, tuned (both) | 0.149 | 0.082 | 0.095 | 0.093 | 460 | 4.3 | 1.52 | 561 |
| MOT20 | ByteTrack, tuned (both) + stitching | 0.137 | 0.075 | 0.095 | 0.093 | 339 | 3.1 | 1.38 | 556 |
| MOT20 | OC-SORT | 0.185 | 0.104 | 0.119 | 0.117 | 376 | 2.8 | 1.34 | 154 |
| MOT20 | OC-SORT + stitching | 0.173 | 0.097 | 0.119 | 0.117 | 353 | 2.6 | 1.32 | 154 |
| MOT20 | BoT-SORT, motion only | 0.086 | 0.045 | 0.049 | 0.047 | 69 | 1.3 | 1.18 | 410 |
| MOT20 | BoT-SORT, motion only + stitching | 0.082 | 0.043 | 0.049 | 0.047 | 53 | 1.0 | 1.14 | 409 |
| MOT20 | BoT-SORT + appearance | 0.167 | 0.092 | 0.104 | 0.102 | 380 | 3.2 | 1.39 | 318 |
| MOT20 | BoT-SORT + appearance + stitching | 0.152 | 0.084 | 0.104 | 0.102 | 322 | 2.7 | 1.32 | 317 |
| MOT20 | Deep OC-SORT (appearance) | 0.108 | 0.058 | 0.066 | 0.065 | 301 | 4.0 | 1.34 | 198 |
| MOT20 | Deep OC-SORT (appearance) + stitching | 0.101 | 0.054 | 0.066 | 0.065 | 268 | 3.6 | 1.30 | 198 |
| MOT20 | StrongSORT (appearance) | 0.113 | 0.061 | 0.078 | 0.076 | 491 | 5.6 | 1.43 | 117 |
| MOT20 | StrongSORT (appearance) + stitching | 0.106 | 0.057 | 0.078 | 0.076 | 480 | 5.4 | 1.42 | 117 |
| MOT20 | ByteTrack, current settings, 1 frame in 2 | 0.115 | 0.062 | 0.069 | 0.067 | 476 | 12.1 | 1.60 | 776 |
| MOT20 | ByteTrack, current settings, 1 frame in 2 + stitching | 0.105 | 0.056 | 0.069 | 0.068 | 333 | 8.4 | 1.41 | 762 |
| MOT20 | ByteTrack, low boxes only, 1 frame in 2 | 0.144 | 0.078 | 0.089 | 0.087 | 335 | 6.6 | 1.42 | 609 |
| MOT20 | ByteTrack, low boxes only, 1 frame in 2 + stitching | 0.132 | 0.072 | 0.089 | 0.087 | 257 | 5.1 | 1.32 | 601 |
| MOT20 | ByteTrack, 4 s memory only, 1 frame in 2 | 0.116 | 0.062 | 0.070 | 0.067 | 483 | 12.2 | 1.61 | 726 |
| MOT20 | ByteTrack, 4 s memory only, 1 frame in 2 + stitching | 0.106 | 0.057 | 0.070 | 0.068 | 342 | 8.7 | 1.41 | 713 |
| MOT20 | ByteTrack, tuned (both), 1 frame in 2 | 0.144 | 0.078 | 0.089 | 0.087 | 336 | 6.7 | 1.42 | 572 |
| MOT20 | ByteTrack, tuned (both), 1 frame in 2 + stitching | 0.133 | 0.072 | 0.089 | 0.087 | 262 | 5.2 | 1.32 | 565 |
| MOT20 | OC-SORT, 1 frame in 2 | 0.176 | 0.098 | 0.112 | 0.110 | 348 | 5.5 | 1.35 | 182 |
| MOT20 | OC-SORT, 1 frame in 2 + stitching | 0.165 | 0.092 | 0.112 | 0.110 | 326 | 5.1 | 1.32 | 182 |
| MOT20 | BoT-SORT, motion only, 1 frame in 2 | 0.074 | 0.039 | 0.042 | 0.041 | 59 | 2.5 | 1.19 | 401 |
| MOT20 | BoT-SORT, motion only, 1 frame in 2 + stitching | 0.071 | 0.037 | 0.042 | 0.041 | 51 | 2.2 | 1.16 | 400 |
| MOT20 | BoT-SORT + appearance, 1 frame in 2 | 0.163 | 0.090 | 0.100 | 0.098 | 338 | 5.9 | 1.38 | 302 |
| MOT20 | BoT-SORT + appearance, 1 frame in 2 + stitching | 0.149 | 0.082 | 0.100 | 0.098 | 275 | 4.8 | 1.30 | 300 |
| MOT20 | Deep OC-SORT (appearance), 1 frame in 2 | 0.104 | 0.055 | 0.062 | 0.061 | 237 | 6.7 | 1.29 | 188 |
| MOT20 | Deep OC-SORT (appearance), 1 frame in 2 + stitching | 0.098 | 0.052 | 0.062 | 0.061 | 214 | 6.1 | 1.26 | 187 |
| MOT20 | StrongSORT (appearance), 1 frame in 2 | 0.120 | 0.065 | 0.075 | 0.073 | 283 | 6.6 | 1.29 | 130 |
| MOT20 | StrongSORT (appearance), 1 frame in 2 + stitching | 0.114 | 0.061 | 0.075 | 0.073 | 271 | 6.4 | 1.27 | 130 |
