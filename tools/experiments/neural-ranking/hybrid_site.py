# Site part of hybrid-retrieval.py, run inside it with --site (exec'd: uses its N, res, show, np, math).
# The pages of commit 5abda21 (rebuilt from git) through the ranker registry: judged shares, the judged topical
# comparison of the three rankers whose top 20s were pooled at that commit, known items and overlap.
import importlib as _il

_EVAL = N.ROOT / 'tools' / 'search' / 'eval'
if str(_EVAL) not in sys.path:
    sys.path.insert(0, str(_EVAL))
R = _il.import_module('rankers')
MT = _il.import_module('metrics')

# The pages are pinned at commit 5abda21, the commit at which the three rankers' top 20s were pooled and judged:
# later edits to any page (this article's own included) would otherwise move rankings off the judged pool.
PIN = '5abda217ba0c9799d579823b8bd748c0b1a656ef'
show(f'site: pages at {PIN[:7]}')
_t = time.perf_counter()
import subprocess as _sp
import tarfile as _tf
import io as _io
_W = _il.import_module('app.wiki')
_base = N.encode.CACHE / f'pages-{PIN[:12]}'
if not (_base / 'complete').exists():
    _tar = _sp.run(['git', 'archive', PIN, 'app/content/wiki', 'app/content/library'], cwd=N.ROOT,
                   capture_output=True, check=True).stdout
    with _tf.open(fileobj=_io.BytesIO(_tar)) as _t_:
        _t_.extractall(_base)
    (_base / 'complete').write_text(PIN, encoding='utf-8')
_saved = dict(_W.SECTIONS)
try:
    _W.SECTIONS.clear()
    _W.SECTIONS.update({'wiki': _base / 'app' / 'content' / 'wiki', 'library': _base / 'app' / 'content' / 'library'})
    pages_now = _W.Wiki(cache=None).all()
finally:
    _W.SECTIONS.clear()
    _W.SECTIONS.update(_saved)
site = {name: R.REGISTRY[name](pages_now) for name in ('baseline', 'dense-minilm', 'hybrid-rrf')}
slugs_now = {p['slug'] for p in pages_now}
res_site = {'pages': len(pages_now), 'passages': len(site['dense-minilm'].dense.passages),
            'library_pages': sum(1 for p in pages_now if p['section'] == 'library')}
print('pages', res_site['pages'], 'passages', res_site['passages'], f'({time.perf_counter() - _t:.0f} s to build)')

# Every judgment file is read at JPIN (d4d95d6, which corrected only the hybrid run's date in the records), so that
# later grades or re-pooling do not move the numbers; the pages are pinned at PIN (5abda21) above.
JPIN = 'd4d95d6e1f49744e79c91b09daaf76ab6cfaf5e8'
topical = MT.read_tsv(_EVAL / 'topical.tsv', at=JPIN)
qrels = MT.qrels(at=JPIN)
lists = {name: [site[name](q['query'], 100) for q in topical] for name in site}

def _j(lst, jd, k):
    return sum(1 for s in lst[:k] if s in jd) / k

for name in site:
    j10 = [_j(lists[name][i], qrels.get(q['qid'], {}), 10) for i, q in enumerate(topical)]
    j20 = [_j(lists[name][i], qrels.get(q['qid'], {}), 20) for i, q in enumerate(topical)]
    unj = sum(1 for i, q in enumerate(topical) for s in lists[name][i][:20] if s not in qrels.get(q['qid'], {}))
    res_site[f'{name}_J10'] = N.fmean(j10)
    res_site[f'{name}_J20'] = N.fmean(j20)
    res_site[f'{name}_unjudged20'] = unj
    print(f'{name:13s} J@10 {N.fmean(j10):.3f} J@20 {N.fmean(j20):.3f} unjudged pairs in top 20: {unj}')

ov = [len(set(lists['baseline'][i][:10]) & set(lists['dense-minilm'][i][:10])) for i in range(len(topical))]
jac = [len(set(lists['baseline'][i][:20]) & set(lists['dense-minilm'][i][:20])) /
       len(set(lists['baseline'][i][:20]) | set(lists['dense-minilm'][i][:20])) for i in range(len(topical))]
hb = [len(set(lists['baseline'][i][:10]) & set(lists['hybrid-rrf'][i][:10])) for i in range(len(topical))]
hd = [len(set(lists['dense-minilm'][i][:10]) & set(lists['hybrid-rrf'][i][:10])) for i in range(len(topical))]
res_site['topical_overlap10'] = N.fmean(ov)
res_site['topical_overlap10_zero'] = sum(1 for x in ov if x == 0)
res_site['topical_jaccard20'] = N.fmean(jac)
res_site['hybrid_shares_baseline10'] = N.fmean(hb)
res_site['hybrid_shares_dense10'] = N.fmean(hd)
print('topical: baseline and dense share', N.fmean(ov), 'of their top 10 (none for', res_site['topical_overlap10_zero'],
      'queries); Jaccard of top 20', N.fmean(jac), '; hybrid top 10 shares', N.fmean(hb), 'with baseline and', N.fmean(hd), 'with dense')
blen = [len(lists['baseline'][i]) for i in range(len(topical))]
res_site['baseline_short'] = sum(1 for x in blen if x < 20)
print('topical queries for which the baseline returns fewer than 20 pages:', res_site['baseline_short'])

known = [k for k in MT.read_tsv(_EVAL / 'known_items.tsv', at=JPIN) if k['slug'] in slugs_now]
res_site['known_n'] = len(known)
kr = {name: [] for name in site}
for k in known:
    for name in site:
        lst = site[name](k['query'], 100)
        kr[name].append(lst.index(k['slug']) + 1 if k['slug'] in lst else None)
for name in site:
    rr = [1 / r if r else 0.0 for r in kr[name]]
    res_site[f'{name}_mrr'] = N.fmean(rr)
    res_site[f'{name}_s1'] = N.fmean([1.0 if r == 1 else 0.0 for r in kr[name]])
    res_site[f'{name}_s10'] = N.fmean([1.0 if r and r <= 10 else 0.0 for r in kr[name]])
    res_site[f'{name}_s100'] = N.fmean([1.0 if r else 0.0 for r in kr[name]])
    print(f'{name:13s} known items: MRR {res_site[name + "_mrr"]:.3f} first {res_site[name + "_s1"]:.3f} '
          f'top10 {res_site[name + "_s10"]:.3f} top100 {res_site[name + "_s100"]:.3f}')
base_rr = [1 / r if r else 0.0 for r in kr['baseline']]
for name in ('dense-minilm', 'hybrid-rrf'):
    p = N.paired(base_rr, [1 / r if r else 0.0 for r in kr[name]])
    res_site[f'{name}_vs_baseline_rr'] = p
    print(name, 'minus baseline, reciprocal rank:', {k: (round(v, 4) if isinstance(v, float) else v) for k, v in p.items()})
for split in ('tune', 'held'):
    idx = [i for i, k in enumerate(known) if k['split'] == split]
    for name in site:
        res_site[f'{name}_mrr_{split}'] = N.fmean([1 / kr[name][i] if kr[name][i] else 0.0 for i in idx])
    print(split, len(idx), {name: round(res_site[f'{name}_mrr_{split}'], 3) for name in site})

# ---- the judged comparison (pool.tsv now holds all three rankers' top 20; qrels.tsv judges every pooled pair) --
_pool = MT.read_tsv(_EVAL / 'pool.tsv', at=JPIN)
_un = [r for r in _pool if r['slug'] not in qrels.get(r['qid'], {})]
res_site['pool_rows'] = len(_pool)
res_site['pool_unjudged'] = len(_un)
src = {'baseline': 0, 'dense-minilm': 0, 'hybrid-rrf': 0}
for r in _pool:
    for x in r['ranks'].split(','):
        if x and x.split(':')[0] in src:
            src[x.split(':')[0]] += 1
res_site['pool_by_ranker'] = src
_judges = {}
_raw = MT.read_tsv(_EVAL / 'qrels.tsv', at=JPIN)
for row in _raw:
    _judges[row['judge']] = _judges.get(row['judge'], 0) + 1
# pool rows: the three rankers' current top 20s, and rows kept from earlier pools
_top = {(q['qid'], s) for n in site for i, q in enumerate(topical) for s in lists[n][i][:20]}
res_site['pool_top20_pairs'] = len(_top)
res_site['pool_kept'] = sum(1 for r in _pool if (r['qid'], r['slug']) not in _top)
assert res_site['pool_kept'] == sum(1 for r in _pool if not r['ranks'])
_by_judge = {}
for row in _raw:
    _by_judge.setdefault((row['qid'], row['slug']), set()).add(row['judge'])
_outside = [r for r in _pool if not any(x.startswith('baseline:') for x in r['ranks'].split(','))]
res_site['outside_baseline'] = len(_outside)
res_site['outside_baseline_hybrid_judge'] = sum(1 for r in _outside if 'claude-sonnet-5-5-hybrid' in _by_judge.get((r['qid'], r['slug']), ()))
print('top-20 pairs', len(_top), 'kept', res_site['pool_kept'], '; outside baseline top 20:', len(_outside), 'graded by the hybrid batch:', res_site['outside_baseline_hybrid_judge'])
res_site['judges'] = _judges
print('pool rows', len(_pool), 'unjudged', len(_un), 'by ranker', src, 'judges', _judges)
# every ranker's current top 20 is in the pool and judged
for name in site:
    for i, q in enumerate(topical):
        jd = qrels.get(q['qid'], {})
        missing = [s for s in lists[name][i][:20] if s not in jd]
        res_site.setdefault(f'{name}_missing20', 0)
        res_site[f'{name}_missing20'] += len(missing)
print('unjudged pages in the current top 20s:', {n: res_site[f'{n}_missing20'] for n in site})
# evaluate.py's topical measures and paired bootstrap (metrics.topical, resample_index(10,000, seed 20261113))
_ev = _il.import_module('evaluate') if False else None
rows = {}
for name in site:
    rows[name] = []
    for i, q in enumerate(topical):
        if q['qid'] not in qrels:
            continue
        rows[name].append({**q, **MT.topical(lists[name][i], qrels[q['qid']])})
res_site['topical_n'] = len(rows['baseline'])
cmp = {}
for split in ('tune', 'held', 'all'):
    sel = {n: [r for r in rows[n] if split == 'all' or r['split'] == split] for n in site}
    idx = MT.resample_index(len(sel['baseline']), MT.RESAMPLES, MT.SEED)
    for n in site:
        for m in ('nDCG@10', 'R@20', 'J@10'):
            cmp[f'{n} {m} {split}'] = MT.ci([r[m] for r in sel[n]], idx)
    for n in ('dense-minilm', 'hybrid-rrf'):
        for m in ('nDCG@10', 'R@20', 'J@10'):
            cmp[f'{n} - baseline {m} {split}'] = MT.paired([r[m] for r in sel['baseline']], [r[m] for r in sel[n]], idx)
    cmp[f'n {split}'] = len(sel['baseline'])
res_site['judged'] = cmp
for k, v in cmp.items():
    print(f'  {k:40s} {v}')
# paired t-test and randomization test on nDCG@10 (all 60) as a second view
for n in ('dense-minilm', 'hybrid-rrf'):
    p = N.paired([r['nDCG@10'] for r in rows['baseline']], [r['nDCG@10'] for r in rows[n]])
    res_site[f'{n}_vs_baseline_ndcg_t'] = p
    print(n, 'paired t on nDCG@10:', {k: (round(v, 4) if isinstance(v, float) else v) for k, v in p.items()})
p = N.paired([r['nDCG@10'] for r in rows['dense-minilm']], [r['nDCG@10'] for r in rows['hybrid-rrf']])
res_site['hybrid_vs_dense_ndcg_t'] = p
print('hybrid minus dense:', {k: (round(v, 4) if isinstance(v, float) else v) for k, v in p.items()})
res['site'] = res_site

# ---- page checks (site) ----------------------------------------------------------------------------------------
eq(res_site['pages'], '743'); eq(res_site['passages'], '13,031'); assert res_site['passages'] * 384 * 4 == 20015616
chk.text(r'13{,}031 \times 384 \times 4 = 20{,}015{,}616')
chk(res_site['topical_overlap10'], '4.45'); assert res_site['topical_overlap10_zero'] == 1
chk(res_site['topical_jaccard20'], '0.336'); chk(res_site['hybrid_shares_baseline10'], '6.65')
chk(res_site['hybrid_shares_dense10'], '6.72')
eq(res_site['pool_rows'], '1,975'); assert res_site['pool_unjudged'] == 0
assert all(res_site[f'{n}_missing20'] == 0 for n in site) and all(v == 1200 for v in res_site['pool_by_ranker'].values())
J = res_site['judges']
eq(J['claude-sonnet-5-5-skim'], '1,199'); eq(J['mdb'], '150'); eq(J['claude-sonnet-5-5-full'], '150')
eq(J['claude-sonnet-5-5-refresh'], '95'); eq(J['claude-sonnet-5-5-hybrid'], '681')
assert J['claude-sonnet-5-5-skim'] + J['claude-sonnet-5-5-refresh'] + J['claude-sonnet-5-5-hybrid'] == res_site['pool_rows']
_sets = {r['name']: r['protocol'] for r in MT.read_tsv(_EVAL / 'judgment-sets.tsv', at=JPIN)}
assert 'exact agreement 0.68, quadratic-weighted kappa 0.85' in _sets['claude-sonnet-5-5-skim']
assert 'exact agreement 0.80, quadratic-weighted kappa 0.90' in _sets['claude-sonnet-5-5-hybrid']
assert 'most clear zeros judged from the opening, headings and passages located by search' in _sets['claude-sonnet-5-5-hybrid']
assert '24 zeros, 18 ones, 12 twos, 6 threes' in _sets['claude-sonnet-5-5-hybrid']
assert 'Five torn calls left at the higher grade were lowered' in _sets['claude-sonnet-5-5-hybrid']
_first = MT.read_tsv(_EVAL / 'pool.tsv', at='7f5ee41')
eq(len(_first), '1,200')
eq(res_site['pool_top20_pairs'], '1,910'); eq(res_site['pool_kept'], '65')
eq(res_site['outside_baseline'], '775'); eq(res_site['outside_baseline_hybrid_judge'], '676')
eq(cmp['n tune'], '29'); eq(cmp['n held'], '31'); eq(res_site['topical_n'], '60')
for n, shown in (('baseline', ('0.716', '0.664', '0.763', '0.707', '0.725', '0.831')),
                 ('dense-minilm', ('0.681', '0.631', '0.728', '0.634', '0.725', '0.807')),
                 ('hybrid-rrf', ('0.771', '0.728', '0.809', '0.744', '0.796', '0.894'))):
    a = cmp[f'{n} nDCG@10 all']
    vals = (a[0], a[1], a[2], cmp[f'{n} nDCG@10 tune'][0], cmp[f'{n} nDCG@10 held'][0], cmp[f'{n} R@20 all'][0])
    for v, s in zip(vals, shown):
        chk(v, s, n)
    assert cmp[f'{n} J@10 all'][0] == 1.0
# the orchestrator's evaluate.py --compare run, reproduced (difference, interval, P(<=0))
for key, shown in (('dense-minilm - baseline nDCG@10 all', ('-0.035', '-0.084', '0.015', '0.914')),
                   ('dense-minilm - baseline nDCG@10 tune', ('-0.073', '-0.155', '0.010', None)),
                   ('dense-minilm - baseline nDCG@10 held', ('0.001', '-0.052', '0.053', None)),
                   ('dense-minilm - baseline R@20 all', ('-0.025', '-0.090', '0.039', None)),
                   ('hybrid-rrf - baseline nDCG@10 all', ('0.055', '0.023', '0.087', '0.001')),
                   ('hybrid-rrf - baseline nDCG@10 tune', ('0.037', '-0.018', '0.087', None)),
                   ('hybrid-rrf - baseline nDCG@10 held', ('0.071', '0.037', '0.109', None)),
                   ('hybrid-rrf - baseline R@20 all', ('0.063', '0.021', '0.107', None))):
    d, lo, hi, ple0, nq = cmp[key]
    for v, s in zip((d, lo, hi, ple0), shown):
        if s is None:
            continue
        got = N.half_up(v, 3)
        assert got.lstrip('-') == s.lstrip('-') and (v < 0) == s.startswith('-'), (key, v, s)
        chk.text(('−' if s.startswith('-') else '+') + s.lstrip('-') if s != shown[3] else s, key)
p = res_site['hybrid-rrf_vs_baseline_ndcg_t']
chk(p['t'], '3.39'); chk(p['p'], '0.001'); eq(p['wins'], '41'); eq(p['losses'], '19')
p = res_site['dense-minilm_vs_baseline_ndcg_t']
chk(p['t'], '-1.37'); chk(p['p'], '0.17'); eq(p['wins'], '24'); eq(p['losses'], '36')
p = res_site['hybrid_vs_dense_ndcg_t']
chk(p['diff'], '0.090'); chk(p['t'], '6.32'); eq(p['wins'], '48'); eq(p['losses'], '12')
eq(res_site['known_n'], '200')
for name in site:
    for k, s in zip(('mrr', 's1', 's10', 's100'), {'baseline': ('0.941', '0.905', '1.000', '1.000'),
                                                     'dense-minilm': ('0.790', '0.695', '0.945', '1.000'),
                                                     'hybrid-rrf': ('0.914', '0.865', '1.000', '1.000')}[name]):
        chk(res_site[f'{name}_{k}'], s, f'{name} {k}')
p = res_site['dense-minilm_vs_baseline_rr']
chk(-p['diff'], '0.151'); chk(p['t'], '-6.57'); eq(p['wins'], '7'); eq(p['losses'], '55')
p = res_site['hybrid-rrf_vs_baseline_rr']
chk(-p['diff'], '0.027'); chk(p['t'], '-1.75'); chk(p['p'], '0.082'); eq(p['wins'], '12'); eq(p['losses'], '19')
res['site'] = res_site
