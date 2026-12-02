"""Turn the per-question VLM score files of scripts/vlm_check.py into one score per window (a 'recipe').

Recipes (DIR = one vlm_check output folder, i.e. one model on one footage set):
  <view>_<plan>/<question>      one question on one view x plan, e.g. full_std/combined (= Review 4)
  <view>_<plan>/max_specific    the highest P(yes) of the five behaviour-specific questions
  <view>_<plan>/max_all         the highest of all six
  <view>/matched                each behaviour asked on the clip that suits it: snatching, contact and chasing
                                on <view>_fast (4 frames/s), following on <view>_long (16 s), surrounding and
                                combined on <view>_std; the highest of the six
Windows are matched on (video, start time); a window counts as checked if any of its parts was checked.

  python scripts/vlm_mix.py --dir $V2/stageA/q7b/meva0312 --recipe crop/matched --out x.pkl
"""
import argparse
import pathlib
import pickle
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from warning_signs.evaluation import save_scores  # noqa: E402

SPECIFIC = ["following", "contact", "surrounding", "snatching", "chasing"]
MATCHED = {"snatching": "fast", "contact": "fast", "chasing": "fast", "following": "long",
           "surrounding": "std", "combined": "std"}
FRAMES = {"std": 8, "fast": 16, "long": 16}


def parts(recipe):
    """[(variant folder, question)] that a recipe reads."""
    head, _, tail = recipe.partition("/")
    if tail == "matched":
        return [(f"{head}_{p}", q) for q, p in MATCHED.items()]
    if tail == "max_specific":
        return [(head, q) for q in SPECIFIC]
    if tail == "max_all":
        return [(head, q) for q in SPECIFIC + ["combined"]]
    return [(head, tail)]


def frames_of(recipe):
    """Frames the recipe shows the model per window (its cost relative to std = 8)."""
    return sum(FRAMES[v.rsplit("_", 1)[1]] for v in {v for v, _ in parts(recipe)})


def available(d, recipe):
    return all((pathlib.Path(d) / v / f"{q}.pkl").exists() for v, q in parts(recipe))


def mix(d, recipe):
    """Score files of the recipe's parts -> one list of videos (shared score format), NaN = not checked."""
    base, keyed = None, []
    for v, q in parts(recipe):
        vids = pickle.load(open(pathlib.Path(d) / v / f"{q}.pkl", "rb"))
        keyed.append({x["video"]: {round(float(t), 2): float(s) for t, s in zip(x["t0"], x["scores"])} for x in vids})
        if base is None:
            base = vids
    out = []
    for x in base:
        vals = np.array([[k.get(x["video"], {}).get(round(float(t), 2), np.nan) for k in keyed] for t in x["t0"]])
        with np.errstate(all="ignore"):
            s = np.where(np.isfinite(vals).any(1), np.nanmax(np.where(np.isfinite(vals), vals, -np.inf), 1), np.nan) \
                if len(vals) else np.zeros(0)
        out.append(dict(video=x["video"], t0=x["t0"], t1=x["t1"], scores=s))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir")
    ap.add_argument("--recipe", required=True)
    ap.add_argument("--out")
    ap.add_argument("--variants-of", action="store_true", help="print the view:plan list the recipe needs")
    ap.add_argument("--questions-of", action="store_true", help="print the questions the recipe needs")
    a = ap.parse_args()
    if a.variants_of:
        print(" ".join(sorted({v.replace("_", ":", 1) for v, _ in parts(a.recipe)})))
        return
    if a.questions_of:
        print(" ".join(sorted({q for _, q in parts(a.recipe)})))
        return
    out = mix(a.dir, a.recipe)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    save_scores(a.out, out)
    n = sum(int(np.isfinite(v["scores"]).sum()) for v in out)
    print(f"{a.recipe}: {len(out)} videos, {n} windows checked -> {a.out}")


if __name__ == "__main__":
    main()
