"""Two street folds side by side (24 Nov, fix 3).

Fold A sets the lines with Snatch normal videos 1-15 as validation street and tests on 16-30; fold B swaps the
halves. Each fold chooses its pipeline per budget on its own validation data. This table shows both folds and
their combination: every street video is tested exactly once, so the street false alarms of the two test
halves add up to one estimate over all the normal street footage. ExtrAnom, MEVA 13 Mar and the thefts are the
same footage in both folds (only the line differs), so their numbers are averaged.

  python scripts/fold_summary.py --fold A=$ST/foldA/curve.json --fold B=$ST/foldB/curve.json --out $ST/folds.md
"""
import argparse
import json
import pathlib


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fold", action="append", required=True, help="name=curve.json")
    ap.add_argument("--family", default="", help="only pipelines whose name contains this (e.g. +crowd)")
    ap.add_argument("--exclude", default="", help="leave out pipelines whose name contains this")
    ap.add_argument("--only", default="", help="exactly this pipeline (its line per fold), whatever validation says")
    ap.add_argument("--title", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    folds = [(n, json.load(open(p))) for n, _, p in (x.partition("=") for x in a.fold)]
    budgets = sorted({r["budget"] for _, d in folds for r in d["rows"] if r["budget"] is not None})
    head = ("| budget | fold | chosen on validation | ExtrAnom val caught | ExtrAnom test caught | test normals flagged | "
            "thefts caught | MEVA 13 Mar false alarms (per day) | street test half false alarms (hours, per day) |")
    text = [a.title or "**Street folds**", "", head, "|---" * 9 + "|"]
    for b in budgets:
        tot = dict(ex=0, n=0, fl=0, th=0, m=0.0, sfa=0, sh=0.0, k=0)
        for name, d in folds:
            cand = [r for r in d["rows"] if r["budget"] == b and a.family in r["pipeline"]
                    and not (a.exclude and a.exclude in r["pipeline"]) and (not a.only or r["pipeline"] == a.only)]
            cand = [r for r in cand if r.get("eligible", True)] or cand     # 26 Nov: budget_curve --max-val-normals
            r = max(cand, key=lambda r: (r["val_ex"]["caught"], -r["line_fa"]))   # rows keep the pipeline order
            first = [x for x in cand if (x["val_ex"]["caught"], -x["line_fa"]) == (r["val_ex"]["caught"], -r["line_fa"])][0]
            r = first
            x, t, m, s = r["val_ex"], r["test_ex"], r["test_meva"], r["test_snatch"]
            text.append(f"| {b:g} | {name} | {r['pipeline']} | {x['caught']}/{x['incidents']} | {t['caught']}/{t['incidents']} | "
                        f"{t['flagged']}/{t['normals']} | {s['caught']}/{s['incidents']} | {m['fa']} ({m['fa_day']:.1f}) | "
                        f"{s['fa']} ({s['hours']:.1f} h, {s['fa_day']:.1f}) |")
            tot["ex"] += t["caught"]; tot["n"] += t["incidents"]; tot["fl"] += t["flagged"]; tot["th"] += s["caught"]
            tot["m"] += m["fa_day"]; tot["sfa"] += s["fa"]; tot["sh"] += s["hours"]; tot["k"] += 1
        # the street test hours include the theft clips (about 0.2 h), which are in both folds' test halves
        k = tot["k"]
        text.append(f"| {b:g} | **both** | | | {tot['ex'] / k:.1f}/{tot['n'] // k} (mean) | {tot['fl'] / k:.1f} (mean) | "
                    f"{tot['th'] / k:.1f}/36 (mean) | {tot['m'] / k:.1f} per day (mean) | "
                    f"{tot['sfa']} in {tot['sh']:.1f} h = {tot['sfa'] / tot['sh'] * 24:.1f} per day |")
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n")
    print("\n".join(text))


if __name__ == "__main__":
    main()
