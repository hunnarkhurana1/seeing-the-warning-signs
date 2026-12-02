"""Average each window with its better neighbour (26 Nov).

An incident lasts longer than one 4 s window, so the windows next to a real one usually score high too, while a
stray high answer on ordinary footage often stands alone. For every window that may raise an alarm (score >= 0 in
a gate-mode pipeline: scripts/combine_scores.py), the new score is the mean of its own score and the higher of
the two neighbouring windows of the same video (the windows starting one hop earlier and later; a neighbour that
may not raise an alarm, or a missing one, counts as 0). Windows that may not raise an alarm keep their score.

  python scripts/smooth_scores.py --in $P/agree_gate_g9_s --out $P/agree_gate_g9_s_sm
"""
import argparse
import pathlib
import pickle
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import save_scores  # noqa: E402


def smooth(t0, s, hop):
    t0, s = np.asarray(t0, float), np.asarray(s, float)
    out = s.copy()
    order = np.argsort(t0)
    for a, i in enumerate(order):
        if not (np.isfinite(s[i]) and s[i] >= 0):
            continue
        nb = 0.0
        for b in (a - 1, a + 1):
            if 0 <= b < len(order):
                j = order[b]
                if abs(abs(t0[j] - t0[i]) - hop) <= 0.26 and np.isfinite(s[j]):
                    nb = max(nb, s[j])
        out[i] = 0.5 * (s[i] + nb)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True, help="pipeline folder (gate mode)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--hop", type=float, default=2.0, help="seconds between window starts")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in sorted(pathlib.Path(a.src).glob("*.pkl")):
        vids = pickle.load(open(f, "rb"))
        for v in vids:
            v["scores"] = smooth(v["t0"], v["scores"], a.hop)
        save_scores(out / f.name, vids)
        n += 1
    print(f"{n} score files smoothed -> {out}")


if __name__ == "__main__":
    main()
