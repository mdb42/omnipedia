"""Every number of the library article evaluating-retrieval-augmented-systems.

Replay only: reads the recorded runs (context_runs.py, answer_judge_runs.py), the reading judgments
data/hand-answers.tsv, and the site's relevance judgments through site_judges.py (git, commit 817b13a); calls no
API. Standard library only, so it runs under either Python with identical output. Checks every number shown on
the page (pagecheck.py). Exact arithmetic with Fractions; rounding half up.
"""
from __future__ import annotations

import math
from fractions import Fraction as F
from pathlib import Path

import answer_judge_runs as aj
import context_runs as cr
import hand_samples as hs
import llm
import ragdata
import site_judges as sj
from pagecheck import PageCheck, fmt

pc = PageCheck("evaluating-retrieval-augmented-systems")
corpus = ragdata.corpus()
tops = cr.bm25_top20()


def avail(ex, k):
    return int(any(ragdata.has_answer(corpus[p]["text"], ex["answers"]) for p, _ in tops[ex["qid"]][:k]))


def gold_rank(ex):
    ids = [p for p, _ in tops[ex["qid"]]]
    g = f"gold:{ex['qid']}"
    return ids.index(g) + 1 if g in ids else None


# ------------------------------------------------------------------------------------------- decomposition
D = {}
for tag in ("opus", "haiku"):
    qs = cr.model_questions(tag)
    recs = {}
    recs.update(cr.load(tag, "position"))
    recs.update(cr.load(tag, "bm25"))
    hit = {c: {ex["qid"]: ragdata.score(llm.text(recs[f"{ex['qid']}-{c}"]), ex["answers"]) for ex in qs}
           for c in cr.POS_CONDS + cr.BM25_CONDS}
    d = {"n": len(qs), "hit": hit}
    for k in cr.KS:
        c = f"bm25k{k:02d}"
        cells = {}
        for ex in qs:
            key = (avail(ex, k), hit[c][ex["qid"]], hit["closedbook"][ex["qid"]])
            cells[key] = cells.get(key, 0) + 1
        d[k] = {f"{a}{r}{b}": cells.get((a, r, b), 0) for a in (0, 1) for r in (0, 1) for b in (0, 1)}
        # KILT-style: the NQ-annotated passage (the gold chunk) as provenance, R = 1, so R-precision = gold ranked 1st
        rp = [int(gold_rank(ex) == 1) for ex in qs]
        d[k]["rprec"] = sum(rp)
        d[k]["kilt_acc"] = sum(1 for ex, r in zip(qs, rp) if r and hit[c][ex["qid"]])
        d[k]["gold_in_k"] = sum(1 for ex in qs if gold_rank(ex) is not None and gold_rank(ex) <= k)
    d["oracle_wrong"] = [ex["qid"] for ex in qs if not hit["oracle"][ex["qid"]]]
    D[tag] = d

# ------------------------------------------------------------------------------------------- what the losses are
import re as _re

DECLINE = _re.compile(r"(do(es)?n['’]t|do(es)? not|no specific|not (mention|say|name|provide|specify|contain|include|"
                      r"give|identify|state)|cannot|can['’]t|none of|unable|no information)", _re.I)


def loss_ids(tag, k=5):
    """Questions wrong with BM25's top k and right closed-book (substring rule): retrieval losses."""
    d = D[tag]
    return [ex["qid"] for ex in cr.model_questions(tag)
            if d["hit"][f"bm25k{k:02d}"][ex["qid"]] == 0 and d["hit"]["closedbook"][ex["qid"]] == 1]


_bm = {t: cr.load(t, "bm25") for t in ("opus", "haiku")}
LOSS = {}
for tag in ("opus", "haiku"):
    ids_ = loss_ids(tag)
    first = {q: llm.text(_bm[tag][f"{q}-bm25k05"]).strip().split("\n")[0] for q in ids_}
    exs_ = {ex["qid"]: ex for ex in cr.model_questions(tag)}
    miss = [q for q in ids_ if not avail(exs_[q], 5)]
    LOSS[tag] = {"n": len(ids_), "miss": len(miss), "decline_words": sum(1 for q in miss if DECLINE.search(first[q]))}
hl = {}
for line in (Path(__file__).resolve().parent / "data" / "hand-losses.tsv").read_text(encoding="utf-8").splitlines():
    if line.startswith("#") or line.startswith("item\t") or not line.strip():
        continue
    p_ = line.split("\t")
    hl[p_[0]] = p_[1]
assert sorted(hl) == sorted(loss_ids("opus"))
_exo = {ex["qid"]: ex for ex in cr.model_questions("opus")}
LOSS["opus"]["read_miss"] = {c: sum(1 for q, v in hl.items() if v == c and not avail(_exo[q], 5))
                             for c in ("decline", "hedge", "wrong", "literal", "year")}
LOSS["opus"]["read_hit"] = {q: v for q, v in hl.items() if avail(_exo[q], 5)}

# ------------------------------------------------------------------------------------------- measuring the answer
lab = hs.labels("answers")
items, n_split, n_all = hs.answer_items()
ids = [i for i, _, _, _ in items]
assert set(ids) <= set(lab)
resp = aj.responses("opus")
JH, JO = aj.judge("opus", "haiku"), aj.judge("opus", "opus")
exs = {ex["qid"]: ex for ex in cr.model_questions("opus")}
rows = {}
for c in aj.OPUS_JUDGED:
    for q, ex in exs.items():
        rows[f"{q}-{c}"] = (ragdata.score(resp[(q, c)], ex["answers"]), JH[(q, c)], JO[(q, c)])
split = [i for i, v in rows.items() if len(set(v)) > 1]
una = [i for i, v in rows.items() if len(set(v)) == 1]
rnd = [i for i in ids if i in una]
assert len(split) == n_split and len(rnd) == 40 and set(split) <= set(ids)
M = {}
for j, name in ((0, "substring"), (1, "haiku"), (2, "opus")):
    a_s = sum(1 for i in split if rows[i][j] == lab[i])
    a_r = sum(1 for i in rnd if rows[i][j] == lab[i])
    M[name] = {"split": a_s, "rnd": a_r, "est": (a_s + F(len(una)) * F(a_r, 40)) / len(rows)}
# accuracy per condition under each measure, and under the reading (split items read; unanimous items keep the
# unanimous verdict, which the 40 sampled agreed with)
ACC = {}
for c in aj.OPUS_JUDGED:
    keys = [f"{q}-{c}" for q in exs]
    ACC[c] = {"substring": sum(rows[k][0] for k in keys), "haiku": sum(rows[k][1] for k in keys),
              "opus": sum(rows[k][2] for k in keys),
              "reading": sum(lab[k] if k in ids else rows[k][0] for k in keys),
              "split": sum(1 for k in keys if k in split)}
sub_miss = sum(1 for i in split if rows[i][0] == 0 and lab[i] == 1)
sub_false = sum(1 for i in split if rows[i][0] == 1 and lab[i] == 0)

# ------------------------------------------------------------------------------------------- the site's judges
S = sj.report()
E = sj.judge_effect()
mean = {w: F(sum(F(repr(x)) for x in E[w])) / len(E[w]) for w in (sj.OWNER, sj.FULL, sj.SKIM)}

# ------------------------------------------------------------------------------------------- page checks
Do, Dh = D["opus"], D["haiku"]
# the opening example
o205 = {c: Do["hit"][c]["nq0205"] for c in ("closedbook", "bm25k01", "bm25k05", "bm25k20")}
assert o205 == {"closedbook": 1, "bm25k01": 1, "bm25k05": 0, "bm25k20": 1}
ex205 = next(e for e in cr.model_questions("opus") if e["qid"] == "nq0205")
assert gold_rank(ex205) == 8 and avail(ex205, 5) == 0
pc.has("among which the answering passage sits eighth")
# the eight-cell table, top five
labels = [("111", "$A=1, Y=1, B=1$"), ("110", "$A=1, Y=1, B=0$ (retrieval gain)"),
          ("101", "$A=1, Y=0, B=1$ (reader failure and retrieval loss)"), ("100", "$A=1, Y=0, B=0$ (reader failure)"),
          ("011", "$A=0, Y=1, B=1$ (answered from memory)"), ("010", "$A=0, Y=1, B=0$"),
          ("001", "$A=0, Y=0, B=1$ (retrieval failure and retrieval loss)"), ("000", "$A=0, Y=0, B=0$ (retrieval failure)")]
for key, lab_ in labels:
    pc.has(f"| {lab_} | {Do[5][key]} | {Dh[5][key]} |")
pc.has("| Total | 150 | 300 |")
assert len(corpus) == 50769
pc.has("50,769 Wikipedia passages")


def acc_cells(d):
    return {"avail": sum(v for k_, v in d.items() if len(k_) == 3 and k_[0] == "1"),
            "right": sum(v for k_, v in d.items() if len(k_) == 3 and k_[1] == "1"),
            "cb": sum(v for k_, v in d.items() if len(k_) == 3 and k_[2] == "1"),
            "gain": d["110"] + d["010"], "loss": d["101"] + d["001"],
            "fail_ret_wrong": d["001"] + d["000"], "reader_fail": d["101"] + d["100"]}


ao5, ah5, ao20, ah20 = acc_cells(Do[5]), acc_cells(Dh[5]), acc_cells(Do[20]), acc_cells(Dh[20])
assert (ao5["avail"], ah5["avail"]) == (71, 144)
pc.has("for 71 of Opus's 150 questions and 144 of Haiku's 300")
assert (ao5["fail_ret_wrong"], 150 - ao5["right"], ah5["fail_ret_wrong"], 300 - ah5["right"]) == (45, 56, 129, 153)
pc.has("45 of Opus's 56 and 129 of Haiku's 153")
assert (ao5["gain"], ao5["loss"], ao5["right"], ao5["cb"]) == (9, 19, 94, 104)
pc.has("It gained 9 questions and lost 19")
pc.has("94 against 104")
pc.has("It also answered 34 questions from memory when retrieval failed")
assert Do[5]["011"] == 34
assert (ah5["gain"], ah5["loss"], ah5["right"], ah5["cb"]) == (49, 65, 147, 163)
pc.has("It gained 49 and lost 65")
assert (ao5["reader_fail"], ah5["reader_fail"]) == (11, 24)
pc.has("Opus was wrong on 11 of the 71 questions")
pc.has("Haiku on 24 of 144")
assert (150 - ao20["avail"], 300 - ah20["avail"]) == (28, 52)
assert (ao20["gain"], ao20["loss"], ah20["gain"], ah20["loss"]) == (18, 8, 72, 32)
pc.has("retrieval failures fall to 28 of Opus's questions and 52 of Haiku's")
pc.has("18 against 8 for Opus and 72 against 32 for Haiku")
assert (len(Do["oracle_wrong"]), len(Dh["oracle_wrong"])) == (17, 31)
pc.has("its 17 wrong answers for Opus and 31 for Haiku")

# measuring the answer
assert (len(rows), len(split), len(una), len(rnd)) == (450, 79, 371, 40)
pc.has("On 371 of the 450 responses the three automatic measures agree; on 79 they do not.")
for name, label in (("substring", "Substring"), ("haiku", "Haiku judge"), ("opus", "Opus judge")):
    m = M[name]
    pc.has(f"| {label} | {m['split']} | {m['rnd']} | {fmt(m['est'], 3)} |")
assert (sub_miss, sub_false) == (64, 7)
pc.has("called 64 responses wrong that the reading accepted, and 7 right")
for i in ("nq0003-gold09", "nq0936-closedbook", "nq1949-closedbook"):
    assert i in split and rows[i][0] == 0 and lab[i] == 1
pc.has('"health (hit) points"')
pc.has('"about 2.4 billion years ago"')
assert "health (hit) points" in resp[("nq0003", "gold09")] and "About 2.4 billion years ago" in resp[("nq0936", "closedbook")]
assert "Normans" in resp[("nq1949", "closedbook")]
for i, s_, h_, o_ in (("nq2198-gold09", 1, 0, 0), ("nq2198-bm25k05", 1, 0, 0), ("nq2198-closedbook", 1, 0, 1)):
    assert rows[i] == (s_, h_, o_) and lab[i] == 1
assert rows["nq0698-closedbook"][1] == 0 and lab["nq0698-closedbook"] == 1
assert rows["nq1649-bm25k05"][2] == 1 and lab["nq1649-bm25k05"] == 0
names = {"closedbook": "Closed-book", "gold09": "Answer tenth of twenty", "bm25k05": "BM25 top five"}
for c, a in ACC.items():
    pc.has(f"| {names[c]} | {a['substring']} | {a['haiku']} | {a['opus']} | {a['reading']} |")
diffs = sorted(ACC[c]["reading"] - ACC[c]["substring"] for c in ACC)
assert (diffs[0], diffs[-1]) == (17, 24)
pc.has("move by 17 to 24 questions in 150")

# KILT on the runs
assert (Do[5]["rprec"], Dh[5]["rprec"]) == (22, 51)
pc.chk(F(22, 150), "0.147")
pc.chk(F(51, 300), "0.170")
assert Do[5]["kilt_acc"] == 19 and Do[20]["kilt_acc"] == 20 and Do[1]["kilt_acc"] == 20
pc.chk(F(19, 150), "0.127")
pc.chk(F(94, 150), "0.627")
pc.chk(F(20, 150), "0.133")
pc.chk(F(114, 150), "0.760")
pc.has("(19 correct with five passages, 20 with one and with twenty)")

# Problem 1
p1 = cr  # noqa: F841
n12, n21 = 49, 65
tail = sum(math.comb(n12 + n21, x) for x in range(min(n12, n21) + 1))
pc.chk(F(2 * tail, 2 ** (n12 + n21)), "0.160")
pc.has("$74 + 3 + 24 + 62 = 163$")
pc.has("$74 + 46 + 24 + 3 = 147$")
# Problem 3
pc.has(r"$371 \times \tfrac{39}{40} = 361.725$")
assert 371 * F(39, 40) == F(361725, 1000)
pc.chk(M["substring"]["est"], "0.822")

# the site's records
fm = S[f"{sj.FULL}|{sj.OWNER}"]
skm = S[f"{sj.SKIM}|{sj.OWNER}"]
fs = S[f"{sj.FULL}|{sj.SKIM}"]
assert fm["n"] == 150 and (fm["higher_b"], fm["lower_b"]) == (30, 13)
pc.has("(30 disagreements to 13)")
for r_, e_, q_ in ((fm, "0.71", "0.88"), (skm, "0.68", "0.85"), (fs, "0.85", "0.94")):
    assert fmt(r_["exact"], 2) == e_ and fmt(r_["qwk"], 2) == q_
pc.has("exact agreement 0.71 and quadratic-weighted $\\kappa$ 0.88")
pc.has("owner against skim, 0.68 and 0.85; full read against skim, 0.85 and 0.94")
assert fm["bin_confusion"] == [[56, 14], [7, 73]]
pc.has("agree on 129 of the 150 pairs, " + fmt(fm["bin_exact"], 3) + ", with Cohen's $\\kappa$ " + fmt(fm["bin_kappa"], 3))
pc.has("the owner and the skim judge on " + fmt(skm["bin_exact"], 3) + ", $\\kappa$ " + fmt(skm["bin_kappa"], 3))
pc.has("In 14 of the 21 disagreements")
for w, s_ in ((sj.OWNER, "0.766"), (sj.FULL, "0.763"), (sj.SKIM, "0.751")):
    pc.chk(mean[w], s_)
assert max(mean.values()) - min(mean.values()) < F(15, 1000)
pc.has("within 0.015 of one another")
pc.has("by 0.0025 (" + fmt(mean[sj.OWNER], 4) + " against " + fmt(mean[sj.FULL], 4) + ")")
assert fmt(mean[sj.OWNER] - mean[sj.FULL], 4) == "0.0025"
# what Opus's and Haiku's retrieval losses are
assert LOSS["opus"]["n"] == 19 and LOSS["opus"]["miss"] == 18
assert LOSS["opus"]["read_miss"] == {"decline": 3, "hedge": 2, "wrong": 11, "literal": 1, "year": 1}
assert LOSS["opus"]["read_hit"] == {"nq2506": "wrong"}
pc.has("Of the 19 losses, 18 are retrieval failures.")
pc.has("finds 3 explicit declines")
pc.has("11 confident wrong answers taken from or prompted by the passages")
pc.has("The 19th loss, whose passages held the answer, names only a town.")
assert hl["nq0638"] == "year" and lab["nq0638-bm25k05"] == 1
assert (LOSS["haiku"]["n"], LOSS["haiku"]["miss"], LOSS["haiku"]["decline_words"], LOSS["opus"]["decline_words"]) == (65, 62, 38, 5)
pc.has("of the 62 losses with the answer not retrieved, 38 have a first line")
pc.has("against 5 of Opus's 18")
pc.has("(11 of its 18 retrieval-failure losses, by a reading)")
dOF = [a - b for a, b in zip(E[sj.OWNER], E[sj.FULL])]
assert (sum(1 for x in dOF if x > 1e-12), sum(1 for x in dOF if x < -1e-12)) == (13, 10)
pc.has("raises nDCG@10 for 13 queries and lowers it for 10, by up to " + fmt(F(repr(max(dOF))), 3))
pc.chk(F(repr(mean[sj.OWNER] - mean[sj.FULL])) if False else (mean[sj.OWNER] - mean[sj.FULL]), "0.002")

# Problem 4: query T38
qi = E["queries"].index("T38")
assert max(dOF) == dOF[qi]
g_owner = [3, 3, 2, 3, 2, 2, 2, 1, 2, 1]
g_full = [2, 3, 2, 2, 2, 1, 2, 1, 2, 1]
ideal_owner = [3, 3, 3] + [2] * 7
ideal_full = [3] + [2] * 9


def dcg(gs):
    return math.fsum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(gs))


gq = sj.qrels()
topq = sj.baseline_top10()["T38"]
for who, gl, il in ((sj.OWNER, g_owner, ideal_owner), (sj.FULL, g_full, ideal_full)):
    judged = {}
    for (qq, s_), dd in gq.items():
        if qq != "T38":
            continue
        if sj.OWNER in dd:
            judged[s_] = dd[who]
        else:
            other = [v for j_, v in dd.items() if j_ not in (sj.OWNER, sj.FULL)]
            judged[s_] = sum(other) / len(other)
    assert [judged.get(s_, 0) for s_ in topq] == gl
    assert sorted(judged.values(), reverse=True)[:10] == il
    assert abs(sj.ndcg10(topq, judged) - dcg(gl) / dcg(il)) < 1e-12
pc.chk(dcg(g_owner), "20.668")
pc.chk(dcg(ideal_owner), "22.154")
pc.chk(dcg(g_owner) / dcg(ideal_owner), "0.933")
pc.chk(dcg(g_full), "14.233")
pc.chk(dcg(ideal_full), "17.631")
pc.chk(dcg(g_full) / dcg(ideal_full), "0.807")
pc.chk(F(repr(dOF[qi])), "0.126")

# McNemar's exact test on the gains and losses, and on the two judges against the reading (added in revision)
def mcnemar(a, b):
    """Exact two-sided p-value of McNemar's test with discordant counts a and b."""
    return min(F(1), F(2 * sum(math.comb(a + b, x) for x in range(min(a, b) + 1)), 2 ** (a + b)))


P_O5 = mcnemar(ao5["gain"], ao5["loss"])
P_O20 = mcnemar(ao20["gain"], ao20["loss"])
P_H20 = mcnemar(ah20["gain"], ah20["loss"])
assert (ao5["gain"], ao5["loss"]) == (9, 19)
pc.chk(P_O5, "0.087")
pc.has("lost 19 ($p = 0.087$)")
pc.chk(P_O20, "0.076")
assert P_H20 < F(1, 1000)
pc.has("Haiku's is ($p < 0.001$)")
o_only = [i for i in split if rows[i][2] == lab[i] and rows[i][1] != lab[i]]
h_only = [i for i in split if rows[i][1] == lab[i] and rows[i][2] != lab[i]]
assert not any((rows[i][1] == lab[i]) != (rows[i][2] == lab[i]) for i in rnd)  # no discordant pair in the sample
assert (len(o_only), len(h_only)) == (10, 3)
pc.has("the Opus judge matched the reading on 10 split responses where Haiku did not, and Haiku on 3")
P_J = mcnemar(len(o_only), len(h_only))
pc.chk(P_J, "0.092")
assert Do[5]["gold_in_k"] == 62
pc.has("in the top five for 62 of Opus's questions")

if __name__ == "__main__":
    for tag, d in D.items():
        print(f"== {tag} n {d['n']}; oracle wrong {len(d['oracle_wrong'])}")
        for k in cr.KS:
            print(f"   k={k}: cells (avail,right,closedbook) {d[k]}")
        print("   losses", LOSS[tag])
    print(f"answers: {len(rows)} rows, {len(split)} split, {len(una)} unanimous; reader samples {len(ids)}")
    for name, m in M.items():
        print(f"   {name}: agrees with reading on {m['split']}/{len(split)} split, {m['rnd']}/40 random; est {fmt(m['est'], 3)}")
    print("   substring misses (0 but read 1):", sub_miss, "false (1 but read 0):", sub_false)
    for c, a in ACC.items():
        print("  ", c, a)
    for key, r in S.items():
        print(key, r["n"], fmt(r["exact"], 3), fmt(r["qwk"], 3), "bin", fmt(r["bin_exact"], 3), fmt(r["bin_kappa"], 3), r["bin_confusion"])
    for w in mean:
        print("baseline nDCG@10 over the 25 calibration queries with", w, "grades:", fmt(mean[w], 3))
    print("McNemar exact p: opus top 5", fmt(P_O5, 3), "; opus top 20", fmt(P_O20, 3), "; haiku top 20", fmt(P_H20, 6))
    print("judges against the reading on split responses: opus only", len(o_only), "haiku only", len(h_only), "p", fmt(P_J, 3))
    print("opus: annotated passage in BM25's top five for", Do[5]["gold_in_k"], "questions")
    pc.done()
