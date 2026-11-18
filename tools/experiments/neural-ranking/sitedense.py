"""The unit 1 dense retriever run on the site's CURRENT pages (not the frozen snapshot), for the ranker registry
(tools/search/eval/rankers.py: 'dense-minilm', 'hybrid-rrf') and for hybrid-retrieval.py.

The passages are cut and cleaned exactly as tools/experiments/dense/encode.py cuts the snapshot (the warehouse's
chunker, 150 to 400 words inside one h2/h3 section; encoded text 'page title. section heading. ' + plain text),
but from whatever pages are passed in. Vectors come from the same pinned model (encode.SPEC:
sentence-transformers/all-MiniLM-L6-v2 at 1110a243fdf4706b3f48f1d95db1a4f5529b4d41, 256 word pieces). A passage
whose encoded text is identical to a snapshot passage reuses the snapshot's cached vector; the rest are encoded
once and kept in <system temp>/dense-retrieval-cache/neural-ranking/site-current-vectors.npz keyed by text hash,
so a later run encodes only passages that changed.

    passages_of(pages)            -> [passage dicts as encode.site_passages() returns them]
    vectors_for(passages)         -> float32 (n, 384), unit rows
    DenseSite(pages)              -> .search(query, limit) -> [(slug, score, pid)], best passage per page (MaxP)
    rrf(lists, k=60)              -> fused slug list (each list's documents ranked 1, 2, ...; ties by slug)

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe).
"""
import hashlib
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DENSE = ROOT / 'tools' / 'experiments' / 'dense'
if str(DENSE) not in sys.path:
    sys.path.insert(0, str(DENSE))
import encode  # noqa: E402

STORE = encode.CACHE / 'neural-ranking' / 'site-current-vectors.npz'


def passages_of(pages):
    W, S, chunker = encode._app('wiki'), encode._app('search'), encode._chunker()
    titles = {a['slug']: a['title'] for a in pages}
    out = []
    for a in sorted(pages, key=lambda a: a['slug']):
        html = str(a['html'])
        headings = [None] + [W.htmllib.unescape(W._TAG.sub('', m.group(3))).strip()
                             for m in W._HEADING.finditer(html)]
        cuts = chunker.chunk(a['body'], len(headings))
        for i, c in enumerate(cuts, start=1):
            md = a['body'][c['start']:c['end']]
            heads, paragraphs = S.plain_text(md, titles)
            plain = ' '.join(heads + paragraphs).replace('…', ' ')
            plain = ' '.join(plain.split())
            if not any(ch.isalpha() for ch in plain):
                continue
            heading = headings[c['section_ordinal']]
            prefix = a['title'] + '. ' + (heading + '. ' if heading else '')
            out.append({'pid': f"{a['slug']}#{i}", 'slug': a['slug'], 'section': a['section'],
                        'title': a['title'], 'ordinal': i, 'section_ordinal': c['section_ordinal'],
                        'heading': heading, 'words': c['word_count'], 'text': prefix + plain})
    return out


def _h(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:24]


def _load_store():
    known = {}
    if STORE.exists():
        z = np.load(STORE, allow_pickle=False)
        for k, v in zip(z['keys'], z['vecs']):
            known[str(k)] = v
    if not known:   # seed from the snapshot's cached vectors (no model run)
        snap = encode.site_passages()
        V = encode.encode([p['text'] for p in snap])
        for p, v in zip(snap, V):
            known[_h(p['text'])] = v
    return known


def vectors_for(passages):
    known = _load_store()
    need = sorted({p['text'] for p in passages if _h(p['text']) not in known})
    if need:
        print(f'sitedense: encoding {len(need)} new or changed passages', file=sys.stderr, flush=True)
        V = encode.model().encode(need, batch_size=encode.BATCH, normalize_embeddings=True,
                                  convert_to_numpy=True, show_progress_bar=False).astype(np.float32)
        for t, v in zip(need, V):
            known[_h(t)] = v
        STORE.parent.mkdir(parents=True, exist_ok=True)
        keys = sorted(known)
        tmp = STORE.with_name(f'site-current-vectors.{os.getpid()}.tmp.npz')
        np.savez(tmp, keys=np.array(keys), vecs=np.stack([known[k] for k in keys]))
        os.replace(tmp, STORE)
    return np.stack([known[_h(p['text'])] for p in passages]).astype(np.float32)


class DenseSite:
    def __init__(self, pages):
        self.passages = passages_of(pages)
        self.V = vectors_for(self.passages)
        self._q = {}

    def qvec(self, query):
        if query not in self._q:
            self._q[query] = encode.model().encode([query], batch_size=1, normalize_embeddings=True,
                                                   convert_to_numpy=True, show_progress_bar=False)[0].astype(np.float32)
        return self._q[query]

    def search(self, query, limit=100):
        return encode.pages_from_passages(self.V @ self.qvec(query), self.passages, limit=limit)


def rrf(lists, k=60):
    sc = {}
    for lst in lists:
        for r, s in enumerate(lst, 1):
            sc[s] = sc.get(s, 0.0) + 1.0 / (k + r)
    return [s for s, _ in sorted(sc.items(), key=lambda x: (-x[1], x[0]))]
