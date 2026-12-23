"""Numbers of the library article conversational-query-rewriting ("Rewriting Questions in a Conversation").

What it does
1. Builds a conversational version of each of the 225 Cranfield queries, by a seeded rule, for seeds 0..29
   (see `conversation()`): a span of content words is cut out of the query and moved to a first turn, a
   related Cranfield query is put in between, and the query itself becomes the follow-up with the span
   replaced by "it" or "them". The original query is the gold ("human") rewrite.
2. Rewrites each follow-up in several ways (raw, history concatenation, term selection by a rule, the oracle
   term selection of QuReTeC's labels, and a sequence-to-sequence model) and retrieves with Cranfield BM25
   (tools/experiments/cranfield/cranexp.py) and the pinned MiniLM bi-encoder (tools/experiments/dense/encode.py).
3. Measures each rewrite by retrieval (nDCG@10, AP) and by string similarity to the gold rewrite (corpus BLEU
   as Papineni et al. 2002 define it, and token F1), and checks the article's worked problems.

The sequence-to-sequence model is google/flan-t5-large at T5_REVISION below (Apache-2.0; weights checked by
SHA-256), greedy decoding, at most 40 new tokens, prompted two ways: the referent prompt (referent_prompt(),
seeds MODEL_SEEDS = 0-4) and a direct rewrite with two hand-written examples (prompt(), FEW_SHOT, seed 0 only).
Its outputs are stored in data/ (gzipped JSON keyed by the SHA-256 of the prompt), so the evaluation replays them
without the model; `--rewrite` regenerates missing ones (1,142 prompts took about 25 minutes on a loaded CPU).
Per-rewrite measures are cached in <temp>/conv-rewrite-cache/results/ (keyed by the texts); MiniLM vectors in the
cache of tools/experiments/dense/encode.py. A full run takes about 15 minutes from a cold cache and about 6 with warm caches.

Environment: C:/Users/mdelb/AppData/Local/Temp/rag-venv/Scripts/python.exe (Python 3.11: NumPy, NLTK,
ir_datasets, torch, transformers, sentence-transformers), or the repository's .venv. Run from this folder:

    python conversational-query-rewriting.py            # evaluate (replays stored rewrites; MiniLM vectors cached)
    python conversational-query-rewriting.py --rewrite  # generate missing flan-t5 rewrites first (CPU, 4 threads)

Set DENSE_DRAFT=1 to print mismatches between computed and shown values instead of failing.
"""
import collections
import gzip
import hashlib
import json
import math
import os
import random
import re
import sys
import time
from fractions import Fraction
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tools' / 'experiments' / 'dense'))
import encode    # noqa: E402
import siteruns as R    # noqa: E402

SLUG = 'conversational-query-rewriting'
DATA = HERE / 'data'
REWRITES = DATA / 'conversational-query-rewriting-t5.json.gz'
SEEDS = range(30)
T5 = 'google/flan-t5-large'
T5_REVISION = '0613663d0d48ea86ba8cb3d7a44f0f65dc596a2a'
T5_SHA256 = 'a9dd06ce490f139af36e9eb77dd3758b4fd07a08a73d5a1abe5ff2591e2d388e'   # model.safetensors, checked on load
T5_FILES = ['config.json', 'generation_config.json', 'model.safetensors', 'special_tokens_map.json',
            'spiece.model', 'tokenizer.json', 'tokenizer_config.json']
T5_CACHE = Path(os.environ.get('TEMP', '/tmp')) / 'conv-rewrite-cache' / 'models'

chk = R.Checks()


def show(title):
    print('\n' + title)


# ---- 1. conversations -------------------------------------------------------------------------------------
# Words that never start or continue a span: function words, question words, auxiliaries and a few verbs of
# asking that Cranfield queries use. Fixed here so that the construction is exact.
FUNCTION = set('''a an and are as at be but by for if in into is it its no not of on or such that the their then there
these they this to was will with what which who whom whose why when where how can could do does did done have has had
been being we our us you your i me my any some so far must should would may might shall also than very more most less
about other others there here from under over between both each all whether available known exist exists existing
being made make given give gives used use using obtained obtain show shown find found has been been
work works study studies paper papers information data -dash due compare compared predict'''.split())

TEMPLATES = ('what is known about {}?', 'tell me about {}.', 'i would like to learn about {}.')


def normalize(text):
    """One line, single spaces, no final full stop."""
    t = ' '.join(text.split())
    return re.sub(r'\s*\.$', '', t).strip()


def tokens(text):
    return normalize(text).split(' ')


def is_content(w):
    w2 = w.strip(',;:()')
    return w2 not in FUNCTION and re.search('[a-z]', w2) is not None and w2 == w


def runs(toks):
    """Maximal runs of consecutive content words, as (start, end) index pairs, each then trimmed so that it
    looks like a noun phrase: words ending in -ly are dropped from either end, words ending in -ing from the
    start, and words ending in -ed or -ing from the end. Runs trimmed to nothing are dropped."""
    out, i = [], 0
    while i < len(toks):
        if is_content(toks[i]):
            j = i
            while j + 1 < len(toks) and is_content(toks[j + 1]):
                j += 1
            a, b = i, j + 1
            while a < b and toks[a].endswith(('ly', 'ing')):
                a += 1
            while a < b and toks[b - 1].endswith(('ly', 'ed', 'ing')):
                b -= 1
            if a < b:
                out.append((a, b))
            i = j + 1
        else:
            i += 1
    return out


def pronoun(span_toks):
    last = span_toks[-1]
    plural = last.endswith('s') and not last.endswith(('ss', 'is', 'us', 'ics'))
    return 'them' if plural else 'it'


C = R.cran()                     # cranexp: analyzer, BM25, judgments
QIDS = sorted(C.queries, key=int)
RAW = {q.query_id: normalize(q.text) for q in C.ds.queries_iter()}


def _neighbors(k=5):
    """For each query, the k other queries with the largest cosine of their (1 + ln tf) * idf vectors over
    the analyzed query terms (idf from the documents), ties to the smaller query number."""
    vec = {}
    for q in QIDS:
        cnt = collections.Counter(C.queries[q])
        v = {t: (1 + math.log(c)) * math.log(C.N / C.df[t]) for t, c in cnt.items() if t in C.df}
        n = math.sqrt(math.fsum(x * x for x in v.values())) or 1.0
        vec[q] = {t: x / n for t, x in v.items()}
    out = {}
    for q in QIDS:
        sims = []
        for r in QIDS:
            if r == q:
                continue
            s = math.fsum(vec[q][t] * vec[r].get(t, 0.0) for t in vec[q])
            sims.append((-s, int(r), r))
        sims.sort()
        out[q] = [r for _, _, r in sims[:k]]
    return out


NEIGHBORS = _neighbors()


PRE = set('''the a an of on in for about to with by at from into under over and or between behind through during
around near upon within'''.split())
POST = set('''on in for at to with by from into under over and or as when which that is are was were be been have
has must can could should does do during around near through behind within without'''.split())
ARTICLES = {'the', 'a', 'an'}


def candidates(toks):
    """The runs that sit at phrase boundaries: preceded by the start of the query or a word of PRE, followed
    by the end of the query or a word of POST (the comma test never fires: is_content() keeps words with
    punctuation attached out of every run; kept so that the numbers do not change) ("of" is not in POST, so a run is never the head of
    a longer "X of Y" phrase), and containing no word that ends in -ly."""
    out = []
    for a, b in runs(toks):
        if any(w.rstrip(',').endswith('ly') for w in toks[a:b]):
            continue
        before = a == 0 or toks[a - 1] in PRE
        after = b == len(toks) or toks[b - 1].endswith(',') or toks[b] in POST
        if before and after:
            out.append((a, b))
    return out


def choose_span(toks, rng):
    """Uniformly among the boundary runs of two or more words; failing that, among all boundary runs; failing
    that, among all runs. Returns (a, b, tier) with tier 1, 2 or 3 saying which rule chose it."""
    cs = candidates(toks)
    long_ = [r for r in cs if r[1] - r[0] >= 2]
    for tier, pool in ((1, long_), (2, cs), (3, runs(toks))):
        if pool:
            a, b = rng.choice(pool)
            return a, b, tier
    raise ValueError(toks)


def conversation(qid, seed):
    """The seeded conversation for query qid. random.Random(seed * 1000 + int(qid)) chooses, in this order:
    the span (choose_span), the first turn's template, and the intervening turn (uniformly among the query's
    five nearest other queries). The follow-up is the query with the span replaced by "it" or "them" (and an
    article directly before the span removed with it). Returns a dict with u (three turns), span, pronoun,
    other (the intervening query's id), tier and gold (the query itself)."""
    rng = random.Random(seed * 1000 + int(qid))
    toks = tokens(RAW[qid])
    a, b, tier = choose_span(toks, rng)
    span = toks[a:b]
    pro = pronoun(span)
    cut = a - 1 if a > 0 and toks[a - 1] in ARTICLES else a
    u1 = rng.choice(TEMPLATES).format(' '.join(span).rstrip(','))
    other = rng.choice(NEIGHBORS[qid])
    u2 = RAW[other] + '?'
    tail = ',' if span[-1].endswith(',') else ''
    u3 = ' '.join(toks[:cut] + [pro + tail] + toks[b:]) + '?'
    return {'u': [u1, u2, u3], 'span': ' '.join(span).rstrip(','), 'pronoun': pro, 'other': other,
            'tier': tier, 'gold': RAW[qid],
            'before': ' '.join(toks[:cut]), 'after': tail + ' ' + ' '.join(toks[b:]) + '?'}


# ---- 2. the sequence-to-sequence rewriter -----------------------------------------------------------------
FEW_SHOT = ('Rewrite the last question so that it can be understood without the conversation.\n\n'
            'Conversation:\nwhat is known about the bombay plague?\nwhen did it reach london?\n'
            'Last question: how many people did it kill?\n'
            'Rewritten question: how many people did the bombay plague kill?\n\n'
            'Conversation:\ntell me about solar sails.\nwho first proposed them?\n'
            'Last question: what materials are they made of?\n'
            'Rewritten question: what materials are solar sails made of?\n\n')


def prompt(conv):
    u = conv['u']
    return FEW_SHOT + 'Conversation:\n' + '\n'.join(u[:-1]) + '\nLast question: ' + u[-1] + '\nRewritten question:'


def referent_prompt(conv):
    """Asks the model what the pronoun of the follow-up refers to; its answer is put in the pronoun's place."""
    u = conv['u']
    return ('Conversation:\n' + '\n'.join(u[:-1]) + '\n\nIn the question "' + u[-1] + '", what does "'
            + conv['pronoun'] + '" refer to?')


MODEL_SEEDS = range(5)       # the model runs on the CPU of a shared machine: the referent prompt for seeds 0-4,
REWRITE_SEEDS = range(1)     # the slower few-shot rewrite prompt for seed 0 only


def pkey(p):
    return hashlib.sha256(p.encode('utf-8')).hexdigest()[:20]


def load_rewrites():
    if REWRITES.exists():
        with gzip.open(REWRITES, 'rt', encoding='utf-8') as f:
            return json.load(f)
    return {}


def save_rewrites(store):
    DATA.mkdir(exist_ok=True)
    tmp = REWRITES.with_suffix('.tmp')
    with gzip.GzipFile(tmp, 'wb', mtime=0) as f:
        f.write(json.dumps(store, sort_keys=True, ensure_ascii=False, indent=0).encode('utf-8'))
    os.replace(tmp, REWRITES)


def generate(prompts, store, batch=16):
    os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')
    os.environ.setdefault('HF_HUB_DISABLE_IMPLICIT_TOKEN', '1')
    os.environ.setdefault('HF_HUB_DISABLE_SYMLINKS_WARNING', '1')
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    torch.set_num_threads(4)
    path = snapshot_download(repo_id=T5, revision=T5_REVISION, allow_patterns=T5_FILES,
                             cache_dir=str(T5_CACHE), token=False)
    got = hashlib.sha256((Path(path) / 'model.safetensors').read_bytes()).hexdigest()
    print('   flan-t5 weights SHA-256', got)
    if T5_SHA256:
        assert got == T5_SHA256, got
    tok = AutoTokenizer.from_pretrained(path)
    model = AutoModelForSeq2SeqLM.from_pretrained(path).eval()
    todo = list(dict.fromkeys(p for p in prompts if pkey(p) not in store))   # in the order given
    print(f'   {len(todo)} prompts to generate')
    t0 = time.perf_counter()
    for i in range(0, len(todo), batch):
        part = todo[i:i + batch]
        enc = tok(part, return_tensors='pt', padding=True)
        with torch.no_grad():
            out = model.generate(**enc, max_new_tokens=40, do_sample=False, num_beams=1)
        for p, o in zip(part, tok.batch_decode(out, skip_special_tokens=True)):
            store[pkey(p)] = o.strip()
        if (i // batch) % 20 == 0:
            save_rewrites(store)
            print(f'   {i + len(part)} / {len(todo)} in {time.perf_counter() - t0:.0f} s', flush=True)
    save_rewrites(store)
    return store


if __name__ == '__main__' and '--rewrite' in sys.argv:
    store = load_rewrites()
    ps = [referent_prompt(conversation(q, 0)) for q in QIDS] + [prompt(conversation(q, 0)) for q in QIDS]
    ps += [referent_prompt(conversation(q, s)) for s in MODEL_SEEDS if s > 0 for q in QIDS]
    generate(ps, store)
    sys.exit(0)


# ---- 3. rewrites --------------------------------------------------------------------------------------------
def stems(text):
    return C.analyze(text)


def history_words(conv):
    """Surface words of the earlier turns, in order, each with its stem (first occurrence of a stem kept)."""
    seen, out = set(), []
    for t in conv['u'][:-1]:
        for w in re.findall(r'[a-z0-9]+', t.lower()):
            if w in C.STOP:
                continue
            s = C.stem(w)
            if s not in seen:
                seen.add(s)
                out.append((w, s))
    return out


def gold_terms(conv):
    """QuReTeC's labels (Voskarides et al. 2020, Equation 2): the terms of the gold rewrite that occur in the
    history and not in the current turn, as stems."""
    cur = set(stems(conv['u'][-1]))
    hist = {s for _, s in history_words(conv)}
    return set(stems(conv['gold'])) & hist - cur


def rule_terms(conv, top=10, min_docs=2):
    """The term-selection rule: a history term (a stem not in the current turn) is added when it occurs in at
    least min_docs of the top documents BM25 retrieves for the current turn alone."""
    cur = set(stems(conv['u'][-1]))
    docs = C.bm25(stems(conv['u'][-1]))[:top]
    return {s for _, s in history_words(conv)
            if s not in cur and sum(1 for d in docs if d in C.postings.get(s, {})) >= min_docs}


def with_terms(conv, terms):
    words = [w for w, s in history_words(conv) if s in terms]
    return conv['u'][-1] + (' ' + ' '.join(words) if words else '')


def substitute(conv, answer):
    return ' '.join((conv['before'] + ' ' + answer.strip().rstrip('.?') + conv['after']).split())


METHODS = ('gold', 'raw', 'prev', 'first', 'all', 'all2', 'rule', 'oracle', 'referent', 'rewrite')
LABEL = {'gold': 'gold rewrite (the original query)', 'raw': 'follow-up alone', 'prev': 'with the previous turn',
         'first': 'with the first turn', 'all': 'with all history', 'all2': 'all history, follow-up counted twice',
         'rule': 'term selection by the rule', 'oracle': "term selection, QuReTeC's labels",
         'referent': 'model names the referent', 'rewrite': 'model rewrites the question'}


def rewrites(seed, store):
    """{method: {qid: text}} for one seed. 'referent' only for MODEL_SEEDS, 'rewrite' only for REWRITE_SEEDS."""
    if seed not in MODEL_SEEDS:
        store = collections.defaultdict(str)     # placeholder; the method is deleted below
    out = {m: {} for m in METHODS}
    for q in QIDS:
        c = conversation(q, seed)
        u1, u2, u3 = c['u']
        out['gold'][q] = c['gold']
        out['raw'][q] = u3
        out['prev'][q] = u2 + ' ' + u3
        out['first'][q] = u1 + ' ' + u3
        out['all'][q] = u1 + ' ' + u2 + ' ' + u3
        out['all2'][q] = u1 + ' ' + u2 + ' ' + u3 + ' ' + u3
        out['rule'][q] = with_terms(c, rule_terms(c))
        out['oracle'][q] = with_terms(c, gold_terms(c))
        out['referent'][q] = substitute(c, store[pkey(referent_prompt(c))])
        if seed in REWRITE_SEEDS:
            out['rewrite'][q] = store[pkey(prompt(c))]
    if seed not in REWRITE_SEEDS:
        del out['rewrite']
    if seed not in MODEL_SEEDS:
        del out['referent']
    return out


# ---- 4. measures --------------------------------------------------------------------------------------------
def words(text):
    return re.findall(r'[a-z0-9]+(?:-[a-z0-9]+)*', text.lower())


def ngrams(ws, n):
    return collections.Counter(tuple(ws[i:i + n]) for i in range(len(ws) - n + 1))


def bleu_parts(cands, refs, N=4):
    """Corpus BLEU as Papineni et al. (2002, Section 2.3) define it, one reference per sentence: clipped
    n-gram counts summed over the corpus, p_n = clipped / total, BP = 1 if c > r else exp(1 - r/c),
    BLEU = BP * exp(sum_n (1/N) ln p_n). Returns (BLEU, [p_n as Fractions], c, r)."""
    clipped, total = [0] * N, [0] * N
    c = r = 0
    for cand, ref in zip(cands, refs):
        cw, rw = words(cand), words(ref)
        c += len(cw)
        r += len(rw)
        for n in range(1, N + 1):
            cn, rn = ngrams(cw, n), ngrams(rw, n)
            clipped[n - 1] += sum(min(k, rn[g]) for g, k in cn.items())
            total[n - 1] += sum(cn.values())
    ps = [Fraction(a, b) if b else Fraction(0) for a, b in zip(clipped, total)]
    if any(p == 0 for p in ps):
        return 0.0, ps, c, r
    bp = 1.0 if c > r else math.exp(1 - r / c)
    return bp * math.exp(math.fsum(math.log(p) / N for p in ps)), ps, c, r


def token_f1(cand, ref):
    cw, rw = collections.Counter(words(cand)), collections.Counter(words(ref))
    common = sum((cw & rw).values())
    if common == 0:
        return Fraction(0)
    p, r = Fraction(common, sum(cw.values())), Fraction(common, sum(rw.values()))
    return 2 * p * r / (p + r)


def bm25_rank(text):
    return C.bm25(stems(text))[:1000]


DENSE = encode.cranfield_vectors()
DOC_IDS = DENSE['doc_ids']


def dense_ranks(texts):
    V = encode.encode(texts)
    out = []
    for v in V:
        order = np.argsort(-(DENSE['docs'] @ v), kind='stable')
        out.append([DOC_IDS[i] for i in order[:1000]])
    return out


def measure(rank, q):
    return R.ndcg_cran(rank, C.qrels[q], 10), C.ap(rank, C.qrels[q])


def evaluate(texts):
    """Per-query (nDCG@10, AP) for BM25 and for the dense retriever."""
    out = {}
    qs = QIDS
    out['bm25'] = {q: measure(bm25_rank(texts[q]), q) for q in qs}
    dr = dense_ranks([texts[q] for q in qs])
    out['dense'] = {q: measure(r, q) for q, r in zip(qs, dr)}
    return out



# ---- 5. the runs ----------------------------------------------------------------------------------------------
RESULTS = Path(os.environ.get('TEMP', '/tmp')) / 'conv-rewrite-cache' / 'results'


def run_seed(seed, store):
    """Per-query measures of every method for one seed, cached on disk by the SHA-256 of the texts."""
    texts = rewrites(seed, store)
    res = {}
    for m, tx in texts.items():
        key = hashlib.sha256(json.dumps(tx, sort_keys=True).encode('utf-8')).hexdigest()[:20]
        path = RESULTS / f'{key}.json'
        if path.exists():
            res[m] = json.loads(path.read_text(encoding='utf-8'))
        else:
            res[m] = evaluate(tx)
            RESULTS.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(res[m]), encoding='utf-8')
    return texts, res


def mean_of(res, retr, i):
    return math.fsum(res[retr][q][i] for q in QIDS) / len(QIDS)


def bm25_scores(terms, k1=1.2, b=0.75):
    """cranexp.bm25 with its scores (the same formula and summation order)."""
    sc = collections.defaultdict(float)
    for t in terms:
        if t not in C.postings:
            continue
        idf = math.log(1 + (C.N - C.df[t] + 0.5) / (C.df[t] + 0.5))
        for d, c in C.postings[t].items():
            sc[d] += idf * c * (k1 + 1) / (c + k1 * (1 - b + b * C.dlen[d] / C.avgdl))
    return sc


def term_prf(texts, seed, method):
    """Precision, recall and F1 of the history terms a rewrite adds, against QuReTeC's labels: Equation 2
    applied to the rewrite in place of the gold rewrite (as Voskarides et al. 2020, Section 5.4.1, evaluate
    their baselines), micro-averaged over the queries."""
    tp = fp = fn = 0
    for q in QIDS:
        c = conversation(q, seed)
        cur = set(stems(c['u'][-1]))
        hist = {s for _, s in history_words(c)}
        pred = set(stems(texts[q])) & hist - cur
        gold = gold_terms(c)
        tp += len(pred & gold)
        fp += len(pred - gold)
        fn += len(gold - pred)
    p = Fraction(tp, tp + fp) if tp + fp else Fraction(0)
    r = Fraction(tp, tp + fn) if tp + fn else Fraction(0)
    f = 2 * p * r / (p + r) if p + r else Fraction(0)
    return p, r, f


def main():
    store = load_rewrites()
    draft = bool(os.environ.get('DENSE_DRAFT'))

    show('1. The conversations')
    tiers = collections.Counter(conversation(q, s)['tier'] for s in SEEDS for q in QIDS)
    pron = collections.Counter(conversation(q, s)['pronoun'] for s in SEEDS for q in QIDS)
    print('   tiers', dict(tiers), ' pronouns', dict(pron))
    ex = conversation('185', 0)
    print('   query 185, seed 0:', ex['u'])

    show('2. Running all seeds')
    t0 = time.perf_counter()
    per_seed = {}
    for s in SEEDS:
        texts, res = run_seed(s, store)
        per_seed[s] = (texts, res)
    print(f'   {time.perf_counter() - t0:.0f} s')

    show('3. Table: mean over the 225 queries, median [IQR] over seeds')
    table = {}
    for m in METHODS:
        seeds = [s for s in SEEDS if m in per_seed[s][1]]
        if not seeds:
            continue
        row = {'seeds': len(seeds)}
        for retr in ('bm25', 'dense'):
            for i, name in ((0, 'ndcg'), (1, 'ap')):
                row[f'{retr}_{name}'] = R.median_iqr([mean_of(per_seed[s][1][m], retr, i) for s in seeds])
        bl = [bleu_parts([per_seed[s][0][m][q] for q in QIDS], [per_seed[s][0]['gold'][q] for q in QIDS])[0]
              for s in seeds]
        row['bleu'] = R.median_iqr(bl)
        row['f1tok'] = R.median_iqr([float(sum(token_f1(per_seed[s][0][m][q], per_seed[s][0]['gold'][q])
                                               for q in QIDS) / len(QIDS)) for s in seeds])
        if m not in ('gold',):
            row['terms'] = [term_prf(per_seed[s][0][m], s, m) for s in seeds]
        table[m] = row
        f = lambda x: f'{x[0]:.3f} [{x[1]:.3f}, {x[2]:.3f}]'
        print(f'   {m:8s} n={len(seeds):2d} BM25 {f(row["bm25_ndcg"])} AP {f(row["bm25_ap"])} | dense {f(row["dense_ndcg"])}'
              f' AP {f(row["dense_ap"])} | BLEU {f(row["bleu"])} F1 {f(row["f1tok"])}')
        if 'terms' in row:
            pr = [tuple(float(x) for x in t) for t in row['terms']]
            print('            terms P/R/F1 median', [round(float(np.median([t[i] for t in pr])), 3) for i in range(3)])
    fig = {m: {k: (list(v) if isinstance(v, tuple) else v) for k, v in row.items() if k != 'terms'}
           for m, row in table.items()}
    (DATA / 'conversational-query-rewriting.json').write_text(json.dumps(fig, indent=1, sort_keys=True) + '\n',
                                                               encoding='utf-8')
    return per_seed, table, store


def ndcg_bm25(text, q):
    return R.ndcg_cran(bm25_rank(text), C.qrels[q], 10)


def weighted_rank(conv, w):
    """BM25 of the history plus w times BM25 of the follow-up (Proposition 2 with a real weight)."""
    h = bm25_scores(stems(' '.join(conv['u'][:-1])))
    f = bm25_scores(stems(conv['u'][-1]))
    sc = {d: h.get(d, 0.0) + w * f.get(d, 0.0) for d in set(h) | set(f)}
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))][:1000]


def first_place_interval(conv, q):
    """The weights w > 0 on the follow-up for which the first document of weighted_rank is relevant, found
    exactly: each document's score is a line a + w b in w, and the first place changes only where two
    lines cross."""
    h = bm25_scores(stems(' '.join(conv['u'][:-1])))
    f = bm25_scores(stems(conv['u'][-1]))
    docs = set(h) | set(f)
    lines = {d: (Fraction(h.get(d, 0.0)), Fraction(f.get(d, 0.0))) for d in docs}
    # the upper envelope of the lines, walked from w = 0 upward (exact, in Fractions): the leader changes
    # to the line of larger slope that crosses it first
    lead = max(docs, key=lambda d: (lines[d][0], lines[d][1], -int(d)))
    w = Fraction(0)
    segments = []
    while True:
        a, b = lines[lead]
        nxt = None
        for d in docs:
            a2, b2 = lines[d]
            if b2 > b:
                x = (a - a2) / (b2 - b)
                if x >= w and (nxt is None or (x, -b2) < (nxt[0], -lines[nxt[1]][1])):
                    nxt = (x, d)
        if nxt is None:
            segments.append((w, None, lead, C.qrels[q].get(lead, 0) > 0))
            return segments
        segments.append((w, nxt[0], lead, C.qrels[q].get(lead, 0) > 0))
        w, lead = nxt


def signed(x, places=3):
    """A signed value as the page writes it: '+0.017' or '−0.073' (Unicode minus), rounded half up."""
    s = R.half_up(x, places)
    return ('−' + s[1:]) if s.startswith('-') else ('+' + s)


def interval(lo, hi):
    return f'[{signed(lo)}, {signed(hi)}]'


def cell(t):
    return f'{R.half_up(t[0], 3)} [{R.half_up(t[1], 3)}, {R.half_up(t[2], 3)}]'


def extras(per_seed, table, store):
    texts0, res0 = per_seed[0]

    show('4. The table on the page')
    for m in METHODS:
        row = table[m]
        if m == 'gold':
            chk(row['bm25_ndcg'][0], '0.368', 'gold BM25')
            chk(row['dense_ndcg'][0], '0.385', 'gold dense')
            assert row['bleu'][0] == 1.0
            continue
        if m == 'rewrite':
            chk.text(f'| model rewrite (seed 0) | {R.half_up(row["bm25_ndcg"][0], 3)} | {R.half_up(row["dense_ndcg"][0], 3)} '
                     f'| {R.half_up(row["bleu"][0], 3)} |', 'rewrite row')
            continue
        label = {'raw': 'follow-up alone', 'prev': '+ previous turn', 'first': '+ first turn', 'all': '+ all history',
                 'all2': '+ all, follow-up twice', 'rule': 'rule terms', 'oracle': 'label terms',
                 'referent': 'model referent (5 seeds)'}[m]
        chk.text(f'| {label} | {cell(row["bm25_ndcg"])} | {cell(row["dense_ndcg"])} | {R.half_up(row["bleu"][0], 3)} |', m)
        print(f'   {m}: row checked')
    assert table['referent']['seeds'] == 5 and table['rewrite']['seeds'] == 1 and table['raw']['seeds'] == 30

    show('5. Query 185, seed 0 (the running example)')
    for m in texts0:
        print(f'   {m:8s} {texts0[m]["185"]!r:90s} BM25 {res0[m]["bm25"]["185"][0]:.3f} dense {res0[m]["dense"]["185"][0]:.3f}')
    c185 = conversation('185', 0)
    assert c185['u'] == ['what is known about panel flutter?', 'panels subjected to aerodynamic heating?',
                         'experimental studies on it?'] and c185['other'] == '109' and c185['span'] == 'panel flutter'
    assert stems(c185['u'][2]) == ['experiment', 'studi']
    chk(res0['gold']['bm25']['185'][0], '0.807', '185 gold BM25')
    chk(res0['raw']['bm25']['185'][0], '0.070', '185 raw BM25')
    chk(res0['first']['bm25']['185'][0], '0.710', '185 first turn BM25')
    assert texts0['referent']['185'] == 'experimental studies on aerodynamic heating ?'
    chk(res0['referent']['bm25']['185'][0], '0', '185 referent BM25')
    assert store[pkey(prompt(c185))] == 'What are the experimental studies on panel flutter?'
    assert res0['rewrite']['bm25']['185'][0] == res0['gold']['bm25']['185'][0]

    show('6. Proposition 2: concatenation = sum of the turns, and bm25_scores = cranexp.bm25')
    for q in QIDS:
        sc = bm25_scores(C.queries[q])
        rk = [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]
        assert rk == C.bm25(C.queries[q]), q
    worst = 0.0
    for q in QIDS:
        c = conversation(q, 0)
        whole = bm25_scores(stems(' '.join(c['u'])))
        parts = [bm25_scores(stems(t)) for t in c['u']]
        for d in set(whole) | set().union(*parts):
            worst = max(worst, abs(whole.get(d, 0.0) - math.fsum(p.get(d, 0.0) for p in parts)))
    print('   largest |concatenation - sum of turns| over seed 0:', worst)
    assert worst < 1e-9

    show('7. Proposition 1 corollary: reversed queries; BLEU of the examples')
    zero = same = 0
    for q in QIDS:
        g = RAW[q]
        rv = ' '.join(reversed(g.split()))
        same += bm25_rank(rv) == bm25_rank(g)
        zero += bleu_parts([rv], [g])[0] == 0
    assert same == 225 and zero == 225
    g = RAW['185']
    assert g == 'experimental studies on panel flutter'
    assert bleu_parts(['flutter panel on studies experimental'], [g])[0] == 0
    assert bm25_rank('flutter panel on studies experimental') == bm25_rank(g)
    b1, ps1, _, _ = bleu_parts(['experimental studies on panel'], [g])
    assert ps1 == [1, 1, 1, 1]
    chk(b1, '0.779', 'BLEU without flutter')
    chk(math.exp(-0.25), '0.779', 'e^(-1/4)')
    n1 = ndcg_bm25('experimental studies on panel', '185')
    chk(n1, '0.636', 'nDCG without flutter')
    b2, ps2, _, _ = bleu_parts(['experimental studies on flutter'], [g])
    assert ps2 == [1, Fraction(2, 3), Fraction(1, 2), 0] and b2 == 0
    n2 = ndcg_bm25('experimental studies on flutter', '185')
    chk(n2, '0.521', 'nDCG without panel')
    chk(n1 - n2, '0.116', 'difference')

    show('8. The construction')
    tiers = collections.Counter(conversation(q, s)['tier'] for s in SEEDS for q in QIDS)
    pron = collections.Counter(conversation(q, s)['pronoun'] for s in SEEDS for q in QIDS)
    chk(tiers[1], '5,490'); chk(tiers[2], '570'); chk(tiers[3], '690')
    chk(pron['them'], '2,707', 'them')
    chk(len(SEEDS) * len(QIDS), '6,750')

    show('9. Proposition 3 on the conversations')
    eq = 0
    them = other = other_rep = 0
    for s in SEEDS:
        for q in QIDS:
            c = conversation(q, s)
            a = collections.Counter(stems(with_terms(c, gold_terms(c))))
            b = collections.Counter(stems(c['gold']))
            if a == b:
                eq += 1
                assert per_seed[s][1]['oracle']['bm25'][q][0] == per_seed[s][1]['gold']['bm25'][q][0]
            elif c['pronoun'] == 'them':
                them += 1
            else:
                other += 1
                sp = set(stems(c['span']))
                other_rep += bool(sp & set(stems(c['u'][2])))
    chk(eq, '3,385'); chk(them, '2,707'); chk(other, '658')
    assert other_rep == other, (other_rep, other)     # every other case: a hidden term also in the follow-up
    print(f'   equal multisets {eq}; them {them}; other {other} (all with a hidden term repeated in the follow-up)')

    show('10. Observations')
    gb, rb = table['gold']['bm25_ndcg'][0], table['raw']['bm25_ndcg'][0]
    gd, rd = table['gold']['dense_ndcg'][0], table['raw']['dense_ndcg'][0]
    chk(gb - rb, '0.103', 'raw loss BM25')
    chk(100 * (gb - rb) / gb, '28', 'raw loss %')
    assert R.half_up((gd - rd) / gd, 2) == '0.33'      # 'a third' on the page
    chk(100 * (gb / rb - 1), '39', 'gold ahead of raw, %')
    chk(table['all']['bm25_ndcg'][0], '0.241'); chk(table['all2']['bm25_ndcg'][0], '0.280')
    below = {}
    for a, b in (('all', 'raw'), ('prev', 'raw'), ('all2', 'all'), ('rule', 'raw')):
        for retr in ('bm25', 'dense'):
            below[a, b, retr] = sum(mean_of(per_seed[s][1][a], retr, 0) < mean_of(per_seed[s][1][b], retr, 0)
                                    for s in SEEDS)
    chk(below['all', 'raw', 'bm25'], '27'); assert below['all', 'raw', 'dense'] == 30
    assert below['prev', 'raw', 'bm25'] == below['prev', 'raw', 'dense'] == 30
    assert below['all2', 'all', 'bm25'] == below['all2', 'all', 'dense'] == 0
    assert below['rule', 'raw', 'bm25'] == 0
    assert table['prev']['bm25_ndcg'][0] < table['raw']['bm25_ndcg'][0]

    def paired(a, b, retr):
        x = [res0[a][retr][q][0] for q in QIDS]
        y = [res0[b][retr][q][0] for q in QIDS]
        d, lo, hi, _ = R.paired_boot(x, y)
        return d, lo, hi
    d, lo, hi = paired('first', 'gold', 'bm25'); chk(d, '0.032', 'gold - first BM25'); assert lo > 0
    assert interval(lo, hi) == '[+0.020, +0.044]'; chk.text(interval(lo, hi))
    d, lo, hi = paired('first', 'gold', 'dense'); chk(d, '0.021', 'gold - first dense'); assert lo > 0
    assert interval(lo, hi) == '[+0.008, +0.035]'; chk.text(interval(lo, hi))
    d, lo, hi = paired('oracle', 'gold', 'bm25'); chk(d, '0.003', 'gold - labels')
    chk.text(interval(lo, hi), 'gold - labels interval')
    assert interval(lo, hi) == '[−0.003, +0.009]'
    pr = [term_prf(per_seed[s][0]['rule'], s, 'rule') for s in SEEDS]
    chk(R.median_iqr([float(p) for p, _, _ in pr])[0], '0.270', 'rule precision')
    chk(R.median_iqr([float(r) for _, r, _ in pr])[0], '0.625', 'rule recall')
    d, lo, hi = paired('raw', 'rule', 'bm25'); chk(d, '0.037', 'rule - raw')
    assert interval(lo, hi) == '[+0.017, +0.057]'; chk.text(interval(lo, hi))
    chk(table['referent']['bleu'][0], '0.798')
    chk(table['referent']['bleu'][0] - table['raw']['bleu'][0], '0.030', 'referent BLEU above the follow-up (medians)')
    per_seed_bleu = {m: [bleu_parts([per_seed[s][0][m][q] for q in QIDS], [per_seed[s][0]['gold'][q] for q in QIDS])[0]
                         for s in MODEL_SEEDS] for m in ('referent', 'oracle')}
    print('   per-seed BLEU, referent', per_seed_bleu['referent'], 'labels', per_seed_bleu['oracle'])
    assert per_seed_bleu['oracle'][3] > per_seed_bleu['referent'][3]      # 'at seed 3 the label terms scored higher'
    chk(res0['rule']['bm25']['185'][0], '0.517', '185 rule BM25')
    assert texts0['rule']['185'] == 'experimental studies on it? flutter heating'
    assert table['referent']['bleu'][0] == max(table[m]['bleu'][0] for m in table if m != 'gold')
    chk(table['first']['bleu'][0], '0.628')
    exact, from_u2, worse, wrong2 = [], [], [], []
    for s in MODEL_SEEDS:
        e = u2 = wo = w2 = 0
        for q in QIDS:
            c = conversation(q, s)
            ans = store[pkey(referent_prompt(c))].lower().strip().rstrip('.')
            e += re.sub(r'^(the|a|an) ', '', ans) == c['span']
            aw = set(stems(ans))
            closer2 = bool(aw) and len(aw & set(stems(c['u'][1]))) > len(aw & set(stems(c['u'][0])))
            u2 += closer2
            if per_seed[s][1]['referent']['bm25'][q][0] < per_seed[s][1]['raw']['bm25'][q][0]:
                wo += 1
                w2 += closer2
        exact.append(e); from_u2.append(u2); worse.append(wo); wrong2.append(w2)
    print('   referent exact', exact, 'closer to turn 2', from_u2, 'below raw', worse, 'of which closer to 2', wrong2)
    chk(min(exact), '44'); chk(max(exact), '53'); chk(min(from_u2), '54'); chk(max(from_u2), '60')
    chk(min(worse), '54'); chk(max(worse), '70'); chk(min(wrong2), '16'); chk(max(wrong2), '27')
    copy = keeps = has = 0
    for q in QIDS:
        c = conversation(q, 0)
        out = store[pkey(prompt(c))].lower()
        copy += words(out) == words(c['u'][2])
        keeps += c['pronoun'] in words(out)
        has += set(stems(c['span'])) <= set(stems(out))
    chk(copy, '55'); chk(keeps, '89'); chk(has, '58')
    d, lo, hi = paired('raw', 'rewrite', 'bm25'); chk(-d, '0.041', 'rewrite below raw')
    assert interval(lo, hi) == '[−0.073, −0.007]'; chk.text(interval(lo, hi))
    ms = [m for m in table if m != 'gold']
    assert len(ms) == 9
    for retr, sc, sd, st in (('bm25', '25', '11', '0.39'), ('dense', '27', '9', '0.50')):
        conc = disc = 0
        for i, a in enumerate(ms):
            for b in ms[i + 1:]:
                x = (table[a]['bleu'][0] - table[b]['bleu'][0]) * (table[a][f'{retr}_ndcg'][0] - table[b][f'{retr}_ndcg'][0])
                conc += x > 0
                disc += x < 0
        assert conc + disc == 36
        chk(conc, sc, retr); chk(disc, sd, retr); chk(Fraction(conc - disc, 36), st, retr + ' tau')
    assert table['oracle']['bleu'][0] < table['referent']['bleu'][0]
    qrow = {q: i for i, q in enumerate(DENSE['query_ids'])}
    stored = []
    for q in QIDS:
        order = np.argsort(-(DENSE['docs'] @ DENSE['queries'][qrow[q]]), kind='stable')
        stored.append(R.ndcg_cran([DOC_IDS[i] for i in order[:1000]], C.qrels[q], 10))
    chk(math.fsum(stored) / 225, '0.382', 'dense with the stored query vectors of Dense Passage Retrieval')

    show('11. Worked problem 1: weight on the follow-up')
    c = conversation('185', 0)
    segs = first_place_interval(c, '185')
    for lo, hi, d, rel in segs:
        print(f'   w from {float(lo):.4f} to {float(hi) if hi is not None else "infinity"}: first {d} relevant {rel}')
    assert [(d, rel) for _, _, d, rel in segs] == [('391', False), ('856', True), ('1269', False)]
    chk(segs[1][0], '1.515', 'first crossing'); chk(segs[2][0], '55.6', 'second crossing')
    h = bm25_scores(stems(' '.join(c['u'][:-1])))
    f = bm25_scores(stems(c['u'][-1]))
    chk(h['391'], '27.482'); assert '391' not in f
    chk(h['856'], '19.766'); chk(f['856'], '5.093')
    chk(f['1269'], '5.448'); assert '1269' not in h
    chk(h['391'] - h['856'], '7.716'); chk(f['1269'] - f['856'], '0.3556')
    chk(R.half_up(Fraction('7.716') / Fraction('5.093'), 3), '1.515', 'with the rounded values')
    for w, s in ((1, '0.620'), (2, '0.709'), (3, '0.738'), (5, '0.644'), (10, '0.385'), (100, '0.085')):
        chk(R.ndcg_cran(weighted_rank(c, w), C.qrels['185'], 10), s, f'185 at w={w}')
    sweep = {}
    for w in (1, 2, 3, 4, 6):
        vals = [math.fsum(R.ndcg_cran(weighted_rank(conversation(q, s), w), C.qrels[q], 10) for q in QIDS) / 225
                for s in SEEDS]
        sweep[w] = R.median_iqr(vals)[0]
    chk(sweep[1], '0.241'); chk(sweep[2], '0.280'); chk(sweep[3], '0.293'); chk(sweep[4], '0.293'); chk(sweep[6], '0.289')
    assert R.half_up(sweep[1], 3) == R.half_up(table['all']['bm25_ndcg'][0], 3)
    assert R.half_up(sweep[2], 3) == R.half_up(table['all2']['bm25_ndcg'][0], 3)

    show('12. Worked problem 2: distant labels')
    hist = {s for _, s in history_words(c)}
    cur = set(stems(c['u'][-1]))
    assert [s for _, s in history_words(c) if s not in cur] == ['what', 'known', 'about', 'panel', 'flutter', 'subject',
                                                                 'aerodynam', 'heat']
    lab = {d: set(C.docs[d]) & hist - cur for d, g in C.qrels['185'].items() if g > 0}
    assert sorted((d for d in lab if lab[d] == {'panel', 'flutter'}), key=int) == ['15', '766', '856', '857', '858']
    assert lab['859'] == lab['1008'] == {'panel', 'flutter', 'aerodynam', 'heat'}
    assert lab['894'] == {'panel', 'flutter', 'aerodynam'} and lab['285'] == {'panel', 'flutter', 'about'}
    assert len(lab) == 9
    tp = fp = fn = 0
    for q in QIDS:
        cq = conversation(q, 0)
        d = sorted((g, int(d), d) for d, g in C.qrels[q].items() if g > 0)[0][2]
        hq = {s for _, s in history_words(cq)}
        dist = set(C.docs[d]) & hq - set(stems(cq['u'][-1]))
        gl = gold_terms(cq)
        tp += len(dist & gl); fp += len(dist - gl); fn += len(gl - dist)
    chk(Fraction(tp, tp + fp), '0.453', 'distant precision'); chk(Fraction(tp, tp + fn), '0.551', 'distant recall')

    show('13. Cited arithmetic')
    chk(Fraction('0.361') / Fraction('0.286'), '1.262', 'CAsT medians')
    chk(Fraction('0.589') / Fraction('0.436'), '1.351', 'CAsT best runs')
    chk(Fraction('0.589') - Fraction('0.529'), '0.06', 'Transformer++ against human, NDCG@3')
    for v in ('0.155', '0.235', '0.282', '0.256', '0.361'):      # Voskarides et al. (2020), Table 7, as cited
        chk.text(v, 'Voskarides et al. Table 7')
    chk(31538 + 3418 + 5571, '40,527', 'CANARD splits')
    tests(per_seed)
    chk.done(SLUG)


def holm(ps):
    """Holm's step-down adjusted p-values, in the order given: sort ascending, multiply the i-th smallest
    (from 0) by m - i, take the running maximum, cap at 1."""
    m = len(ps)
    order = sorted(range(m), key=lambda i: ps[i])
    adj, run = [0.0] * m, 0.0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (m - k) * ps[i]))
        adj[i] = run
    return adj


def pshown(p):
    """A p-value as the page writes it: 'p < 0.001' below 0.001, else two significant figures half up."""
    if p < 0.001:
        return 'p < 0.001'
    places = 2 if p >= 0.1 else 3
    return 'p = ' + R.half_up(p, places)


def tests(per_seed):
    """Paired tests behind the page's comparisons (added in the fix round; output lines appended only).
    Pairing is over the 225 queries: R.paired_boot (95% bootstrap interval of the mean difference) and
    R.randtest (two-sided sign-flip test, 20,000 flips). Holm's correction is applied within each family."""
    show('14. Paired tests and Holm families')

    def v(s, m, retr):
        return [per_seed[s][1][m][retr][q][0] for q in QIDS]

    def test(s, a, b, retr):
        d, lo, hi, _ = R.paired_boot(v(s, a, retr), v(s, b, retr))
        return d, lo, hi, R.randtest(v(s, a, retr), v(s, b, retr))

    # family 1: the seven comparisons at seed 0 that the page reports (b minus a)
    fam1 = [('first', 'gold', 'bm25'), ('first', 'gold', 'dense'), ('oracle', 'gold', 'bm25'), ('raw', 'rule', 'bm25'),
            ('raw', 'rewrite', 'bm25'), ('raw', 'all', 'bm25'), ('all', 'all2', 'bm25')]
    r1 = [test(0, a, b, retr) for a, b, retr in fam1]
    a1 = holm([r[3] for r in r1])
    for (a, b, retr), (d, lo, hi, p), ap in zip(fam1, r1, a1):
        print(f'   seed 0 {b:8s} - {a:8s} {retr:5s} {d:+.4f} [{lo:+.4f}, {hi:+.4f}] p {p:.5f} Holm {ap:.5f}')
    want = {('first', 'gold', 'bm25'): ('p < 0.001', 'p < 0.001'), ('first', 'gold', 'dense'): ('p = 0.003', 'p = 0.011'),
            ('oracle', 'gold', 'bm25'): ('p = 0.32', 'p = 0.64'), ('raw', 'rule', 'bm25'): ('p < 0.001', 'p = 0.002'),
            ('raw', 'rewrite', 'bm25'): ('p = 0.015', 'p = 0.044'), ('raw', 'all', 'bm25'): ('p = 0.66', 'p = 0.66'),
            ('all', 'all2', 'bm25'): ('p < 0.001', 'p < 0.001')}
    for key, (d, lo, hi, p), ap in zip(fam1, r1, a1):
        raw_s, adj_s = want[key]
        assert pshown(p) == raw_s, (key, p)
        assert pshown(ap) == adj_s, (key, ap)
        chk.text(raw_s, f'{key} p')
        chk.text('Holm-adjusted ' + adj_s, f'{key} Holm')
    assert sum(ap < 0.05 for ap in a1) == 5      # all but labels-gold and all-raw survive Holm at 0.05
    chk(r1[5][0], '0.006', 'all - raw at seed 0')
    allabove = [s for s in SEEDS if mean_of(per_seed[s][1]['all'], 'bm25', 0) > mean_of(per_seed[s][1]['raw'], 'bm25', 0)]
    assert len(allabove) == 3 and 0 in allabove, allabove
    d, lo, hi, _ = r1[6]
    chk(d, '0.031', 'all twice - all, seed 0'); assert interval(lo, hi) == '[+0.020, +0.043]'; chk.text(interval(lo, hi))

    # family 2: the model referent, seeds 0-4: first turn against the referent, and the referent against the follow-up
    fam2 = [(s, 'referent', 'first') for s in MODEL_SEEDS] + [(s, 'raw', 'referent') for s in MODEL_SEEDS]
    r2 = [test(s, a, b, 'bm25') for s, a, b in fam2]
    a2 = holm([r[3] for r in r2])
    for (s, a, b), (d, lo, hi, p), ap in zip(fam2, r2, a2):
        print(f'   seed {s} {b:8s} - {a:8s} bm25  {d:+.4f} [{lo:+.4f}, {hi:+.4f}] p {p:.5f} Holm {ap:.5f}')
    assert max(r[3] for r in r2[:5]) < 0.01 and max(a2[:5]) < 0.05 and all(r[0] > 0 for r in r2[:5])
    assert max(a2[:5]) < 0.01                    # first turn ahead at every seed, also after Holm over the ten
    chk(r2[5][0], '0.035', 'referent - raw seed 0'); assert pshown(r2[5][3]) == 'p < 0.001'
    chk(a2[5], '0.001', 'referent - raw seed 0 Holm'); chk.text('Holm-adjusted p = 0.001')
    chk(r2[8][0], '0.018', 'referent - raw seed 3'); chk(r2[8][3], '0.077', 'referent - raw seed 3 p')
    chk(a2[8], '0.077', 'referent - raw seed 3 Holm')
    assert sum(ap < 0.05 for ap in a2[5:]) == 4

    # family 3: each query averaged over the 30 seeds, all history minus the follow-up, BM25 and dense
    def avg(m, retr):
        return [math.fsum(per_seed[s][1][m][retr][q][0] for s in SEEDS) / len(SEEDS) for q in QIDS]
    r3 = []
    for retr in ('bm25', 'dense'):
        x, y = avg('raw', retr), avg('all', retr)
        d, lo, hi, _ = R.paired_boot(x, y)
        r3.append((d, lo, hi, R.randtest(x, y)))
    a3 = holm([r[3] for r in r3])
    for retr, (d, lo, hi, p), ap in zip(('bm25', 'dense'), r3, a3):
        print(f'   seed-averaged all - raw {retr:5s} {d:+.4f} [{lo:+.5f}, {hi:+.5f}] p {p:.5f} Holm {ap:.5f}')
    chk(-r3[0][0], '0.022', 'seed-averaged all below raw, BM25'); chk(-r3[1][0], '0.037', 'same, dense')
    chk.text(f'[{signed(r3[0][1])}, {signed(r3[0][2], 4)}]', 'seed-averaged BM25 interval')
    assert f'[{signed(r3[0][1])}, {signed(r3[0][2], 4)}]' == '[−0.042, −0.0005]'
    chk(r3[0][3], '0.040', 'seed-averaged BM25 p'); assert r3[1][3] < 0.01, r3[1][3]; chk.text('(p < 0.01)', 'seed-averaged dense p, robust to Monte Carlo error')
    chk(a3[0], '0.040', 'Holm BM25'); chk(a3[1], '0.015', 'Holm dense')
    assert max(a3) < 0.05

    # family 4 (descriptive): all history against the follow-up within each seed, 30 tests per retriever
    for retr, n_raw, n_holm in (('bm25', '9', '1'), ('dense', '14', '1')):
        ps, below = [], []
        for s in SEEDS:
            x, y = v(s, 'raw', retr), v(s, 'all', retr)
            ps.append(R.randtest(x, y))
            below.append(math.fsum(y) < math.fsum(x))
        adj = holm(ps)
        sig = sum(p < 0.05 for p in ps)
        assert sig == sum(p < 0.05 and b for p, b in zip(ps, below))       # every significant seed is a loss
        nh = sum(p < 0.05 for p in adj)
        print(f'   per seed, all vs raw, {retr}: p < 0.05 in {sig} of 30, after Holm over 30 in {nh}')
        chk(sig, n_raw, f'{retr} seeds below'); chk(nh, n_holm, f'{retr} seeds below after Holm')

    # the previous turn below all history in every seed, under both retrievers ("worse still")
    for retr in ('bm25', 'dense'):
        assert all(mean_of(per_seed[s][1]['prev'], retr, 0) < mean_of(per_seed[s][1]['all'], retr, 0) for s in SEEDS)
    print('   previous turn below all history in 30 of 30 seeds under both retrievers')

    # Problem 4: the model's direct rewrite of query 185 ranks the same top ten as the gold rewrite, not the same list
    rw = per_seed[0][0]['rewrite']['185']
    assert stems(rw) == ['what', 'experiment', 'studi', 'panel', 'flutter'], stems(rw)
    assert bm25_rank(rw)[:10] == bm25_rank(RAW['185'])[:10] and bm25_rank(rw) != bm25_rank(RAW['185'])
    print('   query 185: the direct rewrite ranks the same top ten as the gold rewrite; the full rankings differ')


if __name__ == '__main__':
    PER_SEED, TABLE, STORE = main()
    extras(PER_SEED, TABLE, STORE)
