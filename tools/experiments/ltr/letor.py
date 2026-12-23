"""Loader for LETOR 4.0 MQ2008 (Qin and Liu, 2013, arXiv:1306.2597), shared by the learning-to-rank scripts.

The archive MQ2008.rar is fetched once from the Internet Archive's capture of Microsoft Research's own
download page (the page now points to a OneDrive folder that cannot be fetched without a browser):

    http://web.archive.org/web/20161227202415id_/http://research.microsoft.com/en-us/um/beijing/projects/letor/LETOR4.0/Data/MQ2008.rar

It is cached in the system temp folder (never in the repository), checked against a pinned SHA-256, and its
SHA-1 is also the digest the Internet Archive's index records for that capture (base32
R2F54JXASYWNP76TYU33ZIHNP7FE5QN4). The text files inside are checked against pinned SHA-256 hashes too, so
the result does not depend on which tool unpacked the archive. Unpacking needs a program that reads RAR:
Windows 10 and later ship one (C:\\Windows\\System32\\tar.exe, which is bsdtar); elsewhere bsdtar, 7z or unrar.

Use:

    import letor
    d = letor.load()            # dict: X (15211 x 46, query-level normalized), Xraw (the "min" version),
                                #       y (labels 0, 1, 2), qid (int per row), docid (str per row)
    qs = letor.by_query(d)      # {qid: row index array}, in file order (784 queries)
    for k in range(1, 6):
        tr, va, te = letor.fold(k)   # lists of qids: the five predefined folds (train, validation, test)

Needs NumPy only. Either Python (system 3.13 or the repository's 3.11).  python letor.py  prints a summary
and checks the published counts.
"""
import hashlib
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path

import numpy as np

URL = ("http://web.archive.org/web/20161227202415id_/http://research.microsoft.com/en-us/um/beijing/"
       "projects/letor/LETOR4.0/Data/MQ2008.rar")
RAR_SHA256 = "254e4c0bea025bf6570c2acd2fa68c9fa184fd0c68bf84a04ed54fa72db26838"
RAR_BYTES = 15448795
CACHE = Path(tempfile.gettempdir()) / "letor4-cache"
FILE_SHA256 = {
    "Querylevelnorm.txt": "7efb24b332c0b5b9c402fd40294ee77436050806bf848349da91035b55dac035",
    "min.txt": "14bd0978ca5bd68e1747838e394c9528a5d84218649cd9becdae2a5cffe6eaf8",
    "S1.txt": "f754c61c4a5e2a14b330af767f12d1e88bab336219ae4f6f91a774f8f68b078e",
    "S2.txt": "2104c4f23f0119e0b0726bd80d1170822f37f63639879b0cf8fb43a301517903",
    "S3.txt": "ec7a1b9db068aa6d5e8c4d42d5f7b2a727543b9c1f79c30bed746568fb87ed03",
    "S4.txt": "971ab752d71d7b019c1c512d7ba4a05b1198bdeeda57a10dd69c62f3ac47dbb9",
    "S5.txt": "ce33aa98a1cc42847008f2d4280c30a52b6c8491206893cbc97e412ccb97426b",
}
N_ROWS, N_QUERIES, N_FEATURES = 15211, 784, 46
# readme.txt in the archive: fold k trains on three parts, validates on one, tests on one
FOLDS = {1: ((1, 2, 3), 4, 5), 2: ((2, 3, 4), 5, 1), 3: ((3, 4, 5), 1, 2), 4: ((4, 5, 1), 2, 3), 5: ((5, 1, 2), 3, 4)}

# The feature list of Qin and Liu (2013), "Feature list for supervised ranking", columns 1 to 46.
STREAMS = ["body", "anchor", "title", "URL", "whole document"]
FEATURE_NAMES = ([f"TF of {s}" for s in STREAMS] + [f"IDF of {s}" for s in STREAMS]
                 + [f"TF*IDF of {s}" for s in STREAMS] + [f"DL of {s}" for s in STREAMS]
                 + [f"BM25 of {s}" for s in STREAMS] + [f"LMIR.ABS of {s}" for s in STREAMS]
                 + [f"LMIR.DIR of {s}" for s in STREAMS] + [f"LMIR.JM of {s}" for s in STREAMS]
                 + ["PageRank", "Inlink number", "Outlink number", "Number of slash in URL", "Length of URL",
                    "Number of child page"])
assert len(FEATURE_NAMES) == N_FEATURES


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _download():
    CACHE.mkdir(parents=True, exist_ok=True)
    rar = CACHE / "MQ2008.rar"
    if not rar.exists() or rar.stat().st_size != RAR_BYTES:
        req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=600) as r, open(rar, "wb") as f:
            shutil.copyfileobj(r, f)
    got = _sha256(rar)
    if got != RAR_SHA256:
        raise RuntimeError(f"MQ2008.rar: SHA-256 {got} does not match the pinned {RAR_SHA256}")
    return rar


def _extract(rar):
    out = CACHE / "extracted"
    if (out / "MQ2008" / "Querylevelnorm.txt").exists():
        return out / "MQ2008"
    out.mkdir(parents=True, exist_ok=True)
    tools = [[r"C:\Windows\System32\tar.exe", "-xf", str(rar)], ["bsdtar", "-xf", str(rar)],
             ["7z", "x", "-y", str(rar)], ["unrar", "x", "-y", str(rar)]]
    for cmd in tools:
        try:
            subprocess.run(cmd, cwd=out, check=True, capture_output=True)
        except (OSError, subprocess.CalledProcessError):
            continue
        if (out / "MQ2008" / "Querylevelnorm.txt").exists():
            return out / "MQ2008"
    raise RuntimeError("could not unpack MQ2008.rar: need bsdtar (Windows tar.exe), 7z or unrar")


def _parse(path):
    labels, qids, rows, docids = [], [], [], []
    with open(path, encoding="ascii") as f:
        for line in f:
            head, _, comment = line.partition("#")
            parts = head.split()
            labels.append(int(parts[0]))
            assert parts[1].startswith("qid:")
            qids.append(int(parts[1][4:]))
            vals = []
            for k, item in enumerate(parts[2:], start=1):
                idx, _, v = item.partition(":")
                assert int(idx) == k
                vals.append(float(v))
            assert len(vals) == N_FEATURES
            rows.append(vals)
            docids.append(comment.split("=")[1].split()[0])
    return np.array(rows), np.array(labels), np.array(qids), np.array(docids)


def _files():
    folder = _extract(_download())
    for name, want in FILE_SHA256.items():
        got = _sha256(folder / name)
        if got != want:
            raise RuntimeError(f"{name}: SHA-256 {got} does not match the pinned {want}")
    return folder


def load():
    """The whole dataset, rows in the order of Querylevelnorm.txt (cached as .npz after the first call)."""
    npz = CACHE / "mq2008-v1.npz"
    if npz.exists():
        z = np.load(npz, allow_pickle=False)
        return {k: z[k] for k in z.files}
    folder = _files()
    X, y, qid, docid = _parse(folder / "Querylevelnorm.txt")
    Xraw, y2, qid2, docid2 = _parse(folder / "min.txt")
    assert (y == y2).all() and (qid == qid2).all() and (docid == docid2).all()
    d = {"X": X, "Xraw": Xraw, "y": y, "qid": qid, "docid": docid}
    parts = {}
    for s in range(1, 6):
        _, _, q, _ = _parse(folder / f"S{s}.txt")
        parts[f"S{s}"] = np.array(list(dict.fromkeys(q.tolist())))
    d.update(parts)
    np.savez_compressed(npz, **d)
    return d


def by_query(d):
    """{qid: array of row indices}, queries in file order."""
    out = {}
    for i, q in enumerate(d["qid"].tolist()):
        out.setdefault(q, []).append(i)
    return {q: np.array(v) for q, v in out.items()}


def fold(k, d=None):
    """(train qids, validation qids, test qids) of predefined fold k = 1..5."""
    d = d or load()
    tr, va, te = FOLDS[k]
    return ([q for s in tr for q in d[f"S{s}"].tolist()], d[f"S{va}"].tolist(), d[f"S{te}"].tolist())


if __name__ == "__main__":
    d = load()
    groups = by_query(d)
    print("rows", d["X"].shape, "queries", len(groups), "labels", np.bincount(d["y"]).tolist())
    assert d["X"].shape == (N_ROWS, N_FEATURES) and len(groups) == N_QUERIES
    sizes = [len(v) for v in groups.values()]
    print("documents per query: min", min(sizes), "median", int(np.median(sizes)), "max", max(sizes))
    assert np.median(sizes) == 8            # RankNet's page: "a median of 8 judged documents per query"
    allq = set()
    for k in range(1, 6):
        tr, va, te = fold(k, d)
        assert not (set(tr) & set(va)) and not (set(tr) & set(te)) and not (set(va) & set(te))
        assert len(tr) + len(va) + len(te) == N_QUERIES
        allq |= set(te)
        print(f"fold {k}: train {len(tr)} validation {len(va)} test {len(te)} queries")
    assert allq == set(groups)              # every query is a test query in exactly one fold
    print("ok")
