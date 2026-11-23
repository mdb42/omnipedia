# Statistics collection: experiment scripts

Scripts behind the numbers in the library collection `statistics` (`app/content/library/`), one per
article, named by the article's slug. Local only; `tools/` is not deployed. Each script recomputes
every number its article shows, asserts it, and checks that the article contains it. Each docstring
says which Python it needs and how long it runs. Run from the repository root:

    python tools/experiments/statistics/<article-slug>.py

Writers of other units: add your lines below, one per script or shared module.

## Information Theory unit

    infotheory.py                        # shared module, not run: entropy, cross_entropy, kl, mutual_information,
                                         # joint_entropies; loaders shakespeare() (Tiny Shakespeare, SHA-256 pinned,
                                         # through ../gpt/dataset_stats.py) and reuters_train() (NLTK Reuters through
                                         # ../reuters/reuters_nb.py; NLTK_DATA_DIR, default <system temp>/nltk_data);
                                         # Page.chk(value, 'shown') asserts a number and its presence on the page
    entropy.py                           # entropy: characters, pairs and blocks of the text; grouping; concavity; the steps
                                         # of Shannon's uniqueness proof; plug-in increments on 30 shuffles (about 5 to 7 min)
    cross-entropy-and-kl-divergence.py   # cross-entropy of character models; Gibbs, log-sum, merging, convexity on seeded
                                         # random cases; the two directions; chi-square and Fisher bounds; why the
                                         # validation floor is low (30 samples, nine windows, 30 partitions); about 1 min;
                                         # writes data/cross-entropy-and-kl-divergence.json for the figure script
    mutual-information.py                # Reuters term-class tables (needs NLTK), chain rule, data processing, merged
                                         # clusters, characters at distances 1 to 64, 30 shuffles (about 5 min);
                                         # writes data/mutual-information.json for the figure script
    Figures: tools/figures/cross-entropy-and-kl-divergence.py and tools/figures/mutual-information.py (system Python).

## Likelihood and Estimation unit: tests

    neyman-pearson-lemma.py              # z test and randomized binomial test (NHANES), all 2,048 tests for n = 10,
                                         # monotone likelihood ratio, no two-sided UMP test, horse kicks, Cauchy; 30 seeds
                                         # 7,100,000 + s on the NHANES populations (system Python, about 5 seconds)
    likelihood-ratio-wald-and-score-tests.py  # the three statistics and intervals for a proportion, exact coverage and
                                         # sizes, log-odds scale, exact null distributions up to n = 20,000, Poisson,
                                         # 2 x 2 table, uniform model; no simulation (system Python, about 40 seconds)

## Likelihood and Estimation unit: likelihood, maximum likelihood, sufficiency

System Python (pandas for the NHANES and NCHS loaders in ../applied-statistics, SciPy).

    ledata.py                            # shared module, not run: hypertension_sample() (10 of 40 young adults, the sample of
                                         # confidence-intervals-for-a-proportion), iowa_weekly(), horse_kicks(), sleep(),
                                         # cranfield_counts(term) (from ../cranfield/data/twopois_eliteness.json), china_tokens();
                                         # binom_loglik, poisson_loglik, normal_loglik, negbin_loglik(mu, k, x) and its profile score;
                                         # Page(slug).show(value, places) formats a value and .done() asserts the page shows it
    likelihood-function.py               # likelihood-function: binomial, Poisson and normal likelihoods, likelihood intervals,
                                         # areas on three scales, profile likelihood, expected log-likelihood (30 seeds) (seconds)
    maximum-likelihood-estimation.py     # maximum-likelihood-estimation: closed forms, invariance, unbounded mixture likelihood,
                                         # Neyman-Scott pairs, negative binomial by Newton (Iowa deaths, Cranfield terms),
                                         # sampling distributions of the two estimates of k (30 seeds x 1,000, three settings)
                                         # (about 1.5 to 4 min)
    sufficient-statistics.py             # sufficient-statistics: conditional distributions given the statistic (exact),
                                         # Rao-Blackwell on the horse kicks (exact variances; 30 seeds x 20,000), completeness
                                         # on small n, bigram counts (under a minute)

Figures: `tools/figures/likelihood-function.py`, `maximum-likelihood-estimation.py`, `sufficient-statistics.py` read the
JSON these scripts write to `data/`.

## Likelihood and Estimation unit: information, asymptotics, EM

Either Python (NumPy only); with pandas the first script also asserts its data constants against the loaders in
../applied-statistics.

    pagecheck.py                         # shared module, not run: Page(slug).show(label, value, places) rounds half up
                                         # exactly (a float as the decimal of its shortest repr), prints, and .done()
                                         # asserts the article contains every value shown, as a whole number (12 is not found in 20.12 or 1,312); near='phrase' and
                                         # section='Heading' tie a short or repeated value to its place on the page;
                                         # a missing article is an error unless Page(slug, allow_missing=True)
    fisher-information-and-the-cramer-rao-bound.py  # score identities for the 40 adults in exact fractions, information of
                                         # seven families by quadrature, reparametrization, bounds for the hypertension,
                                         # Iowa cancer and horse-kick data, the uniform counterexample, divergence against its
                                         # quadratic, Cauchy median (30 seeds 5,150,000 + s, 20,000 samples) (about 5 seconds)
    asymptotics_core.py                  # shared module, not run: Cauchy samples (seeds 8,310,000 + 1,000 x size index + s),
                                         # log-likelihood, score, observed information, the root reached from the median,
                                         # all real roots of the likelihood equation for a small sample
    asymptotics-of-the-mle.py            # Wald intervals (proportion, log odds, Poisson), overdispersed Iowa deaths, the
                                         # Cauchy experiment (n = 5, 20, 80, 320; 30 seeds x 2,000 samples), root counts at
                                         # n = 5 (60,000 polynomials of degree 9), worked problems (about 7 to 10 minutes)
    build_cranfield_term_counts.py       # writes data/cranfield-term-counts.json, the full count histograms of flutter,
                                         # shock, heat and boundari (needs the repository .venv: ir_datasets, NLTK)
    em_core.py                           # shared module, not run: the 2-Poisson mixture on a count histogram: load(term),
                                         # loglik, resp, em_map, Q, H, run, score, hessian, complete_information
    em-algorithm.py                      # the decomposition l = Q - H by iteration, fixed points, rate of convergence
                                         # (I - J_com^-1 J_obs against the EM map), standard errors, the single-Poisson and
                                         # zero-inflated points, 30 random starts (seeds 7,420,000 + s), two coins and
                                         # censored lifetimes in exact fractions (about 15 seconds)

Figures: `tools/figures/fisher-information-and-the-cramer-rao-bound.py`, `asymptotics-of-the-mle.py` and `em-algorithm.py`
import `asymptotics_core.py` and `em_core.py`.

## Probability Theory unit: inequalities, generating functions, laws of large numbers

System Python (pandas for the NHANES loader in ../applied-statistics). Each writes a small JSON file to `data/`
for its figure script in `tools/figures/`.

    probability-inequalities.py          # NHANES blood pressures as a finite population: Markov, Chebyshev, one-sided,
                                         # fourth-moment and Chernoff bounds against the true tail; extremal
                                         # distributions; Jensen (means, E[s] for n = 2); Cauchy-Schwarz (age and
                                         # pressure); a binomial tail in exact fractions; no simulation (about 30 s)
    moment-generating-and-characteristic-functions.py  # cumulants of the blood pressures and of sums of two draws;
                                         # every entry of the two tables against sums and integrals; the remainder
                                         # lemma; Heyde's densities; five worked problems; no simulation (about 45 s)
    laws-of-large-numbers.py             # running means of blood pressures, a Pareto population and the Cauchy: misses
                                         # at n and after n (30 seeds 7,000,000 + 1000 j + s, 1,000 sequences of 10,000
                                         # draws each); Chebyshev, truncation and fourth-moment bounds (about 3 min)

## Probability Theory unit: the central limit theorem, the delta method, normal sampling theory

System Python (pandas for the NHANES loaders in ../applied-statistics, SciPy). Each script reads its
page in `app/content/library/` and asserts that every checked number appears there.

    proof-of-the-central-limit-theorem.py  # Student's t with 3 degrees of freedom: characteristic function, remainder
                                         # bound, exact distribution of the standardized mean by Fourier inversion;
                                         # one check simulation (30 seeds 11,000,000 + s); the blood pressures'
                                         # characteristic function and the proof's bound; worked problems (about 1 min)
    delta-method.py                      # exact binomial distributions of ln p-hat, p-hat(1 - p-hat) and the log
                                         # relative risk; multinomial log odds ratio (30 seeds 12,000,000 + s); the
                                         # sample variance of blood pressures and two intervals for it (30 seeds
                                         # 13,000,000 + s); arcsine and square-root transformations (about 30 s)
    normal-sampling-theory.py            # projections and Cochran's theorem on the worked sample of one-way-anova;
                                         # F density, moments, beta form; noncentral chi-squared and F by the Poisson
                                         # mixture against scipy and a simulation (30 seeds 15,000,000 + s); the
                                         # correlation of mean and variance (30 seeds 14,000,000 + 1000 j + s);
                                         # writes data/normal-sampling-theory.json for its figure (about 1.5 min)

## Probability Theory unit: distribution functions, expectation, conditional expectation

All three need the system Python (pandas for the NHANES files, through ../applied-statistics/statdata.py)
and check their pages with pagecheck.py.

    random-variables-and-distribution-functions.py   # distribution and quantile functions of the NHANES pressures (exact),
                                         # the CRP detection limit, the probability integral transform, inversion
                                         # sampling on 30 seeds, worked problems; writes data/<slug>.json for the
                                         # figure (about 5 seconds)
    expectation-variance-and-covariance.py   # moments of age and pressure, the best line, the covariance matrix of the
                                         # three readings, bounds for indicator correlations, Cauchy and detection-limit
                                         # examples, sample covariance and correlation on 30 seeds (about 1 minute)
    conditional-expectation.py           # pressure given age: total expectation, variance and covariance, the three
                                         # predictors, the tower property; within and between persons; binomial and
                                         # Poisson mixtures; random sums and thin conditioning events on 30 seeds;
                                         # writes data/<slug>.json for the figure (about 1 to 2 minutes)
    ptcheck.py                           # shared by the three scripts above, not run: page checks stricter than
                                         # pagecheck.py (whose rounding it reuses): show() matches a number as a whole
                                         # token, ctx() an exact snippet built from computed values, words() a count
                                         # the page spells out; a missing article file is an error

## Information Theory unit: coding and perplexity, differential entropy, maximum entropy

    perplexity-and-source-coding.py      # Kraft, McMillan and Huffman checked exhaustively on small cases; Shannon and
                                         # Huffman codes for the vowels and the 65 characters; block codes; Kraft sums and
                                         # cross-entropies of the gamma, delta, variable byte and Rice codes on the Reuters
                                         # gaps (../indexing loaders, NLTK); character n-gram perplexities (context 0 to 6);
                                         # BPE token models; zlib and bz2. Needs the repository .venv (tokenizers 0.23.3);
                                         # writes data/<slug>.json for the figure (about 1 to 3 min)
    differential-entropy.py              # closed forms against integrals; NHANES pressures binned at six widths; the limit
                                         # of binned entropy (normal, exponential, uniform); divergence between normals and
                                         # its binned versions; gaps to the Gaussian; mutual information of two readings;
                                         # the Gaussian channel. System Python (pandas through ../applied-statistics);
                                         # writes data/<slug>.json for the figure (about 1 min)
    maximum-entropy-distributions.py     # the theorem on 200 seeded competitors (seeds 0..199); gaps of "oil" and pooled
                                         # gaps against the geometric; Poisson against geometric; densities with equal
                                         # constraints; softmax temperatures on the characters after T; the wheat/grain
                                         # table; a die with mean 4.5. Either Python (standard library, NLTK);
                                         # writes data/<slug>.json for the figures (about 1 to 2 min)

Figures: `tools/figures/perplexity-and-source-coding.py`, `differential-entropy.py` (also loads the pressures) and
`maximum-entropy-distributions.py` read the JSON these scripts write to `data/`.

## Linear Models unit: data, correlation, geometry, Gauss-Markov

System Python (pandas for the NHANES files through ../applied-statistics/descdata.py). Each checks its page
with pagecheck.py.

    lmdata.py                            # shared module, not run: nhanes_lm() (the 5,176 NHANES 2017-2018 adults with
                                         # systolic pressure, age, sex and BMI; BMX_J pinned in descdata.py), small_sample()
                                         # (12 adults, default_rng(20261118)), design(df, cols) (X with intercept)
    correlation-coefficients.py          # Pearson, Spearman, Kendall on the twelve and the population; arcsine formulas;
                                         # t test; permutation and Kendall null variances by enumeration; Fisher's exact
                                         # density of r integrated (moments of z, coverage); limiting variance of r; coverage
                                         # of the z interval (30 seeds 21,100,000 + 1000 k + s, 10,000 samples) (about 15 s to 1.5 min)
    least-squares-geometry.py            # fits in exact rational arithmetic; hat matrix, leverages, sums of squares; nested
                                         # models; Frisch-Waugh-Lovell; reparametrization and the rank-deficient design;
                                         # normal equations against QR for a quartic in age; no simulation (about 5 to 30 s)
    gauss-markov-theorem.py              # exact variance ratios of linear unbiased slopes; equicorrelated and AR errors;
                                         # experiment on 50 ages (seed 23,999,999): group means, least absolute deviations
                                         # and weighted least squares against least squares under four error laws
                                         # (30 seeds 23,000,000 + 1000 k + s, 2,000 data sets each) (about 1 min)

## Linear Models unit: distribution theory and tests (normal-linear-model, general-linear-hypothesis, unbalanced designs)

    normal-linear-model.py               # the 50-adult running sample (lmdata.nhanes_lm(), default_rng(1)): coefficients,
                                         # t tests and intervals, mean and prediction intervals, overall F, Scheffe
                                         # multipliers; coverage experiment (30 seeds, 2,000 samples of 50) against the
                                         # population coefficients, with a normal control; worked problems (12-adult sample,
                                         # diabetes model through ../data-science/dsdata.py). System Python (about 25 s)
    general-linear-hypothesis.py         # restricted least squares and the F test for C beta = d on the running sample;
                                         # likelihood ratio; one-way ANOVA and pooled t of the course pages as cases; power
                                         # by noncentral F and an experiment (30 seeds x 2,000). System Python (about 20 s);
                                         # writes data/general-linear-hypothesis.json for tools/figures/general-linear-hypothesis.py
    unbalanced-designs-and-types-of-sums-of-squares.py
                                         # Scheffe's rat genotype data (MASS `genotype` from Rdatasets, SHA-256 pinned, cached
                                         # in the system temp folder): Type I, II, III and interaction sums of squares checked
                                         # against Venables (2000); the hypotheses as projections; proportional counts; power
                                         # of Types II and III (30 seeds x 2,000); SAS's 2 x 2; NHANES balanced and unbalanced
                                         # samples. System Python (about 10 s)

## Linear Models unit: diagnostics and shrinkage (regression-diagnostics, ridge-and-lasso-regression)

    regression-diagnostics.py            # the twelve adults of lmdata.small_sample() in exact rational arithmetic: leverages,
                                         # studentized residuals, Cook's distances, every deletion identity checked against
                                         # explicit refits; the 5,176 adults; Bonferroni outlier test under normal and
                                         # resampled-residual errors (30 seeds 16,000,000 + s, 200 datasets each); masking;
                                         # writes data/regression-diagnostics.json. System Python (pandas via lmdata; ~1 min)
    ridge-and-lasso-regression.py        # diabetes data (../data-science/dsdata.py): eigenvalues and VIFs, ridge path, exact
                                         # ridge leave-one-out (checked against 442 refits), GCV, Hoerl-Kennard MSE (exact, and
                                         # 30 seeds 17,000,000 + s), lasso by coordinate descent checked at every LARS knot,
                                         # 10-fold CV, held-out prediction (30 seeds 18,000,000 + s; 50 and 221 training
                                         # patients), lasso degrees of freedom (30 seeds 19,000,000 + s); writes
                                         # data/ridge-and-lasso-regression.json. Either Python with scikit-learn (~2 min)

Figures: `tools/figures/regression-diagnostics.py` and `tools/figures/ridge-and-lasso-regression.py` read the JSON.

## Categorical Data Analysis unit: goodness of fit, independence, trend

System Python (pandas for the NHANES loaders in ../applied-statistics, NumPy, SciPy). Each script checks its
article with `pagecheck.py`; pass `--draft` to print without checking.

    cdadata.py                           # shared module, not run: health_age() (5,242 NHANES adults, self-rated health
                                         # x age group, via descdata), risk() (5,107 adults: diabetes, smoking, age group,
                                         # BMI category, via probdata), crosstab, sample_rows(N, n, seed), pearson, g2,
                                         # Pearson and adjusted residuals, compositions(n, k) for exact enumeration,
                                         # multinomial_logpmf, median_iqr(counts, reps) as exact Fractions
    chi-square-goodness-of-fit.py        # 200 older adults (seed 51003) against all adults' shares; exact sizes by
                                         # enumeration (n = 10, 20, 40); null and power simulations (30 seeds 5,100,000 + s,
                                         # 5,200,000 + s, 5,250,000 + s; 10,000 each); horse kicks with grouped and raw
                                         # estimates; estimated-parameter sizes, Poisson and normal (30 seeds 5,300,000 + s,
                                         # 5,400,000 + s); worked problems (about 1.5 min)
    chi-square-test-of-independence.py   # 300 adults (seed 52001), health x age group: X2, G2 = 2nI, residuals, the
                                         # projection identity of the proof, permutation test (30 seeds 5,500,000 + s),
                                         # exact cell variance, sizes under independence at 300 and 40 (5,600,000 + s,
                                         # 5,650,000 + s); smoking x diabetes (seed 52101); small table (seed 52201,
                                         # permutations 5,700,000 + s) (about 1 min)
    cochran-armitage-trend-test.py       # 150 adults (seed 53002), diabetes x BMI category: trend statistic, partition,
                                         # correlation forms, logistic/probit/cloglog score statistics, exact conditional
                                         # distribution; power and size from the population (30 seeds 5,800,000 + s and
                                         # 5,850,000 + s, 2,000 samples); diabetes x age group (seed 53201) (about 1.5 min)

## Categorical Data Analysis unit: paired tables, strata and agreement

System Python (pandas for the NHANES loaders in ../applied-statistics, SciPy).

    mcnemars-test.py                     # first vs third systolic reading (4,782 adults) at 130 mm Hg and in four bands:
                                         # McNemar asymptotic / corrected / exact / mid-p, Fagerland et al. (2013) Table 6
                                         # reproduced, exact null rejection rates and power, sample size, paired vs unpaired
                                         # (30 seeds 18,000,000 + s, samples of 1,000), symmetry test, worked problems
                                         # (sample of 300, seed 18,100,000) (10 to 60 s)
    mantel-haenszel-test.py              # Breslow and Day (1980) Table 4.3 reproduced; noncentral hypergeometric, conditional
                                         # score, unbiased estimating function (exact); smoking and obesity x diabetes by age
                                         # group, sex x single year of age; MH, conditional and unconditional ML, logit,
                                         # RBG and estimating-function variances, Breslow-Day / Woolf / trend tests; matched
                                         # pairs (30 seeds 19,000,000 + s) (about 10 s)
    measures-of-agreement.py             # four-band table of the readings: kappa, kappa max, linear and quadratic weights,
                                         # concordance-correlation identity (exact), delta-method SE vs bootstrap (30 seeds
                                         # 20,000,000 + s); prevalence and bias indices, Shankar and Bangdiwala (2014)
                                         # scenarios; Warrens's center cell; the search judges' 150 grades from
                                         # ../../search/eval/qrels.tsv (grades only) (about 30 s)

## Resampling Methods unit: permutation tests, jackknife, dependent data

    permutation-tests.py                 # Darwin's 15 maize differences (all 32,768 sign patterns), Student's sleep data
                                         # (sign flips, inverted interval), level of b/B, the course's Welch sample (30 seeds
                                         # x 99,999 relabelings), all 210 splits of a 4 + 6 subsample, Fisher's exact test,
                                         # Type I error of four tests on NHANES age groups with equal means (3 designs x 30
                                         # seeds x 1,000 samples x 499 relabelings) (system Python, about 5 to 7 min)
    jackknife.py                         # the twelve adults of lmdata.py: plug-in variance, correlation (leave-one-out
                                         # table, influence values, bootstrap 30 seeds), regression jackknife = HC3, the
                                         # Efron-Stein identity in exact arithmetic and on NHANES (30 seeds x 20,000), the
                                         # median (30 seeds x 10,000 at n = 20, 100, 1,000) (system Python, about 20 s)
    bootstrap-for-dependent-data.py      # Iowa weekly deaths (ledata.iowa_weekly, first 312 weeks): exact circular block
                                         # bootstrap SEs, also after removing a trend and/or annual harmonics, moving /
                                         # non-overlapping / stationary bootstraps (30 seeds x 2,000); exact E[n Var*];
                                         # AR(1) phi = 0.6 coverage (30 seeds x 2,000 series); NHANES three readings per
                                         # adult: three clustered bootstraps, coverage for G = 200 and 10 (system Python,
                                         # about 45 s)

## Statistics of Model Evaluation unit: pairwise ratings and comparisons across tasks (writer D)

    pairdata.py                          # shared module, not run: MT-bench human and GPT-4 judge pairwise votes
                                         # (lmsys/mt_bench_human_judgments, CC BY 4.0, revision f7d2896...), fetched as JSON
                                         # rows into <system temp>/mt-bench-judgments/, SHA-256 pinned; votes(split)
    rating-models-from-pairwise-comparisons.py  # Bradley-Terry by Zermelo/MM and Newton, SEs, question cluster bootstrap
                                         # (30 seeds x 1,000), coverage (30 x 1,000), ties (half wins, Davidson), fit, Elo over
                                         # 30 orders, GPT-4 judge, MMLU-derived pairs (needs evaldata); system Python, about 3 min;
                                         # writes data/rating-models-from-pairwise-comparisons.json
    comparing-systems-across-tasks.py    # Friedman (tie-corrected), Iman-Davenport, Nemenyi, Wilcoxon + Holm, pool dependence,
                                         # exact and simulated sizes, Benavoli et al.'s Example 2, twelve Cranfield runs; either
                                         # Python, about 30 s; reads data/cranfield-twelve-runs-ap.json (per-query AP of
                                         # ../cranfield/evalruns.py, built with the .venv if missing); writes
                                         # data/comparing-systems-across-tasks.json
    Figures: tools/figures/rating-models-from-pairwise-comparisons.py and tools/figures/comparing-systems-across-tasks.py.

## Statistics of Model Evaluation unit: standard errors, clusters, paired comparisons (writer A)

Either Python (NumPy, SciPy). The first load of evaldata takes about 2 minutes; later runs read its cache.

    evaldata.py                          # shared module: HELM per-question results from the public bucket crfm-helm-public,
                                         # pinned by GCS generation + SHA-256 in data/evaldata-manifest.json; cache
                                         # <system temp>/helm-evaldata. mmlu(): 28 models x 14,042 MMLU questions, 57 subjects
                                         # as clusters; classic(): 8 models x 3 draws of in-context examples x 514 questions,
                                         # with max_prob confidences. `python evaldata.py --pin` re-pins (adds models)
    moeval.py                            # shared module, not run: Check(slug) page checks, se_mean, cr_var, Wald / Wilson /
                                         # Clopper-Pearson intervals, exact binomial coverage, exact median and quartiles
    standard-errors-for-benchmark-scores.py  # SEs of HELM MMLU scores, finite pool, Cranfield AP bound, variance components
                                         # from Classic's three draws, exact coverage tables, t-interval coverage on Cranfield
                                         # AP (30 seeds 20,261,118 + s x 10,000) (about 5 s)
    clustered-standard-errors.py         # naive / stratified / cluster-robust SEs for 28 models, design effects, coverage when
                                         # subjects are sampled, unequal and balanced (30 seeds x 2,000 each) (about 2 s);
                                         # writes data/clustered-standard-errors.json
    paired-comparisons-of-models.py      # paired tables and SEs for four pairs and all 378, clustered differences, paired
                                         # bootstrap (10,000, seed 20,261,118), paired vs unpaired error rates (30 seeds x 2,000
                                         # at n = 200, 1,000, 5,000), Classic draws, Cranfield BM25 vs TF-IDF (about 1 min)

## Resampling Methods unit: the plug-in principle and bootstrap intervals

System Python (pandas for the NHANES loaders in ../applied-statistics, SciPy).

    rsdata.py                            # shared module, not run: crp_population() (HSCRP_J, 5,146 adults, hash pinned as in
                                         # ../applied-statistics/central-limit-theorem.py), running_sample(30, seed 20261118),
                                         # hba1c_auc_data() (115 cases, 1,860 non-cases), auc(), delong_se()
    plug-in-principle.py                 # CRP population and running sample; Glivenko-Cantelli distances (30 seeds 1,000 + s)
                                         # against the DKW band; bootstrap vs true law of the root and the studentized mean
                                         # (truth from 200,000 samples, B = 10,000, n = 10 to 400); SEs of mean, median, log mean;
                                         # the bootstrap maximum; worked problems (exact enumeration) (about 40 s)
    bootstrap-confidence-intervals.py    # t, percentile, basic, studentized, BC and BCa intervals on the running sample (checked
                                         # against scipy.stats.bootstrap); BCa exactness under its model by simulation; coverage
                                         # on CRP, n = 10 to 400, 30 runs x 2,000 samples x B = 2,000 (seeds 10,000 n + run;
                                         # about 36 min, writes data/bootstrap-confidence-intervals.json; --reuse reads it);
                                         # HbA1c AUC intervals (30 seeds); worked problems
    Figure: tools/figures/bootstrap-confidence-intervals.py (excess misses against n, log-log; reads the JSON above).

## Statistics of Model Evaluation unit: power, calibration, rare events

    mmlu_small_model.py                  # shared module and one-off run (.venv: PyTorch, transformers): Qwen/Qwen2.5-0.5B at
                                         # revision 060db649..., zero-shot on a seeded sample of 4,000 MMLU test questions
                                         # (original archive, SHA-256 pinned); saves exact log-probabilities of " A".." D",
                                         # " E" and "not a valid letter" to data/mmlu-qwen2.5-0.5b.npz; load() reads it with
                                         # NumPy under either Python (run: about 30 min on 4 threads)
    power-analysis-for-evaluations.py    # Opus vs GPT-4 (0613) on HELM MMLU (evaldata.mmlu()): sample size, MDE, McNemar's
                                         # formula, simulated power (30 seeds 31,000,000 + s x 2,000), Type S / exaggeration,
                                         # 378 pairs, subject clusters (30 seeds 32,000,000 + s), HELM Classic example orders, pilots
                                         # (30 seeds 33,000,000 + s) (system Python, about 2 min)
    calibration-and-proper-scoring-rules.py  # HELM Classic confidences (evaldata.classic()): ECE with three binnings, exact
                                         # ECE of a calibrated forecaster, Monte Carlo calibration tests (9,999 sims, seed
                                         # 41,000,000), ECE bias over n (30 seeds 42,000,000 + s), Brier decomposition,
                                         # debiased squared error; Qwen temperature scaling (split seed 43,000,000)
                                         # (system Python, about 1 min)
    estimating-rare-event-rates.py       # exact binomial / Poisson / uniform-prior bounds, demonstration plans, repeated-
                                         # sampling trap (exact); Qwen P(" E"): counting (30 seeds 51,000,000 + s),
                                         # probability averaging (52,000,000 + s), Gumbel-tail forecasts (53,000,000 + s)
                                         # (system Python, about 2 min)
    Figures: tools/figures/power-analysis-for-evaluations.py, calibration-and-proper-scoring-rules.py and
    estimating-rare-event-rates.py read the JSON these scripts write to data/.

## Generalized Linear Models unit: exponential families, link functions, IRLS (system Python)

    glmdata.py                           # shared module, not run: adults() (the 5,107 NHANES adults of
                                         # ../applied-statistics/probdata.nhanes_risk(), 777 with diabetes), grouped()
                                         # (age band x obesity, six binomial rows), families (V, V'), links (g, inverse,
                                         # first and second derivatives of the inverse), loglik(), pieces() (score,
                                         # expected and observed information) and fit(X, y, family, link, w, offset,
                                         # method='scoring'|'newton', halving=True) with the iteration history
    exponential-families.py              # Bernoulli diabetes indicator; b', b'' of six dispersion families against
                                         # direct moments; gamma fit to body mass index by Newton in the natural
                                         # parameters; Bregman divergence; worked problems (about 5 to 50 s)
    link-functions.py                    # five binomial links on the six groups and four on all adults; effects by
                                         # age band on three scales; the two-group model; the identity link's boundary
                                         # maximum with its gradient check; writes data/link-functions.json (5 to 35 s)
    iteratively-reweighted-least-squares.py  # IRLS table from zero; WLS = scoring = Newton for the logit; iteration
                                         # counts, contraction factor rho and two standard errors for five links; step
                                         # halving examples; all adults against BFGS; the Challenger first step in
                                         # exact arithmetic; writes data/iteratively-reweighted-least-squares.json
                                         # (15 to 20 s)
    Figures: tools/figures/link-functions.py and tools/figures/iteratively-reweighted-least-squares.py read the
    JSON these scripts write to data/.

## Multiple Testing unit: false discovery rate and closed testing

System Python (NumPy, SciPy, pandas through ../applied-statistics/statdata.py; NLTK for Reuters).

    false-discovery-rate.py              # Benjamini-Hochberg's fifteen p-values and the course's six NHANES pairs (BH,
                                         # BY, Holm, Hochberg, adjusted p-values); the two-hypothesis construction at
                                         # 1.5 alpha (exact and simulated); m = 100 z tests with known truth, independent
                                         # and equicorrelated (30 seeds x 2,000); eight NHANES groups from two age bands,
                                         # 28 Welch tests (30 seeds x 1,000); one-sided Fisher tests of the 18,135
                                         # Reuters training terms against grain, filtering by document frequency, 6,000
                                         # label permutations, recurrence in the test stories; writes
                                         # data/false-discovery-rate.json (about 2 min)
    closed-testing.py                    # closures by brute force against the shortcut (Holm, Simes closure, Hochberg,
                                         # fixed sequence) on 2,400 random vectors; S(k) for k <= 8 and Shaffer's
                                         # divisors; the course's four age groups (Holm, Shaffer, partition closure,
                                         # fixed sequence); six NHANES age groups of 15 (seed 1) with the Goeman-Solari
                                         # bound; FWER and power from NHANES (30 seeds x 1,000); three groups under
                                         # Fisher's LSD; writes data/closed-testing.json (about 25 s)
    Figure: tools/figures/false-discovery-rate.py reads data/false-discovery-rate.json.

## Generalized Linear Models unit: deviance, Poisson regression, overdispersion (writer B)

System Python (NumPy, SciPy, pandas through ../applied-statistics loaders). Shared helpers in glmcount.py (IRLS for
binomial, Poisson and negative binomial families with offsets and prior weights; the joint negative binomial fit;
score statistics; a linear-programming test for separation; Firth's penalized logistic fit).

    deviance-and-inference-for-glms.py   # NHANES diabetes on age group and obesity (probdata.nhanes_risk): analysis of
                                         # deviance grouped and 0/1, residuals and leverages, Wald/LR/score and the
                                         # Mantel-Haenszel relation, profile interval, 0/1 deviance from fitted values
                                         # (1,000 simulated response sets), separation shares (n = 50..800, 30 seeds x
                                         # 1,000 samples), one separated sample with Firth's fit, sizes of the three
                                         # tests (n = 200, 500; 30 seeds x 1,000) (about 4 min)
    poisson-regression.py                # CDC WONDER deaths by age (ratedata.us_deaths_by_age): 2007 vs 2013 by the
                                         # multiplicative model, alternating equations, Mantel-Haenszel, weights,
                                         # conditional likelihood; trends 1999-2019 and 2020 against them; the four
                                         # states' SMRs as MLEs (Census Vintage 2021 populations) (a few seconds)
    overdispersion-and-quasi-likelihood.py  # NCHS weekly deaths (distdata.weekly_deaths): Iowa's seasonal Poisson,
                                         # quasi-Poisson, sandwich and negative binomial fits; F test of harmonics;
                                         # dispersion in all 53 areas; coverage simulation (30 seeds x 200 series, two
                                         # scenarios); writes data/overdispersion-and-quasi-likelihood.json (about
                                         # 6 min; --nosim skips the simulation)
    Figure: tools/figures/overdispersion-and-quasi-likelihood.py reads that JSON.

## Multiple Testing unit: q-values and selective inference

    q-values.py                          # Reuters grain: two-sided Fisher tests of the 878 terms with all expected
                                         # counts >= 5 (needs NLTK; NLTK_DATA_DIR, default <system temp>/nltk_data);
                                         # Storey's pi_0-hat, estimated FDR, q-values, BH, adaptive procedure, length-
                                         # stratified Mantel-Haenszel; 30 label permutations (chi-square vs Fisher tails);
                                         # two-groups model exact and simulated (30 seeds x 200 sets, independent and
                                         # equicorrelated); writes data/q-values.json (about 3 min, system Python)
    selective-inference.py               # expected maxima and the sqrt(2 ln K) bound; file drawer and significance
                                         # filter (truncated-normal intervals, coverage over 30 seeds); the winner of
                                         # six HELM MMLU models on 200-question benchmarks (evaldata.mmlu(); naive,
                                         # Bonferroni, split and selective intervals, polyhedral lemma with a half-step
                                         # continuity correction; 30 seeds x 1,000); best of three prompt orderings
                                         # (evaldata.classic()); 60 forking paths on NHANES with random labels (30 seeds
                                         # x 1,000 studies); writes data/selective-inference.json (about 1 to 2 min)
    Figures: tools/figures/q-values.py and tools/figures/selective-inference.py read those JSON files.

## Generalized Linear Models unit: multinomial and softmax regression

    multinomial-and-softmax-regression.py  # NHANES self-rated health (HUQ010) on age, sex and BMI by Newton's method
                                         # (reference class excellent), LR and Wald tests, score equations, Hessian
                                         # eigenvalues vs Bohning's bound; the bigram table (no MLE: 2,845 unseen pairs);
                                         # seeded checks of Theorems 1-9 (seed 20261118); worked problems, Gumbel-max
                                         # sampling (seeds 1-30); reads data/multinomial-and-softmax-regression-gpt.json;
                                         # writes data/multinomial-and-softmax-regression.json for the figure
                                         # (system Python, 2 to 20 s)
    softmax_gpt.py                       # repository environment (PyTorch, CPU, 4 threads): trains 30 small character
                                         # GPTs (C = 64, 3 blocks, 4 heads, context 32, Adam 1e-3, 2,500 steps; seeds
                                         # 1-30) on Tiny Shakespeare and studies each LM head as a softmax regression
                                         # (autograd gradient, free direction, LayerNorm null vector, Hessian spectrum,
                                         # score equations on the whole split, penalized Newton refits); weights cached
                                         # in <system temp>/softmax-gpt, never committed; `collect` writes
                                         # data/multinomial-and-softmax-regression-gpt.json (median 3 min per seed, up to 14 min under load;
                                         # 30 seeds in two streams of 4 threads took about 75 min)
    Figure: tools/figures/multinomial-and-softmax-regression.py reads data/multinomial-and-softmax-regression.json.

## Bayesian Inference unit: Bayes factors, hierarchical models and shrinkage

    bayes-factors.py                     # NHANES hypertension by sex (40-59, 60+): exact beta-binomial Bayes factors;
                                         # 10 of 40 young adults: sequential predictions, point null, Beta(k p0, k(1-p0))
                                         # priors; Lindley's paradox (normal formula, n = 16,818) and CDC WONDER deaths
                                         # 45-54, 2010 vs 2011 (exact conditional-binomial Bayes factors by quadrature);
                                         # Laplace and BIC errors in a seeded simulation (seeds 1-30, five sizes);
                                         # Jeffreys priors and the prior-ratio correction (system Python, about 3 s)
    hierarchical-models-and-shrinkage.py # NCHS weekly cancer deaths by state 2014-2019 (distdata) with Census Vintage 2019
                                         # populations (data-science/dsdata.census_2019): gamma-Poisson empirical Bayes,
                                         # windows of 1, 4, 13, 52 weeks (seeds 1-30); NHANES hypertension in 36 cells,
                                         # samples of 400 and 1,000 (seeds 1-30); James-Stein exact risks (Poisson mixture
                                         # and quadrature) and simulation (seeds 1-30 x 2,000), empirical Bayes risk
                                         # (seeds 1,001-1,030); writes data/hierarchical-models-and-shrinkage.json
                                         # (system Python, about 3 to 4 min)
    Figure: tools/figures/hierarchical-models-and-shrinkage.py reads that JSON.

## Bayesian Inference unit: Markov chain Monte Carlo and variational inference

    mcmc_vi_core.py                      # shared module, not run: sbp_sample() (the 25 NHANES adults of conjugate-priors,
                                         # default_rng(1)), normal_gamma_posterior(), gibbs_normal_gamma(); logistic_data()
                                         # (glmdata.adults(): diabetes on age and obesity), log_post(), map_and_laplace(),
                                         # rwm_batch() (random-walk Metropolis for many chains at once), grid_moments()
                                         # (posterior by quadrature on 49^3 points); split_rhat() and ess() as Gelman et al.
                                         # (2013) eqs. 11.3, 11.4 and 11.8
    markov-chain-monte-carlo.py          # three-state Metropolis-Hastings and a systematic scan in exact fractions; Gibbs
                                         # on the normal-gamma posterior vs exact (seeds 1-30); ESS check on a correlated
                                         # pair (seeds 1-30); logistic regression: mode, Laplace, grid; random-walk Metropolis
                                         # at eight scales and three isotropic proposals (seeds 1-30, 4 chains each); warm-up
                                         # and R-hat from distant starts (seeds 1001-1030); writes
                                         # data/markov-chain-monte-carlo.json (system Python, about 17 min)
    variational-inference.py             # coordinate ascent on the normal-gamma model, closed-form fixed point and exact
                                         # divergence (checked by quadrature); Gibbs comparison (seeds 1-30); mean-field
                                         # approximation of the logistic Laplace posterior; two-mode target in both
                                         # directions; worked problems (system Python, about 45 s)
    Figures: tools/figures/markov-chain-monte-carlo.py (reads the JSON) and tools/figures/variational-inference.py.

## Bayesian Inference unit: conjugate priors, credible intervals, choosing a prior

    conjugate-priors.py                  # hypertension 10 of 40 (ledata.hypertension_sample) under three beta priors;
                                         # beta-binomial predictive; Iowa weekly cancer deaths 2014 (distdata) with a
                                         # Gamma(50, 0.4) prior, negative binomial predictive against the 2015 weeks; NHANES
                                         # systolic pressure, sample of 25 (default_rng(1)), normal-normal; Student's sleep data,
                                         # flat and normal-inverse-gamma priors (marginal t checked by quadrature); Dirichlet
                                         # moments and Polya predictive for the China class; a grid posterior; worked problems
                                         # (system Python, about 2 s)
    credible-intervals.py                # Jeffreys interval (equal-tailed, modified, HPD) against the four course intervals
                                         # (applied-statistics/proportions.py) by exact coverage at p = 389/1,696 for n = 10-200
                                         # and over 2,000 values of p at n = 40; prior-averaged coverage by quadrature and by
                                         # simulation (seeds 1-30 x 100,000); sampling 40 of 1,696 without replacement (seeds
                                         # 0-29 x 10,000); worked problems; writes data/credible-intervals.json (system Python,
                                         # about 6 min, mostly the HPD limits)
    choosing-priors.py                   # posteriors for 0 and 10 of 40 under uniform, Jeffreys and logit-Cauchy priors
                                         # (adaptive quadrature, checked with mpmath); coverage of the joint-Jeffreys normal
                                         # interval; Cranfield (cranfield/cranexp.py): unseen mass under uniform priors, the
                                         # Dirichlet strength mu by marginal likelihood, leave-one-out and held-out halves
                                         # (seeds 1-30), per-token log-likelihoods, MAP of Dirichlet query likelihood; writes
                                         # data/choosing-priors.json (.venv or any Python with ir_datasets, NLTK, SciPy and
                                         # mpmath; about 90 s)
    Figures: tools/figures/conjugate-priors.py (no data), credible-intervals.py and choosing-priors.py (read the JSONs).

## Multivariate Statistics unit: the multivariate normal distribution, covariance matrices and quadratic forms

    mvdata.py                            # shared loader (system Python, through ../applied-statistics/descdata.py):
                                         # bp_pairs() (5,232 adults with systolic and diastolic pressure), four_measures()
                                         # (5,161 with both pressures, height and weight), three_readings() (4,730 x 3
                                         # systolic readings), pop_moments(), mahalanobis_sq()
    multivariate-normal-distribution.py  # moments of the pressures; skewness of twelve projections; shares inside the
                                         # normal ellipses; diastolic given systolic: line, conditional SD, ten-mm Hg bands
                                         # against 30 samples from the fitted normal (seeds 1-30); partial correlation given
                                         # age; the degenerate triple with pulse pressure; the uncorrelated dependent pairs;
                                         # worked problems; writes data/multivariate-normal-distribution.json (system Python,
                                         # about 10 s)
    covariance-matrices-and-quadratic-forms.py
                                         # sample covariance, correlation and eigen-decompositions of the four measures;
                                         # Mahalanobis distances against chi-squared(4) quantiles, raw and with logs of
                                         # systolic pressure and weight, with 30 normal samples of 5,161 (seeds 1-30);
                                         # samples of ten from the adults and from the normal (seeds 1-30 x 10,000): mean and
                                         # variance of S entries, correlation of mean and variance of weight; two correlated
                                         # readings; worked problems incl. coverage of the chi-squared interval for the
                                         # variance of pulse pressure (seeds 1-30 x 10,000); writes
                                         # data/covariance-matrices-and-quadratic-forms.json (system Python, about 5 s)
    Figures: tools/figures/multivariate-normal-distribution.py and covariance-matrices-and-quadratic-forms.py (read the JSONs).

## Multivariate Statistics unit: Hotelling's T-squared test, linear discriminant analysis

    mvbdata.py                           # loader (system Python, through ../applied-statistics/descdata.py): adults(), the
                                         # 5,247 adults in the course scripts' order (so their seeded samples reproduce),
                                         # with sex, age, mean systolic and diastolic pressure and six BMX_J body measures
    hotellings-t-squared.py              # the 25 older adults of hypothesis-tests-for-a-mean with diastolic added: T^2, F,
                                         # t tests, Bonferroni, likelihood ratio from determinants, invariance checks, the
                                         # largest t on a grid, simultaneous intervals; the course's 20 men and 20 women;
                                         # normal simulation of T^2 against Bonferroni t tests in seven scenarios and NHANES
                                         # group comparisons (30 seeds x 2,000 samples each); worked problems; writes
                                         # data/hotellings-t-squared.json (system Python, about 30 s)
    linear-discriminant-analysis.py      # sex from height and weight (5,176 adults) and from six body measures (4,919):
                                         # population LDA/QDA rules and the normal-theory error; 20 men and 20 women (seed
                                         # 1): plug-in rule, Fisher's criterion, QDA, nearest centroid, least squares on a
                                         # class code; ten-fold cross-validation of LDA, QDA, logistic regression and
                                         # Gaussian naive Bayes (30 seeds); learning curves (30 seeds x 20 training sets) with
                                         # a linear-programming separability check; worked problems; writes
                                         # data/linear-discriminant-analysis.json (system Python with scikit-learn, about 1 min)
    Figures: tools/figures/hotellings-t-squared.py and linear-discriminant-analysis.py (read the JSONs).

## Multivariate Statistics unit: Gaussian mixture models, the singular value decomposition

    gaussian-mixture-models.py           # NHANES height and weight (5,176 adults, descdata.nhanes_describe()) with sex as the
                                         # known truth: the sexes' own normals; EM with K = 2 from seeds 1-30 (log-likelihood
                                         # asserted never to fall), agreement with sex and adjusted Rand index, label order;
                                         # affine equivariance on standardized data; k-means from the same starts, raw and
                                         # standardized; the fit on ln weight; BIC and sensitivity to the start for K = 1-6
                                         # (seeds 1-30 each); the collapsing component against the bound; the small-variance
                                         # limit against its bound; a Gibbs sampler's label switching on 40 heights (seeds
                                         # 1-30) and the exact posterior on a grid; worked problems (system Python, about
                                         # 13 min, mostly the BIC loop; --fast for K <= 2 without the page check)
    svd_cranfield.py                     # the Cranfield term-document matrix of topics/cranfield_lsi.py (cranfield/cranexp.py):
                                         # SVD, ||C - C_k||_F^2 asserted equal to the discarded squared singular values,
                                         # spectral errors, centering and interlacing, Weyl perturbation (seeds 1-30),
                                         # randomized range finder with and without a power iteration (seeds 1-30); writes
                                         # data/svd-in-statistics-cranfield.json (.venv or any Python with ir_datasets and
                                         # NLTK; about 4 min)
    svd-in-statistics.py                 # seven BMX_J body measurements of 4,913 NHANES adults: PCA by the SVD, the trace
                                         # maximum against random planes (seeds 1-30), centered against uncentered fits and
                                         # interlacing, bootstrap angles of the directions (seeds 1-30); weight regressed on
                                         # six measurements plus height in inches: rank, pseudo-inverse, Penrose equations,
                                         # ridge path; the Cranfield numbers from the JSON; worked problems (system Python,
                                         # about 2 s; run svd_cranfield.py first)

## Prediction Error and Model Choice unit: optimism, degrees of freedom, Akaike's criterion

    optimism-and-degrees-of-freedom.py   # NHANES systolic pressure by age (lmdata.nhanes_lm(), 5,176 adults, 63 age strata):
                                         # polynomial fits of degree 0-6 to 50 adults, 4,000 response vectors drawn from the
                                         # age strata per seed (seeds 23,000,001-23,000,030): simulated optimism against
                                         # (2/n) sum h_ii sigma_i^2 and 2 p sigmabar^2/n, Cp bias; one sample's err and Cp;
                                         # ridge Cp on the diabetes data (dsdata.diabetes()) against LOO and GCV, covariance
                                         # df at the Cp choice (seeds 24,000,001-24,000,030); soft and hard thresholding df,
                                         # exact and simulated (seeds 25,000,001-25,000,030); df of the best of m noise inputs
                                         # (seeds 26,000,001-26,000,030); worked problems; also checks the topic page
                                         # prediction-error-and-model-choice (system Python, about 5 s)
    akaike-information-criterion.py      # the population line of pressure on age as the truth: exact bias of -2 lhat for
                                         # degrees 0-6 at n = 25 against 2k and 2kn/(n-k-1), normal responses (seeds
                                         # 27,000,001-27,000,030) and real age-stratum responses (28,000,001-28,000,030);
                                         # kurtosis and Takeuchi's variance penalty; AIC/AICc overfitting at n = 25, 100,
                                         # 400, 1,600 (30 seeds x 1,000 data sets, 29,000,000 + 10,000 n + s), exact F
                                         # probabilities, chi-square random-walk limit (2,000,000 draws, seed 30,000,000);
                                         # selection bias of the chosen model's AIC; the running sample of 25 (seed
                                         # 27,000,001); diabetes best subsets AIC/AICc; worked problems incl. Iowa weekly
                                         # deaths (ledata.iowa_weekly()) (system Python, about 40 s)

## Prediction Error and Model Choice unit: the Bayesian information criterion, what cross-validation estimates

    bayesian-information-criterion.py    # Laplace's method on the binomial (x = 0.3 n, uniform prior) against the exact beta
                                         # function and the 1/n coefficient; AIC, BIC and leave-one-out for degrees 0-8 on the
                                         # 5,176 adults of lmdata.nhanes_lm() (Legendre basis in t = (age - 49)/31); exact
                                         # central/noncentral F probabilities of over- and underfitting for AIC and BIC; the
                                         # chi-square random-walk limit of AIC (seeds 1-30 x 200,000 walks); simulation with the
                                         # population quadratic as the truth (degrees 0-8, n = 100 to 102,400, seeds 1-30 x 200
                                         # data sets) and with the population's age means as the truth (degrees 0-10, n = 100 to
                                         # 25,600, seeds 1,001-1,030 x 200), loss ratios; worked problems (system Python, about
                                         # 4 min)
    cross-validation-theory.py           # leave-one-out shortcut against explicit refits for least squares, ridge, a penalized
                                         # B-spline and Nadaraya-Watson on 200 NHANES adults (seed 20261119), and its failure for
                                         # 10-nearest neighbours on the diabetes data (sklearn load_diabetes); degrees 0-8 on the
                                         # 5,176 adults: PRESS/n, GCV, ten-fold CV over fold seeds 1-30, the Golub-Heath-Wahba
                                         # bound; the diabetes design with normal errors (seeds 101-130 x 1,000): correlation of
                                         # CV with Err_T; NHANES cubics, n = 100 (seeds 2,001-2,030 x 400 training sets): K-fold
                                         # means against the learning curve, correlations, naive standard errors, coverage,
                                         # covariance components a1, a2, a3; worked problems in exact arithmetic (system Python
                                         # with scikit-learn, about 1 min)
    Figures: tools/figures/bayesian-information-criterion.py and cross-validation-theory.py read
    data/bayesian-information-criterion.json and data/cross-validation-theory.json, written by the two scripts.

## Study Design, Sampling and Causal Inference unit: confounding and causal diagrams, propensity scores (writer B)

    confounding-and-causal-diagrams.py   # former vs never smokers and diabetes (probdata.nhanes_risk(), 4,200 adults): crude,
                                         # g-formula with three standard populations, Mantel-Haenszel, age-sex and
                                         # age-sex-BMI standardization; d-separation by the moralized ancestral graph and
                                         # every backdoor set of Pearl's (1995) Fig. 2; Berkson's noisy-or odds ratio (exact)
                                         # and selection on a sum of normals (exact, and seeds 26,000,000 + 0..29); M-bias
                                         # and mediator coefficients in linear models (exact, and seeds 27,000,000 and
                                         # 28,000,000 + 0..29); worked problems (system Python, about 5 s); writes
                                         # data/confounding-and-causal-diagrams.json and -berkson.npz for the figures
    propensity-scores.py                 # the same 4,200 adults with DEMO_J race, education and income: cells of the full
                                         # cross-classification, logistic score (18 terms), overlap, balance, crude /
                                         # regression / Hajek IPW / AIPW / quintile subclasses / 1-NN matching / ATT weights,
                                         # bootstrap (500, seed 31,000,000), E-values; simulations with known truth (seeds
                                         # 30,000,000 + 0..29, 2,000 units, each working model right or wrong) and poor
                                         # overlap with trimming (seeds 32,000,000 + 0..29); exact checks and worked problems
                                         # (system Python, about 10 s); writes data/propensity-scores-nhanes.npz and -sim.npz
    Figures: tools/figures/confounding-and-causal-diagrams.py and propensity-scores.py (system Python).

## Study Design, Sampling and Causal Inference unit: potential outcomes, randomized experiments, blocking and factorial designs (writer A)

    build_cranfield_science_table.py     # writes data/cranfield-science-table.json: AP of the 225 Cranfield queries under the
                                         # eight BM25 configurations (stemming x length normalization b = 0.75/0 x stop list)
                                         # plus TF-IDF AP, relevant documents and query terms (needs ir_datasets and NLTK:
                                         # .venv or rag-venv; about 15 s). The other three scripts read only the JSON.
    causaldata.py                        # shared module, not run: science() and stemming() (Y(1) = stemmed '111',
                                         # Y(0) = unstemmed '011'), Neyman's exact variance, complete-randomization draws,
                                         # difference in means and Neyman's variance estimator for many assignments at once
    potential-outcomes.py                # the science table; the running experiment (seed 2026, 113 stemmed); exact V and
                                         # E[V-hat], the bound; 30 seeds (41,000,000 + s) x 20,000 assignments for bias,
                                         # variance and coverage; the superpopulation (42,000,000 + s); regression adjustment
                                         # on TF-IDF AP, fixed slopes exact, Lin and pooled OLS simulated (43,000,000 + ...);
                                         # worked problems exact (NumPy, about 1 min)
    randomized-experiments.py            # balance of covariates and potential outcomes (51,000,000 + s); FRT on the running
                                         # experiment and its power (52,000,000; 53,000,000 + s); the weak null: Theorem 3
                                         # exact, FRT levels with the difference in means and studentized (54,000,000 + ...);
                                         # test inversion (55,000,000; 56,000,000 + s); Bernoulli vs complete randomization
                                         # exact; worked problems (NumPy, about 8 min)
    factorial-and-block-designs.py       # first 224 queries: blocks of 28 by TF-IDF AP, relevant documents, query terms,
                                         # a dealt ("perverse") blocking, random partitions (61,000,000 + s); blocked and
                                         # paired simulations (62,000,000 + s; 63,000,000 + s); the 2 x 2 x 2 factorial,
                                         # exact variances and simulation, one factor at a time (64,000,000 + s); worked
                                         # problems exact incl. all 2,520 assignments of a 2 x 2 design (NumPy, about 15 s)
    Figures: tools/figures/factorial-and-block-designs.py (reads the science table) and
    tools/figures/randomized-experiments.py (reads data/randomized-experiments.json, written by
    randomized-experiments.py), system Python.

## Study Design, Sampling and Causal Inference unit: survey sampling designs and survey weights (writer C)

    survey-sampling-designs.py           # the 5,182 adults of ../data-science/psdata.population() as a finite population
                                         # (no weights): simple random sampling, n = 300 (seeds 0-29 x 2,000 samples);
                                         # stratified by age group, proportional and Neyman allocation (1,000 + s); one-stage
                                         # cluster sampling of 30 equal clusters of 118 (kept with default_rng(20261119)),
                                         # n = 5 (2,000 + s); two-stage, 6 of the 30 pseudo-PSUs x 50 adults, unbiased and
                                         # ratio estimators and the with-replacement variance estimator (3,000 + s); exact
                                         # design effects for m = 1..118; intraclass correlations of the pseudo-PSUs and the
                                         # cost model; worked problems in exact arithmetic (system Python, about 35 s)
    survey-weights.py                    # an exact four-unit design (Horvitz-Thompson, Sen-Yates-Grundy, Hajek); NHANES
                                         # weighted vs unweighted with WTMEC2YR and the masked variance units (Taylor and
                                         # jackknife SEs, design effects, Kish factors) for hypertension, systolic pressure,
                                         # BMI, obesity, diabetes, smoking, the former/never-smoker relative risk and three
                                         # regressions of pressure on age (OLS/WLS contrast by jackknife); a pseudo-population
                                         # of 116,969 (each adult copied round(w/2,000) times): stratified and Poisson samples
                                         # of about 1,000 (seeds 0-29 x 2,000; regressions 500 per seed) (system Python,
                                         # about 1.5 min)

## Stochastic Processes and Time Series unit: the Poisson process, random walks and martingales (writer B)

    build_usgs_earthquakes.py            # writes data/usgs-m6-1975-2024.csv from the USGS ComCat query (magnitude 6 and
                                         # over, 1975-2024; 6,992 earthquakes of 7,054 events; id, time, magnitude,
                                         # location; raw and derived SHA-256 in the docstring) (standard library)
    poisson-processes.py                 # exact checks of the theorems; the earthquake catalog: yearly and 30.44-day
                                         # dispersion, gaps under a day with a conditional Monte Carlo p-value (uniform
                                         # times given the count, 61,000,000 + s x 2,000; cluster starts 66,000,000 + s),
                                         # Kolmogorov-Smirnov uniformity and where it departs most, magnitudes shuffled over
                                         # the magnitude-6 times (67,000,000 + s x 200), the power of the yearly test,
                                         # clusters within 30 days and 100 km as a compound
                                         # Poisson count; simulated counts and thinning (62,000,000 + s; 63,000,000 + s),
                                         # the covering gap (64,000,000 + s); change-rate estimation from yes-or-no visits,
                                         # Fisher information, best visit interval, bias and coverage (65,000,000 + s and
                                         # 65,000,100 + s, 20,000 pages each) (NumPy and SciPy, about 20 s)
    random-walks-and-martingales.py      # gambler's ruin exact, against the absorbing-chain equations and simulated
                                         # (71,000,000 + s); the fair walk from 1 stopped at 0 by exact path counts; peeking
                                         # at an A/B test (click rate 0.40, z test every 100 pairs up to 20,000; 72,000,000
                                         # + s null, 72,100,000 + s alternative 0.42, 2,000 experiments each) against beta-
                                         # mixture test martingales on discordant pairs (h = 1 and 292, threshold 20); Wald's
                                         # SPRT on discordant pairs (73,000,000 + s); the normal-mixture boundary (NumPy and
                                         # SciPy, about 30 s)
    Figure: tools/figures/poisson-processes.py (reads data/usgs-m6-1975-2024.csv), system Python.

## Stochastic Processes and Time Series unit: autocorrelation and stationarity, ARMA models (writer C)

    tstools.py                           # shared: iowa() (NCHS weekly deaths, 313 weeks, via distdata), harmonic_design()
                                         # (trend + 3 annual harmonics, P = 365.25/7), acvf/acf, Box-Pierce and Ljung-Box,
                                         # ARMA psi weights and autocovariances, Durbin-Levinson, RegArma (regression with
                                         # ARMA errors: exact Gaussian likelihood, beta and sigma^2 profiled, forecasts with
                                         # GLS coefficient variance, one-step predictions)
    autocorrelation-and-stationarity.py  # Iowa ACFs (raw, cycle removed, trend and cycle removed, first and lag-52
                                         # differences; all causes and cancer), Ljung-Box at 10 and 62 lags, divisor n vs
                                         # n - h eigenvalues; t-test level under a Gaussian AR(1) (limit, approximation,
                                         # simulation, n = 52 and 312, seeds 1-30 x 2,000); exact bias of the sample
                                         # autocovariance (101-130); i.i.d. normal/exponential noise ACF and portmanteau
                                         # sizes (201-230); W_t W_{t-1} white noise (401-430); Bartlett's formula, AR(1) and
                                         # MA(1) at n = 1,000 (301-330) (system Python, about 10 s)
    arma-models.py                       # exact ACF/PACF checks (MA(2), AR(2), MA(1)), sample PACF of an AR(2) (501-530);
                                         # AR(1) estimators Yule-Walker / least squares / Gaussian ML, phi = 0.5, 0.9, 0.98,
                                         # n = 52, 261 (seeds 1-30 x 1,000); plug-in forecast-interval coverage (101-130);
                                         # Iowa 2014-2018 regression with ARMA(p <= 3, q <= 2) errors, AICc, Ljung-Box on
                                         # innovations, 2019 forecasts (52 weeks ahead and one step ahead) vs independent
                                         # errors and the seasonal naive method; fits without the root margin (system Python, about 6 min)
    Figures: tools/figures/autocorrelation-and-stationarity.py, tools/figures/arma-models.py (system Python).

## Stochastic Processes and Time Series unit: Markov chains, hidden Markov models (writer A)

    build_site_link_graph.py             # freezes the site's link graph at a commit (default cce51f7): the [[links]] of the
                                         # 825 wiki and library pages, collected as app/wiki.py collects them; writes
                                         # data/site-link-graph.json (needs git; standard library; under 1 s)
    markov-chains.py                     # Land of Oz in exact fractions (P^2, pi, return and first-passage times, contraction
                                         # coefficient, exact d(n)); the site's link graph as a chain: classes, the closed
                                         # class of three pages, fundamental matrix (expected clicks until caught), the largest
                                         # class's second eigenvalue and the algebra cluster, PageRank and d(n) vs 0.85^n, the
                                         # undirected walk and the spectral bound; the surfer simulated for 100,000 clicks,
                                         # seeds 9,000,001-9,000,030; worked problems (system Python, about 10 s)
    hidden-markov-models.py              # exact forward/backward/Viterbi example; Iowa weekly all-cause deaths 2014-2019:
                                         # Poisson, negative binomial, Poisson HMMs with 2 and 3 states by Baum-Welch from 20
                                         # random starts each, AIC/BIC, underflow, decoding against the calendar, implied vs
                                         # sample autocorrelation; simulations from the fitted model (seeds 13,000,001-
                                         # 13,000,030) and with close means (14,000,001-14,000,030), 10 Baum-Welch starts
                                         # each (system Python, about 4 min)

## Survival Analysis unit: Kaplan-Meier estimator, log-rank test (writer B)

    survtools.py                         # NumPy module for the unit: risk_table, km (Greenwood's sum), nelson_aalen (two
                                         # variances), km_ci (plain/log/log-log), km_at, median_bc (Brookmeyer-Crowley),
                                         # logrank (weights 1, n_j, pooled KM S(t-), ('fh', rho, gamma); strata)
    survcovars.py                        # NHANES 1999-2000 DIQ.xpt and SMQ.xpt (hash-pinned) joined to survdata's cohort:
                                         # nhanes_1999_risk(), and nhanes_1999_cohort() = the unit's cohort (ages 20-84,
                                         # diabetes 1 vs 2, smoking known: 4,114 adults, 1,240 deaths) (system Python, pandas)
    kaplan-meier-estimator.py            # 6-MP trial (Freireich et al. 1963) in exact fractions: KM, Greenwood, Nelson-Aalen,
                                         # three intervals, median and Brookmeyer-Crowley interval; NPMLE checks; NHANES
                                         # 2017-2018 (naive vs KM) and the 1999-2000 cohort by diabetes; interval coverage
                                         # (seeds 81,000,000-81,000,029 x 2,000) and informative censoring (82,000,000-
                                         # 82,000,029 x 2,000); worked problems (system Python, about 10 s)
    log-rank-test.py                     # 6-MP table by table, weighted tests, Gehan's pairwise identity, Cox score/Breslow
                                         # information at 0 (coxcore); exact enumeration of the martingale property; NHANES
                                         # diabetes and smoking, crude and age-stratified; level and power under five
                                         # scenarios (seeds 83,000,000-83,000,029 x 1,000); trials sized by Schoenfeld's and
                                         # Freedman's formulas (from 84,000,000; 5D per arm from 84,200,000); writes
                                         # data/log-rank-test.json (system Python, about 20 s)
    Figures: tools/figures/kaplan-meier-estimator.py, tools/figures/log-rank-test.py (system Python).

## Survival Analysis unit: life tables, censoring and survival functions (writer A)

    survdata.py                          # shared data of the unit (system Python, pandas): NCHS public-use Linked Mortality
                                         # Files, 2019 release (hash-pinned .dat files for NHANES 1999-2000 and 2017-2018,
                                         # layout from NCHS's R read-in program); nhanes_2017_survival() = the 5,247 course
                                         # adults joined by SEQN (5,219 eligible, 116 deaths, months 0-37);
                                         # nhanes_1999_survival() = NHANES 1999-2000 adults with a systolic reading (DEMO.xpt,
                                         # BPX.xpt hash-pinned; 4,802 eligible, 1,397 deaths, months to 249);
                                         # us_deaths_single_2019() = CDC WONDER D76 deaths of 2019 by single year of age
                                         # (parsed table hash-pinned); nchs_life_table_2019() = Table 1 of NVSR 70(19) from
                                         # NCHS's xlsx (hash-pinned, read with the standard library)
    life-tables.py                       # rate-to-probability conversions and their gap; the 2019 U.S. complete table from
                                         # WONDER (births-based q0, open 85+) against NCHS Table 1, and the decomposition of
                                         # the e0 gap; the population NCHS rates imply at 85+; abridged tables under three
                                         # conversions, 2019 vs 2020, a hypothetical cohort; Chiang's variance with and without
                                         # the open interval; a population of 50,000 simulated (seeds 20,261,119-20,261,148 x
                                         # 2,000 tables); worked problems; writes data/life-tables.json (system Python, about
                                         # 25 s)
    censoring-and-survival-functions.py  # NHANES 2017-2018: naive proportions, bounds, product-limit, exponential rate;
                                         # NHANES 1999-2000 complete to month 225, censored artificially (independent and
                                         # age-dependent schemes, seeds 20,261,120-20,261,149); Tsiatis's example; worked
                                         # problems; writes data/censoring-and-survival-functions.json (system Python, a few
                                         # seconds)
    Figures: tools/figures/life-tables.py, tools/figures/censoring-and-survival-functions.py (system Python).

## Survival Analysis unit: the Cox proportional hazards model, parametric survival models (writer C)

    coxcore.py                           # NumPy-only fitter for the unit: Cox partial likelihood with Breslow, Efron and
                                         # exact discrete ties (elementary symmetric polynomials by the Gail-Lubin-Rubinstein
                                         # recursion), delayed entry, Breslow baseline, Schoenfeld residuals, score test of
                                         # beta(t) = beta + theta g(t) (matches R survival 3.8.3 cox.zph); Kaplan-Meier;
                                         # exponential and Weibull (profile in the shape) maximum likelihood
    cox-proportional-hazards-model.py    # validation on Therneau's test data 1 (closed forms) and the SAS PHREG rat example;
                                         # NHANES 1999-2000 cohort (survcovars.nhanes_1999_cohort(), 4,114 adults, 1,240
                                         # deaths): three tie methods (R coefficients asserted), hazard ratios, score = log-rank
                                         # (diabetes), Breslow baseline and 10-year survival, PH score tests and log-minus-log
                                         # gaps, age as the time scale (RIDAGEEX, delayed entry); non-collapsibility: exact
                                         # marginal hazard ratio, limit of the estimate by quadrature, simulation (seeds
                                         # 71,000,001-71,000,030, n = 2,000); worked problems; writes
                                         # data/cox-proportional-hazards-model.json (system Python, about 3 min)
    parametric-survival-models.py        # type II pivot (seeds 82,000,001-82,000,030); exponential rate and four intervals;
                                         # Weibull by the profile; exponential, Weibull, Gompertz, log-logistic, log-normal
                                         # regressions on time since examination and on age (delayed entry), AIC; Cox-Snell
                                         # residuals; Gompertz fit to the 2019 U.S. life table; piecewise exponential as
                                         # Poisson regression (yearly pieces; monthly pieces = Breslow Cox); simulations of
                                         # the median, Kaplan-Meier vs exponential/Weibull MLE, right and wrong models
                                         # (seeds 81,000,001-, 81,100,001-, 83,000,001-, 84,000,001-, 30 x 1,000 samples of
                                         # 200) and interval coverage for a rate (85,000,001-); worked problems; writes
                                         # data/parametric-survival-models.json (system Python, about 1 to 4 min)
    Figures: tools/figures/cox-proportional-hazards-model.py, tools/figures/parametric-survival-models.py (system Python).

## Statistical Learning Theory unit: empirical risk minimization, concentration inequalities (writer A)

    sltdata.py                           # shared loader for the unit: nhanes_a1c() = NHANES 2017-2018 adults 18+, not
                                         # pregnant, with HbA1c (GHB_J LBXGH) and DIQ010 in {1,2,3}; y = diagnosed diabetes
                                         # (5,210 adults, 806 diagnosed); grid_codes() (HbA1c in tenths), erm_threshold(),
                                         # errors_at() for threshold rules 1{HbA1c >= t}; files hash-checked via statdata
    empirical-risk-minimization.py       # population risks of all thresholds, eta by HbA1c value, Bayes classifier (427
                                         # errors) against the best threshold 6.7% (437); ERM over thresholds at m = 20 ...
                                         # 2,000, 30 seeds (default_rng([20261120, seed, m])) x 1,000 samples: training error,
                                         # risk, gap, estimation error, fixed-rule gap; memorizer on respondent numbers (exact
                                         # and simulated); logistic regression's threshold; worked problems; writes
                                         # data/empirical-risk-minimization.json (system Python, about 15 s once cached)
    concentration-inequalities.py        # for the 6.7% rule (p = 437/5210): Hoeffding's lemma check; 95% half-widths and
                                         # test-set sizes by Hoeffding, Bernstein, the Kullback-Leibler bound, the normal
                                         # approximation and the exact binomial; exact miss probabilities (binomial and
                                         # hypergeometric) and simulated misses, 30 seeds x 10,000 test sets
                                         # (default_rng([20261121, seed, n])); McDiarmid for the largest deviation over all
                                         # thresholds, m = 500, 30 seeds x 2,000 samples (default_rng([20261122, seed, 500]));
                                         # worked problems; writes data/concentration-inequalities.json (system Python, SciPy,
                                         # about 15 s once cached)
    Figures: tools/figures/empirical-risk-minimization.py, tools/figures/concentration-inequalities.py (system Python).

## Statistical Learning Theory unit: PAC learning, the VC dimension (writer B)

    pac-learning.py                      # the 201 grid thresholds on HbA1c (sltdata, 5,210 adults, D uniform): realizable
                                         # labels 1{x >= 6.5}, exact distribution of the smallest consistent threshold's risk
                                         # and 30 runs (seeds 116,000,001-116,000,030); agnostic deviations and ERM excess risk
                                         # on the diagnosed labels, 30 seeds x 9 sizes; discretization; Occam bound with the
                                         # Elias gamma code (prefix-freeness and Kraft sum checked); no-free-lunch theorem on
                                         # four points by exact enumeration; worked problems; writes data/pac-learning.json
                                         # (system Python, about 5 s once cached)
    vc-dimension.py                      # shattering of thresholds and intervals on the 94 HbA1c values (all pairs; seeded
                                         # sets from 117,300,000); restriction counts of samples against Sauer's bound (seeds
                                         # 117,000,001-117,000,030); Sauer-Shelah-Perles on 2,000 random classes over six points
                                         # (117,100,000); half-spaces and Radon partitions by linear programming (117,200,000);
                                         # sin(theta x) shattering 2..2^12 exactly; VC bound and finite-grid bound against the
                                         # largest deviation for thresholds and intervals, 30 seeds x 7 sizes; signed intervals
                                         # (117,400,000); worked problems; writes data/vc-dimension.json (system Python, SciPy,
                                         # about 1 min)
    Figures: tools/figures/pac-learning.py, tools/figures/vc-dimension.py (system Python).

## Statistical Learning Theory unit: Rademacher complexity, why classical bounds do not explain deep networks (writer C)

    rademacher-complexity.py             # sltdata (5,210 adults, D uniform, samples with replacement): exact complexities
                                         # of thresholds and intervals on small cases by enumeration; Monte Carlo empirical
                                         # Rademacher complexity (4,000 sign vectors), Massart bounds from the sample's
                                         # labelings and from Sauer, exact uniform gaps, ERM threshold and the bounds at
                                         # delta = 0.05, 30 seeds (16,001,001-16,001,030) x m in {50, 200, 1000}; the l2-ball
                                         # linear class on (1, z_HbA1c, z_age); the margin bound for a hinge fit in the ball
                                         # ||w|| <= 4; worked problems; writes data/rademacher-complexity.json (system Python,
                                         # about 7 s once cached)
    uniform-convergence.py               # exact risk of minimum-norm least squares in the Gaussian weak-features model
                                         # (D = 100, n = 40) against simulation, 30 seeds (16,002,001-) x 200 training sets;
                                         # random Fourier features on the scikit-learn digits, n = 300, 30 seeds (16,003,001-);
                                         # randomization test: one-hidden-layer MLP (512 units, 33,793 parameters) on 1,000
                                         # digits, true labels and coin flips, 30 seeds (16,004,001-); norms of min-norm
                                         # interpolators and the margin bound (16,004,501-); worked problems; writes
                                         # data/uniform-convergence.json (system Python with scikit-learn, about 6 min)
    Figures: tools/figures/rademacher-complexity.py, tools/figures/uniform-convergence.py (system Python).

## Statistics of Model Evaluation unit: language models as judges (wave 1, writer J)

    language-models-as-judges.py         # MT-bench GPT-4 verdicts vs 2,668 expert votes (pairdata.py): Table 5 agreement,
                                         # kappa, per-model Se/Sp and Rogan-Gladen, inconsistency vs expert split, length and
                                         # self-preference counts; this site's search: skim judge vs owner (qrels.tsv, grades
                                         # only), Rogan-Gladen with delta-method SE and two bootstraps (30 seeds x 2,000);
                                         # simulations (seeds 1-30): Rogan-Gladen coverage (4,000 evaluations each) and two-phase
                                         # review of a rare behavior (2,000 populations each); worked problems. Either Python
                                         # (NumPy), about 30 s; reads data/mt-bench-answer-lengths.tsv (word counts of the 960
                                         # MT-bench answers, no text; `--fetch` rebuilds it from the pinned revision, SHA-256
                                         # checked); writes data/language-models-as-judges.json

## Statistics of Model Evaluation unit: prediction-powered inference (wave 1, writer P)

    prediction-powered-inference.py      # the site's search: owner (mdb) vs skim judge grades on the 150 calibration pairs
                                         # (qrels.tsv, grades only) and their baseline ranks in the pool at commit 7f5ee41 (git);
                                         # exact moments, rectifier, PPI and PPI++ variances, optimal lambda (Fractions);
                                         # simulation from the 4 x 4 joint table and from a weakened judge, N = 1,199,
                                         # n = 10/25/50/100, 30 runs (seeds 20261123+k) x 2,000: classical, imputation, PPI,
                                         # PPI++ coverage and width; the 150 pairs as a finite pool (seeds 20261123+1000+k):
                                         # difference, regression and judge-grade-stratified estimators; binary labels; worked
                                         # problems (six-pair enumeration). Either Python (NumPy), about 1 min; writes nothing.

## Probability Theory unit: Monte Carlo integration and importance sampling (wave 1)

    monte-carlo-integration-and-importance-sampling.py  # P(mean of ten NHANES pressures >= 140 and >= 160), exact by
                                         # integer convolution; plain, antithetic, control variate, stratified (age) and
                                         # importance sampling (exponential tilt, defensive mixture, self-normalized) with
                                         # exact variances; 30 seeds per method from 131,000,000 (see docstring); 30
                                         # resampled populations; worked problems; writes data/<slug>.json (system Python,
                                         # about 1.5 min)
    Figure: tools/figures/monte-carlo-integration-and-importance-sampling.py (system Python).

## Wave 1 (writer E): pass@k and effect sizes

    monkeydata.py                        # shared module: Brown et al. (2024) "Monkey Business" samples, HF
                                         # ScalingIntelligence/monkey_business @ a9f8f73b (MIT): GSM8K Llama-3-8B/70B-Instruct
                                         # and MATH Llama-3-8B-Instruct, 10,000 samples per problem; raw files (1.4 GB, SHA-256
                                         # pinned) cached in <system temp>/monkey-business; reduced to per-problem counts in
                                         # data/gsm8k-monkey-counts.json (40 KB, committed). load() needs no download.
    pass-at-k.py                         # unbiased pass@k, exact checks in rationals; plug-in bias exactly and over 30 seeds
                                         # (41,000,000); variance, unbiased variance estimate and interval coverage (42,000,000);
                                         # majority votes drawn without replacement (43,000,000); exponentiated power law and
                                         # beta-binomial fit of MATH coverage; worked problems. Either Python (NumPy, SciPy),
                                         # 3 to 6 min; writes data/pass-at-k.json
    effect-sizes.py                      # NHANES SBP by sex (lmdata): d, g, noncentral-t interval, J(m) table, bias and
                                         # coverage (51,000,000); A, De Jong GA runs (evolution/dejong_ga.run, seeds 0-29),
                                         # DeLong intervals and their coverage (52,000,000); threshold conversions; r and
                                         # eta^2/epsilon^2 by age group (53,000,000); paired readings. System Python, about 30 s;
                                         # writes data/effect-sizes.json
    Figures: tools/figures/pass-at-k.py and tools/figures/effect-sizes.py (system Python); the Monte Carlo article's
    figure, tools/figures/monte-carlo-integration-and-importance-sampling.py, is listed in its section above.
    language-models-as-judges.py and prediction-powered-inference.py have no figures.
