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
