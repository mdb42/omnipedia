# Notes of the refresh judging run (2026-11-18): "Tnn slug: reason" for torn or non-obvious calls.

T01 towards-training-time-mitigations-for-alignment-faking: torn 0/1; RLHF appears only as a classifier rule and the preference-model signal, no comparison with AI feedback or written principles; gave 0.
T10 teaching-claude-why: torn 2/3; substantial sections on training values from the constitution and persona gap, but it is alignment training rather than character training as such; gave 2.
T33 evaluating-topic-models: torn 1/2; held-out evaluation and choosing K explained for topic models (other model class), no cross-validation or information criteria; gave 2.
T37 sentence-and-passage-encoders: torn 1/2; one paragraph contrasts masked and unmasked attention, no queries/keys/values/heads; gave 1.
T42 wildcard-queries: torn 0/1; index-size paragraphs (permuterm, pair storage, citation of compressed permuterm) are about dictionary structures, not shrinking postings; gave 0.
T42 vector-search: torn 0/1; topic overview mentions compressing vectors only in an article list; gave 0.
T42 dictionary-compression: torn 2/3; covers the dictionary half of the need thoroughly, none of gap/vbyte/gamma; gave 2.
T45 hits: torn 2/3; HITS thoroughly plus PageRank comparison, but no anchor text and PageRank assumed; gave 2.
T52 what-the-rank-sum-test-tests: torn 2/3; assumptions and robustness for the rank-sum test only, no efficiency, no sign test; gave 2.
T56 delta-method: torn 1/2; coverage and interval construction shown for RR, OR, variance and an arcsine proportion interval, but no interpretation of a 95% interval for means or proportions; gave 1.
T56 likelihood-ratio-wald-and-score-tests: torn 2/3; one substantial section on coverage and proportion intervals inside a page about tests; gave 2.
T03 ranking-svm: torn 1/2 (pairwise training from comparisons carries over, but no reward model or RL use); gave 1.
T38 ranknet: torn 1/2 (saturation form and k1 scaling remark inside a BM25F weights case); gave 1.
T55 intervals-and-adjustment-for-relative-risk-and-odds-ratio: torn 1/2 (age adjustment by stratification, ratios not rates); gave 1.
T55 crude-rates-and-their-precision: torn 2/3 (why adjustment is needed is covered well, standardization methods are not); gave 2.
T38 features-for-ranking: torn 1/2 (worked problem explains saturation ceiling and length effect, one passage); gave 2.
T27 anthropic-research: torn 0/1 (one pointer line plus a blurb with decision-share numbers); gave 1.
T12 on-the-biology-of-a-large-language-model: torn 1/2; CLT features are a method that recovers features but not explained as answering polysemanticity; gave 1.
T18 coding-agents-in-the-social-sciences: torn 0/1; AI use in research but no case of a model producing a result; gave 0.
T26 claude-is-competitive-with-humans-in-some-cyber-competitions: torn 0/1; one sentence compares behavior to Project Vend without stating what Vend found; gave 0.
T34 ndcg: torn 0/1; one sentence on skipping vs scoring 0/1 queries with no relevant docs and a note on incomplete judgments; not missing values in a dataset; gave 0.
T34 evaluating-embedding-models: torn 0/1 (also 1/2); unjudged-page conventions (as 0, dropped, true grade) are an analogy to missing data with explained effects; gave 1.
T40 user-models-for-retrieval-metrics: torn 2/3; ERR and DCG-weight sections are substantial but nDCG itself and graded-vs-binary are handled by reference to the ndcg article; gave 2.
T40 dense-passage-retrieval: torn 1/2; nDCG worked by hand (Problem 2) and ideal-ranking paragraph, main subject is DPR; gave 1.
T40 learning-to-rank: torn 1/2; nDCG swap arithmetic explains top-weighting but with binary gains and only as motivation; gave 1.
T40 hard-negatives-and-distillation: torn 0/1; nDCG@10 appears only in result tables, no explanation; gave 0.
T44 likelihood-function: torn 1/2; paragraph on multinomial NB likelihood and smoothing is an explaining paragraph but about likelihood, not classification; gave 1.
T44 model-based-clustering: torn 1/2; Bernoulli event model, estimation and smoothing with proofs, but for clustering not classification; gave 1.
T46 evolutionary-computing-frontiers: torn 1/2; topic overview explains why score selection traps the population and that QD archives keep diversity, but no niching/sharing/crowding/mutation mechanisms; gave 1.
T54 crude-rates-and-their-precision: torn 1/2; difference test and ratio CI for two Poisson rates is the same idea for another quantity; need is proportions/2x2/chi-square/OR; gave 1.
T57 polynomial-division-algorithm: torn 0/1; Z_n appears only as coefficient ring (field iff p prime stated in passing); gave 1.
