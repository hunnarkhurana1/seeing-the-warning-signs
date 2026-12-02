"""Ablation table for the 13 Nov improvements, and the choice of what goes into the combined model.

Every experiment is a folder <root>/<name>_seed<k>/ with val_scores.pkl and test_scores.pkl (train_gnn.py
--save-scores, or multiscale_scores.py outputs saved under those names). Per experiment and seed:
  - clip AUC (a clip's score is its highest window) on the validation clips (--val-ids) and the test clips
    (--test-ids): any incident against normal clips, per class, and on isolated / crowded test clips
    (--groups density.csv);
  - at the line that flags 10% of the validation normal clips: the share of test incidents caught and of
    test normal clips flagged.
Also the average of the seeds (scores z-scored on each run's own validation windows, as ensemble_scores.py).

Selection (fixed before any result was seen, 13 Nov): an experiment joins the combined model when the mean of
its seeds' validation clip AUC is above the base experiment's (--base). Only validation clips are used;
test numbers are reported, never used to choose. Writes table.md, table.json and selected.txt.

  python scripts/ablation_table.py --root $R/ablate --base b0 --labels $L/extranom_incidents.csv \
      --val-ids $L/extranom_val.txt --test-ids $L/extranom_test.txt --groups $L/density_extranom/density.csv
"""
import argparse
import csv
import json
import pathlib
import re
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import load_scores, read_spans  # noqa: E402
from warning_signs.metrics import roc_auc  # noqa: E402

EMPTY = -10.0 + 1e-6


def ids_of(path):
    return [l.strip() for l in open(path) if l.strip()]


def clip_scores(scores, ids):
    return {v: float(np.nanmax(scores[v]["scores"])) for v in ids
            if v in scores and np.isfinite(np.asarray(scores[v]["scores"], float)).any()}


def line_at(ref, f=0.10):
    ref = np.asarray(ref, float)
    thr = float(np.quantile(ref, 1 - f))
    if np.sum(ref == thr) > 1 and (ref >= thr).mean() > f:
        above = ref[ref > thr]
        thr = float(above.min()) if len(above) else float(ref.max()) + 1e-6
    return thr


def metrics(val, test, classes, val_ids, test_ids, place):
    """val, test: {video: score dict}. Returns the row of numbers for one run."""
    vs, ts = clip_scores(val, val_ids), clip_scores(test, test_ids)
    def auc(sc, keep=lambda v: True, cls=None):
        pos = [s for v, s in sc.items() if keep(v) and classes.get(v, "normal") != "normal"
               and (cls is None or classes[v] == cls)]
        neg = [s for v, s in sc.items() if keep(v) and classes.get(v, "normal") == "normal"]
        if not pos or not neg:
            return float("nan")
        return roc_auc(np.r_[np.ones(len(pos)), np.zeros(len(neg))], np.r_[pos, neg])
    row = dict(val_auc=auc(vs), test_auc=auc(ts))
    for c in sorted({classes.get(v, "normal") for v in ts} - {"normal"}):
        row[f"test_{c}"] = auc(ts, cls=c)
    for g in ("iso", "crowd"):
        row[f"test_{g}"] = auc(ts, keep=lambda v, g=g: place.get(v) == g)
    vn = [s for v, s in vs.items() if classes.get(v, "normal") == "normal"]
    if vn:
        thr = line_at(vn, 0.10)
        inc = [s for v, s in ts.items() if classes.get(v, "normal") != "normal"]
        nor = [s for v, s in ts.items() if classes.get(v, "normal") == "normal"]
        row["caught_10"] = float(np.mean(np.array(inc) >= thr)) if inc else float("nan")
        row["flagged_10"] = float(np.mean(np.array(nor) >= thr)) if nor else float("nan")
    return row


def zscored(scores, ref):
    s = np.concatenate([np.asarray(v["scores"], float) for v in ref.values() if len(v["scores"])])
    s = s[s > EMPTY]
    mu, sd = s.mean(), s.std() + 1e-9
    return {k: dict(v, scores=np.where(np.asarray(v["scores"]) > EMPTY, (np.asarray(v["scores"]) - mu) / sd, -10.0))
            for k, v in scores.items()}


def average(runs):
    """[(val, test)] -> (val, test) averaged after z-scoring each run on its own validation windows."""
    out = []
    for part in (0, 1):
        merged = {}
        for val, test in runs:
            z = zscored((val, test)[part], val)
            for k, v in z.items():
                if k in merged and len(merged[k]["scores"]) == len(v["scores"]):
                    merged[k]["scores"] = merged[k]["scores"] + v["scores"]
                    merged[k]["n"] += 1
                elif k not in merged:
                    merged[k] = dict(v, n=1)
        out.append({k: dict(v, scores=v["scores"] / v["n"]) for k, v in merged.items() if v["n"] == len(runs)})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", required=True)
    ap.add_argument("--base", required=True, help="name of the base experiment")
    ap.add_argument("--labels", nargs="+", required=True)
    ap.add_argument("--val-ids", required=True)
    ap.add_argument("--test-ids", required=True)
    ap.add_argument("--groups", help="density.csv (place: iso / crowd)")
    ap.add_argument("--names", nargs="*", help="experiments in this order (default: every folder)")
    ap.add_argument("--describe", nargs="*", default=[], help="name=description pairs for the table")
    ap.add_argument("--out", help="folder for table.md / table.json / selected.txt (default --root)")
    a = ap.parse_args()

    classes = {v: s[0][2].lower() or "incident" for v, s in read_spans(a.labels).items()}
    place = {}
    if a.groups:
        with open(a.groups, newline="") as f:
            place = {r["video"]: r["place"] for r in csv.DictReader(f)}
    val_ids, test_ids = ids_of(a.val_ids), ids_of(a.test_ids)
    root = pathlib.Path(a.root)
    runs = {}
    for d in sorted(root.glob("*_seed[0-9]*")):
        if (d / "val_scores.pkl").exists() and (d / "test_scores.pkl").exists():
            runs.setdefault(re.sub(r"_seed\d+$", "", d.name), []).append(d)
    names = a.names or sorted(runs)
    desc = dict(x.split("=", 1) for x in a.describe)
    table = {}
    for n in names:
        if n not in runs:
            print(f"{n}: no finished runs")
            continue
        loaded = [(load_scores([d / "val_scores.pkl"]), load_scores([d / "test_scores.pkl"])) for d in runs[n]]
        per = [metrics(v, t, classes, val_ids, test_ids, place) for v, t in loaded]
        ens = metrics(*average(loaded), classes, val_ids, test_ids, place) if len(loaded) > 1 else per[0]
        keys = sorted({k for r in per for k in r})
        table[n] = dict(seeds=len(per), mean={k: float(np.nanmean([r.get(k, np.nan) for r in per])) for k in keys},
                        sd={k: float(np.nanstd([r.get(k, np.nan) for r in per])) for k in keys}, average=ens)
    if a.base not in table:
        sys.exit(f"base experiment {a.base!r} has no finished runs")
    base = table[a.base]["mean"]["val_auc"]
    selected = [n for n in table if n != a.base and table[n]["mean"]["val_auc"] > base]

    cls = sorted({k[5:] for t in table.values() for k in t["mean"] if k.startswith("test_")} - {"auc", "iso", "crowd"})
    head = ("| experiment | seeds | val clip AUC | test clip AUC | test AUC, average of seeds | "
            + " | ".join(cls) + " | isolated | crowded | caught at 10% line | normals flagged | joins? |")
    lines = ["**ExtrAnom clip AUC, mean ± spread over seeds** (per class, isolated and crowded: test clips, mean "
             "of seeds; the line flags 10% of the validation normal clips; 'joins' = validation AUC above the "
             f"base, {a.base})", "", head, "|---" * (11 + len(cls)) + "|"]
    for n, t in table.items():
        m, s, e = t["mean"], t["sd"], t["average"]
        lines.append(f"| {n}{' (' + desc[n] + ')' if n in desc else ''} | {t['seeds']} | "
                     f"{m['val_auc']:.3f} ± {s['val_auc']:.3f} | {m['test_auc']:.3f} ± {s['test_auc']:.3f} | "
                     f"{e['test_auc']:.3f} | " + " | ".join(f"{m.get('test_' + c, float('nan')):.3f}" for c in cls)
                     + f" | {m.get('test_iso', float('nan')):.3f} | {m.get('test_crowd', float('nan')):.3f} | "
                     f"{m.get('caught_10', float('nan')):.2f} | {m.get('flagged_10', float('nan')):.2f} | "
                     + ("base" if n == a.base else ("yes" if n in selected else "no")) + " |")
    text = "\n".join(lines) + "\n"
    dst = pathlib.Path(a.out) if a.out else root
    dst.mkdir(parents=True, exist_ok=True)
    (dst / "table.md").write_text(text)
    (dst / "table.json").write_text(json.dumps(dict(table=table, base=a.base, selected=selected), indent=1))
    (dst / "selected.txt").write_text("".join(n + "\n" for n in selected))
    print(text)
    print(f"selected for the combined model: {' '.join(selected) or 'none'}")


if __name__ == "__main__":
    main()
