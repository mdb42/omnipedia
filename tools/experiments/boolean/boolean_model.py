"""Worked examples for the boolean-model wiki article. Standard library only.

The incidence matrix is Figure 1.1 of Manning, Raghavan, and Schuetze (2008).
Run: python boolean_model.py
"""
from itertools import product

PLAYS = ['Antony and Cleopatra', 'Julius Caesar', 'The Tempest', 'Hamlet', 'Othello', 'Macbeth']
ROWS = {  # IIR Figure 1.1
    'Antony':    '110001',
    'Brutus':    '110100',
    'Caesar':    '110111',
    'Calpurnia': '010000',
    'Cleopatra': '100000',
    'mercy':     '101111',
    'worser':    '101110',
}
N = len(PLAYS)
FULL = (1 << N) - 1


def vec(term):
    return int(ROWS[term], 2)


def bits(v):
    return format(v, f'0{N}b')


def plays(v):
    return [PLAYS[i] for i, b in enumerate(bits(v)) if b == '1']


def show(label, v):
    print(f'  {label:32s} {bits(v)}')


print('== Columns: each play as a set of terms')
for i, p in enumerate(PLAYS):
    print(f'  {p:22s}', sorted(t for t, r in ROWS.items() if r[i] == '1'))

print('\n== Q1: Brutus AND Caesar AND NOT Calpurnia')
b, c, cal = vec('Brutus'), vec('Caesar'), vec('Calpurnia')
show('Brutus', b)
show('Caesar', c)
show('Calpurnia', cal)
show('NOT Calpurnia', FULL & ~cal)
show('Brutus AND Caesar', b & c)
q1 = b & c & (FULL & ~cal)
show('(Brutus AND Caesar) AND NOT Calp.', q1)
print('  ->', plays(q1))

print('\n== Q2: (Brutus OR Caesar) AND NOT Calpurnia (IIR section 1.3)')
show('Brutus OR Caesar', b | c)
q2 = (b | c) & (FULL & ~cal)
show('... AND NOT Calpurnia', q2)
print('  ->', plays(q2))

print('\n== Q3: (Antony OR Caesar) AND NOT (Brutus OR Calpurnia)')
a = vec('Antony')
show('Antony', a)
show('Caesar', c)
show('Antony OR Caesar', a | c)
show('Brutus OR Calpurnia', b | cal)
show('NOT (Brutus OR Calpurnia)', FULL & ~(b | cal))
q3 = (a | c) & (FULL & ~(b | cal))
show('result', q3)
print('  ->', plays(q3))
# DNF of Q3, by De Morgan and the distributive law:
# (Antony AND NOT Brutus AND NOT Calpurnia) OR (Caesar AND NOT Brutus AND NOT Calpurnia)
d1 = a & ~b & ~cal & FULL
d2 = c & ~b & ~cal & FULL
show('Antony AND NOT Br AND NOT Cal', d1)
show('Caesar AND NOT Br AND NOT Cal', d2)
show('DNF union', d1 | d2)
assert d1 | d2 == q3
print('  ->', plays(d1), '|', plays(d2))

print('\n== Checks: Brutus OR Caesar OR Calpurnia; NOT Calpurnia alone')
show('Brutus OR Caesar OR Calpurnia', b | c | cal)
print('  ->', len(plays(b | c | cal)), 'plays, missing', [p for p in PLAYS if p not in plays(b | c | cal)])
print('  NOT Calpurnia ->', len(plays(FULL & ~cal)), 'plays')

print('\n== Regions of the Venn diagram for Brutus, Caesar, Calpurnia')
for sig in product([1, 0], repeat=3):
    members = [PLAYS[i] for i in range(N)
               if tuple(int(ROWS[t][i]) for t in ('Brutus', 'Caesar', 'Calpurnia')) == sig]
    sat = sig == (1, 1, 0)
    print(f'  B={sig[0]} C={sig[1]} Cal={sig[2]}  Q1={"T" if sat else "F"}  {members}')

print('\n== CNF to DNF blow-up: (a1 OR b1) AND ... AND (an OR bn)')
print('  n  CNF literals  DNF clauses  DNF literals')
for n in range(1, 7):
    print(f'  {n}  {2 * n:12d}  {2 ** n:11d}  {n * 2 ** n:12d}')

print('\n== Every Boolean query on 3 terms is a union of the 8 regions: 2^8 =', 2 ** 8, 'distinct queries')

print('\n== Reference pass (Nov 2026)')
# The second worked query is the course text's own example of a more complex query (IIR section 1.3).
assert bits(q1) == '100100' and bits(q2) == '100111' and bits(q3) == '000011'
assert bits(b | c | cal) == '110111' and len(plays(b & c & cal)) == 1

# Bit vectors as filters: the worser row applied to the three worked results.
w = vec('worser')
for label, q in (('Q1', q1), ('Q2', q2), ('Q3', q3)):
    show(f'{label} AND worser', q & w)
assert [bits(q & w) for q in (q1, q2, q3)] == ['100100', '100110', '000010']
assert plays(q2 & w) == ['Antony and Cleopatra', 'Hamlet', 'Othello'] and plays(q3 & w) == ['Othello']
# Sizes: a bit vector of N bits against a list of 32-bit docIDs. (Arithmetic checks of the page's
# figures, as is the Roaring line below; they are not outputs of any computation above.)
N_DOCS = 1_000_000
assert N_DOCS // 8 == 125_000 and 50_000 * 4 == 200_000 and N_DOCS // 32 == 31_250
# Roaring containers: 4,096 sixteen-bit values take as many bits as a 2^16-bit bitmap.
assert 4096 * 16 == 2 ** 16 and 2 ** 16 // 8 == 8192
print('  bit vector for 10^6 documents: 125,000 bytes; break-even df = N/32 = 31,250')

# Number of distinct queries on n terms: 2^(2^n).
assert [2 ** (2 ** n) for n in (1, 2, 3, 4)] == [4, 16, 256, 65536]


def truth(n):
    return list(product([0, 1], repeat=n))


def cnf_pairs(assign, n):
    """(a1 OR b1) AND ... AND (an OR bn); variables ordered a1, b1, ..., an, bn."""
    return all(assign[2 * i] or assign[2 * i + 1] for i in range(n))


# The shortest DNF of that CNF has 2^n clauses: one per minimal true set.
for n in range(1, 5):
    true_sets = [frozenset(i for i, v in enumerate(asg) if v) for asg in truth(2 * n) if cnf_pairs(asg, n)]
    minimal = [s for s in true_sets if not any(t < s for t in true_sets)]
    assert len(minimal) == 2 ** n and all(len(s) == n for s in minimal)
    # dual direction: (a1 AND b1) OR ... OR (an AND bn) is false exactly when the dual CNF of the
    # complemented variables is true, so its shortest CNF also has 2^n clauses of n terms
    for asg in truth(2 * n):
        dnf = any(asg[2 * i] and asg[2 * i + 1] for i in range(n))
        assert dnf == (not cnf_pairs(tuple(1 - v for v in asg), n))
print('  minimal true sets of the n-clause CNF: 2^n, each of n terms, for n = 1..4')

print('\n== Worked problems')
# Problems 1 and 2: Exercises 1.2 and 1.3 of the course text.
EX = {1: 'breakthrough drug for schizophrenia', 2: 'new schizophrenia drug',
      3: 'new approach for treatment of schizophrenia', 4: 'new hopes for schizophrenia patients'}
terms = sorted({t for text in EX.values() for t in text.split()})
post = {t: [d for d, text in EX.items() if t in text.split()] for t in terms}
for t in terms:
    print(f'  {t:14s} {"".join("1" if d in post[t] else "0" for d in EX)}  {post[t]}')
assert len(terms) == 10 and sum(len(v) for v in post.values()) == 18
assert post == {'approach': [3], 'breakthrough': [1], 'drug': [1, 2], 'for': [1, 3, 4], 'hopes': [4],
                'new': [2, 3, 4], 'of': [3], 'patients': [4], 'schizophrenia': [1, 2, 3, 4],
                'treatment': [3]}
s = lambda t: set(post[t])
assert sorted(s('schizophrenia') & s('drug')) == [1, 2]
assert sorted(s('drug') | s('approach')) == [1, 2, 3]
assert sorted(s('for') - (s('drug') | s('approach'))) == [4]
print('  schizophrenia AND drug -> [1, 2]; for AND NOT (drug OR approach) -> [4]')

# Problem 3: result sets that queries on Brutus, Caesar, Calpurnia can return on the six plays.
sigs = [tuple(int(ROWS[t][i]) for t in ('Brutus', 'Caesar', 'Calpurnia')) for i in range(N)]
occupied = sorted(set(sigs))
assert len(occupied) == 4 and 2 ** len(occupied) == 16 and 2 ** (8 - len(occupied)) == 16
results = set()
for chosen in product([0, 1], repeat=8):
    regions = {sig for sig, on in zip(product([0, 1], repeat=3), chosen) if on}
    results.add(frozenset(i for i in range(N) if sigs[i] in regions))
assert len(results) == 16 and 2 ** N == 64
print('  256 queries give', len(results), 'distinct result sets out of 64 subsets of the plays')

# Problem 4: the query of Exercise 1.5 on the six plays, and its DNF.
cleo = vec('Cleopatra')
q5 = (b | c) & FULL & ~(a | cleo)
assert bits(b | c) == '110111' and bits(a | cleo) == '110001' and bits(FULL & ~(a | cleo)) == '001110'
assert bits(q5) == '000110' and plays(q5) == ['Hamlet', 'Othello']
e1 = b & ~a & ~cleo & FULL
e2 = c & ~a & ~cleo & FULL
assert bits(e1) == '000100' and bits(e2) == '000110' and e1 | e2 == q5
print('  (Brutus OR Caesar) AND NOT (Antony OR Cleopatra) ->', plays(q5), '; DNF clauses', bits(e1), bits(e2))
