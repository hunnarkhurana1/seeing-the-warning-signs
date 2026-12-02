"""Friendly footage (26 Nov; hpc/unseen.sh with SET=friendly): harmless close interactions that the trained scorer
has never been shown, after it raised false alarms on BEHAVE while people met, walked together and split up.

  AIRTLab (Bianculli et al., Data in Brief 2020; staged, two cameras, 1920x1080): 120 non-violent clips (hugs,
          high fives, clapping, exulting, gesticulating) and 230 violent clips (staged fights).
  CAVIAR  (INRIA lobby, one wide-angle camera, 384x288): 27 acted clips: Meet_*, Walk*, Browse*, LeftBag*, Rest_*
          and four Fight_* clips.

This script makes one flat folder of links with unique names (the two sets reuse file names), and a split that is
fixed here, before any result:
  ids   air_nv_c1_007 (AIRTLab, non-violent, camera 1, action 7), air_v_c2_113 (violent), cav_Meet_WalkTogether1
  fit   harmless clips the scorer may be trained on as negatives: AIRTLab non-violent actions with an odd number
        (both cameras of an action stay together), and every second CAVIAR harmless clip (sorted by name: the
        1st, 3rd, ...)
  held  never used for training, only reported: the other harmless clips, every AIRTLab violent clip and CAVIAR's
        four fight clips (to see that incidents are still caught)
CAVIAR's Rest_* clips (a person falls or lies on the floor) are in neither list: not a harmless interaction, and
not an incident of our kind. They still get skeletons and answers.

  python scripts/friendly_setup.py --airtlab $RAW/airtlab --caviar $RAW/caviar --out $RAW/friendly --lists $UN
"""
import argparse
import os
import pathlib
import re

PREFIX = "fr_"


def plan(airtlab, caviar):
    """[(id without prefix, source path)] for every video of the two sets."""
    out = []
    for p in sorted(pathlib.Path(airtlab).rglob("*.mp4")):
        parts = [x.lower() for x in p.parts]
        cam = next((x for x in parts if re.fullmatch(r"cam\d", x)), None)
        if cam is None or not p.stem.isdigit():
            continue
        kind = "nv" if "non-violent" in parts else "v"
        out.append((f"air_{kind}_c{cam[3:]}_{int(p.stem):03d}", p))
    for p in sorted(pathlib.Path(caviar).glob("*.mpg")):
        out.append((f"cav_{p.stem}", p))
    return out


def split(names):
    """(fit, held) lists of ids without prefix, by the fixed rule in the module text."""
    fit, held = [], []
    harmless_cav = sorted(n for n in names if n.startswith("cav_") and not n.startswith(("cav_Fight_", "cav_Rest_")))
    for n in sorted(names):
        if n.startswith("air_nv_"):
            (fit if int(n.rsplit("_", 1)[1]) % 2 == 1 else held).append(n)
        elif n.startswith("air_v_") or n.startswith("cav_Fight_"):
            held.append(n)
        elif n in harmless_cav:
            (fit if harmless_cav.index(n) % 2 == 0 else held).append(n)
    return fit, held


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--airtlab", required=True)
    ap.add_argument("--caviar", required=True)
    ap.add_argument("--out", required=True, help="flat folder of links")
    ap.add_argument("--lists", required=True, help="folder for ids_fit.txt and ids_held.txt")
    a = ap.parse_args()
    items = plan(a.airtlab, a.caviar)
    names = [n for n, _ in items]
    assert len(names) == len(set(names)), "two videos got the same id"
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for n, src in items:
        dst = out / (n + src.suffix.lower())
        if dst.exists() or dst.is_symlink():
            continue
        try:
            os.link(src, dst)                             # same file system: no extra space, plain files for OpenCV
        except OSError:
            os.symlink(os.path.relpath(src, out), dst)
    fit, held = split(names)
    lists = pathlib.Path(a.lists)
    lists.mkdir(parents=True, exist_ok=True)
    (lists / "ids_fit.txt").write_text("".join(f"{PREFIX}{n}\n" for n in fit))
    (lists / "ids_held.txt").write_text("".join(f"{PREFIX}{n}\n" for n in held))
    k = lambda rows, s: sum(1 for n in rows if n.startswith(s))
    print(f"{len(items)} videos -> {out}")
    print(f"fit (scorer negatives): {len(fit)} = AIRTLab non-violent {k(fit, 'air_nv_')}, CAVIAR harmless {k(fit, 'cav_')}")
    print(f"held (reported only): {len(held)} = AIRTLab non-violent {k(held, 'air_nv_')}, AIRTLab violent {k(held, 'air_v_')}, "
          f"CAVIAR harmless {sum(1 for n in held if n.startswith('cav_') and not n.startswith('cav_Fight_'))}, "
          f"CAVIAR fights {k(held, 'cav_Fight_')}")
    print(f"in neither list: {sorted(set(names) - set(fit) - set(held))}")


if __name__ == "__main__":
    main()
