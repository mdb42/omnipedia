"""Every number of the library article long-context-versus-retrieval (part of Long Context and Context Management).

Reads the raw outputs that long_context_versus_retrieval_run.py wrote to data/long-context-versus-retrieval/ and
recomputes everything the article states: the accuracy experiment (30 runs; medians and interquartile ranges,
numpy's linear rule), the timing experiment (30 repetitions per length), the cost model and its break-even sizes,
the arithmetic on the published tables of Xu et al. (2024) and Li et al. (2024), and the worked problems, each
asserted. Needs numpy (the system Python has it); no model and no GPU.

    python long-context-versus-retrieval.py            # compute, print, check every shown number on the page
    LCVR_DRAFT=1 python long-context-versus-retrieval.py   # report strings missing from the page instead of failing
"""
import gzip
import json
import math
import os
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SLUG = 'long-context-versus-retrieval'
DATA = HERE / 'data' / SLUG
PAGE = HERE.parents[2] / 'app' / 'content' / 'library' / f'{SLUG}.md'
DRAFT = os.environ.get('LCVR_DRAFT') == '1'
page = PAGE.read_text(encoding='utf-8') if PAGE.exists() else ''
missing = []
n_checked = 0

MODELS = ['qwen2.5-3b', 'qwen2.5-1.5b']
LABEL = {'qwen2.5-3b': 'Qwen2.5-3B-Instruct', 'qwen2.5-1.5b': 'Qwen2.5-1.5B-Instruct'}
SIZES = (1, 2, 4, 8)
RUNS = 30
TIMING_REPS = 30
ACC_MODELS = MODELS
NQ = 40
K = 5
# architecture (config.json at the pinned revisions)
ARCH = {
    'qwen2.5-3b': dict(d=2048, ff=11008, layers=36, heads=16, kv=2, vocab=151936, tied=True),
    'qwen2.5-1.5b': dict(d=1536, ff=8960, layers=28, heads=12, kv=2, vocab=151936, tied=True),
}


def half_up(x, places):
    x = Fr(x) if not isinstance(x, float) else Fr(repr(x))
    q = Fr(10) ** places
    v = x * q
    neg = v < 0
    v = abs(v)
    r = int(v)
    if v - r >= Fr(1, 2):
        r += 1
    s = str(r).rjust(places + 1, '0')
    out = (s[:-places] + '.' + s[-places:]) if places else s
    return ('-' if neg and r else '') + out


def fmt(x, places=0, commas=True):
    s = half_up(x, places)
    if commas:
        head, _, tail = s.partition('.')
        sign = '-' if head.startswith('-') else ''
        head = head.lstrip('-')
        if len(head) > 3:  # thousands separated by commas, as on the rest of the library
            head = f'{int(head):,}'
        s = sign + head + ('.' + tail if tail else '')
    return s


def show(label, x, places=0, commas=True, on_page=True):
    """Print a value as the page shows it and check that the page shows that string."""
    global n_checked
    s = fmt(x, places, commas)
    print(f'  {label}: {s}')
    if on_page:
        n_checked += 1
        if s not in page and s.replace(',', '{,}') not in page:  # in math, commas are written {,}
            missing.append((label, s))
    return s


def has(s):
    global n_checked
    n_checked += 1
    if s not in page:
        missing.append(('text', s))


def read(name):
    p = DATA / name
    if not p.exists():
        return []
    with gzip.open(p, 'rt', encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def med_iqr(xs):
    a = np.asarray(xs, dtype=float)
    return float(np.median(a)), float(np.percentile(a, 25)), float(np.percentile(a, 75))


def q_exact(xs, q):
    """numpy's linear percentile, in exact fractions (xs are fractions such as k/40)."""
    a = sorted(Fr(x) for x in xs)
    h = (len(a) - 1) * Fr(q)
    lo = int(h)
    return a[lo] + (h - lo) * (a[min(lo + 1, len(a) - 1)] - a[lo])


def pct(x, places=1):
    return fmt(100 * Fr(x), places)


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p-value: twice the binomial(b + c, 1/2) tail at min(b, c), capped at 1."""
    n, k = b + c, min(b, c)
    return min(Fr(1), 2 * Fr(sum(math.comb(n, i) for i in range(k + 1)), 2 ** n))


# =============================================================== 1. published tables

def published():
    print('\n== Published results')
    # Xu et al. (2024), Table 2, average over seven datasets (rows read in the order of the table)
    xu = {('GPT-43B', '4k'): 26.44, ('GPT-43B', '4k+ret'): 29.32, ('GPT-43B', '16k'): 29.45,
          ('GPT-43B', '16k+ret'): 29.65,
          ('Llama2-70B', '4k'): 31.61, ('Llama2-70B', '4k+ret'): 36.02, ('Llama2-70B', '16k'): 36.78,
          ('Llama2-70B', '16k+ret'): 37.23, ('Llama2-70B', '32k'): 37.36, ('Llama2-70B', '32k+ret'): 39.60,
          ('Llama2-7B', '4k'): 22.65, ('Llama2-7B', '4k+ret'): 26.04, ('Llama2-7B', '32k'): 28.20,
          ('Llama2-7B', '32k+ret'): 27.63}
    # the per-dataset rows of Llama2-70B (QM, QASP, NQA, QLTY, MSQ, HQA, MFQA) average to the Avg. column
    rows = {'4k+ret': [17.41, 28.74, 23.41, 70.15, 21.39, 42.06, 48.96],
            '16k': [16.72, 30.92, 22.32, 76.10, 18.78, 43.97, 48.63],
            '32k': [15.37, 31.88, 23.59, 73.80, 19.07, 49.49, 48.35],
            '32k+ret': [18.34, 31.27, 24.53, 69.55, 26.72, 53.89, 52.91]}
    for k, v in rows.items():
        assert abs(sum(v) / 7 - xu[('Llama2-70B', k)]) < 0.006, k
    print('  Xu Table 2 averages recompute from rows')
    # Li et al. (2024), Table 1 (Contriever, k = 5): Avg, then the nine datasets
    li = {
        'Gemini-1.5-Pro': {
            'LC': [49.70, 32.76, 47.83, 52.33, 61.85, 62.96, 40.22, 20.73, 43.08, 85.57],
            'RAG': [37.33, 22.54, 44.68, 49.53, 48.36, 54.24, 26.56, 19.51, 19.46, 51.09],
            'SR': [46.41, 28.32, 45.23, 51.47, 55.18, 62.68, 40.66, 19.77, 37.51, 76.86],
            'ans': [76.78, 73.00, 85.00, 96.67, 84.50, 81.00, 58.50, 93.50, 56.41, 62.45],
            'tok': [38.39, 23.07, 49.93, 36.88, 32.97, 53.49, 56.14, 17.96, 42.25, 32.84]},
        'GPT-4O': {
            'LC': [48.67, 32.78, 44.54, 55.28, 62.42, 70.69, 41.65, 21.92, 32.36, 76.42],
            'RAG': [32.60, 18.05, 46.02, 50.74, 36.86, 50.21, 16.09, 19.97, 14.43, 41.05],
            'SR': [48.89, 31.36, 47.99, 53.17, 62.14, 70.14, 41.69, 21.31, 34.95, 77.29],
            'ans': [57.36, 44.00, 67.50, 94.00, 52.50, 62.00, 30.00, 92.00, 27.07, 47.16],
            'tok': [61.40, 66.40, 72.25, 39.65, 65.79, 77.05, 85.00, 20.26, 73.01, 53.21]},
        'GPT-3.5-Turbo': {
            'LC': [32.07, 23.34, 42.96, 49.19, 45.33, 41.04, 17.92, 19.61, 14.73, 34.50],
            'RAG': [30.33, 18.22, 38.15, 49.21, 37.84, 35.16, 16.41, 18.94, 15.39, 43.67],
            'SR': [35.32, 24.06, 38.65, 52.07, 47.28, 44.62, 34.44, 19.88, 22.03, 44.54],
            'ans': [74.10, 71.50, 80.00, 91.33, 68.50, 69.00, 47.00, 93.50, 50.43, 95.63],
            'tok': [38.85, 20.56, 55.08, 35.29, 48.70, 65.91, 65.08, 16.40, 38.17, 4.50]},
    }
    for m, d in li.items():
        for k, v in d.items():
            if (m, k) == ('GPT-3.5-Turbo', 'SR'):
                # the one row whose printed average (35.32) is not the mean of its nine entries (36.40)
                assert abs(sum(v[1:]) / 9 - 36.40) < 0.005
                show('Li GPT-3.5 SR row mean', Fr(sum(Fr(str(x)) for x in v[1:]), 9), 2)
                continue
            assert abs(sum(v[1:]) / 9 - v[0]) < 0.006, (m, k, sum(v[1:]) / 9, v[0])
    print('  Li Table 1 averages recompute from rows, except GPT-3.5-Turbo Self-Route')
    out = {}
    for m, d in li.items():
        gap = d['LC'][0] - d['RAG'][0]
        sr_lc = d['SR'][0] - d['LC'][0]
        r = d['tok'][0] - (100 - d['ans'][0])
        out[m] = (gap, sr_lc, r)
        print(f'  {m}: LC - RAG {gap:.2f}; SR - LC {sr_lc:.2f}; implied route share of LC tokens {r:.2f}%')
    show('Li Gemini LC - RAG', Fr('49.70') - Fr('37.33'), 2)
    show('Li GPT-4O LC - RAG', Fr('48.67') - Fr('32.60'), 2)
    show('Li GPT-3.5 LC - RAG', Fr('32.07') - Fr('30.33'), 2)
    show('Li Gemini SR - LC (fall)', Fr('49.70') - Fr('46.41'), 2)
    show('Li GPT-4O SR - LC', Fr('48.89') - Fr('48.67'), 2)
    show('Li GPT-3.5 SR - LC', Fr('35.32') - Fr('32.07'), 2)
    show('Li GPT-3.5 SR - LC from the rows', Fr('36.40') - Fr('32.07'), 2)
    return li


# =============================================================== 2. compute model

def params(a):
    d, ff, L, h, kv = a['d'], a['ff'], a['layers'], a['heads'], a['kv']
    dh = d // h
    per_layer = (d * d + d) + 2 * (d * kv * dh + kv * dh) + d * d + 3 * d * ff + 2 * d
    non_emb = L * per_layer + d
    emb = a['vocab'] * d
    total = non_emb + emb * (1 if a['tied'] else 2)
    return non_emb, total, dh


def compute_model():
    print('\n== Compute model')
    res = {}
    for m in MODELS:
        a = ARCH[m]
        P, total, dh = params(a)
        d_attn = a['heads'] * dh
        n_star = P / (a['layers'] * d_attn)
        kv_bytes = 2 * a['layers'] * a['kv'] * dh * 2  # keys and values, bf16
        res[m] = dict(P=P, total=total, d_attn=d_attn, n_star=n_star, kv_bytes=kv_bytes, layers=a['layers'])
        print(f'  {m}: non-embedding P = {P:,}; total {total:,}; n_layer d_attn = {a["layers"] * d_attn:,}; '
              f'n* = {n_star:,.0f}; KV bytes per token {kv_bytes:,}')
    r = res['qwen2.5-3b']
    show('3B non-embedding parameters (billions)', Fr(r['P'], 10 ** 9), 2)
    show('3B n_layer d_attn', 36 * 2048)
    show('3B crossover n*', Fr(r['P'], 36 * 2048))
    show('3B KV bytes per token', r['kv_bytes'])
    show('1.5B crossover n*', Fr(res['qwen2.5-1.5b']['P'], 28 * 1536))
    return res


def F_prefill(P, layers, d_attn, n):
    return 2 * P * n + 2 * layers * d_attn * n * (n + 1)


# =============================================================== 3. accuracy experiment

def accuracy():
    print('\n== Accuracy experiment')
    out = {}
    for m in ACC_MODELS:
        runs = read(f'runs-{m}.jsonl.gz')
        perq = {r['qid']: r for r in read(f'perq-{m}.jsonl.gz')}
        if not runs:
            print(f'  {m}: no runs yet')
            continue
        got = sorted({r['run'] for r in runs})
        print(f'  {m}: {len(got)} runs, {len(runs)} records')
        by = {}
        for r in runs:
            by.setdefault((r['run'], r['m']), []).append(r)
        for key, rs in by.items():
            assert len(rs) == NQ, (key, len(rs))
        res = {}
        for size in SIZES:
            per = {c: [] for c in ('closed', 'oracle', 'lc', 'bm25', 'dense', 'sr', 'route_ans_share',
                                   'bm25_hit', 'dense_hit', 'tok_lc', 'tok_bm25', 'tok_sr', 'n_pass', 'agree',
                                   'union', 'sr_identity', 'dense_minus_lc', 'sr_minus_lc')}
            for run in got:
                rs = by.get((run, size))
                if not rs:
                    continue
                n = len(rs)
                lc = [r['lc_ok'] for r in rs]
                sr = [(r['lc_ok'] if r['route_declined'] else r['route_ok']) for r in rs]
                per['closed'].append(sum(perq[r['qid']]['closed_ok'] for r in rs) / n)
                per['oracle'].append(sum(perq[r['qid']]['oracle_ok'] for r in rs) / n)
                per['lc'].append(sum(lc) / n)
                per['bm25'].append(sum(r['bm25_ok'] for r in rs) / n)
                per['dense'].append(sum(r['dense_ok'] for r in rs) / n)
                per['sr'].append(sum(sr) / n)
                alpha = sum(not r['route_declined'] for r in rs) / n
                per['route_ans_share'].append(alpha)
                per['bm25_hit'].append(sum(r['bm25_hit'] for r in rs) / n)
                per['dense_hit'].append(sum(r['dense_hit'] for r in rs) / n)
                per['tok_lc'].append(float(np.mean([r['lc_prefix_tokens'] + r['lc_suffix_tokens'] for r in rs])))
                per['tok_bm25'].append(float(np.mean([r['bm25_tokens'] for r in rs])))
                per['tok_sr'].append(float(np.mean([r['route_tokens'] + (r['lc_prefix_tokens'] + r['lc_suffix_tokens']
                                                     if r['route_declined'] else 0) for r in rs])))
                per['n_pass'].append(float(np.mean([r['n_passages'] for r in rs])))
                per['union'].append(sum(1 for r in rs if r['lc_ok'] or r['dense_ok']) / n)
                per['dense_minus_lc'].append((sum(r['dense_ok'] for r in rs) - sum(lc)) / n)
                per['sr_minus_lc'].append((sum(sr) - sum(lc)) / n)
                # Proposition (routing identity), exactly in fractions
                A = [r for r in rs if not r['route_declined']]
                lhs = Fr(sum(sr), n) - Fr(sum(lc), n)
                rhs = Fr(len(A), n) * ((Fr(sum(r['route_ok'] for r in A), len(A)) - Fr(sum(r['lc_ok'] for r in A), len(A)))
                                       if A else 0)
                assert lhs == rhs
                per['sr_identity'].append(1)
            res[size] = per
        out[m] = res
        print(f'  {"m":>2} {"pass":>5} {"tokLC":>7} {"tokRAG":>6} | ' + ' '.join(f'{c:>13}' for c in
              ('closed', 'oracle', 'lc', 'bm25', 'dense', 'sr', 'alpha', 'R_bm25', 'R_dense')))
        for size in SIZES:
            per = res[size]
            if not per['lc']:
                continue
            cells = []
            for c in ('closed', 'oracle', 'lc', 'bm25', 'dense', 'sr', 'route_ans_share', 'bm25_hit', 'dense_hit'):
                md, lo, hi = med_iqr(per[c])
                cells.append(f'{md:.3f}[{lo:.2f},{hi:.2f}]')
            print(f'  {size:>2} {np.median(per["n_pass"]):5.0f} {np.median(per["tok_lc"]):7.0f} '
                  f'{np.median(per["tok_bm25"]):6.0f} | ' + ' '.join(f'{c:>13}' for c in cells))
        # pooled over runs: LC accuracy by where the answering passage sat, in thirds of the collection
        print('  pooled LC accuracy by position of the answering passage (thirds), and by retrieval outcome')
        for size in SIZES:
            rs = [r for r in runs if r['m'] == size]
            if not rs:
                continue
            thirds = [[], [], []]
            for r in rs:
                thirds[min(2, 3 * r['gold_pos'] // r['n_passages'])].append(r['lc_ok'])
            hit = [r['lc_ok'] for r in rs if r['dense_hit']]
            miss = [r['lc_ok'] for r in rs if not r['dense_hit']]
            dhit = [r['dense_ok'] for r in rs if r['dense_hit']]
            dmiss = [r['dense_ok'] for r in rs if not r['dense_hit']]
            res[size]['pooled'] = dict(n=len(rs), thirds=[(sum(t), len(t)) for t in thirds],
                                       lc_hit=(sum(hit), len(hit)), lc_miss=(sum(miss), len(miss)),
                                       dense_hit=(sum(dhit), len(dhit)), dense_miss=(sum(dmiss), len(dmiss)),
                                       lc=(sum(r['lc_ok'] for r in rs), len(rs)),
                                       dense=(sum(r['dense_ok'] for r in rs), len(rs)))
            print(f'   m={size}: n={len(rs)} thirds ' + ' '.join(f'{a}/{b}={a / b:.3f}' for a, b in
                  res[size]['pooled']['thirds']) + f'; LC|dense hit {sum(hit)}/{len(hit)}, LC|miss {sum(miss)}/'
                  f'{len(miss)}; dense|hit {sum(dhit)}/{len(dhit)}, dense|miss {sum(dmiss)}/{len(dmiss)}')
        for size in SIZES:
            if res[size]['lc']:
                for c in ('dense_minus_lc', 'sr_minus_lc', 'union'):
                    md, lo, hi = med_iqr(res[size][c])
                    print(f'   m={size} {c}: {md:.3f} [{lo:.3f}, {hi:.3f}]')
    return out


def run_page(acc):
    """The run's numbers as the page states them (Qwen2.5-3B-Instruct; 1.5B when present)."""
    print('\n== Run, as on the page')
    for m in ACC_MODELS:
        runs = read(f'runs-{m}.jsonl.gz')
        if not runs:
            continue
        perq = {r['qid']: r for r in read(f'perq-{m}.jsonl.gz')}
        got = sorted({r['run'] for r in runs})
        assert got == list(range(RUNS)), (m, len(got))
        key = 'M3' if m == 'qwen2.5-3b' else 'M15'
        # per-run fractions, exactly
        def per_run(size, f):
            out = []
            for run in got:
                rs = [r for r in runs if r['run'] == run and r['m'] == size]
                out.append(Fr(sum(1 for r in rs if f(r)), len(rs)))
            return out
        cols = [('lc', lambda r: r['lc_ok']), ('bm25', lambda r: r['bm25_ok']), ('dense', lambda r: r['dense_ok']),
                ('sr', lambda r: r['route_ok'] if not r['route_declined'] else r['lc_ok']),
                ('rb', lambda r: r['bm25_hit']), ('rd', lambda r: r['dense_hit'])]
        for size in SIZES:
            rs = [r for r in runs if r['m'] == size]
            tok_lc = int(np.median([r['lc_prefix_tokens'] + r['lc_suffix_tokens'] for r in rs]))
            tok_rag = int(np.median([r['dense_tokens'] for r in rs]))
            cells = []
            for c, f in cols:
                xs = per_run(size, f)
                cells.append(f'{pct(q_exact(xs, Fr(1, 2)))} ({pct(q_exact(xs, Fr(1, 4)))}–{pct(q_exact(xs, Fr(3, 4)))})')
            row = f'| {20 * size} | {fmt(tok_lc)} | {fmt(tok_rag)} | ' + ' | '.join(cells) + ' |'
            print('  ' + row)
            has(row)
        if key == 'M3':
            med_tok = {size: int(np.median([r['lc_prefix_tokens'] + r['lc_suffix_tokens'] for r in runs
                                            if r['m'] == size])) for size in SIZES}
            t20, t160 = med_tok[1], med_tok[8]
            rag = int(np.median([r['dense_tokens'] for r in runs if r['m'] == 8]))
            show('LC tokens at 160 passages (median)', t160)
            show('RAG tokens (median)', rag)
            show('ratio LC/RAG at 160', Fr(t160, rag), 1)
            ell = Fr(t160 - t20, 140)
            n0 = t20 - 20 * ell
            show('tokens per passage, from the 20 and 160 medians', ell, 1)
            show('n0 implied', n0)
            show('predicted RAG tokens n0 + 5 ell', n0 + 5 * ell)
            P3 = COMPUTE['qwen2.5-3b']['P']
            la3 = COMPUTE['qwen2.5-3b']['layers'] * COMPUTE['qwen2.5-3b']['d_attn']
            nstar = Fr(P3, la3)
            show('attention share of prefill at 160 passages (percent)', 100 * Fr(t160) / (nstar + t160), 1)
            show('KV cache of 160 passages (GB)', Fr(t160 * 36864, 10 ** 9), 2)
        if key == 'M3':
            # Proposition 1 on the run's prompts, Sonnet 5.5 multipliers (write 1.25x, read 0.05x)
            m_rag = int(np.median([r['dense_tokens'] - r['lc_suffix_tokens'] for r in runs]))
            show('m_RAG (instructions and five passages, median)', m_rag)
            show('limit m_RAG / rho at 0.05', 20 * m_rag)
            show('limit m_RAG / rho at 0.1', 10 * m_rag)
            show('Q = 5 at 20 passages', break_even(m_rag, 5, Fr(5, 4), Fr(1, 20)))
            show('break-even Q = 1', break_even(m_rag, 1, Fr(5, 4), Fr(1, 20)))
            show('break-even Q = 10', break_even(m_rag, 10, Fr(5, 4), Fr(1, 20)))
            for size in SIZES:
                m_lc = int(np.median([r['lc_prefix_tokens'] for r in runs if r['m'] == size]))
                qmin = next((Q for Q in range(1, 100000) if m_lc <= break_even(m_rag, Q, Fr(5, 4), Fr(1, 20))), None)
                q10 = next((Q for Q in range(1, 100000) if m_lc <= break_even(m_rag, Q, Fr(5, 4), Fr(1, 10))), None)
                if size == 4:
                    show('smallest Q at 80 passages, rho 0.05', qmin)
                print(f'    {20 * size} passages: m_LC = {m_lc}; smallest Q at 0.05: {qmin}; at 0.1: {q10}')
                if size in (1, 8):
                    show(f'm_LC at {20 * size} passages', m_lc)
                    if qmin:
                        show(f'smallest Q at {20 * size} passages, rho 0.05', qmin)
                    else:
                        assert m_lc > 20 * m_rag
                        print('      never at rho 0.05')
                    if q10:
                        show(f'smallest Q at {20 * size} passages, rho 0.1', q10)
                    else:
                        print('      never at rho 0.1')
        cb = per_run(1, lambda r: perq[r['qid']]['closed_ok'])
        orc = per_run(1, lambda r: perq[r['qid']]['oracle_ok'])
        show(f'{key} closed-book median (percent)', 100 * q_exact(cb, Fr(1, 2)), 1)
        show(f'{key} oracle median (percent)', 100 * q_exact(orc, Fr(1, 2)), 1)
        # pooled over the 1,200 question instances of each size
        for size in SIZES:
            rs = [r for r in runs if r['m'] == size]
            n = len(rs)
            assert n == RUNS * NQ
            hit = [r for r in rs if r['dense_hit']]
            miss = [r for r in rs if not r['dense_hit']]
            dec = [r for r in rs if r['route_declined']]
            A = [r for r in rs if not r['route_declined']]
            thirds = [[], [], []]
            for r in rs:
                thirds[min(2, 3 * r['gold_pos'] // r['n_passages'])].append(r['lc_ok'])
            P = dict(n=n, lc=sum(r['lc_ok'] for r in rs), dense=sum(r['dense_ok'] for r in rs),
                     sr=sum(r['route_ok'] if not r['route_declined'] else r['lc_ok'] for r in rs),
                     hit=len(hit), a1=sum(r['dense_ok'] for r in hit), a0=sum(r['dense_ok'] for r in miss),
                     lc_hit=sum(r['lc_ok'] for r in hit), lc_miss=sum(r['lc_ok'] for r in miss),
                     dec=len(dec), lc_dec=sum(r['lc_ok'] for r in dec), dense_dec=sum(r['dense_ok'] for r in dec),
                     route_A=sum(r['route_ok'] for r in A), dense_A=sum(r['dense_ok'] for r in A),
                     lc_A=sum(r['lc_ok'] for r in A), nA=len(A), hit_dec=sum(r['dense_hit'] for r in dec),
                     thirds=[(sum(t), len(t)) for t in thirds],
                     tok_sr=float(np.mean([r['route_tokens'] + (r['lc_prefix_tokens'] + r['lc_suffix_tokens'] if
                                                                r['route_declined'] else 0) for r in rs])),
                     tok_lc=float(np.mean([r['lc_prefix_tokens'] + r['lc_suffix_tokens'] for r in rs])),
                     tok_route=float(np.mean([r['route_tokens'] for r in rs])))
            # decomposition (Proposition 1 of assembling-the-context), exactly on the pooled counts
            assert Fr(P['dense'], n) == Fr(P['hit'], n) * Fr(P['a1'], P['hit']) + Fr(n - P['hit'], n) * Fr(P['a0'], n - P['hit'])
            # routing identity on the pooled counts
            assert Fr(P['sr'] - P['lc'], n) == Fr(P['nA'], n) * (Fr(P['route_A'], P['nA']) - Fr(P['lc_A'], P['nA']))
            print(f'  m={size}: ' + ', '.join(f'{k}={v}' for k, v in P.items()))
            acc[m][size]['P'] = P
            if size in (1, 8):
                sfx = f'{key} m={size}'
                show(f'{sfx} pooled LC (percent)', 100 * Fr(P['lc'], n), 1)
                show(f'{sfx} LC on dense hits (percent)', 100 * Fr(P['lc_hit'], P['hit']), 1)
                show(f'{sfx} LC on dense misses (percent)', 100 * Fr(P['lc_miss'], n - P['hit']), 1)
                show(f'{sfx} LC last third (percent)', 100 * Fr(*P['thirds'][2]), 1)
                show(f'{sfx} LC first third (percent)', 100 * Fr(*P['thirds'][0]), 1)
                show(f'{sfx} LC middle third (percent)', 100 * Fr(*P['thirds'][1]), 1)
                show(f'{sfx} pooled SR (percent)', 100 * Fr(P['sr'], n), 1)
                show(f'{sfx} LC on declined', P['lc_dec'])
                show(f'{sfx} SR token share of LC (percent)', 100 * Fr(repr(P['tok_sr'])) / Fr(repr(P['tok_lc'])), 1)
        P1, P8 = acc[m][1]['P'], acc[m][8]['P']
        n = P1['n']
        show(f'{key} pooled dense (percent)', 100 * Fr(P1['dense'], n), 1)
        assert all(acc[m][s]['P']['dense'] == P1['dense'] and acc[m][s]['P']['hit'] == P1['hit'] for s in SIZES)
        show(f'{key} pooled R dense (percent)', 100 * Fr(P1['hit'], n), 1)
        show(f'{key} a1 (percent)', 100 * Fr(P1['a1'], P1['hit']), 1)
        show(f'{key} a0 (percent)', 100 * Fr(P1['a0'], n - P1['hit']), 1)
        show(f'{key} declined', P1['dec'])
        assert all(acc[m][s]['P']['dec'] == P1['dec'] for s in SIZES)
        show(f'{key} dense on declined', P1['dense_dec'])
        show(f'{key} declined with gold retrieved', P1['hit_dec'])
        show(f'{key} route step correct on answered', P1['route_A'])
        show(f'{key} dense correct on answered', P1['dense_A'])
        show(f'{key} answered', P1['nA'])
        # paired comparisons over the same 1,200 question instances (exact McNemar)
        by = {(r['run'], r['qid'], r['m']): r for r in runs}
        keys = sorted({(r['run'], r['qid']) for r in runs})
        b = sum(1 for k in keys if by[k + (1,)]['lc_ok'] and not by[k + (8,)]['lc_ok'])
        c = sum(1 for k in keys if not by[k + (1,)]['lc_ok'] and by[k + (8,)]['lc_ok'])
        p = mcnemar_exact(b, c)
        print(f'  LC 20 vs 160 passages: discordant {b} / {c}, exact McNemar p = {float(p):.2e}')
        show(f'{key} LC 20 not 160', b)
        show(f'{key} LC 160 not 20', c)
        assert p < Fr(1, 10 ** 10)
        for size in (1, 8):
            b = sum(1 for k in keys if by[k + (size,)]['dense_ok'] and not by[k + (size,)]['lc_ok'])
            c = sum(1 for k in keys if not by[k + (size,)]['dense_ok'] and by[k + (size,)]['lc_ok'])
            p = mcnemar_exact(b, c)
            print(f'  dense vs LC at m={size}: {b} / {c}, p = {float(p):.2e}')
            show(f'{key} m={size} dense not LC', b)
            show(f'{key} m={size} LC not dense', c)
            assert p < Fr(1, 10 ** 4)
        # run-level sign tests (the 1,200 instances are not independent: questions repeat across runs and share collections)
        def sign_test(f):
            w = t = l = 0
            for run in got:
                d = f(run)
                w += d > 0
                t += d == 0
                l += d < 0
            return w, t, l, mcnemar_exact(w, l)
        def acc_run(run, size, key):
            rs = [r for r in runs if r['run'] == run and r['m'] == size]
            return sum(r[key] for r in rs)
        w, t, l, p = sign_test(lambda run: acc_run(run, 1, 'lc_ok') - acc_run(run, 8, 'lc_ok'))
        print(f'  runs where LC at 20 beat LC at 160: {w}, ties {t}, the other way {l}; sign test p = {float(p):.2e}')
        show(f'{key} sign test LC 20 > 160 runs', w)
        show(f'{key} sign test LC ties', t)
        show(f'{key} sign test LC losses', l)
        show(f'{key} sign test LC p (units of 1e-5)', p * 10 ** 5, 1)
        for size in (1, 8):
            w, t, l, p = sign_test(lambda run: acc_run(run, size, 'dense_ok') - acc_run(run, size, 'lc_ok'))
            print(f'  runs where dense beat LC at m={size}: {w}, ties {t}, the other way {l}; p = {float(p):.2e}')
            show(f'{key} m={size} sign dense > LC', w)
            show(f'{key} m={size} sign ties', t)
            show(f'{key} m={size} sign losses', l)
        nq = len({r['qid'] for r in runs})
        show(f'{key} distinct questions', nq)
        # closed-book accuracy on the instances the dense retriever found and missed (like for like with a0, a1)
        rs1 = [r for r in runs if r['m'] == 1]
        hit = [r for r in rs1 if r['dense_hit']]
        miss = [r for r in rs1 if not r['dense_hit']]
        show(f'{key} closed-book on dense misses (percent)', 100 * Fr(sum(perq[r['qid']]['closed_ok'] for r in miss), len(miss)), 1)
        show(f'{key} closed-book on dense hits (percent)', 100 * Fr(sum(perq[r['qid']]['closed_ok'] for r in hit), len(hit)), 1)
        show(f'{key} dense misses', len(miss))
        # Self-Route route-step correct on answered, at each size
        ra = sorted({acc[m][s_]['P']['route_A'] for s_ in SIZES})
        print(f'  route step correct on answered, across sizes: {ra}')
        assert ra == [577, 578]
        # retrieved sets do not change with the collection for dense; they do for BM25
        same_d = sum(1 for k in keys if by[k + (8,)]['dense_ids'] == by[k + (1,)]['dense_ids'])
        same_b = sum(1 for k in keys if by[k + (8,)]['bm25_ids'] == by[k + (1,)]['bm25_ids'])
        print(f'  identical top 5 at 20 and 160 passages: dense {same_d}, BM25 {same_b} of {len(keys)}')
        show(f'{key} dense identical top 5', same_d)
        assert all(acc[m][s_]['P']['dense'] == acc[m][1]['P']['dense'] for s_ in SIZES)
        show(f'{key} BM25 identical top 5', same_b)
        # Problem 3: Self-Route at 160 passages by Proposition 2
        P = acc[m][8]['P']
        n = P['n']
        assert (P['nA'], P['route_A'], P['lc_A'], P['lc']) == (1100, 578, 378, 407)
        diff = Fr(P['nA'], n) * (Fr(P['route_A'], P['nA']) - Fr(P['lc_A'], P['nA']))
        show(f'{key} P3 SR - LC (points)', 100 * diff, 1)
        assert Fr(P['lc'], n) + diff == Fr(P['sr'], n)
        show(f'{key} P3 SR (percent)', 100 * Fr(P['sr'], n), 1)
        show(f'{key} P3 mean route tokens', P['tok_route'])
        show(f'{key} P3 mean LC tokens', P['tok_lc'])
        share = Fr(repr(P['tok_route'])) / Fr(repr(P['tok_lc'])) + Fr(n - P['nA'], n)
        show(f'{key} P3 token share (percent)', 100 * share, 1)
        # equal up to the declined questions' LC lengths differing from the mean
        print(f'    identity share {float(share):.5f}, measured {P["tok_sr"] / P["tok_lc"]:.5f}')
        assert abs(share - Fr(repr(P['tok_sr'])) / Fr(repr(P['tok_lc']))) < Fr(1, 1000)
        rs8 = [r for r in runs if r['m'] == 8]
        union = sum(1 for r in rs8 if r['route_ok'] or r['lc_ok'])
        show(f'{key} P3 union', union)
        show(f'{key} P3 union (percent)', 100 * Fr(union, n), 1)
        show(f'{key} P3 ceiling gain over SR (points)', 100 * Fr(union - P['sr'], n), 1)


# =============================================================== 4. timing experiment

def timing(cm):
    print('\n== Timing experiment')
    out = {}
    for m in MODELS:
        rows = read(f'timing-{m}.jsonl.gz')
        if not rows:
            print(f'  {m}: no timing yet')
            continue
        ns = sorted({r['n'] for r in rows})
        med = {}
        for n in ns:
            rs = [r for r in rows if r['n'] == n]
            med[n] = {k: med_iqr([r[k] for r in rs]) for k in ('prefill_s', 'suffix_s', 'decode_s_per_token')}
            med[n]['peak'] = max(r['peak_bytes'] for r in rs)
            med[n]['reps'] = len(rs)
        x = np.array(ns, dtype=float)
        y = np.array([med[n]['prefill_s'][0] for n in ns])
        A = np.stack([np.ones_like(x), x, x * x], axis=1)
        coef, *_ = np.linalg.lstsq(A, y, rcond=None)
        a0, b, c = coef
        c_m = cm[m]
        flop_ratio = c_m['layers'] * c_m['d_attn'] / c_m['P']
        print(f'  {m}: fit prefill = {a0:.4f} + {b:.3e} n + {c:.3e} n^2; c/b = {c / b:.3e} '
              f'(FLOP model {flop_ratio:.3e}); measured crossover b/c = {b / c:,.0f}')
        for n in ns:
            p, s, d = med[n]['prefill_s'], med[n]['suffix_s'], med[n]['decode_s_per_token']
            print(f'    n={n:>6}: prefill {p[0]:.4f} [{p[1]:.4f}, {p[2]:.4f}]  suffix {s[0] * 1e3:.1f} ms  '
                  f'decode {d[0] * 1e3:.2f} ms/token  peak {med[n]["peak"] / 2**30:.2f} GiB  reps {med[n]["reps"]}')
        out[m] = dict(ns=ns, med=med, coef=coef, flop_ratio=flop_ratio)
        # bootstrap over repetitions: resample whole repetitions, recompute the medians and the fit
        reps = sorted({r['rep'] for r in rows})
        by_rep = {rep: {r['n']: r['prefill_s'] for r in rows if r['rep'] == rep} for rep in reps}
        rng = np.random.default_rng(20261217)
        ratios = []
        for _ in range(2000):
            pick = rng.choice(reps, size=len(reps), replace=True)
            yb = np.array([np.median([by_rep[rep][n] for rep in pick]) for n in ns])
            cb_, *_ = np.linalg.lstsq(A, yb, rcond=None)
            ratios.append((cb_[2] / cb_[1]) / flop_ratio)
        lo95, hi95 = np.percentile(ratios, [2.5, 97.5])
        print(f'    bootstrap (2,000 resamples of repetitions) of measured c/b over FLOP c/b: 95% interval {lo95:.3f} to {hi95:.3f}')
        if len(rows) == TIMING_REPS * len(ns):
            k_ = '3B' if m == 'qwen2.5-3b' else '1.5B'
            show(f'{k_} bootstrap low', Fr(repr(float(lo95))), 2)
            show(f'{k_} bootstrap high', Fr(repr(float(hi95))), 2)
        fitted = A @ coef
        rel = np.abs(fitted - y) / y
        big = x >= 2048
        print(f'    largest relative residual of the quadratic fit for n >= 2048: {rel[big].max():.4f}')
        if len(rows) < TIMING_REPS * len(ns):
            print(f'    (incomplete: {len(rows)} of {TIMING_REPS * len(ns)} rows)')
            continue
        key = '3B' if m == 'qwen2.5-3b' else '1.5B'
        assert rel[big].max() < 0.05
        show(f'{"3B" if m == "qwen2.5-3b" else "1.5B"} largest residual (percent)', Fr(repr(float(rel[big].max() * 100))), 1)
        show(f'{key} measured c/b over FLOP c/b', Fr(repr(float(c / b))) / Fr(c_m['layers'] * c_m['d_attn'], c_m['P']), 2)
        show(f'{key} measured crossover b/c', Fr(repr(float(b / c))))
        if key == '3B':
            show('3B prefill 4096 (s)', Fr(repr(med[4096]['prefill_s'][0])), 2)
            show('3B prefill 32000 (s)', Fr(repr(med[32000]['prefill_s'][0])), 1)
            show('3B prefill 24576 (s)', Fr(repr(med[24576]['prefill_s'][0])), 1)
            show('3B question after 512 cached (ms)', Fr(repr(med[512]['suffix_s'][0])) * 1000)
            show('3B question after 24576 cached (ms)', Fr(repr(med[24576]['suffix_s'][0])) * 1000)
            show('3B question after 32000 cached (ms)', Fr(repr(med[32000]['suffix_s'][0])) * 1000)
            show('3B decode at 512 (ms)', Fr(repr(med[512]['decode_s_per_token'][0])) * 1000)
            show('3B decode at 8192 (ms)', Fr(repr(med[8192]['decode_s_per_token'][0])) * 1000)
            show('3B decode at 24576 (ms)', Fr(repr(med[24576]['decode_s_per_token'][0])) * 1000)
            show('3B decode at 32000 (ms)', Fr(repr(med[32000]['decode_s_per_token'][0])) * 1000)
            slope = (med[32000]['decode_s_per_token'][0] - med[12288]['decode_s_per_token'][0]) / (32000 - 12288)
            show('3B decode slope (microseconds per cached token)', Fr(repr(slope * 1e6)), 1)
            save = 1 - med[24576]['suffix_s'][0] / med[24576]['prefill_s'][0]
            show('3B share of prefill saved by the cache at 24576 (percent)', Fr(repr(save * 100)), 1)
            show('3B effective weight throughput (TFLOP/s)', Fr(2 * c_m['P']) / Fr(repr(float(b))) / 10 ** 12, 1)
            # Problem 4: GPU time per question, 16-token answers, Q questions per prefill of 24,576 cached tokens
            t_pre, t_q = med[24576]['prefill_s'][0], med[24576]['suffix_s'][0]
            d_long, d_short = med[24576]['decode_s_per_token'][0], med[512]['decode_s_per_token'][0]
            t_rag_pre = float(a0 + b * 806 + c * 806 ** 2)
            lc_inf = t_q + 16 * d_long
            rag = t_rag_pre + 16 * d_short
            print(f'    P4: per question LC = {t_pre:.3f}/Q + {lc_inf:.3f} s; RAG = {rag:.3f} s')
            show('P4 RAG prefill at 806 tokens (s)', Fr(repr(t_rag_pre)), 2)
            show('P4 LC floor per question (s)', Fr(repr(lc_inf)), 2)
            show('P4 RAG per question (s)', Fr(repr(rag)), 2)
            show('P4 16 tokens at 24576 (s)', Fr(repr(16 * d_long)), 2)
            show('P4 16 tokens at 512 (s)', Fr(repr(16 * d_short)), 2)
            assert lc_inf > rag
            # a fused grouped-query kernel would read the 2-head cache once per step: bytes per step grow by the
            # cache over the weights (bfloat16, all 3,085,938,688 parameters read once; tied embedding read as the head)
            w_bytes = 2 * COMPUTE['qwen2.5-3b']['total']
            kv = 24576 * 36864
            show('P4 cache over weights (percent)', Fr(kv * 100, w_bytes))
            show('P4 cache at 24576 (GB)', Fr(kv, 10 ** 9), 2)
            show('P4 decode at 512 (ms, one decimal)', Fr(repr(d_short * 1000)), 1)
            show('window minus 1.5B n*', 32768 - int(Fr(COMPUTE['qwen2.5-1.5b']['P'], 28 * 1536) + Fr(1, 2)))
            show('weights GB', Fr(w_bytes, 10 ** 9), 1)
            d_fused = d_short * (1 + kv / w_bytes)
            show('P4 fused decode estimate (ms)', Fr(repr(d_fused * 1000)))
            lc_fused = t_q + 16 * d_fused
            show('P4 fused LC floor (s)', Fr(repr(lc_fused)), 2)
            assert lc_fused > rag
            q_ratio = t_pre / (lc_fused - rag)
            print(f'    with the fused estimate, the long route stays {lc_fused - rag:.3f} s slower per question in the limit')
            show('P4 fused gap (s)', Fr(repr(lc_fused - rag)), 2)
            show('3B question after 8192 cached (ms)', Fr(repr(med[8192]['suffix_s'][0])) * 1000)
            show('3B measured attention share at 24466 (percent)', Fr(repr(float(c * 24466 / (b + c * 24466)))) * 100)
            show('3B linear part share at 32000 (percent)', Fr(repr(float(b * 32000 / (b * 32000 + c * 32000 ** 2)))) * 100)
    return out


# =============================================================== 5. cost model

def break_even(n_rag, Q, omega, rho):
    """Largest cached prefix (instruction plus collection) whose average input cost per query, over Q queries
    sharing one cache write, does not exceed retrieval's (n_rag input tokens of instruction and passages)."""
    return Fr(Q) * n_rag / (omega + (Q - 1) * rho)


def cost_model():
    print('\n== Cost model (prices: Anthropic pricing page, accessed 2026-12-16)')
    # multipliers: 5-minute write 1.25x, cache hit 0.05x (Opus 5.5, Sonnet 5.5) or 0.1x (most models)
    for rho in (Fr(1, 20), Fr(1, 10)):
        for Q in (1, 2, 10, 100, 10 ** 9):
            print(f'  rho={float(rho):.2f} Q={Q}: L*/n_rag = {float(break_even(1, Q, Fr(5, 4), rho)):.2f}')
    return None


# =============================================================== 6. worked problems (data-free parts)

def worked_problems_static():
    print('\n== Worked problems (no run data)')
    # Problem: a manual read by many questions, Sonnet 5.5 multipliers (write 1.25x, hit 0.05x)
    omega, rho = Fr(5, 4), Fr(1, 20)
    m_rag = 1500
    for m_lc in (60000, 25000):
        lim = m_rag / rho
        print(f'  manual {m_lc}: limit m_RAG/rho = {lim}')
    # 60,000 tokens: above m_RAG / rho = 30,000, so no Q makes the cache cheaper
    assert all(break_even(m_rag, Q, omega, rho) < 60000 for Q in range(1, 100000, 97))
    # 25,000 tokens: smallest Q with 25,000 <= Q * 1,500 / (1.25 + 0.05 (Q - 1))
    Qmin = next(Q for Q in range(1, 10000) if 25000 <= break_even(m_rag, Q, omega, rho))
    assert Qmin == 120
    show('manual: smallest Q', Qmin)
    show('manual: limit tokens', m_rag / rho)
    # the same at 0.1x (most models): limit 15,000, so the 25,000-token manual never pays
    assert m_rag / Fr(1, 10) == 15000
    # cost per question at Q = 120 equals retrieval's: check exactly (prices in units of c)
    Q = 120
    lc = (omega + (Q - 1) * rho) / Q * 25000
    assert lc == 1500
    # the one-hour cache (write 2x): smallest Q
    Q1h = next(Q for Q in range(1, 10000) if 25000 <= break_even(m_rag, Q, Fr(2), rho))
    assert Q1h == 195
    show('manual, one-hour cache: smallest Q', Q1h)
    # Problem: Xu et al.'s Llama2-70B at 32K: P about 70e9, 80 layers, d_attn 8,192 (Section 3.1)
    P, layers, d_attn = 70 * 10 ** 9, 80, 8192
    n_star = Fr(P, layers * d_attn)
    show('Llama2-70B n*', n_star)
    for n in (4096, 16384, 32768):
        share = Fr(n) / (n + n_star)  # attention share of F(n), dropping the +1
        print(f'    n={n}: attention share {float(share):.3f}')
    show('Llama2-70B attention share at 32K (percent)', 100 * Fr(32768) / (32768 + n_star))
    show('Llama2-70B attention share at 4K (percent)', 100 * Fr(4096) / (4096 + n_star), 1)
    # cost of 16K over 4K prefill for Llama2-70B, in the F(n) model (drop +1)
    ratio = Fr(2 * P * 16384 + 2 * layers * d_attn * 16384 ** 2, 2 * P * 4096 + 2 * layers * d_attn * 4096 ** 2)
    show('Llama2-70B F(16K)/F(4K)', ratio, 2)


# =============================================================== 6. paired tests added in review (appended output)

def paired_tests(tim):
    """Run-level sign tests with Holm's correction, instance counts, McNemar and chi-squared tests, and the fit at 512."""
    print('\n== Paired tests (added in review)')
    runs = read('runs-qwen2.5-3b.jsonl.gz')
    perq = {r['qid']: r for r in read('perq-qwen2.5-3b.jsonl.gz')}
    by = {(r['run'], r['qid'], r['m']): r for r in runs}
    keys = sorted({(r['run'], r['qid']) for r in runs})
    sr = lambda r: r['route_ok'] if not r['route_declined'] else r['lc_ok']

    def sign(f):
        """f(run) -> (score of the first condition, score of the second); wins, ties, losses, two-sided exact p"""
        w = t_ = l = 0
        for run in range(RUNS):
            a, b = f(run)
            w += a > b
            t_ += a == b
            l += a < b
        return w, t_, l, mcnemar_exact(w, l)

    def tot(run, size, f, sel=lambda r: True):
        return sum(f(r) for r in runs if r['run'] == run and r['m'] == size and sel(r))

    closed = lambda r: perq[r['qid']]['closed_ok']
    miss = lambda r: not r['dense_hit']
    fam = {
        'LC 20 > LC 160': sign(lambda run: (tot(run, 1, lambda r: r['lc_ok']), tot(run, 8, lambda r: r['lc_ok']))),
        'dense > LC at 20': sign(lambda run: (tot(run, 1, lambda r: r['dense_ok']), tot(run, 1, lambda r: r['lc_ok']))),
        'dense > LC at 160': sign(lambda run: (tot(run, 8, lambda r: r['dense_ok']), tot(run, 8, lambda r: r['lc_ok']))),
        'dense > SR at 20': sign(lambda run: (tot(run, 1, lambda r: r['dense_ok']), tot(run, 1, sr))),
        'dense > SR at 160': sign(lambda run: (tot(run, 8, lambda r: r['dense_ok']), tot(run, 8, sr))),
        'BM25 accuracy 160 > 20': sign(lambda run: (tot(run, 8, lambda r: r['bm25_ok']), tot(run, 1, lambda r: r['bm25_ok']))),
        'BM25 recall 160 > 20': sign(lambda run: (tot(run, 8, lambda r: r['bm25_hit']), tot(run, 1, lambda r: r['bm25_hit']))),
        'closed > dense on misses': sign(lambda run: (tot(run, 1, closed, miss), tot(run, 1, lambda r: r['dense_ok'], miss))),
    }
    for k, (w, t_, l, p) in fam.items():
        print(f'  {k}: {w} / {t_} ties / {l}, p = {float(p):.4g}')
    assert fam['LC 20 > LC 160'][:3] == (26, 1, 3)
    w, t_, l, p = fam['dense > LC at 20']
    assert (w, t_, l) == (22, 3, 5)
    show('sign dense > LC at 20 p', p, 4)
    w, t_, l, p = fam['dense > LC at 160']
    assert (w, t_, l) == (28, 2, 0)
    show('sign dense > LC at 160 p (units of 1e-9)', p * 10 ** 9, 1)
    w, t_, l, p = fam['dense > SR at 20']
    show('sign dense > SR at 20 wins', w); show('sign dense > SR at 20 ties', t_); show('sign dense > SR at 20 losses', l)
    show('sign dense > SR at 20 p', p, 2)
    w, t_, l, p = fam['dense > SR at 160']
    show('sign dense > SR at 160 wins', w); show('sign dense > SR at 160 ties', t_); show('sign dense > SR at 160 losses', l)
    show('sign dense > SR at 160 p', p, 3)
    w, t_, l, p = fam['BM25 accuracy 160 > 20']
    show('sign BM25 accuracy wins', w); show('sign BM25 accuracy ties', t_); show('sign BM25 accuracy losses', l)
    show('sign BM25 accuracy p', p, 3)
    w, t_, l, p = fam['BM25 recall 160 > 20']
    show('sign BM25 recall wins', w); show('sign BM25 recall ties', t_); show('sign BM25 recall losses', l)
    show('sign BM25 recall p', p, 4)
    w, t_, l, p = fam['closed > dense on misses']
    show('sign closed > dense on misses wins', w); show('sign closed > dense on misses ties', t_)
    show('sign closed > dense on misses losses', l)
    show('sign closed > dense on misses p', p, 4)
    # Holm's step-down correction over the eight run-level tests
    order = sorted(fam, key=lambda k: fam[k][3])
    adj, prev = {}, Fr(0)
    for i, k in enumerate(order):
        prev = max(prev, min(Fr(1), (len(order) - i) * fam[k][3]))
        adj[k] = prev
        print(f'    Holm {k}: {float(adj[k]):.4g}')
    below = [k for k in order if adj[k] < Fr(1, 20)]
    show('Holm family size', len(order))
    show('Holm tests below 0.05', len(below))
    assert set(order) - set(below) == {'BM25 accuracy 160 > 20', 'dense > SR at 20'}
    show('Holm largest below 0.05 (dense > SR at 160)', adj['dense > SR at 160'], 3)
    assert max(adj[k] for k in below) == adj['dense > SR at 160']
    show('Holm BM25 accuracy', adj['BM25 accuracy 160 > 20'], 2)
    show('Holm dense > SR at 20', adj['dense > SR at 20'], 2)
    # closed-book against dense on the 281 misses, by instance
    rs1 = [r for r in runs if r['m'] == 1 and not r['dense_hit']]
    assert len(rs1) == 281
    show('misses closed-only', sum(1 for r in rs1 if closed(r) and not r['dense_ok']))
    show('misses dense-only', sum(1 for r in rs1 if r['dense_ok'] and not closed(r)))
    # route prompt against plain dense on the kept instances, by size
    for size in SIZES:
        A = [r for r in runs if r['m'] == size and not r['route_declined']]
        b = sum(1 for r in A if r['dense_ok'] and not r['route_ok'])
        c = sum(1 for r in A if r['route_ok'] and not r['dense_ok'])
        print(f'  kept, {20 * size} passages: dense only {b}, route only {c}, McNemar p = {float(mcnemar_exact(b, c)):.4g}')
        if size == 1:
            show('kept dense-only', b); show('kept route-only', c)
            show('kept McNemar p', mcnemar_exact(b, c), 3)
        if size == 2:
            show('kept dense-only at 40', b)
            show('kept McNemar p at 40', mcnemar_exact(b, c), 3)
        if size in (4, 8):
            assert (b, c) == (46, 30)
    # chi-squared test of equal LC accuracy across thirds of the prompt (2 df: p = exp(-x/2))
    for size in (1, 8):
        th = [[0, 0], [0, 0], [0, 0]]
        for r in runs:
            if r['m'] == size:
                i = min(2, 3 * r['gold_pos'] // r['n_passages'])
                th[i][0] += r['lc_ok']
                th[i][1] += 1
        N = sum(n for _, n in th)
        K = sum(k for k, _ in th)
        x2 = sum((Fr(k) - Fr(n * K, N)) ** 2 / Fr(n * K, N) + (Fr(n - k) - Fr(n * (N - K), N)) ** 2 / Fr(n * (N - K), N)
                 for k, n in th)
        p = math.exp(-float(x2) / 2)
        print(f'  thirds at {20 * size} passages: {th}, chi2 = {float(x2):.3f}, p = {p:.4g}')
        if size == 8:
            show('chi2 thirds at 160', x2, 1)
            show('chi2 thirds at 160 p (units of 1e-5)', Fr(repr(p * 1e5)), 1)
        else:
            show('chi2 thirds at 20', x2, 1)
            show('chi2 thirds at 20 p', Fr(repr(p)), 2)
    # the quadratic fit at 512 tokens (fitted to all eleven lengths)
    for m, lab in (('qwen2.5-3b', '3B'), ('qwen2.5-1.5b', '1.5B')):
        if m not in tim:
            continue
        ns, med, coef = tim[m]['ns'], tim[m]['med'], tim[m]['coef']
        y512 = med[512]['prefill_s'][0]
        f512 = coef[0] + coef[1] * 512 + coef[2] * 512 ** 2
        dev = (y512 - f512) / y512
        print(f'  {lab}: measured prefill at 512 is {100 * dev:.2f}% of itself above the fit')
        assert dev > 0
        if lab == '3B':
            show('3B deviation at 512 (percent)', Fr(repr(float(100 * dev))), 1)


# =============================================================== main

if __name__ == '__main__':
    li = published()
    cm = compute_model()
    COMPUTE = cm
    acc = accuracy()
    run_page(acc)
    tim = timing(cm)
    cost_model()
    worked_problems_static()
    paired_tests(tim)
    if DRAFT:
        print(f'\nDRAFT: {len(missing)} of {n_checked} strings not on the page')
        for lab, s in missing:
            print('   ', lab, s)
    else:
        assert not missing, missing
        print(f'\n{n_checked} values checked against the page')
