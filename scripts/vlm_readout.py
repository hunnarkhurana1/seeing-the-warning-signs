"""A small trained read-out on top of the frozen VLM (26 Nov): "teaching the checker" without touching its weights.

The quick look (whole frame, 4 s, snatching question) has answered every window; windows it answered at --tau or
more got a second look (--view, six questions; the hidden state at the answer position of two questions was saved
too). This script turns the second look into one score per window, in several ways:

  not trained
    look_snatch     the second look's snatching answer
    look_contrast   its snatching question that names the innocent look-alike
    look_agree      min(snatching, general question): both must say yes (the 24 Nov "agree" idea, one model)
    look_notord     1 - P(yes) of the "ordinary scene?" question
    look_mean2      the mean (of logits) of look_contrast and look_notord
                    (these two were added after the pilot's validation table, where "not ordinary" was the best
                    single answer in every view: 53 of 65 at the 98% line against 50 for snatching; no full-run
                    or test result had been seen)
  trained (logistic regression; the VLM itself is never trained)
    read1x, read1   level 1: on the answers (logit of the quick answer and of the six second-look answers)
    read2x, read2   level 2: the same plus the 32 main directions (PCA) of the saved hidden states
  Training data: our ExtrAnom training clips (never the validation or test clips). Positives: windows of incident
  clips that got a second look (a clip is labelled, not a window: after a first fit, only each clip's two
  highest-scoring windows stay positive). Negatives: windows of the normal training clips that the quick look
  answered at --tau-neg or more (0.1: the read-out only ever judges windows the quick look found suspicious, so
  it is trained on that kind of window; a little below --tau to have enough of them).
    ...x  nothing else (no CCTV footage in training).
    read1, read2 also use normal CCTV windows that got a second look as negatives: MEVA 12 Mar, IITB-Corridor
          (outside its labelled anomalies) and the street's validation half of this fold. That footage also sets
          the alarm lines, so it is cross-fitted: its videos are split into --k groups (MEVA by camera), each
          group is scored by a model that never saw it, and everything else (validation clips, all test data) by
          the average of the k models. The street test half, MEVA 13 Mar, the thefts and the ExtrAnom validation
          and test clips are never trained on.
  Half of the negative weight is on the normal ExtrAnom clips, so "looks like a web clip" alone cannot pass as
  "incident"; whether a read-out learnt behaviour or the source shows on the Snatch thefts (raw CCTV, test only).
    read1f, read2f (26 Nov, --extra-neg; decided after the BEHAVE result, where read2 raised false alarms while
          people met, walked together and split up): as read1 / read2, plus a third kind of negative: windows
          (quick answer at --tau-neg or more) of the harmless clips listed in --extra-neg-ids, from the part
          named by --extra-neg (AIRTLab hugs and high fives, CAVIAR meeting and walking together:
          scripts/friendly_setup.py, its "fit" half). They carry --extra-share of the negative weight (a third:
          the three kinds of negative weigh the same), each clip the same, and are in every one of the k models;
          the part's other clips (the "held" half) are never trained on.

Output: OUT/<name>/<part>.pkl (shared score format: the score of a window that got a second look, 0 for a window
the quick look rejected, NaN for a window the VLM never saw), ready for scripts/combine_scores.py --mode gate.

  python scripts/vlm_readout.py --view full_long --part val_scores=LOOK/extranom:QUICK/extranom ... \
      --train LOOK/train --labels $L/extranom_incidents.csv --train-ids train.txt --snatch-val-ids A.txt \
      --snatch-labels $L/snatch_incidents.csv --iitb-ignore $L/iitb_ignore.csv --fold A --out $LK/scores
"""
import argparse
import pathlib
import pickle
import re
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from warning_signs.evaluation import read_spans, save_scores  # noqa: E402

QUESTIONS = ["snatching", "snatch_contrast", "combined", "contact", "assault", "ordinary"]
FEAT_QS = ["combined", "snatching"]
FOOTAGE = ("meva0312", "iitb", "snatch")                 # parts whose normal windows may be training negatives


def answers(folder, question):
    p = pathlib.Path(folder) / f"{question}.pkl"
    if not p.exists():
        return {}
    return {(v["video"], round(float(t), 2)): float(s) for v in pickle.load(open(p, "rb"))
            for t, s in zip(v["t0"], v["scores"]) if np.isfinite(s)}


def hidden(folder):
    """{window key: the saved hidden states of FEAT_QS, one after the other, each scaled to length 1}."""
    parts = []
    for q in FEAT_QS:
        p = pathlib.Path(folder) / f"feats_{q}.npz"
        if not p.exists():
            return {}
        z = np.load(p, allow_pickle=False)
        x = z["X"].astype(np.float32)
        x /= np.linalg.norm(x, axis=1, keepdims=True) + 1e-9
        parts.append({(str(v), round(float(t), 2)): r for v, t, r in zip(z["video"], z["t0"], x)})
    keys = set(parts[0]).intersection(*parts[1:])
    return {k: np.concatenate([p[k] for p in parts]) for k in keys}


def logit(p):
    p = np.clip(np.asarray(p, float), 1e-3, 1 - 1e-3)
    return np.log(p / (1 - p))


def fit_lr(X, y, w, lam, iters=60):
    """Weighted logistic regression with an L2 penalty (Newton steps with step halving). Returns (beta, bias)."""
    n, d = X.shape
    Xb = np.c_[X, np.ones(n)]
    pen = np.r_[np.full(d, lam), 0.0]
    beta = np.zeros(d + 1)

    def loss(b):
        z = Xb @ b
        return float(np.sum(w * (np.logaddexp(0, z) - y * z)) + 0.5 * np.sum(pen * b * b))
    cur = loss(beta)
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(Xb @ beta, -30, 30)))
        g = Xb.T @ (w * (p - y)) + pen * beta
        H = (Xb * (w * p * (1 - p))[:, None]).T @ Xb + np.diag(pen) + 1e-8 * np.eye(d + 1)
        step = np.linalg.solve(H, g)
        t = 1.0
        while t > 1e-4 and loss(beta - t * step) > cur:
            t /= 2
        beta = beta - t * step
        new = loss(beta)
        if cur - new < 1e-9:
            break
        cur = new
    return beta[:-1], float(beta[-1])


def pca(X, k, seed=0):
    """Mean, the k main directions and their standard deviations (randomised SVD: X is n x 8,000 or so)."""
    X = np.asarray(X, np.float64)
    mu = X.mean(0)
    Xc = X - mu
    k = max(1, min(k, X.shape[1], len(X) - 1))
    rng = np.random.default_rng(seed)
    Q = np.linalg.qr(Xc @ rng.standard_normal((X.shape[1], min(k + 10, X.shape[1]))))[0]
    for _ in range(3):
        Q = np.linalg.qr(Xc @ (Xc.T @ Q))[0]
    _, sv, vt = np.linalg.svd(Q.T @ Xc, full_matrices=False)
    return mu, vt[:k], sv[:k] / np.sqrt(max(len(X) - 1, 1)) + 1e-9


class Model:
    """Standardise -> (PCA of the hidden states) -> logistic regression."""

    def __init__(self, level, lam, n_pc=32, like=None):
        self.level, self.lam, self.n_pc = level, lam, n_pc
        if like is not None and level == 2:               # the second round keeps the first round's directions
            self.h_mean, self.comp, self.h_scale = like.h_mean, like.comp, like.h_scale

    def _design(self, A, Hs, fit=False):
        X = A
        if self.level == 2:
            if fit and not hasattr(self, "comp"):
                self.h_mean, self.comp, self.h_scale = pca(Hs, self.n_pc)
            X = np.c_[A, (np.asarray(Hs, np.float64) - self.h_mean) @ self.comp.T / self.h_scale]
        if fit:
            self.mu, self.sd = X.mean(0), X.std(0) + 1e-6
        return (X - self.mu) / self.sd

    def fit(self, A, Hs, y, w):
        X = self._design(A, Hs, fit=True)
        self.beta, self.bias = fit_lr(X, y, w, self.lam)
        return self

    def score(self, A, Hs):
        if not len(A):
            return np.zeros(0)
        return self._design(A, Hs) @ self.beta + self.bias


def camera(video):
    m = re.search(r"(?<![A-Za-z0-9])G\d{3}(?![0-9])", video)        # MEVA camera id, else the video itself
    return m.group(0) if m else video


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--view", required=True, help="the second look's view_plan, e.g. full_long")
    ap.add_argument("--quick", default="full_std/snatching")
    ap.add_argument("--part", action="append", required=True, help="NAME=LOOKDIR:QUICKDIR (val_scores, test_scores, "
                    "meva0312, iitb, meva, snatch)")
    ap.add_argument("--train", nargs="+", required=True, help="folder(s) with the training clips' second look")
    ap.add_argument("--train-quick", required=True, help="folder with the training clips' quick answers")
    ap.add_argument("--labels", required=True, help="ExtrAnom incident CSV")
    ap.add_argument("--train-ids", nargs="+", required=True)
    ap.add_argument("--snatch-labels", required=True)
    ap.add_argument("--snatch-val-ids", required=True, help="street videos of this fold's validation half")
    ap.add_argument("--iitb-ignore")
    ap.add_argument("--tau", type=float, default=0.2)
    ap.add_argument("--tau-neg", type=float, default=0.1, help="normal training clips: windows the quick look "
                    "answered at this or more are negatives")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--lam1", type=float, default=1.0)
    ap.add_argument("--lam2", type=float, default=30.0)
    ap.add_argument("--extra-neg", help="name of a --part whose clips in --extra-neg-ids are harmless training negatives")
    ap.add_argument("--extra-neg-ids", nargs="+", default=[])
    ap.add_argument("--extra-share", type=float, default=1 / 3, help="share of the negative weight on the extra negatives")
    ap.add_argument("--fold", default="A")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    qv, qq = a.quick.split("/")
    cls = {v: (s[0][2].lower() or "incident") for v, s in read_spans([a.labels]).items()}
    thefts = set(read_spans([a.snatch_labels]))
    sval = {l.strip() for l in open(a.snatch_val_ids) if l.strip()}
    ignore = read_spans([a.iitb_ignore]) if a.iitb_ignore else {}
    train_ids = {l.strip() for f in a.train_ids for l in open(f) if l.strip()}

    def load(look, quickdir):
        """One footage set: quick answers, second-look answers, hidden states, and the window list."""
        looks = [look] if isinstance(look, (str, pathlib.Path)) else list(look)
        q = answers(pathlib.Path(quickdir) / qv, qq)
        ans = {n: {} for n in QUESTIONS}
        h = {}
        for lk in looks:
            for n in QUESTIONS:
                ans[n].update(answers(pathlib.Path(lk) / a.view, n))
            h.update(hidden(pathlib.Path(lk) / a.view))
        looked = sorted(set.intersection(*(set(ans[n]) for n in QUESTIONS)) & set(q))
        A = np.array([[logit(q[k])] + [logit(ans[n][k]) for n in QUESTIONS] for k in looked]).reshape(len(looked), 1 + len(QUESTIONS))
        H, missing = None, 0
        if h:
            dim = len(next(iter(h.values())))
            missing = sum(1 for k in looked if k not in h)
            H = np.stack([h.get(k, np.zeros(dim, np.float32)) for k in looked]) if looked else np.zeros((0, dim), np.float32)
        return dict(quick=q, ans=ans, looked=looked, A=A, H=H, no_h=missing, quickdir=quickdir)

    parts = {}
    for spec in a.part:
        name, _, rest = spec.partition("=")
        look, _, quickdir = rest.partition(":")
        parts[name] = load(look, quickdir)
        d = parts[name]
        late = sum(1 for k, v in d["quick"].items() if v >= a.tau) - sum(1 for k in d["looked"] if d["quick"][k] >= a.tau)
        print(f"{name}: {len(d['quick'])} windows with a quick answer, {len(d['looked'])} with a second look"
              + (f"; WARNING: {late} windows at or above {a.tau:g} have no second look (they count as no)" if late else "")
              + ("" if d["H"] is not None else "; no hidden states")
              + (f"; {d['no_h']} second-look windows without a hidden state (zeros)" if d["no_h"] else ""), flush=True)
    tr = load(a.train, a.train_quick)
    have_h = tr["H"] is not None and all(p["H"] is not None for p in parts.values())

    # ---- training windows of the ExtrAnom training clips
    tk = [k for k in tr["looked"] if k[0] in train_ids and cls.get(k[0], "normal") != "stalking"]
    pos = [i for i, k in enumerate(tk) if cls.get(k[0], "normal") != "normal" and tr["quick"][k] >= a.tau]
    neg = [i for i, k in enumerate(tk) if cls.get(k[0], "normal") == "normal" and tr["quick"][k] >= a.tau_neg]
    idx = {k: i for i, k in enumerate(tr["looked"])}
    EA = tr["A"][[idx[k] for k in tk]] if tk else np.zeros((0, 1 + len(QUESTIONS)))
    EH = tr["H"][[idx[k] for k in tk]] if have_h else None
    pos_clip = np.array([tk[i][0] for i in pos])
    neg_clip = np.array([tk[i][0] for i in neg])
    print(f"training clips: {len(set(pos_clip))} incident clips with {len(pos)} second-look windows, "
          f"{len(set(neg_clip))} normal clips with {len(neg)} windows", flush=True)
    if len(set(pos_clip)) < 2 or not len(neg):
        sys.exit("too few training clips with a second look")

    # ---- CCTV footage that may be a training negative (validation footage only), in k groups
    foot = []                                            # (part, row in that part's looked list, group)
    for name in FOOTAGE:
        if name not in parts:
            continue
        d = parts[name]
        for i, k in enumerate(d["looked"]):
            vid = k[0]
            if d["quick"][k] < a.tau or vid in thefts or (name == "snatch" and vid not in sval):
                continue
            if any(e > k[1] and s < k[1] + 4.0 for s, e, _ in ignore.get(vid, [])):
                continue
            foot.append((name, i, camera(vid)))
    groups = sorted({g for _, _, g in foot})
    rng = np.random.default_rng(a.seed)
    fold_of = {g: int(f) for g, f in zip(rng.permutation(groups), np.arange(len(groups)) % a.k)}
    FA = np.array([parts[n]["A"][i] for n, i, _ in foot]).reshape(len(foot), 1 + len(QUESTIONS))
    FH = None
    if have_h:
        FH = np.stack([parts[n]["H"][i] for n, i, _ in foot]) if foot else np.zeros((0, tr["H"].shape[1]), np.float32)
    ffold = np.array([fold_of[g] for _, _, g in foot], int)
    print(f"normal CCTV windows for training (fold {a.fold}): {len(foot)} in {len(groups)} groups ("
          + ", ".join(f"{n} {sum(1 for x in foot if x[0] == n)}" for n in FOOTAGE) + ")", flush=True)

    # ---- extra harmless negatives (--extra-neg): windows of the listed clips that got a second look
    xrows, x_clip = [], np.zeros(0, str)
    if a.extra_neg:
        if a.extra_neg not in parts:
            sys.exit(f"--extra-neg {a.extra_neg} is not one of the parts")
        xids = {l.strip() for f in a.extra_neg_ids for l in open(f) if l.strip()}
        dx = parts[a.extra_neg]
        xrows = [i for i, k in enumerate(dx["looked"]) if k[0] in xids and dx["quick"][k] >= a.tau_neg]
        x_clip = np.array([dx["looked"][i][0] for i in xrows])
        XA = dx["A"][xrows] if xrows else np.zeros((0, 1 + len(QUESTIONS)))
        XH = dx["H"][xrows] if (have_h and xrows) else None
        print(f"extra harmless negatives ({a.extra_neg}): {len(xids)} clips listed, {len(set(x_clip))} with a window the quick look "
              f"answered at {a.tau_neg:g} or more and a second look, {len(xrows)} windows; share of the negative weight "
              f"{a.extra_share:.2f}", flush=True)

    def train(level, lam, use_foot, keep, extra=False):
        """keep: footage rows used (bool). Returns a fitted Model (two rounds: all positive windows, then top 2).
        extra: the extra harmless negatives join (they carry --extra-share of the negative weight)."""
        extra = extra and len(xrows) > 0

        def weights(pos_rows):
            nf = int(keep.sum()) if use_foot else 0
            y = np.r_[np.ones(len(pos_rows)), np.zeros(len(neg)), np.zeros(nf), np.zeros(len(xrows) if extra else 0)]
            pc = np.array([tk[i][0] for i in pos_rows])
            wp = np.array([1.0 / np.sum(pc == c) for c in pc]) / len(set(pc))
            wn = np.array([1.0 / np.sum(neg_clip == c) for c in neg_clip]) / len(set(neg_clip))
            groups_ = [wn] + ([np.full(nf, 1.0 / nf)] if nf else [])
            rest = 1.0 - (a.extra_share if extra else 0.0)   # the other kinds of negative share the rest equally
            w = np.r_[wp, np.concatenate([rest / len(groups_) * g for g in groups_])]
            if extra:
                we = np.array([1.0 / np.sum(x_clip == c) for c in x_clip]) / len(set(x_clip))
                w = np.r_[w, a.extra_share * we]
            return y, w * len(set(pos_clip))             # the penalty is relative to the number of incident clips

        def data(pos_rows):
            rows = list(pos_rows) + list(neg)
            A_ = EA[rows]
            H_ = EH[rows] if have_h else None
            if use_foot and keep.sum():
                A_ = np.r_[A_, FA[keep]]
                H_ = np.r_[H_, FH[keep]] if have_h else None
            if extra:
                A_ = np.r_[A_, XA]
                H_ = np.r_[H_, XH] if have_h else None
            return A_, H_
        m = Model(level, lam)
        y, w = weights(pos)
        m.fit(*data(pos), y, w)
        s = m.score(EA[pos], EH[pos] if have_h else None)
        top = [i for j, i in enumerate(pos) if np.sum((pos_clip == pos_clip[j]) & (s > s[j])) < 2]
        y, w = weights(top)
        m2 = Model(level, lam, like=m)
        m2.fit(*data(top), y, w)
        return m2

    def write(name, score_of):
        """score_of(part name) -> scores (logits) of that part's looked windows."""
        out = pathlib.Path(a.out) / name
        out.mkdir(parents=True, exist_ok=True)
        for pname, d in parts.items():
            sc = dict(zip(d["looked"], score_of(pname)))
            vids = pickle.load(open(pathlib.Path(d["quickdir"]) / qv / f"{qq}.pkl", "rb"))
            res = []
            for v in vids:
                keys = [(v["video"], round(float(t), 2)) for t in v["t0"]]
                s = np.array([sc[k] if (k in sc and d["quick"].get(k, -1) >= a.tau) else (0.0 if k in d["quick"] else np.nan)
                              for k in keys], float)
                res.append(dict(video=v["video"], t0=v["t0"], t1=v["t1"], scores=s))
            save_scores(out / f"{pname}.pkl", res)

    # ---- the untrained recipes
    def col(d, n):
        return np.array([d["ans"][n][k] for k in d["looked"]])
    write("look_snatch", lambda p: col(parts[p], "snatching"))
    write("look_contrast", lambda p: col(parts[p], "snatch_contrast"))
    write("look_agree", lambda p: np.minimum(col(parts[p], "snatching"), col(parts[p], "combined")) if parts[p]["looked"] else np.zeros(0))
    write("look_notord", lambda p: 1.0 - col(parts[p], "ordinary") if parts[p]["looked"] else np.zeros(0))
    write("look_mean2", lambda p: 1 / (1 + np.exp(-(logit(col(parts[p], "snatch_contrast")) + logit(1.0 - col(parts[p], "ordinary"))) / 2))
          if parts[p]["looked"] else np.zeros(0))

    sig = lambda z: 1 / (1 + np.exp(-np.clip(z, -30, 30)))
    names = ["quick"] + QUESTIONS
    for level, lam in ((1, a.lam1), (2, a.lam2)):
        if level == 2 and not have_h:
            print("no hidden states for every set: level 2 is skipped")
            continue
        none = np.zeros(len(foot), bool)
        mx = train(level, lam, False, none)
        write(f"read{level}x", lambda p: sig(mx.score(parts[p]["A"], parts[p]["H"])))
        models = [train(level, lam, True, ffold != k) for k in range(a.k)] if len(foot) else [mx]
        oof = {}                                         # footage rows -> the model that never saw their group
        for j, (n, i, _) in enumerate(foot):
            oof[n, i] = int(ffold[j])

        def cross(p, models=models):
            d = parts[p]
            if not d["looked"]:
                return np.zeros(0)
            Z = np.stack([m.score(d["A"], d["H"]) for m in models])
            z = Z.mean(0)
            for i in range(len(d["looked"])):
                if (p, i) in oof and len(models) > 1:
                    z[i] = Z[oof[p, i], i]
            return sig(z)
        write(f"read{level}_f{a.fold}", cross)
        if len(xrows):
            mf = [train(level, lam, True, ffold != k, extra=True) for k in range(a.k)] if len(foot) else [train(level, lam, False, none, extra=True)]
            write(f"read{level}f_f{a.fold}", lambda p: cross(p, mf))
            bf = np.mean([m.beta[:len(names)] for m in mf], 0)
            print(f"level {level}: weights of the answers with the extra harmless negatives too: "
                  + ", ".join(f"{n} {x:+.2f}" for n, x in zip(names, bf)), flush=True)
        b = np.mean([m.beta[:len(names)] for m in models], 0)
        print(f"level {level}: weights of the answers (standardised logits; mean of {len(models)} models), with CCTV negatives: "
              + ", ".join(f"{n} {x:+.2f}" for n, x in zip(names, b))
              + " | ExtrAnom only: " + ", ".join(f"{n} {x:+.2f}" for n, x in zip(names, mx.beta[:len(names)])), flush=True)
    print(f"-> {a.out}")


if __name__ == "__main__":
    main()
