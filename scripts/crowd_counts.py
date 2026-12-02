"""People per frame of every window, from the window files (24 Nov, fix 2: crowd bands for the alarm lines).

A window file holds each person's skeleton over the window (windows.py: skel (P, T_fix, 17, 3), zeros where the
person is not in view). People per frame = the number of people (kind 0, not vehicles) with any keypoint at a
time step, averaged over the window's time steps. Only people the detector finds count: people under about
50 px are rarely found, so this is "people the system can see", not a head count; it is used the same way on
every footage set. Output: {video: {t0: people per frame}} (pickle, numbers only).

  python scripts/crowd_counts.py --windows $C/w4/meva0312 $C/w4/iitb --out $V2/crowd/counts.pkl --workers 8
"""
import argparse
import pathlib
import pickle
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.features import VEHICLE_ID_OFFSET  # noqa: E402


def one(path):
    wins = pickle.load(open(path, "rb"))
    if not isinstance(wins, list) or (wins and "t0" not in wins[0]):
        return None                                   # id lists, configs and other files
    out = {}
    for w in wins:
        skel = np.asarray(w["skel"])
        if skel.ndim != 4 or not len(skel):
            out[round(float(w["t0"]), 2)] = 0.0
            continue
        kind = np.asarray(w["kind"]) if "kind" in w else (np.asarray(w["ids"]) >= VEHICLE_ID_OFFSET).astype(int)
        seen = (skel[kind == 0, :, :, 2] > 0).any(-1)   # (people, T)
        out[round(float(w["t0"]), 2)] = float(seen.sum(0).mean()) if seen.size else 0.0
    return path.stem, out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--windows", nargs="+", required=True, help="window folders")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    files = [p for r in a.windows for p in sorted(pathlib.Path(r).rglob("*.pkl")) if not p.name.endswith(".part.pkl")]
    counts = {}
    with Pool(a.workers) as pool:
        for res in pool.imap_unordered(one, files, chunksize=4):
            if res is None:
                continue
            vid, c = res
            if vid in counts:
                sys.exit(f"{vid} appears twice in the window folders")
            counts[vid] = c
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pickle.dump(counts, open(out, "wb"))
    allv = np.array([x for c in counts.values() for x in c.values()])
    print(f"{len(counts)} videos, {len(allv)} windows, people per frame: mean {allv.mean():.2f}, "
          f"median {np.median(allv):.2f}, 90th percentile {np.quantile(allv, 0.9):.2f} -> {out}")


if __name__ == "__main__":
    main()
