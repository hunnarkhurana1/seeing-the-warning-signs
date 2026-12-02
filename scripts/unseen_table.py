"""Results on videos nothing was trained, chosen or tuned on (26 Nov; hpc/unseen.sh: a part of UCF-Crime).

Every row is one system (a pipeline's score file for the unseen videos) at the alarm line that hpc/vlm2.sh's
curve gave it on OUR validation data for the budget (one line per street fold). Nothing is set on the unseen
videos. A video's class is read from its name (ucf_Abuse001_x264 -> Abuse; Normal_Videos -> normal).
  incident videos  caught when one window reaches the line (the videos are untrimmed, so the time of the alarm
                   is not checked); "reach the checker" = at least one window the VLM was allowed to judge
  normal videos    flagged when one window reaches the line; false alarms are counted as in budget_curve.py
                   (alarms 30 s apart merge) per hour and per camera-day of the normal videos

  python scripts/unseen_table.py --row "before|agree_gate_g9_s|A|PIPE/ucf.pkl" --row ... \
      --curve A=foldA/curve.json --curve B=foldB/curve.json --budget 30 --prefix ucf_ --out summary.md
"""
import argparse
import json
import pathlib
import re
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
from budget_curve import counts, footage  # noqa: E402
from warning_signs.evaluation import load_scores  # noqa: E402


def klass(video, prefix):
    name = video
    while prefix and name.startswith(prefix):   # the acted sets' ids carry the prefix twice (shv_shv_h_0001)
        name = name[len(prefix):]
    if name.startswith("air_"):                # AIRTLab (scripts/friendly_setup.py): air_nv_c1_007, air_v_c2_113
        return "normal" if name.startswith("air_nv_") else "AIRTLab staged fights"
    if name.startswith(("h_", "n_")) and prefix == "shv_":   # SHV (hpc/acted.sh): shv_h_0001 harassment, shv_n_0001 not
        return "harassment" if name.startswith("h_") else "normal"
    if name.startswith("cav_"):                 # CAVIAR lobby clips: cav_Fight_Chase, cav_Meet_WalkTogether1, ...
        return "CAVIAR fights" if name.startswith("cav_Fight_") else "normal"
    m = re.match(r"([A-Za-z_]+?)_?\d+_x264", name)
    c = m.group(1) if m else "unknown"
    return "normal" if c.lower().startswith("normal") else c


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--row", action="append", required=True, help="label|pipeline name in the curve|fold|score file")
    ap.add_argument("--curve", action="append", required=True, help="FOLD=curve.json")
    ap.add_argument("--budget", type=float, default=30.0)
    ap.add_argument("--prefix", default="ucf_")
    ap.add_argument("--all-ids", help="every video of the set, one id per line (videos without any window count too)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    curves = {n: json.load(open(p)) for n, _, p in (x.partition("=") for x in a.curve)}
    every = [l.strip() for l in open(a.all_ids) if l.strip()] if a.all_ids else None
    text, rows = [], []
    for spec in a.row:
        label, pipe, fold, path = spec.split("|")
        line = next((r["line"] for r in curves[fold]["rows"] if r["pipeline"] == pipe and r["budget"] == a.budget), None)
        if line is None:
            print(f"no line for {pipe} at {a.budget:g} per day in fold {fold}: row left out")
            continue
        sc = load_scores([path])
        ids = every or sorted(sc)
        best, seen = {}, {}
        for v in ids:
            s = np.asarray(sc[v]["scores"], float) if v in sc else np.zeros(0)
            s = s[np.isfinite(s)]
            best[v] = float(s.max()) if len(s) else -np.inf
            seen[v] = bool((s >= 0).any())
        classes = sorted({klass(v, a.prefix) for v in ids} - {"normal"})
        per = {c: [v for v in ids if klass(v, a.prefix) == c] for c in classes + ["normal"]}
        inc = [v for c in classes for v in per[c]]
        nor = per["normal"]
        fa = counts(footage({v: sc[v] for v in nor if v in sc}), line) if any(v in sc for v in nor) else dict(fa=0, hours=0.0, fa_day=float("nan"))
        rows.append(dict(label=label, pipeline=pipe, fold=fold, line=line,
                         caught={c: (sum(best[v] >= line for v in per[c]), len(per[c])) for c in classes},
                         caught_all=(sum(best[v] >= line for v in inc), len(inc)),
                         reach=(sum(seen[v] for v in inc), len(inc)),
                         normal_flagged=(sum(best[v] >= line for v in nor), len(nor)),
                         normal_reach=(sum(seen[v] for v in nor), len(nor)),
                         fa=int(fa["fa"]), hours=float(fa["hours"]), fa_day=float(fa["fa_day"]),
                         no_windows=sum(1 for v in ids if v not in sc)))
    if not rows:
        sys.exit("no rows")
    classes = list(rows[0]["caught"])
    text = [f"**Unseen videos** (lines set on our validation data for {a.budget:g} false alarms per camera-day; nothing "
            "set on these videos). caught = a window of the video reaches the line.", "",
            "| system | fold | line | incident videos caught | " + " | ".join(classes)
            + " | incident videos that reach the checker | normal videos flagged | false alarms on the normal videos |",
            "|---" * (7 + len(classes)) + "|"]
    for r in rows:
        text.append(f"| {r['label']} | {r['fold']} | {r['line']:.3f} | {r['caught_all'][0]}/{r['caught_all'][1]} | "
                    + " | ".join(f"{r['caught'][c][0]}/{r['caught'][c][1]}" for c in classes)
                    + f" | {r['reach'][0]}/{r['reach'][1]} | {r['normal_flagged'][0]}/{r['normal_flagged'][1]} | "
                    f"{r['fa']} in {r['hours']:.2f} h = {r['fa'] / r['hours'] if r['hours'] else float('nan'):.1f} per hour "
                    f"({r['fa_day']:.0f} per camera-day) |")
    text += ["", f"Videos with no window at all (nobody tracked): {rows[0]['no_windows']} of "
             f"{rows[0]['caught_all'][1] + rows[0]['normal_flagged'][1]}."]
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n")
    out.with_suffix(".json").write_text(json.dumps(rows, indent=1, default=float))
    print("\n".join(text))


if __name__ == "__main__":
    main()
