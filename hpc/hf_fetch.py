"""Download a Hugging Face model repo over many connections at once (15 Nov 2026).

From the login node one connection to Hugging Face gives ~0.75 MB/s (measured 15 Nov), so a 31 GB model
would take half a day with plain wget. Each big file is fetched in parts (--part-mb) by curl, --connections
parts at a time; every part's size is checked (5 tries each), the parts are joined with cat (curl and cat do
the writing: Python downloaders hit "Bad address" on Lustre on 26 Oct), and the joined file's size is checked
against the Hub's. Files already complete are skipped, so a rerun continues. When every file is complete,
DIR/.complete is written (hpc/vlm2.sh releases the GPU jobs only then). Standard library only.

  python hpc/hf_fetch.py Qwen/Qwen3.6-27B-FP8 $WEIGHTS/qwen3.6-27b-fp8 --connections 24
"""
import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor


def size_of(p):
    return p.stat().st_size if p.exists() else -1


def curl(url, out, rng=None, tries=5):
    for _ in range(tries):
        cmd = ["curl", "-s", "-L", "--retry", "3", "--max-time", "3600", "-o", str(out)]
        if rng:
            cmd += ["-r", f"{rng[0]}-{rng[1]}"]
        subprocess.run(cmd + [url], check=False)
        want = (rng[1] - rng[0] + 1) if rng else None
        if out.exists() and (want is None or size_of(out) == want):
            return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo")
    ap.add_argument("dir")
    ap.add_argument("--connections", type=int, default=24)
    ap.add_argument("--part-mb", type=int, default=96)
    ap.add_argument("--big-mb", type=int, default=200, help="files above this many MB are fetched in parts")
    a = ap.parse_args()
    d = pathlib.Path(a.dir)
    d.mkdir(parents=True, exist_ok=True)
    info = json.load(urllib.request.urlopen(f"https://huggingface.co/api/models/{a.repo}?blobs=true", timeout=60))
    files = [(s["rfilename"], int(s.get("size") or 0)) for s in info["siblings"]
             if not s["rfilename"].startswith(".") and s["rfilename"] != "README.md"]
    total, bad = sum(z for _, z in files), []
    print(f"{a.repo}: {len(files)} files, {total / 1e9:.1f} GB -> {d}", flush=True)
    for name, size in sorted(files, key=lambda x: x[1]):
        out, url = d / name, f"https://huggingface.co/{a.repo}/resolve/main/{name}"
        out.parent.mkdir(parents=True, exist_ok=True)
        if size and size_of(out) == size:
            continue
        if size < a.big_mb * 2**20:
            if out.exists():
                out.unlink()
            ok = curl(url, out) and (not size or size_of(out) == size)
        else:
            pdir = d / ".parts" / name
            pdir.mkdir(parents=True, exist_ok=True)
            step = a.part_mb * 2**20
            ranges = [(o, min(o + step, size) - 1) for o in range(0, size, step)]
            parts = [pdir / f"{i:05d}" for i in range(len(ranges))]
            with ThreadPoolExecutor(a.connections) as pool:
                got = list(pool.map(lambda x: size_of(x[1]) == x[0][1] - x[0][0] + 1 or curl(url, x[1], x[0]),
                                    zip(ranges, parts)))
            ok = all(got)
            if ok:
                with open(out, "wb") as fh:
                    subprocess.run(["cat", *map(str, parts)], stdout=fh, check=True)
                ok = size_of(out) == size
                if ok:
                    shutil.rmtree(pdir)
        print(f"{'ok' if ok else 'FAILED'} {name} ({size / 1e9:.2f} GB)", flush=True)
        if not ok:
            bad.append(name)
    if not bad:
        shutil.rmtree(d / ".parts", ignore_errors=True)
        (d / ".complete").write_text(f"{a.repo}: {len(files)} files, {total} bytes\n")   # jobs wait for this
    print(f"done: {len(files) - len(bad)}/{len(files)} files complete" + (f"; failed: {bad}" if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
