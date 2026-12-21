"""Run the Python code blocks of the library page computing-vector-scores and check their output.

The first block defines cosine_score; the second applies it to the running example. The
result must equal the term-at-a-time and document-at-a-time traces in running_example.py.
"""
import contextlib
import io
import re
from pathlib import Path

import running_example as rx

ROOT = Path(__file__).resolve().parents[3]
src = (ROOT / 'app' / 'content' / 'library' / 'computing-vector-scores.md').read_text(encoding='utf-8')
blocks = re.findall(r'```python\n(.*?)```', src, re.S)
assert len(blocks) == 2, len(blocks)
env = {}
out = io.StringIO()
with contextlib.redirect_stdout(out):
    for b in blocks:
        exec(b, env)
print(out.getvalue().strip())
top = env['cosine_score'](['best', 'car', 'insurance'], env['postings'], env['df'], env['lengths'], 4, k=2)
daat = rx.daat_trace(['best', 'car', 'insurance'])[-1][3]
expected = sorted(((d, s) for s, d in daat), key=lambda x: -x[1])
assert [d for d, _ in top] == [d for d, _ in expected]
assert all(abs(a[1] - b[1]) < 1e-12 for a, b in zip(top, expected))
print('code blocks agree with running_example.py:', [(d, round(s, 3)) for d, s in top])

# The first worked example: the four Arctic sentences, query `arctic climate warming`.
arc = rx.arctic_docs()
a_post, a_len = {}, {}
for d, counts in arc.items():
    for t, tf in counts.items():
        a_post.setdefault(t, []).append((d, tf))
    a_len[d] = sum((1 + rx.math.log10(tf)) ** 2 for tf in counts.values()) ** 0.5
a_df = {t: len(p) for t, p in a_post.items()}
a_top = env['cosine_score'](['arctic', 'climat', 'warm'], a_post, a_df, a_len, 4, k=4)
assert [d for d, _ in a_top][2:] == ['d4', 'd3'], a_top
assert abs(a_top[0][1] - a_top[1][1]) < 1e-12
print('Arctic example:', [(d, round(s, 3)) for d, s in a_top])
