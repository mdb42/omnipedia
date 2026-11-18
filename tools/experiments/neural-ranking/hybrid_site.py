# Site part of hybrid-retrieval.py, run inside it with --site (exec'd: uses its N, res, show, np, math).
# The current pages through the ranker registry; measurements that pooling cannot bias.
import importlib as _il

_EVAL = N.ROOT / 'tools' / 'search' / 'eval'
if str(_EVAL) not in sys.path:
    sys.path.insert(0, str(_EVAL))
R = _il.import_module('rankers')
MT = _il.import_module('metrics')

show('site: current pages')
_t = time.perf_counter()
site = {name: R.build(name) for name in ('baseline', 'dense-minilm', 'hybrid-rrf')}
pages_now = R.pages()
slugs_now = {p['slug'] for p in pages_now}
res_site = {'pages': len(pages_now), 'passages': len(site['dense-minilm'].dense.passages),
            'library_pages': sum(1 for p in pages_now if p['section'] == 'library')}
print('pages', res_site['pages'], 'passages', res_site['passages'], f'({time.perf_counter() - _t:.0f} s to build)')

topical = MT.topical_set()
qrels = MT.qrels()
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

known = [k for k in MT.known_set() if k['slug'] in slugs_now]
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

# the pool as pool.py left it (run pool.py --ranker baseline --ranker dense-minilm --ranker hybrid-rrf first)
_pool = MT.read_tsv(_EVAL / 'pool.tsv')
_un = [r for r in _pool if r['slug'] not in qrels.get(r['qid'], {})]
_by = {'dense': 0, 'hybrid': 0, 'both': 0, 'baseline': 0, 'other': 0}
for r in _un:
    rk = {x.split(':')[0] for x in r['ranks'].split(',') if x}
    _by['baseline' if 'baseline' in rk else 'both' if rk == {'dense-minilm', 'hybrid-rrf'}
        else 'dense' if rk == {'dense-minilm'} else 'hybrid' if rk == {'hybrid-rrf'} else 'other'] += 1
res_site['pool'] = {'rows': len(_pool), 'unjudged': len(_un), **_by}
# does the pool hold every ranker's current top 20?
for name in site:
    for i, q in enumerate(topical):
        have = {r['slug'] for r in _pool if r['qid'] == q['qid']}
        assert set(lists[name][i][:20]) <= have, (name, q['qid'])
snap = set(json.loads((N.DENSE / 'data' / 'site_snapshot.json').read_text(encoding='utf-8'))['pages'])
b_unj = [(q['qid'], s) for i, q in enumerate(topical) for s in lists['baseline'][i][:20] if s not in qrels.get(q['qid'], {})]
res_site['baseline_unjudged_new_pages'] = sum(1 for _, s in b_unj if s not in snap)
print('pool', res_site['pool'], '; baseline unjudged pairs on pages newer than the snapshot:',
      res_site['baseline_unjudged_new_pages'], 'of', len(b_unj))

# page checks
eq(res_site['pages'], '743'); eq(res_site['passages'], '13,030'); assert res_site['passages'] * 384 * 4 == 20_014_080
chk.text(r'13{,}030 \times 384 \times 4 = 20{,}014{,}080')
chk(res_site['topical_overlap10'], '4.47'); assert res_site['topical_overlap10_zero'] == 1
chk(res_site['topical_jaccard20'], '0.337'); chk(res_site['hybrid_shares_baseline10'], '6.63')
chk(res_site['hybrid_shares_dense10'], '6.73')
chk(res_site['baseline_J10'], '0.960'); chk(res_site['dense-minilm_J10'], '0.600'); chk(res_site['hybrid-rrf_J10'], '0.863')
eq(res_site['baseline_unjudged20'], '97'); eq(res_site['dense-minilm_unjudged20'], '638'); eq(res_site['hybrid-rrf_unjudged20'], '375')
eq(res_site['baseline_unjudged_new_pages'], '40')
eq(res_site['baseline_unjudged20'] - res_site['baseline_unjudged_new_pages'], '57')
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
pl = res_site['pool']
assert pl['other'] == 0 and pl['dense'] + pl['hybrid'] + pl['both'] + pl['baseline'] == pl['unjudged']
for k, ph in (('rows', '1,974'), ('unjudged', '775'), ('dense', '364'), ('hybrid', '79'),
              ('both', '235'), ('baseline', '97')):
    eq(pl[k], ph, f'pool {k}')
res['site'] = res_site
