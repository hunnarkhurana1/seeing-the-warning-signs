"""Item 6 (13 Nov): window samples from NTU RGB+D 120's two-person actions, to pre-train the whole
interaction GNN (person reader, pair features, message passing and the pair head) on exact pair labels
before it is fine-tuned on CCTV with only clip- or window-level labels.

Every two-person clip becomes one window of the same kind build_windows.py makes (the same features.py
code: foot points, body heights, following, wrist-to-torso contact, ...), labelled
  1 (harmful):  A050 punch/slap, A051 kick, A052 push, A057 touch pocket, A106 hit with object,
                A107 wield knife, A108 knock over, A109 grab stuff, A110 shoot with gun, A111 step on
                foot, A116 follow
  0 (harmless): A053 pat on back, A054 point finger, A055 hug, A056 give object, A058 shake hands,
                A059 walk towards, A060 walk apart, A112 high-five, A113 cheers and drink, A114 carry
                object, A115 take a photo, A117 whisper, A118 exchange things, A119 support somebody,
                A120 rock-paper-scissors
The harmless ones are the look-alikes CCTV is full of (walking towards each other, handing something over,
hugging). Clips longer than --win seconds keep their middle --win seconds. A box is drawn around each
person's confident keypoints (HRNet gives no boxes). Cross-subject split (xsub_train / xsub_val), as for
the ST-GCN pre-training, so the encoder never saw the validation people.

Windows are grouped into one file per split and action, e.g. ntu_train_A050.pkl (a "video" of unrelated
windows, each its own bag), and the id lists ntu_train.txt / ntu_val.txt are written next to them.

  python scripts/ntu_pairs.py --data $RAW/ntu120/ntu120_hrnet.pkl --out $WINDOWS/ntu_pairs --workers 32
NTU's terms (non-commercial research, no redistribution) cover these windows too: they stay on the HPC.
"""
import argparse
import multiprocessing as mp
import pathlib
import pickle
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.features import interaction_graph, make_window  # noqa: E402
from warning_signs.windows import normalise_skeletons  # noqa: E402

HARMFUL = {50, 51, 52, 57, 106, 107, 108, 109, 110, 111, 116}
HARMLESS = {53, 54, 55, 56, 58, 59, 60, 112, 113, 114, 115, 117, 118, 119, 120}
FPS = 30.0
ANNS, ARGS = None, None


def _init(anns, args):     # the clips and settings reach worker processes under any start method
    global ANNS, ARGS
    ANNS, ARGS = anns, args


def poses_of(a, win_frames, min_conf=0.2):
    """Two-person pose dict (as pose_extract.py writes) from one NTU annotation; None if a person is missing."""
    kp, sc = a["keypoint"], a["keypoint_score"]                      # (M, T, 17, 2), (M, T, 17)
    if kp.shape[0] < 2:
        return None
    T = kp.shape[1]
    lo = max(0, (T - win_frames) // 2)
    hi = min(T, lo + win_frames)
    rows = {k: [] for k in ("frame", "track_id", "box", "box_conf", "kpt", "kpt_conf")}
    for m in range(2):
        for f in range(lo, hi):
            ok = sc[m, f] > min_conf
            if ok.sum() < 5:
                continue
            p = kp[m, f][ok]
            rows["frame"].append(f - lo)
            rows["track_id"].append(m)
            rows["box"].append([p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max()])
            rows["box_conf"].append(float(sc[m, f][ok].mean()))
            rows["kpt"].append(kp[m, f])
            rows["kpt_conf"].append(sc[m, f])
    if len(set(rows["track_id"])) < 2:
        return None
    h, w = a["img_shape"]
    out = {k: np.asarray(v, np.float32) for k, v in rows.items()}
    out["frame"] = out["frame"].astype(np.int32)
    out["track_id"] = out["track_id"].astype(np.int32)
    out.update(fps=FPS, width=int(w), height=int(h), n_frames=hi - lo, stride=1)
    return out


def one(i):
    a = ANNS[i]
    code = int(a["label"]) + 1
    poses = poses_of(a, int(round(ARGS.win * FPS)))
    if poses is None:
        return None
    dur = poses["n_frames"] / FPS
    w = make_window(poses, 0.0, dur, min_visible=0.3)
    node, ei, ef = interaction_graph(w, radius=ARGS.radius, min_covis=0.25)
    if ei.shape[1] == 0:
        return None
    return dict(t0=0.0, t1=dur, ids=w.ids, kind=w.kinds(), skel=normalise_skeletons(w, ARGS.t_fix),
                node_feat=node, edge_index=ei, edge_feat=ef, label=int(code in HARMFUL),
                behaviour=f"A{code:03d}", params=dict(source="ntu120", frame_dir=a["frame_dir"]))


def main():
    global ANNS, ARGS
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="ntu120_hrnet.pkl (PySKL)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--win", type=float, default=4.0, help="longest window kept, seconds")
    ap.add_argument("--t-fix", type=int, default=32)
    ap.add_argument("--radius", type=float, default=8.0, help="NTU people stay close; keep every pair")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--max-per-class", type=int, default=0, help="smoke tests")
    ARGS = ap.parse_args()
    with open(ARGS.data, "rb") as f:
        data = pickle.load(f)
    anns = {x["frame_dir"]: x for x in data["annotations"]}
    out = pathlib.Path(ARGS.out)
    out.mkdir(parents=True, exist_ok=True)
    for split, key in (("train", "xsub_train"), ("val", "xsub_val")):
        chosen, per = [], {}
        for k in data["split"][key]:
            a = anns.get(k)
            if a is None or int(a["label"]) + 1 not in HARMFUL | HARMLESS:
                continue
            c = int(a["label"]) + 1
            if ARGS.max_per_class and per.get(c, 0) >= ARGS.max_per_class:
                continue
            per[c] = per.get(c, 0) + 1
            chosen.append(a)
        ANNS = chosen
        if ARGS.workers > 1:            # fork (Linux) shares the clips without copying them
            ctx = mp.get_context("fork") if "fork" in mp.get_all_start_methods() else mp.get_context()
            with ctx.Pool(ARGS.workers, initializer=_init, initargs=(chosen, ARGS)) as pool:
                samples = pool.map(one, range(len(chosen)), chunksize=64)
        else:
            samples = [one(i) for i in range(len(chosen))]
        groups = {}
        for s in samples:
            if s is not None:
                groups.setdefault(s["behaviour"], []).append(s)
        vids = []
        for code, wins in sorted(groups.items()):
            vid = f"ntu_{split}_{code}"
            for k, s in enumerate(wins):            # unrelated clips one after another: 4 s slots
                s.update(video=vid, t0=4.0 * k, t1=4.0 * k + min(s["t1"], 4.0))
            with open(out / f"{vid}.pkl", "wb") as f:
                pickle.dump(wins, f)
            vids.append(vid)
        (out / f"ntu_{split}.txt").write_text("".join(v + "\n" for v in vids))
        n = sum(len(g) for g in groups.values())
        pos = sum(s["label"] for g in groups.values() for s in g)
        print(f"{split}: {len(chosen)} two-person clips -> {n} windows with a pair ({pos} harmful) "
              f"in {len(vids)} files", flush=True)


if __name__ == "__main__":
    main()
