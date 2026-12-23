"""Every number of the library article query-autocompletion (Queries and Conversations).

Completing this site's page titles from its own links, read as an anchor log (Dang and Croft 2010): each link is a
typed text (its anchor) with a target page. The design is frozen in prereg/query-autocompletion.md (read it first);
this docstring repeats the rules in brief.

    python query-autocompletion.py            # compute, print, write data/query-autocompletion.json, check the page
    QAC_DRAFT=1 python query-autocompletion.py   # report mismatches instead of failing

Run from a checkout of the repository (it imports app.wiki and app.search, and runs app/static/js/search-core.js
under Node, version 18 or later). Needs the .venv (Python 3.11 with NumPy and SciPy). About 5 to 10 minutes on CPU.

What it computes
----------------
1. Pages: app/content/library/*.md except query-autocompletion.md. Events: [[slug]] and [[slug|text]] links in
   page bodies (code removed) to another existing page; typed text = the anchor (or the title for a bare link),
   folded as search-core.js folds; one event per (source, target, folded text).
2. Completers (lists of 8): M1 alphabetical title prefix; M2 most popular completion (MPC) on title prefixes, the
   prior being in-links from training pages; M3 MPC with word-start matching (finished typed tokens equal title
   tokens, the open token is a prefix of one); M5 the site's instant search (search-core.js over the index exported
   by SearchIndex for the same pages). Labelled variant: M2h, M3h with ## headings as candidates.
3. 30 random 50/50 splits of the pages (seeds 1-30): per seed means; pooled differences per target page with the
   Wilcoxon signed-rank test and the t-test, Holm-corrected.
4. The keystroke oracle: MPC, greedy-fresh and the optimum (min-cost assignment) for readers typing titles,
   k = 1 and 8; the three-word counterexample enumerated over every policy.
5. Checks of the propositions over all data; the running example chosen by the frozen rule; the worked problems.
"""
import bisect
import itertools
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
from collections import Counter, defaultdict
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import stats
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import min_weight_full_bipartite_matching

import hashlib as _hashlib
# the frozen design must be the one registered on 2026-12-23T13:47:56Z
_PREREG = Path(__file__).resolve().parent / 'prereg' / 'query-autocompletion.md'
assert _hashlib.sha256(_PREREG.read_bytes()).hexdigest() == '57883222c4b66083c866be5e5e1134a5498e43abf8272e106c4dd43df6e83e68', 'prereg/query-autocompletion.md changed'

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from app.wiki import Wiki, _FENCE, _INLINE_CODE  # noqa: E402
from app.search import SearchIndex  # noqa: E402

LIB = ROOT / 'app' / 'content' / 'library'
SLUG = 'query-autocompletion'
PAGE = LIB / f'{SLUG}.md'
DATA = HERE / 'data'
CORE = ROOT / 'app' / 'static' / 'js' / 'search-core.js'
DRAFT = os.environ.get('QAC_DRAFT') == '1'
K = 8
SEEDS = range(1, 31)
LINK = re.compile(r'\[\[([^\]|]+)(?:\|([^\]]+))?\]\]')
TOK = re.compile(r'[a-z0-9]+')
HIDE = r'["()]|\b(AND|OR|NOT)\b|(^|\s)[+-]|\w:|\*'   # search-ui.js: instant results hidden

page = PAGE.read_text(encoding='utf-8') if PAGE.exists() else ''
missing = []

# ---------------------------------------------------------------- folding, as search-core.js fold()
LETTERS = {'ß': 'ss', 'ẞ': 'ss', 'æ': 'ae', 'Æ': 'ae', 'œ': 'oe', 'Œ': 'oe', 'ø': 'o', 'Ø': 'o', 'ł': 'l',
           'Ł': 'l', 'đ': 'd', 'Đ': 'd', 'ð': 'd', 'Ð': 'd', 'þ': 'th', 'Þ': 'th', 'ı': 'i'}


def fold(text):
    t = unicodedata.normalize('NFKD', text)
    t = ''.join(LETTERS.get(c, c) for c in t)
    t = ''.join(c for c in t if not unicodedata.category(c).startswith('M'))
    return t.lower()


def clean(text):
    return fold(re.sub(r'\s+', ' ', text.replace('*', '').replace('`', '')).strip())


# ---------------------------------------------------------------- data
def load():
    w = Wiki(sections={'library': LIB}, cache=None)
    arts = [a for a in w.all() if a['slug'] != SLUG]
    slugs = sorted(a['slug'] for a in arts)
    by = {a['slug']: a for a in arts}
    events, seen = [], set()
    occ = Counter()
    for a in sorted(arts, key=lambda a: a['slug']):
        body = _INLINE_CODE.sub(' ', _FENCE.sub(' ', a['body']))
        for m in LINK.finditer(body):
            tgt, text = m.group(1).strip(), m.group(2)
            if tgt not in by or tgt == a['slug']:
                continue
            occ['links'] += 1
            bare = text is None
            s = clean(by[tgt]['title'] if bare else text)
            if not s:
                continue
            key = (a['slug'], tgt, s)
            if key in seen:
                continue
            seen.add(key)
            events.append({'src': a['slug'], 'tgt': tgt, 's': s, 'bare': bare})
    headings = []
    for a in arts:
        body = _FENCE.sub(' ', a['body'])
        for line in body.splitlines():
            if line.startswith('## '):
                h = clean(re.sub(r'\[\[([^\]|]+)\|?([^\]]*)\]\]', lambda m: m.group(2) or m.group(1),
                                 line[3:]).replace('$', ''))
                if h:
                    headings.append((h, a['slug']))
    return arts, slugs, by, events, headings, occ


# ---------------------------------------------------------------- eligibility
class Candidates:
    """Candidate strings (folded) with the page each leads to; eligible sets by prefix or by word start."""

    def __init__(self, items):
        self.items = items                      # [(folded string, page slug, is_heading)]
        self.strings = [s for s, _, _ in items]
        self.order = sorted(range(len(items)), key=lambda i: self.strings[i])
        self.sorted_strings = [self.strings[i] for i in self.order]
        self.tokens = [set(TOK.findall(s)) for s in self.strings]
        self.by_token = defaultdict(set)
        for i, ts in enumerate(self.tokens):
            for t in ts:
                self.by_token[t].add(i)
        self.vocab = sorted(self.by_token)
        self._p, self._w, self._open = {}, {}, {}

    def prefix(self, x):
        if x not in self._p:
            lo = bisect.bisect_left(self.sorted_strings, x)
            hi = bisect.bisect_left(self.sorted_strings, x + '\U0010ffff')
            self._p[x] = np.array(sorted(self.order[lo:hi]), dtype=np.int64)
        return self._p[x]

    def open_tok(self, t):
        if t not in self._open:
            lo = bisect.bisect_left(self.vocab, t)
            out = set()
            while lo < len(self.vocab) and self.vocab[lo].startswith(t):
                out |= self.by_token[self.vocab[lo]]
                lo += 1
            self._open[t] = out
        return self._open[t]

    def word(self, x):
        if x not in self._w:
            toks = TOK.findall(x)
            is_open = bool(x) and bool(re.match(r'[a-z0-9]', x[-1]))
            sets = []
            for j, t in enumerate(toks):
                sets.append(self.open_tok(t) if (is_open and j == len(toks) - 1) else self.by_token.get(t, set()))
            if not sets:
                elig = set(range(len(self.items)))
            else:
                elig = set.intersection(*sorted(sets, key=len))
            self._w[x] = np.array(sorted(elig), dtype=np.int64)
        return self._w[x]


def positions(cands, prior):
    """Rank key of every candidate: -prior of its page, heading flag, string, page; returns pos[i] (0 = first)."""
    keys = sorted(range(len(cands.items)),
                  key=lambda i: (-prior.get(cands.items[i][1], 0), cands.items[i][2], cands.items[i][0],
                                 cands.items[i][1]))
    pos = np.empty(len(keys), dtype=np.int64)
    pos[keys] = np.arange(len(keys))
    return pos


def rank_of(elig, pos, target_idx):
    """1-based rank of the best candidate leading to the target, 0 if none is eligible."""
    hit = elig[np.isin(elig, target_idx)]
    if hit.size == 0:
        return 0
    best = pos[hit].min()
    return int(np.count_nonzero(pos[elig] < best)) + 1


# ---------------------------------------------------------------- measures
def measures(ranks):
    n = len(ranks)
    rr = [1 / r if 1 <= r <= K else 0.0 for r in ranks]
    first = next((i + 1 for i, r in enumerate(ranks) if 1 <= r <= K), None)
    # worse: listed, then lower or off the list at the next keystroke (the preregistered M5 count);
    # rank_up: eligible at two consecutive keystrokes with a larger rank at the second (Proposition 5 forbids it
    # for a fixed score and nested eligible sets; a target may still leave the eligible set).
    worse = any(1 <= ranks[i] <= K and not (1 <= ranks[i + 1] <= ranks[i]) for i in range(n - 1))
    rank_up = any(ranks[i] >= 1 and ranks[i + 1] > ranks[i] for i in range(n - 1))
    return {'rank_up': rank_up, 'rrL': [rr[min(L, n) - 1] for L in range(1, 6)], 'mrr': sum(rr) / n, 'succ': float(rr[-1] > 0),
            'saved': 0.0 if first is None else 1 - first / n, 'first': first, 'worse': worse}


# ---------------------------------------------------------------- instant search under Node
NODE_JS = r"""
const core = require(process.argv[2]); const fs = require('fs');
const idx = new core.Index(JSON.parse(fs.readFileSync(process.argv[3], 'utf8')));
const qs = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
const hide = new RegExp(process.argv[6]);
const out = qs.map(q => (!q.trim() || hide.test(q)) ? null : idx.search(q, 8).map(h => h.slug));
fs.writeFileSync(process.argv[5], JSON.stringify(out));
"""


def instant(arts, queries):
    idx = SearchIndex(arts)
    data = idx.export()
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / 'run.js').write_text(NODE_JS, encoding='utf-8')
        (d / 'index.json').write_text(json.dumps(data), encoding='utf-8')
        (d / 'q.json').write_text(json.dumps(queries), encoding='utf-8')
        ver = subprocess.run(['node', '--version'], capture_output=True, text=True, check=True).stdout.strip()
        subprocess.run(['node', str(d / 'run.js'), str(CORE), str(d / 'index.json'), str(d / 'q.json'),
                        str(d / 'out.json'), HIDE], check=True)
        out = json.loads((d / 'out.json').read_text(encoding='utf-8'))
    return dict(zip(queries, out)), ver, len(data['words'])


# ---------------------------------------------------------------- keystroke oracle
def oracle(strings, pi, k):
    """Expected keystrokes for readers typing a string from its start under MPC, greedy-fresh and the optimum.
    strings: folded candidate strings (index = id); pi: {id: probability > 0} (sums to 1)."""
    srt = sorted(range(len(strings)), key=lambda i: (-pi.get(i, 0), strings[i], i))
    rankpos = {i: r for r, i in enumerate(srt)}
    elig_cache = {}

    def elig(p):
        if p not in elig_cache:
            elig_cache[p] = sorted((i for i in range(len(strings)) if strings[i].startswith(p)),
                                   key=lambda i: rankpos[i])
        return elig_cache[p]

    # restrict eligibility work to prefixes of targets
    targets = sorted(pi)
    by_first = defaultdict(list)
    for i in range(len(strings)):
        by_first[strings[i][:1]].append(i)

    def elig_fast(p):
        if p not in elig_cache:
            parent = elig_fast(p[:-1]) if len(p) > 1 else sorted(by_first[p[:1]], key=lambda i: rankpos[i])
            elig_cache[p] = [i for i in parent if strings[i].startswith(p)]
        return elig_cache[p]

    def cost_mpc(t):
        s = strings[t]
        for d in range(1, len(s) + 1):
            if t in elig_fast(s[:d])[:k]:
                return d
        return len(s)

    fresh_cache = {}

    def fresh(p):
        if p not in fresh_cache:
            shown = set()
            for j in range(1, len(p)):
                shown.update(fresh(p[:j]))
            fresh_cache[p] = [i for i in elig_fast(p) if i not in shown][:k]
        return fresh_cache[p]

    def cost_fresh(t):
        s = strings[t]
        for d in range(1, len(s) + 1):
            if t in fresh(s[:d]):
                return d
        return len(s)

    e_mpc = sum(pi[t] * cost_mpc(t) for t in targets)
    e_fresh = sum(pi[t] * cost_fresh(t) for t in targets)
    # optimum: rows = targets, columns = k slots per prefix node on some target's path, then one fallback per target
    nodes = {}
    for t in targets:
        s = strings[t]
        for d in range(1, len(s) + 1):
            nodes.setdefault(s[:d], len(nodes))
    rows, cols, vals = [], [], []
    for r, t in enumerate(targets):
        s = strings[t]
        for d in range(1, len(s) + 1):
            v = nodes[s[:d]]
            for j in range(k):
                rows.append(r), cols.append(v * k + j), vals.append(pi[t] * d)
        rows.append(r), cols.append(len(nodes) * k + r), vals.append(pi[t] * len(s))
    m = csr_matrix((vals, (rows, cols)), shape=(len(targets), len(nodes) * k + len(targets)))
    ri, ci = min_weight_full_bipartite_matching(m)
    dense_cost = {(r, c): v for r, c, v in zip(rows, cols, vals)}
    e_opt = sum(dense_cost[(int(r), int(c))] for r, c in zip(ri, ci))
    return e_mpc, e_fresh, e_opt, len(nodes)


def counterexample():
    """cat 0.36, cobble 0.34, cobalt 0.30, k = 1: every policy enumerated."""
    strs = ['cat', 'cobble', 'cobalt']
    pi = {0: Fr(36, 100), 1: Fr(34, 100), 2: Fr(30, 100)}
    nodes = sorted({s[:d] for s in strs for d in range(1, len(s) + 1)})
    choices = [[i for i in range(3) if strs[i].startswith(p)] for p in nodes]
    best, costs = None, []
    for pol in itertools.product(*choices):
        show = dict(zip(nodes, pol))
        e = Fr(0)
        for t, s in enumerate(strs):
            d = next((d for d in range(1, len(s) + 1) if show[s[:d]] == t), len(s))
            e += pi[t] * d
        costs.append(e)
        if best is None or e < best[0]:
            best = (e, show)
    mpc, fresh, opt, _ = oracle(strs, {i: float(v) for i, v in pi.items()}, 1)
    return {'n_policies': len(costs), 'min': best[0], 'best': best[1], 'mpc': mpc, 'fresh': fresh, 'opt': opt}


def k1_policies(strs, pi):
    """k = 1, readers typing a string from its start: every policy (one string shown per prefix) enumerated
    exactly; returns the number of policies, the minimum, a best policy and MPC's cost (ties by string)."""
    nodes = sorted({s[:d] for s in strs for d in range(1, len(s) + 1)})
    choices = [[i for i in range(len(strs)) if strs[i].startswith(p)] for p in nodes]

    def cost(show):
        return sum(pi[t] * next((d for d in range(1, len(s) + 1) if show[s[:d]] == t), len(s))
                   for t, s in enumerate(strs))
    costs = [(cost(dict(zip(nodes, pol))), pol) for pol in itertools.product(*choices)]
    best = min(costs, key=lambda c: c[0])
    mpc = {p: min(c, key=lambda i: (-pi[i], strs[i])) for p, c in zip(nodes, choices)}
    return len(costs), best[0], {p: strs[i] for p, i in zip(nodes, best[1])}, cost(mpc)


def worked():
    """The numbers of the worked problems, exact."""
    w = {}
    cnt = {'pasta': 50, 'paris': 30, 'patent': 15, 'parking': 5}
    tot = sum(cnt.values())
    p = {q: Fr(c, tot) for q, c in cnt.items()}

    def err(lst):
        return sum(p[q] / (r + 1) for r, q in enumerate(lst))
    alpha2, mpc2 = sorted(cnt)[:2], sorted(cnt, key=lambda q: -cnt[q])[:2]
    w['p1'] = {'alpha': alpha2, 'mpc': mpc2, 'alpha_rr': err(alpha2), 'alpha_succ': sum(p[q] for q in alpha2),
               'mpc_rr': err(mpc2), 'mpc_succ': sum(p[q] for q in mpc2), 'par_paris': Fr(30, 35),
               'par_parking': Fr(5, 35)}
    strs = sorted(cnt)
    n, mn, best, mpc = k1_policies(strs, {i: p[s] for i, s in enumerate(strs)})
    fl = oracle(strs, {i: float(p[s]) for i, s in enumerate(strs)}, 1)
    assert abs(fl[0] - float(mpc)) < 1e-12 and abs(fl[2] - float(mn)) < 1e-12
    w['p2'] = {'n_policies': n, 'opt': mn, 'best': best, 'mpc': mpc, 'fresh': fl[1]}
    score = {'neural ranking': 40, 'ranking functions': 30, 'rank fusion': 20, 'learning to rank': 10}
    intent = {'ranking functions': Fr(4, 10), 'rank fusion': Fr(3, 10), 'learning to rank': Fr(2, 10),
              'neural ranking': Fr(1, 10)}
    c = Candidates([(q, q, False) for q in score])
    pos = positions(c, score)
    out = {}
    for mode in ('p', 'w'):
        el = c.prefix('rank') if mode == 'p' else c.word('rank')
        ranks = {q: rank_of(el, pos, np.array([i])) for i, q in enumerate(c.strings)}
        out[mode] = {'ranks': ranks, 'rr': sum(intent[q] * (Fr(1, r) if r else 0) for q, r in ranks.items()),
                     'succ2': sum(intent[q] for q, r in ranks.items() if 1 <= r <= 2)}
    w['p3'] = out
    ys = {'A': [40, 30, 20, 10], 'B': [5, 15, 25, 35]}
    sm = {}
    for a in (Fr(1, 2), Fr(1, 10)):
        for q, y in ys.items():
            f = Fr(y[0])
            for v in y[1:]:
                f = a * v + (1 - a) * f
            sm[(str(a), q)] = f
    w['p4'] = {f'{a} {q}': v for (a, q), v in sm.items()}
    return w


# ---------------------------------------------------------------- best-first top-k on a max-score trie
def trie_topk_check(cands, pos, prefixes):
    """Hsu and Ottaviano's best-first search with subtree minima of the rank key; compare with sorting."""
    root = {'kids': {}, 'ids': [], 'best': math.inf}
    for i, s in enumerate(cands.strings):
        node = root
        node['best'] = min(node['best'], pos[i])
        for ch in s:
            node = node['kids'].setdefault(ch, {'kids': {}, 'ids': [], 'best': math.inf})
            node['best'] = min(node['best'], pos[i])
        node['ids'].append(i)
    import heapq
    bad = 0
    for x in prefixes:
        node = root
        for ch in x:
            node = node['kids'].get(ch)
            if node is None:
                break
        got = []
        if node is not None:
            heap, cnt = [(node['best'], 0, 'n', node)], itertools.count(1)
            while heap and len(got) < K:
                key, _, kind, obj = heapq.heappop(heap)
                if kind == 'i':
                    got.append(obj)
                    continue
                for i in obj['ids']:
                    heapq.heappush(heap, (pos[i], next(cnt), 'i', i))
                for kid in obj['kids'].values():
                    heapq.heappush(heap, (kid['best'], next(cnt), 'n', kid))
        want = sorted(cands.prefix(x).tolist(), key=lambda i: pos[i])[:K]
        bad += got != want
    return bad


# ---------------------------------------------------------------- statistics
def quart(v):
    return tuple(float(np.percentile(v, q)) for q in (50, 25, 75))


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


def per_page(per_event_diff, events):
    """Each event's difference averaged over its test seeds, then averaged per target page."""
    by_t = defaultdict(list)
    for e, ds in per_event_diff.items():
        if ds:
            by_t[events[e]['tgt']].append(sum(ds) / len(ds))
    return {t: sum(v) / len(v) for t, v in by_t.items()}


def pooled_test(per_event_diff, events):
    """Wilcoxon and t over target pages of the per-page differences. Added after the run (reported, not tested):
    the median, the counts of positive and negative pages, and the Wilcoxon rank sums of each sign (the direction
    of a two-sided Wilcoxon test is that of the larger sum)."""
    d = np.array(list(per_page(per_event_diff, events).values()))
    w = stats.wilcoxon(d) if np.any(d != 0) else None
    t = stats.ttest_1samp(d, 0.0)
    nz = d[d != 0]
    r = stats.rankdata(np.abs(nz))
    return {'n_pages': int(len(d)), 'n_nonzero': int(np.count_nonzero(d)), 'mean': float(d.mean()),
            'p_wilcoxon': float(w.pvalue) if w else 1.0, 'p_t': float(t.pvalue), 'median': float(np.median(d)),
            'n_pos': int((d > 0).sum()), 'n_neg': int((d < 0).sum()), 'r_plus': float(r[nz > 0].sum()),
            'r_minus': float(r[nz < 0].sum())}


# ---------------------------------------------------------------- main
def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if os.environ.get('QAC_CHECK'):      # check the page against the stored JSON without recomputing
        checks(json.loads((DATA / f'{SLUG}.json').read_text(encoding='utf-8')))
        if missing:
            print('not on page:', missing)
            assert DRAFT, 'numbers missing from the page'
        print('all shown numbers checked')
        return
    t0 = time.time()
    arts, slugs, by, events, headings, occ = load()
    if os.environ.get('QAC_SMOKE'):
        events = events[:50]
    n_ev = len(events)
    for e in events:
        e['begins'] = (not e['bare']) and clean(by[e['tgt']]['title']).startswith(e['s'])
        e['equal'] = clean(by[e['tgt']]['title']) == e['s']
    custom = [e for e in events if not e['bare']]
    cust_not_begin = [e for e in custom if not e['begins']]
    print(f'pages {len(arts)}; link occurrences to existing pages {occ["links"]}; events {n_ev} '
          f'(bare {n_ev - len(custom)}, custom {len(custom)}, custom beginning the title '
          f'{len(custom) - len(cust_not_begin)}, not {len(cust_not_begin)}); '
          f'target pages {len({e["tgt"] for e in events})}; headings {len(headings)}')
    lengths = [len(e['s']) for e in events]
    print('typed length median, quartiles', quart(lengths), 'keystroke prefixes', sum(lengths))

    titles = Candidates([(clean(by[s]['title']), s, False) for s in slugs])
    withh = Candidates([(clean(by[s]['title']), s, False) for s in slugs] + [(h, s, True) for h, s in headings])
    idx_t = {s: np.array([i for i, it in enumerate(titles.items) if it[1] == s]) for s in slugs}
    idx_h = defaultdict(list)
    for i, it in enumerate(withh.items):
        idx_h[it[1]].append(i)
    idx_h = {s: np.array(v) for s, v in idx_h.items()}

    # Proposition 5 (inclusion): every prefix of every event that begins the title (and bare ones)
    incl_bad = 0
    for e in events:
        if e['bare'] or e['begins']:
            for i in range(1, len(e['s']) + 1):
                x = e['s'][:i]
                if not set(titles.prefix(x).tolist()) <= set(titles.word(x).tolist()):
                    incl_bad += 1
    print('inclusion violations (prefix set not inside word-start set):', incl_bad)

    # instant search, seed-independent
    qs = sorted({e['s'][:i] for e in events for i in range(1, len(e['s']) + 1)})
    qs_space = sorted({e['s'] + ' ' for e in events} - set(qs))   # after the run: the last word closed
    t1 = time.time()
    inst, node_ver, n_words = instant(arts, qs + qs_space)
    t_inst = time.time() - t1
    print(f'instant search: {len(qs)} distinct prefixes, node {node_ver}, {t_inst:.0f} s')

    def m5(e):
        r = []
        for i in range(1, len(e['s']) + 1):
            hits = inst[e['s'][:i]]
            r.append(0 if not hits or e['tgt'] not in hits else hits.index(e['tgt']) + 1)
        return measures(r)

    M5 = [m5(e) for e in events]
    hidden_events = sum(any(inst[e['s'][:i]] is None for i in range(1, len(e['s']) + 1)) for e in events)

    def run(cands, idxmap, mode, pos, e):
        r = []
        for i in range(1, len(e['s']) + 1):
            x = e['s'][:i]
            el = cands.prefix(x) if mode == 'p' else cands.word(x)
            r.append(rank_of(el, pos, idxmap[e['tgt']]))
        return measures(r)

    alpha = positions(titles, {})
    M1 = [run(titles, idx_t, 'p', alpha, e) for e in events]
    assert not any(m['rank_up'] for m in M1)

    rng_src = {}
    methods = ['M1', 'M2', 'M3', 'M5', 'M2h', 'M3h']
    seed_means = {m: defaultdict(list) for m in methods}
    diffs = {c: {f: defaultdict(list) for f in ('mrr', 'saved', 'succ', 'rr1', 'rr2')}
             for c in ('M2-M1', 'M3-M2', 'M5-M3')}
    sub = {'begins': defaultdict(list), 'notbegin': defaultdict(list), 'bare': defaultdict(list)}
    seed1 = None
    rank_up = Counter()
    for seed in SEEDS:
        order = slugs[:]
        random.Random(seed).shuffle(order)
        train = set(order[:len(order) // 2])
        prior = Counter(e['tgt'] for e in events if e['src'] in train)
        test = [j for j, e in enumerate(events) if e['src'] not in train]
        pos2 = positions(titles, prior)
        posh = positions(withh, prior)
        res = {'M1': {j: M1[j] for j in test}, 'M5': {j: M5[j] for j in test}}
        res['M2'] = {j: run(titles, idx_t, 'p', pos2, events[j]) for j in test}
        res['M3'] = {j: run(titles, idx_t, 'w', pos2, events[j]) for j in test}
        res['M2h'] = {j: run(withh, idx_h, 'p', posh, events[j]) for j in test}
        res['M3h'] = {j: run(withh, idx_h, 'w', posh, events[j]) for j in test}
        for m in ('M2', 'M3', 'M2h', 'M3h'):
            rank_up[m] += sum(res[m][j]['rank_up'] for j in test)
        for m in methods:
            R = res[m]
            for f in ('mrr', 'saved', 'succ'):
                seed_means[m][f].append(sum(R[j][f] for j in test) / max(len(test), 1))
            for L in range(5):
                seed_means[m][f"rr{L + 1}"].append(sum(R[j]["rrL"][L] for j in test) / max(len(test), 1))
        for c in diffs:
            a, b = c.split('-')
            for j in test:
                for f in ('mrr', 'saved', 'succ'):
                    diffs[c][f][j].append(res[a][j][f] - res[b][j][f])
                diffs[c]['rr1'][j].append(res[a][j]['rrL'][0] - res[b][j]['rrL'][0])
                diffs[c]['rr2'][j].append(res[a][j]['rrL'][1] - res[b][j]['rrL'][1])
        for g, pick in (('begins', lambda e: e['begins']), ('notbegin', lambda e: not e['bare'] and not e['begins']),
                        ('bare', lambda e: e['bare'])):
            js = [j for j in test if pick(events[j])]
            for m in ('M1', 'M2', 'M3', 'M5'):
                for f in ('mrr', 'saved', 'succ'):
                    sub[g][(m, f)].append(sum(res[m][j][f] for j in js) / len(js) if js else 0.0)
        if seed == 1:
            seed1 = {'train': train, 'prior': prior, 'test': test, 'pos2': pos2, 'res': res}
        print(f'seed {seed}: M1 {seed_means["M1"]["mrr"][-1]:.4f} M2 {seed_means["M2"]["mrr"][-1]:.4f} '
              f'M3 {seed_means["M3"]["mrr"][-1]:.4f} M5 {seed_means["M5"]["mrr"][-1]:.4f}', flush=True)
    # Proposition 5(iii) is about one candidate string. M2 and M3 have one string per page; the heading variants
    # have several, and a page can stay eligible through a lower-ranked heading after its title stops matching.
    print('rank rises while eligible, summed over seeds and test events:', dict(rank_up))

    summary = {m: {f: quart(v) for f, v in seed_means[m].items()} for m in methods}
    print('\nper-seed means, median (quartiles) over 30 seeds')
    for m in methods:
        print(m, {f: tuple(round(x, 4) for x in v) for f, v in summary[m].items()})
    seed_diff = {c: {f: quart([seed_means[c.split('-')[0]][f][s] - seed_means[c.split('-')[1]][f][s]
                               for s in range(30)]) for f in ('mrr', 'saved', 'succ', 'rr1', 'rr2')}
                 for c in diffs}
    tests = {c: {f: pooled_test(diffs[c][f], events) for f in diffs[c]} for c in diffs}
    for f in ('mrr', 'saved'):
        adj = holm([tests[c][f]['p_wilcoxon'] for c in diffs])
        for c, a in zip(diffs, adj):
            tests[c][f]['holm_wilcoxon'] = a
    p3 = [('succ',), ('rr1',), ('rr2',)]
    adj = holm([tests['M5-M3'][f[0]]['p_wilcoxon'] for f in p3])
    for f, a in zip(p3, adj):
        tests['M5-M3'][f[0]]['holm_p3'] = a
    print('\npooled tests over target pages')
    for c in tests:
        for f, v in tests[c].items():
            print(c, f, {k: (round(x, 6) if isinstance(x, float) else x) for k, x in v.items()})
    print('per-seed differences', {c: {f: tuple(round(x, 4) for x in v) for f, v in d.items()}
                                   for c, d in seed_diff.items()})
    subgroups = {g: {f'{m}.{f}': quart(v) for (m, f), v in d.items()} for g, d in sub.items()}
    print('subgroups', json.dumps(subgroups, indent=None)[:3000])
    m5_worse = sum(m['worse'] for m in M5)
    m5_worse_custom = sum(M5[j]['worse'] for j, e in enumerate(events) if not e['bare'])
    m5_rank_up = sum(m['rank_up'] for m in M5)
    m1_leave = sum(m['worse'] for m in M1)
    print('M5 rank rises while listed both times (strict):', m5_rank_up, '; M1 events whose target leaves the list:',
          m1_leave)
    print('M5 rank worsens on some keystroke:', m5_worse, 'of', n_ev, '; custom', m5_worse_custom,
          '; events with a hidden list at some prefix', hidden_events)
    m5_first_len1 = sum(bool(inst[e['s'][:1]]) for e in events)
    print('events whose first character gives M5 any list:', m5_first_len1)

    # After the run (exploratory, not preregistered). (a) M5 success when the full text is followed by a space, so
    # that search-core.js treats the last word as finished. (b) M2-M1 and M3-M2 per target page against the page's
    # number of events: pages with at least the median number of events against the rest.
    def space_succ(js):
        return sum(events[j]['tgt'] in (inst[events[j]['s'] + ' '] or []) for j in js) / len(js)
    allj = range(n_ev)
    m5_space = {'all': space_succ(allj), 'bare': space_succ([j for j in allj if events[j]['bare']]),
                'custom': space_succ([j for j in allj if not events[j]['bare']]),
                'bare_full_open': sum(M5[j]['succ'] for j in allj if events[j]['bare']) / (n_ev - len(custom))}
    print('M5 success at the full text followed by a space:', m5_space)
    bare_j = [j for j in allj if events[j]['bare']]
    for key, suffix in (('open', ''), ('space', ' ')):
        hid = [j for j in bare_j if inst[events[j]['s'] + suffix] is None]
        vis = [j for j in bare_j if inst[events[j]['s'] + suffix] is not None]
        m5_space[f'bare_{key}_hidden'] = len(hid)
        m5_space[f'bare_{key}_hidden_colon'] = sum(bool(re.search(r'\w:', events[j]['s'])) for j in hid)
        m5_space[f'bare_{key}_visible_listed'] = sum(events[j]['tgt'] in inst[events[j]['s'] + suffix] for j in vis)
        m5_space[f'bare_{key}_visible'] = len(vis)
    print('bare links, hidden and listed:', {k: v for k, v in m5_space.items() if k.startswith('bare_')})
    n_by_t = Counter(e['tgt'] for e in events)
    med_n = float(np.median(list(n_by_t.values())))
    by_size = {}
    for c in ('M2-M1', 'M3-M2'):
        pp = per_page(diffs[c]['mrr'], events)
        hi = [v for t, v in pp.items() if n_by_t[t] >= med_n]
        lo = [v for t, v in pp.items() if n_by_t[t] < med_n]
        by_size[c] = {'median_events': med_n, 'n_hi': len(hi), 'mean_hi': float(np.mean(hi)), 'n_lo': len(lo),
                      'mean_lo': float(np.mean(lo)), 'spearman_r': float(stats.spearmanr(
                          [n_by_t[t] for t in pp], list(pp.values()))[0])}
    print('per-page mean RR differences by events per target:', by_size)

    # best-first trie check on seed 1
    pfx = sorted({events[j]['s'][:i] for j in seed1['test'] for i in range(1, len(events[j]['s']) + 1)})
    trie_bad = trie_topk_check(titles, seed1['pos2'], pfx)
    print('best-first trie mismatches on', len(pfx), 'prefixes:', trie_bad)
    assert trie_bad == 0

    # oracle
    cnt = Counter(e['tgt'] for e in events)
    tot = sum(cnt.values())
    strings = titles.strings
    pi = {i: cnt[titles.items[i][1]] / tot for i in range(len(strings)) if cnt[titles.items[i][1]]}
    orc = {}
    for k in (1, 8):
        a, b, c, nn = oracle(strings, pi, k)
        orc[k] = {'mpc': a, 'fresh': b, 'opt': c, 'nodes': nn, 'gap_pct': 100 * (a - c) / a,
                  'fresh_gap_pct': 100 * (a - b) / a}
        assert c <= b + 1e-12 and c <= a + 1e-12
        print('oracle k', k, orc[k])
    mean_title_len = sum(pi[i] * len(strings[i]) for i in pi)
    print('expected title length under pi', mean_title_len, 'titles with in-links', len(pi))
    wk = worked()
    print('worked problems', {k: {kk: (str(vv) if isinstance(vv, Fr) else vv) for kk, vv in v.items()} for k, v in wk.items()})
    cx = counterexample()
    print('counterexample', {k: (str(v) if isinstance(v, Fr) else v) for k, v in cx.items() if k != 'best'},
          cx['best'])
    assert cx['min'] == Fr(166, 100) and abs(cx['mpc'] - 2.24) < 1e-12 and abs(cx['fresh'] - 1.94) < 1e-12
    assert abs(cx['opt'] - 1.66) < 1e-12

    # running example by the frozen rule
    tc = Counter(events[j]['tgt'] for j in seed1['test'] if not events[j]['bare'])
    top = max(tc.values())
    ex_t = sorted(t for t, v in tc.items() if v == top)[0]
    texts = Counter(e['s'] for e in events if e['tgt'] == ex_t and not e['bare'])
    tm = max(texts.values())
    ex_s = sorted((s for s, v in texts.items() if v == tm), key=lambda s: (len(s), s))[0]
    print(f'\nrunning example: target {ex_t} ({by[ex_t]["title"]}), {top} custom test events in seed 1; '
          f'text "{ex_s}" ({tm} events of {sum(texts.values())} custom events to it)')
    example = {'target': ex_t, 'title': by[ex_t]['title'], 'text': ex_s, 'n_test_custom': top,
               'n_text': tm, 'n_custom_total': sum(texts.values()), 'prior': seed1['prior'][ex_t],
               'lists': {}}
    pr = seed1['prior']
    print('seed 1 prior of target', pr[ex_t], '; top prior pages', pr.most_common(5))
    for L in (2, 4, 6, len(ex_s)):
        x = ex_s[:L]
        lst = {}
        for name, el, pos in (('M1', titles.prefix(x), alpha), ('M2', titles.prefix(x), seed1['pos2']),
                              ('M3', titles.word(x), seed1['pos2'])):
            ids = sorted(el.tolist(), key=lambda i: pos[i])[:K]
            lst[name] = {'n_eligible': int(len(el)), 'top': [(titles.items[i][1], pr.get(titles.items[i][1], 0))
                                                               for i in ids]}
        lst['M5'] = inst[x]
        example['lists'][x] = lst
        print(f'  "{x}":', json.dumps(lst)[:1500])
    for name, R in (('M1', M1), ('M5', M5)):
        js = [j for j, e in enumerate(events) if e['tgt'] == ex_t and e['s'] == ex_s]
        print('  ', name, 'first success at', [R[j]['first'] for j in js][:3])
    jx = [j for j in seed1['test'] if events[j]['tgt'] == ex_t and events[j]['s'] == ex_s]
    for m in ('M2', 'M3'):
        print('  ', m, 'seed 1 first success', [seed1['res'][m][j]['first'] for j in jx][:3])

    out = {
        'commit_note': 'library at the run copy; see the prereg', 'pages': len(arts), 'link_occurrences': occ['links'],
        'events': n_ev, 'bare': n_ev - len(custom), 'custom': len(custom), 'custom_not_begin': len(cust_not_begin),
        'custom_begin': len(custom) - len(cust_not_begin), 'targets': len({e['tgt'] for e in events}),
        'headings': len(headings), 'typed_len_quartiles': quart(lengths), 'prefixes': sum(lengths),
        'instant_distinct_prefixes': len(qs), 'node': node_ver, 'export_words': n_words,
        'per_seed': summary, 'seed_means': {m: dict(v) for m, v in seed_means.items()},
        'm2_above_m1_seeds': sum(a > b for a, b in zip(seed_means['M2']['mrr'], seed_means['M1']['mrr'])), 'per_seed_diff': seed_diff, 'tests': tests, 'subgroups': subgroups,
        'rank_up_fixed': dict(rank_up), 'm5_worse': m5_worse, 'm5_rank_up': m5_rank_up, 'm1_leave': m1_leave, 'm5_worse_custom': m5_worse_custom, 'hidden_events': hidden_events,
        'm5_first_char_any': m5_first_len1, 'inclusion_violations': incl_bad, 'trie_prefixes': len(pfx),
        'oracle': {str(k): v for k, v in orc.items()}, 'oracle_titles': len(pi), 'mean_title_len': mean_title_len,
        'counterexample': {'n_policies': cx['n_policies'], 'mpc': cx['mpc'], 'fresh': cx['fresh'], 'opt': cx['opt']},
        'worked': json.loads(json.dumps(wk, default=str)),
        'm5_space': m5_space, 'by_size': by_size,
        'example': example, 'seconds': {'total': time.time() - t0, 'instant': t_inst},
    }
    if not os.environ.get('QAC_SMOKE'):
        DATA.mkdir(exist_ok=True)
        (DATA / f'{SLUG}.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(f'\nseconds {time.time() - t0:.0f}')
    assert rank_up['M2'] == 0 and rank_up['M3'] == 0, 'a one-string fixed-score completer worsened a rank'
    if page and not os.environ.get('QAC_SMOKE'):
        checks(out)
        if missing:
            print('\nnot on page:', missing)
            if not DRAFT:
                raise AssertionError('numbers missing from the page')
        print('all shown numbers checked')


# ---------------------------------------------------------------- page checks
def half_up(x, places):
    x = Fr(x)
    q = Fr(10) ** places
    n = math.floor(abs(x) * q + Fr(1, 2))
    s = '-' if x < 0 and n != 0 else ''
    if places == 0:
        return s + str(n)
    return s + f'{n // 10 ** places}.{n % 10 ** places:0{places}d}'


def chk(value, shown):
    plain = shown.replace('−', '-').replace(',', '').lstrip('+')
    places = len(plain.split('.')[1]) if '.' in plain else 0
    v = value if isinstance(value, Fr) else Fr(repr(float(value)))
    got = half_up(v, places)
    if got != plain:
        msg = f'MISMATCH {got} != {shown}'
        if DRAFT:
            print(msg)
        else:
            raise AssertionError(msg)
    if shown not in page:
        missing.append(shown)


def checks(o):
    """Every number the page shows that comes from this script, as shown."""
    ps, sd, T, sg = o['per_seed'], o['per_seed_diff'], o['tests'], o['subgroups']
    # data
    for v, shown in ((o['pages'], '896'), (o['events'], '12,916'), (o['link_occurrences'], '18,676'),
                     (o['targets'], '893'), (o['bare'], '1,101'), (o['custom'], '11,815'),
                     (o['custom_begin'], '9,632'), (o['custom_not_begin'], '2,183')):
        chk(v, shown)
    for v, shown in zip(o['typed_len_quartiles'], ('26', '19', '37')):
        chk(v, shown)
    chk(100 * o['custom_not_begin'] / o['custom'], '18.5')
    assert o['node'] == 'v22.17.1' and 'v22.17.1' in page
    # the table: per-seed medians (quartiles)
    table = {'mrr': ('0.706 (0.698, 0.710)', '0.730 (0.722, 0.734)', '0.724 (0.719, 0.727)', '0.373 (0.372, 0.374)'),
             'rr1': ('0.064 (0.063, 0.065)', '0.116 (0.115, 0.118)', '0.046 (0.044, 0.048)', '0.011 (0.010, 0.012)'),
             'rr2': ('0.249 (0.247, 0.251)', '0.338 (0.336, 0.343)', '0.182 (0.181, 0.187)', '0.023 (0.023, 0.024)'),
             'succ': ('0.835 (0.823, 0.839)', '0.835 (0.823, 0.839)', '0.906 (0.903, 0.910)', '0.848 (0.840, 0.853)'),
             'saved': ('0.762 (0.755, 0.767)', '0.780 (0.772, 0.785)', '0.809 (0.805, 0.811)', '0.730 (0.727, 0.731)')}
    for f, cells in table.items():
        for m, cell in zip(('M1', 'M2', 'M3', 'M5'), cells):
            for v, shown in zip(ps[m][f], re.findall(r'[0-9.]+', cell)):
                chk(v, shown)
            if cell not in page:
                missing.append(cell)
    # popularity
    assert o['m2_above_m1_seeds'] == 30                       # "On every seed"
    for v, shown in zip(sd['M2-M1']['mrr'], ('0.023', '0.023', '0.024')):
        chk(v, shown)
    t = T['M2-M1']['mrr']
    assert t['n_nonzero'] and t['r_minus'] > t['r_plus'] and T['M2-M1']['succ']['n_nonzero'] == 1
    chk(-t['mean'], '0.0038'), chk(t['n_neg'], '433'), chk(t['n_pos'], '405'), chk(t['holm_wilcoxon'], '0.018')
    chk(t['p_t'], '0.19')
    b = o['by_size']['M2-M1']
    chk(b['n_hi'], '453'), chk(b['median_events'], '12'), chk(b['mean_hi'], '0.020'), chk(b['n_lo'], '440')
    chk(-b['mean_lo'], '0.029'), chk(b['spearman_r'], '0.42')
    # word starts
    nb, be = sg['notbegin'], sg['begins']
    chk(nb['M3.succ'][0], '0.446'), chk(nb['M3.mrr'][0], '0.410'), chk(nb['M2.mrr'][0], '0.063')
    assert nb['M1.succ'][0] == 0 and nb['M2.succ'][0] == 0
    chk(be['M3.mrr'][0], '0.782'), chk(be['M2.mrr'][0], '0.860')
    chk(nb['M2.saved'][0], '0.146'), chk(nb['M3.saved'][0], '0.553'), chk(be['M2.saved'][0], '0.905')
    chk(be['M3.saved'][0], '0.856')
    for v, shown in zip(sd['M3-M2']['saved'], ('0.029', '0.026', '0.034')):
        chk(v, shown)
    t = T['M3-M2']['saved']
    assert t['mean'] > 0 and t['r_minus'] > t['r_plus']
    chk(t['mean'], '0.012'), chk(t['n_neg'], '533'), chk(t['n_pos'], '279'), chk(t['holm_wilcoxon'], '0.032')
    chk(-sd['M3-M2']['mrr'][0], '0.004'), chk(-T['M3-M2']['mrr']['mean'], '0.021')
    assert T['M3-M2']['mrr']['holm_wilcoxon'] < 0.001 and T['M3-M2']['mrr']['r_minus'] > T['M3-M2']['mrr']['r_plus']
    # headings
    chk(ps['M2h']['succ'][0], '0.851'), chk(ps['M3h']['succ'][0], '0.917'), chk(ps['M2h']['mrr'][0], '0.688')
    chk(ps['M3h']['mrr'][0], '0.647'), chk(o['rank_up_fixed']['M3h'], '98')
    assert o['rank_up_fixed']['M2'] == o['rank_up_fixed']['M3'] == o['rank_up_fixed']['M2h'] == 0
    # instant search
    t = T['M5-M3']['succ']
    assert t['mean'] < 0 and t['r_minus'] > t['r_plus'] and t['holm_p3'] < 0.001
    assert all(T['M5-M3'][f]['mean'] < 0 and T['M5-M3'][f]['r_minus'] > T['M5-M3'][f]['r_plus']
               and T['M5-M3'][f]['holm_p3'] < 0.05 for f in ('rr1', 'rr2'))
    chk(-t['mean'], '0.071'), chk(sg['bare']['M5.succ'][0], '0.673')
    chk(t['n_pos'], '255'), chk(t['n_neg'], '183')                       # fix round
    sp = o['m5_space']
    assert sp['bare_open_hidden'] == sp['bare_space_hidden']
    chk(sp['bare_open_hidden_colon'], '316'), chk(sp['bare_open_hidden'] - sp['bare_open_hidden_colon'], '2')
    chk(sp['bare_open_hidden'], '318'), chk(sp['bare_open_visible'], '783'), chk(sp['bare_open_visible_listed'], '745')
    chk(sp['bare_space_visible_listed'], '783')
    chk(o['m5_worse'], '11,935'), chk(o['m5_rank_up'], '7,084')
    # running example
    ex = o['example']
    assert ex['target'] == 'okapi-bm25' and ex['text'] == 'bm25'
    chk(ex['n_test_custom'], '41'), chk(ex['n_text'], '41'), chk(ex['n_custom_total'], '80'), chk(ex['prior'], '40')
    # fix round: the example's lists (seed 1) as the page's table shows them, and the frozen check's failure count
    chk(o['m1_leave'], '349')
    L = ex['lists']
    for x in ('bm', 'bm25'):
        assert [s for s, _ in L[x]['M1']['top']] == [s for s, _ in L[x]['M2']['top']] == ['bm25f']
        assert [s for s, _ in L[x]['M3']['top']] == ['okapi-bm25', 'bm25f', 'implementing-bm25']
    assert L['bm']['M5'][:4] == ['okapi-bm25', 'implementing-bm25', 'binary-independence-model', 'two-poisson-model']
    assert L['bm25']['M5'][:4] == ['implementing-bm25', 'okapi-bm25', 'probabilistic-retrieval', 'bm25f']
    # keystrokes
    k1, k8 = o['oracle']['1'], o['oracle']['8']
    chk(o['oracle_titles'], '893'), chk(o['mean_title_len'], '35.5')
    for k, row in ((k1, ('6.11', '3.65', '3.55', '41.9')), (k8, ('2.35', '1.94', '1.91', '18.7'))):
        for v, shown in zip((k['mpc'], k['fresh'], k['opt'], k['gap_pct']), row):
            chk(v, shown)
    chk(k8['fresh_gap_pct'], '17.3'), chk(k1['fresh_gap_pct'], '40.3')
    cx = o['counterexample']
    chk(cx['n_policies'], '12'), chk(cx['mpc'], '2.24'), chk(cx['fresh'], '1.94'), chk(cx['opt'], '1.66')
    # worked problems
    w = o['worked']
    p1 = w['p1']
    for k, shown in (('alpha_rr', '0.325'), ('alpha_succ', '0.35'), ('mpc_rr', '0.65'), ('mpc_succ', '0.80'),
                     ('par_paris', '0.857'), ('par_parking', '0.143')):
        chk(Fr(p1[k]), shown)
    chk(Fr(w['p2']['mpc']), '2.05'), chk(Fr(w['p2']['opt']), '1.70'), chk(w['p2']['n_policies'], '32')
    chk(w['p2']['fresh'], '1.70')
    p3 = w['p3']
    chk(Fr(p3['p']['rr']), '0.55'), chk(Fr(p3['p']['succ2']), '0.70'), chk(Fr(p3['w']['rr']), '0.45')
    chk(Fr(p3['w']['succ2']), '0.50')
    intent = {'ranking functions': Fr(4, 10), 'rank fusion': Fr(3, 10), 'learning to rank': Fr(2, 10),
              'neural ranking': Fr(1, 10)}
    delta = [intent[q] * ((Fr(1, r) if r else 0) - (Fr(1, r0) if r0 else 0))
             for q, r, r0 in ((q, p3['w']['ranks'][q], p3['p']['ranks'][q]) for q in intent)]
    chk(-sum(d for d in delta if d < 0), '0.25'), chk(sum(d for d in delta if d > 0), '0.15')
    for key, shown in (('1/2 A', '18.75'), ('1/2 B', '26.25'), ('1/10 A', '34.39'), ('1/10 B', '10.61')):
        chk(Fr(w['p4'][key]), shown)
    for a, y, shown in ((Fr(1, 2), [40, 30, 20, 10], ('40', '35', '27.5', '18.75')),
                        (Fr(1, 2), [5, 15, 25, 35], ('5', '10', '17.5', '26.25')),
                        (Fr(1, 10), [40, 30, 20, 10], ('40', '39', '37.1', '34.39')),
                        (Fr(1, 10), [5, 15, 25, 35], ('5', '6', '7.9', '10.61'))):
        f = Fr(y[0])
        for i, v in enumerate(y):
            f = Fr(v) if i == 0 else a * v + (1 - a) * f
            chk(f, shown[i])


if __name__ == '__main__':
    main()
