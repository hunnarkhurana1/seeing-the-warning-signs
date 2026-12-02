"""Results on long footage from one camera with labelled incident times, on which nothing was trained, chosen or
tuned (26 Nov; hpc/unseen.sh with SET=behave: BEHAVE, 49 minutes in 8 files, acted fights and chases).

Every row is one system (a pipeline's score file) at the alarm line that hpc/vlm2.sh's curve gave it on OUR
validation data for the budget (one line per street fold), as in scripts/unseen_table.py. Unlike that table,
the time of every alarm is checked:
  event caught   a window at or above the line lies on the event: it overlaps the time from --pre s before the
                 event's start to --post s after its end by at least 1 s or half the event (the tolerances of
                 metrics.event_metrics)
  false alarm    an alert (windows at or above the line; alerts less than 30 s apart are one, as an operator
                 would see them) that lies on no event, counted only in the labelled part of the footage
Labelled incidents less than --join s apart are one event (a chase that runs straight into a fight). Behaviours
in --leave-out (following) are neither events nor false alarms. The footage counts as labelled from a video's
first label to its last (incidents and look-alikes together); alerts that touch the rest are listed but not
judged (BEHAVE has visible fights its markup does not cover). A look-alike span (approach, meet, split, walking
together, ...) is flagged when a false alarm overlaps it.

  python scripts/unseen_timed.py --row "new (read2_g8)|read2_g8|A|PIPE/behave.pkl" --row ... \
      --curve A=foldA/curve.json --curve B=foldB/curve.json --budget 30 --incidents $L/behave_incidents.csv \
      --lookalikes $L/behave_lookalikes.csv --leave-out following --out summary.md
"""
import argparse
import csv
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from warning_signs.evaluation import load_scores, poisson_upper  # noqa: E402
from warning_signs.metrics import alerts_from_scores  # noqa: E402


def spans(path):
    out = {}
    if path:
        for r in csv.DictReader(open(path)):
            out.setdefault(r["video"], []).append((float(r["start_s"]), float(r["end_s"]), r["behaviour"]))
    return out


def join_events(rows, gap):
    """Incidents less than `gap` seconds apart become one event; its label lists the behaviours in order."""
    out = []
    for s, e, lab in sorted(rows):
        if out and s - out[-1][1] <= gap:
            labs = out[-1][2] if lab in out[-1][2] else out[-1][2] + [lab]
            out[-1] = (out[-1][0], max(out[-1][1], e), labs)
        else:
            out.append((s, e, [lab]))
    return [(s, e, " + ".join(labs)) for s, e, labs in out]


def overlap(a, b):
    return max(0.0, min(a[1], b[1]) - max(a[0], b[0]))


def lies_on(span, ev, pre, post):
    ov = overlap(span, (ev[0] - pre, ev[1] + post))
    return ov > 0 and ov >= min(1.0, 0.5 * (ev[1] - ev[0]))


def judge(sc, line, inc, look, leave, a):
    """One system at one line -> counts, the events with their best score, and every alert that is not on an event."""
    events, false, unjudged, hours, look_n, look_hit = [], [], [], 0.0, {}, {}
    for vid in sorted(sc):
        t0, t1 = np.asarray(sc[vid]["t0"], float), np.asarray(sc[vid]["t1"], float)
        s = np.nan_to_num(np.asarray(sc[vid]["scores"], float), nan=-1.0)
        mine = [r for r in inc.get(vid, []) if r[2] not in leave]
        left = [r for r in inc.get(vid, []) if r[2] in leave]
        labelled = inc.get(vid, []) + look.get(vid, [])
        region = (min(r[0] for r in labelled), max(r[1] for r in labelled)) if labelled else None
        if a.normal_whole:                 # UCF-Crime's official test set: a normal video is labelled from start to end;
            region = None if inc.get(vid) else (0.0, float(t1.max()) if len(t1) else 0.0)   # incident videos: events only
        if region:
            hours += (region[1] - region[0] - sum(overlap(r, region) for r in left)) / 3600
        evs = join_events(mine, a.join)
        for ev in evs:
            on = np.array([lies_on((x, y), ev, a.pre, a.post) for x, y in zip(t0, t1)], bool)
            best = float(s[on].max()) if on.any() else -1.0
            events.append(dict(video=vid, start=round(ev[0], 1), end=round(ev[1], 1), behaviour=ev[2],
                               best=round(best, 3), caught=bool(best >= line)))
        mine_false = []
        for al in alerts_from_scores(t0, t1, s, line):
            if any(lies_on(al, ev, a.pre, a.post) for ev in evs):
                continue
            top = float(s[(t1 > al[0]) & (t0 < al[1])].max())
            rec = dict(video=vid, start=round(al[0], 1), end=round(al[1], 1), top=round(top, 3))
            if any(overlap(al, (r[0] - a.pre, r[1] + a.post)) > 0 for r in left):
                unjudged.append(dict(rec, why="on a left-out behaviour (" + ", ".join(sorted({r[2] for r in left})) + ")"))
            elif region is None or al[0] < region[0] or al[1] > region[1]:
                unjudged.append(dict(rec, why="in an incident video, away from its labelled incident" if a.normal_whole
                                     else "outside the labelled footage"))
            else:
                rec["during"] = sorted({r[2] for r in look.get(vid, []) if overlap(al, r) > 0})
                mine_false.append(rec)
        false += mine_false
        for r in look.get(vid, []):
            look_n[r[2]] = look_n.get(r[2], 0) + 1
            look_hit[r[2]] = look_hit.get(r[2], 0) + int(any(overlap((f["start"], f["end"]), r) > 0 for f in mine_false))
    return dict(events=events, false=false, unjudged=unjudged, hours=hours,
                lookalikes={k: [look_hit[k], look_n[k]] for k in sorted(look_n)})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--row", action="append", required=True, help="label|pipeline name in the curve|fold|score file")
    ap.add_argument("--curve", action="append", required=True, help="FOLD=curve.json")
    ap.add_argument("--budget", type=float, default=30.0)
    ap.add_argument("--incidents", required=True, help="CSV: video,start_s,end_s,behaviour")
    ap.add_argument("--lookalikes", help="CSV of look-alike spans (same columns)")
    ap.add_argument("--leave-out", nargs="*", default=["following"])
    ap.add_argument("--join", type=float, default=5.0)
    ap.add_argument("--pre", type=float, default=2.0)
    ap.add_argument("--post", type=float, default=10.0)
    ap.add_argument("--normal-whole", action="store_true", help="every video without an incident is normal from start to "
                    "end (false alarms are counted there); in incident videos only the events are judged")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    curves = {n: json.load(open(p)) for n, _, p in (x.partition("=") for x in a.curve)}
    inc, look, leave = spans(a.incidents), spans(a.lookalikes), set(a.leave_out)
    rows = []
    for spec in a.row:
        label, pipe, fold, path = spec.split("|")
        line = next((r["line"] for r in curves[fold]["rows"] if r["pipeline"] == pipe and r["budget"] == a.budget), None)
        if line is None:
            print(f"no line for {pipe} at {a.budget:g} per day in fold {fold}: row left out")
            continue
        sc = load_scores([path])
        sc = {v: r for v, r in sc.items() if len(r["scores"])}
        j = judge(sc, line, inc, look, leave, a)
        total = sum(float(np.max(r["t1"])) for r in sc.values()) / 3600
        rows.append(dict(label=label, pipeline=pipe, fold=fold, line=line, videos=len(sc), hours_all=total, **j))
    if not rows:
        sys.exit("no rows")
    kinds = sorted({e["behaviour"] for e in rows[0]["events"]})
    n_look = sum(n for _, n in rows[0]["lookalikes"].values())
    text = [f"**Long footage from one camera, alarm times checked** (lines set on our validation data for {a.budget:g} "
            "false alarms per camera-day; nothing set on this footage). An event is caught when a window at or above "
            f"the line lies on it ({a.pre:g} s before to {a.post:g} s after). "
            + (f"False alarms are counted on the normal videos only: {rows[0]['hours'] * 60:.1f} of {rows[0]['hours_all'] * 60:.1f} "
               "minutes." if a.normal_whole else
               f"False alarms are counted in the labelled part of the footage only: {rows[0]['hours'] * 60:.1f} of "
               f"{rows[0]['hours_all'] * 60:.1f} minutes."), "",
            "| system | fold | line | events caught | " + " | ".join(kinds) + " | events sent to the checker | "
            "false alarms in the labelled footage | look-alike spans flagged | alerts not judged |",
            "|---" * (8 + len(kinds)) + "|"]
    for r in rows:
        ev, fa, h = r["events"], len(r["false"]), r["hours"]
        per = " | ".join(f"{sum(e['caught'] for e in ev if e['behaviour'] == k)}/{sum(e['behaviour'] == k for e in ev)}"
                         for k in kinds)
        rate = (f"{fa} in {h * 60:.0f} min = {fa / h:.1f} per hour ({fa / h * 24:.0f} per camera-day; 95% upper bound "
                f"{poisson_upper(fa) / h * 24:.0f})") if h else f"{fa}"
        text.append(f"| {r['label']} | {r['fold']} | {r['line']:.3f} | {sum(e['caught'] for e in ev)}/{len(ev)} | {per} | "
                    f"{sum(e['best'] >= 0 for e in ev)}/{len(ev)} | {rate} | "
                    f"{sum(k for k, _ in r['lookalikes'].values())}/{n_look} | {len(r['unjudged'])} |")
    text += ["", "**Every event** (highest score of a window on the event; -1 = no window was sent to the checker, "
             "0 = the quick look said no, so there was no second look):", "",
             "| video | seconds | behaviour | " + " | ".join(f"{r['label']}, fold {r['fold']} (line {r['line']:.2f})" for r in rows) + " |",
             "|---" * (3 + len(rows)) + "|"]
    for i, e in enumerate(rows[0]["events"]):
        cells = " | ".join(f"{r['events'][i]['best']:.2f} {'caught' if r['events'][i]['caught'] else 'missed'}" for r in rows)
        text.append(f"| {e['video']} | {e['start']:g}-{e['end']:g} | {e['behaviour']} | {cells} |")
    for r in rows:
        text += ["", f"**{r['label']}, fold {r['fold']}: alerts that are not on an event**"]
        if not r["false"] and not r["unjudged"]:
            text.append("None.")
        for f in r["false"]:
            text.append(f"- false alarm: {f['video']} {f['start']:g}-{f['end']:g} s, highest score {f['top']:.2f}"
                        + (f" (labelled: {', '.join(f['during'])})" if f["during"] else " (no label at that time)"))
        for f in r["unjudged"]:
            text.append(f"- not judged, {f['why']}: {f['video']} {f['start']:g}-{f['end']:g} s, highest score {f['top']:.2f}")
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n")
    out.with_suffix(".json").write_text(json.dumps(rows, indent=1, default=float))
    print("\n".join(text))


if __name__ == "__main__":
    main()
