"""Clip-level results per incident class, for datasets of short clips that carry one label each
(ExtrAnom: Harassment, Stalking, Chain_Snatching, Kidnapping, Assassination, Normal).

A clip's score is its highest window score. Reported per class: clip AUC against the normal clips,
and the share of clips caught at a threshold, next to the share of normal clips wrongly flagged at
the same threshold. Thresholds, in order of honesty:
  --threshold X          fixed beforehand, e.g. the threshold that gives 1 false alarm per camera-day
                         on validation footage, from scripts/evaluate.py; "name=X" names the column
  --val-scores ...       the score that --fpr of the validation normal clips exceed
  neither                read off the test normal clips themselves: marked "oracle", not a claim

  python scripts/eval_clips.py --scores $RUNS/gnn/extranom.pkl --labels $L/extranom_incidents.csv \
      --ids $L/extranom_test.txt --val-scores $RUNS/gnn/extranom.pkl --val-ids $L/extranom_val.txt \
      --groups $L/density_extranom/density.csv --out $RUNS/eval_clips/gnn

The class of a clip is the behaviour column of its row in the incident CSV; clips without a row are
normal. --groups adds the same numbers for isolated and crowded clips (density.csv from
scripts/density_exp.py split).
"""
import argparse
import csv
import json
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import load_scores, read_spans  # noqa: E402
from warning_signs.metrics import roc_auc  # noqa: E402


def wilson(k, n, z=1.96):
    """95% interval for a share k/n (Wilson score)."""
    if n == 0:
        return float("nan"), float("nan")
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def quantile_line(ref, f):
    """The score that a share f of the reference normal clips reach. When many clips share the value at
    the line (e.g. every unflagged clip of a gated cascade scores -1), the line moves just above them, so
    no more than f are flagged."""
    thr = float(np.quantile(ref, 1 - f))
    if np.sum(ref == thr) > 1 and (ref >= thr).mean() > f:
        above = ref[ref > thr]
        thr = float(above.min()) if len(above) else float(ref.max()) + 1e-6
    return thr


def clips(paths, ids, classes):
    scores = load_scores(paths)
    keep = set(l.strip() for l in open(ids) if l.strip()) if ids else None
    out = []
    for vid, v in scores.items():
        sc = np.asarray(v["scores"], float)
        if (keep is None or vid in keep) and np.isfinite(sc).any():     # NaN = window not scored (VLM)
            out.append((vid, classes.get(vid, "normal"), float(np.nanmax(sc))))
    return out


def report(rows, thresholds, name):
    """rows: (video, class, score). One table: per class, AUC against normal and share caught."""
    normal = np.array([s for _, c, s in rows if c == "normal"])
    names = sorted({c for _, c, _ in rows if c != "normal"})
    head = "| class | clips | clip AUC vs normal | " + " | ".join(f"caught at {lab}" for lab, _ in thresholds) + " |"
    lines = [f"**{name}**: {len(rows)} clips, {len(normal)} normal", "", head, "|---" * (3 + len(thresholds)) + "|"]
    summary = {}
    for cls in names + ["any incident"]:
        s = np.array([x for _, c, x in rows if (c != "normal" if cls == "any incident" else c == cls)])
        if not len(s):
            continue
        auc = roc_auc(np.r_[np.ones(len(s)), np.zeros(len(normal))], np.r_[s, normal]) if len(normal) else float("nan")
        cells, summary[cls] = [], dict(clips=len(s), auc=auc)
        for lab, thr in thresholds:
            k = int((s >= thr).sum())
            lo, hi = wilson(k, len(s))
            cells.append(f"{k}/{len(s)} = {k / len(s):.2f} [{lo:.2f}-{hi:.2f}]")
            summary[cls][lab] = k / len(s)
        lines.append(f"| {cls} | {len(s)} | {auc:.3f} | " + " | ".join(cells) + " |")
    cells, summary["normal flagged"] = [], dict(clips=len(normal))
    for lab, thr in thresholds:
        k = int((normal >= thr).sum())
        lo, hi = wilson(k, len(normal))
        cells.append(f"{k}/{len(normal)} = {k / max(len(normal), 1):.2f} [{lo:.2f}-{hi:.2f}]")
        summary["normal flagged"][lab] = k / max(len(normal), 1)
    lines.append(f"| normal (wrongly flagged) | {len(normal)} | - | " + " | ".join(cells) + " |")
    return lines + [""], summary


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scores", nargs="+", required=True)
    ap.add_argument("--labels", nargs="+", required=True, help="incident CSV(s): the behaviour column is the class")
    ap.add_argument("--ids", help="only these clips (one id per line)")
    ap.add_argument("--val-scores", nargs="*", default=[])
    ap.add_argument("--val-ids")
    ap.add_argument("--fpr", nargs="+", type=float, default=[0.05, 0.10],
                    help="share of normal clips allowed to be flagged")
    ap.add_argument("--threshold", nargs="*", default=[], help="thresholds fixed beforehand: X or name=X")
    ap.add_argument("--groups", help="density.csv: also report isolated and crowded clips apart")
    ap.add_argument("--floor", type=float, help="lines read off normal clips never go below this "
                    "(e.g. 0.5 = the verifier's P(yes) for a gated cascade)")
    ap.add_argument("--name", default="clips")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    classes = {v: spans[0][2].lower() or "incident" for v, spans in read_spans(a.labels).items()}
    rows = clips(a.scores, a.ids, classes)
    if not rows:
        sys.exit("no scored clips")
    fixed = {}                                   # the same threshold under two names is one column
    for t in a.threshold:
        lab, _, val = t.rpartition("=")
        fixed.setdefault(round(float(val), 4), []).append(lab)
    thresholds = [(f"{', '.join(x for x in labs if x) or 'fixed'} (score {t:g})", t) for t, labs in fixed.items()]
    if a.val_scores:
        ref, source = np.array([s for _, c, s in clips(a.val_scores, a.val_ids, classes) if c == "normal"]), "validation"
    else:
        ref, source = np.array([s for _, c, s in rows if c == "normal"]), "oracle"
    if len(ref):
        thresholds += [(f"{f:.0%} of {source} normal clips flagged" + (f", at least {a.floor:g}" if a.floor is not None else ""),
                        max(quantile_line(ref, f), a.floor) if a.floor is not None else quantile_line(ref, f))
                       for f in a.fpr]
    if not thresholds:
        sys.exit("no normal clips and no --threshold: nothing to set a threshold with")

    lines, summary = report(rows, thresholds, a.name)
    out = {"all": summary, "thresholds": dict(thresholds), "threshold_source": source}
    if a.groups:
        with open(a.groups, newline="") as f:
            place = {r["video"]: r["place"] for r in csv.DictReader(f)}
        for g, title in (("iso", "isolated"), ("crowd", "crowded")):
            sub = [r for r in rows if place.get(r[0]) == g]
            if sub:
                more, out[g] = report(sub, thresholds, f"{a.name}, {title} clips")
                lines += more
    text = "\n".join(lines)
    dst = pathlib.Path(a.out)
    dst.mkdir(parents=True, exist_ok=True)
    (dst / "clips.md").write_text(text + "\n")
    (dst / "clips.json").write_text(json.dumps(out, indent=1))
    print(text)
    print(f"-> {dst}/clips.md, {dst}/clips.json")


if __name__ == "__main__":
    main()
