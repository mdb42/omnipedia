"""The two-term example of the library page Relevance Feedback: Rocchio and Ide's two variants in a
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

    print('\n== Reference pass (Nov 2026)')
    close = lambda a, b, tol=5e-4: abs(a - b) < tol
    dot = lambda a, b: a[0] * b[0] + a[1] * b[1]
    unit = lambda v: (v[0] / math.hypot(*v), v[1] / math.hypot(*v))
    mr, mn = centroid(REL.values()), centroid(NON.values())

    # --- the optimal query: maximize (mean of q.d over relevant) - (mean over nonrelevant), |q| = 1 ---
    def objective(q):
        return (sum(dot(q, d) for d in REL.values()) / len(REL)
                - sum(dot(q, d) for d in NON.values()) / len(NON))
    diff = (mr[0] - mn[0], mr[1] - mn[1])
    thetas = [i / 100 for i in range(36000)]
    best = max(thetas, key=lambda t: objective((math.cos(math.radians(t)), math.sin(math.radians(t)))))
    print(f"centroid difference ({diff[0]:.2f}, {diff[1]:.2f}), length {math.hypot(*diff):.4f}, angle {angle(diff):.2f} deg; "
          f"grid maximizer at {best:.2f} deg, value {objective(unit(diff)):.4f}")
    assert close(diff[0], -0.40, 1e-12) and close(diff[1], 0.80, 1e-12)
    assert abs(best - angle(diff)) <= 0.01 and close(objective(unit(diff)), math.hypot(*diff), 1e-12)
    assert close(math.hypot(*diff), 0.8944, 5e-5) and close(angle(diff), 116.57, 5e-3)
    for name, q in (("q0", Q0), ("Rocchio qm", rocchio())):
        print(f"  objective at the direction of {name}: {objective(unit(q)):.4f}")
    assert close(objective(unit(Q0)), -0.40, 1e-12) and close(objective(unit(rocchio())), 0.0239, 5e-5)
    # the other reading: cosine with the two centroids; the maximizer is the difference of the UNIT centroids
    obj2 = lambda q: cos(q, mr) - cos(q, mn)
    best2 = max(thetas, key=lambda t: obj2((math.cos(math.radians(t)), math.sin(math.radians(t)))))
    d2 = (unit(mr)[0] - unit(mn)[0], unit(mr)[1] - unit(mn)[1])
    print(f"cosine-with-centroids objective: maximizer at {best2:.2f} deg; unit-centroid difference "
          f"({d2[0]:.4f}, {d2[1]:.4f}) at {angle(d2):.2f} deg")
    assert abs(best2 - angle(d2)) <= 0.01 and close(angle(d2), 124.19, 5e-3)
    assert close(d2[0], -0.5723, 5e-5) and close(d2[1], 0.8424, 5e-5)
    assert close(math.hypot(*mr), 0.939) and close(math.hypot(*mn), 0.802)
    assert close(unit(mr)[0], 0.4258, 5e-5) and close(unit(mr)[1], 0.9048, 5e-5)
    assert close(unit(mn)[0], 0.9981, 5e-5) and close(unit(mn)[1], 0.0624, 5e-5)

    # Manning, Raghavan and Schütze's objective (eq. 9.1): average COSINE, i.e. the same J with every document scaled to length 1
    ur = centroid([unit(d) for d in REL.values()])
    un = centroid([unit(d) for d in NON.values()])
    d3 = (ur[0] - un[0], ur[1] - un[1])
    objc = lambda q: (sum(cos(q, d) for d in REL.values()) / len(REL) - sum(cos(q, d) for d in NON.values()) / len(NON))
    best3 = max(thetas, key=lambda t: objc((math.cos(math.radians(t)), math.sin(math.radians(t)))))
    print(f"average-cosine objective: unit-document centroids ({ur[0]:.4f}, {ur[1]:.4f}) and ({un[0]:.4f}, {un[1]:.4f}); "
          f"difference ({d3[0]:.4f}, {d3[1]:.4f}) at {angle(d3):.1f} deg, maximum {math.hypot(*d3):.3f}; "
          f"grid maximizer {best3:.2f} deg; at q0 {objc(Q0):.3f}, at Rocchio qm {objc(rocchio()):.3f}")
    assert abs(best3 - angle(d3)) <= 0.01 and close(objc(unit(d3)), math.hypot(*d3), 1e-12)
    assert close(ur[0], 0.4085, 5e-5) and close(ur[1], 0.8881, 5e-5) and close(un[0], 0.9969, 5e-5) and close(un[1], 0.0552, 5e-5)
    assert close(d3[0], -0.5885, 5e-5) and close(d3[1], 0.8329, 5e-5) and close(angle(d3), 125.2, 0.05)
    assert close(math.hypot(*d3), 1.020) and close(objc(rocchio()), -0.127)
    assert [round(math.hypot(*v), 3) for v in (REL["R1"], REL["R2"], NON["N1"], NON["N2"])] == [1.0, 0.922, 0.906, 0.7]
    # the plane numbers the page prints: cosines with q0, the revised queries, their angles and the U1/U2 order
    c0 = {k: cos(Q0, v) for k, v in {**REL, **NON, **UNSEEN}.items()}
    assert [round(c0[k], 3) for k in ("R1", "R2", "N1", "N2", "U1", "U2")] == [0.6, 0.217, 0.994, 1.0, 0.141, 0.936]
    assert close(angle(rocchio()), 28.1, 0.05) and close(angle(rocchio(gamma=0)), 26.1, 0.05)
    assert close(rocchio(gamma=0)[0], 1.30, 1e-12) and close(rocchio(gamma=0)[1], 0.6375, 1e-12)
    assert close(rocchio(1, 0.5, 0.5)[0], 0.80, 1e-12) and close(rocchio(1, 0.5, 0.5)[1], 0.40, 1e-12)
    assert close(angle(rocchio(1, 0.5, 0.5)), 26.6, 0.05)
    assert close(cos(rocchio(), UNSEEN["U1"]), 0.591) and close(cos(rocchio(), UNSEEN["U2"]), 0.991)
    assert cos(rocchio(), UNSEEN["U2"]) > cos(rocchio(), UNSEEN["U1"])
    qr, qh = ide_regular(), ide_dec_hi()
    assert close(qr[0], 0.2, 1e-12) and close(qr[1], 1.6, 1e-12) and close(angle(qr), 82.9, 0.05)
    assert top_nonrelevant() == "N2"
    assert close(qh[0], 1.1, 1e-12) and close(qh[1], 1.7, 1e-12) and close(angle(qh), 57.1, 0.05)
    for q in (qr, qh):
        assert cos(q, UNSEEN["U1"]) > cos(q, UNSEEN["U2"])
    # Problem 4's last sentence: beta = 2 with Rocchio's gamma leaves U2 ahead; Ide dec-hi (beta 2, N2 at full strength) does not
    q2 = rocchio(1, 2, 0.15)
    assert cos(q2, UNSEEN["U2"]) > cos(q2, UNSEEN["U1"])
    qh2 = add(add(Q0, mr, 2), NON["N2"], -1)
    assert close(qh2[0], qh[0], 1e-12) and close(qh2[1], qh[1], 1e-12)
    print("plane asserts: ok")

    print("\nWorked problems")
    from collections import Counter

    def rocchio_terms(q0, rel, non, alpha, beta, gamma):
        terms = sorted(set(q0) | {t for d in rel + non for t in d})
        out = {}
        for t in terms:
            v = alpha * q0.get(t, 0)
            v += beta * sum(d.get(t, 0) for d in rel) / len(rel) if rel else 0
            v -= gamma * sum(d.get(t, 0) for d in non) / len(non) if non else 0
            out[t] = v
        return out

    # 1. adapted from Manning, Raghavan and Schütze (2008), Exercise 9.5, with new data
    q0 = Counter("cheap flights cheap hotels discount flights".split())
    d1 = Counter("cheap paris flights cheap flights".split())
    d2 = Counter("luxury hotels paris".split())
    raw = rocchio_terms(q0, [d1], [d2], 1, 0.75, 0.25)
    print("1.", {t: round(v, 2) for t, v in raw.items()})
    assert raw == {"cheap": 3.5, "discount": 1.0, "flights": 3.5, "hotels": 0.75, "luxury": -0.25, "paris": 0.5}
    assert {t: max(v, 0) for t, v in raw.items()}["luxury"] == 0

    # 2. adapted from Exercise 9.6, with new data
    q0 = Counter("jaguar speed".split())
    t1 = Counter("jaguar top speed cat".split())
    t2 = Counter("jaguar cat rainforest habitat".split())
    t3 = Counter("jaguar car top speed".split())
    raw = rocchio_terms(q0, [t1, t2], [t3], 1, 1, 1)
    print("2. before clipping", raw)
    print("   after clipping ", {t: max(v, 0) for t, v in raw.items()})
    assert raw == {"car": -1.0, "cat": 1.0, "habitat": 0.5, "jaguar": 1.0, "rainforest": 0.5, "speed": 0.5, "top": -0.5}
    assert {t for t, v in raw.items() if v < 0} == {"car", "top"}

    # 3. a revised query that is farther from the relevant centroid than the original was
    #    (alpha = 1, beta = 0.1, gamma = 0.5; relevant R1 and R2; one judged nonrelevant document at U1's position)
    q0b, dn = (1.0, 0.5), UNSEEN["U1"]
    qm = (q0b[0] + 0.1 * mr[0] - 0.5 * dn[0], q0b[1] + 0.1 * mr[1] - 0.5 * dn[1])
    print(f"3. q0 ({q0b[0]}, {q0b[1]}) at {angle(q0b):.1f} deg, cos with relevant centroid {cos(q0b, mr):.3f}; "
          f"qm ({qm[0]:.2f}, {qm[1]:.3f}) at {angle(qm):.1f} deg, cos {cos(qm, mr):.3f}; centroid at {angle(mr):.1f} deg")
    assert close(qm[0], 0.99, 1e-12) and close(qm[1], 0.235, 1e-12)
    assert close(cos(q0b, mr), 0.785) and close(cos(qm, mr), 0.623) and cos(qm, mr) < cos(q0b, mr)
    assert close(angle(q0b), 26.6, 0.05) and close(angle(qm), 13.4, 0.05) and close(angle(mr), 64.8, 0.05)
    dist = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1])
    print(f"   Euclidean distance to the relevant centroid: {dist(q0b, mr):.3f} -> {dist(qm, mr):.3f}")
    assert close(dist(q0b, mr), 0.695) and close(dist(qm, mr), 0.852)

    # 4. how large beta must be (alpha = 1, gamma = 0.15) for U1 to overtake U2
    u1, u2 = unit(UNSEEN["U1"]), unit(UNSEEN["U2"])
    w = (u1[0] - u2[0], u1[1] - u2[1])
    # q(beta) = (0.88 + 0.40 beta, 0.85 beta - 0.0075); the cosines are equal when q.w = 0
    const = w[0] * 0.88 + w[1] * (-0.0075)
    slope = w[0] * 0.40 + w[1] * 0.85
    beta_star = -const / slope
    print(f"4. u1 - u2 = ({w[0]:.4f}, {w[1]:.4f}); q.w = {slope:.4f} beta {const:+.4f}; equal at beta = {beta_star:.3f}")
    assert close(w[0], -0.7949, 5e-5) and close(w[1], 0.6388, 5e-5)
    assert close(slope, 0.2250, 5e-5) and close(const, -0.7043, 5e-5) and close(beta_star, 3.130, 5e-4)
    for b_ in (3.0, 3.2):
        q = rocchio(1, b_, 0.15)
        print(f"   beta {b_}: q ({q[0]:.3f}, {q[1]:.4f}), cos U1 {cos(q, UNSEEN['U1']):.4f}, cos U2 {cos(q, UNSEEN['U2']):.4f}")
    assert cos(rocchio(1, 3.0, 0.15), UNSEEN["U1"]) < cos(rocchio(1, 3.0, 0.15), UNSEEN["U2"])
    assert cos(rocchio(1, 3.2, 0.15), UNSEEN["U1"]) > cos(rocchio(1, 3.2, 0.15), UNSEEN["U2"])
    assert [round(cos(rocchio(1, b_, 0.15), UNSEEN[k]), 4) for b_ in (3.0, 3.2) for k in ("U1", "U2")] == [0.8558, 0.8646, 0.8625, 0.8579]
    assert [round(x, 4) for x in u1 + u2] == [0.1414, 0.9899, 0.9363, 0.3511]
    qd = rocchio()
    assert close(qd[0], 1.18, 1e-12) and close(qd[1], 0.63, 1e-12)
