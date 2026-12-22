"""Numbers for the library article `open-domain-question-answering`.

Standard library only; runs under the system Python (3.13) or the repository's .venv (3.11) with identical output.
Deterministic (one seeded property test, seed 20261118).

Data: the TREC-8 (1999) question answering track files that NIST publishes at
https://trec.nist.gov/data/qa/t8_qadata.html -- the 200 test questions, the question writers' original answers,
the answer patterns with NIST's evaluation script, the adjudicated judgments of every [document, answer string]
pair the submitted runs returned, and the ranked list of the top 200 documents per question that the data page
calls the "top docs ranked list" (it does not name the system that made it). They are
downloaded once into `<system temp>/rag-trec8-cache/`, checked against the SHA-256 hashes below, and never
committed. The article quotes only answer strings that the track's own reports quote.

What the script computes (each value shown on the page is asserted against the page):
  1. exact match (EM) and token F1, SQuAD's definitions (qaeval.py), on worked examples, step by step;
  2. the three ways of scoring a TREC-8 answer string -- the assessors' adjudicated judgment, NIST's answer
     patterns, and EM / F1 against the question writer's answer -- compared on all 37,927 judged strings;
  3. how many of the question writers' own answers the adjudicated patterns accept;
  4. what approximates the top-k document containment of the distributed ranked lists: the share of questions
     with a document in the top k that came with a correct answer string (errors in both directions: unjudged
     documents are missed, and a string could be generated or credited without its document's support);
  5. the lemma behind the extractive bound (normalization acts token by token), checked on random strings, and a
     counterexample when a span cuts a token;
  6. arithmetic on published tables (DrQA, BERTserini, DPR) for the bound EM <= answer containment.
Writes data/open-domain-question-answering.json.
"""
from __future__ import annotations

import collections
import gzip
import hashlib
import json
import os
import random
import re
import sys
import tempfile
import urllib.request
from fractions import Fraction as Fr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qaeval as Q  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PAGE = os.path.join(ROOT, 'app', 'content', 'library', 'open-domain-question-answering.md')
OUT = os.path.join(HERE, 'data', 'open-domain-question-answering.json')

BASE = 'https://trec.nist.gov/data/qa/T8_QAdata/'
FILES = {
    'topics.qa_questions.txt': '52929460a316866e8e736c0a04c729363e0658b8fa52751582d8d8111fb64333',
    'orig.qanswers.only': '7e97a9a0e9af5620291297cbef990b2b1bfb01d4e8a3a3c281b71b2c45c26af2',
    'adjudicated_for_perl': '7304d8140e552f46c4c77db70dda2f270997f0b9db60627d81cb50ba7c32d2e8',
    'pp_eval.pl': '6d774e7a542eb54a9042d0fc5d010a5376d6674d78fa79c916c1b760d37c1c3e',
    'qrels.trec8.qa.gz': '725568aa7062a924e7f5b812b21a645a34743b5560191c12fd05c41afffabdd6',
    'ranked_list': 'd53c2d6c2611995a17585e15060e23865f0cf178e75be9020bf060fe8ade0d8b',
}
CACHE = os.path.join(tempfile.gettempdir(), 'rag-trec8-cache')
EXCLUDED = (131, 184)  # dropped from scoring by NIST (no clear answer in the collection)


def fetch(name):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(BASE + name, headers={'User-Agent': 'research-script/1.0'})
        data = urllib.request.urlopen(req, timeout=120).read()
        with open(path + '.part', 'wb') as f:
            f.write(data)
        os.replace(path + '.part', path)
    digest = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    assert digest == FILES[name], (name, digest)
    return path


def load():
    t = open(fetch('topics.qa_questions.txt'), encoding='latin1').read()
    questions = {int(n): q.strip() for n, q in re.findall(r'Number:\s*(\d+)\s*\n\s*<desc> Description:\s*\n(.*?)\n', t)}
    orig = collections.defaultdict(list)          # a question may have more than one writer's answer
    n_lines = 0
    for line in open(fetch('orig.qanswers.only'), encoding='latin1'):
        if line.strip():
            n, a = line.rstrip('\n').split(' ', 1)
            orig[int(n)].append(a.strip())
            n_lines += 1
    assert n_lines == 205 and len(orig) == 200
    assert sorted(q for q, v in orig.items() if len(v) > 1) == [32, 48, 65, 96, 187]
    assert all(len(v) <= 2 for v in orig.values())
    patterns = collections.defaultdict(list)
    for line in open(fetch('adjudicated_for_perl'), encoding='latin1'):
        n, p = line.rstrip('\n').split(' ', 1)
        patterns[int(n)].append(p)
    fetch('pp_eval.pl')
    qrels = []
    for line in gzip.open(fetch('qrels.trec8.qa.gz'), 'rt', encoding='latin1'):
        parts = line.rstrip('\n').split(' ', 3)
        while len(parts) < 4:
            parts.append('')
        q, doc, j, s = parts
        qrels.append((int(q), doc, int(j), s))
    ranked = collections.defaultdict(list)
    for line in open(fetch('ranked_list'), encoding='latin1'):
        q, r, doc, _score = line.split()
        ranked[int(q)].append((int(r), doc))
    return questions, orig, patterns, qrels, ranked


def pct(num, den, places=1):
    return Q.half_up(Fr(100 * num, den), places)


def main():
    page = Q.Page(PAGE)
    chk, has = page.chk, page.has
    res = {}
    questions, orig, patterns, qrels, ranked = load()
    assert len(questions) == 200 and len(orig) == 200
    scored = [q for q in sorted(questions) if q not in EXCLUDED]
    assert len(scored) == 198

    # ---- 1. worked examples: the question writers' answers are the gold strings
    has('U S A')
    assert Q.normalize('U.S.A.') == 'usa' and Q.normalize('U S A') == 'u s' and Q.f1('U S A', ['U.S.A.']) == 0
    assert questions[21] == 'Who was the first American in space?' and orig[21] == ['Alan Shepard']
    assert questions[162] == 'What is the capital of Kosovo?' and orig[162] == ['Pristina']
    assert questions[193] == 'Who was the 16th President of the United States?' and orig[193] == ['Lincoln']
    has('Who was the first American in space?')
    has('What is the capital of Kosovo?')
    # The two Kosovo strings the track report quotes (Voorhees 1999, p. 4 of the report): 50 bytes, judged
    # correct; and the 250-byte string, judged incorrect. The 250-byte one is quoted only by its contents.
    s50 = '0 miles northwest of Pristina, five demonstrators'
    ex = {}
    gold21 = ['Alan Shepard']
    preds21 = ['Alan Shepard', 'alan shepard.', 'Shepard', 'Alan B. Shepard Jr.', 'Shepard, Alan',
               'the astronaut Alan Shepard', 'Jerry Brown']
    for p in preds21:
        ex[p] = (Q.exact_match(p, gold21), Q.f1(p, gold21), Q.trec_pattern_match(p, patterns[21]))
    for p, (e, f, m) in ex.items():
        print(f'Q21 {p!r:32} EM {e} F1 {f} = {float(f):.3f} pattern {m}')
    # Step-by-step normalization of one string, as the page shows it.
    s = 'The astronaut, Alan B. Shepard Jr.'
    steps = [s, Q.lower(s), Q.remove_punc(Q.lower(s)), Q.remove_articles(Q.remove_punc(Q.lower(s))),
             Q.normalize(s)]
    print('normalization steps:', steps)
    assert Q.normalize(s) == 'astronaut alan b shepard jr'
    has('astronaut alan b shepard jr')
    # F1 values shown
    chk(Q.f1('Alan B. Shepard Jr.', gold21), '0.667')      # 2*2/(4+2) = 2/3
    chk(Q.f1('Shepard', gold21), '0.667')                  # 2*1/(1+2)
    chk(Q.f1('the astronaut Alan Shepard', gold21), '0.800')  # 2*2/(3+2)
    chk(Q.f1('Alan Turing', gold21), '0.5')
    assert Q.f1('Shepard, Alan', gold21) == 1 and Q.exact_match('Shepard, Alan', gold21) == 0
    assert Q.exact_match('alan shepard.', gold21) == 1
    assert ex['Jerry Brown'] == (0, 0, False)
    # Kosovo: the 50-byte string, and the patterns
    assert Q.trec_pattern_match(s50, patterns[162])
    # the 250-byte string the report quotes (judged incorrect) also matches the pattern
    s250 = ('protesters called for military intervention to end "the Albanian uprising." </P> <P> At Vucitrn, 20 '
            'miles northwest of Pristina, five demonstrators were reported injured, apparently in clashes with police. '
            '</P> <P> Violent clashes were also repo')
    assert Q.trec_pattern_match(s250, patterns[162])
    assert Q.f1('the capital, Pristina', ['Pristina']) == Fr(2, 3) and Q.exact_match('Pristina.', ['Pristina']) == 1
    chk(Q.f1('India', golds73 := ['Agra', 'Agra, India']), '0.667')
    f50 = Q.f1(s50, ['Pristina'])
    assert f50 == Fr(1, 4) and len(Q.tokens(s50)) == 7
    chk(f50, '0.25')
    assert Q.f1('Prishtina', ['Pristina']) == 0 and Q.trec_pattern_match('Prishtina', patterns[162])
    assert patterns[162] == ['Prish?tina', 'Prishtine'] and patterns[21] == ['Shepard']
    has('Prish?tina')
    # Several gold answers: the max is taken over them.
    golds73 = ['Agra', 'Agra, India']
    assert Q.f1('India', golds73) == Fr(2, 3) and Q.exact_match('in Agra', golds73) == 0
    chk(Q.f1('in Agra', golds73), '0.667')  # max(2/3 against 'Agra', 1/2 against 'Agra, India')
    res['examples'] = {p: [e, str(f), m] for p, (e, f, m) in ex.items()}

    # ---- 2. three ways of scoring a judged string ------------------------------------------------------------
    tab = collections.Counter()
    em_tab = collections.Counter()
    f1_by_j = collections.defaultdict(list)
    for q, doc, j, s in qrels:
        assert q not in EXCLUDED
        m = Q.trec_pattern_match(s, patterns[q])
        tab[(j, m)] += 1
        em_tab[(j, Q.exact_match(s, orig[q]))] += 1
        f1_by_j[j].append(Q.f1(s, orig[q]))
    n_all = sum(tab.values())
    n_cor = tab[(1, True)] + tab[(1, False)]
    n_inc = n_all - n_cor
    print('judged strings', n_all, 'correct', n_cor, 'incorrect', n_inc)
    print('assessor x pattern', dict(tab))
    print('assessor x EM', dict(em_tab))
    chk(n_all, '37,927')
    chk(n_cor, '5,768')
    chk(n_inc, '32,159')
    chk(tab[(1, True)], '5,735')
    chk(tab[(1, False)], '33')
    chk(tab[(-1, True)], '582')
    chk(tab[(-1, False)], '31,577')
    agree = tab[(1, True)] + tab[(-1, False)]
    chk(Fr(100 * agree, n_all), '98.4')
    chk(Fr(100 * tab[(1, True)], n_cor), '99.4')
    chk(Fr(100 * tab[(-1, True)], tab[(-1, True)] + tab[(1, True)]), '9.2')  # share of pattern-accepted that were wrong
    chk(Fr(100 * n_inc, n_all), '84.8')        # base rate: rejecting everything agrees this often
    po = Fr(agree, n_all)
    pat_yes = tab[(1, True)] + tab[(-1, True)]
    pe = Fr(n_cor, n_all) * Fr(pat_yes, n_all) + Fr(n_inc, n_all) * Fr(n_all - pat_yes, n_all)
    kappa = (po - pe) / (1 - pe)
    chk(kappa, '0.939')
    chk(em_tab[(1, 1)], '121')
    chk(em_tab[(-1, 1)], '4')
    chk(Fr(100 * em_tab[(1, 1)], n_cor), '2.1')
    mean_f1_c = sum(f1_by_j[1]) / len(f1_by_j[1])
    mean_f1_i = sum(f1_by_j[-1]) / len(f1_by_j[-1])
    chk(mean_f1_c, '0.170')
    chk(mean_f1_i, '0.009')
    # strings at most 50 bytes
    short = [(q, j, s) for q, d, j, s in qrels if len(s.encode('latin1')) <= 50]
    assert len(short) == 17298
    chk(len(qrels) - len(short), '20,629')
    assert max(len(x[3].encode('latin1')) for x in qrels) <= 250
    # how F1 separates judged-correct from incorrect strings: share with F1 > 0
    pos_c = sum(1 for v in f1_by_j[1] if v > 0)
    pos_i = sum(1 for v in f1_by_j[-1] if v > 0)
    chk(Fr(100 * pos_c, n_cor), '81.4')
    chk(Fr(100 * pos_i, n_inc), '6.5')
    em_wrong = [(q, doc, s) for q, doc, j, s in qrels if j == -1 and Q.exact_match(s, orig[q])]
    print('EM against the writer answer but judged incorrect:', em_wrong)
    assert sorted(q for q, _, _ in em_wrong) == [14, 91, 105, 116]
    res['scoring'] = {'n': n_all, 'correct': n_cor, 'pattern_x_assessor': {f'{j},{m}': c for (j, m), c in tab.items()},
                      'em_x_assessor': {f'{j},{e}': c for (j, e), c in em_tab.items()},
                      'mean_f1_correct': str(mean_f1_c), 'mean_f1_incorrect': str(mean_f1_i)}

    # ---- 3. the question writers' answers against the adjudicated patterns ------------------------------------
    answers = [(q, a) for q in scored for a in orig[q]]
    chk(len(answers), '203')
    rej_answers = [(q, a) for q, a in answers if not Q.trec_pattern_match(a, patterns[q])]
    print('writer answers not matched by any pattern:', [(q, a, patterns[q]) for q, a in rej_answers])
    chk(len(rej_answers), '16')
    chk(len(answers) - len(rej_answers), '187')
    rejected = [q for q in scored if not any(Q.trec_pattern_match(a, patterns[q]) for a in orig[q])]
    chk(len(rejected), '14')
    chk(len(scored) - len(rejected), '184')
    for q in (94, 116, 168, 7):
        assert q in rejected
    assert 32 not in rejected and 96 not in rejected     # their other answer is accepted
    assert orig[94] == ['Hoagy Carmichael'] and patterns[94] == ['Hoagie\\s+Carmichael']
    assert orig[168] == ['Joseph Hazlewood'] and patterns[168] == ['Hazelwood']
    assert orig[116] == ['Green Bay Packers'] and patterns[116] == ['New\\s+York\\s+Jets']
    has('Hoagy Carmichael')
    has('Hazelwood')
    print('Q116:', questions[116], '| Q94:', questions[94], '| Q168:', questions[168], '| Q7:', questions[7], orig[7], patterns[7])
    # an answer string that matches a pattern with a different first name would also be accepted
    assert Q.trec_pattern_match('Mr. Hazelwood', patterns[168])
    multi = sum(1 for q in scored if len(patterns[q]) > 1)
    chk(multi, '69')
    res['writer_answers_rejected'] = rejected

    # ---- 4. the distributed ranked lists: approximate top-k containment (documents that came with a correct string)
    good_docs = collections.defaultdict(set)
    for q, doc, j, s in qrels:
        if j == 1:
            good_docs[q].add(doc)
    with_answer_doc = sum(1 for q in scored if good_docs[q])
    chk(with_answer_doc, '193')
    first = {}
    for q in scored:
        lst = sorted(ranked[q])
        assert len(lst) == 200 and [r for r, _ in lst] == list(range(1, 201))
        first[q] = next((r for r, d in lst if d in good_docs[q]), None)
    curve = {}
    for k in (1, 5, 10, 20, 50, 100, 200):
        c = sum(1 for q in scored if first[q] is not None and first[q] <= k)
        curve[k] = c
        print(f'top-{k}: {c} of 198 = {100 * c / 198:.1f}%')
    for k, shown in ((1, '96'), (5, '142'), (10, '155'), (20, '163'), (50, '174'), (100, '181'), (200, '187')):
        chk(curve[k], shown)
    for k, shown in ((1, '48.5'), (5, '71.7'), (10, '78.3'), (20, '82.3'), (50, '87.9'), (100, '91.4'), (200, '94.4')):
        chk(Fr(100 * curve[k], 198), shown)
    assert first[21] == 1 and first[193] is None
    res['ranked_list_topk_lower_bound'] = curve

    # ---- 5. the lemma: normalization acts token by token -----------------------------------------------------
    rng = random.Random(20261118)
    alphabet = list('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789') + list('.,;:!?\'"()-/$%&') \
        + ['the', 'a', 'an', 'The', 'An', 'A', 'théâtre', 'ΣΑΣ', 'σ', '–', '—', 'Ünïcode', "'s"]
    trials, spans_checked = 20000, 0
    for _ in range(trials):
        n_tok = rng.randint(1, 12)
        toks = [''.join(rng.choice(alphabet) for _ in range(rng.randint(1, 4))) for _ in range(n_tok)]
        seps = [rng.choice([' ', '  ', '\t', '\n', '   ']) for _ in range(n_tok - 1)]
        passage = toks[0] + ''.join(s + t for s, t in zip(seps, toks[1:]))
        raw = passage.split()
        whole = Q.tokens(passage)
        # norm(passage) is the concatenation of norm(each whitespace token)
        assert whole == [w for t in raw for w in Q.tokens(t)]
        i = rng.randrange(len(raw))
        j = rng.randrange(i, len(raw))
        span = ' '.join(raw[i:j + 1])
        assert Q.contains(passage, span)       # EM(span, gold) = 1 implies contains(passage, gold)
        spans_checked += 1
    chk(spans_checked, '20,000')
    # A span that cuts a token breaks the lemma.
    cut_passage, cut_span = 'a rock-n-roll band', 'rock'
    assert cut_span in cut_passage and Q.exact_match(cut_span, ['rock']) == 1
    assert not Q.contains(cut_passage, 'rock') and Q.tokens(cut_passage) == ['rocknroll', 'band']
    has('rocknroll')

    # ---- 6. published tables ----------------------------------------------------------------------------------
    # DrQA (Chen et al. 2017): Table 3 (answer in top 5 articles, +bigrams) and Table 6 (EM, SQuAD-trained reader).
    chk(Fr(271, 778), '0.348')
    chk(Fr('69.5') - Fr('49.4'), '20.1')
    chk(Fr('69.5') - Fr('27.1'), '42.4')
    chk(Fr('49.4') - Fr('27.1'), '22.3')
    # BERTserini (Yang et al. 2019), Table 1: EM and R by retrieval condition.
    bs = {'Article, k = 5': (Fr('19.1'), Fr('63.1')), 'Paragraph, k = 29': (Fr('36.6'), Fr('75.0')),
          'Sentence, k = 78': (Fr('34.0'), Fr('67.5')), 'Paragraph, k = 100': (Fr('38.6'), Fr('85.8'))}
    for name, shown in (('Article, k = 5', '0.303'), ('Paragraph, k = 29', '0.488'),
                        ('Sentence, k = 78', '0.504'), ('Paragraph, k = 100', '0.450')):
        em, r = bs[name]
        chk(em / r, shown)
    chk(Fr('85.8') - Fr('75.0'), '10.8')
    chk(Fr('38.6') - Fr('36.6'), '2.0')
    chk(Fr(50) / Fr('85.8'), '0.583')
    chk(Fr(50) / (Fr('38.6') / Fr('85.8')), '111')
    # DPR (Karpukhin et al. 2020): Table 4 EM (single) against Table 2 top-20 / top-100 accuracy on NQ.
    for em, r20, r100, lo, hi in ((Fr('32.6'), Fr('59.1'), Fr('73.7'), '0.442', '0.552'),
                                  (Fr('41.5'), Fr('78.4'), Fr('85.4'), '0.486', '0.529')):
        chk(em / r100, lo)
        chk(em / r20, hi)
    dpr_reader = (em / r100, em / r20)   # DPR's reader, the last row: kept for the cross-page check at the end
    # FiD-KD (Izacard and Grave 2021, §3.2): DPR top 100 vs top 10 vs attention top 10.
    chk(Fr('48.2') - Fr('42.9'), '5.3')
    chk(Fr('48.2') - Fr('46.8'), '1.4')
    # MRR: the six values a TREC-8 question can take
    vals = sorted({Fr(0)} | {Fr(1, r) for r in range(1, 6)})
    assert [Q.half_up(v, 2) for v in vals] == ['0.00', '0.20', '0.25', '0.33', '0.50', '1.00']
    # Worked problem: per-paragraph softmax vs unnormalized scores (two paragraphs).
    import math
    s1 = [Fr(2), Fr(-3), Fr(-3)]    # paragraph 1: start-end scores of its three candidate spans (log scale)
    s2 = [Fr(5), Fr(5), Fr(4)]      # paragraph 2
    soft = lambda v: [math.exp(float(x)) / math.fsum(math.exp(float(y)) for y in v) for x in v]
    p1, p2 = soft(s1), soft(s2)
    print('per-paragraph softmax maxima', max(p1), max(p2))
    chk(max(p1), '0.987')
    chk(max(p2), '0.422')
    res['bertserini_ratio'] = {k: str(v[0] / v[1]) for k, v in bs.items()}

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(res, f, indent=1, sort_keys=True)

    # cross-page check (appended): fusion-in-decoder.md compares FiD-Large with the bracket this page computes for
    # DPR's extractive reader, 0.486 and 0.529, shown there to two places
    assert dpr_reader == (Fr('41.5') / Fr('85.4'), Fr('41.5') / Fr('78.4'))
    xp = Q.Page(os.path.join(ROOT, 'app', 'content', 'library', 'fusion-in-decoder.md'))
    xp.has(f'above the {Q.half_up(dpr_reader[0], 2)} to {Q.half_up(dpr_reader[1], 2)} bracket that the same page '
           'computes for DPR')
    assert not xp.missing, f'fusion-in-decoder: not on the page: {xp.missing}'
    print(f'cross-page checks passed: {xp.n}')
    page.done('open-domain-question-answering')


if __name__ == '__main__':
    main()
