"""Synthetic street scenes as pose tracks, for tests and for RQ3 (hard negatives).

A scene is a few people moving on the ground plane, in body heights (bh) and seconds. It is
rendered into the same .npz format as pose_extract (pixels), with incident labels, so every
later stage (windows, rules, GNN, evaluation) runs on it unchanged.

Positives (incident labels):  following, chasing, grabbing, snatching, encircling, blocking
Look-alikes (no incident):    walk_together, hand_in_hand, same_direction, overtaking,
                              group_chat, running_for_bus, handshake, hug, pass_by

These are cartoons: one skeleton template with a simple leg and arm swing, a flat camera, and
random noise, dropped detections and the occasional ID switch. They test the trajectory and
contact cues and give controlled look-alikes. Report results on them separately from real
footage, and never use them as the only test set.
"""
from dataclasses import dataclass, field

import numpy as np

from . import KP

# Standing skeleton relative to the foot point, in body heights (image y grows downwards).
TEMPLATE = np.array([
    [0.00, -0.93], [-0.02, -0.95], [0.02, -0.95], [-0.05, -0.93], [0.05, -0.93],
    [-0.12, -0.80], [0.12, -0.80], [-0.16, -0.62], [0.16, -0.62], [-0.17, -0.45], [0.17, -0.45],
    [-0.08, -0.48], [0.08, -0.48], [-0.08, -0.25], [0.08, -0.25], [-0.08, 0.00], [0.08, 0.00],
], np.float32)
TORSO = np.array([0.0, -0.65], np.float32)      # torso centre relative to the foot point
WALK, RUN = (0.9, 1.5), (2.5, 4.0)             # speeds in bh/s

POSITIVES = ["following", "chasing", "grabbing", "snatching", "encircling", "blocking"]
LOOKALIKES = ["walk_together", "hand_in_hand", "same_direction", "overtaking", "group_chat",
              "running_for_bus", "handshake", "hug", "pass_by"]


@dataclass
class Scene:
    T: int
    fps: float
    paths: dict = field(default_factory=dict)     # id -> (T, 2) ground position in bh, NaN = absent
    contacts: list = field(default_factory=list)  # (actor, target, f0, f1, kind)
    incidents: list = field(default_factory=list)  # (start_s, end_s, behaviour)
    kind: str = ""

    def add(self, pid, path):
        self.paths[pid] = np.asarray(path, np.float32)
        return pid


# ----------------------------------------------------------------------------- paths
def _times(sc):
    return np.arange(sc.T) / sc.fps


def walk_path(rng, T, fps, start, heading, speed, turns=1, turn_deg=(30, 100), t_turn=None):
    """Smooth walk: constant speed (+-10%), `turns` heading changes spread over ~1 s each."""
    dt = 1.0 / fps
    h = np.full(T, float(heading))
    times = t_turn if t_turn is not None else np.sort(rng.uniform(0.25, 0.85, turns)) * T / fps
    for tt in np.atleast_1d(times):
        delta = np.deg2rad(rng.uniform(*turn_deg)) * rng.choice([-1, 1])
        ramp = np.clip((np.arange(T) * dt - tt) / 1.0, 0, 1)
        h = h + delta * ramp
    sp = speed * (1 + 0.1 * np.sin(np.arange(T) * dt * rng.uniform(0.3, 0.8) + rng.uniform(0, 6)))
    step = np.stack([np.cos(h), np.sin(h)], 1) * (sp * dt)[:, None]
    return np.asarray(start, np.float32) + np.vstack([[0, 0], np.cumsum(step, 0)[:-1]])


def straight(T, fps, start, heading, speed, t0=0.0):
    t = np.clip(np.arange(T) / fps - t0, 0, None)
    d = np.array([np.cos(heading), np.sin(heading)])
    return np.asarray(start, np.float32) + t[:, None] * speed * d[None, :]


def lagged(path, lag_frames, offset=(0.0, 0.0)):
    """Copy of `path` delayed by lag_frames; before the start, walk in from behind."""
    T = len(path)
    out = np.empty_like(path)
    k = int(lag_frames)
    v0 = path[min(1, T - 1)] - path[0]
    for t in range(T):
        out[t] = path[t - k] if t >= k else path[0] - v0 * (k - t)
    return out + np.asarray(offset, np.float32)


def side_by_side(path, offset):
    """A companion walking `offset` bh to the left of the walker (perpendicular to heading)."""
    v = np.gradient(path, axis=0)
    n = np.stack([-v[:, 1], v[:, 0]], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    return path + offset * n


def standing(T, pos, sway=0.05, rng=None):
    rng = rng or np.random.default_rng()
    t = np.arange(T)
    return np.asarray(pos, np.float32) + sway * np.stack(
        [np.sin(t / 7 + rng.uniform(0, 6)), np.sin(t / 11 + rng.uniform(0, 6))], 1)


def blend(a, b, f0, f1):
    """Path that follows a, moves smoothly to b between frames f0 and f1, then follows b."""
    T = len(a)
    w = np.clip((np.arange(T) - f0) / max(f1 - f0, 1), 0, 1)[:, None]
    w = w * w * (3 - 2 * w)
    return (1 - w) * a + w * b


def background(sc, rng, n):
    """Unrelated pedestrians crossing the scene."""
    for _ in range(n):
        start = rng.uniform([-8, -4], [8, 4])
        sc.add(100 + len(sc.paths), straight(sc.T, sc.fps, start, rng.uniform(0, 2 * np.pi),
                                             rng.uniform(*WALK), t0=rng.uniform(0, 5)))


# ----------------------------------------------------------------------------- positives
def following(rng, sc):
    lag = rng.uniform(1.0, 4.0)
    b = sc.add(1, walk_path(rng, sc.T, sc.fps, rng.uniform(-6, -3, 2), rng.uniform(-0.5, 0.5),
                            rng.uniform(*WALK), turns=2))
    sc.add(2, lagged(sc.paths[b], lag * sc.fps, rng.normal(0, 0.15, 2)))
    sc.incidents.append((lag + 3.0, sc.T / sc.fps, "following"))


def chasing(rng, sc):
    lag = rng.uniform(0.6, 1.5)
    t_run = rng.uniform(3, 8)
    walk = walk_path(rng, sc.T, sc.fps, rng.uniform(-8, -5, 2), rng.uniform(-0.3, 0.3),
                     rng.uniform(*WALK), turns=1)
    run = walk_path(rng, sc.T, sc.fps, walk[int(t_run * sc.fps)], rng.uniform(-0.6, 0.6),
                    rng.uniform(*RUN), turns=1)
    f = int(t_run * sc.fps)
    run = np.vstack([walk[:f], run[:sc.T - f]])
    b = sc.add(1, run)
    sc.add(2, lagged(sc.paths[b], lag * sc.fps, rng.normal(0, 0.1, 2)))
    sc.incidents.append((t_run, sc.T / sc.fps, "chasing"))


def grabbing(rng, sc):
    t_c = rng.uniform(6, 12)
    dur = rng.uniform(1.0, 3.0)
    f0, f1 = int(t_c * sc.fps), int((t_c + dur) * sc.fps)
    hb = rng.uniform(-0.3, 0.3)
    b_path = straight(sc.T, sc.fps, rng.uniform(-6, -3, 2), hb, rng.uniform(0.6, 1.0))
    meet = b_path[f0] + np.array([0.45, 0.0])
    a_path = blend(straight(sc.T, sc.fps, meet + rng.uniform([2, -3], [5, 3]), np.pi, 1.2),
                   b_path + np.array([0.45, 0.0]), f0 - int(2 * sc.fps), f0)
    a_path[f1:] = a_path[f1]                                     # A stops after letting go
    away = straight(sc.T, sc.fps, b_path[f1], hb + rng.uniform(-0.8, 0.8), 1.6, t0=f1 / sc.fps)
    b_path[f1:] = away[f1:]                                      # B hurries away
    b = sc.add(1, b_path)
    a = sc.add(2, a_path)
    sc.contacts.append((a, b, f0, f1, "torso"))
    sc.incidents.append((t_c - 0.5, t_c + dur + 0.5, "grabbing"))


def snatching(rng, sc):
    t_c = rng.uniform(7, 12)
    f0 = int(t_c * sc.fps)
    f1 = f0 + int(rng.uniform(0.3, 0.6) * sc.fps)
    b_path = walk_path(rng, sc.T, sc.fps, rng.uniform(-6, -4, 2), rng.uniform(-0.3, 0.3),
                       rng.uniform(*WALK), turns=1)
    behind = lagged(b_path, 0, (-0.35, 0.15))
    approach = blend(straight(sc.T, sc.fps, b_path[0] + np.array([-4.0, 1.0]), 0.0, 1.9), behind,
                     f0 - int(1.5 * sc.fps), f0)
    away = straight(sc.T, sc.fps, behind[f1], rng.uniform(1.5, 4.5), rng.uniform(*RUN), t0=f1 / sc.fps)
    a_path = np.vstack([approach[:f1], away[f1:]])
    b = sc.add(1, b_path)
    a = sc.add(2, a_path)
    sc.contacts.append((a, b, f0, f1, "torso"))
    sc.incidents.append((t_c - 1.0, f1 / sc.fps + 5 / RUN[0], "snatching"))


def encircling(rng, sc):
    n = int(rng.integers(3, 5))
    t_form = rng.uniform(5, 9)
    hold = rng.uniform(4, 8)
    f0, f1 = int(t_form * sc.fps), int((t_form + hold) * sc.fps)
    v = sc.add(1, walk_path(rng, sc.T, sc.fps, rng.uniform(-2, 2, 2), rng.uniform(0, 6), 0.4, turns=1))
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False) + rng.uniform(0, 1)  # cover the circle
    for k, ang in enumerate(angles):
        r = rng.uniform(0.9, 1.4)
        ring = sc.paths[v] + r * np.array([np.cos(ang), np.sin(ang)])
        far = straight(sc.T, sc.fps, sc.paths[v][0] + 7 * np.array([np.cos(ang), np.sin(ang)]),
                       ang + np.pi, 1.0)
        leave = straight(sc.T, sc.fps, ring[f1], ang + rng.uniform(-0.5, 0.5), 1.2, t0=f1 / sc.fps)
        path = blend(far, ring, f0 - int(3 * sc.fps), f0)
        path[f1:] = leave[f1:]
        sc.add(10 + k, path)
    sc.incidents.append((t_form, t_form + hold, "surrounding"))


def blocking(rng, sc):
    """A steps into B's way three times; B stops, sidesteps, walks on; A steps in again."""
    T, dt = sc.T, 1.0 / sc.fps
    v = rng.uniform(*WALK)
    b = np.zeros((T, 2), np.float32)
    a = np.zeros((T, 2), np.float32)
    b[0] = rng.uniform(-7, -5, 2)
    a[0] = b[0] + np.array([rng.uniform(4, 6), rng.uniform(2, 3)])
    t1 = rng.uniform(5, 8)
    block_t = [t1, t1 + rng.uniform(2.5, 3.5), t1 + rng.uniform(5.5, 6.5)]
    done_t = block_t[-1] + 2.0
    side = rng.choice([-1.0, 1.0])
    target, blocked_for, k = None, 0.0, 0
    for f in range(1, T):
        t = f * dt
        if k < len(block_t) and t >= block_t[k]:
            target = b[f - 1] + np.array([0.7, 0.0])          # step into B's path
            k += 1
        if t >= done_t:
            a[f] = a[f - 1] + np.array([0.0, -side * 1.2]) * dt   # walk off
        elif target is not None:
            step = target - a[f - 1]
            dist = float(np.linalg.norm(step))
            a[f] = a[f - 1] + (step / dist * min(dist, 2.0 * dt) if dist > 1e-6 else 0.0)
        else:
            a[f] = a[f - 1]
        d = a[f - 1] - b[f - 1]
        if 0 < d[0] < 1.1 and abs(d[1]) < 0.5:                  # A is in the way
            blocked_for += dt
            move = np.array([0.0, side * 0.9]) if blocked_for > 0.8 else np.zeros(2)
        else:
            blocked_for = 0.0
            move = np.array([v, 0.0])
        b[f] = b[f - 1] + move * dt
    sc.add(1, b)
    sc.add(2, a)
    sc.incidents.append((t1 - 0.5, min(done_t, T * dt), "blocking"))


# ----------------------------------------------------------------------------- look-alikes
def walk_together(rng, sc):
    p = walk_path(rng, sc.T, sc.fps, rng.uniform(-6, -3, 2), rng.uniform(-0.5, 0.5),
                  rng.uniform(*WALK), turns=2)
    sc.add(1, p)
    sc.add(2, side_by_side(p, rng.uniform(0.45, 0.8)))
    if rng.random() < 0.4:
        sc.add(3, side_by_side(p, -rng.uniform(0.45, 0.8)))


def hand_in_hand(rng, sc):
    p = walk_path(rng, sc.T, sc.fps, rng.uniform(-6, -3, 2), rng.uniform(-0.5, 0.5),
                  rng.uniform(0.7, 1.1), turns=2)
    a = sc.add(1, p)
    b = sc.add(2, side_by_side(p, rng.uniform(0.3, 0.4)))
    sc.contacts.append((a, b, 0, sc.T, "hand"))
    sc.contacts.append((b, a, 0, sc.T, "hand"))


def same_direction(rng, sc):
    """Strangers going the same way: similar start and heading, but independent turns and pace."""
    h = rng.uniform(-0.3, 0.3)
    b = walk_path(rng, sc.T, sc.fps, rng.uniform(-6, -4, 2), h, rng.uniform(*WALK), turns=1)
    a = walk_path(rng, sc.T, sc.fps, b[0] - rng.uniform(2, 5) * np.array([np.cos(h), np.sin(h)]),
                  h + rng.normal(0, 0.1), rng.uniform(*WALK), turns=int(rng.integers(0, 2)))
    sc.add(1, b)
    sc.add(2, a)


def overtaking(rng, sc):
    h = rng.uniform(-0.3, 0.3)
    b = straight(sc.T, sc.fps, rng.uniform(-6, -4, 2), h, rng.uniform(0.8, 1.0))
    off = rng.uniform(0.5, 1.0) * np.array([-np.sin(h), np.cos(h)])
    a = straight(sc.T, sc.fps, b[0] - 2.5 * np.array([np.cos(h), np.sin(h)]) + off, h,
                 rng.uniform(1.4, 1.8))
    sc.add(1, b)
    sc.add(2, a)


def group_chat(rng, sc):
    n = int(rng.integers(3, 6))
    centre = rng.uniform(-2, 2, 2)
    for k, ang in enumerate(np.linspace(0, 2 * np.pi, n, endpoint=False) + rng.uniform(0, 1)):
        r = rng.uniform(0.6, 1.0)
        sc.add(10 + k, standing(sc.T, centre + r * np.array([np.cos(ang), np.sin(ang)]), rng=rng))


def running_for_bus(rng, sc):
    t_run = rng.uniform(4, 10)
    f = int(t_run * sc.fps)
    walk = straight(sc.T, sc.fps, rng.uniform(-6, -4, 2), rng.uniform(-0.3, 0.3), rng.uniform(*WALK))
    run = straight(sc.T, sc.fps, walk[f], rng.uniform(-0.5, 0.5), rng.uniform(*RUN), t0=t_run)
    sc.add(1, np.vstack([walk[:f], run[f:]]))
    sc.add(2, walk_path(rng, sc.T, sc.fps, walk[f] + rng.uniform([-2, 1], [2, 3]), np.pi, 1.0, turns=1))


def _meet(rng, sc, gap, hold, kind):
    t_m = rng.uniform(5, 9)
    f0, f1 = int(t_m * sc.fps), int((t_m + hold) * sc.fps)
    spot = rng.uniform(-2, 2, 2)
    v_in = (5.0 - gap / 2) / t_m                       # arrive exactly at the meeting time
    a_in = straight(sc.T, sc.fps, spot + np.array([-5.0, 0.0]), 0.0, v_in)
    b_in = straight(sc.T, sc.fps, spot + np.array([5.0, 0.0]), np.pi, v_in)
    a_stay = standing(sc.T, spot - np.array([gap / 2, 0]), 0.02, rng)
    b_stay = standing(sc.T, spot + np.array([gap / 2, 0]), 0.02, rng)
    a = blend(a_in, a_stay, f0 - int(1 * sc.fps), f0)
    b = blend(b_in, b_stay, f0 - int(1 * sc.fps), f0)
    a_out = straight(sc.T, sc.fps, a[f1], rng.uniform(2, 4), 1.1, t0=f1 / sc.fps)
    b_out = straight(sc.T, sc.fps, b[f1], rng.uniform(-1, 1), 1.1, t0=f1 / sc.fps)
    a[f1:], b[f1:] = a_out[f1:], b_out[f1:]
    ia, ib = sc.add(1, a), sc.add(2, b)
    sc.contacts.append((ia, ib, f0, f1, kind))
    sc.contacts.append((ib, ia, f0, f1, kind))


def handshake(rng, sc):
    _meet(rng, sc, rng.uniform(0.7, 0.9), rng.uniform(1.0, 2.0), "hand")


def hug(rng, sc):
    _meet(rng, sc, rng.uniform(0.2, 0.3), rng.uniform(2.0, 4.0), "back")


def pass_by(rng, sc):
    y = rng.uniform(-2, 2)
    off = rng.uniform(0.5, 1.0)
    sc.add(1, straight(sc.T, sc.fps, (-7.0, y), 0.0, rng.uniform(*WALK)))
    sc.add(2, straight(sc.T, sc.fps, (7.0, y + off), np.pi, rng.uniform(*WALK)))


SCENARIOS = {name: globals()[name] for name in POSITIVES + LOOKALIKES}


# ----------------------------------------------------------------------------- rendering
def render(sc, rng, height_px=None, jitter=None, drop=None, id_switch=0.15,
           width=1920, height=1080):
    """Scene -> dict of arrays in the pose_extract .npz format."""
    H = float(height_px or rng.uniform(70, 230))
    jitter = rng.uniform(0.005, 0.03) if jitter is None else jitter
    drop = rng.uniform(0.0, 0.1) if drop is None else drop
    origin = np.array([width / 2, height * 0.6], np.float32)
    scale = np.array([H, 0.5 * H], np.float32)           # depth is compressed on screen
    ids = sorted(sc.paths)
    feet = {i: origin + sc.paths[i] * scale for i in ids}
    speed = {i: np.r_[0, np.linalg.norm(np.diff(sc.paths[i], axis=0), axis=1)] * sc.fps for i in ids}
    phase = {i: np.cumsum(2 * np.pi * (1.0 + 0.8 * speed[i]) / sc.fps) for i in ids}
    wrist = {i: {} for i in ids}                        # frame -> (left, right) overrides
    for a, b, f0, f1, kind in sc.contacts:
        for f in range(max(f0, 0), min(f1, sc.T)):
            if kind == "torso":
                p = feet[b][f] + TORSO * H + rng.normal(0, 0.03 * H, 2)
                wrist[a][f] = (None, p)
            elif kind == "hand":
                p = (feet[a][f] + feet[b][f]) / 2 + np.array([0, -0.45 * H])
                wrist[a][f] = (p, None) if feet[a][f][0] > feet[b][f][0] else (None, p)
            elif kind == "back":
                c = feet[b][f] + TORSO * H
                wrist[a][f] = (c + np.array([-0.1 * H, 0]), c + np.array([0.1 * H, 0]))

    names = {i: k + 1 for k, i in enumerate(ids)}       # track ids 1..n
    if len(ids) >= 2 and rng.random() < id_switch:      # swap two ids from a random frame on
        i, j = rng.choice(ids, 2, replace=False)
        f_sw = int(rng.integers(sc.T // 4, 3 * sc.T // 4))
    else:
        i = j = f_sw = None

    rows = {k: [] for k in ("frame", "track_id", "box", "box_conf", "kpt", "kpt_conf")}
    for f in range(sc.T):
        for pid in ids:
            foot = feet[pid][f]
            if not np.isfinite(foot).all() or rng.random() < drop:
                continue
            if not (-0.2 * width < foot[0] < 1.2 * width and 0.05 * height < foot[1] < 1.3 * height):
                continue
            k = foot[None, :] + TEMPLATE * H
            moving = min(speed[pid][f] / 0.8, 1.0)
            s = np.sin(phase[pid][f])
            k[[KP["left_knee"], KP["left_ankle"]], 0] += 0.05 * H * s * moving
            k[[KP["right_knee"], KP["right_ankle"]], 0] -= 0.05 * H * s * moving
            k[KP["left_wrist"], 0] -= 0.04 * H * s * moving
            k[KP["right_wrist"], 0] += 0.04 * H * s * moving
            left, right = wrist[pid].get(f, (None, None))
            if left is not None:
                k[KP["left_wrist"]] = left
                k[KP["left_elbow"]] = (k[KP["left_shoulder"]] + left) / 2
            if right is not None:
                k[KP["right_wrist"]] = right
                k[KP["right_elbow"]] = (k[KP["right_shoulder"]] + right) / 2
            k = k + rng.normal(0, jitter * H, k.shape)
            tid = names[pid]
            if f_sw is not None and f >= f_sw and pid in (i, j):
                tid = names[j] if pid == i else names[i]
            x1, y1 = k.min(0) - 0.05 * H
            x2 = k[:, 0].max() + 0.05 * H
            rows["frame"].append(f)
            rows["track_id"].append(tid)
            rows["box"].append([x1, y1, x2, foot[1]])
            rows["box_conf"].append(rng.uniform(0.6, 0.95))
            rows["kpt"].append(k)
            rows["kpt_conf"].append(np.clip(rng.normal(0.8, 0.1, 17), 0.05, 1.0))
    out = {
        "frame": np.asarray(rows["frame"], np.int32),
        "track_id": np.asarray(rows["track_id"], np.int32),
        "box": np.asarray(rows["box"], np.float32).reshape(-1, 4),
        "box_conf": np.asarray(rows["box_conf"], np.float32),
        "kpt": np.asarray(rows["kpt"], np.float32).reshape(-1, 17, 2),
        "kpt_conf": np.asarray(rows["kpt_conf"], np.float32).reshape(-1, 17),
    }
    out.update(fps=float(sc.fps), width=width, height=height, n_frames=sc.T)
    return out


def make_scene(name, rng, duration=24.0, fps=10.0, n_background=None):
    sc = Scene(T=int(duration * fps), fps=fps, kind="positive" if name in POSITIVES else "lookalike")
    SCENARIOS[name](rng, sc)
    background(sc, rng, int(rng.integers(0, 4)) if n_background is None else n_background)
    return sc
