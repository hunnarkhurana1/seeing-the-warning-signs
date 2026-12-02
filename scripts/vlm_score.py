"""Baseline (c) and the verifier (RQ2): ask a video-language model about short clips.

For each window to check (taken from a score file), sample frames from the raw video, ask a
fixed yes/no question about precursor behaviours, and score the window with P(yes): the
probability of the answer token "Yes" against "No". No text is generated, so the model cannot
add descriptions of people (such as gender) to anything we store.

Baseline (c): every window of the test videos. Without --windows, the windows are the grid that
build_windows.py uses (4 s every 2 s from the start of each video), so no pose or score file is
needed and the scores line up with any skeleton model's windows later. --hours stops the run in
time and saves what is done; windows are checked in random order, so a partial run is a random
sample (the rest stay NaN). Partial results are also saved every --block windows.
Verifier (RQ2): only windows the skeleton model flagged (--min-score), then
scripts/combine_scores.py makes the gated scores that scripts/evaluate.py compares.

Weights must be on disk first (compute nodes have no internet):
  bash hpc/download_data.sh vlm                   # login node, ~16.6 GB into $WEIGHTS
  sbatch --gres=gpu:2g.48gb:1 --time=06:00:00 hpc/run.sbatch python scripts/vlm_score.py \
      --model $WEIGHTS/qwen2.5-vl-7b --windows $RUNS/gnn/snatch.pkl --min-score 0.0 \
      --videos $PRIVATE/snatch --video-prefix snatch_ --out $RUNS/vlm/snatch.pkl
Smoke test first with --max-windows 20. The question is fixed here, before seeing test data:
do not tune it on test videos.
"""
import argparse
import pathlib
import pickle
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from warning_signs.evaluation import save_scores  # noqa: E402

VIDEO_EXTS = {".mp4", ".avi", ".mkv", ".mov", ".mpg", ".mpeg", ".webm", ".wmv"}
QUESTIONS = {
    "combined": "Does this clip show any of these: one person following another closely, someone "
                "grabbing, pushing or pulling another person, several people surrounding or blocking "
                "one person, someone snatching a bag, phone or chain, or one person chasing another?",
    "following": "Is one person following another person closely?",
    "contact": "Is anyone grabbing, pushing or pulling another person?",
    "surrounding": "Are several people surrounding one person or blocking their way?",
    "snatching": "Is someone snatching a bag, phone or chain from another person?",
    "chasing": "Is one person chasing another person?",
}


def find_videos(root, prefix, folder_in_id=False):
    """{video id: path}. folder_in_id: id = prefix + lower-case parent folder + _ + name, as ExtrAnom's
    windows are named (ex_harassment_<name>), since names repeat across its class folders."""
    out = {}
    for p in pathlib.Path(root).rglob("*"):
        if p.suffix.lower() in VIDEO_EXTS:
            out[(f"{prefix}{p.parent.name.lower()}_" if folder_in_id else prefix) + p.stem] = p
    return out


def read_frames(cap, fps, t0, t1, n, max_side):
    import cv2
    from PIL import Image

    frames = []
    for t in np.linspace(t0, max(t0, t1 - 1e-3), n):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * fps)))
        ok, img = cap.read()
        if not ok:
            continue
        h, w = img.shape[:2]
        s = max_side / max(h, w)
        if s < 1:
            img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
        frames.append(Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)))
    return frames


def grid_windows(files, win, hop):
    """Every window of every video, on the grid of src/warning_signs/windows.py (video_windows)."""
    import cv2

    videos = []
    for vid, path in sorted(files.items()):
        cap = cv2.VideoCapture(str(path))
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        dur = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) / fps
        cap.release()
        t0 = np.arange(0.0, max(dur - win, 0) + 1e-6, hop)
        videos.append(dict(video=vid, t0=t0, t1=np.minimum(t0 + win, dur) if dur else t0 + win,
                           scores=np.zeros(len(t0))))
    return videos


def answer_ids(tokenizer, words):
    ids = set()
    for w in words:
        toks = tokenizer.encode(w, add_special_tokens=False)
        if toks:
            ids.add(toks[0])
    return sorted(ids)


def yes_probability(model, processor, frames, question, yes_ids, no_ids):
    import torch

    content = [{"type": "image"} for _ in frames]
    content.append({"type": "text", "text": question + " Answer with Yes or No."})
    text = processor.apply_chat_template([{"role": "user", "content": content}], tokenize=False,
                                         add_generation_prompt=True)
    inputs = processor(text=[text], images=frames, return_tensors="pt").to(model.device)
    with torch.no_grad():
        logits = model(**inputs).logits[0, -1].float()
    two = torch.stack([logits[yes_ids].max(), logits[no_ids].max()])
    return torch.softmax(two, 0)[0].item()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True, help="local folder with the model weights")
    ap.add_argument("--windows", help="score file whose windows are checked (default: every window)")
    ap.add_argument("--min-score", type=float, default=float("-inf"),
                    help="only windows scoring at least this (the verifier's gate)")
    ap.add_argument("--videos", required=True, help="folder with the raw videos")
    ap.add_argument("--video-prefix", default="", help="id prefix used for this dataset")
    ap.add_argument("--folder-in-id", action="store_true", help="ids carry the class folder (ExtrAnom)")
    ap.add_argument("--ids", help="only these video ids (one per line)")
    ap.add_argument("--reuse", nargs="*", default=[],
                    help="earlier vlm_score.py outputs: windows they already scored are copied, not re-asked")
    ap.add_argument("--question", default="combined", choices=list(QUESTIONS) + ["all"])
    ap.add_argument("--sample-fps", type=float, default=2.0, help="frames per second sent to the model")
    ap.add_argument("--max-side", type=int, default=448, help="frames are shrunk to this many pixels")
    ap.add_argument("--max-windows", type=int, default=0, help="random sample for smoke tests (0 = all)")
    ap.add_argument("--win", type=float, default=4.0, help="window length without --windows (seconds)")
    ap.add_argument("--hop", type=float, default=2.0, help="window step without --windows (seconds)")
    ap.add_argument("--hours", type=float, default=0.0, help="stop after this long and save (0 = no limit)")
    ap.add_argument("--block", type=int, default=250, help="windows per block; partial results saved after each")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    import cv2
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = AutoModelForImageTextToText.from_pretrained(args.model, dtype=torch.bfloat16,
                                                        device_map=dev).eval()
    processor = AutoProcessor.from_pretrained(args.model)
    tok = processor.tokenizer
    yes_ids, no_ids = answer_ids(tok, ["Yes", " Yes", "yes"]), answer_ids(tok, ["No", " No", "no"])
    questions = [QUESTIONS[k] for k in QUESTIONS if k != "combined"] if args.question == "all" \
        else [QUESTIONS[args.question]]

    files = find_videos(args.videos, args.video_prefix, args.folder_in_id)
    if args.windows:
        with open(args.windows, "rb") as f:
            videos = pickle.load(f)
    else:
        videos = grid_windows(files, args.win, args.hop)
    if args.ids:
        keep = {l.strip() for l in open(args.ids) if l.strip()}
        videos = [v for v in videos if v["video"] in keep]
    old = {}
    for path in args.reuse:                     # earlier answers to the same question, by video and start time
        for v in pickle.load(open(path, "rb")):
            for t, s in zip(v["t0"], v["scores"]):
                if np.isfinite(s):
                    old[v["video"], round(float(t), 2)] = float(s)
    todo = [(vi, wi) for vi, v in enumerate(videos) for wi, s in enumerate(v["scores"])
            if s >= args.min_score and v["video"] in files]
    missing = sorted({v["video"] for v in videos} - set(files))
    if missing:
        print(f"warning: no raw video for {len(missing)} ids, e.g. {missing[:3]}")
    rng = np.random.default_rng(args.seed)
    if args.max_windows and len(todo) > args.max_windows:
        todo = [todo[i] for i in sorted(rng.choice(len(todo), args.max_windows, replace=False))]
    # Random order in blocks, each block sorted by video and time so videos are opened once per block.
    todo = [todo[i] for i in rng.permutation(len(todo))]
    todo = [w for b in range(0, len(todo), args.block) for w in sorted(todo[b:b + args.block])]
    print(f"{len(todo)} windows to check with {len(questions)} question(s) on {dev}", flush=True)

    out = [dict(video=v["video"], t0=np.asarray(v["t0"]), t1=np.asarray(v["t1"]),
                scores=np.full(len(v["scores"]), np.nan)) for v in videos]
    if old:
        n_old = 0
        for vi, wi in todo:
            key = (videos[vi]["video"], round(float(out[vi]["t0"][wi]), 2))
            if key in old:
                out[vi]["scores"][wi] = old[key]
                n_old += 1
        todo = [(vi, wi) for vi, wi in todo if not np.isfinite(out[vi]["scores"][wi])]
        print(f"{n_old} windows copied from --reuse; {len(todo)} left to ask", flush=True)
    pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    start, caps, done = time.perf_counter(), {}, 0
    for k, (vi, wi) in enumerate(todo):
        if args.hours and time.perf_counter() - start > args.hours * 3600:
            print(f"time budget of {args.hours} h reached after {k} windows", flush=True)
            break
        vid = videos[vi]["video"]
        if vid not in caps:
            for c in caps.values():
                c[0].release()
            cap = cv2.VideoCapture(str(files[vid]))
            caps = {vid: (cap, cap.get(cv2.CAP_PROP_FPS) or 25.0)}
        cap, fps = caps[vid]
        t0, t1 = float(out[vi]["t0"][wi]), float(out[vi]["t1"][wi])
        n = max(2, int(round((t1 - t0) * args.sample_fps)))
        frames = read_frames(cap, fps, t0, t1, n, args.max_side)
        if frames:
            out[vi]["scores"][wi] = max(yes_probability(model, processor, frames, q, yes_ids, no_ids)
                                        for q in questions)
        done = k + 1
        if done % 50 == 0 or done == len(todo):
            el = time.perf_counter() - start
            print(f"[{done}/{len(todo)}] {el / done:.2f} s per window", flush=True)
        if done % args.block == 0:
            save_scores(args.out, out)                        # partial results survive a time-out
    for c in caps.values():
        c[0].release()
    save_scores(args.out, out)
    el = time.perf_counter() - start
    print(f"done: {done}/{len(todo)} windows in {el / 60:.1f} min "
          f"({el / max(done, 1):.2f} s each = {el / 3600:.2f} GPU-hours) -> {args.out}")
    if dev == "cuda":
        print(f"peak GPU memory {torch.cuda.max_memory_allocated() / 2**30:.1f} GB")


if __name__ == "__main__":
    main()
