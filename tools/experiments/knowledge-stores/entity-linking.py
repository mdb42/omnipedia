"""Entity linking on this site's own pages: the experiment and every number of the library article
`entity-linking` (app/content/library/entity-linking.md).

The site's `[[slug|text]]` links are gold mention-to-entity annotations, as Wikipedia's links were for
Milne and Witten (2008). The pages are read from the pinned commit of `sitegraph.py` (850 pages, 14,942
resolved link mentions), so pages written later never change a number here.

What it does
  1. Cuts every page into a stream of word tokens, with the token span of each link mention.
  2. For 30 seeded splits (seeds 0 to 29) it holds out 20% of the pages as test documents and removes a
     further 10% from the knowledge base altogether ("unknown entities": mentions of them are gold NIL),
     builds an alias dictionary with commonness P(e|m) from the remaining 70% (titles of every known page
     plus the link anchors of the training pages), and links the test pages' gold mentions with
       prior     commonness alone (NIL when the dictionary has no candidate)
       mw        commonness + average WLM relatedness to the entities of the page's unambiguous mentions
                 (Milne and Witten's context), equal weights as in Milne and Witten (2008a)
       glow      the same, with the commonness predictions of all other mentions as context (Ratinov et al.)
       dense     the pinned bi-encoder of the dense retrieval pages: mention-in-context against "title. summary" of every known
                 page, top 1 (no dictionary; it always links)
       fallback  commonness where the dictionary has candidates; otherwise the dense top 1 if its cosine
                 reaches a threshold tuned on a quarter of the training pages, else NIL
     and scores each with precision, recall and F1 over mentions (Shen et al. 2015, sec. 5.1).
  3. End-to-end linking of the same test pages: mention detection by longest dictionary match with a
     keyphraseness threshold tuned on the training quarter, disambiguation by commonness or commonness +
     WLM, scored as a bag of titles per page (micro-averaged), as Milne and Witten and Ratinov et al. did.
  4. The running example (one ambiguous mention, traced) and the worked problems.
Medians and interquartile ranges over the 30 splits are exact Fractions (linear interpolation, as
numpy.percentile); shown values are rounded half up.

Python: the repository environment (.venv) or C:/Users/<user>/AppData/Local/Temp/rag-venv (needs NumPy and,
for the dense runs, the pinned encoder in tools/experiments/dense/encode.py with sentence-transformers;
its vectors are cached in <temp>/dense-retrieval-cache/). Run from anywhere:

    python tools/experiments/knowledge-stores/entity-linking.py          # compute, write data/, check page

Results: data/entity-linking.json (small). Takes about 6 minutes the first time (encoding ~15,000 mention
contexts on 4 threads), about 2 minutes afterwards.
"""
import json
import math
import random
import re
import sys
import time
from collections import Counter, defaultdict
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'dense'))
import sitegraph  # noqa: E402

PAGE = ROOT / 'app' / 'content' / 'library' / 'entity-linking.md'
OUT = HERE / 'data' / 'entity-linking.json'
SEEDS = range(30)
TEST_SHARE, UNKNOWN_SHARE, TUNE_SHARE = Fr(1, 5), Fr(1, 10), Fr(1, 4)
WINDOW = 32          # words of context on each side of a mention for the dense encoder
MAX_NGRAM = 8        # longest dictionary key used in mention detection
T0 = time.perf_counter()


def log(*a):
    print(f'[{time.perf_counter() - T0:6.1f}s]', *a, file=sys.stderr, flush=True)


# ---- text -------------------------------------------------------------------------------------------------
FENCE = re.compile(r'^```.*?^```[^\n]*$', re.S | re.M)
DISPLAY = re.compile(r'\$\$.*?\$\$', re.S)
MACRO = re.compile(r'\{\{\s*(?:figure|video|demo)\s*:[^|}]*\|([^}]*)\}\}')
TEX_CMD = re.compile(r'\\[A-Za-z]+')
WORD = re.compile(r"[A-Za-z0-9]+(?:['\u2019][A-Za-z]+)*")


def words(text):
    """Word tokens of a piece of Markdown that holds no links: figure lines become their captions, inline
    math keeps its letters and digits (so "$n$" is the word n), TeX commands are dropped."""
    text = MACRO.sub(r' \1 ', text)
    text = TEX_CMD.sub(' ', text)
    return WORD.findall(text)


def norm(tokens):
    return ' '.join(t.lower() for t in tokens)


def text_words(segment):
    """Words of a stretch of Markdown between links: fenced code and display math removed first."""
    return words(DISPLAY.sub(' ', FENCE.sub(' ', segment)))


def tokenize_page(body, pages):
    """(tokens, mentions) for one page body. Links are found as sitegraph finds them, on the body with code
    and math blanked (app/wiki.py's order), so a label holding bracketed math such as $F[x]$ is one link; the
    label is read from the unmasked body. Every [[link]] whose target is a page becomes a mention
    {target, start, end, key} over the token list; the text between links loses its fenced code and display
    math."""
    masked = sitegraph.mask_protected(body)
    tokens, mentions, pos = [], [], 0
    for m in sitegraph.WIKILINK.finditer(masked):
        tokens += text_words(body[pos:m.start()])
        target = m.group(1).strip()
        given = body[m.start(2):m.end(2)] if m.group(2) is not None else None
        anchor = (given or (pages[target]['title'] if target in pages else target)).strip()
        aw = words(anchor)
        if target in pages and aw:
            mentions.append({'target': target, 'start': len(tokens), 'end': len(tokens) + len(aw),
                             'key': norm(aw), 'anchor': anchor})
        tokens += aw
        pos = m.end()
    tokens += text_words(body[pos:])
    return tokens, mentions


# ---- exact statistics -------------------------------------------------------------------------------------
def quantile(values, q):
    v = sorted(values)
    pos = Fr(len(v) - 1) * q
    lo = math.floor(pos)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (pos - lo) * (v[hi] - v[lo])


def summary(values):
    vals = [Fr(x) for x in values]
    return {'median': quantile(vals, Fr(1, 2)), 'q1': quantile(vals, Fr(1, 4)), 'q3': quantile(vals, Fr(3, 4))}


def half_up(value, places):
    value = Fr(value)
    k = math.floor(abs(value) * 10 ** places + Fr(1, 2))
    whole, part = divmod(k, 10 ** places)
    sign = '-' if value < 0 and k else ''
    return f'{sign}{whole:,}.{part:0{places}d}' if places else f'{sign}{whole:,}'


def prf(correct, linked, gold):
    p = Fr(correct, linked) if linked else Fr(0)
    r = Fr(correct, gold) if gold else Fr(0)
    f = 2 * p * r / (p + r) if p + r else Fr(0)
    return p, r, f


# ---- the knowledge base of one split ----------------------------------------------------------------------
class KB:
    """Entities = known pages; dictionary and in-links from the training (source) pages only."""

    def __init__(self, known, sources, pages, toks):
        self.known = set(known)
        self.n = len(self.known)
        self.count = defaultdict(Counter)          # key -> Counter(entity -> n(m, e))
        self.inlinks = defaultdict(set)            # entity -> set of source pages linking to it
        self.linked_in = defaultdict(set)          # key -> source pages where it is an anchor (to a known page)
        for slug in sorted(self.known):
            tk = norm(words(pages[slug]['title']))
            if tk:
                self.count[tk][slug] += 1          # a page's own title counts once, as a title page would
        for s in sorted(sources):
            for m in toks[s][1]:
                if m['target'] in self.known:
                    self.count[m['key']][m['target']] += 1
                    self.linked_in[m['key']].add(s)
                    if m['target'] != s:
                        self.inlinks[m['target']].add(s)
        self.sources = sorted(sources)

    def candidates(self, key):
        c = self.count.get(key)
        return sorted(c) if c else []

    def commonness(self, key, e):
        c = self.count[key]
        return Fr(c[e], sum(c.values()))

    def prior(self, key):
        c = self.count.get(key)
        if not c:
            return None
        best = max(c.values())
        return min(e for e, v in c.items() if v == best)     # ties: alphabetical slug

    def wlm(self, a, b):
        """Milne and Witten's relatedness from in-links (Balog 2018, eq. 5.4), 0 without common in-links;
        clipped at 0 (it can go negative when the overlap is small and one set is large)."""
        A, B = self.inlinks.get(a, set()), self.inlinks.get(b, set())
        inter = len(A & B)
        if not A or not B or inter == 0:
            return 0.0
        big, small = max(len(A), len(B)), min(len(A), len(B))
        den = math.log(self.n) - math.log(small)
        if den <= 0:
            return 0.0
        return max(0.0, 1.0 - (math.log(big) - math.log(inter)) / den)


def coherent(kb, key, context):
    """argmax over C(m) of P(e|m) + mean WLM(e, c) over context entities c != e; None if no candidate."""
    cands = kb.candidates(key)
    if not cands:
        return None
    best, best_s = None, None
    for e in cands:
        ctx = [c for c in context if c != e]
        rel = math.fsum(kb.wlm(e, c) for c in ctx) / len(ctx) if ctx else 0.0
        s = float(kb.commonness(key, e)) + rel
        if best_s is None or s > best_s + 1e-12 or (abs(s - best_s) <= 1e-12 and e < best):
            best, best_s = e, s
    return best


def link_page(kb, mentions, method, dense=None, tau=None):
    """Predictions (entity or None) for the gold mentions of one page."""
    if method == 'prior':
        return [kb.prior(m['key']) for m in mentions]
    if method == 'mw':
        unamb = sorted({kb.candidates(m['key'])[0] for m in mentions if len(kb.candidates(m['key'])) == 1})
        return [coherent(kb, m['key'], unamb) for m in mentions]
    if method == 'glow':
        pri = [kb.prior(m['key']) for m in mentions]
        out = []
        for i, m in enumerate(mentions):
            ctx = sorted({p for j, p in enumerate(pri) if j != i and p is not None})
            out.append(coherent(kb, m['key'], ctx))
        return out
    if method == 'dense':
        return [dense(m) for m in mentions]
    if method == 'fallback':
        out = []
        for m in mentions:
            p = kb.prior(m['key'])
            if p is None:
                e, cos = dense(m, with_score=True)
                p = e if cos >= tau else None
            out.append(p)
        return out
    raise ValueError(method)


def score(preds, mentions, known):
    """(correct links, links output, in-KB gold mentions, NIL gold mentions, NIL gold left unlinked)."""
    correct = linked = gold = nil = nil_ok = 0
    for p, m in zip(preds, mentions):
        inkb = m['target'] in known
        gold += inkb
        nil += not inkb
        if p is not None:
            linked += 1
            correct += inkb and p == m['target']
        else:
            nil_ok += not inkb
    return correct, linked, gold, nil, nil_ok


# ---- dense ------------------------------------------------------------------------------------------------
class Dense:
    def __init__(self, pages, toks):
        import encode
        self.slugs = sorted(pages)
        ent_texts = [f"{pages[s]['title']}. {' '.join(words(pages[s]['summary']))}" for s in self.slugs]
        self.ent = encode.encode(ent_texts)
        self.keys, ctx = [], []
        for s in sorted(toks):
            tokens, ms = toks[s]
            for i, m in enumerate(ms):
                left = tokens[max(0, m['start'] - WINDOW):m['start']]
                right = tokens[m['end']:m['end'] + WINDOW]
                ctx.append(' '.join(left + tokens[m['start']:m['end']] + right))
                self.keys.append((s, i))
        log(f'dense: {len(ctx)} mention contexts, {len(ent_texts)} entities')
        self.ctx = encode.encode(ctx)
        self.row = {k: i for i, k in enumerate(self.keys)}
        self.ctx_texts = ctx
        self.sims = self.ctx @ self.ent.T              # (mentions, entities), float32
        self.col = {s: j for j, s in enumerate(self.slugs)}

    def ranker(self, known, source):
        """Top known page for a mention of `source`, never `source` itself (a page does not link to itself)."""
        mask = np.array([s in known and s != source for s in self.slugs])

        def top(m, with_score=False):
            r = self.sims[self.row[(source, m['i'])]]
            masked = np.where(mask, r, -np.inf)
            j = int(np.argmax(masked))
            return (self.slugs[j], float(masked[j])) if with_score else self.slugs[j]
        return top

    def rank_of(self, known, source, i, target):
        if target == source:
            return len(self.slugs) + 1          # excluded from the candidates: never retrieved
        r = self.sims[self.row[(source, i)]]
        mask = np.array([s in known and s != source for s in self.slugs])
        t = r[self.col[target]]
        return int(np.sum(mask & (r > t))) + 1


# ---- end-to-end ---------------------------------------------------------------------------------------------
def keyphraseness(kb, contains):
    """|D_link(a)| / |D(a)| over the source pages (Mihalcea and Csomai, as Balog 2018 eq. 5.1 gives it)."""
    out = {}
    for key, linked in kb.linked_in.items():
        d = sum(1 for s in kb.sources if key in contains[s])
        out[key] = Fr(len(linked), d) if d else Fr(0)
    return out


def detect(hits, kp, theta, self_slug, kb):
    """Longest-match left-to-right scan for dictionary keys whose keyphraseness reaches theta.
    hits[i] lists the (n, key) of every n-gram starting at token i that is a possible key, longest first."""
    found, i = [], 0
    while i < len(hits):
        hit = None
        for n, key in hits[i]:
            if kp.get(key, 0) >= theta and kb.candidates(key):
                hit = (i, i + n, key)
                break
        if hit:
            found.append({'start': hit[0], 'end': hit[1], 'key': hit[2], 'source': self_slug})
            i = hit[1]
        else:
            i += 1
    return found


HITS = {}


def bot(kb, toks, slug, kp, theta, method):
    ms = detect(HITS[slug], kp, theta, slug, kb)
    preds = link_page(kb, ms, method)
    return {p for p in preds if p is not None and p != slug}


def bot_score(kb, toks, slugs, kp, theta, method):
    inter = out = gold = 0
    for s in slugs:
        pred = bot(kb, toks, s, kp, theta, method)
        g = {m['target'] for m in toks[s][1] if m['target'] in kb.known and m['target'] != s}
        inter += len(pred & g)
        out += len(pred)
        gold += len(g)
    return inter, out, gold


THETAS = [Fr(k, 100) for k in (1, 2, 5, 10, 15, 20, 25, 30, 40, 50, 60, 70, 80, 90)]
TAUS = [Fr(k, 100) for k in range(20, 101, 5)] + [Fr(101, 100)]   # 1.01: never use the dense ranker


# ---- main -------------------------------------------------------------------------------------------------
def main():
    g = sitegraph.build()
    pages = sitegraph.load_pages()
    slugs = sorted(pages)
    toks = {s: tokenize_page(pages[s]['body'], pages) for s in slugs}
    for s in slugs:
        for i, m in enumerate(toks[s][1]):
            m['i'] = i
    n_mentions = sum(len(toks[s][1]) for s in slugs)
    log(f'{len(slugs)} pages, {n_mentions} mentions (sitegraph: {len(g.mentions)})')
    # every key that could ever be in a dictionary, and which pages contain it as an n-gram
    universe = {m['key'] for s in slugs for m in toks[s][1]} | {norm(words(pages[s]['title'])) for s in slugs}
    contains = {}
    for s in slugs:
        t = [w.lower() for w in toks[s][0]]
        found, hits = set(), []
        for i in range(len(t)):
            here = []
            for n in range(1, min(MAX_NGRAM, len(t) - i) + 1):
                k = ' '.join(t[i:i + n])
                if k in universe:
                    found.add(k)
                    here.append((n, k))
            hits.append(sorted(here, reverse=True))
        contains[s] = found
        HITS[s] = hits
    CONTAINS.update(contains)
    log('n-gram index done')

    # corpus statistics over all pages
    full = KB(slugs, slugs, pages, toks)
    keys = Counter(m['key'] for s in slugs for m in toks[s][1])
    amb_keys = [k for k in keys if len(full.count[k]) > 1]
    stats = {
        'pages': len(slugs), 'mentions': n_mentions, 'sitegraph_mentions': len(g.mentions),
        'dangling': len(g.dangling), 'distinct_anchor_keys': len(keys),
        'ambiguous_keys': len(amb_keys), 'mentions_ambiguous_keys': sum(keys[k] for k in amb_keys),
        'anchor_equals_title': sum(1 for s in slugs for m in toks[s][1]
                                   if m['key'] == norm(words(pages[m['target']]['title']))),
        'tokens': sum(len(toks[s][0]) for s in slugs),
        'self_links': sum(1 for s in slugs for m in toks[s][1] if m['target'] == s),
        'evaluation_all': dict(sorted(Counter(m['target'] for s in slugs for m in toks[s][1]
                                              if m['key'] == 'evaluation').items())),
        'previous_article': (lambda t: [len(t), len(set(t))])(
            [m['target'] for s in slugs for m in toks[s][1] if m['key'] == 'the previous article']),
        'single_target_keys': sum(1 for k in keys if len(full.count[k]) == 1),
    }
    log(stats)

    dense = Dense(pages, toks)

    runs = []
    for seed in SEEDS:
        order = list(slugs)
        random.Random(seed).shuffle(order)
        n_test = int(len(order) * TEST_SHARE)
        n_unk = int(len(order) * UNKNOWN_SHARE)
        test, unknown, train = order[:n_test], order[n_test:n_test + n_unk], order[n_test + n_unk:]
        known = set(slugs) - set(unknown)
        # tuning: a quarter of the training pages, linked with a dictionary from the other three quarters
        tr = sorted(train)
        random.Random(1000 + seed).shuffle(tr)
        n_tune = int(len(tr) * TUNE_SHARE)
        tune, dict_part = tr[:n_tune], tr[n_tune:]
        kb_t = KB(known, dict_part, pages, toks)
        best_tau, best_f = None, None
        for tau in TAUS:
            c = l = gd = 0
            for s in sorted(tune):
                ms = toks[s][1]
                pr = link_page(kb_t, ms, 'fallback', dense.ranker(known, s), float(tau))
                a, b, cg, _, _ = score(pr, ms, known)
                c, l, gd = c + a, l + b, gd + cg
            f = prf(c, l, gd)[2]
            if best_f is None or f > best_f:
                best_tau, best_f = tau, f
        kp_t = keyphraseness(kb_t, contains)
        best_theta = {}
        for method in ('prior', 'mw'):
            bt, bf = None, None
            for th in THETAS:
                f = prf(*bot_score(kb_t, toks, sorted(tune), kp_t, th, method))[2]
                if bf is None or f > bf:
                    bt, bf = th, f
            best_theta[method] = bt

        kb = KB(known, train, pages, toks)
        res = {'seed': seed, 'tau': best_tau, 'theta': best_theta}
        tally = defaultdict(lambda: [0, 0, 0, 0, 0])
        no_cand = no_cand_inkb = cand_miss = wrong_choice = ambiguous_inkb = 0
        dense_r, nocand_r, flips = Counter(), Counter(), Counter()
        for s in sorted(test):
            ms = toks[s][1]
            rk = dense.ranker(known, s)
            preds = {}
            for method in ('prior', 'mw', 'glow', 'dense', 'fallback'):
                pr = preds[method] = link_page(kb, ms, method, rk, float(best_tau))
                for k, v in enumerate(score(pr, ms, known)):
                    tally[method][k] += v
            for j, m in enumerate(ms):
                c = kb.candidates(m['key'])
                inkb = m['target'] in known
                if not c:
                    no_cand += 1
                    no_cand_inkb += inkb
                elif inkb and m['target'] not in c:
                    cand_miss += 1
                elif inkb and preds['prior'][j] != m['target']:
                    wrong_choice += 1
                if inkb and len(c) > 1 and m['target'] in c:
                    ambiguous_inkb += 1
                flips[('fallback', 'changed')] += preds['fallback'][j] != preds['prior'][j]
                for meth in ('mw', 'glow'):
                    a = preds['prior'][j] == m['target'] and inkb
                    b = preds[meth][j] == m['target'] and inkb
                    flips[(meth, 'fixed')] += b and not a
                    flips[(meth, 'broke')] += a and not b
                if inkb:
                    r = dense.rank_of(known, s, m['i'], m['target'])
                    for k in (1, 5, 10, 64):
                        dense_r[k] += r <= k
                        if not c:
                            nocand_r[k] += r <= k
        for method, (c, l, gd, nil, nil_ok) in tally.items():
            p, r, f = prf(c, l, gd)
            res[method] = {'correct': c, 'linked': l, 'gold': gd, 'nil': nil, 'nil_ok': nil_ok,
                           'p': p, 'r': r, 'f': f}
        gd = tally['prior'][2]
        res['no_candidate'] = no_cand
        res['no_candidate_inkb'] = no_cand_inkb
        res['candidate_miss'] = cand_miss
        res['wrong_choice'] = wrong_choice
        res['ambiguous_inkb'] = ambiguous_inkb
        res['flips'] = {f'{a}_{b}': v for (a, b), v in sorted(flips.items())}
        res['nocand_dense'] = {k: Fr(v, no_cand_inkb) for k, v in nocand_r.items()} if no_cand_inkb else {}
        res['dense_recall'] = {k: Fr(v, gd) for k, v in dense_r.items()}
        res['dict_recall'] = Fr(gd - no_cand_inkb - cand_miss, gd)
        kp = keyphraseness(kb, contains)
        for method in ('prior', 'mw'):
            i, o, gold = bot_score(kb, toks, sorted(test), kp, best_theta[method], method)
            p, r, f = prf(i, o, gold)
            res['e2e_' + method] = {'inter': i, 'out': o, 'gold': gold, 'p': p, 'r': r, 'f': f}
        runs.append(res)
        log(f"seed {seed}: F1 prior {float(res['prior']['f']):.3f} mw {float(res['mw']['f']):.3f} "
            f"glow {float(res['glow']['f']):.3f} dense {float(res['dense']['f']):.3f} "
            f"fallback {float(res['fallback']['f']):.3f} tau {float(best_tau)}; e2e prior "
            f"{float(res['e2e_prior']['f']):.3f} mw {float(res['e2e_mw']['f']):.3f}")

    return stats, runs, full, toks, pages, dense


def fr2s(x):
    return f'{x.numerator}/{x.denominator}' if isinstance(x, Fr) else x


def dump(obj):
    if isinstance(obj, dict):
        return {str(k): dump(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [dump(v) for v in obj]
    return fr2s(obj)


EXAMPLE_PAGE = 'finite-fields-and-field-extensions'
EXAMPLE_KEY = 'evaluation'


def running_example(pages, toks):
    """The mention "evaluation" in EXAMPLE_PAGE, linked with a dictionary and in-links built from every
    other page (all 850 pages are known entities)."""
    others = [s for s in sorted(pages) if s != EXAMPLE_PAGE]
    kb = KB(pages, others, pages, toks)
    ms = toks[EXAMPLE_PAGE][1]
    j = next(i for i, m in enumerate(ms) if m['key'] == EXAMPLE_KEY)
    m = ms[j]
    cands = kb.candidates(EXAMPLE_KEY)
    counts = {e: kb.count[EXAMPLE_KEY][e] for e in cands}
    unamb = sorted({kb.candidates(x['key'])[0] for x in ms if len(kb.candidates(x['key'])) == 1})
    pri = [kb.prior(x['key']) for x in ms]
    glow_ctx = sorted({p for i, p in enumerate(pri) if i != j and p is not None})
    rows = {}
    for e in cands:
        mw_ctx = [c for c in unamb if c != e]
        gl_ctx = [c for c in glow_ctx if c != e]
        rows[e] = {'count': counts[e], 'commonness': kb.commonness(EXAMPLE_KEY, e),
                   'inlinks': len(kb.inlinks.get(e, ())),
                   'mw_rel': math.fsum(kb.wlm(e, c) for c in mw_ctx) / len(mw_ctx),
                   'glow_rel': math.fsum(kb.wlm(e, c) for c in gl_ctx) / len(gl_ctx),
                   'mw_positive': sum(1 for c in mw_ctx if kb.wlm(e, c) > 0)}
    # one pair traced by hand: the target and the context entity it is most related to
    tgt = m['target']
    best_ctx = max((c for c in unamb if c != tgt), key=lambda c: (kb.wlm(tgt, c), c))
    A, B = kb.inlinks[tgt], kb.inlinks[best_ctx]
    pair = {'a': tgt, 'b': best_ctx, 'A': len(A), 'B': len(B), 'AB': len(A & B), 'N': kb.n,
            'wlm': kb.wlm(tgt, best_ctx),
            'expected': Fr(len(A) * len(B), kb.n),
            'other': 'retrieval-evaluation',
            'other_AB': len(kb.inlinks['retrieval-evaluation'] & B),
            'other_A': len(kb.inlinks['retrieval-evaluation']),
            'other_wlm': kb.wlm('retrieval-evaluation', best_ctx)}
    # link probability (keyphraseness) of the key over the other pages
    linked = len(kb.linked_in[EXAMPLE_KEY])
    containing = sum(1 for s in others if EXAMPLE_KEY in CONTAINS[s])
    return {'target': tgt, 'mentions_on_page': len(ms), 'unambiguous_context': len(unamb), 'unambiguous': unamb,
            'glow_context': len(glow_ctx), 'candidates': rows, 'pair': pair,
            'prior': kb.prior(EXAMPLE_KEY),
            'mw': link_page(kb, ms, 'mw')[j], 'glow': link_page(kb, ms, 'glow')[j],
            'keyphraseness': {'linked_in': linked, 'containing': containing, 'value': Fr(linked, containing)},
            'context_words': ' '.join(toks[EXAMPLE_PAGE][0][max(0, m['start'] - 12):m['end'] + 12])}


CONTAINS = {}
RUNS = []


def worked_problems():
    """Small exact cases: the NIL arithmetic, the bag-of-titles example of Ratinov et al., WLM's sign."""
    out = {}
    # Problem 4: ten gold mentions, eight in the knowledge base and two NIL. The system links seven
    # mentions (six correctly, one NIL mention wrongly) and returns NIL for the other three.
    p, r, f = prf(6, 7, 8)
    out['p4'] = {'p': p, 'r': r, 'f': f, 'acc_if_given': Fr(6 + 1, 10)}
    # Problem 5: Ratinov et al.'s bag-of-titles example.
    gold = {"People's Republic of China", 'Taiwan', 'Jiangsu'}
    pred = {"People's Republic of China", 'History of China', 'Jiangsu'}
    out['p5'] = {'p': Fr(len(gold & pred), len(pred)), 'r': Fr(len(gold & pred), len(gold))}
    return out



def sign_p(a, b):
    """Exact two-sided sign test p for a wins against b losses (p = 1/2), as an exact Fraction; 1 if a + b = 0."""
    n = a + b
    if n == 0:
        return Fr(1)
    return min(Fr(1), Fr(2 * sum(math.comb(n, i) for i in range(min(a, b) + 1)), 2 ** n))


def sign_tests(runs):
    """Per split: the context's corrected (fixed) against spoiled (broke) mentions, tested against commonness."""
    out = {}
    for meth in ('mw', 'glow'):
        rows = []
        for r in runs:
            a, b = r['flips'].get(f'{meth}_fixed', 0), r['flips'].get(f'{meth}_broke', 0)
            rows.append((r['seed'], a, b, sign_p(a, b)))
        sig = [x for x in rows if x[3] < Fr(1, 20)]
        out[meth] = {'rows': rows, 'significant': len(sig),
                     'significant_all_positive': all(a > b for _, a, b, _ in sig),
                     'max_changed_significant': max((a + b for _, a, b, _ in sig), default=0),
                     'could_reach': sum(1 for _, a, b, _ in rows if sign_p(a + b, 0) < Fr(1, 20)),
                     'median_p': quantile([x[3] for x in rows], Fr(1, 2))}
    return out


def check_page(stats, agg, ex, pr):
    """Every number the page shows, recomputed and found on the page."""
    if not PAGE.exists():
        log('page not written yet: checks skipped')
        return
    text = PAGE.read_text(encoding='utf-8')
    missing = []

    def chk(value, shown, places=None):
        if places is None:
            places = len(shown.split('.')[1]) if '.' in shown else 0
        got = half_up(value if isinstance(value, Fr) else Fr(repr(float(value))), places)
        assert got == shown.replace('%', ''), (got, shown)
        if shown not in text:
            missing.append(shown)

    def med(key, sub=None):
        d = agg[key][sub] if sub else agg[key]
        return d['median'], d['q1'], d['q3']

    def chk3(vals, shown):
        m, a, b = vals
        chk(m, shown[0])
        chk(a, shown[1])
        chk(b, shown[2])
        row = f'{shown[0]} [{shown[1]}, {shown[2]}]'
        if row not in text:
            missing.append(row)

    # corpus statistics
    assert stats['pages'] == 850 and stats['mentions'] == 14942 == stats['sitegraph_mentions']
    assert stats['self_links'] == 0 and stats['previous_article'] == [18, 15] or stats['previous_article'] == (18, 15)
    assert stats['evaluation_all'] == {'polynomial-rings': 5, 'retrieval-evaluation': 20, 'ring-homomorphisms': 3,
                                       'training-validation-and-test-sets': 1}
    chk(Fr(sum(stats['evaluation_all'].values())), '29')
    chk(Fr(stats['single_target_keys']), '2,197')
    for v, s in ((stats['mentions'], '14,942'), (stats['distinct_anchor_keys'], '2,282'),
                 (stats['ambiguous_keys'], '85'), (stats['mentions_ambiguous_keys'], '655'),
                 (stats['anchor_equals_title'], '10,217')):
        chk(Fr(v), s)
    chk(Fr(100 * stats['mentions_ambiguous_keys'], stats['mentions']), '4.4')
    chk(Fr(100 * stats['anchor_equals_title'], stats['mentions']), '68.4')
    # the running example
    c = ex['candidates']
    assert [c[e]['count'] for e in ('retrieval-evaluation', 'polynomial-rings', 'ring-homomorphisms',
                                     'training-validation-and-test-sets')] == [20, 4, 3, 1]
    assert ex['prior'] == 'retrieval-evaluation' and ex['mw'] == 'ring-homomorphisms'
    assert ex['target'] == 'polynomial-rings' and ex['mentions_on_page'] == 36 and ex['unambiguous_context'] == 12
    assert c['polynomial-rings']['mw_positive'] == 12 and 'ring-homomorphisms' in ex['unambiguous']
    kp = ex['keyphraseness']
    assert (kp['linked_in'], kp['containing']) == (20, 387)
    chk(kp['value'], '0.052')
    cm = {e: Fr(c[e]['commonness']) if not isinstance(c[e]['commonness'], Fr) else c[e]['commonness'] for e in c}
    chk(cm['retrieval-evaluation'], '0.714')
    chk(cm['polynomial-rings'], '0.143')
    chk(cm['ring-homomorphisms'], '0.107')
    chk(cm['training-validation-and-test-sets'], '0.036')
    chk(c['polynomial-rings']['mw_rel'], '0.691')
    chk(c['ring-homomorphisms']['mw_rel'], '0.742')
    sc = {e: float(cm[e]) + c[e]['mw_rel'] for e in c}
    chk(sc['ring-homomorphisms'], '0.849')
    chk(sc['polynomial-rings'], '0.833')
    chk(sc['ring-homomorphisms'] - sc['polynomial-rings'], '0.016')
    chk(sc['ring-homomorphisms'] - sc['retrieval-evaluation'], '0.135')
    chk(cm['retrieval-evaluation'] - cm['ring-homomorphisms'], '0.607')
    p = ex['pair']
    assert (p['a'], p['b'], p['A'], p['B'], p['AB'], p['N'], p['other_A'], p['other_AB']) == \
        ('polynomial-rings', 'integral-domains-and-fields', 12, 18, 10, 850, 27, 0)
    chk(p['expected'], '0.254')
    chk(p['wlm'], '0.862')
    assert p['other_wlm'] == 0.0
    for x, s in ((math.log(18), '2.8904'), (math.log(10), '2.3026'), (math.log(850), '6.7452'),
                 (math.log(12), '2.4849'), (math.log(18) - math.log(10), '0.5878'),
                 (math.log(850) - math.log(12), '4.2603'),
                 ((math.log(18) - math.log(10)) / (math.log(850) - math.log(12)), '0.1380')):
        chk(x, s)
    # split design and results
    chk(agg['gold_inkb']['median'], '2,593.5')
    chk(agg['gold_nil']['median'], '301')
    chk3(med('prior', 'p'), ('0.978', '0.974', '0.981'))
    chk3(med('prior', 'r'), ('0.899', '0.830', '0.917'))
    chk3(med('prior', 'f'), ('0.935', '0.900', '0.946'))
    chk3(med('mw', 'p'), ('0.979', '0.975', '0.982'))
    chk3(med('mw', 'r'), ('0.901', '0.831', '0.918'))
    chk3(med('mw', 'f'), ('0.937', '0.900', '0.947'))
    chk3(med('glow', 'p'), ('0.979', '0.975', '0.982'))
    chk3(med('glow', 'r'), ('0.901', '0.831', '0.918'))
    chk3(med('glow', 'f'), ('0.937', '0.900', '0.947'))
    chk3(med('dense', 'p'), ('0.328', '0.312', '0.340'))
    chk3(med('dense', 'r'), ('0.366', '0.343', '0.379'))
    chk3(med('dense', 'f'), ('0.347', '0.327', '0.357'))
    chk3(med('fallback', 'p'), ('0.977', '0.974', '0.981'))
    chk3(med('fallback', 'r'), ('0.899', '0.831', '0.917'))
    chk3(med('fallback', 'f'), ('0.935', '0.899', '0.946'))
    chk3(med('e2e_prior', 'p'), ('0.853', '0.845', '0.865'))
    chk3(med('e2e_prior', 'r'), ('0.862', '0.840', '0.876'))
    chk3(med('e2e_prior', 'f'), ('0.859', '0.849', '0.864'))
    chk3(med('e2e_mw', 'p'), ('0.855', '0.847', '0.866'))
    chk3(med('e2e_mw', 'r'), ('0.863', '0.842', '0.876'))
    chk3(med('e2e_mw', 'f'), ('0.859', '0.849', '0.865'))
    chk(Fr(100) * agg['no_candidate_inkb']['median'], '8.1')
    chk(Fr(100) * agg['candidate_miss']['median'], '1.1')
    chk(Fr(100) * agg['wrong_choice']['median'], '0.3')
    chk(Fr(100) * agg['ambiguous_inkb']['median'], '2.3')
    chk(agg['dict_recall']['median'], '0.903')
    chk(agg['dense_recall_1']['median'], '0.366')
    chk(Fr(100) * agg['dense_recall_1']['median'], '37')
    chk(agg['dense_recall_5']['median'], '0.696')
    chk(agg['dense_recall_10']['median'], '0.802')
    chk(agg['dense_recall_64']['median'], '0.966')
    chk(Fr(100) * agg['dense_recall_64']['median'], '97')
    chk(agg['nocand_dense_10']['median'], '0.741')
    chk(agg['nocand_dense_64']['median'], '0.941')
    chk(agg['nil_ok_share']['median'], '0.962')
    gain = summary([r['mw']['f'] - r['prior']['f'] for r in RUNS])
    chk(gain['median'], '0.0008')
    chk(gain['q1'], '0.0000')
    chk(gain['q3'], '0.0014')
    assert agg['mw_minus_prior'] == {'better': 20, 'equal': 6, 'worse': 4}, agg['mw_minus_prior']
    ft = agg['flips_total']
    assert (ft['mw_fixed'], ft['mw_broke'], ft['glow_fixed'], ft['glow_broke'], ft['fallback_changed']) == \
        (89, 24, 88, 22, 38), ft
    assert agg['taus'] == {'17/20': 23, '9/10': 3, '4/5': 2, '3/4': 2}, agg['taus']
    for m in ('prior', 'mw'):
        assert agg['thetas'][m] == {'1/4': 13, '3/10': 13, '1/5': 4}, agg['thetas']
    # worked problems
    chk(pr['p4']['p'], '0.857')
    chk(pr['p4']['r'], '0.750')
    chk(pr['p4']['f'], '0.800')
    chk(pr['p4']['acc_if_given'], '0.700')
    chk(pr['p5']['p'], '0.667')
    assert pr['p5']['p'] == pr['p5']['r'] == Fr(2, 3)
    # WLM and Ratinov et al.'s PMI ratio order two pairs differently (N = 1000)
    def wlm(p, q, k, n):
        return 1 - (math.log(max(p, q)) - math.log(k)) / (math.log(n) - math.log(min(p, q)))
    w1, w2 = wlm(500, 500, 300, 1000), wlm(2, 500, 2, 1000)
    r1, r2 = Fr(1000 * 300, 500 * 500), Fr(1000 * 2, 2 * 500)
    chk(w1, '0.263')
    chk(w2, '0.112')
    chk(r1, '1.2')
    chk(r2, '2.0')
    assert w1 > w2 and r1 < r2
    # per-split exact two-sided sign test on the mentions whose outcome the context changed (ties excluded)
    st = sign_tests(RUNS)
    assert st['mw']['significant'] == 5 and st['glow']['significant'] == 4, st
    assert st['mw']['could_reach'] == 8 and st['mw']['significant_all_positive'], st
    assert st['mw']['max_changed_significant'] == 9, st
    chk(st['mw']['median_p'], '0.56')
    assert not missing, missing
    log('page checks passed')


def _load(obj):
    """The results file with its 'n/d' strings read back as Fractions."""
    if isinstance(obj, dict):
        return {(int(k) if k.isdigit() else k): _load(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_load(v) for v in obj]
    if isinstance(obj, str) and re.fullmatch(r'-?\d+/\d+', obj):
        return Fr(obj)
    return obj


if __name__ == '__main__' and '--check' in sys.argv:
    d = _load(json.loads(OUT.read_text(encoding='utf-8')))
    RUNS.extend(d['runs'])
    check_page(d['stats'], d['aggregate'], d['example'], d['problems'])
    log('done')
elif __name__ == '__main__':
    stats, runs, full, toks, pages, dense = main()
    RUNS.extend(runs)
    agg = {}
    for method in ('prior', 'mw', 'glow', 'dense', 'fallback', 'e2e_prior', 'e2e_mw'):
        agg[method] = {k: summary([r[method][k] for r in runs]) for k in ('p', 'r', 'f')}
    agg['dict_recall'] = summary([r['dict_recall'] for r in runs])
    for k in (1, 5, 10, 64):
        agg[f'dense_recall_{k}'] = summary([r['dense_recall'][k] for r in runs])
        agg[f'nocand_dense_{k}'] = summary([r['nocand_dense'][k] for r in runs if r['nocand_dense']])
    for key in ('no_candidate_inkb', 'candidate_miss', 'wrong_choice', 'ambiguous_inkb'):
        agg[key] = summary([Fr(r[key], r['prior']['gold']) for r in runs])
    agg['nil_ok_share'] = summary([Fr(r['prior']['nil_ok'], r['prior']['nil']) for r in runs])
    agg['gold_inkb'] = summary([r['prior']['gold'] for r in runs])
    agg['gold_nil'] = summary([r['prior']['nil'] for r in runs])
    totals = Counter()
    for r in runs:
        totals.update(r['flips'])
    agg['flips_total'] = dict(totals)
    agg['mw_minus_prior'] = {
        'better': sum(r['mw']['correct'] > r['prior']['correct'] for r in runs),
        'equal': sum(r['mw']['correct'] == r['prior']['correct'] for r in runs),
        'worse': sum(r['mw']['correct'] < r['prior']['correct'] for r in runs)}
    agg['taus'] = dict(Counter(str(r['tau']) for r in runs))
    agg['thetas'] = {m: dict(Counter(str(r['theta'][m]) for r in runs)) for m in ('prior', 'mw')}
    example = running_example(pages, toks)
    problems = worked_problems()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(dump({'stats': stats, 'aggregate': agg, 'runs': runs, 'example': example,
                                    'problems': problems}), indent=1, sort_keys=True), encoding='utf-8')
    for method, d in agg.items():
        if isinstance(d, dict) and 'p' in d:
            print(method, {k: (half_up(v['median'], 3), half_up(v['q1'], 3), half_up(v['q3'], 3))
                           for k, v in d.items()})
        elif isinstance(d, dict) and 'median' in d:
            print(method, (half_up(d['median'], 3), half_up(d['q1'], 3), half_up(d['q3'], 3)))
        else:
            print(method, d)
    print(json.dumps(dump(example), indent=1))
    print(json.dumps(dump(problems), indent=1))
    for meth, d in sign_tests(runs).items():
        print(f'sign test {meth}: seed fixed broke p')
        for seed, a, b, p in d['rows']:
            print(f'  {seed:2d} {a:2d} {b:2d} {float(p):.7f}')
        print(f"sign test {meth}: p < 0.05 on {d['significant']} of {len(d['rows'])} splits "
              f"(all favor the context: {d['significant_all_positive']}); could reach p < 0.05: {d['could_reach']}; "
              f"largest changed count among them: {d['max_changed_significant']}; median p "
              f"{float(d['median_p']):.4f} ({half_up(d['median_p'], 2)})")
    check_page(stats, agg, example, problems)
    log('done')

