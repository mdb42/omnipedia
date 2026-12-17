"""Every number on the library page compacting-conversation-history, from the recorded runs.

Standard library only (any Python 3.11+); a few seconds. Reads the files that compacting_conversation_history_run.py
writes to data/compacting-conversation-history/ and regenerates the conversations from their seeds with
compacting_conversation_history_convos.py. Prints each table and value the page states and asserts them; writes
data/compacting-conversation-history/summary.json for tools/figures/compacting-conversation-history.py.

    python compacting-conversation-history.py

Definitions (as on the page)
----------------------------
present   the fact's value occurs (normalized, convos.contains) in the memory: the summary or a kept message.
correct   the reader's answer contains the current value; stale: it contains the earlier value and not the current.
passes m  for a summary method, the number of compactions that have absorbed or carried the fact, counted from the
          compaction that first absorbed the message of its latest statement.
distance d  tokens (in the model's tokenizer, message lines as the runner counts them) after the fact's latest
          statement, to the end of the conversation.
Seed-level statistics: the 30 conversations are the 30 runs; a per-seed rate is computed for each, and the page reports
the median and interquartile range (quartiles by linear interpolation, as numpy's default).
"""
import gzip
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compacting_conversation_history_convos as cv  # noqa: E402

DATA = HERE / 'data' / 'compacting-conversation-history'
MODELS = ['q4', 'q15']
MODEL_NAME = {'q4': 'Qwen3-4B-Instruct-2507', 'q15': 'Qwen2.5-1.5B-Instruct'}
PROMPTS = ['generic', 'facts']
STRATS = ['recursive', 'recent']
SEEDS = list(range(30))
W = 1024
K_RECENT = 6


def quantile(xs, q):
    xs = sorted(xs)
    if not xs:
        return float('nan')
    pos = (len(xs) - 1) * q
    lo = math.floor(pos)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def miq(xs):
    return quantile(xs, 0.5), quantile(xs, 0.25), quantile(xs, 0.75)


def fmt(t, nd=3):
    return '%.*f [%.*f, %.*f]' % (nd, t[0], nd, t[1], nd, t[2])


def jl(path):
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        return [json.loads(x) for x in f]


CONVS = {s: cv.make_conversation(s) for s in SEEDS}


def load_model(mk):
    toks = json.load(gzip.open(DATA / ('tokens-%s.json.gz' % mk), 'rt', encoding='utf-8'))['tokens']
    toks = {int(k): v for k, v in toks.items()}
    comp = {}
    finals = {}
    for p in PROMPTS:
        path = DATA / ('compact-%s-%s.jsonl.gz' % (mk, p))
        if not path.exists():
            continue
        for r in jl(path):
            key = (r['strategy'] + '-' + p, r['seed'])
            if r.get('final'):
                finals[key] = r
            else:
                comp.setdefault(key, []).append(r)
    for k in comp:
        comp[k].sort(key=lambda r: r['n'])
    qa = jl(DATA / ('qa-%s.jsonl.gz' % mk)) if (DATA / ('qa-%s.jsonl.gz' % mk)).exists() else []
    return toks, comp, finals, qa


def s_conv(comps):
    """A conversation's summary length s: the median length of its summaries, in tokens (one definition throughout)."""
    return quantile([c['summary_tokens'] for c in comps], .5)


def s_policy(comp, meth):
    """A policy's s: the median over the 30 conversations of each conversation's s."""
    return quantile([s_conv(comp[(meth, s)]) for s in SEEDS], .5)


def distance(toks, msg):
    return sum(toks[msg + 1:])


def trajectory(comps, msg):
    """Presence of a value after each pass, for the message index `msg` that states it.

    Returns (first pass index into comps, list of summaries from that pass on)."""
    for i, c in enumerate(comps):
        if c['absorbed'][0] <= msg <= c['absorbed'][1]:
            return i, comps[i:]
    return None, []


def main():
    out = {'models': {}}
    for mk in MODELS:
        if not (DATA / ('tokens-%s.json.gz' % mk)).exists():
            continue
        toks, comp, finals, qa = load_model(mk)
        res = analyze(mk, toks, comp, finals, qa)
        out['models'][mk] = res
    lean = {}
    for mk, res in out['models'].items():
        m = {'compaction': res['compaction'], 'sticky': res['sticky'], 'passes': res['passes'],
             'fits': {meth: {w: {k: v for k, v in fv.items()} for w, fv in f.items()} for meth, f in res['fits'].items()}}
        if res['qa']:
            m['qa'] = {meth: {k: v for k, v in q.items()} for meth, q in res['qa'].items() if meth != 'rows'}
        lean[mk] = m
    with open(DATA / 'summary.json', 'w', encoding='utf-8') as f:
        json.dump({'W': W, 'models': lean}, f, indent=1, sort_keys=True)
    return out


def analyze(mk, toks, comp, finals, qa):
    print('=' * 100)
    print('model', mk, MODEL_NAME[mk])
    res = {}
    conv_tokens = [sum(toks[s]) for s in SEEDS]
    print('conversation tokens: median %.0f, range %d to %d' % (quantile(conv_tokens, .5), min(conv_tokens),
                                                               max(conv_tokens)))
    res['conv_tokens'] = conv_tokens
    methods = sorted({k[0] for k in comp})
    # ---- compaction statistics
    res['compaction'] = {}
    for meth in methods:
        ns = [len(comp.get((meth, s), [])) for s in SEEDS]
        stoks = [c['summary_tokens'] for s in SEEDS for c in comp.get((meth, s), [])]
        itoks = [c['input_tokens'] for s in SEEDS for c in comp.get((meth, s), [])]
        per_seed_s = [quantile([c['summary_tokens'] for c in comp[(meth, s)]], .5) for s in SEEDS]
        res['compaction'][meth] = {'n': miq(ns), 'n_total': sum(ns), 'summary_tokens': miq(per_seed_s), 'pooled_summary_tokens':
                                   miq(stoks), 'input_tokens_median': quantile(itoks, .5),
                                   'total_input': miq([sum(c['input_tokens'] for c in comp[(meth, s)]) for s in SEEDS])}
        print('%-18s compactions per conversation %s; summary tokens (per-seed median) %s; input tokens median %.0f'
              % (meth, fmt(miq(ns), 1), fmt(miq(per_seed_s), 1), quantile(itoks, .5)))
    # ---- presence trajectories
    res['traj'] = {}
    for meth in methods:
        rows = []   # (seed, key, kind, which, m_list of presence by pass)
        for s in SEEDS:
            comps = comp[(meth, s)]
            for f in CONVS[s]['facts']:
                vals = [('new', f['value'], f['latest_msg'])]
                if f['old']:
                    vals.append(('old', f['old'], f['msg_index'][0]))
                for which, val, msg in vals:
                    i0, seq = trajectory(comps, msg)
                    pres = [cv.contains(c['summary'], val) for c in seq]
                    rows.append({'seed': s, 'key': f['key'], 'kind': f['kind'], 'which': which, 'pres': pres,
                                 'd': distance(toks[s], msg), 'msg': msg})
        res['traj'][meth] = rows
    res['sticky'] = {}
    for meth in methods:
        same = tot = capped = 0
        counts = []
        for s in SEEDS:
            cs = comp[(meth, s)]
            for a, b in zip(cs, cs[1:]):
                tot += 1
                same += a['summary'].strip() == b['summary'].strip()
            capped += sum(c['summary_tokens'] >= 320 for c in cs)
            for c in cs:
                counts.append(sum(cv.contains(c['summary'], f['value']) for f in CONVS[s]['facts']))
        res['sticky'][meth] = {'same': same, 'pairs': tot, 'capped': capped,
                               'n': sum(len(comp[(meth, s)]) for s in SEEDS), 'max_facts': max(counts),
                               'mean_facts': sum(counts) / len(counts)}
        print('%-18s summaries identical to the previous: %d of %d; at the 320-token cap: %d of %d; current values '
              'held by a summary: mean %.2f, max %d' % (meth, same, tot, capped, res['sticky'][meth]['n'],
                                                         res['sticky'][meth]['mean_facts'], max(counts)))
    res['cost'] = cost(mk, toks, comp, methods)
    res['fits'] = {meth: survival(meth, res['traj'][meth], comp) for meth in methods}
    res['by_type'] = {}
    for meth in methods:
        bt = {}
        for typ in ('digits', 'words'):
            rr = [r for r in res['traj'][meth] if r['which'] == 'new' and r['pres'] and
                  (any(ch.isdigit() for ch in [f for f in CONVS[r['seed']]['facts'] if f['key'] == r['key']][0]['value'])
                   == (typ == 'digits'))]
            t1 = len(rr)
            k1 = sum(r['pres'][0] for r in rr)
            tc = kc = 0
            for r in rr:
                p = r['pres']
                if not p[0]:
                    continue
                for j in range(1, len(p)):
                    tc += 1
                    if p[j]:
                        kc += 1
                    else:
                        break
            bt[typ] = (k1, t1, kc, tc)
        res['by_type'][meth] = bt
        print('%-18s by value type: digits r1 %d/%d=%.3f, r %d/%d=%.3f; words r1 %d/%d=%.3f, r %d/%d=%.3f' % (
            meth, bt['digits'][0], bt['digits'][1], bt['digits'][0] / bt['digits'][1], bt['digits'][2],
            bt['digits'][3], bt['digits'][2] / max(1, bt['digits'][3]), bt['words'][0], bt['words'][1],
            bt['words'][0] / bt['words'][1], bt['words'][2], bt['words'][3], bt['words'][2] / max(1, bt['words'][3])))
    res['passes'] = {meth: passes_check(meth, res['traj'][meth], comp, toks) for meth in methods}
    res['lengths_by_pass'] = {meth: lengths_by_pass(comp, meth) for meth in methods}
    res['qa'] = qa_analysis(mk, toks, comp, finals, qa) if qa else None
    return res


def cost(mk, toks, comp, methods):
    """Tokens a model reads to reply to all 120 user messages: the memory plus the new message, summed; and the
    summarizer's input. Full history: every earlier message plus the new one."""
    out = {}
    full = []
    for s in SEEDS:
        t = toks[s]
        full.append(sum(sum(t[:2 * e + 1]) for e in range(len(t) // 2)))
    out['full'] = miq(full)
    for meth in methods:
        reads, summ = [], []
        for s in SEEDS:
            t = toks[s]
            cs = comp[(meth, s)]
            total = 0
            for e in range(len(t) // 2):
                u = 2 * e      # the user message being answered
                done = [c for c in cs if c['after_msg'] < u]
                if done:
                    c = done[-1]
                    total += c['summary_tokens'] + sum(t[c['absorbed'][1] + 1:u + 1])
                else:
                    total += sum(t[:u + 1])
            reads.append(total)
            summ.append(sum(c['input_tokens'] for c in cs))
        out[meth] = {'reads': miq(reads), 'summarizer_input': miq(summ)}
        print('%-18s tokens read to answer 120 messages %s; summarizer input %s; full history %s'
              % (meth, fmt(miq(reads), 0), fmt(miq(summ), 0), fmt(out['full'], 0)))
    return out


def runs_of(pres):
    """(successes before the first loss, lost?) for pass 1 and for later passes; and resurrections."""
    res = sum(1 for j in range(1, len(pres)) if pres[j] and not pres[j - 1])
    return res


def survival(meth, rows, comp):
    """Fit retention models to the trajectories of values (new values of all facts; old values separately)."""
    out = {}
    for which in ('new', 'old'):
        rr = [r for r in rows if r['which'] == which and r['pres']]
        if not rr:
            continue
        t = defaultdict(int)
        k = defaultdict(int)
        resur = 0
        carry = []        # (successes in carry passes, lost?) for values kept on pass 1
        for r in rr:
            p = r['pres']
            resur += runs_of(p)
            t[1] += 1
            if not p[0]:
                continue
            k[1] += 1
            c = 0
            lost = False
            for j in range(1, len(p)):
                t[j + 1] += 1
                if p[j]:
                    k[j + 1] += 1
                    c += 1
                else:
                    lost = True
                    break
            carry.append((c, lost))
        T1, K1 = t[1], k[1]
        Tc = sum(t[j] for j in t if j >= 2)
        Kc = sum(k[j] for j in k if j >= 2)
        r_all = (K1 + Kc) / (T1 + Tc)
        r1 = K1 / T1
        rc = Kc / Tc if Tc else float('nan')

        def ll_bern(kk, tt, p):
            if tt == 0:
                return 0.0
            a = kk * math.log(p) if kk else 0.0
            b = (tt - kk) * math.log(1 - p) if tt - kk else 0.0
            return a + b
        llA = ll_bern(K1 + Kc, T1 + Tc, r_all)
        llB = ll_bern(K1, T1, r1) + ll_bern(Kc, Tc, rc)
        # beta-geometric for the carry passes
        best = None
        for i in range(-30, 61):
            for jj in range(-30, 61):
                a, b = math.exp(i / 10), math.exp(jj / 10)
                ll = 0.0
                lb = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
                for c, lost in carry:
                    if lost:
                        ll += (math.lgamma(a + c) + math.lgamma(b + 1) - math.lgamma(a + b + c + 1)) - lb
                    else:
                        ll += (math.lgamma(a + c) + math.lgamma(b) - math.lgamma(a + b + c)) - lb
                if best is None or ll > best[0]:
                    best = (ll, a, b)
        llC = ll_bern(K1, T1, r1) + best[0]
        haz = {j: (k[j], t[j]) for j in sorted(t)}
        out[which] = {'n_values': len(rr), 'r_all': r_all, 'r1': r1, 'r_carry': rc, 'llA': llA, 'llB': llB,
                      'llC': llC, 'aicA': 2 - 2 * llA, 'aicB': 4 - 2 * llB, 'aicC': 6 - 2 * llC,
                      'beta': best[1:], 'hazard': haz, 'resurrections': resur, 'T1': T1, 'K1': K1, 'Tc': Tc,
                      'Kc': Kc}
        # per-seed r1, r_carry
        per = defaultdict(lambda: [0, 0, 0, 0])
        for r in rr:
            p = r['pres']
            q = per[r['seed']]
            q[0] += 1
            if p[0]:
                q[1] += 1
                for j in range(1, len(p)):
                    q[2] += 1
                    if p[j]:
                        q[3] += 1
                    else:
                        break
        out[which]['seed_r1'] = miq([q[1] / q[0] for q in per.values() if q[0]])
        out[which]['seed_rc'] = miq([q[3] / q[2] for q in per.values() if q[2]])
        print('%-18s %s values: %d; pass-1 retention r1 %.3f (%d/%d); carry retention r %.3f (%d/%d); '
              'single r %.3f; resurrections %d' % (meth, which, len(rr), r1, K1, T1, rc, Kc, Tc, r_all, resur))
        print('    log-lik A (one r) %.1f, B (r1, r) %.1f, C (r1, beta-mixed r; a=%.2f b=%.2f) %.1f; AIC %.1f %.1f %.1f'
              % (llA, llB, best[1], best[2], llC, out[which]['aicA'], out[which]['aicB'], out[which]['aicC']))
        print('    retention by pass: ' + ', '.join('%d: %d/%d=%.2f' % (j, a, b, a / b) for j, (a, b) in haz.items()))
        print('    per seed: r1 %s, r %s' % (fmt(out[which]['seed_r1']), fmt(out[which]['seed_rc'])))
    return out


def passes_check(meth, rows, comp, toks):
    """Proposition 1: observed passes against the lattice count.

    s is the conversation's median summary length (s_conv), v the median length of six messages. A fact whose
    message ends x tokens into the conversation is a late fact if x > s; for it the prediction is d/g (summary only) or
    (d - v)+/g_v (recent turns kept), and a hit is an observed m in {floor, ceil}. An early fact (x <= s) precedes the
    first compaction's phantom lattice point; under the proposition's idealization its count is exactly
    ceil((x + d - B)/g) (or /g_v), and a hit is an observed m within one of it."""
    res = {}
    for group in ('late', 'early'):
        res[group] = {'hits': 0, 'total': 0, 'naive_hits': 0, 'exact': 0}
    for r in rows:
        if r['which'] != 'new':
            continue
        sd = r['seed']
        s_ = s_conv(comp[(meth, sd)])
        v = 0.0 if meth.startswith('recursive') else quantile(
            [sum(toks[sd][i:i + K_RECENT]) for i in range(0, len(toks[sd]) - K_RECENT, 2)], .5)
        gap = W - s_ - v
        x = sum(toks[sd][:r['msg'] + 1])
        d = r['d']
        m = len(r['pres'])
        pred = max(0.0, d - v) / gap
        naive = m in (math.floor(pred), math.ceil(pred))
        if x > s_:
            g = res['late']
            hit = naive
            exact = naive
        else:
            g = res['early']
            e = max(0, math.ceil((x + d - W) / gap))
            hit = abs(m - e) <= 1
            exact = m == e
        g['total'] += 1
        g['hits'] += hit
        g['exact'] += exact
        g['naive_hits'] += naive
    late, early = res['late'], res['early']
    print('%-18s Proposition 1: late facts (x > s) with m in {floor, ceil} of the prediction: %d of %d; early facts '
          '(x <= s): %d, of which %d match ceil((x + d - B)/g) exactly and %d within one (the late-fact formula fits %d)'
          % (meth, late['hits'], late['total'], early['total'], early['exact'], early['hits'], early['naive_hits']))
    return {'late_hits': late['hits'], 'late_total': late['total'], 'early_total': early['total'],
            'early_exact': early['exact'], 'early_within1': early['hits'], 'early_naive': early['naive_hits']}


def lengths_by_pass(comp, meth):
    """Median summary length and cap hits at each pass (the n-th compaction of a conversation)."""
    by = defaultdict(list)
    for sd in SEEDS:
        for c in comp[(meth, sd)]:
            by[c['n']].append(c['summary_tokens'])
    out = {n: (quantile(v, .5), sum(t >= 320 for t in v), len(v)) for n, v in sorted(by.items())}
    print('%-18s summary length by pass (median, at the 320-token cap, n): %s' % (
        meth, '; '.join('%d: %.0f, %d/%d' % (n, *t) for n, t in out.items())))
    return out


def truncation_kept(toks):
    kept, size = [], 0
    for t in range(len(toks) - 2, -1, -2):
        add = toks[t] + toks[t + 1]
        if size + add > W:
            break
        kept = [t, t + 1] + kept
        size += add
    return kept


def qa_analysis(mk, toks, comp, finals, qa):
    ans = {(r['seed'], r['method'], r['key']): r['answer'] for r in qa}
    methods = sorted({r['method'] for r in qa})
    out = {}
    facts_rows = []
    for meth in methods:
        for s in SEEDS:
            conv = CONVS[s]
            if meth == 'full':
                summary, kept = '', list(range(len(conv['messages'])))
            elif meth == 'truncation':
                summary, kept = '', truncation_kept(toks[s])
            else:
                fr = finals[(meth, s)]
                summary, kept = fr['summary'], fr['kept']
            memtext = summary + '\n' + '\n'.join(conv['messages'][i]['content'] for i in kept)
            for f in conv['facts']:
                a = ans[(s, meth, f['key'])]
                correct = cv.contains(a, f['value'])
                stale = bool(f['old']) and cv.contains(a, f['old']) and not correct
                facts_rows.append({'method': meth, 'seed': s, 'key': f['key'], 'kind': f['kind'],
                                   'd': distance(toks[s], f['latest_msg']), 'present': cv.contains(memtext, f['value']),
                                   'old_present': bool(f['old']) and cv.contains(memtext, f['old']),
                                   'correct': correct, 'stale': stale, 'answer': a})
    for meth in methods:
        rows = [r for r in facts_rows if r['method'] == meth]
        o = {}
        for kind in ('all', 'once', 'updated', 'corrected', 'changed'):
            sel = [r for r in rows if kind == 'all' or r['kind'] == kind or
                   (kind == 'changed' and r['kind'] != 'once')]
            per = defaultdict(list)
            for r in sel:
                per[r['seed']].append(r)
            o[kind] = {'correct': miq([sum(x['correct'] for x in v) / len(v) for v in per.values()]),
                       'present': miq([sum(x['present'] for x in v) / len(v) for v in per.values()]),
                       'stale': miq([sum(x['stale'] for x in v) / len(v) for v in per.values()]),
                       'pooled_correct': sum(x['correct'] for x in sel) / len(sel)}
        pres = [r for r in rows if r['present']]
        absn = [r for r in rows if not r['present']]
        o['decomp'] = {'p_present': len(pres) / len(rows),
                       'a1': sum(r['correct'] for r in pres) / len(pres) if pres else float('nan'),
                       'a0': sum(r['correct'] for r in absn) / len(absn) if absn else float('nan'),
                       'n_present': len(pres), 'n_absent': len(absn),
                       'k1': sum(r['correct'] for r in pres), 'k0': sum(r['correct'] for r in absn)}
        bins = defaultdict(lambda: [0, 0, 0])
        for r in rows:
            b = int(r['d'] // 1024)
            bins[b][0] += r['correct']
            bins[b][1] += r['present']
            bins[b][2] += 1
        o['by_distance'] = {b: bins[b] for b in sorted(bins)}
        out[meth] = o
        print('%-18s correct %s | once %s | updated %s | corrected %s | stale (changed) %s'
              % (meth, fmt(o['all']['correct']), fmt(o['once']['correct']), fmt(o['updated']['correct']),
                 fmt(o['corrected']['correct']), fmt(o['changed']['stale'])))
        print('%-18s present %s; P(present) %.3f, a1 %.3f (%d/%d), a0 %.3f (%d/%d)'
              % ('', fmt(o['all']['present']), o['decomp']['p_present'], o['decomp']['a1'], o['decomp']['k1'],
                 o['decomp']['n_present'], o['decomp']['a0'], o['decomp']['k0'], o['decomp']['n_absent']))
        print('%-18s by distance (1,024-token bins, correct/present/n): ' % '' +
              ' '.join('%d:%d/%d/%d' % (b, *v) for b, v in o['by_distance'].items()))
    # per-conversation counts of correct answers, as a distribution (truncation's is nearly constant)
    for meth in methods:
        per = defaultdict(int)
        for r in facts_rows:
            if r['method'] == meth:
                per[r['seed']] += r['correct']
        dist = defaultdict(int)
        for sd in SEEDS:
            dist[per[sd]] += 1
        out[meth]['count_dist'] = dict(sorted(dist.items()))
        pooled = sum(r['correct'] for r in facts_rows if r['method'] == meth)
        out[meth]['pooled_correct_n'] = pooled
        print('%-18s conversations by number of correct answers (of 16): %s; pooled correct %d/480 = %.3f'
              % (meth, dict(sorted(dist.items())), pooled, pooled / 480))
    # changed facts: what the final memory holds
    for meth in methods:
        rows = [r for r in facts_rows if r['method'] == meth and r['kind'] != 'once']
        cat = {'new only': 0, 'old only': 0, 'both': 0, 'neither': 0}
        for r in rows:
            cat['both' if r['present'] and r['old_present'] else 'new only' if r['present'] else
                'old only' if r['old_present'] else 'neither'] += 1
        out[meth]['changed_memory'] = cat
        out[meth]['stale_pooled'] = (sum(r['stale'] for r in rows), len(rows))
        print('%-18s changed facts in the final memory: %s; stale answers %d of %d'
              % (meth, cat, sum(r['stale'] for r in rows), len(rows)))
    # Proposition 2: summary only against summary + recent, split at g = B - s
    for prompt in PROMPTS:
        a, b = 'recursive-' + prompt, 'recent-' + prompt
        if a not in methods or b not in methods:
            continue
        sbar = s_policy(comp, a)
        g = W - sbar
        split = {}
        pb_by = {(r['seed'], r['key']): r for r in facts_rows if r['method'] == b}
        for side, test in (('near', lambda d: d < g), ('far', lambda d: d >= g)):
            pa = [r for r in facts_rows if r['method'] == a and test(r['d'])]
            pb = [pb_by[(r['seed'], r['key'])] for r in pa]
            only_a = sum(x['present'] and not y['present'] for x, y in zip(pa, pb))
            only_b = sum(y['present'] and not x['present'] for x, y in zip(pa, pb))
            split[side] = (sum(r['present'] for r in pa), sum(r['present'] for r in pb), len(pa), only_a, only_b)
        out['prop2-' + prompt] = {'g': g, 'split': split}
        print('Proposition 2, %s prompt: s = %.1f, g = %.1f; facts with d < g: present %d (summary only) vs %d '
              '(summary + recent) of %d, in one only: %d vs %d; d >= g: %d vs %d of %d, in one only: %d vs %d'
              % (prompt, sbar, g, *split['near'], *split['far']))
    out['rows'] = facts_rows
    return out


def worked_problems(out):
    """Every number of the page's worked problems, recomputed and asserted."""
    print('=' * 100)
    print('Worked problems')
    q4 = out['models']['q4']
    toks = {s: json.load(gzip.open(DATA / 'tokens-q4.json.gz', 'rt', encoding='utf-8'))['tokens'][str(s)]
            for s in SEEDS}
    s_med = q4['compaction']['recursive-facts']['summary_tokens'][0]
    v_med = quantile([quantile([sum(toks[s][i:i + K_RECENT]) for i in range(0, len(toks[s]) - K_RECENT, 2)], .5)
                      for s in SEEDS], .5)
    s_r = round(s_med)
    v_r = round(v_med)
    g = W - s_r
    gv = g - v_r
    d = 3000
    m1, m2 = d / g, (d - v_r) / gv
    print('Problem 1: s = %d, v = %d, g = %d, g_v = %d; d = %d: E[m] = %.2f (summary only), %.2f (kept turns); '
          'crossover at d = %d' % (s_r, v_r, g, gv, d, m1, m2, g))
    msg_med = quantile([t for s in SEEDS for t in toks[s]], .5)
    ex_med = quantile([toks[s][i] + toks[s][i + 1] for s in SEEDS for i in range(0, len(toks[s]), 2)], .5)
    print('    a message has a median of %.0f tokens (an exchange %.0f): g = %.1f messages; 50 x 7260 = %d'
          % (msg_med, ex_med, g / msg_med, 50 * sum(range(1, 121))))
    assert (s_r, v_r) == (189, 150) and abs(m1 - 3.593) < 0.001 and abs(m2 - 4.161) < 0.001, (s_r, v_r, m1, m2)
    # Problem 2: memory length from the fitted later-pass retention
    f = q4['fits']['recursive-facts']['new']
    r, r1 = f['r_carry'], f['r1']
    lam = g / -math.log(r)
    half = lam * math.log(2)
    print('Problem 2: r = %d/%d = %.3f (-ln r = %.4f), r1 = %.3f, lambda = %.0f tokens, half-life %.0f tokens '
          '(%.1f messages of median length)' % (f['Kc'], f['Tc'], r, -math.log(r), r1, lam, half, half / msg_med))
    pred = {}
    for dd in (2000, 4000):
        mm = dd / g
        pred[dd] = r1 * r ** (mm - 1)
    # Jensen: m is floor or ceil of d/g, not d/g itself; r^(m-1) is convex in m, so averaging over the two values
    # gives more than plugging in the mean
    jen = {}
    for dd in (2000, 4000):
        mm = dd / g
        lo_, fr = math.floor(mm), mm - math.floor(mm)
        jen[dd] = r1 * ((1 - fr) * r ** (lo_ - 1) + fr * r ** lo_)
    print('    averaged over m in {floor, ceil}: at d = 2,000: %.3f; at 4,000: %.3f' % (jen[2000], jen[4000]))
    assert round(jen[2000], 3) == 0.645 and round(jen[4000], 3) == 0.329, jen
    rows = [x for x in q4['qa']['rows'] if x['method'] == 'recursive-facts']
    obs = {}
    for lo, hi in ((1536, 2560), (3584, 4608)):
        sel = [x for x in rows if lo <= x['d'] < hi]
        obs[(lo, hi)] = (sum(x['present'] for x in sel), len(sel))
    print('    predicted presence at d = 2,000: %.3f; at 4,000: %.3f; observed in [1536, 2560): %d/%d = %.3f; '
          'in [3584, 4608): %d/%d = %.3f' % (pred[2000], pred[4000], *obs[(1536, 2560)],
                                             obs[(1536, 2560)][0] / obs[(1536, 2560)][1], *obs[(3584, 4608)],
                                             obs[(3584, 4608)][0] / obs[(3584, 4608)][1]))
    assert (f['Kc'], f['Tc']) == (596, 789) and round(lam) == 2977 and round(half) == 2063
    assert round(pred[2000], 3) == 0.639 and round(pred[4000], 3) == 0.326
    assert obs[(1536, 2560)] == (66, 89) and obs[(3584, 4608)] == (28, 80)
    # Problem 3: the budget's floor on loss
    T1 = f['T1']
    ncomp = q4['compaction']['recursive-facts']['n_total']
    a = T1 / ncomp
    C = q4['sticky']['recursive-facts']['max_facts']
    floor = a * r1 / C
    print('Problem 3: a = %d/%d = %.2f facts absorbed per compaction, r1 = %.3f, C = %d: floor 1 - r >= %.3f, '
          'r <= %.3f; observed r = %.3f' % (T1, ncomp, a, r1, C, floor, 1 - floor, r))
    assert (T1, ncomp, C) == (455, 190, 15) and round(floor, 3) == 0.151 and round(r1, 3) == 0.945
    # Problem 4: a mixture of two kinds of fact
    S = [(0.9 ** m + 0.3 ** m) / 2 for m in range(5)]
    h = [S[m + 1] / S[m] for m in range(4)]
    print('Problem 4: S = %s; h = %s' % (', '.join('%.4f' % x for x in S), ', '.join('%.4f' % x for x in h)))
    assert [round(x, 4) for x in h] == [0.6, 0.75, 0.84, 0.8786]
    r_fit = (S[1] + S[2]) / (S[0] + S[1])
    print('    constant r fitted to passes 1 and 2: %.5f; predicts S(4) = %.4f against %.4f' % (r_fit, r_fit ** 4, S[4]))
    assert round(r_fit, 5) == 0.65625 and round(r_fit ** 4, 4) == 0.1855
    # Problem 5: stale memories
    cm = q4['qa']['recursive-facts']['changed_memory']
    n = sum(cm.values())
    q_new = (cm['new only'] + cm['both']) / n
    q_old = (cm['old only'] + cm['both']) / n
    print('Problem 5: changed facts %d: new only %d, old only %d, both %d, neither %d; q_new %.3f, q_old %.3f, '
          'independent prediction of old only %.3f = %.1f facts' % (n, cm['new only'], cm['old only'], cm['both'],
                                                                    cm['neither'], q_new, q_old,
                                                                    q_old * (1 - q_new), q_old * (1 - q_new) * n))
    assert cm == {'new only': 130, 'old only': 0, 'both': 17, 'neither': 93}
    assert round(q_old * (1 - q_new) * n, 1) == 6.6
    # Problem 6: what compaction saves
    c = q4['cost']
    print('Problem 6: tokens read, full history %.0f; summary only (facts) %.0f (%.1f%%), plus summarizer input %.0f'
          % (c['full'][0], c['recursive-facts']['reads'][0], 100 * c['recursive-facts']['reads'][0] / c['full'][0],
             c['recursive-facts']['summarizer_input'][0]))
    assert (round(c['full'][0]), round(c['recursive-facts']['reads'][0]), round(c['recursive-facts']['summarizer_input'][0])) \
        == (362382, 70158, 7048)


def page_asserts(out):
    """The run's other numbers on the page, asserted."""
    q4, q15 = out['models']['q4'], out['models']['q15']
    assert q4['qa']['truncation']['count_dist'] == {2: 7, 3: 23}
    assert q15['qa']['truncation']['count_dist'] == {1: 1, 2: 6, 3: 23}
    assert q4['qa']['prop2-facts']['split'] == {'near': (62, 67, 70, 3, 8), 'far': (200, 134, 410, 115, 49)}
    assert q4['qa']['prop2-generic']['split'] == {'near': (63, 62, 79, 9, 8), 'far': (73, 53, 401, 52, 32)}
    assert q15['qa']['prop2-facts']['split'] == {'near': (33, 46, 71, 5, 18), 'far': (19, 40, 409, 15, 36)}
    assert round(q4['qa']['prop2-facts']['g']) == 835
    p = {k: (v['late_hits'], v['late_total'], v['early_total']) for k, v in q4['passes'].items()}
    assert p == {'recent-facts': (456, 465, 15), 'recent-generic': (478, 479, 1), 'recursive-facts': (461, 466, 14),
                 'recursive-generic': (478, 478, 2)}, p
    p15 = {k: (v['late_hits'], v['late_total'], v['early_total']) for k, v in q15['passes'].items()}
    assert p15 == {'recent-facts': (460, 468, 12), 'recent-generic': (463, 477, 3), 'recursive-facts': (467, 469, 11),
                   'recursive-generic': (480, 480, 0)}, p15
    early = [(v['early_within1'], v['early_total']) for m in (q4, q15) for v in m['passes'].values()]
    assert all(a == b for a, b in early)
    assert (q4['passes']['recursive-facts']['early_exact'], q4['passes']['recursive-facts']['early_naive']) == (14, 12)
    lb = q4['lengths_by_pass']['recursive-facts']
    assert [round(lb[n][0]) for n in range(1, 8)] == [133, 160, 162, 187, 221, 250, 292]
    assert sum(lb[n][1] for n in lb) == 15 and [lb[n][1] for n in (1, 2, 3, 4)] == [0, 0, 0, 0]
    assert q4['qa']['full']['stale_pooled'] == (16, 240) and q15['qa']['full']['stale_pooled'] == (64, 240)
    assert q15['qa']['recursive-facts']['stale_pooled'] == (7, 240)
    pooled = {mk: {m: round(v['pooled_correct_n'] / 480, 3) for m, v in out['models'][mk]['qa'].items()
                   if isinstance(v, dict) and 'pooled_correct_n' in v} for mk in ('q4', 'q15')}
    assert pooled['q4'] == {'full': 0.967, 'recent-facts': 0.415, 'recent-generic': 0.233, 'recursive-facts': 0.54,
                            'recursive-generic': 0.277, 'truncation': 0.173}, pooled
    assert pooled['q15'] == {'full': 0.865, 'recent-facts': 0.179, 'recent-generic': 0.106, 'recursive-facts': 0.108,
                             'recursive-generic': 0.025, 'truncation': 0.171}, pooled
    assert [lb[n][2] for n in (1, 2, 3, 4)] == [30, 30, 30, 30]
    assert round(q4['qa']['prop2-generic']['g']) == 929 and round(q15['qa']['prop2-facts']['g']) == 857
    print('page asserts: ok')


def example():
    """The seed-0 conversation, Qwen3-4B, summary only: the storage code and the third generic summary."""
    print('=' * 100)
    print('Example: seed 0, Qwen3-4B, summary only')
    toks, comp, finals, qa = load_model('q4')
    f = [x for x in CONVS[0]['facts'] if x['key'] == 'storage'][0]
    print('storage code: old %s (message %d), current %s (message %d)' % (f['old'], f['msg_index'][0], f['value'],
                                                                          f['latest_msg']))
    for p in PROMPTS:
        cs = comp[('recursive-' + p, 0)]
        print('  %-7s prompt, by pass: old %s; current %s; summary tokens %s' % (
            p, ''.join('x' if cv.contains(c['summary'], f['old']) else '.' for c in cs),
            ''.join('x' if cv.contains(c['summary'], f['value']) else '.' for c in cs),
            ' '.join(str(c['summary_tokens']) for c in cs)))
    print('  third generic summary: %s' % comp[('recursive-generic', 0)][2]['summary'])
    ans = {(r['method'], r['key']): r['answer'] for r in qa if r['seed'] == 0}
    for meth in ('full', 'truncation', 'recursive-generic', 'recursive-facts'):
        if (meth, 'storage') in ans:
            print('  answer, %-18s %r' % (meth, ans[(meth, 'storage')]))


if __name__ == '__main__':
    o = main()
    worked_problems(o)
    page_asserts(o)
    example()
