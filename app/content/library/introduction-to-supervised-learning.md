---
title: Introduction to Supervised Learning
summary: The setup shared by methods that learn from labeled examples, and the benchmark they are measured against. Inputs, outputs and the training set; regression and classification; the regression function and the Bayes classifier derived as the best predictions under squared error and 0-1 loss; the Bayes error rate, 0.1816 on a simulated two-class mixture on which 15-nearest neighbors, Gaussian naive Bayes and logistic regression are compared; Gaussian naive Bayes worked by hand on a test wine; parametric and nonparametric methods; prediction and explanation. Worked problems on the shape of the naive Bayes boundary, the assumption that limits naive Bayes on the mixture, and the best straight line, computed exactly.
tags: data science, supervised learning, classification, Bayes classifier, Bayes error rate, Naive Bayes, generative models
parent: supervised-learning
---

The best prediction of a number under squared error is its conditional mean given the inputs, the regression function, with expected error the conditional variance; under 0-1 loss the best rule predicts the most probable class, and its error rate, the Bayes error rate, is for two classes the overlap of the prior-weighted class densities. On a simulated problem with two classes of three round normal clusters each, the Bayes error rate is 0.1816; over 100 training sets of 200, mean test errors are 0.1997 for 15-nearest neighbors, 0.2820 for Gaussian naive Bayes and 0.2928 for logistic regression (scikit-learn 1.6.1 defaults). The best straight line errs at 0.2337, computed exactly: for logistic regression's line fitted to 200,000 instances (0.2927), the straight form costs 0.0521 and fitting by a misspecified likelihood 0.0590. Dropping naive Bayes's independence gains 0.0072; three clusters per class reach 0.1903. Limits: one simulated problem, with a curved Bayes boundary; a near-linear boundary was not measured; the cluster model was given the true number of clusters.

A bottle of wine arrives with its chemistry measured and its grape unknown. The wine data (Aeberhard and Forina, 1992) record thirteen chemical measurements, among them alcohol content, flavanoids and proline, for 178 wines grown in the same region of Italy, together with the cultivar of grape each wine came from: 59 from the first cultivar, 71 from the second and 48 from the third. The 178 wines are worked examples, each pairing measurements with the right answer. One of them, held out below as a test wine, has 13.49% alcohol and flavanoids of 1.84. Its alcohol content is typical of the first and third cultivars and unusually high for the second; its flavanoids are typical of the second and far outside the usual range of the other two. A rule that names its cultivar has to weigh two pieces of evidence that point different ways.

**Supervised learning** is the construction, from examples whose outputs are known, of a rule that predicts the output of new examples from their inputs. Every method of [[regression-in-practice|Regression in Practice]], from [[simple-linear-regression|simple linear regression]] to [[logistic-regression|logistic regression]], is supervised learning, and so are [[introduction-to-decision-trees|decision trees]], the [[introduction-to-ensemble-models|ensembles]] built from them, [[k-nearest-neighbors|k-nearest neighbors]], [[naive-bayes|naive Bayes]] and [[support-vector-machines|support vector machines]]. They share a setup and a benchmark: the best prediction any method could make if the distribution of the data were known. Measuring a method against that benchmark separates the error that is in the data from the error that the method's assumptions add.

This page assumes conditional probability, conditional expectation and Bayes' theorem, as [[conditional-probability-and-total-probability|Conditional Probability and the Law of Total Probability]], [[conditional-expectation|Conditional Expectation and the Laws of Total Expectation and Variance]] and [[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]] present them. It is the home of the supervised setup and its vocabulary, of the regression function and the Bayes classifier as the best predictions under squared error and 0-1 loss, of the Bayes error rate, and of the simulated two-class problem that [[k-nearest-neighbors|K-Nearest Neighbors]] and [[support-vector-machines|Support Vector Machines]] also use. It follows James, Witten, Hastie and Tibshirani (2021, §§2.1–2.2 and §4.4) and Hastie, Tibshirani and Friedman (2009, §§2.3–2.4).

## Inputs, outputs and the training set

In supervised learning each example is an **instance**, one row of a dataset: one wine, one patient, one email. It has an **output** $y$, the quantity to be predicted, and a vector of $p$ **inputs** $x = (x_1, \dots, x_p)$ from which the prediction is made. The inputs are also called predictors, independent variables or features, and the output the response or dependent variable (James, Witten, Hastie and Tibshirani, 2021, §2.1); [[introduction-to-regression|Introduction to Regression]] discusses these names and why calling an input "independent" does not make it a cause. An instance whose output is known is **labeled**. The **training set** is a collection of $n$ labeled instances,

$$\mathcal{T} = \{(x_1, y_1), (x_2, y_2), \dots, (x_n, y_n)\},$$

where $x_i$ is the input vector of the $i$th instance and $y_i$ its output (James et al., 2021, §2.1.2). A supervised method uses $\mathcal{T}$ to construct a prediction rule $\hat{f}$, and then predicts $\hat{y} = \hat{f}(x)$ for new instances whose inputs are known and whose output is not. The word "supervised" refers to the labels: during training, the known outputs show the method what it should have predicted. In **unsupervised learning** there are no labels, and the task is to find structure among the inputs alone, such as groups of similar instances ([[introduction-to-unsupervised-learning|Introduction to Unsupervised Learning]]).

Which column is the output is a decision about the question, not a property of the data. A merchant who wants to check the label on a bottle treats the cultivar as the output and the chemistry as inputs. A winemaker who wants to predict a wine's alcohol content from its other measurements treats alcohol as the output, and the cultivar can become one of the inputs.

## Regression and classification

Supervised problems divide in two by the type of the output (James et al., 2021, §2.1.5). When the output is a number, such as disease progression, price or temperature, the task is **regression**. When it is one of a fixed set of categories, such as a cultivar, malignant or benign, or spam or not, the task is **classification**, and a method that performs it is a **classifier**. The type of the inputs does not enter the distinction: a classifier can use numerical inputs, and a regression can use categorical ones, once they are coded (§2.1.5).

Some outputs can be framed either way, and the framing is a modeling choice. A rating from 1 to 10 can be predicted as a number, which allows a prediction such as 7.3 and treats the step from 3 to 4 as the same size as the step from 7 to 8, or as ten categories, which makes no such assumption but also ignores that 7 is closer to 8 than to 2. Methods blur the line too. Logistic regression is a classification method, but because it estimates class probabilities, "it can be thought of as a regression method as well" (James et al., 2021, §2.1.5).

Many methods handle both tasks with the same machinery. A [[introduction-to-decision-trees|decision tree]] predicts the mean output of a leaf for regression and its most common class for classification; k-nearest neighbors averages the outputs of the nearest training instances or takes a vote among them. The question fixes the task, and the method is chosen afterward.

## The best possible prediction

How well any method could possibly do on a problem has a definite answer once the problem is stated as a probability model. Treat the input $X$ and output $Y$ of a new instance as random variables with a joint distribution, and suppose for the moment that the distribution is known. Which prediction rule is best then depends only on how errors are charged, the **loss function**.

### For a number: the regression function

Under **squared error loss**, the cost of predicting $c$ when the outcome is $Y$ is $(Y - c)^2$. The best rule follows from one step of algebra. Fix an input value $x$, and let $\mu(x) = E(Y \mid X = x)$ be the mean output of the instances with that input. Add and subtract $\mu(x)$ inside the square:

$$E\bigl[(Y - c)^2 \mid X = x\bigr] = E\bigl[(Y - \mu(x))^2 \mid X = x\bigr] + 2\bigl(\mu(x) - c\bigr) E\bigl[Y - \mu(x) \mid X = x\bigr] + \bigl(\mu(x) - c\bigr)^2.$$

The middle expectation is zero, because $\mu(x)$ is the mean of $Y$ at $x$. What remains is

$$E\bigl[(Y - c)^2 \mid X = x\bigr] = \operatorname{Var}(Y \mid X = x) + \bigl(\mu(x) - c\bigr)^2.$$

The first term does not depend on $c$, and the second is smallest, zero, at $c = \mu(x)$. The best prediction at every $x$ is therefore the conditional mean,

$$f(x) = E(Y \mid X = x),$$

called the **regression function** (Hastie, Tibshirani and Friedman, 2009, §2.4, eq. 2.13). In words: when errors are charged by their square, predict the average outcome of instances with the same inputs. Even this ideal rule errs. Its expected squared error at $x$ is $\operatorname{Var}(Y \mid X = x)$, the spread of outcomes among instances that share the same inputs, which James et al. (2021, §2.1.1) call the **irreducible error**: no estimate of $f$, however good, removes it. The [[bias-variance-tradeoff|bias-variance decomposition]] separates it from the errors a fitted model adds.

The derivation holds for any numeric output, including a 0/1 code for a yes-or-no outcome. Then $E(Y \mid X = x) = \Pr(Y = 1 \mid X = x)$, so the best squared-error prediction of a 0/1 outcome is its probability (Hastie et al., 2009, §2.4). On the simulated problem defined below, an instance at $x = (0.5, 0.5)$ belongs to class 1 with probability 0.8126. Predicting 0.8126 there has expected squared error $0.8126 \times 0.1874 = 0.1523$; predicting 0.5 costs 0.2500, predicting 1 costs 0.1874, and predicting 0 costs 0.8126.

### For a category: the Bayes classifier

For classification the natural loss is the **0-1 loss**: a wrong class costs 1 and a right one costs 0, so the expected loss is the probability of error. If a rule predicts class $j$ for an instance with input $x$, it is wrong with probability $1 - \Pr(Y = j \mid X = x)$. That probability is smallest for the class whose conditional probability is largest. A rule that makes this choice at every $x$ has the smallest error probability at every $x$, and so also the smallest average over all inputs, whatever the number of classes. The best rule is

$$G(x) = \arg\max_j \Pr(Y = j \mid X = x),$$

which predicts the most probable class given the inputs. It is called the **Bayes classifier** (Hastie et al., 2009, §2.4, eqs. 2.21 to 2.23; James et al., 2021, §2.2.3, who state the result and leave its proof outside the book's scope). With two classes it predicts class 1 when $\Pr(Y = 1 \mid X = x) > 0.5$. The set of inputs where the two classes are equally probable is the **Bayes decision boundary**. [[empirical-risk-minimization|Empirical Risk Minimization]] proves the two-class case formally, with the exact amount by which any other rule falls short (its Theorem 4).

The Bayes classifier errs with probability $1 - \max_j \Pr(Y = j \mid X = x)$ at $x$. Averaged over the distribution of the inputs, this gives the **Bayes error rate**,

$$R^* = 1 - E\Bigl[\max_j \Pr(Y = j \mid X)\Bigr],$$

the lowest error rate any classifier can achieve on the problem (James et al., 2021, §2.2.3, eq. 2.11). It is zero exactly when $\max_j \Pr(Y = j \mid X) = 1$ with probability one, that is, when the inputs determine the class with certainty. Otherwise it plays the role for classification that the irreducible error plays for regression (§2.2.3).

With two classes, Bayes' theorem gives the conditional probabilities in terms of the **prior probabilities** $\pi_0, \pi_1$ of the classes and the **class densities** $f_0, f_1$, the distributions of the inputs within each class:

$$\Pr(Y = k \mid X = x) = \frac{\pi_k f_k(x)}{\pi_0 f_0(x) + \pi_1 f_1(x)}.$$

The Bayes classifier picks the class with the larger $\pi_k f_k(x)$, and it errs with the smaller one's share. Write $f_X(x) = \pi_0 f_0(x) + \pi_1 f_1(x)$ for the density of the inputs. With two classes, $1 - \max_j \Pr(Y = j \mid X = x) = \min\bigl(\pi_0 f_0(x), \pi_1 f_1(x)\bigr)/f_X(x)$, and the expectation over $X$ multiplies by $f_X(x)$ and integrates, so the Bayes error rate is the overlap of the two weighted densities:

$$R^* = \int \frac{\min\bigl(\pi_0 f_0(x),\ \pi_1 f_1(x)\bigr)}{f_X(x)}\, f_X(x)\, dx = \int \min\bigl(\pi_0 f_0(x),\ \pi_1 f_1(x)\bigr)\, dx.$$

In words: where the two weighted densities overlap, some instances of each class fall where the other class is more likely, and no rule can tell them apart.

### A simulated problem whose Bayes error rate is known

On real data the joint distribution is unknown, so the Bayes classifier cannot be computed, and James et al. (2021, §2.2.3) call it "an unattainable gold standard against which to compare other methods." A simulated problem makes it visible. Two classes are equally likely. Each is a mixture of three round normal distributions in the plane, with standard deviation 0.6 in every direction: class 0 is centered on $(-1, 1)$, $(0, 2.5)$ and $(1.5, 0)$, and class 1 on $(1, -1)$, $(2.2, 1.2)$ and $(0.2, 0.6)$, each center chosen with probability one third. The design is of the kind Hastie et al. (2009, §2.3.3) use to compare least squares with nearest neighbors, where each class is a mixture of ten normal clusters whose centers are themselves drawn at random; here the three centers per class are fixed. Because $f_0$ and $f_1$ are known, so is $\Pr(Y = 1 \mid X = x)$ at every point. Integrating the overlap formula numerically, on a grid of spacing 0.01 over the square from $-4.5$ to $5.5$ in each input (which holds the whole probability mass to six decimals), gives a Bayes error rate of 0.1816. Classifying a million simulated instances with the Bayes classifier gives 0.1810. No classifier can expect to make fewer than about 18 errors in 100 on this problem.

{{figure: bayes-boundary.svg | A training set of 200 instances from the simulated problem (circles class 0, triangles class 1), with the Bayes decision boundary dashed and the regions it assigns to the two classes shaded in different hues: class 0's region is the upper left together with a tongue reaching down and to the right, class 1's the rest, below and to the right of it. The logistic regression boundary is a straight line. The 15-nearest-neighbor boundary is jagged but follows the Bayes boundary around the class 0 cluster that lies among the class 1 clusters.}}

The figure shows a training set of 100 instances from each class (seed 742). Even the Bayes classifier misclassifies 18.5% of them, because some instances of each class fall where the other class is more likely. Two features of the figure matter for the methods below. The class 0 cluster centered on $(1.5, 0)$ lies among the three clusters of class 1, so the Bayes boundary bends around it, and the region of class 0 sends a tongue down and to the right into the territory of class 1. And far from the data, where both densities are tiny, the boundary still exists and still decides: the Bayes classifier assigns every point to whichever class's density is larger there.

## Two routes to approximating the Bayes classifier

A supervised classifier can be read as an attempt to approximate the Bayes classifier from a finite training set, and there are two broad routes (James et al., 2021, §2.2.3 and §4.4). Hastie et al. (2009, §2.3) open their overview of the subject with two procedures at opposite ends of a scale: least squares, which assumes a straight boundary, and nearest neighbors, which assumes almost nothing. They fit both to a simulated mixture and only then reveal how it was generated (§2.3.3). Before the reveal they set out what each possibility would imply (§2.3.1): if each class is one normal distribution, "a linear decision boundary is the best one can do", and if each class is a mixture of tightly clustered normal distributions, the best boundary is curved and "much more difficult to obtain". The two routes below differ in what they estimate, and the methods on each differ in what they assume.

**Estimate the conditional probability directly.** [[logistic-regression|Logistic regression]] assumes that the log-odds of class 1 is a linear function of the inputs and fits its coefficients. **k-nearest neighbors** makes no such assumption: it estimates $\Pr(Y = j \mid X = x)$ by the fraction of class $j$ among the $k$ training instances closest to $x$ (James et al., 2021, eq. 2.12). Since there is typically at most one training instance at any input $x$, it relaxes conditioning on $x$ to conditioning on a region close to $x$ (Hastie et al., 2009, §2.4).

**Model each class, then apply Bayes' theorem.** A **generative** method estimates the priors $\pi_k$, usually by the class proportions in the training set, and the class densities $f_k$, and computes the conditional probabilities from Bayes' theorem (James et al., 2021, §4.4). [[linear-discriminant-analysis|Linear and quadratic discriminant analysis]] assume that each $f_k$ is a multivariate normal distribution. **Naive Bayes** assumes instead that within each class the inputs are independent, which replaces the estimation of a $p$-dimensional density by $p$ one-dimensional ones (James et al., 2021, §4.4.4).

Each of the three methods was fitted, with scikit-learn 1.6.1's defaults (for logistic regression, an L2 penalty with $C = 1$; for naive Bayes, one normal distribution per input within each class), to the training set in the figure and tested on 20,000 new instances (seed 743). Then the experiment was repeated with 100 independent training sets of the same size (seeds 1000 to 1099), each tested on the same 20,000 instances:

| Classifier | Training error | Test error | Mean test error, 100 training sets (SD) | Median (IQR) |
|---|---|---|---|---|
| Bayes classifier | 0.185 | 0.1832 | 0.1816 (exact) | |
| 15-nearest neighbors | 0.190 | 0.2006 | 0.1997 (0.0090) | 0.1973 (0.0090) |
| Gaussian naive Bayes | 0.290 | 0.2941 | 0.2820 (0.0093) | 0.2809 (0.0103) |
| logistic regression | 0.290 | 0.2992 | 0.2928 (0.0094) | 0.2926 (0.0107) |

The first two columns are for the one training set in the figure. The interquartile ranges (IQR) use quartiles by linear interpolation. Paired over the 100 training sets, 15-nearest neighbors has a lower test error than naive Bayes on all 100, and naive Bayes than logistic regression on all 100, by 0.0109 on average (paired t-tests with the training set as the unit, 100 independent draws, Holm-corrected within the four comparisons of this page, both $p < 10^{-40}$). Every training set was scored on the same 20,000 test instances, so these tests measure variation over training sets only, not over test sets.

Nearest neighbors comes within about 0.018 of the Bayes error rate. Logistic regression is limited by its form: whatever its coefficients, its boundary is a straight line, and no straight line follows a boundary that bends around a cluster. Its error comes from **bias**, a mismatch between the shapes the model can take and the shape of the truth, and more training data does not remove it: the line logistic regression fits to 200,000 instances errs at 0.2927. Worked problem 3 below splits that bias in two. The best straight line of all errs at 0.2337, so the straight form costs 0.0521 over the Bayes rate, and the other 0.0590 comes from choosing the line by the likelihood of a logistic model that does not fit this problem. Naive Bayes models each class with one normal distribution per input. That allows curved boundaries, but a single bump per input cannot describe a class made of three separate clusters. Worked problem 2 shows that this, not the independence assumption, is what limits it on this problem.

The comparison does not show that flexible methods are better in general. Hastie et al. (2009, §2.4) note that if a linear or other structured model is appropriate, it can usually give a more stable estimate than nearest neighbors, whose boundary depends on a handful of nearby points and is "wiggly and unstable" (§2.3.3): they pay for their flexibility in **variance**, the change in their predictions from one training set to another. This page does not measure such a problem: its simulated problem has a curved Bayes boundary. On real data, [[bias-variance-tradeoff|The Bias-Variance Tradeoff]] finds that a least-squares plane predicts diabetes progression from BMI and the serum measurement S5 with a lower mean test error, over 100 random splits, than nearest-neighbor regression at its best $k$. Which method approximates the ideal best depends on the shape of the truth and on how much data there is.

## Training error and test error

A rule's error rate on its own training set is its **training error**; its error rate on new instances from the same source is its **test error**, the quantity that matters (James et al., 2021, §2.2.3, eqs. 2.8 and 2.9). On the simulated problem's training set of 200 instances (seed 742), the two agree to within 0.02 for every rule: 0.185 against 0.1832 for the Bayes classifier, 0.190 against 0.2006 for 15-nearest neighbors, 0.290 against 0.2941 for naive Bayes and 0.290 against 0.2992 for logistic regression. For a flexible rule they can differ greatly. A 1-nearest-neighbor classifier assigns every training instance its own label, so its training error is zero whenever no two training instances share inputs with different labels; on the same 100 training sets of the simulated problem its training error is 0 and its mean test error 0.2555 ([[k-nearest-neighbors|K-Nearest Neighbors]]). A training error far below the Bayes error rate, as there, can come only from fitting the particular training instances, since no rule's expected error on new instances is below 0.1816. Every comparison on this page is therefore made on data the method did not see during fitting, using a held-out test set ([[training-validation-and-test-sets|Training, Validation, and Test Sets]]) or [[cross-validation|cross-validation]].

## Gaussian naive Bayes worked by hand on the wine data

Gaussian naive Bayes is the generative route with the simplest density model, and on the wine data it can be computed by hand. [[naive-bayes|Naive Bayes Classification]], in the Information Retrieval collection, derives the method for text, where each input counts a word, and [[bernoulli-naive-bayes|The Bernoulli Model and Why Naive Bayes Works]] covers the version that records only whether a word occurs. When the inputs are measurements, input $j$ within class $k$ can be modeled as a normal distribution with its own mean $\mu_{jk}$ and standard deviation $\sigma_{jk}$, estimated from the training instances of that class (James et al., 2021, §4.4.4). Independence within the class makes the class density the product of the input densities,

$$f_k(x) = \prod_{j=1}^{p} \frac{1}{\sqrt{2\pi}\,\sigma_{jk}} \exp\!\left(-\frac{(x_j - \mu_{jk})^2}{2\sigma_{jk}^2}\right),$$

and the classifier predicts the class with the largest $\pi_k f_k(x)$. Dividing each $\pi_k f_k(x)$ by their sum gives the estimated probabilities of the classes. James et al. (2021, §4.4.4) note that this model "amounts to QDA with an additional assumption that the class-specific covariance matrix is diagonal."

Take two of the wine measurements, alcohol (percent by volume) and flavanoids. The 178 wines were split at random, stratified by cultivar (seed 742), into 124 for training and 54 for testing. The training wines give these estimates (standard deviations computed by dividing by the class size, the maximum likelihood estimate, which is what scikit-learn's `GaussianNB` uses):

| Cultivar | Training wines | Prior $\hat\pi_k$ | Alcohol mean | Alcohol SD | Flavanoids mean | Flavanoids SD |
|---|---|---|---|---|---|---|
| 1 | 41 | 0.3306 | 13.743 | 0.445 | 2.990 | 0.389 |
| 2 | 50 | 0.4032 | 12.166 | 0.491 | 2.089 | 0.733 |
| 3 | 33 | 0.2661 | 13.201 | 0.494 | 0.783 | 0.289 |

The test wine has alcohol 13.49 and flavanoids 1.84. It was chosen by the script as the correctly classified test wine whose largest estimated probability is smallest, so it is the least clear-cut case the classifier got right, not a typical one. For cultivar 1, its alcohol is $(13.49 - 13.743)/0.445 = -0.57$ standard deviations from the class mean, which gives a normal density of 0.7631, and its flavanoids are $(1.84 - 2.990)/0.389 = -2.96$ standard deviations away, a density of only 0.0128. Repeating the calculation for each class and each input:

| Cultivar | $\hat\pi_k$ | Density of alcohol | Density of flavanoids | Product $\hat\pi_k \hat f_k(x)$ | Estimated probability |
|---|---|---|---|---|---|
| 1 | 0.3306 | 0.7631 | 0.0128 | 0.00324 | 0.4045 |
| 2 | 0.4032 | 0.0215 | 0.5139 | 0.00446 | 0.5569 |
| 3 | 0.2661 | 0.6809 | 0.0017 | 0.00031 | 0.0386 |

The products sum to 0.00801, and each probability is a product divided by that sum. Multiplying the densities lets the stronger evidence win. The flavanoid density for cultivar 3 is so small that cultivar 3 is nearly ruled out, and cultivar 2 edges out cultivar 1, 0.557 to 0.405: against cultivar 1, its flavanoid density is about 40 times as large, its alcohol density about a thirty-fifth as large and its prior 1.22 times as large, which multiply to a ratio of 1.3767. The wine is in fact from cultivar 2. scikit-learn's `GaussianNB` returns the same probabilities to four decimals.

{{figure: wine-naive-bayes.svg | The normal densities fitted to alcohol (left) and flavanoids (right) within each cultivar, from the 124 training wines, with the test wine's values marked by dotted lines. Its alcohol content is likely for cultivars 1 and 3 and unlikely for cultivar 2; its flavanoids are likely only for cultivar 2. Naive Bayes multiplies the heights of the curves at the dotted lines.}}

The independence assumption is false on these data. Within cultivar 1, alcohol and flavanoids have a correlation of 0.489 in the training wines; within the other two cultivars, $-0.118$ and $-0.131$. Across all 13 inputs, the within-cultivar correlations have a median absolute value of 0.184 and reach 0.790. The classifier classifies well anyway. On the two inputs it is right on 50 of the 54 test wines (0.926), and on all 13 inputs on 52 of 54 (0.963). Ten-fold cross-validation on all 178 wines and all 13 inputs gives mean accuracies of 0.972 for naive Bayes, 0.983 for logistic regression and 0.978 for 15-nearest neighbors on standardized inputs, with fold-to-fold standard deviations of 0.027 to 0.030; no test of the differences was run, and the page ranks none of the three above another on this evidence.

James et al. (2021, §4.4.4) give a reason a false assumption can still classify well: estimating how $p$ inputs vary jointly within each class takes a great deal of data, and assuming independence removes that task. In their words, the assumption "introduces some bias, but reduces variance, leading to a classifier that works quite well in practice", especially "in settings where $n$ is not large enough relative to $p$". This page does not test that reason on the wine data. A second reason is that a classifier needs only the right class to come out on top, not accurate probabilities; [[bernoulli-naive-bayes|The Bernoulli Model and Why Naive Bayes Works]] gives the exact condition for two classes (Domingos and Pazzani's) and measures, on Reuters stories, how far naive Bayes probabilities are pushed toward 0 and 1. On breast cancer data, [[classification-loss-functions|Loss Functions for Classification]] finds Gaussian naive Bayes probabilities nearly all below 0.01 or above 0.99, with 15 of its 18 errors made at that confidence. Whether its probabilities on the wine data are as extreme was not measured here ([[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] gives the measures that would settle it). On the simulated mixture, the assumption that limits naive Bayes is not independence but the single normal distribution per input, as worked problem 2 measures.

## Parametric and nonparametric methods

Logistic regression and Gaussian naive Bayes are **parametric**: each assumes a form for the function being estimated, fixed by a set number of parameters (coefficients, or class means and standard deviations), and fitting the model means estimating those parameters. k-nearest neighbors is **nonparametric**: it makes no assumption about the form, and its predictions can take any shape the data support (James et al., 2021, §2.1.2). Hastie et al. (2009, §2.4) put the contrast in terms of what each assumes about the regression function: least squares that it is "well approximated by a globally linear function", nearest neighbors that it is "well approximated by a locally constant function".

Each kind has its own danger (James et al., 2021, §2.1.2). A parametric form "will usually not match the true unknown form of $f$", and if it is too far from it, the estimate is poor; the logistic line fitted to 200,000 instances of the simulated problem, at 0.2927 against a best line of 0.2337 and a Bayes rate of 0.1816, shows that more data does not repair a wrong form. A nonparametric method avoids that danger but needs "a very large number of observations (far more than is typically needed for a parametric approach)", and in many dimensions that is a great deal of data, the subject of the curse of dimensionality in [[k-nearest-neighbors|K-Nearest Neighbors]].

## Prediction and explanation

Models are fitted for two purposes, which James et al. (2021, §2.1.1) call prediction and inference. **Prediction** is the goal when what matters is the output for new instances, such as the cultivar of a new bottle; the fitted rule "is often treated as a black box", provided it predicts accurately. **Explanation**, their inference, is the goal when what matters is how the output depends on the inputs, such as which measurements separate the cultivars. James et al. give a case that can be either: relating home values to crime rate, zoning, air quality and other inputs is an inference problem when the question is how much a river view adds to a house's value, and a prediction problem when it is whether one house is under- or over-valued.

The two goals pull toward different methods because flexibility and interpretability tend to trade against each other. In James et al.'s Figure 2.7 (§2.1.3), subset selection and the lasso are the least flexible and most interpretable methods, least squares follows, trees sit in the middle, and bagging, boosting, support vector machines and deep learning are the most flexible and hardest to interpret; their caption says the trade holds "in general". On this page's reading the arrangement is a tendency, not a law: a tree with hundreds of leaves is no easier to read than many flexible models, and a linear model with dozens of interaction terms loses much of its clarity. James et al. (§2.1.3) add that even when only prediction matters, the most flexible method is not always the most accurate, because flexible methods can overfit.

Interpretability also has more than one meaning. A linear model or a naive Bayes model has a global summary: one coefficient per input, or one table of class means and standard deviations, such as the table of the three cultivars' estimates in the naive Bayes example. A nearest-neighbor classifier has no fitted rule to read, but each of its predictions can be explained by the training instances that produced it. The first kind answers how the inputs relate to the output in general; the second answers why one instance received its prediction. Whether a more flexible model predicts enough better to give up the first kind is a question for held-out data: [[cross-validation|Cross-Validation]] estimates the difference, and [[model-selection|Model Selection]] treats the choice among candidates.

## Terms used on this page

- **Instance, input, output:** one row of a dataset; the quantities a prediction is made from; the quantity predicted.
- **Labeled instance, training set:** an instance whose output is known; the labeled instances a method learns from.
- **Regression, classification:** supervised problems with a numerical output and with a categorical one.
- **Loss function:** the cost charged for a prediction given the outcome; here squared error and 0-1 loss.
- **Regression function:** $E(Y \mid X = x)$, the best prediction under squared error.
- **Irreducible error:** the expected squared error of the regression function, $\operatorname{Var}(Y \mid X = x)$ at $x$.
- **Bayes classifier, Bayes decision boundary, Bayes error rate:** the rule that predicts the most probable class; the inputs where the top classes are equally probable; the error rate of that rule, the lowest any classifier can achieve.
- **Prior probability, class density:** the share of a class in the population; the distribution of the inputs within a class.
- **Generative method:** a classifier that models each class's density and applies Bayes' theorem.
- **Bias, variance:** error from a mismatch between the shapes a model can take and the truth; the change in a fitted model's predictions from one training set to another.
- **Approximation error:** the excess of the best rule in a class (here, straight lines) over the Bayes error rate.
- **Parametric, nonparametric:** a method that assumes a form fixed by a set number of parameters; one that does not.
- **Training error, test error:** a rule's error rate on its own training set; its error rate on new instances from the same source.

## Worked problems

These problems extend the page on its own data: the test wine of the naive Bayes example and the simulated mixture. The script `tools/experiments/data-science/introduction-to-supervised-learning.py` computes the numbers in them, apart from the arithmetic written out in the solutions.

**Problem 1 (the shape of the naive Bayes boundary).** *Show that the boundary Gaussian naive Bayes draws between two classes is a quadratic curve, and a straight line when each input has the same variance in both classes. What happens to the test wine (alcohol 13.49, flavanoids 1.84) when the variances are pooled across the cultivars?*

*Solution.* Take logarithms of the product formula. For class $k$,

$$\log\bigl(\pi_k f_k(x)\bigr) = \log \pi_k - \sum_{j=1}^{p} \left[\log\bigl(\sqrt{2\pi}\,\sigma_{jk}\bigr) + \frac{(x_j - \mu_{jk})^2}{2\sigma_{jk}^2}\right].$$

The classifier prefers class $k$ to class $l$ where the difference of the two logarithms is positive. Expanding each square, the difference is

$$\sum_{j=1}^{p} a_j x_j^2 + \sum_{j=1}^{p} b_j x_j + c, \qquad a_j = \frac{1}{2\sigma_{jl}^2} - \frac{1}{2\sigma_{jk}^2}, \qquad b_j = \frac{\mu_{jk}}{\sigma_{jk}^2} - \frac{\mu_{jl}}{\sigma_{jl}^2},$$

with a constant $c$ that collects the priors, the logarithms of the standard deviations and the terms in $\mu_{jk}^2$ and $\mu_{jl}^2$. The boundary is the set where this is zero: a quadratic curve with no cross terms $x_j x_m$, because each input enters separately. If $\sigma_{jk} = \sigma_{jl}$ for every input, written $\sigma_j$, every $a_j$ is zero and the boundary is the straight line (a hyperplane for $p > 2$) with coefficients $b_j = (\mu_{jk} - \mu_{jl})/\sigma_j^2$. That is linear discriminant analysis with a diagonal covariance matrix ([[linear-discriminant-analysis|Linear Discriminant Analysis]] proves the linear boundary for a full one).

For the test wine, the logarithms of the three products are $-5.7316$, $-5.4119$ and $-8.0817$. Cultivar 2 leads cultivar 1 by 0.3197, and $e^{0.3197} = 1.3767$ is the ratio of their estimated probabilities, $0.5569/0.4045$. The quadratic coefficients for cultivar 2 against cultivar 1 are 0.460 for alcohol and 2.382 for flavanoids, so the boundary between them curves, most strongly in the flavanoid direction, where the two cultivars' standard deviations differ most (0.389 and 0.733).

Pooling replaces each input's three standard deviations by one, the square root of the class-size-weighted average of the variances: 0.477 for alcohol and 0.537 for flavanoids. The boundary between cultivars 2 and 1 becomes a straight line with coefficients $-6.93$ for alcohol and $-3.12$ for flavanoids. The test wine's probabilities become 0.422, 0.112 and 0.466, and the prediction changes from cultivar 2, which is right, to cultivar 3. Two distances moved. The wine's flavanoids are 3.66 of cultivar 3's own standard deviations from its mean, but only 1.97 pooled ones, so cultivar 3 is no longer ruled out. Its alcohol is 2.69 of cultivar 2's standard deviations from that mean and 2.78 pooled ones, so cultivar 2 loses a little. On the 54 test wines, the shared-variance classifier is right 49 times and the class-specific one 50 times. On this one split, the class-specific spreads were worth one test wine; one split cannot say more.

**Problem 2 (what limits naive Bayes on the simulated problem).** *Naive Bayes averaged a test error of 0.2820 over the 100 training sets of the simulated problem. Its model makes two assumptions that are false for the mixture: the inputs are independent within a class, and each input is normal within a class. Which one costs the error?*

*Solution.* Relax one assumption at a time, on the same 100 training sets and the same 20,000 test instances. Gaussian naive Bayes is quadratic discriminant analysis with diagonal covariance matrices (James et al., 2021, §4.4.4), so quadratic discriminant analysis with full covariance matrices drops independence and keeps one normal distribution per class. Its mean test error is 0.2748 (SD 0.0082; median 0.2752, IQR 0.0110), an improvement of 0.0072; it is lower than naive Bayes on 86 of the 100 training sets, higher on 13 and tied on one (paired t-test over the training sets, Holm-corrected within the page's four comparisons, $p < 10^{-13}$). Fitting each class instead as a mixture of three round normal distributions, the true form, by the EM algorithm ([[gaussian-mixture-models|Gaussian Mixture Models]]; five starts, equal priors), gives 0.1903 (SD 0.0058; median 0.1890, IQR 0.0053), within 0.009 of the Bayes error rate. So on this problem the single normal per class is the costly assumption, and independence a small one. The mechanism is visible in the definition of the classes: each class density has three separated peaks, so within a class the two inputs are dependent, but a normal distribution has one peak whatever its covariance matrix, and no covariance matrix turns one ellipse into three separated clusters. Linear discriminant analysis, one normal per class with a shared covariance matrix and therefore a straight boundary, averages 0.2895 (SD 0.0085; median 0.2893, IQR 0.0093). That is close to logistic regression's 0.2928, but lower on 98 of the 100 training sets, by 0.0033 on average (paired t-test, Holm-corrected, $p < 10^{-33}$). The mixture model succeeds because it was given the true number and shape of the clusters, which real problems do not reveal. Whether 100 instances per class would have revealed them, for instance by choosing the number of clusters by BIC as [[gaussian-mixture-models|Gaussian Mixture Models]] does, was not tested here.

**Problem 3 (the best straight line).** *Logistic regression averaged 0.2928, and more data improves it only slightly. What is the lowest error rate any straight-line boundary can reach on the simulated problem, and how much of logistic regression's excess over the Bayes rate does the straight form explain?*

*Solution.* A straight-line rule predicts class 1 when $u \cdot x > t$, for a unit vector $u$ at angle $\theta$ and an offset $t$. Within each round normal cluster with center $m$ and standard deviation 0.6, the projection $u \cdot X$ is normal with mean $u \cdot m$ and standard deviation 0.6, because a unit vector applied to independent coordinates of equal spread keeps that spread. So the error rate of the rule has a closed form. With $\Phi$ the standard normal distribution function and each class's three centers weighted by one third,

$$\operatorname{err}(\theta, t) = \frac{1}{2}\left[\frac{1}{3}\sum_{m \in \text{class } 0} \Phi\!\left(\frac{u \cdot m - t}{0.6}\right) + \frac{1}{3}\sum_{m \in \text{class } 1} \Phi\!\left(\frac{t - u \cdot m}{0.6}\right)\right].$$

The first sum is the chance that a class 0 instance falls on the class 1 side, the second the reverse. A search over a grid of 721 angles and 401 offsets, refined by the Nelder–Mead method (SciPy 1.15.2), finds the minimum 0.2337, at $\theta = 317.2°$ and $t = -0.720$: the line rises from lower left to upper right, with class 1 below and to the right of it. On the 20,000 test instances that line errs at a rate within 0.01 of the formula.

That gives the split. Logistic regression fitted to 200,000 instances (seed 99) with a negligible penalty ($C = 10^6$), which stands in for the line it would reach with unlimited data, errs at 0.2927. Refitted on two further samples of 200,000 (seeds 100 and 101), the line errs at 0.2926 both times, so the figure is known to about 0.001. Of its excess over the Bayes rate 0.1816:

- the straight form costs $0.2337 - 0.1816 = 0.0521$, the **approximation error** of straight lines;
- choosing the line by the likelihood of a misspecified logistic model, instead of by the error rate, costs $0.2927 - 0.2337 = 0.0590$;
- the finite training sets cost little: the exact error rates of the 100 lines fitted with the default penalty average 0.2947, 0.0020 above the large-sample line, a cost known only to about 0.001 for that reason. The table's 0.2928 is 0.0019 lower than 0.2947 because all 100 lines were scored on the same 20,000 test instances, whose own sampling error is about 0.003 ($\sqrt{0.29 \times 0.71 / 20{,}000} = 0.0032$).

The second item is the larger. A reading that this page does not test: logistic regression fits the probability of class 1 everywhere, and most instances lie far from the boundary, where a good fit to their probabilities says little about where the error-minimizing line should go. [[empirical-risk-minimization|Empirical Risk Minimization]] proves that minimizing a calibrated surrogate loss over all functions gives the Bayes classifier, and finds the same kind of gap on NHANES data when the class of rules is restricted. [[support-vector-machines|Support Vector Machines]] measures a different surrogate on this problem: fitted to 200,000 instances, the hinge loss picks a line that errs at 0.2676, against the logistic loss's 0.2927.

## The floor and the price of assumptions

Every classifier on this page is measured against the same floor, the Bayes error rate, and the distance above it is the price of what the method assumes, of how it is fitted and of the finite sample. On the simulated problem that price could be itemized: 0.0521 for drawing a straight line at all and, for logistic regression's line fitted to 200,000 instances, 0.0590 for choosing it by a misspecified likelihood; 0.0072 for naive Bayes's independence, relaxed first, and most of the rest for its one normal per class, since three normal clusters per class, given the true number, reach 0.1903 against a floor of 0.1816; about 0.018 for 15-nearest neighbors, which assumes the least of the three. Which assumption costs depends on the shape of the truth. On the wine data, where the within-cultivar correlations reach 0.790, the independence assumption still left naive Bayes at a cross-validated accuracy of 0.972, and on a problem with a straight Bayes boundary, which this page did not measure, the straight form would cost nothing by definition, leaving logistic regression only the price of its likelihood and its sample.

[[k-nearest-neighbors|K-Nearest Neighbors]] takes the direct route further: it measures the test error of nearest neighbors on the simulated problem as $k$ varies, lowest at $k = 21$ with 0.1987 over the 100 training sets, derives Cover and Hart's bound relating the nearest-neighbor error to the Bayes rate, and computes why the method fails in many dimensions. [[naive-bayes|Naive Bayes Classification]] works the generative route for text. [[support-vector-machines|Support Vector Machines]] leaves probabilities aside and places a boundary by its margin, with kernels that bend it on the simulated problem. In the Statistics collection, [[statistical-learning-theory|Statistical Learning Theory]], beginning with [[empirical-risk-minimization|Empirical Risk Minimization]], proves how far a learned rule's error can be from its training error and from the best rule in its class.

## In Python

scikit-learn gives every supervised method the same interface: construct the model, call `fit` with the training inputs and outputs, and call `predict` (or `predict_proba`, for class probabilities) on new inputs.

```python
from sklearn.datasets import load_wine
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

wine = load_wine()
X, y = wine.data, wine.target

X_tr, X_te, y_tr, y_te = train_test_split(X[:, [0, 6]], y, test_size=0.3,
                                          stratify=y, random_state=742)   # alcohol, flavanoids
nb = GaussianNB().fit(X_tr, y_tr)
print(nb.theta_, nb.var_ ** 0.5)          # class means and standard deviations
print(nb.predict_proba([[13.49, 1.84]]))  # [[0.4045 0.5569 0.0386]]
print(nb.score(X_te, y_te))               # 0.926

folds = StratifiedKFold(10, shuffle=True, random_state=0)
for model in (GaussianNB(),
              make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000)),
              make_pipeline(StandardScaler(), KNeighborsClassifier(15))):
    print(cross_val_score(model, X, y, cv=folds).mean())   # 0.972, 0.983, 0.978
```

`GaussianNB` stores the class means in `theta_` and the variances in `var_`. It adds a small constant, by default $10^{-9}$ times the largest variance of any input over the training set, to every variance "for calculation stability" (on this page's reading, for instance, an input constant within a class would otherwise give a zero variance and a division by zero); on the two wine inputs the constant is about $10^{-9}$, and the probabilities printed by the code match the hand calculation to four decimals. The numbers on this page were computed with scikit-learn 1.6.1, NumPy 2.2.5 and SciPy 1.15.2 under Python 3.13, by `tools/experiments/data-science/introduction-to-supervised-learning.py` in the site's repository; the simulated problem is defined in `tools/experiments/data-science/dsdata.py`.

## References

- Aeberhard, S., and Forina, M. (1992). Wine [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5PC7J
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Corrected 12th printing (2017), from the authors' site.
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer. Corrected printing of June 2023, from the authors' site.
- scikit-learn developers (2025). GaussianNB. *scikit-learn 1.6.1 documentation*. https://scikit-learn.org/1.6/modules/generated/sklearn.naive_bayes.GaussianNB.html Consulted as the docstring and source of the installed 1.6.1 release, 24 December 2026.
