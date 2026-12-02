"""Run with:  python -m pytest tests   (or:  python tests/test_pipeline.py)"""
import pathlib
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import synthetic  # noqa: E402
from warning_signs import KP  # noqa: E402
from warning_signs.features import EDGE_FEATURES, interaction_graph, load_poses, make_window  # noqa: E402
from warning_signs.heuristic import window_score  # noqa: E402
from warning_signs.metrics import (alerts_from_scores, average_precision, event_metrics,  # noqa: E402
                                   fa_curve, recall_at_budget, roc_auc)
from warning_signs.windows import video_windows, window_label  # noqa: E402

E = {k: i for i, k in enumerate(EDGE_FEATURES)}


def _load(poses):
    with tempfile.TemporaryDirectory() as d:
        return load_poses(synthetic.save(poses, pathlib.Path(d) / "x.npz"))


def _edge(ei, ef, ids, a, b):
    for k in range(ei.shape[1]):
        if ids[ei[0, k]] == a and ids[ei[1, k]] == b:
            return ef[k]
    return None


def test_following_detected():
    p = _load(synthetic.following_scene())
    w = make_window(p, 0.0, 6.0)
    _, ei, ef = interaction_graph(w)
    ab, ba = _edge(ei, ef, w.ids, 1, 2), _edge(ei, ef, w.ids, 2, 1)
    assert ab is not None and ba is not None
    assert _edge(ei, ef, w.ids, 1, 3) is None, "far-away walker should not be connected"
    assert ab[E["follow_gain"]] > 1.0
    assert abs(ab[E["follow_lag"]] - 1.5) <= 0.2
    assert ab[E["heading_cos"]] > 0.9
    assert ab[E["follow_gain"]] > ba[E["follow_gain"]] + 0.5, "direction of following matters"


def test_grab_contact():
    v = 170.0

    def a(t):
        return (500, 700)

    def b(t):
        return (500 + 0.6 * v, 700)

    def wrist_on_b(t, kpt):
        kpt = kpt.copy()
        kpt[KP["right_wrist"]] = (500 + 0.6 * v, 700 - 0.65 * v)   # inside B's torso
        return kpt

    p = _load(synthetic.make_poses({1: a, 2: b}, overrides={1: wrist_on_b}))
    w = make_window(p, 0.0, 6.0)
    _, ei, ef = interaction_graph(w)
    assert _edge(ei, ef, w.ids, 1, 2)[E["contact_frac"]] > 0.5
    assert _edge(ei, ef, w.ids, 2, 1)[E["contact_frac"]] < 0.1


def test_windows_and_heuristic():
    with tempfile.TemporaryDirectory() as d:
        path = synthetic.save(synthetic.following_scene(), pathlib.Path(d) / "follow.npz")
        wins = list(video_windows(path, "follow", win_s=4.0, hop_s=2.0,
                                  incidents={"follow": [(1.5, 6.0, "following")]}))
    assert len(wins) == 2
    assert wins[0]["skel"].shape[1:] == (32, 17, 3)
    score, why = window_score(wins[-1])
    assert score > 0.5 and why.startswith("following"), (score, why)
    assert window_label(0, 4, [(1.5, 6.0, "following")]) == (1, "following")
    assert window_label(0, 4, [(3.8, 6.0, "following")]) == (0, "")


def test_metrics():
    y, s = [0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8]
    assert abs(roc_auc(y, s) - 0.75) < 1e-9
    assert abs(average_precision(y, s) - (0.5 * 1 + 0.5 * 2 / 3)) < 1e-9
    t0 = np.arange(0, 100, 2.0)
    scores = np.zeros_like(t0)
    scores[[5, 6, 7]] = 0.9          # 10-16 s: real incident
    scores[40] = 0.8                 # 80 s: false alarm
    alerts = alerts_from_scores(t0, t0 + 4, scores, 0.5)
    assert alerts == [(10.0, 18.0), (80.0, 84.0)]
    assert event_metrics(alerts, [(11.0, 15.0)]) == (1, 1, 1, 1)
    rows = fa_curve([dict(t0=t0, t1=t0 + 4, scores=scores, incidents=[(11.0, 15.0)], hours=1.0)],
                    thresholds=[0.5, 0.85])
    assert rows[0][1:] == (1.0, 24.0) and rows[1][1:] == (1.0, 0.0)
    assert recall_at_budget(rows, 1.0) == (1.0, 0.85)


def test_alarm_protocol():
    inc = [(100.0, 110.0)]
    # a second alert on an incident already caught is a false alarm (one-to-one matching)
    assert event_metrics([(100.0, 104.0), (106.0, 109.0)], inc) == (1, 1, 1, 1)
    # an alert inside the 10 s after an incident still counts; one 15 s after does not
    assert event_metrics([(112.0, 116.0)], inc) == (1, 0, 1, 1)
    assert event_metrics([(125.0, 130.0)], inc) == (0, 1, 0, 1)
    # one alert cannot catch two incidents
    assert event_metrics([(100.0, 140.0)], [(100.0, 110.0), (125.0, 135.0)]) == (1, 0, 1, 2)
    # unmatched alerts in a "no score" span are not false alarms
    assert event_metrics([(300.0, 305.0)], inc, ignore=[(290.0, 320.0)]) == (0, 0, 0, 1)
    t0 = np.arange(0, 200, 2.0)
    s = np.zeros_like(t0)
    s[[2, 60]] = 0.9                       # 4-8 s (warm-up) and 120-124 s
    assert alerts_from_scores(t0, t0 + 4, s, 0.5, warmup_s=60.0) == [(120.0, 124.0)]
    s = np.zeros_like(t0)
    s[[50, 60]] = 0.9                      # 100-104 s and 120-124 s: 16 s apart, merged
    assert alerts_from_scores(t0, t0 + 4, s, 0.5) == [(100.0, 124.0)]
    v = dict(t0=t0, t1=t0 + 4, scores=s, incidents=[], hours=0.5)
    assert fa_curve([v], thresholds=[0.5])[0][2] == 48.0
    assert fa_curve([dict(v, ignore=[(90.0, 130.0)])], thresholds=[0.5])[0][2] == 0.0


def test_synthetic_scenes():
    from warning_signs.synth import LOOKALIKES, POSITIVES, make_scene, render
    for k, name in enumerate(POSITIVES + LOOKALIKES):
        rng = np.random.default_rng([7, k])
        sc = make_scene(name, rng, duration=24.0, fps=10.0, n_background=1)
        poses = render(sc, rng)
        assert poses["kpt"].shape[1:] == (17, 2) and len(poses["frame"]) == len(poses["kpt"]) > 0
        assert np.isfinite(poses["kpt"]).all() and poses["n_frames"] == 240
        assert bool(sc.incidents) == (name in POSITIVES), name
        for s, e, _ in sc.incidents:
            assert 0 <= s < e <= 24.0 + 1e-6, (name, s, e)
    with tempfile.TemporaryDirectory() as d:     # round trip through the normal pipeline
        rng = np.random.default_rng(3)
        sc = make_scene("following", rng, n_background=0)
        path = synthetic.save(render(sc, rng, id_switch=0.0, drop=0.0), pathlib.Path(d) / "f.npz")
        wins = list(video_windows(path, "f", incidents={"f": sc.incidents}))
    assert any(w["label"] == 1 for w in wins) and any(w["edge_index"].shape[1] for w in wins)


def _script(name):
    sys.path.insert(0, str(ROOT / "scripts"))
    return __import__(name)


def test_label_converters():
    mi = _script("make_incidents")
    markup = ("ID1\tID2\tStart\tEnd\tLabel\n"
              "[1]\t[0]\t;6293\t;6384\t;Following\n"
              "[0,1]\t[2]\t;100\t;200\t;Chase\n"
              "[3]\t[2]\t;150\t;260\t;Chase //(same event, other pair)\n"
              "[3,4]\t\t;5826\t;5926\t;WalkTogether\n")
    rows = mi.parse_behave(markup)
    assert rows[0] == ("1", "0", 6293, 6384, "following") and len(rows) == 4
    merged = mi.merge_rows([("v", 4.0, 8.0, "chasing"), ("v", 6.0, 10.4, "chasing"),
                            ("v", 30.0, 31.0, "chasing")])
    assert merged == [("v", 4.0, 10.4, "chasing"), ("v", 30.0, 31.0, "chasing")]
    assert mi.runs([0, 1, 1, 0, 0, 1, 1, 1], fps=2.0) == [(0.5, 1.5), (2.5, 4.0)]
    assert mi.runs([0, 1, 0, 1], fps=2.0, min_gap_s=0.5) == [(0.5, 2.0)]

    cp = _script("convert_poses")
    kp = np.concatenate([np.ones((17, 2)) * 5, np.full((17, 1), 0.8)], 1).ravel()
    ann = {"2": {"p7": [np.array([10, 20, 30, 40]), kp]}, 0: {7: [np.array([[1, 2, 3, 4]]), kp]}}
    out = cp.tecsar_to_arrays(ann, fps=30, width=1920, height=1080)
    assert out["frame"].tolist() == [0, 2] and out["n_frames"] == 3
    assert out["box"][1].tolist() == [10, 20, 40, 60]          # XYWH -> x1, y1, x2, y2
    assert out["kpt"].shape == (2, 17, 2) and abs(out["kpt_conf"].mean() - 0.8) < 1e-6
    assert len(set(out["track_id"].tolist())) == 2             # "p7" and 7 are different people


def test_evaluation():
    from warning_signs.evaluation import (assemble, evaluate, lookalike_flags, pick_threshold,
                                          poisson_upper, sweep)
    t0 = np.arange(0, 3600, 2.0)                               # one hour, 2 s windows
    pos = np.zeros_like(t0)
    pos[[50, 51]] = 0.9                                        # 100-108 s: a real incident
    neg = np.zeros_like(t0)
    neg[[900, 1500]] = 0.6                                     # two false alarms elsewhere
    scores = {"a": dict(t0=t0, t1=t0 + 4, scores=pos), "b": dict(t0=t0, t1=t0 + 4, scores=neg)}
    videos = assemble(scores, {"a": [(101.0, 106.0, "grabbing")]},
                      lookalikes={"b": [(1790.0, 1810.0, "hug")]})
    rows = sweep(videos, thresholds=[0.5, 0.7, 2.0])
    assert [r["recall"] for r in rows] == [1.0, 1.0, 0.0]
    assert rows[0]["false_alarms"] == 2 and abs(rows[0]["fa_per_day"] - 24.0) < 0.05   # 2 in ~2 h
    assert rows[1]["false_alarms"] == 0
    assert pick_threshold(rows, 1.0)["threshold"] == 0.7
    assert lookalike_flags(videos, 0.5) == {"hug": (1, 1)}
    assert abs(poisson_upper(0) - 2.9957) < 1e-3                # the "rule of three"
    report, curve = evaluate(videos, budgets=(1.0,), n_boot=50)
    b = report["budgets"][0]
    assert report["threshold_source"] == "oracle" and b["recall"] == 1.0 and b["false_alarms"] == 0
    assert report["incidents"] == 1 and abs(report["hours"] - 2.0) < 0.01


def test_models_if_torch():
    try:
        import torch
    except ImportError:
        print("torch not installed; skipping model test")
        return
    from warning_signs.features import NODE_FEATURES
    from warning_signs.models.interaction_gnn import InteractionGNN, collate, window_scores
    from warning_signs.models.mil import MILScorer, mil_ranking_loss, to_segments

    with tempfile.TemporaryDirectory() as d:
        path = synthetic.save(synthetic.following_scene(), pathlib.Path(d) / "f.npz")
        wins = list(video_windows(path, "f", incidents={"f": [(1.5, 6.0, "following")]}))
    model = InteractionGNN(len(NODE_FEATURES), len(EDGE_FEATURES))
    skel, node, ei, ef, win, y = collate(wins)
    logits = model(skel, node, ei, ef)
    assert logits.shape == (ei.shape[1], 7)
    s = window_scores(logits, win, len(wins))
    loss = torch.nn.functional.binary_cross_entropy_with_logits(s, y)
    loss.backward()
    assert all(p.grad is not None for p in model.parameters() if p.requires_grad)

    # Real skeletons have missing joints (NaN); normalise() must keep the scores finite (CHAD, 26 Oct).
    sys.path.insert(0, str(ROOT / "scripts"))
    from train_gnn import feature_stats, normalise
    k = next(i for i, w in enumerate(wins) if len(w["skel"]))
    wins[k]["skel"] = np.array(wins[k]["skel"], dtype=np.float32)
    wins[k]["skel"][0, :5, 3] = np.nan
    es, ns = feature_stats({"f": wins})
    skel, node, ei, ef, win, _ = collate(normalise(wins, es, ns))
    assert torch.isfinite(window_scores(model(skel, node, ei, ef), win, len(wins))).all()

    seg = torch.tensor(np.stack([to_segments(np.random.rand(50, 64)) for _ in range(4)]))
    mil = MILScorer(64)
    l = mil_ranking_loss(mil(seg[:2]), mil(seg[2:]))
    l.backward()
    assert seg.shape == (4, 32, 64) and l.item() > 0

    from warning_signs.models.mil import average_crops     # jinmang2 I3D layouts
    assert average_crops(np.ones((10, 32, 8))).shape == (32, 8)     # train
    assert average_crops(np.ones((89, 10, 8))).shape == (89, 8)     # test
    assert average_crops(np.ones((10, 10, 8))).shape == (10, 8)     # test with T == 10


def test_stitch():
    from warning_signs.tracking import stitch
    box = lambda x, y: [x, y, x + 20, y + 60]                              # noqa: E731
    rows = [(t, 1 if t < 40 else 2, box(5 + 2 * t, 100)) for t in range(100) if not 40 <= t < 50]  # lost 10 frames
    rows += [(t, 3, box(400, 300)) for t in range(100)]                    # someone standing elsewhere
    rows += [(t, 4, box(600, 100)) for t in range(55, 100)]                # someone new, far from the walker
    frame, tid, b = (np.array(c) for c in zip(*rows))
    new = stitch(frame, tid, b.astype(float), fps=25)
    assert len(np.unique(new[np.isin(tid, [1, 2])])) == 1                  # the walker is one person again
    assert len(np.unique(new)) == 3                                        # nobody else was joined


def test_track_poses_if_boxmot():
    try:
        import boxmot  # noqa: F401
    except ImportError:
        print("boxmot not installed; skipping track_poses test")
        return
    sys.path.insert(0, str(ROOT / "scripts"))
    from track_poses import track_file
    poses = synthetic.following_scene()                                    # three people, always visible
    truth = poses["track_id"].copy()
    poses.update(track_id=np.full(len(truth), -1, np.int32), stride=1, n_processed=poses["n_frames"])
    with tempfile.TemporaryDirectory() as d:
        dst = pathlib.Path(d) / "out" / "u.npz"
        boxes, kept, _ = track_file((synthetic.save(poses, pathlib.Path(d) / "u.npz"), dst))
        z = np.load(dst)
        assert kept == boxes == len(truth) and set(z.files) == set(poses)
        order = np.lexsort((z["box"][:, 0], z["frame"]))                     # rows back in input order
        new = z["track_id"][order]
        ref = truth[np.lexsort((poses["box"][:, 0], poses["frame"]))]
    assert all(len(np.unique(new[ref == t])) == 1 for t in np.unique(ref))  # one ID per person
    assert len(np.unique(new)) == len(np.unique(ref))                       # and nobody shares one


def test_stgcn_if_torch():
    try:
        import torch
    except ImportError:
        print("torch not installed; skipping ST-GCN test")
        return
    from warning_signs.models.stgcn import STGCN, coco_graph
    A = coco_graph()
    rows = A[1:].sum(2)
    assert A.shape == (3, 17, 17) and np.allclose(rows[rows > 0], 1)
    model = STGCN(n_classes=5)
    out = model(torch.randn(2, 2, 16, 17, 3))                              # (N, people, T, joints, xy + conf)
    out.sum().backward()
    assert out.shape == (2, 5) and all(p.grad is not None for p in model.parameters())


def test_stgcn_encoder_if_torch():
    """The pre-trained ST-GCN as the GNN's person encoder: weights load, it trains, it can be frozen."""
    try:
        import torch
    except ImportError:
        print("torch not installed; skipping ST-GCN encoder test")
        return
    from warning_signs.features import NODE_FEATURES
    from warning_signs.models.interaction_gnn import InteractionGNN, build_model, collate, window_scores
    from warning_signs.models.stgcn import STGCN

    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        path = synthetic.save(synthetic.following_scene(), d / "f.npz")
        wins = list(video_windows(path, "f", incidents={"f": [(1.5, 6.0, "following")]}))
        torch.manual_seed(0)
        pre = STGCN(n_classes=120)                                       # as train_stgcn.py saves it
        with torch.no_grad():
            pre.data_bn.running_mean.copy_(torch.arange(102.0))
        torch.save(dict(model=pre.state_dict(), epoch=3, val=dict(top1=0.5)), d / "best.pt")

        kw = dict(frames=24)                                             # short, to keep the test fast
        model = InteractionGNN(len(NODE_FEATURES), len(EDGE_FEATURES), encoder="stgcn", encoder_kw=kw)
        assert model.person.load_pretrained(d / "best.pt")["epoch"] == 3
        net = model.person.net
        assert torch.equal(net.data_bn.running_mean, torch.arange(51.0))     # the first person's half
        assert torch.equal(net.blocks[4].gcn.weight, pre.blocks[4].gcn.weight)
        skel, node, ei, ef, win, y = collate(wins)
        s = window_scores(model(skel, node, ei, ef), win, len(wins))
        torch.nn.functional.binary_cross_entropy_with_logits(s, y).backward()
        assert torch.isfinite(s).all() and net.blocks[0].gcn.weight.grad is not None

        ckpt = dict(state_dict=model.state_dict(), node_features=NODE_FEATURES, edge_features=EDGE_FEATURES,
                    model_args=dict(encoder="stgcn", encoder_kw=kw))
        again = build_model(ckpt).eval()                                 # what score_gnn.py does
        model.eval()
        with torch.no_grad():
            assert torch.allclose(again(skel, node, ei, ef), model(skel, node, ei, ef), atol=1e-5)
        old = dict(state_dict=InteractionGNN(len(NODE_FEATURES), len(EDGE_FEATURES)).state_dict(),
                   node_features=NODE_FEATURES, edge_features=EDGE_FEATURES)
        assert type(build_model(old).person).__name__ == "PersonEncoder"   # checkpoints from before 10 Nov

        frozen = InteractionGNN(len(NODE_FEATURES), len(EDGE_FEATURES), encoder="stgcn",
                                encoder_kw=dict(frames=24, freeze=True)).train()
        before = frozen.person.net.data_bn.running_mean.clone()
        window_scores(frozen(skel, node, ei, ef), win, len(wins)).sum().backward()
        assert not frozen.person.net.training and frozen.person.out.weight.grad is not None
        assert all(p.grad is None for p in frozen.person.net.parameters())
        assert torch.equal(before, frozen.person.net.data_bn.running_mean)


# ----------------------------------------------------------------------------- 13 Nov additions
def _vehicle_file(path, tracks, fps=10.0, stride=2, n_frames=60):
    """tracks: {track_id: (cls, function(t) -> box or None)} -> a detect_vehicles.py file."""
    rows = {k: [] for k in ("frame", "track_id", "box", "box_conf", "cls")}
    for f in range(0, n_frames, stride):
        for tid, (cls, fn) in tracks.items():
            b = fn(f / fps)
            if b is None:
                continue
            rows["frame"].append(f)
            rows["track_id"].append(tid)
            rows["box"].append(b)
            rows["box_conf"].append(0.8)
            rows["cls"].append(cls)
    out = {k: np.asarray(v) for k, v in rows.items()}
    out.update(fps=fps, width=1920, height=1080, n_frames=n_frames, stride=stride, n_processed=n_frames // stride)
    np.savez_compressed(path, **out)
    return path


def test_vehicles_and_relaxed_pairs():
    from warning_signs.features import NODE_FEATURES, VEHICLE_ID_OFFSET, fit_width, load_vehicles
    N = {k: i for i, k in enumerate(NODE_FEATURES)}
    v = 170.0
    walker = lambda t: (300 + v * t, 1000)                                          # noqa: E731
    rider = lambda t: (300 + 2.5 * v * (t - 1.0), 990)                              # noqa: E731
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        poses = _load(synthetic.make_poses({1: walker, 2: rider}))
        bike = lambda t: [rider(t)[0] - 0.4 * v, 990 - 0.6 * v, rider(t)[0] + 0.4 * v, 1000]   # noqa: E731
        car = lambda t: [1500, 700, 1900, 1000]                                     # parked far away  # noqa: E731
        car2 = lambda t: [1500, 300, 1900, 600]                                     # noqa: E731
        veh = load_vehicles(_vehicle_file(d / "v.npz", {5: (3, bike), 6: (2, car), 7: (2, car2)}))
        w = make_window(poses, 0.0, 6.0, vehicles=veh)
        assert len(w.ids) == 5 and list(w.kinds()) == [0, 0, 1, 2, 2]
        assert VEHICLE_ID_OFFSET + 5 in w.ids
        node, ei, ef = interaction_graph(w, radius=4.0)
        kinds = w.kinds()
        assert not any(kinds[a] and kinds[b] for a, b in ei.T), "no vehicle-vehicle edges"
        e = {(int(w.ids[a]), int(w.ids[b])): ef[k] for k, (a, b) in enumerate(ei.T)}
        assert (1, VEHICLE_ID_OFFSET + 5) in e and e[(1, VEHICLE_ID_OFFSET + 5)][E["to_vehicle"]] == 1
        assert e[(VEHICLE_ID_OFFSET + 5, 1)][E["from_vehicle"]] == 1
        assert node[1, N["on_vehicle"]] > 0.8 and node[0, N["on_vehicle"]] < 0.2       # the rider, not the walker
        assert node[2, N["is_two_wheeler"]] == 1 and node[3, N["is_vehicle"]] == 1
        w0 = make_window(poses, 0.0, 6.0)                                         # without vehicles: as before
        n0, _, _ = interaction_graph(w0)
        assert np.allclose(n0[:, :7], node[:2, :7]) and len(w0.ids) == 2
        wins = list(video_windows(synthetic.save(synthetic.make_poses({1: walker, 2: rider}), d / "p.npz"), "p",
                                  vehicles=d / "v.npz", graph_kw=dict(radius=6.0)))
        assert all("kind" in s and s["params"]["radius"] == 6.0 for s in wins)
        assert all(np.allclose(s["skel"][s["kind"] != 0], 0) for s in wins)        # vehicles have no skeleton

        # Item 2: someone in view 0.8 s of a 4 s window is dropped at min_visible 0.3, kept at 0.15.
        brief = lambda t: (400 + v * t, 1000) if 1.0 <= t < 1.75 else None         # noqa: E731
        p2 = _load(synthetic.make_poses({1: walker, 3: brief}))
        assert len(make_window(p2, 0.0, 4.0).ids) == 1
        w2 = make_window(p2, 0.0, 4.0, min_visible=0.15)
        assert len(w2.ids) == 2
        assert interaction_graph(w2, min_covis=0.25)[1].shape[1] == 0
        assert interaction_graph(w2, min_covis=0.1)[1].shape[1] == 2
    assert fit_width(np.ones((3, 7)), 10)[:, 7:].sum() == 0 and fit_width(np.ones((3, 10)), 7).shape == (3, 7)


def test_stgcnpp_prior_and_losses():
    try:
        import torch
    except ImportError:
        print("torch not installed; skipping")
        return
    from warning_signs.features import NODE_FEATURES
    from warning_signs.models.interaction_gnn import (InteractionGNN, bag_scores, build_model, collate,
                                                      ranking_loss, window_scores)
    from warning_signs.models.stgcn import STGCN
    pp = STGCN(n_classes=5, arch="stgcnpp")
    out = pp(torch.randn(2, 2, 16, 17, 3))
    out.sum().backward()
    assert out.shape == (2, 5) and all(p.grad is not None for p in pp.parameters())
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        wins = list(video_windows(synthetic.save(synthetic.following_scene(), d / "f.npz"), "f",
                                  incidents={"f": [(1.5, 6.0, "following")]}))
        torch.manual_seed(0)
        full = STGCN(n_classes=120, arch="stgcnpp")
        torch.save(dict(model=full.state_dict(), epoch=2, val={}, args=dict(arch="stgcnpp")), d / "pp.pt")
        model = InteractionGNN(len(NODE_FEATURES), len(EDGE_FEATURES), encoder="stgcn",
                               encoder_kw=dict(frames=24, arch="stgcnpp"), prior_kw=dict(arch="stgcnpp", frames=24))
        model.person.load_pretrained(d / "pp.pt")
        model.prior.load_pretrained(d / "pp.pt")
        try:
            InteractionGNN(len(NODE_FEATURES), len(EDGE_FEATURES), encoder="stgcn",
                           encoder_kw=dict(frames=24)).person.load_pretrained(d / "pp.pt")
            raise AssertionError("an ST-GCN++ checkpoint must not load into a plain ST-GCN")
        except ValueError:
            pass
        skel, node, ei, ef, win, y = collate(wins)
        pri = model.prior(skel)
        assert pri.shape == (len(skel), len(model.prior.classes)) and (pri <= 0).all()
        model.train()
        assert not model.prior.net.training
        s = window_scores(model(skel, node, ei, ef), win, len(wins))
        loss = torch.nn.functional.binary_cross_entropy_with_logits(s, y)
        loss.backward()
        assert all(p.grad is None for p in model.prior.parameters())
        ckpt = dict(state_dict=model.state_dict(), node_features=NODE_FEATURES, edge_features=EDGE_FEATURES,
                    model_args=dict(encoder="stgcn", encoder_kw=dict(frames=24, arch="stgcnpp"),
                                    prior_kw=dict(arch="stgcnpp", frames=24)))
        again, _ = build_model(ckpt).eval(), model.eval()
        with torch.no_grad():
            assert torch.allclose(again(skel, node, ei, ef), model(skel, node, ei, ef), atol=1e-5)

    w = torch.tensor([1.0, 3.0, -10.0, 0.0, 2.0, -1.0, 5.0, -10.0], requires_grad=True)
    owner = torch.tensor([0, 0, 0, 0, 1, 1, 1, 1])
    assert torch.allclose(bag_scores(w, owner, 2, "max"), torch.tensor([3.0, 5.0]))
    top = bag_scores(w, owner, 2, "topk", 0.5)                    # 3 live windows each -> top 2
    assert torch.allclose(top, torch.tensor([2.0, 3.5]))
    r = ranking_loss(torch.tensor([2.0, 0.5, 0.0]), torch.tensor([1.0, 0.0, 0.0]))
    assert abs(r.item() - 0.0) < 1e-6
    r = ranking_loss(torch.tensor([0.0, 0.5]), torch.tensor([1.0, 0.0]))
    assert abs(r.item() - 1.5) < 1e-6


def _run(script, *args):
    import subprocess
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *map(str, args)], capture_output=True, text=True)
    assert r.returncode == 0, f"{script} failed:\n{r.stdout[-2000:]}\n{r.stderr[-3000:]}"
    return r.stdout


def test_review4_scripts():
    """train_gnn.py with every 13 Nov option, ntu_pairs.py, diagnose_pairs.py, multiscale, camera normality,
    the verifier gate and mask_windows.py, end to end on synthetic scenes."""
    try:
        import torch
    except ImportError:
        print("torch not installed; skipping")
        return
    import pickle
    from warning_signs.evaluation import load_scores
    from warning_signs.synth import LOOKALIKES, POSITIVES, make_scene, render
    from warning_signs.models.stgcn import STGCN
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        P, W, L = d / "poses", d / "windows", d / "labels"
        for p in (P / "a", P / "b", P / "neg", L):
            p.mkdir(parents=True)
        inc = ["video,start_s,end_s,behaviour"]
        names = {"a": [], "b": [], "neg": []}
        k = 0
        for part, scenes in (("a", POSITIVES[:4] + LOOKALIKES[:4]), ("b", POSITIVES[:3] + LOOKALIKES[:3]),
                             ("neg", LOOKALIKES[:4])):
            for name in scenes:
                rng = np.random.default_rng([11, k])
                sc = make_scene(name, rng, duration=24.0, fps=10.0, n_background=1)
                vid = f"{part}{k:02d}"
                synthetic.save(render(sc, rng), P / part / f"{vid}.npz")
                if part != "neg":
                    inc += [f"{part}_{vid},{s:.2f},{e:.2f},{b}" for s, e, b in sc.incidents]
                    if sc.incidents and part == "b":      # clip-labelled set: the whole clip
                        inc[-len(sc.incidents):] = [f"b_{vid},0.00,24.00,{sc.incidents[0][2]}"]
                names[part].append(f"{part}_{vid}")
                k += 1
        (L / "inc.csv").write_text("\n".join(inc) + "\n")
        for part in ("a", "b"):
            _run("build_windows.py", "--poses", P / part, "--out", W / part, "--prefix", f"{part}_",
                 "--labels", L / "inc.csv", "--min-visible", "0.15", "--min-covis", "0.1", "--radius", "6")
        _run("build_windows.py", "--poses", P / "neg", "--out", W / "neg", "--prefix", "neg_")
        _run("build_windows.py", "--poses", P / "a", "--out", W / "a8", "--prefix", "a_", "--labels", L / "inc.csv",
             "--win", "8", "--hop", "4", "--t-fix", "48", "--max-lag", "4")
        ids = {}
        for nm, sel in (("train", names["a"][:5] + names["b"][:4]), ("val", names["a"][5:] + names["b"][4:]),
                        ("test", names["a"] + names["b"])):
            ids[nm] = L / f"{nm}.txt"
            ids[nm].write_text("\n".join(sel) + "\n")
        torch.manual_seed(0)
        torch.save(dict(model=STGCN(n_classes=120).state_dict(), epoch=1, val={}, args={}), d / "ntu.pt")
        common = ["--windows", W / "a", W / "b", "--train-ids", ids["train"], "--val-ids", ids["val"],
                  "--test-ids", ids["test"], "--epochs", "2", "--save-scores"]
        out = _run("train_gnn.py", *common, "--out", d / "r1", "--bag-windows", "0", "--bag-prefix", "b_",
                   "--bag-pool", "topk", "--rank-weight", "0.5", "--negatives", W / "neg", "--neg-per-epoch", "6",
                   "--prior-ckpt", d / "ntu.pt")
        assert "val metric mixed" in out and "negatives: " in out and "action prior" in out, out
        out = _run("train_gnn.py", *common, "--out", d / "r2", "--init-gnn", d / "r1" / "gnn_seed0.pt",
                   "--prior-ckpt", d / "ntu.pt", "--encoder", "small")
        assert "weights copied" in out, out
        again = _run("score_gnn.py", "--ckpt", d / "r2" / "gnn_seed0.pt", "--windows", W / "a", "--out", d / "again.pkl")
        a1 = load_scores([d / "r2" / "test_scores.pkl"])
        a2 = load_scores([d / "again.pkl"])
        assert all(np.allclose(a1[v]["scores"], a2[v]["scores"], atol=1e-4) for v in a2), again

        # Multi-scale: 8 s model + 4 s model onto the 4 s grid.
        _run("train_gnn.py", "--windows", W / "a8", "--train-ids", ids["train"], "--val-ids", ids["val"],
             "--test-ids", ids["test"], "--epochs", "1", "--save-scores", "--out", d / "r8")
        _run("multiscale_scores.py", "--base", d / "r2" / "test_scores.pkl",
             "--scale", f"{d / 'r2' / 'test_scores.pkl'}:{d / 'r2' / 'val_scores.pkl'}",
             "--scale", f"{d / 'r8' / 'test_scores.pkl'}:{d / 'r8' / 'val_scores.pkl'}", "--out", d / "ms.pkl")
        ms, base = load_scores([d / "ms.pkl"]), load_scores([d / "r2" / "test_scores.pkl"])
        assert all(len(ms[v]["scores"]) == len(base[v]["scores"]) for v in ms if v.startswith("a_"))

        # Verifier gate: gate from validation normal windows; fake verifier says yes on incident windows.
        gate = float(_run("combine_scores.py", "--print-gate", "--gate-ref", d / "r2" / "val_scores.pkl",
                          "--gate-quantile", "0.5", "--gate-labels", L / "inc.csv").strip())
        vl = [dict(video=v["video"], t0=v["t0"], t1=v["t1"], scores=np.full(len(v["t0"]), 0.9))
              for v in pickle.load(open(d / "r2" / "test_scores.pkl", "rb"))]
        pickle.dump(vl, open(d / "vlm.pkl", "wb"))
        _run("combine_scores.py", "--skeleton", d / "r2" / "test_scores.pkl", "--vlm", d / "vlm.pkl",
             "--gate", gate, "--out", d / "cas.pkl")
        cas = load_scores([d / "cas.pkl"])
        assert all(set(np.round(v["scores"], 3)) <= {-1.0, 0.9} for v in cas.values())

        # Camera normality on "cameras" a and b (the a_/b_ prefixes), history = first half of normal videos.
        _run("score_gnn.py", "--ckpt", d / "r2" / "gnn_seed0.pt", "--windows", W / "b", "--out", d / "b.pkl")
        out = _run("camera_normality.py", "--windows", W / "a", W / "b", "--scores", d / "again.pkl", d / "b.pkl",
                   "--group", "^(a)_", "^(b)_", "--labels", L / "inc.csv", "--out", d / "norm")
        assert (d / "norm" / "fused.pkl").exists() and "one line" in out
        _run("calibrate_cameras.py", "--scores", d / "norm" / "fused.pkl", "--group", "^(a)_", "^(b)_",
             "--labels", L / "inc.csv", "--out", d / "cal")

        # Diagnosis and masking.
        out = _run("diagnose_pairs.py", "--poses", P / "a", "--prefix", "a_", "--labels", L / "inc.csv",
                   "--out", d / "diag")
        assert "has_pair" in out and (d / "diag" / "per_clip.csv").exists()
        _run("mask_windows.py", "--windows", W / "a", "--spans", L / "inc.csv", "--out", d / "masked")
        m = pickle.load(open(next((d / "masked").rglob("*.pkl")), "rb"))
        assert {w["label"] for w in m} <= {-1, 0, 1}

        # NTU two-person windows from a tiny fake PySKL file.
        rng = np.random.default_rng(0)
        anns = []
        for i, lab in enumerate([49, 49, 54, 58, 115, 0]):                 # punch x2, hug, walk towards, follow, drink
            T = 60
            base_kp = synthetic.TEMPLATE * 400 + np.array([800.0, 900.0])
            kp = np.stack([base_kp + [0, 0], base_kp + [300, 0]])[:, None].repeat(T, 1)
            kp = kp + rng.normal(0, 3, kp.shape)
            anns.append(dict(frame_dir=f"S001C001P001R001A{lab + 1:03d}_{i}", label=lab, img_shape=(1080, 1920),
                             keypoint=kp.astype(np.float32), keypoint_score=np.full((2, T, 17), 0.9, np.float32)))
        pickle.dump(dict(annotations=anns, split=dict(xsub_train=[a["frame_dir"] for a in anns[:4]],
                                                      xsub_val=[a["frame_dir"] for a in anns[4:]])),
                    open(d / "ntu.pkl", "wb"))
        out = _run("ntu_pairs.py", "--data", d / "ntu.pkl", "--out", W / "ntu")
        assert "train: 4 two-person clips -> 4 windows with a pair (2 harmful)" in out, out
        w = pickle.load(open(W / "ntu" / "ntu_train_A050.pkl", "rb"))
        assert len(w) == 2 and w[0]["label"] == 1 and w[1]["t0"] == 4.0


def test_false_alarm_filters():
    """14 Nov: agreement across window lengths, pair-count penalty, persistence, line floors, filter choice."""
    import json
    import pickle
    from warning_signs.evaluation import load_scores, save_scores
    from warning_signs.synth import POSITIVES, make_scene, render
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        # agreement: second-highest of the scales that have a pair
        t0 = np.arange(5) * 4.0                      # 4 s windows every 4 s: each overlaps only itself
        mk = lambda s: [dict(video="v", t0=t0, t1=t0 + 4, scores=np.asarray(s, float))]
        save_scores(d / "s1.pkl", mk([3, 0, -10, 1, 0]))
        save_scores(d / "s2.pkl", mk([0, 2, -10, -10, 0]))
        save_scores(d / "ref.pkl", [dict(video="r", t0=np.arange(4.0), t1=np.arange(4.0) + 4,
                                         scores=np.array([-1.0, 1.0, -1.0, 1.0]))])   # mean 0, sd 1
        _run("multiscale_scores.py", "--base", d / "s1.pkl", "--scale", f"{d / 's1.pkl'}:{d / 'ref.pkl'}",
             "--scale", f"{d / 's2.pkl'}:{d / 'ref.pkl'}", "--combine", "second", "--out", d / "sec.pkl")
        sec = load_scores([d / "sec.pkl"])["v"]["scores"]
        assert np.allclose(sec, [0, 0, -10, 1, 0]), sec    # one scale alone cannot raise a window; a window
                                                           # only one scale sees keeps that scale's score
        # persistence: a one-window spike sinks, a two-window plateau stays
        save_scores(d / "p.pkl", mk([0, 5, 0, 4, 4]))
        _run("postfilter.py", "--scores", d / "p.pkl", "--persist", "--out", d / "p2.pkl")
        p2 = load_scores([d / "p2.pkl"])["v"]["scores"]
        assert p2[1] == 0 and p2[3] == 4 and p2[4] == 4, p2
        # pair counts from real window files; busier windows pay more
        P, W = d / "poses", d / "win"
        P.mkdir()
        sc = make_scene(POSITIVES[0], np.random.default_rng(3), duration=24.0, fps=10.0, n_background=3)
        synthetic.save(render(sc, np.random.default_rng(3)), P / "x.npz")
        _run("build_windows.py", "--poses", P, "--out", W, "--prefix", "m_")
        _run("postfilter.py", "--make-counts", "--windows", W, "--out", d / "counts.pkl")
        counts = pickle.load(open(d / "counts.pkl", "rb"))["m_x"]
        wins = pickle.load(open(W / "m_x.pkl", "rb"))
        tw = np.array([w["t0"] for w in wins])
        save_scores(d / "c.pkl", [dict(video="m_x", t0=tw, t1=tw + 4, scores=np.where(
            np.array([counts[round(t, 2)] for t in tw]) > 0, 2.0, -10.0))])
        _run("postfilter.py", "--scores", d / "c.pkl", "--counts", d / "counts.pkl", "--pair-penalty", "1",
             "--out", d / "c2.pkl")
        c2 = load_scores([d / "c2.pkl"])["m_x"]["scores"]
        n = np.array([counts[round(t, 2)] for t in tw])
        live = n > 0
        assert (c2[~live] == -10).all() and live.any()
        assert np.allclose(c2[live], 2.0 - np.sqrt(2 * np.log(np.maximum(n[live], 1)))), (c2, n)
        # a floor keeps a camera's line from sitting at the 'not flagged' value
        cams = []
        for cam in ("G001", "G002"):
            for j in range(4):
                s = np.full(10, -1.0)
                if cam == "G002" and j == 3:
                    s[5] = 0.3                        # a flagged window the verifier doubts
                cams.append(dict(video=f"m_2018.{j}.x.{cam}.r13", t0=np.arange(10) * 2.0,
                                 t1=np.arange(10) * 2.0 + 4, scores=s, hours=0.01))
        save_scores(d / "cams.pkl", cams)
        _run("calibrate_cameras.py", "--scores", d / "cams.pkl", "--out", d / "nofloor")
        _run("calibrate_cameras.py", "--scores", d / "cams.pkl", "--floor", "0.5", "--out", d / "floor")
        nf = json.load(open(d / "nofloor" / "per_camera.json"))["per_camera"]["false_alarms"]
        fl = json.load(open(d / "floor" / "per_camera.json"))["per_camera"]["false_alarms"]
        assert nf == 1 and fl == 0, (nf, fl)
        # choice: fewest 12 Mar false alarms among candidates that keep (reference - 2) validation incidents
        L = d / "inc.csv"
        L.write_text("video,start_s,end_s,behaviour\n" + "".join(f"i{j},0,4,Harassment\n" for j in range(6)))
        (d / "val.txt").write_text("".join(f"i{j}\n" for j in range(6)) + "".join(f"n{j}\n" for j in range(10)))
        one = lambda vid, s: dict(video=vid, t0=np.zeros(1), t1=np.full(1, 4.0), scores=np.full(1, float(s)))
        for name, inc, fa in (("ref", [9, 8, 7, 6, 5, 4], 5), ("lossy", [9, 1, 1, 1, 1, 1], 0),
                              ("good", [9, 8, 7, 6, 1, 1], 2), ("better", [9, 8, 7, 6, 5, 1], 3)):
            c = d / "cand" / name
            (c / "cams12").mkdir(parents=True)
            save_scores(c / "val_scores.pkl", [one(f"i{j}", s) for j, s in enumerate(inc)] +
                        [one(f"n{j}", j * 0.3) for j in range(10)])
            (c / "cams12" / "per_camera.json").write_text(json.dumps(dict(per_camera=dict(
                false_alarms=fa, hours=24.0, fa_per_day=fa, fa_upper95=fa + 3))))
        _run("filter_select.py", "--root", d / "cand", "--candidates", "ref", "lossy", "good", "better",
             "--reference", "ref", "--labels", L, "--val-ids", d / "val.txt", "--out", d / "sel")
        assert (d / "sel" / "chosen.txt").read_text().strip() == "good"


def test_vlm2_parts():
    """15 Nov: crop boxes, IITB anomaly spans, recipes, footage hours without ignored spans, worst-source lines."""
    import pickle
    from warning_signs.evaluation import save_scores
    sys.path.insert(0, str(ROOT / "scripts"))
    from budget_curve import footage, line_for_budget, val_curve
    from iitb_labels import spans
    from vlm_mix import frames_of, mix, parts
    from vlm_targets import crop_box
    b = crop_box([[100, 100, 140, 220], [150, 110, 190, 230]], 1920, 1080)
    assert abs((b[2] - b[0]) / (b[3] - b[1]) - 1920 / 1080) < 1e-6 and b[0] >= 0 and b[3] <= 1080
    assert b[0] <= 100 and b[2] >= 190 and b[1] <= 100 and b[3] >= 230 and b[3] - b[1] >= 0.3 * 1080 - 1e-6
    assert np.allclose(crop_box(np.zeros((0, 4)), 640, 360), [0, 0, 640, 360])
    assert np.allclose(crop_box([[600, 300, 640, 360]], 640, 360)[[2, 3]], [640, 360])     # shifted inside
    lab = np.zeros(250); lab[50:75] = 1; lab[100:110] = 1
    assert spans(lab, 25.0, 0.5) == [[1.5, 3.5], [3.5, 4.9]] or spans(lab, 25.0, 0.5) == [[1.5, 4.9]]
    assert parts("crop/matched")[0] == ("crop_fast", "snatching") and frames_of("crop/matched") == 40
    assert frames_of("full_std/max_all") == 8 and len(parts("full_std/max_specific")) == 5
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        t0 = np.arange(0, 100, 2.0)
        for v, q, val in (("crop_std", "combined", 0.2), ("crop_fast", "snatching", 0.9), ("crop_fast", "contact", np.nan)):
            (d / v).mkdir(exist_ok=True)
            s = np.full(len(t0), val); s[0] = np.nan
            save_scores(d / v / f"{q}.pkl", [dict(video="a", t0=t0, t1=t0 + 4, scores=s)])
        for v, q in parts("crop/matched"):
            if not (d / v / f"{q}.pkl").exists():
                (d / v).mkdir(exist_ok=True)
                save_scores(d / v / f"{q}.pkl", [dict(video="a", t0=t0, t1=t0 + 4, scores=np.full(len(t0), np.nan))])
        m = mix(d, "crop/matched")[0]["scores"]
        assert np.isnan(m[0]) and np.allclose(m[1:], 0.9)
        # footage hours drop by the ignored time; a line must keep both sets within the budget
        ta = np.arange(0, 2000, 2.0)             # long quiet footage: one alarm = 43 per day
        save_scores(d / "a.pkl", [dict(video="q", t0=ta, t1=ta + 4, scores=np.where(ta == 50, 5.0, -10.0))])
        save_scores(d / "b.pkl", [dict(video="z", t0=t0, t1=t0 + 4, scores=np.where(t0 == 10, 3.0, -10.0))])   # 102 s
        (d / "ign.csv").write_text("video,start_s,end_s,behaviour\nz,8,16,x\nz,14,20,x\n")
        fb = footage(d / "b.pkl", None, d / "ign.csv")
        assert abs(fb[0]["hours"] - (102 - 12) / 3600) < 1e-9
        fa = footage(d / "a.pkl")
        curve, top = val_curve([fa, footage(d / "b.pkl")], 200.0, 100)
        assert line_for_budget(curve, top, 100.0) > 3.0           # b's 3.0 alarm (847 per day) breaks 100/day
        curve, top = val_curve([fa, fb], 200.0, 100)               # inside b's ignored span: only a counts
        assert line_for_budget(curve, top, 100.0) == 3.0


def test_vlm2_chain():
    """15 Nov: vlm_targets -> vlm_check (fake VLM) -> vlm_select -> combine (recipe + lone-person branch) ->
    budget_curve with two validation footage sets, end to end on synthetic scenes and generated videos."""
    try:
        import cv2
        import torch  # noqa: F401
    except ImportError:
        print("torch or cv2 not installed; skipping")
        return
    import pickle
    from warning_signs.synth import LOOKALIKES, POSITIVES, make_scene, render
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        P, Vd, W, L = d / "poses", d / "videos", d / "windows", d / "labels"
        L.mkdir()
        inc, k, ids = ["video,start_s,end_s,behaviour"], 0, {"ex": [], "na": [], "nb": []}
        sets = {"ex": [("Harassment", n) for n in POSITIVES[:4]] + [("Normal", n) for n in LOOKALIKES[:4]],
                "na": [("", n) for n in LOOKALIKES[:3]], "nb": [("", n) for n in LOOKALIKES[3:6]]}
        for part, scenes in sets.items():
            for cls, name in scenes:
                rng = np.random.default_rng([5, k])
                sc = make_scene(name, rng, duration=16.0, fps=10.0, n_background=1)
                poses = render(sc, rng, width=640, height=360)
                stem = f"c{k:02d}"
                for root in (P, Vd):
                    (root / part / cls).mkdir(parents=True, exist_ok=True)
                synthetic.save(poses, P / part / cls / f"{stem}.npz")
                vw = cv2.VideoWriter(str(Vd / part / cls / f"{stem}.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (640, 360))
                for t in range(sc.T):
                    vw.write(np.full((360, 640, 3), (t * 7 + k * 13) % 255, np.uint8))
                vw.release()
                vid = (f"ex_{cls.lower()}_" if part == "ex" else f"{part}_") + stem
                ids[part].append(vid)
                if part == "ex" and cls != "Normal":
                    inc += [f"{vid},{s:.2f},{e:.2f},{b}" for s, e, b in sc.incidents]
                k += 1
        (L / "inc.csv").write_text("\n".join(inc) + "\n")
        (L / "ign.csv").write_text(f"video,start_s,end_s,behaviour\n{ids['nb'][0]},0,6,iitb_anomaly\n")
        (L / "snatch.csv").write_text("video,start_s,end_s,behaviour\n")
        for cls in ("Harassment", "Normal"):
            _run("build_windows.py", "--poses", P / "ex" / cls, "--out", W / "ex" / cls, "--prefix", f"ex_{cls.lower()}_",
                 "--labels", L / "inc.csv", "--min-visible", "0.15", "--min-covis", "0.1", "--radius", "6")
        for part in ("na", "nb"):
            _run("build_windows.py", "--poses", P / part, "--out", W / part, "--prefix", f"{part}_")
        (L / "val.txt").write_text("\n".join(ids["ex"]) + "\n")
        (L / "train.txt").write_text("\n".join(ids["ex"][:3] + ids["ex"][4:6]) + "\n")
        _run("train_gnn.py", "--windows", W / "ex", "--train-ids", L / "train.txt", "--val-ids", L / "val.txt",
             "--test-ids", L / "val.txt", "--epochs", "1", "--save-scores", "--out", d / "m", "--encoder", "small")
        ck = d / "m" / "gnn_seed0.pt"
        S = d / "skel"
        S.mkdir()
        for part in ("na", "nb"):
            _run("score_gnn.py", "--ckpt", ck, "--windows", W / part, "--out", S / f"{part}.pkl")
        T = d / "targets"
        out = _run("vlm_targets.py", "--windows", W / "ex", "--scores", d / "m" / "val_scores.pkl", "--all", "--ckpts", ck, ck,
                   "--poses", P / "ex", "--prefix", "ex_", "--folder-in-id", "--out", T / "ex.pkl")
        assert "pair windows" in out, out
        for part in ("na", "nb"):
            _run("vlm_targets.py", "--windows", W / part, "--scores", S / f"{part}.pkl", "--gate=-1e9", "--ckpts", ck,
                 "--poses", P / part, "--prefix", f"{part}_", "--out", T / f"{part}.pkl")
        tex = pickle.load(open(T / "ex.pkl", "rb"))
        assert len(tex) == len(ids["ex"]) and all(t["box"].shape[1] == 4 for t in tex)
        b = np.concatenate([t["box"] for t in tex])
        assert (b[:, 0] >= -1e-3).all() and (b[:, 2] <= 640 + 1e-3).all() and np.allclose((b[:, 2] - b[:, 0]) / (b[:, 3] - b[:, 1]), 640 / 360, atol=1e-3)
        mg = float(_run("vlm_targets.py", "--print-motion-gate", "--targets", T / "na.pkl", T / "nb.pkl", "--quantile", "0.5"))
        A = d / "A"
        common = ["--fake", "--variants", "full:std", "crop:std", "crop:fast", "crop:long"]
        out = _run("vlm_check.py", *common, "--targets", T / "ex.pkl", "--videos", Vd / "ex", "--video-prefix", "ex_",
                   "--folder-in-id", "--ids", L / "val.txt", "--min-score=-1e9", "--single-min-motion=-1e9", "--out", A / "extranom")
        assert "done:" in out, out
        again = _run("vlm_check.py", *common, "--targets", T / "ex.pkl", "--videos", Vd / "ex", "--video-prefix", "ex_",
                     "--folder-in-id", "--ids", L / "val.txt", "--min-score=-1e9", "--single-min-motion=-1e9",
                     "--reuse", A / "extranom", "--out", d / "A2")
        assert "nothing left to ask" in again, again
        plan = d / "plan.txt"                    # two footage sets, one model load
        plan.write_text("".join(f"--targets {T / (part + '.pkl')} --videos {Vd / part} --video-prefix {part}_ "
                                f"--min-score=-1e9 --single-min-motion={mg} --sample 20 --out {A / name} --hours 1\n"
                                for part, name in (("na", "meva0312"), ("nb", "iitb"))))
        out = _run("vlm_check.py", *common, "--plan", plan)
        assert out.count("done:") == 2 and (A / "iitb" / "crop_long" / "chasing.pkl").exists(), out
        sc = pickle.load(open(A / "extranom" / "crop_long" / "following.pkl", "rb"))
        assert sum(np.isfinite(v["scores"]).sum() for v in sc) > 0
        # 25 Nov, the box view: targets carry the ids of the flagged people; the box view draws a rectangle on
        # them (the fake model answers from the pixels, so its number changes); whole-frame answers are copied
        # by --reuse and only the box view goes to the model; the question about the boxes is asked there only.
        import json
        from vlm_check import Marks, draw_boxes
        assert all(t["who"].shape == (len(t["t0"]), 2) for t in tex)
        pw = np.concatenate([t["who"][t["kind"] == 0] for t in tex])
        assert len(pw) and (pw >= 0).all() and (pw[:, 0] != pw[:, 1]).all()
        t0x = next(t for t in tex if (t["kind"] == 0).any())
        pf = next(f for f in (P / "ex").rglob("*.npz") if t0x["video"].endswith(f.stem))
        mk = Marks(pf)
        wi = int(np.flatnonzero(t0x["kind"] == 0)[0])
        got = [mk.at(t0x["who"][wi], t) for t in np.linspace(t0x["t0"][wi], t0x["t1"][wi], 8)]
        assert max(len(g) for g in got) == 2 and mk.at(t0x["who"][wi], 1e6) == [] and mk.at([-1, 10**7], 1.0) == []
        grey = np.full((360, 640, 3), 90, np.uint8)
        red = draw_boxes(grey, [np.array([100.0, 100, 160, 240])], 448)
        assert (grey == 90).all() and (red[..., 2] == 255).sum() > 300 and (red[100:241, 100:161] == 90).all()   # line outside the box
        two = draw_boxes(grey, [np.array([100.0, 100, 160, 240]), np.array([170.0, 105, 230, 245])], 448)   # side by side
        far = draw_boxes(grey, [np.array([100.0, 100, 160, 240]), np.array([400.0, 105, 460, 245])], 448)
        assert (two[100:241, 100:231] == 90).all() and (two[..., 2] == 255).any()           # one box around both
        assert (far[100:241, 100:161] == 90).all() and (far[105:246, 400:461] == 90).all() and (far[170, 180:380] == 90).all()
        assert (far[170, 60:100, 2] == 255).any() and (far[170, 360:400, 2] == 255).any()   # a box on each
        Bx = d / "Bx"
        bq = ["--fake", "--variants", "full:std", "box:std", "--questions", "snatching", "snatching_box"]
        out = _run("vlm_check.py", *bq, "--targets", T / "ex.pkl", "--videos", Vd / "ex", "--video-prefix", "ex_",
                   "--folder-in-id", "--poses", P / "ex", "--ids", L / "val.txt", "--min-score=-1e9",
                   "--single-min-motion=-1e9", "--reuse", A / "extranom", "--out", Bx / "extranom")
        assert "box view:" in out and not (Bx / "extranom" / "full_std" / "snatching_box.pkl").exists(), out
        tm = json.load(open(Bx / "extranom" / "timing_full_std+box_std.json"))
        assert tm["asked_per_view"]["full_std"] == 0 and tm["asked_per_view"]["box_std"] == tm["windows"] > 0, tm
        assert tm["box_view"]["unmarked"] < tm["box_view"]["windows"] and tm["box_view"]["no_pose_file"] == 0, tm
        fs, bs, os_ = (np.concatenate([v["scores"] for v in pickle.load(open(f, "rb"))]) for f in (
            Bx / "extranom" / "full_std" / "snatching.pkl", Bx / "extranom" / "box_std" / "snatching.pkl",
            A / "extranom" / "full_std" / "snatching.pkl"))
        m = np.isfinite(fs) & np.isfinite(bs)
        assert np.array_equal(fs, os_, equal_nan=True) and m.sum() > 5 and (fs[m] != bs[m]).mean() > 0.5
        for part, name in (("na", "meva0312"), ("nb", "iitb")):
            _run("vlm_check.py", *bq, "--targets", T / f"{part}.pkl", "--videos", Vd / part, "--video-prefix", f"{part}_",
                 "--poses", P / part, "--min-score=-1e9", f"--single-min-motion={mg}", "--sample", "20",
                 "--reuse", A / name, "--out", Bx / name)
        out = _run("vlm_select.py", "--cand", f"full={Bx}::full_std/snatching", f"box={Bx}::box_std/snatching",
                   f"box_pointed={Bx}::box_std/snatching_box", "--normal-sets", "meva0312", "iitb", "--targets", T / "ex.pkl",
                   "--labels", L / "inc.csv", "--val-ids", L / "val.txt", "--gate=-1e9", "--motion-gate", mg,
                   "--baseline", "full", "--min-gain", "2", "--share-at", "0.2", "0.3", "--out", d / "selbox")
        txt = (d / "selbox" / "selection.md").read_text()
        assert "full stays unless" in txt and "meva0312 >= 0.2" in txt and "iitb >= 0.3" in txt, txt
        c = {r["cand"].split("::")[0]: r["caught"]["0.98"] for r in json.load(open(d / "selbox" / "rows.json"))}
        pick = (d / "selbox" / "chosen.txt").read_text().split("::")[0]
        top = max(c["box"], c["box_pointed"])
        assert (pick == "full") == (top < c["full"] + 2) and (pick == "full" or c[pick] == top), (c, pick)
        # 26 Nov, the second look: only windows the quick answer put at 0.3 or more are looked at again (three
        # views, six questions); the hidden states of two questions are saved and a rerun finds everything done.
        Lk = d / "Lk"
        lq = ["--fake", "--variants", "full:std", "full:long", "hi:std", "--questions", "snatching", "snatch_contrast",
              "combined", "contact", "assault", "ordinary", "--feats", "combined", "snatching",
              "--min-prev", "full_std/snatching:0.3"]
        runs = {"extranom": ("ex", ["--folder-in-id", "--ids", L / "val.txt", "--min-score=-1e9", "--single-min-motion=-1e9"]),
                "meva0312": ("na", ["--min-score=-1e9", f"--single-min-motion={mg}", "--sample", "20"]),
                "iitb": ("nb", ["--min-score=-1e9", f"--single-min-motion={mg}", "--sample", "20"])}
        for name, (part, opt) in runs.items():
            args = [*lq, "--targets", T / f"{part}.pkl", "--videos", Vd / part, "--video-prefix", f"{part}_", *opt,
                    "--reuse", Bx / name, Lk / name, "--prev", Bx / name, "--out", Lk / name]
            out = _run("vlm_check.py", *args)
            quick = np.concatenate([v["scores"] for v in pickle.load(open(Bx / name / "full_std" / "snatching.pkl", "rb"))])
            n_hi = int(np.sum(np.nan_to_num(quick, nan=-1.0) >= 0.3))
            assert f"--min-prev full_std/snatching:0.3: {n_hi} of" in out, out
            if not n_hi:
                continue
            hi = np.concatenate([v["scores"] for v in pickle.load(open(Lk / name / "hi_std" / "ordinary.pkl", "rb"))])
            assert np.array_equal(np.isfinite(hi), np.nan_to_num(quick, nan=-1.0) >= 0.3)
            z = np.load(Lk / name / "full_long" / "feats_combined.npz")
            assert z["X"].shape == (n_hi, 12) and z["X"].dtype == np.float16 and len(z["video"]) == n_hi
            assert not (Lk / name / "hi_std" / "feats_contact.npz").exists()
            tm = json.load(open(Lk / name / "timing_full_std+full_long+hi_std.json"))
            assert tm["windows"] == n_hi and set(tm["model_s_per_view"]) == {"full_std", "full_long", "hi_std"}, tm
            assert "nothing left to ask" in _run("vlm_check.py", *args)
        out = _run("look_select.py", "--root", Lk, "--quick-root", Bx, "--quick", "full_std/snatching", "--tau", "0.3",
                   "--views", "full_std", "full_long", "hi_std", "--normal-sets", "meva0312", "iitb", "--targets", T / "ex.pkl",
                   "--labels", L / "inc.csv", "--val-ids", L / "val.txt", "--gate=-1e9", "--motion-gate", mg,
                   "--out", d / "sellook")
        lrows = json.load(open(d / "sellook" / "rows.json"))
        pick = (d / "sellook" / "chosen_view.txt").read_text().strip()
        assert "View chosen for the second look" in out and pick in ("full_std", "full_long", "hi_std"), out
        best = {v: max(r["caught"]["0.98"] for r in lrows if r["view"] == v and r["rule"]) for v in ("full_std", "full_long", "hi_std")}
        assert (pick == "full_std") or best[pick] >= best["full_std"] + 2, (best, pick)
        assert lrows[0]["view"].startswith("quick") and any(r["recipe"] == "agree" for r in lrows)
        # the trained read-outs on the second look (levels 1 and 2, with and without CCTV negatives), smoothing
        RO = d / "readout"
        (L / "sval.txt").write_text("\n".join(ids["nb"]) + "\n")
        pt = {"val_scores": "extranom", "test_scores": "extranom", "meva0312": "meva0312", "iitb": "iitb", "meva": "meva0312",
              "snatch": "iitb"}
        out = _run("vlm_readout.py", "--view", "full_long", *[x for k, v in pt.items() for x in ("--part", f"{k}={Lk / v}:{Bx / v}")],
                   "--train", Lk / "extranom", "--train-quick", Bx / "extranom", "--labels", L / "inc.csv",
                   "--train-ids", L / "val.txt", "--snatch-labels", L / "snatch.csv", "--snatch-val-ids", L / "sval.txt",
                   "--iitb-ignore", L / "ign.csv", "--tau", "0.3", "--k", "2", "--fold", "A", "--out", RO)
        assert "training clips:" in out and "level 2: weights" in out, out
        for nm in ("look_snatch", "look_contrast", "look_agree", "look_notord", "look_mean2", "read1x", "read2x", "read1_fA", "read2_fA"):
            for part in pt:
                sc = np.concatenate([v["scores"] for v in pickle.load(open(RO / nm / f"{part}.pkl", "rb"))])
                f_ = sc[np.isfinite(sc)]
                assert len(f_) and (f_ >= 0).all() and (f_ <= 1).all(), (nm, part)
        qv_ = np.concatenate([v["scores"] for v in pickle.load(open(Bx / "extranom" / "full_std" / "snatching.pkl", "rb"))])
        r1 = np.concatenate([v["scores"] for v in pickle.load(open(RO / "read1x" / "val_scores.pkl", "rb"))])
        assert np.array_equal(np.isfinite(r1), np.isfinite(qv_)) and (r1[np.nan_to_num(qv_, nan=1.0) < 0.3] == 0).all()
        assert (r1[np.nan_to_num(qv_, nan=-1.0) >= 0.3] > 0).all()
        from smooth_scores import smooth
        assert np.allclose(smooth([0, 2, 4, 6, 20], [0.2, 0.8, -1.0, 0.4, 0.6], 2.0), [0.5, 0.5, -1.0, 0.2, 0.3])
        cands = [f"x=d::{v}/{r}" for v in ("full_std", "crop_std") for r in ("combined", "max_all")] + ["x=d::crop/matched"]
        cands = [c.replace("::", "::").replace("=d::", f"={A}::") for c in cands]
        out = _run("vlm_select.py", "--cand", *cands, "--targets", T / "ex.pkl", "--labels", L / "inc.csv",
                   "--val-ids", L / "val.txt", "--gate=-1e9", "--motion-gate", mg, "--test-windows", "100",
                   "--max-test-hours", "10", "--out", d / "sel")
        chosen = (d / "sel" / "chosen.txt").read_text().strip()
        assert chosen.startswith("x::") and "caught at 98% line" in (d / "sel" / "selection.md").read_text(), out
        assert _run("vlm_mix.py", "--recipe", "crop/matched", "--variants-of").split() == ["crop:fast", "crop:long", "crop:std"]
        # pipelines: skeleton + VLM sum with the lone-person branch; footage sets as budget_curve expects them
        pipe, sk = d / "pipe", d / "sk"
        pipe.mkdir(), sk.mkdir()
        for part, src in (("val_scores", d / "m" / "val_scores.pkl"), ("test_scores", d / "m" / "test_scores.pkl"),
                          ("meva0312", S / "na.pkl"), ("iitb", S / "nb.pkl"), ("meva", S / "na.pkl"), ("snatch", S / "nb.pkl")):
            (sk / f"{part}.pkl").write_bytes(pathlib.Path(src).read_bytes())
            vdir = A / {"val_scores": "extranom", "test_scores": "extranom", "meva0312": "meva0312", "iitb": "iitb",
                        "meva": "meva0312", "snatch": "iitb"}[part]
            tg = T / ({"val_scores": "ex", "test_scores": "ex", "meva0312": "na", "iitb": "nb", "meva": "na", "snatch": "nb"}[part] + ".pkl")
            out = _run("combine_scores.py", "--skeleton", src, "--vlm", vdir, "--vlm-recipe", "crop/matched", "--gate", "0.0",
                       "--mode", "sum", "--ref", d / "m" / "val_scores.pkl", "--targets", tg, "--single-min-motion", mg,
                       "--out", pipe / f"{part}.pkl")
            assert "lone-person windows checked" in out, out
        out = _run("budget_curve.py", "--pipeline", f"skeleton={sk}", "--pipeline", f"vlm={pipe}", "--labels", L / "inc.csv",
                   "--val-ids", L / "val.txt", L / "train.txt", "--val-footage", "meva0312", f"iitb={L / 'ign.csv'}",
                   "--test-ids", L / "val.txt", "--snatch-labels", L / "snatch.csv", "--budgets", "5", "500",
                   "--out", d / "curve")
        assert "MEVA 12 Mar false alarms" in out and "IITB-Corridor false alarms" in out and "every set must stay" in out, out
        # 26 Nov: a read-out pipeline (gate mode) and its smoothed version in the curve, with the guard on normal clips
        rp = d / "pipe_read"
        for part, src in (("val_scores", d / "m" / "val_scores.pkl"), ("test_scores", d / "m" / "test_scores.pkl"),
                          ("meva0312", S / "na.pkl"), ("iitb", S / "nb.pkl"), ("meva", S / "na.pkl"), ("snatch", S / "nb.pkl")):
            tg = T / ({"val_scores": "ex", "test_scores": "ex", "meva0312": "na", "iitb": "nb", "meva": "na", "snatch": "nb"}[part] + ".pkl")
            _run("combine_scores.py", "--skeleton", src, "--vlm", RO / "read1_fA" / f"{part}.pkl", "--gate=-1e9", "--mode", "gate",
                 "--targets", tg, "--single-min-motion", mg, "--out", rp / f"{part}.pkl")
        _run("smooth_scores.py", "--in", rp, "--out", d / "pipe_read_sm")
        out = _run("budget_curve.py", "--pipeline", f"skeleton={sk}", "--pipeline", f"read1={rp}", "--pipeline",
                   f"read1_sm={d / 'pipe_read_sm'}", "--labels", L / "inc.csv", "--val-ids", L / "val.txt",
                   "--val-footage", "meva0312", f"iitb={L / 'ign.csv'}", "--test-ids", L / "val.txt", "--snatch-labels",
                   L / "snatch.csv", "--budgets", "500", "--max-val-normals", "0", "--out", d / "curve2")
        cj = json.load(open(d / "curve2" / "curve.json"))
        assert all("eligible" in r for r in cj["rows"]) and "may be chosen" in out, out
        pick = next(r for r in cj["rows"] if r["pipeline"] == cj["chosen"]["500.0"])
        assert pick["eligible"] or not any(r["eligible"] for r in cj["rows"]), cj["chosen"]
        out = _run("fold_summary.py", "--fold", f"A={d / 'curve2' / 'curve.json'}", "--only", "read1_sm", "--out", d / "fs.md")
        assert "| read1_sm |" in out, out


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"ok  {name}")
