"""Baseline (a): weakly-supervised anomaly detection with Multiple-Instance Learning.

Sultani, Chen & Shah, "Real-world Anomaly Detection in Surveillance Videos", CVPR 2018.
Each video is a bag of 32 segments. Only the video label is known (abnormal / normal).
The loss pushes the top-scoring segment of an abnormal video above the top-scoring
segment of a normal video, with smoothness and sparsity terms.
"""
import numpy as np
import torch
from torch import nn


def average_crops(features, n_crops=10):
    """Average ten-crop features. Handles both layouts of the jinmang2 UCF-Crime I3D release:
    train (n_crops, 32, D) and test (T, n_crops, D). 2-D input is returned unchanged."""
    features = np.asarray(features, np.float32)
    if features.ndim != 3:
        return features
    if features.shape[1] == n_crops:        # test layout (T, crops, D); also T == n_crops
        return features.mean(1)
    if features.shape[0] == n_crops:        # train layout (crops, segments, D)
        return features.mean(0)
    raise ValueError(f"cannot find a crop axis of size {n_crops} in shape {features.shape}")


def to_segments(features, n_segments=32):
    """(T, D) clip features of any length -> (n_segments, D) by averaging equal chunks."""
    features = np.asarray(features, np.float32)
    if features.ndim == 1:
        features = features[None]
    T = len(features)
    edges = np.linspace(0, T, n_segments + 1).round().astype(int)
    out = np.empty((n_segments, features.shape[1]), np.float32)
    for i in range(n_segments):
        a, b = edges[i], max(edges[i + 1], edges[i] + 1)
        out[i] = features[min(a, T - 1):min(b, T)].mean(0)
    return out


class MILScorer(nn.Module):
    """Segment feature -> anomaly score in [0, 1] (the 3-layer MLP of Sultani et al.)."""

    def __init__(self, in_dim, hidden=512, dropout=0.6):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_dim, hidden), nn.ReLU(), nn.Dropout(dropout),
            nn.Linear(hidden, 32), nn.Dropout(dropout),
            nn.Linear(32, 1), nn.Sigmoid(),
        )

    def forward(self, x):                   # (..., D) -> (...)
        return self.net(x).squeeze(-1)


def mil_ranking_loss(abn, nrm, lam_smooth=8e-5, lam_sparse=8e-5):
    """abn, nrm: (B, S) segment scores for B abnormal and B normal videos."""
    hinge = torch.relu(1.0 - abn.max(1).values + nrm.max(1).values).mean()
    smooth = ((abn[:, 1:] - abn[:, :-1]) ** 2).sum(1).mean()
    sparse = abn.sum(1).mean()
    return hinge + lam_smooth * smooth + lam_sparse * sparse
