"""Every number of the library article attribution-and-citation, from the recorded runs and reading judgments.

Replay only: reads data/runs/citation-*.jsonl.gz (citation_runs.py), data/hand-support.tsv and
data/hand-example.tsv; calls no API. Standard library only, so it runs under either Python with identical output.
Checks every number shown on the page (pagecheck.py). Exact arithmetic with Fractions; rounding half up.
"""
from __future__ import annotations

from fractions import Fraction as F
from pathlib import Path

import citation_runs as cit
import hand_samples as hs
import llm
from pagecheck import PageCheck, fmt

HERE = Path(__file__).resolve().parent
pc = PageCheck("attribution-and-citation")
QS = cit.questions()


def read_tsv(name: str) -> dict:
    out = {}
    for line in (HERE / "data" / name).read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or line.startswith("item\t") or not line.strip():
            continue
        p = line.split("\t")
        out[p[0]] = int(p[1])
    return out


def kappa2(pairs: list) -> F:
    """Cohen's kappa for two binary judges (each judge's own rates for chance agreement)."""
    n = len(pairs)
    po = F(sum(1 for a, b in pairs if a == b), n)
    pa, pb = F(sum(a for a, _ in pairs), n), F(sum(b for _, b in pairs), n)
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe)


# ------------------------------------------------------------------------------------------- the runs
R = {}
for at in ("opus", "haiku"):
    ans = cit.answers(at)
    texts = {ex["qid"]: llm.text(ans[ex["qid"]]) for ex in QS}
    sts = {q: cit.statements(t) for q, t in texts.items()}
    J = {jt: cit.judgments(at, jt) for jt in ("haiku", "opus")}
    r = {"statements": sum(len(v) for v in sts.values()),
         "cited": sum(1 for v in sts.values() for _, c in v if c),
         "multi": sum(1 for v in sts.values() for _, c in v if len(c) >= 2),
         "citations": sum(len(c) for v in sts.values() for _, c in v),
         "checks": len(J["haiku"]),
         "none": {jt: sum(1 for x in J[jt].values() if x is None) for jt in J},
         "cost": llm.Run(f"citation-answers-{at}").cost()}
    for jt, j in J.items():
        rec_resp, prec_resp, rec_all, prec_all = [], [], [], []
        for ex in QS:
            sc = cit.scores(ex, texts[ex["qid"]], lambda cid, q=ex["qid"]: j.get((q, cid)))
            if sc["recall"]:
                rec_resp.append(F(sum(sc["recall"]), len(sc["recall"])))
            # an answer with no citations scores precision 0 (ALCE's released eval.py); none occurs in these runs
            assert sc["precision"], ex["qid"]
            prec_resp.append(F(sum(sc["precision"]), len(sc["precision"])))
            rec_all += sc["recall"]
            prec_all += sc["precision"]
        r[jt] = {"recall_macro": sum(rec_resp) / len(rec_resp), "precision_macro": sum(prec_resp) / len(prec_resp),
                 "recall_micro": F(sum(rec_all), len(rec_all)), "precision_micro": F(sum(prec_all), len(prec_all)),
                 "n_resp_rec": len(rec_resp), "n_resp_prec": len(prec_resp)}
    keys = sorted(J["haiku"])
    pairs = [(J["haiku"][k], J["opus"][k]) for k in keys]
    assert all(a is not None and b is not None for a, b in pairs)
    r["judge_agree"] = sum(1 for a, b in pairs if a == b)
    r["judge_kappa"] = kappa2(pairs)
    r["judge_table"] = {t: sum(1 for p in pairs if p == t) for t in ((1, 1), (1, 0), (0, 1), (0, 0))}
    r["judge_cost"] = {jt: llm.Run(f"citation-judge-{at}-by-{jt}").cost() + llm.Run(f"citation-judge-{at}-by-{jt}-retry").cost()
                       for jt in ("haiku", "opus")}
    R[at] = r

# ------------------------------------------------------------------------------------------- the reader
lab = read_tsv("hand-support.tsv")
items, n_dis, n_all = hs.support_items()
ids = [i for i, _, _ in items]
assert set(ids) <= set(lab)
JO = {jt: cit.judgments("opus", jt) for jt in ("haiku", "opus")}
dis = [i for i in ids if JO["haiku"][tuple(i.split("-", 1))] != JO["opus"][tuple(i.split("-", 1))]]
rnd = [i for i in ids if i not in dis]
assert len(dis) == n_dis and len(rnd) == 40
reader = {}
for jt in ("haiku", "opus"):
    reader[jt] = {"dis": sum(1 for i in dis if JO[jt][tuple(i.split("-", 1))] == lab[i]),
                  "rnd": sum(1 for i in rnd if JO[jt][tuple(i.split("-", 1))] == lab[i])}
    # estimate over all checks: the disagreement stratum is read in full, the agreement stratum by a sample
    n_agree_stratum = n_all - n_dis
    reader[jt]["est"] = (reader[jt]["dis"] + F(n_agree_stratum) * F(reader[jt]["rnd"], 40)) / n_all
reader_dis_ones = sum(lab[i] for i in dis)
rnd_reader_ones = sum(lab[i] for i in rnd)
# where the reader disagrees with both judges on the random stratum (the judges agree there)
rnd_both_wrong = [i for i in rnd if JO["opus"][tuple(i.split("-", 1))] != lab[i]]
haiku_lenient = sum(1 for i in dis if JO["haiku"][tuple(i.split("-", 1))] == 1 and lab[i] == 0)
opus_lenient = sum(1 for i in dis if JO["opus"][tuple(i.split("-", 1))] == 1 and lab[i] == 0)
haiku_strict = sum(1 for i in dis if JO["haiku"][tuple(i.split("-", 1))] == 0 and lab[i] == 1)
opus_strict = sum(1 for i in dis if JO["opus"][tuple(i.split("-", 1))] == 0 and lab[i] == 1)

# ------------------------------------------------------------------------------------------- the worked example
EX = read_tsv("hand-example.tsv")
ex336 = next(e for e in QS if e["qid"] == "nq0336")
t336 = llm.text(cit.answers("opus")["nq0336"])
s336 = cit.statements(t336)
sc_reader = cit.scores(ex336, t336, lambda cid: EX[f"nq0336-{cid}"])
sc_h = cit.scores(ex336, t336, lambda cid: JO["haiku"][("nq0336", cid)])
sc_o = cit.scores(ex336, t336, lambda cid: JO["opus"][("nq0336", cid)])

# ------------------------------------------------------------------------------------------- page checks
import re as _re

# the worked example
assert len(s336) == 7 and [c for _, c in s336] == [[2], [2], [1], [1, 4], [4], [1], [5]]
assert s336[0][0] == '"Put Your Hand in the Hand" was written by Canadian songwriter Gene MacLellan.'
pc.has("was written by Canadian songwriter Gene MacLellan [2].")
assert t336.startswith('"Put Your Hand in the Hand" was written by Canadian songwriter Gene MacLellan [2].')
ps336 = cit.passages(ex336)
assert "composed by Gene MacLellan and first recorded by Canadian singer Anne Murray" in ps336[1]["text"]
pc.has("composed by Gene MacLellan and first recorded by Canadian singer Anne Murray")
assert ps336[0]["text"].rstrip().endswith("covered in the 1970s by a number of other performers, including Elvis")
assert ps336[3]["text"].startswith("Presley (who also covered MacLellan's \"Snowbird\"), Randy Stonehill, Frankie Laine, Donny Hathaway, Joan Baez")
rows = []
for i, (s, c) in enumerate(s336):
    k = f"s{i}-all"
    rows.append((EX[f"nq0336-{k}"], JO["haiku"][("nq0336", k)], JO["opus"][("nq0336", k)]))
assert rows == [(0, 1, 0), (1, 1, 1), (1, 1, 1), (1, 1, 1), (1, 1, 1), (1, 1, 1), (1, 0, 0)], rows
for cid in ("s3-only1", "s3-only4"):
    assert EX[f"nq0336-{cid}"] == 0 and JO["haiku"][("nq0336", cid)] == 0 and JO["opus"][("nq0336", cid)] == 0
for sc, r_, p_ in ((sc_reader, (6, 7), (7, 8)), (sc_h, (6, 7), (7, 8)), (sc_o, (5, 7), (6, 8))):
    assert (sum(sc["recall"]), len(sc["recall"])) == r_ and (sum(sc["precision"]), len(sc["precision"])) == p_
pc.chk(F(6, 7), "0.857")
pc.chk(F(7, 8), "0.875")
pc.chk(F(5, 7), "0.714")
pc.chk(F(6, 8), "0.750")
pc.has("recall $6/7$, precision $7/8$")
pc.has("recall $5/7 = 0.714$, precision $6/8 = 0.750$")

# the results table
O_, H_ = R["opus"], R["haiku"]
for key, label in (("statements", "Statements"), ("cited", "Statements with a citation"),
                   ("multi", "Statements with two or more citations"), ("citations", "Citations"),
                   ("checks", "Checks judged")):
    pc.has(f"| {label} | {O_[key]} | {H_[key]} |")
for jt, name in (("haiku", "Haiku"), ("opus", "Opus")):
    pc.has(f"| Citation recall, {name} judge | {fmt(O_[jt]['recall_macro'], 3)} | {fmt(H_[jt]['recall_macro'], 3)} |")
    pc.has(f"| Citation precision, {name} judge | {fmt(O_[jt]['precision_macro'], 3)} | {fmt(H_[jt]['precision_macro'], 3)} |")
pc.has(f"| Judges agree (checks) | {O_['judge_agree']} of {O_['checks']} | {H_['judge_agree']} of {H_['checks']} |")
pc.has(f"| Cohen's $\\kappa$ between the judges | {fmt(O_['judge_kappa'], 3)} | {fmt(H_['judge_kappa'], 3)} |")
assert all(R[a][jt]["n_resp_rec"] == 50 and R[a][jt]["n_resp_prec"] == 50 for a in R for jt in ("haiku", "opus"))

# observations
ans_o = cit.answers("opus")
unc = first = src = sup = 0
groups = {"heading": 0, "colon": 0, "first": 0, "sources": 0, "other": 0}
for ex in QS:
    for i, (s, c) in enumerate(cit.statements(llm.text(ans_o[ex["qid"]]))):
        if not c:
            unc += 1
            first += i == 0
            src += bool(_re.search(r"(provided|search results|sources|documents|passages)", s, _re.I))
            if not _re.search(r"[.!?:\"')\]]\s*$", s):
                groups["heading"] += 1
            elif s.rstrip().endswith(":"):
                groups["colon"] += 1
            elif i == 0:
                groups["first"] += 1
            elif _re.search(r"(provided|search results|sources|documents|passages)", s, _re.I):
                groups["sources"] += 1
            else:
                groups["other"] += 1
        else:
            sup += JO["opus"][(ex["qid"], f"s{i}-all")] == 1
assert (unc, first, src, sup) == (111, 23, 27, 237) and unc == O_["statements"] - O_["cited"]
pc.has("wrote 111 statements with no citation at all, 29 percent")
assert fmt(F(111, 382) * 100, 0) == "29"
assert groups == {"heading": 10, "colon": 8, "first": 23, "sources": 12, "other": 58}, groups
pc.has("10 are bold lines used as headings and 8 are lead-ins ending in a colon")
pc.has("23 more are an answer's first sentence")
pc.has("12 more contain a word about the sources")
pc.has("the other 58 are scattered")
pc.has("237 of 364 statements are supported, " + fmt(F(237, 364), 3))
assert O_["statements"] - groups["heading"] - groups["colon"] == 364
pc.has("the Opus judge found 237 supported")
pc.has("Only 15 of Opus's statements cited two or more passages")
pc.chk(abs(O_["haiku"]["recall_macro"] - O_["opus"]["recall_macro"]), "0.008")
pc.has("recall differs by 0.008")
pc.has("they disagree on 41 of the 331 checks")
pc.chk(O_["judge_kappa"], "0.669")
ans_cost = R["opus"]["cost"] + R["haiku"]["cost"]
judge_cost = sum(R[a]["judge_cost"][jt] for a in R for jt in ("haiku", "opus"))
pc.chk(ans_cost, "0.32")
pc.chk(judge_cost, "0.99")
assert O_["checks"] + H_["checks"] == 538
pc.has("$0.99 for the 1,076 judgments (538 checks")

# the reader
assert (n_dis, n_all) == (41, 331)
assert (reader["haiku"]["dis"], reader["haiku"]["rnd"], reader["opus"]["dis"], reader["opus"]["rnd"]) == (7, 38, 34, 38)
pc.has("| Haiku judge agrees with the reading | 7 | 38 | " + fmt(reader["haiku"]["est"], 3) + " |")
pc.has("| Opus judge agrees with the reading | 34 | 38 | " + fmt(reader["opus"]["est"], 3) + " |")
assert (haiku_lenient, haiku_strict) == (18, 16)
pc.has("it accepted a statement the reading rejected 18 times and rejected one the reading accepted 16 times")
pc.has(r"$(34 + 290 \times \tfrac{38}{40})/331 = 0.935$")

# Problem 1 (Gao et al.'s Figure 3)
pc.chk(F(2, 3), "0.667")
pc.has("$4/6 = 0.667$")
# Problem 2 (padding with an inert passage)
pc.chk(F(7, 15), "0.467")
# Problem 3
t_ = O_["judge_table"]
assert (t_[(1, 1)], t_[(1, 0)], t_[(0, 1)], t_[(0, 0)]) == (228, 22, 19, 62)
pe = F(250, 331) * F(247, 331) + F(81, 331) * F(84, 331)
assert 250 * 247 == 61750 and 81 * 84 == 6804 and 331 ** 2 == 109561
pc.chk(F(290, 331), "0.876")
pc.chk(pe, "0.626")
pc.chk((F(290, 331) - pe) / (1 - pe), "0.669")
pc.has(r"\tfrac{61{,}750 + 6{,}804}{109{,}561}")
# Problem 4
assert 290 * F(38, 40) == F(551, 2)
pc.has("an estimated $290 \\times \\tfrac{38}{40} = 275.5$")
pc.chk(reader["haiku"]["est"], "0.853")
assert round(81 * 41 / 331) == 10

# ------------------------------------------------------------------------------------------- added in review (append only)
# passages of the worked example: [1] carries MacLellan's nationality indirectly; [3] and [5] are the other song
assert "his friend and fellow Atlantic Canadian musician Ron Hynes" in ps336[0]["text"]
pc.has('"friend and fellow Atlantic Canadian musician"')
assert ps336[2]["title"] == "Put Your Hand in Mine" and ps336[4]["title"] == "Put Your Hand in Mine"
# no cited statement has more than two citations, for either answerer (ALCE's code would count at most three)
MAXC = {at: max(len(c) for ex in QS for _, c in cit.statements(llm.text(cit.answers(at)[ex["qid"]]))) for at in ("opus", "haiku")}
assert MAXC == {"opus": 2, "haiku": 2}, MAXC
# ALCE's released eval.py scores only output.strip().split("\n")[0]: how much of each run lies on the first line
FIRST = {}
for at in ("opus", "haiku"):
    a_ = cit.answers(at)
    multi_ = first_ = 0
    for ex in QS:
        t_ = llm.text(a_[ex["qid"]])
        multi_ += len([ln for ln in t_.split("\n") if ln.strip()]) > 1
        first_ += len(cit.statements(t_.strip().split("\n")[0]))
    FIRST[at] = (multi_, first_, R[at]["statements"])
assert FIRST == {"opus": (42, 134, 382), "haiku": (9, 176, 195)}, FIRST
pc.has("134 of Opus's 382 statements (42 of its 50 answers run to more than one line)")
pc.has("176 of Haiku's 195 (9 of its 50 answers run to more than one line)")
# the out-of-date sources case: context run with BM25's top five (context_runs.py), question nq0663
import context_runs as cr
ex663 = next(e for e in cr.questions() if e["qid"] == "nq0663")
assert ex663["question"] == "who is the new york state senate majority leader" and ex663["answers"] == ["John J. Flanagan"]
r663 = llm.text(llm.Run("context-bm25-opus").records["nq0663-bm25k05"])
assert "2009" in r663 and "outdated" in r663 and "Flanagan" not in r663, r663
pc.has("The question's gold answer is John J. Flanagan.")
pc.has("who is the New York State Senate majority leader")

if __name__ == "__main__":
    for at, r in R.items():
        print(f"== answers by {at}: {r['statements']} statements, {r['cited']} cited, {r['multi']} with 2+ citations, "
              f"{r['citations']} citations, {r['checks']} checks; answer cost ${r['cost']:.4f}; judge cost {r['judge_cost']}")
        for jt in ("haiku", "opus"):
            x = r[jt]
            print(f"   judge {jt}: recall macro {fmt(x['recall_macro'], 3)} micro {fmt(x['recall_micro'], 3)}; precision "
                  f"macro {fmt(x['precision_macro'], 3)} micro {fmt(x['precision_micro'], 3)} "
                  f"(responses {x['n_resp_rec']}, {x['n_resp_prec']})")
        print(f"   judges agree {r['judge_agree']}/{r['checks']} kappa {fmt(r['judge_kappa'], 3)} table {r['judge_table']}")
    print(f"reader: {len(ids)} items ({len(dis)} judge disagreements, {len(rnd)} random); reader ones on dis {reader_dis_ones}, on rnd {rnd_reader_ones}")
    for jt in ("haiku", "opus"):
        print(f"   {jt}: agrees with reader on {reader[jt]['dis']}/{len(dis)} disagreements, {reader[jt]['rnd']}/40 random; "
              f"estimated agreement over all {n_all} checks {fmt(reader[jt]['est'], 3)}")
    print("   lenient (judge 1, reader 0) haiku", haiku_lenient, "opus", opus_lenient, "; strict haiku", haiku_strict, "opus", opus_strict)
    print("   random items where reader differs from both judges:", rnd_both_wrong)
    print("example nq0336 statements:", [(s[:40], c) for s, c in s336])
    for name, sc in (("reader", sc_reader), ("haiku", sc_h), ("opus", sc_o)):
        print(f"   {name}: recall {sc['recall']} precision {sc['precision']}")
    print("added in review: max citations per statement", MAXC, "; answers with 2+ lines, first-line statements, all statements", FIRST)
    print("   nq0663-bm25k05 (Opus, BM25 top 5):", r663)
    # cross-page check (appended): evaluating-retrieval-augmented-systems.md quotes both judges' estimated agreement
    xp = PageCheck("evaluating-retrieval-augmented-systems")
    xp.has(f"On citation support it was {fmt(reader['opus']['est'], 3)} and {fmt(reader['haiku']['est'], 3)} "
           "([[attribution-and-citation|")
    assert not xp.missing, f"evaluating-retrieval-augmented-systems: not on the page: {xp.missing}"
    print(f"cross-page checks passed: {xp.n}")
    pc.done()
