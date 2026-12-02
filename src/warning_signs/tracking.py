"""Join broken tracks after tracking ("stitching"), for recorded video.

A tracker often loses a person for a moment (occlusion, a missed detection) and gives them a new ID.
stitch() joins a track that ends to one that starts shortly afterwards, near where the first track was
heading, with a similar body size. Each track end links to at most one track start (optimal one-to-one
assignment), and chains of links share one ID. It only uses positions and box sizes, never appearance.
"""
import numpy as np


def _ends(frame, tid, box, k=5):
    """Per track: first/last frame, foot point, box height and velocity (pixels per frame) at both ends."""
    foot = np.stack([(box[:, 0] + box[:, 2]) / 2, box[:, 3]], 1)
    h = box[:, 3] - box[:, 1]
    order = np.lexsort((frame, tid))                       # by track, then time: one sort, not a scan per track
    out = {}
    for m in np.split(order, np.flatnonzero(np.diff(tid[order])) + 1):
        f, p = frame[m].astype(float), foot[m]
        j = min(k, len(m)) - 1
        out[tid[m[0]]] = dict(f0=f[0], f1=f[-1], p0=p[0], p1=p[-1], h0=float(np.median(h[m[:k]])),
                              h1=float(np.median(h[m[-k:]])), v0=(p[j] - p[0]) / max(f[j] - f[0], 1.0),
                              v1=(p[-1] - p[-1 - j]) / max(f[-1] - f[-1 - j], 1.0))
    return out


def stitch(frame, tid, box, fps, max_gap_s=2.0, max_dist=1.0, size_ratio=1.5):
    """Return new track IDs. max_dist is in body heights (plus 0.5 per second of gap)."""
    from scipy.optimize import linear_sum_assignment
    frame, tid = np.asarray(frame), np.asarray(tid)
    if len(tid) == 0:
        return tid.copy()
    e = _ends(frame, tid, np.asarray(box, float))
    ids = list(e)
    starts = sorted(ids, key=lambda t: e[t]["f0"])
    start_f = np.array([e[t]["f0"] for t in starts])
    max_gap = max_gap_s * fps
    rows, cols, costs = [], [], []
    for a in ids:
        A = e[a]
        lo, hi = np.searchsorted(start_f, A["f1"], "right"), np.searchsorted(start_f, A["f1"] + max_gap, "right")
        for b in starts[lo:hi]:
            if b == a:
                continue
            B = e[b]
            gap = B["f0"] - A["f1"]
            if not (1 / size_ratio <= B["h0"] / max(A["h1"], 1.0) <= size_ratio):
                continue
            h = (A["h1"] + B["h0"]) / 2
            d = np.linalg.norm(A["p1"] + A["v1"] * gap - B["p0"]) / max(h, 1.0)
            if d <= max_dist + 0.5 * gap / fps:
                rows.append(a), cols.append(b), costs.append(d + 0.5 * gap / fps)
    if not rows:
        return tid.copy()
    ra, cb = sorted(set(rows)), sorted(set(cols))
    ri, ci = {t: i for i, t in enumerate(ra)}, {t: i for i, t in enumerate(cb)}
    cost = np.full((len(ra), len(cb)), 1e6)
    for a, b, c in zip(rows, cols, costs):
        cost[ri[a], ci[b]] = min(cost[ri[a], ci[b]], c)
    parent = {t: t for t in ids}

    def root(t):
        while parent[t] != t:
            parent[t] = parent[parent[t]]
            t = parent[t]
        return t
    for i, j in zip(*linear_sum_assignment(cost)):
        if cost[i, j] < 1e6:
            parent[root(cb[j])] = root(ra[i])
    return np.array([root(t) for t in tid], dtype=np.int64)
