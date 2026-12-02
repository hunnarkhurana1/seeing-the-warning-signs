# Seeing the Warning Signs

Privacy-preserving detection of harassment precursors (following, grabbing, surrounding,
snatching, chasing, kidnapping) in public CCTV, judged by how many incidents it catches **at a
fixed budget of false alarms per camera per day**.

AI3001 Deep Learning course project, Plaksha University (2026). Team: Hunnar Khurana, Karthik
Kaushik, Aayush.

> **Status (24 Nov 2026):** the pipeline runs end to end on real footage. The second version of
> the video-language check catches more incidents; requiring two questions to agree and setting
> the lines on street footage too cut street false alarms 8-18 times, but the measured rates are
> still above the target budget.

## The idea

Most harassment in Indian public spaces is preceded by visible behaviour between two people:
someone following, closing in, grabbing, snatching, surrounding. A city control room already has
the cameras but cannot watch them, and today's AI cameras raise so many false alerts that
operators ignore them. This project:

1. turns video into **skeletons only** (17 body points per person; no faces kept),
2. scores **pairs of people** (and people with vehicles) with a graph network whose person encoder
   is an ST-GCN pre-trained on NTU RGB+D 120,
3. sends only the suspicious windows to a **video-language model** (Qwen) that answers a yes/no
   question about the clip,
4. sets the alarm line on long normal footage so that each camera raises at most a chosen number
   of false alarms per day, and reports recall at that budget.

```mermaid
flowchart LR
  V[CCTV video] --> P[YOLO11-pose 1280 px<br/>+ OC-SORT + stitching]
  P --> S[17-point skeletons<br/>no faces]
  S --> G[Interaction graph per window<br/>people + vehicles, nearby pairs]
  G --> N[Graph network<br/>ST-GCN person encoder<br/>score = most suspicious pair]
  N -->|score above gate| Q[Video-language check<br/>Qwen, P yes]
  N --> C[Combined score]
  Q --> C
  C -->|above the alarm line| O[Operator]
```

Research questions:

- **RQ1** Does a skeleton + interaction model transfer to real Indian footage?
- **RQ2** Does a video-language check cut false alarms per camera-day without losing recall?
- **RQ3** Do hard negatives (couples, friends, running for a bus) help more than extra positives?

## Results so far

All choices are made on validation data; test numbers are reported once. Details and every
intermediate step: [`docs/history.md`](docs/history.md).

**Recall at a false-alarm budget** (skeleton + VLM summed score, Review 4 model, Qwen2.5-VL-7B;
one line for all cameras, set on 21 h of MEVA normal footage):

| Budget (false alarms per camera-day) | 1 | 5 | 10 | 20 |
|---|---|---|---|---|
| ExtrAnom test incidents caught (of 100) | 29 | 53 | 60 | 71 |
| Snatch 1.0 thefts caught (of 36) | 8 | 17 | 20 | 24 |
| Measured false alarms per day on test footage (MEVA 13 Mar + Snatch) | 1.7 | 14.3 | 25.3 | 58.9 |

For context, the best ActEV 2022 system reached 37% recall at 144 false alarms per day.

**How the model improved** (ExtrAnom test clip AUC):

| Stage | Clip AUC |
|---|---|
| Trained on CHAD only (zero-shot transfer) | 0.675 |
| Trained on ExtrAnom (Review 3 setting) | 0.724-0.735 |
| + relaxed pairing, vehicles as actors, re-detection, multi-scale windows, top-k + ranking loss | 0.852 |
| + video-language check (summed score) | 0.880 |

**Crowded vs isolated places**: harassment in crowded scenes is detected well (clip AUC about
0.94 on ExtrAnom); isolated scenes are the main weakness (0.59-0.63 for the skeleton model alone;
0.81 with all improvements and the VLM), because a lone victim and offender often give no pair.

**VLM check version 2** (Qwen3.5-9B asked a targeted "snatching" question, lower gate, a branch
for lone people, IITB-Corridor as a second validation footage; pipeline chosen per budget on
validation, test reported once):

| Budget (false alarms per camera-day) | 1 | 5 | 10 | 20 |
|---|---|---|---|---|
| ExtrAnom test incidents caught (of 100) | 36 | 61 | 71 | 79 |
| Snatch 1.0 thefts caught (of 36) | 21 | 23 | 26 | 29 |
| Measured false alarms per day, MEVA 13 Mar | 2.2 | 14.3 | 25.4 | 50.8 |
| Measured false alarms per day, Snatch normal street footage | 177 | 398 | 536 | 302 |

It catches 7-11 more ExtrAnom incidents than the Review 4 check (and 21 vs 8 thefts at budget 1), but on
the busy Indian street the targeted question says yes too often and the line, set on a US campus
and a college corridor, does not hold there.

**Fix (24 Nov evening, decided after seeing the test results):** half of the street footage joined
validation, and an alarm now needs both the new question and Review 4's general question to say
yes. On the other half of the street, false alarms fell from 33-74 to 4-5 in 4 hours. At budgets
1-5 the pipeline catches 45/100 ExtrAnom incidents and 18/36 thefts and flags no normal clip, but
the measured rates (4.4 per day on MEVA 13 Mar, 24 per day on the street) are still above the
target. Details: [`docs/history.md`](docs/history.md) section 7.

**Working target: 30 false alarms per camera-day, following left out** (no public long or
multi-camera clips for it; 93 ExtrAnom test incidents remain). With the two street halves swapped
in turn, the setup above catches 52-55 of 93 incidents (mean 53.5) and 18-20 of 36 thefts, flags
no normal clip, and raises about 8 false alarms per day on the US campus and 24 per day on the
Indian street. Separate alarm lines for quiet and busy scenes caught more but did not hold on new
footage (44 and 72 per day), so they are not used. Details: [`docs/history.md`](docs/history.md)
section 7c.

## Repository layout

```
src/warning_signs/        the package
  pose_extract.py           detection + pose (YOLO11-pose), optional re-detection
  tracking.py               track stitching
  features.py, windows.py   interaction features, sliding windows -> graph samples
  models/stgcn.py           ST-GCN / ST-GCN++ for COCO-17 skeletons
  models/interaction_gnn.py graph network over people and vehicles, pair head, MIL pooling
  models/mil.py             pixel baseline (MIL ranking)
  heuristic.py              rule baseline
  metrics.py, evaluation.py ActEV-style alarms, recall at a false-alarm budget, CIs
  synth.py                  synthetic precursor and look-alike scenes (tests)
scripts/                  command-line tools for every step (see scripts/README.md)
hpc/                      Slurm drivers for each round of experiments (see hpc/README.md)
configs/paths.env         data layout on the cluster
env/requirements.txt      pinned extra packages for the cluster venv
tests/                    unit tests on synthetic scenes
docs/                     method, datasets, evaluation, history, how to reproduce, HPC guide
results/                  result tables of each round (no footage, no images)
paper/                    paper draft (LaTeX)
```

## Quick start

```bash
pip install -e ".[all]"           # or, on the cluster: bash hpc/setup_env.sh
python tests/test_pipeline.py     # synthetic-scene tests
```

Running on real data needs a GPU cluster and the datasets in [`docs/datasets.md`](docs/datasets.md);
step-by-step commands are in [`docs/reproduce.md`](docs/reproduce.md).

## Documentation

- [`docs/method.md`](docs/method.md): the pipeline, stage by stage, with the scoring equations
- [`docs/evaluation.md`](docs/evaluation.md): recall at a false-alarm budget, alarm rules, data splits
- [`docs/datasets.md`](docs/datasets.md): datasets, sizes, roles, caveats
- [`docs/history.md`](docs/history.md): every iteration from Review 1 to now, and what changed
- [`docs/reproduce.md`](docs/reproduce.md): commands and GPU cost
- [`docs/hpc_guide.md`](docs/hpc_guide.md), [`docs/storage_plan.md`](docs/storage_plan.md): cluster rules and data layout

## Privacy and ethics

- The learned skeleton stage never sees faces or pixels; the VLM sees only short windows that
  the skeleton stage has already flagged.
- No face recognition, no identity tracking across cameras, no emotion recognition, no gender
  classification as a trigger.
- No footage, poses or stills of real people are stored in this repository; real footage stays
  in a restricted folder on the cluster.
- Thresholds are chosen on validation only; the rate at which look-alike behaviour (couples,
  friends) is flagged is part of the evaluation.
- The system is a decision aid for a human operator, not an automatic enforcement tool.

## Acknowledgements

Datasets: ExtrAnom (shared by its authors), CHAD, NTU RGB+D 120, MEVA, IITB-Corridor, Snatch 1.0,
BEHAVE, Bus Violence, MOT17/MOT20. Models: Ultralytics YOLO11, BoxMOT (OC-SORT), Qwen2.5-VL and
Qwen3.5. Compute: Plaksha University HPC.
