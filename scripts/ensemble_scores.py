"""Average the scores of several training runs (seeds) of one model into one score file.

Each run invents its own score scale (12 Nov: the CHAD-validation threshold was 7.0, 9.28 and 7.14 for three
seeds of the same model), so scores are first put on a common scale: for each run, subtract the mean and
divide by the standard deviation of that run's own reference scores (by default its CHAD validation scores,
which no test set touches). Windows with no pair of people get -10 from every model; they are left out of
the statistics and stay at the bottom after averaging.

  python scripts/ensemble_scores.py --runs $R/enc/stgcn_pretrained_seed{0,1,2} --ref val_scores.pkl \
      --scores "$R/transfer/{name}/extranom_1280.pkl" --out $R/ens/stgcn_pretrained/extranom_1280.pkl

--scores is a path with {run} (the run folder) or {name} (its last part, e.g. stgcn_pretrained_seed0).
"""
import argparse
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import load_scores, save_scores  # noqa: E402

EMPTY = -10.0 + 1e-6          # window_scores() gives -10 to windows without any pair


def stats(scores):
    s = np.concatenate([np.asarray(v["scores"], float) for v in scores.values() if len(v["scores"])])
    s = s[s > EMPTY]
    return float(s.mean()), float(s.std() + 1e-9)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", nargs="+", required=True, help="run folders, one per seed")
    ap.add_argument("--ref", default="val_scores.pkl", help="file in each run folder that sets its scale")
    ap.add_argument("--scores", required=True, help="score file per run, with {run} or {name}")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    merged, n = {}, 0
    for run in a.runs:
        run = pathlib.Path(run)
        path = pathlib.Path(a.scores.format(run=run, name=run.name))
        if not path.exists() or not (run / a.ref).exists():
            print(f"skipped {run.name}: {path if not path.exists() else run / a.ref} missing")
            continue
        mu, sd = stats(load_scores([run / a.ref]))
        print(f"{run.name}: reference mean {mu:.3f}, sd {sd:.3f}")
        for vid, v in load_scores([path]).items():
            s = np.asarray(v["scores"], float)
            z = np.where(s > EMPTY, (s - mu) / sd, -10.0)
            if vid not in merged:
                merged[vid] = dict(video=vid, t0=np.asarray(v["t0"], float), t1=np.asarray(v["t1"], float),
                                   scores=z, hours=v.get("hours"), n=1)
            else:
                m = merged[vid]
                if len(m["t0"]) != len(s) or not np.allclose(m["t0"], v["t0"]):
                    sys.exit(f"{vid}: windows differ between runs")
                m["scores"] = m["scores"] + z
                m["n"] += 1
        n += 1
    if n < 2:
        sys.exit(f"only {n} run(s) found: nothing to average")
    out = []
    for m in merged.values():
        if m["n"] != n:
            print(f"warning: {m['video']} is in {m['n']} of {n} runs; left out")
            continue
        m["scores"] = m["scores"] / n
        out.append(m)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    save_scores(a.out, out)
    print(f"{n} runs, {len(out)} videos -> {a.out}")


if __name__ == "__main__":
    main()
