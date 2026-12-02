"""Stage A of the VLM check, version 2: choose view, clip plan, questions and model on validation (15 Nov).

Each candidate is one model (a vlm_check output root) and one recipe (scripts/vlm_mix.py). Every candidate is
scored on the same validation windows:
  incidents  ExtrAnom validation clips plus the ExtrAnom training clips in which nobody was ever paired (the
             skeleton model learnt nothing from those, and the VLM never trains on anything);
  normal     a fixed random sample of the windows the VLM would be shown on MEVA 2018-03-12 and IITB-Corridor
             (no incidents; busier than MEVA).
The line is the --quantile of the candidate's scores on the normal sample (0.98: 2% of the windows it is shown
on normal footage would pass). A clip is caught when one of the windows it would be shown (pair windows at or
above --gate, lone-person windows at or above --motion-gate) reaches the line.
Rule (fixed on 15 Nov, before any result): the cheapest candidate within --tie incidents of the most caught
(cost = measured seconds per window, scaled by the frames the recipe shows); candidates whose estimated test
run (--test-windows) would take more than --max-test-hours are left out.
With --baseline LABEL (25 Nov, the box pilot) the rule is instead: the baseline stays unless another candidate
catches at least --min-gain more incidents at the line; among those, the most caught, then the higher AUC.
(The baseline's answers already exist for every window, so anything else costs a full new run.)
--share-at prints, per normal footage set, the share of sampled normal windows answered at or above each value.

  python scripts/vlm_select.py --cand q7b=$V2/stageA/q7b::full_std/combined ... --incident-set extranom \
      --normal-sets meva0312 iitb --targets $V2/targets/extranom.pkl --labels $L/extranom_incidents.csv \
      --val-ids $L/extranom_val.txt $V2/extra_ids.txt --gate 0.1759 --motion-gate 1.2 --out $V2/select/A1
"""
import argparse
import glob
import json
import pathlib
import pickle
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
from vlm_mix import FRAMES, available, frames_of, mix  # noqa: E402
from vlm_targets import eligible  # noqa: E402
from warning_signs.evaluation import read_spans  # noqa: E402
from warning_signs.metrics import roc_auc  # noqa: E402


def per_frame_seconds(root, sets):
    """Measured seconds per frame shown, over every vlm_check run under root (timing*.json)."""
    sec = frames = 0.0
    for s in sets:
        for f in glob.glob(str(pathlib.Path(root) / s / "timing*.json")):
            t = json.load(open(f))
            n = t.get("windows", 0)
            if "asked_per_view" in t:                   # 25 Nov: views copied by --reuse were not shown again
                fr = sum(k * FRAMES[v.rsplit("_", 1)[1]] for v, k in t["asked_per_view"].items())
            else:
                fr = n * sum(FRAMES[v.rsplit("_", 1)[1]] for v in t.get("variants", []))
            sec += t.get("seconds", 0.0)
            frames += fr
    return sec / frames if frames else float("nan")


def by_key(vids):
    return {(v["video"], round(float(t), 2)): float(s) for v in vids for t, s in zip(v["t0"], v["scores"])}


def evaluate(root, recipe, a, targets, classes, ids):
    inc_scores = by_key(mix(pathlib.Path(root) / a.incident_set, recipe))
    normal, per_set = [], {}
    for s in a.normal_sets:
        per_set[s] = np.array([x for x in by_key(mix(pathlib.Path(root) / s, recipe)).values() if np.isfinite(x)])
        normal += list(per_set[s])
    normal = np.array(normal)
    if not len(normal):
        return None
    lines = {q: float(np.quantile(normal, q)) for q in a.report_quantiles}
    best = {}
    for t in targets:
        if t["video"] not in ids:
            continue
        ok = eligible(t, a.gate, a.motion_gate)
        s = [inc_scores.get((t["video"], round(float(x), 2)), np.nan) for x in np.asarray(t["t0"])[ok]]
        s = np.array([x for x in s if np.isfinite(x)])
        best[t["video"]] = float(s.max()) if len(s) else -np.inf
    inc = np.array([v for k, v in best.items() if classes.get(k, "normal") != "normal"])
    nor = np.array([v for k, v in best.items() if classes.get(k, "normal") == "normal"])
    n_inc = sum(1 for k in ids if classes.get(k, "normal") != "normal")
    out = dict(n_incidents=n_inc, n_normal_windows=len(normal), lines=lines,
               caught={q: int((inc >= thr).sum()) for q, thr in lines.items()},
               val_normals_flagged={q: int((nor >= thr).sum()) for q, thr in lines.items()},
               n_val_normals=len(nor), n_per_set={s: len(v) for s, v in per_set.items()},
               share={s: {x: float((v >= x).mean()) if len(v) else float("nan") for x in a.share_at}
                      for s, v in per_set.items()})
    fin = np.r_[inc, normal]
    out["auc"] = roc_auc(np.r_[np.ones(len(inc)), np.zeros(len(normal))],
                         np.where(np.isfinite(fin), fin, -1.0)) if len(inc) else float("nan")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cand", nargs="+", required=True, help="label=ROOT::recipe")
    ap.add_argument("--incident-set", default="extranom")
    ap.add_argument("--normal-sets", nargs="+", default=["meva0312", "iitb"])
    ap.add_argument("--targets", required=True, help="ExtrAnom target file (vlm_targets.py --all)")
    ap.add_argument("--labels", required=True)
    ap.add_argument("--val-ids", nargs="+", required=True)
    ap.add_argument("--gate", type=float, required=True)
    ap.add_argument("--motion-gate", type=float, default=float("inf"))
    ap.add_argument("--quantile", type=float, default=0.98)
    ap.add_argument("--report-quantiles", nargs="+", type=float, default=[0.95, 0.98, 0.99])
    ap.add_argument("--tie", type=int, default=1)
    ap.add_argument("--test-windows", type=int, default=0, help="windows still to check in the full validation and "
                    "test runs (for the cost cap)")
    ap.add_argument("--max-test-hours", type=float, default=float("inf"))
    ap.add_argument("--baseline", help="label of the candidate that stays unless another catches --min-gain more")
    ap.add_argument("--min-gain", type=int, default=2)
    ap.add_argument("--share-at", nargs="*", type=float, default=[], help="report the share of each normal set's "
                    "sampled windows answered at or above these values")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.quantile not in a.report_quantiles:
        a.report_quantiles.append(a.quantile)
    classes = {v: s[0][2].lower() or "incident" for v, s in read_spans([a.labels]).items()}
    ids = {l.strip() for f in a.val_ids for l in open(f) if l.strip()}
    targets = pickle.load(open(a.targets, "rb"))

    rows = []
    for c in a.cand:
        label, _, rest = c.partition("=")
        root, _, recipe = rest.partition("::")
        sets = [a.incident_set] + a.normal_sets
        if not all(available(pathlib.Path(root) / s, recipe) for s in sets):
            rows.append(dict(cand=f"{label}::{recipe}", missing=True))
            continue
        r = evaluate(root, recipe, a, targets, classes, ids)
        if r is None:
            rows.append(dict(cand=f"{label}::{recipe}", missing=True))
            continue
        pf = per_frame_seconds(root, sets)
        r.update(cand=f"{label}::{recipe}", s_per_window=pf * frames_of(recipe), missing=False)
        r["test_hours"] = r["s_per_window"] * a.test_windows / 3600 if a.test_windows else float("nan")
        rows.append(r)
    ok = [r for r in rows if not r["missing"] and not (r["test_hours"] > a.max_test_hours)]
    if not ok:
        sys.exit("no candidate has results within the cost cap")
    top = max(r["caught"][a.quantile] for r in ok)
    near = [r for r in ok if r["caught"][a.quantile] >= top - a.tie]
    chosen = min(near, key=lambda r: (r["s_per_window"], -r["caught"][a.quantile], -r["auc"]))
    if a.baseline:
        base = [r for r in ok if r["cand"].split("::")[0] == a.baseline]
        if not base:
            sys.exit(f"--baseline {a.baseline}: no such candidate with results")
        better = [r for r in ok if r["caught"][a.quantile] >= base[0]["caught"][a.quantile] + a.min_gain]
        chosen = max(better, key=lambda r: (r["caught"][a.quantile], r["auc"])) if better else base[0]

    qs = sorted(a.report_quantiles)
    n_inc = next(r["n_incidents"] for r in rows if not r["missing"])
    text = [f"Validation incidents: {n_inc} (ExtrAnom validation + training clips with no pair). Line = the "
            f"{a.quantile:.0%} point of each candidate's scores on the normal sample; windows shown: pairs at "
            f"or above gate {a.gate:.4f}, lone people at or above motion {a.motion_gate:.3f}. Normal sample: "
            + ", ".join(a.normal_sets) + ". Rule: "
            + (f"{a.baseline} stays unless another candidate catches at least {a.min_gain} more incidents at the line"
               if a.baseline else f"the cheapest candidate within {a.tie} incident(s) of the most caught")
            + (f"; the full validation and test runs still to do must fit in {a.max_test_hours:g} GPU-h" if np.isfinite(a.max_test_hours) else "") + ".", "",
            "| candidate | " + " | ".join(f"caught at {q:.0%} line" for q in qs) + " | AUC (clips vs normal windows) "
            "| val normal clips flagged | s per window | est. GPU-h of the full runs |",
            "|---" * (len(qs) + 5) + "|"]
    for r in rows:
        if r["missing"]:
            text.append(f"| {r['cand']} | " + " | ".join("-" for _ in qs) + " | missing | - | - | - |")
            continue
        mark = " **(chosen)**" if r is chosen else (" (over the cost cap)" if r not in ok else "")
        text.append(f"| {r['cand']}{mark} | " + " | ".join(f"{r['caught'][q]}/{r['n_incidents']}" for q in qs)
                    + f" | {r['auc']:.3f} | {r['val_normals_flagged'][a.quantile]}/{r['n_val_normals']} | "
                    f"{r['s_per_window']:.2f} | {r['test_hours']:.1f} |")
    if a.share_at:
        done = [r for r in rows if not r["missing"]]
        text += ["", "Share of the sampled normal windows answered at or above a value (windows in the sample: "
                 + ", ".join(f"{s} {n}" for s, n in done[0]["n_per_set"].items()) + "):", "",
                 "| candidate | " + " | ".join(f"{s} >= {x:g}" for s in a.normal_sets for x in a.share_at) + " |",
                 "|---" * (1 + len(a.normal_sets) * len(a.share_at)) + "|"]
        text += [f"| {r['cand']} | " + " | ".join(f"{r['share'][s][x]:.1%}" for s in a.normal_sets for x in a.share_at)
                 + " |" for r in done]
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "selection.md").write_text("\n".join(text) + "\n")
    (out / "chosen.txt").write_text(chosen["cand"] + "\n")
    (out / "rows.json").write_text(json.dumps(rows, indent=1, default=float))
    print("\n".join(text))
    print(f"chosen: {chosen['cand']}")


if __name__ == "__main__":
    main()
