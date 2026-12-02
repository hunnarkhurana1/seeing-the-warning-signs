"""The VLM check, version 2 (15 Nov): views, clip plans, behaviour questions and models in one pass.

What changed from scripts/vlm_score.py (Review 4), each tried on validation before any test run:
  views    full = the whole frame (as before); crop = the box from scripts/vlm_targets.py around the most
           suspicious pair (or the fastest lone person), so people are large enough to see hands and bags.
           Crops keep the frame's shape, so they cost the same number of image tokens.
           box (25 Nov) = the whole frame with a red rectangle drawn in every frame on each flagged person
           (the two people of the pair, or the lone person; "who" in the target file, positions from the pose
           file given with --poses). The model keeps the surroundings and is shown whom to look at. Questions
           ending in _box (BOX_QUESTIONS) mention the rectangles and are asked on this view only.
           hi (26 Nov) = the whole frame at twice --max-side (896 px: four times the image tokens), so small
           people keep some detail without losing the surroundings (the crop lost them and was worse).
  plans    std  = the 4 s window at 2 frames per second (8 frames, as before);
           fast = the 4 s window at 4 frames per second (16 frames: quick snatches and grabs);
           long = 16 s (the window plus 6 s either side) at 1 frame per second (16 frames: following, stalking).
  questions every question of vlm_score.QUESTIONS (the combined one and five behaviour-specific ones). The
           images are encoded once per view x plan and every question continues from the model's cache, so
           six questions cost little more than one. The first --check-cache windows are also scored with a
           full pass per question; if the two disagree by more than 0.03, every question gets a full pass.
  models   any local image-text-to-text checkpoint (Qwen2.5-VL-7B, Qwen3.5-9B, Qwen3.6-27B-FP8, ...);
           thinking is switched off where the chat template allows it, so the answer is the first token.
Frames are read in time order by a background thread while the GPU works (Review 4 seeked to every frame).

Windows come from target files (vlm_targets.py): pair windows at or above --min-score, single-person windows
at or above --single-min-motion (default: none), nobody windows only with --nobody. --sample N checks a fixed
random sample of those (Stage A). Output: one score file per view_plan and question,
OUT/<view>_<plan>/<question>.pkl (shared score format, NaN = not checked), plus OUT/timing_<variants>.json.
P(yes) is the probability of the token "Yes" against "No"; no text is generated or stored.

  python scripts/vlm_check.py --model $WEIGHTS/qwen2.5-vl-7b --targets $V2/targets/extranom_val.pkl \
      --videos $PRIVATE/extranom --video-prefix ex_ --folder-in-id --variants full:std crop:std \
      --out $V2/stageA/q7b/extranom_val
--fake scores every window with a deterministic number instead of a model (tests, CPU checks).

26 Nov (the second look):
  --min-prev VIEW_PLAN/QUESTION:VALUE   only windows whose earlier answer (in the --prev folders, default the
                    --reuse ones) is at least VALUE: the costlier look goes only where the quick one said "maybe"
  --feats Q...      also save the model's final hidden state at the answer position for these questions
                    (OUT/<view>_<plan>/feats_<question>.npz: video, t0, X as float16), for a small trained
                    read-out on top of the frozen model (scripts/vlm_readout.py)
  three more questions (NEW_QUESTIONS, fixed before any answer was seen): ordinary, snatch_contrast, assault
"""
import argparse
import os
import copy
import json
import pathlib
import pickle
import queue
import sys
import threading
import time
import zlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
from vlm_score import QUESTIONS, answer_ids, find_videos  # noqa: E402
from vlm_targets import NOBODY, PAIR, SINGLE, pose_index  # noqa: E402
from warning_signs.evaluation import save_scores  # noqa: E402

PLANS = {"std": (0.0, 2.0), "fast": (0.0, 4.0), "long": (6.0, 1.0)}      # name: (seconds added either side, fps)
VIEWS = ("full", "crop", "box", "hi")
SIDE = {"hi": 2}                                   # frame size of a view as a multiple of --max-side
SUFFIX = " Answer with Yes or No."
MARK = "<<QUESTION>>"
BOX_QUESTIONS = {      # asked on the box view only (fixed 25 Nov, before any box result)
    "snatching_box": "Look at the person or people marked with a red box. Is one of them snatching a bag, "
                     "phone or chain from another person?",
}
NEW_QUESTIONS = {      # 26 Nov, fixed before any answer was seen
    "ordinary": "Is this an ordinary scene in which people are only walking, standing, talking or riding past, "
                "and nobody is being grabbed, attacked or robbed?",
    "snatch_contrast": "Is someone snatching a bag, phone or chain from another person? People who are only "
                       "walking close together, passing each other or riding past do not count.",
    "assault": "Is someone hitting, kicking, slapping or attacking another person?",
}
ALL_QUESTIONS = {**QUESTIONS, **BOX_QUESTIONS, **NEW_QUESTIONS}


def plan_times(t0, t1, plan, duration):
    pad, fps = PLANS[plan]
    a, b = max(0.0, t0 - pad), t1 + pad
    if duration:
        b = min(b, duration)
    b = max(a, b)
    n = max(2, int(round((b - a) * fps)))
    return np.linspace(a, max(a, b - 1e-3), n)


class Reader:
    """Frames of one video in (mostly) increasing order: grab forward over short gaps, seek over long ones."""

    def __init__(self, path):
        import cv2
        self.cv2 = cv2
        self.cap = cv2.VideoCapture(str(path))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 25.0
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.pos, self.memo = 0, {}

    def get(self, idx):
        if idx in self.memo:
            return self.memo[idx]
        if idx < self.pos or idx - self.pos > 3 * self.fps:
            self.cap.set(self.cv2.CAP_PROP_POS_FRAMES, idx)
            self.pos = idx
        while self.pos < idx:
            if not self.cap.grab():
                return None
            self.pos += 1
        ok, img = self.cap.read()
        self.pos += 1
        img = img if ok else None
        if len(self.memo) > 64:
            self.memo.clear()
        self.memo[idx] = img
        return img

    def close(self):
        self.cap.release()


class Marks:
    """Where the flagged people are: each track's detection boxes of one pose file, looked up by time."""

    def __init__(self, pose_file):
        from warning_signs.features import load_poses

        p = load_poses(pose_file)
        t = np.asarray(p["frame"], float) / float(p["fps"])
        ids, boxes = np.asarray(p["track_id"]), np.asarray(p["box"], float)
        order = np.lexsort((t, ids))
        t, ids, boxes = t[order], ids[order], boxes[order]
        cut = np.flatnonzero(np.diff(ids)) + 1
        self.tracks = {int(i[0]): (tt, bb) for i, tt, bb in zip(np.split(ids, cut), np.split(t, cut), np.split(boxes, cut))
                       if len(i)}

    def at(self, who, t, tol=0.3):
        """Boxes (x0, y0, x1, y1) of the people `who` at t seconds: each person's detection nearest in time, if
        within tol seconds (pose files skip frames; a person the tracker lost for longer gets no box)."""
        out = []
        for i in who:
            tt, bb = self.tracks.get(int(i), (None, None))
            if tt is None:
                continue
            j = int(np.searchsorted(tt, t))
            k = min((k for k in (j - 1, j) if 0 <= k < len(tt)), key=lambda k: abs(tt[k] - t))
            if abs(tt[k] - t) <= tol and np.isfinite(bb[k]).all():
                out.append(bb[k])
        return out


def draw_boxes(img, rects, max_side, pad=0.06):
    """A copy of the frame with a red rectangle around each box. The line is about 2.5 pixels wide once the frame
    is resized to max_side and is drawn outside the box with a small gap, so it never covers the person (people
    are often only a few pixels wide at that size). Two people who touch or stand within half a body width of
    each other get one rectangle around both, so no line runs through the space between them (where a grab or
    a snatch happens)."""
    import cv2

    img = img.copy()
    h, w = img.shape[:2]
    th = max(2, int(round(2.5 * max(h, w) / max_side)))
    rects = [np.asarray(r, float) for r in rects]
    if len(rects) == 2:
        (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = rects
        near_x = max(bx0 - ax1, ax0 - bx1, 0.0) <= max(0.25 * ((ax1 - ax0) + (bx1 - bx0)), 3 * th)
        near_y = max(by0 - ay1, ay0 - by1, 0.0) <= max(0.25 * ((ay1 - ay0) + (by1 - by0)), 3 * th)
        if near_x and near_y:
            rects = [np.array([min(ax0, bx0), min(ay0, by0), max(ax1, bx1), max(ay1, by1)])]
    for x0, y0, x1, y1 in rects:
        gx, gy = max(pad * (x1 - x0), 0.5 * th) + th / 2, max(pad * (y1 - y0), 0.5 * th) + th / 2
        a = (int(round(max(x0 - gx, th / 2))), int(round(max(y0 - gy, th / 2))))
        b = (int(round(min(x1 + gx, w - 1 - th / 2))), int(round(min(y1 + gy, h - 1 - th / 2))))
        if b[0] - a[0] >= 2 and b[1] - a[1] >= 2:
            cv2.rectangle(img, a, b, (0, 0, 255), th)
    return img


def to_image(img, box, max_side):
    import cv2
    from PIL import Image

    if box is not None and np.isfinite(box).all():
        x0, y0, x1, y1 = [int(round(v)) for v in box]
        h, w = img.shape[:2]
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, max(x1, x0 + 2)), min(h, max(y1, y0 + 2))
        if x1 - x0 >= 8 and y1 - y0 >= 8:              # a crop outside the frame: keep the whole frame
            img = img[y0:y1, x0:x1]
    h, w = img.shape[:2]
    s = max_side / max(h, w)
    if abs(s - 1) > 1e-3:
        img = cv2.resize(img, (max(2, int(w * s)), max(2, int(h * s))),
                         interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    return Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))


class VLM:
    def __init__(self, path, check_n=3):
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor

        self.torch = torch
        self.dev = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = AutoModelForImageTextToText.from_pretrained(path, dtype=torch.bfloat16, device_map=self.dev).eval()
        self.processor = AutoProcessor.from_pretrained(path)
        tok = self.processor.tokenizer
        self.tok = tok
        self.yes, self.no = answer_ids(tok, ["Yes", " Yes", "yes"]), answer_ids(tok, ["No", " No", "no"])
        self.use_cache, self.check_left, self.max_diff, self.diffs = True, check_n, 0.0, []
        self.templates, self.last_tokens = {}, 0

    def template(self, n):
        if n not in self.templates:
            msgs = [{"role": "user", "content": [{"type": "image"} for _ in range(n)] + [{"type": "text", "text": MARK}]}]
            try:
                text = self.processor.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True,
                                                          enable_thinking=False)
            except TypeError:
                text = self.processor.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
            pre, post = text.split(MARK)
            self.templates[n] = (pre, post)
        return self.templates[n]

    def _p(self, logits):
        two = self.torch.stack([logits[self.yes].max(), logits[self.no].max()])
        return self.torch.softmax(two.float(), 0)[0].item()

    def _forward(self, **kw):
        try:
            return self.model(**kw, logits_to_keep=1)
        except TypeError:
            return self.model(**kw)

    def _h(self, o):
        """The final hidden state at the answer position (what the answer logits are read from)."""
        return o.hidden_states[-1][0, -1].float().cpu().numpy().astype(np.float16)

    def full(self, frames, questions, feats=()):
        pre, post = self.template(len(frames))
        out, hs = [], []
        for i, q in enumerate(questions):
            inputs = self.processor(text=[pre + q + SUFFIX + post], images=frames, return_tensors="pt").to(self.dev)
            hk = {"output_hidden_states": True} if i in feats else {}
            with self.torch.no_grad():
                o = self._forward(**inputs, **hk)
            out.append(self._p(o.logits[0, -1]))
            hs.append(self._h(o) if hk else None)
        return out, hs

    def cached(self, frames, questions, feats=()):
        torch = self.torch
        pre, post = self.template(len(frames))
        inputs = self.processor(text=[pre], images=frames, return_tensors="pt").to(self.dev)
        L = inputs["input_ids"].shape[1]
        self.last_tokens = L
        out, hs = [], []
        with torch.no_grad():
            cache = self._forward(**inputs, use_cache=True).past_key_values
            for i, q in enumerate(questions):
                hk = {"output_hidden_states": True} if i in feats else {}
                ids = self.tok(q + SUFFIX + post, add_special_tokens=False, return_tensors="pt").input_ids.to(self.dev)
                n = ids.shape[1]
                # No attention mask (one unpadded sequence): with a full-length mask, transformers 5.20 builds
                # positions for the whole sequence instead of the new tokens; without it they continue from the
                # cache length plus the image offset (rope_deltas), as in generation.
                kw = dict(input_ids=ids, past_key_values=copy.deepcopy(cache), use_cache=True, **hk)
                try:
                    o = self._forward(**kw, cache_position=torch.arange(L, L + n, device=self.dev))
                except TypeError:                       # versions without cache_position: inferred from the cache
                    kw["past_key_values"] = copy.deepcopy(cache)
                    o = self._forward(**kw)
                out.append(self._p(o.logits[0, -1]))
                hs.append(self._h(o) if hk else None)
        return out, hs

    def ask(self, frames, questions, feats=()):
        """P(yes) of every question, and the hidden state of the questions whose index is in feats (else None)."""
        if not self.use_cache:
            return self.full(frames, questions, feats)
        try:
            got, hs = self.cached(frames, questions, feats)
        except Exception as e:                          # any failure of the cached pass: full passes from now on
            if "out of memory" in repr(e).lower():      # not the cache's fault: this window is skipped by the caller
                raise
            print(f"cached pass failed ({e!r}): every question gets a full pass from now on", flush=True)
            self.use_cache = False
            return self.full(frames, questions, feats)
        if self.check_left > 0:
            self.check_left -= 1
            ref, rh = self.full(frames, questions, feats)
            # bfloat16 rounding alone moved P(yes) by up to 0.031 on 15 Nov (cached vs full pass), so the check
            # fails only on a real disagreement: one answer off by more than 0.1, or 0.03 on average.
            dd = np.abs(np.array(got) - np.array(ref))
            self.diffs += list(dd)
            d = float(dd.max())
            self.max_diff = max(self.max_diff, d)
            print(f"cache check: largest difference {d:.4f}, mean so far {np.mean(self.diffs):.4f} "
                  f"(cached {np.round(got, 3)}, full {np.round(ref, 3)})", flush=True)
            if d > 0.1 or (self.check_left == 0 and np.mean(self.diffs) > 0.03):
                print("cache check FAILED: every question gets a full pass from now on", flush=True)
                self.use_cache = False
                return ref, rh
        return got, hs


class Fake:
    """Deterministic scores without a model (tests and CPU checks of the plumbing)."""
    use_cache, max_diff, last_tokens = True, 0.0, 0

    def ask(self, frames, questions, feats=()):
        key = sum(int(np.asarray(f).mean() * 1000) for f in frames)
        ps = [(zlib.crc32(f"{key}|{q}".encode()) % 10000) / 10000 for q in questions]
        hs = [np.array([(zlib.crc32(f"{key}|{q}|{j}".encode()) % 2000) / 1000 - 1 for j in range(12)], np.float16)
              if i in feats else None for i, q in enumerate(questions)]
        return ps, hs


def load_targets(paths, keep):
    out = []
    for p in paths:
        for t in pickle.load(open(p, "rb")):
            if keep is None or t["video"] in keep:
                out.append(t)
    return out


MODELS = {}


def get_vlm(a):
    """One model per process: --plan runs several footage sets with a single load."""
    key = "fake" if a.fake else a.model
    if key not in MODELS:
        MODELS[key] = Fake() if a.fake else VLM(a.model, a.check_cache)
        if not a.fake:
            print(f"prompt ends with {MODELS[key].template(8)[1]!r} (the answer must be the next token)", flush=True)
    return MODELS[key]


def parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", help="local folder with the model weights")
    ap.add_argument("--fake", action="store_true", help="no model: deterministic scores (tests)")
    ap.add_argument("--targets", nargs="+", help="target files from vlm_targets.py")
    ap.add_argument("--videos")
    ap.add_argument("--video-prefix", default="")
    ap.add_argument("--folder-in-id", action="store_true")
    ap.add_argument("--ids", nargs="*", default=[], help="only these video ids (files, one per line)")
    ap.add_argument("--min-score", type=float, default=float("-inf"), help="pair windows: skeleton score at least")
    ap.add_argument("--single-min-motion", type=float, default=float("inf"),
                    help="single-person windows: motion at least (default: none)")
    ap.add_argument("--nobody", action="store_true", help="also windows with nobody in view")
    ap.add_argument("--variants", nargs="+", default=["full:std"], help="view:plan, e.g. full:std crop:fast")
    ap.add_argument("--questions", nargs="+", default=list(QUESTIONS), choices=list(ALL_QUESTIONS))
    ap.add_argument("--poses", help="box view: pose root of this footage set (the one vlm_targets.py read)")
    ap.add_argument("--max-side", type=int, default=448)
    ap.add_argument("--sample", type=int, default=0, help="a fixed random sample of the windows (0 = all)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--reuse", nargs="*", default=[], help="earlier output folders: answers there are copied")
    ap.add_argument("--min-prev", help="VIEW_PLAN/QUESTION:VALUE: only windows whose earlier answer is at least VALUE")
    ap.add_argument("--prev", nargs="*", default=[], help="folders with the earlier answers (default: --reuse)")
    ap.add_argument("--feats", nargs="*", default=[], help="questions whose final hidden state is saved too")
    ap.add_argument("--hours", type=float, default=0.0, help="stop after this long and save (0 = no limit)")
    ap.add_argument("--block", type=int, default=200)
    ap.add_argument("--feat-every", type=int, default=5, help="the hidden states are saved every this many blocks "
                    "(1 = with every block: a job cut at its time limit then loses at most one block)")
    ap.add_argument("--check-cache", type=int, default=5)
    ap.add_argument("--out", help="output folder")
    ap.add_argument("--plan", help="file: one line of per-set options (--targets ... --out ...) per run; the "
                    "options on the command line apply to every line, and the model is loaded once")
    return ap


def main():
    ap = parser()
    a = ap.parse_args()
    if a.plan:
        import shlex
        base = sys.argv[1:]
        i = base.index("--plan")
        base = base[:i] + base[i + 2:]
        lines = [l for l in open(a.plan).read().splitlines() if l.strip() and not l.lstrip().startswith("#")]
        for line in lines:
            sub = ap.parse_args(base + shlex.split(line))
            print(f"== {line}", flush=True)
            run(sub)
        return
    run(a)


def run(a):
    if not (a.targets and a.out):
        sys.exit("--targets and --out are needed (on the command line or in each --plan line)")
    variants = [tuple(v.split(":")) for v in a.variants]
    for view, plan in variants:
        if view not in VIEWS or plan not in PLANS:
            sys.exit(f"unknown variant {view}:{plan} (views {VIEWS}, plans {list(PLANS)})")
    names = [f"{v}_{p}" for v, p in variants]
    # the questions of each view x plan: those that mention the red boxes are asked on the box view only
    qs_of = {n: [q for q in a.questions if q not in BOX_QUESTIONS or v == "box"] for (v, _), n in zip(variants, names)}
    asked = [(n, q) for n in names for q in qs_of[n]]
    poses_of = {}
    if any(v == "box" for v, _ in variants):
        if not a.poses:
            sys.exit("the box view needs --poses (the pose root vlm_targets.py read for this footage set)")
        poses_of = pose_index(a.poses, a.video_prefix, a.folder_in_id)

    keep = {l.strip() for f in a.ids for l in open(f) if l.strip()} or None
    targets = load_targets(a.targets, keep)
    if poses_of and not all("who" in t for t in targets):
        sys.exit("the box view needs target files with 'who' (made by vlm_targets.py from 25 Nov on)")
    files = find_videos(a.videos, a.video_prefix, a.folder_in_id)
    todo = []
    for vi, t in enumerate(targets):
        if t["video"] not in files:
            continue
        k = np.asarray(t["kind"])
        ok = ((k == PAIR) & (np.asarray(t["skel"]) >= a.min_score)) | \
             ((k == SINGLE) & (np.asarray(t["motion"]) >= a.single_min_motion)) | ((k == NOBODY) & a.nobody)
        todo += [(vi, wi) for wi in np.flatnonzero(ok)]
    missing = sorted({t["video"] for t in targets} - set(files))
    if missing:
        print(f"warning: no raw video for {len(missing)} ids, e.g. {missing[:3]}")
    rng = np.random.default_rng(a.seed)
    if a.sample and len(todo) > a.sample:
        todo = [todo[i] for i in sorted(rng.choice(len(todo), a.sample, replace=False))]
    out = {(n, q): [dict(video=t["video"], t0=np.asarray(t["t0"]), t1=np.asarray(t["t1"]),
                         scores=np.full(len(t["t0"]), np.nan)) for t in targets] for n, q in asked}
    n_old = 0
    for d in a.reuse:                                   # answers already given: copied, not asked again
        for n, q in asked:
            p = pathlib.Path(d) / n / f"{q}.pkl"
            if not p.exists():
                continue
            old = {(v["video"], round(float(t), 2)): float(s) for v in pickle.load(open(p, "rb"))
                   for t, s in zip(v["t0"], v["scores"]) if np.isfinite(s)}
            for vi, wi in todo:
                key = (targets[vi]["video"], round(float(targets[vi]["t0"][wi]), 2))
                if key in old and not np.isfinite(out[n, q][vi]["scores"][wi]):
                    out[n, q][vi]["scores"][wi] = old[key]
                    n_old += 1

    def wkey(vi, wi):
        return targets[vi]["video"], round(float(targets[vi]["t0"][wi]), 2)

    if a.min_prev and a.min_prev != "none":             # the second look: only where the earlier answer said "maybe"
        spec, _, val = a.min_prev.rpartition(":")
        pn, _, pq = spec.partition("/")
        prev = {}
        for d in (a.prev or a.reuse):
            p = pathlib.Path(d) / pn / f"{pq}.pkl"
            if p.exists():
                prev.update({(v["video"], round(float(t), 2)): float(s) for v in pickle.load(open(p, "rb"))
                             for t, s in zip(v["t0"], v["scores"]) if np.isfinite(s)})
        n_all, n_ans = len(todo), sum(wkey(vi, wi) in prev for vi, wi in todo)
        todo = [(vi, wi) for vi, wi in todo if prev.get(wkey(vi, wi), -np.inf) >= float(val)]
        print(f"--min-prev {a.min_prev}: {len(todo)} of {n_all} windows ({n_ans} with an earlier answer) are at or "
              f"above the value", flush=True)
    feat_qs = {n: [q for q in qs_of[n] if q in a.feats] for n in names}
    feat = {(n, q): {} for n in names for q in feat_qs[n]}       # (view_plan, question) -> {window key: vector}
    want = {wkey(vi, wi) for vi, wi in todo} if feat else set()
    for d in a.reuse:                                   # hidden states saved before
        for n, q in feat:
            p = pathlib.Path(d) / n / f"feats_{q}.npz"
            if p.exists():
                z = np.load(p, allow_pickle=False)
                for v, t, x in zip(z["video"], z["t0"], z["X"]):
                    if (str(v), round(float(t), 2)) in want:
                        feat[n, q].setdefault((str(v), round(float(t), 2)), x)

    def open_views(vi, wi):                             # view x plans of this window with something still to get
        k = wkey(vi, wi)
        return [n for n in names if not all(np.isfinite(out[n, q][vi]["scores"][wi]) for q in qs_of[n])
                or any(k not in feat[n, q] for q in feat_qs[n])]

    if a.reuse:
        todo = [(vi, wi) for vi, wi in todo if open_views(vi, wi)]
        print(f"{n_old} answers copied from --reuse; {len(todo)} windows left", flush=True)
    # Videos in a fixed random order, each video's windows in time order: every video is read once, forwards,
    # and a run stopped by --hours has checked a random subset of the videos.
    vorder = {vi: r for r, vi in enumerate(rng.permutation(len(targets)))}
    todo.sort(key=lambda x: (vorder[x[0]], x[1]))
    print(f"{len(todo)} windows x {len(names)} view/plan(s) x {len(a.questions)} question(s)"
          + (" (views already answered by --reuse are not asked again)" if a.reuse else ""), flush=True)

    outdir = pathlib.Path(a.out)
    for n in names:
        (outdir / n).mkdir(parents=True, exist_ok=True)

    def save(with_feats=True):
        for (n, q), vids in out.items():
            save_scores(outdir / n / f"{q}.pkl", vids)
        for (n, q), d in (feat.items() if with_feats else ()):
            if d:
                ks = sorted(d)
                tmp = outdir / n / f"feats_{q}.tmp.npz"   # written whole, then renamed: a killed job cannot cut it
                np.savez_compressed(tmp, video=np.array([k[0] for k in ks]),
                                    t0=np.array([k[1] for k in ks]), X=np.stack([d[k] for k in ks]))
                os.replace(tmp, outdir / n / f"feats_{q}.npz")

    if not todo:                                        # everything reused: no model needed
        save()
        print(f"nothing left to ask -> {outdir}")
        return
    vlm = get_vlm(a)

    stop = threading.Event()
    jobs = queue.Queue(maxsize=8)
    t_read = [0.0]
    marked = dict(windows=0, unmarked=0, no_pose_file=0)        # box view: windows with / without a rectangle

    def producer():                                     # reads, crops and marks frames while the GPU works
        reader, cur, marks = None, None, None
        try:
            for vi, wi in todo:
                if stop.is_set():
                    break
                t = targets[vi]
                if t["video"] != cur:
                    if reader:
                        reader.close()
                    reader, cur, marks = Reader(files[t["video"]]), t["video"], None
                    if t["video"] in poses_of:
                        try:
                            marks = Marks(poses_of[t["video"]])
                        except Exception as e:
                            print(f"pose file of {t['video']} failed: {e!r}", flush=True)
                tic = time.perf_counter()
                dur = reader.n / reader.fps if reader.n else 0.0
                t0, t1 = float(t["t0"][wi]), float(t["t1"][wi])
                imgs, need = {}, open_views(vi, wi)
                for (view, plan), n in zip(variants, names):
                    if n not in need:                   # every question of this view was answered before
                        continue
                    frames, n_marked = [], 0
                    try:
                        idx = [int(round(x * reader.fps)) for x in plan_times(t0, t1, plan, dur)]
                        box = None if view != "crop" else (t["box_long"][wi] if PLANS[plan][0] > 0 else t["box"][wi])
                        who = [int(i) for i in t["who"][wi] if int(i) >= 0] if view == "box" else []
                        for i in idx:
                            i = min(i, max(reader.n - 1, 0)) if reader.n else i
                            img = reader.get(i)
                            if img is not None:
                                rects = marks.at(who, i / reader.fps) if (who and marks) else []
                                if rects:
                                    img, n_marked = draw_boxes(img, rects, a.max_side), n_marked + 1
                                frames.append(to_image(img, box, a.max_side * SIDE.get(view, 1)))
                    except Exception as e:              # one bad window is skipped (left NaN), not the run
                        print(f"frames of {t['video']} at {t0:.1f} s ({n}) failed: {e!r}", flush=True)
                        frames = []
                    imgs[n] = frames
                    if view == "box":
                        marked["windows"] += 1
                        marked["unmarked"] += n_marked == 0
                        marked["no_pose_file"] += marks is None
                t_read[0] += time.perf_counter() - tic
                jobs.put((vi, wi, imgs))
        finally:
            if reader:
                reader.close()
            jobs.put(None)

    th = threading.Thread(target=producer, daemon=True)
    start = time.perf_counter()
    th.start()
    done, t_model, empty, failed = 0, 0.0, 0, 0
    n_asked = {n: 0 for n in names}                     # windows on which each view x plan went to the model
    t_view, tokens = {n: 0.0 for n in names}, {}        # model seconds and prompt tokens (first window) per view
    while True:
        item = jobs.get()
        if item is None:
            break
        vi, wi, imgs = item
        tic = time.perf_counter()
        for n in imgs:
            if len(imgs[n]) < 2:
                empty += 1
                continue
            tv = time.perf_counter()
            try:
                ps, hs = vlm.ask(imgs[n], [ALL_QUESTIONS[q] for q in qs_of[n]],
                                 [i for i, q in enumerate(qs_of[n]) if q in feat_qs[n]])
            except Exception as e:                      # e.g. out of GPU memory on one window: skip it (NaN)
                failed += 1
                print(f"model failed on {targets[vi]['video']} window {wi} ({n}): {e!r}", flush=True)
                try:
                    import torch
                    torch.cuda.empty_cache()
                except ImportError:
                    pass
                if failed > 25:
                    raise
                continue
            n_asked[n] += 1
            t_view[n] += time.perf_counter() - tv
            if n not in tokens and vlm.last_tokens:
                tokens[n] = int(vlm.last_tokens)
                print(f"{n}: {tokens[n]} prompt tokens before the question ({len(imgs[n])} frames)", flush=True)
            for q, p, h in zip(qs_of[n], ps, hs):
                out[n, q][vi]["scores"][wi] = p
                if h is not None:
                    feat[n, q][wkey(vi, wi)] = h
        t_model += time.perf_counter() - tic
        done += 1
        if done % 50 == 0 or done == len(todo):
            el = time.perf_counter() - start
            print(f"[{done}/{len(todo)}] {el / done:.2f} s per window (model {t_model / done:.2f}, "
                  f"reading {t_read[0] / done:.2f})", flush=True)
        if done % a.block == 0:
            save(with_feats=done % (max(a.feat_every, 1) * a.block) == 0)   # the hidden states are larger
        if a.hours and time.perf_counter() - start > a.hours * 3600:
            print(f"time budget of {a.hours} h reached after {done} windows", flush=True)
            stop.set()
            while jobs.get() is not None:               # let the reader finish its current window and stop
                pass
            break
    save()
    el = time.perf_counter() - start
    info = dict(windows=done, of=len(todo), seconds=el, s_per_window=el / max(done, 1),
                model_s_per_window=t_model / max(done, 1), read_s_per_window=t_read[0] / max(done, 1),
                variants=names, asked_per_view=n_asked, questions=a.questions, cache=vlm.use_cache,
                model_s_per_view={n: t_view[n] / max(n_asked[n], 1) for n in names}, tokens_per_view=tokens,
                feats=a.feats, min_prev=a.min_prev,
                cache_max_diff=vlm.max_diff,
                model=a.model or "fake", unreadable=empty, model_failures=failed)
    if marked["windows"]:
        info["box_view"] = marked
        print(f"box view: {marked['windows']} windows, {marked['unmarked']} with no rectangle in any frame "
              f"({marked['no_pose_file']} without a pose file): there the model saw the plain frame", flush=True)
    try:
        import torch
        if torch.cuda.is_available():
            info["peak_gb"] = torch.cuda.max_memory_allocated() / 2**30
    except ImportError:
        pass
    (outdir / f"timing_{'+'.join(names)}.json").write_text(json.dumps(info, indent=1))
    print(f"done: {done}/{len(todo)} windows in {el / 60:.1f} min ({info['s_per_window']:.2f} s each, "
          f"{el / 3600:.2f} GPU-hours) -> {outdir}" + (f"; peak GPU memory {info['peak_gb']:.1f} GB" if "peak_gb" in info else ""))


if __name__ == "__main__":
    main()
