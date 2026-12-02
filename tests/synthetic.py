"""Tiny synthetic pose files for tests and for trying the pipeline without any dataset."""
import numpy as np

# Standing skeleton relative to the foot point, in units of body height (y grows downwards).
TEMPLATE = np.array([
    [0.00, -0.93], [-0.02, -0.95], [0.02, -0.95], [-0.05, -0.93], [0.05, -0.93],
    [-0.12, -0.80], [0.12, -0.80], [-0.16, -0.62], [0.16, -0.62], [-0.17, -0.45], [0.17, -0.45],
    [-0.08, -0.48], [0.08, -0.48], [-0.08, -0.25], [0.08, -0.25], [-0.08, 0.00], [0.08, 0.00],
], np.float32)


def person(foot, height=170.0):
    kpt = foot[None, :] + TEMPLATE * height
    box = np.array([foot[0] - 0.2 * height, foot[1] - height, foot[0] + 0.2 * height, foot[1]], np.float32)
    return kpt, box


def make_poses(tracks, fps=10.0, n_frames=60, width=1920, height=1080, overrides=None):
    """tracks: {track_id: function(t_seconds) -> foot (x, y) or None}.
    overrides: {track_id: function(t, kpt) -> kpt} to move joints (e.g., a grabbing wrist)."""
    rows = {k: [] for k in ("frame", "track_id", "box", "box_conf", "kpt", "kpt_conf")}
    for f in range(n_frames):
        t = f / fps
        for tid, fn in tracks.items():
            foot = fn(t)
            if foot is None:
                continue
            kpt, box = person(np.asarray(foot, np.float32))
            if overrides and tid in overrides:
                kpt = overrides[tid](t, kpt)
            rows["frame"].append(f)
            rows["track_id"].append(tid)
            rows["box"].append(box)
            rows["box_conf"].append(0.9)
            rows["kpt"].append(kpt)
            rows["kpt_conf"].append(np.full(17, 0.9, np.float32))
    out = {k: np.asarray(v) for k, v in rows.items()}
    out.update(fps=fps, width=width, height=height, n_frames=n_frames)
    return out


def following_scene():
    """B walks right at 1 body-height/s; A copies B's path 1.5 s later; C walks left far away."""
    v = 170.0

    def b(t):
        return (300 + v * t, 1000)

    def a(t):
        return (300 + v * (t - 1.5), 1000)

    def c(t):
        return (1800 - v * t, 150)

    return make_poses({1: a, 2: b, 3: c})


def save(poses, path):
    np.savez_compressed(path, **poses)
    return path
