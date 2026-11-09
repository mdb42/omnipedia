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
