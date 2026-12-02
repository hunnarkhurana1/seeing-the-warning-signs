"""Baseline (d): hand-written rules on the interaction features, no learning.

Any learned model must beat this, otherwise the neural network adds nothing.
Scores are in [0, 1]; the window score is the max over all pairs and behaviours.
"""
import numpy as np

from .features import EDGE_FEATURES, NODE_FEATURES

E = {k: i for i, k in enumerate(EDGE_FEATURES)}
N = {k: i for i, k in enumerate(NODE_FEATURES)}


def _ramp(x, lo, hi):
    """0 below lo, 1 above hi, linear in between."""
    return float(np.clip((x - lo) / (hi - lo), 0.0, 1.0))


def edge_scores(e):
    following = min(_ramp(e[E["follow_gain"]], 0.2, 1.0), _ramp(e[E["heading_cos"]], 0.5, 0.9),
                    _ramp(e[E["close_frac"]], 0.3, 0.8), _ramp(e[E["speed_b"]], 0.2, 0.5))
    grabbing = min(_ramp(e[E["contact_frac"]], 0.05, 0.3), _ramp(e[E["conf_a"]], 0.3, 0.6))
    blocking = min(_ramp(-e[E["closing_speed"]], 0.1, 0.5), _ramp(1.0 - e[E["dist_min"]], 0.0, 0.7))
    fleeing = min(_ramp(e[E["speed_b_ratio"]], 1.5, 3.0), _ramp(e[E["close_frac"]], 0.2, 0.6))
    return {"following": following, "grabbing": grabbing, "blocking": blocking, "fleeing": fleeing}


def node_scores(n):
    return {"surrounding": min(_ramp(n[N["encircle"]], 0.5, 0.8), _ramp(n[N["n_near"]], 1.5, 3.0))}


def window_score(sample):
    best, why = 0.0, ""
    for k, e in enumerate(sample["edge_feat"]):
        for beh, s in edge_scores(e).items():
            if s > best:
                best, why = s, f"{beh} ({sample['ids'][sample['edge_index'][0, k]]}->"\
                               f"{sample['ids'][sample['edge_index'][1, k]]})"
    for i, n in enumerate(sample["node_feat"]):
        for beh, s in node_scores(n).items():
            if s > best:
                best, why = s, f"{beh} (around {sample['ids'][i]})"
    return best, why
