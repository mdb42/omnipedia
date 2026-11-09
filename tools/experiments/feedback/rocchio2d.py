"""The two-term example of the relevance-feedback article: Rocchio and Ide's two variants in a
plane whose axes are the weights of *rocket* and *nozzle*. Prints every intermediate vector, the
angle of each revised query, and the cosine ranking of two unseen documents. The same numbers
are computed by app/static/wiki/demos/rocchio-plane.js and drawn by tools/figures/relevance-feedback.py.

Run: python tools/experiments/feedback/rocchio2d.py
"""
import math

Q0 = (1.0, 0.0)
REL = {"R1": (0.6, 0.8), "R2": (0.2, 0.9)}
NON = {"N1": (0.9, 0.1), "N2": (0.7, 0.0)}
UNSEEN = {"U1": (0.1, 0.7), "U2": (0.8, 0.3)}


def add(a, b, s=1.0):
    return (a[0] + s * b[0], a[1] + s * b[1])


def centroid(vs):
    vs = list(vs)
    return (sum(v[0] for v in vs) / len(vs), sum(v[1] for v in vs) / len(vs))


def cos(a, b):
    return (a[0] * b[0] + a[1] * b[1]) / (math.hypot(*a) * math.hypot(*b))


def clip(v):
    return (max(v[0], 0.0), max(v[1], 0.0))


def rocchio(alpha=1.0, beta=0.75, gamma=0.15):
    q = (alpha * Q0[0], alpha * Q0[1])
    q = add(q, centroid(REL.values()), beta)
    q = add(q, centroid(NON.values()), -gamma)
    return clip(q)


def ide_regular():
    q = Q0
    for v in REL.values():
        q = add(q, v)
    for v in NON.values():
        q = add(q, v, -1)
    return clip(q)


def top_nonrelevant(q=Q0):
    return max(NON, key=lambda k: (cos(q, NON[k]), k))


def ide_dec_hi():
    q = Q0
    for v in REL.values():
        q = add(q, v)
    return clip(add(q, NON[top_nonrelevant()], -1))


def angle(v):
    return math.degrees(math.atan2(v[1], v[0]))


if __name__ == "__main__":
    print("relevant centroid", centroid(REL.values()), "nonrelevant centroid", centroid(NON.values()))
    print("cosines with q0:", {k: round(cos(Q0, v), 4) for k, v in {**REL, **NON, **UNSEEN}.items()})
    print("top nonrelevant for q0:", top_nonrelevant())
    for name, q in (("q0", Q0), ("Rocchio 1/0.75/0.15", rocchio()), ("Rocchio 1/0.75/0", rocchio(gamma=0)),
                    ("Rocchio 1/0.5/0.5", rocchio(1, 0.5, 0.5)), ("Ide regular", ide_regular()),
                    ("Ide dec-hi", ide_dec_hi())):
        r = sorted(UNSEEN, key=lambda k: -cos(q, UNSEEN[k]))
        print(f"{name:20s} q = ({q[0]:.4f}, {q[1]:.4f})  angle {angle(q):5.1f} deg  "
              + "  ".join(f"cos {k} {cos(q, UNSEEN[k]):.3f}" for k in UNSEEN) + f"  order {r}")
