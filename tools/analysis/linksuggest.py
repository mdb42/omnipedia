"""Cross-section link candidates from the site's dense passage vectors.

For each article A and each article B across a boundary (course article <-> library, reading note <-> explainer),
score(A, B) = the best cosine between a passage of A and the LEAD passage(s) of B (B's first two passages, which
say what B establishes). A candidate is a pair A -> B that A does not link already. Calibrated against existing
links: the threshold is reported as the percentile of existing cross-boundary links' scores.

    .venv/Scripts/python.exe tools/analysis/linksuggest.py OUT.tsv   (from the repository root)

Needs the dense vectors (python tools/search/dense_build.py). Candidates are suggestions for an agent or a
person to accept or reject with a sentence of context; nothing is linked automatically. Passages under
References, Further reading, Sources, Notes or Bibliography are not used as sources of a link. At most
five candidates per source page, threshold = median score of the existing cross-boundary links.
"""
import collections
import importlib
import sys
import types
from pathlib import Path

import numpy as np

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools' / 'experiments' / 'neural-ranking'))
pkg = types.ModuleType('app'); pkg.__path__ = [str(ROOT / 'app')]; sys.modules['app'] = pkg
W = importlib.import_module('app.wiki')
import sitedense  # noqa: E402

arts = [a for a in W.Wiki().all() if a.get('type') != 'topic']
by = {a['slug']: a for a in arts}
z = np.load(ROOT / 'app' / 'content' / '.dense' / 'vectors.npz', allow_pickle=False)
pid_vec = {str(p): v for p, v in zip(z['pids'], z['vectors'])}
SKIP = {'references', 'further reading', 'sources', 'notes', 'bibliography'}
passages = [p for p in sitedense.passages_of(arts) if p['pid'] in pid_vec]
V = np.stack([pid_vec[p['pid']] for p in passages]).astype(np.float32)
V /= np.linalg.norm(V, axis=1, keepdims=True)


def kind(a):
    if a['section'] == 'wiki':
        return 'course'
    return 'note' if a.get('authors') else 'explainer'


def crosses(a, b):
    ka, kb = kind(a), kind(b)
    return ka != kb  # course<->note, course<->explainer, note<->explainer


slugs = sorted(by)
idx = {s: i for i, s in enumerate(slugs)}
lead_rows = collections.defaultdict(list)
for r, p in enumerate(passages):
    if p['ordinal'] <= 2:
        lead_rows[p['slug']].append(r)
lead_slugs = [s for s in slugs if lead_rows[s]]
L = np.stack([V[lead_rows[s]].mean(0) for s in lead_slugs]); L /= np.linalg.norm(L, axis=1, keepdims=True)
S = V @ L.T  # passages x lead pages

best = {}  # (A, B) -> (score, pid)
for r, p in enumerate(passages):
    A = p['slug']
    if (p['heading'] or '').strip().lower() in SKIP:
        continue
    row = S[r]
    for j in np.argsort(-row)[:12]:
        B = lead_slugs[j]
        if B == A or not crosses(by[A], by[B]):
            continue
        sc = float(row[j])
        if sc > best.get((A, B), (-1,))[0]:
            best[(A, B)] = (sc, p['pid'], p['heading'] or '')

def linked(A, B):
    return B in set(by[A].get('links') or [])

existing = [v[0] for (A, B), v in best.items() if linked(A, B)]
cands = [(A, B, *v) for (A, B), v in best.items() if not linked(A, B)]
q = np.percentile(existing, [10, 25, 50, 75]) if existing else []
print('existing cross-boundary links seen in top-12:', len(existing), 'score quartiles', np.round(q, 3))
thr = float(np.percentile(existing, 50))
cands = [c for c in cands if c[2] >= thr]
per = collections.defaultdict(list)
for c in sorted(cands, key=lambda c: -c[2]):
    if len(per[c[0]]) < 5:
        per[c[0]].append(c)
rows = [c for v in per.values() for c in v]
print('threshold (median of existing)', round(thr, 3), 'candidates', len(rows), 'source pages', len(per))
cnt = collections.Counter((kind(by[a]), kind(by[b])) for a, b, *_ in rows)
print(cnt)
with open(sys.argv[1], 'w', encoding='utf-8') as f:
    f.write('source\tsource_kind\ttarget\ttarget_kind\tscore\tpassage\theading\ttarget_title\n')
    for a, b, sc, pid, h in sorted(rows, key=lambda c: (c[0], -c[2])):
        f.write(f"{a}\t{kind(by[a])}\t{b}\t{kind(by[b])}\t{sc:.3f}\t{pid}\t{h}\t{by[b]['title']}\n")
