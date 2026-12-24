---
title: Model Selection
summary: Choosing among candidate models by their estimated error on new data. Best subset and forward stepwise selection on the diabetes data; the optimism of training error derived and turned into Mallows' Cp; AIC as its likelihood form; BIC and posterior model probabilities; adjusted R squared; each criterion as a threshold on an input's t statistic; cross-validation with the search inside the folds; the one-standard-error rule and the standard error it needs; a seeded simulation with a known three-input truth comparing six rules by paired tests; selection against shrinkage, after Hastie, Tibshirani and Tibshirani; and what selection does to the chosen model's standard errors and error estimates.
tags: data science, model selection, AIC, BIC, Mallows Cp, subset selection, one-standard-error rule, cross-validation
parent: evaluating-model-performance
---

Model selection chooses among candidate models by an estimate of each one's error on new data that does not reward complexity. For least squares at fixed inputs, training error falls short of in-sample error by $2d\sigma^2/n$ on average ($d$ coefficients); Mallows' $C_p$ adds that back, AIC extends it to any likelihood, and BIC, charging $\log n$ per parameter, approximates posterior model probabilities. Adding one input improves adjusted $R^2$, AIC or BIC exactly when its $t^2$ exceeds a threshold: 1, about 2 or about $\log n$. Among the best subsets for 442 diabetes patients, $C_p$ and AIC choose six inputs; BIC and the one-standard-error rule on 10-fold cross-validation choose the same five (BIC probability 0.526, against 0.424 for six). In 1,000 simulated datasets of 60 cases with a three-input truth, BIC chose the true model most often (59.7%) and had the lowest mean prediction error (10.21; noise variance 9; paired tests over datasets, Holm $p < 0.001$). Limits: one real dataset and one sparse simulated truth; errors and standard errors computed after a search ignore it.

A diabetes study recorded ten baseline measurements for each of 442 patients: age, sex, body mass index (BMI), average blood pressure (BP) and six blood serum measurements, S1 to S6, with a measure of disease progression one year later as the outcome (Efron, Hastie, Johnstone and Tibshirani, 2004; scikit-learn developers, 2025a). A linear regression of progression on all ten explains 51.8% of its variation among these patients; one on BMI, BP and S5 alone explains 48.0%. No input added to a least-squares fit can lower the share it explains in the data it was fitted to, so that share cannot choose between the two models. The question that matters is which model will predict progression better for patients not in the data, and the answer has to be estimated from the same 442.

**Model selection** is the task of estimating the performance of different models in order to choose the best one (Hastie, Tibshirani and Friedman, 2009, §7.2). The candidates may differ in their inputs, as here, or in a tuning parameter, such as the size of a [[regression-trees|pruned tree]] or the number of neighbors in [[k-nearest-neighbors|k-nearest neighbors]], or they may be different kinds of model. Every method needs a set of candidates and an estimate of each one's error on new data that does not reward complexity for its own sake. The estimates are of two kinds. **Analytic criteria** (Mallows' $C_p$, AIC, BIC, adjusted $R^2$) correct the training error by a formula; **resampling** ([[cross-validation|cross-validation]], the [[bootstrap-method|bootstrap]]) measures the error on data held out from the fit. Hastie et al. (2009, §7.2) separate selection from **model assessment**, estimating the error of the model finally chosen, and the two answer different questions: a criterion can rank candidates well and still misstate how large their errors are.

This page assumes least squares with several inputs and adjusted $R^2$ from [[multiple-linear-regression|Multiple Linear Regression]], which also fixes the ten folds used below; [[cross-validation|Cross-Validation]] for the method and its standard error; [[training-validation-and-test-sets|Training, Validation, and Test Sets]] for leakage and the winner's curse; and [[bias-variance-tradeoff|The Bias-Variance Tradeoff]]. It is the collection's home of subset selection, of choosing a regression's inputs by $C_p$, AIC, BIC, adjusted $R^2$ or cross-validation, and of the one-standard-error rule; the theory of the criteria is proved in the Statistics collection's pages on [[prediction-error-and-model-choice|Prediction Error and Model Choice]]. It follows Hastie et al. (2009, §3.3 and §7.2 to §7.11) and James, Witten, Hastie and Tibshirani (2021, §6.1).

## Candidates from subset selection

With $p$ candidate inputs there are $2^p$ linear models, one for each subset. For the diabetes data, $p = 10$ gives 1,024, few enough to fit them all.

**Best subset selection** fits every model and keeps, for each size $k = 0, 1, \dots, p$, the one with the smallest residual sum of squares (RSS). This reduces the $2^p$ candidates to $p + 1$, one per size, and the final choice among those is made by one of the estimates below (James et al., 2021, Algorithm 6.1). The search grows quickly with $p$. A branch-and-bound method, the leaps and bounds procedure of Furnival and Wilson (1974), makes it feasible for $p$ as large as 30 or 40 (Hastie et al., 2009, §3.3.1), and James et al. (2021, §6.1.1) put the limit of feasibility at around 40, even with fast computers. Bertsimas, King and Mazumder (2016) reformulated the search as a mixed integer optimization problem, which optimized solvers such as Gurobi can attack, and Hastie, Tibshirani and Tibshirani (2020, §1.1) report that with such solvers problems "with p in the hundreds and even thousands are not out of reach".

**Forward stepwise selection** builds a sequence greedily: start with the intercept alone, and at each step add the input that most reduces the RSS. It fits $1 + p(p + 1)/2$ models, 56 for the diabetes data, and can be used even when $p$ exceeds $n$, although with $n \le p$ least squares can fit only the models with fewer than $n$ inputs. Because each model must contain the one before it, it can miss the best subset of a given size (James et al., 2021, §6.1.2). **Backward stepwise selection** starts from the full model and removes one input at a time; it needs $n > p$, so that the full model can be fitted (Hastie et al., 2009, §3.3.2).

On the diabetes data, the best subsets of each size are:

| Size | Best subset | RSS | $R^2$ | Adjusted $R^2$ |
|---|---|---|---|---|
| 1 | BMI | 1,719,582 | 0.3439 | 0.3424 |
| 2 | BMI, S5 | 1,416,694 | 0.4595 | 0.4570 |
| 3 | BMI, BP, S5 | 1,362,709 | 0.4801 | 0.4765 |
| 4 | BMI, BP, S1, S5 | 1,331,431 | 0.4920 | 0.4874 |
| 5 | sex, BMI, BP, S3, S5 | 1,287,881 | 0.5086 | 0.5030 |
| 6 | sex, BMI, BP, S1, S2, S5 | 1,271,494 | 0.5149 | 0.5082 |
| 7 | sex, BMI, BP, S1, S2, S4, S5 | 1,267,808 | 0.5163 | 0.5085 |
| 8 | sex, BMI, BP, S1, S2, S4, S5, S6 | 1,264,715 | 0.5175 | 0.5086 |
| 10 | all ten | 1,263,986 | 0.5177 | 0.5066 |

(The best subset of 9 drops age and has adjusted $R^2$ 0.5077.) The RSS falls and $R^2$ rises at every size, so neither can choose a size: both always prefer all ten inputs (James et al., 2021, §6.1.1). The subsets are not nested. The best five inputs include S3 but not S1, which is in the best four and the best six. Forward stepwise selection, which has to keep S1 once it has added it, finds the same model as best subset at every size except five, where it gives sex, BMI, BP, S1 and S5 instead. Hastie et al. (2009, §3.3.2) report that best subset, forward and backward selection performed very similarly in their simulation, "as is often the case". The serum measurements are strongly correlated with one another, with variance inflation factors of 59.2 for S1, 39.2 for S2 and 15.4 for S3 in the full model ([[multiple-linear-regression|Multiple Linear Regression]]), so several of them can stand in for each other, which is the site's reading of why the subsets swap S1 for S3.

A larger search is not only more expensive. Hastie et al. (2009, §3.3.2) give a statistical reason to prefer the constrained one: a price is paid in variance for selecting the best subset of each size, and forward stepwise, which searches less, has lower variance at the cost of perhaps more bias. James et al. (2021, §6.1.2) put the same point in terms of overfitting: the larger the search space, the higher the chance of finding models that look good on the training data without predicting future data. The search itself can overfit.

## The optimism of the training error

The training error of a fitted model is too small as an estimate of its error on new data, because each observation helps fit its own prediction. For least squares the shortfall can be computed exactly, and the computation leads to every analytic criterion on this page.

**The derivation.** Fix the inputs, and suppose the outcomes are $y = f + \varepsilon$, where $f$ holds the true means and the errors $\varepsilon_i$ are independent with mean zero and variance $\sigma^2$. Imagine new outcomes $y^0$ at the same inputs, with errors independent of the first. The **in-sample error** is the expected squared error of the fitted values on these new outcomes, $\mathrm{Err}_{\text{in}} = \frac{1}{n} \sum_i \mathbb{E}\bigl[(y_i^0 - \hat{y}_i)^2\bigr]$, and the training error is $\overline{\mathrm{err}} = \frac{1}{n} \sum_i (y_i - \hat{y}_i)^2$ (Hastie et al., 2009, §7.4).

Expand both around the true mean $f_i$. For the new outcome, $y_i^0 - \hat{y}_i = (y_i^0 - f_i) - (\hat{y}_i - f_i)$, and $y_i^0$ is independent of $\hat{y}_i$, so $\mathbb{E}[(y_i^0 - \hat{y}_i)^2] = \sigma^2 + \mathbb{E}[(\hat{y}_i - f_i)^2]$. For the training outcome, $y_i - \hat{y}_i = (y_i - f_i) - (\hat{y}_i - f_i)$, but now $y_i$ and $\hat{y}_i$ are not independent:

$$\mathbb{E}\bigl[(y_i - \hat{y}_i)^2\bigr] = \sigma^2 + \mathbb{E}\bigl[(\hat{y}_i - f_i)^2\bigr] - 2\operatorname{Cov}(y_i, \hat{y}_i).$$

Subtracting, averaging over $i$, and calling the difference the **optimism** (Hastie et al., 2009, eqs. 7.21 and 7.22):

$$\mathbb{E}[\mathrm{Err}_{\text{in}}] - \mathbb{E}[\overline{\mathrm{err}}] = \frac{2}{n} \sum_{i=1}^{n} \operatorname{Cov}(y_i, \hat{y}_i).$$

In words: the training error understates the in-sample error by twice the average covariance between each outcome and its own fitted value. The harder a method fits the data, the more each $\hat{y}_i$ moves with its own $y_i$, and the larger the optimism. For least squares, $\hat{y} = H y$ with the hat matrix $H$ of [[cross-validation|Cross-Validation]], so the covariance matrix of $\hat{y}$ with $y$ is $H \sigma^2$, and the sum of its diagonal entries is $\sigma^2 \operatorname{trace}(H) = d \sigma^2$, where $d$ is the number of coefficients. The optimism is therefore

$$\frac{2 d \sigma^2}{n},$$

growing with the number of coefficients and shrinking with the sample size (Hastie et al., 2009, eq. 7.24). [[bias-variance-tradeoff|The Bias-Variance Tradeoff]] checks a special case by simulation, and [[optimism-and-degrees-of-freedom|Optimism and Effective Degrees of Freedom]] proves the covariance identity for any fitting rule (its Theorem 1) and the trace formula for any linear smoother (Theorem 2).

## Mallows' Cp

For least squares at fixed inputs, the training error understates the in-sample error by the optimism $2d\sigma^2/n$ on average, for $d$ coefficients and noise variance $\sigma^2$. Adding an estimate of the optimism to the training error gives an estimate of the in-sample error. With $\hat{\sigma}^2$ taken from a low-bias model, usually the one with all the inputs, this is **Mallows' $C_p$** (Hastie et al., 2009, eq. 7.26):

$$C_p = \overline{\mathrm{err}} + \frac{2 d \hat{\sigma}^2}{n} = \frac{1}{n}\bigl(\mathrm{RSS} + 2 d \hat{\sigma}^2\bigr).$$

The model with the smallest $C_p$ is chosen. If $\hat{\sigma}^2$ is unbiased for $\sigma^2$, $C_p$ is unbiased for the in-sample error (James et al., 2021, §6.1.3, who state it without proof; [[optimism-and-degrees-of-freedom|Optimism and Effective Degrees of Freedom]] proves it as its Theorem 3). For the diabetes data, $\hat{\sigma}^2 = 1{,}263{,}986 / 431 = 2{,}932.7$ from the ten-input model, and $C_p$ is 3,136.1 for the best three inputs, 2,993.4 for five, 2,969.6 for six, 2,974.5 for seven and 3,005.7 for all ten. It chooses six inputs. ($C_p$ is sometimes defined as $\mathrm{RSS}/\hat{\sigma}^2 + 2d - n$, which ranks the models identically; James et al., 2021, §6.1.3, footnote 4. James et al. count only the inputs in $d$; counting the intercept too, as here, adds the same amount to every model and does not change the ranking.)

One caution comes with it. The derivation assumed that the model was fixed in advance. When a model with $d$ of $p$ inputs is chosen as the best-fitting of many, the optimism exceeds $2 d \sigma^2 / n$: in effect, more than $d$ parameters were fitted (Hastie et al., 2009, §7.5). Hastie et al. state this for any best-fitting choice of $d < p$ inputs, so applied to the winners of a best subset search, $C_p$ understates, on average, the in-sample error of the winners of sizes 1 to $p - 1$; at sizes 0 and $p$ there is only one candidate, and no search to pay for. [[optimism-and-degrees-of-freedom|Optimism and Effective Degrees of Freedom]] makes the warning exact in a small case: keeping the best one of 10 pure-noise inputs costs 3.80 degrees of freedom, not 1.

## AIC

**Akaike's information criterion**, proposed by Akaike (1973) according to Hastie et al. (2009, bibliographic notes to Chapter 7), generalizes the correction of Mallows' $C_p$ to any model fitted by maximum likelihood:

$$\mathrm{AIC} = -2 \log \hat{L} + 2 d',$$

where $\hat{L}$ is the maximized likelihood and $d'$ the number of estimated parameters. Hastie et al. (2009, §7.5) present it as an estimate of the in-sample error when the loss is the log-likelihood, resting on a relationship like the optimism formula that holds as $n$ grows; like $C_p$, it charges two per parameter. [[akaike-information-criterion|Akaike's Information Criterion, Derived]] derives that penalty from the Kullback–Leibler divergence. For a linear model with normal errors whose variance is also estimated, $-2\log \hat{L} = n \log(\mathrm{RSS}/n) + n(1 + \log 2\pi)$, and dropping the constant,

$$\mathrm{AIC} = n \log\frac{\mathrm{RSS}}{n} + 2(d + 1),$$

counting the variance as a parameter. When the variance is treated as known and fixed at $\hat{\sigma}^2$, AIC is equivalent to $C_p$ (Hastie et al., 2009, §7.5). For [[logistic-regression|logistic regression]], $-2 \log \hat{L}$ is the deviance, and AIC is the deviance plus $2d$. (The difference between the deviances of two nested models is a likelihood ratio statistic, treated in [[likelihood-ratio-wald-and-score-tests|Likelihood Ratio, Wald and Score Tests]] and, for generalized linear models, in [[deviance-and-inference-for-glms|Deviance and Inference for Generalized Linear Models]].)

## BIC and posterior model probabilities

The **Bayesian information criterion**, introduced by Schwarz (1978), has the same form as AIC with a heavier penalty (Hastie et al., 2009, §7.7):

$$\mathrm{BIC} = -2 \log \hat{L} + (\log n)\, d' = n \log\frac{\mathrm{RSS}}{n} + (\log n)(d + 1).$$

Its motivation is different. In a Bayesian comparison of models, each model's posterior probability is proportional to its prior probability times the probability of the data under the model, averaged over the model's parameters. A Laplace approximation to that average gives (Hastie et al., 2009, eq. 7.40)

$$\log \Pr(\text{data} \mid \text{model}) = \log \hat{L} - \frac{d'}{2} \log n + O(1),$$

and the first two terms are $-\mathrm{BIC}/2$. Choosing the model with the smallest BIC is therefore choosing, approximately, the model with the largest posterior probability when all models are equally probable beforehand. The $O(1)$ term does not shrink as $n$ grows: it tends to a constant set by the priors on the parameters ([[bayes-factors|Bayes Factors and Posterior Model Probabilities]], Corollary 2). The approximation also gives the probabilities themselves (Hastie et al., 2009, eq. 7.41):

$$\Pr(\text{model } m \mid \text{data}) \approx \frac{e^{-\mathrm{BIC}_m/2}}{\sum_{\ell} e^{-\mathrm{BIC}_\ell/2}}.$$

BIC charges $\log n$ per parameter where AIC charges 2, so it penalizes complex models more heavily whenever $n > e^2 \approx 7.4$ (Hastie et al., 2009, §7.7). With $\log 442 = 6.09$, BIC charges about three times as much per parameter as AIC on the diabetes data.

## The criteria on the diabetes data

The table gives the three criteria and the BIC probabilities for the best subset of each size from three to ten inputs, computed over all eleven best-of-size models; bold marks each criterion's minimum.

| Size | $C_p$ | AIC | BIC | BIC probability |
|---|---|---|---|---|
| 3 | 3,136.1 | 3,560.88 | 3,581.34 | 0.001 |
| 4 | 3,078.6 | 3,552.62 | 3,577.17 | 0.007 |
| 5 | 2,993.4 | 3,539.92 | **3,568.56** | 0.526 |
| 6 | **2,969.6** | **3,536.26** | 3,568.99 | 0.424 |
| 7 | 2,974.5 | 3,536.98 | 3,573.80 | 0.038 |
| 8 | 2,980.8 | 3,537.90 | 3,578.81 | 0.003 |
| 10 | 3,005.7 | 3,541.64 | 3,590.74 | 0.000 |

{{figure: criteria.svg | AIC, BIC and Cp (rescaled to AIC's units) for the best subset of each size, as differences from their minima; circles mark each minimum. AIC and Cp agree closely and choose six inputs. BIC's heavier penalty makes its curve rise faster to the right, and it chooses five, though five and six are nearly tied.}}

AIC and $C_p$ choose six inputs; BIC chooses five. The BIC probabilities show that the choice is close: 0.526 for the best five-input model and 0.424 for the best six, with every other model below 0.04 (Worked problem 2 computes them from the BIC column). These are probabilities among the eleven best-of-size models only, under equal prior probabilities and the large-sample approximation, so they are a rough guide; within those limits they say that the data do not distinguish five inputs from six.

## Adjusted R squared

**Adjusted $R^2$**, defined in [[multiple-linear-regression|Multiple Linear Regression]], replaces the RSS and the total sum of squares by their unbiased variance estimates:

$$R^2_{\text{adj}} = 1 - \frac{\mathrm{RSS}/(n - k - 1)}{\mathrm{TSS}/(n - 1)},$$

with $k$ the number of inputs. Maximizing it amounts to minimizing $\mathrm{RSS}/(n - k - 1)$, the estimated error variance. It penalizes complexity much more lightly than the other criteria: an input raises adjusted $R^2$ exactly when its $t$ statistic exceeds 1 in absolute value, while AIC, for large $n$, requires roughly $|t| > \sqrt{2}$ (Worked problem 1 proves both). On the diabetes data it chooses eight inputs, by a margin in the fourth decimal place (0.5086 against 0.5085 for seven). James et al. (2021, §6.1.3) note that despite its popularity it is not as well motivated in statistical theory as AIC, BIC and $C_p$.

## AIC and BIC: prediction against identification

AIC and BIC answer different questions. AIC aims at prediction: it estimates the in-sample error under log-likelihood loss, and choosing its minimum aims to make that error small. BIC aims at identification. If one of the candidates is the true model, the probability that BIC selects it approaches 1 as $n$ grows, a property called **consistency**, which AIC lacks; AIC tends to choose models that are too complex as $n$ grows. In finite samples, BIC often chooses models that are too simple, "because of its heavy penalty on complexity" (Hastie et al., 2009, §7.7, p. 235). Hastie et al. conclude that "there is no clear choice between AIC and BIC" (same page). [[bayesian-information-criterion|The Bayesian Information Criterion and the Laplace Approximation]] proves BIC consistent for normal linear models (its Theorem 2), computes exactly how often either criterion overfits or underfits between two nested models (Theorem 3), and sets out the trade-off in its section "Consistency and efficiency: AIC against BIC". The same page measures the trade-off with polynomials fitted to simulated blood pressures. With the true curve among the candidates, BIC chose it in all the datasets at 102,400 cases (median share over 30 seeds 1.000, interquartile range 1.000 to 1.000). With the truth outside the candidates, AIC's choices came closer to the best candidate than BIC's at 6,400 and 25,600 cases (median loss ratios 1.032 and 1.005 against 1.248 and 1.060), and BIC's came closer at 100 and 400. The simulation below compares the rules in a case where the truth is known and sparse.

All of these criteria need the number of parameters. That number is clear for least squares on fixed inputs and unclear for trees and other adaptive methods, for which estimating the effective number of parameters is very difficult, leaving cross-validation and the bootstrap as the methods of choice (Hastie et al., 2009, §7.11.1).

## Selecting by cross-validation

[[cross-validation|Cross-validation]] estimates prediction error directly on held-out data, makes fewer assumptions about the true model than the analytic criteria, and can be used where the degrees of freedom or the error variance are hard to pin down (James et al., 2021, §6.1.3). James et al. (same section) also record why the analytic criteria were once preferred: cross-validation used to be computationally prohibitive for many problems with large $p$ or large $n$, and with fast computers it rarely is.

For subset selection there is one requirement that is easy to miss. The search for the best subset uses the outcome, so it must be repeated inside each training part. Using the subsets found on all the data would let the held-out patients influence which inputs were chosen, the [[training-validation-and-test-sets|leakage]] that makes the estimate optimistic; James et al. (2021, §6.5.1) state that all aspects of model fitting, variable selection included, must use only the training observations. The procedure for each size $k$ (James et al., 2021, §6.1.1 and §6.1.3) is:

1. For each fold, find the best subset of size $k$ using only the other nine folds, fit it, and compute its mean squared error (MSE) on the held-out fold.
2. Average over the folds to estimate the error for size $k$.
3. Choose a size $\hat{k}$, then find the best subset of that size on all the data.

The method selects a size, not a particular set of inputs, and the best subset of a size can differ from fold to fold (James et al., 2021, §6.1.3). On the diabetes data the inputs mostly agree across folds: the five-input search found sex, BMI, BP, S3 and S5 in all ten training parts, the three-input search found BMI, BP and S5 in nine of ten, and the four-input search found BMI, BP, S1 and S5 in seven and BMI, BP, S3 and S5 in three.

With the ten folds of [[multiple-linear-regression|Multiple Linear Regression]]:

| Size | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| CV MSE | 3,915.9 | 3,239.7 | 3,203.8 | 3,123.4 | 2,974.0 | 2,978.7 | 2,987.4 | 2,956.9 | 2,980.9 | 2,985.2 |
| SE | 227.1 | 133.6 | 158.7 | 142.2 | 138.1 | 158.6 | 161.3 | 159.6 | 159.0 | 157.5 |

The intercept-only model has a cross-validated MSE of 5,944.6. The minimum is at eight inputs, 2,956.9, but every size from five to ten is within 31 of it, while the standard errors at those sizes run from 138.1 to 161.3. The curve is flat from five inputs on, and which point on a flat curve is lowest is decided mostly by noise.

## The one-standard-error rule

The **one-standard-error rule** turns a flat cross-validation curve, such as the diabetes curve from five inputs on, into a procedure: choose the simplest model whose estimated error is within one standard error of the minimum (Hastie et al., 2009, §7.10.1; James et al., 2021, §6.1.3). James et al. give the rationale that if a set of models appear "more or less equally good", one might as well choose the simplest; Hastie et al. (2009, §3.3.4, p. 61) say that the rule "acknowledges the fact that the tradeoff curve is estimated with error, and hence takes a conservative approach".

The **standard error** in the rule is that of the cross-validation estimate at the minimum, here estimated in the usual way as the standard deviation of the $K$ fold errors divided by $\sqrt{K}$. For eight inputs this is $504.7 / \sqrt{10} = 159.6$, so the threshold is $2{,}956.9 + 159.6 = 3{,}116.5$. The smallest size below it is five, with 2,974.0, and the rule chooses five inputs: sex, BMI, BP, S3 and S5, the model BIC chose.

{{figure: cv-one-se.svg | Ten-fold cross-validated MSE of the best subset of each size, with bars of one standard error, the search repeated within each training part. The minimum is at eight inputs; the one-standard-error rule picks the smallest model under the dashed line, five inputs.}}

**Example (the standard deviation in place of the standard error).** Setting the margin at one standard deviation of the fold errors, rather than one standard error, changes the choice. On the diabetes data that margin, 504.7, would set the threshold at 3,461.6 and choose two inputs, a model whose cross-validated error is 9.6% above the minimum. The standard deviation measures how much a single fold's error varies; the standard error measures how uncertain the average of the $K$ folds is, which is what the rule needs. The folds of one cross-validation are not independent, since every two training parts share most of their patients, so even the standard error understates that uncertainty ([[cross-validation|Cross-Validation]]). The rule is a heuristic with a reasonable scale, not a test of significance. [[regression-trees|Regression Trees]] finds that on the same data the rule would choose a three-leaf tree over the four-leaf minimum.

## The rules against a known truth

On real data the right answer is unknown; in a simulation it can be fixed in advance. The simulation draws $n = 60$ cases with ten normally distributed inputs, correlated with correlation $0.5^{|i - j|}$ between inputs $i$ and $j$, and an outcome

$$y = 3 x_1 + 1.5 x_2 + 2 x_5 + \varepsilon, \qquad \varepsilon \sim N(0, 3^2).$$

The true model has three inputs; the other seven are irrelevant, though correlated with the relevant ones. Its signal-to-noise ratio, the variance of $3x_1 + 1.5x_2 + 2x_5$ over the noise variance, is $21.25/9 = 2.36$. For each of 1,000 datasets (seed 742), best subset selection was run and a size chosen by each rule, with a new random division into ten folds for each dataset. Each chosen model's expected squared prediction error on new cases was computed exactly from the known distribution; the noise variance, 9, is the floor no model can beat. Every rule was applied to the same 1,000 independent datasets, so differences between rules are tested by paired tests across datasets, with Holm's correction over the family of 13 tests reported below (all 13 have corrected $p < 0.001$).

| Rule | Mean size | Exactly the true model | Mean prediction error |
|---|---|---|---|
| $C_p$ | 4.15 | 31.0% | 10.48 |
| AIC | 4.32 | 26.3% | 10.53 |
| BIC | 3.27 | 59.7% | 10.21 |
| Adjusted $R^2$ | 5.37 | 7.8% | 10.77 |
| 10-fold CV, minimum | 3.73 | 49.1% | 10.42 |
| 10-fold CV, one-SE rule | 2.57 | 44.6% | 10.75 |
| All ten inputs | 10 | | 11.03 |
| The true three inputs | 3 | | 9.63 |

{{figure: simulation-sizes.svg | How often each rule chose each model size over 1,000 simulated datasets in which the true model has three inputs (the bar at size three, the true size, is hatched and drawn in a contrasting color). Adjusted R squared, AIC and Cp lean toward too many inputs; the one-standard-error rule often drops the weakest true input and stops at two; BIC is right most often. Each panel's title gives the rule's mean prediction error (noise variance 9).}}

Four results stand out, each with the test behind it.

- **The light penalties overfit.** Adjusted $R^2$ averaged more than five inputs and found the true model in under 8% of datasets. AIC and $C_p$ averaged more than four, in line with AIC's tendency toward too many inputs.
- **BIC did best on both measures here.** It found the true model in 597 datasets, against 491 for the cross-validation minimum, the next most often (BIC alone was exact in 143 datasets, the cross-validation minimum alone in 37; exact McNemar test). Its mean prediction error was the lowest, 0.21 below the cross-validation minimum and 0.27 below $C_p$ (paired $t$-tests against each of the other five rules). The truth here is among the candidates and is sparse, the situation for which BIC's consistency speaks. Whether AIC would come out ahead with many small effects and no sparse truth was not measured in this simulation.
- **The one-standard-error rule underfit.** Its models were the simplest, and in 44.7% of datasets it stopped at two inputs, in 418 of those 447 by dropping $x_2$, whose coefficient of 1.5 is half the noise standard deviation (Worked problem 3 works out why). Its mean prediction error, 10.75, was 0.33 above that of the plain cross-validation minimum, 10.42 (paired $t$-test). It was not worse on every dataset: it chose a model with higher error than the minimum in 315 datasets, lower in 240, and the same model in 445.
- **Every rule beat the full model**, by between 0.26 (adjusted $R^2$) and 0.82 (BIC) in mean prediction error (paired $t$-tests), and none came close to the true model fitted directly, 9.63. With 60 cases, no rule could reliably separate a coefficient of 1.5 from noise with standard deviation 3.

Forward stepwise selection found a different model from best subset at some size in 39.3% of the datasets, so on these correlated inputs the two searches disagree often, although on the diabetes data they agree at every size but one.

## Selection and shrinkage

Subset selection makes a discrete choice: each input is in or out. Because the process is discrete, it often exhibits high variance (Hastie et al., 2009, §3.4): small changes in the data can change which inputs are chosen. Regularized methods such as [[ridge-and-lasso-regression|ridge regression and the lasso]] keep the inputs and shrink their coefficients continuously, with a single tuning parameter chosen by the same tools, cross-validation often with the one-standard-error rule. The lasso performs a form of selection itself by setting some coefficients exactly to zero.

Which approach predicts better depends on the problem, and part of one published comparison turned on how a method was tuned. Bertsimas et al. (2016), with best subset solved by mixed integer optimization, found in simulations that it generally predicted better than forward stepwise and the lasso, as Hastie, Tibshirani and Tibshirani (2020, §1.1) summarize them. Hastie et al. reran and extended those simulations. They report that neither best subset nor the lasso dominates: best subset generally did better at high signal-to-noise ratios and the lasso at low ones, with the crossover depending on the dimensions, the correlations and the pattern of coefficients, over ratios from 0.05 to 6 (their abstract and §3.5). In their two high-dimensional settings ($p = 1{,}000$ with $n = 50$ or 100), the point past which best subset beat the lasso "often does not come at all" before a ratio of 6 (§3.5). Their overall winner was neither: the relaxed lasso, a lasso with a second parameter that can undo part of its shrinkage, "provides altogether the top accuracy results" (§3.5). Best subset and forward stepwise performed "quite similarly throughout" (§3.5), and they trace the earlier gap to the tuning: forward stepwise had been tuned by AIC rather than by a separate validation set, and put on an equal footing it performed comparably (§3.5, from a conversation with Mazumder). They also caution that their solver had three minutes per problem and subset size, which may have made best subset underperform at high ratios in their largest settings (§3.5). The simulation on this page, at a ratio of 2.36, compared selection rules, not the lasso; how the lasso would fare on it was not measured here.

## After selection

### The chosen model's standard errors

A model chosen from many candidates on the same data cannot be reported as if it had been specified in advance. Its coefficients, standard errors and $p$-values are computed as though the inputs had been fixed, but the inputs were chosen because they fit well on these data. Hastie et al. (2009, §3.3.2, p. 60) warn that the standard errors printed for a model found by a search "are not valid, since they do not account for the search process", and point to the bootstrap. The coefficients of inputs that survive a selection tend to be too large in size, an instance of the [[training-validation-and-test-sets|winner's curse]], and their $p$-values too small. Honest uncertainty requires repeating the selection inside a [[bootstrap-method|bootstrap]], fitting the selected model to independent data, or the methods of [[selective-inference|Selective Inference and the Garden of Forking Paths]], which proves the winner's curse and gives selective intervals and sample splitting as repairs. How much wider honest intervals would be for the five-input diabetes model was not computed here.

### Estimating the chosen model's error

The minimum of a cross-validation curve is an optimistic estimate of the chosen model's error; [[cross-validation|nested cross-validation]] or a separate test set gives an honest one. The analytic criteria are no help here either, though in the opposite direction. In four simulated scenarios (k-nearest neighbors and best subset linear regression, each for regression and for classification; 100 training sets of 80 cases each), Hastie et al. (2009, §7.11.1) found that AIC overestimated the prediction error of its chosen model by 30% to 51% on average, with BIC similar, while 10-fold cross-validation overestimated it by 0% to 4%. In the same section they report that minimizing AIC, cross-validation or the bootstrap gave a model fairly close to the best available in those scenarios. A criterion can rank models well and still measure them badly. For trees, they add, cross-validation and the bootstrap can underestimate the true error by 10%, because the search for the best tree is strongly affected by the validation set, and only a separate test set gives an unbiased estimate.

### Choosing among model families

The same principles apply when the candidates are different methods. On the diabetes data, with the same ten folds, 10-fold cross-validated $R^2$ was 0.484 for the ten-input linear regression and 0.332 for the best pruned [[regression-trees|regression tree]], its pruning chosen inside each fold (both from [[regression-trees|Regression Trees]]), and 0.443 for a [[random-forests|random forest]] trying three inputs at each split ([[random-forests|Random Forests]]). On these folds the linear model predicts best; no test was made, and the ten folds of one cross-validation are not independent. Where several models are close, cross-validated error is one input to the choice; others are the cost of collecting the inputs, whether the predictions are plausible, and how the model will be explained and maintained. A model that predicts negative values for a quantity that cannot be negative, or that relies on a measurement unavailable at prediction time, should be rejected whatever its score.

## Terms used on this page

- **Adjusted $R^2$**: $R^2$ with the RSS and total sum of squares replaced by their unbiased variance estimates; maximized to choose a model.
- **AIC (Akaike's information criterion)**: $-2\log\hat{L} + 2d'$; an estimate of in-sample error under log-likelihood loss.
- **Best subset selection**: fitting every subset of the inputs and keeping the lowest-RSS model of each size.
- **BIC (Bayesian information criterion)**: $-2\log\hat{L} + (\log n)d'$; $-2$ times the log marginal likelihood, up to a term that does not shrink as $n$ grows.
- **Consistency** (of a selection rule): selecting the true model, when it is among the candidates, with probability tending to 1 as $n$ grows.
- **Forward and backward stepwise selection**: adding, or removing, one input at a time, keeping the change that most reduces, or least increases, the RSS.
- **In-sample error**: the expected squared error of the fitted values on new outcomes at the same inputs.
- **Mallows' $C_p$**: the training error plus the estimated optimism, $2d\hat{\sigma}^2/n$.
- **Model assessment**: estimating the error of the model finally chosen.
- **One-standard-error rule**: choosing the simplest model whose estimated error is within one standard error of the minimum.
- **Optimism**: the expected amount by which training error falls short of in-sample error.

## Worked problems

These problems were written for this page and extend it on the diabetes subsets and the simulation with a known truth. The script `tools/experiments/data-science/model-selection.py` computes and asserts every number in them.

**Problem 1 (each criterion as a threshold on the $t$ statistic).** *Show that adding one input to a least-squares model raises adjusted $R^2$ exactly when the input's $|t| > 1$, and lowers AIC exactly when $t^2$ exceeds a threshold near 2. Apply both to the step from the best seven inputs to the best eight, which adds S6.*

*Solution.* Let the smaller model have $d$ coefficients and residual sum of squares $\mathrm{RSS}_0$, and the larger one $d + 1$ coefficients and $\mathrm{RSS}_1$, with $D = \mathrm{RSS}_0 - \mathrm{RSS}_1 \ge 0$. The $F$ statistic for the added coefficient is $D / [\mathrm{RSS}_1/(n - d - 1)]$, and it equals the square of the coefficient's $t$ statistic (James et al., 2021, §3.2.2; the script confirms the identity on these data):

$$t^2 = \frac{D}{\mathrm{RSS}_1 / (n - d - 1)}.$$

- *Adjusted $R^2$* rises exactly when the estimated error variance falls, $\mathrm{RSS}_1/(n - d - 1) < \mathrm{RSS}_0/(n - d)$. Substituting $\mathrm{RSS}_0 = \mathrm{RSS}_1 + D$ and multiplying out, this is $\mathrm{RSS}_1 < (n - d - 1) D$, that is, $t^2 > 1$.
- *AIC* in the form $n \log(\mathrm{RSS}/n) + 2(d + 1)$ falls exactly when $n \log(\mathrm{RSS}_0/\mathrm{RSS}_1) > 2$. Since $\mathrm{RSS}_0/\mathrm{RSS}_1 = 1 + t^2/(n - d - 1)$, this is $t^2 > (n - d - 1)(e^{2/n} - 1)$, which tends to 2 as $n$ grows because $e^{2/n} - 1 \approx 2/n$.
- *BIC* falls exactly when $t^2 > (n - d - 1)(e^{(\log n)/n} - 1)$, which tends to $\log n$ by the same argument.

The best seven inputs are contained in the best eight, so the step adds one input, S6, with $d = 8$ and $n - d - 1 = 433$. Its $t^2$ is 1.059 ($|t| = 1.029$). That is above 1, so adjusted $R^2$ rises, from 0.50849 to 0.50856; it is below the AIC threshold of $433\,(e^{2/442} - 1) = 1.964$, so AIC rises, from 3,536.98 to 3,537.90; and it is far below the BIC threshold of 6.01 ($|t| > 2.45$). Written this way, the criteria differ only in how large a $t$ statistic they demand before admitting an input: about 1, $\sqrt{2}$ and $\sqrt{\log n}$, with $C_p$ behaving like AIC.

**Problem 2 (BIC probabilities from the BIC column).** *Compute the approximate posterior probabilities of the table from the BIC values.*

*Solution.* By the approximation of the BIC section, each model's weight is $e^{-\mathrm{BIC}_m/2}$, and only differences matter, so subtract the smallest BIC (five inputs) first. The differences are 0.43 for six inputs, 5.24 for seven, 8.61 for four, 10.25 for eight and 12.78 for three, with the others larger. The weights are $e^{-\Delta/2}$: 1 for five, $e^{-0.215} = 0.806$ for six, 0.073 for seven, 0.014 for four and smaller numbers for the rest. Dividing by their total gives 0.526 for five, 0.424 for six and 0.038 for seven, the column of the table. The ratio of two such probabilities, $e^{-\Delta/2}$, approximates the Bayes factor between the two models when their prior probabilities are equal, but only to within a factor that depends on the priors on the coefficients and does not vanish as $n$ grows ([[bayes-factors|Bayes Factors and Posterior Model Probabilities]], Corollary 2 and the paragraph after it). A factor near $1/0.806 = 1.24$ in favor of five inputs is weak evidence, and an order-one error in the approximation could reverse it, which is the sense in which the data do not distinguish five inputs from six.

**Problem 3 (why the one-standard-error rule dropped $x_2$).** *In the simulation, the one-standard-error rule stopped at two inputs in 447 of 1,000 datasets, 418 times by dropping $x_2$. Estimate how large $x_2$'s $t$ statistic typically is, and what threshold on it the rule behaved like.*

*Solution.* In the true three-input model with inputs $x_1, x_2, x_5$, the variance of $\hat{\beta}_2$ is $\sigma^2 [(X^{\mathsf{T}} X)^{-1}]_{22}$ for the centered inputs. For large $n$, $X^{\mathsf{T}} X / n$ is close to the inputs' covariance matrix $\Sigma$ by the law of large numbers, so the variance is about $\sigma^2 [\Sigma^{-1}]_{22} / n$. With correlations $0.5^{|i - j|}$, the three inputs have correlations 0.5 ($x_1, x_2$), 0.0625 ($x_1, x_5$) and 0.125 ($x_2, x_5$), and inverting gives $[\Sigma^{-1}]_{22} = 1.349$: the correlation with $x_1$ inflates the variance by about a third. With $\sigma = 3$ and $n = 60$ the standard error is about $3\sqrt{1.349/60} = 0.450$, so the expected $t$ statistic is about $1.5/0.450 = 3.33$. Treating $t$ as normal with mean 3.33 and standard deviation 1, the chance that $|t|$ falls below BIC's threshold $\sqrt{\log 60} = 2.02$ is about 0.095, and below AIC's $\sqrt{2}$ about 0.027. The one-standard-error rule dropped $x_2$ in 41.8% of datasets, as often as a threshold of about $|t| < 3.13$ would. In this setting the rule behaved like a test about one and a half times as strict as BIC, which is how it underfit. The calculation is approximate (it uses the large-sample variance and a normal $t$), and the threshold describes what the rule did here, not a property of the rule in general.

## Choosing and measuring are separate jobs

The data that choose a model cannot also certify it. The training error understates the in-sample error because each outcome helps fit its own prediction, by $2d\sigma^2/n$ on average for least squares at fixed inputs; $C_p$ and AIC, which add that amount back, are derived for a model fixed in advance; Hastie et al. state that the optimism of a model chosen as the best of many exceeds that penalty. Cross-validation estimates error on held-out data only if the search is repeated inside each fold, and the minimum of its curve is still optimistic for the model it picks. In Hastie et al.'s four simulated scenarios AIC chose models close to the best available and overstated their errors by 30% to 51% on average, and standard errors printed after a search are not valid. Ranking candidates and measuring the winner need different estimates, and the second needs data the choice did not touch: a nested cross-validation, a separate test set or a method built for inference after selection.

The Statistics collection's pages on [[prediction-error-and-model-choice|Prediction Error and Model Choice]] carry the theory. [[optimism-and-degrees-of-freedom|Optimism and Effective Degrees of Freedom]] proves the optimism identity for any fitting rule and measures the extra price of choosing; [[akaike-information-criterion|Akaike's Information Criterion, Derived]] derives AIC's penalty and proves it inconsistent; [[bayesian-information-criterion|The Bayesian Information Criterion and the Laplace Approximation]] proves BIC consistent and computes how often each criterion over- or underfits; [[cross-validation-theory|What Cross-Validation Estimates]] proves what a cross-validated error estimates; and [[selective-inference|Selective Inference and the Garden of Forking Paths]] builds valid intervals after selection. [[ridge-and-lasso-regression|Ridge and Lasso Regression]] replaces the discrete choice by continuous shrinkage, and [[regression-trees|Regression Trees]] chooses a tree's size by cost-complexity pruning and cross-validation.

## In Python

```python
import itertools
import numpy as np
from sklearn.datasets import load_diabetes

data = load_diabetes(scaled=False)
X, y, names = data.data, data.target, data.feature_names
n, p = X.shape

def rss(cols):
    A = np.column_stack([np.ones(n), X[:, cols]])
    r = y - A @ np.linalg.lstsq(A, y, rcond=None)[0]
    return r @ r

for k in range(1, p + 1):
    best = min(itertools.combinations(range(p), k), key=lambda c: rss(list(c)))
    r, d = rss(list(best)), k + 1                  # d coefficients, including the intercept
    aic = n * np.log(r / n) + 2 * (d + 1)
    bic = n * np.log(r / n) + np.log(n) * (d + 1)
    print(k, [names[j] for j in best], round(aic, 2), round(bic, 2))
# 5 ['sex', 'bmi', 'bp', 's3', 's5'] 3539.92 3568.56   (lowest BIC)
# 6 ['sex', 'bmi', 'bp', 's1', 's2', 's5'] 3536.26 3568.99   (lowest AIC)
```

scikit-learn's `LinearRegression` reports neither AIC nor BIC, and the formulas above take a line each; `LassoLarsIC` uses AIC or BIC to choose the lasso's penalty (scikit-learn 1.6.1 docstrings, the version the script ran with). The statsmodels package reports both for an ordinary least-squares fit, counting the intercept and slopes but not the variance as parameters (statsmodels developers, 2025); its log-likelihood includes the constant $n(1 + \log 2\pi)/2$ (statsmodels developers, 2026), so its values differ from those above by an amount that is the same for every model fitted to the same data and does not change the ranking. `sklearn.feature_selection.SequentialFeatureSelector` performs forward or backward stepwise selection, but it ranks inputs by cross-validated score (by default the estimator's own score over 5 folds) rather than by RSS, and it stops at a fixed number of inputs, by default half of them, or, with `tol` set, when the score improves by less than `tol` (scikit-learn developers, 2025b). For the one-standard-error rule, compute `scores.mean()` and `scores.std(ddof=1) / np.sqrt(K)` for each candidate from `cross_val_score`, and plot them with matplotlib's `errorbar`. The numbers on this page are computed by `tools/experiments/data-science/model-selection.py` in the site's repository, except the model-family comparison, which comes from `regression-trees.py` and `random-forests.py` in the same folder.

## References

- Akaike, H. (1973). Information theory and an extension of the maximum likelihood principle. In *Second International Symposium on Information Theory* (pp. 267–281). Cited from Hastie, Tibshirani and Friedman (2009).
- Bertsimas, D., King, A., and Mazumder, R. (2016). Best subset selection via a modern optimization lens. *The Annals of Statistics*, 44(2), 813–852. Cited from Hastie, Tibshirani and Tibshirani (2020).
- Efron, B., Hastie, T., Johnstone, I., and Tibshirani, R. (2004). Least angle regression. *The Annals of Statistics*, 407–499. Cited from scikit-learn developers (2025a).
- Furnival, G., and Wilson, R. (1974). Regression by leaps and bounds. *Technometrics*, 16, 499–511. Cited from Hastie, Tibshirani and Friedman (2009, §3.3.1).
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Page numbers follow the authors' corrected 12th printing (13 January 2017).
- Hastie, T., Tibshirani, R., and Tibshirani, R. (2020). Best subset, forward stepwise or lasso? Analysis and recommendations based on extensive comparisons. *Statistical Science*, 35(4), 579–592. Authors' preprint, arXiv:1707.08692v2 (29 July 2017), titled "Extended comparisons of best subset selection, forward stepwise selection, and the lasso"; sections and quotations follow it.
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer. Corrected printing of 21 June 2023.
- Schwarz, G. (1978). Estimating the dimension of a model. *The Annals of Statistics*, 6(2), 461–464. Cited from Hastie, Tibshirani and Friedman (2009, §7.7).
- scikit-learn developers (2025a). Diabetes dataset (`load_diabetes`). *scikit-learn 1.6.1 documentation*. https://scikit-learn.org/1.6/datasets/toy_dataset.html Accessed 24 December 2026.
- scikit-learn developers (2025b). SequentialFeatureSelector. *scikit-learn 1.6.1 documentation*. https://scikit-learn.org/1.6/modules/generated/sklearn.feature_selection.SequentialFeatureSelector.html Accessed 24 December 2026.
- statsmodels developers (2025). RegressionResults.aic and RegressionResults.bic. *statsmodels 0.15.0 documentation*. https://www.statsmodels.org/stable/generated/statsmodels.regression.linear_model.RegressionResults.aic.html Accessed 24 December 2026.
- statsmodels developers (2026). statsmodels/regression/linear_model.py, main branch. GitHub. https://github.com/statsmodels/statsmodels/blob/main/statsmodels/regression/linear_model.py Accessed 24 December 2026.
