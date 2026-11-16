"""Toy systematic-review search for /wiki/search-in-professional-domains.

Question: do exercise programs reduce pain in knee osteoarthritis, judged from
randomized controlled trials? Thirty invented citation records, each with title
words, MeSH headings, and publication types, and a relevance judgment
(relevant = an RCT of an exercise intervention in people with knee osteoarthritis).
The MeSH descriptors are real (checked against id.nlm.nih.gov, November 2026):
Osteoarthritis, Knee (D020370), Exercise Therapy (D005081), whose narrower
descriptors include Resistance Training, Endurance Training and Muscle Stretching
Exercises, and the publication type Randomized Controlled Trial.

Concept blocks are ORs of free-text words (with * truncation) and MeSH headings
(optionally exploded); a strategy is an AND of blocks. Prints, for each strategy,
the records retrieved, relevant retrieved, recall, precision, and the number
needed to read (retrieved / relevant retrieved).

Run: python tools/experiments/foundations/review_strategy.py
"""
import re

EXPLODE = {'Exercise Therapy': {'Exercise Therapy', 'Resistance Training', 'Endurance Training',
                                'Muscle Stretching Exercises'}}

# id, title text, MeSH headings, publication types, relevant
R = [
    # relevant: RCTs of exercise in knee osteoarthritis
    ('r1', 'Home exercise program for knee osteoarthritis pain: a randomized trial',
     {'Osteoarthritis, Knee', 'Exercise Therapy'}, {'Randomized Controlled Trial'}, True),
    ('r2', 'Quadriceps strengthening in knee osteoarthritis: randomised controlled trial',
     {'Osteoarthritis, Knee', 'Resistance Training'}, {'Randomized Controlled Trial'}, True),
    ('r3', 'Aquatic exercise versus land exercise for osteoarthritis of the knee',
     {'Osteoarthritis, Knee', 'Exercise Therapy'}, {'Randomized Controlled Trial'}, True),
    ('r4', 'Walking program and pain in knee osteoarthritis: randomized clinical trial',
     {'Osteoarthritis, Knee', 'Walking'}, {'Randomized Controlled Trial'}, True),
    ('r5', 'Tai chi for knee osteoarthritis: a randomized trial',
     {'Osteoarthritis, Knee', 'Tai Ji'}, {'Randomized Controlled Trial'}, True),
    ('r6', 'Physiotherapist-led home programme for painful knee osteoarthritis: randomised trial',
     {'Osteoarthritis, Knee', 'Exercise Therapy'}, {'Randomized Controlled Trial'}, True),
    ('r7', 'Neuromuscular exercise for knee osteoarthritis, randomized trial (in process, not yet indexed)',
     set(), set(), True),
    ('r8', 'Endurance cycling training in older adults with knee osteoarthritis: randomized trial',
     {'Osteoarthritis, Knee', 'Endurance Training'}, {'Randomized Controlled Trial'}, True),
    ('r9', 'Gonarthrosis and supervised exercise: randomised trial',
     set(), set(), True),
    ('r10', 'Stretching and strengthening exercise in knee osteoarthritis: randomized trial',
     {'Osteoarthritis, Knee', 'Muscle Stretching Exercises', 'Resistance Training'},
     {'Randomized Controlled Trial'}, True),
    # not relevant: right population and intervention, wrong design
    ('n1', 'Exercise adherence in knee osteoarthritis: a cohort study',
     {'Osteoarthritis, Knee', 'Exercise Therapy'}, {'Observational Study'}, False),
    ('n2', 'Exercise therapy for knee osteoarthritis: a narrative review',
     {'Osteoarthritis, Knee', 'Exercise Therapy'}, {'Review'}, False),
    ('n3', 'Patients\' views of strengthening exercise for knee osteoarthritis: qualitative study',
     {'Osteoarthritis, Knee', 'Resistance Training'}, set(), False),
    ('n4', 'Physical activity levels in people with knee osteoarthritis: cross-sectional survey',
     {'Osteoarthritis, Knee', 'Exercise'}, set(), False),
    # right population and design, wrong intervention
    ('n5', 'Intra-articular corticosteroid injection for knee osteoarthritis: randomized trial',
     {'Osteoarthritis, Knee'}, {'Randomized Controlled Trial'}, False),
    ('n6', 'Topical NSAID for knee osteoarthritis pain: randomized placebo-controlled trial',
     {'Osteoarthritis, Knee'}, {'Randomized Controlled Trial'}, False),
    ('n7', 'Knee brace for medial knee osteoarthritis: randomized trial',
     {'Osteoarthritis, Knee'}, {'Randomized Controlled Trial'}, False),
    ('n8', 'Total knee arthroplasty versus nonsurgical treatment in osteoarthritis: randomized trial',
     {'Osteoarthritis, Knee', 'Arthroplasty, Replacement, Knee'}, {'Randomized Controlled Trial'}, False),
    ('n9', 'Weight loss diet for overweight adults with knee osteoarthritis: randomized trial',
     {'Osteoarthritis, Knee'}, {'Randomized Controlled Trial'}, False),
    # right intervention and design, wrong population
    ('n10', 'Exercise for hip osteoarthritis: randomized trial',
     {'Osteoarthritis, Hip', 'Exercise Therapy'}, {'Randomized Controlled Trial'}, False),
    ('n11', 'Resistance training in rheumatoid arthritis: randomized trial',
     {'Arthritis, Rheumatoid', 'Resistance Training'}, {'Randomized Controlled Trial'}, False),
    ('n12', 'Exercise after anterior cruciate ligament reconstruction of the knee: randomized trial',
     {'Anterior Cruciate Ligament Reconstruction', 'Exercise Therapy'}, {'Randomized Controlled Trial'}, False),
    ('n13', 'Exercise for chronic low back pain: randomized trial',
     {'Low Back Pain', 'Exercise Therapy'}, {'Randomized Controlled Trial'}, False),
    ('n14', 'Exercise for patellofemoral knee pain in adolescents: randomized trial',
     {'Patellofemoral Pain Syndrome', 'Exercise Therapy'}, {'Randomized Controlled Trial'}, False),
    # mentions the words in passing
    ('n15', 'Knee osteoarthritis prevalence and risk factors including exercise history',
     {'Osteoarthritis, Knee'}, {'Observational Study'}, False),
    ('n16', 'Imaging biomarkers of knee osteoarthritis progression',
     {'Osteoarthritis, Knee'}, set(), False),
    ('n17', 'Randomized trial of glucosamine in knee osteoarthritis',
     {'Osteoarthritis, Knee'}, {'Randomized Controlled Trial'}, False),
    ('n18', 'Protocol for a randomized trial of exercise in knee osteoarthritis',
     {'Osteoarthritis, Knee', 'Exercise Therapy'}, set(), False),
    ('n19', 'Exercise and cartilage in healthy runners: randomized trial',
     {'Cartilage, Articular', 'Running'}, {'Randomized Controlled Trial'}, False),
    ('n20', 'Cost of knee osteoarthritis care in primary practice',
     {'Osteoarthritis, Knee', 'Health Care Costs'}, set(), False),
]


def words(text):
    return re.findall(r'[a-z]+', text.lower())


def tw(pattern):
    """Free-text term in title/abstract; * truncation."""
    if pattern.endswith('*'):
        stem = pattern[:-1]
        return lambda r: any(w.startswith(stem) for w in words(r[1]))
    return lambda r: pattern in words(r[1])


def phrase(*ws):
    return lambda r: ' '.join(ws) in ' '.join(words(r[1]))


def mesh(heading, explode=False):
    names = EXPLODE.get(heading, {heading}) if explode else {heading}
    return lambda r: bool(r[2] & names)


def pt(kind):
    return lambda r: kind in r[3]


def OR(*fs):
    return lambda r: any(f(r) for f in fs)


def AND(*fs):
    return lambda r: all(f(r) for f in fs)


BLOCKS = {
    'P: knee osteoarthritis': OR(mesh('Osteoarthritis, Knee'), phrase('knee', 'osteoarthritis'),
                                 phrase('osteoarthritis', 'of', 'the', 'knee')),
    'P2: P OR gonarthrosis': OR(mesh('Osteoarthritis, Knee'), phrase('knee', 'osteoarthritis'),
                                phrase('osteoarthritis', 'of', 'the', 'knee'), tw('gonarthrosis')),
    'I1: exercis* only': tw('exercis*'),
    'I2: Exercise Therapy (not exploded) OR exercis*': OR(mesh('Exercise Therapy'), tw('exercis*')),
    'I3: I2 exploded OR strengthen* OR walking OR tai chi OR training':
        OR(mesh('Exercise Therapy', explode=True), tw('exercis*'), tw('strengthen*'),
           tw('walking'), phrase('tai', 'chi'), tw('training')),
    'D1: Randomized Controlled Trial [pt]': pt('Randomized Controlled Trial'),
    'D2: D1 OR random* in title': OR(pt('Randomized Controlled Trial'), tw('random*')),
}
B = BLOCKS
STRATEGIES = [
    ('A', 'P', B['P: knee osteoarthritis']),
    ('B', 'P AND I1', AND(B['P: knee osteoarthritis'], B['I1: exercis* only'])),
    ('C', 'P AND I2', AND(B['P: knee osteoarthritis'], B['I2: Exercise Therapy (not exploded) OR exercis*'])),
    ('D', 'P AND I3', AND(B['P: knee osteoarthritis'], B['I3: I2 exploded OR strengthen* OR walking OR tai chi OR training'])),
    ('E', 'P AND I3 AND D1', AND(B['P: knee osteoarthritis'], B['I3: I2 exploded OR strengthen* OR walking OR tai chi OR training'],
                                 B['D1: Randomized Controlled Trial [pt]'])),
    ('F', 'P AND I3 AND D2', AND(B['P: knee osteoarthritis'], B['I3: I2 exploded OR strengthen* OR walking OR tai chi OR training'],
                                 B['D2: D1 OR random* in title'])),
    ('G', 'P2 AND I3 AND D2', AND(B['P2: P OR gonarthrosis'], B['I3: I2 exploded OR strengthen* OR walking OR tai chi OR training'],
                                  B['D2: D1 OR random* in title'])),
]


def evaluate(f):
    got = [r for r in R if f(r)]
    rel = [r for r in got if r[4]]
    total = sum(r[4] for r in R)
    recall = len(rel) / total
    precision = len(rel) / len(got) if got else 0.0
    nnr = len(got) / len(rel) if rel else float('inf')
    return got, rel, recall, precision, nnr


if __name__ == '__main__':
    print('records:', len(R), ' relevant:', sum(r[4] for r in R))
    print('\nblock hits (all records / relevant):')
    for name, f in BLOCKS.items():
        got = [r[0] for r in R if f(r)]
        print(f'  {name}: {len(got)} / {sum(1 for r in R if f(r) and r[4])}  {got}')
    print('\nstrategies (recall, precision rounded to 2 places; NNR to 1)')
    for key, label, f in STRATEGIES:
        got, rel, rc, pr, nnr = evaluate(f)
        missed = [r[0] for r in R if r[4] and r not in rel]
        print(f'  {key} {label:18s} retrieved {len(got):2d} relevant {len(rel):2d} '
              f'recall {rc:.2f} precision {pr:.2f} NNR {nnr:.1f} missed {missed}')

    print('\n== Reference pass (Nov 2026)')
    # The identifiers each strategy retrieves, as printed in the article's table.
    got_ids = {}
    for key, label, f in STRATEGIES:
        got, rel, rc, pr, nnr = evaluate(f)
        got_ids[key] = ([r[0] for r in got if r[4]], [r[0] for r in got if not r[4]])
        print(f'  {key}: relevant {" ".join(got_ids[key][0])} | not relevant {" ".join(got_ids[key][1])}')
    rs = lambda *n: ['r%d' % i for i in n]
    ns = lambda *n: ['n%d' % i for i in n]
    assert got_ids['A'] == (rs(1, 2, 3, 4, 5, 6, 7, 8, 10), ns(1, 2, 3, 4, 5, 6, 7, 8, 9, 15, 16, 17, 18, 20))
    assert got_ids['B'] == (rs(1, 3, 7, 10), ns(1, 2, 3, 15, 18))
    assert got_ids['C'] == (rs(1, 3, 6, 7, 10), ns(1, 2, 3, 15, 18))
    assert got_ids['D'] == (rs(1, 2, 3, 4, 5, 6, 7, 8, 10), ns(1, 2, 3, 15, 18))
    assert got_ids['E'] == (rs(1, 2, 3, 4, 5, 6, 8, 10), [])
    assert got_ids['F'] == (rs(1, 2, 3, 4, 5, 6, 7, 8, 10), ns(18))
    assert got_ids['G'] == (rs(1, 2, 3, 4, 5, 6, 7, 8, 9, 10), ns(18))
    assert len(R) == 30 and sum(r[4] for r in R) == 10

    # Worked problems
    # 1: records screened per included study (retrieved / relevant retrieved)
    nnr = {k: (len(a) + len(b)) / len(a) for k, (a, b) in got_ids.items()}
    print('  screened per included study:', {k: round(v, 2) for k, v in nnr.items()})
    assert [round(nnr[k], 2) for k in 'ABCDEFG'] == [2.56, 2.25, 2.0, 1.56, 1.0, 1.11, 1.1]
    # 2: what each block retrieves on its own, and set arithmetic for strategy F
    hits = {name.split(':')[0]: {r[0] for r in R if f(r)} for name, f in BLOCKS.items()}
    print('  block sizes:', {k: len(v) for k, v in hits.items()})
    assert {k: len(v) for k, v in hits.items()} == {'P': 23, 'P2': 24, 'I1': 15, 'I2': 16, 'I3': 21, 'D1': 20, 'D2': 23}
    assert hits['P'] & hits['I3'] & hits['D2'] == set(got_ids['F'][0] + got_ids['F'][1])
    assert hits['P2'] - hits['P'] == {'r9'} and hits['D2'] - hits['D1'] == {'r7', 'r9', 'n18'}
    assert hits['I3'] - hits['I2'] == {'r2', 'r4', 'r5', 'r8', 'n11'} and hits['I2'] - hits['I1'] == {'r6'}

    # 3: PRES (Magdy and Jones, 2010): 1 - (mean rank of the relevant - (n + 1) / 2) / N_max,
    # a relevant document not retrieved within N_max counting as rank N_max + i (i its index, found ones first)
    def all_ranks(found_ranks, n, n_max):
        return sorted(found_ranks) + [n_max + i for i in range(len(found_ranks) + 1, n + 1)]

    def pres(found_ranks, n, n_max):
        return 1 - (sum(all_ranks(found_ranks, n, n_max)) / n - (n + 1) / 2) / n_max
    assert pres([1, 2, 3, 4], 4, 10) == 1.0 and pres([], 4, 10) == 0.0
    y, z = pres([2, 5, 9], 4, 10), pres([7, 8, 9, 10], 4, 10)
    print('  PRES: Y', y, ' Z', z)
    assert abs(y - 0.5) < 1e-12 and abs(z - 0.4) < 1e-12
    assert all_ranks([2, 5, 9], 4, 10) == [2, 5, 9, 14] and sum(all_ranks([2, 5, 9], 4, 10)) == 30
    assert sum(all_ranks([7, 8, 9, 10], 4, 10)) == 34
    # the paper's own illustration: 7 of 10 found in the top 100, the missing three counted at 108, 109, 110
    assert all_ranks(range(1, 8), 10, 100)[-3:] == [108, 109, 110]
    # the bounds stated by the authors: between n R^2 / N_max (worst order) and R (best order)
    for n, n_max, k in ((4, 10, 3), (10, 20, 8), (10, 100, 5), (4, 10, 4)):
        Rr = k / n
        best = pres(range(1, k + 1), n, n_max)
        worst = pres(range(n_max - k + 1, n_max + 1), n, n_max)
        assert abs(best - Rr) < 1e-12 and abs(worst - n * Rr * Rr / n_max) < 1e-12
    assert abs(pres([8, 9, 10], 4, 10) - 0.225) < 1e-12 and abs(pres([1, 2, 3], 4, 10) - 0.75) < 1e-12
    # every placement of k found documents, for small cases: PRES stays within [n R^2 / N_max, R]
    from itertools import combinations
    for n in range(1, 5):
        for n_max in range(n, 9):
            for k in range(0, n + 1):
                for found in combinations(range(1, n_max + 1), k):
                    v = pres(found, n, n_max)
                    assert n * (k / n) ** 2 / n_max - 1e-12 <= v <= k / n + 1e-12
    # strategy G's eleven records in two orders, N_max = 11, n = 10
    g_best, g_worst = pres(range(1, 11), 10, 11), pres(range(2, 12), 10, 11)
    print('  PRES of G with the protocol last / first:', round(g_best, 3), round(g_worst, 3))
    assert g_best == 1.0 and round(g_worst, 3) == 0.909
