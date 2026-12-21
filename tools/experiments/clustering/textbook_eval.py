"""Manning et al. (2008) section 16.3 example: 17 points, 3 clusters (x, o, diamond).

Prints and asserts the measures of clustering-evaluation.md for the example and for its two degenerate
clusterings (seventeen singletons, one cluster). Every assert compares a value rounded as the page prints it,
computed from unrounded values. Run: python textbook_eval.py
"""
import collections, math

CLUSTERS = [["x"]*5 + ["o"], ["x"] + ["o"]*4 + ["d"], ["x"]*2 + ["d"]*3]


def measures(clusters):
    a, g = [], []
    for k, c in enumerate(clusters):
        for lab in c: a.append(k); g.append(lab)
    n = len(g)
    purity = sum(collections.Counter(c).most_common(1)[0][1] for c in clusters) / n
    ca, cg, joint = collections.Counter(a), collections.Counter(g), collections.Counter(zip(a, g))
    I = sum(v / n * math.log(n * v / (ca[k] * cg[j])) for (k, j), v in joint.items())
    H = lambda c: -sum(v / n * math.log(v / n) for v in c.values())
    pairs = lambda c: sum(v * (v - 1) // 2 for v in c.values())
    tp_fp, tp, tp_fn, total = pairs(ca), pairs(joint), pairs(cg), n * (n - 1) // 2
    fp, fn = tp_fp - tp, tp_fn - tp; tn = total - tp - fp - fn
    P = tp / (tp + fp) if tp + fp else 0.0
    R = tp / (tp + fn) if tp + fn else 0.0
    F = lambda b: (b * b + 1) * tp / ((b * b + 1) * tp + b * b * fn + fp) if tp else 0.0   # count form of F_beta
    return dict(purity=purity, NMI=I / ((H(ca) + H(cg)) / 2), TP=tp, FP=fp, FN=fn, TN=tn, total=total,
                RI=(tp + tn) / total, F1=F(1), F5=F(5), P=P, R=R)


r3 = lambda v: round(v, 3)
m = measures(CLUSTERS)
print("purity", r3(m["purity"]), "NMI", r3(m["NMI"]), "TP", m["TP"], "FP", m["FP"], "FN", m["FN"], "TN", m["TN"],
      "RI", r3(m["RI"]), "F1", r3(m["F1"]), "F5", r3(m["F5"]))
assert r3(m["purity"]) == 0.706 and m["purity"] == 12 / 17
assert r3(m["NMI"]) == 0.365
assert (m["TP"], m["FP"], m["FN"], m["TN"], m["total"]) == (20, 20, 24, 72, 136)
assert r3(m["RI"]) == 0.676 and m["RI"] == 92 / 136
assert r3(m["F1"]) == 0.476 and abs(m["F1"] - 40 / 84) < 1e-12
assert r3(m["F5"]) == 0.456 and abs(m["F5"] - 520 / 1140) < 1e-12
# the count form agrees with the textbook's (beta^2 + 1) P R / (beta^2 P + R)
assert abs(m["F5"] - 26 * m["P"] * m["R"] / (25 * m["P"] + m["R"])) < 1e-12
assert abs(m["F1"] - 2 * m["P"] * m["R"] / (m["P"] + m["R"])) < 1e-12

docs = [lab for c in CLUSTERS for lab in c]
single = measures([docs])                          # one cluster holding all seventeen
singletons = measures([[lab] for lab in docs])     # one document per cluster
for name, s in (("one cluster", single), ("singletons", singletons)):
    print(f"{name}: purity {r3(s['purity'])} TP {s['TP']} FP {s['FP']} FN {s['FN']} TN {s['TN']} "
          f"RI {r3(s['RI'])} F1 {r3(s['F1'])} F5 {r3(s['F5'])}")
assert (single["TP"], single["FP"], single["FN"], single["TN"]) == (44, 92, 0, 0)
assert r3(single["purity"]) == 0.471 and r3(single["RI"]) == 0.324 and single["RI"] == 44 / 136
assert r3(single["F1"]) == 0.489 and abs(single["F1"] - 88 / 180) < 1e-12
assert r3(single["F5"]) == 0.926 and abs(single["F5"] - 1144 / 1236) < 1e-12
assert (singletons["TP"], singletons["FP"], singletons["FN"], singletons["TN"]) == (0, 0, 44, 92)
assert singletons["purity"] == 1 and singletons["RI"] == 92 / 136 == m["RI"]   # the singletons tie the clustering
assert singletons["F1"] == 0 and singletons["F5"] == 0
print("asserts passed")
