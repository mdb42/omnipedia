---
title: Introduction to Ensemble Models
summary: When a combination of models can predict better than its members, and when it cannot. Majority votes of independent classifiers from the binomial distribution, with a Hoeffding bound on their error; a ceiling on the vote when voters share errors; five decision stumps whose vote does worse on 171 breast cancer tumors than their best member, and a vote weighted by log-odds that does better, neither difference significant; the ambiguity decomposition for averaged regression models, derived and checked on the diabetes study; where diversity comes from; bagging, boosting and stacking compared; and worked problems on the weighted vote and on when two averaged models beat the better one.
tags: data science, ensembles, majority vote, model averaging, diversity, bagging, boosting, stacking
parent: ensemble-techniques
---

A majority vote of classifiers with independent errors, each right with probability $p$, is right with the binomial probability that more than half are (0.9736 for 21 voters with $p = 0.7$). Adding voters drives it toward 1 when $p > 1/2$ and toward 0 when $p < 1/2$. If on a fraction $\rho$ of cases all voters copy one shared vote, the vote is never right more often than $\rho p + 1 - \rho$. For averaged regression predictions, the average's squared error equals the members' mean squared error minus their spread around the average (Krogh and Vedelsby, 1995), so the average beats its best member exactly when that spread exceeds the members' mean excess error over the best. On 171 test tumors, five stumps vote with 19 errors against the best stump's 16, and a vote weighted by log-odds makes 14; on 142 diabetes patients, averaging least squares and 20-nearest neighbors gives test MSE 3,008.0 against 3,086.1 for least squares. Limits: one split per dataset; none of the seven comparisons tested, chosen after the results were seen, is significant after Holm's correction.

Five one-question rules for diagnosing a breast tumor, put to a vote, do worse than the best of them alone. Each rule is a decision stump fitted to the Wisconsin breast cancer data (569 tumors, 30 measurements of cell nuclei in images of fine-needle aspirates; Wolberg, Mangasarian, Street and Street, 1993), and each asks a single question about one measurement. Tested on 171 tumors held out from training, the best two, which ask about the worst concave points and the worst area, are right 90.1% and 90.6% of the time. The other three, on texture, smoothness and compactness, manage between 70.2% and 74.9%. With the majority deciding, the five are right 88.9% of the time: better than their average member, worse than their best. Weighted so that the stronger stumps count for more, the same five votes are right 91.8% of the time, two tumors more than the best stump, a difference that one split of 171 tumors cannot distinguish from chance.

An **ensemble model** combines the predictions of several models, called **base models** or members, into one prediction. The stumps show both sides of the idea: a combination can outperform every model in it, and it can be dragged down by its weaker members. Which happens depends on how accurate the members are, how their errors relate to each other, and how they are combined, and those three conditions can be stated exactly for averages, and for votes under independence or a simple model of shared errors. The same conditions decide when [[bagging]], [[boosting]] and [[stacking]], the methods that build ensembles on purpose, are worth their cost.

This page assumes [[binomial-distribution|The Binomial Distribution]], the decision stumps and trees of [[introduction-to-decision-trees|Introduction to Decision Trees]], nearest-neighbor regression from [[k-nearest-neighbors|K-Nearest Neighbors]] and the held-out comparison of models in [[evaluating-model-performance|Evaluating Model Performance]]. It is the site's home of the majority, plurality and soft votes, the shared-vote model of correlated voters, the vote weighted by log-odds of accuracy and the ambiguity decomposition; the decomposition of error over training sets is at home in [[bias-variance-tradeoff|The Bias-Variance Tradeoff]]. It follows Dietterich (2000, §1), Krogh and Vedelsby (1995, §2) and Hastie, Tibshirani and Friedman (2009, §8.7).

## Base models and combining rules

An ensemble has two parts: a set of base models and a rule for combining them. For classification the simplest rule is the **majority vote** (with more than two classes, the **plurality vote**): each model names a class and the most common answer wins. A **soft vote** averages the predicted class probabilities instead and picks the class with the highest average. For regression the simplest rule is the average of the predicted numbers. Each rule has a weighted version, in which some members count for more than others, and the weights can be fixed in advance or learned from data.

The members can be the same kind of model fitted to different versions of the data, or different kinds of model fitted to the same data. A [[random-forests|random forest]], which averages hundreds of decision trees grown on resampled data, is an ensemble of the first kind, and the conditions on accuracy, shared errors and combining rule apply to it as to any other.

## A majority vote of independent voters

A vote of independent voters, each a little better than a coin, is right far more often than any one of them. Suppose $B$ classifiers each predict a two-class outcome correctly with probability $p$, and suppose, for the moment, that their errors are **independent**: whether one is right on a given case says nothing about whether another is. The number of correct votes $S$ on a case then has a binomial distribution, $S \sim \text{Bin}(B, p)$, whose probabilities [[binomial-distribution|The Binomial Distribution]] derives by counting, and with $B$ odd the majority is right when $S > B/2$:

$$\Pr(\text{majority correct}) = \sum_{k = (B+1)/2}^{B} \binom{B}{k} p^k (1 - p)^{B - k}.$$

For three voters, each right with probability 0.7, the majority is right when all three are right, with probability $0.7^3 = 0.343$, or when exactly two are, in one of three ways, with probability $3 \times 0.7^2 \times 0.3 = 0.441$. The total is 0.784, better than any single voter. With eleven voters the sum has six terms, for 6 to 11 correct votes, and comes to 0.9218; its largest term, 0.2568, is the probability of exactly eight correct votes. Dietterich (2000, §1, Fig. 1) gives the standard illustration: 21 classifiers, each with error rate 0.3 and independent errors, whose majority is wrong only when 11 or more of them are wrong at once, which happens with probability 0.026. The same calculation gives 0.0264. The table gives the probability that the majority is right, by exact calculation, for four values of $p$.

| Voters $B$ | $p = 0.45$ | $p = 0.55$ | $p = 0.6$ | $p = 0.7$ |
|---|---|---|---|---|
| 1 | 0.4500 | 0.5500 | 0.6000 | 0.7000 |
| 5 | 0.4069 | 0.5931 | 0.6826 | 0.8369 |
| 11 | 0.3669 | 0.6331 | 0.7535 | 0.9218 |
| 21 | 0.3210 | 0.6790 | 0.8256 | 0.9736 |
| 101 | 0.1562 | 0.8438 | 0.9791 | 1.0000 |

When each voter is better than a coin flip, the majority's accuracy rises toward 1 as voters are added, and the better the voters, the faster it rises. When each voter is worse than a coin flip, the majority's accuracy falls toward 0: a vote of 101 voters each right 45% of the time is right only 15.6% of the time. By the law of large numbers the fraction of correct votes approaches $p$, so the majority settles on whichever side of one half $p$ is on; Worked problem 1 turns this limit into a bound with a rate, from Hoeffding's inequality. Hastie, Tibshirani and Friedman (2009, §8.7, p. 286) make the same argument for bagging a classifier, note that the idea is popular outside statistics as the "Wisdom of Crowds", and add the caveat: "the main caveat here is 'independent,' and bagged trees are not." Dietterich (2000, §1) draws the other half of the conclusion: voters that make uncorrelated errors at rates above one half make the voted ensemble worse. A vote amplifies whatever its members have, competence or incompetence.

{{figure: majority-vote.svg | Accuracy of a majority vote as the number of voters grows. Left: independent voters each right with probability p; the vote improves without limit when p is above one half and gets worse when it is below. Right: voters right with probability 0.7 whose correctness has correlation ρ; the gain stops at a ceiling, 0.97 for ρ = 0.1 and 0.82 for ρ = 0.6, however many voters are added.}}

## Correlated voters and the ceiling on a vote

When voters share their errors, adding voters stops helping at a ceiling set by how much they share. Models fitted to the same data tend to err on the same cases: five decision stumps fitted to breast cancer tumors are wrong together, three or more at once, on 19 test tumors where independent voters of the same mean accuracy would be expected to fail together on about 10. A simple way to see what shared errors do to a vote is a model of dependence in which, on each case, with probability $\rho$ all $B$ voters copy one shared vote, which is right with probability $p$, and otherwise they vote independently. Each voter is still right with probability $p$: with probability $\rho$ it copies the shared vote, right with probability $p$, and otherwise it votes on its own, also right with probability $p$.

The correctness of any two voters in this model has correlation $\rho$. To see this, write $C_1$ and $C_2$ for the indicators that voters 1 and 2 are right. Both are right when the shared vote is used and is right, or when it is not used and both independent votes are right, so $\Pr(C_1 = C_2 = 1) = \rho p + (1 - \rho) p^2$. The covariance is this minus $p^2$, which is $\rho p - \rho p^2 = \rho p (1 - p)$, and each indicator has variance $p(1 - p)$, so the correlation is $\rho$. (For $p = 0.7$ and $\rho = 0.3$: $\Pr(C_1 = C_2 = 1) = 0.553$ and the covariance is $0.063 = 0.3 \times 0.21$.) Conditioning on whether the shared vote is used gives the majority's accuracy in the same way: on a fraction $\rho$ of cases the vote is unanimous and right with probability $p$, and on the rest it is the independent majority. The majority is right with probability

$$\rho\, p + (1 - \rho) \Pr\bigl(\text{Bin}(B, p) > B/2\bigr).$$

As $B$ grows, the second probability goes to 1 (for $p > 1/2$), but the first term does not change: on the fraction $\rho$ of cases where the voters move together, the ensemble is exactly as good as one voter. With $p = 0.7$ the accuracy can never exceed $0.7\rho + (1 - \rho)$, which is 0.97 for $\rho = 0.1$, 0.91 for $\rho = 0.3$ and 0.82 for $\rho = 0.6$. With $\rho = 0.3$ the vote of 21 voters is right with probability 0.8915, within 0.02 of its ceiling. A simulation of 200,000 votes of 21 such voters with $\rho = 0.3$ (seed 742) gives an accuracy of 0.8917 against the formula's 0.8915, and a correlation between two voters of 0.302.

The same floor appears for averages. Hastie, Tibshirani and Friedman (2009, §15.2, eq. 15.1) give the variance of an average of $B$ identically distributed predictions with variance $\sigma^2$ and positive pairwise correlation $\rho$ as $\rho\sigma^2 + (1 - \rho)\sigma^2/B$, which falls toward $\rho\sigma^2$, not toward zero, and [[random-forests|Random Forests]] derives it and builds its method on lowering $\rho$. In the vote as in the average, adding members removes only the part of their errors that is not shared (the parallel is the site's).

## Why the five stumps vote worse than their best member

The five breast cancer stumps lose to their best member for two reasons: their errors cluster, and a plain majority lets the weak outvote the strong. They were fitted to 398 tumors (a stratified 70/30 split, the split used in [[random-forests|Random Forests]]) and tested on the other 171. Each stump asks whether one measurement is at or below a threshold and predicts benign if it is. The table gives each rule and its test results.

| Stump | Rule (benign if) | Test accuracy | Errors |
|---|---|---|---|
| worst concave points | ≤ 0.1423 | 0.901 | 17 |
| worst area | ≤ 874.85 | 0.906 | 16 |
| mean texture | ≤ 19.365 | 0.725 | 47 |
| worst smoothness | ≤ 0.1364 | 0.702 | 51 |
| mean compactness | ≤ 0.0976 | 0.749 | 43 |
| majority vote | 3 of 5 | 0.889 | 19 |

The stumps' mean accuracy is 0.796. Five independent voters with that accuracy would form a majority that is right with probability 0.939, and five independent voters with the stumps' own unequal accuracies would reach 0.945. The actual vote reaches 0.889, with 19 errors. If the stumps erred independently with their own accuracies, and the 171 tumors were independent, 19 or more vote errors would have probability 0.0028 (0.0081 with the mean accuracy), so the independence calculation does not describe these stumps. The pairwise correlations between the stumps' correctness are small on average, 0.115, but range from −0.144 to 0.438, and the errors cluster: on 19 tumors three or more stumps are wrong together, against about 10 expected under independence (10.4 with the mean accuracy, 9.4 with the stumps' own).

{{figure: stump-votes.svg | How many of the five stumps are right on each of the 171 test tumors, observed (solid) and expected if the stumps erred independently with their mean accuracy, 0.796 (hatched). The vote is wrong when two or fewer are right. Errors cluster: more tumors fool most of the stumps at once, and more are classified correctly by all five, than independence predicts.}}

**Example (accurate and diverse members are enough).** Dietterich (2000, §1) writes that "a necessary and sufficient condition for an ensemble of classifiers to be more accurate than any of its individual members is if the classifiers are accurate and diverse", crediting the condition to Hansen and Salamon (1990), with "accurate" meaning better than random guessing on new cases and "diverse" meaning that two members make different errors. His ensembles are combined "in some way (typically by weighted or unweighted voting)" (§1). The argument he gives for the condition is the binomial calculation for independent voters of equal accuracy. Without independence the condition is not sufficient, as a small construction of the site's shows. Take ten equally likely cases of a two-class problem and three classifiers, each right on six: A on cases 1 to 6, B on cases 1 to 4, 7 and 8, C on cases 1 to 4, 9 and 10. Each is accurate (right 60% of the time), and they are diverse: their error sets differ, though each pair shares two errors. The majority is right only on cases 1 to 4, 40% of the time, worse than every member. No weighting helps: with three voters and two classes, a voter whose weight exceeds the other two together decides alone, and otherwise any two outweigh the third and the weighted vote is the majority, so every weighted vote either copies one member (60%) or is the majority (40%).

The five stumps illustrate the same failure, less cleanly. All five are accurate in Dietterich's sense (the weakest is right on 70.2% of the test tumors), and no two make exactly the same errors, yet their plain majority vote, with 19 errors, does worse on this split than the worst-area stump, with 16: a difference of three errors that one split cannot distinguish from chance (exact McNemar p = 0.69). The weighted vote of the same five stumps makes 14 errors, fewer than the best stump, so on this split the stumps are a case where the plain vote fails, not a counter-example to Dietterich's condition as he states it.

The unequal accuracy is the second problem. A majority vote counts every member equally, so the three weak stumps can outvote the two strong ones, and on these data they do: on 5 of the 171 test tumors the two strong stumps agreed and were right, and all three weak stumps voted the other way. Weighting fixes this. The reasoning is that of [[naive-bayes|Naive Bayes]], applied to votes instead of features. Write $c$ for a class, $\bar c$ for the other, $v_1, \dots, v_B$ for the votes, and $\pi_c$ for the prior probability of $c$. If the members are independent given the true class, Bayes' rule gives

$$\ln \frac{\Pr(c \mid v_1, \dots, v_B)}{\Pr(\bar c \mid v_1, \dots, v_B)} = \ln \frac{\pi_c}{\pi_{\bar c}} + \sum_{k=1}^{B} \ln \frac{\Pr(v_k \mid c)}{\Pr(v_k \mid \bar c)}.$$

If member $k$ is right with probability $p_k$ whichever the true class, a vote for $c$ has $\Pr(v_k \mid c) = p_k$ and $\Pr(v_k \mid \bar c) = 1 - p_k$, so it adds $\ln[p_k / (1 - p_k)]$; a vote against $c$ adds the negative of the same amount. With equal priors the posterior favors $c$ exactly when the votes for $c$ outweigh the votes against it, each vote weighted by the log-odds of its member's accuracy. That weighted vote is therefore the Bayes rule for members that are independent given the class, each right with the same known probability whichever the class, under equal priors.

Estimating each $p_k$ from the training data gives weights of 2.54 for each of the two strong stumps, 1.41 for compactness, 1.03 for texture and 0.95 for smoothness. The two strong stumps together (5.09) now outweigh the other three (3.39), so the weak stumps decide only when the strong ones disagree. The weighted vote, which leaves out the prior term, makes 14 errors, an accuracy of 0.918. It differs from the plain vote on exactly the 5 tumors where the weak stumps had outvoted the strong ones, and is right on all 5. Worked problem 2 adds the prior and lets the accuracies depend on the class. [[boosting|AdaBoost]], in the form derived in Boosting, gives each of its members a weight of exactly half this log-odds, computed on reweighted data (the halving does not change any vote, since it scales every weight alike), and [[stacking]] learns the weights by fitting a model to the members' predictions.

How much of this would survive another split is not settled by these numbers. Counted tumor by tumor, the plain vote was right on 11 tumors that the worst-area stump got wrong and wrong on 14 it got right; the weighted vote was right on 11 that the stump got wrong and wrong on 9 it got right; and the weighted vote beat the plain vote on 5 tumors and lost on none. Exact McNemar tests, with the tumor as the unit, give p = 0.69, 0.82 and 0.0625. They belong to a family of seven comparisons this page tests, chosen after the counts had been seen: these three, the class-dependent vote of Worked problem 2 against the best stump (p = 0.45), and the three averages of diabetes models in the section on the ambiguity decomposition. Within it Holm's correction gives 1, 1 and 0.4375 for these three, and 1 for the class-dependent vote. The tests hold the fitted stumps fixed, and they say nothing about how the stumps would vary with the 398 training tumors. Repeating the split many times would measure that variation, and it was not done here.

## The ambiguity decomposition for averaged predictions

For averaged regression predictions, the gain from averaging can be written exactly, for any set of predictions and any single case, with no assumption about independence. The identity says that the average's squared error is the members' average squared error minus their disagreement. It follows from splitting each member's error into two parts and noticing that one cross term vanishes. Let $f_1, \dots, f_B$ be the members' predictions for a case with outcome $y$, and $\bar{f} = \frac{1}{B}\sum_k f_k$ their average. Write each member's error as the ensemble's error plus the member's distance from the average, $f_k - y = (\bar{f} - y) + (f_k - \bar{f})$, square, and average over the members:

$$\frac{1}{B}\sum_{k=1}^{B} (f_k - y)^2 = (\bar{f} - y)^2 + \frac{2}{B}(\bar{f} - y)\sum_{k=1}^{B} (f_k - \bar{f}) + \frac{1}{B}\sum_{k=1}^{B} (f_k - \bar{f})^2.$$

The middle sum is zero, because the deviations from an average add to zero. Rearranging,

$$(\bar{f} - y)^2 = \underbrace{\frac{1}{B}\sum_{k} (f_k - y)^2}_{\text{average member error}} - \underbrace{\frac{1}{B}\sum_{k} (f_k - \bar{f})^2}_{\text{ambiguity}}.$$

Krogh and Vedelsby (1995, §2, eqs. 1 to 10) derived this identity for ensembles of neural networks, for any weighted average whose weights are positive and sum to one, and called the second term the **ambiguity**: the spread of the members' predictions around their average, a measure of how much they disagree. They note that it can be estimated from inputs alone, without the outcomes. It cannot be negative, so the squared error of the average is never larger than the average squared error of the members, and it is smaller by exactly the amount the members disagree. Averaging the identity over test cases gives the same statement for mean squared errors.

Subtracting the best member's error from both sides turns the identity into a condition. Write $E_k$ for member $k$'s mean squared error, $\bar E$ for their mean and $E_{\min}$ for the smallest. Then the average beats its best member exactly when the mean ambiguity exceeds $\bar E - E_{\min}$, the members' mean excess error over the best: to improve on the average member the members need only disagree, but to improve on the best they must disagree by more than they differ in accuracy.

The diabetes study used on the site's regression pages (442 patients, ten baseline measurements, disease progression after a year; Efron, Hastie, Johnstone and Tibshirani, 2004) shows the identity at work. Three models were fitted to 300 patients and tested on the other 142: least squares on all ten inputs, 20-nearest-neighbor regression on standardized inputs (see [[k-nearest-neighbors|K-Nearest Neighbors]]) and a depth-3 regression tree. The table gives each model's test error and the errors of two averages.

| Model | Test MSE | Test $R^2$ |
|---|---|---|
| least squares | 3,086.1 | 0.420 |
| 20-nearest neighbors | 3,173.6 | 0.404 |
| depth-3 tree | 4,287.5 | 0.195 |
| average of the three | 3,136.5 | 0.411 |
| average of the first two | 3,008.0 | 0.435 |

For the three-model average, the members' mean MSE is 3,515.8 and their mean ambiguity is 379.3; the difference, 3,136.5, is the ensemble's MSE to the last digit. The average beats the typical member by a wide margin but not the best one: the members' mean excess over least squares is 429.6, more than the ambiguity, because the tree is much worse than the others and much of its disagreement with them is simply error. Averaging only least squares and nearest neighbors comes out below both: their mean MSE is 3,129.9, their mean excess over least squares only 43.7, and their ambiguity 121.9, enough to bring the average to 3,008.0, below the better member's 3,086.1. Their errors are highly correlated, 0.927, yet the remaining disagreement outweighs the gap in accuracy between them.

On these 142 patients the identity is exact, but the rankings it produces are small next to the noise of one test set. Paired t-tests on the patients' squared errors, with the patient as the unit, compare each average with least squares: the two-model average is lower by 78.2 on average and lower for 74 of the 142 patients (p = 0.43); the three-model average is higher by 50.3 (p = 0.71); and the average of least squares and the tree is higher by 241.5 (p = 0.16). These three tests, with four McNemar tests of the stump votes in the section on the five stumps, form a family of seven chosen after the results had been seen; within it none is significant after Holm's correction (adjusted p of 1, 1 and 0.95). The tests hold the 300 training patients fixed, so they say nothing about how often the two-model average would win on another split.

The bias-variance decomposition has the same algebra with a different average. Krogh and Vedelsby (1995, §2) note that their identity expresses the trade-off between bias and variance in the ensemble, but with averages over members where the usual relation averages over possible training sets. Averaged over training sets drawn from the population instead of over members, the same two steps give the inequality behind [[bagging|Bagging]]: the ideal aggregate, a method's prediction averaged over such training sets, has expected squared error lower than a single fit's by the variance of that fit (Hastie, Tibshirani and Friedman, 2009, §8.7, eq. 8.52). Bagging replaces the population by bootstrap samples, so the inequality is not a guarantee for it; Hastie et al. say only that it "suggests" bagging "will often decrease mean-squared error" (p. 285).

## Where diversity comes from

Identical models make identical predictions, and combining them changes nothing. Krogh and Vedelsby (1995, §1) put the point directly: "there is no more information to be gained from a million identical networks than there is from just one of them". By the ambiguity decomposition, a combination gains only through disagreement, and ensemble methods differ mainly in how they make their members disagree:

- **Different data.** [[bagging|Bagging]] fits each member to a bootstrap sample, a random resample of the training cases, so each sees a slightly different dataset.
- **Different emphasis.** [[boosting|Boosting]] fits each member to a reweighted version of the data in which the cases the ensemble so far handles badly count for more.
- **Different inputs.** A [[random-forests|random forest]] restricts each split of each tree to a random subset of the inputs.
- **Different algorithms.** [[stacking|Stacking]] combines models built on different assumptions, such as a linear model, a nearest-neighbor model and a forest, and learns how much to trust each.
- **Different starting points.** Methods that search for a solution from a random start, such as neural networks trained by gradient descent, give different answers on each run. By the ambiguity decomposition, the average of several runs has a squared error no larger than the runs' average, and smaller by however much the runs disagree.

Dietterich (2000, §1, Fig. 2) gives three reasons why a combination may be better than the single model a learning method finds. The first is statistical: with too little data for the space of models searched, many models fit the training data about equally well, and averaging their votes reduces the risk of choosing a poor one. The second is computational: training procedures such as greedy tree growing and gradient descent are local searches that can stop at local optima, and an ensemble built from searches started at many points may approximate the true function better than any one of them. The third is representational: the true function may not be representable by any single model in the space, and forming weighted sums of models from it may expand the space of representable functions. For example (ours, not Dietterich's), a sum of axis-aligned decision stumps can approximate a diagonal boundary that no single stump can draw; [[boosting|Boosting]] works this case.

## Bagging, boosting and stacking

The three standard ways of building an ensemble differ in where their members' diversity comes from and in how the members are combined.

**[[bagging|Bagging]]** (bootstrap aggregating; Breiman, 1996a) fits the same kind of model to many bootstrap samples of the training data and averages the results or takes a plurality vote. Breiman's abstract names the condition: "The vital element is the instability of the prediction method." Bagging helps methods whose fitted model changes a lot when the data change, such as fully grown decision trees; for stable ones it does little and "can slightly degrade" their performance (§1), and in his simulations the bagged error passed the unbagged error for linear regression using all variables, "a fairly stable procedure" (§5.3). The members are fitted independently, so they can be fitted in parallel.

**[[boosting|Boosting]]** fits models in sequence, each to a version of the data that emphasizes what the ensemble so far gets wrong, and adds them with weights. AdaBoost (Freund and Schapire, 1997, §4, Fig. 2) reweights the cases; gradient boosting (Friedman, 2001) fits each new tree to the negative gradient of the loss at the current fit, which for squared error is the current residual (Hastie, Tibshirani and Friedman, 2009, §10.10, Algorithm 10.3). Boosting builds a flexible model out of simple ones, such as stumps or small trees, and so can reduce bias, as the diagonal boundary in [[boosting|Boosting]] shows; Breiman (1998, abstract) reports that combining by arcing, his name for adaptive resampling of the AdaBoost kind, also reduces variance significantly. Each member depends on the ones before it, so the members must be fitted one at a time.

**[[stacking|Stacking]]** (Wolpert, 1992; Breiman, 1996b) combines different kinds of model by fitting a second-level model, the **meta model**, to their predictions. Breiman (1996b, §1, p. 50) explains why it is fitted to cross-validated predictions: combining coefficients chosen to minimize squared error on the same data the members were fitted to "will overfit the data". He also constrains the coefficients to be non-negative, because the members' predictions are strongly correlated and unconstrained coefficients are highly sensitive to small changes in the data. The table summarizes the three methods as they are typically used.

| | Bagging | Boosting | Stacking |
|---|---|---|---|
| Members | one kind, usually flexible (deep trees) | one kind, usually simple (stumps, small trees) | several different kinds |
| Source of diversity | bootstrap samples | reweighted cases or fitted residuals | different algorithms |
| Combination | plain average or vote | weighted sum, weights set by the algorithm | meta model fitted to cross-validated predictions |
| Fitting | parallel | sequential | members in parallel, then the meta model |
| Mainly reduces | variance | bias, and also variance (Breiman, 1998) | depends on the members |

The table is a summary of typical use, not a set of rules. Bagging can be applied to any model, boosting to trees of any size, and stacking can include bagged and boosted members among its base models.

The same conditions decide whether combining helps outside prediction. [[rank-fusion|Rank Fusion]] merged the rankings of BM25, query likelihood and TF-IDF on all 225 Cranfield queries, and no fusion beat BM25 alone; that page notes that the three rankers share most of their nonrelevant documents. [[hybrid-retrieval|Hybrid Retrieval]] fused BM25 with a dense retriever whose nonrelevant overlap with BM25, 0.433, is about half that of the lexical pairs (0.72 to 0.87 in Rank Fusion), and reciprocal rank fusion beat both inputs. The parallel with shared errors in a vote is the site's reading; neither page varied the overlap to test it.

## What an ensemble costs

An ensemble gives up the readability of its members. One stump or one small tree can be checked by a person; a weighted vote of 500 trees cannot, and has to be understood through summaries such as the variable importance measures described in [[random-forests|Random Forests]]. Hastie, Tibshirani and Friedman (2009, §8.7, p. 286) make the point for bagging: "a bagged tree is no longer a tree". An ensemble of $B$ members also costs $B$ fits to train, $B$ models to store and $B$ predictions to evaluate each case.

The gains have limits too. Combining models cannot remove errors they all share, as the shared-vote model shows, and members worse than chance make a vote worse. When one model already captures the structure in the data, combining it with weaker ones may add little. On the diabetes data, under 10-fold cross-validation, a random forest of 500 trees reaches $R^2$ 0.443 against 0.484 for linear regression on the ten inputs ([[multiple-linear-regression|Multiple Linear Regression]]), a shortfall that [[random-forests|Random Forests]] reports as not significant after correction, and [[stacking]] finds no stack of four models that beats least squares alone. Whether an ensemble is worth its costs is an empirical question, answered by comparing it with its best member on data neither has seen ([[cross-validation]]), with a test that accounts for the noise of the comparison. [[evaluating-model-performance|Evaluating Model Performance]] treats that comparison in practice, and [[prediction-error-and-model-choice|Prediction Error and Model Choice]], in the Statistics collection, proves what cross-validation estimates.

## Terms used on this page

- **Ambiguity**: the spread of the members' predictions around their average, the mean of $(f_k - \bar f)^2$; it measures disagreement and needs no outcomes.
- **Base model (member)**: one of the models an ensemble combines.
- **Ensemble model**: a model that combines the predictions of several base models into one.
- **Independent errors**: whether one member is right on a case says nothing about whether another is.
- **Majority vote, plurality vote**: each member names a class and the most common answer wins; "majority" for two classes, "plurality" for more.
- **Meta model**: in stacking, the model fitted to the base models' predictions.
- **Shared-vote model**: a model of correlated voters in which, on a fraction $\rho$ of cases, every voter copies one shared vote.
- **Soft vote**: the class with the highest average predicted probability.
- **Stump**: a decision tree of depth 1, a single threshold question about one input.
- **Weighted vote by log-odds**: a vote in which member $k$'s vote counts $\ln[p_k / (1 - p_k)]$, where $p_k$ is its accuracy.

## Worked problems

The problems are posed on this page's examples, and the page's script prints and asserts each number.

**Problem 1 (how fast a vote of independent voters improves).** For $B$ independent voters, each right with probability $p > 1/2$, bound the probability that the majority is wrong, and find how many voters with $p = 0.7$ make it smaller than 0.01.

*Solution.* Let $W$ be the number of wrong votes, a sum of $B$ independent indicators each with mean $1 - p$. With $B$ odd the majority is wrong exactly when $W > B/2$, so only if the fraction wrong $W/B$ exceeds its mean by at least $t = p - 1/2$. Hoeffding's (1963, Theorem 1, inequality 2.3) inequality for independent variables in $[0, 1]$ ([[concentration-inequalities|Concentration Inequalities: Hoeffding and Bernstein]]) bounds that probability, for $0 < t < p$:

$$\Pr(\text{majority wrong}) \le \Pr\bigl(W/B - (1 - p) \ge t\bigr) \le e^{-2Bt^2} = e^{-2B(p - 1/2)^2}.$$

This proves the limit stated for independent voters: for any $p > 1/2$ the error goes to 0, at least exponentially fast in $B$. For $p < 1/2$ the same inequality, applied to the correct votes, shows that the majority's accuracy goes to 0: the majority is right only if the fraction correct exceeds its mean $p$ by at least $1/2 - p$, which has probability at most $e^{-2B(1/2 - p)^2}$. With $p = 0.7$, $t = 0.2$ and the bound is $e^{-0.08B}$:

| Voters $B$ | Exact error | Bound $e^{-0.08B}$ |
|---|---|---|
| 5 | 0.1631 | 0.6703 |
| 21 | 0.0264 | 0.1864 |
| 101 | 0.0000129 | 0.000310 |

The bound is valid but loose, by a factor of about 7 at 21 voters and 24 at 101. It falls below 0.01 when $0.08B > \ln 100$, so from $B = 59$ (the smallest odd number above 57.6); the exact binomial sum falls below 0.01 from $B = 31$. Both rest on independence. In the shared-vote model the error can never fall below $\rho(1 - p)$, the share of cases on which the voters move together and are wrong.

**Problem 2 (the weighted vote, with the prior and with class-dependent accuracies).** The weighted vote of the five breast cancer stumps leaves out the prior log-odds and assumes each stump is equally accurate on both classes. Put both back and count the test errors.

*Solution.* The 398 training tumors are 250 benign and 148 malignant, so the prior log-odds of benign is $\ln(250/148) = 0.5242$. Added to the symmetric weighted vote, it changes no decision on the 171 test tumors: still 14 errors. A vote total that the prior could flip would have to lie within 0.52 of zero, and none does.

For class-dependent accuracies, the derivation of the weighted vote applies with $\Pr(v_k \mid c)$ estimated separately for each class. A benign vote from stump $k$ adds $\ln[\Pr(\text{votes benign} \mid \text{benign}) / \Pr(\text{votes benign} \mid \text{malignant})]$ to the log-odds of benign, and a malignant vote adds $\ln[\Pr(\text{votes malignant} \mid \text{benign}) / \Pr(\text{votes malignant} \mid \text{malignant})]$, which is negative. The table gives both weights for each stump, estimated on the training tumors.

| Stump | Benign vote | Malignant vote |
|---|---|---|
| worst concave points | +1.878 | −3.415 |
| worst area | +1.837 | −3.561 |
| mean texture | +1.027 | −1.026 |
| worst smoothness | +0.836 | −0.986 |
| mean compactness | +1.738 | −1.316 |

The two strong stumps rarely call a benign tumor malignant (2.8% and 2.4% of the benign training tumors), so their malignant votes weigh almost twice their benign votes. Without the prior these weights make 12 errors on the test tumors; with the prior, the rule that is Bayes-optimal if the stumps are independent given the class, they make 15. The rule that should be best is the worst of the four on this split. Its optimality rests on independence given the class, which was not checked here. The clustering of the stumps' errors (19 test tumors with three or more stumps wrong, against about 10 expected under unconditional independence) is consistent with dependence but is not a test of it, since it ignores the class. If the stumps are dependent given the class, adding their log-likelihood ratios counts shared evidence more than once; that explanation of the result is the site's reading and was not tested. Exact McNemar tests on the tumors, chosen after the counts had been seen and outside the page's family of seven, find none of the differences among the rules significant: the class-dependent rule without the prior beat it with the prior on 4 tumors and lost on 1 (p = 0.375), the symmetric vote beat the class-dependent rule with the prior on 2 and lost on 1 (p = 1), and the class-dependent rule without the prior beat the symmetric vote on 5 and lost on 3 (p = 0.73). Against the best stump, the class-dependent rule without the prior was right on 10 tumors the stump got wrong and wrong on 6 it got right (p = 0.45, within the family; Holm-adjusted 1). The four rules were not compared over repeated splits.

**Problem 3 (when the average of two models beats the better one).** For two regression models with test MSEs $E_1 \le E_2$, find the condition under which their average has lower MSE than the better model, and apply it to the diabetes models.

*Solution.* With two members the ambiguity of a case is $\frac12[(f_1 - \bar f)^2 + (f_2 - \bar f)^2] = (f_1 - f_2)^2/4$, since each member sits half the difference away from the average. Write $D$ for the mean of $(f_1 - f_2)^2$ over the test cases. The ambiguity decomposition gives

$$\text{MSE}(\bar f) = \frac{E_1 + E_2}{2} - \frac{D}{4},$$

which is below $E_1$ exactly when $D > 2(E_2 - E_1)$: the models must disagree, in mean square, by more than twice their gap in accuracy. This is the general condition of the ambiguity section with $B = 2$, since the mean excess over the better model is $(E_2 - E_1)/2$. For least squares and 20-nearest neighbors, $D = 487.6$ against $2(E_2 - E_1) = 175.0$, so the average wins on these test patients, with MSE 3,008.0 against 3,086.1. For least squares and the depth-3 tree, $D = 1{,}436.9$ but the gap is large, $2(E_2 - E_1) = 2{,}402.7$, so the average loses: 3,327.6. The tree disagrees with least squares a lot, but not enough to pay for its errors.

An unequal weight can do better. Minimizing the MSE of $w f_1 + (1 - w) f_2$ over $w$ gives $w^* = (E_2 - C)/(E_1 + E_2 - 2C)$, where $C$ is the mean product of the two models' errors; for least squares and the tree, $w^* = 0.918$ and the MSE is 3,076.5, slightly below least squares alone, and for least squares and nearest neighbors $w^* = 0.590$ and the MSE is 3,004.1. These weights were chosen on the test patients, so 3,076.5 and 3,004.1 are the lowest test MSEs any fixed weight can reach on these 142 patients; a weight chosen on other data does no better here, and the figures are optimistic as estimates for new patients. Choosing the weights on data the models were not fitted to, and judging them on other data, is the procedure of [[stacking|Stacking]].

## What disagreement is worth

For averaged predictions, a combination improves on its members only through the part of their errors they do not share, and it improves on its best member only when that disagreement outweighs how much worse the other members are. The ambiguity decomposition makes this exact. On the diabetes test patients, least squares and nearest neighbors disagree by more than their small gap in accuracy and their average comes out lower than either, while adding the much weaker depth-3 tree brings in more error than disagreement. For votes there is no such identity: the binomial calculation gives the gain from independent voters, the shared-vote model a ceiling when they move together, a construction of three voters shows that accurate and diverse members can vote worse than each of them, and the five stumps show both failures at once on one split: clustered errors, and weak members outvoting strong ones until the votes are weighted by log-odds. On one split of each dataset none of the seven comparisons tested is significant, so the numbers illustrate the identities rather than rank the methods.

[[bagging|Bagging]] creates the disagreement by fitting one method to bootstrap samples and shows which methods have enough variance to gain from it. [[random-forests|Random Forests]] lowers the correlation between bagged trees by restricting each split to a random subset of the inputs. [[boosting|Boosting]] derives AdaBoost's half-log-odds weights and shows boosted stumps reducing the bias that bagging cannot. [[stacking|Stacking]] learns the combining weights from out-of-fold predictions, the honest version of the weights that Problem 3 chose on the test patients.

## In Python

scikit-learn combines fitted models of different kinds with `VotingClassifier` and `VotingRegressor`:

```python
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.naive_bayes import GaussianNB
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_breast_cancer(return_X_y=True)
vote = VotingClassifier(
    estimators=[('logistic', make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000))),
                ('bayes', GaussianNB()),
                ('forest', RandomForestClassifier(500, random_state=0))],
    voting='soft')                       # 'hard' counts votes; 'soft' averages probabilities
cv = StratifiedKFold(10, shuffle=True, random_state=0)
print(cross_val_score(vote, X, y, cv=cv).mean())
```

`voting='hard'` is the majority vote and `voting='soft'` averages the predicted probabilities; the optional `weights` argument gives a weighted vote. (Class names and arguments checked against scikit-learn 1.6.1, November 2026; the code runs under 1.6.1.) [[bagging|Bagging]], [[boosting|Boosting]] and [[stacking|Stacking]] each introduce their own scikit-learn classes. The numbers on this page are computed by `tools/experiments/data-science/introduction-to-ensemble-models.py` in the site's repository, which asserts the values the page states.

## References

- Breiman, L. (1996a). Bagging predictors. *Machine Learning*, 24(2), 123–140. Technical report version (Department of Statistics, University of California, Berkeley, Technical Report No. 421, September 1994); section numbers and quotations follow it.
- Breiman, L. (1996b). Stacked regressions. *Machine Learning*, 24(1), 49–64.
- Breiman, L. (1998). Arcing classifiers (with discussion). *The Annals of Statistics*, 26(3), 801–849. Abstract only.
- Dietterich, T. G. (2000). Ensemble methods in machine learning. In J. Kittler and F. Roli (Eds.), *Multiple Classifier Systems* (Lecture Notes in Computer Science, Vol. 1857, pp. 1–15). Springer. Author's version.
- Efron, B., Hastie, T., Johnstone, I., and Tibshirani, R. (2004). Least angle regression. *The Annals of Statistics*, 32(2), 407–499.
- Freund, Y., and Schapire, R. E. (1997). A decision-theoretic generalization of on-line learning and an application to boosting. *Journal of Computer and System Sciences*, 55(1), 119–139.
- Friedman, J. H. (2001). Greedy function approximation: A gradient boosting machine. *The Annals of Statistics*, 29(5), 1189–1232. Cited from Hastie, Tibshirani and Friedman (2009, §10.10 and bibliographic notes to chapter 10).
- Hansen, L. K., and Salamon, P. (1990). Neural network ensembles. *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 12(10), 993–1001. Cited from Dietterich (2000, §1).
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Page numbers follow the authors' corrected 12th printing (13 January 2017).
- Hoeffding, W. (1963). Probability inequalities for sums of bounded random variables. *Journal of the American Statistical Association*, 58(301), 13–30.
- Krogh, A., and Vedelsby, J. (1995). Neural network ensembles, cross validation, and active learning. In G. Tesauro, D. Touretzky and T. Leen (Eds.), *Advances in Neural Information Processing Systems 7* (pp. 231–238). MIT Press.
- Wolberg, W., Mangasarian, O., Street, N., and Street, W. (1993). Breast Cancer Wisconsin (Diagnostic) [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5DW2B
- Wolpert, D. H. (1992). Stacked generalization. *Neural Networks*, 5(2), 241–259. Cited from Breiman (1996b, §1).
