"""Worked filtering example for /wiki/search-applications.

A stream of twelve documents for one profile, each with the filter's estimated
probability of relevance and the true judgment. The filter delivers a document
when its estimate exceeds a threshold. Each threshold is scored with the TREC 2002
filtering track's linear utility (Robertson and Soboroff, 2002, section 2.3):

    T11U  = 2 * (relevant delivered) - (non-relevant delivered)
    T11NU = T11U / MaxU,  MaxU = 2 * (relevant documents in the stream)
    T11SU = (max(T11NU, MinNU) - MinNU) / (1 - MinNU),  MinNU = -0.5

and with T11F (F-beta with beta = 0.5). Also checks the threshold rule:
delivering a document with probability p of relevance has expected utility
2p - (1 - p) = 3p - 1, positive exactly when p > 1/3.

Run: python tools/experiments/foundations/filtering_utility.py
"""
from fractions import Fraction

# (arrival order, estimated P(relevant), truly relevant?)
STREAM = [
    (1, 0.55, False),
    (2, 0.92, True),
    (3, 0.09, False),
    (4, 0.41, True),
    (5, 0.74, False),
    (6, 0.28, False),
    (7, 0.63, True),
    (8, 0.15, False),
    (9, 0.81, True),
    (10, 0.37, False),
    (11, 0.22, True),
    (12, 0.04, False),
]
MIN_NU = -0.5


def utility(delivered):
    rel = sum(1 for _, _, r in delivered if r)
    non = len(delivered) - rel
    return rel, non, 2 * rel - non


def scores(theta):
    delivered = [d for d in STREAM if d[1] > theta]
    rel, non, u = utility(delivered)
    total_rel = sum(1 for d in STREAM if d[2])
    nu = u / (2 * total_rel)
    su = (max(nu, MIN_NU) - MIN_NU) / (1 - MIN_NU)
    f = 0.0 if not delivered else 1.25 * rel / (len(delivered) + 0.25 * total_rel)
    eu = sum(expected_gain(d[1]) for d in delivered)
    return dict(theta=theta, delivered=len(delivered), rel=rel, non=non, U=u, NU=nu, SU=su, F=f, EU=eu)


def expected_gain(p):
    return 2 * p - (1 - p)


if __name__ == '__main__':
    total_rel = sum(1 for d in STREAM if d[2])
    print('relevant in stream:', total_rel, ' MaxU =', 2 * total_rel)
    print('sum of estimates:', round(sum(p for _, p, _ in STREAM), 2))
    print('\nper document: arrival, p, relevant, expected gain 3p-1, decision at 1/3, realized gain')
    for a, p, r in STREAM:
        dec = p > 1 / 3
        print(f'  {a:2d}  {p:.2f}  {"R" if r else "N"}  {expected_gain(p):+.2f}  '
              f'{"deliver" if dec else "discard"}  {(2 if r else -1) if dec else 0:+d}')
    print('\nthreshold sweep (deliver if p > theta); NU, SU, F rounded to 3 places')
    for theta in [0.0, 0.1, 0.2, 0.25, Fraction(1, 3), 0.39, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95]:
        s = scores(float(theta))
        print(f'  theta={float(theta):.3f} delivered={s["delivered"]:2d} rel={s["rel"]} non={s["non"]} '
              f'U={s["U"]:+d} EU={s["EU"]:+.2f} NU={s["NU"]:.3f} SU={s["SU"]:.3f} F={s["F"]:.3f}')
    # check of the breakeven probability
    assert abs(expected_gain(1 / 3)) < 1e-12
    # deliver nothing: U=0, NU=0, SU=1/3
    print('\ndeliver nothing: SU =', round(scores(1.0)['SU'], 3))

    print('\n== Reference pass (Nov 2026)')

    def su_of(u, total=total_rel):
        nu = u / (2 * total)
        return (max(nu, MIN_NU) - MIN_NU) / (1 - MIN_NU)

    def gen_utility(delivered, a, b):
        rel = sum(1 for _, _, r in delivered if r)
        return a * rel - b * (len(delivered) - rel)

    # general threshold: a p - b (1 - p) > 0  <=>  p > b / (a + b)
    for a, b in ((2, 1), (1, 3), (1, 1), (5, 2)):
        th = Fraction(b, a + b)
        assert a * th - b * (1 - th) == 0
        eps = Fraction(1, 1000)
        assert a * (th + eps) - b * (1 - th - eps) > 0 > a * (th - eps) - b * (1 - th + eps)
    # the thresholds used on the page, checked against the decisions they produce on the stream
    assert [d[0] for d in STREAM if 2 * d[1] - 1 * (1 - d[1]) > 0] == [d[0] for d in STREAM if d[1] > 1 / 3]
    assert [d[0] for d in STREAM if 1 * d[1] - 3 * (1 - d[1]) > 0] == [d[0] for d in STREAM if d[1] > 3 / 4]

    # Problem 1: expected utility at 1/3 by hand, and calibration of the estimates in total
    deliv = [d for d in STREAM if d[1] > 1 / 3]
    ps = [d[1] for d in deliv]
    assert ps == [0.55, 0.92, 0.41, 0.74, 0.63, 0.81, 0.37]
    assert round(sum(ps), 2) == 4.43 and round(3 * sum(ps) - 7, 2) == 6.29
    assert round(sum(d[1] for d in STREAM), 2) == 5.21 and total_rel == 5
    # the delivered set, hence the expected utility, is the same for every threshold in [0.28, 0.37)
    for th in (0.28, 0.30, 1 / 3, 0.36, 0.3699):
        assert [d[0] for d in STREAM if d[1] > th] == [d[0] for d in deliv]
    best = max(scores(t / 100)['EU'] for t in range(0, 100))
    assert round(best, 2) == 6.29 and round(scores(0.27)['EU'], 2) == 6.13 and round(scores(0.37)['EU'], 2) == 6.18
    print('  P1: sum p delivered', round(sum(ps), 2), 'EU', round(3 * sum(ps) - 7, 2),
          '; EU at 0.27:', round(scores(0.27)['EU'], 2), ' at 0.37:', round(scores(0.37)['EU'], 2),
          '; sum of all estimates', round(sum(d[1] for d in STREAM), 2))

    # Problem 2: a costlier mistake, credit 1 and debit 3, threshold 3/4
    d34 = [d for d in STREAM if d[1] > 0.75]
    eu34 = sum(1 * d[1] - 3 * (1 - d[1]) for d in d34)
    assert [d[0] for d in d34] == [2, 9] and gen_utility(d34, 1, 3) == 2 and round(eu34, 2) == 0.92
    assert gen_utility(deliv, 1, 3) == -5 and utility(deliv)[:2] == (4, 3)
    eu13 = sum(1 * d[1] - 3 * (1 - d[1]) for d in deliv)
    assert round(eu13, 2) == -3.28 and round(4 * 4.43 - 21, 2) == -3.28
    assert gen_utility(STREAM, 1, 3) == -16 and utility(STREAM)[:2] == (5, 7)
    print('  P2: threshold 3/4 delivers', [d[0] for d in d34], 'utility', gen_utility(d34, 1, 3), 'EU', round(eu34, 2),
          '; the 1/3 set under (1,3): utility', gen_utility(deliv, 1, 3), 'EU', round(eu13, 2))

    # Problem 3: scaled utility of poor filters
    inv = [d for d in STREAM if not d[1] > 1 / 3]
    r, n, u = utility(inv)
    assert [d[0] for d in inv] == [3, 6, 8, 11, 12] and (r, n, u) == (1, 4, -2)
    assert round(su_of(-2), 3) == 0.2 and round(su_of(0), 3) == 0.333
    nonrel = [d for d in STREAM if not d[2]]
    assert utility(nonrel) == (0, 7, -7) and su_of(-7) == 0 and su_of(-5) == 0 and round(su_of(-4), 3) == 0.067
    assert round(su_of(10), 3) == 1.0 and round(su_of(5), 3) == 0.667
    print('  P3: inverted filter U', u, 'SU', round(su_of(u), 3), '; all non-relevant U -7 SU', su_of(-7))
