"""Evaluation metrics (numpy only).

Standard:     roc_auc, average_precision  (frame- or window-level scores vs 0/1 labels)
Operational:  alerts_from_scores -> event_metrics -> fa_curve -> recall_at_budget
              Alarm events follow an ActEV-style protocol (NIST ActEV / TRECVID SED / UK i-LIDS;
              see reports/Warning signs deep dive - solutions, data and collection.md, section 3d):
              - an alert is a run of windows scoring >= threshold lasting at least min_duration_s;
                runs less than merge_gap_s apart are merged (the operator sees one alert);
              - an alert matches an incident if it overlaps the incident, widened by pre_s before
                and post_s after, by at least min(min_overlap_s, min_overlap_frac x incident length);
              - alerts and incidents are matched one-to-one, so a second alert on an incident that
                is already caught counts as a false alarm;
              - unmatched alerts inside a "no score" span (ambiguous footage) are not counted;
              - the first warmup_s seconds of each video are not scored (use 60 s on long footage,
                while the tracker starts up; 0 for short clips).
              "false alarms per camera-day" = unmatched alerts per scored hour, times 24.
Uncertainty:  bootstrap_ci over videos.
"""
import numpy as np


def roc_auc(labels, scores):
    """Probability a random positive outranks a random negative (ties count half)."""
    y = np.asarray(labels).astype(bool)
    s = np.asarray(scores, float)
    n_pos, n_neg = y.sum(), (~y).sum()
    if n_pos == 0 or n_neg == 0:
        return float("nan")
    order = np.argsort(s, kind="mergesort")
    ranks = np.empty(len(s), float)
    sorted_s = s[order]
    i = 0
    while i < len(s):                       # average ranks over ties
        j = i
        while j + 1 < len(s) and sorted_s[j + 1] == sorted_s[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return float((ranks[y].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def average_precision(labels, scores):
    """Area under the precision-recall curve (step-wise, as in scikit-learn)."""
    y = np.asarray(labels).astype(bool)
    s = np.asarray(scores, float)
    if y.sum() == 0:
        return float("nan")
    order = np.argsort(-s, kind="mergesort")
    y, s = y[order], s[order]
    tp = np.cumsum(y)
    fp = np.cumsum(~y)
    last = np.r_[np.flatnonzero(np.diff(s)), len(s) - 1]    # threshold boundaries
    precision = tp[last] / (tp[last] + fp[last])
    recall = tp[last] / y.sum()
    return float(np.sum(np.diff(np.r_[0.0, recall]) * precision))


def alerts_from_scores(t0, t1, scores, threshold, merge_gap_s=30.0, min_duration_s=1.0,
                       warmup_s=0.0):
    """Windows scoring >= threshold become alerts; alerts closer than merge_gap_s are merged
    (an operator sees one alert per incident, not one per window). Windows ending before
    warmup_s are ignored, and alerts shorter than min_duration_s are dropped."""
    t0, t1 = np.asarray(t0, float), np.asarray(t1, float)
    idx = np.flatnonzero((np.asarray(scores, float) >= threshold) & (t1 > warmup_s))
    idx = idx[np.argsort(t0[idx], kind="mergesort")]
    alerts = []
    for k in idx:
        s, e = max(float(t0[k]), warmup_s), float(t1[k])
        if alerts and s - alerts[-1][1] <= merge_gap_s:
            alerts[-1][1] = max(alerts[-1][1], e)
        else:
            alerts.append([s, e])
    return [(a, b) for a, b in alerts if b - a >= min_duration_s]


def _overlap(a, b):
    return max(0.0, min(a[1], b[1]) - max(a[0], b[0]))


def event_metrics(alerts, incidents, ignore=(), pre_s=2.0, post_s=10.0, min_overlap_s=1.0,
                  min_overlap_frac=0.5, warmup_s=0.0):
    """alerts, incidents, ignore: lists of (start_s, end_s) for one video.
    One-to-one matching (maximum bipartite matching) of alerts to incidents.
    Returns (n_true_alerts, n_false_alerts, n_incidents_caught, n_incidents)."""
    incidents = [g for g in incidents if g[1] > warmup_s]
    ok = []
    for a in alerts:
        row = []
        for g in incidents:
            ov = _overlap(a, (g[0] - pre_s, g[1] + post_s))
            row.append(ov > 0 and ov >= min(min_overlap_s, min_overlap_frac * (g[1] - g[0])))
        ok.append(row)

    owner = [-1] * len(incidents)            # owner[j] = alert matched to incident j

    def assign(i, seen):                     # augmenting path (Kuhn's algorithm)
        for j in range(len(incidents)):
            if ok[i][j] and not seen[j]:
                seen[j] = True
                if owner[j] == -1 or assign(owner[j], seen):
                    owner[j] = i
                    return True
        return False

    for i in range(len(alerts)):
        assign(i, [False] * len(incidents))
    matched = {i for i in owner if i >= 0}
    n_false = sum(1 for i, a in enumerate(alerts)
                  if i not in matched and not any(_overlap(a, z) > 0 for z in ignore))
    return len(matched), n_false, len(matched), len(incidents)


def fa_curve(videos, thresholds=None, merge_gap_s=30.0, min_duration_s=1.0, warmup_s=0.0,
             **match_kw):
    """videos: list of dicts with t0, t1, scores (per window), incidents [(s, e)], hours,
    and optionally ignore [(s, e)] ("no score" spans). match_kw go to event_metrics.
    Returns rows (threshold, recall, false_alarms_per_camera_day), one per threshold."""
    all_scores = np.concatenate([np.asarray(v["scores"], float) for v in videos])
    if thresholds is None:
        thresholds = np.unique(np.quantile(all_scores, np.linspace(0, 1, 201)))
    hours = sum(max(0.0, v["hours"] - warmup_s / 3600) for v in videos)
    rows = []
    for thr in thresholds:
        fa = caught = total = 0
        for v in videos:
            alerts = alerts_from_scores(v["t0"], v["t1"], v["scores"], thr, merge_gap_s,
                                        min_duration_s, warmup_s)
            _, f, c, n = event_metrics(alerts, v["incidents"], v.get("ignore", ()),
                                       warmup_s=warmup_s, **match_kw)
            fa, caught, total = fa + f, caught + c, total + n
        recall = caught / total if total else float("nan")
        rows.append((float(thr), recall, fa / hours * 24 if hours else float("nan")))
    return rows


def recall_at_budget(rows, budget_per_day=1.0):
    """Best recall among thresholds whose false alarms/camera-day <= budget."""
    ok = [r for r in rows if r[2] <= budget_per_day and np.isfinite(r[1])]
    if not ok:
        return 0.0, None
    best = max(ok, key=lambda r: (r[1], -r[2]))
    return best[1], best[0]


def bootstrap_ci(per_video, metric_fn, n_boot=1000, seed=0, alpha=0.05):
    """Resample videos with replacement; metric_fn(list_of_videos) -> float."""
    rng = np.random.default_rng(seed)
    n = len(per_video)
    vals = []
    for _ in range(n_boot):
        sample = [per_video[i] for i in rng.integers(0, n, n)]
        v = metric_fn(sample)
        if np.isfinite(v):
            vals.append(v)
    if not vals:
        return float("nan"), float("nan")
    return float(np.quantile(vals, alpha / 2)), float(np.quantile(vals, 1 - alpha / 2))
