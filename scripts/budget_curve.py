"""Recall at a false-alarm budget: the trade-off curve between catching incidents and raising false alarms
(14 Nov; the project's headline metric).

Every pipeline folder holds score files for the same windows: val_scores.pkl and test_scores.pkl (ExtrAnom
clips), meva0312.pkl (MEVA 2018-03-12: validation footage, no incidents), meva.pkl (MEVA 2018-03-13) and
snatch.pkl (Snatch 1.0: normal videos + theft clips) for the test.
  - One line for all cameras. For each budget B (false alarms per camera-day), the line is the lowest
    score at which MEVA 12 Mar raises at most B false alarms per camera-day (checked from the top down, so
    every higher line also stays within B). Validation: ExtrAnom validation incidents caught at that line
    (a clip is caught when its highest window reaches the line) and normal clips flagged.
  - Per budget, the pipeline with the most validation incidents caught is chosen (ties: fewer 12 Mar false
    alarms, then the earlier pipeline). Test numbers are reported for every pipeline at its own line, but
    nothing is chosen on them: ExtrAnom test incidents caught and normals flagged, false alarms per
    camera-day on MEVA 13 Mar and Snatch, Snatch thefts caught.
  - --fixed name=a,b,c also reports a pipeline at lines fixed beforehand (e.g. the VLM's P(yes) 0.3/0.5/0.7).
With 0 false alarms in H hours the 95% upper bound is 3.0 x 24 / H per day, so a budget below that cannot
be confirmed on this footage; the tables print the bound.

15 Nov: --val-footage NAME[=IGNORE.csv] ... sets the lines on several normal footage sets at once (file NAME.pkl
in every pipeline folder; IGNORE.csv = "no score" spans, e.g. IITB-Corridor's labelled anomalies, whose time
is also taken off the hours). Rule: the line must keep EVERY set within the budget (the worst set decides),
so busy footage (IITB-Corridor) and quiet footage (MEVA 12 Mar) both hold. --val-ids takes several lists
(ExtrAnom validation + the training clips with no pair). Default: MEVA 12 Mar only, as before.

24 Nov: --snatch-val-ids FILE moves those Snatch normal videos into validation as footage set "snatch_val" (a
busy street: the lines must also hold there); the Snatch test keeps the other videos and every theft clip.

24 Nov, fix 2 (crowd bands): --crowd FILE... (scripts/crowd_counts.py: people per frame of every window) adds,
for every pipeline, a version "<name>+crowd" with one line per crowd band instead of one for all footage. A
window's crowd level is the median people per frame over the windows of the same video that start in the
--crowd-history seconds before it (and itself), so an incident hardly moves its own band; --crowd-edges cut
the levels into bands (default 2 and 4 people per frame: quiet, medium, busy). Each band's line is set like the
single line, on that band's validation footage only: the band's pooled validation footage, and every footage
set with at least --crowd-min-hours in the band, must stay within the budget per day of that band's footage.
A band with almost no validation footage (< 0.05 h) takes the single line. Windows are then scored as
score - line of their band and judged at 0, so every count below works unchanged.

26 Nov: --max-val-normals K: a pipeline may be chosen for a budget only if its line flags at most K of the
ExtrAnom validation normal clips (trained read-outs could otherwise win by flagging everything that looks like a
web clip; the pipelines chosen so far flag 0 or 1 of 29). If none qualifies, all compete as before.

  python scripts/budget_curve.py --pipeline skeleton=$CV/skeleton --pipeline gate=$CV/gate \
      --labels $L/extranom_incidents.csv --val-ids $L/extranom_val.txt --test-ids $L/extranom_test.txt \
      --snatch-labels $L/snatch_incidents.csv --budgets 1 5 10 20 --fixed gate=0.3,0.5,0.7 --out $CV/curve
"""
import argparse
import csv
import json
import pathlib
import pickle
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from eval_clips import clips  # noqa: E402
from warning_signs.evaluation import assemble, load_scores, poisson_upper, read_spans, video_counts  # noqa: E402

EMPTY = -10.0 + 1e-6


NEG = -1e9                               # a window taken out of a band


def footage(path, labels=None, ignore=None):
    """path: a score file, or scores already loaded ({video: record})."""
    scores = path if isinstance(path, dict) else load_scores([path])
    vids = assemble(scores, read_spans([labels]) if labels else {}, read_spans([ignore]) if ignore else {})
    for v in vids:                       # time inside "no score" spans is not footage the line was tested on
        if v["ignore"]:
            end = float(np.max(v["t1"])) if len(v["t1"]) else 0.0
            spans = sorted((max(0.0, s), min(end, e)) for s, e in v["ignore"] if e > s)
            covered, cur = 0.0, None
            for s, e in spans:
                if cur is None or s > cur[1]:
                    covered += (cur[1] - cur[0]) if cur else 0.0
                    cur = [s, e]
                else:
                    cur[1] = max(cur[1], e)
            covered += (cur[1] - cur[0]) if cur else 0.0
            v["hours"] = max(v["hours"] - covered / 3600, 0.0)
    return vids


def counts(videos, thr):
    t = np.zeros(5)
    for v in videos:
        if "_max" not in v:              # fast path: a video with no window at the line raises no alert
            sc = np.asarray(v["scores"], float)
            v["_max"] = float(np.max(sc[np.isfinite(sc)])) if np.isfinite(sc).any() else -np.inf
        if v["_max"] < thr:
            t += np.array([0.0, sum(1 for g in v["incidents"] if g[1] > 0), 0.0, 0.0, v["hours"]])
        else:
            t += video_counts(v, thr)[0]
    caught, n, fa, _, hours = t
    return dict(caught=int(caught), incidents=int(n), fa=int(fa), hours=float(hours),
                fa_day=fa / hours * 24 if hours else float("nan"),
                fa_up=poisson_upper(fa) / hours * 24 if hours else float("nan"))


def clip_rates(path, ids, classes, thr):
    """ids: a list file, or several (their union). path: a score file or a list of clip rows already made."""
    files = [ids] if isinstance(ids, (str, pathlib.Path)) else list(ids)
    keep = {l.strip() for f in files for l in open(f) if l.strip()}
    rows = [r for r in (path if isinstance(path, list) else clips([path], None, classes)) if r[0] in keep]
    inc = np.array([s for _, c, s in rows if c != "normal"])
    nor = np.array([s for _, c, s in rows if c == "normal"])
    return dict(caught=int((inc >= thr).sum()), incidents=len(inc), flagged=int((nor >= thr).sum()), normals=len(nor))


def val_curve(sources, max_budget, n_top):
    """(line, worst false alarms per day over the sources) from the highest score down, until the largest
    budget is passed. sources: list of video lists (one per validation footage set)."""
    if sources and isinstance(sources[0], dict):
        sources = [sources]
    s = np.concatenate([np.unique(np.concatenate([v["scores"] for v in src if len(v["scores"])] or [np.zeros(0)]))[::-1][:n_top]
                        for src in sources])
    s = np.unique(s[s > EMPTY])[::-1]                       # highest distinct scores, descending
    curve = []
    for thr in s:
        curve.append((float(thr), max(counts(src, thr)["fa_day"] for src in sources)))
        if curve[-1][1] > max_budget:
            break
    else:
        if len(s) >= n_top:
            print(f"warning: {max_budget}/day not reached within the top {n_top} scores; the lines may be too high")
    top = float(s[0]) + 1e-6 if len(s) else 0.0
    return curve, top


def crowd_levels(scores, crowd, hist_s):
    """{video: level per window}: median people per frame over the windows of the video that start in
    [t0 - hist_s, t0]. scores: {video: record}; crowd: {video: {t0: people per frame}}."""
    out = {}
    for vid, v in scores.items():
        if vid not in crowd:
            sys.exit(f"no crowd counts for {vid}")
        t0 = np.asarray(v["t0"], float)
        c = np.array([crowd[vid].get(round(float(t), 2), np.nan) for t in t0])
        lev = np.zeros(len(t0))
        for i, t in enumerate(t0):
            h = c[(t0 >= t - hist_s) & (t0 <= t)]
            h = h[np.isfinite(h)]
            lev[i] = float(np.median(h)) if len(h) else 0.0
        out[vid] = lev
    return out


def band_footage(videos, bands, b):
    """Copies of assembled videos with the windows of other bands taken out and the hours cut to the share of
    windows (outside "no score" spans) that are in band b."""
    out = []
    for v in videos:
        bd = bands[v["video"]]
        t0, t1 = np.asarray(v["t0"]), np.asarray(v["t1"])
        free = np.array([not any(min(e, y) > max(s, x) for s, e in v["ignore"]) for x, y in zip(t0, t1)], bool)
        frac = float(np.mean(bd[free] == b)) if free.any() else 0.0
        out.append(dict(v, scores=np.where(bd == b, np.asarray(v["scores"], float), NEG), hours=v["hours"] * frac))
        out[-1].pop("_max", None)
    return out


def shifted(scores, bands, lines):
    """{video: record} with every window's score minus its band's line (judged at 0)."""
    return {vid: dict(v, scores=np.asarray(v["scores"], float) - np.asarray(lines)[bands[vid]])
            for vid, v in scores.items()}


def line_for_budget(curve, top, budget):
    """Lowest line from the top down at which every higher line also keeps within the budget."""
    best = top
    for thr, fa_day in curve:
        if fa_day > budget:
            break
        best = thr
    return best


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pipeline", action="append", required=True, help="name=folder")
    ap.add_argument("--labels", nargs="+", required=True, help="ExtrAnom incident CSV(s)")
    ap.add_argument("--val-ids", nargs="+", required=True)
    ap.add_argument("--val-footage", nargs="+", default=["meva0312"],
                    help="NAME[=IGNORE.csv]: normal footage files (NAME.pkl in every pipeline folder) for the lines")
    ap.add_argument("--test-ids", required=True)
    ap.add_argument("--snatch-labels", required=True)
    ap.add_argument("--budgets", nargs="+", type=float, default=[1, 5, 10, 20])
    ap.add_argument("--fixed", nargs="*", default=[], help="name=a,b,c: lines fixed beforehand")
    ap.add_argument("--snatch-val-ids", help="Snatch normal videos that join the validation footage (one id per line)")
    ap.add_argument("--snatch-val-report-only", action="store_true",
                    help="with --snatch-val-ids: take those videos out of the test and report them, but do not set "
                         "the lines on them (to compare with lines set without the street)")
    ap.add_argument("--crowd", nargs="*", default=[], help="crowd_counts.py files: adds a '+crowd' version of "
                    "every pipeline with one line per crowd band")
    ap.add_argument("--crowd-edges", nargs="+", type=float, default=[2.0, 4.0], help="people per frame")
    ap.add_argument("--crowd-history", type=float, default=120.0, help="seconds before a window")
    ap.add_argument("--crowd-min-hours", type=float, default=1.0)
    ap.add_argument("--n-top", type=int, default=1500, help="distinct 12 Mar scores tried as lines")
    ap.add_argument("--max-val-normals", type=int, help="only pipelines flagging at most this many validation "
                    "normal clips at their line may be chosen")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    classes = {v: s[0][2].lower() or "incident" for v, s in read_spans(a.labels).items()}
    pipes = [(n, pathlib.Path(p)) for n, _, p in (x.partition("=") for x in a.pipeline)]
    fixed = {n: [float(x) for x in v.split(",")] for n, _, v in (x.partition("=") for x in a.fixed)}

    srcs = [(n, ig or None) for n, _, ig in (x.partition("=") for x in a.val_footage)]
    names = {"meva0312": "MEVA 12 Mar", "iitb": "IITB-Corridor", "snatch_val": "Snatch street, validation half"}
    sval = {l.strip() for l in open(a.snatch_val_ids) if l.strip()} if a.snatch_val_ids else set()
    if sval:
        srcs.append(("snatch_val", None))
    crowd = {}
    for f in a.crowd:
        crowd.update(pickle.load(open(f, "rb")))
    ignores = {n: ig for n, ig in srcs}

    def sets(raw):
        """raw {part: scores} -> validation footage sets (in srcs order), MEVA 13 Mar, Snatch test."""
        vals = [footage(raw[n], None, ignores[n]) for n, _ in srcs if n != "snatch_val"]
        m13, sn = footage(raw["meva"]), footage(raw["snatch"], a.snatch_labels)
        if sval:
            if any(v["incidents"] for v in sn if v["video"] in sval):
                sys.exit("--snatch-val-ids lists a theft clip: only normal videos may join validation")
            vals.append([v for v in sn if v["video"] in sval])
            sn = [v for v in sn if v["video"] not in sval]
        return vals, m13, sn

    def row(name, label, budget, thr, raw, vals, m13, sn, n_line, extra=None):
        vs = [counts(v, thr) for v in vals]
        vx = clip_rates(clips_of(raw["val_scores"]), a.val_ids, classes, thr)
        tx = clip_rates(clips_of(raw["test_scores"]), a.test_ids, classes, thr)
        t13, tsn = counts(m13, thr), counts(sn, thr)
        both_h = t13["hours"] + tsn["hours"]
        return dict(pipeline=name, point=label, budget=budget, line=thr, val12=vs[0], val_sets=vs, val_ex=vx,
                    test_ex=tx, test_meva=t13, test_snatch=tsn, line_fa=sum(v["fa"] for v in vs[:n_line]),
                    test_fa_day=(t13["fa"] + tsn["fa"]) / both_h * 24 if both_h else float("nan"),
                    test_fa_up=poisson_upper(t13["fa"] + tsn["fa"]) / both_h * 24 if both_h else float("nan"),
                    **(extra or {}))

    def clips_of(scores):
        return [(vid, classes.get(vid, "normal"), float(np.nanmax(np.asarray(v["scores"], float))))
                for vid, v in scores.items() if np.isfinite(np.asarray(v["scores"], float)).any()]

    parts = [n for n, _ in srcs if n != "snatch_val"] + ["meva", "snatch", "val_scores", "test_scores"]
    rows, curves = [], []
    for name, d in pipes:
        raw = {p: load_scores([d / f"{p}.pkl"]) for p in parts}
        vals, m13, sn = sets(raw)
        points = [(f"budget {b:g}", b, None) for b in a.budgets] + [(f"line {t:g}", None, t) for t in fixed.get(name, [])]
        n_line = len(vals) - 1 if (sval and a.snatch_val_report_only) else len(vals)
        line_sets = vals[:n_line]
        curve, top = val_curve(line_sets, max(a.budgets), a.n_top)
        curves += [dict(pipeline=name, line=t, fa_day_worst=f) for t, f in curve]
        single = {}
        for label, budget, thr in points:
            if thr is None:
                thr = line_for_budget(curve, top, budget)
                single[budget] = thr
            rows.append(row(name, label, budget, thr, raw, vals, m13, sn, n_line))
        if not crowd:
            continue
        # the crowd version: one line per band, set on that band's validation footage
        lev = {p: crowd_levels(raw[p], crowd, a.crowd_history) for p in parts}
        bands = {p: {vid: np.searchsorted(a.crowd_edges, l, side="right") for vid, l in lev[p].items()} for p in parts}
        vb = {}                                   # video -> bands, validation footage (Snatch street from "snatch")
        for p in parts:
            vb.update(bands[p])
        nb = len(a.crowd_edges) + 1
        per_band = []
        for b in range(nb):
            bs = [band_footage(v, vb, b) for v in line_sets]
            pooled = [x for s in bs for x in s]
            hrs = [sum(x["hours"] for x in s) for s in bs]
            srcs_b = [pooled] + [s for s, h in zip(bs, hrs) if h >= a.crowd_min_hours]
            ph = sum(hrs)
            cb = val_curve(srcs_b, max(a.budgets), a.n_top) if ph >= 0.05 else None
            per_band.append((cb, ph, hrs))
        for budget in a.budgets:
            lines = [line_for_budget(cb[0], cb[1], budget) if cb else single[budget] for cb, _, _ in per_band]
            sraw = {p: shifted(raw[p], bands[p], lines) for p in parts}
            svals, sm13, ssn = sets(sraw)
            rows.append(row(f"{name}+crowd", f"budget {budget:g}", budget, 0.0, sraw, svals, sm13, ssn, n_line,
                            dict(band_lines=lines, band_hours=[ph for _, ph, _ in per_band],
                                 band_set_hours=[h for _, _, h in per_band])))
    chosen = {}
    for r in rows:
        r["eligible"] = a.max_val_normals is None or r["val_ex"]["flagged"] <= a.max_val_normals
    for b in a.budgets:
        cand = [r for r in rows if r["budget"] == b and r["eligible"]] or [r for r in rows if r["budget"] == b]
        order = {n: i for i, n in enumerate(dict.fromkeys(r["pipeline"] for r in rows))}
        chosen[b] = max(cand, key=lambda r: (r["val_ex"]["caught"], -r["line_fa"],
                                             -order[r["pipeline"]]))

    hs = [(names.get(n, n), rows[0]["val_sets"][k]["hours"]) for k, (n, _) in enumerate(srcs)]
    where = " and ".join(f"{n} ({h:.1f} h: 0 false alarms bounds the rate below {3.0 * 24 / h:.1f} per camera-day)"
                         for n, h in hs if h)
    head = " | ".join(f"{n} false alarms (per day, upper 95%)" for n, _ in hs)
    text = [f"**Recall at a false-alarm budget** (one line for all cameras, set on normal validation footage: "
            f"{where}{'; every set must stay within the budget' if len(hs) > 1 else ''}"
            f"{'; the Snatch street half is only reported, the lines are not set on it' if sval and a.snatch_val_report_only else ''}"
            "). Validation picks the "
            "pipeline per budget; test is only reported.", "",
            f"| pipeline | point | line | {head} | ExtrAnom val caught | val normals flagged | "
            "ExtrAnom test caught | test normals flagged | "
            f"MEVA 13 Mar + Snatch{' test half' if sval else ''} false alarms per day (upper 95%) | "
            "Snatch thefts caught |", "|---" * (9 + len(hs)) + "|"]
    for r in rows:
        x, t = r["val_ex"], r["test_ex"]
        mark = " **(chosen)**" if r["budget"] is not None and chosen[r["budget"]] is r else ""
        vcells = " | ".join(f"{v['fa']} ({v['fa_day']:.1f}, {v['fa_up']:.1f})" for v in r["val_sets"])
        lc = "/".join(f"{x:.3f}" for x in r["band_lines"]) if "band_lines" in r else f"{r['line']:.3f}"
        text.append(f"| {r['pipeline']}{mark} | {r['point']} | {lc} | {vcells} | "
                    f"{x['caught']}/{x['incidents']} | {x['flagged']}/{x['normals']} | "
                    f"{t['caught']}/{t['incidents']} | {t['flagged']}/{t['normals']} | {r['test_fa_day']:.1f} "
                    f"({r['test_fa_up']:.1f}) | {r['test_snatch']['caught']}/{r['test_snatch']['incidents']} |")
    text += ["", "Chosen on validation, per budget: " + "; ".join(f"{b:g}/day: {chosen[b]['pipeline']}" for b in a.budgets)
             + (f" (only pipelines flagging at most {a.max_val_normals} validation normal clips may be chosen)"
                if a.max_val_normals is not None else "")]
    if crowd:
        r0 = next(r for r in rows if "band_hours" in r)
        e = a.crowd_edges
        names_b = [f"< {e[0]:g}"] + [f"{x:g}-{y:g}" for x, y in zip(e, e[1:])] + [f">= {e[-1]:g}"]
        text += ["", f"Crowd bands (people per frame, median over the {a.crowd_history:g} s before a window): " + "; ".join(
            f"{nm}: {h:.1f} h of validation footage (" + ", ".join(f"{h2:.1f}" for h2 in hs) + ")"
            for nm, h, hs in zip(names_b, r0["band_hours"], r0["band_set_hours"])) +
            ". '+crowd' lines are listed per band (quiet/.../busy)."]
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "curve.md").write_text("\n".join(text) + "\n")
    (out / "curve.json").write_text(json.dumps(dict(rows=rows, chosen={str(k): v["pipeline"] for k, v in chosen.items()}),
                                               indent=1, default=float))
    with open(out / "val_curve.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["pipeline", "line", "fa_day_worst"])
        w.writeheader()
        w.writerows(curves)
    print("\n".join(text))


if __name__ == "__main__":
    main()
