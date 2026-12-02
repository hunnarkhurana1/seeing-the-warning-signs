"""Crowded places against isolated places (reviewer feedback, 10 Nov).

Every video gets one number, its crowd level: the average number of people in view, over the frames
that have anyone in view. It is read from the window files, so it counts tracked people who are in
view for at least 30% of a 4 s window. Videos at or below --low are "isolated", at or above --high
"crowded" (default for both: the median crowd level of the training videos that have people).

split: three train / validation / test sets cut from one existing split (which already keeps cameras
and scenes apart):
    iso    isolated videos only
    crowd  crowded videos only
    mixed  half isolated, half crowded
  The three training sets hold the same number of videos (the smaller class decides how many), so a
  difference in results is not a difference in training-set size; the share of videos with an incident
  is kept. Test: every isolated test video, every crowded test video, and a half-and-half set.

  python scripts/density_exp.py split --windows $WINDOWS/chad --train-ids $L/chad_train.txt \
      --val-ids $L/chad_val.txt --test-ids $L/chad_test.txt --out $L/density_chad

table: after one model per training set (train_gnn.py --test-ids <out>/all_test.txt --save-scores,
  run folders named <root>/<iso|crowd|mixed>_seed<k>), the 3 x 3 table: trained on iso / crowd / mixed
  (rows) against tested on iso / crowd / mixed (columns), mean and spread over the seeds.

  python scripts/density_exp.py table --root $RUNS/density_chad --splits $L/density_chad \
      --labels $L/chad_incidents.csv --budgets 5 14.4
"""
import argparse
import csv
import pathlib
import pickle
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import assemble, evaluate, load_scores, read_spans  # noqa: E402
from warning_signs.metrics import roc_auc  # noqa: E402

SETS = ("iso", "crowd", "mixed")
BINS = [0, 1, 2, 3, 5, 8, 12, 1e9]


def read_ids(path):
    return [l.strip() for l in open(path) if l.strip()]


def crowd_level(wins):
    """Crowd level of one video and what else the tables need, from its window samples."""
    counts, pos, runs, prev = [], 0, 0, 0
    for s in wins:
        sk = np.nan_to_num(np.asarray(s["skel"], np.float32))          # (P, T, 17, 3), zeros when absent
        counts.append((np.abs(sk).sum(-1) > 0).any(-1).sum(0) if len(sk) else np.zeros(1, int))
        lab = int(s["label"] == 1)
        pos += lab
        runs += int(lab and not prev)
        prev = lab
    c = np.concatenate(counts) if counts else np.zeros(0, int)
    busy = c[c > 0]
    return dict(level=float(busy.mean()) if len(busy) else 0.0,
                p90=float(np.percentile(busy, 90)) if len(busy) else 0.0,
                most=int(c.max()) if len(c) else 0, occupied=float(len(busy) / max(len(c), 1)),
                windows=len(wins), pos=pos, incidents=runs,
                hours=float(max((s["t1"] for s in wins), default=0.0)) / 3600)


def pick(rows, n, rng):
    """n of these videos, keeping the share that has an incident."""
    if n >= len(rows):
        return list(rows)
    pos, neg = [r for r in rows if r["pos"]], [r for r in rows if not r["pos"]]
    k = max(int(round(n * len(pos) / len(rows))), 1 if pos else 0)     # at least one incident video
    k = max(min(k, len(pos), n), n - len(neg))
    chosen = [pos[i] for i in rng.choice(len(pos), k, replace=False)] if k else []
    chosen += [neg[i] for i in rng.choice(len(neg), n - k, replace=False)] if n - k else []
    return sorted(chosen, key=lambda r: r["video"])


def cmd_split(a):
    paths = {}
    for root in a.windows:
        for p in sorted(pathlib.Path(root).rglob("*.pkl")):
            if p.stem in paths:
                sys.exit(f"{p.stem} has two window files under {' '.join(a.windows)}")
            paths[p.stem] = p
    rows = []
    for part in ("train", "val", "test"):
        for vid in read_ids(getattr(a, f"{part}_ids")):
            if vid not in paths:
                print(f"warning: no windows for {vid}")
                continue
            with open(paths[vid], "rb") as f:
                rows.append(dict(video=vid, part=part, **crowd_level(pickle.load(f))))
    people = sorted(r["level"] for r in rows if r["part"] == "train" and r["level"] > 0)
    if not people:
        sys.exit("no training video has people in it")
    median = float(np.median(people))
    low = median if a.low is None else a.low
    high = median if a.high is None else a.high
    for r in rows:      # with low == high a video exactly on the line counts as isolated
        r["place"] = "iso" if r["level"] <= low else ("crowd" if r["level"] >= high else "between")

    rng = np.random.default_rng(a.seed)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    chosen = {}
    for part in ("train", "val"):
        iso = [r for r in rows if r["part"] == part and r["place"] == "iso"]
        crowd = [r for r in rows if r["part"] == part and r["place"] == "crowd"]
        n = min(len(iso), len(crowd))
        chosen["iso", part], chosen["crowd", part] = pick(iso, n, rng), pick(crowd, n, rng)
        chosen["mixed", part] = pick(chosen["iso", part], n // 2, rng) + pick(chosen["crowd", part], n - n // 2, rng)
    iso = [r for r in rows if r["part"] == "test" and r["place"] == "iso"]
    crowd = [r for r in rows if r["part"] == "test" and r["place"] == "crowd"]
    m = min(len(iso), len(crowd))
    chosen["iso", "test"], chosen["crowd", "test"] = iso, crowd
    chosen["mixed", "test"] = pick(iso, m, rng) + pick(crowd, m, rng)
    chosen["all", "test"] = iso + crowd
    for (name, part), sel in chosen.items():
        (out / f"{name}_{part}.txt").write_text("".join(r["video"] + "\n" for r in sel))

    cols = ["video", "part", "place", "level", "p90", "most", "occupied", "windows", "pos", "incidents", "hours"]
    with open(out / "density.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{r[k]:.3f}" if isinstance(r[k], float) else r[k]) for k in cols})

    lines = [f"Crowd level = people in view per frame, over frames with anyone in view. Training median "
             f"{median:.2f}; isolated <= {low:.2f}, crowded >= {high:.2f}; seed {a.seed}.", "",
             "| people per frame | " + " | ".join(
                 f"{BINS[i]:g}-{BINS[i + 1]:g}" if BINS[i + 1] < 1e9 else f"over {BINS[i]:g}"
                 for i in range(len(BINS) - 1)) + " | none |",
             "|---" * (len(BINS) + 1) + "|"]
    for part in ("train", "val", "test"):
        lv = np.array([r["level"] for r in rows if r["part"] == part])
        hist = [int(((lv > BINS[i]) & (lv <= BINS[i + 1])).sum()) for i in range(len(BINS) - 1)]
        lines.append(f"| {part} videos | " + " | ".join(map(str, hist)) + f" | {int((lv == 0).sum())} |")
    lines += ["", "| set | part | videos | hours | windows | incident windows | videos with an incident | "
              "incidents | mean crowd level |", "|---|---|---|---|---|---|---|---|---|"]
    for (name, part), sel in chosen.items():
        lines.append(f"| {name} | {part} | {len(sel)} | {sum(r['hours'] for r in sel):.2f} | "
                     f"{sum(r['windows'] for r in sel)} | {sum(r['pos'] for r in sel)} | "
                     f"{sum(bool(r['pos']) for r in sel)} | {sum(r['incidents'] for r in sel)} | "
                     f"{np.mean([r['level'] for r in sel]) if sel else float('nan'):.2f} |")
    left = sum(r["place"] == "between" for r in rows)
    if left:
        lines += ["", f"{left} videos lie between the two limits and are left out."]
    text = "\n".join(lines) + "\n"
    (out / "summary.md").write_text(text)
    print(text)
    for (name, part), sel in chosen.items():
        if part != "test" and name != "mixed" and (len(sel) < 10 or not any(r["pos"] for r in sel)):
            print(f"warning: {name}_{part} has {len(sel)} videos, {sum(bool(r['pos']) for r in sel)} with an "
                  f"incident: too few to train or pick a threshold on; move --low/--high or add a dataset")
    print(f"-> {out}/<iso|crowd|mixed>_<train|val|test>.txt, all_test.txt, density.csv, summary.md")


def clip_auc(videos):
    """AUC over whole clips: label = the clip has an incident, score = its highest window score."""
    keep = [v for v in videos if len(v["scores"])]
    y = np.array([int(bool(v["incidents"])) for v in keep])
    s = np.array([float(np.max(v["scores"])) for v in keep])
    return roc_auc(y, s) if 0 < y.sum() < len(y) else float("nan")


def cmd_table(a):
    root, splits = pathlib.Path(a.root), pathlib.Path(a.splits)
    incidents = read_spans(a.labels)
    tests = {name: set(read_ids(splits / f"{name}_test.txt")) for name in SETS}
    cells = {}                                    # (trained on, tested on) -> list of per-seed dicts
    for name in SETS:
        for run in sorted(root.glob(f"{name}_seed*")):
            if not (run / "test_scores.pkl").exists():
                print(f"warning: {run} has no test_scores.pkl")
                continue
            scores = load_scores([run / "test_scores.pkl"])
            val = None
            if (run / "val_scores.pkl").exists():
                vs = load_scores([run / "val_scores.pkl"])
                val = assemble(vs, {k: v for k, v in incidents.items() if k in vs})
            for tname, ids in tests.items():
                pick_ = {k: v for k, v in scores.items() if k in ids}
                sub = assemble(pick_, {k: v for k, v in incidents.items() if k in pick_})
                if not sub:
                    continue
                rep, _ = evaluate(sub, a.budgets, val, n_boot=0)
                row = dict(auc=rep["window_auc"], ap=rep["window_ap"], clip_auc=clip_auc(sub),
                           incidents=rep["incidents"], hours=rep["hours"])
                for b in rep["budgets"]:
                    if b.get("threshold") is not None:
                        row[f"recall@{b['budget']:g}"] = b["recall"]
                        row[f"fa@{b['budget']:g}"] = b["fa_per_day"]
                cells.setdefault((name, tname), []).append(row)
    if not cells:
        sys.exit(f"no <iso|crowd|mixed>_seed*/test_scores.pkl under {root}")

    def cell(key, metric, d=3):
        x = np.array([r[metric] for r in cells.get(key, []) if metric in r and r[metric] == r[metric]], float)
        if not len(x):
            return "-"
        return f"{x.mean():.{d}f}" + (f" ± {x.std():.{d}f}" if len(x) > 1 else "")

    def grid(title, metric, d=3, extra=None):
        out = [f"**{title}** (rows: trained on; columns: tested on)", "",
               "| trained on | " + " | ".join(f"tested on {t}" for t in SETS) + " |", "|---|---|---|---|"]
        for name in SETS:
            row = []
            for t in SETS:
                c = cell((name, t), metric, d)
                if extra and c != "-":
                    c += f" ({cell((name, t), extra, 1)} FA/day)"
                row.append(c)
            out.append(f"| {name} | " + " | ".join(row) + " |")
        return out + [""]

    seeds = {name: len(cells.get((name, name), [])) for name in SETS}
    lines = [f"Crowded against isolated places: {seeds} seeds; mean ± spread (standard deviation) over seeds.",
             "Test sets: " + ", ".join(
                 f"{t} {cells[k][0]['incidents']} incidents in {cells[k][0]['hours']:.2f} h"
                 for t in SETS for k in [next((k for k in cells if k[1] == t), None)] if k), ""]
    lines += grid("Window AUC", "auc") + grid("Window AP", "ap")
    if any(r["clip_auc"] == r["clip_auc"] for rs in cells.values() for r in rs):
        lines += grid("Clip AUC (whole clips: incident clip or normal clip)", "clip_auc")
    for b in a.budgets:
        lines += grid(f"Recall at the validation threshold for {b:g} false alarms per camera-day",
                      f"recall@{b:g}", 2, f"fa@{b:g}")
    text = "\n".join(lines)
    (root / "density_table.md").write_text(text + "\n")
    print(text)
    print(f"-> {root}/density_table.md")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("split")
    s.add_argument("--windows", required=True, nargs="+")
    s.add_argument("--train-ids", required=True)
    s.add_argument("--val-ids", required=True)
    s.add_argument("--test-ids", required=True)
    s.add_argument("--low", type=float, help="isolated: crowd level <= this (default: training median)")
    s.add_argument("--high", type=float, help="crowded: crowd level >= this (default: training median)")
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--out", required=True)
    t = sub.add_parser("table")
    t.add_argument("--root", required=True, help="folder with <iso|crowd|mixed>_seed<k> run folders")
    t.add_argument("--splits", required=True, help="the split step's --out folder")
    t.add_argument("--labels", nargs="+", required=True, help="incident CSV(s)")
    t.add_argument("--budgets", nargs="+", type=float, default=[5.0, 14.4])
    a = ap.parse_args()
    {"split": cmd_split, "table": cmd_table}[a.cmd](a)


if __name__ == "__main__":
    main()
