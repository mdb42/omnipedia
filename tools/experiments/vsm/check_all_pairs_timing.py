"""Check every timing number that Finding Similar Documents (/library/document-similarity) states.

Reads the tracked record data/all_pairs_timing.json (written by all_pairs_timing.py on 20 December 2026 and copied
here by hand; all_pairs_timing.py never writes it by default) and asserts each number in the form the page prints it.
Writes nothing. Run from this directory or anywhere:  python check_all_pairs_timing.py
"""
import json
import math
from pathlib import Path

import numpy as np

D = json.loads((Path(__file__).resolve().parent / 'data' / 'all_pairs_timing.json').read_text(encoding='utf-8'))
SIZES = D['settings']['sizes']
METHODS = ('standard', 'parallel', 'sparse')
SEC = {n: D['sizes'][str(n)]['seconds'] for n in SIZES}
MED = {m: [SEC[n][m]['median'] for n in SIZES] for m in METHODS}


def f2(x):
    return f'{x:,.2f}'


def cell(n, m):
    s = SEC[n][m]
    return f"{f2(s['median'])} ({f2(s['min'])}–{f2(s['max'])})"


# Conditions of the measurement (the section's method paragraph).
assert SIZES == [1000, 2000, 3000, 4000, 5000, 15000, 30000]
st = D['settings']
assert (st['repeats_small'], st['repeats_large']) == (5, 5)
assert all(len(SEC[n][m]['runs']) == 5 for n in SIZES for m in METHODS)
assert st['scheme'] == 'tf-idf' and st['k'] == 10 and st['chunk_words'] == 50 and st['seed'] == 790
assert st['chunks_available'] == 42_711 and st['corpus'] == 'nltk gutenberg, all 18 texts' and st['stop_words'] == 33
mc, v = D['machine'], D['versions']
assert mc['cpu'] == 'Intel(R) Core(TM) i9-9900K CPU @ 3.60GHz' and mc['physical_cores'] == 8
assert mc['logical_cores'] == 16 and mc['workers'] == 16 and mc['platform'].startswith('Windows-10')
assert (v['python'], v['numpy'], v['scipy'], v['scikit-learn']) == ('3.11.0', '2.4.6', '1.17.1', '1.5.2')
assert D['started'].startswith('2026-12-20')

# The table, in the page's form: median (fastest-slowest), seconds, two decimals.
ROW = {n: tuple(cell(n, m) for m in METHODS) for n in SIZES}
assert ROW[1000] == ('0.57 (0.56–0.63)', '4.03 (3.98–4.08)', '0.05 (0.05–0.05)')
assert ROW[2000] == ('2.33 (2.32–2.36)', '4.35 (4.33–4.57)', '0.15 (0.14–0.16)')
assert ROW[3000] == ('5.48 (5.43–5.61)', '5.12 (5.08–5.25)', '0.31 (0.30–0.32)')
assert ROW[4000] == ('10.26 (10.11–10.44)', '6.03 (6.02–6.07)', '0.52 (0.50–0.56)')
assert ROW[5000] == ('16.63 (16.53–16.77)', '7.24 (7.21–7.65)', '0.80 (0.78–0.81)')
assert ROW[15000] == ('176.97 (162.61–179.94)', '35.34 (32.72–35.55)', '6.59 (6.57–7.04)')
assert ROW[30000] == ('714.55 (673.84–727.34)', '131.11 (124.80–134.13)', '27.27 (25.52–28.26)')

# Results paragraph: 715, 131 and 27 seconds at 30,000 documents; 449,985,000 pairs.
assert [f'{x:.0f}' for x in (MED['standard'][-1], MED['parallel'][-1], MED['sparse'][-1])] == ['715', '131', '27']
assert D['sizes']['30000']['pairs'] == 449_985_000

# Qualitative claims: sparse fastest at every size; the loop faster than the parallel version up to 2,000
# documents and slower from 3,000 on (crossover between 2,000 and 3,000).
for x, n in enumerate(SIZES):
    assert MED['sparse'][x] < min(MED['standard'][x], MED['parallel'][x]), n
assert [MED['parallel'][x] > MED['standard'][x] for x in range(len(SIZES))] == [True, True] + [False] * 5
assert D['summary']['parallel_overtakes_standard_between'] == [2000, 3000]

# Ratios in the prose.
assert f"{MED['standard'][-1] / MED['standard'][0]:,.0f}" == '1,259'            # time growth, loop
assert f"{(30000 * 29999) / (1000 * 999):.0f}" == '901'                          # growth in pairs
assert f"{MED['parallel'][0] - MED['standard'][0]:.1f}" == '3.5'                 # seconds longer at 1,000
assert f"{MED['parallel'][0] / MED['standard'][0]:.0f}" == '7'                   # seven times as long
assert f"{MED['standard'][-1] / MED['parallel'][-1]:.1f}" == '5.4'               # parallel speedup at 30,000
assert f"{MED['standard'][-1] / MED['sparse'][-1]:.0f}" == '26'                  # sparse over loop
assert f"{MED['parallel'][-1] / MED['sparse'][-1]:.1f}" == '4.8'                 # sparse over parallel

# Slopes of log median time against log N over the three largest sizes (the figure script prints the same).
SLOPE = {m: np.polyfit(np.log(SIZES[-3:]), np.log(MED[m][-3:]), 1)[0] for m in METHODS}
assert [f'{SLOPE[m]:.2f}' for m in METHODS] == ['2.10', '1.60', '1.97']
assert all(math.isclose(SLOPE[m], D['summary']['loglog_slope_largest_three'][m]) for m in METHODS)

# Pairs that share a term (timing section and memory section).
share = {n: D['sizes'][str(n)]['share_of_pairs_sharing_a_term'] for n in SIZES}
assert D['sizes']['30000']['pairs_sharing_a_term'] == 333_058_961
assert f'{100 * share[30000]:.1f}' == '74.0'
assert (f'{100 * min(share.values()):.1f}', f'{100 * max(share.values()):.1f}') == ('73.2', '74.4')
assert all(round(4 * s) == 3 for s in share.values())                           # about three pairs in four

# The three implementations agreed on the ten scores (asserted on every run by all_pairs_timing.py).
assert all(len(D['sizes'][str(n)]['top_k']) == 10 for n in SIZES)

print('all asserts pass')
