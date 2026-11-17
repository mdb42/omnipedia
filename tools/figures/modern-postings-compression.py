"""Figure for /library/modern-postings-compression: bits per posting by document-frequency band on
Reuters-21578 for five codes.

Run with the system python:  python tools/figures/modern-postings-compression.py
Reads tools/experiments/query-processing/data/compression_bands.json, which
tools/experiments/query-processing/modern-postings-compression.py writes (the same numbers as the
article's table).
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'modern-postings-compression'
PNG = os.environ.get('WIKIFIG_PNG')
data = json.loads((HERE.parent / 'experiments' / 'query-processing' / 'data' / 'compression_bands.json')
                  .read_text(encoding='utf-8'))
LABEL = {'vb': 'variable byte', 'gamma': 'gamma', 'bp128': 'binary packing (128)',
         'patched128': 'patched (128)', 'elias-fano': 'Elias–Fano'}
STYLE = {'vb': ('o', '-'), 'gamma': ('s', '--'), 'bp128': ('^', '-.'), 'patched128': ('D', ':'),
         'elias-fano': ('P', '-')}
bands = data['bands']
x = list(range(len(bands)))

fig, ax = new(7.4, 4.4)
for i, code in enumerate(data['codes']):
    y = [b['bits'][i] for b in bands]
    marker, ls = STYLE[code]
    ax.plot(x, y, color=C.series[i], marker=marker, ls=ls, lw=3 if code == 'elias-fano' else 2,
            markersize=8, label=LABEL[code], markeredgecolor=C.bg, markeredgewidth=1)
# direct labels at the right end, nudged apart
ends = sorted(((bands[-1]['bits'][i], code) for i, code in enumerate(data['codes'])))
ypos = []
for v, code in ends:
    yv = v if not ypos else max(v, ypos[-1] + 1.5)
    ypos.append(yv)
    ax.text(len(bands) - 1 + 0.12, yv, f'{LABEL[code]} {v:.2f}', va='center', ha='left', fontsize=11, color=C.text)
ef = data['codes'].index('elias-fano')
ga = data['codes'].index('gamma')
ax.annotate(f"{bands[0]['bits'][ef]:.2f}", (0, bands[0]['bits'][ef]), textcoords='offset points', xytext=(0, -16),
            ha='center', fontsize=11, color=C.text)
ax.annotate(f"{bands[0]['bits'][ga]:.2f}", (0, bands[0]['bits'][ga]), textcoords='offset points', xytext=(10, 0),
            ha='left', va='center', fontsize=11, color=C.text)
ax.set_xticks(x)
ax.set_xticklabels([f"{b['label'].replace(' or more', '+').replace(' to ', '–')}\n({b['share']:.0%})" for b in bands])
ax.set_xlim(-0.3, len(bands) - 1 + 1.75)
ax.set_ylim(0, 30)
ax.set_ylabel('bits per posting')
ax.set_xlabel('document frequency of the term (share of all postings)')
ax.legend(loc='upper right', fontsize=11)
ax.grid(axis='x', visible=False)
if PNG:
    fig.savefig(Path(PNG) / 'bits-per-posting-by-code.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'bits-per-posting-by-code.svg')
