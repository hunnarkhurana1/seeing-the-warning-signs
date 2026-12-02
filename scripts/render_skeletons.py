"""Draw the stick-figure view of a video (no pixels from the original) for checking and demos.

  python scripts/render_skeletons.py $DATA/poses/staged/follow_01.npz out/follow_01_skel.mp4

People are drawn as skeletons with their track ID. Pairs are joined by a line coloured by the
rule-based risk score of the current 4-second window (grey = low, red = high), labelled with
the behaviour the rules think it is. Useful for: spotting ID switches, checking that "following"
features fire on the staged clips, and showing the professor the privacy-preserving view.
"""
import argparse
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.features import interaction_graph, load_poses, make_window  # noqa: E402
from warning_signs.heuristic import edge_scores  # noqa: E402

BONES = [(5, 6), (5, 7), (7, 9), (6, 8), (8, 10), (5, 11), (6, 12), (11, 12),
         (11, 13), (13, 15), (12, 14), (14, 16), (0, 5), (0, 6)]


def main():
    import cv2

    ap = argparse.ArgumentParser()
    ap.add_argument("poses")
    ap.add_argument("out")
    ap.add_argument("--win", type=float, default=4.0)
    args = ap.parse_args()

    p = load_poses(args.poses)
    W, H, fps = p["width"], p["height"], p["fps"] / p["stride"]
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    vw = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))

    frames = np.unique(p["frame"])
    risk_cache = {}
    for f in range(0, int(p["n_frames"]), p["stride"]):
        img = np.full((H, W, 3), 245, np.uint8)
        t = f / p["fps"]
        w_start = max(0.0, np.floor(t / args.win) * args.win)
        if w_start not in risk_cache:
            win = make_window(p, w_start, w_start + args.win)
            _, ei, ef = interaction_graph(win)
            pairs = {}
            for k in range(ei.shape[1]):
                sc = edge_scores(ef[k])
                beh = max(sc, key=sc.get)
                key = tuple(sorted((int(win.ids[ei[0, k]]), int(win.ids[ei[1, k]]))))
                if sc[beh] >= pairs.get(key, (0, ""))[0]:
                    pairs[key] = (sc[beh], beh)
            risk_cache[w_start] = pairs
        m = p["frame"] == f
        if f in frames:
            pos = {}
            for tid, kp, kc, box in zip(p["track_id"][m], p["kpt"][m], p["kpt_conf"][m], p["box"][m]):
                for a, b in BONES:
                    if kc[a] > 0.3 and kc[b] > 0.3:
                        cv2.line(img, tuple(map(int, kp[a])), tuple(map(int, kp[b])), (60, 60, 60), 2)
                foot = (int((box[0] + box[2]) / 2), int(box[3]))
                pos[int(tid)] = foot
                cv2.putText(img, str(int(tid)), (int(box[0]), int(box[1]) - 4),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (40, 40, 160), 1)
            for (a, b), (score, beh) in risk_cache[w_start].items():
                if a in pos and b in pos and score > 0.05:
                    colour = (int(200 * (1 - score)), int(200 * (1 - score)), 200 + int(55 * score))
                    cv2.line(img, pos[a], pos[b], colour, 1 + int(3 * score))
                    mid = ((pos[a][0] + pos[b][0]) // 2, (pos[a][1] + pos[b][1]) // 2)
                    cv2.putText(img, f"{beh} {score:.2f}", mid, cv2.FONT_HERSHEY_SIMPLEX, 0.45, colour, 1)
        cv2.putText(img, f"t={t:5.1f}s", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
        vw.write(img)
    vw.release()
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
