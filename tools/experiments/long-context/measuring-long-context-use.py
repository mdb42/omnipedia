"""Every number of the library article measuring-long-context-use (part of Long Context and Context Management).

Reads the answers that measuring_long_context_use_run.py recorded in data/measuring-long-context-use/runs-*.jsonl.gz
and needs only numpy (system Python is fine; no model, no GPU). Prints each table of the article, writes
data/measuring-long-context-use/summary.json for the figure script, and asserts every number the page states.

    python measuring-long-context-use.py

What it computes
----------------
1. Per model, task and length: the mean score over the 30 seeds (one example per seed), with the standard error
   of the mean over seeds. Scores follow RULER's rule (share of reference strings found in the output).
2. The suite score at each length: the mean of the seven task means (RULER averages its tasks equally), and the
   needle score alone.
3. The threshold, fixed before the run (see PREREGISTERED): the full-suite score of the smallest model at the
   shortest length, the analogue of RULER's Llama2-7B at 4K. Effective length = largest tested length whose score
   exceeds the threshold (RULER, Section 4), and the first-fail variant.
4. Uncertainty: (a) each seed as a small benchmark (seven examples per length): the effective length it reports,
   30 values, median and IQR; (b) a bootstrap over seeds (2,000 resamples, seed 20261216) of the pooled estimate.
5. The probability formula of Proposition 3 checked against (4a).
6. Multi-query: share of examples with all four values against the mean recall to the fourth power (Prop. 4).
7. QA with and without the documents (paired, as LongBench's Table 6).
8. Needle results by depth, and the strict first-number rule against RULER's rule.
9. RULER's Table 3: effective lengths and weighted averages recomputed from the printed scores; worked problems.
"""
import gzip
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE / 'data' / 'measuring-long-context-use'
MODELS = ['0.5b', '1.5b', '3b']
LABEL = {'0.5b': 'Qwen2.5-0.5B-Instruct', '1.5b': 'Qwen2.5-1.5B-Instruct', '3b': 'Qwen2.5-3B-Instruct'}
LENGTHS = [1000, 2000, 4000, 8000, 16000, 32000]
TASKS = ['niah', 'mk_niah', 'mv_niah', 'mq_niah', 'vt', 'cwe', 'qa']
SEEDS = list(range(1, 31))
PREREGISTERED = ('0.5b', 1000)     # threshold = this model's full-suite score at this length (fixed before the run)
BOOT = 2000
RHO = 0.9          # second, relative rule: pass = above 90% of the model's own score at 1k


def load(model, suffix=''):
    path = DATA / f'runs-{model}{suffix}.jsonl.gz'
    if not path.exists():
        return None
    rows = {}
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            if r['index'] == 0:
                rows[(r['seed'], r['task'], r['length'])] = r
    return rows


def score_array(rows, task):
    """30 x 6 array of scores (seed by length); NaN where missing."""
    a = np.full((len(SEEDS), len(LENGTHS)), np.nan)
    for i, s in enumerate(SEEDS):
        for j, L in enumerate(LENGTHS):
            r = rows.get((s, task, L))
            if r is not None:
                a[i, j] = r['score']
    return a


def eff_length(scores, tau, rule='max'):
    """scores: per-length suite scores (len 6). RULER's rule ('max'): the largest length scoring above tau;
    'first': the length before the first one at or below tau. 0 means below the shortest length."""
    passing = [L for L, s in zip(LENGTHS, scores) if s > tau]
    if rule == 'max':
        return max(passing) if passing else 0
    out = 0
    for L, s in zip(LENGTHS, scores):
        if s > tau:
            out = L
        else:
            break
    return out


def fmt_len(L):
    return '<1k' if L == 0 else f'{L // 1000}k'


def quartiles(x):
    x = np.asarray(x, dtype=float)
    return float(np.median(x)), float(np.percentile(x, 25)), float(np.percentile(x, 75))


def phi(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def main():
    runs = {m: load(m) for m in MODELS}
    runs = {m: r for m, r in runs.items() if r}
    out = {'lengths': LENGTHS, 'tasks': TASKS, 'models': {}}

    # 1-2. task means and suite scores
    arrays = {}
    for m, rows in runs.items():
        arrays[m] = {t: score_array(rows, t) for t in TASKS + ['qa_closed']}
        n_missing = int(sum(np.isnan(arrays[m][t]).sum() for t in TASKS))
        print(f'\n{LABEL[m]}: {len(rows)} answers recorded, {n_missing} task cells missing')
        print('task      ' + ''.join(f'{fmt_len(L):>8}' for L in LENGTHS))
        for t in TASKS + ['qa_closed']:
            mu = np.nanmean(arrays[m][t], axis=0)
            print(f'{t:10s}' + ''.join(f'{v:8.3f}' for v in mu))
        suite = np.mean([arrays[m][t] for t in TASKS], axis=0)      # 30 x 6, per seed
        arrays[m]['suite'] = suite
        print(f'{"suite":10s}' + ''.join(f'{v:8.3f}' for v in np.nanmean(suite, axis=0)))

    if PREREGISTERED[0] not in arrays:
        ruler_checks(out)
        return
    tau = float(np.nanmean(arrays[PREREGISTERED[0]]['suite'][:, LENGTHS.index(PREREGISTERED[1])]))
    print(f'\nthreshold tau = full-suite score of {LABEL[PREREGISTERED[0]]} at {PREREGISTERED[1]} tokens = {tau:.4f}')
    out['tau'] = tau

    rng = np.random.default_rng(20261216)
    boot_idx = rng.integers(0, len(SEEDS), size=(BOOT, len(SEEDS)))
    # the threshold comes from the same 30 seeds, so each resample recomputes it from the same seed index
    ref = arrays[PREREGISTERED[0]]['suite'][:, LENGTHS.index(PREREGISTERED[1])]
    boot_tau = np.array([float(np.nanmean(ref[b])) for b in boot_idx])
    out['boot_tau_q'] = [float(np.percentile(boot_tau, q)) for q in (2.5, 50, 97.5)]
    print(f'bootstrap threshold: median {out["boot_tau_q"][1]:.3f}, 95% interval {out["boot_tau_q"][0]:.3f} to {out["boot_tau_q"][2]:.3f}')
    for m in arrays:
        res = {}
        for name, arr in [('suite', arrays[m]['suite']), ('niah', arrays[m]['niah'])]:
            pooled = np.nanmean(arr, axis=0)
            se = np.nanstd(arr, axis=0, ddof=1) / np.sqrt(np.sum(~np.isnan(arr), axis=0))
            L_max, L_first = eff_length(pooled, tau), eff_length(pooled, tau, 'first')
            per_seed = [eff_length(arr[i], tau) for i in range(len(SEEDS))]
            per_seed_first = [eff_length(arr[i], tau, 'first') for i in range(len(SEEDS))]
            boot = [eff_length(np.nanmean(arr[b], axis=0), t_b) for b, t_b in zip(boot_idx, boot_tau)]
            boot_fixed = [eff_length(np.nanmean(arr[b], axis=0), tau) for b in boot_idx]
            res[name] = {'pooled': pooled.tolist(), 'se': se.tolist(), 'L_max': L_max, 'L_first': L_first,
                         'per_seed': per_seed, 'per_seed_first': per_seed_first,
                         'per_seed_q': quartiles(per_seed), 'boot_q': quartiles(boot),
                         'boot_share': {fmt_len(L): float(np.mean(np.array(boot) == L)) for L in [0] + LENGTHS},
                         'boot_fixed_share': {fmt_len(L): float(np.mean(np.array(boot_fixed) == L)) for L in [0] + LENGTHS}}
            print(f'{LABEL[m]} {name}: pooled {[round(x, 3) for x in pooled]}; L_eff {fmt_len(L_max)} '
                  f'(first-fail {fmt_len(L_first)}); per-seed median {quartiles(per_seed)}; '
                  f'bootstrap shares {res[name]["boot_share"]}')
        # relative rule: the largest length scoring above RHO times the model's own score at the shortest length
        arr = arrays[m]['suite']
        pooled = np.nanmean(arr, axis=0)
        rel = eff_length(pooled, RHO * pooled[0])
        boot_rel = [eff_length(np.nanmean(arr[b], axis=0), RHO * np.nanmean(arr[b], axis=0)[0]) for b in boot_idx]
        res['relative'] = {'tau': RHO * float(pooled[0]), 'L': rel,
                           'boot_share': {fmt_len(L): float(np.mean(np.array(boot_rel) == L)) for L in [0] + LENGTHS}}
        print(f'  relative rule ({RHO} x own 1k score = {RHO * pooled[0]:.3f}): L_eff {fmt_len(rel)}; '
              f'bootstrap shares {res["relative"]["boot_share"]}')
        # drop of the suite from 1k to 32k
        res['drop'] = float((pooled[0] - pooled[-1]) / pooled[0])
        print(f'  suite relative drop 1k -> 32k: {res["drop"]:.3f}')

        # 5. Proposition 3 against the per-seed benchmarks: P(L <= l_j) = prod_{k>j} (1 - pi_k), with pi_k the share
        #    of seeds whose seven-example score at l_k exceeds tau (the observed marginals), and P(first-fail >= l_j)
        arr = arrays[m]['suite']
        pi = [float(np.mean(arr[:, k] > tau)) for k in range(len(LENGTHS))]
        pred = {fmt_len(LENGTHS[j]): float(np.prod([1 - pi[k] for k in range(j + 1, len(LENGTHS))]))
                for j in range(len(LENGTHS))}
        emp = {fmt_len(L): float(np.mean(np.array(res['suite']['per_seed']) <= L)) for L in LENGTHS}
        pred_ff = {fmt_len(LENGTHS[j]): float(np.prod(pi[:j + 1])) for j in range(len(LENGTHS))}
        emp_ff = {fmt_len(L): float(np.mean(np.array(res['suite']['per_seed_first']) >= L)) for L in LENGTHS}
        res['prop3'] = {'pi': pi, 'pred_cdf': pred, 'emp_cdf': emp, 'pred_ff': pred_ff, 'emp_ff': emp_ff}
        print(f'  share of seeds passing at each length {[round(p, 3) for p in pi]}')
        print(f'  P(L_eff <= l): product {[round(v, 3) for v in pred.values()]}; observed {[round(v, 3) for v in emp.values()]}')
        print(f'  P(L_ff >= l): product {[round(v, 3) for v in pred_ff.values()]}; observed {[round(v, 3) for v in emp_ff.values()]}')

        # 6. multi-query: all four vs recall^4
        mq = arrays[m]['mq_niah']
        allc = np.nanmean(mq == 1.0, axis=0)
        rec = np.nanmean(mq, axis=0)
        res['mq'] = {'all': allc.tolist(), 'recall': rec.tolist(), 'recall4': (rec ** 4).tolist()}
        print(f'  mq all-four {[round(x, 3) for x in allc]}; recall^4 {[round(x, 3) for x in rec ** 4]}')

        # 7. QA with documents against closed book, paired by question
        qa, qc = arrays[m]['qa'], arrays[m]['qa_closed']
        res['qa'] = {'with': np.nanmean(qa, axis=0).tolist(), 'closed': np.nanmean(qc, axis=0).tolist(),
                     'only_with': np.nansum((qa == 1) & (qc == 0), axis=0).tolist(),
                     'only_closed': np.nansum((qa == 0) & (qc == 1), axis=0).tolist()}
        print(f'  qa with docs {[round(x, 3) for x in res["qa"]["with"]]}; closed {[round(x, 3) for x in res["qa"]["closed"]]}')

        # 8. needle depth and strict rule
        rows = runs[m]
        strict = {t: [float(np.mean([rows[(s, t, L)]['strict'] for s in SEEDS if (s, t, L) in rows]))
                      for L in LENGTHS] for t in ['niah', 'mk_niah']}
        res['strict'] = strict
        fails = [(L, round(rows[(s, 'niah', L)]['meta']['depths'][0], 2), rows[(s, 'niah', L)]['output'][:40])
                 for L in LENGTHS for s in SEEDS if (s, 'niah', L) in rows and rows[(s, 'niah', L)]['score'] < 1]
        res['niah_fails'] = fails
        print(f'  strict rule niah {strict["niah"]}; mk {strict["mk_niah"]}; needle failures {fails}')
        # answers that ran to their generation budget (second-run records carry 'stopped')
        res['at_budget'] = {t: ([sum(1 for (s_, t_, L_), r in rows.items() if t_ == t and L_ == L and r.get('stopped') is False)
                                 for L in LENGTHS] if any('stopped' in r for (s_, t_, L_), r in rows.items() if t_ == t)
                                else None) for t in TASKS + ['qa_closed']}
        res['at_budget_wrong'] = {t: sum(1 for (s_, t_, L_), r in rows.items()
                                         if t_ == t and r.get('stopped') is False and r['score'] < 1)
                                  for t in TASKS + ['qa_closed']}
        print(f'  answers that reached the budget: {res["at_budget"]}; of them not fully right: {res["at_budget_wrong"]}')
        res['tasks'] = {t: np.nanmean(arrays[m][t], axis=0).tolist() for t in TASKS + ['qa_closed']}
        res['task_se'] = {t: (np.nanstd(arrays[m][t], axis=0, ddof=1) / np.sqrt(30)).tolist() for t in TASKS}
        out['models'][m] = res

    # sensitivity of the effective length to the threshold
    taus = [round(x, 3) for x in np.linspace(0.30, 1.0, 71)]
    out['sensitivity'] = {'tau': taus, 'models': {m: {k: [eff_length(out['models'][m][k]['pooled'], t) for t in taus]
                                                       for k in ['suite', 'niah']} for m in out['models']}}
    budget1(out)
    ruler_checks(out)
    (DATA / 'summary.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print('\nwrote', DATA / 'summary.json')
    page_checks(out, arrays, runs)


# ---------------------------------------------------------------- the first run, with smaller generation budgets

def budget1(out):
    """The same examples answered with the first run's budgets (runs-<model>-budget1.jsonl.gz): task means, suite,
    and effective lengths under the same preregistered rule (threshold from that run's own 0.5B suite at 1k)."""
    runs = {m: load(m, '-budget1') for m in MODELS}
    runs = {m: r for m, r in runs.items() if r}
    if PREREGISTERED[0] not in runs:
        return
    res = {}
    for m, rows in runs.items():
        tasks = {t: score_array(rows, t) for t in TASKS + ['qa_closed']}
        suite = np.mean([tasks[t] for t in TASKS], axis=0)
        res[m] = {'tasks': {t: np.nanmean(a, axis=0).tolist() for t, a in tasks.items()},
                  'suite': np.nanmean(suite, axis=0).tolist(),
                  'mq_all': np.nanmean(tasks['mq_niah'] == 1.0, axis=0).tolist(),
                  'mq_recall4': (np.nanmean(tasks['mq_niah'], axis=0) ** 4).tolist()}
    tau = res[PREREGISTERED[0]]['suite'][LENGTHS.index(PREREGISTERED[1])]
    print(f'\nFirst run (smaller budgets): threshold {tau:.4f}')
    trunc_path = DATA / 'budget1-truncation.json'
    trunc = json.loads(trunc_path.read_text(encoding='utf-8')) if trunc_path.exists() else {}
    for m, r in res.items():
        r['L_max'] = eff_length(r['suite'], tau)
        r['L_first'] = eff_length(r['suite'], tau, 'first')
        r['L_rel'] = eff_length(r['suite'], RHO * r['suite'][0])
        r['truncation'] = trunc.get(m, {})
        print(f'  {LABEL[m]} suite {[round(x, 3) for x in r["suite"]]}: L_eff {fmt_len(r["L_max"])}, first-fail '
              f'{fmt_len(r["L_first"])}, relative {fmt_len(r["L_rel"])}')
        print(f'    mq all four {[round(x, 3) for x in r["mq_all"]]}; recall^4 {[round(x, 3) for x in r["mq_recall4"]]}')
        for t in ['mv_niah', 'mq_niah', 'cwe']:
            c = r['truncation'].get(t, {})
            print(f'    {t}: means {[round(x, 3) for x in r["tasks"][t]]}; at budget {c.get("at_budget")} of '
                  f'{c.get("answers")}, of which wrong {c.get("at_budget_and_wrong")}')
    out['budget1'] = {'tau': tau, 'models': res}


# ---------------------------------------------------------------- every run number the page states

PAGE_TABLES = {   # model: task rows of the article's tables, 1k..32k, three decimals
    '0.5b': {
        'niah': [1.000, 1.000, 1.000, 0.967, 1.000, 1.000],
        'mk_niah': [0.967, 1.000, 1.000, 0.867, 0.933, 0.767],
        'mv_niah': [0.942, 0.950, 0.958, 0.900, 0.850, 0.758],
        'mq_niah': [0.883, 0.900, 0.875, 0.775, 0.767, 0.608],
        'vt': [0.847, 0.867, 0.727, 0.800, 0.580, 0.347],
        'cwe': [0.300, 0.107, 0.063, 0.003, 0.010, 0.003],
        'qa': [0.600, 0.767, 0.667, 0.667, 0.567, 0.433],
        'suite': [0.791, 0.799, 0.756, 0.711, 0.672, 0.560],
        'qa_closed': [0.000, 0.100, 0.100, 0.100, 0.133, 0.200],
    },
    '1.5b': {
        'niah': [1.000, 1.000, 1.000, 1.000, 1.000, 1.000],
        'mk_niah': [1.000, 0.967, 1.000, 0.933, 1.000, 0.967],
        'mv_niah': [0.975, 0.967, 0.900, 0.833, 0.692, 0.825],
        'mq_niah': [1.000, 1.000, 0.975, 0.983, 0.958, 0.967],
        'vt': [0.973, 0.967, 0.933, 0.920, 0.933, 0.940],
        'cwe': [0.530, 0.257, 0.093, 0.020, 0.010, 0.013],
        'qa': [0.867, 0.967, 0.733, 0.700, 0.800, 0.733],
        'suite': [0.906, 0.875, 0.805, 0.770, 0.770, 0.778],
        'qa_closed': [0.033, 0.100, 0.133, 0.133, 0.267, 0.133],
    },
    '3b': {
        'niah': [1.000, 1.000, 1.000, 1.000, 1.000, 1.000],
        'mk_niah': [1.000, 1.000, 1.000, 1.000, 0.967, 0.967],
        'mv_niah': [0.975, 0.992, 1.000, 0.975, 0.958, 0.908],
        'mq_niah': [1.000, 0.967, 0.983, 1.000, 0.983, 0.967],
        'vt': [1.000, 1.000, 0.993, 1.000, 0.993, 0.940],
        'cwe': [0.827, 0.447, 0.217, 0.067, 0.010, 0.003],
        'qa': [0.933, 0.867, 0.800, 0.900, 0.733, 0.633],
        'suite': [0.962, 0.896, 0.856, 0.849, 0.806, 0.774],
        'qa_closed': [0.033, 0.100, 0.100, 0.167, 0.200, 0.100],
    },
}
PAGE_EFF = {   # model: (needle L_eff, suite L_eff, first-fail, relative, {bootstrap share}, per-seed median, IQR)
    '0.5b': ('32k', '2k', '<1k', '4k', {'2k': 0.64, '<1k': 0.24, '1k': 0.10}, '4k', ('2k', '8k')),
    '1.5b': ('32k', '4k', '4k', '2k', {'4k': 0.41, '32k': 0.30, '2k': 0.19}, '32k', ('16k', '32k')),
    '3b': ('32k', '16k', '16k', '2k', {'16k': 0.62, '8k': 0.20, '32k': 0.19}, '32k', ('16k', '32k')),
}
PAGE_PROP3 = {   # model: (rule, predicted, observed), 1k..32k
    '0.5b': ('cdf', [0.093, 0.311, 0.583, 0.833, 1.0, 1.0], [0.1, 0.333, 0.533, 0.833, 1.0, 1.0]),
    '1.5b': ('ff', [0.967, 0.902, 0.662, 0.375, 0.187, 0.112], [0.967, 0.9, 0.667, 0.333, 0.133, 0.067]),
}
PAGE_QA_COUNTS = {'0.5b': (98, 6), '1.5b': (125, 5), '3b': (128, 3)}   # right only with documents, only without
PAGE_QA_RANGES = {'0.5b': ((0, 20), (43, 77)), '1.5b': ((3, 27), (70, 97)), '3b': ((3, 20), (63, 93))}   # percent
PAGE_DROP = {'0.5b': 0.29, '1.5b': 0.14, '3b': 0.20}
PAGE_FIRST_RUN = {'0.5b': '2k', '1.5b': '32k', '3b': '32k'}   # suite, RULER's rule, first run's own threshold


def r3(x):
    return round(float(x) + 1e-12, 3)


def page_checks(out, arrays, runs):
    print('\nPage checks')
    assert r3(out['tau']) == 0.791
    for m, rows in PAGE_TABLES.items():
        res = out['models'][m]
        for t, want in rows.items():
            got = res['suite']['pooled'] if t == 'suite' else res['tasks'][t]
            assert [r3(x) for x in got] == want, (m, t, [r3(x) for x in got])
        needle, suite, ff, rel, boot, med, iqr = PAGE_EFF[m]
        assert fmt_len(res['niah']['L_max']) == needle and fmt_len(res['suite']['L_max']) == suite
        assert fmt_len(res['suite']['L_first']) == ff and fmt_len(res['relative']['L']) == rel
        for k, v in boot.items():
            assert round(res['suite']['boot_share'][k], 2) == v, (m, k, res['suite']['boot_share'][k])
        q = res['suite']['per_seed_q']
        assert (fmt_len(int(q[0])), fmt_len(int(q[1])), fmt_len(int(q[2]))) == (med, *iqr), (m, q)
        if m in PAGE_PROP3:
            rule, pred, obs = PAGE_PROP3[m]
            p = res['prop3']
            gp, go = (p['pred_cdf'], p['emp_cdf']) if rule == 'cdf' else (p['pred_ff'], p['emp_ff'])
            assert [r3(x) for x in gp.values()] == pred and [r3(x) for x in go.values()] == obs, (m, gp, go)
        ow, oc = PAGE_QA_COUNTS[m]
        assert sum(res['qa']['only_with']) == ow and sum(res['qa']['only_closed']) == oc
        (c0, c1), (w0, w1) = PAGE_QA_RANGES[m]
        assert (round(100 * min(res['qa']['closed'])), round(100 * max(res['qa']['closed']))) == (c0, c1)
        assert (round(100 * min(res['qa']['with'])), round(100 * max(res['qa']['with']))) == (w0, w1)
        assert round(res['drop'], 2) == PAGE_DROP[m]
        assert res['strict']['niah'] == res['tasks']['niah'] and res['strict']['mk_niah'] == res['tasks']['mk_niah']
        assert fmt_len(out['budget1']['models'][m]['L_max']) == PAGE_FIRST_RUN[m]
        # common words: about a third (0.5B) or half (others) of the 1k score at 2k; at most 0.067 from 8k on
        cwe = res['tasks']['cwe']
        assert max(cwe[3:]) <= 0.0671
    se_all = [x for m in out['models'] for x in out['models'][m]['suite']['se']]
    assert round(min(se_all), 3) == 0.007 and round(max(se_all), 3) == 0.018
    # needle: 539 of 540; the 0.5B miss at 8k, depth 0.52, answer 203235 for 2032235
    fails = {m: out['models'][m]['niah_fails'] for m in out['models']}
    assert len(fails['0.5b']) == 1 and tuple(fails['0.5b'][0][:2]) == (8000, 0.52) and '203235' in fails['0.5b'][0][2]
    assert fails['1.5b'] == [] and fails['3b'] == []
    # larger models' variable tracking and multi-query above 0.9 at every length
    for m in ['1.5b', '3b']:
        assert min(out['models'][m]['tasks']['vt']) > 0.9 and min(out['models'][m]['tasks']['mq_niah']) > 0.9
    # multi-query: 1.5B and 3B within 0.011 of recall^4 except 3B at 2k (above); 0.5B below at five of six
    for m in ['1.5b', '3b']:
        mq = out['models'][m]['mq']
        off = [k for k in range(6) if abs(mq['all'][k] - mq['recall4'][k]) > 0.011]
        assert off == ([1] if m == '3b' else []), (m, off)
    mq3 = out['models']['3b']['mq']
    assert (r3(mq3['all'][1]), r3(mq3['recall4'][1])) == (0.967, 0.873) and mq3['all'][1] > mq3['recall4'][1]
    assert (r3(mq3['all'][-1]), r3(mq3['recall4'][-1])) == (0.867, 0.873)
    mq5 = out['models']['0.5b']['mq']
    assert sum(a < f for a, f in zip(mq5['all'], mq5['recall4'])) == 5
    assert (r3(mq5['all'][-1]), r3(mq5['recall4'][-1])) == (0.033, 0.137)
    # first run: 3B multi-query all-four 0 at five lengths, floor 0.24 to 0.33; at 32k recall 0.717, floor 0.264
    b3 = out['budget1']['models']['3b']
    assert sum(x == 0 for x in b3['mq_all']) == 5
    assert (round(min(b3['mq_recall4']), 2), round(max(b3['mq_recall4']), 2)) == (0.24, 0.33)
    assert (r3(b3['tasks']['mq_niah'][-1]), b3['mq_all'][-1], r3(b3['mq_recall4'][-1])) == (0.717, 0.0, 0.264)
    assert round(out['budget1']['tau'], 3) == 0.728
    tr = out['budget1']['models']['3b']['truncation']['mq_niah']
    assert (tr['at_budget_and_wrong'], tr['answers']) == (179, 180)   # cut off and not fully right
    assert sum(out['budget1']['models']['3b']['truncation']['cwe'][k] for k in ['at_budget']) == 117
    # 1.5B suite from 8k on: 0.013 to 0.021 below the threshold; standard errors 0.014 to 0.016
    s15 = out['models']['1.5b']['suite']
    gaps = [out['tau'] - x for x in s15['pooled'][3:]]
    assert (round(min(gaps), 3), round(max(gaps), 3)) == (0.013, 0.021)
    assert (round(min(s15['se'][3:]), 3), round(max(s15['se'][3:]), 3)) == (0.014, 0.016)
    # Proposition 3 checked on all three models, both formulas: largest gap in binomial standard errors
    zmax = 0
    for m in out['models']:
        p = out['models'][m]['prop3']
        for a, b in [('pred_cdf', 'emp_cdf'), ('pred_ff', 'emp_ff')]:
            for k in p[a]:
                v = p[a][k] * (1 - p[a][k])
                if v > 0:
                    zmax = max(zmax, abs(p[a][k] - p[b][k]) / math.sqrt(v / 30))
    print(f'  Prop 3: largest gap {zmax:.2f} binomial se')
    assert zmax < 1.4
    ab = {m: {t: (sum(v) if v is not None else None) for t, v in out['models'][m]['at_budget'].items()}
          for m in out['models']}
    cap_table = {   # the page's table of answers that reached the cap, second run
        'mk_niah': (52, 7, 6), 'mv_niah': (86, 30, 4), 'mq_niah': (58, 0, 4), 'vt': (1, 0, 91), 'cwe': (0, 0, 1),
        'qa': (6, 1, 3), 'qa_closed': (49, 3, 4)}
    for t, want in cap_table.items():
        assert tuple(ab[m][t] for m in ['0.5b', '1.5b', '3b']) == want, (t, [ab[m][t] for m in ab])
    assert all(ab[m]['niah'] is None for m in ab)   # not recorded in the first run
    per = {m: out['models'][m]['at_budget'] for m in out['models']}
    assert (per['0.5b']['mv_niah'][0], per['0.5b']['mv_niah'][-1]) == (5, 26)
    assert (per['0.5b']['mk_niah'][0], per['0.5b']['mk_niah'][-1]) == (1, 15)
    assert (per['3b']['vt'][0], per['3b']['vt'][3], per['3b']['vt'][-1]) == (25, 26, 22)
    wr = {m: out['models'][m]['at_budget_wrong'] for m in out['models']}
    assert wr['3b']['vt'] == 6 and wr['1.5b']['mv_niah'] == 7
    # answers at 1k that define the threshold (0.5B, the seven suite tasks) and reached the cap
    assert sum(per['0.5b'][t][0] for t in TASKS if per['0.5b'][t] is not None) == 13
    s15p = out['models']['1.5b']['suite']['pooled']
    assert r3(s15p[2]) == 0.805 and round(s15p[2] - out['tau'], 3) == 0.014
    # 0.5B's 2k: 0.799 against 0.791, about 0.6 of a standard error (0.61)
    s05 = out['models']['0.5b']['suite']
    z05 = (s05['pooled'][1] - out['tau']) / s05['se'][1]
    print(f'  0.5B at 2k: {z05:.2f} se above the threshold')
    assert round(z05, 1) == 0.6
    # 1.5B gaps from 8k on in standard errors: 0.9 to 1.5
    zs = [(out['tau'] - x) / se for x, se in zip(s15['pooled'][3:], s15['se'][3:])]
    print(f'  1.5B gaps below the threshold in se: {[round(z, 2) for z in zs]}')
    assert round(min(zs), 1) == 0.9 and round(max(zs), 1) == 1.5
    # threshold resampled: 95% interval; shares with the threshold fixed; relative rule 0.5B; per-seed first-fail 3B
    assert (round(out['boot_tau_q'][0], 3), round(out['boot_tau_q'][2], 3)) == (0.765, 0.817)
    assert round(out['models']['3b']['suite']['boot_fixed_share']['16k'], 2) == 0.85
    rb = out['models']['0.5b']['relative']['boot_share']
    assert round(rb['4k'], 2) == round(rb['8k'], 2) == 0.49
    assert r3(out['models']['3b']['prop3']['emp_ff']['32k']) == 0.267
    # multi-query near the floor: below at 4 (1.5B) and 3 (3B) lengths, by at most 0.010
    for m, nb in [('1.5b', 4), ('3b', 3)]:
        mq = out['models'][m]['mq']
        gaps = [a - f for a, f in zip(mq['all'], mq['recall4'])]
        below = [g for g in gaps if g < -1e-9]
        assert len(below) == nb and round(-min(below), 3) <= 0.010, (m, gaps)
    # first run: multi-query cut and incomplete 493 of 540; multi-value at the cap 510, of them incomplete 203
    tr = {m: out['budget1']['models'][m]['truncation'] for m in out['budget1']['models']}
    assert sum(tr[m]['mq_niah']['at_budget_and_wrong'] for m in tr) == 493
    assert sum(tr[m]['mv_niah']['at_budget'] for m in tr) == 510
    assert sum(tr[m]['mv_niah']['at_budget_and_wrong'] for m in tr) == 203
    assert sum(tr[m]['niah']['at_budget_and_wrong'] for m in tr) == 0
    # power: 50% at 1.96 se, 80% with z = 0.84
    assert math.ceil((1.96 + 0.84) ** 2 * 0.0099 / 0.01 ** 2) == 777
    assert math.ceil((1.96 + 0.84) ** 2 * (0.7 * 0.3 + 0.8 * 0.2) / 0.1 ** 2) == 291
    assert 381 * 0.01 < 4   # expected failures at p = 0.99
    # Proposition 1 and problems
    assert round(1 - 0.05 ** (1 / 180), 3) == 0.017 and round(1 - 0.05 ** (1 / 180), 4) == 0.0165
    assert round(-math.log(0.05), 3) == 2.996
    assert round(0.99 ** 30, 3) == 0.740 and round(0.95 ** 30, 3) == 0.215
    assert math.ceil(1.96 ** 2 * 0.0099 / 0.01 ** 2) == 381
    assert math.ceil(1.96 ** 2 * (0.7 * 0.3 + 0.8 * 0.2) / 0.1 ** 2) == 143
    assert round(math.log(0.05) / math.log(0.99), 2) == 298.07
    assert round(1 - 0.7 ** 2, 2) == 0.51
    L, M, e = 20000, 4000, 50
    assert (M - 2 * e + 2, L - e + 1) == (3902, 19951) and round(3902 / 19951, 3) == 0.196
    assert (0.5 ** 4, round((1 + 0.5 ** 4) / 2, 3), round(0.75 ** 4, 3)) == (0.0625, 0.531, 0.316)
    sc = RULER_T3['GPT-4'][2]
    assert (round(sum(sc), 1), round(float(np.dot(range(1, 7), sc)), 1), round(float(np.dot(range(6, 0, -1), sc)), 1)) \
        == (549.5, 1869.8, 1976.7)
    assert (round(sum(sc) / 6, 2), round(wavg(sc), 2), round(wavg(sc, False), 2)) == (91.58, 89.04, 94.13)
    inc = sorted(RULER_T3, key=lambda m: -wavg(RULER_T3[m][2]))
    dec = sorted(RULER_T3, key=lambda m: -wavg(RULER_T3[m][2], False))
    print(f'  Qwen2 (72B) rank: decreasing {dec.index("Qwen2 (72B)") + 1}, increasing {inc.index("Qwen2 (72B)") + 1}')
    assert dec.index('Qwen2 (72B)') == 3 and inc.index('Qwen2 (72B)') == 8
    assert round(1.4 / out['ruler']['se_diff_points'], 1) == 2.3
    e90, e80 = out['ruler']['eff_90'], out['ruler']['eff_80']
    assert (e90['GPT-4'], e90['Llama3.1 (8B)'], e80['GPT-4']) == ('32K', '16K', '>128K')
    # fix round: answers per model; common words at 2k as a share of 1k; the 0.5B model's falls
    for m in runs:
        assert len(runs[m]) == 1440, (m, len(runs[m]))
    ratios = [out['models'][m]['tasks']['cwe'][1] / out['models'][m]['tasks']['cwe'][0] for m in MODELS]
    print(f'  common words, 2k as a share of 1k: {[round(r, 3) for r in ratios]}')
    assert [round(r, 3) for r in ratios] == [0.356, 0.484, 0.540], ratios   # from unrounded means (0.107/0.300 printed would give 0.357)
    t05 = out['models']['0.5b']['tasks']
    assert (r3(max(t05['vt'])), r3(t05['vt'][-1])) == (0.867, 0.347) and r3(t05['vt'][1]) == 0.867
    assert (r3(max(t05['qa'])), r3(t05['qa'][-1])) == (0.767, 0.433) and r3(t05['qa'][1]) == 0.767
    # common words: at most 0.217 from 4k on, at most 0.067 from 8k on, for every model
    assert r3(max(max(out['models'][m]['tasks']['cwe'][2:]) for m in MODELS)) == 0.217
    assert r3(max(max(out['models'][m]['tasks']['cwe'][3:]) for m in MODELS)) == 0.067
    print('  every run and worked-problem number on the page reproduces')


# ---------------------------------------------------------------- RULER's Table 3 (arXiv v3 = COLM 2024 version)

RULER_T3 = {   # model: (claimed, effective as printed, scores at 4K..128K)
    'Gemini-1.5-Pro': ('1M', '>128K', [96.7, 95.8, 96.0, 95.9, 95.9, 94.4]),
    'GPT-4': ('128K', '64K', [96.6, 96.3, 95.2, 93.2, 87.0, 81.2]),
    'Llama3.1 (70B)': ('128K', '64K', [96.5, 95.8, 95.4, 94.8, 88.4, 66.6]),
    'Qwen2 (72B)': ('128K', '32K', [96.9, 96.1, 94.9, 94.1, 79.8, 53.7]),
    'Command-R-plus (104B)': ('128K', '32K', [95.6, 95.2, 94.2, 92.0, 84.3, 63.1]),
    'GLM4 (9B)': ('1M', '64K', [94.7, 92.8, 92.1, 89.9, 86.7, 83.1]),
    'Llama3.1 (8B)': ('128K', '32K', [95.5, 93.8, 91.6, 87.4, 84.7, 77.0]),
    'GradientAI/Llama3 (70B)': ('1M', '16K', [95.1, 94.4, 90.8, 85.4, 80.9, 72.1]),
    'Mixtral-8x22B (39B/141B)': ('64K', '32K', [95.6, 94.9, 93.4, 90.9, 84.7, 31.7]),
    'Yi (34B)': ('200K', '32K', [93.3, 92.2, 91.3, 87.5, 83.2, 77.3]),
    'Phi3-medium (14B)': ('128K', '32K', [93.3, 93.2, 91.1, 86.8, 78.6, 46.1]),
    'Mistral-v0.2 (7B)': ('32K', '16K', [93.6, 91.2, 87.2, 75.4, 49.0, 13.8]),
    'LWM (7B)': ('1M', '<4K', [82.3, 78.4, 73.7, 69.1, 68.1, 65.0]),
    'DBRX (36B/132B)': ('32K', '8K', [95.1, 93.8, 83.6, 63.1, 2.4, 0.0]),
    'Together (7B)': ('32K', '4K', [88.2, 81.1, 69.4, 63.0, 0.0, 0.0]),
    'LongChat (7B)': ('32K', '<4K', [84.7, 79.9, 70.8, 59.3, 0.0, 0.0]),
    'LongAlpaca (13B)': ('32K', '<4K', [60.6, 57.0, 56.6, 43.6, 0.0, 0.0]),
}
RULER_LEN = ['4K', '8K', '16K', '32K', '64K', '128K']
RULER_TAU = 85.6
RULER_AVG = {'GPT-4': (91.6, 89.0, 94.1), 'Llama3.1 (8B)': (88.3, 85.4, 91.3), 'Yi (34B)': (87.5, 84.8, 90.1)}


def ruler_eff(scores, tau):
    passing = [i for i, s in enumerate(scores) if s > tau]
    if not passing:
        return '<4K'
    if len(passing) == len(scores):
        return '>128K'
    return RULER_LEN[max(passing)]


def wavg(scores, inc=True):
    w = np.arange(1, 7) if inc else np.arange(6, 0, -1)
    return float(np.dot(w, scores) / w.sum())


def ruler_checks(out):
    print('\nRULER Table 3 recomputed: effective length = largest length scoring above 85.6')
    for m, (claimed, printed, sc) in RULER_T3.items():
        mine = ruler_eff(sc, RULER_TAU)
        assert mine == printed, (m, mine, printed)
    print('  all 17 effective lengths reproduce the printed column')
    for m, (avg, inc, dec) in RULER_AVG.items():
        sc = RULER_T3[m][2]
        a, i, d = sum(sc) / 6, wavg(sc), wavg(sc, False)
        print(f'  {m}: Avg {a:.2f} wAvg(inc) {i:.2f} wAvg(dec) {d:.2f}')
        assert (round(a, 1), round(i, 1), round(d, 1)) == (avg, inc, dec)
    # how many printed effective lengths are short of the claimed length, and how many pass at 32K
    kval = {'<4K': 0, '4K': 4, '8K': 8, '16K': 16, '32K': 32, '64K': 64, '128K': 128, '>128K': 256,
            '200K': 200, '1M': 1000}
    short = [m for m, (c, e, _) in RULER_T3.items() if kval[e] < kval[c] and e != '>128K']
    at32 = [m for m, (c, e, _) in RULER_T3.items() if kval[e] >= 32]
    print(f'  effective length below the claimed length: {len(short)} of 17; passing at 32K: {len(at32)} of 17')
    assert len(short) == 16 and len(at32) == 10
    out['ruler_counts'] = {'short': len(short), 'at32': len(at32)}

    # Worked problem: GradientAI at 32K, 0.2 points below the threshold
    n = 13 * 500
    mu = 0.854
    se = math.sqrt(mu * (1 - mu) / n)
    se_diff = math.sqrt(2) * se
    z = 0.2 / 100 / se_diff
    print(f'  GradientAI 32K: bound on se {100 * se:.2f} points; se of a difference {100 * se_diff:.2f}; z = {z:.2f}')
    out['ruler'] = {'se_points': 100 * se, 'se_diff_points': 100 * se_diff, 'z': z}
    assert round(100 * se, 2) == 0.44 and round(100 * se_diff, 2) == 0.62 and round(z, 2) == 0.32
    # Effective lengths at thresholds 80 and 90 (Worked problem: the threshold decides)
    for t in (80.0, 90.0):
        effs = {m: ruler_eff(sc, t) for m, (_, _, sc) in RULER_T3.items()}
        out['ruler'][f'eff_{int(t)}'] = effs
        print(f'  threshold {t}: ' + ', '.join(f'{m.split(" ")[0]} {e}' for m, e in effs.items()))

    # Worked problems with exact arithmetic
    # rule of three: all n of n pass -> one-sided 95% upper bound on the failure rate 1 - 0.05**(1/n)
    for n_ in (30, 60, 500):
        ub = 1 - 0.05 ** (1 / n_)
        print(f'  all {n_} pass: 95% upper bound on failure rate {ub:.4f} (3/n = {3 / n_:.4f})')
    out['rule_of_three'] = {n_: 1 - 0.05 ** (1 / n_) for n_ in (30, 60, 500)}
    assert round(out['rule_of_three'][30], 4) == 0.0950
    # probability that 30 trials all pass at a true failure rate of 1% and 5%
    out['all_pass'] = {f: (1 - f) ** 30 for f in (0.01, 0.05)}
    print(f'  P(30 of 30 pass) at failure 1%: {out["all_pass"][0.01]:.3f}; at 5%: {out["all_pass"][0.05]:.3f}')
    # sample size to tell 0.99 from 1.00, and 0.95 from 0.99, at z = 1.96 (two-sided 5%), normal approximation
    for p1, p2 in [(0.99, 1.0), (0.95, 0.99), (0.70, 0.80)]:
        nn = 1.96 ** 2 * (p1 * (1 - p1) + p2 * (1 - p2)) / (p1 - p2) ** 2
        print(f'  separate {p1} from {p2}: about {math.ceil(nn)} examples per model')
    # Jensen check: E[p^4] >= (E p)^4 on a two-point example
    ps = np.array([1.0, 0.5])
    assert np.mean(ps ** 4) >= np.mean(ps) ** 4
    print(f'  two-point example: E[p^4] = {np.mean(ps ** 4):.4f} >= (E p)^4 = {np.mean(ps) ** 4:.4f}')


if __name__ == '__main__':
    main()
