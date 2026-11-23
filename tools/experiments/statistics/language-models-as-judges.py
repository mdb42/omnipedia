"""Numbers for `app/content/library/language-models-as-judges.md` (unit Statistics of Model Evaluation).

Either Python (NumPy only, plus the standard library); the system Python 3.13 was used. Every number the
page shows is recomputed here and checked against the page (moeval.Check: when the page does not exist yet
the values are only printed). Results are also written to data/language-models-as-judges.json.

Data
----
1. MT-bench (Zheng et al. 2023): expert pairwise votes (split `human`, judges `expert_*` only; the 687
   author votes are left out, as in the paper's Table 5) and GPT-4's pairwise verdicts (split `gpt4_pair`,
   both orders, an inconsistent pair recorded as "tie (inconsistent)"), from `pairdata.votes` (dataset
   lmsys/mt_bench_human_judgments, CC BY 4.0, revision f7d2896d2cc5d80f8b55c2bbc722613555233c25).
2. Answer lengths for MT-bench: the number of whitespace-separated words of each model's answer to each
   question and turn (960 answers), derived from the `gpt4_pair` rows' conversations and committed as
   data/mt-bench-answer-lengths.tsv (no answer text is stored). `python language-models-as-judges.py --fetch`
   rebuilds it from the pinned revision and checks its SHA-256.
3. This site's search judgments, tools/search/eval/qrels.tsv: the owner's grades (judge `mdb`) and the skim
   model judge's (`claude-sonnet-5-5-skim`) on the 150 calibration pairs, and the skim judge's grades on all
   1,199 pairs pooled at the time of its run. Only grades are used, never queries. Relevant = grade 2 or 3.

Simulations: seeds 1-30 (numpy.random.default_rng(seed)), each seed a batch of replicate evaluations;
the page reports the median and interquartile range over the 30 seeds (moeval.median_iqr).
"""
import hashlib
import json
import math
import sys
import time
import urllib.parse
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

import numpy as np

import pairdata
from moeval import Check, median_iqr

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LENGTHS = HERE / 'data' / 'mt-bench-answer-lengths.tsv'
LENGTHS_SHA256 = '7568d73b52df1c712dbe33cb99adcbd0f9425ed975c86bc5eb41fece36aa6d06'
QRELS = ROOT / 'tools' / 'search' / 'eval' / 'qrels.tsv'
OUT = HERE / 'data' / 'language-models-as-judges.json'
SEEDS = range(1, 31)

c = Check('language-models-as-judges')
results = {}


def fetch_lengths():
    pairdata._check_revision()
    out = {}
    for off in range(0, pairdata.ROWS['gpt4_pair'], 100):
        q = urllib.parse.urlencode({'dataset': pairdata.DATASET, 'config': 'default', 'split': 'gpt4_pair',
                                    'offset': off, 'length': 100})
        d = pairdata._get(f'https://datasets-server.huggingface.co/rows?{q}')
        for r in d['rows']:
            row = r['row']
            t = int(row['turn'])
            for side in 'ab':
                asst = [m['content'] for m in row['conversation_' + side] if m['role'] == 'assistant']
                k = (int(row['question_id']), row['model_' + side], t)
                w = len(asst[t - 1].split())
                assert out.get(k, w) == w, k
                out[k] = w
        time.sleep(3)
    text = '\n'.join(sorted(f'{q}\t{m}\t{t}\t{w}' for (q, m, t), w in out.items())) + '\n'
    LENGTHS.write_text(text, encoding='utf-8', newline='\n')
    print(len(out), 'answers', hashlib.sha256(text.encode('utf-8')).hexdigest())


def lengths():
    text = LENGTHS.read_text(encoding='utf-8')
    got = hashlib.sha256(text.encode('utf-8')).hexdigest()
    assert LENGTHS_SHA256 is None or got == LENGTHS_SHA256, got
    out = {}
    for line in text.splitlines():
        q, m, t, w = line.split('\t')
        out[(int(q), m, int(t))] = int(w)
    assert len(out) == 960
    return out


def F(x, places):
    """Round half up from the exact value, for comparisons inside the script."""
    from pagecheck import fmt
    return fmt(x, places)


def kappa(table):
    t = np.asarray(table, dtype=float)
    n = t.sum()
    po = np.trace(t) / n
    pe = float(t.sum(1) @ t.sum(0)) / n ** 2
    return po, pe, (po - pe) / (1 - pe)


# ---------------------------------------------------------------------------------------------------
# 1. MT-bench: GPT-4 against the experts
# ---------------------------------------------------------------------------------------------------
def canon(v):
    a, b, w = v.model_a, v.model_b, v.winner
    o = 'tie' if w.startswith('tie') else (a if w == 'model_a' else b)
    return (v.question_id, tuple(sorted((a, b))), v.turn), o


def mt_bench():
    print('\n== MT-bench')
    H = [v for v in pairdata.votes('human') if v.judge.startswith('expert')]
    G = pairdata.votes('gpt4_pair')
    g, inconsistent, first_in_g4 = {}, {}, {}
    for v in G:
        k, o = canon(v)
        assert k not in g
        g[k] = o
        inconsistent[k] = v.winner == 'tie (inconsistent)'
        first_in_g4[k] = v.model_a
    hv = [canon(v) for v in H]
    c.show('expert votes', len(hv), 0)
    c.show('GPT-4 verdicts', len(g), 0)
    c.show('GPT-4 ties', sum(o == 'tie' for o in g.values()), 0)
    n_inc = sum(inconsistent.values())
    c.show('GPT-4 inconsistent', n_inc, 0)
    c.show('share inconsistent', Fraction(n_inc, len(g)), 3)

    # Table 5 of Zheng et al.: S1 (ties counted, inconsistent = tie) and S2 (both decisive), by turn
    for turn in (1, 2):
        rows = [(k, o) for k, o in hv if k[2] == turn]
        s1 = Fraction(sum(o == g[k] for k, o in rows), len(rows))
        dec = [(k, o) for k, o in rows if o != 'tie' and g[k] != 'tie']
        s2 = Fraction(sum(o == g[k] for k, o in dec), len(dec))
        c.show(f'turn {turn} S1 votes', len(rows), 0)
        c.show(f'turn {turn} S2 votes', len(dec), 0)
        c.show(f'turn {turn} S1 agreement', s1, 3)
        c.show(f'turn {turn} S2 agreement', s2, 3)
        results[f'turn{turn}'] = dict(s1=float(s1), s2=float(s2), n1=len(rows), n2=len(dec))

    # 3 x 3 table: rows expert, columns GPT-4; categories: first model of the sorted pair, second, tie
    def cat(k, o):
        return 2 if o == 'tie' else (0 if o == k[1][0] else 1)
    T = np.zeros((3, 3), dtype=int)
    for k, o in hv:
        T[cat(k, o), cat(k, g[k])] += 1
    po, pe, kap = kappa(T)
    c.show('3x3 agreement', po, 3)
    c.show('3x3 chance', pe, 3)
    c.show('3x3 kappa', kap, 3)
    results['table3'] = T.tolist()
    # the same with ties dropped from both (2 x 2 on decisive pairs)
    T2 = T[:2, :2]
    po2, pe2, kap2 = kappa(T2)
    c.show('2x2 kappa decisive', kap2, 3)
    # kappa of the three-way table depends on which model is called first. Symmetrized: every vote counted in
    # both orientations (orientation-free); and the orientation of GPT-4's own file (model_a first).
    S = np.array([[0, 1, 0], [1, 0, 0], [0, 0, 1]])
    Tsym = T + S @ T @ S
    _, _, ksym = kappa(Tsym)
    c.show('3x3 kappa symmetrized', ksym, 3)
    def cat_a(k, o):
        return 2 if o == 'tie' else (0 if o == first_in_g4[k] else 1)
    Ta = np.zeros((3, 3), dtype=int)
    for k, o in hv:
        Ta[cat_a(k, o), cat_a(k, g[k])] += 1
    _, pea, ka = kappa(Ta)
    c.show('3x3 kappa model_a orientation', ka, 3)
    c.show('3x3 chance model_a orientation', pea, 3)
    # ties: how often each judge says tie
    c.show('expert tie share', Fraction(int(T[2].sum()), int(T.sum())), 3)
    c.show('GPT-4 tie share on voted', Fraction(int(T[:, 2].sum()), int(T.sum())), 3)

    # per model: the reference score b = share of expert votes the model wins; the judge's score on the
    # same votes; Se, Sp; the judge's score on all 800 of the model's items; Rogan-Gladen
    per = {}
    for m in pairdata.MODELS:
        rows = [(o == m, g[k] == m) for k, o in hv if m in k[1]]
        n = len(rows)
        s = sum(a for a, _ in rows)
        f = sum(b for _, b in rows)
        tp = sum(a and b for a, b in rows)
        tn = sum((not a) and (not b) for a, b in rows)
        se, sp = Fraction(tp, s), Fraction(tn, n - s)
        allk = [k for k in g if m in k[1]]
        fall = Fraction(sum(g[k] == m for k in allk), len(allk))
        J = se + sp - 1
        rg = (fall + sp - 1) / J
        per[m] = dict(n=n, b=Fraction(s, n), f=Fraction(f, n), se=se, sp=sp, J=J, jb=Fraction(f - s, n),
                      items=len(allk), fall=fall, rg=rg)
    names = {'gpt-4': 'GPT-4', 'claude-v1': 'Claude-v1', 'gpt-3.5-turbo': 'GPT-3.5', 'vicuna-13b-v1.2': 'Vicuna-13B',
             'alpaca-13b': 'Alpaca-13B', 'llama-13b': 'LLaMA-13B'}
    for m, d in per.items():
        row = (f"| {names[m]} | {d['n']:,} | {F(d['b'], 3)} | {F(d['f'], 3)} | {F(d['jb'], 3)} | "
               f"{F(d['se'], 3)} | {F(d['sp'], 3)} | {F(d['J'], 3)} |")
        c.ctx(f'row {m}', row)
        row2 = f"| {names[m]} | {F(d['fall'], 3)} | {F(d['J'], 3)} | {F(d['rg'], 3)} | {F(d['b'], 3)} |"
        c.ctx(f'rg row {m}', row2)
        assert d['items'] == 800
    d = per['llama-13b']
    c.show('llama 1/J^2', 1 / d['J'] ** 2, 0)
    agr = []
    for m in pairdata.MODELS:
        rows = [(o == m, g[k] == m) for k, o in hv if m in k[1]]
        a = Fraction(sum(x == y for x, y in rows), len(rows))
        agr.append(a)
        assert abs(per[m]['jb']) <= 1 - a
    c.ctx('per-model agreement', 'with the experts are ' + ', '.join(F(a, 3) for a in agr))
    c.show('gpt-4 bound', 1 - agr[0], 3)
    c.show('llama bound', 1 - agr[-1], 3)
    c.show('llama judged all minus voted', d['fall'] - d['f'], 3)
    d = per['gpt-4']
    c.show('gpt-4 false positive share', 1 - d['sp'], 3)
    # pooled S2 agreement over both turns (the opening's 0.846)
    dec = [(k, o) for k, o in hv if o != 'tie' and g[k] != 'tie']
    c.show('pooled S2', Fraction(sum(o == g[k] for k, o in dec), len(dec)), 3)
    results['per_model'] = {m: {k: float(v) for k, v in d.items()} for m, d in per.items()}

    # decisive-only win rates (S2-style): GPT-4's own, expert vs judge on votes where both are decisive
    for m in ('gpt-4', 'claude-v1'):
        rows = [(o == m, g[k] == m) for k, o in hv if m in k[1] and o != 'tie' and g[k] != 'tie']
        hw = Fraction(sum(a for a, _ in rows), len(rows))
        jw = Fraction(sum(b for _, b in rows), len(rows))
        c.show(f'{m} decisive n', len(rows), 0)
        c.show(f'{m} decisive expert win', hw, 3)
        c.show(f'{m} decisive judge win', jw, 3)
        # among disagreements on these, which way
        up = sum((not a) and b for a, b in rows)
        down = sum(a and (not b) for a, b in rows)
        c.show(f'{m} judge for m, expert against', up, 0)
        c.show(f'{m} judge against m, expert for', down, 0)

    # inconsistency against how the experts voted on the same item
    per_item = defaultdict(list)
    for k, o in hv:
        per_item[k].append(o)
    grp = defaultdict(list)
    for k, os in per_item.items():
        dec = {x for x in os if x != 'tie'}
        if not dec:
            lab = 'tie'
        elif len(dec) == 1 and 'tie' not in os:
            lab = 'unanimous'
        else:
            lab = 'split'
        grp[lab].append(inconsistent[k])
    c.show('items with expert votes', len(per_item), 0)
    for lab in ('unanimous', 'split', 'tie'):
        v = grp[lab]
        c.show(f'items {lab}', len(v), 0)
        c.show(f'inconsistent {lab}', Fraction(sum(v), len(v)), 3)
    results['inconsistency'] = {lab: [len(v), sum(v)] for lab, v in grp.items()}
    return hv, g


def verbosity(hv, g):
    """Among decisive expert votes on decisive GPT-4 items: GPT-4's agreement with the expert when the
    expert chose the longer answer, and when the expert chose the shorter one (equal lengths left out)."""
    print('\n== verbosity')
    L = lengths()
    rows = []
    for k, o in hv:
        if o == 'tie' or g[k] == 'tie':
            continue
        q, (a, b), t = k
        la, lb = L[(q, a, t)], L[(q, b, t)]
        if la == lb:
            continue
        longer = a if la > lb else b
        rows.append((o == longer, g[k] == o, g[k] == longer))
    n = len(rows)
    c.show('verbosity votes', n, 0)
    exp_long = [r for r in rows if r[0]]
    exp_short = [r for r in rows if not r[0]]
    c.show('expert chose longer', len(exp_long), 0)
    c.show('expert chose longer share', Fraction(len(exp_long), n), 3)
    a1 = Fraction(sum(r[1] for r in exp_long), len(exp_long))
    a0 = Fraction(sum(r[1] for r in exp_short), len(exp_short))
    c.show('expert chose shorter', len(exp_short), 0)
    c.show('agree when expert longer', a1, 3)
    c.show('agree when expert shorter', a0, 3)
    j_long = Fraction(sum(r[2] for r in rows), n)
    assert F(j_long, 3) == '0.752'  # GPT-4 chose the longer answer in 0.752 of these votes (not shown)
    gap_all = F(100 * (a1 - a0), 0)
    # among disagreements: judge picks the longer
    dis = [r for r in rows if not r[1]]
    c.show('disagreements', len(dis), 0)
    c.show('disagreements judge longer', sum(r[2] for r in dis), 0)
    # two-proportion z (votes treated as independent; stated as such on the page)
    p1, p0 = float(a1), float(a0)
    n1, n0 = len(exp_long), len(exp_short)
    p = (p1 * n1 + p0 * n0) / (n1 + n0)
    z = (p1 - p0) / math.sqrt(p * (1 - p) * (1 / n1 + 1 / n0))
    c.show('verbosity z', z, 2)
    # one row per item on which at least two experts voted and all chose the same answer (clear cases),
    # GPT-4 decisive there; agreement when that answer is the longer and when it is the shorter
    per_item = defaultdict(list)
    for k, o in hv:
        per_item[k].append(o)
    ul, us = [], []
    for k, os in per_item.items():
        if len(os) < 2 or len(set(os)) != 1 or os[0] == 'tie' or g[k] == 'tie':
            continue
        q, (a, b), t = k
        la, lb = L[(q, a, t)], L[(q, b, t)]
        if la == lb:
            continue
        longer = a if la > lb else b
        (ul if os[0] == longer else us).append(g[k] == os[0])
    c.show('clear items longer', len(ul), 0)
    c.show('clear items shorter', len(us), 0)
    c.show('clear agree longer', Fraction(sum(ul), len(ul)), 3)
    c.show('clear agree shorter', Fraction(sum(us), len(us)), 3)
    pl, ps = sum(ul) / len(ul), sum(us) / len(us)
    c.show('clear gap SEs', (pl - ps) / math.sqrt(pl * (1 - pl) / len(ul) + ps * (1 - ps) / len(us)), 1)
    c.ctx('gaps', f'The gap falls from {gap_all} points to {F(100 * (Fraction(sum(ul), len(ul)) - Fraction(sum(us), len(us))), 0)}.')
    results['verbosity_clear'] = dict(n_long=len(ul), n_short=len(us), agree_long=sum(ul) / len(ul),
                                      agree_short=sum(us) / len(us))
    # word counts summary
    w = np.array(sorted(L.values()))
    c.show('median answer words', float(np.median(w)), 0)
    results['verbosity'] = dict(n=n, n_long=n1, n_short=n0, agree_long=p1, agree_short=p0, z=z)


# ---------------------------------------------------------------------------------------------------
# 2. This site's search: the skim judge against the owner
# ---------------------------------------------------------------------------------------------------
def site():
    print('\n== site search judgments')
    R = defaultdict(dict)
    for line in QRELS.read_text(encoding='utf-8').splitlines()[1:]:
        q, slug, grade, judge = line.split('\t')
        R[judge][(q, slug)] = int(grade)
    owner, skim = R['mdb'], R['claude-sonnet-5-5-skim']
    cal = sorted(owner)
    assert len(cal) == 150 and all(k in skim for k in cal)
    y = np.array([owner[k] >= 2 for k in cal], dtype=int)
    f = np.array([skim[k] >= 2 for k in cal], dtype=int)
    n1, n0 = int(y.sum()), int((1 - y).sum())
    tp, tn = int((y & f).sum()), int(((1 - y) & (1 - f)).sum())
    se, sp = Fraction(tp, n1), Fraction(tn, n0)
    J = se + sp - 1
    c.show('owner relevant', n1, 0)
    c.show('owner not relevant', n0, 0)
    c.show('skim tp', tp, 0)
    c.show('skim tn', tn, 0)
    c.show('skim fn', n1 - tp, 0)
    c.show('skim fp', n0 - tn, 0)
    c.show('Se', se, 3)
    c.show('Sp', sp, 3)
    c.show('J', J, 3)
    c.show('cal owner share', Fraction(n1, 150), 3)
    c.show('cal skim share', Fraction(int(f.sum()), 150), 3)
    agree = Fraction(tp + tn, 150)
    c.show('binary agreement', agree, 3)
    _, _, kap = kappa([[tp, n1 - tp], [n0 - tn, tn]])
    c.show('binary kappa', kap, 3)
    rest = sorted(k for k in skim if k not in owner)
    N = len(rest)
    fr = np.array([skim[k] >= 2 for k in rest], dtype=int)
    fbar = Fraction(int(fr.sum()), N)
    c.show('pool skim pairs', len(skim), 0)
    c.show('pool pairs', len(skim) + 1, 0)  # the skim run left one pooled pair for the owner (model-judging notes)
    c.show('rest pairs', N, 0)
    c.show('rest skim relevant', int(fr.sum()), 0)
    c.show('rest skim share', fbar, 3)
    th = (fbar + sp - 1) / J
    c.show('RG share', th, 3)
    # delta-method variance with Se, Sp estimated from the calibration set
    thf = float(th)
    vf = float(fbar * (1 - fbar)) / N
    vse = float(se * (1 - se)) / n1
    vsp = float(sp * (1 - sp)) / n0
    var = (vf + thf ** 2 * vse + (1 - thf) ** 2 * vsp) / float(J) ** 2
    sd = math.sqrt(var)
    c.show('RG SE delta', sd, 3)
    c.show('RG SE known', math.sqrt(vf) / float(J), 3)
    c.show('naive SE', math.sqrt(vf), 3)
    c.show('RG lo', thf - 1.96 * sd, 3)
    c.show('RG hi', thf + 1.96 * sd, 3)
    for lab, v in (('term f', vf), ('term se', thf ** 2 * vse), ('term sp', (1 - thf) ** 2 * vsp)):
        c.show(f'share {lab}', v / (vf + thf ** 2 * vse + (1 - thf) ** 2 * vsp), 2)
    # bootstrap: resample calibration pairs and the remaining pairs independently (pairs), 30 seeds x 2,000;
    # and by query (clusters) in both sets
    def boot(seed, by_query):
        rng = np.random.default_rng(seed)
        out = []
        cq = defaultdict(list)
        for i, k in enumerate(cal):
            cq[k[0]].append(i)
        rq = defaultdict(list)
        for i, k in enumerate(rest):
            rq[k[0]].append(i)
        cqk, rqk = sorted(cq), sorted(rq)
        for _ in range(2000):
            if by_query:
                ci = np.concatenate([cq[cqk[j]] for j in rng.integers(0, len(cqk), len(cqk))])
                ri = np.concatenate([rq[rqk[j]] for j in rng.integers(0, len(rqk), len(rqk))])
            else:
                ci = rng.integers(0, 150, 150)
                ri = rng.integers(0, N, N)
            yy, ff = y[ci], f[ci]
            s1 = ((yy == 1) & (ff == 1)).sum() / max((yy == 1).sum(), 1)
            s0 = ((yy == 0) & (ff == 0)).sum() / max((yy == 0).sum(), 1)
            jj = s1 + s0 - 1
            out.append((fr[ri].mean() + s0 - 1) / jj)
        return float(np.std(out, ddof=1))
    b_pairs = [boot(s, False) for s in SEEDS]
    b_query = [boot(1000 + s, True) for s in SEEDS]
    m, q1, q3 = median_iqr(b_pairs)
    c.show('boot pairs median', m, 3)
    c.show('boot pairs q1', q1, 4)
    c.show('boot pairs q3', q3, 4)
    m2, r1, r3 = median_iqr(b_query)
    c.show('boot query median', m2, 3)
    c.show('boot query q1', r1, 3)
    c.show('boot query q3', r3, 3)
    results['site'] = dict(se=float(se), sp=float(sp), n1=n1, n0=n0, N=N, fbar=float(fbar), rg=thf, sd=sd,
                           boot_pairs=[m, q1, q3], boot_query=[m2, r1, r3])
    return float(se), float(sp)


# ---------------------------------------------------------------------------------------------------
# 3. Simulations
# ---------------------------------------------------------------------------------------------------
def sim_rogan_gladen():
    """theta = 0.30, Se = 0.83, Sp = 0.86 (near the site's skim judge), N = 1,049 judged items, a
    calibration set of 150 items with reference prevalence 0.58. Per seed 4,000 replicate evaluations."""
    print('\n== simulation: Rogan-Gladen')
    theta, se, sp, N, n, prev = 0.30, 0.83, 0.86, 1049, 150, 0.58
    Jt = se + sp - 1
    Ef = theta * Jt + 1 - sp
    c.show('sim E f', Ef, 3)
    c.show('sim bias', Ef - theta, 3)
    reps = 4000
    stats = defaultdict(list)
    z = 1.96
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        fbar = rng.binomial(N, Ef, reps) / N
        y1 = rng.binomial(n, prev, reps)
        y0 = n - y1
        sehat = rng.binomial(y1, se) / y1
        sphat = rng.binomial(y0, sp) / y0
        J = sehat + sphat - 1
        th = (fbar + sphat - 1) / J
        v_naive = fbar * (1 - fbar) / N
        cover_naive = np.abs(fbar - theta) <= z * np.sqrt(v_naive)
        v_known = v_naive / J ** 2
        v_delta = (v_naive + th ** 2 * sehat * (1 - sehat) / y1 + (1 - th) ** 2 * sphat * (1 - sphat) / y0) / J ** 2
        stats['naive_mean'].append(float(np.mean(fbar)))
        stats['naive_cover'].append(float(np.mean(cover_naive)))
        stats['rg_mean'].append(float(np.mean(th)))
        stats['rg_sd'].append(float(np.std(th, ddof=1)))
        stats['delta_sd'].append(float(np.mean(np.sqrt(v_delta))))
        stats['known_cover'].append(float(np.mean(np.abs(th - theta) <= z * np.sqrt(v_known))))
        stats['delta_cover'].append(float(np.mean(np.abs(th - theta) <= z * np.sqrt(v_delta))))
    for key, places in (('naive_mean', 3), ('naive_cover', 3), ('rg_mean', 3), ('rg_sd', 4), ('delta_sd', 4),
                        ('known_cover', 3), ('delta_cover', 3)):
        m, q1, q3 = median_iqr(stats[key])
        c.show(f'sim {key} median', m, places)
        c.show(f'sim {key} q1', q1, places)
        c.show(f'sim {key} q3', q3, places)
    results['sim_rg'] = {k: median_iqr(v) for k, v in stats.items()}


def sim_two_phase():
    """A rare behavior: N = 10,000 transcripts, true rate p = 0.02, the judge flags with Se = 0.80 and
    Sp = 0.97. Two-phase review: every flagged transcript, plus a simple random sample of m = 1,000
    unflagged ones. Compared with the flagged share, the confirmed-flagged share, and a simple random sample
    of the same number of reviews as the two-phase design. Per seed 2,000 replicate populations."""
    print('\n== simulation: two-phase review')
    N, p, se, sp, m = 10000, 0.02, 0.80, 0.97, 1000
    pf = p * se + (1 - p) * (1 - sp)
    p0 = p * (1 - se) / (1 - pf)
    ppv = p * se / pf
    c.show('2p flagged share', pf, 4)
    c.show('2p PPV', ppv, 3)
    c.show('2p p0', p0, 4)
    reps = 2000
    stats = defaultdict(list)
    for seed in SEEDS:
        rng = np.random.default_rng(100 + seed)
        est = defaultdict(list)
        covers = []
        for _ in range(reps):
            Y = rng.random(N) < p
            f = np.where(Y, rng.random(N) < se, rng.random(N) < 1 - sp)
            theta = Y.mean()
            nf = int(f.sum())
            tp = int((Y & f).sum())
            unf = np.flatnonzero(~f)
            samp = rng.choice(unf, m, replace=False)
            x = int(Y[samp].sum())
            Nu = N - nf
            th2 = (tp + Nu * x / m) / N
            p0h = x / m
            var2 = (Nu / N) ** 2 * p0h * (1 - p0h) / m * (Nu - m) / (Nu - 1)
            covers.append(abs(th2 - theta) <= 1.96 * math.sqrt(var2))
            srs = rng.choice(N, nf + m, replace=False)
            est['flagged'].append(nf / N - theta)
            est['confirmed'].append(tp / N - theta)
            est['two_phase'].append(th2 - theta)
            est['srs'].append(Y[srs].mean() - theta)
            est['reviews'].append(nf + m)
        for k, v in est.items():
            v = np.array(v, dtype=float)
            if k == 'reviews':
                stats['reviews'].append(float(np.mean(v)))
                continue
            stats[k + '_bias'].append(float(np.mean(v)))
            stats[k + '_rmse'].append(float(np.sqrt(np.mean(v ** 2))))
        stats['two_phase_cover'].append(float(np.mean(covers)))
    IQR_SHOWN = {'flagged_bias', 'confirmed_bias', 'srs_rmse', 'two_phase_rmse', 'two_phase_cover'}
    for key in sorted(stats):
        mm, q1, q3 = median_iqr(stats[key])
        places = 0 if key == 'reviews' else (3 if key.endswith('cover') else 4)
        c.show(f'2p {key} median', mm, places)
        if key in IQR_SHOWN:  # the page gives an interquartile range only for these
            c.show(f'2p {key} q1', q1, places)
            c.show(f'2p {key} q3', q3, places)
    results['sim_two_phase'] = {k: median_iqr(v) for k, v in stats.items()}


# ---------------------------------------------------------------------------------------------------
# 4. Exact examples and worked problems
# ---------------------------------------------------------------------------------------------------
def exact():
    print('\n== exact examples')
    sig = lambda x: 1 / (1 + math.exp(-x))
    # position bias: Zheng et al. Table 2, GPT-4 default prompt: 30.0% first, 5.0% second
    gam = 0.5 * math.log(Fraction(300, 50))
    c.show('gamma hat', gam, 3)
    c.show('consistency if delta 0', 2 * sig(gam) * sig(-gam), 3)
    for d0 in (0.0, 0.5, 1.0, 2.0):  # sigma(a)sigma(b) + sigma(-a)sigma(-b) = cosh(delta)/(cosh(delta) + cosh(gamma))
        lhs = sig(d0 + gam) * sig(d0 - gam) + sig(-d0 - gam) * sig(-d0 + gam)
        assert abs(lhs - math.cosh(d0) / (math.cosh(d0) + math.cosh(gam))) < 1e-12
    c.show('cosh gamma', math.cosh(gam), 3)
    c.show('sigma gamma', sig(gam), 3)
    # random order attenuation example: delta = 1, gamma = gam
    d = 1.0
    c.show('sigma(1)', sig(d), 3)
    c.show('random order P', (sig(d + gam) + sig(d - gam)) / 2, 3)
    c.show('conservative P(A)', sig(d + gam) * sig(d - gam), 3)
    c.show('conservative P(B)', sig(-d - gam) * sig(-d + gam), 3)
    c.show('conservative decisive', sig(2 * d), 3)
    c.show('conservative tie', 1 - sig(d + gam) * sig(d - gam) - sig(-d - gam) * sig(-d + gam), 3)
    # comparisons: two systems
    tA, tB = Fraction(60, 100), Fraction(55, 100)
    se, sp = Fraction(85, 100), Fraction(90, 100)
    J = se + sp - 1
    fA, fB = tA * J + 1 - sp, tB * J + 1 - sp
    c.show('cmp fA', fA, 4)
    c.show('cmp fB', fB, 4)
    c.show('cmp diff', fA - fB, 4)
    # differential: the judge's specificity for B drops to 0.80
    spB = Fraction(80, 100)
    fB2 = tB * (se + spB - 1) + 1 - spB
    c.show('cmp fB diff', fB2, 4)
    c.show('cmp diff2', fA - fB2, 4)
    # any-turn aggregation
    for spt, T in ((Fraction(99, 100), 20), (Fraction(995, 1000), 20), (Fraction(99, 100), 5)):
        c.show(f'any-turn {spt} {T}', 1 - spt ** T, 3)
    # three independent judges, majority
    s = Fraction(80, 100)
    c.show('maj3 0.8', s ** 3 + 3 * s ** 2 * (1 - s), 3)
    s = Fraction(90, 100)
    c.show('maj3 0.9', s ** 3 + 3 * s ** 2 * (1 - s), 3)
    # efficiency of a judged label: rho^2 = J^2 theta (1 - theta) / (theta_f (1 - theta_f))
    th = Fraction(30, 100)
    se, sp = Fraction(83, 100), Fraction(86, 100)
    J = se + sp - 1
    tf = th * J + 1 - sp
    rho2 = J ** 2 * th * (1 - th) / (tf * (1 - tf))
    c.show('rho2 example', rho2, 3)
    c.show('labels per reference', 1 / rho2, 2)
    results['exact'] = dict(gamma=gam)


def worked_problems():
    print('\n== worked problems')
    # Problem 1: where to spend 150 more reference labels (site numbers). Delta variance as a function of
    # the calibration counts n1, n0, at the site's Se, Sp, f-bar and theta-hat.
    se, sp = Fraction(72, 87), Fraction(54, 63)
    fbar, N = Fraction(317, 1049), 1049
    J = se + sp - 1
    th = (fbar + sp - 1) / J

    def sd(n1, n0):
        v = (fbar * (1 - fbar) / N + th ** 2 * se * (1 - se) / n1 + (1 - th) ** 2 * sp * (1 - sp) / n0) / J ** 2
        return math.sqrt(v)
    c.show('P1 sd now', sd(87, 63), 4)
    # (a) 150 more pairs like the calibration set (prevalence 87/150): expected 87 and 63 more
    c.show('P1 sd a', sd(174, 126), 4)
    # (b) 150 random pairs of the rest (prevalence about theta-hat): expected 150 theta and 150 (1 - theta)
    add1 = 150 * th
    c.show('P1 b add1', add1, 1)
    c.show('P1 b add0', 150 - add1, 1)
    c.show('P1 b n1', 87 + add1, 1)
    c.show('P1 b n0', 63 + 150 - add1, 1)
    c.show('P1 sd b', sd(87 + add1, 63 + 150 - add1), 4)
    # (c) the best split of 300 calibration labels if positives and negatives could be chosen
    a = th * math.sqrt(se * (1 - se))
    b = (1 - th) * math.sqrt(sp * (1 - sp))
    n1c = 300 * a / (a + b)
    c.show('P1 c n1', n1c, 0)
    c.show('P1 c n0', 300 - n1c, 0)
    c.show('P1 sd c', sd(n1c, 300 - n1c), 4)
    # Problem 2: the corrected share as a function of the specificity assumed for the rest of the pool
    for spv in (Fraction(80, 100), Fraction(90, 100), Fraction(95, 100)):
        c.show(f'P2 theta at Sp {spv}', (fbar + spv - 1) / (se + spv - 1), 3)
    c.show('P2 Sp at theta 0', 1 - fbar, 3)
    # the specificity at which the naive share is unbiased: false positives balance false negatives
    c.show('P2 Sp at naive', 1 - fbar * (1 - se) / (1 - fbar), 3)
    # Problem 3: two-phase: N = 5,000, 180 flagged, 45 confirmed; 400 of 4,820 unflagged sampled, 2 positive
    N, nf, tp, m, x = 5000, 180, 45, 400, 2
    Nu = N - nf
    th = Fraction(tp, N) + Fraction(Nu, N) * Fraction(x, m)
    c.show('P3 theta', th, 5)
    c.show('P3 flagged rate', Fraction(nf, N), 3)
    c.show('P3 confirmed rate', Fraction(tp, N), 4)
    c.show('P3 unflagged est count', Fraction(Nu * x, m), 1)
    p0 = Fraction(x, m)
    var = (Fraction(Nu, N)) ** 2 * p0 * (1 - p0) / m * Fraction(Nu - m, Nu - 1)
    c.show('P3 se', math.sqrt(var), 5)
    c.show('P3 ppv', Fraction(tp, nf), 2)
    assert Fraction(Nu * x, m) / (tp + Fraction(Nu * x, m)) > Fraction(1, 3)  # 'more than a third'
    # Problem 4: Zheng et al. Table 2 (percentages of 80 first-turn questions; consistent, biased toward
    # first, biased toward second, error), every row with at least one call biased toward second
    sig = lambda x: 1 / (1 + math.exp(-x))
    table2 = {'Claude-v1 rename': (45, 9, 23, 3), 'GPT-3.5 default': (37, 40, 1, 2),
              'GPT-3.5 rename': (41, 31, 5, 3), 'GPT-4 default': (52, 24, 4, 0), 'GPT-4 rename': (53, 23, 4, 0)}
    shown = {'Claude-v1 rename': (56.2, 11.2, 28.7), 'GPT-3.5 default': (46.2, 50.0, 1.2),
             'GPT-3.5 rename': (51.2, 38.8, 6.2), 'GPT-4 default': (65.0, 30.0, 5.0), 'GPT-4 rename': (66.2, 28.7, 5.0)}
    gaps, zs = [], {}
    for name, (cons, fi, se2, err) in table2.items():
        assert cons + fi + se2 + err == 80
        for k, pct in zip((cons, fi, se2), shown[name]):
            # the counts reproduce Table 2's percentages as a float computation k / 80 * 100 prints them
            assert f'{k / 80 * 100:.1f}' == f'{pct:.1f}', (name, k, pct)
        g = 0.5 * math.log(Fraction(fi, se2))
        pred = 2 * sig(g) * sig(-g)
        obs = Fraction(cons, cons + fi + se2)
        row = f'| {name} | {cons} | {fi} | {se2} | {F(g, 2)} | {F(pred, 2)} | {F(obs, 2)} |'
        c.ctx(f'P4 {name}', row)
        gaps.append(obs - pred)
        nrow = cons + fi + se2
        zs[name] = (float(obs) - pred) / math.sqrt(pred * (1 - pred) / nrow)
    c.ctx('P4 gap range', f'by {F(min(gaps), 2)} to {F(max(gaps), 2)}')
    for name, z in zs.items():
        c.show(f'P4 z {name}', z, 1)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if '--fetch' in sys.argv:
        fetch_lengths()
        return
    hv, g = mt_bench()
    verbosity(hv, g)
    site()
    exact()
    worked_problems()
    sim_rogan_gladen()
    sim_two_phase()
    OUT.write_text(json.dumps(results, indent=1, default=float) + '\n', encoding='utf-8')
    c.done()


if __name__ == '__main__':
    main()
