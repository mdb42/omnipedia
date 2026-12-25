---
title: Stacking
summary: Combining different kinds of model by fitting a meta model to their predictions (Wolpert's stacked generalization, Breiman's stacked regressions). The level-one data, shown for three diabetes patients; choosing one model as a special case; why the meta model must be fitted to out-of-fold predictions, shown by stacks that give a random forest all the weight; nested cross-validation and non-negative weights; Friedman's simulated problem, where a stack beat its best member in all 30 training sets; diabetes patients and breast tumors, where no stack beat the best linear model; worked problems on Breiman's condition for the best single model, his bound on the weights' sum, and the leak for nested regressions.
tags: data science, stacking, stacked generalization, ensembles, cross-validation, meta model, data leakage
parent: ensemble-techniques
---

Stacking (Wolpert, 1992; Breiman, 1996) combines different kinds of model by fitting a meta model to their predictions, which must be made for cases the models did not see. On Friedman's simulated problem (30 training sets of 300 cases), where boosted stumps cannot represent an interaction that a random forest can, a non-negative meta model fitted to out-of-fold predictions reached a median test MSE of 3.548, below the stumps' 3.924 in all 30 sets; fitted to in-sample predictions it put a median weight of 1.11 on the forest and reached 4.993, worse than the out-of-fold stack in all 30 (both differences significant after correction). On the diabetes study (442 patients, nested 10-fold cross-validation) the non-negative out-of-fold stack's $R^2$, 0.478, did not beat least squares alone, 0.484 (p = 0.39), and on 569 breast tumors (10-fold cross-validation) no stack beat logistic regression in accuracy or log loss. Limits: linear and logistic meta models only; one fold assignment per real dataset; tests chosen after the results were seen.

Four quite different models predict disease progression for the 442 patients of the diabetes study (Efron, Hastie, Johnstone and Tibshirani, 2004). They are least squares on the ten baseline measurements, 20-nearest-neighbor regression on standardized inputs, a random forest of 500 trees and gradient boosting with 200 stumps. Under 10-fold cross-validation, on the folds of [[multiple-linear-regression|Multiple Linear Regression]], their $R^2$ values are 0.484, 0.446, 0.443 and 0.448. The usual next step is to keep least squares and discard the rest. But the four rest on different assumptions, and [[introduction-to-ensemble-models|Introduction to Ensemble Models]] shows that a combination of models whose errors differ can predict better than every one of them. Whether some combination of these four does, and with what weights, is a question the data can be asked, and stacking is a way of asking it.

**Stacking** asks by learning the combination: a second model, the **meta model**, is fitted to predict the outcome from the first models' predictions. Choosing the model with the lowest cross-validated error is itself a rule for combining models, one that gives weight 1 to a single model and 0 to the others; stacking replaces that choice with estimated weights, so it can use what the discarded models know. The method has one trap, and most of this page follows from it: the predictions the meta model learns from must be made for cases the models did not see.

This page assumes the folds and nested cross-validation of [[cross-validation|Cross-Validation]], least squares and collinearity from [[multiple-linear-regression|Multiple Linear Regression]], [[logistic-regression|Logistic Regression]], and the base models used here: [[k-nearest-neighbors|K-Nearest Neighbors]], [[random-forests|Random Forests]] and [[boosting|Boosting]]. It is the site's home of stacking: level-one data, out-of-fold predictions, constrained meta models and Breiman's conditions on the weights. It follows Breiman (1996) and Hastie, Tibshirani and Friedman (2009, §8.8, pp. 288–290); Wolpert's (1992) paper is described as those two present it.

## Two levels of models and the level-one data

Stacking fits models at two levels. The first-level models, the **base models**, are fitted to the training data as usual. Their predictions for the training cases form a new dataset, which Breiman (1996, §1), describing Wolpert's (1992) method, calls the **level-one data**: one row per case, one column per base model, with the case's outcome alongside. The meta model is fitted to the level-one data, and to predict a new case, each base model makes its prediction and the meta model combines them. Wolpert used level-one data to form nonlinear combinations of nearest-neighbor predictors, and remarked, as Breiman reports, that how to use the level-one data to form accurate combinations is "black art" (Breiman, 1996, §1, pp. 49–50).

The rows can be built in two ways, and the difference decides whether stacking works. **In-sample** predictions come from base models fitted to all the training cases, the row's own case included. **Out-of-fold** predictions come from cross-validation: each case's prediction is made by models fitted without the part of the data that holds it. For the first three diabetes patients, with models fitted to all 442 patients and with 5-fold cross-validation, the article's script prints these rows (predictions rounded to one decimal):

| Patient (outcome) | Predictions | Least squares | 20-NN | Forest | Stumps |
|---|---|---|---|---|---|
| 1 (151) | in-sample | 206.1 | 194.2 | 172.2 | 184.3 |
| | out-of-fold | 197.4 | 181.4 | 195.5 | 192.7 |
| 2 (75) | in-sample | 68.1 | 96.8 | 79.1 | 82.9 |
| | out-of-fold | 67.1 | 93.7 | 87.1 | 81.1 |
| 3 (141) | in-sample | 176.9 | 158.8 | 150.8 | 181.6 |
| | out-of-fold | 180.8 | 157.9 | 171.1 | 182.4 |

In all three rows the forest's prediction changes more between the two versions than any other model's, and its in-sample prediction is the one closer to the patient's outcome. A random forest averages deep trees grown on bootstrap samples, and about two-thirds of its trees are grown on samples that contain any given training patient ([[random-forests|Random Forests]] uses the remaining third for its out-of-bag estimate). A deep tree predicts the cases it was grown on closely, so on our reading the forest's in-sample prediction partly reproduces the patient's own outcome.

For regression, Breiman (1996) and Hastie et al. (2009, §8.8) combine the base models linearly, so the stack predicts

$$\hat{y}(x) = a_0 + \sum_{k=1}^{K} a_k \hat{f}_k(x),$$

where $\hat{f}_1, \dots, \hat{f}_K$ are the $K$ base models and $a_0, a_1, \dots, a_K$ are coefficients the meta model estimates; Breiman's combinations have no intercept $a_0$. For classification the usual meta model is a [[logistic-regression|logistic regression]] on the base models' predicted probabilities (scikit-learn's default, described under In Python). Any model can serve as the meta model, but it sees only $K$ inputs, and they are highly correlated because every base model predicts the same outcome: the diabetes models' out-of-fold predictions have pairwise correlations between 0.915 and 0.962. That correlation is why a simple, constrained meta model is the safe choice, as Breiman found (section on constraining the weights).

## Choosing one model is a special case of stacking

Choosing the base model with the lowest cross-validated error is a way of combining models that gives weight 1 to one model and 0 to the others. Hastie et al. (2009, §8.8, p. 290) make the connection exact: restricting the stacking weights to vectors with one unit weight and the rest zero gives the model with the smallest leave-one-out cross-validation error. Breiman (1996, §1, p. 49) sets Wolpert's idea against that practice: the level-one data would ordinarily be used to select one predictor, and Wolpert's idea is that they hold more information than the selection uses.

Why a combination can do better is clearest at the level of the population. Hastie et al. (2009, §8.8, eqs. 8.56–8.58, p. 289) consider, at a fixed input, the linear combination of the models' predictions that minimizes expected squared error over the distribution of the data. Its error is no larger than any single model's, because each single model is one of the combinations, the one with weight 1 on it; in their words, "combining models never makes things worse, at the population level." The best combination is unknown, though, and has to be estimated from the same finite training set the base models were fitted to. Every difficulty on this page, and every remedy, concerns that estimate. What the average error of a column of out-of-fold predictions estimates, the expected error of the fitting procedure trained on $n - n/V$ cases, is proved in [[cross-validation-theory|What Cross-Validation Estimates]].

## The leak: fitting the meta model to in-sample predictions

The obvious way to build the level-one data is to fit each base model to the training set and record its predictions for the same cases. Breiman (1996, §1, p. 50) names this as the first problem with fitting combination weights by least squares: if the predictors were built on the learning set and the weights are fitted on the same set, the weights "will overfit the data". The diabetes data show the mechanism. The table gives each model's $R^2$ on the cases it was fitted to, averaged over the ten training folds of the outer cross-validation, beside its cross-validated $R^2$:

| Base model | $R^2$ on its own training data | 10-fold CV $R^2$ |
|---|---|---|
| least squares | 0.519 | 0.484 |
| 20-nearest neighbors | 0.504 | 0.446 |
| random forest | 0.926 | 0.443 |
| boosted stumps | 0.579 | 0.448 |

The random forest fits its own training cases far better than any other model, for the reason the level-one rows showed, and predicts new cases no better than the others. A meta model fitted to in-sample predictions sees only the left-hand column. Fitted to all 442 patients with non-negative weights, it puts all the weight on the forest (1.196) and none on the other three. Without the constraint, its coefficients are $-0.028$, $-0.173$, $1.629$ and $-0.426$: the forest gets more than all the weight and the other models are subtracted. Under nested 10-fold cross-validation, the two in-sample stacks score $R^2$ 0.432 (non-negative) and 0.406 (unconstrained), against 0.484 for least squares alone. Compared patient by patient on squared prediction error, the unconstrained stack is worse than least squares (paired t-test, p = 0.0038, Holm-adjusted 0.034); the non-negative stack's deficit, p = 0.025, does not survive the correction (adjusted 0.15). The section on measuring a stack honestly describes the nested procedure and the family of tests.

This is a form of **data leakage**: the outcomes the meta model is fitted to have already been used to fit the base models, so the level-one data make the most flexible model look best. Hastie et al. (2009, §8.8, p. 290) give a sharper example. If the base models are the best regressions on 1, 2, ..., $M$ of $M$ inputs, a linear regression of the outcome on their training-set predictions puts all the weight on the largest model; "we have not put each of the models on the same footing by taking into account their complexity." Worked problem 3 proves the nested version for any outcomes and checks it on the diabetes data: every combination of nested least-squares fits lies in the column space of the full model, whose own fit is the closest point of that space to the outcomes, so the full model takes all the weight whether or not its extra inputs carry signal. On Friedman's problem, in the section on when stacking pays, the leak costs more and the evidence is decisive: the in-sample stack's median test error was 4.993 against 3.548, and it was worse than the out-of-fold stack in all 30 training sets (adjusted p < 0.001).

## Out-of-fold predictions

The remedy is to build the level-one data from predictions each base model makes for cases it did not see. In Breiman's (1996, §1) definition, which follows Wolpert, and in his linear-regression simulations (§5–7), these are leave-one-out predictions: for case $i$, the prediction of model $k$ fitted to all cases but $i$, written $\hat{f}_k^{(-i)}(x_i)$. The meta model's weights then solve

$$\min_{a} \sum_{i=1}^{n} \Bigl( y_i - \sum_{k=1}^{K} a_k \hat{f}_k^{(-i)}(x_i) \Bigr)^2,$$

the stacking criterion of Hastie et al. (2009, eq. 8.59, p. 290). Each prediction in the sum is made for a case its model did not see, so each base model is judged by how well it predicts new cases, which is what the stack will ask of it. In their words, the cross-validated predictions keep stacking from "giving unfairly high weight to models with higher complexity".

Leave-one-out requires fitting each base model $n$ times, and $V$-fold [[cross-validation]] is the usual substitute. Breiman (1996, §8, Table 3) compared the two in three simulation runs of 250 datasets of 60 cases each: in all six comparisons of stacked predictors, the stacks built from 10-fold level-one data had lower model error than those built from leave-one-out data. He called the differences small, gave no standard errors for that table, and called the result surprising (§1). His tree experiments (§3) already used 10-fold level-one data. Ten folds also mean 10 fits of each base procedure instead of 60. The procedure is:

1. Split the training cases into $V$ folds.
2. For each fold $v$, fit every base model to the other $V - 1$ folds and predict the cases in fold $v$. After $V$ rounds every case has one out-of-fold prediction from each base model; together they form the level-one data.
3. Fit the meta model to the level-one data and the outcomes.
4. Refit every base model to the whole training set. These are the models used for prediction; the meta model combines their predictions for new cases.

{{figure: out-of-fold.svg | Building the level-one data with five folds, shown for the round in which fold 3 is held out (shaded): every base model is fitted to the other four folds, and its predictions for the held-out cases fill that fold's rows of the level-one data. After five rounds each training case has a prediction from each model that did not see it, and the meta model is fitted to these.}}

Each base model is fitted $V + 1$ times, and the meta model once. On the diabetes data, with five folds and all 442 patients, the out-of-fold predictions rank the models as cross-validation does: their $R^2$ is 0.492 for least squares, 0.454 for nearest neighbors, 0.444 for the forest and 0.459 for boosting, close to the cross-validated values above rather than to the in-sample ones. The non-negative meta model now gives least squares a weight of 0.588, nearest neighbors 0.413, boosting 0.098 and the forest 0. Every stack on this page uses five folds for its level-one data, scikit-learn's default; other numbers of folds were not compared.

{{figure: weights.svg | Meta-model weights (non-negative least squares) fitted to in-sample predictions (solid bars) and to out-of-fold predictions (hatched bars). Left: the diabetes data, all 442 patients. Right: Friedman's problem, medians over 30 training sets. In-sample predictions make the random forest, which fits its own training data far better than it predicts new data, look like the only model worth using.}}

## Measuring a stack honestly

A stack's error has to be measured on cases outside the whole procedure, because the weights were fitted using every training case. The diabetes numbers on this page come from **nested cross-validation**: the outer 10-fold split holds out a tenth of the patients, the entire stacking procedure, inner 5-fold split included, runs on the other nine tenths, and the held-out tenth is predicted at the end. [[cross-validation|Cross-Validation]] gives the same construction for tuning a hyperparameter, where the inner loop chooses the value.

The comparisons on this page are tested in pairs on the same cases. On the diabetes data the unit is the patient: each patient's squared prediction error under the outer cross-validation is compared between two methods by a [[paired-samples-t-test|paired t-test]]. Patients in one outer fold share fitted models, so they are not fully independent, and these p-values are approximate. The squared errors pooled over patients rank the methods as the mean of the fold $R^2$ values does (cross-validated mean squared error 2,987.3 for least squares, 3,020.4 for the plain average, 3,028.0 for the out-of-fold non-negative stack, and 3,291.9 and 3,457.3 for the non-negative and the unconstrained in-sample stacks). On the breast tumors the unit is the tumor: a paired t-test on each tumor's log loss, and for accuracy an exact [[mcnemars-test|McNemar test]] on the tumors two methods classify differently, with the same caveat about shared folds. On Friedman's problem the unit is the training set: a paired t-test over the 30 independent training sets, which share one test set. The page states thirteen comparisons, five on the diabetes data, four on the tumors and four on Friedman's problem; they form one family covering the whole page, within which Holm's correction ([[multiple-testing|Multiple Testing]]) is applied. The tests were chosen after the results had been seen.

## Constraining the weights

The level-one columns are highly correlated, and least-squares coefficients of correlated inputs are unstable ([[multiple-linear-regression|Multiple Linear Regression]] measures the effect on coefficients through the variance inflation factor). Breiman (1996, §1, p. 50) identified this as the second problem with fitting the weights: the predictors are "strongly correlated, since they are all trying to predict the same thing", and weights fitted to them by least squares will be "highly sensitive to small changes in the data". On the diabetes data, the unconstrained meta model fitted to out-of-fold predictions gives the forest a negative weight, $-0.244$, offset by larger positive weights on the others.

Breiman tried ridge regression and variants of it, whose results were better than least-squares weights but, he reports, not consistent. What worked was to require the weights to be non-negative. The resulting stack, he wrote, "appears to almost always have lower prediction error" than the single predictor with the lowest cross-validation error, and he explained the hedge: "a general proof is not yet in place" (§1, pp. 50–51). His evidence was mostly empirical: experiments on trees and simulations, with some analysis in §2 (§1, p. 51). Stacking the pruned subtrees of one CART tree cut test error by about 10% on two datasets (§3, Table 1: from 20.9 to 19.0 on the Boston housing data and from 23.9 to 21.6 on ozone data), and in simulated linear regressions with 40 inputs and 60 cases he found stacked subset regressions "a clear improvement" over the subset chosen by cross-validation (§5, Fig. 1).

His explanation is partial, and he says so: "Only partial answers are available" (§2). It starts from a stronger constraint. If the weights are non-negative and add up to 1, the stack's prediction at every input lies between the smallest and the largest of the base models' predictions there, so the stack can interpolate among its members but cannot extrapolate beyond them; unconstrained weights on correlated predictors carry no such guarantee. Hastie et al. (2009, §8.8, p. 290) state that "better results can be obtained" by restricting the weights to be non-negative and to sum to 1, that this "seems like a reasonable restriction" if the weights are read as posterior model probabilities ([[bayes-factors|Bayes Factors and Posterior Model Probabilities]]), as in Bayesian model averaging (their eq. 8.54), and that it leads to a tractable quadratic program. Breiman imposed only non-negativity. He argued (§2) that when some of the base models predict well, non-negative weights fitted without the sum constraint add up to a value not far from 1 anyway (Worked problem 2 gives his bound), and that in his simulations the reductions in prediction error were almost identical with or without the constraint; the average sums nonetheless ranged from about 0.6 to 1.3 across his simulation settings (§9). His combination has no intercept. With one, as in this page's stacks, the non-negative weights on the diabetes data add up to 1.100 and the intercept is $-13.87$.

Under nested cross-validation on the diabetes data, the three meta models score these values of $R^2$:

| Meta model | In-sample level-one data | Out-of-fold level-one data |
|---|---|---|
| least squares | 0.406 | 0.471 |
| non-negative least squares | 0.432 | 0.478 |
| ridge (RidgeCV) | 0.406 | 0.471 |

Each meta model scored higher on out-of-fold level-one data than on in-sample data, and the non-negative one scored highest; only the non-negative pair was tested, and its advantage is nominally significant (p = 0.011) but not after Holm's correction (adjusted 0.083). The [[ridge-and-lasso-regression|ridge]] meta model, scikit-learn's default `RidgeCV`, chose the largest penalty on its default grid of 0.1, 1 and 10, which is negligible next to predictions measured in the hundreds, and so matched least squares to three decimals. None of the stacks beat least squares alone (0.484): the out-of-fold non-negative stack's mean squared error was higher by 40.8 per patient, a difference that is not significant (p = 0.39). The plain average of the four models scored 0.479, and its difference from the best stack is not significant either (p = 0.85). These data neither show a gain from stacking nor rule out a small one.

Why stacking gained nothing detectable here was not tested. Our reading is that the outcome depends on these inputs in a nearly linear way, so that the other three models add mostly noise to what least squares predicts; [[multiple-linear-regression|Multiple Linear Regression]] is consistent with it, finding that quadratic and cubic terms on three of the inputs leave cross-validated $R^2$ flat or lower. Worked problem 1 shows the other side. On the out-of-fold predictions themselves, a mix of least squares, nearest neighbors and boosting has a lower mean squared error than least squares alone (2,966.3 against 3,011.2), but that mix is fitted and scored on the same predictions, and under nested cross-validation the fitted weights carried no detectable gain to new patients. A linear stack predicts with a weighted sum of its members' predictions, so it can gain only what the best such sum gains, less what estimating the weights costs.

## When stacking pays: members good at different things

Stacking has room to help when the base models are good at different things. Breiman (1996, §1 and §10) found the largest gains when dissimilar predictors were stacked, subset regressions together with ridge regressions, and wrote: "The more similar the predictors, the less advantage there is in stacking." The test function of Friedman (1991, §4.3), also used in [[bagging|Bagging]], [[random-forests|Random Forests]] and [[boosting|Boosting]], makes that easy to arrange:

$$y = 10 \sin(\pi x_1 x_2) + 20 (x_3 - 0.5)^2 + 10 x_4 + 5 x_5 + \varepsilon, \qquad \varepsilon \sim N(0, 1),$$

with ten inputs uniform on $[0, 1]$, five of them irrelevant. Each stump splits on one input, so gradient boosting with stumps fits a sum of functions of one input each; it can follow the quadratic and linear terms but cannot represent the product $x_1 x_2$ inside the sine. A random forest's trees split on several inputs in sequence, so the forest can represent the interaction, but its predictions are averages of step functions, which approximate the smooth terms only in steps. Four base models, least squares, 10-nearest neighbors, a random forest of 300 trees and gradient boosting with 300 stumps, were fitted to 30 training sets of 300 cases (seed 5) and stacked with a non-negative meta model on 5-fold out-of-fold predictions. Expected test errors over 2,000 test points, including the noise variance of 1, are:

| Model | Median test MSE | Interquartile range |
|---|---|---|
| least squares | 7.099 | 7.016 to 7.276 |
| 10-nearest neighbors | 9.627 | 9.307 to 9.991 |
| random forest | 5.486 | 5.284 to 5.625 |
| boosted stumps | 3.924 | 3.764 to 4.098 |
| average of the four | 5.074 | 4.931 to 5.276 |
| stack, in-sample level-one data | 4.993 | 4.804 to 5.204 |
| stack, out-of-fold level-one data | 3.548 | 3.464 to 3.727 |

The out-of-fold stack's test error was below the boosted stumps' in all 30 training sets, by 0.363 on average (paired t-test over training sets, Holm-adjusted p < 0.001). Its median weights are 0.75 on the boosted stumps, 0.32 on the forest, 0.11 on nearest neighbors and 0 on least squares. We read them as mostly the additive model, corrected by the model that can represent the interaction; no experiment here isolates that. The plain average, which gives least squares and nearest neighbors the same weight as the two better models, was worse than the boosted stumps in every training set (by 1.122 on average, adjusted p < 0.001). The in-sample stack again put its weight on the forest (median weight 1.11, and 0 on each of the others) and was worse than the out-of-fold stack in all 30 training sets (by 1.443 on average, adjusted p < 0.001).

The experiment also shows a limit. Gradient boosting with depth-3 trees, which can represent the interaction itself, reached a median test error of 3.447 (interquartile range 3.262 to 3.561) on the same training sets, below the stack's in 25 of the 30 (by 0.165 on average, p = 0.00021, adjusted 0.0021). A linear stack is limited to combinations of the models given to it, and here a single model outside the set beat it. Whether a meta model whose weights vary with the input, which Hastie et al. (2009, §8.8, p. 290) allow, or one given the original inputs as well, would close that gap was not tested.

## Stacking classifiers on the breast tumors

For classification the level-one data are usually the base models' predicted probabilities, and the meta model a logistic regression. On the 569 tumors of the breast cancer data (Wolberg, Mangasarian, Street and Street, 1993), with 10-fold stratified cross-validation on the folds of [[random-forests|Random Forests]], the base models were logistic regression, Gaussian naive Bayes, 5-nearest neighbors and a random forest of 500 trees. The table gives the mean over the ten folds of accuracy and log loss, and the number of tumors each method misclassified:

| Model | Accuracy | Log loss | Misclassified (of 569) |
|---|---|---|---|
| logistic regression | 0.977 | 0.074 | 13 |
| naive Bayes | 0.938 | 0.597 | 35 |
| 5-nearest neighbors | 0.965 | 0.312 | 20 |
| random forest | 0.961 | 0.165 | 22 |
| average of the probabilities | 0.965 | 0.093 | 20 |
| stack, in-sample level-one data | 0.974 | 0.077 | 15 |
| stack, out-of-fold level-one data | 0.975 | 0.076 | 14 |

[[classification-loss-functions|Log loss]] scores the predicted probabilities: the negative logarithm of the probability given to the true class, averaged over tumors, so lower is better. Gaussian naive Bayes treats the 30 measurements as independent within each class, and they are far from independent: within each class, 17 (malignant) and 19 (benign) of the 435 pairs of measurements have correlations above 0.9 in size. Its probabilities are extreme and sometimes confidently wrong: 22 tumors received a probability below 0.01 on their true class, 9 of them below one in a million, and those 22 carry 89.2% of its total log loss. [[bernoulli-naive-bayes|The Bernoulli Model and Why Naive Bayes Works]] shows on text how counting dependent evidence as independent pushes probabilities toward 0 and 1; that the same mechanism produces these 22 tumors is our reading, not tested here.

The plain average of the four models' probabilities has log loss 0.093, against 0.074 for logistic regression alone (p = 0.010, not significant after correction: adjusted 0.083). Naive Bayes accounts for about a third of that gap: the average of the other three models' probabilities, on the same folds, has log loss 0.086, so leaving naive Bayes out closes 36% of the gap (this comparison was not tested). Both stacks give naive Bayes the smallest meta-model coefficient (mean 0.66 in sample and 0.56 out of fold, against 2.25 to 4.17 for the other models) and reach log losses of 0.077 and 0.076. Neither beats logistic regression. The out-of-fold stack misclassifies 14 tumors to its 13 (logistic regression alone is right on 5 tumors, the stack alone on 4; exact McNemar test, p = 1), and its log loss is higher by 0.0017 (p = 0.79). The in-sample stack's log loss was higher than the out-of-fold one's by 0.0006 (p = 0.83), and it leans on the random forest, with a mean meta-model coefficient of 4.17 against 2.25 out of fold.

A logistic meta model on probabilities also recalibrates them: it passes a weighted sum of the base models' probabilities through a logistic curve fitted to held-out predictions, much as Platt's method, described in [[bernoulli-naive-bayes|The Bernoulli Model and Why Naive Bayes Works]], fits a logistic curve to one classifier's held-out scores. The connection is ours. Feeding the meta model the base models' log-odds instead of their probabilities was not tried here.

## Choosing the members and the meta model

**Members that make different errors.** Breiman's (1996, §10) conclusion is that stacking reduces error when the predictors stacked together "are not overly similar". He found (§6, §9) that stacked ridge regressions improved less on the best single ridge regression than stacked subset regressions did on the best subset, and conjectured that ridge fits at neighboring penalties differ too little to be worth combining, while subset fits change considerably from one size to the next. On Friedman's problem, a model that can represent interactions and one that fits smooth additive terms well gained together what neither had alone; on the diabetes data, four models whose out-of-fold predictions correlate at 0.915 or more gained nothing detectable, which is consistent with Breiman's point, though the cause was not tested here.

**A simple, constrained meta model.** For regression, non-negative least squares is Breiman's choice (`LinearRegression(positive=True)` in scikit-learn). scikit-learn's default, `RidgeCV` with penalties 0.1, 1 and 10, applies no meaningful penalty when the predictions are measured in hundreds, as on the diabetes data, and then behaves like unconstrained least squares. For classification, the default is a logistic regression with its default L2 penalty ($C = 1$).

**Honest level-one data and an honest evaluation.** The meta model is fitted only to out-of-fold predictions, and the whole stack, inner folds included, is evaluated on data the procedure never touched, by nested cross-validation or a separate test set.

**The original inputs, with care.** Passing the inputs to the meta model alongside the predictions lets it combine the models differently in different regions, at the cost of a more complex meta model fitted to correlated, partly redundant columns. Wolpert's own illustration combined nearest-neighbor predictors nonlinearly (Breiman, 1996, §1), and Hastie et al. (2009, §8.8, p. 290) note that any learning method can serve as the meta model and that the weights could depend on the input. This page tested neither.

**The cost.** Every base model is fitted $V + 1$ times, and the result, Hastie et al. (2009, §8.8, p. 290) note, has "less interpretability than the choice of only one of the $M$ models". On the diabetes data, where least squares had the highest cross-validated $R^2$ of the four (0.484), the out-of-fold stack scored 0.478 (difference not significant, p = 0.39), at that cost.

## Terms used on this page

- **Base model**: one of the first-level models whose predictions the meta model combines.
- **Data leakage**: information about the outcomes reaching a fitting step that is supposed to be judged on new cases; here, base models' predictions for their own training cases used to fit the meta model.
- **In-sample prediction**: a model's prediction for a case it was fitted to.
- **Level-one data**: the base models' predictions for the training cases, one column per model, with the outcomes (Breiman's term, after Wolpert).
- **Meta model**: the model fitted to the level-one data that combines the base models' predictions.
- **Nested cross-validation**: an outer cross-validation that runs the whole procedure, including its inner cross-validation, on each training part.
- **Non-negative least squares**: least squares with every coefficient constrained to be at least 0.
- **Out-of-fold prediction**: a prediction for a case from a model fitted to the other folds, without the case's own fold.
- **Stacked generalization**, **stacked regressions**: Wolpert's and Breiman's names for stacking; Breiman's are linear combinations of regressions with non-negative weights.

## Worked problems

The problems prove two of Breiman's (1996) results and the leak described above, and check each on the diabetes data; the script's review-pass block computes and asserts every number in them, and the sum 1.100 and intercept $-13.87$ of the model with an intercept come from its first section. Problems 1 and 2 use the out-of-fold predictions for all 442 patients (5 folds) and, like Breiman, a combination without an intercept; Problem 3 says where it differs.

**Problem 1 (when the best single model is also the best stack).** Restrict the weights to be non-negative and add up to 1. Show that the single model with the smallest squared error is the best such stack exactly when its residuals have a cross-product with themselves no larger than with every other model's residuals, and test the condition on the diabetes models.

*Solution.* Write $e_{kn} = y_n - z_{kn}$ for the residual of model $k$ on case $n$, where $z_{kn}$ is its out-of-fold prediction, and $R_{ik} = \sum_n e_{in} e_{kn}$ for the matrix of residual cross-products. If the weights $a_k$ add up to 1, the stack's residual is $y_n - \sum_k a_k z_{kn} = \sum_k a_k e_{kn}$, so its squared error is $Q(a) = \sum_n (\sum_k a_k e_{kn})^2 = a^\top R a$. This is a convex function, since $R$ is a sum of outer products and so positive semidefinite, and the set of allowed weights is the simplex.

Let $k$ be the best single model, the vertex $a = \delta_k$ with weight 1 on model $k$. Every allowed weight vector can be reached from $\delta_k$ by moving in a direction $d = \sum_{i \ne k} c_i (\delta_i - \delta_k)$ with $c_i \ge 0$. The rate of change of $Q$ along $\delta_i - \delta_k$ at $\delta_k$ is $2(\delta_i - \delta_k)^\top R \delta_k = 2(R_{ik} - R_{kk})$, and the rate along $d$ is the same combination of these. A convex function on a convex set is minimized at a point exactly when no allowed direction decreases it there. So $\delta_k$ is the best stack if and only if $R_{ik} \ge R_{kk}$ for every $i$. Breiman (1996, §2, Theorem 1) proves the same statement from the Kuhn–Tucker conditions. In words: mixing in a little of model $i$ helps exactly when $R_{ik} < R_{kk}$, that is, when model $i$'s residuals have a smaller inner product with the best model's residuals than those residuals have with themselves; then a small step toward model $i$ cancels part of the best model's error. A model of comparable accuracy whose errors differ makes the condition fail and earns some weight.

On the diabetes data, divided by 442:

| | least squares | nearest neighbors | random forest | boosted stumps |
|---|---|---|---|---|
| least squares | 3,011.2 | 2,860.9 | 2,940.4 | 2,924.1 |
| nearest neighbors | | 3,236.7 | 3,096.9 | 2,998.0 |
| random forest | | | 3,295.1 | 3,153.8 |
| boosted stumps | | | | 3,207.1 |

Least squares has the smallest diagonal entry, 3,011.2, but each of its cross-products with the others is smaller still, so the condition fails three times over and least squares alone is not the best stack. The best weights on the simplex are 0.666 for least squares, 0.250 for nearest neighbors, 0.084 for boosting and 0 for the forest, with a mean squared error of 2,966.3 on the out-of-fold predictions. These weights are fitted to the same predictions they are scored on, so 2,966.3 is optimistic; the nested cross-validation in the section on constraining the weights is the honest test, and there the stack did not beat least squares.

**Problem 2 (why the weights add up to nearly 1 without being told to).** Fit non-negative weights without the sum constraint and bound their sum $s$ in terms of how well the stack predicts.

*Solution.* Let $v = \sum_k a_k z_k$ be the fitted stack and $v^* = v/s$ the same combination rescaled to weights that add up to 1. Then $y - v = (1 - s)y + s(y - v^*)$, and the triangle inequality gives $|1 - s|\,\lVert y \rVert \le \lVert y - v \rVert + s\lVert y - v^* \rVert$. If $s \le 1$ this rearranges to

$$s \ge \frac{\lVert y \rVert - \lVert y - v \rVert}{\lVert y \rVert + \lVert y - v^* \rVert},$$

and if $s \ge 1$, provided $\lVert y - v^* \rVert < \lVert y \rVert$, to

$$s \le \frac{\lVert y \rVert + \lVert y - v \rVert}{\lVert y \rVert - \lVert y - v^* \rVert}.$$

This is Breiman's (1996, §2) argument. When some members predict well, both residual norms are small next to $\lVert y \rVert$ and both bounds approach 1. On the diabetes data the non-negative weights are 0.652, 0.285, 0 and 0.076, adding up to 1.0125. The norms are $\lVert y \rVert = 3{,}584.8$, $\lVert y - v \rVert = 1{,}144.4$ and $\lVert y - v^* \rVert = 1{,}145.1$, so the bounds are 0.516 and 1.938. The bounds are loose because the residual norms are about a third of $\lVert y \rVert$, but the sum itself is within 0.013 of 1. Breiman reports that in his simulations the decreases in prediction error were almost identical with and without the sum constraint. With an intercept, as in the stacks of the body of this page, the sum is 1.100 and the intercept $-13.87$; the intercept then carries part of the level of the outcome.

**Problem 3 (the leak, proved for nested regressions).** Fit least-squares regressions on the first 1, 2, ..., 10 diabetes inputs and stack them on their in-sample predictions. Show that the meta model puts all its weight on the largest model, and compare the out-of-fold stack.

*Solution.* Every model's fitted values, $\hat y_m = H_m y$, lie in the column space of the full design matrix, which includes the intercept and all ten inputs, because each smaller design's columns are among the full design's. So every combination $c_0 + \sum_m w_m \hat y_m$ lies in that space too. The full model's fitted values $\hat y_{10}$ are the orthogonal projection of $y$ onto the space, the closest point of the space to $y$. The weights $w_{10} = 1$, all others 0, and $c_0 = 0$ reach that point, so no other combination fits the training data better; the non-negativity constraint does not bind. The minimizer is unique when the eleven vectors $1, \hat y_1, \dots, \hat y_{10}$ are linearly independent, as they are here, since then $\hat y_{10}$ has only one representation as such a combination. If an added input changed nothing, two fitted vectors would coincide and the weight could be split between them. This is a version of the example of Hastie et al. (2009, §8.8, p. 290), which uses the best subsets of each size; the argument is the same, since every subset's design lies inside the full one. The script confirms it: the in-sample weights are 0 on the first nine models and 1 on the tenth, with intercept 0. The argument holds for every outcome vector $y$, so the in-sample stack picks the largest model whether or not its extra inputs carry signal.

Out of fold, with the same meta model (non-negative weights and an intercept, which comes out at 1.83), the weights are 0.068 on the four-input model, 0.283 on the nine-input model and 0.637 on the full model, adding up to 0.989, and the out-of-fold $R^2$ of the ten models goes, not monotonically, from 0.030 for age alone to 0.492 for nine and for ten inputs. The out-of-fold predictions rate the nine- and ten-input models alike (0.492 each, to three decimals), and the stack gives weight to both, and a little to the four-input model, instead of all of it to the largest.

## A stack estimates the best combination of its members

Stacking turns the choice of a model into the estimation of a combination. At the level of the population, the best linear combination of a set of models is never worse than its best member, and choosing a single model is the special case with one weight of 1; what is hard about stacking is the estimate. Predictions the base models made for their own training cases bias it toward the most flexible member: the forest took all the weight in the in-sample fit to all 442 diabetes patients and a median weight of 1.11 on Friedman's problem, and Worked problem 3 proves the effect for nested regressions, whatever the outcomes. Out-of-fold predictions judge each member by cases it did not see, and in Breiman's experiments non-negative weights gave, in his words, "consistently good results" (§1), where ridge weights were not consistent; a non-negative stack, he wrote, "appears to almost always" predict better than the best single model. What remains is the size of the gain. On Friedman's problem, where boosted stumps and the forest were good at different things, the out-of-fold stack beat its best member in all 30 training sets (adjusted p < 0.001); on the diabetes patients and the breast tumors, where a linear model scored best of the members, no stack beat it detectably; and a single model outside the set, boosting with depth-3 trees, beat the stack in 25 of the 30 training sets on Friedman's problem (adjusted p = 0.0021).

[[introduction-to-ensemble-models|Introduction to Ensemble Models]] works out when any combination of models can beat its members, for votes and averages, and why shared errors limit it. [[cross-validation-theory|What Cross-Validation Estimates]] proves what the out-of-fold predictions estimate. [[bernoulli-naive-bayes|The Bernoulli Model and Why Naive Bayes Works]] treats the miscalibrated probabilities that a logistic meta model, like Platt's method, recalibrates. [[ensemble-techniques|Ensemble Techniques]] places stacking beside bagging and boosting.

## In Python

```python
from sklearn.datasets import load_diabetes
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor, StackingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import KFold, cross_val_score
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_diabetes(return_X_y=True, scaled=False)
stack = StackingRegressor(
    estimators=[('linear', LinearRegression()),
                ('knn', make_pipeline(StandardScaler(), KNeighborsRegressor(20))),
                ('forest', RandomForestRegressor(500, max_features=3, random_state=0)),
                ('stumps', GradientBoostingRegressor(n_estimators=200, learning_rate=0.05,
                                                     max_depth=1, random_state=0))],
    final_estimator=LinearRegression(positive=True),     # non-negative weights
    cv=KFold(5, shuffle=True, random_state=1))
outer = KFold(10, shuffle=True, random_state=0)
print(cross_val_score(stack, X, y, cv=outer, scoring='r2').mean())   # nested CV: 0.478
```

`StackingRegressor` and `StackingClassifier` carry out the out-of-fold procedure: the meta model (`final_estimator`) is fitted to predictions from `cross_val_predict` with the folds given by `cv` (5-fold when `cv` is not given), and the base models are refitted to the full data for prediction. The default meta model is `RidgeCV` (penalties 0.1, 1 and 10) for regression and `LogisticRegression` for classification. For classifiers, `stack_method='auto'` stacks each model's predicted probabilities when it has them, and `passthrough=True` adds the original inputs to the level-one data. The option `cv="prefit"`, which takes base models already fitted, fits the meta model to their predictions on the full training set, and the documentation warns that if those models were trained on the same data, "there is a very high risk of overfitting": the in-sample stack of this page. These classes, defaults and the warning were checked in the scikit-learn 1.6.1 source and docstrings (`sklearn/ensemble/_stacking.py`), the version that runs the article's script, on 24 December 2026, and earlier against the 1.9.1 documentation (November 2026). Under 1.6.1 the code prints 0.478, the out-of-fold non-negative stack of the table above; the script reproduces the same stack by hand, and checks that `StackingRegressor` fitted to all 442 patients gives its weights. The numbers on this page are computed by `tools/experiments/data-science/stacking.py` in the site's repository.

## References

- Breiman, L. (1996). Stacked regressions. *Machine Learning*, 24(1), 49–64.
- Efron, B., Hastie, T., Johnstone, I., and Tibshirani, R. (2004). Least angle regression. *The Annals of Statistics*, 32(2), 407–499.
- Friedman, J. H. (1991). Multivariate adaptive regression splines. *The Annals of Statistics*, 19(1), 1–67. Section numbers follow the revised technical report, SLAC-PUB-4960 Rev (August 1990).
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Page numbers follow the authors' corrected 12th printing (13 January 2017).
- scikit-learn developers (2025). sklearn/ensemble/_stacking.py. *scikit-learn 1.6.1* [Computer software]. https://github.com/scikit-learn/scikit-learn/blob/1.6.1/sklearn/ensemble/_stacking.py Read in the installed package, 24 December 2026.
- Wolberg, W., Mangasarian, O., Street, N., and Street, W. (1993). Breast Cancer Wisconsin (Diagnostic) [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5DW2B
- Wolpert, D. H. (1992). Stacked generalization. *Neural Networks*, 5(2), 241–259. Cited from Breiman (1996, §1) and Hastie, Tibshirani and Friedman (2009, §8.8 and the bibliographic notes to chapter 8).
