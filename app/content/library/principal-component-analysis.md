---
title: Principal Component Analysis
summary: Replacing many correlated measurements by a few uncorrelated weighted sums that keep as much of their variance as possible, on the 13 measurements of 178 wines. The components derived as eigenvectors of the covariance or correlation matrix and worked by hand for two measurements; variance explained, the closest plane and the rules for how many components to keep; why the inputs are usually standardized; loadings, correlations and biplots; computing PCA with the SVD and scikit-learn's choice of route; uses and limits. Worked problems compare Pearson's line of closest fit with the two regression lines, record proline in grams, and follow one data-entry error through the components.
tags: data science, unsupervised learning, principal component analysis, dimension reduction, eigenvectors, singular value decomposition, biplot
parent: unsupervised-learning
---

Principal component analysis replaces correlated measurements by uncorrelated weighted sums, the principal components, ordered by variance. The page proves that they are the covariance matrix's eigenvectors, each eigenvalue being its component's variance; The Singular Value Decomposition in Statistics proves that the first few span the plane closest to the centered data. On 13 standardized measurements of 178 wines (correlation-matrix PCA), two components carry 55.4% of the variance, and k-means with three clusters (20 starts) on their scores agrees with the three grape cultivars, which neither method saw, at an adjusted Rand index of 0.895. Unstandardized, the first component is proline alone (99.8% of the variance), because proline has the largest numbers. Limits: the usual rules for how many components to keep give two to eight here; one proline value entered ten times too large turns the plane of the first two components by 8.7°; components are summaries, not causes; and their stability under resampling was not measured.

The wine data describe each of 178 wines by 13 chemical measurements. A scatter plot shows two measurements at a time, and there are 78 such pairs, each showing only a sliver of the data. Yet the measurements are far from independent: total phenols and flavanoids have a correlation of 0.865, and flavanoids are correlated above 0.65 with two other measurements besides, proanthocyanins (0.653) and the OD280/OD315 absorbance ratio (0.787). When many measurements move together, a few combinations of them can carry most of what they say, and two such combinations, the first two principal components, are enough to draw a map of the wines on which the three grape cultivars occupy three regions. The copy used here is scikit-learn's `load_wine` (version 1.6.1) of the UCI wine data (Aeberhard and Forina, 1992): 178 wines, 59, 71 and 48 from the three cultivars, which the analysis never uses.

**Principal component analysis** (PCA) finds those combinations: new variables, the principal components, that are weighted sums of the original ones, uncorrelated with each other, and ordered so that the first has the largest possible variance, the second the largest possible variance among variables uncorrelated with the first, and so on. It is one of the oldest and most widely used methods of **dimension reduction** (Jolliffe and Cadima, 2016, §1), one of the families of [[introduction-to-unsupervised-learning|unsupervised learning]]: it needs no outcome variable and looks only at how the inputs vary together. Its answer depends on choices made before it starts, above all the scale on which each variable is measured, and much of what follows turns on them.

This page assumes the wine data and the three families of unsupervised methods from [[introduction-to-unsupervised-learning|Introduction to Unsupervised Learning]], and the spectral theorem for symmetric matrices as [[covariance-matrices-and-quadratic-forms|Covariance Matrices and Quadratic Forms]] states it. It is the site's home of PCA as a working method: the derivation of the components, the proportion of variance explained and how many components to keep, standardization, loadings and biplots, and computing PCA by the singular value decomposition. [[svd-in-statistics|The Singular Value Decomposition in Statistics]] proves the closest-plane property in full, and [[factor-analysis|Factor Analysis]] covers the latent-variable model often confused with PCA. The page follows James, Witten, Hastie and Tibshirani (2021, §12.2), Hastie, Tibshirani and Friedman (2009, §14.5.1) and Jolliffe and Cadima (2016, §2).

## Two measurements: the direction of greatest spread

The idea of PCA is visible with two of the wine measurements, total phenols and flavanoids. Standardize each one: subtract its mean (2.2951 and 2.0293) and divide by its sample standard deviation, with $n - 1$ in the denominator (0.6259 and 0.9989). The standardized values have mean 0 and variance 1, and their correlation is $r = 0.8646$. The cloud of 178 points in the left panel of the figure below is a tilted ellipse.

Any direction in the plane can be described by a unit vector $v = (v_1, v_2)$ with $v_1^2 + v_2^2 = 1$. Projecting each wine onto that direction gives one number per wine, $z_i = v_1 x_{i1} + v_2 x_{i2}$, its coordinate along the direction. Some directions spread the wines out more than others. Along the horizontal axis the variance of the projections is 1, the variance of standardized total phenols. Along the diagonal at 45 degrees it is 1.865, and along the other diagonal, at 135 degrees, only 0.135. The right panel traces the variance for every direction. The direction of greatest variance is the **first principal component**, and the direction perpendicular to it, which here has the least variance, is the **second**.

{{figure: two-inputs.svg | Left: total phenols and flavanoids for the 178 wines, standardized, with the two principal component directions drawn from the origin (arrow lengths are two standard deviations of each component's scores). Right: the variance of the wines' projections onto a unit vector, as the vector turns through 180 degrees. It is largest at 45 degrees (1.865) and smallest at 135 degrees (0.135). The cultivars are shown only for reference; PCA did not use them.}}

Describing each wine by its two coordinates along these new axes, instead of its two original measurements, loses nothing: it is a rotation of the same points. What it gains is concentration. The first coordinate carries $1.865 / 2 = 93.2\%$ of the total variance of the two standardized measurements, and the second only 6.8%. Keeping the first coordinate alone summarizes both measurements by a single number, the position of each wine along the long axis of the ellipse, and loses only the small spread across it. That is dimension reduction, and the same rotation-then-truncation is what PCA does in any number of dimensions.

The method is old. Jolliffe and Cadima (2016, §1) date its earliest literature to Pearson (1901) and Hotelling (1933), and note that only once electronic computers became widely available, decades later, was it computationally feasible on datasets that were not trivially small. Pearson's approach was the geometric one, the plane that minimizes the sum of squared distances to the points (Jolliffe and Cadima, 2016, §2a). The derivation below starts from variance instead, and the section on variance explained shows that the two views give the same components.

## Deriving the components

The components follow from one optimization: find the unit-length weighting of the variables whose weighted sum has the largest variance, then repeat among weightings uncorrelated with those already found. The answer will be the eigenvectors of the covariance matrix, with the eigenvalues as the variances.

### Setup: the covariance matrix and the variance of a weighted sum

The data form an $n \times p$ matrix $X$, one row per instance and one column per variable. PCA is about variation around the mean, so first center each column by subtracting its mean, and write $\tilde{X}$ for the centered matrix. The **sample covariance matrix** is

$$S = \frac{1}{n - 1} \tilde{X}^{\mathsf{T}} \tilde{X},$$

a $p \times p$ matrix whose diagonal entry $S_{jj}$ is the variance of variable $j$ and whose entry $S_{jk}$ is the covariance of variables $j$ and $k$. If the columns have also been standardized, $S$ is the **correlation matrix** $R$, and PCA on it is called correlation-matrix PCA; on the unstandardized columns it is covariance-matrix PCA.

A weighted sum of the variables with coefficient vector $v = (v_1, \dots, v_p)$ gives each instance the value $z_i = \sum_j v_j \tilde{x}_{ij}$, or $z = \tilde{X} v$ for all instances at once. Its mean is zero, because every column of $\tilde{X}$ has mean zero, so its sample variance is

$$\operatorname{var}(z) = \frac{1}{n - 1} z^{\mathsf{T}} z = \frac{1}{n - 1} v^{\mathsf{T}} \tilde{X}^{\mathsf{T}} \tilde{X} v = v^{\mathsf{T}} S v.$$

### The first component

The first principal component is the weighted sum with the largest variance. Without a constraint the problem has no answer, because doubling $v$ quadruples the variance, so the coefficients are required to have unit length, $v^{\mathsf{T}} v = 1$ (James et al., 2021, §12.2.1). The problem is

$$\text{maximize } v^{\mathsf{T}} S v \quad \text{subject to } v^{\mathsf{T}} v = 1.$$

Introduce a Lagrange multiplier $\lambda$ for the constraint and set the gradient of $v^{\mathsf{T}} S v - \lambda (v^{\mathsf{T}} v - 1)$ with respect to $v$ to zero. Because $S$ is symmetric, the gradient of $v^{\mathsf{T}} S v$ is $2 S v$, and the condition is

$$2 S v - 2 \lambda v = 0, \quad \text{that is,} \quad S v = \lambda v.$$

So $v$ must be an **eigenvector** of $S$, and $\lambda$ its **eigenvalue**. Multiplying both sides on the left by $v^{\mathsf{T}}$ and using $v^{\mathsf{T}} v = 1$ gives $v^{\mathsf{T}} S v = \lambda$: the variance of the weighted sum is the eigenvalue. Among all eigenvectors, the largest variance comes from the one with the largest eigenvalue, $\lambda_1$, with eigenvector $v_1$ (Jolliffe and Cadima, 2016, §2a).

A covariance matrix is symmetric, and by the spectral theorem a real symmetric $p \times p$ matrix has $p$ real eigenvalues with an orthonormal set of eigenvectors. It is also positive semidefinite, since $v^{\mathsf{T}} S v$ is a variance and cannot be negative, so its eigenvalues are all at least zero. [[covariance-matrices-and-quadratic-forms|Covariance Matrices and Quadratic Forms]] states the spectral theorem (its Theorem 2) and proves these consequences for covariance matrices (Theorem 3). Order the eigenvalues $\lambda_1 \ge \lambda_2 \ge \dots \ge \lambda_p \ge 0$.

### Later components

The second component maximizes $v^{\mathsf{T}} S v$ subject to $v^{\mathsf{T}} v = 1$ and to being uncorrelated with the first. The covariance between $\tilde{X} v$ and $\tilde{X} v_1$ is $v^{\mathsf{T}} S v_1 = \lambda_1 v^{\mathsf{T}} v_1$, so when $\lambda_1 > 0$ being uncorrelated is the same as being perpendicular, $v^{\mathsf{T}} v_1 = 0$. With a second multiplier $\mu$ for this constraint, the condition becomes

$$2 S v - 2 \lambda v - \mu v_1 = 0.$$

Multiply on the left by $v_1^{\mathsf{T}}$. The first term gives $2 v_1^{\mathsf{T}} S v = 2 \lambda_1 v_1^{\mathsf{T}} v = 0$, the second gives $0$ because $v_1^{\mathsf{T}} v = 0$, and the third gives $-\mu$, since $v_1^{\mathsf{T}} v_1 = 1$. So $\mu = 0$, and once again $S v = \lambda v$. The second component is therefore an eigenvector perpendicular to $v_1$, and its variance $v^{\mathsf{T}} S v = \lambda$ is largest for the eigenvector with the second-largest eigenvalue.

The $m$th component, written out, follows the same steps. It maximizes $v^{\mathsf{T}} S v$ subject to $v^{\mathsf{T}} v = 1$ and to being uncorrelated with each of the first $m - 1$ components, which, by the covariance computed for the second component, means $v^{\mathsf{T}} v_k = 0$ for $k < m$ when those eigenvalues are positive. With multipliers $\mu_1, \dots, \mu_{m-1}$ the condition is $2 S v - 2 \lambda v - \sum_{k < m} \mu_k v_k = 0$. Multiplying on the left by $v_k^{\mathsf{T}}$ for one $k < m$ gives $2 \lambda_k v_k^{\mathsf{T}} v - 0 - \mu_k = 0$, since the $v_k$ are orthonormal, and $v_k^{\mathsf{T}} v = 0$, so $\mu_k = 0$ for every $k$. Again $S v = \lambda v$ with variance $\lambda$.

The Lagrange condition finds the candidates; an argument in the eigenbasis settles the maximum, and covers repeated eigenvalues too.

**Proposition (the components as eigenvectors).** Let $S$ be a real symmetric positive semidefinite $p \times p$ matrix with eigenvalues $\lambda_1 \ge \dots \ge \lambda_p \ge 0$ and orthonormal eigenvectors $v_1, \dots, v_p$. For each $m$, the largest value of $v^{\mathsf{T}} S v$ over unit vectors $v$ perpendicular to $v_1, \dots, v_{m-1}$ is $\lambda_m$, attained at $v = v_m$.

*Proof.* A unit vector perpendicular to $v_1, \dots, v_{m-1}$ is $v = \sum_{k \ge m} c_k v_k$ with $\sum_k c_k^2 = 1$, because the $v_k$ form an orthonormal basis ([[covariance-matrices-and-quadratic-forms|Covariance Matrices and Quadratic Forms]], Theorem 2). Then $S v = \sum_{k \ge m} c_k \lambda_k v_k$, and by orthonormality $v^{\mathsf{T}} S v = \sum_{k \ge m} c_k^2 \lambda_k \le \lambda_m \sum_{k \ge m} c_k^2 = \lambda_m$, with equality at $v = v_m$. $\square$

For $m = 1$ this is the extreme-variance statement that [[covariance-matrices-and-quadratic-forms|Covariance Matrices and Quadratic Forms]] proves (Theorem 3, part 4). When $\lambda_m$ equals a neighboring eigenvalue, any unit vector in their joint eigenspace attains the maximum, and the components are not unique. James et al. (2021, §12.2.4) note that in theory the components need not be unique but that in almost all practical settings they are, up to sign.

In the terms of James et al. (2021, §12.2.1), the entries of $v_m$ are the **loadings** of the $m$th component, and the values $z_{im} = \sum_j v_{jm} \tilde{x}_{ij}$, one per instance, are its **scores**. Stacking the eigenvectors as the columns of a $p \times p$ matrix $V$, all the scores at once are $T = \tilde{X} V$. Their covariance matrix is $V^{\mathsf{T}} S V$, which is diagonal with the eigenvalues on the diagonal: the scores are uncorrelated, and their variances are $\lambda_1, \dots, \lambda_p$.

### The two-measurement example by hand

For two standardized variables with correlation $r$, the covariance matrix is

$$S = \begin{pmatrix} 1 & r \\ r & 1 \end{pmatrix}.$$

Its eigenvalues solve $\det(S - \lambda I) = (1 - \lambda)^2 - r^2 = 0$, so $\lambda = 1 \pm r$. For $\lambda_1 = 1 + r$, the equation $(S - \lambda_1 I) v = 0$ reads $-r v_1 + r v_2 = 0$, so $v_1 = v_2$, and the unit vector is $(1, 1)/\sqrt{2} = (0.7071, 0.7071)$. For $\lambda_2 = 1 - r$ the eigenvector is $(-1, 1)/\sqrt{2}$. With $r = 0.8646$ the eigenvalues are $1.8646$ and $0.1354$, the maximum and minimum of the curve in the figure.

What does not depend on $r$ is the direction: for any two standardized variables with positive correlation, the first component is their sum and the second their difference, each divided by $\sqrt{2}$. Only the share of variance changes with $r$. Standardizing has given the two variables equal weight by construction, which is the first sign that the scale chosen for the inputs decides the components.

The first wine in the data has total phenols 2.80 and flavanoids 3.06. Standardized, these are $(2.80 - 2.2951)/0.6259 = 0.8067$ and $(3.06 - 2.0293)/0.9989 = 1.0319$. Its scores, with the signs chosen so that flavanoids load positively on both components, are

$$z_1 = \frac{0.8067 + 1.0319}{\sqrt{2}} = 1.3001, \qquad z_2 = \frac{-0.8067 + 1.0319}{\sqrt{2}} = 0.1592.$$

The wine lies 1.30 units along the long axis, on the high-phenol side, and only 0.16 units off it. The scores of all 178 wines have variances 1.8646 and 0.1354, the eigenvalues, and a correlation of zero to the precision of the computation (below $10^{-12}$ in size).

## Variance explained

The total variance of the data is the sum of the variances of the variables, the trace of $S$. The trace of a symmetric matrix equals the sum of its eigenvalues ([[covariance-matrices-and-quadratic-forms|Covariance Matrices and Quadratic Forms]], Theorem 3, part 2), so

$$\sum_{j=1}^{p} S_{jj} = \sum_{m=1}^{p} \lambda_m.$$

The components redistribute the total variance without changing it. The **proportion of variance explained** (PVE) by the $m$th component is $\lambda_m / \sum_k \lambda_k$, and the cumulative PVE of the first $M$ components is the sum of the first $M$ of these (James et al., 2021, §12.2.3). For standardized data every variable has variance 1, so the total is $p$ and the PVE is $\lambda_m / p$ (Jolliffe and Cadima, 2016, §2c(i)). That rule, that the eigenvalues add up to the number of variables, holds only for correlation-matrix PCA; in covariance-matrix PCA they add up to the total variance in the original units.

Correlation-matrix PCA on all 13 standardized wine measurements gives these first five components:

| Component | Eigenvalue | PVE | Cumulative PVE |
|---|---|---|---|
| 1 | 4.706 | 0.362 | 0.362 |
| 2 | 2.497 | 0.192 | 0.554 |
| 3 | 1.446 | 0.111 | 0.665 |
| 4 | 0.919 | 0.071 | 0.736 |
| 5 | 0.853 | 0.066 | 0.802 |

The 13 eigenvalues add up to 13. The remaining eight are 0.642, 0.551, 0.348, 0.289, 0.251, 0.226, 0.169 and 0.103, and the last of them carries 0.8% of the variance.

### The best low-dimensional approximation

Pearson's closest-fit view of the method follows from the eigenvalues. Keep the first $M$ components and rebuild each instance from its $M$ scores, $\hat{x}_i = \sum_{m=1}^{M} z_{im} v_m$. Because the eigenvectors are orthonormal and the full set rebuilds the data exactly, $\tilde{x}_i = \sum_{m=1}^{p} z_{im} v_m$, the squared length of each centered instance splits into a part along the first $M$ directions and a residual part along the others: $\lVert \tilde{x}_i \rVert^2 = \sum_{m=1}^{p} z_{im}^2$ and $\lVert \tilde{x}_i - \hat{x}_i \rVert^2 = \sum_{m > M} z_{im}^2$, the cross terms vanishing because $v_m^{\mathsf{T}} v_k = 0$ for $m \ne k$. Summed over all instances and divided by $n - 1$, each $\frac{1}{n-1}\sum_i z_{im}^2$ is the variance of the $m$th scores, $\lambda_m$, and this gives

$$\underbrace{\sum_{m=1}^{p} \lambda_m}_{\text{total variance}} = \underbrace{\sum_{m=1}^{M} \lambda_m}_{\text{variance kept}} + \underbrace{\frac{1}{n - 1} \sum_{i=1}^{n} \lVert \tilde{x}_i - \hat{x}_i \rVert^2}_{\text{reconstruction error}},$$

the decomposition given by James et al. (2021, eq. 12.11), who divide by $n$ where this page divides by $n - 1$. The total on the left is fixed, so making the kept variance as large as possible is the same as making the reconstruction error as small as possible. In words: the components that keep the most variance are the ones that lose the least in rebuilding the data. The first $M$ principal components span the $M$-dimensional plane that passes closest to the data in total squared distance (Hastie et al., 2009, §14.5.1), and the cumulative PVE is the $R^2$ of that approximation (James et al., 2021, §12.2.3). The identity above shows this only among the planes spanned by eigenvectors; [[svd-in-statistics|The Singular Value Decomposition in Statistics]] proves it against every plane through any point (its Theorem 4). On the wine data, the residual sum of squares of the two-component approximation is 0.4459 of the total sum of squares, $1 - 0.5541$ to the precision of the computation; with five components it is 0.1984.

### How many components to keep

How many components to keep has no single answer, because the purpose decides it: James et al. (2021, §12.2.4) call the question "inherently ill-defined" for exploratory use. Several rules are in common use, and on the wine data they disagree:

- **Look for an elbow** in a plot of the eigenvalues or the PVE against the component number, a **scree plot**, and keep the components before the curve flattens (James et al., 2021, §12.2.4, who call this "inherently ad hoc"). On the wine data the eigenvalues fall by 2.21, 1.05 and 0.53 between the first four components and by at most 0.21 at each step after that, a bend at the fourth component rather than a sharp elbow.
- **Keep the components with eigenvalue above 1.** For standardized data, an eigenvalue below 1 means the component carries less variance than a single original variable. It keeps three components here.
- **Keep enough components to reach a target cumulative PVE.** Jolliffe and Cadima (2016, §2a) describe 70% as "a common, if subjective, cut-off point". Four components reach 70% on the wine data, five reach 80% and eight reach 90%.
- **For a plot, keep two or three**, which Jolliffe and Cadima (2016, §2a) note the needs of graphical display often dictate, and report the cumulative PVE as the measure of how faithful the picture is.
- **When the components feed a supervised model**, choose their number like any other tuning parameter, by [[cross-validation]]. James et al. (2021, §12.2.4) point out that this setting, unlike the others, has "a simple and objective way" to decide.

{{figure: scree.svg | Left: the 13 eigenvalues of the wine correlation matrix, a scree plot, with the line at eigenvalue 1. Right: the proportion of variance explained by each component (bars) and the cumulative proportion (line). Two components carry 55.4%, five carry 80.2%, and eight 92.0%; there is no sharp elbow.}}

The rules give between two and eight components on these data. One more comparison was not made here: Hastie et al. (2009, §14.5.1, Figure 14.24) set the singular values of handwritten digits against those of the same data with each column scrambled at random, which destroys the correlations, and that reference for the wine data was not computed. The last components of a dataset are often described as noise, but that is an assumption, not a property of PCA. A component with little variance can still matter, as the section on reading the components shows for directions that separate groups, and the amount of variance a direction has depends on the units the variables happen to be measured in.

Close eigenvalues raise a second limit. The fourth and fifth eigenvalues, 0.919 and 0.853, are close, and [[svd-in-statistics|The Singular Value Decomposition in Statistics]] shows that the stability of singular vectors, unlike that of singular values, depends on the gaps between them. How much the fourth and fifth wine components move under resampling of the wines was not measured, so they are not interpreted on this page.

## Standardize first, usually

PCA maximizes variance, and variance depends on units. On the wine data, the variance of proline, measured in milligrams per liter, is 99,166.7; magnesium has a variance of 204.0, and no other measurement has a variance above 11.2. Proline alone holds 99.77% of the total variance of the unstandardized data. Covariance-matrix PCA on those raw values returns a first component that is proline with a coefficient of 0.9998, explaining 99.8% of the variance, and a second component, mostly magnesium, explaining 0.17%. The analysis has found only that proline has the largest numbers. Measured in grams per liter instead, proline's variance would be divided by a million, and the first component would become magnesium (Problem 2 under Worked problems).

James et al. (2021, §12.2.4) therefore recommend scaling each variable to standard deviation one before PCA when the variables are measured in different units, which is the same as performing correlation-matrix PCA. Jolliffe and Cadima (2016, §2c(i)) give the reason in terms of units: covariance-matrix components change when the units of one or more variables change, unless every variable undergoes the same change of scale, while correlation-matrix components are invariant to linear changes of units. They stress that the two analyses give different components, "not the same as, nor ... directly related to" each other. When all variables share a unit, the covariance matrix may be preferred: James et al. (2021, §12.2.4) give gene expression levels as their example, and Jolliffe and Cadima (2016, §2b and §2c(i)) use covariance-matrix PCA for nine tooth measurements in the same units. One reason, which this page adds, is that standardizing gives every variable variance 1, so a variable that barely varies counts as much as the one that varies most. The same issue arises for every method built on distances, such as [[k-nearest-neighbors|k-nearest neighbors]] and [[k-means-in-practice|k-means]].

## Reading the components

### Loadings and correlations

Each component is a weighted sum of the standardized measurements, and the weights say what it measures. "Loading" is used in two senses, and the difference matters when comparing software or reading [[factor-analysis|factor analysis]] output.

In James et al. (2021, §12.2.1) and in scikit-learn, the loadings are the entries of the unit eigenvector $v_m$. In the factor analysis tradition, the loadings are the correlations between the variables and the component's scores, and for correlation-matrix PCA these are the eigenvector entries multiplied by $\sqrt{\lambda_m}$ (Jolliffe and Cadima, 2016, §2c(i)). The derivation is short. Write $s_m = Z v_m$ for the scores, where $Z$ is the standardized data, and $Z_{\cdot j}$ for its $j$th column, the standardized variable $j$. The covariance between variable $j$ and the scores is the $j$th entry of $\frac{1}{n-1} Z^{\mathsf{T}} Z v_m = R v_m = \lambda_m v_m$, which is $\lambda_m v_{jm}$. Dividing by the standard deviations, 1 for the variable and $\sqrt{\lambda_m}$ for the scores, gives

$$\operatorname{corr}(Z_{\cdot j}, s_m) = \frac{\lambda_m v_{jm}}{\sqrt{\lambda_m}} = v_{jm} \sqrt{\lambda_m}.$$

Squaring and summing over the variables recovers the eigenvalue, $\sum_j v_{jm}^2 \lambda_m = \lambda_m$: an eigenvalue is the sum of the squared correlations of the variables with its component. The table gives both kinds of loading for the first two components of the standardized wine data, with the sign convention stated below the table:

| Measurement | $v_1$ | $v_2$ | corr. with PC1 | corr. with PC2 |
|---|---|---|---|---|
| alcohol | 0.144 | 0.484 | 0.313 | 0.764 |
| malic acid | −0.245 | 0.225 | −0.532 | 0.355 |
| ash | −0.002 | 0.316 | −0.004 | 0.499 |
| alcalinity of ash | −0.239 | −0.011 | −0.519 | −0.017 |
| magnesium | 0.142 | 0.300 | 0.308 | 0.473 |
| total phenols | 0.395 | 0.065 | 0.856 | 0.103 |
| flavanoids | 0.423 | −0.003 | 0.917 | −0.005 |
| nonflavanoid phenols | −0.299 | 0.029 | −0.648 | 0.045 |
| proanthocyanins | 0.313 | 0.039 | 0.680 | 0.062 |
| color intensity | −0.089 | 0.530 | −0.192 | 0.837 |
| hue | 0.297 | −0.279 | 0.644 | −0.441 |
| OD280/OD315 | 0.376 | −0.164 | 0.816 | −0.260 |
| proline | 0.287 | 0.365 | 0.622 | 0.577 |

The first wine component correlates above 0.8 with flavanoids, total phenols and the OD280/OD315 absorbance ratio, and negatively with nonflavanoid phenols, malic acid and the alkalinity of the ash. Reading it as a phenolic-content axis, because flavanoids and total phenols, two of those three, are phenol measurements, is this page's interpretation. The second correlates most with color intensity (0.837) and alcohol (0.764), and negatively with hue. Such names are added afterwards: PCA guarantees only that the components are uncorrelated and ordered by variance, not that each one corresponds to a single property, and nothing requires the chemistry to divide along these lines.

The signs are arbitrary. If $v$ is an eigenvector, so is $-v$, and flipping a component's sign flips all its scores without changing anything else (James et al., 2021, §12.2.4; Jolliffe and Cadima, 2016, §2a). Different programs can therefore report opposite signs for the same component. On this page the signs are chosen so that flavanoids load positively on the first component and color intensity on the second, which is also what scikit-learn 1.6.1 returns for these data.

### Biplots

A **biplot** draws the instances and the variables on the same axes: each instance as a point at its first two scores, and each variable as an arrow, here to its correlations with the two components. Jolliffe and Cadima (2016, §2c(ii)), citing Gabriel (1971) for the display, list the properties that make it readable when all $p$ dimensions are kept: the cosine of the angle between two variable arrows is their correlation, the cosine of the angle between an arrow and a component's axis is the variable's correlation with that component, and projecting an instance onto a variable's arrow recovers its centered value. In two dimensions these readings are approximate, and Jolliffe and Cadima measure their quality by the variance the two components carry, here 55.4%. Their version scales the instance markers differently from the scores drawn here, so on this figure the projection reading holds only as a direction: an instance far out along an arrow has a high value of that variable.

{{figure: biplot.svg | Left: a biplot of the standardized wine data. Points are wines at their first two principal component scores, marked by cultivar; arrows show each measurement's correlations with the two components (scaled by 3.6 to be visible). Flavanoids, total phenols and proanthocyanins point the same way, toward cultivar 1 and away from cultivar 3; color intensity and alcohol point up, away from cultivar 2. Right: the same analysis on the raw measurements, where the first component is proline alone and the cultivars overlap.}}

The three cultivars, which played no part in the analysis, occupy three regions of the map. Their mean scores on the first two components are $(2.28, 0.97)$ for cultivar 1, $(-0.04, -1.64)$ for cultivar 2 and $(-2.74, 1.24)$ for cultivar 3. Read against the arrows, cultivar 1 wines are high in the phenolic measurements, cultivar 3 low, and cultivar 2 wines sit low on the second component, with lighter color and less alcohol. The separation can be measured without looking at the labels first: k-means with three clusters on the two component scores (k-means++ starts, 20 of them, seed 0, one run, as [[introduction-to-unsupervised-learning|Introduction to Unsupervised Learning]] runs it) agrees with the cultivars at an adjusted Rand index of 0.895. That page's script also finds that the same clustering agrees with the clustering of all 13 standardized measurements at 0.932, while k-means on the 13 raw measurements agrees with the cultivars at only 0.371. On the raw scale, proline supplies 99.77% of the total variance and therefore the same share of the squared distances between wines summed over all pairs, since each variable's share of that sum is its share of the variance. The labels are used only to check the result, never to find it.

That the cultivars separate is a property of these data, not a promise of PCA. The components are chosen for variance, not for separating groups. A constructed case shows how they can miss: two groups, each spread widely along one axis and set apart by a small gap along a perpendicular one, have their largest variance along the first axis, so the first component ignores the gap and the separating direction is left to a later, low-variance component. Methods that look for separating directions, such as [[linear-discriminant-analysis|linear discriminant analysis]], need the labels, that is, they are supervised (James et al., 2021, §4.4).

## Computing PCA with the SVD

Forming $\tilde{X}^{\mathsf{T}} \tilde{X}$ and finding its eigenvectors works, but PCA is often computed from the **singular value decomposition** (SVD) of the centered data matrix instead (Hastie et al., 2009, §14.5.1). Every $n \times p$ matrix with $n \ge p$ can be written

$$\tilde{X} = U D V^{\mathsf{T}},$$

where $U$ is $n \times p$ with orthonormal columns, $D$ is diagonal with the singular values $d_1 \ge d_2 \ge \dots \ge d_p \ge 0$, and $V$ is $p \times p$ and orthogonal ([[svd-in-statistics|The Singular Value Decomposition in Statistics]] proves that the decomposition exists, Theorem 1). Then

$$(n - 1) S = \tilde{X}^{\mathsf{T}} \tilde{X} = V D U^{\mathsf{T}} U D V^{\mathsf{T}} = V D^2 V^{\mathsf{T}},$$

which is an eigendecomposition of $(n - 1) S$. So the columns of $V$ are the principal component directions, the eigenvalues are $\lambda_m = d_m^2 / (n - 1)$, and the scores are

$$T = \tilde{X} V = U D V^{\mathsf{T}} V = U D$$

(Jolliffe and Cadima, 2016, §2a). [[latent-semantic-indexing|Latent Semantic Indexing]] builds the SVD from the eigendecomposition of $C^{\mathsf{T}}C$ and applies it to a term-document matrix $C$, using the same low-rank approximation for retrieval, but without centering the matrix first; Jolliffe and Cadima (2016, §2c(iii)) call the SVD of an uncentered matrix "uncentred PCA" and regret the tendency in some fields to reserve the name SVD for it.

For the standardized wine data the singular values are 28.861, 21.023, 15.999, and so on down to 4.278. Squaring and dividing by $n - 1 = 177$ gives 4.706, 2.497, 1.446, ..., 0.103, the eigenvalues in the table under Variance explained, and the scores $UD$ agree with $\tilde{X} V$ to within $10^{-13}$ once signs are matched.

The two routes differ in accuracy and cost. The **condition number** of a matrix, its largest singular value over its smallest, measures how much rounding errors can be magnified in computing with it. The equation $\tilde{X}^{\mathsf{T}} \tilde{X} = V D^2 V^{\mathsf{T}}$ shows that the singular values of $\tilde{X}^{\mathsf{T}} \tilde{X}$ are the squares $d_m^2$, so its condition number is the square of that of $\tilde{X}$. For the standardized wine data the condition number is $28.861 / 4.278 = 6.75$, and that of $Z^{\mathsf{T}} Z$ is 45.5 (both from unrounded values), far too small to matter; it matters when some components have nearly zero variance. The scikit-learn 1.6.1 documentation says the covariance route "effectively doubles the condition number" and is "therefore less numerical stable (e.g. on input data with a large range of singular values)"; given the squaring shown above, this page reads the doubling as doubling on a logarithmic scale. The covariance route is cheaper when there are many more instances than variables, since the $p \times p$ matrix is small, and an SVD can be truncated to compute only the first few components of a large matrix. scikit-learn's `PCA` chooses between them. In version 1.6.1 (the covariance solver was added in version 1.5), its default `svd_solver="auto"`, for dense input, uses the eigendecomposition of the covariance matrix when there are at most 1,000 columns and at least ten times as many rows as columns (the test in the 1.6.1 code; its documentation says "fewer than 1000 features and more than 10 times as many samples"), and an SVD otherwise, exact or randomized depending on the size (scikit-learn developers, 2025). For the $178 \times 13$ wine matrix, version 1.6.1 chose the covariance route.

## Uses and limits

James et al. (2021, §12.2) name three uses of principal components: derived variables for supervised learning, visualization, and filling in missing values, which their §12.3 develops and this page does not cover. Hastie et al. (2009, §14.5.1) also name compression:

- **Visualization.** The first two or three components give the linear picture in two or three dimensions that keeps the most variance, as the wine map shows, with the cumulative PVE (55.4% for the wine map) as the measure of what it leaves out.
- **Preprocessing.** Replacing $p$ correlated inputs by $M$ uncorrelated components gives later methods fewer and uncorrelated inputs. Regression on the first few components, principal components regression, keeps the largest components whole and drops the rest, and [[svd-in-statistics|The Singular Value Decomposition in Statistics]] (Theorem 6 and the comparison after it) shows that [[ridge-and-lasso-regression|ridge regression]] instead keeps every component and shrinks those with small singular values most; [[multiple-linear-regression|Multiple Linear Regression]] measures the variance inflation that correlated inputs cause in least squares. James et al. (2021, §12.2.5) note that clustering or classification on the first few components "can lead to less noisy results", since the signal is often concentrated there. [[introduction-to-unsupervised-learning|Introduction to Unsupervised Learning]] runs k-means on two wine components and finds clusters that agree with those from all 13 measurements at an adjusted Rand index of 0.932.
- **Compression.** Storing $M$ scores per instance and $M$ directions in place of all $p$ values, with the share of the total sum of squares lost equal to $1 -$ cumulative PVE.

The limitations follow from the definition, and each has a known remedy that was not run on the wine data here:

- **It is linear.** Components are weighted sums of the inputs, so structure that lies on a curved surface is spread across many components. Principal curves and surfaces and kernel principal components are nonlinear generalizations (Hastie et al., 2009, §14.5.2 and §14.5.4).
- **Variance is not importance.** PCA keeps the directions with the most spread, which depend on units and on which variables happen to be included. If five of the standardized variables were exact copies of one measurement, the unit vector with weight $1/\sqrt{5}$ on each copy would have variance $\frac{1}{5} \cdot 25 = 5$, so by the Proposition the first eigenvalue would be at least 5, more than the 4.706 of the actual wine data: copying a measurement guarantees a component of large variance.
- **It is sensitive to outliers.** Variances are averages of squares, so a few extreme instances can pull a component toward themselves; Problem 3 under Worked problems measures one case. Jolliffe and Cadima (2016, §3c) review robust versions of PCA, among them components defined from robust alternatives to the covariance or correlation matrix; [[detecting-outliers|Detecting Outliers]] describes one robust covariance estimate, the minimum covariance determinant.
- **Components are hard to name.** Every measurement usually has a nonzero weight on every component, as in the wine table. Sparse principal components force many weights to zero with a lasso penalty (Hastie et al., 2009, §14.5.5), and Jolliffe and Cadima (2016, §3b) describe the trade-off: such simplified components "necessarily account for less variance" than the same number of principal components.
- **Components need not mean anything.** They are uncorrelated summaries, not discovered causes. When the goal is to explain correlations by a small number of underlying traits, [[factor-analysis|factor analysis]] states that model explicitly.

## Terms used on this page

- **Biplot**: a plot of the instances at their first two scores together with the variables as arrows.
- **Condition number**: the ratio of a matrix's largest singular value to its smallest.
- **Correlation-matrix PCA**: PCA of the standardized variables, whose covariance matrix is the correlation matrix $R$; **covariance-matrix PCA** uses the variables in their original units.
- **Eigenvalue** $\lambda_m$: the variance of the $m$th component's scores.
- **Loadings**: the entries of a component's unit eigenvector $v_m$ (James et al.; scikit-learn); in the factor analysis tradition, the correlations $v_{jm}\sqrt{\lambda_m}$ of the variables with the component.
- **Principal component**: the $m$th weighted sum $\tilde{X} v_m$ of the centered variables, with $v_m$ the eigenvector of the $m$th largest eigenvalue.
- **Proportion of variance explained (PVE)**: a component's eigenvalue divided by the sum of all eigenvalues.
- **Scores**: the values of a component for each instance.
- **Scree plot**: the eigenvalues, or the PVE, plotted against the component number.
- **Singular value decomposition (SVD)**: $\tilde{X} = U D V^{\mathsf{T}}$, with orthonormal columns in $U$ and $V$ and the singular values on the diagonal of $D$.

## Worked problems

The three problems extend the page on its own data: Pearson's geometric view set against regression, the dependence of covariance-matrix PCA on units, and the effect of a single wrong value. The page's script asserts the numbers of all three.

**Problem 1 (Pearson's line is not a regression line).** For the standardized total phenols ($x$) and flavanoids ($y$), compare the first principal component's line with the least squares lines of $y$ on $x$ and of $x$ on $y$: their slopes, and the mean squared distances they leave, measured perpendicular to the line and vertically.

*Approach.* A line through the origin at angle $\theta$ has unit direction $(\cos\theta, \sin\theta)$ and unit normal $(-\sin\theta, \cos\theta)$. A point's perpendicular distance to the line is its projection on the normal, so the mean squared perpendicular distance is the variance along the normal, $v^{\mathsf{T}} S v$ with $v$ the normal. Means of squares here divide by $n - 1$, like the variances.

*Solution.* With $S$ the $2 \times 2$ correlation matrix, the variance along the normal is
$$\sin^2\theta + \cos^2\theta - 2 r \sin\theta \cos\theta = 1 - r \sin 2\theta.$$
It is smallest at $\theta = 45°$, slope 1, where it equals $1 - r = 0.1354$, the second eigenvalue: the first component's line is the line of closest fit, as Pearson defined it. The regression of $y$ on $x$ has slope $r = 0.8646$, an angle of 40.85°. Its mean squared perpendicular distance is $1 - r \cdot 2r/(1 + r^2) = (1 - r^2)/(1 + r^2) = 0.1445$, larger, but its mean squared vertical distance is $1 - r^2 = 0.2525$, against $2(1 - r) = 0.2709$ for the component's line. The regression of $x$ on $y$, drawn in the same plane, has slope $1/r = 1.1567$ and the same perpendicular distance, 0.1445, by symmetry. So there are three different lines. Each regression minimizes the errors in one variable, treating the other as known exactly; the component treats the two variables symmetrically and minimizes the distance in both. The component's slope stays at 1 for any positive $r$, while the two regression slopes, $r$ and $1/r$, move toward 0 and toward infinity as $r$ falls, which is regression toward the mean. Neither answer is wrong: the regression line is right for predicting flavanoids from phenols, and the component is right for summarizing both by one number.

**Problem 2 (covariance-matrix PCA changes its answer with the units).** Proline is recorded in milligrams per liter. Record it in grams per liter instead and repeat PCA on the covariance matrix and on the correlation matrix.

*Solution.* Dividing proline by 1,000 divides its variance by $10^6$, from 99,166.7 to 0.099. On the covariance matrix in milligrams per liter, the first component was proline (weight 0.9998, 99.8% of the variance) and the second mostly magnesium. In grams per liter, magnesium holds 90.7% of the total variance, the first component becomes magnesium (weight 0.9989, PVE 0.909), and the second becomes the alkalinity of the ash (weight 0.9739, PVE 0.051). Proline, now 0.04% of the total variance, has weights of only 0.009 and 0.039 on the first two components, although nothing about the wines changed. The correlation matrix, by contrast, is the same in both units to $10^{-12}$: multiplying a variable by a positive constant multiplies its covariances and its standard deviation by the same constant, so each correlation is unchanged. Correlation-matrix PCA therefore gives identical components and scores in both units. This is the case for standardizing in one sentence: it makes the answer independent of the units, at the price of deciding that every variable counts equally.

**Problem 3 (one wrong value).** Suppose the proline of wine 1, 1,065 mg/L, had been entered as 10,650. Follow the error through correlation-matrix PCA.

*Solution.* The wrong value is 12.22 standard deviations above the mean after standardizing (the standard deviation computed with the error included), and it alone supplies 84.3% of the sum of squared standardized proline values, $z^2/(n-1) = 12.22^2/177$. Standardizing divides proline by a standard deviation that the error has inflated, so the 177 correct values are squeezed together and proline's correlations with the other measurements collapse: its largest correlation in size falls from 0.644 to 0.353. The components follow. The first two eigenvalues fall from 4.706 and 2.497 to 4.502 and 2.304, and the two components together carry 52.4% instead of 55.4%. The plane they span turns by 8.7° (its two principal angles with the old plane are 8.72° and 1.20°). Proline's weight on the first component drops from 0.287 to 0.174, and its largest weight is now 0.652 on the sixth component, on which wine 1 has a score of 7.53 in size and supplies 44% of the sum of squares: one component has been spent describing one wrong number. Because a variance is an average of squares, a single extreme value can claim a component of its own and drain a variable of its real structure. Checking each variable for impossible values before PCA is the first defense, before any robust method; a z-score of 12.22 is far beyond the cutoff of 3 of the z-score rule in [[detecting-outliers|Detecting Outliers]].

## Components inherit the choices that set the variances

Principal components are the directions of greatest variance: the eigenvectors of the covariance or correlation matrix, ordered by eigenvalue, which together rebuild the data exactly and whose first few span the plane closest to it. Because they maximize variance, they inherit every decision that sets the variances. On the wine data the units made proline nearly the whole first component (weight 0.9998) and, in grams per liter, removed it; the choice of the correlation matrix gave every measurement an equal claim; one proline value entered ten times too large supplied 44% of the sixth component's sum of squares; and, in correlation-matrix PCA, a measurement entered as five exact copies would claim an eigenvalue of at least 5. That the cultivars separated on the standardized map is a property of these wines, which PCA did not aim at and does not guarantee. What a component means therefore depends first on the scales and variables put into the analysis and on data free of gross errors, which are settled before PCA runs, not read off its output afterwards.

[[svd-in-statistics|The Singular Value Decomposition in Statistics]] proves that the first components span the closest plane among all planes and shows principal components regression and ridge regression as two filters on the same singular vectors; [[covariance-matrices-and-quadratic-forms|Covariance Matrices and Quadratic Forms]] states the spectral theorem and proves the facts used here that follow from it. [[factor-analysis|Factor Analysis]] fits the model that explains correlations by a few factors with a specific variance for each measurement, and on nine mental ability tests taken by 301 children it finds that three principal components credit the tests with larger communalities but reproduce their correlations less well than three factors (largest residual correlation 0.212 against 0.042). [[introduction-to-unsupervised-learning|Introduction to Unsupervised Learning]] uses the first two wine components to draw the map and to cluster on, and [[latent-semantic-indexing|Latent Semantic Indexing]] applies the same decomposition, uncentered, to retrieval.

## In Python

scikit-learn's `PCA` centers the data but does not scale it, and computes the components by whichever route its `svd_solver="auto"` policy picks (see the section on computing PCA with the SVD). Standardize first with `StandardScaler` unless the variables share a unit.

```python
import numpy as np
from sklearn.datasets import load_wine
from sklearn.decomposition import PCA
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X = load_wine().data
pca = make_pipeline(StandardScaler(), PCA()).fit(X)[-1]

print(pca.explained_variance_ratio_[:3])     # [0.362  0.1921 0.1112]
print(pca.explained_variance_[:3])           # [4.7324 2.5111 1.4542]
v1 = pca.components_[0]                      # unit eigenvector: loadings in the ISLR sense
corr1 = v1 * np.sqrt(pca.explained_variance_[0] * (len(X) - 1) / len(X))   # correlations with PC1
scores = make_pipeline(StandardScaler(), PCA(n_components=2)).fit_transform(X)
```

`components_` holds one eigenvector per row, and `explained_variance_ratio_` the PVE. One detail affects the numbers. `StandardScaler` divides by the standard deviation computed with $n$ in the denominator, while `explained_variance_` uses $n - 1$, so for standardized data the reported eigenvalues are those of the correlation matrix multiplied by $n/(n-1) = 1.00565$ (4.7324 against 4.706), and they add up to 13.073 instead of 13. The proportions are unaffected. The correction in the `corr1` line undoes this factor. The code was run with scikit-learn 1.6.1, whose documentation describes `explained_variance_` with this $n - 1$ denominator. The numbers on this page, apart from those credited to [[introduction-to-unsupervised-learning|Introduction to Unsupervised Learning]] (0.932 and 0.371) and [[factor-analysis|Factor Analysis]] (0.212, 0.042 and the 301 children), are computed by `tools/experiments/data-science/principal-component-analysis.py` in the site's repository, which asserts them (its review-pass block for the worked problems and its page-check block for the rest).

## References

- Aeberhard, S., and Forina, M. (1992). Wine [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5PC7J
- Gabriel, K. R. (1971). The biplot graphic display of matrices with application to principal component analysis. *Biometrika*, 58(3), 453–467. https://doi.org/10.1093/biomet/58.3.453 Cited from Jolliffe and Cadima (2016, §2c(ii)).
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Corrected 12th printing (13 January 2017).
- Hotelling, H. (1933). Analysis of a complex of statistical variables into principal components. *Journal of Educational Psychology*, 24(6), 417–441, and 24(7), 498–520. https://doi.org/10.1037/h0071325 Cited from Jolliffe and Cadima (2016, §1).
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer. Corrected printing (21 June 2023).
- Jolliffe, I. T., and Cadima, J. (2016). Principal component analysis: A review and recent developments. *Philosophical Transactions of the Royal Society A*, 374(2065), 20150202. https://doi.org/10.1098/rsta.2015.0202 PubMed Central version (PMC4792409).
- Pearson, K. (1901). On lines and planes of closest fit to systems of points in space. *The London, Edinburgh, and Dublin Philosophical Magazine and Journal of Science*, 2(11), 559–572. https://doi.org/10.1080/14786440109462720 Cited from Jolliffe and Cadima (2016, §1 and §2a).
- scikit-learn developers (2025). sklearn.decomposition.PCA. *scikit-learn 1.6.1 documentation*. Consulted as the docstring and source code (`sklearn/decomposition/_pca.py`) of the installed 1.6.1 release, 26 December 2026.
