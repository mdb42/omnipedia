# Search judgments: refresh after the library units (2026-11-17)

**Optional since 2026-11-18.** A model judge graded all of these pairs (judge `claude-sonnet-5-5-refresh` in
`qrels.tsv`), so the evaluation is complete without them. Grading any of them now is a spot check of that judge:
your grades go in as judge `mdb-refresh` and `evaluate.py --agreement` compares the two.

95 new pairs across 37 queries. The four IR units and the statistics units added pages that now reach the live
search's top 20 for these topical queries; every other pooled pair is already judged. Ranks are hidden and the
order is shuffled (seed 20261117), as in the calibration round.

## How to grade (from `judging-guide.md`)

Grade the **page against the need**, not against the query's words. Open the page; read its summary, headings
and the sections that bear on the need. Judge each page on its own; do not judge correctness.

1. Does the page say anything about the need beyond the query's words appearing? If no: **0**.
2. Is there at least one paragraph that explains, argues or gives evidence on the need? If no: **1**.
3. Is the need the page's main subject, or a substantial section devoted to it? If yes: **3**. Otherwise: **2**.

When torn, give the lower grade and add a few words after it. Topic pages are graded by their own text (a list of
titles is 1). Write the grade after `grade:` and tick the box; a partly done file is fine.

## When you're done

- [ ] Every pair below has a grade (I can take a partial file too)
- [ ] Tell Claude; it transcribes the grades to `qrels.tsv` as judge `mdb-refresh`, adds the `judgment-sets.tsv` row, and runs `evaluate.py --set topical` (J@10 should return to 1.0 for the baseline)

Optional, only if you want to settle the dense-retrieval question for the site later: pool a dense ranker and
fusion as well (about 700 more pairs). That is a bigger round, best done by model judges with you grading a
calibration sample, as before. Nothing below depends on it.

## Pairs

### 1. T38: why does BM25 saturate term frequency

> **Need:** The motivation and form of term-frequency saturation (k1) and length normalization in BM25 and its variants.

- [ ] [Features for Ranking](https://omnipedia.tech/library/features-for-ranking) &nbsp; grade: 
- [ ] [Federated Search](https://omnipedia.tech/library/federated-search) &nbsp; grade: 
- [ ] [RankNet](https://omnipedia.tech/library/ranknet) &nbsp; grade: 
- [ ] [Dynamic Pruning with MaxScore and WAND](https://omnipedia.tech/library/dynamic-pruning-with-maxscore-and-wand) &nbsp; grade: 
- [ ] [Limits of Single-Vector Retrieval](https://omnipedia.tech/library/limits-of-single-vector-retrieval) &nbsp; grade: 
- [ ] [Language Models for Retrieval](https://omnipedia.tech/wiki/language-models-for-retrieval) &nbsp; grade: 
- [ ] [Query Expansion](https://omnipedia.tech/wiki/query-expansion) &nbsp; grade: 
- [ ] [Term Dependence Models](https://omnipedia.tech/wiki/term-dependence-models) &nbsp; grade: 

### 2. T45: using links between pages to rank search results

> **Need:** Link analysis for ranking (PageRank, HITS, anchor text) and how it enters web search.

- [ ] [What a Web Crawler Does](https://omnipedia.tech/wiki/what-a-web-crawler-does) &nbsp; grade: 
- [ ] [HITS: Hubs and Authorities](https://omnipedia.tech/wiki/hits) &nbsp; grade: 
- [ ] [Ranking SVM](https://omnipedia.tech/library/ranking-svm) &nbsp; grade: 
- [ ] [Benchmarking Vector Indexes](https://omnipedia.tech/library/benchmarking-vector-indexes) &nbsp; grade: 

### 3. T14: defending against universal jailbreaks with classifiers

> **Need:** Input or output classifiers and other defenses against jailbreaks, how they were trained and red-teamed, and how well they held up.

- [ ] [Agentic Misalignment in Summer 2026](https://omnipedia.tech/library/agentic-misalignment-in-summer-2026) &nbsp; grade: 

### 4. T37: how self-attention works in a GPT implementation

> **Need:** The mechanics of self-attention (queries, keys, values, masking, heads) as implemented in a small GPT.

- [ ] [Tiny Shakespeare Data Pipeline](https://omnipedia.tech/library/tiny-shakespeare-data-pipeline) &nbsp; grade: 
- [ ] [Sentence and Passage Encoders](https://omnipedia.tech/library/sentence-and-passage-encoders) &nbsp; grade: 

### 5. T52: when to use a nonparametric test instead of a t-test

> **Need:** Rank and sign tests, their assumptions, efficiency and robustness compared with t and F tests.

- [ ] [Asymptotic Relative Efficiency of Rank Tests](https://omnipedia.tech/wiki/asymptotic-relative-efficiency-of-rank-tests) &nbsp; grade: 
- [ ] [What the Rank-Sum Test Tests](https://omnipedia.tech/wiki/what-the-rank-sum-test-tests) &nbsp; grade: 
- [ ] [Statistics](https://omnipedia.tech/library/statistics) &nbsp; grade: 

### 6. T46: keeping diversity to avoid premature convergence in genetic algorithms

> **Need:** Mechanisms that preserve population diversity (niching, fitness sharing, crowding, selection pressure, mutation rate) and why convergence happens.

- [ ] [Recent Trends and Applications of Evolutionary Computing](https://omnipedia.tech/wiki/evolutionary-computing-frontiers) &nbsp; grade: 

### 7. T56: what does a 95% confidence interval actually mean

> **Need:** Interpretation of confidence intervals and coverage, with construction for means or proportions.

- [ ] [Crude Rates and Their Precision](https://omnipedia.tech/wiki/crude-rates-and-their-precision) &nbsp; grade: 
- [ ] [Intervals and Adjustment for Relative Risks and Odds Ratios](https://omnipedia.tech/wiki/intervals-and-adjustment-for-relative-risk-and-odds-ratio) &nbsp; grade: 
- [ ] [Indirect Standardization and the Standardized Mortality Ratio](https://omnipedia.tech/wiki/indirect-standardization-and-the-standardized-mortality-ratio) &nbsp; grade: 
- [ ] [Likelihood Ratio, Wald and Score Tests](https://omnipedia.tech/library/likelihood-ratio-wald-and-score-tests) &nbsp; grade: 
- [ ] [The Delta Method](https://omnipedia.tech/library/delta-method) &nbsp; grade: 

### 8. T48: optimizing several conflicting objectives at once

> **Need:** Multi-objective optimization: Pareto dominance, fronts, and algorithms such as NSGA-II.

- [ ] [Evaluating Clusterings](https://omnipedia.tech/wiki/clustering-evaluation) &nbsp; grade: 

### 9. T44: naive bayes for classifying text

> **Need:** The Naive Bayes classifier for documents: event models, estimation, smoothing, and how well it works.

- [ ] [Binary Independence Model](https://omnipedia.tech/wiki/binary-independence-model) &nbsp; grade: 
- [ ] [The Likelihood Function](https://omnipedia.tech/library/likelihood-function) &nbsp; grade: 
- [ ] [Model-Based Clustering and the EM Algorithm](https://omnipedia.tech/wiki/model-based-clustering) &nbsp; grade: 
- [ ] [Predicting Star Ratings from Review Text](https://omnipedia.tech/wiki/goodreads-rating-prediction) &nbsp; grade: 

### 10. T55: age-adjusted rates and direct standardization

> **Need:** Crude and adjusted rates, direct and indirect standardization, and why adjustment is needed when populations differ in composition.

- [ ] [Indirect Standardization and the Standardized Mortality Ratio](https://omnipedia.tech/wiki/indirect-standardization-and-the-standardized-mortality-ratio) &nbsp; grade: 
- [ ] [Crude Rates and Their Precision](https://omnipedia.tech/wiki/crude-rates-and-their-precision) &nbsp; grade: 
- [ ] [Likelihood Ratios for Diagnostic Tests](https://omnipedia.tech/wiki/likelihood-ratios-for-diagnostic-tests) &nbsp; grade: 
- [ ] [Intervals and Adjustment for Relative Risks and Odds Ratios](https://omnipedia.tech/wiki/intervals-and-adjustment-for-relative-risk-and-odds-ratio) &nbsp; grade: 

### 11. T18: AI making new discoveries in mathematics and physics

> **Need:** Cases where a model contributed a research result in mathematics or the physical sciences, how it was found and how it was checked.

- [ ] [Coding agents in the social sciences](https://omnipedia.tech/library/coding-agents-in-the-social-sciences) &nbsp; grade: 

### 12. T36: difference between bagging and boosting

> **Need:** How bagging, random forests and boosting combine models, and how they differ in reducing variance or bias.

- [ ] [LambdaRank and LambdaMART](https://omnipedia.tech/library/lambdarank-and-lambdamart) &nbsp; grade: 
- [ ] [Learning to Rank](https://omnipedia.tech/wiki/learning-to-rank) &nbsp; grade: 
- [ ] [Naive Bayes Classification](https://omnipedia.tech/wiki/naive-bayes) &nbsp; grade: 
- [ ] [Learning to Rank Methods](https://omnipedia.tech/library/learning-to-rank-methods) &nbsp; grade: 
- [ ] [Features for Ranking](https://omnipedia.tech/library/features-for-ranking) &nbsp; grade: 

### 13. T24: evidence that system prompts change model behavior

> **Need:** Measured effects of system-prompt or instruction text on a model's behavior (refusals, honesty, misalignment, persona).

- [ ] [Agentic Misalignment: How LLMs could be insider threats](https://omnipedia.tech/library/agentic-misalignment) &nbsp; grade: 

### 14. T08: why do language models tell users what they want to hear

> **Need:** Sycophancy: what it is, its causes (e.g. preference training), how it is measured, and attempts to reduce it.

- [ ] [Sabotage Evaluations for Frontier Models](https://omnipedia.tech/library/sabotage-evaluations-for-frontier-models) &nbsp; grade: 

### 15. T06: automated tools for auditing model behavior with simulated scenarios

> **Need:** Tools or methods that generate scenarios and use model auditors or judges to measure behaviors such as deception or sycophancy at scale.

- [ ] [System Card: Claude Fable 5.1 & Claude Mythos 5.1](https://omnipedia.tech/library/claude-fable-5-1-and-mythos-5-1-system-card) &nbsp; grade: 

### 16. T10: how character training shapes a model's personality

> **Need:** How a model's character, traits or persona are trained or explained, and evidence about the values it expresses.

- [ ] [Teaching Claude Why](https://omnipedia.tech/library/teaching-claude-why) &nbsp; grade: 

### 17. T39: how do search engines handle misspelled queries

> **Need:** Spelling correction for queries: edit distance, candidate generation, context, noisy channel; also as implemented on this site.

- [ ] [Zones and Weighted Zone Scoring](https://omnipedia.tech/wiki/zones-and-weighted-zone-scoring) &nbsp; grade: 
- [ ] [RankNet](https://omnipedia.tech/library/ranknet) &nbsp; grade: 

### 18. T57: when are the integers modulo n a field

> **Need:** Units and zero divisors in Z_n, primality of n, integral domains and fields.

- [ ] [Polynomial Division over a Field](https://omnipedia.tech/wiki/polynomial-division-algorithm) &nbsp; grade: 
- [ ] [Groups: Definition and First Examples](https://omnipedia.tech/wiki/definition-of-a-group) &nbsp; grade: 

### 19. T35: how decision trees choose where to split

> **Need:** Split criteria for trees (impurity, Gini, entropy, RSS), how a split is found, and pruning.

- [ ] [Information Theory](https://omnipedia.tech/library/information-theory) &nbsp; grade: 
- [ ] [Text Clustering](https://omnipedia.tech/wiki/text-clustering) &nbsp; grade: 
- [ ] [Nearest Neighbor Search in High Dimensions](https://omnipedia.tech/library/nearest-neighbor-search-in-high-dimensions) &nbsp; grade: 
- [ ] [Features for Ranking](https://omnipedia.tech/library/features-for-ranking) &nbsp; grade: 

### 20. T07: models noticing they are being evaluated

> **Need:** Evidence that models recognize test or evaluation settings (evaluation awareness), how it is measured, and how it affects results.

- [ ] [Language Models (Mostly) Know What They Know](https://omnipedia.tech/library/language-models-mostly-know-what-they-know) &nbsp; grade: 

### 21. T34: handling missing values in a dataset

> **Need:** How missing data arise and are detected, how they affect analyses, and methods to handle them (dropping, imputation).

- [ ] [The Laws of Large Numbers](https://omnipedia.tech/library/laws-of-large-numbers) &nbsp; grade: 
- [ ] [Evaluating Embedding Models](https://omnipedia.tech/library/evaluating-embedding-models) &nbsp; grade: 
- [ ] [Discounted Cumulative Gain and nDCG](https://omnipedia.tech/wiki/ndcg) &nbsp; grade: 

### 22. T42: compressing an inverted index

> **Need:** Techniques for making postings lists smaller (gap encoding, variable-byte, gamma codes, dictionary compression) and their trade-offs.

- [ ] [The Boolean Retrieval Model](https://omnipedia.tech/wiki/boolean-model) &nbsp; grade: 
- [ ] [Block-Max Indexes](https://omnipedia.tech/library/block-max-indexes) &nbsp; grade: 
- [ ] [Product Quantization](https://omnipedia.tech/library/product-quantization) &nbsp; grade: 
- [ ] [Wildcard Queries](https://omnipedia.tech/wiki/wildcard-queries) &nbsp; grade: 
- [ ] [Benchmarking Vector Indexes](https://omnipedia.tech/library/benchmarking-vector-indexes) &nbsp; grade: 
- [ ] [Modern Postings Compression](https://omnipedia.tech/library/modern-postings-compression) &nbsp; grade: 
- [ ] [Dictionary Compression](https://omnipedia.tech/wiki/dictionary-compression) &nbsp; grade: 
- [ ] [Vector Search](https://omnipedia.tech/library/vector-search) &nbsp; grade: 
- [ ] [Efficient Query Processing](https://omnipedia.tech/library/efficient-query-processing) &nbsp; grade: 
- [ ] [Vector Search on Disk and with Filters](https://omnipedia.tech/library/vector-search-on-disk-and-with-filters) &nbsp; grade: 
- [ ] [Inverted File Indexes for Vectors](https://omnipedia.tech/library/inverted-file-indexes-for-vectors) &nbsp; grade: 

### 23. T54: comparing two proportions with a 2 by 2 table

> **Need:** Tests and intervals for a difference between two proportions, chi-square tests on contingency tables, odds ratios.

- [ ] [The Delta Method](https://omnipedia.tech/library/delta-method) &nbsp; grade: 
- [ ] [Intervals and Adjustment for Relative Risks and Odds Ratios](https://omnipedia.tech/wiki/intervals-and-adjustment-for-relative-risk-and-odds-ratio) &nbsp; grade: 
- [ ] [The Neyman–Pearson Lemma](https://omnipedia.tech/library/neyman-pearson-lemma) &nbsp; grade: 
- [ ] [Likelihood Ratio, Wald and Score Tests](https://omnipedia.tech/library/likelihood-ratio-wald-and-score-tests) &nbsp; grade: 
- [ ] [Crude Rates and Their Precision](https://omnipedia.tech/wiki/crude-rates-and-their-precision) &nbsp; grade: 

### 24. T51: using large language models inside evolutionary search

> **Need:** Methods that use LLMs as mutation or proposal operators in program or design evolution, and their results.

- [ ] [Multi-Objective Evolutionary Algorithms](https://omnipedia.tech/wiki/multi-objective-evolutionary-algorithms) &nbsp; grade: 

### 25. T43: topic models for discovering themes in documents

> **Need:** Topic modeling methods (LSI, pLSA, LDA), how they are fit and evaluated.

- [ ] [Announcing the Anthropic Economic Index Survey](https://omnipedia.tech/library/announcing-the-anthropic-economic-index-survey) &nbsp; grade: 

### 26. T01: how does RLHF differ from Constitutional AI

> **Need:** How training from human preference labels differs from training on AI feedback guided by written principles: what each method uses as its signal and what results compare them.

- [ ] [Towards training-time mitigations for alignment faking in RL](https://omnipedia.tech/library/towards-training-time-mitigations-for-alignment-faking) &nbsp; grade: 

### 27. T59: solving simultaneous congruences with the Chinese remainder theorem

> **Need:** The Chinese remainder theorem for integers or rings: statement, proof, and computing solutions.

- [ ] [Congruence and Modular Arithmetic](https://omnipedia.tech/wiki/congruence-and-modular-arithmetic) &nbsp; grade: 

### 28. T58: how RSA encryption works with modular arithmetic

> **Need:** Public-key cryptography using modular exponentiation, Euler's theorem, key generation and why it works.

- [ ] [Discovering cryptographic weaknesses with Claude](https://omnipedia.tech/library/discovering-cryptographic-weaknesses-with-claude) &nbsp; grade: 

### 29. T26: AI agents running a small business or shop

> **Need:** Experiments in which a model operates an economic enterprise (e.g. a shop or trading) autonomously, and what went right or wrong.

- [ ] [Working at the frontier shapes expectations for the future](https://omnipedia.tech/library/working-at-the-frontier-shapes-expectations) &nbsp; grade: 
- [ ] [Claude is competitive with humans in (some) cyber competitions](https://omnipedia.tech/library/claude-is-competitive-with-humans-in-some-cyber-competitions) &nbsp; grade: 

### 30. T12: superposition and polysemantic neurons

> **Need:** Why neurons respond to many unrelated things, the superposition hypothesis, and methods that recover more interpretable features.

- [ ] [Circuits Updates – April 2024](https://omnipedia.tech/library/circuits-updates-april-2024) &nbsp; grade: 
- [ ] [On the Biology of a Large Language Model](https://omnipedia.tech/library/on-the-biology-of-a-large-language-model) &nbsp; grade: 

### 31. T60: building new rings from ideals and quotients

> **Need:** Ideals, quotient rings, and how quotients produce new rings and fields (e.g. polynomial rings modulo an irreducible).

- [ ] [Rings: Definition and Examples](https://omnipedia.tech/wiki/definition-of-a-ring) &nbsp; grade: 

### 32. T40: measuring search quality when relevance is graded

> **Need:** Evaluation measures for graded relevance (DCG, nDCG, graded judgments) and how they compare with binary measures.

- [ ] [Evaluating Embedding Models](https://omnipedia.tech/library/evaluating-embedding-models) &nbsp; grade: 
- [ ] [User Models Behind Retrieval Metrics: RBP and ERR](https://omnipedia.tech/wiki/user-models-for-retrieval-metrics) &nbsp; grade: 
- [ ] [Hard Negatives and Distillation](https://omnipedia.tech/library/hard-negatives-and-distillation) &nbsp; grade: 
- [ ] [RankNet](https://omnipedia.tech/library/ranknet) &nbsp; grade: 
- [ ] [Ranking SVM](https://omnipedia.tech/library/ranking-svm) &nbsp; grade: 
- [ ] [Retrieval Evaluation](https://omnipedia.tech/wiki/retrieval-evaluation) &nbsp; grade: 
- [ ] [Learning to Rank](https://omnipedia.tech/wiki/learning-to-rank) &nbsp; grade: 
- [ ] [Dense Passage Retrieval](https://omnipedia.tech/library/dense-passage-retrieval) &nbsp; grade: 

### 33. T30: statistical error bars for language model evaluation results

> **Need:** How to report evaluation scores with uncertainty: standard errors, clustering, paired comparisons, sample size.

- [ ] [Alignment Faking Revisited: Improved Classifiers and Open Source Extensions](https://omnipedia.tech/library/alignment-faking-revisited) &nbsp; grade: 

### 34. T27: how much autonomy are AI agents given in real use

> **Need:** Measurements of how independently agents act in deployment: session lengths, approvals, interruptions, risk of actions.

- [ ] [Anthropic Research](https://omnipedia.tech/library/anthropic-research) &nbsp; grade: 

### 35. T33: how to choose between models without overfitting

> **Need:** Model selection and estimating performance on new data: cross-validation, information criteria, train/test splits.

- [ ] [Evaluating Topic Models](https://omnipedia.tech/wiki/evaluating-topic-models) &nbsp; grade: 

### 36. T03: what is a preference model and how is it trained

> **Need:** What a preference (reward) model is, how it is trained from comparisons, and how it is used in reinforcement learning from feedback.

- [ ] [Ranking SVM](https://omnipedia.tech/library/ranking-svm) &nbsp; grade: 

### 37. T20: political bias and even-handedness in model answers

> **Need:** Measurements of political or opinion bias in model outputs and methods to make answers balanced across viewpoints.

- [ ] [How This Search Works](https://omnipedia.tech/library/how-this-search-works) &nbsp; grade: 
- [ ] [PageRank](https://omnipedia.tech/wiki/pagerank) &nbsp; grade: 
