---
title: Training, Validation, and Test Sets
summary: Why a model is judged on data it never saw, and how to divide data so that it can be. Parameters and hyperparameters; the jobs of training, validation and test data, worked on 442 diabetes patients; how much one holdout score varies; why the score that picks a winner is optimistic (choosing k, choosing among 1,023 input subsets); leakage, and the wrong way to select inputs reproduced on pure noise; stratified splits of 569 breast biopsies; choosing the sizes. Worked problems give an interval for one holdout score, the winner's optimism for normal scores, the leak from standardizing, and the hypergeometric spread of a test set.
tags: data science, model evaluation, train test split, validation set, test set, data leakage, overfitting
parent: evaluating-model-performance
---

Training data fit a model's parameters, validation data choose among models, and a test set used once estimates the chosen model's error. On 442 diabetes patients, one holdout estimate is noisy: a ten-input linear regression's test MSE on one 80/20 split has a standard error of about 13%, and over 2,000 random splits its standard deviation fell from 563 to 205 as the test set grew from 44 to 221 patients (and the training set shrank from 398 to 221). A score used for choosing is optimistic: over 1,000 splits, the chosen model's mean error on unused patients exceeded the score that chose it by 6.9% when choosing $k$ for nearest neighbors and by 9.3% when choosing among 1,023 input subsets (paired tests, $p < 10^{-20}$). Selecting the 100 of 5,000 pure-noise inputs most correlated with the class before 5-fold cross-validation gave a mean reported error of 0.013 over 100 simulated datasets of 50 cases (true error 0.5). Limits: each real-data experiment uses one dataset, and every split reuses its cases, so the spreads describe that dataset under resplitting, not new samples.

A linear regression on ten baseline measurements, fitted to all 442 patients of a diabetes study, predicts their disease progression a year later with a mean squared error (MSE) of 2,860. That number describes how well the model fits the patients it was built from. A doctor using the model wants something else: how far off it will be for the next patient, who was not among the 442. The two numbers differ, and the gap grows with the flexibility of the model. In [[bias-variance-tradeoff|The Bias-Variance Tradeoff]], degree-12 polynomials fitted to 20 noisy points from a smooth curve had an average training error of 0.0316, about a third of the noise variance of 0.09, and an expected error on new points of about 0.707, nearly eight times it.

The remedy is to keep some of the data away from the model while it is built and to measure its error on that data afterward. Such **held-out** data give an honest estimate only while nothing about them has shaped the model: not the fitting, not the choice among models, and not any step of preparing the data. Even then the estimate is an average over a finite set of cases, with a sampling error of its own.

This page assumes training and test error from [[introduction-to-supervised-learning|Introduction to Supervised Learning]], nearest-neighbor regression from [[k-nearest-neighbors|K-Nearest Neighbors]] and the mean squared error from [[regression-loss-functions|Regression Loss Functions]]. It is the site's home of the division of data into training, validation and test sets, of the standard error of a holdout MSE, of selection optimism measured on held-out data, of leakage and of stratified splits. It follows Hastie, Tibshirani and Friedman (2009, §7.2 and §7.10.2). The examples use the diabetes study of Efron, Hastie, Johnstone and Tibshirani (2004), also used in [[introduction-to-regression|Introduction to Regression]], and the breast cancer biopsies of [[binary-classification-metrics|Binary Classification Metrics]] (Wolberg, Mangasarian, Street and Street, 1993).

## Parameters, hyperparameters and decisions

Fitting a model means estimating its **parameters** from data: the intercept and slopes of a [[multiple-linear-regression|linear regression]], the split points of a [[regression-trees|regression tree]], the weights of a neural network. The fitting algorithm chooses them to make some loss small on the data it is given.

Many methods also have settings the fitting algorithm does not choose. The number of neighbors $k$ in nearest-neighbor regression, the degree of a polynomial, the depth of a tree and the strength of a penalty are **hyperparameters** (also called tuning parameters). Changing one changes the flexibility of the model, and the training error cannot set it, because the training error prefers the most flexible option: $k = 1$, the highest degree, the deepest tree.

Beyond hyperparameters, an analysis makes other decisions: which inputs to include, how to transform them, whether to use a linear model or a forest. All of them are choices among candidate models. Hastie, Tibshirani and Friedman (2009, §7.2, p. 222) separate two goals that held-out data serve. **Model selection** estimates the performance of different models in order to choose one. **Model assessment**, once a final model is chosen, estimates its prediction error on new data. The two goals need separate data, because a score used to choose a model is no longer an honest estimate of that model's error; the section on the winner's curse below measures by how much.

## Three roles for data

When data are plentiful, Hastie et al. (2009, §7.2, p. 222) recommend dividing them at random into three parts:

- The **training set** is used to fit each candidate model, that is, to estimate its parameters.
- The **validation set** is used to estimate the prediction error of each candidate, so that one can be chosen: a value of $k$, a set of inputs, a type of model.
- The **test set** is used once, at the end, to estimate the error of the chosen model.

They put the rule for the test set this way: it "should be kept in a 'vault,' and be brought out only at the end of the data analysis" (p. 222). They call a split of 50% for training and 25% each for validation and testing "typical", and they say it is difficult to give a general rule for the sizes, because the right numbers depend on the signal-to-noise ratio in the data and on the training sample size (p. 222).

### A worked three-way split

The 442 diabetes patients are split at random (seed 742) into 265 for training, 89 for validation and 88 for testing, 60%, 20% and 20%. The model is [[k-nearest-neighbors|nearest-neighbor regression]] on two inputs, body mass index (BMI) and the serum measurement S5, standardized with the means and standard deviations of the training part: a new patient's progression is predicted by the average of the $k$ training patients closest to it in those two measurements. The hyperparameter $k$ is chosen on the validation set.

| $k$ | Validation MSE | Test MSE |
|---|---|---|
| 1 | 7,932.8 | 6,197.1 |
| 5 | 4,315.8 | 3,844.5 |
| 10 | 3,898.2 | 3,486.4 |
| 20 | 3,760.5 | 3,219.7 |
| 50 | 3,980.4 | 3,347.2 |
| 100 | 4,219.0 | 3,479.4 |

Over every $k$ from 1 to 100, the validation error is lowest at $k = 20$, 3,760.5, with no tie (the next lowest is 3,804.1, at $k = 14$), so $k = 20$ is chosen. The table shows the test column only to make a point; in a real analysis it would stay sealed until this choice was made.

The two columns disagree at every $k$. The validation MSE lies above the test MSE at all 100 values, by between 178 (at $k = 4$) and 1,736 (at $k = 1$): these 89 validation patients are predicted worse than these 88 test patients by every model in the sweep. Neither number is wrong. Each is an average over fewer than 90 patients, with a sampling error that the next section measures. The test curve happens to be lowest at $k = 19$, at 3,198.9, close to the validation choice.

Once $k$ is chosen, the training and validation parts can be combined, the model refitted on all 354 patients with $k = 20$, and the test set used once. Its test MSE is 3,431.2, a root mean squared error (RMSE) of 58.6 progression units. That is the number to report. It is higher than the 3,219.7 of the model fitted to 265 patients, although a larger training set usually helps; on the same 88 test patients the difference, 211.5, is not significant (paired t-test over patients, $p = 0.115$).

## The noise in one holdout estimate

A test MSE is an average of squared errors over the test cases, and like any average of a few noisy values it has a standard error. If the test set holds $m$ cases whose squared errors $e_1^2, \dots, e_m^2$ have standard deviation $s$, then, treating the test cases as independent draws scored by a fixed fitted model, the standard error of their mean is approximately

$$\operatorname{SE}(\widehat{\mathrm{MSE}}) \approx \frac{s}{\sqrt{m}}.$$

In words: the uncertainty shrinks with the square root of the number of test cases and grows with the spread of the individual errors. For one 80/20 split of the diabetes data, a linear regression on all ten inputs has a test MSE of 2,745.3 on 88 patients. The squared errors have a standard deviation of 3,460.8, larger than their mean, because a few patients are predicted badly and squaring magnifies their errors. The standard error is $3{,}460.8 / \sqrt{88} = 368.9$, about 13% of the estimate. The same standard error, computed over the questions of a benchmark, is derived in [[standard-errors-for-benchmark-scores|Standard Errors for Benchmark Scores]], and it is the first of the practices that [[a-statistical-approach-to-model-evaluations|Adding Error Bars to Evals]] recommends, with a clustered version for questions that come in related groups.

The formula captures only part of the uncertainty: which cases happened to land in the test set. A second source is which cases happened to land in the training set, since a different training sample gives a different fitted model. Repeating the whole split many times shows both together. The table summarizes 2,000 random splits of the 442 patients at each of four test fractions, with the same ten-input linear regression.

| Test fraction | Test cases | Training cases | Mean test MSE | SD across splits | 10th to 90th percentile |
|---|---|---|---|---|---|
| 10% | 44 | 398 | 3,006.2 | 562.7 | 2,302 to 3,782 |
| 20% | 88 | 354 | 3,031.3 | 382.1 | 2,554 to 3,526 |
| 33% | 147 | 295 | 3,034.2 | 277.8 | 2,683 to 3,396 |
| 50% | 221 | 221 | 3,080.8 | 205.1 | 2,819 to 3,358 |

{{figure: holdout-spread.svg | Test MSE of the same linear regression over 2,000 random splits of the 442 diabetes patients. With 44 test patients the estimate ranges from below 2,000 to above 4,500; with 221 it is much tighter, but its center has moved up, because each model was fitted to only 221 patients.}}

Two effects pull in opposite directions. A larger test set makes the estimate less variable: the standard deviation falls from 562.7 to 205.1 as the test set grows from 44 to 221 patients, a factor of 2.74, somewhat more than the factor of 2.24 that $1/\sqrt{m}$ alone predicts. One plausible contributor, the site's reading and not separated in this experiment, is that the test cases are drawn without replacement from only 442 patients, so a test set of half the patients varies less than independent draws would: the finite-population correction alone would predict a factor of $\sqrt{398/44} = 3.0$, and the observed 2.74 lies between the two predictions. A larger test set also means a smaller training set, and a model fitted to fewer cases is worse, so the estimate describes a worse model than the one that will be used: the mean rises from 3,006.2 to 3,080.8 (Welch t-test over the two sets of 2,000 splits, $p = 2.7 \times 10^{-8}$). The second effect is small here, a rise of 2.5%, because a linear model with eleven coefficients is already well estimated from 221 patients; for flexible models with steeper learning curves it can be larger. These two effects are the tradeoff behind every choice of split ratio, and behind the number of folds in [[cross-validation|Cross-Validation]], which uses every case for testing once. For $K$-fold cross-validation on independent draws the second effect is exact: [[cross-validation-theory|What Cross-Validation Estimates]] proves that the estimate's expectation is the expected error of a model fitted to $n - n/K$ cases (its Theorem 3).

On a dataset of this size, a single 80/20 split pins down a model's error only to within about 13%, one standard error. With 100,000 cases the same split would give 20,000 test cases and, if the squared errors had the same spread, a standard error about fifteen times smaller ($\sqrt{20{,}000/88} = 15.1$). The question of sizes is mainly a small-data problem. The question of what the held-out cases were used for is not.

## The winner's curse

A validation score that is used to choose among models is an optimistic estimate of the chosen model's error. The reason is selection. Each candidate's validation error is its true error plus noise. The candidate with the smallest validation error tends to be one whose noise happened to be favorable, and that luck does not carry over to new data. [[selective-inference|Selective Inference and the Garden of Forking Paths]] proves that the winner's score is optimistic on average whenever each candidate's score is unbiased, however the scores depend on one another (its Theorem 1). [[empirical-risk-minimization|Empirical Risk Minimization]] proves the same of training errors for a bounded loss (its Theorem 2): the rule chosen for the smallest training error understates its error on new data, on average.

The nearest-neighbor example of the worked split shows the effect when it is repeated over 1,000 random 60/20/20 splits of the 442 diabetes patients. In each split, $k$ from 1 to 100 is chosen as the value with the smallest validation MSE, and the chosen model is then scored on the test set.

| Quantity, averaged over 1,000 splits | MSE |
|---|---|
| Validation MSE of the chosen $k$ | 3,197.2 |
| Test MSE of the chosen $k$ | 3,416.9 |

The chosen model's error on the test patients exceeds the validation score that chose it by 219.7 on average, 6.9% of that score (paired t-test over the 1,000 splits, $p = 4.5 \times 10^{-24}$). The optimism is an average, not a rule for each split: the test MSE was the higher of the two in 61.9% of splits. The chosen $k$ itself wanders: its median is 21, but the middle 80% of choices run from 9 to 67. The validation curve of the worked split shows why noise can move the choice so far: it is shallow near its minimum, 3,760.5 at $k = 20$, and the next lowest value, 3,804.1, is at $k = 14$, six steps away.

The optimism grows with the number of candidates compared. [[optimism-and-degrees-of-freedom|Optimism and Effective Degrees of Freedom]] makes this exact in a small case, in its section "The price of choosing": one input chosen as the best of ten pure-noise inputs costs 3.80 degrees of freedom, not 1. Choosing one value of $k$ from a smooth curve is a mild search. A harsher one compares all 1,023 non-empty subsets of the ten diabetes inputs. Suppose an analyst does this the wrong way, fitting each subset by least squares on a training set of 265 patients and choosing the subset with the lowest error on the 88-patient test set. To see what that costs, a third group of 89 patients is kept untouched, and the whole procedure is repeated over 1,000 random splits.

| Model | Mean MSE on the set used to choose | Mean MSE on untouched data |
|---|---|---|
| Subset chosen by test error | 2,891.6 | 3,159.5 |
| All ten inputs, no choice made | 3,058.1 | 3,048.5 |

{{figure: choosing-by-test.svg | Each point is one of 1,000 random splits. The input subset with the lowest error on the test set (horizontal axis) is scored on untouched patients (vertical axis). Two thirds of the points (66.9%) lie above the diagonal: the error that made the subset look best does not hold up.}}

On the data used to choose it, the winning subset looks 5.4% better than the full model. On untouched data it is 3.6% worse, by 110.9 on average (paired t-test over the 1,000 splits, $p = 7.9 \times 10^{-36}$), and it beats the full model in only 38.9% of the splits. The reported error of the winner, 2,891.6, falls short of its error on untouched patients by 267.9, or 9.3% of the reported value (paired t-test over the 1,000 splits, $p = 9.4 \times 10^{-41}$). The chosen subsets had a median of six inputs, ranging from two to ten. The full model, which involved no choice, is scored honestly by either set: 3,058.1 against 3,048.5. Every split in these experiments reuses the same 442 patients, so each test treats the random split as its unit and describes how this dataset behaves under resplitting, not how a new sample would.

This is why the test set is used once. Hastie et al. (2009, §7.2, p. 222) state the consequence: if the test set is used repeatedly to choose the model with the smallest test-set error, the chosen model's test-set error "will underestimate the true test error, sometimes substantially." Once a test set has influenced a decision, it has become a validation set, and an honest estimate needs fresh data. The influence does not have to be formal. Looking at test results, adjusting the model and looking again is the same search, carried out by hand.

Cawley and Talbot (2010) measure the same kind of optimism one level up, in the choice of hyperparameters by cross-validation. They report that the effects of overfitting the model selection criterion "are often of comparable magnitude to differences in performance between learning algorithms" (Abstract). In one of their experiments, kernel ridge regression with two hyperparameters on thirteen benchmark datasets, choosing the hyperparameters once on all the data and then cross-validating gave an optimistic error estimate on all thirteen, significantly (by more than twice its standard error) on eleven, compared with repeating the choice inside each fold (§5.3, pp. 2102–2103). By the same mechanism, the site infers, the best results published on a public benchmark that many groups have tuned against carry some selection optimism; no experiment here measures how much.

## Leakage: when held-out data is not held out

**Leakage** is any route by which information from the held-out cases reaches the model before it is evaluated. The split may be made correctly and the evaluation still contaminated, because some step before the split looked at all the data.

### The wrong way to select inputs

Hastie et al. (2009, §7.10.2, pp. 245–247) describe a mistake that they "have seen ... committed many times in published papers in top rank journals" (p. 247). A study has 50 cases in two equal classes and 5,000 measured inputs, as in a gene-expression experiment. The analysis keeps the 100 inputs most correlated with the class, builds a classifier on those 100, and estimates its error by cross-validation. The flaw is the order of the steps: the 100 inputs were chosen using all 50 cases, including the ones each fold later holds out.

The consequences can be measured when the truth is known. In the simulation below (100 datasets, seed 742), all 5,000 inputs are pure noise, standard normal and independent of the class, so no classifier can do better than an error rate of 0.5. The classifier is the 1-nearest-neighbor rule on the 100 selected inputs, and the error is estimated by 5-fold [[cross-validation]].

| Procedure | Mean cross-validated error | 10th to 90th percentile |
|---|---|---|
| Inputs selected once, from all 50 cases | 0.013 | 0.00 to 0.04 |
| Inputs selected again inside each training fold | 0.531 | 0.42 to 0.64 |

{{figure: leakage.svg | Cross-validated error of a 1-nearest-neighbor classifier on inputs that carry no information about the class (true error 0.5), over 100 simulated datasets. Choosing the inputs before splitting into folds reports almost perfect accuracy; choosing them inside each fold reports the truth.}}

Done the wrong way, cross-validation reports an error of 1.3% for a classifier that is guessing; the wrong way gave the lower estimate on all 100 datasets (Wilcoxon signed-rank test over the datasets, $p = 3.8 \times 10^{-18}$). Hastie et al. (2009, p. 245) report an average of 3% over 50 simulations of the same setting. The mechanism is visible in the held-out folds. Among 5,000 noise inputs, the 100 most correlated with the class across all 50 cases are correlated with it partly because of the cases that end up in each held-out fold. Measured on the 10 held-out cases of the first fold, the selected inputs' correlation with the class averaged 0.369 over the 100 datasets, with the sign that made them look useful in selection, rather than the 0 that pure noise should give; Hastie et al. (p. 245) report correlations averaging about 0.28 in their example. When the inputs are chosen afresh from the 40 training cases of each fold, the correlation on the first fold's held-out cases averages 0.000.

The rule Hastie et al. (2009, p. 246) draw is general: with a multistep procedure, cross-validation must be applied to the entire sequence of steps, and cases must be left out before any selection or filtering step is applied. Ambroise and McLachlan (2002) found the same bias in published gene-expression work. In their section "Previous Results", they set test errors that Xiong et al. had reported for Fisher's discriminant rule on three genes, selected using all the tissue samples, 10.7% on a colon cancer dataset and 0% on a leukemia dataset, against their own estimates of about 15% and about 5% when cross-validation or the bootstrap was carried out outside the selection. On the colon data with the class labels randomly permuted, so that no gene carried information, their support vector machine with genes selected by recursive elimination still had an average internal leave-one-out error (genes selected once, from all the samples) close to zero for a subset of 128 genes, over 20 permutations, while 10-fold cross-validation and the .632+ bootstrap with the selection repeated gave between 0.40 and 0.45 (Discussion, Figure 5). [[feature-selection|Feature Selection]], in the Information Retrieval collection, applies the same rule to the selection of words for text classification.

Hastie et al. (2009, pp. 246–247) note one qualification. An unsupervised screening step, such as keeping the 1,000 inputs with the highest variance across all 50 cases, can be done before cases are left out: "Since this filtering does not involve the class labels, it does not give the predictors an unfair advantage."

### Other common forms of leakage

Each of the following is a route by which the held-out cases, or information that would not exist at prediction time, reach the model:

- **Preprocessing fitted on all the data.** Standardizing inputs, filling in missing values or fitting a dimension-reduction step on the full dataset lets the held-out cases shape the transformation. For standardization, a step that does not use the outcome, Worked problem 3 measures the effect on the diabetes data and finds it small; fitting each step on the training part only, as a scikit-learn pipeline does inside cross-validation, removes the question.
- **Duplicates and related cases.** If the same patient, document or image appears in both parts, or several records come from the same person, the test set measures recall of familiar cases. Splitting by group (all of a patient's records on one side) prevents it.
- **Time.** A model meant to forecast the future must be tested on cases that come after its training cases. A random split of time-ordered data lets the model learn from the future.
- **Inputs that encode the outcome.** A variable recorded after the outcome, or as a consequence of it, can make a model look excellent and be useless when deployed, because it will not be available at prediction time.

## Making the parts alike

Random assignment makes the training, validation and test sets samples from the same population, which is what entitles the test error to describe new cases from that population. With small sets, chance can still make them unlike each other. The breast cancer data have 212 malignant masses among 569 (37.3%). Over 1,000 random 90/10 splits, the share of malignant masses in the 57-case test set ranged from 17.5% to 54.4%, and in the middle 80% of splits from 29.8% to 43.9%; Worked problem 4 derives that spread exactly. A **stratified** split draws each class separately in proportion to its size, so every one of the 1,000 stratified test sets had 21 malignant masses, 36.8%. In scikit-learn 1.6.1, `cross_val_score` given an integer number of folds uses stratified folds, without shuffling, whenever the estimator is a classifier and the outcome is binary or multiclass, while `train_test_split` stratifies only when given `stratify=y` (scikit-learn developers, 2025a, 2025b).

Random assignment cannot fix a sample that is unlike the population where the model will be used. If the 442 patients were all from one clinic, any split of them estimates performance at that clinic. The precision of a classifier, which depends on how common the positive class is, is the clearest case: [[binary-classification-metrics|Binary Classification Metrics]] shows how a test set with an unrealistic prevalence misstates it.

## Choosing the sizes

No ratio is correct for every problem, but the experiments above show what each part of a split has to support.

- **The test set** needs to be large enough that its standard error, roughly $s/\sqrt{m}$, is small compared with the differences that matter. For a loss between 0 and 1, such as an error rate, [[concentration-inequalities|Concentration Inequalities: Hoeffding and Bernstein]] gives bounds that hold at every sample size, and so test sizes that guarantee a precision with a stated probability rather than approximate it. With a few hundred cases this takes a large share of the data; with hundreds of thousands, a small share is enough.
- **The training set** should be large enough that the model fitted to it is close to the one that would be fitted to all the data. For the ten-input linear model above, the mean holdout MSE rose only 2.5% when the training set fell from 398 to 221 patients; for a flexible model the training set may need most of the data. For a finite class of classification rules, [[pac-learning|PAC Learning and Finite Hypothesis Classes]] bounds the number of examples needed in terms of the logarithm of the number of rules.
- **The validation set** must support the comparisons made on it. The more candidates are compared, the more selection optimism it absorbs: 6.9% for one $k$ among 100 against 9.3% for one subset among 1,023 in the experiments above, though those two searches also differ in model and in how alike their candidates are.

Fixed ratios such as the 60/20/20 used here, or the 50/25/25 that Hastie et al. (2009, p. 222) call typical, are conventions rather than results. Which ratio minimizes the error of the reported estimate, combining the falling variance and the rising bias of the spread table, was not measured here. When the data are too few for three useful parts, which is often, the validation step is done instead by resampling the training data, by [[cross-validation]] or the [[bootstrap-method|bootstrap]], or by an analytic estimate such as AIC or BIC, as in [[model-selection|Model Selection]]; Hastie et al. (2009, §7.2, p. 223) describe the methods of their chapter as approximating the validation step in these two ways. [[akaike-information-criterion|Akaike's Information Criterion, Derived]] and [[bayesian-information-criterion|The Bayesian Information Criterion and the Laplace Approximation]] derive the two criteria and what each promises. A test set is still kept back for the final assessment whenever the data allow it. When there are no decisions to make, because the model has no hyperparameters and no inputs to choose, a training and test split is enough.

More training data does not, as a rule, raise the risk of overfitting. Overfitting is a model fitting the noise of its particular sample, and the variance part of the error, which measures it, shrinks as the sample grows: in [[bias-variance-tradeoff|The Bias-Variance Tradeoff]], quadrupling the training set from 20 to 80 points cut the degree-12 polynomial's variance from 0.6165 to 0.0163. Exceptions have been observed near the interpolation threshold, where the number of training cases approaches the most a model can fit exactly. For deep networks trained to completion, Nakkiran et al. (2020, §7) report a range of model sizes in which four times as many training samples did not improve test error (five-layer convolutional networks on CIFAR-10 with 20% label noise), and settings in which more samples raised it (Transformer translation models on IWSLT'14). They observe these effects most strongly when the training labels are noisy (§2; also §8), and they did not observe more data hurting when optimal early stopping was used (§8). The effect is a form of the double descent that [[uniform-convergence|Why Classical Bounds Do Not Explain Deep Networks]] reproduces. The usual cost of a larger training set is paid elsewhere: in a smaller, noisier test set and in longer fitting times.

## Terms used on this page

- **Data leakage**: any route by which information from the held-out cases reaches the model before it is evaluated.
- **Double descent**: test error that falls, rises near the interpolation threshold and falls again as model size, training time or sample size grows.
- **Held-out data**: cases kept away from every step that builds a model, used to estimate its error.
- **Holm's correction**: a step-down adjustment of several p-values that controls the chance of any false rejection among them.
- **Hyperparameter** (tuning parameter): a setting the fitting algorithm does not choose, such as $k$ in nearest neighbors.
- **Interpolation threshold**: the point at which the number of training cases is near the most a model can fit exactly.
- **Model assessment**: estimating the prediction error of a chosen model on new data.
- **Model selection**: estimating the performance of candidate models in order to choose one.
- **Parameter**: a quantity the fitting algorithm estimates from the training data, such as a regression slope.
- **Selection optimism** (winner's curse): the amount by which the score that chose a model understates that model's error on new data.
- **Standard error**: the standard deviation of an estimate over repeated samples; for a mean of $m$ independent values, $s/\sqrt{m}$.
- **Stratified split**: a split that draws each class separately in proportion to its size.
- **Training, validation and test sets**: the parts of the data used to fit candidates, to choose among them, and to estimate the chosen model's error once.
- **Welch t-test**: a two-sample t-test that does not assume equal variances.

## Worked problems

The problems extend the article on its two datasets. The article's script asserts every number in them.

**Problem 1 (an interval for one holdout score, and the test set it would take to tighten it).** The single 80/20 split gave a test MSE of 2,745.3 on 88 patients, with squared errors of standard deviation 3,460.8. Give an approximate 95% interval for the model's error, and the number of test patients needed for a standard error of 5% of the estimate.

*Solution.* With the fitted model held fixed, the 88 squared errors are independent draws, and their mean is approximately normal by the central limit theorem, so the interval is $2{,}745.3 \pm 1.96 \times 368.9$, from 2,022 to 3,468. It describes the error of this fitted model on new patients from the same population; it leaves out the second source of variation in the spread table, the choice of training patients. Because the standard error is $s/\sqrt{m}$, the relative standard error is $(s/\widehat{\mathrm{MSE}})/\sqrt{m}$, and here $s/\widehat{\mathrm{MSE}} = 1.26$. A relative standard error of 5% needs $\sqrt{m} = 1.26/0.05$, that is $m = 636$ test patients, more than the whole study. The ratio 1.26 is large because squared errors are skewed: a few badly predicted patients dominate their spread. For an error rate $p$ the per-case losses are 0 or 1, and the same ratio is $\sqrt{(1 - p)/p}$: 3.0 at $p = 0.1$, so a small error rate needs an even larger test set for the same relative precision.

**Problem 2 (why the winner's score is optimistic, and by how much).** Prove that the validation score of the chosen model is optimistic on average, and compute the optimism when $K$ equally good candidates have independent normal validation errors with standard deviation $\tau$.

*Solution.* Let candidate $k$ have true error $\mu_k$ and an unbiased validation score $V_k$, so $\mathbb{E}[V_k] = \mu_k$, and let $W$ be the candidate with the smallest score. Then

$$\mathbb{E}[V_W] = \mathbb{E}\bigl[\min_k V_k\bigr] \le \min_k \mathbb{E}[V_k] = \min_k \mu_k \le \mathbb{E}[\mu_W].$$

The first inequality holds because $\min_k V_k \le V_j$ for every $j$, so its expectation is at most every $\mu_j$; the second because $\mu_W$ is one of the $\mu_k$. The winner's score is therefore no larger, on average, than its true error, whatever the dependence between the scores; [[selective-inference|Selective Inference and the Garden of Forking Paths]] proves the same result for the largest of several scores (its Theorem 1). For the size, suppose all $\mu_k$ equal $\mu$ and $V_k = \mu + \tau Z_k$ with independent standard normal $Z_k$. Then $\min_k V_k = \mu - \tau \max_k Z_k$, and the optimism is $\tau\, \mathbb{E}[\max_k Z_k]$. The maximum of $K$ standard normals has density $K \varphi(z) \Phi(z)^{K - 1}$, where $\varphi$ and $\Phi$ are the standard normal density and distribution function, and integrating $z$ against it numerically gives:

| $K$ | 2 | 10 | 100 | 1,023 |
|---|---|---|---|---|
| $\mathbb{E}[\max_k Z_k]$ | 0.5642 | 1.5388 | 2.5076 | 3.2480 |

For $K = 2$ the value is exactly $1/\sqrt{\pi}$. The optimism grows only slowly with the number of candidates, never more than $\sqrt{2 \ln K}$ (3.72 at $K = 1{,}023$), as [[selective-inference|Selective Inference and the Garden of Forking Paths]] proves in its Theorem 2, but it grows without limit. For equally correlated normal scores with correlation $\rho$ the optimism is $\sqrt{1 - \rho}$ times the independent value: writing $Z_k = \sqrt{\rho}\, U + \sqrt{1 - \rho}\, W_k$ with independent standard normal $U$ and $W_k$ gives $\max_k Z_k = \sqrt{\rho}\, U + \sqrt{1 - \rho}\, \max_k W_k$, and $U$ has mean 0 (the same Theorem 2 states this case).

Applied to the subset search of the winner's curse section, with $\tau$ near the 369 of Problem 1, the independent formula would predict an optimism of about $3.25 \times 369 \approx 1{,}200$, far above the measured 267.9. Two of the formula's assumptions fail there, and in the site's reading they account for the gap, although no experiment here separates them. The formula assumes all $K$ candidates are equally good, but most of the 1,023 subsets are worse than the best and would rarely win, so the effective number of contenders is smaller. And the subsets share most of their inputs, so their test errors move together, which by the correlated case above shrinks the optimism. Estimating an effective number of independent, equally good contenders from the subsets' true errors and correlations, and checking the corrected prediction against 267.9, would test that reading.

**Problem 3 (how much does standardizing on all the data leak?).** Preprocessing that does not use the outcome can still leak, since it lets the held-out inputs shape the transformation. Measure the effect for nearest-neighbor regression with $k = 20$ on standardized BMI and S5, over 1,000 random 80/20 splits of the diabetes patients, by standardizing once with the training part's means and standard deviations and once with all 442 patients'.

*Solution.* The mean test MSE is 3,292.2 with the training part's scaling and 3,293.6 with the whole dataset's: the leaky version is not better on average; it is worse by 1.4 (paired t-test over the 1,000 splits, $p = 0.037$, or 0.073 after Holm's correction over the seven tests this page reports). Holm's correction multiplies the smallest of the seven p-values by 7, the next by 6, and so on, keeping the adjusted values in order; [[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]] derives it. Split by split the two differ by between $-23.3$ and $+28.0$ (10th to 90th percentile), and in 41 splits they are identical. The leak changes which training patients count as nearest, because the scale of each input shifts slightly when the test patients are included, but it carries no information about the test patients' outcomes, so it does not make their predictions systematically better. Contrast the input selection of the leakage section, which used the outcome and turned a true error of 0.5 into a reported 0.013. Fitting every step on the training part costs nothing and removes the question, but the size of the error from not doing so depends on whether the step sees the outcome; this problem measures one outcome-blind step, on one dataset.

**Problem 4 (the chance spread of an unstratified test set).** In the breast cancer data, the malignant share of a random 57-case test set from the 569 biopsies (212 malignant) ranged from 17.5% to 54.4% over 1,000 random splits, with the middle 80% from 29.8% to 43.9%. Derive the distribution exactly.

*Solution.* A random test set of 57 is a sample without replacement, so the number of malignant masses in it is hypergeometric, with mean $57 \times 212/569 = 21.24$ (a share of 37.3%) and variance $57 \cdot \tfrac{212}{569} \cdot \tfrac{357}{569} \cdot \tfrac{569 - 57}{569 - 1}$, a standard deviation of 3.47 masses or 6.1 percentage points. The probability of 16 or fewer malignant masses is 0.084 and of 26 or more is 0.110, so 80.6% of random test sets hold 17 to 25, shares of 29.8% to 43.9%, the range between the simulation's 10th and 90th percentiles. (The exact 90th percentile of the distribution is 26, since $P(X \le 25) = 0.890$.) A stratified split removes this spread entirely, which matters most when the class of interest is rare: the same calculation for a class of 11 masses in 569 (1.9%) leaves a random 57-case test set with no positive case at all with probability 0.31.

## Honest only until used for a choice

Held-out data measure a model honestly only while no step that used their outcomes has touched them, and even then only to within their sampling error. The noise is large on small data: about 13% for one 80/20 split of 442 patients, and a test MSE that moved by 211.5 when the training set grew, without a significant difference. The choice is costly too: choosing $k$ on a validation set understated the chosen model's error by 6.9% on average, choosing an input subset on a test set by 9.3%, and selecting inputs on all the data before cross-validation reported 1.3% error where the truth was 50%. The full model, chosen by no one, scored about the same on either set (3,058.1 against 3,048.5), and standardizing on all the data, a step that never saw an outcome, made the mean error worse by 1.4, not better, a difference that is not significant after correction for the page's seven tests. The difference between those cases is whether the held-out outcomes informed a decision.

[[cross-validation|Cross-Validation]] rotates the held-out part through the data so that every case is tested once, and applies the same lesson to tuning: for nearest neighbors on BMI and S5, the minimum of the 10-fold tuning curve was 3,226.3, against 3,301.0 when the choice of $k$ was repeated inside nested folds. [[cross-validation-theory|What Cross-Validation Estimates]] proves what the rotated estimate targets, the expected error of the fitting procedure rather than of the fitted model. [[bootstrap-method|The Bootstrap Method]] resamples with replacement and builds the .632 and .632+ estimates of prediction error. [[model-selection|Model Selection]] chooses among candidates by penalized criteria and by cross-validation with the search inside the folds, and [[selective-inference|Selective Inference and the Garden of Forking Paths]] gives intervals that remain valid after a winner has been picked.

## In Python

scikit-learn's `train_test_split` divides arrays into two parts at random. A three-way split takes two calls, and the second call's `test_size` is a fraction of what remains: to get 20% of the original as validation from the 80% left after removing the test set, ask for $0.2/0.8 = 0.25$.

```python
import numpy as np
from sklearn.datasets import load_diabetes
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_diabetes(return_X_y=True, scaled=False)
X = X[:, [2, 8]]                                   # BMI, S5

X_rest, X_test, y_rest, y_test = train_test_split(X, y, test_size=0.2, random_state=0)
X_train, X_val, y_train, y_val = train_test_split(X_rest, y_rest, test_size=0.25, random_state=0)
print(len(y_train), len(y_val), len(y_test))      # 264 89 89

val_mse = {}
for k in range(1, 101):
    model = make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=k))
    model.fit(X_train, y_train)
    val_mse[k] = np.mean((model.predict(X_val) - y_val) ** 2)
k_best = min(val_mse, key=val_mse.get)

final = make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=k_best))
final.fit(X_rest, y_rest)                          # training + validation
print(k_best, np.mean((final.predict(X_test) - y_test) ** 2))   # 7 3818.4: the test set, used once
```

The `random_state` argument fixes the random split so that the analysis can be repeated exactly; any integer will do, and reporting it is part of reporting the analysis. A fractional `test_size` is rounded up to a whole number of cases (scikit-learn 1.6.1 computes it with `ceil`), so 20% of 442 gives 89 test patients and 25% of the remaining 353 gives 89 for validation, where the site's script, which rounds to the nearest case, uses 265, 89 and 88. The split differs from the one in the tables above, and here the validation set prefers $k = 7$ and the test MSE is 3,818.4, against 3,431.2 for the script's split: a reminder of how much a single split varies. The outputs in the comments come from running the block with scikit-learn 1.6.1. Putting the scaler inside the pipeline means it is fitted to the training data only. For classification, `train_test_split(X, y, stratify=y)` makes a stratified split. The numbers this page computes itself, in its text, tables and worked problems, come from `tools/experiments/data-science/training-validation-and-test-sets.py` in the site's repository, which also reruns this block and checks its outputs; those quoted from linked pages come from those pages' scripts.

## References

- Ambroise, C., and McLachlan, G. J. (2002). Selection bias in gene extraction on the basis of microarray gene-expression data. *Proceedings of the National Academy of Sciences*, 99(10), 6562–6566.
- Cawley, G. C., and Talbot, N. L. C. (2010). On over-fitting in model selection and subsequent selection bias in performance evaluation. *Journal of Machine Learning Research*, 11, 2079–2107.
- Efron, B., Hastie, T., Johnstone, I., and Tibshirani, R. (2004). Least angle regression. *The Annals of Statistics*, 32(2), 407–499.
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Page numbers follow the authors' corrected 12th printing (13 January 2017).
- Nakkiran, P., Kaplun, G., Bansal, Y., Yang, T., Barak, B., and Sutskever, I. (2020). Deep double descent: where bigger models and more data hurt. *International Conference on Learning Representations*. arXiv:1912.02292. Locations follow arXiv:1912.02292v1.
- scikit-learn developers (2025a). cross_val_score. *scikit-learn 1.6.1 documentation*. https://scikit-learn.org/1.6/modules/generated/sklearn.model_selection.cross_val_score.html Consulted as the docstring of the installed 1.6.1 release, 24 December 2026.
- scikit-learn developers (2025b). train_test_split. *scikit-learn 1.6.1 documentation*. https://scikit-learn.org/1.6/modules/generated/sklearn.model_selection.train_test_split.html Consulted as the docstring and source (`_validate_shuffle_split`) of the installed 1.6.1 release, 24 December 2026.
- Wolberg, W., Mangasarian, O., Street, N., and Street, W. (1993). Breast Cancer Wisconsin (Diagnostic) [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5DW2B
