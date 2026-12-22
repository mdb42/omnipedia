"""Every number of the library article assembling-the-context, from the recorded runs.

Replay only: reads data/runs/context-*.jsonl.gz (made by context_runs.py) and data/runs/answerjudge-*.jsonl.gz
(answer_judge_runs.py); calls no API. Standard library only, so it runs under either Python (system 3.13 or the
repository's 3.11) with identical output. Writes data/assembling-the-context.json (read by
tools/figures/assembling-the-context.py) and checks every number shown on the page (pagecheck.py).

Exact arithmetic: accuracies are Fractions; McNemar's exact two-sided p-value is a Fraction; rounding is half up.
"""
from __future__ import annotations

import json
import math
import statistics
from fractions import Fraction as F
from pathlib import Path

import answer_judge_runs as aj
import context_runs as cr
import llm
import ragdata
from pagecheck import PageCheck, comma, fmt

HERE = Path(__file__).resolve().parent
OUT = HERE / "data" / "assembling-the-context.json"
pc = PageCheck("assembling-the-context")


def mcnemar_exact(a: list, b: list) -> tuple:
    """(n12, n21, two-sided exact p) for paired 0/1 outcomes: the sign test on the discordant pairs."""
    n12 = sum(1 for x, y in zip(a, b) if x == 1 and y == 0)
    n21 = sum(1 for x, y in zip(a, b) if x == 0 and y == 1)
    m = n12 + n21
    if m == 0:
        return n12, n21, F(1)
    tail = sum(math.comb(m, x) for x in range(min(n12, n21) + 1))
    return n12, n21, min(F(1), F(2 * tail, 2 ** m))


def load(tag: str):
    recs = {}
    recs.update(cr.load(tag, "position"))
    recs.update(cr.load(tag, "bm25"))
    return cr.model_questions(tag), recs


res = {"models": {}}
for tag in ("opus", "haiku"):
    qs, recs = load(tag)
    n = len(qs)
    hits = {c: [ragdata.score(llm.text(recs[f"{ex['qid']}-{c}"]), ex["answers"]) for ex in qs]
            for c in cr.POS_CONDS + cr.BM25_CONDS}
    judged = aj.judge(tag, "haiku")
    jhits = {c: [judged[(ex["qid"], c)] for ex in qs] for c in hits}
    usage = {c: [recs[f"{ex['qid']}-{c}"]["response"]["usage"] for ex in qs] for c in hits}
    cost = {c: [F(repr(recs[f"{ex['qid']}-{c}"]["cost_usd"])) for ex in qs] for c in hits}
    m = {"n": n, "acc": {c: sum(v) for c, v in hits.items()},
         "judged": {c: sum(1 for x in v if x == 1) for c, v in jhits.items()},
         "judged_none": {c: sum(1 for x in v if x is None) for c, v in jhits.items()},
         "input_tokens_median": {c: statistics.median(u["input_tokens"] for u in usage[c]) for c in hits},
         "output_tokens_median": {c: statistics.median(u["output_tokens"] for u in usage[c]) for c in hits},
         "cost_total": {c: str(sum(cost[c])) for c in hits}}
    # paired tests on the position conditions (Liu et al.'s contrasts: start vs middle, end vs middle)
    m["mcnemar"] = {}
    for a, b in (("gold00", "gold09"), ("gold19", "gold09"), ("gold00", "gold19"), ("gold00", "closedbook"),
                 ("gold19", "closedbook"), ("gold09", "closedbook"), ("oracle", "gold09"), ("oracle", "gold00")):
        n12, n21, p = mcnemar_exact(hits[a], hits[b])
        m["mcnemar"][f"{a}|{b}"] = {"n12": n12, "n21": n21, "p": str(p), "p_float": float(p)}
    m["mcnemar_extra"] = {}
    for a, b in (("bm25k05", "closedbook"), ("bm25k20", "closedbook"), ("bm25k01", "closedbook")):
        n12, n21, p = mcnemar_exact(hits[a], hits[b])
        m["mcnemar_extra"][f"{a}|{b}"] = {"n12": n12, "n21": n21, "p": str(p), "p_float": float(p)}
    m["_usage"] = usage
    worst = min(("gold00", "gold04", "gold09", "gold14", "gold19"), key=lambda c: (sum(hits[c]), c))
    best = max(("gold00", "gold04", "gold09", "gold14", "gold19"), key=lambda c: (sum(hits[c]), c))
    n12, n21, p = mcnemar_exact(hits[best], hits[worst])
    m["best_worst"] = {"best": best, "worst": worst, "n12": n12, "n21": n21, "p": str(p), "p_float": float(p)}
    # retrieval: top-k accuracy of BM25 and the decomposition of reader accuracy
    tops = cr.bm25_top20()
    corpus = ragdata.corpus()
    m["bm25"] = {}
    for k in cr.KS:
        c = f"bm25k{k:02d}"
        avail = [int(any(ragdata.has_answer(corpus[p]["text"], ex["answers"]) for p, _ in tops[ex["qid"]][:k]))
                 for ex in qs]
        gold_in = [int(any(p == f"gold:{ex['qid']}" for p, _ in tops[ex["qid"]][:k])) for ex in qs]
        right = hits[c]
        cb = hits["closedbook"]
        cell = {(r, a): sum(1 for x, y in zip(right, avail) if x == r and y == a) for r in (0, 1) for a in (0, 1)}
        # three-way: answer available, reader right, closed-book right
        three = {f"{a}{r}{b}": sum(1 for x, y, z in zip(avail, right, cb) if (x, y, z) == (a, r, b))
                 for a in (0, 1) for r in (0, 1) for b in (0, 1)}
        m["bm25"][k] = {"available": sum(avail), "gold_in_top_k": sum(gold_in), "right": sum(right),
                        "right_given_avail": cell[(1, 1)], "wrong_given_avail": cell[(0, 1)],
                        "right_given_miss": cell[(1, 0)], "wrong_given_miss": cell[(0, 0)], "three": three}
    res["models"][tag] = m
    m["_hits"] = hits

# ---------------------------------------------------------------------------------------------- page checks
O, H = res["models"]["opus"], res["models"]["haiku"]
assert O["n"] == 150 and H["n"] == 300
pc.has("150 questions")
pc.has("300 questions")


def p_str(p: float) -> str:
    return "p < 0.001" if p < 0.001 else "p = " + fmt(p, 3)


# The opening example: nq0298, Haiku right with the answer first, wrong with it tenth; Opus right everywhere
ex = next(e for e in cr.questions() if e["qid"] == "nq0298")
ctx = ragdata.with_gold_at(ex, 9)
assert sum(1 for c in ctx if c["title"] == "Don't Worry Be Happy (Guy Sebastian song)") == 11
pc.has("eleven come from the article on a later song")
iq_h = [e["qid"] for e in cr.model_questions("haiku")].index("nq0298")
iq_o = [e["qid"] for e in cr.model_questions("opus")].index("nq0298")
assert H["_hits"]["gold00"][iq_h] == 1 and H["_hits"]["gold09"][iq_h] == 0
assert all(O["_hits"][c][iq_o] == 1 for c in cr.POS_CONDS)
_rh = cr.load("haiku", "position")
assert "Guy Sebastian" in llm.text(_rh["nq0298-gold09"]).split("(")[0]
pc.has('answers "Guy Sebastian"')
pc.has("Opus answered that question correctly in all seven conditions")

# token counts (Opus): closed-book, one passage (oracle), five (bm25k05), twenty (gold positions)
tok = O["input_tokens_median"]
assert tok["closedbook"] == 52 and tok["oracle"] == 284 and tok["bm25k05"] == 1203.5
assert all(tok[c] == 4576.5 for c in ("gold00", "gold04", "gold09", "gold14", "gold19"))
for s_ in ("a median prompt of 52 tokens", "the answering passage alone, 284", "BM25's top five passages, 1,203.5",
           "twenty passages (the five position conditions together), 4,576.5"):
    pc.has(s_)

# Proposition 1 example: Opus with BM25
b1, b5, b20 = O["bm25"][1], O["bm25"][5], O["bm25"][20]
assert len(ragdata.corpus()) == 50769
pc.has("50,769-passage corpus")
assert (b1["available"], b5["available"], b20["available"]) == (25, 71, 122)
assert (b1["right"], b5["right"], b20["right"]) == (94, 94, 114)
pc.has("for 25, 71 and 122 questions")
pc.has("answered 94, 94 and 114 correctly")
assert b5["right_given_avail"] == 60 and b5["right_given_miss"] == 34
pc.chk(F(60, 71), "0.845")
pc.chk(F(34, 79), "0.430")
assert F(71, 150) * F(60, 71) + F(79, 150) * F(34, 79) == F(94, 150)
pc.has(r"\tfrac{71}{150} \times \tfrac{60}{71} + \tfrac{79}{150} \times \tfrac{34}{79} = \tfrac{94}{150}")
assert O["acc"]["closedbook"] == 104
pc.chk(F(94, 150), "0.627")
pc.chk(F(104, 150), "0.693")
t = O["mcnemar_extra"]["bm25k05|closedbook"]
assert (t["n12"], t["n21"]) == (9, 19)
pc.has(p_str(t["p_float"]))
pc.has("9 questions right only with the passages, 19 right only without")
pc.chk(F(114, 150), "0.760")

# the position table
for tag, m in (("opus", O), ("haiku", H)):
    for c in cr.POS_CONDS:
        pc.has(f"{m['acc'][c]} ({fmt(F(m['acc'][c], m['n']), 3)})")
# the McNemar table
rows = [("gold00|gold09", "Position 1 against 10"), ("gold19|gold09", "Position 20 against 10"),
        ("gold00|closedbook", "Position 1 against closed-book"), ("oracle|gold00", "Oracle against position 1")]
for key, label in rows:
    o, h = O["mcnemar"][key], H["mcnemar"][key]
    line = (f"| {label} | {o['n12']}, {o['n21']}, ${p_str(o['p_float'])}$ | "
            f"{h['n12']}, {h['n21']}, ${p_str(h['p_float'])}$ |")
    pc.has(line)
# observations
assert H["acc"]["gold00"] == 228 and sorted(H["acc"][c] for c in ("gold04", "gold09", "gold14", "gold19")) == [209, 212, 213, 215]
pc.has("on 209 to 215")
pc.has("24 questions to 8")
# the clearest of Haiku's ten position pairs, found by the script
_pairs = []
for _i, _a in enumerate(("gold00", "gold04", "gold09", "gold14", "gold19")):
    for _b in ("gold00", "gold04", "gold09", "gold14", "gold19")[_i + 1:]:
        _x = mcnemar_exact(H["_hits"][_a], H["_hits"][_b])
        _pairs.append((_x[2], _a, _b, _x[0], _x[1]))
_pairs.sort()
assert _pairs[0][1:] == ("gold00", "gold14", 26, 7), _pairs[0]
pc.has("position 1 against position 15, 26 questions to 7 ($" + p_str(float(_pairs[0][0])) + "$; "
       + fmt(min(F(1), _pairs[0][0] * 10), 3) + " after a Bonferroni correction for ten comparisons)")
# the reading of Opus's 19 retrieval losses (data/hand-losses.tsv; asserted in evaluating-retrieval-augmented-systems.py)
_hl = dict(ln.split("\t")[:2] for ln in (HERE / "data" / "hand-losses.tsv").read_text(encoding="utf-8").splitlines()
           if ln and not ln.startswith("#") and not ln.startswith("item\t"))
_qs = {e["qid"]: e for e in cr.model_questions("opus")}
_corp = ragdata.corpus()
_loss = [q for q in _qs if O["_hits"]["bm25k05"][list(_qs).index(q)] == 0 and O["_hits"]["closedbook"][list(_qs).index(q)] == 1]
assert sorted(_hl) == sorted(_loss) and len(_loss) == 19  # every loss labeled, nothing else
_miss = [q for q in _loss if not any(ragdata.has_answer(_corp[p]["text"], _qs[q]["answers"]) for p, _ in cr.bm25_top20()[q][:5])]
assert len(_miss) == 18 and [q for q in _loss if q not in _miss] == ["nq2506"]
assert [[_hl[q] for q in _miss].count(c) for c in ("decline", "hedge", "wrong", "literal", "year")] == [3, 2, 11, 1, 1]
pc.has("for 18 of them the passages lacked the answer")
assert O["mcnemar_extra"]["bm25k05|closedbook"]["n21"] == 19
pc.has("finds 3 that say the passages do not give the answer, 2 that give an adjacent answer")
pc.has("11 confident wrong answers taken from or prompted by the passages, 1 that answers the question as literally worded")
assert len(ragdata.examples()) == 2655
pc.has("2,655 twenty-passage examples")
pc.has("(12 to 9)")
assert sorted(O["acc"][c] for c in ("gold00", "gold04", "gold09", "gold14", "gold19")) == [112, 115, 117, 118, 120]
pc.has("range from 112 to 120")
bw = O["best_worst"]
assert (bw["best"], bw["worst"], bw["n12"], bw["n21"]) == ("gold04", "gold19", 8, 0)
pc.has("8 questions to 0 ($" + p_str(bw["p_float"]) + "$)")
pc.has("$p = " + fmt(min(1, F(bw["p"]) * 10), 3) + "$")
pc.has("Haiku's worst position, 209, is far above its closed-book 163")
pc.has("Opus answered 133 questions with the answering passage alone and 112 to 120")
pc.has("Haiku 269 and 209 to 228")
pc.has("one of 24 questions that Haiku answered")

# model-judged robustness (Haiku 5.5 judge, answer_judge_runs.py)
pos5 = ("gold00", "gold04", "gold09", "gold14", "gold19")
pc.has("Opus's five positions give " + ", ".join(str(O["judged"][c]) for c in pos5[:4]) + f" and {O['judged']['gold19']} correct")
pc.has("Haiku's " + ", ".join(str(H["judged"][c]) for c in pos5[:4]) + f" and {H['judged']['gold19']}.")
assert all(m_["judged_none"][c] == 0 for m_ in (O, H) for c in m_["judged_none"])

# Problem 1 (Haiku, BM25 top 20 and top 5)
h20, h5 = H["bm25"][20], H["bm25"][5]
assert (h20["right"], h20["available"], h20["right_given_avail"], h20["right_given_miss"]) == (203, 248, 191, 12)
assert (h5["available"], h5["right_given_avail"], h5["right_given_miss"]) == (144, 120, 27)
pc.chk(F(248, 300), "0.827")
pc.chk(F(191, 248), "0.770")
pc.chk(F(12, 52), "0.231")
pc.chk(F(203, 300), "0.677")
pc.chk(F(120, 144), "0.833")
pc.chk(F(27, 156), "0.173")
pc.chk(F(144, 300), "0.480")

# Problem 2
n12, n21 = H["mcnemar"]["gold00|gold09"]["n12"], H["mcnemar"]["gold00|gold09"]["n21"]
tail = sum(math.comb(32, x) for x in range(9))
assert (n12, n21) == (24, 8) and tail == 15033173
pc.has("2 \\times " + comma(tail).replace(",", "{,}"))
pc.has("4{,}294{,}967{,}296")
pc.chk(F(2 * tail, 2 ** 32), "0.007")
pc.has(f"The {300 - 32} questions answered alike")

# Problem 3
w1, w10, w20 = F(H["acc"]["gold00"], 300), F(H["acc"]["gold09"], 300), F(H["acc"]["gold19"], 300)
r = (F(6, 10), F(3, 10), F(1, 10))
best = r[0] * w1 + r[1] * w20 + r[2] * w10
own = r[0] * w1 + r[1] * w10 + r[2] * w20
worst = r[2] * w1 + r[0] * w10 + r[1] * w20
perms = []
import itertools
for perm in itertools.permutations(r):
    perms.append(perm[0] * w1 + perm[1] * w10 + perm[2] * w20)
assert max(perms) == best and min(perms) == worst
pc.chk(best, "0.7417")
pc.chk(own, "0.7397")
pc.chk(worst, "0.7150")
pc.chk(best - own, "0.0020")
pc.chk(best - worst, "0.0267")
for w, s_ in ((w1, "0.760"), (w20, "0.717"), (w10, "0.707")):
    pc.chk(w, s_)

# Problem 4 (constructed): exhaustive optimum and the repaired greedy rule
L = [600, 500, 400, 300]
V = [F(42, 100), F(30, 100), F(32, 100), F(15, 100)]
B = 1200
opt = max(sum(V[i] for i in S) for n_ in range(5) for S in itertools.combinations(range(4), n_)
          if sum(L[i] for i in S) <= B)
order = sorted(range(4), key=lambda i: -V[i] / L[i])
G, used, g = F(0), 0, None
for i in order:
    if used + L[i] <= B:
        G += V[i]
        used += L[i]
    else:
        g = i
        break
assert opt == F(77, 100) and G == F(74, 100) and V[g] == F(30, 100) and max(G, V[g]) >= opt / 2
for i, s_ in zip(range(4), ("0.000700", "0.000600", "0.000800", "0.000500")):
    pc.chk(V[i] / L[i], s_)

# Problem 5 (Opus costs at batch prices)
pos20 = sum(F(O["cost_total"][c]) for c in ("gold00", "gold04", "gold09", "gold14", "gold19"))
cb = F(O["cost_total"]["closedbook"])
pc.chk(pos20, "7.52")
pc.chk(cb, "0.17")
pc.chk(pos20 / 750, "0.0100")
pc.chk(cb / 150, "0.0011")
pc.chk(F(45765, 10) * 2 / 10 ** 6, "0.0092")
out20 = statistics.median(r_["output_tokens"] for c in ("gold00", "gold04", "gold09", "gold14", "gold19")
                          for r_ in O["_usage"][c])
assert out20 == 68, out20
pc.has("median response of 68 tokens")
assert round(float(pos20 / 750 / (cb / 150))) == 9
pc.has("gain in accuracy of 8 to 16 questions")

# run cost line
opus_cost = llm.Run("context-position-opus").cost() + llm.Run("context-bm25-opus").cost()
haiku_cost = llm.Run("context-position-haiku").cost() + llm.Run("context-bm25-haiku").cost()
pc.chk(opus_cost, "10.21")
pc.chk(haiku_cost, "0.50")

# fix round: Opus at position 20 against closed-book; judged spread; Problem 5's input share
t20 = O["mcnemar"]["gold19|closedbook"]
assert (t20["n12"], t20["n21"]) == (14, 6)
pc.has("only with the passages on 14 questions and only without them on 6")
pc.has("$" + p_str(t20["p_float"]) + "$")
assert p_str(t20["p_float"]) == "p = 0.115"
_oj = [O["judged"][c] for c in pos5]
assert max(_oj) - min(_oj) == 4
pc.has("within four questions")
_share = F(45765, 10) * 2 / 10 ** 6 / (pos20 / 750)
assert fmt(_share, 1) == "0.9"
pc.has("about nine tenths of the mean request")
# the oracle against the answer at each of the five positions, both models (opening: distractors cost accuracy
# wherever the answer sat)
oracle_pos = {}
for tag, m in (("opus", O), ("haiku", H)):
    oracle_pos[tag] = {c: mcnemar_exact(m["_hits"]["oracle"], m["_hits"][c]) for c in pos5}
    assert all(n12 > n21 for n12, n21, _ in oracle_pos[tag].values())
_wo = max(pos5, key=lambda c: oracle_pos["opus"][c][2])
assert _wo == "gold04" and oracle_pos["opus"][_wo][:2] == (18, 5)
pc.has("weakest at position 5, 18 questions to 5 ($" + p_str(float(oracle_pos["opus"][_wo][2])) + "$)")
assert max(x[2] for x in oracle_pos["haiku"].values()) < F(1, 1000)
pc.has("for Haiku every $p$ is below 0.001")

json_out = {"models": {t: {k: v for k, v in m.items() if not k.startswith("_")} for t, m in res["models"].items()},
            "positions": [0, 4, 9, 14, 19]}
OUT.write_text(json.dumps(json_out, indent=1, sort_keys=True) + "\n", encoding="utf-8")

if __name__ == "__main__":
    for tag, m in (("opus", O), ("haiku", H)):
        print(f"== {tag} (n = {m['n']})")
        for c in cr.POS_CONDS + cr.BM25_CONDS:
            print(f"  {c:10s} {m['acc'][c]:4d} {fmt(F(m['acc'][c], m['n']), 3)}  judged {m['judged'][c]:4d} "
                  f"(none {m['judged_none'][c]})  in {m['input_tokens_median'][c]}  out {m['output_tokens_median'][c]}"
                  f"  cost ${float(F(m['cost_total'][c])):.4f}")
        for key, t in m["mcnemar"].items():
            print(f"  McNemar {key}: n12 {t['n12']} n21 {t['n21']} p {t['p_float']:.4f}")
        print("  best/worst", m["best_worst"])
        for k, b in m["bm25"].items():
            print(f"  bm25 k={k}", b)
    for tag in ("opus", "haiku"):
        for c in pos5:
            n12, n21, p = oracle_pos[tag][c]
            print(f"  {tag} McNemar oracle|{c}: n12 {n12} n21 {n21} p {float(p):.4f}")
    # cross-page checks (appended): what attribution-and-citation.md says of these runs and their corpus
    import citation_runs as cit
    xp = PageCheck("attribution-and-citation")
    assert [e["qid"] for e in cit.questions()] == [e["qid"] for e in cr.questions()[:50]]
    assert {e["qid"] for e in cit.questions()} <= {e["qid"] for e in cr.model_questions("opus")}
    xp.has("The run uses the first 50 of the questions drawn in [[assembling-the-context|")
    xp.has(f"BM25's top five passages from the {comma(len(ragdata.corpus()))}-passage corpus described there")
    _maxt = {r_["request"]["max_tokens"] for t_ in ("opus", "haiku") for f_ in ("position", "bm25")
             for r_ in llm.Run(cr.run_name(t_, f_)).records.values()}
    assert _maxt == {1024} and cr.SYSTEM.startswith("Answer with a short phrase")
    xp.has(f"(a short-answer system prompt, a limit of {comma(_maxt.pop())} output tokens)")
    # the majority-leader question: BM25's top five name 2008 and 2009 and not the gold answer; Opus answered 2009
    _ex663 = next(e for e in cr.questions() if e["qid"] == "nq0663")
    _t663 = " ".join(c_["text"] for c_ in cr.contexts(_ex663, "bm25k05"))
    assert "2008" in _t663 and "2009" in _t663 and not ragdata.has_answer(_t663, _ex663["answers"])
    assert "2009" in llm.text(llm.Run("context-bm25-opus").records["nq0663-bm25k05"])
    assert O["_hits"]["bm25k05"][[e["qid"] for e in cr.model_questions("opus")].index("nq0663")] == 0
    xp.has("its holders in 2008 and 2009, and Opus named a holder from 2009")
    assert not xp.missing, f"attribution-and-citation: not on the page: {xp.missing}"
    print(f"cross-page checks passed: {xp.n}")
    pc.done()
