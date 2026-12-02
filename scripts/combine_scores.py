"""RQ2 (item 11): gate skeleton alarms through the video-language verifier.

A window can raise an alarm only if the skeleton model flagged it (score >= gate) AND the verifier agrees.
  --mode gate  (default) the combined score is the verifier's P(yes) for flagged windows and -1 for the rest,
               so scripts/evaluate.py / eval_clips.py sweep the verifier threshold at a fixed gate;
  --mode sum   flagged windows score  skeleton z + logit(P(yes))  (both models' evidence counts), the rest
               -10: one threshold on the sum. z uses --ref (the skeleton model's validation scores).
Windows are matched on their start time, so the verifier's grid (vlm_score.py: 4 s every 2 s from the start
of the video) and the skeleton windows line up even when one file has more windows than the other.

The gate is either a number (--gate) or set on validation footage before any test data is seen:
  --gate-ref VAL.pkl --gate-quantile 0.9 [--gate-labels CSV]   the score above which 10% of the windows of
      validation videos without an incident lie (windows with nobody to pair are left out).
  python scripts/combine_scores.py --print-gate --gate-ref $R/val_scores.pkl --gate-quantile 0.9 \
      --gate-labels $L/extranom_incidents.csv          # prints the gate (for vlm_score.py --min-score)

  python scripts/combine_scores.py --skeleton $RUNS/gnn/snatch.pkl --vlm $RUNS/vlm/snatch.pkl \
      --gate 0.0 --out $RUNS/gnn+vlm/snatch.pkl

15 Nov (VLM check, version 2):
  --vlm-recipe R      --vlm is a scripts/vlm_check.py output folder and R a scripts/vlm_mix.py recipe
                      (e.g. crop/matched, full_std/max_specific)
  --targets T --single-min-motion M   the single-person branch: windows with nobody to pair (skeleton -10)
                      that T marks as lone-person windows with motion >= M and that the VLM checked count too:
                      gate mode P(yes); sum mode z(gate) + logit(P(yes)) (as if the skeleton score were just
                      at the gate, so only a confident VLM yes raises an alarm).

24 Nov (agreement of two questions):
  --vlm2 PATH [--vlm2-recipe R]   a second verifier (e.g. Review 4's general question); a flagged pair window
                      counts only as much as the LESS confident of the two answers, P = min(P1, P2), so an
                      alarm needs both to say yes. A flagged window the second verifier did not check counts as
                      "no". Lone-person windows (--targets) keep the first verifier alone, since the second one
                      never looked at them.
  --agree HOW         how the two answers are joined (24 Nov, fix 1; the old question vetoed incidents the new
                      one caught): min (default, both must say yes), mean (the average), geo (the geometric mean,
                      between the two), shift:D (min(P1, P2 + D): the second question only has to reach the line
                      minus D, a lower bar for it).
"""
import argparse
import pathlib
import pickle
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import read_spans, save_scores  # noqa: E402

EMPTY = -10.0 + 1e-6


def gate_from_ref(path, q, labels=()):
    incident = set(read_spans(labels))
    s = np.concatenate([np.asarray(v["scores"], float) for v in pickle.load(open(path, "rb"))
                        if v["video"] not in incident and len(v["scores"])])
    s = s[s > EMPTY]
    return float(np.quantile(s, q))


def ref_stats(path):
    s = np.concatenate([np.asarray(v["scores"], float) for v in pickle.load(open(path, "rb")) if len(v["scores"])])
    s = s[s > EMPTY]
    return float(s.mean()), float(s.std() + 1e-9)


def single_windows(paths, min_motion):
    """{video: set of start times} of lone-person windows at or above the motion line (vlm_targets.py)."""
    out = {}
    for p in paths:
        for t in pickle.load(open(p, "rb")):
            k, m = np.asarray(t["kind"]), np.asarray(t["motion"])
            out.setdefault(t["video"], set()).update(round(float(x), 2) for x in np.asarray(t["t0"])[(k == 1) & (m >= min_motion)])
    return out


def agree(p1, p2, how="min"):
    """Join two verifiers' P(yes) (no answer = 0): min, mean, geo or shift:D (see --agree)."""
    p1, p2 = np.nan_to_num(p1, nan=0.0), np.nan_to_num(p2, nan=0.0)
    if how == "min":
        return np.fmin(p1, p2)
    if how == "mean":
        return (p1 + p2) / 2
    if how == "geo":
        return np.sqrt(np.clip(p1, 0, 1) * np.clip(p2, 0, 1))
    if how.startswith("shift:"):
        return np.fmin(p1, np.minimum(p2 + float(how.split(":", 1)[1]), 1.0))
    raise ValueError(f"--agree {how}: use min, mean, geo or shift:D")


def by_start(v):
    return {round(float(t), 2): float(s) for t, s in zip(v["t0"], v["scores"])}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skeleton")
    ap.add_argument("--vlm")
    ap.add_argument("--gate", type=float)
    ap.add_argument("--gate-ref", help="validation scores of the skeleton model")
    ap.add_argument("--gate-quantile", type=float, default=0.9)
    ap.add_argument("--gate-labels", nargs="*", default=[], help="incident CSV(s): those videos are left out")
    ap.add_argument("--print-gate", action="store_true")
    ap.add_argument("--mode", default="gate", choices=["gate", "sum"])
    ap.add_argument("--ref", help="--mode sum: validation scores that set the skeleton z (default --gate-ref)")
    ap.add_argument("--vlm-recipe", help="--vlm is a vlm_check.py folder; this vlm_mix.py recipe")
    ap.add_argument("--vlm2", help="second verifier: an alarm needs both to agree (P = min of the two)")
    ap.add_argument("--vlm2-recipe", help="--vlm2 is a vlm_check.py folder; this vlm_mix.py recipe")
    ap.add_argument("--agree", default="min", help="with --vlm2: min | mean | geo | shift:D")
    ap.add_argument("--targets", nargs="*", default=[], help="vlm_targets.py files (single-person branch)")
    ap.add_argument("--single-min-motion", type=float, default=float("inf"))
    ap.add_argument("--out")
    a = ap.parse_args()

    gate = a.gate
    if gate is None:
        if not a.gate_ref:
            sys.exit("give --gate or --gate-ref")
        gate = gate_from_ref(a.gate_ref, a.gate_quantile, a.gate_labels)
    if a.print_gate:
        print(f"{gate:.6f}")
        return
    if not (a.skeleton and a.vlm and a.out):
        sys.exit("--skeleton, --vlm and --out are needed")
    mu, sd = ref_stats(a.ref or a.gate_ref) if a.mode == "sum" else (0.0, 1.0)

    def load_vlm(path, recipe):
        if recipe:
            sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
            from vlm_mix import mix
            return {v["video"]: by_start(v) for v in mix(path, recipe)}
        return {v["video"]: by_start(v) for v in pickle.load(open(path, "rb"))}

    vlm = load_vlm(a.vlm, a.vlm_recipe)
    vlm2 = load_vlm(a.vlm2, a.vlm2_recipe) if a.vlm2 else None
    agree(np.zeros(1), np.zeros(1), a.agree)                  # fail early on a bad --agree
    single = single_windows(a.targets, a.single_min_motion) if a.targets else {}
    out, flagged_n, unchecked, single_n, unchecked2 = [], 0, 0, 0, 0
    for v in pickle.load(open(a.skeleton, "rb")):
        s = np.asarray(v["scores"], float)
        pv = vlm.get(v["video"], {})
        p = np.array([pv.get(round(float(t), 2), np.nan) for t in v["t0"]])
        flagged = s >= gate
        sv = single.get(v["video"], set())
        lone = np.array([s_ <= EMPTY and round(float(t), 2) in sv for s_, t in zip(s, v["t0"])], bool) & np.isfinite(p)
        if vlm2 is not None:                 # both must say yes on pair windows; lone windows keep the first
            pv2 = vlm2.get(v["video"], {})
            p2 = np.array([pv2.get(round(float(t), 2), np.nan) for t in v["t0"]])
            p = np.where(lone, p, agree(p, p2, a.agree))
            unchecked2 += int(np.sum(flagged & np.isnan(p2)))
        flagged_n += int(flagged.sum())
        single_n += int(lone.sum())
        unchecked += int(np.sum(flagged & np.isnan(p)))
        if a.mode == "gate":
            c = np.where(flagged | lone, np.nan_to_num(p, nan=0.0), -1.0)
        else:
            pp = np.clip(np.nan_to_num(p, nan=0.0), 1e-4, 1 - 1e-4)
            z = np.where(lone, (gate - mu) / sd, (s - mu) / sd)
            c = np.where(flagged | lone, z + np.log(pp / (1 - pp)), -10.0)
        out.append(dict(video=v["video"], t0=v["t0"], t1=v["t1"], scores=c, hours=v.get("hours")))
    print(f"gate {gate:.4f}: {flagged_n} windows flagged" + (f", {unchecked} of them with no verifier score "
          f"(scored as 'no'); was vlm_score.py run with --min-score <= {gate:.4f}?" if unchecked else "")
          + (f"; {single_n} lone-person windows checked by the VLM" if a.targets else "")
          + (f"; {unchecked2} flagged windows not checked by the second verifier (counted as 'no')" if vlm2 else ""))
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    save_scores(a.out, out)
    print(f"{len(out)} videos -> {a.out}")


if __name__ == "__main__":
    main()
