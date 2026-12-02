"""Item 8 (13 Nov): combine models that looked at different window lengths (2, 4, 8, 16 s).

A snatching is over in 1-2 s, while stalking only shows as someone keeping behind another person for 10-30 s;
one window length cannot suit both. Each scale has its own model (train_gnn.py on windows built with
build_windows.py --win W --hop W/2) and its own score scale, so every scale's scores are first put on a
common scale with that model's validation scores (mean and spread of the windows with a pair, as in
ensemble_scores.py; never test data). Then every window of the base grid (the 4 s windows every 2 s that
all evaluation uses) gets the highest (or mean) standardised score of the windows of each scale that
overlap it by at least half of the shorter of the two.
--combine second (14 Nov, "agreement"): the second-highest of the scales that have a pair there, so one
scale alone cannot raise the window (a window seen by one scale only keeps that scale's score).

  python scripts/multiscale_scores.py --base $R/w4/test_scores.pkl \
      --scale $R/w2/test_scores.pkl:$R/w2/val_scores.pkl --scale $R/w4/test_scores.pkl:$R/w4/val_scores.pkl \
      --scale $R/w8/test_scores.pkl:$R/w8/val_scores.pkl --scale $R/w16/test_scores.pkl:$R/w16/val_scores.pkl \
      --out $R/multiscale/test_scores.pkl
"""
import argparse
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import load_scores, save_scores  # noqa: E402

EMPTY = -10.0 + 1e-6


def ref_stats(path):
    s = np.concatenate([np.asarray(v["scores"], float) for v in load_scores([path]).values() if len(v["scores"])])
    s = s[s > EMPTY]
    return float(s.mean()), float(s.std() + 1e-9)


def project(t0, t1, v, mu, sd):
    """Highest standardised score of v's windows overlapping each base window by >= half the shorter."""
    a0, a1, s = (np.asarray(v[k], float) for k in ("t0", "t1", "scores"))
    z = np.where(s > EMPTY, (s - mu) / sd, -10.0)
    out = np.full(len(t0), -10.0)
    for i, (b0, b1) in enumerate(zip(t0, t1)):
        ov = np.minimum(a1, b1) - np.maximum(a0, b0)
        need = 0.5 * np.minimum(a1 - a0, b1 - b0)
        m = ov >= need - 1e-9
        if m.any():
            out[i] = z[m].max()
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True, help="score file whose windows the output keeps")
    ap.add_argument("--scale", action="append", required=True, help="scores.pkl:reference_scores.pkl")
    ap.add_argument("--combine", default="max", choices=["max", "mean", "second"])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    base = load_scores([a.base])
    scales = []
    for spec in a.scale:
        path, ref = spec.split(":")
        mu, sd = ref_stats(ref)
        scales.append((load_scores([path]), mu, sd))
        print(f"{path}: reference mean {mu:.3f}, sd {sd:.3f}")
    out = []
    for vid, b in base.items():
        t0, t1 = np.asarray(b["t0"], float), np.asarray(b["t1"], float)
        cols = [project(t0, t1, sc[vid], mu, sd) for sc, mu, sd in scales if vid in sc]
        if len(cols) < len(scales):
            print(f"warning: {vid} is missing from {len(scales) - len(cols)} scale(s)")
        if not cols:
            continue
        m = np.stack(cols)
        if a.combine == "max":
            s = m.max(0)
        elif a.combine == "second":
            live = m > -10.0 + 1e-6
            srt = np.sort(np.where(live, m, -np.inf), 0)          # ascending; dead scales at the bottom
            two = live.sum(0) >= 2
            s = np.where(two, srt[-2] if len(m) > 1 else srt[-1], np.where(live.any(0), srt[-1], -10.0))
        else:
            live = m > -10.0 + 1e-6
            s = np.where(live.any(0), np.where(live, m, 0).sum(0) / np.maximum(live.sum(0), 1), -10.0)
        out.append(dict(video=vid, t0=t0, t1=t1, scores=s, hours=b.get("hours")))
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    save_scores(a.out, out)
    print(f"{len(scales)} scales, {len(out)} videos -> {a.out}")


if __name__ == "__main__":
    main()
