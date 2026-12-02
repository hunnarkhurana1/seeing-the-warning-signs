"""Item 1 (13 Nov): why do some clips have no pair of people to score?

On Review 3's ExtrAnom test, 23 of the 37 missed incidents had no pair in any window, so the model scored
them -10 whatever happened. For every clip this finds the first step that loses the second person:
  a  one_person      never two people detected in the same frame (even untracked, boxes >= --det-conf)
  b  tracker         two detected at once, but never two tracked at once (OC-SORT dropped the boxes)
  c  short_visible   two tracked at once, but never two people kept in one window (each must be in view
                     for min_visible = 30% of the 4 s window)
  d  not_together    two kept in a window, but never both in view for min_covis = 25% of it
  e  too_far         together long enough, but never within radius = 4 body heights
  ok has_pair        at least one window has a pair
and whether the relaxed settings of item 2 (default: min_visible 0.15, min_covis 0.1, radius 6) would give
it a pair. No labels are used to pick anything here; they only split the table by class.

  python scripts/diagnose_pairs.py --poses $POSES/extranom_1280 --untracked $POSES/untracked/extranom_1280 \
      --labels $L/extranom_incidents.csv --prefix-from-folder ex_ --out $RUNS/review4/diagnose --workers 32

Writes per_clip.csv, summary.md and no_pair.txt (pose-file paths, relative to --poses, of every clip with
no pair under the current settings: the list for the re-detection of item 5, chosen without labels).
"""
import argparse
import csv
import pathlib
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import read_spans  # noqa: E402
from warning_signs.features import interaction_graph, load_poses, make_window  # noqa: E402

STAGES = ["one_person", "tracker", "short_visible", "not_together", "too_far", "has_pair"]
ARGS = None


def _init(args):           # the settings reach worker processes under any start method
    global ARGS
    ARGS = args


def most_at_once(frame, keep=None):
    if keep is not None:
        frame = frame[keep]
    if not len(frame):
        return 0
    return int(np.bincount(frame - frame.min()).max())


def windows_of(poses, win, hop):
    dur = poses["n_frames"] / poses["fps"] if poses["n_frames"] else \
        ((poses["frame"].max() + 1) / poses["fps"] if len(poses["frame"]) else 0.0)
    t0 = 0.0
    while t0 < max(dur - win, 0) + 1e-6:
        yield t0, min(t0 + win, dur) if dur else t0 + win
        t0 += hop


def stage_of(poses, min_visible, min_covis, radius):
    """(stage, kept-at-once max, pairs) under one setting, for a tracked pose file."""
    worst = 2                       # 2 = short_visible, 3 = not_together, 4 = too_far, 5 = has_pair
    kept_max, pairs = 0, 0
    for t0, t1 in windows_of(poses, ARGS.win, ARGS.hop):
        w = make_window(poses, t0, t1, min_visible=min_visible)
        P = len(w.ids)
        kept_max = max(kept_max, P)
        if P < 2:
            continue
        worst = max(worst, 3)
        both = w.valid[:, None, :] & w.valid[None, :, :]
        cov = both.mean(-1)
        np.fill_diagonal(cov, 0)
        if cov.max() < min_covis:
            continue
        worst = max(worst, 4)
        _, ei, _ = interaction_graph(w, radius=radius, min_covis=min_covis)
        if ei.shape[1]:
            worst = 5
            pairs += ei.shape[1] // 2
    return worst, kept_max, pairs


def one(rel):
    a = ARGS
    tracked = pathlib.Path(a.poses) / rel
    poses = load_poses(tracked)
    row = dict(file=str(rel), video=video_id(rel), duration_s=round(poses["n_frames"] / poses["fps"], 1),
               tracked_at_once=most_at_once(poses["frame"]), tracks=len(np.unique(poses["track_id"])))
    if a.untracked and (pathlib.Path(a.untracked) / rel).exists():
        u = np.load(pathlib.Path(a.untracked) / rel)
        row["detected_at_once"] = most_at_once(u["frame"], u["box_conf"] >= a.det_conf) if len(u["frame"]) else 0
    else:
        row["detected_at_once"] = -1                     # unknown
    if row["tracked_at_once"] < 2:          # detected twice at once but not tracked so: the tracker's loss
        stage = 1 if row["detected_at_once"] >= 2 else 0
        row["kept_at_once"], row["pairs"] = 0, 0
    else:
        stage, row["kept_at_once"], row["pairs"] = stage_of(poses, 0.3, 0.25, 4.0)
    row["stage"] = STAGES[stage]
    if stage < 5 and row["tracked_at_once"] >= 2:
        s, _, p = stage_of(poses, a.relax_visible, a.relax_covis, a.relax_radius)
        row["relaxed"] = STAGES[s]
    else:
        row["relaxed"] = row["stage"]
    return row


def video_id(rel):
    rel = pathlib.Path(rel)
    if ARGS.prefix_from_folder is not None:              # ExtrAnom ids: ex_<class folder>_<file name>
        return f"{ARGS.prefix_from_folder}{rel.parent.name.lower()}_{rel.stem}"
    return ARGS.prefix + rel.stem


def main():
    global ARGS
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--poses", required=True, help="tracked pose files")
    ap.add_argument("--untracked", help="the untracked pose files they came from (same relative paths)")
    ap.add_argument("--labels", nargs="*", default=[], help="incident CSV(s): class = behaviour column")
    ap.add_argument("--prefix", default="")
    ap.add_argument("--prefix-from-folder", help="id = this + lower-case folder name + _ + file name")
    ap.add_argument("--ids", help="only these video ids")
    ap.add_argument("--det-conf", type=float, default=0.25, help="a detection counts from this confidence")
    ap.add_argument("--relax-visible", type=float, default=0.15)
    ap.add_argument("--relax-covis", type=float, default=0.1)
    ap.add_argument("--relax-radius", type=float, default=6.0)
    ap.add_argument("--win", type=float, default=4.0)
    ap.add_argument("--hop", type=float, default=2.0)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--out", required=True)
    ARGS = ap.parse_args()
    root = pathlib.Path(ARGS.poses)
    files = [p.relative_to(root) for p in sorted(root.rglob("*.npz"))]
    if ARGS.ids:
        keep = {l.strip() for l in open(ARGS.ids) if l.strip()}
        files = [f for f in files if video_id(f) in keep]
    classes = {v: s[0][2].lower() or "incident" for v, s in read_spans(ARGS.labels).items()}
    if ARGS.workers > 1:
        with Pool(ARGS.workers, initializer=_init, initargs=(ARGS,)) as pool:
            rows = pool.map(one, files, chunksize=4)
    else:
        rows = [one(f) for f in files]
    for r in rows:
        r["class"] = classes.get(r["video"], "normal")

    out = pathlib.Path(ARGS.out)
    out.mkdir(parents=True, exist_ok=True)
    cols = ["video", "class", "file", "duration_s", "detected_at_once", "tracked_at_once", "tracks",
            "kept_at_once", "pairs", "stage", "relaxed"]
    with open(out / "per_clip.csv", "w", newline="") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in cols} for r in rows)
    (out / "no_pair.txt").write_text("".join(r["file"] + "\n" for r in rows if r["stage"] != "has_pair"))

    names = sorted({r["class"] for r in rows})
    lines = [f"**Where the second person is lost** ({len(rows)} clips; first failing step under the Review 3 "
             f"settings; last column: clips that get a pair with min_visible {ARGS.relax_visible}, "
             f"min_covis {ARGS.relax_covis}, radius {ARGS.relax_radius})", "",
             "| class | clips | " + " | ".join(STAGES) + " | no pair now | pair when relaxed |",
             "|---" * (len(STAGES) + 4) + "|"]
    for c in names + ["all"]:
        rs = [r for r in rows if c == "all" or r["class"] == c]
        n_no = sum(r["stage"] != "has_pair" for r in rs)
        rescued = sum(r["stage"] != "has_pair" and r["relaxed"] == "has_pair" for r in rs)
        lines.append(f"| {c} | {len(rs)} | " + " | ".join(str(sum(r['stage'] == s for r in rs)) for s in STAGES)
                     + f" | {n_no} | {rescued} of {n_no} |")
    text = "\n".join(lines) + "\n"
    (out / "summary.md").write_text(text)
    print(text)
    print(f"-> {out}/per_clip.csv, {out}/summary.md, {out}/no_pair.txt "
          f"({sum(r['stage'] != 'has_pair' for r in rows)} clips with no pair)")


if __name__ == "__main__":
    main()
