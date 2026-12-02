"""Turn pose files (.npz from pose_extract or the converters) into window graph samples
(.pkl, one per video).

  python scripts/build_windows.py --poses $POSES/behave --out $WINDOWS/behave \
      --labels $DATA_ROOT/labels/behave_incidents.csv --prefix behave_ --workers 16

--prefix makes video ids unique across datasets (all datasets share one $WINDOWS tree, and
train_gnn.py finds videos by id). Use the same prefix as in the incident CSV.

13 Nov additions:
  --min-visible / --min-covis / --radius / --max-gap / --max-lag   pairing settings (item 2; defaults are
        the settings used up to Review 3: 0.3, 0.25, 4, 0.5 s, 3 s)
  --vehicles DIR   vehicle files from scripts/detect_vehicles.py, found by the pose file's name (item 4)
  --win / --hop / --t-fix   window length, step and skeleton frames kept (item 8: 2, 4, 8, 16 s windows)
  --only FILE      only these pose files (names without .npz, one per line), e.g. re-detected clips
  --overwrite      rebuild windows that exist
"""
import argparse
import os
import pathlib
import pickle
import sys
from multiprocessing import Pool

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.windows import read_incidents, video_windows  # noqa: E402

ARGS = None


def _init(args):           # makes the arguments visible in worker processes on any platform
    global ARGS
    ARGS = args


def one(f):
    a = ARGS
    root, out = pathlib.Path(a.poses), pathlib.Path(a.out)
    vid = a.prefix + f.stem
    dst = (out / f.relative_to(root)).with_name(vid + ".pkl")
    if dst.exists() and not a.overwrite:
        return f"{vid}: exists"
    dst.parent.mkdir(parents=True, exist_ok=True)
    veh = a.vehicle_files.get(f.stem) if a.vehicle_files is not None else None
    samples = list(video_windows(
        f, vid, a.win, a.hop, t_fix=a.t_fix, incidents=a.incidents, vehicles=veh,
        window_kw=dict(min_visible=a.min_visible, max_gap_s=a.max_gap),
        graph_kw=dict(min_covis=a.min_covis, radius=a.radius, max_lag_s=a.max_lag)))
    with open(dst, "wb") as fh:
        pickle.dump(samples, fh)
    n_edges = sum(s["edge_index"].shape[1] for s in samples)
    n_pos = sum(s["label"] == 1 for s in samples)
    n_veh = sum(int((s["kind"] != 0).sum()) for s in samples)
    return (f"{vid}: {len(samples)} windows ({n_pos} positive), {n_edges} edges"
            + (f", {n_veh} vehicle nodes" if veh else ("" if a.vehicle_files is None else ", no vehicle file")))


def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--poses", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--labels", default=None, help="incident CSV (video,start_s,end_s,behaviour)")
    ap.add_argument("--prefix", default="", help="prepended to every video id, e.g. behave_")
    ap.add_argument("--win", type=float, default=4.0)
    ap.add_argument("--hop", type=float, default=2.0)
    ap.add_argument("--t-fix", type=int, default=32, help="skeleton frames kept per window")
    ap.add_argument("--min-visible", type=float, default=0.3)
    ap.add_argument("--min-covis", type=float, default=0.25)
    ap.add_argument("--radius", type=float, default=4.0)
    ap.add_argument("--max-gap", type=float, default=0.5)
    ap.add_argument("--max-lag", type=float, default=3.0)
    ap.add_argument("--vehicles", help="folder of vehicle files (detect_vehicles.py), matched by file name")
    ap.add_argument("--only", help="file with the pose file names (no .npz) to build")
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--workers", type=int, default=1, help="parallel processes (CPU jobs)")
    ap.add_argument("--shard", type=int, default=int(os.environ.get("SLURM_ARRAY_TASK_ID", 0)))
    ap.add_argument("--num-shards", type=int, default=int(os.environ.get("SLURM_ARRAY_TASK_COUNT", 1)))
    ARGS = ap.parse_args()
    ARGS.incidents = read_incidents(ARGS.labels) if ARGS.labels else None
    if ARGS.incidents is None:
        print("no --labels: every window gets label -1 (unknown)")

    ARGS.vehicle_files = None
    if ARGS.vehicles:
        vf = sorted(pathlib.Path(ARGS.vehicles).rglob("*.npz"))
        ARGS.vehicle_files = {p.stem: p for p in vf}
        if len(ARGS.vehicle_files) < len(vf):
            sys.exit(f"{ARGS.vehicles} has two vehicle files with one name: point --vehicles at one class folder")
    files = sorted(f for f in pathlib.Path(ARGS.poses).rglob("*.npz") if not f.name.endswith(".part.npz"))
    if ARGS.only:
        keep = {l.strip() for l in open(ARGS.only) if l.strip()}
        files = [f for f in files if f.stem in keep]
    files = files[ARGS.shard::ARGS.num_shards]
    if ARGS.workers > 1:
        with Pool(ARGS.workers, initializer=_init, initargs=(ARGS,)) as pool:
            for k, msg in enumerate(pool.imap_unordered(one, files)):
                print(f"[{k + 1}/{len(files)}] {msg}", flush=True)
    else:
        for k, f in enumerate(files):
            print(f"[{k + 1}/{len(files)}] {one(f)}", flush=True)


if __name__ == "__main__":
    main()
