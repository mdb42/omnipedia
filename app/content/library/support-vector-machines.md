---
title: Support Vector Machines
summary: Classification by the widest margin. Hyperplanes and signed distance; the maximal margin classifier, its margin 2/‖w‖, solved by hand on eight points; the dual and the support vectors; the soft margin and the cost C traced on breast cancer data; hinge loss plus a ridge penalty, and why scores are not probabilities; kernels checked numerically and compared on a simulated problem with known Bayes error, with nearest neighbors and logistic regression; scaling, the leave-one-out bound, several classes, the digit experiments. Worked problems derive the soft-margin dual, remove a support vector, prove the radial basis function kernel valid and trace a linear machine's lead over logistic regression to its loss.
tags: data science, support vector machines, maximal margin, hinge loss, kernels, kernel trick, classification
parent: supervised-learning
---

A support vector machine separates two classes by the boundary with the widest margin, the empty band between them. For separable data the band is $2/\lVert w\rVert$ wide, and the boundary depends only on the support vectors: the training points on the band's edge, inside it or on the wrong side. With a cost $C$ on points inside the band, the problem is hinge loss plus a ridge penalty, and a kernel replaces each dot product by a symmetric positive semidefinite function. On a simulated problem with Bayes error rate 0.1816, tuned radial basis function and cubic machines erred at 0.2037 and 0.2089 on average over 30 training sets of 200; untuned 15-nearest neighbors, at 0.1977, was lower than both. On that problem a linear machine (0.2648) beat tuned logistic regression (0.2907) on all 30 training sets, because of the loss, not tuning or sample size. On breast cancer data, three tuned classifiers differed by one test error in 190; unscaled inputs doubled the RBF errors. Limits: scores are not probabilities; one simulated problem, one data split.

Eight points lie in the plane, four in each of two classes. Class $+1$ holds $(3, 2)$, $(2, 3)$, $(4, 4)$ and $(5, 3)$; class $-1$ holds $(1, 1)$, $(0, 1)$, $(1, 0)$ and $(0, 0)$. Infinitely many straight lines separate the two groups, since any line that passes between them, at any slight tilt, classifies all eight points correctly. They are not equally good. A line that grazes $(1, 1)$ leaves no room for error: a new class $-1$ point slightly to the upper right of $(1, 1)$ would land on the wrong side. The line that stays as far as possible from both groups is $x_1 + x_2 = 3.5$, which keeps a distance of $1.5/\sqrt{2} = 1.061$ from the nearest point of each class.

A **support vector machine** (SVM) chooses that line, the separating boundary with the widest **margin**, the empty band between the classes. The choice has a consequence that runs through the whole method: only the points at the edge of the band fix the boundary, and the other points can move anywhere on their own side without changing it. The method extends the idea in two directions: to classes that overlap, by allowing some points inside the band at a price, and to curved boundaries, by drawing the band in a transformed space through a device called a kernel. Its output is a score that says which class is more likely, not a probability, and its two or three tuning parameters are chosen by cross-validation.

This page assumes the setup, the simulated two-class problem and its Bayes error rate from [[introduction-to-supervised-learning|Introduction to Supervised Learning]], and the breast cancer data and their split from [[classification-loss-functions|Loss Functions for Classification]]. It is the home of the maximal margin classifier, support vectors, the dual problem of the support vector machine, the soft margin and the cost $C$, kernels and the kernel trick. It follows Hastie, Tibshirani and Friedman (2009, §§4.5 and 12.2–12.3), James, Witten, Hastie and Tibshirani (2021, ch. 9), Cortes and Vapnik (1995), the paper that gave the method its modern form, and Boyd and Vandenberghe (2004, ch. 5) for duality. The numbers are computed by the site's script with scikit-learn 1.6.1.

## Two problems behind the method: generalization and computation

Cortes and Vapnik (1995, §1, pp. 275–276) present the support vector machine as the answer to two problems that arise when a linear boundary is built in a transformed space of many features. The first is conceptual: in a space of many dimensions many hyperplanes separate the training data, and "not all hyperplanes that separate the training data will necessarily generalize well". The second is technical: to construct a polynomial boundary of degree 4 or 5 in a 200-dimensional input space, they note, "it may be necessary to construct hyperplanes in a billion dimensional feature space".

They date the answer to the first problem, for classes that a hyperplane separates, to Vapnik's work of 1965. The **optimal hyperplane**, the separating hyperplane with the largest margin, is determined by a small part of the training data, the **support vectors**, and for separable data the expected error rate on a new case is at most the expected number of support vectors divided by the number of training cases (their eq. 5). The bound has no term for the number of dimensions, and the authors argue from it that an optimal hyperplane built from few support vectors will generalize well "even in an infinite dimensional space". The hyperplanes themselves give no such guarantee: their VC dimension grows with the number of dimensions, $d + 1$ for half-spaces in $d$ dimensions ([[vc-dimension|The VC Dimension]]). Cortes and Vapnik (1995, §5.3) note that for linear rules whose inputs and weights have bounded norm, the VC dimension can be less than the dimension of the input space. On this site's reading, the margin bound for linear classifiers that [[rademacher-complexity|Rademacher Complexity]] proves, which depends on the norm of the weights and the size of the inputs and not on their number, is a modern form of the same argument.

The answer to the second problem came in 1992. In Cortes and Vapnik's account (§1, p. 276), Boser, Guyon and Vapnik (1992) showed that the order of operations can be exchanged: first compare two input vectors, by a dot product or a distance, then transform the result, so that the large feature space is never built. Cortes and Vapnik's own step was the **soft margin**, for training data that no hyperplane separates without error (§3). They tested the combination on handwritten digits: on the US Postal Service digits, every polynomial machine of degree 2 or more had a lower error than LeNet1, a five-layer network built for the task (§6.2.1, p. 289).

## Hyperplanes and signed distance

A linear classifier divides the input space with a hyperplane. In $p$ dimensions a **hyperplane** is the set of points satisfying one linear equation,

$$\{x : w \cdot x + b = 0\},$$

where $w = (w_1, \dots, w_p)$ is a vector of weights, $w \cdot x = w_1 x_1 + \dots + w_p x_p$ is the dot product, and $b$ is a number called the bias or intercept. In two dimensions it is a line, in three a plane, and in general a flat surface of dimension $p - 1$. A curved surface is not a hyperplane, and neither is a line in three dimensions, which takes two equations to describe. A hyperplane divides the space in two: points with $w \cdot x + b > 0$ lie on one side and points with $w \cdot x + b < 0$ on the other. A linear classifier predicts the class by that sign:

$$\hat{y} = \operatorname{sign}\bigl(f(x)\bigr), \qquad f(x) = w \cdot x + b,$$

with the classes coded $+1$ and $-1$.

The value of $f$ also measures distance. The vector $w$ is perpendicular to the hyperplane: for two points $x$ and $x'$ on it, $w \cdot x + b = w \cdot x' + b = 0$, so $w \cdot (x - x') = 0$ for every direction $x - x'$ lying within the hyperplane. To find the distance from a point $x$ to the hyperplane, drop a perpendicular to its foot $x_0$, so that $x = x_0 + t\, w/\|w\|$, where $\|w\| = \sqrt{w \cdot w}$ is the length of $w$ and $t$ is the signed distance. Then $f(x) = w \cdot x_0 + b + t\, w \cdot w / \|w\| = 0 + t \|w\|$, so

$$t = \frac{w \cdot x + b}{\|w\|}.$$

For a correctly classified point with label $y_i \in \{+1, -1\}$, the product $y_i f(x_i)$ is positive, and $y_i f(x_i)/\|w\|$ is its distance from the boundary (Hastie et al., 2009, §4.5, eq. 4.40).

## The maximal margin classifier

When two classes can be separated by a hyperplane, many hyperplanes do it, and the maximal margin classifier picks the one farthest from the data. The **margin** of a separating hyperplane is the distance from it to the nearest training point, and the **maximal margin classifier** is the separating hyperplane that makes this as large as possible. Written as an optimization problem, the task is to choose $w$ and $b$ to maximize $M$ subject to every training point lying at least $M$ from the hyperplane on its own side:

$$\max_{w,\,b} M \quad \text{subject to} \quad \frac{y_i (w \cdot x_i + b)}{\|w\|} \ge M, \quad i = 1, \dots, n.$$

The pair $(w, b)$ is not unique: multiplying both by any positive number describes the same hyperplane. That freedom can be used to fix the scale so that the nearest points have $y_i(w \cdot x_i + b) = 1$ exactly. Then $M = 1/\|w\|$, and maximizing $M$ is the same as minimizing $\|w\|$, or, more conveniently, $\frac{1}{2}\|w\|^2$:

$$\min_{w,\,b}\ \tfrac{1}{2}\|w\|^2 \quad \text{subject to} \quad y_i (w \cdot x_i + b) \ge 1, \quad i = 1, \dots, n.$$

This is the standard form (Hastie et al., 2009, eqs. 4.45–4.48, and eq. 12.4, which minimizes $\lVert w\rVert$; Cortes and Vapnik, 1995, eqs. 10–13). The two hyperplanes $w \cdot x + b = +1$ and $w \cdot x + b = -1$ bound the margin. By the distance formula, their points lie at signed distances $+1/\|w\|$ and $-1/\|w\|$ from the boundary, so the distance between them, the full width of the empty band, is

$$\frac{2}{\|w\|}.$$

In words: the smaller the weights, the wider the band, and the maximal margin classifier is the separating hyperplane with the smallest weights. The problem has a quadratic objective and linear constraints, so it is a convex **quadratic program**, and standard algorithms find its minimum. The objective is strictly convex in $w$, so two different optimal $w$ cannot exist: their average would satisfy the linear constraints and have a smaller $\frac12\lVert w\rVert^2$. Cortes and Vapnik (1995, §2.1) state the uniqueness of the optimal hyperplane.

### The maximal margin classifier solved on eight points

For the eight points of the opening, four in class $+1$ at $(3, 2)$, $(2, 3)$, $(4, 4)$, $(5, 3)$ and four in class $-1$ at $(1, 1)$, $(0, 1)$, $(1, 0)$, $(0, 0)$, the solution is $w = (2/3, 2/3)$ and $b = -7/3$. The boundary is $\frac{2}{3}x_1 + \frac{2}{3}x_2 - \frac{7}{3} = 0$, the line $x_1 + x_2 = 3.5$. Then $\|w\| = \frac{2}{3}\sqrt{2} = 0.9428$, and the full width of the margin is $2/\|w\| = 3/\sqrt{2} = 2.121$, twice the distance 1.061 from the line to the nearest point of each class. scikit-learn's solver, run with a very large cost so that no violations are allowed, returns these values to six decimals. The table gives each point's $y_i f(x_i)$, which is 1 on the edge of the band:

| Point | Class | $y_i f(x_i)$ |
|---|---|---|
| (3, 2) | +1 | 1 |
| (2, 3) | +1 | 1 |
| (4, 4) | +1 | 3 |
| (5, 3) | +1 | 3 |
| (1, 1) | −1 | 1 |
| (0, 1) | −1 | 5/3 |
| (1, 0) | −1 | 5/3 |
| (0, 0) | −1 | 7/3 |

Every constraint holds, and three hold with equality: $(3, 2)$ and $(2, 3)$ lie on the line $f = +1$, and $(1, 1)$ on the line $f = -1$. These three are the **support vectors**. The width 2.121 is also the distance from $(1, 1)$ to the nearest point of the segment joining $(3, 2)$ and $(2, 3)$, which is $(2.5, 2.5)$: $\sqrt{1.5^2 + 1.5^2} = 2.121$. The maximal margin is the gap between the two classes at their narrowest.

{{figure: maximal-margin.svg | The maximal margin classifier for the eight points. The solid line is the boundary w·x + b = 0 and the dashed lines bound the margin, of width 2/‖w‖ = 2.121. The three circled points are the support vectors; the other five could be moved anywhere outside the margin without changing the solution.}}

The other five points play no part. Delete them, or move them anywhere on their own side of the margin, and the solution is the same. The classifier therefore responds only to the cases near the boundary, unlike [[linear-discriminant-analysis|linear discriminant analysis]], whose boundary depends on the class means and covariances computed from every point (Hastie et al., 2009, §4.5.2 and §12.2). Hastie et al. (§4.5.2) give both sides of the contrast: focusing on the support points seems to make the hyperplane more robust to a misspecified model, but finding them requires all the data, and "if the classes are really Gaussian, then LDA is optimal, and separating hyperplanes will pay a price for focusing on the (noisier) data at the boundaries of the classes".

## The dual problem and the support vectors

The fact that only the support vectors fix the boundary follows from the dual of the margin problem, which also shows that the data enter only through dot products. The constraints can be folded into the objective with **Lagrange multipliers**, one number $\alpha_i \ge 0$ for each training point. The Lagrangian is

$$L(w, b, \alpha) = \tfrac{1}{2}\|w\|^2 - \sum_{i=1}^{n} \alpha_i \bigl[y_i (w \cdot x_i + b) - 1\bigr].$$

Each bracket is nonnegative for a feasible $(w, b)$, so for such a pair the largest value of $L$ over $\alpha \ge 0$ is $\frac12\lVert w\rVert^2$, reached at $\alpha = 0$; for an infeasible pair some bracket is negative and $L$ grows without bound as its multiplier grows. The primal problem is therefore $\min_{w,b} \max_{\alpha \ge 0} L$. The **dual problem** exchanges the order, $\max_{\alpha \ge 0} \min_{w,b} L$. For fixed $\alpha$, $L$ is a convex quadratic in $w$ and linear in $b$, so its minimum over $w$ is where the gradient vanishes, and its minimum over $b$ is $-\infty$ unless the coefficient of $b$ is zero. Setting the derivatives with respect to $w$ and $b$ to zero gives

$$w = \sum_{i=1}^{n} \alpha_i y_i x_i, \qquad \sum_{i=1}^{n} \alpha_i y_i = 0.$$

Substituting them back, the term in $b$ vanishes and $\sum_i \alpha_i y_i\, w \cdot x_i = w \cdot w$, so $L = \frac12\lVert w\rVert^2 - \lVert w\rVert^2 + \sum_i \alpha_i = \sum_i \alpha_i - \frac12\lVert w\rVert^2$, with $\lVert w\rVert^2 = \sum_i\sum_j \alpha_i\alpha_j y_i y_j\, x_i \cdot x_j$. That eliminates $w$ and $b$ and leaves a quadratic program in the multipliers alone:

$$\max_{\alpha}\ \sum_{i=1}^{n} \alpha_i - \frac{1}{2} \sum_{i=1}^{n} \sum_{j=1}^{n} \alpha_i \alpha_j y_i y_j\, (x_i \cdot x_j) \quad \text{subject to} \quad \alpha_i \ge 0,\ \ \sum_{i} \alpha_i y_i = 0$$

(Hastie et al., 2009, eqs. 4.49–4.52; Cortes and Vapnik, 1995, Appendix A.1). Exchanging the order can only lower the value (weak duality), and for a convex problem whose constraints are all linear and can be satisfied, the two values are equal (strong duality: Boyd and Vandenberghe, 2004, §5.2.3, the refined Slater condition, which for linear constraints asks only for feasibility). At the solution the **Karush–Kuhn–Tucker conditions** hold (Boyd and Vandenberghe, 2004, §5.5.3), and they include **complementary slackness**: $\alpha_i [y_i (w \cdot x_i + b) - 1] = 0$ for every $i$ (Hastie et al., 2009, eq. 4.53). Either a point lies exactly on the margin, or its multiplier is zero. So $w$ is a weighted sum of the support vectors only, which is where they get their name: they are the vectors that support, or determine, the solution.

For the eight points, solving the dual numerically, independently of scikit-learn, gives $\alpha = 2/9$ for $(3, 2)$ and for $(2, 3)$, $\alpha = 4/9$ for $(1, 1)$, and zero for the other five. The two conditions check by hand:

$$w = \tfrac{2}{9}(3, 2) + \tfrac{2}{9}(2, 3) - \tfrac{4}{9}(1, 1) = \bigl(\tfrac{6}{9}, \tfrac{6}{9}\bigr) = \bigl(\tfrac{2}{3}, \tfrac{2}{3}\bigr), \qquad \tfrac{2}{9} + \tfrac{2}{9} - \tfrac{4}{9} = 0.$$

The intercept follows from any support vector: $(1, 1)$ needs $\frac{4}{3} + b = -1$, so $b = -\frac{7}{3}$. The dual objective is $\sum \alpha_i - \frac{1}{2}\|w\|^2 = \frac{8}{9} - \frac{4}{9} = \frac{4}{9}$, equal to the primal objective $\frac{1}{2}\|w\|^2 = \frac{4}{9}$, as strong duality requires.

The dual matters for a reason beyond computation. The training points enter it only through the dot products $x_i \cdot x_j$, and the classifier can be written the same way:

$$f(x) = w \cdot x + b = \sum_{i=1}^{n} \alpha_i y_i\, (x_i \cdot x) + b.$$

Nothing in the method needs the coordinates of the points, only their dot products, and only the support vectors' terms are nonzero. Kernels rest on the first fact, and the cost of evaluating a kernel machine on the second.

## The soft margin

Real classes often overlap, and then no hyperplane separates them and the maximal margin problem has no solution. Cortes and Vapnik (1995, §3) relaxed the constraints with **slack variables** $\xi_i \ge 0$, one per point, which let a point fall short of its margin:

$$y_i (w \cdot x_i + b) \ge 1 - \xi_i.$$

A point with $\xi_i = 0$ is on the correct side of its margin. A point with $0 < \xi_i < 1$ is inside the margin but still correctly classified, one with $\xi_i = 1$ lies on the boundary, and one with $\xi_i > 1$ is on the wrong side of it. Slack is charged for in the objective:

$$\min_{w,\,b,\,\xi}\ \tfrac{1}{2}\|w\|^2 + C \sum_{i=1}^{n} \xi_i \quad \text{subject to} \quad y_i (w \cdot x_i + b) \ge 1 - \xi_i,\ \ \xi_i \ge 0.$$

This is the **support vector classifier** (Hastie et al., 2009, eq. 12.8). The **cost** $C > 0$ sets the exchange rate between a wide margin, small $\|w\|$, and few violations, small $\sum \xi_i$. A large $C$ makes violations expensive, so the margin narrows to avoid them; a small $C$ tolerates violations in return for a wider margin. The separable problem is the limit $C \to \infty$. Cortes and Vapnik wrote the penalty more generally as $C\,F(\sum \xi_i^\sigma)$, with $F$ monotonic and convex (§3, eq. 24). For small $\sigma$ the sum approximates the number of training errors, and minimizing that number is in general NP-complete, so they took $\sigma = 1$, "the smallest value of $\sigma$ for which the optimization problem (15) has a unique solution" (p. 281). They describe the case $F(u) = u^2$ in §3, and of the family $F(u) = u^k$ they write: "For the experiments reported in this paper we used $k = 2$" (Appendix A.2, p. 295). The case $F(u) = u$, the form above and the one scikit-learn's `SVC` solves (scikit-learn developers, 2025a, §1.4.7.1), leads to the dual given below (Appendix A.2).

Two conventions for $C$ are in use, and they point in opposite directions. In the form above, and in scikit-learn, $C$ multiplies the total slack, so larger $C$ means a narrower margin and fewer violations. James et al. (2021, §9.2.2) instead define $C$ as a budget that the total slack may not exceed, so that larger $C$ means a wider margin and more violations. Hastie et al. (2009, §12.2.1) call the cost form (their eq. 12.8) an "equivalent form" of the budget form (eq. 12.7), with $C$ in place of the budget's constant.

The dual of the soft-margin problem is the separable dual with one change: each multiplier is capped, $0 \le \alpha_i \le C$ (Hastie et al., 2009, eq. 12.13; derived in full in Problem 1 under Worked problems). Complementary slackness now sorts the training points into three groups. Points outside their margin have $\alpha_i = 0$ and do not affect the solution. Points inside the margin or misclassified have $\alpha_i = C$. A point with $0 < \alpha_i < C$ lies exactly on its margin, though a point on the margin may also have $\alpha_i = 0$ or $\alpha_i = C$. The support vectors are the points with $\alpha_i > 0$ (Hastie et al., 2009, §12.2.1).

### The cost C on breast cancer data, two inputs

The cost $C$ trades the width of the margin against the slack, and the trade can be watched on real data. The Wisconsin breast cancer data (Wolberg, Mangasarian, Street and Street, 1993) describe 569 breast masses by 30 measurements of cell nuclei; 212 were malignant. Using the split of [[classification-loss-functions|Loss Functions for Classification]], 379 masses for training (141 malignant) and 190 for testing (stratified, seed 742), and two inputs, the mean radius and mean texture of the nuclei, standardized with the training means and standard deviations, a linear support vector classifier was fitted for a range of costs:

| $C$ | $\|w\|$ | Margin width $2/\|w\|$ | Support vectors | On margin ($0 < \alpha < C$) | Training accuracy | Test accuracy |
|---|---|---|---|---|---|---|
| 0.001 | 0.202 | 9.89 | 282 | 0 | 0.628 | 0.632 |
| 0.01 | 0.864 | 2.31 | 206 | 2 | 0.873 | 0.847 |
| 0.1 | 1.474 | 1.36 | 124 | 3 | 0.894 | 0.858 |
| 1 | 2.174 | 0.92 | 102 | 3 | 0.902 | 0.863 |
| 10 | 2.192 | 0.91 | 99 | 3 | 0.900 | 0.863 |
| 100 | 2.258 | 0.89 | 97 | 3 | 0.897 | 0.858 |
| 1000 | 2.258 | 0.89 | 97 | 3 | 0.897 | 0.858 |

At $C = 0.001$ violations are so cheap that the margin is almost ten standard deviations wide, all 282 support vectors are inside their margin or beyond it, and the classifier predicts benign for every training mass: its training accuracy, 0.628, is the share of benign masses among the 379, and its 141 training errors are the 141 malignant masses. As $C$ rises the margin narrows and the support vectors fall from 282 to 97. Beyond $C = 1$ little changes, and the overlap of the classes shows: at $C = 100$ and $C = 1000$, 95 training masses are still inside their margin or beyond it, and the fitted $\lVert w\rVert$, 2.2582, is the same to the four decimals printed. Ten-fold cross-validation on the training masses (stratified, shuffled with seed 0) rates every $C$ from 0.1 upward between 0.889 and 0.892, and chooses $C = 10$.

{{figure: soft-margin.svg | Linear support vector classifiers for breast masses on two standardized inputs, at C = 0.01 (left) and C = 10 (right). Solid line: the boundary; dashed lines: the margin. Outlined points are support vectors, those on or inside their margin or misclassified; faded points have no influence on the boundary. Raising the cost narrows the margin and cuts the support vectors from 206 to 99.}}

At $C = 1$ the Karush–Kuhn–Tucker conditions can be checked point by point. Of the 379 training masses, 277 have $\alpha_i = 0$, and all lie outside their margin (the smallest $y_i f(x_i)$ among them is 1.042). Three have $0 < \alpha_i < C$, and all three have $y_i f(x_i) = 1.0000$, exactly on the margin. The other 99 have $\alpha_i = C$, and all have $y_i f(x_i) < 1$, inside the margin or beyond it; 37 of them are misclassified.

## The soft margin as hinge loss plus a penalty

The soft-margin problem can be rewritten without constraints, and the rewriting shows that the support vector classifier is a penalized linear model like logistic regression, with a different loss. At the solution, each slack is as small as its constraints allow: $\xi_i = \max(0, 1 - y_i f(x_i))$. The reason is that, for fixed $w$ and $b$, each $\xi_i$ appears in the objective only as $C\xi_i$ with $C > 0$, and its two constraints say $\xi_i \ge 1 - y_i f(x_i)$ and $\xi_i \ge 0$; any larger value raises the objective. Substituting this removes the constraints and gives an equivalent unconstrained problem,

$$\min_{w,\,b}\ \sum_{i=1}^{n} \max\bigl(0,\ 1 - y_i f(x_i)\bigr) + \frac{\lambda}{2}\|w\|^2, \qquad \lambda = \frac{1}{C}$$

(Hastie et al., 2009, eq. 12.25; dividing the soft-margin objective by $C$ gives it). The first term is the **hinge loss**, the training loss of the support vector machine, and the second is a penalty on the size of the coefficients, the ridge penalty (James et al., 2021, §9.5). In words: a support vector classifier is a linear model fitted by minimizing the hinge loss plus a ridge penalty, and a large cost is a weak penalty. On the breast cancer fit with two inputs at $C = 1$, the objective computed this way, $\frac{1}{2}\|w\|^2 + C\sum$ hinge, is 98.2343, and the dual objective is also 98.2343.

[[classification-loss-functions|Loss Functions for Classification]] compares the hinge loss with the losses of logistic regression and boosting as functions of the margin $y f(x)$. The hinge loss and the logistic loss have similar tails: both give a penalty that grows linearly for points on the wrong side and far away (Hastie et al., 2009, §12.3.2 and Fig. 12.4), and James et al. (2021, §9.5) write: "Due to the similarities between their loss functions, logistic regression and the support vector classifier often give very similar results." They differ at the other end. The hinge loss is exactly zero once $y_i f(x_i) \ge 1$, so well-classified points drop out of the fit entirely, which is what produces support vectors. The logistic loss is never exactly zero, so every point has some influence. And the hinge loss is minimized by the sign of $\Pr(Y = 1 \mid x) - \frac{1}{2}$ rather than by a function of the probability (Hastie et al., 2009, Table 12.1; proved as Proposition 2 of [[empirical-risk-minimization|Empirical Risk Minimization]]), so a support vector machine produces scores that say which class is more likely, not how likely.

Probabilities therefore have to be added after the fit. In scikit-learn 1.6.1, `SVC(probability=True)` fits Platt scaling, a logistic curve fitted to the scores, using an internal five-fold cross-validation, and the documentation warns that the resulting `predict_proba` "may be inconsistent with predict" (scikit-learn developers, 2025a, §1.4.1.2; 2025b). In the documentation of version 1.9.1, consulted on 24 December 2026, the option is deprecated, with removal planned for version 1.11, and the documentation recommends `CalibratedClassifierCV(SVC(), ensemble=False)` instead (scikit-learn developers, 2026). [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] describes recalibration by a map from scores to probabilities fitted on held-out data. Which calibration, Platt's sigmoid or isotonic regression, suits the support vector machines on this page was not compared here.

## Kernels

A linear boundary cannot separate classes that need a curve. The remedy used throughout regression is to add transformed inputs, such as polynomials or splines, and fit a linear boundary in the enlarged space (Hastie et al., 2009, §12.3). Fourteen points on a line, with class $+1$ at both ends and class $-1$ in the middle, cannot be separated by any single threshold; adding $x^2$ as a second input lifts them onto a parabola, where a straight line separates them. A linear boundary in the enlarged space is a curve, here a pair of thresholds, in the original one.

{{figure: lifting.svg | Left: points on a line, class +1 (triangles) at both ends and class −1 (circles) in the middle; no single threshold separates them. Right: the same points with x² added as a second coordinate; the horizontal line separates the classes, and it corresponds to the two dotted thresholds in the original input.}}

In general, a **feature map** $\phi$ sends each input vector $x$ to a longer vector $\phi(x)$ of transformed features, and a support vector classifier is fitted to the $\phi(x_i)$. The difficulty is size. All products of up to $d$ inputs, which a polynomial boundary of degree $d$ needs, number $\binom{p + d}{d}$ including the constant. (A monomial $x_1^{e_1} \cdots x_p^{e_p}$ of degree at most $d$ is a choice of exponents $e_j \ge 0$ with $e_1 + \dots + e_p \le d$; adding a slack exponent $e_0 = d - \sum_j e_j$ makes it a way of writing $d$ as an ordered sum of $p + 1$ nonnegative parts, and there are $\binom{p + d}{d}$ of those.) That is 496 for degree 2 in 30 inputs, 5,456 for degree 3, and 324,632 for degree 5. For the 16 by 16 pixel digits of Cortes and Vapnik, 256 inputs, a degree-4 polynomial would need about 186 million features.

The dual removes the difficulty. The fitted classifier and the dual problem use the transformed points only through dot products $\phi(x_i) \cdot \phi(x_j)$. If a function $K$ can compute those dot products directly from the original inputs,

$$K(x, z) = \phi(x) \cdot \phi(z),$$

then the transformed vectors never need to be formed. This is the **kernel trick**, and $K$ is a **kernel**. The support vector machine then fits

$$f(x) = \sum_{i=1}^{n} \alpha_i y_i\, K(x_i, x) + b,$$

by solving the same dual problem with $x_i \cdot x_j$ replaced by $K(x_i, x_j)$ (Hastie et al., 2009, §12.3.1; Cortes and Vapnik, 1995, §4). Not every function of two vectors is a dot product in some feature space. Hastie et al. (2009, §12.3.1) require a kernel to be a symmetric positive (semi)definite function, which this page takes to mean that its matrix $K(x_i, x_j)$ on every finite set of points is symmetric and positive semidefinite. The condition is necessary: if $K(x, z) = \phi(x) \cdot \phi(z)$, then for any numbers $c_i$, $\sum_i\sum_j c_i c_j K(x_i, x_j) = \lVert \sum_i c_i \phi(x_i)\rVert^2 \ge 0$. Cortes and Vapnik (1995, §4, p. 283) state a converse through Mercer's theorem, an integral condition on $K$ under which it is a dot product in a feature space. Problem 3 under Worked problems uses the necessary condition to show two functions that are not kernels.

### The polynomial kernel, checked by hand

The polynomial kernel shows the trick with numbers small enough to check. The polynomial kernel of degree $d$ is $K(x, z) = (1 + x \cdot z)^d$. For two inputs and $d = 2$, expanding the square shows which feature map it computes:

$$(1 + x_1 z_1 + x_2 z_2)^2 = 1 + 2x_1 z_1 + 2x_2 z_2 + x_1^2 z_1^2 + x_2^2 z_2^2 + 2 x_1 x_2 z_1 z_2,$$

which is $\phi(x) \cdot \phi(z)$ for the six features

$$\phi(x) = \bigl(1,\ \sqrt{2}\,x_1,\ \sqrt{2}\,x_2,\ x_1^2,\ x_2^2,\ \sqrt{2}\,x_1 x_2\bigr)$$

(Hastie et al., 2009, eqs. 12.22 and 12.23). Take $x = (1, 2)$ and $z = (3, 1)$. The kernel needs one dot product, $x \cdot z = 3 + 2 = 5$, and one square: $(1 + 5)^2 = 36$. The long way builds $\phi(x) = (1, 1.4142, 2.8284, 1, 4, 2.8284)$ and $\phi(z) = (1, 4.2426, 1.4142, 9, 1, 4.2426)$ and multiplies term by term: $1 + 6 + 4 + 9 + 4 + 12 = 36$. The answers agree, and the gap in work grows quickly with $p$ and $d$: the kernel always costs one dot product of length $p$, while the feature vectors have $\binom{p + d}{d}$ entries.

### The radial basis function kernel

The radial basis function kernel goes further than the polynomial one: its feature space has infinitely many dimensions. The **radial basis function** (RBF) or Gaussian kernel, the default kernel of scikit-learn's `SVC` (scikit-learn developers, 2025b), is

$$K(x, z) = \exp\bigl(-\gamma \|x - z\|^2\bigr), \qquad \gamma > 0$$

(Hastie et al., 2009, eq. 12.22; James et al., 2021, eq. 9.24). It is 1 when $x = z$ and falls toward 0 as the points move apart, so it behaves like a similarity. In one dimension the infinite feature space can be seen directly by factoring the exponent, $-\gamma(x - z)^2 = -\gamma x^2 - \gamma z^2 + 2\gamma x z$, and expanding the last factor as a power series:

$$e^{-\gamma (x - z)^2} = e^{-\gamma x^2} e^{-\gamma z^2} \sum_{k=0}^{\infty} \frac{(2\gamma)^k x^k z^k}{k!}.$$

Each term is a product of a function of $x$ and the same function of $z$, so the kernel is a dot product of feature vectors with one coordinate, $e^{-\gamma x^2}\sqrt{(2\gamma)^k / k!}\, x^k$, for every power $k = 0, 1, 2, \dots$ (Problem 3 under Worked problems extends the argument to any number of inputs). For $x = 1$, $z = 2$ and $\gamma = 0.5$ the kernel is $e^{-0.5} = 0.606531$. The prefactor is $e^{-0.5} e^{-2} = 0.082085$, and the partial sums of the series, after one to nine terms, are 0.0821, 0.2463, 0.4104, 0.5199, 0.5746, 0.5965, 0.6038, 0.6059 and 0.6064: every coordinate adds a little, and no finite number of them gives the exact value. The kernel computes the infinite dot product in one evaluation.

The fitted function $f(x) = \sum \alpha_i y_i K(x_i, x) + b$ is a weighted sum of bumps centered on the support vectors, and $\gamma$ sets their width. A large $\gamma$ makes each bump narrow, so the boundary can wrap tightly around individual points; a small $\gamma$ makes them broad, and the boundary smooth. scikit-learn's user guide puts it this way: "The larger gamma is, the closer other examples must be to be affected." The guide advises choosing $C$ and $\gamma$ together by a grid search over values "spaced exponentially far apart" (scikit-learn developers, 2025a, §1.4.6.1).

### Kernels on a problem with a known answer

The simulated problem of [[introduction-to-supervised-learning|Introduction to Supervised Learning]] shows how close kernel machines come to the best possible classifier, because its Bayes error rate, 0.1816, is known: no classifier can do better on average. Each of its two classes is an equal mixture of three round normal clusters with standard deviation 0.6, and the Bayes decision boundary is curved. Support vector machines with four kernels were fitted to 30 training sets of 200 instances (seeds 1000 to 1029, the first 30 of the 100 sets used in that article), with $C$ (and $\gamma$ for the RBF kernel) chosen by ten-fold cross-validation on each training set, and tested on the same 20,000 new instances. Polynomial kernels were used in the form $(1 + x \cdot z)^d$. The table gives the test errors:

| Classifier | Mean test error, 30 training sets (SD) | Median (IQR) |
|---|---|---|
| linear SVM | 0.2648 (0.0064) | 0.2648 (0.0093) |
| polynomial SVM, degree 2 | 0.2426 (0.0086) | 0.2398 (0.0059) |
| polynomial SVM, degree 3 | 0.2089 (0.0148) | 0.2079 (0.0195) |
| RBF SVM | 0.2037 (0.0145) | 0.1981 (0.0185) |
| Bayes classifier | 0.1816 | |

The interquartile ranges use quartiles by linear interpolation.

Each step from the linear machine to the degree-2, the cubic and the RBF machine lowered the mean error, and the cubic and RBF machines came within about two to three points of the Bayes error rate. The comparisons below are paired t-tests over the 30 training sets, the unit of independence (30 seeded draws), all scored on the same fixed test set of 20,000 instances, so they measure variation over training sets only. The p-values given are unadjusted; with Holm's correction within the family of six, every comparison still holds (the largest Holm-adjusted p-value is 0.018, for the RBF machine against the cubic, where raw and adjusted agree, and the 15-nearest-neighbor comparison with the RBF machine has adjusted p = 0.006). The degree-2 machine was below the linear one on 29 of 30 training sets (paired t-test, p < 0.001), and the cubic below the degree-2 machine on 28 (p < 0.001). The RBF machine was below the cubic on 21 of 30, by 0.0053 on average (p = 0.018). An untuned 15-nearest-neighbor rule did better than either: it averaged 0.1977 on the same 30 sets (0.1997 over all 100), below the RBF machine on 20 of 30 (p = 0.003) and below the cubic on 26 (p < 0.001). The linear machine's 0.2648 was below tuned logistic regression's 0.2907 on all 30 training sets (p < 0.001), although both draw a straight line. That result runs against the tendency James et al. (2021, §9.5) state, that "in more overlapping regimes, logistic regression is often preferred", on a problem whose classes overlap enough to put the Bayes error rate at 0.1816. Problem 4 under Worked problems shows that on this problem the difference comes from the losses themselves, not from the tuning or the sample size, and that neither loss finds the best straight line, which errs at 0.2337.

{{figure: mixture-rbf.svg | The RBF support vector machine (solid line, margins dotted) fitted to one training set of the simulated problem, with C and γ chosen by cross-validation, against the Bayes decision boundary (dashed) and a linear SVM. Outlined points are support vectors. The RBF boundary closes around the class 0 cluster centered at (1.5, 0), which lies among the three class 1 clusters; the Bayes boundary bends around it too, and the straight line cannot.}}

On one further training set of 200 instances (seed 742), the one the figures plot, cross-validation chose $C = 100$ and $\gamma = 0.1$ for the RBF kernel, which kept 101 of the 200 points as support vectors and had a test error of 0.1963. Holding $C = 1$ and varying $\gamma$ on the same training set shows the bias-variance tradeoff in its geometric form:

| $\gamma$ | Training error | Test error | Support vectors |
|---|---|---|---|
| 0.1 | 0.270 | 0.2391 | 132 |
| 1 | 0.175 | 0.1929 | 113 |
| 10 | 0.120 | 0.2269 | 163 |
| 100 | 0.005 | 0.3459 | 198 |

At $\gamma = 0.1$ the bumps are too broad for the boundary to bend around the class 0 cluster at $(1.5, 0)$. At $\gamma = 100$ each training point has its own small region, the training error is almost zero, and the test error, 0.3459, is worse than the 0.2705 of the linear machine tuned on the same training set; 198 of 200 points are support vectors. Hastie et al. (2009, §12.3.1, argued in §12.3.4) write that early claims that the kernel property lets support vector machines finesse the curse of dimensionality are not true. Like any flexible method, a kernel machine can overfit, and its cost and kernel parameters have to be tuned.

{{figure: rbf-gamma.svg | RBF support vector machines with C = 1 and four values of γ on the same training set, with the Bayes boundary dashed. Small γ gives a smooth boundary that misses the curve (underfitting); large γ wraps the boundary around individual points (overfitting), with training error near zero and the worst test error of the four.}}

## Thirty inputs: scaling and the count of support vectors

On the full breast cancer data, with all 30 measurements, the same 379 training and 190 test masses, and each model's tuning parameters chosen by ten-fold cross-validation on the training masses, the linear and RBF machines and penalized logistic regression came out nearly level:

| Model | Chosen parameters | CV accuracy | Test accuracy | Support vectors |
|---|---|---|---|---|
| linear SVM, standardized | $C = 1$ | 0.974 | 0.953 | 27 |
| RBF SVM, standardized | $C = 10$, $\gamma = 0.01$ | 0.976 | 0.958 | 40 |
| RBF SVM, raw inputs | $C = 1000$, $\gamma = 10^{-5}$ | 0.966 | 0.916 | 36 |
| logistic regression, L2 penalty | $C = 1$ | 0.979 | 0.958 | |

On the 190 test masses the linear machine made 9 errors and the RBF machine and logistic regression 8 each; a difference of one mass on one split ranks none of them above the others. A reading consistent with these numbers, and not tested here, is that the boundary between malignant and benign masses is close to linear in these 30 measurements, so that a curved boundary has little to add. The linear machine is described by 27 support vectors, 7.1% of the training masses.

The third row shows why scaling matters. The kernel and the margin are both defined by Euclidean distance, so an input measured in large units dominates them: the mean area of the nuclei runs into the thousands, while their smoothness is a fraction below one. Without standardization, the best RBF machine the grid could find had 16 test errors, twice as many as with it; with scikit-learn's default settings ($C = 1$, $\gamma$ set from the overall variance of the inputs), the test accuracy on raw inputs was 0.868 against 0.953 on standardized ones. scikit-learn's documentation states that support vector machine algorithms "are not scale invariant" and recommends scaling the data, with the same scaling applied to test data (scikit-learn developers, 2025a, §1.4.5). Standardizing the inputs, with means and standard deviations computed on the training data only, is the same first step as for [[k-nearest-neighbors|nearest neighbors]].

The count of support vectors bounds the leave-one-out error. Leaving out a point that is not a support vector does not change the solution, and that point is classified correctly, so the leave-one-out error is at most the fraction of support vectors (Hastie et al., 2009, §12.2.2). Cortes and Vapnik's eq. 5 bounds the expected error by the same ratio for separable data. The first step holds because the solution's $(w, b, \alpha, \xi)$, with the left-out point's entries dropped, still satisfies every Karush–Kuhn–Tucker condition of the smaller problem: the point had $\alpha_i = 0$, so it contributed nothing to $w = \sum_j \alpha_j y_j x_j$ or to $\sum_j \alpha_j y_j = 0$, and the conditions of the other points are unchanged. For a convex problem those conditions are sufficient for optimality (Boyd and Vandenberghe, 2004, §5.5.3), so the same hyperplane solves it. The left-out point had $y_i f(x_i) \ge 1 > 0$ by complementary slackness, so it is classified correctly. For the linear machine on the training masses, the fraction is 0.071 and the actual leave-one-out error is 0.026. The bound holds, but, as Hastie et al. note, it "tends to be too high, and not generally useful for choosing $C$". Whether the margin bound of [[rademacher-complexity|Rademacher Complexity]], evaluated with this machine's fitted $\lVert w\rVert$ and largest input norm, says anything below an error of 1 at 379 training masses was not computed here.

## More than two classes

A support vector machine separates two classes, so $K$ classes need a reduction to several two-class problems, and James et al. (2021, §9.4) describe the two standard ones. **One-versus-one** fits a machine to each of the $K(K-1)/2$ pairs of classes and predicts the class that wins most pairwise contests; scikit-learn's `SVC` always trains this way, even when it reports one-versus-rest scores (scikit-learn developers, 2025b). **One-versus-rest** fits $K$ machines, each separating one class from all the others, and predicts the class whose machine gives the largest score; Cortes and Vapnik (1995, §6.2) classified digits this way, with ten separators. On the three-cultivar wine data (Aeberhard and Forina, 1992; 178 wines, 13 measurements), with standardized inputs and $C = 1$, ten-fold cross-validated accuracy is 0.955 for a linear machine and 0.983 with the RBF kernel, both trained one-versus-one. Ranking reduces to the two-class problem in another way: [[ranking-svm|Ranking SVM]] trains a machine with no intercept on the differences between the feature vectors of two documents for the same query.

## Margins and kernels on handwritten digits

The experiment that showed what margins and kernels do together is Cortes and Vapnik's (1995, §6.2.1, Table 2) on a US Postal Service set of 7,300 training and 2,000 test digits, 16 by 16 pixels, preprocessed by centering, deslanting and smoothing. A space of very many features raises the worry that Hastie et al. (2009, §12.3) state before answering it: "with sufficient basis functions, the data would be separable, and overfitting would occur". On these digits the error did not grow with the dimension. A linear machine had a test error of 12.0%, and polynomial kernels of degrees 2 to 7 had errors between 4.2% and 4.7% (4.7% at degree 2, the lowest, 4.2%, at degree 6), while the dimension of the implicit feature space grew from about 33,000 to about $10^{16}$ in their count. The average number of support vectors per classifier stayed between 127 and 190, and the error barely changed with the degree. The authors read this as "indicating no over-fitting problems", and note that their bound (5), with the observed number of support vectors in place of its expectation, held in every experiment (p. 288). On their argument from that bound, the number of support vectors, not the dimension of the space, controls generalization; the observed counts are evidence consistent with it, not a test of it.

On a larger set of 60,000 training and 10,000 test digits from the NIST database, 28 by 28 pixels with no preprocessing, a degree-4 polynomial machine reached 1.1% test error (§6.2.2). The benchmark compared it with a linear classifier, a 3-nearest-neighbor classifier and two neural networks designed for digit recognition, LeNet1 and LeNet4. Its report (Bottou et al., 1994), as Cortes and Vapnik quote it, called the support-vector network's accuracy "most remarkable, because unlike the other high performance classifiers, it does not include knowledge about the geometry of the problem. In fact the classifier would do as well if the image pixels were encrypted e.g. by a fixed, random permutation" (pp. 289–290).

## Cost, tuning and interpretation

The method's strengths and costs both follow from its construction. The training problem is convex, so the solution does not depend on a random start. Only support vectors enter the fitted classifier, so it is evaluated more quickly when they are few (Hastie et al., 2009, §12.3.3), and slowly when they are many, as at $\gamma = 100$ on the simulated problem, where 198 of 200 points were support vectors. Kernels give curved boundaries without forming large feature vectors.

Training is the expensive step. scikit-learn's user guide puts the cost of the quadratic programming solver behind `SVC` between $O(pn^2)$ and $O(pn^3)$ for $n$ training cases and $p$ inputs, depending on how efficiently its cache of kernel values is used (scikit-learn developers, 2025a, §1.4.4), and the class documentation states that the fit time "scales at least quadratically with the number of samples and may be impractical beyond tens of thousands of samples", recommending `LinearSVC` or `SGDClassifier` for large datasets (scikit-learn developers, 2025b); its user guide states that `LinearSVC` "can scale almost linearly to millions of samples and/or features" for the linear case (scikit-learn developers, 2025a, §1.4.4). Results depend on scaling, as the raw breast cancer inputs showed, and on two or more tuning parameters. The scores are not probabilities without an extra calibration step. How far the cross-validated choice of $C$ and $\gamma$ falls from the best pair on each training set was not measured here. And on this site's reading a kernel machine is hard to interpret: its boundary is a weighted sum of similarities to dozens or hundreds of training cases, which says little about how any single input affects the outcome.

## Terms used on this page

- **Hyperplane**: the set of points $x$ with $w \cdot x + b = 0$; a line in two dimensions.
- **Margin**: the distance from a separating hyperplane to the nearest training point; the band of width $2/\lVert w\rVert$ between $f = -1$ and $f = +1$ in the standard scaling.
- **Maximal margin classifier** (optimal hyperplane): the separating hyperplane with the largest margin.
- **Support vectors**: the training points with nonzero multipliers $\alpha_i$; they lie on, inside or beyond the margin and alone determine the boundary.
- **Lagrange multipliers** $\alpha_i$: one nonnegative number per constraint, used to form the dual problem.
- **Karush–Kuhn–Tucker conditions**: the conditions that hold at the solution of a convex problem with strong duality, among them complementary slackness, $\alpha_i[y_i f(x_i) - 1 + \xi_i] = 0$.
- **Slack variable** $\xi_i$: the amount by which a training point falls short of its margin.
- **Soft margin** (support vector classifier): the margin problem with slack variables, charged at the cost $C$.
- **Cost** $C$: the price of slack in scikit-learn's form; larger $C$ means a narrower margin. James et al. (2021) use $C$ for a budget, with the opposite direction.
- **Hinge loss**: $\max(0, 1 - y f(x))$, zero for points beyond their margin.
- **Feature map** $\phi$: a transformation of the inputs into a longer vector of features.
- **Kernel**: a function $K(x, z)$ equal to $\phi(x) \cdot \phi(z)$ for some feature map; the **kernel trick** computes the dual and the classifier from $K$ without forming $\phi$.
- **Radial basis function kernel**: $\exp(-\gamma\lVert x - z\rVert^2)$, with $\gamma$ setting the width of each bump.
- **One-versus-one, one-versus-rest**: the two reductions of $K$ classes to two-class machines.
- **Platt scaling**: a logistic curve fitted to a classifier's scores to turn them into probabilities.

## Worked problems

The four problems use the page's own data: the eight points, the breast cancer fit on two inputs at $C = 1$ and the simulated problem. The numbers in them are computed by the script `tools/experiments/data-science/support-vector-machines.py` in the site's repository, with scikit-learn 1.6.1.

**Problem 1 (the soft-margin dual).** *Derive the dual of the soft-margin problem, show that the only change from the separable case is the cap $\alpha_i \le C$, and derive the three groups of training points from the Karush–Kuhn–Tucker conditions. Check them on the breast cancer fit at $C = 1$.*

*Solution.* The soft-margin problem has two constraints per point, $y_i(w \cdot x_i + b) \ge 1 - \xi_i$ and $\xi_i \ge 0$, so it takes two multipliers per point, $\alpha_i \ge 0$ and $\mu_i \ge 0$:

$$L = \tfrac12\lVert w\rVert^2 + C\sum_i \xi_i - \sum_i \alpha_i\bigl[y_i(w \cdot x_i + b) - 1 + \xi_i\bigr] - \sum_i \mu_i \xi_i.$$

Setting the derivatives to zero gives $w = \sum_i \alpha_i y_i x_i$ and $\sum_i \alpha_i y_i = 0$, as in the separable case, and one new equation per point, $\partial L/\partial \xi_i = C - \alpha_i - \mu_i = 0$. Substituting, the slack terms collect into $\sum_i (C - \alpha_i - \mu_i)\xi_i = 0$, and what remains is exactly the separable dual objective $\sum_i \alpha_i - \frac12\lVert w\rVert^2$. The new equation says $\mu_i = C - \alpha_i$, and $\mu_i \ge 0$ then requires $\alpha_i \le C$. So the dual is the same quadratic program with the box $0 \le \alpha_i \le C$ (Hastie et al., 2009, eqs. 12.9–12.13; Cortes and Vapnik, 1995, Appendix A.2, for the case $F(u) = u$).

Complementary slackness now has two parts: $\alpha_i\bigl[y_i f(x_i) - 1 + \xi_i\bigr] = 0$ and $\mu_i \xi_i = 0$. Take the three cases of $\alpha_i$ in turn.

- $\alpha_i = 0$: then $\mu_i = C > 0$, so $\xi_i = 0$, and the constraint gives $y_i f(x_i) \ge 1$. The point is on or outside its margin and has no influence on $w$.
- $0 < \alpha_i < C$: then $\mu_i > 0$, so $\xi_i = 0$, and the bracket must vanish, so $y_i f(x_i) = 1$ exactly. The point is on its margin.
- $\alpha_i = C$: then $\mu_i = 0$ and $\xi_i$ may be positive, and the bracket gives $y_i f(x_i) = 1 - \xi_i \le 1$. The point is on, inside or beyond its margin.

Read backward, a point with $y_i f(x_i) > 1$ must have $\alpha_i = 0$, and a point with $y_i f(x_i) < 1$ has $\xi_i > 0$, so $\mu_i = 0$ and $\alpha_i = C$. The breast cancer fit at $C = 1$ matches the groups: 277 masses with $\alpha_i = 0$, the smallest $y_i f(x_i)$ among them 1.042; 3 with $0 < \alpha_i < C$, all at 1.0000; 99 at the cap, with $y_i f(x_i)$ at most 0.9995 and 37 of them misclassified. The total slack, 95.872, lies entirely on those 99 points, and adding $\frac12\lVert w\rVert^2 = \frac12(2.1736)^2$ to it gives the objective 98.2343 computed in the section on the hinge loss. The intercept is found from the three free points, which lie exactly on the margin.

**Problem 2 (removing a support vector).** *Delete the support vector $(1, 1)$ from the eight points. Find the new maximal margin classifier and its multipliers, and compare with deleting a point that is not a support vector.*

*Solution.* Deleting any of the five points with $\alpha_i = 0$ changes nothing, by the argument given for the leave-one-out bound: the remaining solution still satisfies every Karush–Kuhn–Tucker condition. Deleting $(1, 1)$ does change the solution. The class $-1$ points left are $(0, 1)$, $(1, 0)$ and $(0, 0)$. The nearest parts of the two classes are now the segment from $(0, 1)$ to $(1, 0)$, on the line $x_1 + x_2 = 1$, and the segment from $(3, 2)$ to $(2, 3)$, on $x_1 + x_2 = 5$. The two segments are parallel, and their midpoints $(0.5, 0.5)$ and $(2.5, 2.5)$ lie on a common perpendicular, so the widest gap runs along the direction $(1, 1)$ and the boundary is $x_1 + x_2 = 3$. Scaling so that both segments satisfy $y_i f(x_i) = 1$, write $w = (a, a)$: $5a + b = 1$ and $a + b = -1$ give $a = \frac12$ and $b = -\frac32$. The geometry suggests this hyperplane; the multipliers below prove it optimal, since they are a feasible dual point whose dual objective equals the primal value $\frac12\lVert w\rVert^2 = \frac14$, and by weak duality no feasible $(w, b)$ can have a smaller primal value. The margin width is $2/\lVert w\rVert = 4/\sqrt2 = 2.828$, wider than 2.121 because the narrowest point of the gap has gone. scikit-learn's solver returns the same $w$ and $b$, and all four points $(3, 2)$, $(2, 3)$, $(0, 1)$ and $(1, 0)$ lie on the margin.

The multipliers are not unique. Write $t$ for the multiplier of $(3, 2)$. The conditions $w = \sum_i \alpha_i y_i x_i = (\frac12, \frac12)$ and $\sum_i \alpha_i y_i = 0$ give three equations in four unknowns, and their solutions are $\alpha_{(3,2)} = \alpha_{(1,0)} = t$ and $\alpha_{(2,3)} = \alpha_{(0,1)} = \frac14 - t$ for any $t$ in $[0, \frac14]$. To see it, add the two coordinate equations, $5(\alpha_{(3,2)} + \alpha_{(2,3)}) - (\alpha_{(1,0)} + \alpha_{(0,1)}) = 1$, and use the balance condition to get $\alpha_{(3,2)} + \alpha_{(2,3)} = \frac14$; each coordinate equation then fixes one class $-1$ multiplier. Every member of the family has dual objective $\frac12 - \frac14 = \frac14 = \frac12\lVert w\rVert^2$. The solver in scikit-learn 1.6.1 returned the end $t = 0$, with multiplier $\frac14$ on $(2, 3)$ and $(0, 1)$ only. Cortes and Vapnik (1995, note 6) make the point in general: "The decision function is unique but not its expansion on support vectors." So "support vector", read as "point with $\alpha_i > 0$", can depend on the solver when points lie on the margin in a degenerate arrangement, and so can the count in the leave-one-out bound.

**Problem 3 (which functions are kernels).** *Prove that the radial basis function kernel is a valid kernel for any number of inputs, and show that $\tanh(x \cdot z - 1)$ and the Euclidean distance $\lVert x - z\rVert$ are not kernels.*

*Solution.* Call $K$ valid when its matrix on every finite set of points is symmetric and positive semidefinite, the condition the section on kernels showed to be necessary. Four closure facts build the radial basis function from the linear kernel $x \cdot z$, and each also says how to build a feature map.

1. Sums and nonnegative multiples of valid kernels are valid, since $c^{\mathsf T}(G_1 + G_2)c = c^{\mathsf T}G_1c + c^{\mathsf T}G_2c \ge 0$; a feature map of the sum places the two feature maps side by side.
2. A product of two kernels with feature maps $\phi$ and $\psi$ is a kernel with the feature map of all products $\phi_a(x)\psi_b(x)$, because $\bigl(\sum_a \phi_a(x)\phi_a(z)\bigr)\bigl(\sum_b \psi_b(x)\psi_b(z)\bigr) = \sum_{a,b} \phi_a(x)\psi_b(x)\,\phi_a(z)\psi_b(z)$. So $(x \cdot z)^k$ is a kernel for every $k \ge 0$.
3. A limit of valid kernels is valid: if $c^{\mathsf T}G_M c \ge 0$ for every $M$ and $G_M \to G$ entrywise, then $c^{\mathsf T}Gc \ge 0$. The partial sums of $e^{2\gamma x \cdot z} = \sum_k (2\gamma)^k (x \cdot z)^k/k!$ are valid by facts 1 and 2, so $e^{2\gamma x \cdot z}$ is valid.
4. For any function $g$, $g(x)g(z)K(x, z)$ is valid when $K$ is: its matrix is $DGD$ with $D$ diagonal, and $c^{\mathsf T}DGDc = (Dc)^{\mathsf T}G(Dc) \ge 0$; a feature map is $g(x)\phi(x)$.

Expanding $\lVert x - z\rVert^2 = \lVert x\rVert^2 + \lVert z\rVert^2 - 2x \cdot z$ gives $e^{-\gamma\lVert x - z\rVert^2} = e^{-\gamma\lVert x\rVert^2}\,e^{-\gamma\lVert z\rVert^2}\,e^{2\gamma x \cdot z}$, valid by facts 3 and 4, in any dimension. Following the feature maps through the same steps gives an explicit one, so the radial basis function is a dot product without appeal to Mercer's theorem: take the feature map of $(x \cdot z)^k$ from fact 2, multiply it by $\sqrt{(2\gamma)^k/k!}$, place these side by side for $k = 0, 1, 2, \dots$ as in fact 1, and multiply the whole vector by $e^{-\gamma\lVert x\rVert^2}$ as in fact 4. The squared length of the result is $e^{-2\gamma\lVert x\rVert^2}\sum_k (2\gamma)^k \lVert x\rVert^{2k}/k! = 1$, finite, and the dot product of two such vectors is the series above. For $x = (1, 2)$, $z = (3, 1)$ and $\gamma = 0.5$, the factored series reproduces $e^{-2.5} = 0.0821$ to fourteen decimals, and the kernel matrix on the eight points has smallest eigenvalue 0.153, positive. The degree-2 polynomial kernel's matrix there has smallest eigenvalue zero to rounding: it is positive semidefinite but singular, because its six features cannot give eight independent vectors.

For a kernel, $K(x, x) = \phi(x) \cdot \phi(x) \ge 0$. The function $\tanh(x \cdot z - 1)$, the "neural network" kernel of Hastie et al. (2009, eq. 12.22) with $\kappa_1 = 1$ and $\kappa_2 = -1$, fails at the origin, one of the eight points: $K(0, 0) = \tanh(-1) = -0.7616$. Its matrix on the eight points has smallest eigenvalue $-2.37$. The distance $\lVert x - z\rVert$ fails on two points: for $(0, 1)$ and $(0, 0)$ its matrix is $\begin{pmatrix} 0 & 1 \\ 1 & 0 \end{pmatrix}$, with determinant $-1$ and so an eigenvalue $-1$; on all eight points the smallest eigenvalue is $-12.54$. Software will still fit a machine with such a function, as scikit-learn's `'sigmoid'` kernel allows, but the quadratic term of the dual is then not positive semidefinite, so the dual is no longer a convex problem and its solution need not be the global optimum.

**Problem 4 (hinge against logistic on the simulated problem).** *On the 30 training sets of the simulated problem, the tuned linear SVM averaged 0.2648, while logistic regression with scikit-learn's default penalty averaged 0.2928 over the 100 training sets of [[introduction-to-supervised-learning|Introduction to Supervised Learning]]. Is the difference due to tuning, to sample size, or to the losses?*

*Solution.* The approach is to change one thing at a time on the same 30 training sets and the same 20,000 test instances, and to score each fitted line also by its exact error rate.

| Line fitted by | Mean test error | Exact error of the line |
|---|---|---|
| logistic regression, $C = 1$ (the default) | 0.2932 | |
| logistic regression, $C$ by ten-fold CV | 0.2907 | 0.2923 |
| linear SVM, $C$ by ten-fold CV | 0.2648 | 0.2658 |
| logistic loss, 200,000 instances | | 0.2927 |
| hinge loss, 200,000 instances | | 0.2676 |
| best straight line | | 0.2337 |

The exact errors come from the closed form of Problem 3 in [[introduction-to-supervised-learning|Introduction to Supervised Learning]], which is exact for any line on this problem: each round normal cluster projects onto the line's normal as a normal distribution. Tuning logistic regression's penalty gains only 0.0025, so regularization is not the cause; the tuned linear SVM was still below tuned logistic regression on all 30 training sets (paired t-test over the training sets, p < 0.001). The lines fitted to 200,000 instances, which stand in for what each loss chooses with unlimited data, differ by 0.0251. Their errors are known to about 0.001: refitted on two further samples (seeds 100 and 101), the logistic line errs at 0.2926 both times and the hinge line at 0.2672 and 0.2671. The difference of 0.0251 is close to the 0.0265 between the exact errors of the tuned fits, so sample size is not the cause either. The losses are: on this problem the line minimizing the hinge loss errs less than the line minimizing the logistic loss. Neither is the best line, 0.2337, because neither loss counts errors. One reading, consistent with the zero hinge loss beyond the margin but not tested here: the many points deep inside the clusters stop pulling on the hinge line, while every point keeps some pull under the logistic loss. The comparison is specific to this problem; on data where a straight line fits the Bayes boundary, both losses can choose nearly the same line.

## The points near the boundary decide the machine

A support vector machine is decided by its support vectors, the training points on its margin, inside it or on the wrong side. The hinge loss is zero beyond the margin, complementary slackness gives every point there a zero multiplier, and so the fitted function is a sum over support vectors alone: three of the eight points, 102 of 379 breast masses on two inputs at $C = 1$, 27 of 379 on all 30. That one fact explains the method's main properties. Points beyond the margin can be removed without changing the boundary, which gives the leave-one-out bound by the fraction of support vectors (0.071 against an actual 0.026 for the linear machine on all 30 inputs). The data enter only through dot products, so the feature space may be infinite, and a kernel machine is evaluated over its support vectors only. The same fact marks the limits. When nearly every point is a support vector, as at $\gamma = 100$ on the simulated problem (198 of 200), the sparsity is lost, and there the machine had overfit, with a test error of 0.3459. And the hinge loss is minimized by the more likely class, not by its probability, so the scores need calibration before they can be read as probabilities; on the simulated problem the hinge loss also chose a different straight line from the logistic loss, with an error lower by 0.0251 when both were fitted to 200,000 instances, and neither found the best line.

Among the classifiers of supervised learning, [[k-nearest-neighbors|K-Nearest Neighbors]] predicts from the most similar known cases, and on the simulated problem 15 neighbors had a lower mean error than the cubic and RBF machines here; and [[naive-bayes|Naive Bayes Classification]] models each class as a probability distribution; the support vector machine models neither the classes nor the probabilities, only the boundary. [[classification-loss-functions|Loss Functions for Classification]] compares the hinge loss with the logistic, exponential and squared losses on the breast cancer data, and [[empirical-risk-minimization|Empirical Risk Minimization]] proves what each of them minimizes. In the Statistics collection, [[statistical-learning-theory|Statistical Learning Theory]] gathers the theory of when a training error can be trusted: [[vc-dimension|The VC Dimension]] proves that half-spaces in $d$ dimensions have VC dimension $d + 1$, and [[rademacher-complexity|Rademacher Complexity]] proves the margin bound for linear classifiers, which does not depend on the dimension. [[cross-validation|Cross-Validation]] is how $C$ and $\gamma$ were chosen here. For text, [[vector-space-classification|Vector Space Classification]] places the support vector machine among linear text classifiers, and [[ranking-svm|Ranking SVM]] proves the Ranking SVM to be a soft-margin machine on differences of feature vectors, the pairwise approach that [[learning-to-rank|Learning to Rank]] compares with pointwise and listwise ones on Cranfield.

## In Python

```python
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

data = load_breast_cancer()
X, y = data.data, 1 - data.target                  # malignant = 1
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=1/3, stratify=y, random_state=742)

model = make_pipeline(StandardScaler(), SVC(kernel='rbf'))
grid = {'svc__C': [0.1, 1, 10, 100, 1000],
        'svc__gamma': [0.0003, 0.001, 0.003, 0.01, 0.03, 0.1, 0.3]}
search = GridSearchCV(model, grid, cv=StratifiedKFold(10, shuffle=True, random_state=0))
search.fit(X_tr, y_tr)
print(search.best_params_)            # {'svc__C': 10, 'svc__gamma': 0.01}
print(search.score(X_te, y_te))       # 0.958

svc = search.best_estimator_[-1]
print(len(svc.support_))              # 40 support vectors
print(svc.dual_coef_[0][:5])          # alpha_i * y_i for the first five
```

`kernel` is `'linear'`, `'poly'` or `'rbf'`. scikit-learn's polynomial kernel is $(\gamma\, x \cdot z + r)^d$, with $d$ from `degree` and $r$ from `coef0`, so the form $(1 + x \cdot z)^d$ used here needs `gamma=1` and `coef0=1` (scikit-learn developers, 2025a, §1.4.6). `support_` holds the indices of the support vectors, `dual_coef_` the products $\alpha_i y_i$, and `decision_function` the score $f(x)$. Placing the scaler in a pipeline means that within each cross-validation fold it is fitted to the training part only. The parameters described are those of scikit-learn 1.6.1, under which the snippet and the script ran (with Python 3.13). The numbers in this article are computed by `tools/experiments/data-science/support-vector-machines.py` in the site's repository.

## References

- Aeberhard, S., and Forina, M. (1992). Wine [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5PC7J
- Boser, B. E., Guyon, I. M., and Vapnik, V. N. (1992). A training algorithm for optimal margin classifiers. In *Proceedings of the Fifth Annual Workshop on Computational Learning Theory (COLT 1992)*, 144–152. https://doi.org/10.1145/130385.130401. Cited from Cortes and Vapnik (1995).
- Bottou, L., Cortes, C., Denker, J. S., Drucker, H., Guyon, I., Jackel, L. D., LeCun, Y., Muller, U. A., Sackinger, E., Simard, P., and Vapnik, V. (1994). Comparison of classifier methods: A case study in handwritten digit recognition. In *Proceedings of the 12th IAPR International Conference on Pattern Recognition*, 77–82. IEEE Computer Society Press. https://doi.org/10.1109/icpr.1994.576879. Cited from Cortes and Vapnik (1995).
- Boyd, S., and Vandenberghe, L. (2004). *Convex Optimization*. Cambridge University Press.
- Cortes, C., and Vapnik, V. (1995). Support-vector networks. *Machine Learning*, 20(3), 273–297.
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Corrected 12th printing (2017).
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer. Corrected printing of June 2023.
- scikit-learn developers (2025a). Support Vector Machines. *scikit-learn 1.6.1 User Guide*, §1.4. https://scikit-learn.org/1.6/modules/svm.html Accessed 24 December 2026.
- scikit-learn developers (2025b). SVC. *scikit-learn 1.6.1 documentation*. https://scikit-learn.org/1.6/modules/generated/sklearn.svm.SVC.html Accessed 24 December 2026.
- scikit-learn developers (2026). SVC. *scikit-learn 1.9.1 documentation*. https://scikit-learn.org/1.9/modules/generated/sklearn.svm.SVC.html Accessed 24 December 2026.
- Wolberg, W., Mangasarian, O., Street, N., and Street, W. (1993). Breast Cancer Wisconsin (Diagnostic) [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5DW2B
