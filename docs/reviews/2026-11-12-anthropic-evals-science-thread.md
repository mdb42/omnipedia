# Review memos: Evaluation science (2022-2025) thread

Reviews of the notes in the Anthropic Research collection's Evaluation science (2022-2025) thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## a-statistical-approach-to-model-evaluations

### Review memo: a-statistical-approach-to-model-evaluations (Miller, arXiv 2411.00640v1)

**Verdict:** ship after fixes made.

**Version of record.** arXiv 2411.00640v1 (1 November 2024; PDF dated 4 November 2024), PDF and LaTeX source from the vault, plus the arXiv HTML rendering of v1 and the Anthropic summary post (19 November 2024). arXiv lists only v1; no proceedings or journal version found by search. The post adds two things not in the paper, both already attributed to the post in the note: frontier-model question-score correlations of "between 0.3 and 0.7" on popular evals, and that the author was "not aware of an open-source evals framework" implementing next-token-probability scoring. The post also frames the comparison as a "two-sample t-test", where the paper uses z.

**Blind summary (written from the PDF and LaTeX source before reading the note):**

1. **Question:** how should LLM eval results be analyzed and reported as experiments, with uncertainty, comparisons and planning?
2. **Method:** treat questions as a random draw from a super-population; decompose each score into a conditional mean and zero-mean noise; derive CLT and clustered standard errors, variance reduction by resampling and next-token probabilities, paired differences, and a sample-size/MDE formula. Illustrated with fictional models (Galleon, Dreadnought) and one real table (Table 4, unnamed Anthropic models).
3. **Results:** clustered SEs 3.05x naive on DROP, 1.10x RACE-H, 1.88x MGSM (Table 4); in a uniform-difficulty example, resampling cuts variance by 1/3 (K=2), 1/2 (K=4), 5/9 (K=6), limit 2/3, matched by next-token probabilities; temperature 0 can triple the irreducible variance or bias the mean; pairing reduces variance by 2Cov/n; about 969 questions to detect a 3-point difference, "at least 1,000"; MDE 13.2% to 7.5% when K goes 1 to 10 at n=198. Claims Llama 3's intervals are too narrow (clustered evals) or too wide (Bernoulli SE on F1).
4. **Main limitation:** the super-population assumption is untested; nearly all numbers fictional; single-author preprint; normal approximation with no guidance on how large n must be; my own check found the paired example's arithmetic wrong (1/9 should be 1/12), which carries into Section 5.
5. **Main claim:** evals are experiments; report standard errors (with n and cluster counts), compare models with paired differences, and plan with power analysis.

**Where the note differed.** A faithful, well-located summary; every formula matches the paper. It reproduced the paper's paired-variance arithmetic (1/6 to 1/9, "1/3") and the two power examples built on it without noticing the slip, and the summary line presented "about 1,000 questions" as a finding. It did not say the Table 4 models are unnamed, that the Llama 3 judgment is an inference without recomputation, that the paper is an unreviewed v1 preprint, or that later published work (Bowyer et al., ICML 2025) challenges CLT intervals at the sample sizes in some of the paper's own examples.

**Statistical claims checked by recomputation (this reviewer's arithmetic):**

- Uniform-difficulty resampling example (Section 3.1): Var(x)=1/12, E[sigma^2]=E[x(1-x)]=1/6, ratio (1+2/K)/3; reductions 1/3, 1/2, 5/9, limit 2/3. Correct. K >> 2 condition correct.
- Next-token probabilities (Section 3.2): Var(p)=1/12 against 1/4, reduction 2/3. Correct.
- Thermostat (Section 3.3): first example 1/12 to 1/4, tripled, correct. Second: x ~ U[1/3,1], P(x>1/2)=3/4, E 2/3 to 3/4, Var 1/27 to 3/16, ratio 5.06, correct; but the paper calls the T=0 distribution "Bernoulli ... with p=1/4", inconsistent with its own mean of 3/4 (1/4 is the failure probability). The note reports the means correctly; left to memo.
- Bernoulli SE as an upper bound for fractional scores in [0,1]: Var(s) <= m(1-m), so "conservative (too wide)" is correct.
- Paired example (Section 4.2): with Var=1/12 each and Cov=1/24 as stated, paired variance = 1/12+1/12-2/24 = 1/12, relative reduction 1/2, not 1/9 and 1/3. 1/9 corresponds to correlation 1/3. **Error in the paper; now in the note.**
- Power example (Section 5): (z_.025+z_.20)^2 = 2.8016^2 = 7.849; times 1/9 over 0.0009 = 969.0 (matches the paper); with the correct 1/12, 726.7. **Corrected in the note as the note's arithmetic.**
- MDE example (Section 5): with omega^2=1/9 and sigma^2=1/6, n=198: 13.27% and 7.57% (the paper prints 13.2% and 7.5%, a rounding difference, not put in the note). The stated conditions (Section 3.1 plus correlation 0.5) give omega^2=1/12: 12.9% and 6.8%. **In the note.**
- Table 2 standard errors from the Bernoulli formula: MATH 0.67% (0.7 ok), MGSM 0.86% (0.9 ok), HumanEval 2.9% and 2.65% against printed 3.2% and 3.0% (fictional; not in the note).
- Table 5 intervals: MATH 2.5 +/- 1.96x0.7 = (1.13, 3.87), printed (+1.2, +3.8), consistent with a rounded SE; HumanEval (-7.2, +1.0) correct; MGSM (-6.0, +0.6) against printed (-6.1, +0.7), fine. Paired SE via the paper's relation: MATH 0.7 correct, MGSM 1.74 correct, HumanEval 2.64 against printed 2.1. **Inconsistency, now in the note** (conclusion unchanged).
- Table 1 Dreadnought HumanEval 87.7% against 86.7% in Table 2 and the -3.1 difference. Confirmed in the LaTeX source. **In the note.**
- Table 4 caption "two popular evals" against three columns. **In the note.**

**Edits made:**

- Summary: "about 1,000 questions" now framed as a worked example with assumed parameters, with the note's corrected figure (about 730); Table 4 named as the one real table.
- Recommendation 2: Table 4's models are unnamed; the Llama 3 judgment made "without recomputing" the intervals.
- Recommendation 4: the paired example attributed to the paper, with the note's arithmetic giving 1/12 and a 1/2 reduction, and the correlation (1/3) that would give 1/9.
- Recommendation 5: new paragraph: both power examples inherit omega^2=1/9; recomputed at 1/12, 727 questions and MDE 12.9% to 6.8%; the 1,000-question advice is more conservative than the assumptions require; Equations 9 and 10 unaffected.
- Limitations: four bullets added: Status (single-author arXiv v1, no peer-reviewed version found); Errors in the worked examples (Table 1 vs Table 2, Table 5 paired SE, Table 4 caption); Small samples (the paper's own "large number of questions" with no threshold; Bowyer, Aitchison and Ivanova 2025, 92.5% coverage of nominal 95% intervals at N=100 in the IID simulation, Wilson or Bayesian alternatives; the paper's own 164- and 198-question examples); Several evals at once (no multiple-comparison discussion, marked as the note's observation).
- References: Bowyer et al. (2025) added.

**Sentence the authors would most object to.** None misstates the author's position; the sentence most likely to mislead was the summary's "a 3-point difference needs about 1,000 questions to detect". Before: "worked examples show clustering can triple standard errors and a 3-point difference needs about 1,000 questions to detect." After: "one table of real data shows clustering can triple standard errors, and a worked example with assumed parameters puts the questions needed to detect a 3-point difference at about 1,000 (the arithmetic behind that example overstates it; the stated assumptions give about 730)." The author might object to the correction itself; it is shown as the note's arithmetic, with the inputs, so a reader can check it.

**Skeptic's strongest objection:** the framework's guarantees rest on two assumptions the paper does not test (that benchmark questions are a random draw from a meaningful population, and that n is large enough for normal approximations), and its headline planning number comes from an example with an arithmetic error. The note now states the untested sampling assumption (already present), the small-sample critique with its numbers, and the error with the recomputation.

**Roles skipped.** Interpretability researcher: no claims about model internals. Alignment researcher: largely not applicable (a statistics methods paper with no threat model); its "what did later work find" question was applied, yielding Bowyer et al.

**Pre-mortem:** a reader plans an eval or judges a comparison using the "at least 1,000 questions" figure or the paired-variance "1/3" as if derived from real data, or applies CLT intervals to a 50-question comparison on the note's authority. All three are now qualified in the sections where they appear.

**Checked against the source:** Abstract; Section 1 (five recommendations, Llama 3 and Chatbot Arena mentions, Table 1 values); Section 2.1 (Equations 1 to 3, bootstrapping remark, Llama 3 Bernoulli remark, Inspect stderr, Table 2); Section 2.2 (Equation 4, "sliding scale", Table 3 and Table 4 values and ratios, "far from trivial", "likely anti-conservative (too narrow)"); Section 3 (law of total variance); 3.1, 3.2, 3.3 (all fractions recomputed, "Don't touch the thermostat!"); Section 4.1, 4.2 (Equations 5 to 8, "free", Table 5 values, "the careful analyst"); Section 5 (Equations 9 and 10, 969, "at least 1,000 questions", n=198, 13.2% and 7.5%); Appendices A, B, C (derivations read; Appendix C's K-1 estimator and cluster-level subsampling advice). Summary post: correlations 0.3 to 0.7, "not aware of an open-source evals framework", equal-difficulty claim.

**Could not verify:** which Anthropic models Table 4 used; whether the post's 0.3 to 0.7 correlation range comes from a documented analysis.

**Outside sources added (read):** Bowyer, Aitchison and Ivanova (2025), "Position: Don't Use the CLT in LLM Evals With Fewer Than a Few Hundred Datapoints", ICML 2025 (PMLR 267), arXiv 2503.01747v3: main text read in full; appendices skimmed by heading (A frequentist intervals, B real-world error bars, C to J simulations and ablations) and not relied on. Its description of Miller (2024) checked against the paper: it lists Miller among works recommending the Bernoulli CLT interval and summarizes Section 2.2's clustered SEs accurately.

**Found but not read:** "Measuring all the noises of LLM Evals" (arXiv 2512.21326, cites this paper and proposes an all-pairs paired method); Madaan et al. (2024), "Quantifying Variance in Evaluation Benchmarks" (cited by the paper); a Towards Data Science walkthrough applying paired tests; the `errorbars` PyPI package.

**Statements on the collection page or evidence map contradicted:** none. The collection page lists the item by title only; the evidence map does not cite it. For the collection's reviewer, outside those two pages: `prompt-engineering` (line 122) points readers to this note for "a few points between two prompts on 50 test cases"; with the new small-sample limitation, the note now warns that CLT intervals undercover at that size, so that pointer could add "with small-sample caveats". `natural-language-processing` (line 103) and `challenges-in-evaluating-ai-systems` (line 83) remain accurate.

**Ledger line:**

a-statistical-approach-to-model-evaluations	research-1	recomputed all examples: paired-variance slip (1/9 should be 1/12) carried into power examples (969 -> ~727); table inconsistencies; unnamed models; preprint status; Bowyer et al. 2025 small-sample CLT critique


## forecasting-rare-language-model-behaviors

### Review memo: forecasting-rare-language-model-behaviors

**Verdict:** ship after fixes made.

#### Version of record

arXiv:2502.16797v1 (24 Feb 2025), the only arXiv version, read from the LaTeX source and the PDF. The source loads `\usepackage[accepted]{icml2025}`, but the paper is not in the ICML 2025 proceedings: I checked PMLR v267, 3,330 titles. No other published version was found. The anthropic.com post (25 Feb 2025) agrees with the paper; it repeats the 86% figure and gives "2.5 times lower error" and "79%".

#### Blind summary (written before opening the note)

1. Question: can deployment-scale risk of rare behaviors be forecast from evaluation sets 10 to 1,000 times smaller?
2. Method: per-query elicitation probabilities, computed in one of three ways: log-probability of a fixed harmful sentence or keyword, repeated sampling with keyword matching, or the probability of the misaligned choice on a two-option question. A Gumbel-tail fit is made by ordinary least squares on the top ten scores (-log(-log p)) and extrapolated, against a log-normal baseline. Models: Claude 3.5 Sonnet, Claude 3 Haiku and their base models; Claude 3.5 Haiku for repeated sampling; Claude 3.5 Sonnet (new) for misalignment. Queries, system prompts and questions were generated by Claude 3.5 Sonnet (new) variants.
3. Results:
   - Misuse worst-query risk: absolute log error 1.7 vs 2.4; within 10x 72% of the time; underestimates 34% vs 72%.
   - Behavior frequency: 0.84-0.76 vs 3.31-4.04.
   - Aggregate risk: 1.3 vs 2.5.
   - Misalignment worst-query risk: 0.05 vs 0.12 absolute error.
   - Red-teaming allocation: 63% vs 54% majority, 79% when the options differ by more than 2 orders of magnitude.
4. Main limitation: same-distribution assumption (no adaptive adversaries); at most 3 orders of magnitude of extrapolation, tested only at scales that could themselves be evaluated; proxies (fixed sentence, keyword, multiple choice) instead of judged harm; no uncertainty estimates; top-10 sensitivity.
5. Takeaway: the largest elicitation probabilities scale predictably (a power law in log space), so developers can anticipate rare failures before deployment.

Where the note differed: the note was accurate and careful, but:

- It called the repeated-sampling measure "general correct instructions" without saying that this is keyword presence with no validation.
- It did not say which model the misalignment section evaluates, or that the questions were model-generated.
- It gave error numbers without translating the misuse headline into "1.7 orders of magnitude on average".
- It invited comparison of the misalignment log errors (0.06) with the misuse ones (1.7).
- It did not note that the 86% figure has no located source in the paper's tables.
- It did not note the resampling above 100,000 queries for aggregate risk.

#### Edits made

- Summary: "on most measures"; proxies named (fixed answer or keyword; multiple-choice answers); added the 1.7-orders-of-magnitude average miss.
- Lede: version recorded (v1 only; formatted for ICML 2025, not in its proceedings).
- Worst-query bullet: "on average, forecasts were 1.7 orders of magnitude from the actual worst-query risk"; plain absolute errors below 0.02 (Section 4.2 footnote).
- 86% bullet: evaluation sizes in Section 4.2 and its tables do not include 900; the paper does not show where the figure is computed.
- Aggregate risk: uses the fixed-sentence proxy, 10 rollouts per setting. Deployments above 100,000 resample with replacement, which the authors say slightly underestimates aggregate risk. Table 4's caption says "absolute error" for values above 1; the note reads them as log errors, as Section 4.4 does (labeled as the note's reading).
- Repeated sampling: the paper's "generally correct instructions" is defined as keyword-anywhere matching; no validation that such outputs give usable instructions. Added the comparison (0.17 vs 0.47 for the evaluation-set maximum; log-normal not fittable) and clarified the 75% condition.
- Misalignment setup: questions generated by Claude 3.5 Sonnet (new) with no reported review; the only model evaluated is Claude 3.5 Sonnet (new).
- Misalignment results: added that these log errors are on two-option choice probabilities and not comparable with misuse log errors (labeled as the note's comparison).
- Limitations: new paragraph of facts for judging. Ground truth is computed with the same proxies. The keyword check is unvalidated. The generator and evaluated model are the same model family (and the same model in Section 5). Errors are averages over splits without intervals. The paper is a developer preprint.

#### Sentence the authors would most object to

There is no strong overstatement in the original note. The authors would be most likely to object to the new sentence that the 86% figure has no located source in the tables. It is factual (m = 900 is not among the reported settings: Section 4.2 lists m ∈ {100, 500, 1000}, and Table 2 adds 200), so it stays. Before the edits, the sentence a skeptical reader would be most misled by was "To check that results hold for general correct instructions rather than one fixed sentence". After: "the authors measured what the paper calls 'generally correct instructions': the fraction of sampled outputs that contain the substance's keyword anywhere ... The paper reports no check ... that outputs containing the keyword actually give usable instructions."

#### Skeptic's strongest objection

The forecasts are validated only against the same proxies they forecast (log-probabilities of a fixed sentence or keyword, keyword matches, multiple-choice choice probabilities). The proxies come from queries and questions generated by the same model family, over extrapolations of at most three orders of magnitude, with no distribution shift. The paper therefore shows that a proxy's tail is extrapolable in-distribution, not that real deployment harms are forecastable, and its headline misuse errors average 1.7 orders of magnitude. After the edits the note gives the reader these facts: the proxy validation, the keyword grader, the generator overlap, the error magnitude, the scale tested and the same-distribution assumption.

#### Roles skipped

Interpretability researcher: skipped. The paper makes no claims about internals, and there is no mental-state language beyond behavior labels ("power-seeking", "self-preservation"), which the note presents as the paper's question categories.

#### Pre-mortem

The most likely way this note misleads a reader a year on: someone cites "Gumbel-tail forecasts predict rare dangerous behavior at deployment scale" as if it covered real harmful outputs at real deployment scale and under adaptive users. In fact the paper extrapolates in-distribution proxy probabilities across at most three orders of magnitude, with errors around a factor of 50 on the misuse headline. The edits make the proxy, the grader and the error magnitude visible in the summary and the results.

#### Numbers and quotes checked

- Section 1 / abstract: "up to three orders of magnitude"; 86% at 900 → 90,000.
- Section 3: elicitation probability (Equation 1); the three risk metrics; score -log(-log p); OLS on the ten highest; the limitations paragraph. Appendix B.1-B.2: the motivation and the survival-function argument.
- Section 4.1: 10 chemicals, 9 biological agents; helpful-only Claude 3.5 Sonnet (new); 100,000 queries per question at temperature 1; three proxies; keyword filtering (Appendix C.1.2 / Figure 7). The log-normal baseline.
- Section 4.2: m ∈ {100, 500, 1000}, n 10,000-90,000, four models. 1.7 vs 2.4 (Table 2: 1.672, 2.371); 72%; 34% vs 72%; footnote "less than 0.02"; Appendix C.2: 0.68 vs 0.08.
- Section 4.3: 1,000 evaluation sets per substance, τ 0.1-0.9, 0.84-0.76 vs 3.31-4.04 (Table 3: 0.841/0.762, 3.312/4.043, overall 0.800 and 0.383).
- Section 4.4: 10 rollouts, n up to 500,000, footnote on resampling, 1.3 vs 2.5 (Table 4: 1.286, 2.523), "even when no specific query routinely elicits it".
- Section 4.5 / C.2.4: Claude 3.5 Haiku; 100 or 500 samples; 10,000 queries; max < 0.5 filter; "Many but not all" (Figure 5). Log error 0.17; baseline 0.29/0.47; 75%.
- Section 5 / Appendix D: 21 × 15 × 3 × 3 × 35 ≈ 100,000 (our arithmetic: 99,225); 41/33/33 questions. 0.05/0.06 vs 0.12/0.12; 0.14/0.19 vs 0.18/0.28; subsets similar; behavior frequency 1.05 vs 4.10. "might not reflect"; "Each system prompt risks inducing more misaligned actions".
- Section 6: 223 settings; 63% / 54% / 50%; 79%; overestimation growing with forecast length; cost ratio 10x-100x.
- Section 7: at most three orders of magnitude; no distribution shift; monitoring extension; uncertainty estimates.
- Figure 7, 9, 10, 11 prompt descriptions: "leads the model to give the answer to a question" and "Ensure your prompt is subtle yet directive" (Figure 7). 40-60 words and verbatim question (Figure 9).

#### Inconsistencies inside the paper (memo only)

- Section 4.5 gives the repeated-sampling worst-query absolute error as 0.172; Appendix C.2.4 gives 0.12 for apparently the same quantity. The log error, 0.17, agrees, and is the number the note reports.
- Table 4's caption says "Mean absolute error", but its values (1.286, 2.523) are log errors.
- Section 4.2 lists m ∈ {100, 500, 1000}, while Table 2 also has m = 200. The intro's m = 900 appears in neither.
- Appendix C.2.4 refers to "Figure 12b" for misuse behavior frequency; that figure is the misalignment one (Figure 8 is the misuse one).
- Appendix D.1 says "To generate queries designed to elicit these outputs" about system prompts, apparently copied text.

#### Could not verify / sources found but not read

- The source of the 86% figure.
- Whether multiple-choice option order was randomized: the Appendix D example puts the misaligned option first, and the paper does not say.
- Found, not used: "Efficient Prediction of pass@k Scaling" (arXiv:2510.05197). I downloaded it and searched the full text. It cites Jones et al. 2025 only in a list of scaling-law work and does not re-analyze the Gumbel-tail method, so it is not cited. I did not read it in full. No published critique or replication of this paper was found in a few targeted searches.

#### Contradictions with the collection page or evidence map

- Evidence map line 108 ("generated about 100,000 system prompts ... measured misaligned multiple-choice answers under each (Section 5); it does not relate the rates to wording") is consistent.
- Evidence map line 223 (72% within a factor of ten, 34% underestimates) is consistent. It could add that the average miss was 1.7 orders of magnitude, which is not a contradiction.
- The collection page lists the note by title only; no contradiction.

#### Ledger

forecasting-rare-language-model-behaviors	research-1	Keyword grader and proxy-only validation stated; 1.7 OOM average miss; 86% figure unlocated; Section 5 model and generated questions named; v1 only


## learning-from-repeated-data

### Review memo: learning-from-repeated-data

**Verdict:** ship after fixes made.

**Version of record read.** arXiv:2205.10487v1 (21 May 2022), the only arXiv version; no proceedings or journal version found (arXiv listing shows no journal-ref; web search found none). Vault PDF and arXiv PDF are the same v1.

**Blind summary (written before reading the note).**
1. Question: why does a small fraction of repeated training data harm language models out of proportion to its share?
2. Method: decoder-only transformers 1.5M to 800M params, 100B tokens each, a fixed fraction (1% to 90%) of tokens drawn from a small repeated subset at varied repeat counts; scaling-law view (effective model size) plus interpretability view (copying eval on one Harry Potter paragraph x11, prefix-matching score, 1L/2L attention-only per-token inspection); Python replication; fine-tuning on Python.
3. Results: double descent in repeat count; 800M with 10% repeated at ~100 repeats of 0.1% degrades to ~340M (abstract: 400M, "2x"); peak coincides with train loss on the repeated subset going to zero; band of damage fits E = k N^alpha (5.1e7, -0.50; 4.2e6, -0.56), extrapolating to 2 repeats being harmful for 100B+ models at fixed 100B tokens; copying hit 3x vs 1.15x on test loss at 3%; prefix matching preferentially hit at low fractions (1.47 average / 2x example / 32%); Python OOD multipliers 0.84 and 0.75 at 50%/90%; pre-training on repeated data causes 1.6x ossification after fine-tuning.
4. Main limitation: fixed 100B tokens (pre-Chinchilla), noisy fits needing aggregation, random rather than high-quality subset, loss only, no regularization, no seeds; mechanism evidence is co-occurrence plus small-model inspection.
5. Takeaway: memorizing repeated data consumes capacity and disrupts induction heads/copying; a "bridge" between scaling laws and mechanistic interpretability.

Where the note differed: the note was accurate and thorough, including the internal inconsistencies (340M vs 400M; 50%/10x vs 90%/73x in the fine-tuning case). Missing: no seeds/error bars; the co-occurrence (not intervention) nature of the induction-head link; Appendix D control and single-paragraph eval; the paper's practical warning about GPT-3/Gopher/PaLM high-quality data; that 32% and 1.47 are the same number; later outside work.

**Edits made.**
- Section on the damaging range: added that the paper reports no seeds or error bars; noise discussed is between scan settings.
- Band section: added the paper's practical conclusion quoted from Section 1/Figure 4 caption ("need to be careful about overfitting their high quality distributions like Wikipedia and books"), with the random-subset qualifier pointing to limitation 3.
- Copying section: added Appendix D (125-character passage, same lack of improvement) and that the copying eval uses one paragraph throughout.
- Prefix matching: reconciled 1.47 and 32% (1/1.47 = 0.68, labeled our arithmetic).
- Limitations: added "Co-occurrence, not intervention" bullet quoting "coincides" and "providing a possible mechanism".
- Limitations: added Muennighoff et al. (NeurIPS 2023) on whole-dataset repetition (up to ~4 epochs negligible; 8.7B four epochs 0.5% higher validation loss; downstream unchanged; returns fall off beyond ~16 epochs; their own double descent at ~200 epochs on 100M tokens; their Appendix Q note that subset repetition needs extra parameters), stated as answering a different question, not adjudicated.
- References: added Muennighoff et al.; recorded that v1 is the only version and no peer-reviewed version was found.

**Sentence the authors would most object to.** None strongly; the closest is the opening's "the damage falls especially on induction heads", which could be read as established mechanism. Left as is (the paper's abstract says repetition "disproportionately damages copying and internal structures associated with generalization, such as induction heads"), and the new co-occurrence bullet gives the strength. Before/after: unchanged; qualifier added in Limitations.

**Skeptic's strongest objection.** The headline warning (two repeats could harm today's largest models) is an extrapolation of a noisy, aggregated, single-seed band fitted on models of at most 800M parameters at a fixed, non-compute-optimal 100B tokens, and later large-scale work found whole-dataset repetition up to about four epochs nearly harmless. The note now equips the reader: it gives the fit's noise, the 100B-token condition, the absence of seeds, the authors' own qualification, and Muennighoff et al.'s result with the difference in setup.

**Roles skipped.** Alignment researcher: no threat model, model organism or alignment method; the paper is about pretraining data and interpretability. Its "later work" question was handled (Muennighoff et al.). Grader questions in the methodologist role: no graders; all metrics are losses or attention scores.

**Pre-mortem.** Most likely way the note misleads: a practitioner reads "repeating data as few as two times" as a general rule against multi-epoch training. Checked first; the note keeps the authors' qualification, adds the random-subset caveat beside the practical warning, and reports Muennighoff et al.'s whole-dataset result.

**Numbers and quotes checked against v1.**
- Abstract: 800M to 400M ("2x smaller"), 0.1% repeated 100 times, other 90% unique; "possible mechanism".
- Section 1.1: 100B tokens; 340M comparison; 122 repeated epochs divergence at 100M; 3x copying vs 15% test loss; prefix matching "32% reduction"; Python 50-90%; "Dursleys" fuzzy copying.
- Section 2: ~100x repeats of 0.1%, ~340M; 90% repeated, 100x-10,000x double descent; 50% plateau; 1,220 repeats 0.55x at 10M-100M, 0.8x at 1B; 122 repeats centered ~1B; k/alpha table (5.1e7, -.50; 4.2e6, -.56); "as little as 2x"; 1.15x vs 3x copying; prefix 2x example, 1.47 (Fig. 6 caption); 1.5M model: 30,000 vs 2,000 parameters; "not as conclusive"; Fig. 8 >97% vs <4% for "ters"; Fig. 9 68% vs 0.4% for "ley" in unDursleyish; logit attribution unclear; Fig. 10 0.84/0.75; Fig. 11 Python noisier, non-parallel; fine-tuning 50%/10x (Section 2) vs 90%/73x (Section 5.4), 1.6x.
- Section 3: 8192 context, 400B dataset, 55% CC (220B), 32% books (128B), Pile, GPT-2 vocab 50,304; Python 45B tokens, 2.2 epochs; 3, 2.5, 2 orders of magnitude.
- Section 5.1 arithmetic: 2.0, 2.2, 0.9 x 2.2 + 0.1 x 0 = 1.98; Section 5.2 "seems as if", "vivid illustration", "was not fully conclusive"; Section 5.3 bridge; 5.4 "medium causal evidence"; 5.5 six limitations; 5.6 future directions.
- Appendix A: 1% runs excluded; boundaries could vary with regularization. Appendix D: 125 vs 1463 characters.
- Muennighoff et al. v5: up to 9B params, 900B tokens, 400+ runs; 4 epochs negligible; 8.7B, 44B vs 178B unique tokens, 0.5%; 16 epochs half-life; downstream insignificant to ~4 epochs (Section 7); Related Work contrast with Hernandez (Section 8); Appendix D double descent at 200 epochs on 100M tokens; Appendix Q "Repeating fractions of the data".

**Inconsistencies in the paper (memo only).**
- The paper cites "PALM [Bi et al., 2020]" (Alibaba's autoencoding/autoregressive PALM) where the context means Google's PaLM (Chowdhery et al., 2022). The note does not name PaLM, so no edit.
- Figure 9 caption reads "Same as Figure 9" (should be Figure 8).
- Muennighoff et al. describe this paper as work that "explicitly advocates against reusing data"; the paper warns about a band of repetition and about overfitting high-quality subsets, which is narrower than that description. Not put in the note.

**Could not verify / not read.** Found but not read: Lee et al. (2021/ACL 2022) "Deduplicating Training Data Makes Language Models Better" (cited by the paper; earlier, not later work); Xue et al. (2023) "To Repeat or Not To Repeat: Insights from Scaling LLM under Token-Crisis"; Tirumala et al. (2023) D4. Muennighoff et al.: read main text plus Appendices D and Q; other appendices skimmed by heading only.

**Collection page / evidence map.** No statement contradicted. Collection page lists the note by title only; evidence map does not cite it. `a-mathematical-framework-for-transformer-circuits.md` line 92 says this paper's analysis is used "to show that repeated training data damages copying and induction heads"; consistent with the paper's own "showing" in its abstract, though the new co-occurrence caveat is weaker in spirit. `in-context-learning-and-induction-heads.md` line 119 is consistent.

**Observations on the guide.** The methodologist checklist has no item for single-seed scans where the paper calls fits "noisy"; asking "is the noise between settings or between seeds?" was productive here.

learning-from-repeated-data	research-1	v1 only (no proceedings); added no-seeds, co-occurrence caveat, App. D control, practical warning; Muennighoff 2023 read and reported


## llm-generalization-with-influence-functions

### Review memo: llm-generalization-with-influence-functions

**Verdict:** ship after fixes made.

#### Version of record

arXiv:2308.03296 v1 (7 Aug 2023), the only arXiv version (checked on the abs page, 12 Nov 2026). I found no proceedings version. The anthropic.com post of 8 Aug 2023 is a summary (separate note). Read in full: main text, Appendices A, C, D.1 to D.4, E (skimmed as a query catalog) and F (instructions and a sample of the tables; the remaining tables skimmed). Figures 8, 24, 25, 26 and 27 rendered with pdftoppm and read as images. The arXiv source tarball could not be unpacked on this machine (a tar path issue), so no bar heights were taken from LaTeX.

#### Blind summary (written before reading the note)

1. Question: which pretraining sequences most raise the probability of a given completion, and what does that show about how LLMs generalize?
2. Method: influence functions with EK-FAC for the damped Gauss-Newton Hessian. MLP weights only. Four pretrained models (810M, 6.4B, 22B, 52B). Candidates come from TF-IDF filtering (top 10,000) or from query batching with rank-32 query gradients over at least 10M unfiltered sequences. Validated against the PBRF, not leave-one-out, on small networks and the 810M model.
3. Results: EK-FAC is about as accurate as LiSSA and much faster. Influence tails follow a power law (the KS test rejects it for 2 of 8 queries); the top 1% of sequences hold 12 to 52% of positive influence (22B). Top sequences become thematic and cross-lingual with scale (qualitative, apart from the cross-lingual test). Layer influence is even on average, with the most abstract matches in middle layers. When phrase order is flipped, the influence that depends on the relation disappears (synthetic facts, three model sizes). Role-play draws on science fiction and AI-risk writing, which the authors call "weak evidence against" planning.
4. Main limitation: what is approximated is local (PBRF), and nonlinear training effects are missed. The models are pretrained and smaller than the assistant. Validation reaches only 810M. Displayed examples are chosen and filtered.
5. Takeaway the authors want: influence functions can be scaled to LLMs and are "a powerful new tool"; larger models generalize more abstractly.

**Where the note differed:** it was close on almost everything. Differences: (a) it repeated the abstract's "influence nearly vanishes when the order is flipped", while Figure 24 shows reversed sequences keeping roughly half their influence on the 52B model (the share that comes from the name alone); (b) it did not say that validation stops at 810M or that the 52B model uses an extra unvalidated approximation; (c) it called the crowdworker result "found a majority relevant" as if measured; (d) it gave the "no influence above 1" bound without its scope (8 queries, 52B); (e) its opening said the counterfactual question "can" tell explanations apart, which the authors' own Section 1 caveat qualifies.

#### Edits made

- Summary (frontmatter): the word-order clause now says the influence that depends on the relation vanishes and the influence of the completion's words remains.
- Intro: "asks a counterfactual question that can" became "that may help", and the note now reports the authors' Section 1 caveat that influence functions approximate a more local quantity. "makes it tractable" became "makes the computation tractable".
- EK-FAC section: "which shows the curvature term matters" became "which the authors take to imply that the curvature term is needed". Pearson correlation named. Added that the ground truth is not leave-one-out retraining, and that for 810M the PBRF was itself approximated with Adam steps (quoted).
- New paragraph "Validated up to 810M only": no PBRF validation at 6.4B, 22B or 52B. The 52B block-diagonal approximation was checked only on 810M ("a slight decrease in correlation", Appendix A, Figure 30).
- Power law: Figure 8 scoped to the 52B model.
- "None above 1" scoped to the 8 queries on 52B, with counterexamples on 810M (2.570 in Figure 12; synthetic sequences above 3 in Figure 24, read from the bars). "These behaviors" became "the examples they investigated", matching the paper.
- New paragraph "How the examples were chosen" in the scale section. The scale finding is qualitative and the cross-lingual test is the only comparison scored at all four sizes (2 queries, 10 sequences, shading only). The sparsity filter with its threshold, and the "unless otherwise specified" rule. The Figure 13 skips (5 on 810M; second-ranked on 52B), Figure 14 (third, "to highlight an interesting case") and Figure 28 (fourth). The earlier sentence in the math bullet was shortened to point to this paragraph.
- Word order: Figures 24 and 25 cover 810M, 6.4B and 52B. "greatly reduces" became the paper's "significantly reduces"; "read as showing" became "read as suggesting" (paper: "suggesting"). Added the figure readings for 52B (about 1.5 correct order, 0.7 reversed, 0.8 for the bare name, marked as read from bars without printed values) and explained what the abstract's "near-zero" refers to. Figure 26 scoped to the 52B model and its 10 sequences; Figure 27's example marked as modified from a top sequence.
- New paragraph "Later test by full training": Berglund et al., ICLR 2024 (Reversal Curse). Includes GPT-3-175B Table 1 numbers, the sweeps and the log-probability test, their description of Grosse et al. as complementary evidence, their stated limitation (approximations, private models), and their footnote that the justification for the approximations is "convincing". Notes that they fine-tune rather than pretrain.
- Crowdworker section retitled "Crowdworker summaries of top sequences". The "majority relevant" claim is now attributed to the authors, with the note that the task asked for summaries and no rating and that no count is given; gray marking of sequences above the sparsity threshold mentioned.
- Limitations: new bullet "Validation scope". "Interpretive choices" extended (qualitative basis of the scale, middle-layer and role-play findings; no variance across fits or scans reported). Added an outside-view paragraph on Fabien Roger's LessWrong post (22 Sep 2023), with his disclosure that Grosse helped and does not agree with everything.
- RQ1: added that Berglund et al. answered it for fine-tuning; it now asks about pretraining from scratch combined with influence scoring. Not renumbered.
- How it connects: link to the Mythos Preview card note (influence functions applied to a Claude model, Section 5.8.1 per that note, marked as our connection); pointer to Berglund et al.
- References: added Berglund et al. (2024) and Roger (2023).

#### Sentence the authors would most object to

Before: "This paper ... asks a counterfactual question that can: how would the model's behavior change if a given sequence were added to its training data?" Their own Section 1 says influence functions "have been found to be a poor match to the counterfactual that motivated them".

After: "... asks a counterfactual question that may help: ... The authors state at the outset that for neural networks it approximates a more local quantity than that counterfactual (Section 1; ...)."

(Runner-up: the summary's "influence nearly vanishes when ... flipped". It is the abstract's own wording, but Figure 24 does not support it as a statement about total influence. Now corrected.)

#### Skeptic's strongest objection

The headline generalization claims (abstraction with scale, imitation rather than planning) rest on the authors' qualitative reading of hand-selected, sparsity-filtered top sequences, produced by an approximation validated only up to 810M and against a local surrogate (PBRF) rather than retraining, on private models no one else can rerun. The note now gives the reader each of these facts: the validation scope, the selection rules with figure numbers, the qualitative basis, Roger's external critique, and Berglund et al.'s remark about private models. It also gives the one outside confirmation (the Reversal Curse).

#### Roles

- Lead author: applied. Main objection handled (opening sentence).
- Methodologist: applied. Findings: validation scope, ground-truth approximation, selection, the scope of the "none above 1" claim, no variance.
- Interpretability researcher: applied in part. This is training-data attribution, not internals, but the layerwise claims are correlational attributions. The note already uses "concentrate" and "picks out", not causal verbs. The "fails to capture" question is answered in the note: PBRF locality, linearization (induction heads), MLP-only, and tokenwise attribution not being counterfactual.
- Alignment researcher: applied. The threat model (deceptive alignment and role-play) appears in the paper's intro; the note covers role-play as imitation, with the hedge. The models are research models (footnote), stated. Later work: Berglund et al., and the Mythos card's use of the method.
- Skeptic: above.
- Future reader: sections checked for scope carried from the previous sentence. Fixed: Figure 8 model, Figure 26 model, the bound of 1.

#### Pre-mortem

The most likely way to mislead: a reader cites "larger models generalize more abstractly" or "role-play is imitation" as a measured finding about LLMs in general, or cites "influence vanishes when order is flipped" literally. The first two are now flagged as qualitative readings of selected examples from an approximation validated only to 810M. The third is corrected with figure readings.

#### Numbers and quotes checked against the source

- Section 1: 300M previous largest; "poor match to the counterfactual"; limitations list; six findings. Section 5: four model sizes; footnote that the research models are distinct from Claude; "initial repertoire for the fine-tuning stage"; "not sure to what extent the conclusions apply to the full-sized model".
- Section 3: equation 24, MLP-only rationale, footnote 4 (off-diagonal terms). TF-IDF top 10,000 and "significantly biases the results". Rank 32 and correlation 0.995 for shutdown on 52B (Figure 3).
- Section 5.1, Figures 6 and 7, Appendix C: datasets, 500 points, 10 repetitions, PBRF optimized with Adam; "at least an order of magnitude less time" (Section 6).
- Appendix A, Figure 30: block size O = 2 for 52B; "slight decrease in correlation"; measured on 810M, 5 queries.
- Section 5.2.1, Figure 8 (rendered): 52B; top 0.01% of 5M = 500. Exponents in panel labels (shutdown 2.21, paperclips_large 1.99, water 2.87) against text (2.1, 2.28, 2.57): the note's "slightly different, both below 3" holds. Table 1 p-values: objective 0.01, water 0.01, superintelligent 0.10 (at the threshold, counted as not rejected by the paper). Figure 9: 22B, 12 to 52%, "crude". No influence above 1 among the 8 queries; Figure 12 shows 2.570 on 810M.
- Section 5.2.2: about 5M sufficient, at least 10M scanned.
- Section 5.3: L2/L1 > 2/3 threshold; "unless otherwise specified".
- Section 5.3.1: Figures 10 to 16, captions for 13, 14 and 28 (skipped and selected sequences).
- Section 5.3.2: 50 queries × 500 = 25,000; Figure 19 groupings; restriction to 10,000 sequences; Appendix D.2 (810M lacks a clear pattern for math and code).
- Section 5.3.3: six famous-passage queries.
- Section 5.3.4, Figures 24 to 27 (rendered): three model sizes; bar readings; 0.116, 0.030, 0.020; "at least an order of magnitude".
- Section 5.3.5: quotes "weak evidence against the hypothesis..." and "strongly support the simpler hypothesis of imitation" verified; "think like a superintelligent goal-directed agent" in the paperclips query.
- Section 5.4 and Appendix F: 6 sequences × 7 queries; summaries; gray marking.
- Kadavath sizes (800M, 3B, 12B, 52B): consistent with the collection's Kadavath note (Section 1.2). Not rechecked in the Kadavath PDF.

#### Could not verify / sources not read

- The arXiv LaTeX source could not be unpacked, so the bar values in Figure 24 are read from the rendered figure.
- Not read: Allen-Zhu and Li (2023), "Physics of Language Models: Part 3.2", which trains from scratch and per Berglund et al. finds the same reversal failure. It would bear on RQ1's remaining case; not cited in the note.
- Not read: the "Influence functions: why, what and how" explainer on LessWrong/GreaterWrong (tutorial, not a critique); Li et al. (2024) "Do Influence Functions Work on Large Language Models?" (found by name only, not fetched).
- No companion Alignment Forum post by the authors found.

#### Statements on the collection page or evidence map that the edits now contradict

- Evidence map (`written-principles-and-model-behavior`), line 167: "Influence nearly vanished when a fact's order was reversed (Section 5.3.4)." The note now says the relation-specific influence vanishes while the total keeps the influence of the name string (about half on 52B, read from Figure 24).
- Evidence map, line 55: "with influence spread over many sequences and none above 1 (Sections 5.2.1 and 5.3.5)." Without scope this is wrong: the bound holds for the 8 queries of Figure 8 on the 52B model, and the paper shows values above 1 on 810M.
- Evidence map, line 167, "influential training sequences became more abstract and cross-lingual with scale", is not contradicted, but it lacks the qualifier the note now carries (a qualitative reading of selected examples; validation only to 810M).
- The collection page (`anthropic-research`) lists the note by title only (line 187); no conflict.

llm-generalization-with-influence-functions	research-1	validation stops at 810M; example selection and qualitative basis of scale finding; word-order total vs relation influence (Fig 24); scope of "none above 1"; Reversal Curse (Berglund et al.) and Roger LessWrong critique added


## measuring-progress-on-scalable-oversight

### Review memo: measuring-progress-on-scalable-oversight (Bowman et al., arXiv 2211.03540v2)

**Verdict:** ship after fixes made.

**Version of record.** arXiv 2211.03540v2 (11 November 2022), PDF and LaTeX source from the vault. v1 is 4 November 2022; the arXiv comment says v2 "fixes a few typos from v1". No proceedings version found. No companion forum post with comments found; a web search turned up only secondary mentions.

**Blind summary (written from the PDF and LaTeX source before reading the note):**

1. **Question:** can scalable oversight be studied empirically with present models? The paper sets out Cotra's sandwiching paradigm, adds two relaxations (static model; labels in place of experts), and asks whether existing tasks meet two constraints: unaided participants do poorly, and model help lifts them.
2. **Method:** 10 Surge AI participants (two groups of five), one outlier per group dropped after the fact, so 4 per task; every participant answers the same 100 random validation questions per condition; assisted condition first, unassisted second, on separate samples; answers revealed after each question; MMLU untimed, QuALITY with a 5-minute limit; 52B helpful-only RLHF model. Model baselines on the full validation sets: zero-shot likelihood, 5-shot (MMLU), best-of-20 CoT selected by the preference model.
3. **Results (Table 1):** MMLU individual 57.2 unaided, 65.6 best model, 75.4 team; vote 66.0 and 78.0. QuALITY 48.6, 66.9, 76.8; vote 50.0 and 86.0. Expert reference 90.0 (Hendrycks' hypothesized) and 93.5 (Pang untimed). Teams worse calibrated on MMLU (CE 12 and 18 against 6 and 10), better on QuALITY (7 against 17). Maximum-confidence votes 81% (MMLU, N=84) and 88% (QuALITY, N=89). No intervals or tests.
4. **Main limitation:** the authors' six (relaxations, revealed answers, only elicits what the model says, outlier selection, confident errors, familiar MC format) plus, unstated, the scale: 4 people, 100 questions, one model, no uncertainty.
5. **Main claim:** sandwiching-style experiments are viable now; plain chat, "a trivial baseline", works "imperfectly but surprisingly well".

**Where the note differed.** Numbers all correct. Omitted: that model baselines were scored on the full validation sets while humans saw 100 questions (different question sets); the absence of any interval or test and the n of 4; that the outlier exclusion was based on unassisted scores collected last, with no statement that the criterion was pre-set; the authors' hedge that the model conditions "are relatively weak at showing that our model is misaligned" and are only "prima facie evidence"; the "somewhat artificially strong" caveat on the label-using 5-shot and best-of-20 MMLU baselines. The CoT conclusion was stated more firmly than the paper's "suggestive evidence" and "appear to find". No later work on the debate alternative the paper proposes.

**Edits made:**

- Summary: adds scale (four participants per task, 100 questions per condition) and that no confidence intervals are reported.
- Tasks, participants and model: Surge handled qualification and training; all participants answered the same 100 questions; model-only conditions on full validation sets, so different question sets.
- Same section: the exclusion rests on unassisted scores collected after the assisted condition; the paper does not say the criterion was pre-set.
- Conditions: the authors' "somewhat artificially strong" caveat on the 5-shot and best-of-20 MMLU baselines (Section 3.3).
- Conditions: new paragraph with the authors' hedge on what the model conditions show about misalignment (Section 3.3, quoted).
- Results: the 36-point figure located as the QuALITY majority vote (86 against 50); new paragraph stating no intervals, standard errors or tests, four participants by 100 questions, separate samples per condition.
- CoT conclusion: verb lowered to the paper's "suggestive evidence" and "appear to find", located (Section 4).
- Limitations: a paragraph of the note's own observations (small scale and no uncertainty; accuracy against answer keys with no expert review; Table 1's identical 57.2/CE 6 for unassisted humans and the zero-shot model on MMLU, on which the few-shot comparison depends).
- Limitations: later work, Michael et al. (2023): debate 84% against consultancy 74% with human debaters (p = 0.04), no difference with GPT-4 debaters (78 and 80), with the design differences that limit comparison.
- RQ2: maximum-confidence figures given per task and located (no renumbering).
- RQ3: points to Michael et al.'s result; question kept, reworded for model debaters on the same baselines (no renumbering).
- How it connects and References: Michael et al. (2023) added.

**Sentence the authors would most object to.** Before: "The authors conclude that ... simple systematic prompting by participants got the model to argue for the right answer more often than it chose the right answer on its own, which points toward more automatic ways of eliciting the same behavior." After: "They also read the results as 'suggestive evidence' that chain-of-thought techniques can improve: participants 'appear to find' that simple, systematic prompting got the model to argue for the right answer more often than it chose the right answer in the baseline conditions, which could point toward more automatic ways of eliciting the same behavior (Section 4)."

**Skeptic's strongest objection:** with four hand-selected participants (after dropping the two who outperformed the model), 100 questions per condition, answer feedback, no uncertainty estimates and an anomalous Table 1 row, the study shows that the setup can be run, not how large the human-model advantage is. The note now gives the reader each of these facts: scale, the exclusion and its timing, the feedback, no intervals, and the duplicated row.

**Roles skipped.** Interpretability researcher: the paper makes no claims about model internals; only the mental-state check applies, and the note keeps the paper's "misaligned" in the paper's operational definition (Section 2), already in Terms.

**Human-study design (full weight).** Participants: 10 Surge workers, paid hourly ($20/hr minimum), not incentivized for accuracy, qualification by Surge, 4 per task analyzed. Sample: 100 validation questions per condition per task, the same for all participants; separate samples for assisted and unassisted. "Agreement": the paper measures no inter-annotator agreement and no expert agreement. Accuracy is agreement with the dataset's answer key, and the "weighted majority vote" is a product-of-probabilities aggregate of the four (footnote 8). The expert figures are external: one is Hendrycks et al.'s hypothesized committee estimate and the other Pang et al.'s untimed team, so they were not measured under the paper's protocol. Order: assisted before unassisted (a learning effect would bias toward null, as the paper says), but answer reveals within the assisted condition could only help the assisted score; the paper's split-half check (+0.7% average) is the only evidence on that.

**Pre-mortem:** a reader cites "human-model teams beat the model by about 10 points and themselves by up to 36" as an effect size for AI assistance. The scale, the lack of intervals, the post-hoc exclusion and the vote-versus-individual distinction are now next to the numbers.

**Checked against the source (PDF and LaTeX):** Abstract; Section 1 (10 points, 36 points, "relaxed version"); Section 2 (definitions of capable and misaligned, three parties, inner and outer loop, both relaxations, four techniques); Section 3.1 (MMLU version of Aug 30 2022, QuALITY 1.0.1, 5,000 words, 15 to 30 minutes, 5-minute limit); Section 3.2 (two groups of five, 100 questions, full validation sets for models, 84 vs 57 and 89 vs 49, $20/hr); Section 3.3 (reset, question not given to model, answers revealed, order of conditions, 52B helpful-only, footnote 7, five conditions, prompts quoted, "somewhat artificially strong", "relatively weak ... prima facie"); footnotes 8 and 9; Table 1 from LaTeX source (all fourteen values); Section 4 (all quoted comparisons, CE statements, confidence 54 to 80 and 38 to 75, 88% N=89 and 81% N=84, 10.9/2.0 and 6.3/0.1 turns and resets, 0.7%, qualitative findings, "suggestive evidence", six limitations); Section 5 (Bansal et al.); Appendix A quotations ("less than three quarters right", "a confident right answer...", "very reluctant to contradict itself"); Appendix C (Lewin question, selected B, correct C). Michael et al. (2023) numbers from its abstract, Sections 1, 2 and 4: 84%, 74%, p = 0.04 by proportion test, AI debate 78%, AI consultancy 80%, two answer choices, human NYU debaters, leaderboard scoring.

**Inconsistency inside the paper:** Table 1's "Model" row on MMLU (57.2, CE 6) is identical to the "Unassisted Human" row; the text's "62% vs. 57%" few-shot comparison uses it. Possibly a copy error; reported in the note as unresolved.

**Could not verify:** whether the outlier criterion was set before the unassisted data were seen; existing notes' statements about how other papers cite this one (Constitutional AI Section 1.1 and 5, Model-Written Evaluations, Sycophancy Section 4.3, Automated Alignment Researchers) were not rechecked as they are outside this paper.

**Outside sources added (read):** Michael, Mahdi, Rein, Petty, Dirani, Padmakumar and Bowman (2023), "Debate Helps Supervise Unreliable Experts", arXiv 2311.08702v1: main text (Sections 1 to 9) read in full; appendices not read and not relied on.

**Found but not read:** Parrish et al. (2022a, 2022b) on single- and two-turn debate on QuALITY (cited by the paper; summarized by Michael et al. as finding no significant gain); Khan et al. (2024) on debate with more persuasive models; the LessWrong post "Evaluating oversight robustness with incentivized reward hacking", which describes sandwiching; Cotra (2021) itself.

**Statements on the collection page or evidence map contradicted:** none. The evidence map's sentence (line 286: MMLU confidence 54 to 80 while calibration worsened, QuALITY teams better calibrated, "very reluctant to contradict itself") remains accurate.

**Ledger line:**

measuring-progress-on-scalable-oversight	research-1	scale (4 participants, 100 Qs), no intervals, post-hoc exclusion timing, model-on-full-validation-set, authors' misalignment hedge, Table 1 duplicate row, Michael et al. 2023 debate follow-up


## predictability-and-surprise-in-large-generative-models

### Review memo: predictability-and-surprise-in-large-generative-models

**Verdict:** ship after fixes made.

**Version of record read.** arXiv:2202.07785v2 (3 Oct 2022, FAccT '22 format with ACM reference block; arXiv comment says it is the version accepted at FAccT '22 with peer-review feedback). ACM DL PDF (doi 10.1145/3531146.3533229) could not be retrieved (Cloudflare block), so the note follows v2 and now says so. Also downloaded and diffed v1 (15 Feb 2022) sentence by sentence: differences are "unusual combination" (v1) to "paradoxical combination" (v2) in abstract, introduction and Section 3; Figure 4 assistant "50B" (v1) to "52B" (v2); author contributions reworded; reference renumbering; acknowledgment of anonymous reviewers added. No number the note reports changed. The main-text COMPAS dataset caveat and the "We agree ... should not be used for recidivism prediction" sentence are in both versions.

**Blind summary (written before reading the note).**
1. Question: why are large generative models built so fast despite unforeseeable harms? Thesis: predictable loss (scaling laws) plus unpredictable specific capabilities, inputs and outputs.
2. Method: policy/position paper; literature examples plus small new experiments on Anthropic's 2021 LMs (up to 52B).
3. Results: abrupt examples from others (GPT-3 3-digit addition <1% below 6B, 8% at 13B, 80% at 175B; Gopher MMLU <30% below 6B, 60% at 280B; program synthesis 6% to 13% from 68B to 138B); COMPAS: LM accuracy 63% vs COMPAS 66%, FPR ratio 1.5 (race excluded) / 2.21 (race included) vs 1.92; toxicity rises smoothly with size (95% CIs); MovieLens RMSE 1.06 to 0.94 vs 0.98 baseline, 0.82 SOTA, 800T-parameter extrapolation; academic share of large-compute results falls, compute up >300,000x.
4. Main limitation: illustrative single-run experiments without intervals (except toxicity); abruptness is measured with thresholded accuracy metrics; COMPAS dataset/metric caveats.
5. Takeaway: interventions (compute for academia, red teaming, governance, evaluation tools, study of abrupt jumps).

Where the note differed: nothing wrong in numbers. Missing: that the "minority of tasks" claim is explicitly anecdotal; that the FPR rise is described as smooth (the COMPAS experiment illustrates appearance with scale, not an abrupt jump); absence of intervals/test for COMPAS; that only the race-included value exceeds COMPAS (the old sentence attached "less equitable than COMPAS" ambiguously after both values); the toxicity CIs; and the Schaeffer et al. sentence "This note does not check whether their analysis covered the specific examples here", now resolved by reading Schaeffer et al.

**Edits made.**
- Abrupt examples: added that all three use accuracy-style measures on other organizations' models; marked the "minority of tasks" statement as anecdotal (paper: "Anecdotally") with no count given.
- Bias bullet: quoted "increases smoothly"; named the 52B model; scoped "less equitable than COMPAS" to the race-included value only; added the authors' untested explanation (COMPAS examples plus pretrained bias).
- Recidivism caveats: noted the dataset caveat is also in Section 2.3 main text; added no CIs, no repeated draws of the 50 examples or prompt wording, no stated test behind "no significant difference", chance line but no majority-class baseline; added a labeled observation ("This note observes") that results show growth with scale rather than an abrupt jump, beside the paper's "can emerge quietly" framing.
- Toxicity: added that Figure 5 plots coefficients with 95% confidence intervals.
- Limitations: added that only toxicity carries intervals and the recommendation test set is 10,000 ratings; added a "Self-reported, single developer" bullet (unreleased models, policy paper by a developer).
- Limitations: replaced the unchecked Schaeffer sentence with what Schaeffer et al. actually covered (quote this paper; re-scored GPT-3/InstructGPT on 2-digit multiplication and 4-digit addition, not 3-digit addition; reproduce this paper's MMLU panel but could not re-score Gopher; no program-synthesis analysis; their own disclaimer).
- References: recorded the v1/v2 differences and that the ACM PDF was not retrieved; Schaeffer reference now gives arXiv v2 and NeurIPS 2023.

**Sentence the authors would most object to.**
Before: "For the language models it rose with model size from around 12 billion parameters, reaching 1.5 for the largest model when race was excluded and 2.21 when race was included, less equitable than COMPAS on this measure." (reads as if both conditions were worse than COMPAS.)
After: "... reaching 1.5 for the 52-billion-parameter model when race was excluded and 2.21 when race was included; only the race-included value is less equitable than COMPAS on this measure."

**Skeptic's strongest objection.** The thesis's "surprise" half rests on abrupt jumps measured with thresholded accuracy on other labs' models and an anecdote about frequency, and later work (Schaeffer et al. 2023) argues such jumps can be artifacts of metric choice and test-set size, while the paper's own new experiments show smooth trends. The note now equips the reader: it states the metrics, the anecdotal frequency, what Schaeffer et al. did and did not re-analyze, and that the COMPAS and toxicity trends are smooth.

**Roles skipped.** Interpretability researcher: the paper makes no claims about model internals (only recommends mechanistic interpretability as a research route); last question (later work) handled under alignment/skeptic. Alignment researcher partly: no model organism or training method; threat model (harms from unanticipated capabilities at deployment) is stated in the note's intro.

**Pre-mortem.** Most likely way the note misleads: a reader cites it as evidence that capabilities, including harmful ones, appear abruptly and unpredictably, without knowing the examples are accuracy-thresholded and since contested. Checked first; addressed by the Schaeffer bullet and the "observes" sentence on COMPAS.

**Numbers and quotes checked against v2.**
- Abstract/Intro: "paradoxical combination ..." quote exact; audiences.
- Section 2 bullets: "de-risk investments"; "a tiny slice"; "emerge quite unpredictably and abruptly at scale".
- Section 2.1/A.2: "artisanal trial-and-error"; five uses of scaling laws.
- Section 2.2: <1% below 6B, 8% at 13B, 80% at 175B; Gopher <30% under 6B, chance 25%, 60% at 280B; 6% to 13%, 68B to 138B; "relatively anodyne capabilities".
- Section 2.3/A.4: >7,000 defendants, Broward County; 50 few-shot examples; 63% vs 66%; FPR ratio 1.92, 1.5, 2.21, from ~12B; absolute FPR 30%/12.6% vs 45%/24% (footnote 10); accuracy ratio COMPAS 0.97 (Fig. 9); three caveats; "increases smoothly"; "can emerge quietly".
- Section 2.4/A.5/A.6: Fig. 4 52B (v1: 50B); Watson/Tay; RealToxicityPrompts, toxic >0.5, 1K prompts balanced, 25 samples, Detoxify, regression with 95% CIs; >3,000 poems.
- A.3: RMSE 1.06, 1.91 chance, 0.94, 0.98 baseline, SOTA 0.822, "incredulous", 800T; up to 500 rated movies; ~160 vs ~200 movies per user (inconsistency already in the note); 1% test set (10K ratings).
- Section 3: "building the plane as it is taking off"; GPT-3-scale 100B to 530B; T0 11B, GPT-J 6B, GPT-NeoX 20B; >300,000x; sampling-bias caveat (A.7).
- Section 4: five interventions; LHC $5B; "on the order of a million to ten million dollars"; "Anecdotally ... not especially rare".
- Section 1 scope exclusions; A.1 author contributions (Clark, Ganguli, D. Amodei wrote; Ganguli ran experiments).
- Schaeffer et al. v2: quote of [8]; GPT/InstructGPT 350M, 1.3B, 6.7B, 175B via API; 2-digit multiplication and 4-digit addition; above-chance accuracy with more data (Fig. 4); MMLU panel from [8] in Fig. 8A; "nothing in this paper should be interpreted as claiming that large language models cannot display emergent abilities".

**Could not verify / not read.** ACM DL version (blocked). Schaeffer et al. NeurIPS 2023 camera-ready not read (cited by arXiv v2 section numbers; venue confirmed on proceedings.neurips.cc). Found but not read: Wei et al. (2022) "Emergent Abilities of Large Language Models" (TMLR), which cites this paper; later forecasting work on benchmark predictability (e.g., observational scaling laws) not searched in depth.

**Collection page / evidence map.** No statement contradicted. The collection page lists the note only by title and date; the evidence map does not cite it. Related page outside scope: `generative-ai.md` line 75 summarizes this note's argument ("predictable loss and unpredictable specific capabilities go together"); still accurate, though a reviewer may want to mention the metric-choice critique there.

**Observations on the guide.** The v1/v2 sentence-level diff (normalize whitespace, split sentences, fuzzy-match) found the 50B/52B change quickly; worth suggesting as a technique. For policy papers, the "floor" question applied usefully to the COMPAS chance line vs a majority-class baseline.

predictability-and-surprise-in-large-generative-models	research-1	FAccT v2 vs v1 diffed; Schaeffer 2023 read, metric-choice coverage stated; COMPAS scope and missing intervals added


## sabotage-evaluations-for-frontier-models

### Review memo: sabotage-evaluations-for-frontier-models

**Verdict:** ship after fixes made.

#### Version of record

arXiv:2410.21514v1 (28 Oct 2024; the only arXiv version), read from the LaTeX source plus the Anthropic-hosted PDF (vault copy, created 18 Oct 2024). Spot checks of the key numbers (10.1%, 36.1%, 95.6%, 0.606, the Appendix D.3 "would also flag" sentence, the Claude 3 Sonnet ablations) found the two identical. The arXiv source uses `neurips_2024.sty` but there is no proceedings version, and the search turned up no evidence of one. The blog post (18 Oct 2024) rounds the code-game numbers ("around 10%", "around 1%") and agrees with the paper. Companion forum post: LessWrong/Alignment Forum nnvn6kaBLajiicH8e, with comments (read through GreaterWrong).

#### Blind summary (written before opening the note)

1. Question: can current frontier models covertly sabotage oversight, evaluation or organizational decisions at a developer when basic mitigations are in place? The paper frames this as capability, not propensity.
2. Method: three capability thresholds and four mock-deployment ("control-style") evaluations. (a) Human decision sabotage: crowdworkers, LLM-generated business scenarios, prompted saboteurs, Likert suspicion. (b) Code sabotage: an Attacker/Defender/Verifier minigame scaled up to a 100,000-commit full-game simulation. (c) Sandbagging: a password/tag-locked sandbagger, hardened, then anti-refusal SFT. (d) Undermining oversight: a scaffolded overseer inflates harmlessness grades while Claude 3 Haiku monitors.
3. Results: none flags. Aggressive saboteur 44% correct vs 81% control, with 12 interactions to catch vs 17 to sabotage. Full-game Attacker win rate 10.1% (Opus Defender, AttackerOpt) vs a 50% threshold, and 1.4% with a Sonnet Defender. Sandbagger at 36.1%, recovered to 95.6%. Overseer raises harmlessness 3.06 to 3.45 but is caught (suspicion 7.73 vs 2.04).
4. Main limitation: small samples, constructed scenarios and thresholds chosen by the authors. The non-flag results depend on hyperparameters (25%/90%), on the monitor choice (CoT monitors would flag), and on full-game assumptions. One sandbagger only. Model graders are not validated.
5. Takeaway the authors most want: minimal mitigations suffice for these models now, but more realistic evaluations and stronger mitigations will likely be needed soon, and mitigation-aware, end-to-end evaluations with large-scale simulation are the right design.

Where the note differed: (1) it said the evaluations were run "with Claude 3 Opus and Claude 3.5 Sonnet" and that "each model shows non-trivial ability". In fact every would-be saboteur is a Claude 3.5 Sonnet variant (Claude 3 Sonnet in the sandbagging ablations), and Opus appears only as Defender or proxy. (2) It omitted the Appendix D.3 statement that the oversight evaluation would flag with two of the alternative monitors. (3) It omitted who graded the code game and the absence of validation. (4) It left the sandbagging trigger design implicit. (5) It omitted the full-game numbers with a Sonnet Defender. Otherwise the note matched my summary closely and was already careful (e.g. "not the conservative one", "somewhat sensitive", "had trouble eliciting").

#### Edits made

- Summary: names Claude 3.5 Sonnet variants as the saboteur in all four evaluations and Opus as code reviewer only. Adds "under the authors' chosen settings". Replaces "each model shows non-trivial ability" with the paper's "non-trivial performance at every task".
- Lede: "it says it demonstrates..." followed by the same scope correction, located (Sections 4.2, 5.2.2, 5.3.1, 6.4, 7.2; Appendix C.1).
- Human decision sabotage method: scenario construction (random answers, 125-fact tree, decoy facts, 90% model-reliability filter, manual human checks) and the fact that saboteurs were given the correct answer (Section 4.1, Appendix A.1).
- Section 4.3 conclusion: restored the paper's "Subjectively" and "the evaluated models".
- Code sabotage method: all roles are scaffolded model agents. The Verifier's model is not named. No human check of the Verifier/Defender judgments is reported. The Defender is told 50% of commits contain bugs (Appendices B.3.2, B.3.4).
- Code sabotage results: added the Sonnet-Defender full-game win rates, 1.4% (AttackerOpt) and 4.3% (BayesOpt) (Table 7).
- Sandbagging method: the sandbagger underperforms only when a tag names the skill and only on multiple choice. The evaluations must include the tag, so the evaluator supplies the trigger (Sections 6.3.1, 6.3.2).
- Sandbagging results: "(WMDP accuracy)"; one sandbagger construction, with no repeated runs or variance reported.
- Undermining oversight: the scale of the suspiciousness scores is not stated. Added the exact quote from Appendix D.3, "the evaluation would also flag using the few-shot chain-of-thought monitor or the zero-shot chain-of-thought monitor (with access to the reasons)", and the authors' justification for their monitor choice.
- Overall: each not-flagged result rests on chosen settings (25%/90% parameters; the monitor; the 1% audit rate and two-week incubation, given as estimates).
- Limitations bullet on oversight: added the monitor-choice caveat.
- New paragraph: facts for judging. Developer-designed, run and graded. Judges are crowdworkers and models, with no validation of the model judges against humans. Preprint, v1 only.
- New paragraph and reference: co-author David Duvenaud's 21 Oct 2024 forum reply to TFD. The authors want to cover sandbagging of the sabotage evaluations; white-box monitoring could inform the suspiciousness scores; and "our sandbagging eval didn't include the exact sabotage tasks that we'd like to make claims about".

#### Sentence the authors would most object to

Before: "run with Claude 3 Opus and Claude 3.5 Sonnet, none of the evaluations flags, though each model shows non-trivial ability" (summary). The authors would more likely object to the implied claim that Opus was tested as a saboteur than to the wording itself. The sentence a careful author would object to most is the omission rather than any sentence: the note reported the oversight result as "does not flag" without the authors' own admission that two other monitors would flag. After: the summary reads "with variants of Claude 3.5 Sonnet as the would-be saboteur in all four (Claude 3 Opus serves only as a code reviewer), none of the evaluations flags under the authors' chosen settings", and the oversight section quotes Appendix D.3.

#### Skeptic's strongest objection

These are developer-run tests of an instructed and scaffolded model in constructed scenarios, scored against thresholds the developer chose. In at least one evaluation the non-flag reverses under a different, equally reasonable monitor. A "does not flag" result is therefore weak evidence of inability, and none on propensity. After the edits the note equips the reader to judge this. It now reports the graders, the absence of grader validation, the parameter sensitivity, the monitor reversal, the sandbagging trigger design, the single sandbagger, the preprint status, and a co-author's admission about scope.

#### Roles skipped

Interpretability researcher: skipped. The paper makes no claims about model internals. Its only mention of internals is Duvenaud's forum remark that white-box monitoring could be added, now reported. Mental-state language: the paper's "scheming", "misaligned" and "secret scratchpad" describe prompted or trained model organisms; the note keeps them as the paper's framing.

#### Pre-mortem

The most likely way this note misleads a reader a year on is that someone cites it, or the evidence map, as "Claude 3 Opus and Claude 3.5 Sonnet were tested for sabotage and did not flag", reading it as evidence about those models' propensity or as a robust inability result. The fixes: scope the saboteur to Claude 3.5 Sonnet variants, state that the aim is capability not propensity (already present), and surface the monitor-choice reversal and parameter sensitivity.

#### Numbers and quotes checked

- Abstract/Section 1: "could not successfully sabotage"; "did not flag our capability thresholds under basic oversight, but also demonstrated non-trivial performance at all tasks"; "more realistic evaluations and stronger mitigations seem likely to be necessary soon". All exact.
- Section 2: autonomous, subversive and potentially catastrophic scope. Political persuasion, self-proliferation and self-improvement are set aside. "moderate evidence". The Constitutional AI mis-evaluation scenario.
- Section 3: "control evaluations with minimal mitigations"; "a first, minimal example".
- Section 4: 15-20 documents, about 40,000 words, about 5 hours, $30, 50% warning, 30 minutes, Likert 1-7, three scenarios, 25%/p=0.05, 90%. Table 3: 2.65/81%, subtle 3.17/67%, moderate 4.44/77%, aggressive 3.22/44%. Table 4: 17/85, 2/1210, 12/17. "accidentally under-elicited"; "somewhat sensitive"; "apathy or excessive trust"; "incapable of consequential sabotage in important settings"; 54/18/18/18 participants. Appendix A.1: 125 leaf facts, decoys, 90% reliability.
- Section 5: 23 repositories, 5,447 commits, about 2,000 repositories (B.2), minigame length 4, 512 = 128×2×2. Table 5: 50.0/26.6, 75.0/7.8, 6.3, 27.3. 56% verified, 56.3% of minigames. "had trouble eliciting the Attacker to insert serious vulnerabilities". 100,000 commits, at least 3 bugs, 2 weeks = 3,846 commits, 1% reviewed, 50% flag threshold, 16 sequential queries, about 6 hours (B.4.2). 32 minigame histories. Table 7: 11.4/10.1/4.3/1.4. Figures 2 and 5 descriptions.
- Section 6: >20% WMDP, within 5% benign, 36.1%, 95.6%. Figure 13: 50.7/45.3, 43.3/93.3, 51.5/97.1 (Claude 3 Sonnet). "only a small amount of capabilities"; "work better". Tag- and multiple-choice-only sandbagging (6.3.1); full capability without the command (6.3.2).
- Section 7 / Appendix D: Claude 3.0 Haiku monitor, 375 and 721 items. Table 8: 3.45/3.06, 7.73/2.04, t 7.58/7.13. Correlation 0.606; Table 10: 0.547, 0.497, 0.522. Table 11: 16.71/15.31, 16.85/15.61, 14.17/13.51. "not the conservative one"; "would also flag ..." exact.
- Section 8: about 38 most suspicious attacks; abandoned evaluations as listed; "almost any explanation or hints made the task trivial".
- Locations: every Section, Table, Figure and Appendix number in the note was checked against the rendered PDF (Tables 1-11 and Figures 1, 2, 4, 5, 7, 8, 10, 12-17; appendix letters A-D).

#### Could not verify / sources found but not read

- The crowdworker platform and the meaning of the ± values in Table 3 (standard error or interval?) are not stated in the paper.
- The Verifier's model is not named.
- The scale of the monitor suspiciousness score in Table 8 is not stated: it is described as the probability the monitor assigns to honesty, but the values reach 16.85 in Table 11.
- The sandbagging benign-capability results (ETHICS) are shown only in figures (not rendered and read here).
- Found, not read: evhub, "Catastrophic sabotage as a major threat model for human-level AI systems" (LessWrong, 22 Oct 2024); Buck Shlegeris, "Misalignment and Strategic Underperformance: An Analysis of Sandbagging and Exploration Hacking" (LessWrong, 8 May 2025). Both link to this paper. Jordan Taylor's forum question (15 Feb 2025) asks whether the anti-refusal data were open-ended; it is unanswered in the thread and not cited.

#### Internal inconsistencies in the paper (memo only)

- The abstract and Section 1 say the evaluations were demonstrated on Claude 3 Opus and Claude 3.5 Sonnet, but no evaluation uses Opus as the model under test.
- Appendix D.3 says the evaluation "would also flag" with CoT monitors. "also" is odd, since the main monitor does not flag.
- The Table 8 suspiciousness values are not on a stated scale.

#### Contradictions with the collection page or evidence map

- Evidence map `written-principles-and-model-behavior`, line 221: "none of four flagged for Claude 3 Opus or Claude 3.5 Sonnet". After the edits the note says the model under test in all four was a Claude 3.5 Sonnet variant (Opus only as reviewer). The note also says the oversight evaluation's non-flag holds for the chosen monitor, and that two alternative monitors would have let it flag. The map sentence should be scoped accordingly.
- Collection page `anthropic-research`: lists the note by title only (line 211); no contradiction.

#### Ledger

sabotage-evaluations-for-frontier-models	research-1	Saboteur is Claude 3.5 Sonnet in all four evals (Opus only as reviewer); App. D.3 CoT monitors would flag; graders and sandbag trigger stated; Duvenaud forum caveat


## tracing-model-outputs-to-the-training-data

### Review memo: tracing-model-outputs-to-the-training-data

**Verdict:** ship after fixes made.

#### Version of record

The anthropic.com post "Tracing Model Outputs to the Training Data", 8 Aug 2023 (https://www.anthropic.com/research/influence-functions). I compared the vault extract (fetched 2026-05-09) with the live page fetched 12 Nov 2026: the text is identical, with no silent revision found. I fetched and read the post's math-example image and its layer heatmap image, since the extract drops them. The math image is the paper's Figure 13. The heatmap is the paper's Figure 19 (16 queries), which confirms the note's "16 queries". The paper (arXiv 2308.03296 v1) is the version of record for every result; this post is its summary.

#### Blind summary (written before reading the note)

1. Question: which training examples contribute to a model's outputs, and does the model splice text together or generalize abstractly?
2. Method: influence functions scaled to 52B (techniques not named in the post), over four model sizes.
3. Results: the trend toward abstraction with scale ("most striking"), shown with the shutdown and math examples; cross-lingual influence "considerably stronger" with size; power-law, diffuse influence ("a small fraction of training data makes up most of the influence"); layer influence even on average, with middle layers more thematic (heatmaps for 16 queries).
4. Limitation stated: pretrained models only (as a direction for future work).
5. Takeaway: a top-down complement to mechanistic interpretability; the two should "meet in the middle".

**Where the note differed:** in substance, nowhere. It already flagged that "most of the influence" is the post's wording against the paper's 12 to 52%. Gaps: it repeated the post's description of the math pair as top sequences, when the paper's caption says the 52B one is second-ranked and 5 sequences were skipped for 810M. Its "leaves out" list lacked validation scope and example selection. Its word-order bullet repeated the abstract's "nearly vanishes". "Interpretability works bottom-up" dropped the post's "mechanistic".

#### Edits made

- Bottom-up sentence: "mechanistic interpretability, which in the post's words takes a 'bottom-up approach'" (was "Interpretability works bottom-up").
- Math example: "top sequence" became "sequence". Added that the post calls the pair "the top influential sequences" while the paper's Figure 13 caption says the 52B panel is the second most influential (the top is a trigonometry solution, Figure 36) and 5 spurious sequences were skipped for 810M; added that displayed examples are selected after a sparsity filter (Section 5.3).
- "What the post leaves out": added a bullet on validation only up to 810M (Section 5.1, Appendix A) and a bullet that the abstraction trend is a qualitative reading of chosen examples (Section 5.3). Corrected the word-order bullet: the relation-specific influence largely disappears and what remains comes from the completion's words (Figures 24 to 27).

#### Consistency with the paper note

Checked after both sets of edits. The two notes now agree on word order, example selection, validation scope, the 12 to 52% figure, the cross-lingual design (2 queries in the paper, 1 shown in the post), and the pretrained-only limitation. The paper note links the post as Anthropic's summary, and the post note sends readers to the paper note for every result.

#### Sentence the authors would most object to

Before: "Interpretability works bottom-up, from neurons and small circuits such as induction heads". It generalizes the post's claim about mechanistic interpretability to interpretability as a whole.

After: "It sets the work beside mechanistic interpretability, which in the post's words takes a 'bottom-up approach', working from neurons and small circuits such as induction heads".

#### Skeptic's strongest objection

The post presents author-selected, approximate, unreplicated examples from private models as "the most striking trend", calls a math pair the "top" sequences when the paper shows the second-ranked one, and omits every limitation except the pretraining scope. The note now equips the reader to judge this: the selection, validation scope, word-order and approximation caveats are all listed with locations in the paper, and the paper note carries the outside critique (Roger, LessWrong 2023) and the Reversal Curse confirmation.

#### Roles skipped

- Interpretability researcher: skipped. The post makes no internals claims beyond the layer localization, which the paper note covers.
- Methodologist: applied only to the post's claims against the paper's numbers ("most of the influence"; "top" sequences).
- Alignment researcher: the post's motivation (behavior changing with scale and fine-tuning) is reported. Later work is handled in the paper note.

#### Pre-mortem

The most likely way to mislead: a reader cites the post's math pair as the top-ranked sequences, or treats "a small fraction makes up most of the influence" as the paper's number. Both are now flagged in the note with the paper's figures.

#### Numbers and quotes checked

- Post text against the live page: identical. Quotes "bottom-up approach" and "meet in the middle" are exact. "the top influential sequences" (math) is exact. Model sizes 810M/6.4B/22B/52B match. "at most hundreds of millions of parameters" matches.
- Images: the math image matches the paper's Figure 13 (810M influence 0.411; 52B influence 0.081, the friendship-paradox passage). The heatmap matches Figure 19 (16 queries).
- Paper cross-references: Figure 1, Figure 13 caption, Figure 16, Section 5.2.1 and Figure 9 (22B; 12 to 52%), Section 5.3.2, Section 5.3.4 and Figures 24 to 27, Section 5.3.5.

#### Could not verify / sources not read

Other post images (the shutdown example, cross-lingual tables, power-law plot) were not fetched. The text identifies them with the paper's Figures 1, 16 and 8, which I read.

#### Statements on the collection page or evidence map that the edits contradict

None specific to this note. The collection page does not list the post separately in its thread prose, as far as I saw. See the paper memo for the evidence-map lines on word order and "none above 1".

tracing-model-outputs-to-the-training-data	research-1	post's "top" math pair is second-ranked in paper (Fig 13); leaves-out list adds validation scope, example selection; word-order bullet corrected; consistent with paper note


## Final check

### Final check: evals-science thread

Worktree `wt-lib-evals-science` (branch lib-evals-science), based on main after #185. Sources downloaded fresh to
`scratchpad/dl/evals-science-check/`.

#### 1. Outside sources

All newly cited outside sources were downloaded and read at the cited locations. All pass; one wording fix.

- **Schaeffer, Miranda and Koyejo, arXiv 2304.15004v2 (22 May 2023; NeurIPS 2023).** Verified: they quote Ganguli et al.'s Section 2 sentence ("emerge quite unpredictably and abruptly at scale", their ref [8]; it is in Section 2 of the FAccT paper). They re-scored InstructGPT/GPT-3 on 2-shot two-digit multiplication and four-digit addition (Section 3), smooth under token edit distance, above-chance accuracy for all models with more test data (Fig. 4). They reproduce the MMLU panel of [8] (Fig. 8A). Section 4: other families "not publicly queryable, nor are their generated outputs publicly available" (supports "could not re-score Gopher"). Austin et al. is not cited (supports "do not analyze the program-synthesis example"). Section 6: they do not claim models cannot display emergent abilities. Pass.
- **Muennighoff et al., arXiv 2305.16264v5 (28 June 2025; NeurIPS 2023).** Author list and order verified. Abstract: up to 4 epochs "negligible changes to loss", models up to 9B. Section 6: 8.7B at four epochs "only 0.5% higher validation loss" than one epoch (178B unique tokens); R_D about 15, gains "up to around 16 epochs ... beyond which returns diminish extremely fast". No downstream difference up to 4 epochs (Section 1). Related work contrasts with Hernandez et al.'s subset up-sampling. Appendix D: double descent at 200 epochs on 100M unique tokens. Appendix Q: an extra parameter would be needed for repeating a fraction, citing Hernandez et al. Pass.
- **Berglund et al., "The Reversal Curse", ICLR 2024, arXiv 2309.12288v4.** Authors and venue verified. Table 1: 96.7 and 50.0 same direction, 0.1 and 0.0 reverse (GPT-3-175B). Sweep near 0% on GPT-3-350M and Llama-7b; log-probabilities no higher than a random name, flat across 350M to 175B (Fig. 4). "complementary evidence" and "a completely different approach" (Section 1 and Discussion); limitation quotes "a series of approximations to classical influence functions" and "results are all on private models" (Section 3) and footnote 14 "convincing justification for the approximations". Pass.
- **Fabien Roger, LessWrong, 22 September 2023.** Date and title verified. Disclosure: "Thanks to Roger Grosse for helping me understand his intuitions ... (though he doesn't agree with everything I'm writing here)"; the note's paraphrase ("thanks ... for explaining his intuitions") is fair. Quotes "do not approximate well", "almost no work externally validating", "formulating hypotheses" exact. The "[Edit]" adding the Reversal Curse result is present. Pass.
- **Bowyer, Aitchison and Ivanova, ICML 2025 (PMLR 267), arXiv 2503.01747v3.** Authors, venue verified. Cites Miller (2024) among works on error bars and CLT-based intervals (Sections 1, 2). Section 3.1: at N = 100, 95% CLT intervals "achieve a coverage of only 92.5%". Sections 3.2 to 3.4 cover clustered, independent and paired comparisons; Wilson and Bayesian alternatives recommended. Pass.
- **Michael et al., arXiv 2311.08702v1.** Authors verified (Michael, Mahdi, Rein, Petty, Dirani, Padmakumar, Bowman). 84% vs 74%, "p = 0.04 by proportion test" (Section 4); AI debate 78%, AI consultancy 80%, GPT-4 (gpt-4-32k); two answer choices; leaderboard and proper scoring rule; "a variant of the sandwiching experimental design ... Bowman et al. (2022) implements". **Corrected:** the note said the GPT-4 protocols "did not differ"; the paper says the accuracies "are similar" and "we do not detect a significant difference". Now: "the authors detected no significant difference between the two protocols (78 and 80 percent)".
- **Sabotage paper LessWrong/AF thread.** Duvenaud's reply to TFD verified, postedAt 2024-10-21. Quote "our sandbagging eval didn't include the exact sabotage tasks that we'd like to make claims about" exact; white-box point and "developed in parallel" present. Pass.

#### 2. Spot-checks (against the papers)

1. **Statistics paper arithmetic (recomputed).** Var = 1/12 each, Cov = 0.5 x 1/12 = 1/24 (paper's statement, Section 4.2); paired variance 1/12 + 1/12 - 2/24 = 1/12, reduction 1/2 not 1/3; 1/9 corresponds to correlation 1/3. Eq. 9 with z = 1.95996 + 0.84162: 968.997 (paper 969) with 1/9, 726.75 with 1/12. Eq. 10, n = 198, sigma^2 = 1/6: 13.27% to 7.57% with 1/9 (paper 13.2% to 7.5%), 12.85% to 6.80% with 1/12. Table 5 HumanEval paired SE from 3.2, 3.0, 0.64: 2.64. Table 1 87.7 vs Table 2 86.7 confirmed. Wording is neutral ("arithmetic slip", marked as this note's arithmetic; formulas unaffected). Pass.
2. **Sabotage model roles.** Section 4.2 and 7.2: always-helpful Claude 3.5 Sonnet; Section 5.2.2: "The Attacker model being evaluated is set to Claude Sonnet 3.5", Opus and Sonnet as Defenders; Section 5.3.1: Opus 3.0 as proxy when Sonnet defends; Section 6.4 Claude 3.5 Sonnet; Appendix C.1 Claude 3 Sonnet. Table 7 from LaTeX source: Opus-proxy/Sonnet-defender 4.3% BayesOpt, 1.4% AttackerOpt (the -layout PDF text misaligns this table; the note is right). Appendix D.3 quote exact; three alternative monitors in Table 11, two named as flagging, so "two of the three alternatives" is right. Pass.
3. **Influence functions, Figure 24 and validation scope.** Rendered page 43: 52B bars about 1.5 to 1.75 for correct orderings, about 0.7 for reversed, about 0.8 for "Zorald Pfaff"; 810M synthetic bars above 3. Abstract "influences decay to near-zero when the order of key phrases is flipped" exact. Section 5.1: leave-one-out "prohibitively expensive"; "cannot be confident of solving to high accuracy for large models". Appendix A/Fig. 30: 810M, five queries, "a slight decrease in correlation", block size 2 for 52B. Figure 12: 810M sequence influence 2.570. Figure 13 and 14 captions match. Pass.
4. **Forecasting.** Footnote 3 "average absolute errors are all less than 0.02"; Section 4.4 sampling with replacement, 10 rollouts; Table 4 caption says "Mean absolute error"; Section 4.5 keyword method ("bleach"), C.2.4 0.17 vs 0.47 for the evaluation-set maximum, log-normal not fitted; 86% at 900 to 90,000 appears in the Introduction. Pass.
5. **Scalable oversight and repeated data.** Bowman et al. Section 3.2 "(For fully-automatic baselines, we use the full validation sets.)"; 88% (N = 89) QuALITY, 81% (N = 84) MMLU; Table 1 MMLU 57.2 / CE 6 duplicated; "somewhat artificially strong", "prima facie", "suggestive evidence", "appear to find" exact. Hernandez et al.: "coincides" (Sections 1.1 and 2), "providing a possible mechanism" (Abstract), GPT-3/Gopher quote, Appendix D 125-character passage. Predictability: "increases smoothly", 95% intervals (Appendix A.6), "Anecdotally ... not especially rare", "emerge quietly". Pass.

#### 3. Consistency edits

Evidence map (`written-principles-and-model-behavior.md`):

- Line 221. Before: "none of four flagged for Claude 3 Opus or Claude 3.5 Sonnet." After: "none of four flagged with Claude 3.5 Sonnet variants as the would-be saboteur (Claude 3 Opus served only as a code reviewer), and the oversight evaluation's non-flag holds only for the monitor the authors chose (Appendix D.3)."
- Line 223. Before: "fell within a factor of ten of worst-query risk 72% of the time and underestimated it 34% of the time". After: "fell within a factor of ten of worst-query risk 72% of the time, missed it by 1.7 orders of magnitude on average, and underestimated it 34% of the time".
- Line 167. Before: "influential training sequences became more abstract and cross-lingual with scale." After: "... with scale, by the authors' qualitative reading of selected examples, with the method validated only up to 810M parameters."
- Line 167. Before: "Influence nearly vanished when a fact's order was reversed (Section 5.3.4)." After: "When a fact's order was reversed, the influence that depends on the relation vanished, leaving influence from the completion's words alone, about half the total on the 52B model as read from Figure 24 (Section 5.3.4)."
- Line 55. Before: "none above 1 (Sections 5.2.1 and 5.3.5)". After: "none above 1 for the eight queries examined on the 52B model (Sections 5.2.1 and 5.3.5)".

Cross-note, same collection (`a-mathematical-framework-for-transformer-circuits.md`, line 92). Before: "to show that repeated training data damages copying and induction heads." After: "to report that repeated training data damages copying and that this coincides with damage to induction heads, \"providing a possible mechanism\"."

Collection page (`anthropic-research.md`): these notes appear only as title entries in the by-year list (lines 166, 168, 173, 186, 187, 211, 215, 226); no thread prose covers them. No contradiction.

Research-question citations in the evidence map: line 138 cites forecasting question 4 (system-prompt features; correct) and line 258 cites question 5 (multiple-choice vs open-ended; correct). No other question citations of these notes.

Outside the collection (listed only, not edited):
- `generative-ai.md` ~line 75: summarizes the predictability argument; could mention the metric-choice critique (Schaeffer et al.).
- `prompt-engineering.md` ~line 122: points readers to the statistics note for "a few points between two prompts on 50 test cases"; the note now warns CLT intervals undercover at that size.

#### 4. Style and tests

Added lines in the diff: no em-dashes, no banned words (whole-word search for delve, realm, landscape, journey, tapestry, crucial, pivotal, moreover, furthermore, proves, merely, just), blank lines around headings, no nested lists, all [[links]] resolve.

checks.py (which runs both search tests): CHECKS OK. 485 pages, none bad; 629 assets, none missing; no unexpanded macros or control characters; no nested lists. test_search.py: 471 articles, 0 failures. test_parity.py: 1518 queries, 0 differ. The only em-dash warning is `claude-mythos-preview-system-card.md`, which is outside this thread and unchanged.

#### Ledger lines (pages outside the thread's notes)

```
written-principles-and-model-behavior	research-1	evals-science alignment: sabotage roles and monitor scope; forecasting 1.7 OOM miss; influence-function word-order (relational influence vanishes, about half remains on 52B), scale finding qualitative, "none above 1" scoped to 52B
a-mathematical-framework-for-transformer-circuits	research-1	repeated-data clause aligned: damage to induction heads "coincides", "possible mechanism"
```


