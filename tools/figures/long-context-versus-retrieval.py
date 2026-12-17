"""Figures for the library article long-context-versus-retrieval.

Reads the raw outputs in tools/experiments/long-context/data/long-context-versus-retrieval/ (written by
long_context_versus_retrieval_run.py) and draws:

  accuracy-by-collection-size.svg  accuracy of each route against the number of passages in the collection
  tokens-and-accuracy.svg          accuracy against input tokens read per question (Qwen2.5-3B)
  prefill-time.svg                 measured prefill, cached-question and per-token decoding times against length
  break-even.svg                   input cost per question against collection length (Proposition 1)

Run with the system Python: python tools/figures/long-context-versus-retrieval.py
"""
import gzip
import json
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, plt, save  # noqa: E402

SLUG = 'long-context-versus-retrieval'
DATA = Path(__file__).resolve().parents[2] / 'tools' / 'experiments' / 'long-context' / 'data' / SLUG
MODELS = [('qwen2.5-3b', 'Qwen2.5-3B'), ('qwen2.5-1.5b', 'Qwen2.5-1.5B')]
SIZES = (1, 2, 4, 8)


def read(name):
    with gzip.open(DATA / name, 'rt', encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def per_run(model):
    runs = read(f'runs-{model}.jsonl.gz')
    perq = {r['qid']: r for r in read(f'perq-{model}.jsonl.gz')}
    by = {}
    for r in runs:
        by.setdefault((r['run'], r['m']), []).append(r)
    out = {m: {k: [] for k in ('closed', 'oracle', 'lc', 'bm25', 'dense', 'sr', 'tok_lc', 'tok_rag', 'tok_sr',
                                'n_pass')} for m in SIZES}
    for (run, m), rs in sorted(by.items()):
        n = len(rs)
        o = out[m]
        o['closed'].append(sum(perq[r['qid']]['closed_ok'] for r in rs) / n)
        o['oracle'].append(sum(perq[r['qid']]['oracle_ok'] for r in rs) / n)
        o['lc'].append(sum(r['lc_ok'] for r in rs) / n)
        o['bm25'].append(sum(r['bm25_ok'] for r in rs) / n)
        o['dense'].append(sum(r['dense_ok'] for r in rs) / n)
        o['sr'].append(sum(r['lc_ok'] if r['route_declined'] else r['route_ok'] for r in rs) / n)
        o['tok_lc'].append(np.mean([r['lc_prefix_tokens'] + r['lc_suffix_tokens'] for r in rs]))
        o['tok_rag'].append(np.mean([r['dense_tokens'] for r in rs]))
        o['tok_sr'].append(np.mean([r['route_tokens'] + (r['lc_prefix_tokens'] + r['lc_suffix_tokens']
                                     if r['route_declined'] else 0) for r in rs]))
        o['n_pass'].append(np.mean([r['n_passages'] for r in rs]))
    return out


def q(xs):
    a = np.asarray(xs, dtype=float)
    return np.median(a), np.percentile(a, 25), np.percentile(a, 75)


ROUTES = [('lc', 'whole collection', 0), ('bm25', 'BM25 top 5', 1), ('dense', 'dense top 5', 2),
          ('sr', 'Self-Route', 3)]


def fig_accuracy():
    models = [(m, lab) for m, lab in MODELS if (DATA / f'runs-{m}.jsonl.gz').exists()]
    if len(models) == 1:
        fig, ax = new(width=6.0, height=3.9)
        axes = [ax]
    else:
        fig, axes = new(width=7.4, height=3.9, ncols=len(models), sharey=True)
    for ax, (model, label) in zip(axes, models):
        d = per_run(model)
        x = np.array([np.median(d[m]['n_pass']) for m in SIZES])
        for key, name, ci in ROUTES:
            med = np.array([q(d[m][key])[0] for m in SIZES])
            lo = np.array([q(d[m][key])[1] for m in SIZES])
            hi = np.array([q(d[m][key])[2] for m in SIZES])
            ax.errorbar(x, med, yerr=[med - lo, hi - med], color=C.series[ci], marker='os^D'[ci], ms=4, lw=1.4,
                        capsize=2, label=name)
        for key, name in (('oracle', 'oracle'), ('closed', 'closed book')):
            v = np.median([np.median(d[m][key]) for m in SIZES])
            ax.axhline(v, color=C.muted, lw=0.9, ls=':')
            ax.text(x[-1], v + 0.012, name, color=C.muted, ha='right', va='bottom', fontsize=10)
        ax.set_xscale('log', base=2)
        ax.set_xticks(x)
        ax.set_xticklabels([f'{int(round(v))}' for v in x])
        ax.set_xlabel('passages in the collection')
        ax.set_title(label + '-Instruct')
        ax.set_ylim(0, 1)
    axes[0].set_ylabel('accuracy (median of 30 runs)')
    axes[0].legend(loc='upper left', ncol=2, fontsize=9, frameon=False)
    save(fig, SLUG, 'accuracy-by-collection-size.svg')


def fig_tokens():
    fig, ax = new(width=6.4, height=3.9)
    d = per_run('qwen2.5-3b')
    tok = {'lc': 'tok_lc', 'bm25': 'tok_rag', 'dense': 'tok_rag', 'sr': 'tok_sr'}
    for key, name, ci in ROUTES:
        xs = [np.median(d[m][tok[key]]) for m in SIZES]
        ys = [np.median(d[m][key]) for m in SIZES]
        ax.plot(xs, ys, color=C.series[ci], marker='os^D'[ci], ms=4, lw=1.4)
        ax.text(xs[-1] * 1.08, ys[-1], name, color=C.series[ci], va='center', fontsize=10)
        for m, xv, yv in zip(SIZES, xs, ys):
            if key in ('lc', 'sr'):
                ax.annotate(f'{20 * m}', (xv, yv), textcoords='offset points', xytext=(0, 6 if key == 'lc' else -13),
                            ha='center',
                            fontsize=9, color=C.muted)
    ax.set_xscale('log')
    ax.set_xlabel('input tokens read per question (median)')
    ax.set_ylabel('accuracy (median of 30 runs)')
    ax.set_xlim(right=ax.get_xlim()[1] * 3)
    ax.set_ylim(0.3, 0.6)
    save(fig, SLUG, 'tokens-and-accuracy.svg')


def fig_timing():
    fig, axes = new(width=9.0, height=3.6, ncols=3)
    fig.subplots_adjust(wspace=0.45)
    for ci, (model, label) in enumerate(MODELS):
        if not (DATA / f'timing-{model}.jsonl.gz').exists():
            continue
        rows = read(f'timing-{model}.jsonl.gz')
        ns = sorted({r['n'] for r in rows})
        med = {k: np.array([np.median([r[k] for r in rows if r['n'] == n]) for n in ns])
               for k in ('prefill_s', 'suffix_s', 'decode_s_per_token')}
        x = np.array(ns, dtype=float)
        A = np.stack([np.ones_like(x), x, x * x], axis=1)
        coef, *_ = np.linalg.lstsq(A, med['prefill_s'], rcond=None)
        xx = np.linspace(0, x.max(), 200)
        axes[0].plot(x / 1000, med['prefill_s'], 'o', color=C.series[ci], ms=4)
        axes[0].plot(xx / 1000, coef[0] + coef[1] * xx + coef[2] * xx * xx, color=C.series[ci], lw=1.2,
                     label=label)
        axes[0].plot(xx / 1000, coef[0] + coef[1] * xx, color=C.series[ci], lw=0.8, ls='--')
        axes[1].plot(x / 1000, med['suffix_s'] * 1000, 'o-', color=C.series[ci], ms=4, lw=1.2)
        axes[2].plot(x / 1000, med['decode_s_per_token'] * 1000, 'o-', color=C.series[ci], ms=4, lw=1.2)
    axes[0].set_title('prefill of n tokens')
    axes[0].set_ylabel('seconds')
    axes[1].set_title('32-token question,\nn tokens cached')
    axes[1].set_ylabel('milliseconds')
    axes[2].set_title('one decoded token,\nn tokens cached')
    axes[2].set_ylabel('milliseconds')
    for ax in axes:
        ax.set_xlabel('n (thousands of tokens)')
        ax.set_ylim(bottom=0)
    axes[0].legend(loc='upper left', fontsize=9, frameon=False)
    save(fig, SLUG, 'prefill-time.svg')


def fig_break_even():
    rs = read('runs-qwen2.5-3b.jsonl.gz')
    # the instruction-and-passages part of the retrieval prompt (median), and the question part of the LC prompt
    m_rag = float(np.median([r['dense_tokens'] - r['lc_suffix_tokens'] for r in rs]))
    omega, rho = 1.25, 0.05
    L = np.linspace(0, 40000, 400)
    fig, ax = new(width=6.6, height=3.9)
    ax.axhline(m_rag, color=C.series[1], lw=1.6)
    ax.text(40000, m_rag * 1.05, 'retrieval, top 5', color=C.series[1], ha='right', va='bottom', fontsize=10)
    for i, (Q, name) in enumerate([(1, 'Q = 1'), (10, 'Q = 10'), (10 ** 9, 'Q unlimited')]):
        y = (omega + (Q - 1) * rho) / Q * L
        ax.plot(L, y, color=C.series[0], lw=1.4, ls=['-', '--', ':'][i], label=f'whole collection, cached, {name}')
        be = Q * m_rag / (omega + (Q - 1) * rho)
        if be < 40000:
            ax.plot([be], [m_rag], 'o', color=C.series[0], ms=4)
    ax.legend(loc='lower right', fontsize=9, frameon=False)
    ax.set_ylim(0, 4.5 * m_rag)
    ax.set_xlim(0, 40000)
    ax.set_xlabel('cached prefix: instructions and collection (tokens)')
    ax.set_ylabel('input cost per question (tokens)')
    save(fig, SLUG, 'break-even.svg')


if __name__ == '__main__':
    fig_accuracy()
    fig_tokens()
    if any((DATA / f'timing-{m}.jsonl.gz').exists() for m, _ in MODELS):
        fig_timing()
    fig_break_even()
