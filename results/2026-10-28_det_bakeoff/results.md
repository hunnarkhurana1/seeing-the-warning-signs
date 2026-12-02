Detector bake-off (2026-10-28 17:16): BEHAVE every 8th frame (7054 frames, 640x480), MOT every 2nd frame (2694 frames, mostly 1080p).
found: labelled people with a box at IoU >= 0.5. visible: people at least half visible. precision: share of boxes on a labelled person (MOT only; boxes on distractors ignored). GPU-h: model time per million frames on one 24 GB slice, decoding excluded.

Boxes with confidence >= 0.1:

| variant | GPU-h per 1M frames (BEHAVE / MOT) | BEHAVE found | BEHAVE 50-100 px | MOT17 found | MOT17 visible | MOT17 precision | MOT20 found | MOT20 visible | MOT20 precision |
|---|---|---|---|---|---|---|---|---|---|
| pose-960 | 3.2 / 2.6 | 71% | 67% | 42% | 71% | 90% | 30% | 63% | 97% |
| pose-1280 | 5.6 / 4.3 | 76% | 74% | 50% | 81% | 89% | 41% | 77% | 96% |
| pose-tiles | 17.3 / 13.3 | 80% | 78% | 53% | 84% | 83% | 49% | 85% | 94% |
| posex-960 | 6.5 / 5.3 | 71% | 67% | 44% | 73% | 89% | 33% | 67% | 97% |
| pose26-960 | 3.3 / 2.6 | 58% | 51% | 38% | 64% | 89% | 27% | 57% | 97% |
| det-1280 | 5.5 / 4.2 | 80% | 78% | 65% | 93% | 74% | 57% | 92% | 85% |

Boxes with confidence >= 0.25:

| variant | GPU-h per 1M frames (BEHAVE / MOT) | BEHAVE found | BEHAVE 50-100 px | MOT17 found | MOT17 visible | MOT17 precision | MOT20 found | MOT20 visible | MOT20 precision |
|---|---|---|---|---|---|---|---|---|---|
| pose-960 | 3.2 / 2.6 | 61% | 56% | 36% | 61% | 93% | 24% | 54% | 98% |
| pose-1280 | 5.6 / 4.3 | 68% | 64% | 43% | 73% | 93% | 35% | 70% | 97% |
| pose-tiles | 17.3 / 13.3 | 74% | 72% | 47% | 77% | 87% | 42% | 79% | 96% |
| posex-960 | 6.5 / 5.3 | 63% | 57% | 37% | 63% | 93% | 28% | 58% | 98% |
| pose26-960 | 3.3 / 2.6 | 46% | 37% | 31% | 53% | 94% | 22% | 48% | 98% |
| det-1280 | 5.5 / 4.2 | 74% | 71% | 57% | 87% | 88% | 48% | 86% | 93% |

Found by person height (confidence >= 0.1):

| dataset | variant | <50 px | 50-100 px | 100-200 px | >=200 px |
|---|---|---|---|---|---|
| BEHAVE | pose-960 | 8% | 67% | 94% | - |
| BEHAVE | pose-1280 | 12% | 74% | 94% | - |
| BEHAVE | pose-tiles | 14% | 78% | 95% | - |
| BEHAVE | posex-960 | 9% | 67% | 95% | - |
| BEHAVE | pose26-960 | 2% | 51% | 94% | - |
| BEHAVE | det-1280 | 17% | 78% | 96% | - |
| MOT17 | pose-960 | 0% | 0% | 34% | 78% |
| MOT17 | pose-1280 | 0% | 2% | 47% | 80% |
| MOT17 | pose-tiles | 0% | 3% | 52% | 80% |
| MOT17 | posex-960 | 0% | 0% | 37% | 80% |
| MOT17 | pose26-960 | 0% | 0% | 27% | 77% |
| MOT17 | det-1280 | 16% | 44% | 63% | 81% |
| MOT20 | pose-960 | - | 18% | 10% | 74% |
| MOT20 | pose-1280 | - | 17% | 21% | 84% |
| MOT20 | pose-tiles | - | 21% | 31% | 87% |
| MOT20 | posex-960 | - | 12% | 13% | 77% |
| MOT20 | pose26-960 | - | 20% | 7% | 68% |
| MOT20 | det-1280 | - | 27% | 44% | 87% |
