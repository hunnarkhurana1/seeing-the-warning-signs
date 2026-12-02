"""Headline evaluation for one method, or a comparison table of all evaluated methods.

Recall at a fixed budget of false alarms per camera-day (0.1, 1, 5, 14.4 = ActEV's 0.01/min),
with the threshold chosen on validation scores, bootstrap 95% intervals, a Poisson 95% upper
bound on the false-alarm rate, window-level AUC/AP for comparison with the literature, and the
share of look-alike segments (couples, friends, ...) that get flagged.

One method (score files come from run_heuristic.py --save, score_gnn.py, train_mil.py
--save-scores or vlm_score.py; all share one format, see src/warning_signs/evaluation.py):
  python scripts/evaluate.py --name gnn \
      --scores $RUNS/gnn/test_chad.pkl $RUNS/gnn/huvad_normal.pkl \
      --labels $DATA_ROOT/labels/chad_incidents.csv \
      --val-scores $RUNS/gnn/val_chad.pkl --val-labels $DATA_ROOT/labels/chad_incidents.csv \
      --lookalikes $DATA_ROOT/labels/synth_lookalikes.csv --out $RUNS/eval/gnn
All methods side by side (reads <dir>/*/summary.json, writes compare.md and compare.png):
  python scripts/evaluate.py --compare $RUNS/eval
"""
import argparse
import csv
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import assemble, evaluate, load_scores, read_spans  # noqa: E402


def fmt(x, d=2):
    return "-" if x is None or x != x else f"{x:.{d}f}"


def one_method(a):
    alarm_kw = dict(merge_gap_s=a.merge_gap, min_duration_s=a.min_duration, warmup_s=a.warmup)
    match_kw = dict(pre_s=a.pre, post_s=a.post)
    test = assemble(load_scores(a.scores), read_spans(a.labels), read_spans(a.ignore),
                    read_spans(a.lookalikes))
    val = None
    if a.val_scores:
        val = assemble(load_scores(a.val_scores), read_spans(a.val_labels or a.labels),
                       read_spans(a.val_ignore))
    report, curve = evaluate(test, a.budgets, val, a.n_boot, alarm_kw, match_kw)
    report.update(name=a.name, settings=dict(alarm=alarm_kw, match=match_kw,
                                             scores=a.scores, labels=a.labels))
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(report, indent=1, default=str))
    with open(out / "curve.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(curve[0]))
        w.writeheader()
        w.writerows(curve)

    print(f"# {a.name}: {report['videos']} videos, {report['camera_days']:.2f} camera-days, "
          f"{report['incidents']} incidents, window AUC {fmt(report['window_auc'], 3)}, "
          f"AP {fmt(report['window_ap'], 3)}; thresholds from {report['threshold_source']}")
    print("budget/day | threshold | recall [95% CI] | false alarms/day [95% CI] | upper 95% | alerts/hour")
    for r in report["budgets"]:
        if r.get("threshold") is None:
            print(f"{r['budget']} | none meets the budget | - | - | - | -")
            continue
        print(f"{r['budget']} | {fmt(r['threshold'], 3)} | {fmt(r['recall'])} "
              f"[{fmt(r['recall_ci'][0])}, {fmt(r['recall_ci'][1])}] | {fmt(r['fa_per_day'])} "
              f"[{fmt(r['fa_per_day_ci'][0])}, {fmt(r['fa_per_day_ci'][1])}] | "
              f"{fmt(r['fa_per_day_upper95'])} | {fmt(r['alerts_per_hour'])}")
        if r["lookalikes_flagged"]:
            print("    look-alikes flagged: " + ", ".join(
                f"{lab} {k}/{n}" for lab, (k, n) in r["lookalikes_flagged"].items()))
    print(f"-> {out}/summary.json, {out}/curve.csv")


def compare(a):
    root = pathlib.Path(a.compare)
    paths = sorted(root.glob("*/summary.json"))
    reports = [json.loads(p.read_text()) for p in paths]
    if not reports:
        sys.exit(f"no */summary.json under {root}")
    budgets = sorted({b["budget"] for r in reports for b in r["budgets"]})
    head = ("| method | thresholds | camera-days | incidents | window AUC | "
            + " | ".join(f"recall @ {b:g}/day" for b in budgets) + " |")
    lines = [head, "|" + "---|" * (5 + len(budgets))]
    for r in reports:
        by_budget = {b["budget"]: b for b in r["budgets"]}
        cells = []
        for budget in budgets:
            b = by_budget.get(budget)
            if b is None or b.get("threshold") is None:
                cells.append("-")
            else:
                cells.append(f"{fmt(b['recall'])} [{fmt(b['recall_ci'][0])}-{fmt(b['recall_ci'][1])}]"
                             f" (FA {fmt(b['fa_per_day'])})")
        lines.append(f"| {r['name']} | {r['threshold_source']} | {fmt(r['camera_days'])} | "
                     f"{r['incidents']} | {fmt(r['window_auc'], 3)} | " + " | ".join(cells) + " |")
    table = "\n".join(lines)
    print(table)
    (root / "compare.md").write_text(table + "\n")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6, 4))
        for p, r in zip(paths, reports):
            with open(p.parent / "curve.csv") as f:
                rows = [x for x in csv.DictReader(f) if float(x["fa_per_day"]) > 0]
            ax.plot([float(x["fa_per_day"]) for x in rows], [float(x["recall"]) for x in rows],
                    label=r["name"])
        for b in budgets:
            ax.axvline(b, color="0.8", lw=0.8)
        ax.set_xscale("log")
        ax.set_xlabel("false alarms per camera-day")
        ax.set_ylabel("recall")
        ax.legend()
        fig.tight_layout()
        fig.savefig(root / "compare.png", dpi=150)
        print(f"-> {root}/compare.md, {root}/compare.png")
    except ImportError:
        print(f"-> {root}/compare.md (matplotlib not installed: no plot)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--compare", help="folder of per-method results: print one table")
    ap.add_argument("--name")
    ap.add_argument("--scores", nargs="+")
    ap.add_argument("--labels", nargs="*", default=[])
    ap.add_argument("--ignore", nargs="*", default=[])
    ap.add_argument("--lookalikes", nargs="*", default=[])
    ap.add_argument("--val-scores", nargs="*", default=[])
    ap.add_argument("--val-labels", nargs="*", default=[])
    ap.add_argument("--val-ignore", nargs="*", default=[])
    ap.add_argument("--budgets", nargs="+", type=float, default=[0.1, 1.0, 5.0, 14.4])
    ap.add_argument("--merge-gap", type=float, default=30.0, help="seconds; alerts closer are one")
    ap.add_argument("--min-duration", type=float, default=1.0)
    ap.add_argument("--warmup", type=float, default=0.0, help="unscored seconds at each video start")
    ap.add_argument("--pre", type=float, default=2.0, help="tolerance before an incident (s)")
    ap.add_argument("--post", type=float, default=10.0, help="tolerance after an incident (s)")
    ap.add_argument("--n-boot", type=int, default=1000)
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.compare:
        compare(a)
    elif a.name and a.scores and a.out:
        one_method(a)
    else:
        ap.error("give --compare DIR, or --name, --scores and --out")


if __name__ == "__main__":
    main()
