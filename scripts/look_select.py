"""The second look: which view should the VLM get on the windows its quick answer did not reject? (26 Nov)

Two stages. The quick look (the chosen recipe of 24 Nov: whole frame, 4 s, 2 frames/s, 448 px, the snatching
question) has answered every window already. Only windows it answers at --tau or more get a second, costlier look;
the others can never raise an alarm. Candidates for the second look are views (--views, e.g. full_std = the same
frames with more questions, full_long = 16 s, hi_std = twice the frame size), each with the same questions.

Judged on validation data only, as in scripts/vlm_select.py:
  incidents  ExtrAnom validation clips (+ the no-pair training clips), without stalking;
  normal     the fixed random sample of windows of each normal footage set that the quick look answered
             (campus, corridor, street). A sampled window the second look never saw counts as "no" (-1).
  line       the --quantile point of a candidate's scores on the pooled normal sample (0.98: 2% of the normal
             windows the checker is shown would pass). A clip is caught when one of its eligible windows (pairs at
             or above --gate, lone people at or above --motion-gate) reaches the line.
Recipes of a view (RULE: fixed on 26 Nov before any answer was seen): snatching; snatch_contrast (the snatching
question that names the innocent look-alike); agree = min(snatching, combined), i.e. both questions must say yes.
More recipes are listed for information only (INFO).
Rule (fixed 26 Nov): a view's result is the best of its three RULE recipes at the line. The baseline view stays
unless another view catches at least --min-gain more incidents at the line and is not behind at the 99% line;
among those, the most caught, then the cheaper (measured model seconds per window).

  python scripts/look_select.py --root $LK/pilot/q9b --quick-root $V2/box/q9b --quick full_std/snatching \
      --views full_std full_long hi_std --normal-sets meva0312 iitb snatch --targets $BT/extranom.pkl \
      --labels $L/extranom_incidents.csv --val-ids A.txt B.txt --gate $G8 --motion-gate $MG --out $LK/pilot/select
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
from vlm_targets import eligible  # noqa: E402
from warning_signs.evaluation import read_spans  # noqa: E402
from warning_signs.metrics import roc_auc  # noqa: E402

RULE = ["snatching", "snatch_contrast", "agree"]
INFO = ["combined", "contact", "assault", "not_ordinary", "snatch_and_not_ordinary", "either", "either3"]
NEED = ["snatching", "snatch_contrast", "combined", "contact", "assault", "ordinary"]


def answers(folder, question):
    """{(video, start): P(yes)} of one score file; {} if it is not there."""
    p = pathlib.Path(folder) / f"{question}.pkl"
    if not p.exists():
        return {}
    return {(v["video"], round(float(t), 2)): float(s) for v in pickle.load(open(p, "rb"))
            for t, s in zip(v["t0"], v["scores"]) if np.isfinite(s)}


def recipe(q, name):
    """One score per window from the question answers q = {question: {key: P}} (only windows with every part)."""
    def both(f, *names):
        keys = set.intersection(*(set(q[n]) for n in names))
        return {k: f(*(q[n][k] for n in names)) for k in keys}
    if name in q:
        return dict(q[name])
    if name == "agree":
        return both(min, "snatching", "combined")
    if name == "not_ordinary":
        return {k: 1.0 - v for k, v in q["ordinary"].items()}
    if name == "snatch_and_not_ordinary":
        return both(lambda s, o: min(s, 1.0 - o), "snatching", "ordinary")
    if name == "either":
        return both(max, "snatching", "contact")
    if name == "either3":
        return both(max, "snatching", "contact", "assault")
    raise KeyError(name)


def view_seconds(root, sets, view):
    """Measured model seconds per window of one view, over the timing files under root."""
    sec = n = 0.0
    for s in sets:
        for f in glob.glob(str(pathlib.Path(root) / s / "timing*.json")):
            t = json.load(open(f))
            k = t.get("asked_per_view", {}).get(view, 0)
            sec += t.get("model_s_per_view", {}).get(view, 0.0) * k
            n += k
    return sec / n if n else float("nan")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", required=True, help="second-look answers: ROOT/<set>/<view>/<question>.pkl")
    ap.add_argument("--quick-root", required=True, help="quick answers of the same windows: ROOT/<set>/...")
    ap.add_argument("--quick", default="full_std/snatching")
    ap.add_argument("--tau", type=float, default=0.2)
    ap.add_argument("--views", nargs="+", required=True)
    ap.add_argument("--baseline-view", default="full_std")
    ap.add_argument("--incident-set", default="extranom")
    ap.add_argument("--normal-sets", nargs="+", required=True)
    ap.add_argument("--targets", required=True)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--val-ids", nargs="+", required=True)
    ap.add_argument("--gate", type=float, required=True)
    ap.add_argument("--motion-gate", type=float, default=float("inf"))
    ap.add_argument("--quantile", type=float, default=0.98)
    ap.add_argument("--report-quantiles", nargs="+", type=float, default=[0.95, 0.98, 0.99])
    ap.add_argument("--min-gain", type=int, default=2)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    qs = sorted(set(a.report_quantiles) | {a.quantile, 0.99})
    classes = {v: s[0][2].lower() or "incident" for v, s in read_spans([a.labels]).items()}
    ids = {l.strip() for f in a.val_ids for l in open(f) if l.strip()}
    targets = [t for t in pickle.load(open(a.targets, "rb")) if t["video"] in ids]
    n_inc = sum(1 for k in ids if classes.get(k, "normal") != "normal")
    qv, qq = a.quick.split("/")
    quick = {s: answers(pathlib.Path(a.quick_root) / s / qv, qq) for s in [a.incident_set] + a.normal_sets}
    universe = [(s, k) for s in a.normal_sets for k in quick[s]]            # the sampled normal windows
    if not universe:
        sys.exit("no quick answers on the normal sets")
    sets = [a.incident_set] + a.normal_sets

    def judge(score_of, two_stage):
        """score_of: {set: {key: score}}. Lines on the normal sample, clips caught, AUC."""
        def val(s, k):
            if two_stage and quick[s].get(k, -1.0) < a.tau:
                return -1.0
            return score_of[s].get(k, -1.0)
        normal = np.array([val(s, k) for s, k in universe])
        lines = {q: float(np.quantile(normal, q)) for q in qs}
        best = {}
        for t in targets:
            ok = eligible(t, a.gate, a.motion_gate)
            s = [val(a.incident_set, (t["video"], round(float(x), 2))) for x in np.asarray(t["t0"])[ok]]
            best[t["video"]] = max(s) if s else -1.0
        inc = np.array([v for k, v in best.items() if classes.get(k, "normal") != "normal"])
        nor = np.array([v for k, v in best.items() if classes.get(k, "normal") == "normal"])
        # a line at -1 would let "never looked at" pass: only real answers count
        return dict(lines=lines, caught={q: int(((inc >= lines[q]) & (inc >= 0)).sum()) for q in qs},
                    flagged={q: int(((nor >= lines[q]) & (nor >= 0)).sum()) for q in qs}, n_normals=len(nor),
                    auc=roc_auc(np.r_[np.ones(len(inc)), np.zeros(len(normal))], np.r_[inc, normal]) if len(inc) else float("nan"),
                    looked=int((normal >= 0).sum()))

    rows = [dict(view="quick look alone (as now)", recipe=qq, rule=False, cost=float("nan"), **judge(quick, False))]
    result = {}
    for v in a.views:
        q = {n: {} for n in NEED}
        per_set = {}
        for s in sets:
            per_set[s] = {n: answers(pathlib.Path(a.root) / s / v, n) for n in NEED}
        have = [n for n in NEED if any(per_set[s][n] for s in sets)]
        cost = view_seconds(a.root, sets, v)
        for name in RULE + INFO:
            try:
                sc = {s: recipe(per_set[s], name) for s in sets}
            except KeyError:
                continue
            if not any(sc[s] for s in sets):
                continue
            r = dict(view=v, recipe=name, rule=name in RULE, cost=cost, **judge(sc, True))
            rows.append(r)
            if r["rule"]:
                cur = result.get(v)
                if cur is None or (r["caught"][a.quantile], r["auc"]) > (cur["caught"][a.quantile], cur["auc"]):
                    result[v] = r
        if v not in result:
            print(f"note: no answers for view {v} (questions found: {have})")
    if a.baseline_view not in result:
        sys.exit(f"the baseline view {a.baseline_view} has no answers")
    base = result[a.baseline_view]
    b98, b99 = base["caught"][a.quantile], max(r["caught"][0.99] for r in rows if r["view"] == a.baseline_view and r["rule"])
    better = []
    for v, r in result.items():
        v99 = max(x["caught"][0.99] for x in rows if x["view"] == v and x["rule"])
        if v != a.baseline_view and r["caught"][a.quantile] >= b98 + a.min_gain and v99 >= b99:
            better.append((r["caught"][a.quantile], -(r["cost"] if np.isfinite(r["cost"]) else 1e9), v))
    chosen = max(better)[2] if better else a.baseline_view

    text = [f"Validation incidents: {n_inc}. Normal sample: {len(universe)} windows ("
            + ", ".join(f"{s} {len(quick[s])}" for s in a.normal_sets) + f"); the second look saw the windows the quick "
            f"look answered at {a.tau:g} or more. Line = the {a.quantile:.0%} point of a candidate's scores on the normal "
            f"sample (a window never looked at again counts as no). Rule: {a.baseline_view} stays unless another view's "
            f"best rule recipe catches at least {a.min_gain} more at the line and is not behind at the 99% line.", "",
            "| second look | recipe | " + " | ".join(f"caught at {q:.0%} line" for q in qs)
            + " | AUC | val normal clips flagged | model s per window |", "|---" * (len(qs) + 5) + "|"]
    for r in rows:
        mark = " **(view chosen)**" if r["view"] == chosen and r is result.get(chosen) else ""
        text.append(f"| {r['view']}{mark} | {r['recipe']}{'' if r['rule'] or r['view'].startswith('quick') else ' (info)'} | "
                    + " | ".join(f"{r['caught'][q]}/{n_inc}" for q in qs)
                    + f" | {r['auc']:.3f} | {r['flagged'][a.quantile]}/{r['n_normals']} | "
                    + (f"{r['cost']:.2f}" if np.isfinite(r["cost"]) else "-") + " |")
    text += ["", f"View chosen for the second look: {chosen} (best rule recipe: {result[chosen]['recipe']}, "
             f"{result[chosen]['caught'][a.quantile]}/{n_inc}; baseline {a.baseline_view}: {b98}/{n_inc})."]
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "selection.md").write_text("\n".join(text) + "\n")
    (out / "chosen_view.txt").write_text(chosen + "\n")
    (out / "rows.json").write_text(json.dumps(rows, indent=1, default=float))
    print("\n".join(text))


if __name__ == "__main__":
    main()
