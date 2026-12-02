"""Stage 3 inputs: hand-crafted interaction features between tracked people.

Units: positions are measured in "body heights" (a person's box height), so features are
comparable for people near and far from the camera without calibrating the camera.
Time is in seconds.

Main entry points
  load_poses(path)                      -> dict from pose_extract .npz
  make_window(poses, t0, t1)            -> Window (dense per-person arrays for one time window)
  interaction_graph(window)             -> node features, edge index, edge features

Vehicles (item 4, 13 Nov): make_window(..., vehicles=load_vehicles(path)) adds the motorbikes, bicycles,
cars, buses and trucks that scripts/detect_vehicles.py found as extra nodes (kind 1 = two-wheeler,
2 = other vehicle). They have no skeleton. Person-vehicle pairs become edges (a bike closing in on a
pedestrian, a person pulled towards a car), measured in the person's body heights; vehicle-vehicle pairs
are not. A person's "on_vehicle" is the share of the window their hips sit inside a vehicle's box (a
rider). Windows built without vehicles have exactly the person features they had before.
The last NODE_FEATURES and EDGE_FEATURES were added on 13 Nov; older window files lack them, and
fit_width() pads them with zeros (which is what they are when there are no vehicles).
"""
import warnings
from dataclasses import dataclass

import numpy as np

from . import KP

NODE_FEATURES = ["speed_mean", "speed_max", "accel_max", "n_near", "encircle",
                 "visible_frac", "kpt_conf",
                 "is_two_wheeler", "is_vehicle", "on_vehicle"]
EDGE_FEATURES = ["dist_mean", "dist_min", "dist_last", "closing_speed", "close_frac",
                 "heading_cos", "follow_err", "follow_lag", "follow_gain",
                 "speed_a", "speed_b", "speed_b_ratio", "contact_min", "contact_frac",
                 "covis_frac", "conf_a", "conf_b",
                 "from_vehicle", "to_vehicle"]
N_NODE_OLD, N_EDGE_OLD = 7, 17                  # widths of window files built before 13 Nov

VEHICLE_CLASSES = {1: "bicycle", 2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}   # COCO class ids
TWO_WHEELERS = {1, 3}
VEHICLE_ID_OFFSET = 1_000_000                   # vehicle node ids, apart from person track ids


def fit_width(x, n):
    """(rows, k) -> (rows, n): pad missing feature columns with zeros (older files), or cut extra ones
    (a checkpoint trained before features were added sees exactly its own columns)."""
    x = np.asarray(x, np.float32)
    if x.ndim != 2 or x.shape[1] == n:
        return x.reshape(-1, n) if x.size == 0 else x
    if x.shape[1] > n:
        return x[:, :n]
    return np.concatenate([x, np.zeros((len(x), n - x.shape[1]), np.float32)], 1)


def load_poses(path):
    d = np.load(path)
    out = {k: d[k] for k in d.files}
    for k in ("fps", "width", "height", "n_frames"):
        out[k] = out[k].item()
    frames = np.unique(out["frame"])
    out["stride"] = int(np.min(np.diff(frames))) if len(frames) > 1 else 1
    return out


def load_vehicles(path):
    """Vehicle file from scripts/detect_vehicles.py: frame, track_id, box, box_conf, cls, fps, ..."""
    d = np.load(path)
    out = {k: d[k] for k in d.files}
    for k in ("fps", "width", "height", "n_frames"):
        if k in out:
            out[k] = out[k].item()
    return out


@dataclass
class Window:
    ids: np.ndarray        # (P,) track ids (vehicles: VEHICLE_ID_OFFSET + their track id)
    foot: np.ndarray       # (P, T, 2) ground point in pixels, NaN where missing
    height: np.ndarray     # (P,) median box height in pixels
    kpt: np.ndarray        # (P, T, 17, 2) pixels, NaN where missing (always for vehicles)
    kpt_conf: np.ndarray   # (P, T, 17) 0 where missing
    valid: np.ndarray      # (P, T) bool
    dt: float              # seconds between consecutive columns
    t0: float
    t1: float
    box: np.ndarray = None   # (P, T, 4) x1, y1, x2, y2 in pixels, NaN where missing
    kind: np.ndarray = None  # (P,) 0 person, 1 two-wheeler, 2 other vehicle (None: all people)

    def kinds(self):
        return self.kind if self.kind is not None else np.zeros(len(self.ids), np.int8)


def _interp_gaps(x, valid, max_gap):
    """Linearly fill gaps of <= max_gap columns along axis 0 of x (T, ...)."""
    x = x.copy()
    idx = np.flatnonzero(valid)
    if len(idx) < 2:
        return x, valid
    filled = valid.copy()
    for a, b in zip(idx[:-1], idx[1:]):
        if 1 < b - a <= max_gap + 1:
            w = (np.arange(a + 1, b) - a) / (b - a)
            shape = (-1,) + (1,) * (x.ndim - 1)
            x[a + 1:b] = x[a] + w.reshape(shape) * (x[b] - x[a])
            filled[a + 1:b] = True
    return x, filled


def make_window(poses, t0, t1, min_visible=0.3, max_gap_s=0.5, vehicles=None):
    """Dense arrays for people visible in [t0, t1) seconds (at least min_visible of the time), plus the
    vehicles of `vehicles` (load_vehicles) visible as long, when given."""
    fps, step = poses["fps"], poses["stride"]
    f0, f1 = int(round(t0 * fps)), int(round(t1 * fps))
    cols = np.arange(f0 - f0 % step, f1, step)
    cols = cols[cols >= f0]
    T = len(cols)
    sel = (poses["frame"] >= f0) & (poses["frame"] < f1)
    frame, tid = poses["frame"][sel], poses["track_id"][sel]
    box, kpt, kconf = poses["box"][sel], poses["kpt"][sel], poses["kpt_conf"][sel]
    max_gap = int(round(max_gap_s * fps / step))

    ids, foots, heights, kpts, kconfs, valids, boxes, kinds = [], [], [], [], [], [], [], []
    col_of = {f: i for i, f in enumerate(cols)}
    for t in np.unique(tid):
        m = tid == t
        c = np.array([col_of.get(f, -1) for f in frame[m]])
        ok = c >= 0
        if ok.sum() < max(2, min_visible * T):
            continue
        c = c[ok]
        b, k, kc = box[m][ok], kpt[m][ok], kconf[m][ok]
        foot = np.full((T, 2), np.nan, np.float32)
        foot[c] = np.stack([(b[:, 0] + b[:, 2]) / 2, b[:, 3]], 1)
        bx = np.full((T, 4), np.nan, np.float32)
        bx[c] = b
        kp = np.full((T, 17, 2), np.nan, np.float32)
        kp[c] = k
        kcf = np.zeros((T, 17), np.float32)
        kcf[c] = kc
        valid = np.zeros(T, bool)
        valid[c] = True
        foot, filled = _interp_gaps(foot, valid, max_gap)
        kp, _ = _interp_gaps(kp, valid, max_gap)
        bx, _ = _interp_gaps(bx, valid, max_gap)
        ids.append(t)
        foots.append(foot)
        heights.append(np.median(b[:, 3] - b[:, 1]))
        kpts.append(kp)
        kconfs.append(kcf)
        valids.append(filled)
        boxes.append(bx)
        kinds.append(0)
    for vid, foot, h, bx, valid, kind in _vehicle_nodes(vehicles, cols, fps, min_visible, max_gap_s):
        ids.append(vid)
        foots.append(foot)
        heights.append(h)
        kpts.append(np.full((T, 17, 2), np.nan, np.float32))
        kconfs.append(np.zeros((T, 17), np.float32))
        valids.append(valid)
        boxes.append(bx)
        kinds.append(kind)

    P = len(ids)
    return Window(
        ids=np.array(ids, np.int64),
        foot=np.stack(foots) if P else np.zeros((0, T, 2), np.float32),
        height=np.array(heights, np.float32),
        kpt=np.stack(kpts) if P else np.zeros((0, T, 17, 2), np.float32),
        kpt_conf=np.stack(kconfs) if P else np.zeros((0, T, 17), np.float32),
        valid=np.stack(valids) if P else np.zeros((0, T), bool),
        dt=step / fps, t0=t0, t1=t1,
        box=np.stack(boxes) if P else np.zeros((0, T, 4), np.float32),
        kind=np.array(kinds, np.int8),
    )


def _vehicle_nodes(veh, cols, fps, min_visible, max_gap_s):
    """Vehicle tracks on the window's columns (their own frame grid may be coarser): boxes are
    interpolated between detections no more than max_gap_s from a column. Yields
    (id, foot (T,2), height, box (T,4), valid (T,), kind)."""
    T = len(cols)
    if veh is None or T == 0 or not len(veh.get("frame", [])):
        return
    vfps = float(veh.get("fps", fps)) or fps
    if abs(vfps - fps) > 0.01:                            # same video, so the same frame rate is expected
        raise ValueError(f"vehicle file at {vfps} fps, poses at {fps} fps")
    gap = max(max_gap_s * fps, 0.5 * float(veh.get("stride", 1)))
    sel = (veh["frame"] >= cols[0] - gap) & (veh["frame"] <= cols[-1] + gap)
    fr_all, tid_all, box_all, cls_all = (veh[k][sel] for k in ("frame", "track_id", "box", "cls"))
    for t in np.unique(tid_all):
        m = tid_all == t
        fr, first = np.unique(fr_all[m], return_index=True)
        b = box_all[m][first]
        pos = np.clip(np.searchsorted(fr, cols), 1, len(fr) - 1) if len(fr) > 1 else np.zeros(T, int)
        near = np.minimum(np.abs(cols - fr[pos - 1]), np.abs(fr[pos] - cols)) if len(fr) > 1 \
            else np.abs(cols - fr[0])
        valid = (near <= gap) & (cols >= fr[0] - gap) & (cols <= fr[-1] + gap)
        if valid.sum() < max(2, min_visible * T):
            continue
        bx = np.stack([np.interp(cols, fr, b[:, k]) for k in range(4)], 1).astype(np.float32)
        bx[~valid] = np.nan
        foot = np.stack([(bx[:, 0] + bx[:, 2]) / 2, bx[:, 3]], 1)
        vals, counts = np.unique(cls_all[m], return_counts=True)
        kind = 1 if int(vals[counts.argmax()]) in TWO_WHEELERS else 2
        h = float(np.nanmedian(bx[valid, 3] - bx[valid, 1]))
        yield VEHICLE_ID_OFFSET + int(t), foot, h, bx, valid, kind


def _nanmean(x, default=0.0):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(x.mean()) if len(x) else default


def _velocity(p, dt):
    """(T, 2) positions -> (T, 2) velocity via central differences (NaN-safe)."""
    v = np.full_like(p, np.nan)
    if len(p) >= 3:
        v[1:-1] = (p[2:] - p[:-2]) / (2 * dt)
    return v


def _torso_box(kpt, conf, thr=0.3):
    """(T,17,2) -> (T,4) x1,y1,x2,y2 around shoulders+hips; NaN when unreliable."""
    idx = [KP["left_shoulder"], KP["right_shoulder"], KP["left_hip"], KP["right_hip"]]
    pts = kpt[:, idx]
    ok = conf[:, idx] > thr
    pts = np.where(ok[..., None], pts, np.nan)
    with warnings.catch_warnings():          # frames with no reliable torso point are expected
        warnings.simplefilter("ignore", RuntimeWarning)
        lo, hi = np.nanmin(pts, axis=1), np.nanmax(pts, axis=1)
    box = np.concatenate([lo, hi], axis=1)
    box[ok.sum(1) < 3] = np.nan
    return box


def pair_scale(w, a, b):
    """Body height that measures the pair: the mean of two people, or the person's alone when the other
    node is a vehicle (a car's box height says nothing about distances)."""
    k = w.kinds()
    if k[a] == 0 and k[b] == 0:
        return float(np.mean([w.height[a], w.height[b]])) or 1.0
    return float(w.height[a] if k[a] == 0 else w.height[b]) or 1.0


def pair_features(w, a, b, max_lag_s=3.0, close=2.5):
    """Features for the ordered pair a -> b ("what is a doing to b")."""
    kind = w.kinds()
    scale = pair_scale(w, a, b)
    pa, pb = w.foot[a] / scale, w.foot[b] / scale              # body heights
    both = w.valid[a] & w.valid[b]
    T = len(both)
    f = dict.fromkeys(EDGE_FEATURES, 0.0)
    f["covis_frac"] = both.mean() if T else 0.0
    f["from_vehicle"], f["to_vehicle"] = float(kind[a] != 0), float(kind[b] != 0)
    if both.sum() < 3:
        return f

    d = np.linalg.norm(pa - pb, axis=1)
    db = d[both]
    t = np.arange(T)[both] * w.dt
    f["dist_mean"], f["dist_min"], f["dist_last"] = db.mean(), db.min(), db[-1]
    f["closing_speed"] = float(np.polyfit(t, db, 1)[0]) if len(t) >= 2 else 0.0
    f["close_frac"] = float((db < close).mean())      # ~4 m: typical following distance

    va, vb = _velocity(pa, w.dt), _velocity(pb, w.dt)
    sa, sb = np.linalg.norm(va, axis=1), np.linalg.norm(vb, axis=1)
    f["speed_a"], f["speed_b"] = _nanmean(sa), _nanmean(sb)
    moving = both & (sa > 0.2) & (sb > 0.2)
    if moving.sum() >= 2:
        cos = (va * vb).sum(1) / (sa * sb + 1e-9)
        f["heading_cos"] = _nanmean(cos[moving])
    third = max(1, T // 3)
    f["speed_b_ratio"] = _nanmean(sb[-third:], 0.0) / (_nanmean(sb[:third], 0.0) + 0.1)

    # Following: a is now roughly where b was `lag` seconds ago, for some lag.
    b_path = np.nansum(np.linalg.norm(np.diff(pb, axis=0), axis=1))
    best_err, best_lag = np.inf, 0.0
    if b_path > 1.0:
        for k in range(1, int(max_lag_s / w.dt) + 1):
            m = w.valid[a][k:] & w.valid[b][:-k]
            if m.sum() < max(3, 0.3 * T):
                continue
            err = np.linalg.norm(pa[k:][m] - pb[:-k][m], axis=1).mean()
            if err < best_err:
                best_err, best_lag = err, k * w.dt
    if np.isfinite(best_err):
        f["follow_err"], f["follow_lag"] = float(best_err), float(best_lag)
        f["follow_gain"] = float(db.mean() - best_err)
    else:
        f["follow_err"] = float(db.mean())

    # Contact proxy: a's wrists inside b's (slightly enlarged) torso box, or inside b's box if b is a vehicle
    # (reaching into a car, being pulled towards one).
    tb = _torso_box(w.kpt[b], w.kpt_conf[b]) if kind[b] == 0 else w.box[b]
    pad = 0.1 * scale
    dmin = np.full(T, np.nan)
    for wr in (KP["left_wrist"], KP["right_wrist"]):
        p = w.kpt[a][:, wr]
        ok = (w.kpt_conf[a][:, wr] > 0.3) & np.isfinite(tb).all(1)
        dx = np.maximum.reduce([tb[:, 0] - pad - p[:, 0], np.zeros(T), p[:, 0] - tb[:, 2] - pad])
        dy = np.maximum.reduce([tb[:, 1] - pad - p[:, 1], np.zeros(T), p[:, 1] - tb[:, 3] - pad])
        dist = np.hypot(dx, dy) / scale
        dmin = np.where(ok, np.fmin(dmin, dist), dmin)
    if np.isfinite(dmin).any():
        f["contact_min"] = float(np.nanmin(dmin))
        f["contact_frac"] = float(np.nanmean(dmin < 0.05))
    else:
        f["contact_min"] = 5.0

    f["conf_a"] = float(w.kpt_conf[a][w.valid[a]].mean()) if w.valid[a].any() else 0.0
    f["conf_b"] = float(w.kpt_conf[b][w.valid[b]].mean()) if w.valid[b].any() else 0.0
    return f


def _on_vehicle(w, i):
    """Share of person i's visible columns with the hips inside a vehicle box (raised by half its
    height, as a rider sits above the bike's box)."""
    kind = w.kinds()
    veh = np.flatnonzero(kind != 0)
    if kind[i] != 0 or not len(veh) or w.box is None:
        return 0.0
    hips = w.kpt[i][:, [KP["left_hip"], KP["right_hip"]]]
    hc = w.kpt_conf[i][:, [KP["left_hip"], KP["right_hip"]]] > 0.2
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        hip = np.nanmean(np.where(hc[..., None], hips, np.nan), axis=1)          # (T, 2)
    box = w.box[i]
    centre = np.stack([(box[:, 0] + box[:, 2]) / 2, box[:, 1] + 0.55 * (box[:, 3] - box[:, 1])], 1)
    hip = np.where(np.isfinite(hip), hip, centre)
    on = np.zeros(len(hip), bool)
    for j in veh:
        vb = w.box[j]
        vh = vb[:, 3] - vb[:, 1]
        with np.errstate(invalid="ignore"):
            on |= ((hip[:, 0] >= vb[:, 0]) & (hip[:, 0] <= vb[:, 2]) &
                   (hip[:, 1] >= vb[:, 1] - 0.5 * vh) & (hip[:, 1] <= vb[:, 3]))
    seen = w.valid[i]
    return float(on[seen].mean()) if seen.any() else 0.0


def node_features(w, near=2.0, circle_r=2.5):
    P, T = w.valid.shape
    kind = w.kinds()
    out = np.zeros((P, len(NODE_FEATURES)), np.float32)
    for i in range(P):
        s = w.height[i] or 1.0
        p = w.foot[i] / s
        v = _velocity(p, w.dt)
        sp = np.linalg.norm(v, axis=1)
        acc = np.diff(sp) / w.dt if T > 1 else np.array([0.0])
        n_near, cover = [], 0.0
        for t in range(T):
            if not w.valid[i, t] or kind[i] != 0:
                continue
            others = [j for j in range(P) if j != i and w.valid[j, t] and kind[j] == 0]
            if not others:
                n_near.append(0)
                continue
            rel = np.array([w.foot[j, t] / np.mean([w.height[i], w.height[j]]) for j in others]) - p[t]
            dist = np.linalg.norm(rel, axis=1)
            n_near.append(int((dist < near).sum()))
            close = rel[dist < circle_r]
            if len(close) >= 2:
                ang = np.sort(np.arctan2(close[:, 1], close[:, 0]))
                gaps = np.diff(np.concatenate([ang, ang[:1] + 2 * np.pi]))
                cover = max(cover, 1.0 - gaps.max() / (2 * np.pi))
        out[i] = [_nanmean(sp), float(np.nanmax(sp)) if np.isfinite(sp).any() else 0.0,
                  float(np.nanmax(acc)) if np.isfinite(acc).any() else 0.0,
                  _nanmean(n_near), cover, float(w.valid[i].mean()),
                  float(w.kpt_conf[i][w.valid[i]].mean()) if w.valid[i].any() else 0.0,
                  float(kind[i] == 1), float(kind[i] != 0), _on_vehicle(w, i)]
    return out


def interaction_graph(w, radius=4.0, min_covis=0.25, max_lag_s=3.0):
    """People (and vehicles) = nodes; directed edges between two nodes, at least one of them a person,
    that are both in view for min_covis of the window and come within `radius` body heights."""
    P = len(w.ids)
    kind = w.kinds()
    node = node_features(w)
    src, dst, feats = [], [], []
    for a in range(P):
        for b in range(P):
            if a == b or (kind[a] != 0 and kind[b] != 0):
                continue
            both = w.valid[a] & w.valid[b]
            if both.mean() < min_covis or not both.any():
                continue
            scale = pair_scale(w, a, b)
            d = np.linalg.norm(w.foot[a][both] - w.foot[b][both], axis=1) / scale
            if not np.isfinite(d).any() or np.nanmin(d) > radius:
                continue
            f = pair_features(w, a, b, max_lag_s=max_lag_s)
            src.append(a)
            dst.append(b)
            feats.append([f[k] for k in EDGE_FEATURES])
    edge_index = np.array([src, dst], np.int64).reshape(2, -1)
    edge_feat = np.nan_to_num(np.array(feats, np.float32).reshape(-1, len(EDGE_FEATURES)),
                              nan=0.0, posinf=5.0, neginf=-5.0)
    return np.nan_to_num(node), edge_index, edge_feat
