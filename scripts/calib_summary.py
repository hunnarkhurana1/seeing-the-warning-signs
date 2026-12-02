"""One table from the calibration runs of 12 Nov (hpc/review3.sh calib-run): per model, on the ExtrAnom test
clips (lines set on normal clips outside the test set), on MEVA + Snatch (each camera's own line), and the
CHAD test numbers of the averaged runs.

  python scripts/calib_summary.py $R/calib > $R/calib/summary.md
"""
import json
import pathlib
import sys

root = pathlib.Path(sys.argv[1])


def pick(d, start):
    return next((v for k, v in d.items() if k.startswith(start)), float("nan"))


print("**ExtrAnom test clips** (100 incident clips, 59 normal). AUC needs no line. 'Caught' uses a line set so that "
      "10% of normal clips outside the test set are flagged (CHAD-trained: 235 such clips; ExtrAnom-trained: its 29 "
      "validation normal clips); 'normal flagged' is what that line does to the 59 test normal clips.\n")
print("| model | clip AUC, any incident | harassment AUC | crowded AUC | isolated AUC | caught at the line | "
      "harassment caught | normal flagged |")
print("|---|---|---|---|---|---|---|---|")
for f in sorted(root.glob("extranom/*/clips.json")):
    j = json.load(open(f))
    a = j["all"]
    any_, har, nrm = a.get("any incident", {}), a.get("harassment", {}), a.get("normal flagged", {})
    lab = next((k for k in any_ if k.startswith("10%")), None)
    iso = j.get("iso", {}).get("any incident", {}).get("auc", float("nan"))
    crd = j.get("crowd", {}).get("any incident", {}).get("auc", float("nan"))
    cell = lambda d: f"{d[lab]:.2f}" if lab and lab in d else "-"
    print(f"| {f.parent.name} | {any_.get('auc', float('nan')):.3f} | {har.get('auc', float('nan')):.3f} | {crd:.3f} | "
          f"{iso:.3f} | {cell(any_)} | {cell(har)} | {cell(nrm)} |")

print("\n**MEVA + Snatch normal footage, and Snatch's 36 thefts**: one CHAD-validation line for every camera, against "
      "each camera's own line (set on the first half of its normal footage, evaluated on the second half).\n")
print("| model | evaluation hours | false alarms/day, one line | thefts caught, one line | false alarms/day, own line "
      "(upper 95%) | thefts caught, own line |")
print("|---|---|---|---|---|---|")
for f in sorted(root.glob("cameras/*/per_camera.json")):
    j = json.load(open(f))
    p, x = j["per_camera"], j.get("fixed") or {}
    print(f"| {f.parent.name} | {p['hours']:.1f} | {x.get('fa_per_day', float('nan')):.1f} | "
          f"{x.get('caught', '-')}/{x.get('incidents', '-')} | {p['fa_per_day']:.1f} ({p['fa_upper95']:.1f}) | "
          f"{p['caught']}/{p['incidents']} |")

print("\n**CHAD test, three runs averaged** (74 incidents in 4.03 h; line from CHAD validation)\n")
print("| model | window AUC | window AP | caught | false alarms in 4 h |")
print("|---|---|---|---|---|")
for f in sorted(root.glob("enc_eval/*/summary.json")):
    r = json.load(open(f))
    b = next((x for x in r["budgets"] if x["budget"] == 1.0 and x.get("threshold") is not None), {})
    print(f"| {f.parent.name} | {r['window_auc']:.3f} | {r['window_ap']:.3f} | {b.get('caught', '-')}/{r['incidents']} | "
          f"{b.get('false_alarms', '-')} |")
