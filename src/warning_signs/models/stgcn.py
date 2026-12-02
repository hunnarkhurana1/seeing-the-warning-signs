"""ST-GCN (Yan et al., AAAI 2018) for COCO-17 skeletons, pure PyTorch.

A skeleton sequence is a graph over the body: joints are nodes, bones are edges. Each block mixes
information along bones (graph convolution with three edge groups, as in the paper: the joint itself,
bones towards the body centre, bones away from it), then along time (a 9-frame convolution per joint).
Ten blocks (64 -> 128 -> 256 channels, time halved twice), then pooling over time, joints and people.

Used as baseline (b) and as a pre-trained person encoder: scripts/train_stgcn.py trains it on the
NTU RGB+D 120 2D skeletons (HRNet, COCO-17) that PySKL released. The bones follow PySKL's "coco"
layout.

arch="stgcnpp" is ST-GCN++ (Duan et al., "PYSKL", ACM MM 2022), the same ten blocks with two changes
that PYSKL found give a clearly stronger model at the same size (item 17 of the 13 Nov list):
  - the body graph is a learnable matrix that starts from the bones (it may learn links between joints
    that are not joined by a bone, e.g. the two wrists), with a residual connection around it;
  - the time step uses several branches at once (3-frame convolutions with dilation 1 to 4, a max-pool
    branch and a 1x1 branch), so one block sees both quick and slow movements.
"""
import numpy as np
import torch
from torch import nn

# COCO-17 bones as (child, parent) towards the nose (joint 0), as in PySKL's coco layout.
COCO_INWARD = [(15, 13), (13, 11), (16, 14), (14, 12), (11, 5), (12, 6), (9, 7), (7, 5), (10, 8), (8, 6),
               (5, 0), (6, 0), (1, 0), (3, 1), (2, 0), (4, 2)]


def coco_graph(n=17):
    """(3, V, V) adjacency A[group, target, source]: self links, inward bones, outward bones. Rows are
    normalised, so each joint averages what it hears from its neighbours in a group."""
    def norm(a):
        d = a.sum(1, keepdims=True)
        d[d == 0] = 1
        return a / d

    inward, outward = np.zeros((n, n)), np.zeros((n, n))
    for c, p in COCO_INWARD:
        inward[p, c] = 1                        # the parent hears from its child
        outward[c, p] = 1
    return np.stack([np.eye(n), norm(inward), norm(outward)]).astype(np.float32)


class Block(nn.Module):
    def __init__(self, cin, cout, A, stride=1, residual=True, dropout=0.0):
        super().__init__()
        self.register_buffer("A", torch.as_tensor(A))
        self.importance = nn.Parameter(torch.ones_like(self.A))    # learnable edge weights (paper, sec. 3.6)
        self.gcn = nn.Conv2d(cin, cout * len(A), 1)
        self.bn1 = nn.BatchNorm2d(cout)
        self.tcn = nn.Sequential(nn.Conv2d(cout, cout, (9, 1), (stride, 1), (4, 0)), nn.BatchNorm2d(cout),
                                 nn.Dropout(dropout))
        if not residual:
            self.res = None
        elif cin == cout and stride == 1:
            self.res = nn.Identity()
        else:
            self.res = nn.Sequential(nn.Conv2d(cin, cout, 1, (stride, 1)), nn.BatchNorm2d(cout))

    def forward(self, x):                                       # (N, C, T, V)
        n, _, t, v = x.shape
        y = self.gcn(x).view(n, len(self.A), -1, t, v)
        y = torch.einsum("nkctv,kwv->nctw", y, self.A * self.importance)
        y = self.tcn(torch.relu(self.bn1(y)))
        return torch.relu(y + (self.res(x) if self.res is not None else 0))


class AdaptiveGCN(nn.Module):
    """ST-GCN++ spatial step: the adjacency is a parameter initialised from the bones, plus a residual."""

    def __init__(self, cin, cout, A):
        super().__init__()
        self.A = nn.Parameter(torch.as_tensor(A).clone())
        self.conv = nn.Conv2d(cin, cout * len(A), 1)
        self.bn = nn.BatchNorm2d(cout)
        self.down = nn.Identity() if cin == cout else nn.Sequential(nn.Conv2d(cin, cout, 1), nn.BatchNorm2d(cout))

    def forward(self, x):                                       # (N, C, T, V)
        n, _, t, v = x.shape
        y = self.conv(x).view(n, self.A.shape[0], -1, t, v)
        y = torch.einsum("nkctv,kwv->nctw", y, self.A)
        return torch.relu(self.bn(y) + self.down(x))


class MultiScaleTCN(nn.Module):
    """ST-GCN++ temporal step: six branches (3-frame convolutions with dilation 1-4, max-pool, 1x1)."""

    def __init__(self, cin, cout, stride=1, dropout=0.0, cfg=((3, 1), (3, 2), (3, 3), (3, 4), "max", "1x1")):
        super().__init__()
        nb = len(cfg)
        mid = cout // nb
        sizes = [cout - mid * (nb - 1)] + [mid] * (nb - 1)
        self.branches = nn.ModuleList()
        for c, kind in zip(sizes, cfg):
            if kind == "1x1":
                self.branches.append(nn.Sequential(nn.Conv2d(cin, c, 1, (stride, 1)), nn.BatchNorm2d(c)))
                continue
            head = [nn.Conv2d(cin, c, 1), nn.BatchNorm2d(c), nn.ReLU()]
            if kind == "max":
                tail = [nn.MaxPool2d((3, 1), (stride, 1), (1, 0))]
            else:
                k, d = kind
                tail = [nn.Conv2d(c, c, (k, 1), (stride, 1), ((k - 1) * d // 2, 0), (d, 1))]
            self.branches.append(nn.Sequential(*head, *tail, nn.BatchNorm2d(c)))
        self.transform = nn.Sequential(nn.BatchNorm2d(cout), nn.ReLU(), nn.Conv2d(cout, cout, 1), nn.BatchNorm2d(cout))
        self.drop = nn.Dropout(dropout)

    def forward(self, x):
        return self.drop(self.transform(torch.cat([b(x) for b in self.branches], 1)))


class BlockPP(nn.Module):
    def __init__(self, cin, cout, A, stride=1, residual=True, dropout=0.0):
        super().__init__()
        self.gcn = AdaptiveGCN(cin, cout, A)
        self.tcn = MultiScaleTCN(cout, cout, stride, dropout)
        if not residual:
            self.res = None
        elif cin == cout and stride == 1:
            self.res = nn.Identity()
        else:
            self.res = nn.Sequential(nn.Conv2d(cin, cout, 1, (stride, 1)), nn.BatchNorm2d(cout))

    def forward(self, x):
        return torch.relu(self.tcn(self.gcn(x)) + (self.res(x) if self.res is not None else 0))


class STGCN(nn.Module):
    def __init__(self, n_classes=120, in_ch=3, n_joints=17, n_people=2, dropout=0.0, arch="stgcn"):
        super().__init__()
        A = coco_graph(n_joints)
        self.arch = arch
        self.data_bn = nn.BatchNorm1d(n_people * in_ch * n_joints)
        cfg = [(in_ch, 64, 1, False), (64, 64, 1, True), (64, 64, 1, True), (64, 64, 1, True),
               (64, 128, 2, True), (128, 128, 1, True), (128, 128, 1, True),
               (128, 256, 2, True), (256, 256, 1, True), (256, 256, 1, True)]
        if arch == "stgcn":
            self.blocks = nn.ModuleList(Block(a, b, A, s, r, dropout) for a, b, s, r in cfg)
        elif arch == "stgcnpp":
            self.blocks = nn.ModuleList(BlockPP(a, b, A, s, r, dropout) for a, b, s, r in cfg)
        else:
            raise ValueError(f"unknown arch {arch!r}")
        self.fc = nn.Linear(256, n_classes)

    def features(self, x):                                      # (N, M, T, V, C) -> (N, 256)
        n, m, t, v, c = x.shape
        x = self.data_bn(x.permute(0, 1, 3, 4, 2).reshape(n, m * v * c, t))
        x = x.view(n, m, v, c, t).permute(0, 1, 3, 4, 2).reshape(n * m, c, t, v)
        for blk in self.blocks:
            x = blk(x)
        return x.mean((2, 3)).view(n, m, -1).mean(1)          # pool over time, joints, then people

    def forward(self, x):
        return self.fc(self.features(x))
