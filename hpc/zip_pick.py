"""Take a few files out of a big remote zip without downloading the zip (26 Nov 2026).

UCF-Crime on Hugging Face is four zips of 5-6 GB each; the unseen-data test needs about a hundred videos. A zip
has an index at its end, so this script reads the index with HTTP range requests (a few hundred KB), and then
fetches only the byte ranges of the wanted files. curl and cat do the writing (Python writers hit "Bad address"
on Lustre on 26 Oct); sizes and checksums are checked against the index. Files already complete are skipped, so
a rerun continues. Standard library only.

  python hpc/zip_pick.py URL --list                      # name <TAB> bytes of every file in the zip
  python hpc/zip_pick.py URL --pick names.txt --out DIR  # names.txt: one zip member per line; DIR/<base name>
  (--keep-dirs N keeps the last N folders of the member's path under DIR; default 1: DIR/<Class>/<file>)
"""
import argparse
import pathlib
import subprocess
import sys
import urllib.request
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor


class Remote:
    """A read-only, seekable file over HTTP range requests (blocks are cached), enough for zipfile's index."""

    def __init__(self, url, block=1 << 20):
        self.url, self.block, self.pos, self.cache = url, block, 0, {}
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=60) as r:
            self.final = r.geturl()                      # the signed address behind the redirect
            self.size = int(r.headers["Content-Length"])

    def _get(self, a, b):
        err = None
        for attempt in range(5):
            try:
                req = urllib.request.Request(self.final, headers={"Range": f"bytes={a}-{b}"})
                with urllib.request.urlopen(req, timeout=120) as r:
                    data = r.read()
                if len(data) == b - a + 1:
                    return data
            except Exception as e:                       # an expired signed address: resolve again
                err = e
                try:
                    with urllib.request.urlopen(urllib.request.Request(self.url, method="HEAD"), timeout=60) as r:
                        self.final = r.geturl()
                except Exception:
                    pass
        raise IOError(f"range {a}-{b} failed: {err!r}")

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else (self.pos + off if whence == 1 else self.size + off)
        return self.pos

    def read(self, n=-1):
        if n < 0 or self.pos + n > self.size:
            n = self.size - self.pos
        out, end = b"", self.pos + n
        while self.pos < end:
            k = self.pos // self.block
            if k not in self.cache:
                if len(self.cache) > 64:
                    self.cache.clear()
                a = k * self.block
                self.cache[k] = self._get(a, min(a + self.block, self.size) - 1)
            blk = self.cache[k]
            o = self.pos - k * self.block
            take = blk[o:o + (end - self.pos)]
            out += take
            self.pos += len(take)
        return out


def fetch(rem, info, dest, tmpdir):
    """One member -> dest (curl fetches the stored bytes; deflated members are inflated and written by cat)."""
    if dest.exists() and dest.stat().st_size == info.file_size:
        return "kept"
    head = rem._get(info.header_offset, info.header_offset + 29)
    if head[:4] != b"PK\x03\x04":
        raise IOError(f"{info.filename}: no local header")
    n, m = int.from_bytes(head[26:28], "little"), int.from_bytes(head[28:30], "little")
    start = info.header_offset + 30 + n + m
    dest.parent.mkdir(parents=True, exist_ok=True)
    raw = tmpdir / (dest.name + ".part")
    for attempt in range(5):
        subprocess.run(["curl", "-s", "-L", "--retry", "3", "--max-time", "3600", "-r",
                        f"{start}-{start + info.compress_size - 1}", "-o", str(raw), rem.url], check=False)
        if raw.exists() and raw.stat().st_size == info.compress_size:
            break
    else:
        raise IOError(f"{info.filename}: download failed")
    crc = 0
    if info.compress_type == zipfile.ZIP_STORED:
        with open(raw, "rb") as f:
            while chunk := f.read(1 << 22):
                crc = zlib.crc32(chunk, crc)
        subprocess.run(["mv", str(raw), str(dest)], check=True)
    elif info.compress_type == zipfile.ZIP_DEFLATED:
        d = zlib.decompressobj(-15)
        with open(raw, "rb") as f, subprocess.Popen(["sh", "-c", 'cat > "$0"', str(dest)], stdin=subprocess.PIPE) as p:
            while chunk := f.read(1 << 22):
                out = d.decompress(chunk)
                crc = zlib.crc32(out, crc)
                p.stdin.write(out)
            out = d.flush()
            crc = zlib.crc32(out, crc)
            p.stdin.write(out)
            p.stdin.close()
            p.wait()
        raw.unlink()
    else:
        raise IOError(f"{info.filename}: compression method {info.compress_type} not handled")
    if dest.stat().st_size != info.file_size or (crc & 0xFFFFFFFF) != info.CRC:
        dest.unlink()
        raise IOError(f"{info.filename}: size or checksum does not match the zip's index")
    return "fetched"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--pick", help="file with the wanted member names, one per line")
    ap.add_argument("--out")
    ap.add_argument("--keep-dirs", type=int, default=1)
    ap.add_argument("--connections", type=int, default=8)
    a = ap.parse_args()
    rem = Remote(a.url)
    infos = [i for i in zipfile.ZipFile(rem).infolist() if not i.is_dir()]
    if a.list:
        for i in infos:
            print(f"{i.filename}\t{i.file_size}")
        return
    if not (a.pick and a.out):
        sys.exit("--list, or --pick FILE --out DIR")
    want = [l.strip() for l in open(a.pick) if l.strip()]
    by = {i.filename: i for i in infos}
    missing = [w for w in want if w not in by]
    if missing:
        sys.exit(f"not in the zip: {missing[:5]} ...")
    out = pathlib.Path(a.out)
    tmp = out / ".parts"
    tmp.mkdir(parents=True, exist_ok=True)

    def one(w):
        parts = pathlib.PurePosixPath(w).parts
        dest = out.joinpath(*parts[-(a.keep_dirs + 1):])
        try:
            return w, fetch(rem, by[w], dest, tmp)
        except Exception as e:
            return w, f"FAILED {e!r}"
    bad = 0
    with ThreadPoolExecutor(a.connections) as ex:
        for w, res in ex.map(one, want):
            bad += res.startswith("FAILED")
            print(f"{res}\t{w}", flush=True)
    total = sum(by[w].file_size for w in want)
    print(f"{len(want) - bad} of {len(want)} files ({total / 2**30:.2f} GB) in {out}" + (f"; {bad} FAILED: run again" if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
