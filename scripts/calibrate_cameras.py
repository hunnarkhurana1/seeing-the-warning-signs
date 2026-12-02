"""Per-camera thresholds: set each camera's alarm line on its own earlier normal footage, then count
false alarms (and incidents caught) on its later footage.

Why (12 Nov): a threshold chosen on CHAD validation gave 94-236 false alarms per camera-day on MEVA and
Snatch, because each camera shifts the score scale. A deployed camera would first record some ordinary
footage; this script plays that out.

For each camera (the --group pattern on the video id; MEVA ids hold the camera, e.g. ...school.G299...):
  - its videos with no incident, in id order (MEVA ids start with the date and time), are split in two:
    the first half sets the line, the second half is evaluation footage;
  - the line is the lowest one that raises no alarm at all on the camera's calibration half
    (--margin raises it a little more);
  - videos with an incident (Snatch theft clips) are only ever evaluated, with their group's line.
Videos whose id matches no --group pattern form one group, "other".
For comparison, --fixed THR applies one threshold (e.g. the CHAD-validation one) to the same evaluation footage.

  python scripts/calibrate_cameras.py --scores $T/meva_1280.pkl $T/snatch_1280.pkl \
      --group "\\.(G[0-9]+)\\." "^(snatch)_" --labels $L/snatch_incidents.csv --fixed 7.0 --out $OUT
"""
import argparse
import json
import pathlib
import re
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import assemble, load_scores, poisson_upper, read_spans, video_counts  # noqa: E402


def group_of(vid, patterns):
    for p in patterns:
        m = re.search(p, vid)
        if m:
            return m.group(1) if m.groups() else m.group(0)
    return "other"


def totals(videos, thr):
    t = np.zeros(5)
    for v in videos:
        t += video_counts(v, thr)[0]
    caught, n, fa, alerts, hours = t
    return dict(caught=int(caught), incidents=int(n), false_alarms=int(fa), hours=float(hours),
                fa_per_day=fa / hours * 24 if hours else float("nan"),
                fa_upper95=poisson_upper(fa) / hours * 24 if hours else float("nan"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scores", nargs="+", required=True)
    ap.add_argument("--group", nargs="+", default=[r"\.(G[0-9]+)\."], help="regex per source; group 1 = camera")
    ap.add_argument("--labels", nargs="*", default=[], help="incident CSV(s)")
    ap.add_argument("--fixed", type=float, help="one threshold for every camera, for comparison")
    ap.add_argument("--margin", type=float, default=0.0, help="added to each camera's line")
    ap.add_argument("--floor", type=float, help="no camera's line goes below this (e.g. 0.5 = the verifier's "
                    "P(yes) for a gated cascade, so a camera whose calibration half had no flagged window "
                    "does not alarm on every flagged window)")
    ap.add_argument("--name", default="model")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    videos = assemble(load_scores(a.scores), read_spans(a.labels))
    groups = {}
    for v in videos:
        groups.setdefault(group_of(v["video"], a.group), []).append(v)
    cal_all, ev_fixed, ev_cam, rows = [], [], [], []
    for g, vs in sorted(groups.items()):
        normal = sorted((v for v in vs if not v["incidents"]), key=lambda v: v["video"])
        cal, ev = normal[:len(normal) // 2], normal[len(normal) // 2:] + [v for v in vs if v["incidents"]]
        if not cal or not ev:
            print(f"{g}: {len(normal)} normal videos, too few to split; left out")
            continue
        top = max((float(np.max(v["scores"])) for v in cal if len(v["scores"])), default=-10.0)
        thr = top + 1e-6 + a.margin
        if a.floor is not None:
            thr = max(thr, a.floor)
        r = totals(ev, thr)
        rows.append(dict(camera=g, threshold=thr, cal_hours=sum(v["hours"] for v in cal), **r))
        cal_all += cal
        ev_cam.append((ev, thr))
        ev_fixed += ev
    if not rows:
        sys.exit("no camera had footage to split")

    pooled = np.zeros(5)
    for ev, thr in ev_cam:
        for v in ev:
            pooled += video_counts(v, thr)[0]
    caught, n, fa, _, hours = pooled
    per_cam = dict(caught=int(caught), incidents=int(n), false_alarms=int(fa), hours=float(hours),
                   fa_per_day=fa / hours * 24, fa_upper95=poisson_upper(fa) / hours * 24)
    fixed = totals(ev_fixed, a.fixed) if a.fixed is not None else None

    def line(label, r):
        rec = f"{r['caught']}/{r['incidents']} caught" if r["incidents"] else "no incidents in this footage"
        return (f"| {label} | {r['hours']:.1f} | {r['false_alarms']} | {r['fa_per_day']:.1f} | "
                f"{r['fa_upper95']:.1f} | {rec} |")

    cal_h = sum(v["hours"] for v in cal_all)
    text = [f"**{a.name}: per-camera thresholds** ({len(rows)} cameras; each line set on the first half of "
            f"that camera's normal footage, {cal_h:.1f} h in all; evaluated on the rest)", "",
            "| threshold | evaluation hours | false alarms | per camera-day | upper 95% | incidents |",
            "|---|---|---|---|---|---|"]
    if fixed:
        text.append(line(f"one threshold for all ({a.fixed:.3g})", fixed))
    text.append(line("each camera its own", per_cam))
    text += ["", "| camera | its line | calibration h | evaluation h | false alarms | caught |", "|---|---|---|---|---|---|"]
    for r in rows:
        text.append(f"| {r['camera']} | {r['threshold']:.2f} | {r['cal_hours']:.2f} | {r['hours']:.2f} | "
                    f"{r['false_alarms']} | {r['caught']}/{r['incidents']} |")
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "per_camera.md").write_text("\n".join(text) + "\n")
    (out / "per_camera.json").write_text(json.dumps(dict(per_camera=per_cam, fixed=fixed, cameras=rows), indent=1))
    print("\n".join(text))


if __name__ == "__main__":
    main()
