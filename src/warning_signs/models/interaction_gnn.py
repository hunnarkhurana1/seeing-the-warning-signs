"""Stage 3: the interaction graph network (pure PyTorch, no graph library needed).

For one time window:
  - each person is a node; their skeleton sequence is encoded by PersonEncoder
  - each nearby ordered pair (a -> b) is an edge with hand-crafted features (features.py)
  - a few rounds of attention-weighted message passing let people's states depend on
    who is near them and how they move relative to each other
  - an edge head scores behaviours per pair; the window score is the max over edges

Training with window labels only is Multiple-Instance Learning: the window is the bag,
the edges are the instances ("at least one pair in this window is an incident").

Two person encoders: PersonEncoder is deliberately small (per-frame MLP + temporal convolutions,
trained from scratch); STGCNPersonEncoder is the ST-GCN (or ST-GCN++) that scripts/train_stgcn.py
pre-trained on NTU RGB+D 120 (120 actions, including "follow other person"), so it starts out knowing
body movement.

ActionPrior (optional, prior_kw): a frozen copy of the whole NTU classifier. For every person it gives the
log-probabilities of a few NTU actions (falling, staggering, punching, pushing, grabbing someone's things,
following, hugging, shaking hands, ...), which join the node's input. These are readable inputs ("this
person looks like they are falling") that the rest of the network can use.
"""
import torch
import torch.nn.functional as F
from torch import nn


class PersonEncoder(nn.Module):
    def __init__(self, n_joints=17, in_ch=3, dim=128):
        super().__init__()
        self.frame = nn.Sequential(nn.Linear(n_joints * in_ch, dim), nn.ReLU())
        self.temporal = nn.Sequential(
            nn.Conv1d(dim, dim, kernel_size=5, padding=2), nn.ReLU(),
            nn.Conv1d(dim, dim, kernel_size=5, padding=4, dilation=2), nn.ReLU(),
        )
        self.out = nn.Linear(2 * dim, dim)

    def forward(self, skel):                       # (P, T, 17, 3) -> (P, dim)
        P, T = skel.shape[:2]
        h = self.frame(skel.reshape(P, T, -1))     # (P, T, dim)
        h = self.temporal(h.transpose(1, 2))       # (P, dim, T)
        h = torch.cat([h.mean(2), h.amax(2)], 1)
        return self.out(h)


class STGCNPersonEncoder(nn.Module):
    """ST-GCN (models/stgcn.py) as the person encoder: one skeleton sequence in, one vector out.

    The pre-trained network saw two people per clip, 100 frames at about 25-30 frames a second, with
    x and y measured across the whole image (-1 to 1). Our windows hold one person at a time, 32 frames
    for 4 seconds, centred on the hips and measured in body heights. So that the pre-trained weights see
    something familiar:
      - time is stretched to `frames` (96 for a 4 s window = 24 frames a second) by linear interpolation;
      - x and y are multiplied by `scale`, so one body height takes about the share of the picture that
        a person takes in NTU's 1920x1080 frames (about 500 px tall: 0.5 of the half-width, 0.9 of the
        half-height). An approximation; fine-tuning and the input batch-norm absorb the rest;
      - the input batch-norm keeps the first person's half of the pre-trained statistics.
    freeze=True keeps the ST-GCN fixed (only the last linear layer learns): a cheap test of how much the
    pre-trained features already help. Otherwise it is fine-tuned (use a smaller learning rate for it).
    """

    def __init__(self, dim=128, frames=96, scale=(0.5, 0.9), freeze=False, arch="stgcn"):
        super().__init__()
        from .stgcn import STGCN
        self.net = STGCN(n_classes=1, n_people=1, arch=arch)
        self.arch = arch
        self.net.fc = nn.Identity()
        self.out = nn.Linear(256, dim)
        self.frames, self.freeze = frames, freeze
        self.register_buffer("scale", torch.tensor([scale[0], scale[1], 1.0]))
        if freeze:
            for p in self.net.parameters():
                p.requires_grad_(False)

    def load_pretrained(self, path):
        """Weights from scripts/train_stgcn.py (best.pt). Returns the epoch and validation accuracy."""
        ckpt = torch.load(path, map_location="cpu", weights_only=False)
        arch = ckpt_arch(ckpt)
        if arch != self.arch:
            raise ValueError(f"{path} holds a {arch} network, the encoder was built as {self.arch}")
        sd = {k: v for k, v in ckpt["model"].items() if not k.startswith("fc.")}
        n = self.net.data_bn.num_features                      # 51 = 17 joints x 3 values of person 1
        for k in ("weight", "bias", "running_mean", "running_var"):
            sd[f"data_bn.{k}"] = sd[f"data_bn.{k}"][:n].clone()
        missing, unexpected = self.net.load_state_dict(sd, strict=False)
        assert not missing and not unexpected, (missing, unexpected)
        return {"epoch": ckpt.get("epoch"), "val": ckpt.get("val")}

    def train(self, mode=True):
        super().train(mode)
        if self.freeze:
            self.net.eval()                                    # frozen: batch-norm statistics stay put
        return self

    def forward(self, skel):                                   # (P, T, 17, 3) -> (P, dim)
        P = skel.shape[0]
        if P == 0:
            return skel.new_zeros((0, self.out.out_features))
        x = ntu_input(skel, self.scale, self.frames)
        with torch.autocast("cuda", dtype=torch.bfloat16, enabled=x.is_cuda):
            h = self.net.features(x[:, None])                  # one person per sample
        return self.out(h.float())


def ckpt_arch(ckpt):
    """Which network a train_stgcn.py checkpoint holds (older checkpoints: plain ST-GCN)."""
    return (ckpt.get("args") or {}).get("arch", "stgcn")


def ntu_input(skel, scale, frames):
    """Our skeletons (P, T, 17, 3), hip-centred in body heights, towards NTU's framing: x and y times
    `scale`, time stretched to `frames` (see STGCNPersonEncoder)."""
    P, T = skel.shape[:2]
    x = skel * scale
    if frames and T != frames:
        x = F.interpolate(x.reshape(P, T, -1).transpose(1, 2), size=frames, mode="linear",
                          align_corners=True).transpose(1, 2).reshape(P, frames, 17, 3)
    return x


# NTU RGB+D 120 actions (label = A-number - 1) whose probabilities ActionPrior passes on (item 7, 13 Nov):
# throw, sit down, kick something, staggering, falling, punch/slap, kick, push, hug, touch pocket, shake
# hands, walk towards, walk apart, run on the spot, hit with object, wield knife, knock over, grab stuff,
# follow, support somebody.
PRIOR_CLASSES = [6, 7, 23, 41, 42, 49, 50, 51, 54, 56, 57, 58, 59, 98, 105, 106, 107, 108, 115, 118]


class ActionPrior(nn.Module):
    """A frozen NTU RGB+D 120 classifier (train_stgcn.py, the full 120-way network with its last layer).
    Each person is fed alone, in the first person's slot, the second slot empty (as NTU's one-person
    clips are). Output: log-probabilities of `classes`, 0 for nodes with no skeleton (vehicles)."""

    def __init__(self, classes=None, arch="stgcn", frames=100, scale=(0.5, 0.9), chunk=512):
        super().__init__()
        from .stgcn import STGCN
        classes = list(PRIOR_CLASSES if classes is None else classes)
        self.net = STGCN(n_classes=120, n_people=2, arch=arch)
        self.register_buffer("classes", torch.tensor(classes, dtype=torch.long))
        self.register_buffer("scale", torch.tensor([scale[0], scale[1], 1.0]))
        self.frames, self.chunk = frames, chunk
        for p in self.net.parameters():
            p.requires_grad_(False)

    def load_pretrained(self, path):
        ckpt = torch.load(path, map_location="cpu", weights_only=False)
        if ckpt_arch(ckpt) != self.net.arch:
            raise ValueError(f"{path} holds a {ckpt_arch(ckpt)} network, the prior was built as {self.net.arch}")
        self.net.load_state_dict(ckpt["model"])
        return {"epoch": ckpt.get("epoch"), "val": ckpt.get("val")}

    def train(self, mode=True):
        super().train(mode)
        self.net.eval()                                        # always frozen
        return self

    @torch.no_grad()
    def forward(self, skel):                                   # (P, T, 17, 3) -> (P, K)
        P = skel.shape[0]
        out = skel.new_zeros((P, len(self.classes)))
        has = skel[..., 2].flatten(1).sum(1) > 0
        idx = torch.nonzero(has).flatten()
        for i in range(0, len(idx), self.chunk):
            part = idx[i:i + self.chunk]
            x = ntu_input(skel[part], self.scale, self.frames)
            x = torch.stack([x, torch.zeros_like(x)], 1)       # (n, 2 people, frames, 17, 3)
            with torch.autocast("cuda", dtype=torch.bfloat16, enabled=x.is_cuda):
                logits = self.net(x)
            out[part] = torch.log_softmax(logits.float(), 1)[:, self.classes].to(out.dtype)
        return out


def scatter_softmax(logits, index, n):
    """Softmax of edge logits grouped by target node."""
    m = torch.full((n,), float("-inf"), device=logits.device, dtype=logits.dtype)
    m = m.scatter_reduce(0, index, logits, reduce="amax", include_self=True)
    ex = torch.exp(logits - m[index])
    denom = torch.zeros(n, device=logits.device, dtype=logits.dtype).index_add_(0, index, ex)
    return ex / (denom[index] + 1e-9)


class InteractionLayer(nn.Module):
    def __init__(self, dim, edge_dim):
        super().__init__()
        self.msg = nn.Sequential(nn.Linear(2 * dim + edge_dim, dim), nn.ReLU(), nn.Linear(dim, dim))
        self.att = nn.Linear(2 * dim + edge_dim, 1)
        self.upd = nn.GRUCell(dim, dim)
        self.norm = nn.LayerNorm(dim)

    def forward(self, h, edge_index, e):
        src, dst = edge_index
        z = torch.cat([h[src], h[dst], e], 1)
        a = scatter_softmax(self.att(z).squeeze(1), dst, h.size(0))
        agg = torch.zeros_like(h).index_add_(0, dst, a.unsqueeze(1) * self.msg(z))
        return self.norm(self.upd(agg, h))


class InteractionGNN(nn.Module):
    def __init__(self, node_dim, edge_dim, n_behaviours=6, dim=128, layers=2, encoder="small",
                 encoder_kw=None, prior_kw=None):
        super().__init__()
        if encoder == "small":
            self.person = PersonEncoder(dim=dim)
        elif encoder == "stgcn":
            self.person = STGCNPersonEncoder(dim=dim, **(encoder_kw or {}))
        else:
            raise ValueError(f"unknown encoder {encoder!r}")
        self.prior = ActionPrior(**prior_kw) if prior_kw is not None else None
        k = len(self.prior.classes) if self.prior is not None else 0
        self.node_in = nn.Linear(dim + node_dim + k, dim)
        self.edge_in = nn.Sequential(nn.Linear(edge_dim, dim // 2), nn.ReLU())
        self.layers = nn.ModuleList([InteractionLayer(dim, dim // 2) for _ in range(layers)])
        self.edge_head = nn.Sequential(nn.Linear(2 * dim + dim // 2, dim), nn.ReLU(),
                                       nn.Linear(dim, n_behaviours + 1))   # last = "any incident"

    def forward(self, skel, node_feat, edge_index, edge_feat):
        parts = [self.person(skel), node_feat]
        if self.prior is not None:
            parts.append(self.prior(skel))
        h = self.node_in(torch.cat(parts, 1))
        e = self.edge_in(edge_feat)
        for layer in self.layers:
            h = layer(h, edge_index, e)
        src, dst = edge_index
        return self.edge_head(torch.cat([h[src], h[dst], e], 1))       # (E, n_behaviours + 1)


def build_model(ckpt):
    """The model a train_gnn.py checkpoint was trained with (older checkpoints: the small encoder)."""
    a = ckpt.get("model_args", {})
    model = InteractionGNN(len(ckpt["node_features"]), len(ckpt["edge_features"]),
                           encoder=a.get("encoder", "small"), encoder_kw=a.get("encoder_kw"),
                           prior_kw=a.get("prior_kw"))
    model.load_state_dict(ckpt["state_dict"])
    return model


def collate(samples, device="cpu"):
    """Merge window samples into one big disconnected graph; keep a window index per edge."""
    skel, node, ei, ef, win, labels = [], [], [], [], [], []
    offset = 0
    for k, s in enumerate(samples):
        P = len(s["ids"])
        skel.append(torch.as_tensor(s["skel"]))
        node.append(torch.as_tensor(s["node_feat"]))
        ei.append(torch.as_tensor(s["edge_index"]) + offset)
        ef.append(torch.as_tensor(s["edge_feat"]))
        win.append(torch.full((s["edge_index"].shape[1],), k, dtype=torch.long))
        labels.append(float(s["label"]))
        offset += P
    to = dict(device=device)
    return (torch.cat(skel).to(**to), torch.cat(node).to(**to), torch.cat(ei, 1).to(**to),
            torch.cat(ef).to(**to), torch.cat(win).to(**to), torch.tensor(labels, **to))


def window_scores(edge_logits, edge_window, n_windows):
    """MIL pooling: window score = max over its edges of the 'any incident' logit.
    Windows with no edges get a very low score (nobody interacting)."""
    s = torch.full((n_windows,), -10.0, device=edge_logits.device, dtype=edge_logits.dtype)
    return s.scatter_reduce(0, edge_window, edge_logits[:, -1], reduce="amax", include_self=False)


def bag_scores(win_scores, owner, n_bags, pool="max", topk_frac=0.25):
    """Window scores -> bag scores. "max": the highest window (classic MIL). "topk": the mean of the top
    ceil(topk_frac x windows) windows that have anyone to score (item 13): one lucky window cannot carry a
    bag alone, and more windows get a gradient."""
    if pool == "max":
        s = torch.full((n_bags,), -10.0, device=win_scores.device, dtype=win_scores.dtype)
        return s.scatter_reduce(0, owner, win_scores, reduce="amax", include_self=False)
    out = []
    for b in range(n_bags):
        w = win_scores[owner == b]
        live = w[w > -10.0 + 1e-6]
        if not len(live):
            out.append(w.max() if len(w) else win_scores.new_tensor(-10.0))
            continue
        k = max(1, int(-(-topk_frac * len(live) // 1)))
        out.append(torch.topk(live, k).values.mean())
    return torch.stack(out)


def ranking_loss(scores, labels, margin=1.0):
    """Every incident bag should outscore every normal bag in the batch by `margin` (hinge), item 13."""
    pos, neg = scores[labels > 0.5], scores[labels < 0.5]
    if not len(pos) or not len(neg):
        return scores.sum() * 0.0
    return torch.relu(margin - pos[:, None] + neg[None, :]).mean()
