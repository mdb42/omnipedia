# Notes of the wave-5 judging run (2026-11-19): "Tnn slug: reason" for torn calls.

## First pass (judge claude-sonnet-5-5-wave5; two agents, 34 pairs each)

T09 measuring-faithfulness-in-chain-of-thought-reasoning: torn 1/2. Tests whether stated reasoning reflects the model's actual process, a self-report-versus-internal-process question, but not confidence or calibration; lower grade.
T30 paired-comparisons-of-models: torn 2/3. Thorough on standard errors of paired differences and clustering, but only part of the multi-part need (no sample size); lower grade.
T30 power-analysis-for-evaluations: torn 2/3. Covers sample size, pairing and clustering in depth, but not error bars on a single score; lower grade.
T30 comparing-systems-across-tasks: torn 1/2. Significance tests across tasks, with one passage on per-task binomial SE; not error bars on scores; lower grade.
T37 fusion-in-decoder: torn 1/2. One passage gives query/key/value attention and masked vs unmasked, but for cross-attention in T5, not a small GPT; lower grade.
T38 comparing-systems-across-tasks: torn 0/1. Only BM25 k1=3 and b=0 as run variants in a ranking table, with no motivation; graded 1 for naming the parameters in results.
T38 passages-and-chunking: torn 0/1. Only states k1=1.2, b=0.75 as the BM25 setup; lower grade.
T40 passages-and-chunking: torn 1/2. Uses nDCG@10 with gain 2^g-1 on 0-3 grades and explains condensed nDCG briefly, as a method note not an explanation; lower grade.
T40 evaluating-retrieval-augmented-systems: torn 1/2. A worked nDCG computation on graded judgments, plus effects of judges on nDCG, is a focused passage though the page is about RAG; higher grade.
T33 selective-inference: torn 1/2. Winner's curse in choosing the best of several models and sample splitting address estimating performance after selection, but not cross-validation or information criteria; higher grade.
T44 choosing-priors: torn 1/2. Smoothing-as-prior section and an add-half China-class problem, but framed around retrieval LMs and priors; lower grade 1.
T54 mantel-haenszel-test: torn 2/3. Odds ratios and 2x2 tests are the main subject, but for stratified series, not a single two-proportion comparison; lower grade 2.
T54 power-analysis-for-evaluations: torn 1/2. McNemar sample-size section is paired proportions, not a 2x2 comparison of two groups; lower grade 1.
T54 credible-intervals: torn 0/1. Interval for one proportion only, no two-group difference; lower grade 0.
T55 poisson-regression: torn 2/3. Indirect standardization (SMR) and age-adjusted rate ratios are several sections, but direct standardization is only referenced; lower grade 2.
T56 estimating-rare-event-rates: torn 1/2. Exact one-sided bounds and "with 95% confidence" reading, but about rare events, not general interpretation; lower grade 1.
T56 bootstrap-confidence-intervals: torn 2/3. Coverage explained at length, but construction is bootstrap-based rather than for means or proportions; lower grade 2.

## Full-read check of every first-pass 0 (judge claude-sonnet-5-5-wave5-full; four agents)

T36 resampling-methods: considered 1 because it is a bootstrap topic page, but bagging is never mentioned, so 0.
T37 multinomial-and-softmax-regression: torn 0/1; the page says only "three pre-norm Transformer blocks with four attention heads each" in describing the GPT, with no explanation of attention; gave 0 under the lower-grade rule.
T38 passages-and-chunking: torn 0/1; BM25 parameters (k1=1.2, b=0.75) are stated but saturation/length normalization is not explained; gave 0.
T54 credible-intervals: torn 0/1; confidence intervals for a single proportion (Wilson, Wald, Clopper-Pearson) are compared, but nothing on a difference of two proportions, 2x2 tables or odds ratios; gave 0.
T02 many-shot-jailbreaking: torn 0/1; the Cautionary Warning appeals to "core values"/"principles" but this is a prompt defense, not training with general vs specific principles; gave 0.
T39 retrieval-in-a-loop: torn 0/1; one sentence reports the site's API correcting a misspelled query (corrected_from), no mechanism explained; gave 1.
T15 assembling-the-context: torn 0/1; long contexts with 19 distractors lower accuracy, but no attack or safety-training override; gave 0.
