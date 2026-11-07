"""Manning et al. (2008) section 16.3 example: 17 points, 3 clusters (x, o, diamond)."""
import collections, math
clusters = [["x"]*5 + ["o"], ["x"] + ["o"]*4 + ["d"], ["x"]*2 + ["d"]*3]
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
P, R = tp / (tp + fp), tp / (tp + fn)
print("purity", round(purity, 3), "NMI", round(I / ((H(ca) + H(cg)) / 2), 3), "TP", tp, "FP", fp, "FN", fn, "TN", tn,
      "RI", round((tp + tn) / total, 3), "F1", round(2 * P * R / (P + R), 3), "F5", round(26 * P * R / (25 * P + R), 3))
