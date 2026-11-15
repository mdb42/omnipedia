# Review: three CSC 790 articles (PR #233)

Independent `review-1` pass on `language-models-for-retrieval`, `query-expansion` and
`learning-to-rank`, their figure and experiment scripts, and the topic pages and neighboring
articles they join. Reviewer: agent:claude, 2026-11-15. Procedure: `docs/citation-audit.md` and
`docs/wiki-style-guide.md`. The articles were read before the PR description.

Sources used: Manning, Raghavan and Schütze (2008) chapters 9, 12 and 15 (IR-book PDFs via the
Wayback Machine, since nlp.stanford.edu refused connections); Zhai and Lafferty (SIGIR 2001 and
TOIS 2004); Lavrenko and Croft (2001); Abdul-Jaleel et al. (2004, TREC proceedings); Burges
(2010, MSR-TR-2010-82); Chapelle and Chang (2011, PMLR 14); Diaz, Mitra and Craswell (2016, ACL
Anthology); Crossref for Voorhees (1994). Abstract-level only: Voorhees (1994), Xu and Croft
(1996), Qiu and Frei (1993), Cao et al. (2007), Nogueira and Cho (2019).

## 1. Blind summaries

**Language Models for Retrieval.** Ranks documents by $P(q \mid M_d)$ under a unigram model, with
a uniform prior. Works the textbook's Example 12.3 (1/64 for $d_1$ unsmoothed, zero for $d_2$;
3/256 and 1/256 with $\lambda = 1/2$, and the same with Dirichlet $\mu = 8$). Unsmoothed query
likelihood is Boolean AND: on Cranfield 216 of 225 queries return nothing, MAP 0.010; query 185
has 2 documents with all four terms, AP 0.222. Gives Jelinek-Mercer (eq. 12.10) and Dirichlet
(eq. 12.11), shows Dirichlet is JM with $\lambda_d = L_d/(L_d+\mu)$, and derives the
rank-equivalent score $\sum \log(1 + \mathit{tf}/(\mu P(t \mid M_c))) + n \log(\mu/(L_d+\mu))$,
read as TF, an IDF-like weight and a length penalty; checked on abstract 858 (-21.870 = 2.718 +
-24.588). Scores query 185 by hand ($\mu = 2000$; abstract 856 scores 4.118) with a top-10 table
against BM25 ranks, and explains 859 and 390 by saturation (1.88 versus 1.15 ratios); AP 0.785
versus 0.784. On all of Cranfield: BM25 0.307; best Dirichlet ($\mu$ 200 to 300) and best JM
($\lambda$ 0.2 to 0.3) both 0.284; $\mu = 2000$ gives 0.266, worse than BM25 on 159 queries,
better on 59 ($p < 0.001$). Dev/test split: tuned settings 0.284 on test against BM25 0.297
($p = 0.045$). Explains the small best $\mu$ by Cranfield's 112-token abstracts. Closes with
relevance, extensions (KL, relevance models, translation, Indri) and a link to relevance feedback.

**Query Expansion.** Global versus local expansion. Vocabulary mismatch (Swanson's toxicity
example, Blair and Maron), interactive (Yahoo! 2006) and automatic (PubMed) expansion,
controlled vocabularies, thesauri, query logs. Builds a cosine association thesaurus
($C = AA^{\mathsf T}$ on row-normalized $1 + \log_{10}\mathit{tf}$) from Cranfield with neighbor
tables, and shows generic, one-sense and redundancy weaknesses. Query-level expansion for query
185: generic list raises AP 0.784 to 0.818, the IDF-weighted specific list lowers it to 0.721.
Over all queries (18 settings), the best IDF-weighted setting gives 0.320 against 0.307
($p = 0.006$), but the dev-chosen setting gives exactly 0.297 on test queries ($p = 0.93$).
Derives the relevance model (RM1) and RM3; with $\mu = 200$, 10 documents, 10 terms,
$\alpha = 0.5$, RM3 gives 0.330 (152 improved, 61 harmed against QL 0.284), query 185 AP 0.774
to 0.834, query 180 0.387 to 0.455; dev-chosen RM3 0.328 on test ($p < 0.001$ against QL and
BM25). Ends with embeddings, doc2query, and a link to implementing BM25.

**Learning to Rank.** Treats ranking as classification on the textbook's Table 15.3 (a line
$100\alpha - \omega = -1$ separates the seven examples), argues for ordinal regression, and
derives Ranking SVM, RankNet (loss and $\lambda_{ij}$), the LambdaRank $|\Delta \mathrm{NDCG}|$
weighting (with a ten-document nDCG example: 0.790, 0.484, 0.877), LambdaMART and ListNet's top
one probability. Experiment: rerank BM25's top 100 on Cranfield (69% of relevant pairs) with
eight min-max normalized features; single features (BM25 0.307 best); four linear rankers in
5-fold CV over 30 seeded fold assignments: median MAP 0.314 to 0.315, nDCG@10 0.382 to 0.385,
no gain significant on seed 0. Training-set MAP only 0.314 to 0.316, so features limit the
models. Explains the negative QL weight by collinearity (correlations 0.83 and 0.87), and a
query 185 loss (0.784 to 0.511) by the title BM25 feature. Closes the unit, linking to the
cluster hypothesis.

## 2. Verification against the sources

### Formulas

| Formula | Source | Result |
|---|---|---|
| MLE, query likelihood product, multinomial coefficient dropped | IIR §12.1, §12.2.1 | OK |
| Jelinek-Mercer (eq. 12.10), Dirichlet (eq. 12.11), equation numbers | IIR §12.2.2 | OK |
| Example 12.3 (3/256, 1/256) | IIR p. 246 | OK, reproduced in exact fractions |
| Dirichlet as JM with $\lambda_d = L_d/(L_d+\mu)$ | algebra | OK |
| Rank-equivalent Dirichlet score, JM matched-term weight | Zhai and Lafferty 2001 §2, §3 | OK, rederived by hand |
| RM1 joint and conditional form; RM3 truncation, renormalization, interpolation | Lavrenko and Croft 2001; Abdul-Jaleel et al. 2004 eq. 2, §3.1.4 | OK |
| Cosine thesaurus $C = AA^{\mathsf T}$ with normalized rows | IIR §9.2.3 | OK |
| Score $a\alpha + b\omega + c$ and threshold | IIR §15.4.1, eq. 15.17 | OK |
| Ranking SVM (eqs. 15.18 to 15.20) | IIR §15.4.2 | OK |
| RankNet $P_{ij}$, cross entropy, $C = \log(1+e^{-\sigma(s_i-s_j)})$, $\lambda_{ij}$ | Burges 2010 §2 | OK |
| LambdaRank $\lambda_{ij} \cdot |\Delta\mathrm{NDCG}_{ij}|$ | Burges 2010 §4 | OK |
| ListNet top one probability and cross entropy | Cao et al. 2007 | OK |

### Attributions, numbers and quotes

| # | Article | Claim | Finding | Decision |
|---|---|---|---|---|
| 1 | LM | "Zhai and Lafferty (2001) found the optimal prior ... from 500 to 10,000 ... 'usually around 2,000'" | The SIGIR 2001 paper says only "in most cases, it is around 2,000". The range and the quoted words are from the TOIS 2004 version's conclusion: "a wide range (500–10000) and usually is around 2,000". | APPLY: cite Zhai and Lafferty (2004), quote its wording, add the reference |
| 2 | LM | "as $mu$ grows" | Missing backslash; renders as italic *mu* | APPLY: `$\mu$` |
| 3 | LM | "The textbook, surveying results on TREC collections, reports ..." | §12.3's sentence names no collection | APPLY: dropped the clause |
| 4 | LM | Ponte and Croft first experiments; Figure 12.4 (0.1868, 0.2233, topics 202 to 250); Miller et al. multinomial; Naive Bayes equivalence; "major parts of the term weighting component"; relevance feedback hard to integrate; document likelihood leading to the BIM; Lafferty and Zhai (2003) unified account; "this may not be the correct way to think about things" | All match §12.2.2 to §12.5 | OK |
| 5 | LM | IDF quote; JM collection weight 0.1 for title and 0.7 for long queries | Zhai and Lafferty 2001 §2 and §5 | OK |
| 6 | QE | Blair and Maron: "predict the words that all relevant documents use and only they use" | Drops the quotation's own qualifiers "all (or most)" and "only (or primarily)" | APPLY: qualifiers restored |
| 7 | QE | "reappear in the language modeling framework of the previous article" | In course order the previous article is pseudo-relevance feedback, not language models | APPLY: names and links the language models article |
| 8 | QE | Swanson about 1960 (11 of 23); Yahoo! 2006; PubMed mapping (verbatim); LCSH and UMLS; WordNet; domain thesauri; query logs need huge volume; Apple and interest-rate examples; redundancy; "less successful than relevance feedback, though it may be as good as pseudo relevance feedback"; "much more understandable to the system user" | All match IIR §9.2.2, §9.2.3, §9.3 | OK |
| 9 | QE | "a massive query expansion technique" | Lavrenko and Croft 2001 §5 | OK |
| 10 | QE | Diaz et al.: global embeddings underperform local ones | Abstract | OK |
| 11 | QE | Voorhees: little difference for relatively complete queries, hand-chosen expansion helps less developed queries | Abstract (Crossref pages 61 to 69 match) | OK |
| 12 | LTR | "The same section expects the use of learned ranking to grow ... (§15.4.2)" | "The same section" pointed to §15.5 from the previous sentence; the expectation and the quote are in §15.4.2 | APPLY: "Section 15.4.2 expects ..." |
| 13 | LTR | Table 15.3 values; "sometimes used in practice"; ordinal regression and its two effects; nonlinear scalings; "middling results" (§15.5) | Match IIR §15.4 and §15.5 | OK |
| 14 | LTR | Burges: lambdas as forces; thirteen to eleven pairwise errors; measures flat or discontinuous (§3); empirical optimization of NDCG and the MAP variant (§4); LambdaMART ensemble won Track 1 | Match Burges 2010 | OK |
| 15 | LTR | Yahoo! datasets 36,251 queries, 883k documents, 700 features | Chapelle and Chang 2011, Table 1 | OK |
| 16 | LTR | Pioneered "in the late 1980s and early 1990s, by Fuhr among others" | §15.5 cites Wong et al. 1988, Fuhr 1992, Gey 1994 | OK as a simplification |

Bibliography entries (authors, venues, pages) were checked for every reference in the three
articles; all match (Zhai and Lafferty 2001: 334 to 342; Lavrenko and Croft: 120 to 127; Burges
et al. 2005: 89 to 96; Cao et al.: 129 to 136; Wu et al.: IR 13(3) 254 to 270; Chapelle and
Chang: PMLR 14, 1 to 24; Diaz et al.: 367 to 377; Abdul-Jaleel et al.: eight authors as on the
paper). Every reference is cited and every citation has a reference.

### Worked examples rechecked by hand

- Example 12.3, JM and Dirichlet ($\mu = 8$): OK.
- Abstract 856 contributions 0.474, 0.717, 1.858, 1.398 and length term -0.330 (natural logs):
  OK. Collection probabilities ($\mathit{cf}/156{,}309$): OK. Single-occurrence weights 0.245
  and 0.141: OK.
- $100\alpha - \omega$ for Table 15.3 (+0.2, -2.0, +2.3, -1.6, -0.8, +1.0, -2.3) and the
  difference vector (0.003, -3) scoring 3.3: OK.
- nDCG example: 1.289/1.631 = 0.790, 0.789/1.631 = 0.484, 1.431/1.631 = 0.877; two pairs added,
  six fixed: OK.
- QE: the IDF-weighted terms for query 185 mostly occur in few abstracts, several nonrelevant
  (*piston* in 11 nonrelevant and no relevant abstract, *trend* in 22 nonrelevant), which
  supports the article's explanation.

## 3. Experiments and figures rerun

Run with the project venv after installing `ir_datasets==0.6.3` and `nltk==3.10.4` from
`requirements-dev.txt` (the cached Cranfield files in `~/.ir_datasets/cranfield` were used).
`lm_example.py` and `qe_example.py` rewrote `data/lm.json` and `data/qe.json` byte for byte;
the two figure scripts regenerated identical SVGs.

| Claim | Reproduced |
|---|---|
| BM25 MAP 0.307, P@10 0.234, nDCG@10 0.368 | yes |
| Unsmoothed: 216 empty queries, MAP 0.010; query 185 AP 0.222 | yes |
| Dirichlet best 0.284 at $\mu$ 200 and 300; 0.266 at 2000; 0.235 at 10,000 | yes |
| JM best 0.284 at $\lambda$ 0.2 and 0.3; 0.281 at 0.5 | yes |
| $\mu = 2000$ against BM25: 159 worse, 59 better, $p < 0.001$ (0 of 20,000 permutations) | yes |
| Dev/test: $\mu = 200$, $\lambda = 0.2$, both 0.284 on test, BM25 0.297, $p = 0.045$ | yes |
| Query 185 table, AP 0.785 against 0.784, saturation ratios | yes |
| Thesaurus neighbor lists | yes |
| Global expansion table (six rows), 0.283 to 0.311 per term, 18 settings | yes |
| Global dev-chosen (20, 0.25): dev 0.341 against 0.316, test 0.297 against 0.297, $p = 0.93$ | yes |
| Query 185 expansion: 0.818 and 0.721 | yes |
| RM3 table (five rows, counts and $p$ against BM25) | yes |
| RM3 query 185 (0.774 to 0.834, mixed weights) and query 180 (0.387 to 0.455) | yes |
| RM3 dev-chosen ($m = 20$): 0.328 on test, $p < 0.001$ against QL and BM25 | yes |
| LTR: 1,114 of 1,612 relevant pairs in the top 100 (69%), 7 queries with none | yes |
| LTR single features (BM25 0.307 to length 0.101, shortest first) | yes |
| Learned rankers, median (IQR) over 30 seeds: pointwise 0.314 (0.313 to 0.314), RankNet 0.314 (0.313 to 0.315), LambdaRank 0.314 (0.314 to 0.315), ListNet 0.315 (0.315 to 0.316); nDCG@10 medians 0.385, 0.384, 0.382, 0.385 | yes |
| Seed 0 counts and $p$ (130/78 0.26; 126/84 0.49; 128/79 0.14; 130/77 0.16) | yes |
| Training-set MAP 0.3140 to 0.3163 ("0.314 to 0.316") | yes |
| Correlations QL with BM25 0.83 and TF-IDF 0.87; pointwise weights; RankNet QL weight -2.01 | yes |
| Query 185: held-out RankNet AP 0.511; 864 to rank 1; 766 and 858 to ranks 12 and 10; proximity 1.0 for the top ten | yes |

`ltr_example.py` (about 25 minutes here) rewrote `data/ltr.json` byte for byte, and all three
figure scripts regenerated identical SVGs. Two sentences did not match the output: RankNet's
length weight (-0.11) has the opposite sign to the pointwise model's (+0.01), though the article
said "the same signs"; and the nDCG@10 gains are 0.014 to 0.017, not "0.015".

**Protocol.** The Cranfield experiments are deterministic except for the learning-to-rank fold
assignments, which use 30 seeds with median and IQR, as `CLAUDE.md` asks. Every significance
claim names the paired randomization test (20,000 permutations, seed 1), and the learned-ranker
$p$ values are stated to be for the first fold assignment only. Tuned settings are reported on
held-out queries as well as on the queries they were chosen on.

**Surprising findings.** Query likelihood below BM25 is reported with the best settings chosen
on the reported queries, then on a held-out split, and the article declines to generalize: it
cites the textbook's and Ponte and Croft's TREC results, names two candidate causes (no
saturation; collection rather than document frequency) and says the experiment does not
separate them. The small-$\mu$ explanation (112-token abstracts, so $\lambda_d \approx 0.05$ at
$\mu = 2000$) is offered as "one plausible reason". The learned-ranker result is tied to the
training-set MAP, which isolates feature limits from data limits, and the section on where
learning to rank pays off names the differences from web settings. Neither finding is
overclaimed.

## 4. Style, structure, links, search

- Each article has an opening question, a route map, bridges, intuition before each derivation,
  checks on the running example, named misconceptions with "Check your understanding" moments,
  captions that say what to notice, and a closing with a next link. Lengths 3,600 to 4,500
  words.
- No em-dashes, banned words, contractions or reader "you" (grep).
- Every `[[slug]]` in the three articles exists.
- `tools/search/test_search.py`: 654 articles, 0 failures (each new article is first for its
  title). `test_parity.py`: 1,960 queries, 0 differ.

## 5. Navigation

Course order in the probabilistic retrieval topic: inference networks, language models,
relevance feedback, pseudo-relevance feedback, query expansion, implementing BM25, comparing
ranking models. In text classification: vector space classification, learning to rank, then
the next unit (cluster hypothesis).

| Page | Before | After |
|---|---|---|
| `inference-network-model` | closed to relevance feedback | closes to language models for retrieval |
| `language-models-for-retrieval` | closes to relevance feedback | unchanged (correct) |
| `pseudo-relevance-feedback` | closed to implementing BM25 | closes to query expansion |
| `query-expansion` | closes to implementing BM25 | unchanged (correct) |
| `vector-space-classification` | "This closes the unit"; linked to the cluster hypothesis | closes to learning to rank |
| `learning-to-rank` | closes the unit, links to the cluster hypothesis | unchanged (correct) |
| `text-classification` (topic) | route ended with vector space classification | route adds the learning-to-rank step |
| `comparing-ranking-models` | learned rankers "outside the course" | "outside this comparison", since the course now has the article |

## 6. Fixes made

LM: findings 1 to 3, plus the new Zhai and Lafferty (2004) reference and its bibliography id
lock entry. QE: findings 6 and 7. LTR: finding 12, "the same signs, except for a small negative weight on length (−0.11)", and
"0.014 to 0.017 in nDCG@10". Navigation: the five edits in section 5.

## 7. Left for the owner

- `text-classification` says one dataset (Reuters) runs through the unit; learning to rank uses
  Cranfield, which suits a ranking task. A clause could say so.
- The query expansion script's term-based PRF reference run reports 127 improved where the
  pseudo-relevance-feedback article says 128 (MAP 0.324 in both). Only the MAP is quoted in
  query expansion, so nothing is wrong on the page.
- Xu and Croft (1996), Qiu and Frei (1993), Cao et al. (2007) and Nogueira and Cho (2019) were
  checked at abstract level only.
- Running the experiments needed `ir_datasets` and `nltk` in the project venv; they are now
  installed there.

## 8. Verdicts

All three are `revise` in the ledger, because each needed small factual edits. None of the
errors affected a formula, an experiment or a conclusion, and with the fixes applied each article
is ready to ship.

- Language Models for Retrieval: revise (misattributed Zhai and Lafferty quote and range, a
  broken `$\mu$`, one embellished textbook paraphrase).
- Query Expansion: revise (Blair and Maron qualifiers, a wrong "previous article").
- Learning to Rank: revise (weight-sign claim, nDCG gain range, a section pointer).
