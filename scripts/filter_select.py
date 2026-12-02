"""Choose a false-alarm filter on validation footage only (14 Nov; rule fixed before any result).

Each candidate folder holds val_scores.pkl (ExtrAnom validation clips) and cams12/per_camera.json
(calibrate_cameras.py on MEVA 2018-03-12, a day in no test). For each candidate:
  - ExtrAnom validation: clip score = highest window score; the line flags 10% of the validation normal
    clips (raised to --floor if given); incidents caught at that line; clip AUC;
  - MEVA 12 Mar: false alarms per camera-day with each camera's own line.
Rule: among candidates that catch at least (reference's caught - --max-lost) validation incidents, take the
one with the fewest 12 Mar false alarms per camera-day; ties go to the higher validation AUC, then to the
earlier (simpler) candidate in the --candidates order.

  python scripts/filter_select.py --root $FL/cand --candidates max4+none max4+persist ... \
      --reference max4+none --labels $L/extranom_incidents.csv --val-ids $L/extranom_val.txt --out $FL/select1
"""
import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from eval_clips import clips, quantile_line  # noqa: E402
from warning_signs.evaluation import read_spans  # noqa: E402
from warning_signs.metrics import roc_auc  # noqa: E402


def val_metrics(path, val_ids, classes, fpr, floor):
    rows = clips([path], val_ids, classes)
    normal = np.array([s for _, c, s in rows if c == "normal"])
    inc = np.array([s for _, c, s in rows if c != "normal"])
    line = quantile_line(normal, fpr)
    if floor is not None:
        line = max(line, floor)
    auc = roc_auc(np.r_[np.ones(len(inc)), np.zeros(len(normal))], np.r_[inc, normal])
    return dict(val_auc=float(auc), caught=int((inc >= line).sum()), incidents=len(inc),
                normals_flagged=int((normal >= line).sum()), normals=len(normal), line=float(line))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", required=True)
    ap.add_argument("--candidates", nargs="+", required=True, help="folder names under --root, simplest first")
    ap.add_argument("--reference", required=True, help="candidate whose caught count sets the bar")
    ap.add_argument("--labels", nargs="+", required=True)
    ap.add_argument("--val-ids", required=True)
    ap.add_argument("--fpr", type=float, default=0.10)
    ap.add_argument("--max-lost", type=int, default=2)
    ap.add_argument("--floors", nargs="*", default=[], help="name=value: the line floor of that candidate")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    root = pathlib.Path(a.root)
    floors = {k: float(v) for k, _, v in (f.partition("=") for f in a.floors)}
    classes = {v: s[0][2].lower() or "incident" for v, s in read_spans(a.labels).items()}
    rows = []
    for i, name in enumerate(a.candidates):
        d = root / name
        cam = d / "cams12" / "per_camera.json"
        if not (d / "val_scores.pkl").exists() or not cam.exists():
            print(f"{name}: missing {'val_scores.pkl' if not (d / 'val_scores.pkl').exists() else cam}; left out")
            continue
        m = val_metrics(d / "val_scores.pkl", a.val_ids, classes, a.fpr, floors.get(name))
        pc = json.load(open(cam))["per_camera"]
        rows.append(dict(name=name, order=i, **m, fa12=int(pc["false_alarms"]), hours12=float(pc["hours"]),
                         fa12_day=float(pc["fa_per_day"]), fa12_up=float(pc["fa_upper95"])))
    ref = next((r for r in rows if r["name"] == a.reference), None)
    if ref is None:
        sys.exit(f"the reference {a.reference} has no results")
    bar = ref["caught"] - a.max_lost
    ok = [r for r in rows if r["caught"] >= bar]
    best = min(ok, key=lambda r: (r["fa12_day"], -r["val_auc"], r["order"]))
    text = [f"**Filter choice on validation only** (ExtrAnom validation: {ref['incidents']} incidents, "
            f"{ref['normals']} normal clips, line flags {a.fpr:.0%} of the normal clips; MEVA 12 Mar, each "
            f"camera its own line). Bar: at least {bar} incidents caught (reference {a.reference}: "
            f"{ref['caught']}, minus {a.max_lost}).", "",
            "| candidate | val clip AUC | val caught | val normals flagged | 12 Mar false alarms | hours | "
            "per camera-day | upper 95% | eligible |", "|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (r["fa12_day"], -r["val_auc"], r["order"])):
        mark = "**chosen**" if r is best else ("yes" if r["caught"] >= bar else "no")
        text.append(f"| {r['name']} | {r['val_auc']:.3f} | {r['caught']}/{r['incidents']} | "
                    f"{r['normals_flagged']}/{r['normals']} | {r['fa12']} | {r['hours12']:.1f} | "
                    f"{r['fa12_day']:.1f} | {r['fa12_up']:.1f} | {mark} |")
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "selection.md").write_text("\n".join(text) + "\n")
    (out / "selection.json").write_text(json.dumps(dict(chosen=best["name"], bar=bar, rows=rows), indent=1))
    (out / "chosen.txt").write_text(best["name"] + "\n")
    print("\n".join(text))
    print(f"chosen: {best['name']}")


if __name__ == "__main__":
    main()
