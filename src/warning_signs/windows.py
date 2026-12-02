"""Cut a video's pose file into sliding windows and turn each into a graph sample.

A sample (plain dict of numpy arrays, easy to pickle) contains:
  video, t0, t1         where the window is
  ids                   (P,) track ids (vehicles: features.VEHICLE_ID_OFFSET + track id)
  kind                  (P,) 0 person, 1 two-wheeler, 2 other vehicle (files before 13 Nov: missing)
  skel                  (P, T_fix, 17, 3) normalised skeletons: x, y relative to the hip centre in
                        body heights, plus keypoint confidence; zeros where the person is missing
                        (and always for vehicles)
  node_feat             (P, len(NODE_FEATURES))
  edge_index            (2, E) directed pairs a -> b
  edge_feat             (E, len(EDGE_FEATURES))
  label                 1 if the window overlaps an annotated incident, else 0 (or -1 if unknown)
  behaviour             name of the overlapping behaviour ("" if none)
  params                the window and pairing settings it was built with (files before 13 Nov: missing)

Pairing settings (item 2, 13 Nov): window_kw goes to make_window (min_visible: share of the window a
person must be in view, default 0.3; max_gap_s), graph_kw to interaction_graph (min_covis: share of the
window two people must both be in view, default 0.25; radius in body heights, default 4; max_lag_s).
"""
import csv
import pathlib

import numpy as np

from . import KP
from .features import interaction_graph, load_poses, load_vehicles, make_window


def normalise_skeletons(w, t_fix=32):
    P, T = w.valid.shape
    out = np.zeros((P, t_fix, 17, 3), np.float32)
    if P == 0 or T == 0:
        return out
    cols = np.linspace(0, T - 1, t_fix).round().astype(int)
    hips = w.kpt[:, :, [KP["left_hip"], KP["right_hip"]]].mean(axis=2)     # (P, T, 2)
    for i in range(P):
        s = w.height[i] or 1.0
        xy = (w.kpt[i] - hips[i][:, None, :]) / s
        xy = np.nan_to_num(xy)
        conf = w.kpt_conf[i] * w.valid[i][:, None]
        out[i, :, :, :2] = xy[cols]
        out[i, :, :, 2] = conf[cols]
    return out


def read_incidents(csv_path):
    """CSV columns: video,start_s,end_s,behaviour  (see docs/label_guide.md)."""
    incidents = {}
    with open(csv_path, newline="") as f:
        for row in csv.DictReader(f):
            incidents.setdefault(row["video"], []).append(
                (float(row["start_s"]), float(row["end_s"]), row.get("behaviour", "")))
    return incidents


def window_label(t0, t1, incidents, min_overlap_s=1.0):
    best, name = 0.0, ""
    for s, e, beh in incidents:
        ov = min(t1, e) - max(t0, s)
        if ov > best:
            best, name = ov, beh
    return (1, name) if best >= min(min_overlap_s, t1 - t0) else (0, "")


def video_windows(pose_path, video_id=None, win_s=4.0, hop_s=2.0, t_fix=32,
                  incidents=None, window_kw=None, graph_kw=None, vehicles=None):
    """vehicles: a vehicle file (scripts/detect_vehicles.py) of the same video, or None."""
    window_kw, graph_kw = dict(window_kw or {}), dict(graph_kw or {})
    veh = load_vehicles(vehicles) if vehicles else None
    params = dict(win_s=win_s, hop_s=hop_s, t_fix=t_fix, vehicles=bool(veh), **window_kw, **graph_kw)
    poses = load_poses(pose_path)
    if poses["n_frames"]:
        duration = poses["n_frames"] / poses["fps"]
    elif len(poses["frame"]):
        duration = (poses["frame"].max() + 1) / poses["fps"]
    else:
        duration = 0.0
    video_id = video_id or pathlib.Path(pose_path).stem
    t0 = 0.0
    while t0 < max(duration - win_s, 0) + 1e-6:
        t1 = min(t0 + win_s, duration) if duration else t0 + win_s
        w = make_window(poses, t0, t1, vehicles=veh, **window_kw)
        node, ei, ef = interaction_graph(w, **graph_kw)
        if incidents is None:
            label, beh = -1, ""
        else:
            label, beh = window_label(t0, t1, incidents.get(video_id, []))
        yield dict(video=video_id, t0=t0, t1=t1, ids=w.ids, kind=w.kinds(),
                   skel=normalise_skeletons(w, t_fix), node_feat=node,
                   edge_index=ei, edge_feat=ef, label=label, behaviour=beh, params=params)
        t0 += hop_s
