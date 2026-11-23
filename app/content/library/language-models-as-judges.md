---
title: Language Models as Judges
summary: What a score measured by a language model judge estimates, and how to correct it. A judge is treated as a noisy instrument with a sensitivity and a specificity against a reference judge; the bias of a judged score is derived, its size bounded by the agreement rate, and comparisons between systems are shown to shrink by Youden's index when the judge errs alike on both and to reverse when it does not; the Rogan–Gladen correction is given its variance when the judge's error rates are themselves estimated, a judged label is shown to be worth the squared correlation of one reference label, and a two-phase review for rare behaviors is proved unbiased; position bias in pairwise judging is modeled, the swap-and-average rule proved never to reverse a preference, and the conservative swap rule proved to remove position bias from its decisive verdicts when the two calls are independent. Worked on GPT-4's verdicts against 2,668 expert votes on MT-bench, on this site's search judgments, and in seeded simulations; four worked problems extend the article to the allocation of calibration labels, a failure of transport, a two-phase review and the position-bias rows of the MT-bench paper.
tags: statistics, model evaluation, LLM-as-a-judge, LLM judges, graders, agreement, Cohen's kappa, sensitivity, specificity, Rogan-Gladen, misclassification, position bias, verbosity bias, self-preference, two-phase sampling, MT-bench, relevance judgments, proofs
topic: statistics-of-model-evaluation
---

On the 80 questions of MT-bench, expert judges and GPT-4 compared the answers of six chat models two at a time. Zheng et al. (2023) reported that GPT-4's verdicts agreed with the experts' about as often as the experts agreed with one another, and on the published votes the agreement can be recomputed: GPT-4 matched 0.846 of the expert votes on which both chose a winner. Yet by GPT-4's verdicts its own answers won 0.772 of the comparisons the experts voted on, and by the experts' votes they won 0.641. The same judge that agrees with people most of the time moved one model's score by thirteen points. When a model's verdicts stand in for people's, what does the reported number estimate, how far from the intended number can it be, and how can it be corrected?

A **language model judge** (also called a model grader or an LLM judge) is a language model asked to make the judgment an evaluation needs: which of two answers is better, what grade an answer deserves, whether a transcript shows a behavior, whether a page is relevant to a query. Zheng et al. (2023, Section 3.1) name three designs: *pairwise comparison*, in which the judge sees a question and two answers and picks one or declares a tie; *single answer grading*, in which it scores one answer on a scale; and *reference-guided grading*, in which it is also shown a reference solution. This article treats the judge as a measuring instrument whose readings are compared with those of a **reference judge**, usually a person or a panel. It is the home on this site for the statistics of model judges; the system-card notes, [[bloom-automated-behavioral-evaluations|Bloom]], [[petri-open-source-auditing-tool|Petri]], [[building-strong-safety-evaluations|Building Strong Safety Evaluations]], [[relevance-judgments|Relevance Judgments]], [[evaluating-retrieval-augmented-systems|Evaluating Retrieval-Augmented Systems]] and [[attribution-and-citation|Attribution and Citation]] use judges and can point here for what follows from their error.

First we set up the judge as an instrument with two error rates and show what those errors do to a score and to a comparison of two systems. Then we correct a score with the Rogan–Gladen formula, derive its variance when the error rates are estimated, apply it to this site's search judgments and to MT-bench, and check its intervals by simulation. Next come designs for rare behaviors, aggregation over many judgments, pairwise judging and its position bias, and the two biases that are differential by nature, verbosity and self-preference. The article assumes [[sensitivity-and-specificity|Sensitivity and Specificity]], the Rogan–Gladen estimate from [[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]], kappa from [[measures-of-agreement|Measures of Agreement: Cohen's Kappa]] and the several-variable delta method from [[delta-method|The Delta Method]]. Inference that combines many judged labels with a few reference labels is the subject of the next article, [[prediction-powered-inference|Prediction-Powered Inference]].

## The judge as an instrument

Here is the idea in one sentence: a judge is a diagnostic test applied to answers, and the language of diagnostic tests describes its errors exactly.

Each item $i$ of an evaluation (an answer, a transcript, a query–page pair) has a **reference label** $Y_i \in \{0, 1\}$, the verdict of the reference judge, and a **judged label** $f_i \in \{0, 1\}$, the verdict of the model judge. Items are drawn from a population, and the quantity the evaluation means to report is $\theta = P(Y = 1)$: the share of answers that are correct, of transcripts that show a behavior, of pages that are relevant. The judge reports instead $\theta_f = P(f = 1)$. Its two error rates are those of a screening test ([[sensitivity-and-specificity|Sensitivity and Specificity]]):

- **sensitivity** $\mathrm{Se} = P(f = 1 \mid Y = 1)$, the share of reference positives the judge also calls positive;
- **specificity** $\mathrm{Sp} = P(f = 0 \mid Y = 0)$, the share of reference negatives it also calls negative.

Their sum less one, $J = \mathrm{Se} + \mathrm{Sp} - 1$, is **Youden's index**. A judge that ignores the item and says yes with a fixed probability has $J = 0$; a perfect judge has $J = 1$. The **agreement rate** is $A = P(f = Y) = \theta\,\mathrm{Se} + (1 - \theta)\,\mathrm{Sp}$, and Cohen's $\kappa$ corrects it for the agreement two independent judges with the same margins would reach ([[measures-of-agreement|Measures of Agreement]] proves its properties and derives its standard error).

The reference label is a judgment too. On MT-bench it is one expert's vote; on this site's search it is the owner's grade. Nothing below treats it as the truth. Every statement is about the judge measured against that reference, and "bias" means a difference from what the reference judge would have reported.

**The two datasets.** The first is MT-bench (Zheng et al., 2023), as published on Hugging Face under CC BY 4.0: 2,668 votes by expert judges (the 687 votes by the paper's authors are left out, as in the paper's Table 5) and 2,400 pairwise verdicts by GPT-4, one for every pair of the six models on every question and turn. GPT-4 judged each pair in both orders, and a pair on which its verdict changed with the order is recorded as a tie, "tie (inconsistent)"; that happened for 380 of the 2,400, and GPT-4's ties number 600 in all. The second is this site's search evaluation. The pages pooled for 60 topical queries from the rankers named in the pool file's `ranks` column were graded 0 to 3 against a written guide, mostly by model judges (Claude Sonnet 5.5). On 150 query–page pairs the owner graded the same pairs with the ranks hidden, and those 150 are the calibration set. Counting grades 2 and 3 as relevant gives binary labels. Only grades are used here; no query appears on this page. The numbers are computed by `tools/experiments/statistics/language-models-as-judges.py`.

**Recomputing the published agreement.** Zheng et al. measure agreement on MT-bench in two setups: S1 counts every vote, with an inconsistent verdict as a tie, and S2 keeps only votes on which both judges chose a winner. Matching each expert vote to GPT-4's verdict on the same question, pair and turn gives, for the first turn, S1 agreement 0.660 over 1,343 votes and S2 agreement 0.846 over 859; for the second turn, 0.657 over 1,325 and 0.846 over 864. These are the 66% and 85% of the paper's Table 5, with the same vote counts. In the paper's Table 5 two experts agreed with each other at 63% and 81% on the first turn (S1 and S2) and 67% and 82% on the second. Pooling both turns into a three-way table (first model, second model, tie) gives agreement 0.659 against a chance agreement of 0.348, so $\kappa = 0.476$. Chance agreement, and so $\kappa$, depends on which model of each pair is called first: the value 0.476 is for alphabetical order, and it is also the orientation-free value obtained by counting every vote in both orientations; in the order of GPT-4's own file, which usually lists the stronger model second, chance agreement is 0.475 and $\kappa = 0.350$ on the same agreement 0.659; on the votes where both chose a winner, $\kappa = 0.692$. The experts called a tie in 0.215 of their votes and GPT-4 in 0.251 of the same items.

## What judge error does to a score

The judge's score is a mixture: true positives it recognizes plus true negatives it mistakes for positives. Here is the plan: write the judged rate by total probability, and read the bias off as a difference of two error masses.

**Theorem 1 (the judged score).** For any judge with sensitivity $\mathrm{Se}$ and specificity $\mathrm{Sp}$ on a population with reference rate $\theta$,

$$\theta_f = \theta\,\mathrm{Se} + (1 - \theta)(1 - \mathrm{Sp}) = J\theta + (1 - \mathrm{Sp}),$$

and the bias of the judged score is

$$B = \theta_f - \theta = (1 - \mathrm{Sp})(1 - \theta) - (1 - \mathrm{Se})\,\theta = \mathrm{FP} - \mathrm{FN},$$

where $\mathrm{FP} = P(f = 1, Y = 0)$ and $\mathrm{FN} = P(f = 0, Y = 1)$ are the probabilities of a false positive and a false negative. The mean $\bar f$ of $N$ judged labels drawn independently from the population has expectation $\theta_f$, not $\theta$, however large $N$ is.

*Proof.* By total probability over $Y$, $P(f = 1) = P(f = 1 \mid Y = 1)\,\theta + P(f = 1 \mid Y = 0)(1 - \theta) = \mathrm{Se}\,\theta + (1 - \mathrm{Sp})(1 - \theta)$. Collecting the terms in $\theta$ gives $\theta(\mathrm{Se} + \mathrm{Sp} - 1) + 1 - \mathrm{Sp}$. Subtracting $\theta$, the bias is $(1 - \mathrm{Sp})(1 - \theta) - \theta(1 - \mathrm{Se})$, and the two terms are $P(f = 1 \mid Y = 0)P(Y = 0) = \mathrm{FP}$ and $P(f = 0 \mid Y = 1)P(Y = 1) = \mathrm{FN}$. Each $f_i$ is a Bernoulli variable with mean $\theta_f$, so $E[\bar f] = \theta_f$. $\square$

The formula is the screening-test identity of [[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]], where $\theta_f$ is called the apparent prevalence. What is new for evaluation is what it implies about agreement and about comparisons.

**Proposition 1 (agreement bounds the bias, and nothing more).** A judge with agreement rate $A$ has $\lvert B\rvert \le 1 - A$. If $0 < \theta < 1$ and $1 - A \le \min(\theta, 1 - \theta)$, every bias between $-(1 - A)$ and $1 - A$ is attained by some judge with agreement exactly $A$.

*Proof.* Disagreement is a false positive or a false negative, so $1 - A = \mathrm{FP} + \mathrm{FN}$, while $B = \mathrm{FP} - \mathrm{FN}$ by Theorem 1. Both masses are nonnegative, so $\lvert \mathrm{FP} - \mathrm{FN}\rvert \le \mathrm{FP} + \mathrm{FN}$. For the second part, a judge's error masses can be any pair with $0 \le \mathrm{FP} \le 1 - \theta$ and $0 \le \mathrm{FN} \le \theta$: choose $\mathrm{Sp} = 1 - \mathrm{FP}/(1 - \theta)$ and $\mathrm{Se} = 1 - \mathrm{FN}/\theta$. Fix $\mathrm{FP} + \mathrm{FN} = 1 - A$ and let $\mathrm{FP}$ run from 0 to $1 - A$, with $\mathrm{FN} = 1 - A - \mathrm{FP}$. Under the condition $1 - A \le \min(\theta, 1 - \theta)$ both masses stay within their limits throughout, and $B = 2\,\mathrm{FP} - (1 - A)$ runs continuously from $-(1 - A)$ to $1 - A$. $\square$ (Without the condition the range is narrower on one side: a judge cannot have more false negatives than there are positives.)

Dorner, Nastl and Hardt (2025, Proposition 2) state the same fact: an agreement rate $r$ allows a bias of $1 - r$ in either direction. An agreement of 0.85 on a binary label therefore guarantees only that a score built from that label is within 15 points of the reference score. The agreement that counts is that of the label being scored. For the per-model labels of the next example (the model's answer preferred, or not), GPT-4's agreement rates with the experts are 0.692, 0.732, 0.721, 0.761, 0.858, 0.923 in the order of the table, so the bound on GPT-4's own score is 0.308 and on LLaMA-13B's 0.077. The 0.846 of the opening is a different agreement, on three-way verdicts restricted to decisive votes, and Proposition 1 does not apply to it directly.

**Example (one judge, biased in both directions).** For each of the six MT-bench models, take every expert vote on a comparison involving it, and let $Y = 1$ when the expert preferred that model's answer (a tie or a loss counts 0) and $f = 1$ when GPT-4 did. The expert's score $\hat\theta$ is the model's share of the votes it won; the judge's score $\bar f$ is GPT-4's share on the same items.

| Model | Expert votes | Experts' score | GPT-4's score | Bias | Se | Sp | $J$ |
|---|---|---|---|---|---|---|---|
| GPT-4 | 880 | 0.641 | 0.772 | 0.131 | 0.862 | 0.389 | 0.251 |
| Claude-v1 | 828 | 0.542 | 0.535 | −0.007 | 0.746 | 0.715 | 0.461 |
| GPT-3.5 | 1,002 | 0.520 | 0.468 | −0.052 | 0.681 | 0.763 | 0.444 |
| Vicuna-13B | 907 | 0.361 | 0.311 | −0.050 | 0.599 | 0.852 | 0.451 |
| Alpaca-13B | 833 | 0.193 | 0.136 | −0.058 | 0.484 | 0.948 | 0.432 |
| LLaMA-13B | 886 | 0.081 | 0.014 | −0.068 | 0.111 | 0.995 | 0.106 |

The judge raises the strongest model's score and lowers every other model's. Its error rates are not properties of the judge alone: specificity runs from 0.389 for GPT-4's answers to 0.995 for LLaMA-13B's, and sensitivity the other way. When the experts did not prefer GPT-4's answer, GPT-4 still preferred it 0.611 of the time. Some of that is a judge that calls fewer ties against a strong model, and some may be preference for its own answers; the section on self-preference returns to which.

**Example (a common misreading: high agreement means a small bias for every system).** The judge in the table agrees with the experts on 0.846 of decisive votes, and on between 0.692 and 0.923 of the per-model labels, yet its bias is +0.131 for one model and −0.068 for another. By Theorem 1 the bias depends on $\theta$ and on the error rates for that system's answers, and Proposition 1 shows that agreement constrains it only to within $1 - A$. A judge validated by its agreement rate on one set of systems has not been validated for the bias of any one score.

## Comparing systems through a judge

Most evaluations compare systems, and differences can survive a biased instrument. Here is the idea: if the judge errs on both systems at the same rates, the bias is the same linear map applied to both scores, so the order survives and only the scale shrinks.

**Theorem 2 (comparisons).** Let systems A and B have reference rates $\theta_A$ and $\theta_B$, and let the judge have error rates $(\mathrm{Se}_A, \mathrm{Sp}_A)$ on A's items and $(\mathrm{Se}_B, \mathrm{Sp}_B)$ on B's. Then

$$\theta_{f,A} - \theta_{f,B} = J_A\theta_A - J_B\theta_B + (\mathrm{Sp}_B - \mathrm{Sp}_A).$$

(a) If the error is **non-differential**, $\mathrm{Se}_A = \mathrm{Se}_B$ and $\mathrm{Sp}_A = \mathrm{Sp}_B$, the judged difference is $J(\theta_A - \theta_B)$: the judge preserves the order of every pair of systems when $J > 0$, reverses it when $J < 0$, and shrinks every difference by the factor $\lvert J\rvert \le 1$.

(b) If the error is **differential**, the judged difference can have either sign whatever the sign of $\theta_A - \theta_B$.

*Proof.* Apply Theorem 1 to each system and subtract: $(J_A\theta_A + 1 - \mathrm{Sp}_A) - (J_B\theta_B + 1 - \mathrm{Sp}_B)$. With equal error rates the constants cancel and the difference is $J(\theta_A - \theta_B)$; $\lvert J\rvert \le 1$ because $\mathrm{Se}$ and $\mathrm{Sp}$ lie in $[0, 1]$. For (b), take any $\theta_A$ and $\theta_B$. Error rates $(\mathrm{Se}_A, \mathrm{Sp}_A) = (0, 1)$ and $(\mathrm{Se}_B, \mathrm{Sp}_B) = (1, 0)$ give $\theta_{f,A} = 0$ and $\theta_{f,B} = 1$, a judged difference of $-1$; the reverse assignment gives $+1$. The example below shows a reversal with realistic rates. $\square$

**Example (a judge that reverses a comparison).** Let $\theta_A = 0.60$ and $\theta_B = 0.55$, and let the judge have $\mathrm{Se} = 0.85$ and $\mathrm{Sp} = 0.90$ on both, so $J = 0.75$. Then $\theta_{f,A} = 0.5500$ and $\theta_{f,B} = 0.5125$: the judged difference is 0.0375, three quarters of the true 0.05. Now let the judge pass more of B's failures, with specificity 0.80 on B's items only (because B writes in the judge's own style, say). Then $\theta_{f,B} = 0.55 \times 0.65 + 0.20 = 0.5575$, and the judged difference is −0.0075: B now looks better.

Part (a) is what justifies the practice, recorded in the site's note on [[claude-opus-5-5-system-card|the Claude Opus 5.5 system card]], of using judge scores, which that card calls "difficult to interpret in isolation", to compare models rather than read alone: the comparison is safer than the level, but only under non-differential error. The same distinction governs human assessors in [[relevance-judgments|Relevance Judgments]], whose simulated second assessor moved every score by about a third but barely reordered the systems when its disagreements were random, and promoted one run from seventh to first when they favored that run. A judge's position, verbosity and self-preference biases are all differential errors in the sense of Theorem 2: they make the error rates depend on which system produced the answer or how it wrote it.

## Correcting a score

If the error rates are known, Theorem 1 can be inverted. Solving $\theta_f = J\theta + 1 - \mathrm{Sp}$ for $\theta$ gives the estimator of Rogan and Gladen (1978), derived in [[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]]:

$$\hat\theta_{\mathrm{RG}} = \frac{\bar f + \mathrm{Sp} - 1}{\mathrm{Se} + \mathrm{Sp} - 1}.$$

That page shows the estimate can fall below 0 or above 1 and that it is only as good as the error rates put into it. Two questions remain for evaluation: how much a judged label is worth, and how wide the interval is when the error rates are themselves estimated from a small calibration set.

**Theorem 3 (known error rates).** Let $f_1, \ldots, f_N$ be judged labels of items drawn independently from the population, and let $\mathrm{Se}$ and $\mathrm{Sp}$ be known with $J \ne 0$. Then

(a) $\hat\theta_{\mathrm{RG}}$ is unbiased for $\theta$, with variance $\theta_f(1 - \theta_f)/(NJ^2)$;

(b) if $0 < \theta < 1$ and $0 < \theta_f < 1$, the squared correlation of one judged label with its reference label is $\rho^2 = J^2\theta(1 - \theta)/(\theta_f(1 - \theta_f)) \le 1$, and $\hat\theta_{\mathrm{RG}}$ from $N$ judged labels has the same variance as the mean of $N\rho^2$ reference labels.

*Proof.* (a) $\hat\theta_{\mathrm{RG}}$ is a linear function of $\bar f$, so $E[\hat\theta_{\mathrm{RG}}] = (\theta_f + \mathrm{Sp} - 1)/J = \theta$ by Theorem 1, and $\operatorname{Var}(\hat\theta_{\mathrm{RG}}) = \operatorname{Var}(\bar f)/J^2 = \theta_f(1 - \theta_f)/(NJ^2)$. (b) $E[fY] = P(f = 1, Y = 1) = \theta\,\mathrm{Se}$, so $\operatorname{Cov}(f, Y) = \theta\,\mathrm{Se} - \theta\theta_f = \theta(\mathrm{Se} - J\theta - 1 + \mathrm{Sp}) = J\theta(1 - \theta)$. Dividing its square by $\operatorname{Var}(f)\operatorname{Var}(Y) = \theta_f(1 - \theta_f)\,\theta(1 - \theta)$ gives $\rho^2$, which is at most 1 because it is a squared correlation. The mean of $n$ reference labels has variance $\theta(1 - \theta)/n$, which equals the variance in (a) when $n = NJ^2\theta(1 - \theta)/(\theta_f(1 - \theta_f)) = N\rho^2$. $\square$

So a judged label is worth $\rho^2$ of a reference label, even when its error rates are known exactly. With $\theta = 0.30$, $\mathrm{Se} = 0.83$ and $\mathrm{Sp} = 0.86$ (close to this site's skim judge, below), $\rho^2 = 0.441$, and 2.27 judged labels do the work of one reference label. Judged labels are cheap, so that can still be a good trade; what they cannot do is remove the bias without information about the error rates.

**Theorem 4 (estimated error rates).** Suppose $\mathrm{Se}$ and $\mathrm{Sp}$ are estimated on a calibration set, independent of the $N$ judged items, that holds $n_1$ reference positives and $n_0$ reference negatives: $\widehat{\mathrm{Se}}$ is the share of the $n_1$ that the judge called positive and $\widehat{\mathrm{Sp}}$ the share of the $n_0$ it called negative. Assume $J \ne 0$, and that the judge's error rates on the calibration items equal those on the population being scored (the transfer condition below). Then, as $N$, $n_1$ and $n_0$ grow in fixed proportion, $\hat\theta_{\mathrm{RG}} = (\bar f + \widehat{\mathrm{Sp}} - 1)/(\widehat{\mathrm{Se}} + \widehat{\mathrm{Sp}} - 1)$ is asymptotically normal, centered at $\theta$, with variance approximately

$$V = \frac{1}{J^2}\left[\frac{\theta_f(1 - \theta_f)}{N} + \theta^2\,\frac{\mathrm{Se}(1 - \mathrm{Se})}{n_1} + (1 - \theta)^2\,\frac{\mathrm{Sp}(1 - \mathrm{Sp})}{n_0}\right].$$

*Proof.* Conditional on $n_1$ and $n_0$, the three estimates $\bar f$, $\widehat{\mathrm{Se}}$ and $\widehat{\mathrm{Sp}}$ are independent means of Bernoulli variables, with variances $\theta_f(1 - \theta_f)/N$, $\mathrm{Se}(1 - \mathrm{Se})/n_1$ and $\mathrm{Sp}(1 - \mathrm{Sp})/n_0$, each approximately normal by the central limit theorem. The estimator is $g(\bar f, \widehat{\mathrm{Se}}, \widehat{\mathrm{Sp}})$ with $g(x, s, t) = (x + t - 1)/(s + t - 1)$, differentiable wherever $s + t \ne 1$. Its partial derivatives at the true values are

$$\frac{\partial g}{\partial x} = \frac1J, \qquad \frac{\partial g}{\partial s} = -\frac{\theta_f + \mathrm{Sp} - 1}{J^2} = -\frac{\theta}{J}, \qquad \frac{\partial g}{\partial t} = \frac{J - (\theta_f + \mathrm{Sp} - 1)}{J^2} = \frac{1 - \theta}{J},$$

using $\theta_f + \mathrm{Sp} - 1 = J\theta$ from Theorem 1. The several-variable delta method ([[delta-method|The Delta Method]], Theorem 3) with independent components gives the variance as the sum of the squared derivatives times the variances, which is $V$, and $g$ evaluated at the true values is $\theta$. $\square$

Replacing $\theta$, $\theta_f$, $\mathrm{Se}$ and $\mathrm{Sp}$ by their estimates gives a standard error, and $\hat\theta_{\mathrm{RG}} \pm 1.96\sqrt{\hat V}$ an approximate 95% interval. The calibration terms do not shrink as $N$ grows: with a fixed calibration set, judging more items cannot push the variance below the last two terms. And because $1/J$ multiplies everything, a judge with small $J$ makes the correction unstable even when it agrees often.

**When calibrated error rates transfer.** The correction applies the calibration set's $\mathrm{Se}$ and $\mathrm{Sp}$ to other items. That is valid when the judge's error, given the reference label, does not depend on how items were chosen for calibration: if $S$ marks the calibration items and $P(f = 1 \mid Y, S = 1) = P(f = 1 \mid Y)$, then the conditional error rates are the same inside and outside the calibration set, by definition. The calibration set need not be a random sample; it may even be chosen by its reference labels. What breaks the correction is a calibration set on which the judge finds the task easier or harder than on the rest. Predictive values do not transfer in the same way: they depend on the prevalence, as [[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]] shows.

**Relation to prediction-powered inference.** A second route skips the error rates. With reference labels on a random subset of the judged items, the mean of the judged labels can be corrected by the mean of the differences $Y_i - f_i$ on that subset. That estimator, its unbiasedness and its variance are derived in [[prediction-powered-inference|Prediction-Powered Inference]]. It needs a random subsample of the items being scored; the Rogan–Gladen route needs only that error rates transfer. Dorner, Nastl and Hardt (2025) bound what any such method can gain. Their Theorem 5 shows that, with $n$ reference labels and any number of judged labels, no unbiased estimator has a sample efficiency factor (the number of reference labels it is worth, divided by $n$) larger than $1/(1 - \rho^2)$. Their Theorem 6 shows that $\rho^2 \le 0.5$ whenever $0.5 \le A \le \theta$: the judge agrees with the reference no more often than the evaluated model succeeds. Their Corollary 7 concludes that judging can then at most double the effective number of reference labels (the numbering is the same in arXiv version 2, of February 2025, and version 4).

### On this site's search judgments

At the time of the skim run the pool held 1,200 pairs; the skim judge graded 1,199 of them (one was left for the owner), and the owner graded 150 of those. Binarized at grade 2, the owner called 87 of the 150 relevant and 63 not. The skim judge called 72 of the 87 relevant and 54 of the 63 not relevant, so

$$\widehat{\mathrm{Se}} = 72/87 = 0.828, \qquad \widehat{\mathrm{Sp}} = 54/63 = 0.857, \qquad \hat J = 0.685.$$

It agreed with the owner on 0.840 of the pairs, with $\kappa = 0.676$, the figures that [[evaluating-retrieval-augmented-systems|Evaluating Retrieval-Augmented Systems]] reports. On the calibration pairs the owner's share relevant was 0.580 and the judge's 0.540: the judge is the stricter of the two there, as [[measures-of-agreement|Measures of Agreement]] found for the full-read judge on the 0 to 3 grades.

Among the other 1,049 pooled pairs the skim judge called 317 relevant, a share of 0.302. The corrected share is

$$\hat\theta_{\mathrm{RG}} = \frac{0.302 + 0.857 - 1}{0.685} = 0.233.$$

The correction runs the other way from the calibration set. There the judge was stricter than the owner; on the pool, where most pages are not relevant, its false positives outnumber its false negatives, and Theorem 1 says the judged share is then too high. By Theorem 4 the standard error is 0.055, so the approximate 95% interval runs from 0.124 to 0.341. Without the correction the standard error of the judged share is 0.014, and with the error rates treated as known it would be 0.021. The interval is wide because of the calibration set: of the variance $V$, the specificity term contributes 0.80, the sensitivity term 0.06 and the judged share 0.14. Sixty-three reference negatives measure a false positive rate near 0.14 too loosely for a correction that multiplies it by $(1 - \theta)/J$.

Two bootstraps check the delta method. Resampling the calibration pairs and the other pairs independently (2,000 resamples for each of seeds 1 to 30) gives a standard error with median 0.057 (interquartile range 0.0567 to 0.0580). Resampling whole queries in both sets, because pairs of one query share a need, gives 0.059 (0.059 to 0.060).

**The caveat that matters most here.** The 150 calibration pairs are not a random sample of the pool. The author of [[prediction-powered-inference|Prediction-Powered Inference]] found that, in the pool as it stood at the time of that check, they sit at the live ranker's ranks 1, 2, 3, 6, 10 and 18 for 25 of the 60 queries. The non-relevant pages among them are therefore near misses, pages a ranker placed high, and a judge may well call such pages relevant more often than it calls an obviously unrelated page relevant. If so, the specificity on the rest of the pool is higher than 0.857, and the corrected share of 0.233 is too low. The interval above does not include that error. Worked problem 2 shows how strongly the answer depends on it. [[prediction-powered-inference|Prediction-Powered Inference]] declines to estimate over the pool from these records for the same reason, since its guarantees need a random sample; the correction here makes the transfer of error rates an explicit assumption instead, and its answer is only as good as that assumption.

### On MT-bench

For each model, GPT-4's share over all 800 of the model's comparisons (80 questions, two turns, five opponents) can be corrected with the error rates estimated from the expert votes:

| Model | GPT-4's share (800 items) | $\hat J$ | Corrected | Experts' score |
|---|---|---|---|---|
| GPT-4 | 0.771 | 0.251 | 0.640 | 0.641 |
| Claude-v1 | 0.556 | 0.461 | 0.588 | 0.542 |
| GPT-3.5 | 0.465 | 0.444 | 0.513 | 0.520 |
| Vicuna-13B | 0.303 | 0.451 | 0.342 | 0.361 |
| Alpaca-13B | 0.130 | 0.432 | 0.180 | 0.193 |
| LLaMA-13B | 0.025 | 0.106 | 0.189 | 0.081 |

The voted items are a subset of the 800, so this is a check of consistency rather than an independent test: where GPT-4's share on all items is close to its share on the voted items, the correction returns the experts' score. LLaMA-13B shows the danger of a small $J$. The judge almost never prefers LLaMA-13B's answer (sensitivity 0.111), so $\hat J = 0.106$ and every error in the inputs is multiplied by $1/\hat J^2 = 89$ in variance. A difference of 0.011 between the judged shares on all items and on voted items becomes a corrected score of 0.189 against the experts' 0.081.

### Checking the intervals by simulation

Here the population is known, so coverage can be counted. The reference rate is $\theta = 0.30$, the judge has $\mathrm{Se} = 0.83$ and $\mathrm{Sp} = 0.86$, 1,049 items are judged and a calibration set of 150 is drawn with reference prevalence 0.58, as on the site. Each of seeds 1 to 30 runs 4,000 evaluations; the table gives the median over the seeds and the interquartile range.

| Quantity | Median | IQR |
|---|---|---|
| Mean judged share (target 0.30) | 0.347 | 0.347 to 0.347 |
| Coverage of the uncorrected 95% interval | 0.103 | 0.101 to 0.107 |
| Mean corrected estimate | 0.298 | 0.297 to 0.299 |
| Standard deviation of the corrected estimate | 0.0539 | 0.0532 to 0.0543 |
| Mean delta-method standard error (Theorem 4) | 0.0535 | 0.0533 to 0.0535 |
| Coverage, error rates treated as known (Theorem 3) | 0.577 | 0.571 to 0.580 |
| Coverage, Theorem 4 | 0.948 | 0.946 to 0.951 |

The judged share is off by 0.047, as Theorem 1 predicts, and its interval covers the target about once in ten. The corrected estimate is nearly unbiased (the small shortfall is the curvature of $1/\hat J$), and Theorem 4's standard error matches its spread. An interval that plugs in estimated error rates but ignores their uncertainty covers less than six times in ten. In this simulation the calibration set, not the judged sample, sets the precision.

## Rare behaviors: false positives dominate

Safety evaluations often measure a rate near zero: the share of transcripts showing sabotage, deception or a harmful completion. At small $\theta$ Theorem 1 gives $\theta_f \approx \theta\,\mathrm{Se} + (1 - \mathrm{Sp})$, and a false positive rate of a few percent can exceed the rate being measured. A common response is to read the flagged transcripts. The site's note on [[claude-opus-4-5-system-card|the Claude Opus 4.5 system card]] records one such case: a grader flagged a few percent of trajectories, and a manual review of a subset of the flagged ones found all of them to be false positives. Reading flagged transcripts measures the **positive predictive value** $P(Y = 1 \mid f = 1)$. It says nothing about the positives the judge missed, and when the reviewed flags are all false the only conclusion it supports about $\theta$ is that the judged rate overstated it.

Here is the idea of a design that measures $\theta$ itself: treat the judge's flag as a stratifier. Review every flagged item, which costs little because flags are few, and a random sample of the unflagged items, where the misses hide.

**Theorem 5 (two-phase review).** Let a population of $N$ items have reference labels $Y_1, \ldots, Y_N$ and judged labels $f_1, \ldots, f_N$, with $N_1$ flagged items and $N_0 = N - N_1$ unflagged. All flagged items are reviewed, finding $C$ reference positives among them; a simple random sample of $m$ of the $N_0$ unflagged items is reviewed, finding $x$, with $N_0 \ge 2$ and $1 \le m \le N_0$. Let $\theta_N = \frac1N\sum_i Y_i$ and let $p_0$ be the share of reference positives among the unflagged items. Then

$$\hat\theta_{2} = \frac{C + N_0\,x/m}{N}$$

is unbiased for $\theta_N$ given the labels, with variance

$$\operatorname{Var}(\hat\theta_2) = \left(\frac{N_0}{N}\right)^2 \frac{p_0(1 - p_0)}{m}\cdot\frac{N_0 - m}{N_0 - 1}.$$

*Proof.* Given the labels, $C$ is a fixed count and the only randomness is the sample of unflagged items. The share $x/m$ is the mean of a simple random sample of size $m$ from the $N_0$ values $Y_i$ of the unflagged items, a population with mean $p_0$ and variance $S^2 = N_0 p_0(1 - p_0)/(N_0 - 1)$ (divisor $N_0 - 1$). By Theorem 1 of [[survey-sampling-designs|Survey Sampling Designs]], $E[x/m] = p_0$ and $\operatorname{Var}(x/m) = (1 - m/N_0)S^2/m = p_0(1 - p_0)(N_0 - m)/(m(N_0 - 1))$. So $E[\hat\theta_2] = (C + N_0p_0)/N$, and $C + N_0p_0$ counts every reference positive, flagged or not; the variance is that of $x/m$ multiplied by $(N_0/N)^2$. $\square$

The estimator is a stratified estimator with the judge's verdict as the stratum. It is unbiased whatever the judge's error rates, and a good judge helps by making the unflagged stratum nearly free of positives, which shrinks $p_0(1 - p_0)$.

**A simulation.** Let 10,000 transcripts have a true rate of 0.02 and a judge with $\mathrm{Se} = 0.80$ and $\mathrm{Sp} = 0.97$. The expected flagged share is 0.0454, of which only a share 0.352 are true positives, and the share of positives among unflagged transcripts is 0.0042. The design reviews every flag and 1,000 unflagged transcripts, 1,454 reviews in the median run. For each of seeds 1 to 30, 2,000 populations were drawn; the table gives medians over the seeds (interquartile ranges in brackets).

| Estimator of the rate | Bias | Root mean squared error |
|---|---|---|
| Flagged share | 0.0254 [0.0254 to 0.0254] | 0.0255 |
| Confirmed flags only (positive reviews of flags, divided by $N$) | −0.0040 [−0.0040 to −0.0040] | 0.0040 |
| Simple random review of the same number of transcripts | 0.0000 | 0.0034 [0.0033 to 0.0034] |
| Two-phase review (Theorem 5) | 0.0000 | 0.0019 [0.0018 to 0.0019] |

The flagged share more than doubles the rate. Counting only confirmed flags undercounts by the 20 percent the judge misses. The two-phase estimate is unbiased, and with the same number of reviews its root mean squared error is about half that of reviewing a random sample. Its plug-in 95% interval covered the realized rate 0.902 of the time (interquartile range 0.899 to 0.905), short of 0.95 because a sample of 1,000 holds only about four positives. Intervals for proportions that small are the subject of [[estimating-rare-event-rates|Estimating Rare Event Rates]] and [[confidence-intervals-for-a-proportion|Confidence Intervals for a Proportion]].

## Many judgments per item

Two aggregation rules are common, and they move error rates in opposite directions.

**Any-turn failure.** A multi-turn evaluation may fail a whole conversation if any turn is judged a violation (a single bad turn fails the whole conversation in Anthropic's multi-turn evaluations, as [[building-strong-safety-evaluations|Building Strong Safety Evaluations]] reports). If a conversation has $T$ clean turns and the judge's verdicts on them are independent with specificity $\mathrm{Sp}$ per turn, the conversation is flagged with probability $1 - \mathrm{Sp}^T$, because it escapes only if every turn is called clean. With $\mathrm{Sp} = 0.99$ and 20 turns that is 0.182; with $\mathrm{Sp} = 0.995$, 0.095; with $\mathrm{Sp} = 0.99$ and 5 turns, 0.049. The conversation-level judge has specificity $\mathrm{Sp}^T$, and Theorem 1 then adds $(1 - \mathrm{Sp}^T)(1 - \theta)$ to the failure rate. If the judge's errors on turns of one conversation are positively associated, for example because a shared factor such as the conversation's context raises the chance of a false flag on every turn, the probability that every turn is called clean is at least $\mathrm{Sp}^T$ and the formula overstates the effect; under weaker forms of dependence it may err either way. The independence is an assumption to check, not a fact.

**Majority of several judges.** Three judges whose errors are independent given the reference label, each with sensitivity $s$, call a positive by majority with probability $s^3 + 3s^2(1 - s)$: 0.896 for $s = 0.80$ and 0.972 for $s = 0.90$, and likewise for specificity. Averaging graders, as the Petri comparison in the system-card notes does with three models from different providers, helps exactly to the extent that their errors are independent. Three instances of one model, or three models trained on similar data, can share their errors, and a shared error survives any vote. Averaging removes noise and keeps the differential biases of Theorem 2 that the graders have in common.

## Pairwise judging and position bias

In a pairwise design the judge sees two answers in some order. Zheng et al. (2023, Table 2) tested position bias by asking judges to compare two similar answers to each first-turn question, generated by GPT-3.5, in both orders. With the default prompt GPT-4 gave the same verdict in both orders in 65.0% of cases, favored whichever answer came first in 30.0% and the second in 5.0%; Claude-v1 was consistent in 23.8% and favored the first in 75.0%. The paper's remedy (Section 3.4) is to "call a judge twice by swapping the order", declaring a win only when an answer is preferred in both orders and a tie otherwise, or, more aggressively, to assign positions at random. Here is what each rule does under a simple model.

**The model.** Let $\sigma(x) = 1/(1 + e^{-x})$. Answer A has a quality advantage $\delta$ over B on the log-odds scale, and the judge has a position effect $\gamma$ in favor of whichever answer is shown first. With A first the judge picks A with probability $\sigma(\delta + \gamma)$; with B first it picks A with probability $1 - \sigma(-\delta + \gamma) = \sigma(\delta - \gamma)$. Ties are set aside. This is the Bradley–Terry form of [[rating-models-from-pairwise-comparisons|Rating Models from Pairwise Comparisons]] with an advantage for the first position, the "home-field" form that page cites from Hunter (2004).

**Theorem 6 (random order).** If the order is chosen by a fair coin, the judge prefers A with probability $h(\delta, \gamma) = \tfrac12[\sigma(\delta + \gamma) + \sigma(\delta - \gamma)]$, and

(a) $h(\delta, \gamma) = h(\delta, -\gamma)$, $h(0, \gamma) = \tfrac12$ and $h(-\delta, \gamma) = 1 - h(\delta, \gamma)$: the rule has no position bias, and two equal answers each win half the time;

(b) for $\delta > 0$, $h(\delta, \gamma)$ is strictly decreasing in $\lvert\gamma\rvert$, from $\sigma(\delta)$ at $\gamma = 0$ toward $\tfrac12$ as $\lvert\gamma\rvert \to \infty$, and stays above $\tfrac12$. Random order never reverses a preference; it only weakens it.

*Proof.* (a) The first two claims follow from swapping the two terms and from $\sigma(\gamma) + \sigma(-\gamma) = 1$. For the third, $1 - \sigma(x) = \sigma(-x)$ gives $1 - h(\delta, \gamma) = \tfrac12[\sigma(-\delta - \gamma) + \sigma(-\delta + \gamma)] = h(-\delta, \gamma)$. (b) By (a) take $\gamma > 0$. Then $\partial h/\partial\gamma = \tfrac12[\sigma'(\delta + \gamma) - \sigma'(\delta - \gamma)]$, where $\sigma'(x) = \sigma(x)\sigma(-x) = 1/(4\cosh^2(x/2))$ is even and strictly decreasing in $\lvert x\rvert$. For $\delta, \gamma > 0$, $\lvert\delta + \gamma\rvert > \lvert\delta - \gamma\rvert$, so the derivative is negative. As $\gamma \to \infty$, $\sigma(\delta + \gamma) \to 1$ and $\sigma(\delta - \gamma) \to 0$, so $h \to \tfrac12$; since $h$ decreases strictly toward that limit, it stays above it. $\square$

**Theorem 7 (the conservative swap rule).** Suppose the judge's calls in the two orders are independent. The rule that declares A the winner when the judge picks A in both orders, B when it picks B in both, and a tie otherwise gives

$$P(\text{A wins}) = \sigma(\delta + \gamma)\,\sigma(\delta - \gamma), \qquad P(\text{B wins}) = \sigma(-\delta - \gamma)\,\sigma(-\delta + \gamma),$$

and (a) among decisive verdicts A wins with probability $\sigma(2\delta)$, whatever $\gamma$; (b) among inconsistent pairs, the ratio of "first position won both times" to "second position won both times" is $e^{2\gamma}$, whatever $\delta$.

*Proof.* The two calls are independent, so the probabilities multiply. (a) From $\sigma(x)/\sigma(-x) = e^x$, the odds $P(\text{A wins})/P(\text{B wins}) = e^{\delta + \gamma}e^{\delta - \gamma} = e^{2\delta}$, so given a decisive verdict A wins with probability $e^{2\delta}/(1 + e^{2\delta}) = \sigma(2\delta)$. (b) An inconsistent pair favors the first position both times when A wins with A first and B wins with B first, with probability $\sigma(\delta + \gamma)\,\sigma(-\delta + \gamma)$; it favors the second both times with probability $\sigma(-\delta - \gamma)\,\sigma(\delta - \gamma)$. The ratio is $e^{\delta + \gamma}e^{\gamma - \delta} = e^{2\gamma}$. $\square$

Under independence the conservative rule removes the position effect from its decisive verdicts entirely and sharpens them (odds $e^{2\delta}$ instead of $e^{\delta}$), at the price of ties. With $\delta = 1$ and $\gamma = 0.896$, a single call in random order picks A with probability 0.698 against $\sigma(1) = 0.731$ for an unbiased judge; the conservative rule gives A 0.457, B 0.062 and a tie 0.481, and A wins 0.881 of its decisive verdicts.

**Example (a misreading: inconsistency measures position bias).** Inconsistency is not position bias. A judge with no position effect ($\gamma = 0$) comparing two equal answers ($\delta = 0$) picks each answer with probability one half in each order, and is inconsistent with probability $1 - 2 \times \tfrac14 = \tfrac12$. Inconsistency measures how uncertain the judge is; its direction measures the position effect. Theorem 7(b) turns the direction into an estimate: for GPT-4's default prompt the ratio is $30.0/5.0$, so $\hat\gamma = \tfrac12\ln 6 = 0.896$, and a first-position call on two equal answers would have probability $\sigma(0.896) = 0.710$.

**Where independence fails.** If the 80 pairs of that experiment all had $\delta = 0$ and the two calls were independent, GPT-4's consistency would be $2\sigma(\hat\gamma)\sigma(-\hat\gamma) = 0.412$, against the observed 0.65. Either the calls in the two orders are positively dependent, which is natural for a judge that reads the same two texts twice, or the pairs differ in quality; Table 2 cannot say which. That unequal answers raise consistency follows from the model: with independent calls the consistency is $\sigma(\delta + \gamma)\sigma(\delta - \gamma) + \sigma(-\delta - \gamma)\sigma(-\delta + \gamma)$. Writing $a = \delta + \gamma$ and $b = \delta - \gamma$, this is $(1 + e^{a + b})/((1 + e^a)(1 + e^b))$, and since $e^a + e^b = 2e^{\delta}\cosh\gamma$ and $a + b = 2\delta$, dividing above and below by $2e^{\delta}$ gives $\cosh\delta/(\cosh\delta + \cosh\gamma)$. It increases with $\lvert\delta\rvert$, and its minimum, at $\delta = 0$, is $1/(1 + \cosh\gamma) = 2\sigma(\gamma)\sigma(-\gamma)$ ($\cosh 0.896 = 1.429$ gives 0.412), so any mixture of pair qualities has consistency at least the $\delta = 0$ value. The estimate of $\gamma$ is not affected by such a mixture: the ratio in Theorem 7(b) is $e^{2\gamma}$ pair by pair, whatever each pair's $\delta$, so it is $e^{2\gamma}$ for the totals too, as long as the calls are independent and $\gamma$ is common. Theorem 6 does not need independence, because it uses one call per item. Theorem 7(a) does, and with dependent calls the conservative rule's decisive verdicts can keep part of the position effect.

**Inconsistency on MT-bench tracks how close the answers are.** In the published verdicts GPT-4 was inconsistent on 380 of 2,400 pairs, 0.158. Splitting the 1,633 items that experts voted on by how they voted: on the 1,083 where every expert vote went to the same answer, GPT-4 was inconsistent on 0.112; on the 288 where the experts split, 0.233; on the 262 where every expert called a tie, 0.256. That is the pattern the model predicts, more inconsistency when $\delta$ is near 0, though the data record no order and so cannot give the direction.

**Pairwise or pointwise.** Zheng et al. (2023, Section 3.1) note the trade-off: pairwise comparison grows quadratically with the number of systems, while single answer grading "may be unable to discern subtle differences" and its absolute scores are likely to fluctuate more if the judge model changes. The second point has a simple form. If a pointwise judge's score is $a + bY + e$ for a reference score $Y$, with noise $e$ of mean zero for every system, then a difference between systems' mean scores is $b$ times the reference difference, the analogue of Theorem 2(a). A different judge, or a new version of the same one, has its own $a$ and $b$, so scores from two graders are on two scales. [[rating-models-from-pairwise-comparisons|Rating Models from Pairwise Comparisons]] finds the same for pairwise ratings: GPT-4's verdicts spread the same six models 1.92 times as far apart as the experts' did. "Don't compare scores from different graders", the advice quoted in [[building-strong-safety-evaluations|Building Strong Safety Evaluations]], is this observation as a rule.

## Verbosity and self-preference, measured against people

Both biases are differential errors in the sense of Theorem 2: they make a judge's error depend on a property of the answer other than its quality by the reference judge. The way to measure such a bias is to condition on the reference label. Given what the reference judge decided, does the model judge's verdict still depend on length, or on who wrote the answer?

**Verbosity.** Zheng et al. (2023, Section 3.3 and Table 3) built a "repetitive list" attack: 23 answers containing a numbered list were padded with a rephrased copy of the list, and a judge failed if it preferred the padded answer. Claude-v1 and GPT-3.5 failed in 91.3% of cases and GPT-4 in 8.7%. That is a controlled test of padding. The MT-bench votes allow an observational test against the experts. On the 1,693 expert votes where both the expert and GPT-4 chose a winner and the two answers differed in length (in words; the median answer has 99), the expert chose the longer answer in 1,170 (0.691). When the expert chose the longer answer, GPT-4 agreed 0.932 of the time; when the expert chose the shorter (523 votes), it agreed 0.652 of the time. Of the 261 disagreements, GPT-4 chose the longer answer in 182. The difference between 0.932 and 0.652 is 14.77 standard errors (pooled two-proportion $z$) if the votes are treated as independent, which they are not quite (several experts voted on some items).

The comparison is confounded, though. An expert who prefers the shorter answer may often be making a close call, and close calls are where any two judges disagree. Restricting to clear cases removes much of that: on the items where at least two experts voted, all chose the same answer and GPT-4 chose a winner, GPT-4 agreed on 0.951 of the 247 whose chosen answer was the longer and on 0.888 of the 89 whose chosen answer was the shorter. The gap falls from 28 points to 6. A gap of 6 points on these numbers is about 1.8 standard errors (unpooled, items treated as independent), too small to establish a preference for length relative to the experts on these data; most of the raw gap belongs to close calls.

**Self-preference.** Restricted to votes where both chose a winner, the experts gave GPT-4's answer the win in 0.824 of 613 votes and GPT-4 did in 0.940. In the disagreements GPT-4 sided with its own answer against the expert 90 times and against its own answer with the expert 19 times. For Claude-v1, the next model, the expert win rate over 517 such votes was 0.716 and GPT-4's 0.758, with disagreements 57 and 35. GPT-4's excess for its own answers is larger, but GPT-4's answers were also the best by the experts' votes, and a judge that is simply more decisive than people about clear differences would also favor the best model. Zheng et al. (2023, Section 3.3) report from the win rates of their Figure 3 that GPT-4 "favors itself with a 10% higher win rate" and Claude-v1 itself with 25%, and conclude that "our study cannot determine whether the models exhibit a self-enhancement bias". The same holds here.

A controlled design changes only the attribution. The site's note on [[claude-sonnet-4-6-system-card|the Claude Sonnet 4.6 system card]] records a test in which graders scored transcripts that were labeled as written by Claude and the same transcripts labeled otherwise, and found that Claude Opus 4.5 favored the Claude-labeled ones by less than 0.2 points on a ten-point scale. Such a test measures preference for the label, holding the text fixed; preference for one's own style, holding the label fixed, needs texts rewritten into another model's style without changing their quality, which Zheng et al. name as the difficulty. [[bloom-automated-behavioral-evaluations|Bloom]] notes that its judge is told the target's name unless the anonymous setting is turned on.

## Choosing and validating a judge

Agreement with a reference set is how judges are chosen in practice. Thomas, Spielman, Craswell and Mitra (2024) used labels from searchers at Bing to select a model and prompt for relevance labeling, and report that the resulting labels were "as accurate as human labellers". Their Table 1 shows how much depends on the prompt: on TREC-Robust, 32 prompt variants reached Cohen's $\kappa$ from 0.20 to 0.64 against the TREC assessors, and for paraphrases of one good prompt the empirical 95% interval of $\kappa$, over all bootstrap samples and all paraphrases, ran from 0.50 to 0.71 (Section 4.3, Figure 4). They warn that if machine labels agree with human labels 80 percent of the time, "the 20% disagreement might be a fault with the machine, or poor-quality labels from the humans, or some combination". The results above add what agreement cannot settle: by Proposition 1 it bounds the bias of a score only loosely; by Theorem 2 it says nothing about whether errors are differential, which decides whether comparisons survive; and by Theorem 3 it does not give the worth of a judged label, which depends on $J$ and $\theta$.

Three numbers per system answer more than one agreement rate: sensitivity and specificity on that system's items, and the reference rate. With them, Theorem 1 gives the bias, Theorem 2 says whether a comparison can reverse, and Theorem 4 gives the corrected score with its interval. The usual practice of validating once on a pooled set and then scoring many systems assumes non-differential error; the MT-bench table, whose specificity runs from 0.389 to 0.995 across models, shows how far that assumption can be from the data.

## What is proved here, what is cited, and what the experiments show

**Proved here.** The judged score and its bias as false positives less false negatives (Theorem 1); the bound of the bias by the disagreement rate and its sharpness (Proposition 1); judged differences between systems, scaled by $J$ under non-differential error and reversible otherwise (Theorem 2); the unbiasedness and variance of the Rogan–Gladen estimate with known error rates and the worth of a judged label as a squared correlation (Theorem 3); its delta-method variance with estimated error rates (Theorem 4); the transfer condition for error rates; the unbiasedness and variance of two-phase review (Theorem 5); any-turn and majority aggregation under independence; the random-order rule's symmetry and attenuation (Theorem 6); the conservative swap rule's odds and the estimate of the position effect from inconsistent pairs under independence (Theorem 7); the scaling of pointwise differences under a linear judge.

**Cited.** The judge designs, the position-bias experiment (Table 2), the repetitive list attack (Table 3), the agreement setups and figures (Table 5) and the authors' self-enhancement remarks (Zheng et al., 2023); the Rogan–Gladen estimator (Rogan and Gladen, 1978, through the course page that derives it); the delta method and simple random sampling, through their articles; Dorner, Nastl and Hardt's (2025) bias proposition, efficiency bound and factor-two corollary; Thomas et al.'s (2024) prompt and paraphrase results; and what the system-card notes on this site record about graders.

**What the experiments show.** The MT-bench agreement, error rates, corrections, inconsistency pattern, length comparison and self-preference counts are observations on the published votes. The search corrections are observations on this site's records, with the calibration caveat stated. The simulations show the coverage of intervals and the efficiency of two-phase review under the stated parameters; they are not general rates.

## Worked problems

These problems were written for this article. Each extends it: to the design of a calibration set, to a failure of the transfer condition, to a rare-behavior review, and to the position-bias rows of Zheng et al.'s Table 2. The script recomputes every number.

**Problem 1 (where to spend more reference labels).** *The site's correction has standard error 0.0553, mostly from the specificity term. The owner can grade 150 more pairs. Compare three choices: (a) 150 more pairs like the calibration set; (b) 150 pairs drawn at random from the other 1,049; (c) if reference positives and negatives could be chosen directly, the best split of 300 calibration labels.*

*Solution.* Choice (b) gives 0.0378, close to the best possible 0.0365 of (c), against 0.0418 for (a). Theorem 4's variance depends on the calibration set only through $\theta^2\,\mathrm{Se}(1 - \mathrm{Se})/n_1 + (1 - \theta)^2\,\mathrm{Sp}(1 - \mathrm{Sp})/n_0$; take the estimates $\theta = 0.233$, $\mathrm{Se} = 0.828$, $\mathrm{Sp} = 0.857$, $\bar f = 0.302$ and $N = 1{,}049$ as fixed. (a) Doubling the set gives, in expectation, $n_1 = 174$ and $n_0 = 126$, and the standard error falls to 0.0418. (b) Pairs from the rest are relevant at about the rate 0.233, so 150 of them add about 34.9 positives and 115.1 negatives, giving $n_1 = 121.9$ and $n_0 = 178.1$ and a standard error of 0.0378. (c) Minimizing $a^2/n_1 + b^2/n_0$ with $n_1 + n_0 = 300$, where $a = \theta\sqrt{\mathrm{Se}(1 - \mathrm{Se})}$ and $b = (1 - \theta)\sqrt{\mathrm{Sp}(1 - \mathrm{Sp})}$, is the problem of optimal allocation in [[survey-sampling-designs|Survey Sampling Designs]] (Theorem 5 there, by Cauchy–Schwarz): $n_1 \propto a$ and $n_0 \propto b$, so 74 positives and 226 negatives, with standard error 0.0365. Negatives are worth more here because their error rate is multiplied by $(1 - \theta)/J$, and $1 - \theta$ is large. Choice (b) also tests the transfer condition, since its pairs come from the population being corrected.

**Problem 2 (when the error rates do not transfer).** *Suppose the skim judge's specificity on the rest of the pool differs from the 0.857 measured on the top-ranked calibration pairs, while its sensitivity stays 0.828. Find the corrected share for specificities 0.80, 0.90 and 0.95, the specificity at which the corrected share would be 0, and the one at which the uncorrected share 0.302 would be unbiased.*

*Solution.* With the unrounded estimates $\bar f = 317/1{,}049$ and $\mathrm{Se} = 72/87$, the corrected share is $(317/1{,}049 + \mathrm{Sp} - 1)/(72/87 + \mathrm{Sp} - 1)$: 0.163 at 0.80, 0.278 at 0.90 and 0.324 at 0.95. It is 0 when $\mathrm{Sp} = 1 - 0.302 = 0.698$, since then every judged positive is accounted for by false positives. The uncorrected share is unbiased when false positives balance false negatives (Theorem 1): $(1 - \mathrm{Sp})(1 - \bar f) = (1 - \mathrm{Se})\,\bar f$, so $\mathrm{Sp} = 1 - \bar f(1 - \mathrm{Se})/(1 - \bar f) = 0.925$. A shift of specificity from 0.857 to 0.90, plausible if near misses are harder than random pool pages, moves the estimate by more than half its standard error, and the interval of Theorem 4 does not include that possibility. Above 0.925 the correction would raise the share rather than lower it. The data on hand cannot decide between these cases; Problem 1(b) is the measurement that would.

**Problem 3 (a review of flagged transcripts).** *A grader flagged 180 of 5,000 transcripts; review found 45 of the 180 to show the behavior. A random sample of 400 of the 4,820 unflagged transcripts found 2. Estimate the rate with its standard error, and compare with the flagged rate and the confirmed-only rate.*

*Solution.* The two-phase estimate is 0.01382 with standard error 0.00326. The flagged rate is $180/5{,}000 = 0.036$ and the confirmed rate $45/5{,}000 = 0.0090$; the positive predictive value of a flag is $45/180 = 0.25$. The unflagged transcripts hold an estimated $4{,}820 \times 2/400 = 24.1$ positives, so by Theorem 5 the estimate is $(45 + 24.1)/5{,}000 = 0.01382$, and the variance is $(4{,}820/5{,}000)^2 \times 0.005 \times 0.995/400 \times (4{,}820 - 400)/(4{,}819)$. More than a third of the positives are estimated to lie among the unflagged transcripts. With 2 positives in the sample, a normal interval is unreliable; an exact interval for $x/m$ from [[confidence-intervals-for-a-proportion|Confidence Intervals for a Proportion]], mapped through $C/N + (N_0/N)(x/m)$, is the safer report.

**Problem 4 (position effects in Zheng et al.'s Table 2).** *Table 2 reports, for 80 first-turn questions, the share of consistent verdicts, the share biased toward the first answer and the share biased toward the second, for three judges and two prompts. Estimate $\gamma$ from each row that has calls biased toward the second position, and compare the consistency Theorem 7 predicts for equal answers with the consistency observed.*

*Solution.* The percentages are reproduced by counts out of 80 (for example 52, 24, 4 and no format error for GPT-4's default prompt). Theorem 7(b) gives $\hat\gamma = \tfrac12\ln(\text{first}/\text{second})$, and for $\delta = 0$ with independent calls the predicted consistency is $2\sigma(\hat\gamma)\sigma(-\hat\gamma)$. Observed consistency is the share of consistent verdicts among those without a format error.

| Judge and prompt | Consistent | First both times | Second both times | $\hat\gamma$ | Predicted consistency | Observed |
|---|---|---|---|---|---|---|
| Claude-v1 rename | 45 | 9 | 23 | −0.47 | 0.47 | 0.58 |
| GPT-3.5 default | 37 | 40 | 1 | 1.84 | 0.24 | 0.47 |
| GPT-3.5 rename | 41 | 31 | 5 | 0.91 | 0.41 | 0.53 |
| GPT-4 default | 52 | 24 | 4 | 0.90 | 0.41 | 0.65 |
| GPT-4 rename | 53 | 23 | 4 | 0.87 | 0.42 | 0.66 |

Claude-v1 with renamed assistants favors the second position, so its $\hat\gamma$ is negative; Zheng et al. read the change between Claude-v1's two prompts as a name bias in favor of "Assistant A". Claude-v1's default row has no call biased toward the second answer and gives no finite estimate. In every row the observed consistency exceeds the prediction, by 0.11 to 0.25: by more than four binomial standard errors for GPT-3.5 default (5.0), GPT-4 default (4.3) and GPT-4 rename (4.5), and by about two for Claude-v1 rename (1.9) and GPT-3.5 rename (2.2), counting each prediction as fixed although $\hat\gamma$ comes from the same calls. Taken together the rows do not fit "equal answers, independent calls": the answers differ, which raises consistency by the closed form $\cosh\delta/(\cosh\delta + \cosh\gamma)$ above, or the calls are dependent, or both. The estimates of $\gamma$ rest on the independence assumption and should be read as indicating the direction and rough size of the effect.

## Open questions

- **Is GPT-4's excess win rate for its own MT-bench answers self-preference?** The published votes cannot separate it from decisiveness. Judging the same 2,400 pairs with two or three other strong judges and comparing each judge's excess for its own model's answers with its excess for the others' would settle it for these models; the MT-bench prompts and answers are public.
- **Does the skim judge's specificity on top-ranked pairs transfer to the rest of this site's pool?** Problem 2 shows the corrected share turns on it. Owner grades on a random sample of about 150 pooled pairs outside the calibration set (Problem 1(b)), compared with the skim grades, would estimate the pool's specificity directly and test the transfer condition.
- **How much of a model judge's length preference survives a control for closeness?** A regression of GPT-4's verdict on the expert majority's strength and the length difference, or the repetitive list attack of Zheng et al. repeated with current judges on this site's relevance task (padding a page's summary without new content), would measure it.
- **Are a judge's verdicts on the turns of one conversation independent?** The any-turn formula $1 - \mathrm{Sp}^T$ assumes so. Judging each turn of known-clean multi-turn transcripts separately, several times, and estimating the correlation of false flags within a conversation would decide whether the formula overstates or matches the inflation.

## Summary

| Quantity | Formula |
|---|---|
| Error rates | $\mathrm{Se} = P(f = 1 \mid Y = 1)$, $\mathrm{Sp} = P(f = 0 \mid Y = 0)$, $J = \mathrm{Se} + \mathrm{Sp} - 1$ |
| Judged score (Theorem 1) | $\theta_f = J\theta + 1 - \mathrm{Sp}$ |
| Bias | $\mathrm{FP} - \mathrm{FN}$, at most $1 - A$ in size (Proposition 1) |
| Judged difference, non-differential error (Theorem 2) | $J(\theta_A - \theta_B)$ |
| Rogan–Gladen | $(\bar f + \mathrm{Sp} - 1)/J$ |
| Worth of a judged label (Theorem 3) | $\rho^2 = J^2\theta(1 - \theta)/(\theta_f(1 - \theta_f))$ reference labels |
| Variance, estimated error rates (Theorem 4) | $J^{-2}[\theta_f(1 - \theta_f)/N + \theta^2\mathrm{Se}(1 - \mathrm{Se})/n_1 + (1 - \theta)^2\mathrm{Sp}(1 - \mathrm{Sp})/n_0]$ |
| Two-phase review (Theorem 5) | $(C + N_0x/m)/N$ |
| Any-turn failure of a clean conversation | $1 - \mathrm{Sp}^T$ |
| Random order (Theorem 6) | $\tfrac12[\sigma(\delta + \gamma) + \sigma(\delta - \gamma)]$, between $\tfrac12$ and $\sigma(\delta)$ |
| Conservative swap, independent calls (Theorem 7) | decisive odds $e^{2\delta}$; first/second inconsistency ratio $e^{2\gamma}$ |

## What we have learned

A model judge is an instrument with a sensitivity and a specificity against a reference judge, and a score measured through it is off by its false positives less its false negatives. Agreement bounds that bias only loosely. Comparisons between systems survive a judge whose errors are the same for every system, shrunk by Youden's index, and can reverse when they are not. Position, length and authorship are routes to exactly that kind of differential error. Given estimated error rates, the Rogan–Gladen correction removes the bias, and its interval is set mostly by the calibration set: on this site's search judgments the share of relevant pooled pages falls from 0.302 to 0.233, with an interval from 0.124 to 0.341 that rests on the assumption that error rates measured on top-ranked pages transfer. On MT-bench, GPT-4 agreed with experts as the paper reported, raised its own answers' score by 0.131 and lowered every other model's. For rare behaviors, reviewing flags measures predictive value, while reviewing flags plus a sample of the unflagged measures the rate.

The corrections here use the reference labels only to estimate error rates. [[prediction-powered-inference|Prediction-Powered Inference]] uses them directly, combining many judged labels with a few reference labels into an interval that is valid without a model of the judge's errors.

## References

- Dorner, F. E., Nastl, V. Y., and Hardt, M. (2025). Limits to scalable evaluation at the frontier: LLM as judge won't beat twice the data. *International Conference on Learning Representations (ICLR 2025)*. arXiv:2410.13341 (versions 2 and 4 read; they number the results alike).
- Rogan, W. J., and Gladen, B. (1978). Estimating prevalence from the results of a screening test. *American Journal of Epidemiology*, 107(1), 71–76. https://doi.org/10.1093/oxfordjournals.aje.a112510
- Thomas, P., Spielman, S., Craswell, N., and Mitra, B. (2024). Large language models can accurately predict searcher preferences. In *Proceedings of the 47th International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR '24)* (pp. 1930–1940). https://doi.org/10.1145/3626772.3657707. arXiv:2309.10621.
- Zheng, L., Chiang, W.-L., Sheng, Y., Zhuang, S., Wu, Z., Zhuang, Y., Lin, Z., Li, Z., Li, D., Xing, E. P., Zhang, H., Gonzalez, J. E., and Stoica, I. (2023). Judging LLM-as-a-judge with MT-Bench and Chatbot Arena. *Advances in Neural Information Processing Systems 36, Datasets and Benchmarks Track* (pp. 46595–46623). arXiv:2306.05685. Data: Hugging Face dataset `lmsys/mt_bench_human_judgments` (CC BY 4.0), revision f7d2896d2cc5d80f8b55c2bbc722613555233c25.
