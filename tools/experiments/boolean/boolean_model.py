"""Worked examples for the library article The Boolean Retrieval Model (boolean-model). Standard library only.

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
# The second worked query is the textbook's own example of a more complicated query (IIR section 1.3, p. 11).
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

print('\n== Page checks (revision of 20 December 2026)')
# The column table: each play as a set of terms (IIR Figure 1.1, read down the columns).
COLUMNS = {
    'Antony and Cleopatra': {'Antony', 'Brutus', 'Caesar', 'Cleopatra', 'mercy', 'worser'},
    'Julius Caesar': {'Antony', 'Brutus', 'Caesar', 'Calpurnia'},
    'The Tempest': {'mercy', 'worser'},
    'Hamlet': {'Brutus', 'Caesar', 'mercy', 'worser'},
    'Othello': {'Caesar', 'mercy', 'worser'},
    'Macbeth': {'Antony', 'Caesar', 'mercy'},
}
assert all({t for t, r in ROWS.items() if r[i] == '1'} == COLUMNS[p] for i, p in enumerate(PLAYS))
# Intermediate rows of the three worked queries.
assert bits(FULL & ~cal) == '101111' and bits(b | c) == '110111'
assert a | c == c and bits(b | cal) == '110100' and bits(FULL & ~(b | cal)) == '001011'
assert bits(d1) == '000001' and bits(d2) == '000011'
# Every AND changed to OR; NOT Calpurnia alone.
assert bits(b & c & cal) == '010000' and plays(b & c & cal) == ['Julius Caesar']
assert [p for p in PLAYS if p not in plays(b | c | cal)] == ['The Tempest']
assert len(plays(FULL & ~cal)) == 5
# AND narrows, OR widens: Brutus AND Caesar against Brutus OR Caesar.
assert len(plays(b & c)) == 3 and len(plays(b | c)) == 5
# Precedence: Brutus OR Caesar AND Calpurnia under the two conventions.
assert bits(b | (c & cal)) == '110100' and plays(b | (c & cal)) == ['Antony and Cleopatra', 'Julius Caesar', 'Hamlet']
assert bits((b | c) & cal) == '010000' and plays((b | c) & cal) == ['Julius Caesar']
print('  Brutus OR (Caesar AND Calpurnia)', bits(b | (c & cal)), '; (Brutus OR Caesar) AND Calpurnia', bits((b | c) & cal))
# Venn regions: occupied regions and their members; worser separates Othello from Macbeth.
REGIONS = {}
for i, p in enumerate(PLAYS):
    REGIONS.setdefault(tuple(int(ROWS[t][i]) for t in ('Brutus', 'Caesar', 'Calpurnia')), []).append(p)
assert REGIONS == {(1, 1, 1): ['Julius Caesar'], (1, 1, 0): ['Antony and Cleopatra', 'Hamlet'],
                   (0, 1, 0): ['Othello', 'Macbeth'], (0, 0, 0): ['The Tempest']}
w_row = ROWS['worser']
assert w_row == '101110' and w_row[PLAYS.index('Othello')] == '1' and w_row[PLAYS.index('Macbeth')] == '0'
# The blow-up table: CNF terms 2n, DNF clauses 2^n, DNF terms n 2^n.
assert [(2 * n, 2 ** n, n * 2 ** n) for n in range(1, 7)] == [
    (2, 2, 2), (4, 4, 8), (6, 8, 24), (8, 16, 64), (10, 32, 160), (12, 64, 384)]
# Filter arithmetic: a term in 500 documents as 4-byte docIDs.
assert 500 * 4 == 2_000

print('\n== Worked problems')
# Problem 1: result sets that queries on Brutus, Caesar, Calpurnia can return on the six plays.
sigs = [tuple(int(ROWS[t][i]) for t in ('Brutus', 'Caesar', 'Calpurnia')) for i in range(N)]
occupied = sorted(set(sigs))
assert len(occupied) == 4 and 2 ** len(occupied) == 16 and 2 ** (8 - len(occupied)) == 16
results = set()
for chosen in product([0, 1], repeat=8):
    regions = {sig for sig, on in zip(product([0, 1], repeat=3), chosen) if on}
    results.add(frozenset(i for i in range(N) if sigs[i] in regions))
assert len(results) == 16 and 2 ** N == 64
print('  256 queries give', len(results), 'distinct result sets out of 64 subsets of the plays')

from collections import Counter
per_result = Counter()
for chosen in product([0, 1], repeat=8):
    regions = {sig for sig, on in zip(product([0, 1], repeat=3), chosen) if on}
    per_result[frozenset(i for i in range(N) if sigs[i] in regions)] += 1
assert len(per_result) == 16 and set(per_result.values()) == {16} and 64 - 16 == 48
print('  each of the 16 results is returned by', set(per_result.values()), 'of the 256 queries')

# Problem 2 (adapted from IIR Exercises 1.5 and 1.6, with a new query):
# (Antony OR Brutus) AND NOT (Calpurnia OR Cleopatra), and its DNF.
cleo = vec('Cleopatra')
p2 = (a | b) & FULL & ~(cal | cleo)
assert bits(a | b) == '110101' and bits(cal | cleo) == '110000' and bits(FULL & ~(cal | cleo)) == '001111'
assert bits(p2) == '000101' and plays(p2) == ['Hamlet', 'Macbeth']
f1 = a & ~cal & ~cleo & FULL
f2 = b & ~cal & ~cleo & FULL
assert bits(f1) == '000001' and plays(f1) == ['Macbeth'] and bits(f2) == '000100' and plays(f2) == ['Hamlet']
assert f1 | f2 == p2
# Operations: original 2 OR + 1 NOT + 1 AND; DNF with complements reused 2 NOT + 4 AND + 1 OR;
# with the common part NOT Calpurnia AND NOT Cleopatra shared 2 NOT + 1 AND + 2 AND + 1 OR.
assert (2 + 1 + 1, 2 + 4 + 1, 2 + 1 + 2 + 1) == (4, 7, 6)
print('  (Antony OR Brutus) AND NOT (Calpurnia OR Cleopatra) ->', plays(p2), '; DNF clauses', bits(f1), bits(f2))
