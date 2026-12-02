"""Turn each dataset's own labels into our incident CSV (video,start_s,end_s,behaviour).

  behave   BEHAVE markup.txt (frame ranges on one long clip) -> per-subclip incidents.
           Following, Chase and Fight are incidents; WalkTogether, RunTogether, Approach,
           InGroup, Meet, Split and Ignore go to a separate look-alike CSV.
  frames   one 0/1-per-frame label file per video (.npy, .txt or .csv), e.g. CHAD, HuVAD,
           IITB-Corridor -> runs of 1s become incidents.
  ucf      jinmang2 UCF-Crime ground_truth.json (per-frame labels per test video).
  clips    every video whose path matches --match is one incident from start to end
           (e.g. Snatch 1.0 "Snatch" clips, Bus Violence "violence" clips); needs the pose files
           for durations.

Examples (paths from configs/paths.env):
  python scripts/make_incidents.py behave --markup $RAW/behave/markup.txt --out $DATA_ROOT/labels/behave
  python scripts/make_incidents.py frames --labels-dir $DATA_ROOT/poses_public/chad/CHAD_Meta/anomaly_labels \
      --fps 30 --prefix chad_ --out $DATA_ROOT/labels/chad
  python scripts/make_incidents.py ucf --gt $FEAT/ucf_crime_i3d/ground_truth.json --out $DATA_ROOT/labels/ucf
  python scripts/make_incidents.py clips --poses $POSES/snatch --match Snatch --behaviour snatching \
      --prefix snatch_ --out $DATA_ROOT/labels/snatch
Each writes <out>_incidents.csv (plus <out>_lookalikes.csv for behave).
"""
import argparse
import csv
import json
import pathlib
import re

import numpy as np

BEHAVE_CLIPS = ["1-11200", "11500-17450", "18000-23700", "24300-35200",
                "35450-47160", "47300-58400", "59800-66750", "67210-76800"]
BEHAVE_POSITIVE = {"following": "following", "chase": "chasing", "fight": "fighting"}
BEHAVE_LOOKALIKE = {"walktogether", "runtogether", "approach", "ingroup", "meet", "split", "ignore"}


def merge_rows(rows, gap_s=0.5):
    """Union overlapping (or nearly touching) spans of the same video and behaviour, so that
    one event labelled for several pairs of people counts as one incident."""
    out = []
    for r in sorted(rows, key=lambda r: (r[0], r[3], r[1])):
        if out and out[-1][0] == r[0] and out[-1][3] == r[3] and r[1] <= out[-1][2] + gap_s:
            out[-1] = (r[0], out[-1][1], max(out[-1][2], r[2]), r[3])
        else:
            out.append(tuple(r))
    return out


def write_csv(path, rows, header=("video", "start_s", "end_s", "behaviour")):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in rows:
            w.writerow([r[0], f"{r[1]:.3f}", f"{r[2]:.3f}", *r[3:]])
    print(f"{len(rows)} rows -> {path}")


def runs(labels, fps, min_gap_s=0.0):
    """0/1 per frame -> [(start_s, end_s)], merging runs separated by <= min_gap_s."""
    y = np.asarray(labels).astype(float).ravel() > 0.5
    edges = np.flatnonzero(np.diff(np.r_[0, y.astype(int), 0]))
    spans = [[s / fps, e / fps] for s, e in zip(edges[::2], edges[1::2])]
    merged = []
    for s, e in spans:
        if merged and s - merged[-1][1] <= min_gap_s:
            merged[-1][1] = e
        else:
            merged.append([s, e])
    return [tuple(m) for m in merged]


def parse_behave(text):
    """markup.txt lines -> [(group1, group2, start_frame, end_frame, label)]."""
    rows = []
    for line in text.splitlines()[1:]:
        line = line.split("//")[0]
        parts = [p.strip() for p in line.split(";")]
        if len(parts) < 4 or not parts[-1]:
            continue
        groups = re.findall(r"\[([\d,\s]*)\]", parts[0])
        try:
            s, e = int(parts[1]), int(parts[2])
        except ValueError:
            continue
        rows.append((groups[0] if groups else "", groups[1] if len(groups) > 1 else "",
                     min(s, e), max(s, e), parts[3].lower()))
    return rows


def cmd_behave(a):
    clips = [(c, *map(int, c.split("-"))) for c in BEHAVE_CLIPS]
    inc, look = [], []
    for g1, g2, s, e, label in parse_behave(pathlib.Path(a.markup).read_text(errors="replace")):
        for name, c0, c1 in clips:
            lo, hi = max(s, c0), min(e, c1)
            if hi <= lo:
                continue
            row = (a.prefix + name, (lo - c0) / a.fps, (hi - c0) / a.fps)
            if label in BEHAVE_POSITIVE:
                inc.append(row + (BEHAVE_POSITIVE[label],))
            elif label in BEHAVE_LOOKALIKE:
                look.append(row + (label,))
    write_csv(a.out + "_incidents.csv", merge_rows(inc))
    write_csv(a.out + "_lookalikes.csv", merge_rows(look))


def load_frame_labels(path):
    p = pathlib.Path(path)
    if p.suffix == ".npy":
        return np.load(p)
    return np.loadtxt(p, delimiter="," if p.suffix == ".csv" else None)


def cmd_frames(a):
    rows = []
    files = sorted(f for f in pathlib.Path(a.labels_dir).rglob("*") if f.suffix in (".npy", ".txt", ".csv"))
    for f in files:
        for s, e in runs(load_frame_labels(f), a.fps, a.min_gap):
            rows.append((a.prefix + f.stem, s, e, a.behaviour))
    print(f"{len(files)} label files")
    write_csv(a.out + "_incidents.csv", rows)


def cmd_ucf(a):
    gt = json.load(open(a.gt))
    rows = []
    for key, labels in gt.items():
        vid = re.sub(r"(_i3d)?\.npy$", "", key)
        cls = re.match(r"[A-Za-z]+", vid).group(0)
        for s, e in runs(labels, a.fps, a.min_gap):
            rows.append((a.prefix + vid, s, e, cls.lower()))
    print(f"{len(gt)} test videos")
    write_csv(a.out + "_incidents.csv", rows)


def cmd_clips(a):
    rows = []
    for f in sorted(pathlib.Path(a.poses).rglob("*.npz")):
        if not re.search(a.match, str(f.relative_to(a.poses)), re.I):
            continue
        d = np.load(f)
        dur = float(d["n_frames"]) / float(d["fps"])
        rows.append((a.prefix + f.stem, 0.0, dur, a.behaviour))
    write_csv(a.out + "_incidents.csv", rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("behave")
    b.add_argument("--markup", required=True)
    b.add_argument("--fps", type=float, default=25.0)
    b.add_argument("--prefix", default="behave_")
    f = sub.add_parser("frames")
    f.add_argument("--labels-dir", required=True)
    f.add_argument("--fps", type=float, required=True)
    f.add_argument("--prefix", default="")
    f.add_argument("--behaviour", default="anomaly")
    f.add_argument("--min-gap", type=float, default=0.5, help="merge runs closer than this (s)")
    u = sub.add_parser("ucf")
    u.add_argument("--gt", required=True)
    u.add_argument("--fps", type=float, default=30.0)
    u.add_argument("--prefix", default="ucf_")
    u.add_argument("--min-gap", type=float, default=0.5)
    c = sub.add_parser("clips")
    c.add_argument("--poses", required=True)
    c.add_argument("--match", required=True, help="regular expression on the path")
    c.add_argument("--behaviour", required=True)
    c.add_argument("--prefix", default="")
    for p in (b, f, u, c):
        p.add_argument("--out", required=True, help="output path stem, e.g. $DATA_ROOT/labels/chad")
    a = ap.parse_args()
    {"behave": cmd_behave, "frames": cmd_frames, "ucf": cmd_ucf, "clips": cmd_clips}[a.cmd](a)


if __name__ == "__main__":
    main()
