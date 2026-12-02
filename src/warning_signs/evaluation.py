"""Headline evaluation: recall at a budget of false alarms per camera-day.

Every method (rules, GNN, pixel MIL, VLM) saves its scores in one format, so the same code
compares them:
  scores file (.pkl): list of dicts, one per video
      {"video": str, "t0": (W,) seconds, "t1": (W,) seconds, "scores": (W,), "hours": float}
      ("hours" is optional; default = last window end)
  incidents CSV: video,start_s,end_s,behaviour   (docs/label_guide.md)
  ignore CSV:    video,start_s,end_s[,...]       ("no score" spans, e.g. unscreened events)
  look-alike CSV: video,start_s,end_s,label      (couples, friends, ... for flag rates)

Recall counts every incident in the evaluated videos; false alarms count every evaluated video.
Long normal footage (HuVAD, CHAD, MEVA) is what makes "per camera-day" meaningful.
Alarm events follow metrics.alerts_from_scores / event_metrics (ActEV-style, one-to-one).
"""
import os
import csv
import math
import pickle
from collections import defaultdict

import numpy as np

from .metrics import alerts_from_scores, average_precision, event_metrics, roc_auc


# ----------------------------------------------------------------------------- input / output
def save_scores(path, videos):
    clean = [{"video": v["video"], "t0": np.asarray(v["t0"], float), "t1": np.asarray(v["t1"], float),
              "scores": np.asarray(v["scores"], float),
              **({"hours": float(v["hours"])} if v.get("hours") else {})} for v in videos]
    tmp = f"{path}.tmp"                      # written whole, then renamed: a killed job cannot leave half a file
    with open(tmp, "wb") as f:
        pickle.dump(clean, f)
    os.replace(tmp, path)


def load_scores(paths):
    out = {}
    for p in paths:
        with open(p, "rb") as f:
            for v in pickle.load(f):
                out[v["video"]] = v
    return out


def read_spans(paths, label_col=3):
    """CSV(s) with video,start_s,end_s[,label] -> {video: [(start, end, label), ...]}."""
    spans = defaultdict(list)
    for p in paths or []:
        with open(p, newline="") as f:
            rows = csv.reader(f)
            next(rows, None)
            for r in rows:
                if len(r) >= 3:
                    lab = r[label_col] if len(r) > label_col else ""
                    spans[r[0]].append((float(r[1]), float(r[2]), lab))
    return dict(spans)


def assemble(scores, incidents=None, ignore=None, lookalikes=None):
    """Join scores with labels. Videos without incidents are pure negatives."""
    incidents, ignore, lookalikes = incidents or {}, ignore or {}, lookalikes or {}
    missing = [v for v in incidents if v not in scores]
    if missing:   # normal when one label file covers several splits
        print(f"(labels for {len(missing)} videos without scores are ignored)")
    videos = []
    for vid, rec in scores.items():
        t1 = np.asarray(rec["t1"], float)
        videos.append(dict(
            video=vid, t0=np.asarray(rec["t0"], float), t1=t1,
            scores=np.asarray(rec["scores"], float),
            hours=float(rec.get("hours") or (t1.max() / 3600 if len(t1) else 0.0)),
            incidents=[(s, e) for s, e, _ in incidents.get(vid, [])],
            behaviours=[b for _, _, b in incidents.get(vid, [])],
            ignore=[(s, e) for s, e, *_ in ignore.get(vid, [])],
            lookalikes=lookalikes.get(vid, [])))
    return videos


# ----------------------------------------------------------------------------- counting
def video_counts(v, thr, alarm_kw=None, match_kw=None):
    """(caught, n_incidents, false_alarms, n_alerts, hours) for one video at one threshold."""
    alarm_kw, match_kw = alarm_kw or {}, match_kw or {}
    alerts = alerts_from_scores(v["t0"], v["t1"], v["scores"], thr, **alarm_kw)
    _, fa, caught, n = event_metrics(alerts, v["incidents"], v["ignore"],
                                     warmup_s=alarm_kw.get("warmup_s", 0.0), **match_kw)
    return np.array([caught, n, fa, len(alerts), v["hours"]], float), alerts


def totals_to_row(thr, t):
    caught, n, fa, alerts, hours = t
    return dict(threshold=float(thr), recall=caught / n if n else float("nan"), caught=int(caught),
                incidents=int(n), false_alarms=int(fa), alerts=int(alerts), hours=float(hours),
                fa_per_day=fa / hours * 24 if hours else float("nan"),
                alerts_per_hour=alerts / hours if hours else float("nan"))


def default_thresholds(videos, n=201):
    s = np.concatenate([v["scores"] for v in videos if len(v["scores"])])
    qs = np.unique(np.quantile(s, np.linspace(0, 1, n)))
    return np.unique(np.r_[qs, s.max() + 1e-6])          # the last one raises no alarm at all


def sweep(videos, thresholds=None, alarm_kw=None, match_kw=None):
    thresholds = default_thresholds(videos) if thresholds is None else thresholds
    rows = []
    for thr in thresholds:
        t = sum(video_counts(v, thr, alarm_kw, match_kw)[0] for v in videos)
        rows.append(totals_to_row(thr, t))
    return rows


def pick_threshold(rows, budget):
    """Highest recall with false alarms/camera-day <= budget (ties: fewer alerts)."""
    ok = [r for r in rows if r["fa_per_day"] <= budget and math.isfinite(r["recall"])]
    if not ok:
        return None
    return max(ok, key=lambda r: (r["recall"], -r["alerts"]))


def poisson_upper(k, alpha=0.05):
    """One-sided (1 - alpha) upper bound on a Poisson mean after observing k events
    (k = 0 gives the 'rule of three': about 3.0)."""
    if k > 300:                                   # normal approximation; exact sum would underflow
        return k + 1.645 * math.sqrt(k) + 1.0

    def cdf(lam):
        term = total = math.exp(-lam)
        for i in range(1, int(k) + 1):
            term *= lam / i
            total += term
        return total
    lo, hi = 0.0, max(10.0, 5.0 * (k + 1))
    for _ in range(100):
        mid = (lo + hi) / 2
        if cdf(mid) > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def bootstrap(videos, thr, n_boot=1000, seed=0, alarm_kw=None, match_kw=None, alpha=0.05):
    """95% intervals for recall and false alarms/camera-day at a fixed threshold,
    resampling videos with replacement."""
    per = np.array([video_counts(v, thr, alarm_kw, match_kw)[0] for v in videos])
    rng = np.random.default_rng(seed)
    rec, fa = [], []
    for _ in range(n_boot):
        t = per[rng.integers(0, len(per), len(per))].sum(0)
        if t[1] > 0:
            rec.append(t[0] / t[1])
        if t[4] > 0:
            fa.append(t[2] / t[4] * 24)
    q = [100 * alpha / 2, 100 * (1 - alpha / 2)]
    return dict(recall_ci=[float(x) for x in np.percentile(rec, q)] if rec else [float("nan")] * 2,
                fa_per_day_ci=[float(x) for x in np.percentile(fa, q)] if fa else [float("nan")] * 2)


def window_auc_ap(videos, min_overlap_s=1.0):
    """Window-level AUC/AP (comparable with the literature); window label = overlaps an incident."""
    ys, ss = [], []
    for v in videos:
        for a, b, s in zip(v["t0"], v["t1"], v["scores"]):
            best = max((min(b, e) - max(a, st) for st, e in v["incidents"]), default=0.0)
            ys.append(int(best >= min(min_overlap_s, b - a)))
            ss.append(s)
    y, s = np.array(ys), np.array(ss)
    if y.min(initial=1) == y.max(initial=0):
        return float("nan"), float("nan")
    return roc_auc(y, s), average_precision(y, s)


def lookalike_flags(videos, thr, alarm_kw=None):
    """{label: (flagged, total)}: a look-alike segment is flagged if any alert overlaps it."""
    out = defaultdict(lambda: [0, 0])
    for v in videos:
        if not v["lookalikes"]:
            continue
        alerts = alerts_from_scores(v["t0"], v["t1"], v["scores"], thr, **(alarm_kw or {}))
        for s, e, lab in v["lookalikes"]:
            out[lab][1] += 1
            out[lab][0] += int(any(min(e, b) > max(s, a) for a, b in alerts))
    return {k: tuple(x) for k, x in sorted(out.items())}


def evaluate(test, budgets=(0.1, 1.0, 5.0, 14.4), val=None, n_boot=1000, alarm_kw=None,
             match_kw=None, seed=0):
    """Full report for one method. Thresholds come from `val` when given (the honest setting);
    otherwise from the test sweep itself, marked 'oracle' (fine for curves, not for claims)."""
    curve = sweep(test, alarm_kw=alarm_kw, match_kw=match_kw)
    val_curve = sweep(val, alarm_kw=alarm_kw, match_kw=match_kw) if val else None
    hours = sum(v["hours"] for v in test)
    auc, ap = window_auc_ap(test)
    report = dict(videos=len(test), hours=hours, camera_days=hours / 24,
                  incidents=int(sum(len(v["incidents"]) for v in test)),
                  window_auc=auc, window_ap=ap, threshold_source="validation" if val else "oracle",
                  budgets=[])
    for b in budgets:
        chosen = pick_threshold(val_curve if val else curve, b)
        if chosen is None:
            report["budgets"].append(dict(budget=b, threshold=None))
            continue
        thr = chosen["threshold"]
        t = sum(video_counts(v, thr, alarm_kw, match_kw)[0] for v in test)
        row = totals_to_row(thr, t)
        row.update(budget=b, **bootstrap(test, thr, n_boot, seed, alarm_kw, match_kw))
        row["fa_per_day_upper95"] = poisson_upper(row["false_alarms"]) / hours * 24 if hours else None
        row["lookalikes_flagged"] = lookalike_flags(test, thr, alarm_kw)
        report["budgets"].append(row)
    return report, curve
