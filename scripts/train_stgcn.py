"""Pre-train ST-GCN (src/warning_signs/models/stgcn.py) on NTU RGB+D 120 2D skeletons.

  sbatch --time=03:00:00 --cpus-per-task=8 --mem=48G hpc/run.sbatch python scripts/train_stgcn.py \
      --data $RAW/ntu120/ntu120_hrnet.pkl --out $RUNS/stgcn_ntu120 --epochs 40

Data: PySKL's ntu120_hrnet.pkl (HRNet 2D keypoints, COCO-17), cross-subject split (xsub_train /
xsub_val). Each sample is 100 frames picked uniformly (at random within each segment when training),
x and y scaled to [-1, 1] by the image size, keypoint confidence as a third channel, two people
(zeros when there is one). SGD with Nesterov momentum, cosine learning rate, bf16 autocast on GPU.

Reports top-1 accuracy on xsub_val overall, on the 26 two-person classes (A050-A060, A106-A120) and
on A116 "follow other person". The checkpoint is the person encoder for later fine-tuning (baseline (b)
and the PersonEncoder swap in interaction_gnn.py). NTU's terms (ROSE Lab: non-commercial research, no
redistribution) cover the checkpoint too: keep it on the HPC and in $KEEP, never on GitHub.
--max-samples and --hours are for smoke tests and time budgets.
--arch stgcnpp trains ST-GCN++ (models/stgcn.py) instead; the checkpoint records the arch, so the person
encoder and the action prior (models/interaction_gnn.py) rebuild the right network.
"""
import argparse
import math
import pathlib
import pickle
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.models.stgcn import STGCN  # noqa: E402

CLIP, PEOPLE = 100, 2
TWO_PERSON = list(range(49, 60)) + list(range(105, 120))      # A050-A060, A106-A120 (labels count from 0)
FOLLOW = 115                                                  # A116 "follow other person"


class NTU(Dataset):
    def __init__(self, anns, train):
        self.anns, self.train = anns, train

    def __len__(self):
        return len(self.anns)

    def __getitem__(self, i):
        a = self.anns[i]
        kp, sc = a["keypoint"], a["keypoint_score"]            # (M, T, 17, 2), (M, T, 17)
        t = kp.shape[1]
        rng = np.random if self.train else np.random.RandomState(i)
        if t < CLIP:                                           # short clip: loop it
            idx = ((rng.randint(t) if self.train else 0) + np.arange(CLIP)) % t
        else:                                                  # one frame from each of 100 equal segments
            edges = np.linspace(0, t, CLIP + 1).astype(int)
            size = np.maximum(edges[1:] - edges[:-1], 1)
            off = (rng.random_sample(CLIP) * size).astype(int) if self.train else size // 2
            idx = np.minimum(edges[:-1] + off, t - 1)
        h, w = a["img_shape"]
        x = np.zeros((PEOPLE, CLIP, 17, 3), np.float32)
        m = min(PEOPLE, kp.shape[0])
        k = kp[:m][:, idx]                                     # (m, CLIP, 17, 2)
        x[:m, :, :, 0] = k[..., 0] / (w / 2) - 1
        x[:m, :, :, 1] = k[..., 1] / (h / 2) - 1
        x[:m, :, :, 2] = sc[:m][:, idx]
        return torch.from_numpy(x), int(a["label"])


@torch.no_grad()
def evaluate(model, loader, dev):
    model.eval()
    pred, true = [], []
    for x, y in loader:
        with torch.autocast("cuda", dtype=torch.bfloat16, enabled=dev == "cuda"):
            pred.append(model(x.to(dev, non_blocking=True)).argmax(1).cpu())
        true.append(y)
    pred, true = torch.cat(pred).numpy(), torch.cat(true).numpy()
    ok = pred == true
    two = np.isin(true, TWO_PERSON)
    return dict(top1=ok.mean(), two_person=ok[two].mean() if two.any() else np.nan,
                follow=ok[true == FOLLOW].mean() if (true == FOLLOW).any() else np.nan)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="ntu120_hrnet.pkl")
    ap.add_argument("--out", required=True)
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--batch", type=int, default=128)
    ap.add_argument("--lr", type=float, default=0.1)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--eval-every", type=int, default=5)
    ap.add_argument("--max-samples", type=int, default=0, help="first N of each split (smoke test)")
    ap.add_argument("--hours", type=float, default=0.0, help="stop after this long (0 = no limit)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--arch", default="stgcn", choices=["stgcn", "stgcnpp"])
    a = ap.parse_args()
    torch.manual_seed(a.seed)
    np.random.seed(a.seed)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    with open(a.data, "rb") as f:
        data = pickle.load(f)
    anns = {x["frame_dir"]: x for x in data["annotations"]}
    train = [anns[k] for k in data["split"]["xsub_train"] if k in anns][:a.max_samples or None]
    val = [anns[k] for k in data["split"]["xsub_val"] if k in anns][:a.max_samples or None]
    print(f"loaded {len(train)} train / {len(val)} val samples in {time.time() - t0:.0f} s", flush=True)

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    kw = dict(num_workers=a.workers, pin_memory=dev == "cuda", persistent_workers=a.workers > 0)
    tl = DataLoader(NTU(train, True), a.batch, shuffle=True, drop_last=True, **kw)
    vl = DataLoader(NTU(val, False), 256, **kw)
    model = STGCN(n_classes=120, arch=a.arch).to(dev)
    opt = torch.optim.SGD(model.parameters(), lr=a.lr, momentum=0.9, nesterov=True, weight_decay=5e-4)
    steps = a.epochs * len(tl)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: 0.5 * (1 + math.cos(math.pi * s / steps)))

    log, best, start = [], -1.0, time.time()
    for epoch in range(a.epochs):
        model.train()
        te, total, n = time.time(), 0.0, 0
        for x, y in tl:
            x, y = x.to(dev, non_blocking=True), y.to(dev, non_blocking=True)
            with torch.autocast("cuda", dtype=torch.bfloat16, enabled=dev == "cuda"):
                loss = F.cross_entropy(model(x), y)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            sched.step()
            total, n = total + loss.item() * len(y), n + len(y)
        el = time.time() - start
        line = f"epoch {epoch + 1}/{a.epochs}: loss {total / max(n, 1):.3f}, {time.time() - te:.0f} s"
        out_of_time = a.hours and el + el / (epoch + 1) > a.hours * 3600
        if (epoch + 1) % a.eval_every == 0 or epoch + 1 == a.epochs or out_of_time:
            r = evaluate(model, vl, dev)
            line += (f" | val top-1 {r['top1']:.3f}, two-person classes {r['two_person']:.3f}, "
                     f"A116 follow {r['follow']:.3f}")
            log.append(dict(epoch=epoch + 1, **r))
            ckpt = dict(model=model.state_dict(), epoch=epoch + 1, val=r, args=vars(a))
            torch.save(ckpt, out / "last.pt")
            if r["top1"] > best:
                best = r["top1"]
                torch.save(ckpt, out / "best.pt")
        print(line, flush=True)
        if out_of_time:
            print(f"time budget of {a.hours} h reached after epoch {epoch + 1}", flush=True)
            break

    rows = ["| epoch | val top-1 | two-person classes | A116 follow |", "|---|---|---|---|"]
    rows += [f"| {r['epoch']} | {r['top1']:.3f} | {r['two_person']:.3f} | {r['follow']:.3f} |" for r in log]
    text = (f"{a.arch} on NTU RGB+D 120 (2D HRNet skeletons, cross-subject): {len(train)} train, {len(val)} val, "
            f"{(time.time() - start) / 3600:.2f} h on {dev}\n\n" + "\n".join(rows) + "\n")
    (out / "results.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
