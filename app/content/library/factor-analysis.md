---
title: Factor Analysis
summary: Explaining the correlations among many measurements by a few unobserved factors, on nine mental ability tests taken by 301 children in 1939. Spearman's one-factor model solved by hand from three correlations; the general model and the correlation matrix it implies; communality and uniqueness; maximum likelihood fits with one to four factors and their residual correlations; why the loadings can be rotated and what varimax does; why estimated factor scores shrink; and how factor analysis differs from principal component analysis. Worked problems derive the conditions the maximum likelihood fit satisfies, including a uniqueness at zero, test the number of factors by likelihood ratio, and derive the covariance of the estimated scores.
tags: data science, unsupervised learning, factor analysis, latent variables, dimension reduction, varimax, psychometrics
parent: unsupervised-learning
---

Factor analysis models each of several standardized measurements as a weighted sum of a few uncorrelated unobserved factors plus a part of its own, so that the factors account for every correlation and each variance splits into a shared communality and a uniqueness. Fitted by maximum likelihood to nine mental ability tests taken by 301 children (Holzinger and Swineford, 1939), three factors reproduce all 36 correlations to within 0.042 (root mean square 0.019) and, after varimax rotation, group the tests as verbal, speed and spatial. A likelihood ratio test still rejects three factors at the 5% level ($p = 0.033$) and not four, whose best fit leaves one test no uniqueness. Three principal components of the same correlations give a mean communality of 0.691 against the factors' 0.539. Limits: the loadings are fixed only up to rotation, and the names are an interpretation; estimated factor scores shrink (standard deviations 0.81 to 0.94); one dataset, pooled over two schools whose structures were not compared.

In 1939 Holzinger and Swineford published the scores of 301 seventh- and eighth-grade children, from two schools, on a battery of mental ability tests. Nine of those tests have become a standard example in factor analysis: three spatial tests (visual perception, cubes and lozenges), three verbal tests (paragraph comprehension, sentence completion and word meaning) and three speeded tests (addition, counting dots, and telling straight from curved capital letters). Their correlations fall into blocks. The three verbal tests correlate between 0.70 and 0.73 with each other, but at most 0.23 with any of the speeded tests.

A natural explanation is that the tests draw on a few underlying abilities, one verbal, one of speed and one spatial, and that two tests are correlated to the extent that they draw on the same ones. None of these abilities is measured directly. **Factor analysis** turns that explanation into a statistical model: each measured variable is a weighted sum of a small number of unobserved **factors**, shared by all the variables, plus a part unique to itself. The factors account for the correlations; the unique parts account for everything else. The model matters because it separates two things that a plain summary of the scores mixes together: what the tests share, and what each test measures alone, its error included.

This page assumes correlation matrices and the [[multivariate-normal-distribution|multivariate normal distribution]], and uses [[maximum-likelihood-estimation|maximum likelihood estimation]] for the fit. It is the site's home of the factor model, communalities and uniquenesses, maximum likelihood factor analysis, varimax rotation and estimated factor scores. Factor analysis is a latent variable model, one of the families described in [[introduction-to-unsupervised-learning|Introduction to Unsupervised Learning]], and its closest relative is [[principal-component-analysis|Principal Component Analysis]] (PCA), the home of principal components and of the rules for how many to keep. The page follows Hastie, Tibshirani and Friedman (2009, §14.7.1).

## Nine tests and their correlations

The nine tests' correlations show, before any model is fitted, the structure that factor analysis will be asked to explain. The scores come from the Rdatasets copy of `HS.data` in the R package sem, which Rdatasets' documentation describes as taken from version 4.6.0 of the MBESS package. It has all 301 children, 156 from the Pasteur school and 145 from the Grant-White school, and the nine tests are its columns `visual`, `cubes`, `flags`, `paragrap`, `sentence`, `wordm`, `addition`, `counting` and `straight`. The test names on this page follow the documentation of the lavaan software's `HolzingerSwineford1939`, which describes the same 301 children and calls the third test "lozenges" where this copy's column is `flags` (lavaan documentation, n.d.).

{{figure: correlations.svg | Correlations among the nine tests for the 301 children, shaded by size. The lines mark off the spatial, verbal and speeded tests. The verbal block is the strongest; correlations between blocks are mostly below 0.25, with exceptions involving visual perception and the capitals test.}}

Within the blocks, the verbal tests correlate 0.70 to 0.73 with each other, the speeded tests 0.34 to 0.49 and the spatial tests 0.30 to 0.44. Of the 27 correlations between tests in different blocks, 22 are below 0.25, and the five that are not all involve visual perception or the capitals test, the two tests whose loadings later fall on two factors. The verbal tests correlate at most 0.23 with any speeded test. Every correlation but one (cubes with addition, −0.076) is positive.

The numbers here come from the raw scores, not from a published matrix. R's datasets package carries Harman's correlation matrix of 24 tests for 145 children (the Grant-White children, by their number; Harman, 1976, Table 7.4), which R's documentation describes as given to children "in a Chicago suburb by Holzinger and Swineford" (R Core Team, 2026c). It labels the third test "Flags". For the same children, the correlations computed from the raw scores differ from Harman's by more than 0.05 in two of the 36 entries of the nine tests, by 0.19 for cubes and flags, so the published matrix and this copy of the scores are not interchangeable.

## Spearman's single factor

Factor analysis began with one factor and a question about schoolchildren: whether children's accuracy at telling sensations apart corresponds to their standing in school. Charles Spearman (1904) gathered children's standing in school subjects (in one of his experimental series, classics, French, English and mathematics) and their accuracy at discriminating pitch, light and weight; at one of his two schools only the pitch results were usable (p. 269). In his summary of conclusions he wrote that "all branches of intellectual activity have in common one fundamental function (or group of functions), whereas the remaining or specific elements of the activity seem in every case to be wholly different from that in all the others" (p. 284). He called the common element general intelligence. The statistical claim inside that conclusion, one common factor plus specific parts unrelated to each other, is the one-factor model, and for three tests it can be solved by hand.

### The one-factor model

Standardize each test score to mean 0 and variance 1, and call the standardized score of test $j$ $x_j$. The one-factor model says

$$x_j = \lambda_j f + e_j,$$

where $f$ is the child's unobserved factor score, the same for every test, $\lambda_j$ is the **loading** of test $j$ on the factor, and $e_j$ is the part of the score specific to test $j$. The assumptions are what give the model content:

- $f$ has mean 0 and variance 1, which fixes its scale;
- each $e_j$ has mean 0 and variance $\psi_j$;
- the specific parts are uncorrelated with $f$ and with each other.

Two consequences follow from the rules for variances and covariances of sums. The variance of a test is

$$\operatorname{var}(x_j) = \lambda_j^2 \operatorname{var}(f) + \operatorname{var}(e_j) = \lambda_j^2 + \psi_j = 1,$$

and the covariance of two different tests, which is their correlation because both are standardized, is

$$\operatorname{corr}(x_j, x_k) = \operatorname{cov}(\lambda_j f + e_j,\ \lambda_k f + e_k) = \lambda_j \lambda_k,$$

since every term involving a specific part vanishes. In words: two tests correlate because both depend on $f$, and only for that reason. The share of a test's variance that comes from the factor, $\lambda_j^2$, is its **communality**, and the remainder, $\psi_j = 1 - \lambda_j^2$, is its **uniqueness**. The loading is also the correlation between the test and the factor, since $\operatorname{cov}(x_j, f) = \lambda_j$ and both have variance 1. The model reads like a regression of each test on predictors that are never observed; what lets it be fitted at all is that the predictors leave a trace in the correlations between tests.

### Three verbal tests by hand

The three verbal tests are enough to solve the one-factor model exactly. Their correlations are

$$r_{12} = 0.7332 \ (\text{paragraph, sentence}), \quad r_{13} = 0.7045 \ (\text{paragraph, word meaning}), \quad r_{23} = 0.7200 \ (\text{sentence, word meaning}).$$

The model says $r_{12} = \lambda_1 \lambda_2$, $r_{13} = \lambda_1 \lambda_3$ and $r_{23} = \lambda_2 \lambda_3$. Multiplying the first two and dividing by the third eliminates $\lambda_2$ and $\lambda_3$:

$$\lambda_1^2 = \frac{r_{12}\, r_{13}}{r_{23}} = \frac{0.7332 \times 0.7045}{0.7200} = 0.7174, \qquad \lambda_1 = 0.8470.$$

Eliminating the other pairs the same way, $\lambda_2^2 = r_{12} r_{23} / r_{13} = 0.7493$ and $\lambda_3^2 = r_{13} r_{23} / r_{12} = 0.6918$. The table gives the three loadings with their communalities and uniquenesses (correlations rounded to four decimals for display; the script carries full precision).

| Test | Loading $\lambda_j$ | Communality $\lambda_j^2$ | Uniqueness $\psi_j$ |
|---|---|---|---|
| paragraph comprehension | 0.8470 | 0.7174 | 0.2826 |
| sentence completion | 0.8656 | 0.7493 | 0.2507 |
| word meaning | 0.8317 | 0.6918 | 0.3082 |

About 70% of the variation in each verbal test is shared with the other two through the common factor, and about 30% is specific to the test, including its measurement error. A maximum likelihood fit of one factor to the three tests, of the kind described below, returns the same loadings and uniquenesses to four decimals. With three tests there are three correlations and three loadings, so the model fits them exactly and cannot be tested. With four or more tests the one-factor model makes predictions that can fail: for example, $r_{12} r_{34}$ must equal $r_{13} r_{24}$, since both are $\lambda_1 \lambda_2 \lambda_3 \lambda_4$. On all nine tests the one-factor model does fail, by residual correlations as large as 0.450 in the maximum likelihood fit below: one factor cannot produce the block pattern of the correlations, in which the verbal tests correlate strongly with each other and weakly with the speeded tests.

## The general model

The block pattern of the nine tests needs more than one factor, and the one-factor model extends directly to several.

### Several factors

With $m$ factors, each standardized variable is

$$x_j = \lambda_{j1} f_1 + \lambda_{j2} f_2 + \dots + \lambda_{jm} f_m + e_j,$$

or, for all $p$ variables at once, $x = \Lambda f + e$, where $\Lambda$ is the $p \times m$ **loading matrix**, $f$ the vector of $m$ factors and $e$ the vector of specific parts (Hastie et al., 2009, §14.7.1, eq. 14.80). The assumptions extend those of the one-factor model: the factors have mean 0 and variance 1 and are uncorrelated with each other, so $\operatorname{Cov}(f) = I$; the specific parts are uncorrelated with the factors and with each other, so $\operatorname{Cov}(e) = \Psi$, a diagonal matrix of uniquenesses. The covariance matrix of $x$ then follows in one line,

$$\Sigma = \operatorname{Cov}(\Lambda f + e) = \Lambda \operatorname{Cov}(f) \Lambda^{\mathsf{T}} + \operatorname{Cov}(e) = \Lambda \Lambda^{\mathsf{T}} + \Psi$$

(Hastie et al., 2009, eq. 14.81). The off-diagonal entries, the correlations, come entirely from $\Lambda \Lambda^{\mathsf{T}}$: $\operatorname{corr}(x_j, x_k) = \sum_{l} \lambda_{jl} \lambda_{kl}$. The diagonal splits each variable's variance into its **communality**, $h_j^2 = \sum_l \lambda_{jl}^2$, and its uniqueness $\psi_j$, with $h_j^2 + \psi_j = 1$ for standardized variables. Hastie et al. (2009, p. 559) describe the factors as "common sources of variation" that account for the correlation structure, while the specific parts "pick up the remaining unaccounted variation".

The model is economical. A correlation matrix of $p$ variables has $p(p-1)/2$ correlations, 36 for nine tests. A model with $m$ factors explains them with $pm$ loadings, of which $m(m-1)/2$ can be fixed freely (the section on rotation shows why), and $p$ uniquenesses. Counting all $p(p+1)/2 = 45$ distinct entries of the correlation matrix against the free parameters, a three-factor model for nine tests has $27 + 9 - 3 = 33$ parameters and $45 - 33 = 12$ degrees of freedom left over: 12 independent constraints the data could violate. A one-factor model has 18 parameters and 27 constraints.

### Fitting by maximum likelihood

The factor model is fitted by choosing $\Lambda$ and $\Psi$ so that the implied matrix $\Lambda\Lambda^{\mathsf{T}} + \Psi$ is as close as possible to the observed correlations, in the sense of the normal likelihood. If the factors and specific parts are normally distributed, the variables are multivariate normal with covariance $\Sigma = \Lambda\Lambda^{\mathsf{T}} + \Psi$, and the model can be fitted by maximum likelihood (Hastie et al., 2009, §14.7.1). Maximizing the likelihood is equivalent to minimizing the discrepancy

$$F(\Lambda, \Psi) = \log \lvert \Sigma \rvert + \operatorname{tr}\!\left(R\, \Sigma^{-1}\right) - \log \lvert R \rvert - p$$

between the model's $\Sigma$ and the sample correlation matrix $R$.

**Why minimizing $F$ is maximum likelihood, and why $F \ge 0$.** For $n$ independent standardized observations, whose sample covariance matrix (with divisor $n$) is $R$, the normal log-likelihood is $-\tfrac{n}{2}\left[\log \lvert \Sigma \rvert + \operatorname{tr}(R\, \Sigma^{-1}) + p \log 2\pi\right]$, so maximizing it means minimizing $\log \lvert \Sigma \rvert + \operatorname{tr}(R\, \Sigma^{-1})$, and $F$ only subtracts the constant $\log \lvert R \rvert + p$. That constant is chosen so that $F$ is zero when $\Sigma = R$ and positive otherwise. The argument needs $R$ nonsingular, as it is whenever $n > p$ and no variable is an exact linear combination of the others (otherwise $\log \lvert R \rvert$ is undefined); for the nine tests the smallest eigenvalue of $R$ is 0.238. To see that $F$ is nonnegative, let $\mu_1, \dots, \mu_p$ be the eigenvalues of $\Sigma^{-1} R$, which are positive because the matrix is similar to the positive definite $\Sigma^{-1/2} R\, \Sigma^{-1/2}$. Then $\operatorname{tr}(R\, \Sigma^{-1}) = \sum_i \mu_i$ and $\log \lvert \Sigma \rvert - \log \lvert R \rvert = -\sum_i \log \mu_i$, so
$$F = \sum_{i=1}^{p} (\mu_i - \log \mu_i - 1),$$
and each term is at least 0, with equality only at $\mu_i = 1$, since $\log \mu \le \mu - 1$. All $\mu_i$ equal 1 exactly when $\Sigma = R$: the symmetric matrix $\Sigma^{-1/2} R\, \Sigma^{-1/2}$ is diagonalizable, so if all its eigenvalues are 1 it is the identity, and then $R = \Sigma$.

Only $R$ enters $F$, so the fit depends on the data only through their correlations. There is no closed form; software iterates. scikit-learn 1.6.1, which produced the numbers on this page, alternates two steps (its source, read 26 December 2026): a singular value decomposition of the data, each variable divided by the square root of its current uniqueness, which gives the loadings, and an update of each uniqueness to the variance the loadings leave over. Hastie et al. (2009, p. 560) note that the singular value decomposition "plays a key role" in the estimation. Older methods, such as principal axis factoring, fit $\Lambda\Lambda^{\mathsf{T}}$ to $R$ with estimated communalities on its diagonal by least squares; this page does not compare them with maximum likelihood.

### How many factors the nine tests need

The table gives the maximum likelihood fits of one to four factors to the nine tests: the minimized discrepancy, the degrees of freedom $\tfrac12[(p-m)^2-(p+m)]$ (the 45 distinct entries of the correlation matrix minus the free parameters), and the largest and root mean square (RMS) residual correlations.

| Factors $m$ | Discrepancy $F$ | Degrees of freedom | Largest residual correlation | RMS residual correlation |
|---|---|---|---|---|
| 1 | 1.036 | 27 | 0.450 | 0.160 |
| 2 | 0.433 | 19 | 0.216 | 0.085 |
| 3 | 0.076 | 12 | 0.042 | 0.019 |
| 4 | 0.017 | 6 | 0.023 | 0.010 |

A **residual correlation** is the difference between an observed correlation and the one the model implies, $r_{jk} - \sum_l \lambda_{jl}\lambda_{kl}$; the RMS is taken over the 36 pairs. With two factors, three residuals exceed 0.2 in size: addition and counting dots are 0.216 more correlated than the model allows, cubes and lozenges 0.203 more, and cubes and addition 0.203 less. Those pairs belong to the speed and spatial blocks, which two factors cannot both represent. With three factors no residual exceeds 0.042, and a fourth factor lowers the RMS only from 0.019 to 0.010. The eigenvalues of $R$ point the same way: 3.217, 1.637 and 1.366, then a drop to 0.699 and below, so three exceed 1, the threshold of the eigenvalue-above-1 rule discussed in [[principal-component-analysis|Principal Component Analysis]].

Under normality the likelihood also supports a formal test of whether $m$ factors suffice, and on these data it disagrees with the residuals. Problem 2 under Worked problems carries out the test: it rejects three factors at the 5% level ($p = 0.033$), although no residual correlation of the three-factor model exceeds 0.042. A test with 301 children can detect discrepancies of a few hundredths, which is why the residuals are reported beside it: the test says whether the discrepancies exceed sampling error, the residuals say how large they are.

## Rotation

The maximum likelihood fit fixes the implied correlations but not the loadings that produce them, and that freedom is both the method's tool for interpretation and the main reason for doubting it.

### Why the loadings are not unique

The three-factor solution for the nine tests, as the fitting algorithm returns it, is in the first columns of the table below. Every test loads on the first factor, between 0.23 and 0.84, and the other two factors mix positive and negative loadings in no obvious pattern. Nothing is wrong. The fit determines $\Lambda\Lambda^{\mathsf{T}}$, not $\Lambda$ itself. If $T$ is any orthogonal $m \times m$ matrix, so that $T T^{\mathsf{T}} = I$, then

$$(\Lambda T)(\Lambda T)^{\mathsf{T}} = \Lambda T T^{\mathsf{T}} \Lambda^{\mathsf{T}} = \Lambda \Lambda^{\mathsf{T}},$$

so the loadings $\Lambda T$ fit the data exactly as well as $\Lambda$, and correspond to factors $T^{\mathsf{T}} f$ that are still uncorrelated with variance 1 (Hastie et al., 2009, eq. 14.79 and p. 560). Geometrically, the factors are a set of perpendicular axes that can be turned freely in the space they span. This freedom is why $m(m-1)/2$ of the loadings could be fixed when counting parameters: an orthogonal $m \times m$ matrix has that many free angles. Hastie et al. (2009, p. 559) make the same point about principal components read as latent variables: without the specific parts, any orthogonal rotation of the components gives another decomposition of the data, "and it is therefore impossible to identify any particular latent variables as unique underlying sources". Adding the specific parts does not remove that problem; it remains for rotations among the $m$ factors.

The freedom is used to make the loadings easier to read. The ideal, known as **simple structure**, is that each variable loads strongly on one factor and near zero on the others, so that each factor is identified by a distinct group of variables.

### Varimax

**Varimax**, defined by Kaiser (1958), turns the factors toward simple structure by maximizing the variance of the squared loadings within each factor, summed over the factors. In the raw form computed by the site's script and by scikit-learn 1.6.1, the criterion is

$$V(\Lambda T) = \sum_{l=1}^{m} \left[ \frac{1}{p} \sum_{j=1}^{p} \lambda_{jl}^4 - \left( \frac{1}{p} \sum_{j=1}^{p} \lambda_{jl}^2 \right)^{2} \right], \quad \text{where the } \lambda_{jl} \text{ are the entries of } \Lambda T.$$

The variance of the squared loadings in a column is large when they are a mix of values near zero and large values, and small when they are all middling, so maximizing it pushes each factor toward a few large loadings and many small ones. Kaiser's "normal" varimax (Kaiser normalization, the default of R's `varimax`, R Core Team, 2026b) first divides each row of $\Lambda$ by $h_j$, so that variables with low communality count equally, and multiplies back afterwards. The raw form is used here, and on these data the two agree to within 0.054 in every loading.

The table gives the three-factor loadings of the nine tests before and after varimax, with each test's communality and uniqueness, which rotation does not change. Factors are ordered by their sums of squared loadings, and each factor's largest loading is made positive.

| Test | Unrotated $F_1$ | $F_2$ | $F_3$ | Varimax: verbal | speed | spatial | Communality | Uniqueness |
|---|---|---|---|---|---|---|---|---|
| visual perception | 0.488 | 0.313 | 0.389 | 0.320 | 0.130 | 0.607 | 0.487 | 0.513 |
| cubes | 0.244 | 0.173 | 0.402 | 0.135 | −0.041 | 0.481 | 0.251 | 0.749 |
| lozenges | 0.272 | 0.407 | 0.466 | 0.080 | 0.113 | 0.662 | 0.457 | 0.543 |
| paragraph | 0.835 | −0.152 | −0.032 | 0.838 | 0.078 | 0.113 | 0.721 | 0.279 |
| sentence | 0.839 | −0.209 | −0.097 | 0.867 | 0.071 | 0.032 | 0.757 | 0.243 |
| word meaning | 0.823 | −0.129 | 0.016 | 0.815 | 0.066 | 0.162 | 0.695 | 0.305 |
| addition | 0.231 | 0.484 | −0.460 | 0.104 | 0.696 | −0.063 | 0.499 | 0.501 |
| counting dots | 0.270 | 0.621 | −0.267 | 0.077 | 0.703 | 0.175 | 0.530 | 0.470 |
| capitals | 0.376 | 0.561 | 0.023 | 0.169 | 0.511 | 0.408 | 0.456 | 0.544 |

{{figure: loadings.svg | Absolute loadings of the nine tests on three factors: as fitted (left), after varimax rotation (middle), and, for comparison, the correlations of the tests with the first three principal components after the same rotation (right). Rotation turns the unrotated pattern, in which every test loads on the first factor, into three groups. PCA finds the same groups with larger numbers, because it counts each test's unique variance as explained.}}

After rotation the structure in the correlation matrix is plain. The verbal tests load between 0.815 and 0.867 on the first factor and below 0.17 elsewhere; addition and counting dots load 0.70 on the second; the spatial tests load 0.48 to 0.66 on the third. The capitals test, which asks children to sort letters quickly by shape, loads on both speed (0.511) and spatial (0.408), and visual perception has a modest verbal loading as well (0.320). Whether these two cross-loadings would hold up in other samples of children was not measured here. The varimax criterion rose from 0.104 to 0.169.

Rotation changed no communality, no uniqueness and no implied correlation: it moves the axes, not the fit. The communality of paragraph comprehension is $0.838^2 + 0.078^2 + 0.113^2 = 0.721$ after rotation, the same as $0.835^2 + 0.152^2 + 0.032^2$ before. The uniquenesses are informative in their own right. Cubes has a uniqueness of 0.749: three quarters of its variation is not shared with the other tests, either because the test measures something specific or because it measures it unreliably, and the model cannot tell which.

### The names are an interpretation

The three factors come out of the fit as unnamed columns; "verbal", "speed" and "spatial" are names given afterwards because of which tests load on each, and they are only as good as the tests behind them. Rotation adds a second layer of choice, since a different criterion would give different loadings that fit equally well. Hastie et al. (2009, p. 560) note that this freedom to search for interpretable rotations leaves "a certain subjectivity in the use of factor analysis", which "has left many analysts skeptical of factor analysis, and may account for its lack of popularity in contemporary statistics". On these data the safeguard is that the structure was visible in the raw correlations before any model was fitted, and matches the three-factor grouping often proposed for these tests (Rosseel, 2012, §4).

Varimax keeps the factors uncorrelated. **Oblique** rotations, such as promax, allow correlated factors, which may be more plausible for abilities: every correlation between tests in different blocks but one is positive, which uncorrelated factors can reproduce only through cross-loadings. This page did not fit an oblique rotation, so it does not estimate how strongly the three abilities are correlated. A further step is **confirmatory** factor analysis, in which the analyst states in advance which loadings are zero and tests that restricted model, instead of letting every test load on every factor. The nine-test subset used here is, as the lavaan documentation records, the one Jöreskog (1969) analyzed with the 145 children of the Grant-White school. Rosseel (2012, §4) uses it as the first example for lavaan, calling it a "classic" dataset of the structural equation modeling literature, with a confirmatory model of "three correlated latent variables", visual, textual and speed, each measured by three of the tests: the grouping that varimax recovers here without being told it. How much the confirmatory model's zero loadings cost in fit, against the exploratory statistic of 22.40 on 12 degrees of freedom, was not computed here.

## Factor scores

A child's factor scores are never observed, and unlike principal component scores they cannot be computed exactly from the test scores, because each test score mixes the factors with an unknown specific part; they can only be estimated. scikit-learn's `transform` returns the expected factor values given the test scores under the fitted normal model. Two consequences show in the estimates for the 301 children on the three rotated factors. Their standard deviations are 0.937, 0.835 and 0.812 for the verbal, speed and spatial factors, not 1, because an estimate shrinks toward zero when the tests measure a factor imperfectly; the verbal factor, whose tests have the highest communalities, shrinks least. And although the factors are uncorrelated in the model, the estimated scores correlate slightly, between 0.034 and 0.101. Problem 3 under Worked problems derives both effects: each standard deviation equals the correlation of the estimate with the factor it estimates, and the correlations are those the fitted model predicts. Factor scores are useful summaries, but they carry measurement error, and analyses that use them as if they were the factors inherit it.

## Factor analysis and principal component analysis

PCA and factor analysis both summarize many correlated variables by a few new ones, and both produce a table of loadings; they differ in what they try to explain. PCA is a transformation of the data. Its components are weighted sums of the observed variables, chosen to capture as much of their **total** variance as possible, and it has no notion of variance that is specific to one variable. Factor analysis is a model of the data. It tries to explain only the **shared** variance, the correlations, and sets each variable's specific variance aside in $\Psi$.

The two are closer than this contrast suggests, and the difference between them is exactly the specific parts. Hastie et al. (2009, pp. 558–560) read principal components as a latent variable model with no specific parts, and note that if the factor model's uniquenesses are all assumed equal, the leading components of the singular value decomposition identify the space the loadings span; scikit-learn 1.6.1's documentation of `FactorAnalysis` says the same restriction, noise equal in every variable, would give PCA. Allowing each variable its own uniqueness is what makes the fit iterative, and what makes factor analysis a model of correlations: Hastie et al. (2009, p. 560) write that, because of the separate disturbances, factor analysis models "the correlation structure of the $X_j$ rather than the covariance structure". Their Exercise 14.14 shows the consequence: rescaling the variables rescales the factor loadings and leaves the model otherwise unchanged. The principal components of a covariance matrix, by contrast, change with the units.

The difference shows on the nine tests' correlation matrix. The correlations between the tests and the first three principal components, rotated by varimax for comparability, give the same three groups (the right panel of the loadings figure), but with larger numbers. The table compares the communalities each implies.

| Test | Communality, 3 principal components | Communality, 3 factors |
|---|---|---|
| visual perception | 0.587 | 0.487 |
| cubes | 0.545 | 0.251 |
| lozenges | 0.630 | 0.457 |
| paragraph | 0.815 | 0.721 |
| sentence | 0.825 | 0.757 |
| word meaning | 0.793 | 0.695 |
| addition | 0.722 | 0.499 |
| counting dots | 0.692 | 0.530 |
| capitals | 0.611 | 0.456 |
| mean | 0.691 | 0.539 |

PCA credits each component with part of every test's own variance. Cubes, which shares little with the other tests, has a PCA communality more than twice its factor-analysis communality. In return, the components reproduce the correlations between tests less well: three components leave residual correlations as large as 0.212 (RMS 0.083), against 0.042 (RMS 0.019) for three factors. The components are the better summary of the scores themselves; the factors are the better account of why the tests correlate.

So the choice depends on the question. To compress data, draw a map or prepare inputs for another method, PCA is simpler, has a unique solution up to sign, and needs no distributional assumptions. To explain correlations by underlying traits, with each measurement allowed its own error, factor analysis states that model, though it then requires choices of the number of factors and of a rotation. Some programs offer a "principal component method" of factor extraction, which takes the factor loadings from the eigenvectors of $R$ scaled by the square roots of the eigenvalues. Their communalities are the PCA column of the table above, so the method inherits PCA's inflated communalities and it is not the same as fitting the factor model.

## Before running a factor analysis

Four checks follow from the model and from what the nine tests show.

- **Look at the correlation matrix first.** Factor analysis can only find structure that the correlations contain. If the variables are nearly uncorrelated there is nothing for common factors to explain; if one block of variables dominates, the method will find it. On the nine tests the blocks were visible before any fit.
- **Remember that the fit sees only the correlations.** The estimates rest on $R$, so they are as precise as the correlations are. How much the loadings of the nine tests would move under resampling of the children was not measured here.
- **The model is linear.** Each variable is a weighted sum of the factors. Items such as five-point survey responses are ordinal, not continuous, and a linear model with normal parts describes them only approximately.
- **Expect to make judgments.** The number of factors, the rotation and the names are choices, and different defensible choices give different solutions. Pooling groups is a choice too: the 156 Pasteur and 145 Grant-White children were fitted together here, which assumes they share the loadings, and that assumption was not tested. Reporting the residual correlations and the uniquenesses beside the rotated loadings lets a reader judge the choices.

## Terms used on this page

- **Factor**: an unobserved variable shared by several measured variables; here with mean 0 and variance 1, uncorrelated with the other factors.
- **Loading** $\lambda_{jl}$: the weight of factor $l$ in variable $j$; for standardized variables and uncorrelated factors, also their correlation. The **loading matrix** $\Lambda$ holds them all.
- **Specific part** $e_j$: the part of variable $j$ not explained by the factors, its measurement error included.
- **Communality** $h_j^2$: the share of a standardized variable's variance explained by the factors, $\sum_l \lambda_{jl}^2$.
- **Uniqueness** $\psi_j$: the variance of the specific part, $1 - h_j^2$ for a standardized variable.
- **Discrepancy** $F$: the function of $\Lambda$ and $\Psi$ whose minimum is the maximum likelihood fit; zero only when the model reproduces $R$ exactly.
- **Residual correlation**: an observed correlation minus the one the fitted model implies.
- **Simple structure**: loadings in which each variable loads strongly on one factor and near zero on the others.
- **Varimax**: the orthogonal rotation that maximizes the summed variance of the squared loadings; raw, or **normal** (with Kaiser normalization) when each row is first divided by $h_j$.
- **Oblique rotation**: a rotation that allows the factors to be correlated.
- **Confirmatory factor analysis**: a factor model with loadings fixed at zero in advance, fitted and tested as stated.
- **Factor score**: an estimate of a person's factor values from their observed scores; here the conditional mean under the normal model.
- **Heywood case**: a fit in which a uniqueness reaches zero, so that the factors claim all of a variable's variance.
- **Bartlett's multiplier**: the factor $n - 1 - (2p + 5)/6 - 2m/3$ that replaces $n$ in the likelihood ratio statistic.

## Worked problems

The three problems extend the maximum likelihood fit of the nine tests: the conditions its solution satisfies, the formal test of the number of factors that the article sets beside the residuals, and the behavior of the estimated factor scores. The script's review-pass block prints the numbers in them and asserts them.

**Problem 1 (what the maximum likelihood solution satisfies).** Derive the conditions that the minimum of $F$ satisfies, and show that at that minimum $\operatorname{tr}(R\, \Sigma^{-1}) = p$, so that $F$ reduces to $\log \lvert \Sigma \rvert - \log \lvert R \rvert$.

*Approach.* Differentiate $F$ with respect to $\Lambda$ and $\Psi$ and set the derivatives to zero, allowing for the constraint $\psi_j \ge 0$; then split $\operatorname{tr}\bigl((\Sigma - R)\Sigma^{-1}\bigr)$ into a part along $\Lambda\Lambda^{\mathsf{T}}$ and a part along $\Psi$, each of which a condition sets to zero.

*The derivative.* For a small change $d\Sigma$, $d \log \lvert \Sigma \rvert = \operatorname{tr}(\Sigma^{-1} d\Sigma)$ and $d\,\Sigma^{-1} = -\Sigma^{-1} (d\Sigma) \Sigma^{-1}$, so
$$dF = \operatorname{tr}(\Sigma^{-1} d\Sigma) - \operatorname{tr}(R\, \Sigma^{-1} d\Sigma\, \Sigma^{-1}) = \operatorname{tr}(G\, d\Sigma), \qquad G = \Sigma^{-1} (\Sigma - R)\, \Sigma^{-1},$$
using the cyclic property of the trace. $G$ is symmetric. With $\Sigma = \Lambda\Lambda^{\mathsf{T}} + \Psi$, a change $d\Lambda$ gives $d\Sigma = d\Lambda\, \Lambda^{\mathsf{T}} + \Lambda\, d\Lambda^{\mathsf{T}}$ and $dF = 2 \operatorname{tr}(\Lambda^{\mathsf{T}} G\, d\Lambda)$, so $\partial F / \partial \Lambda = 2 G \Lambda$. A change in the uniqueness $\psi_j$ alone gives $\partial F / \partial \psi_j = G_{jj}$. At a minimum, $\Lambda$ is unconstrained, so its derivative vanishes. Each $\psi_j$ is constrained to $\psi_j \ge 0$: if $\psi_j > 0$ its derivative vanishes, and if $\psi_j = 0$ lies on the boundary the derivative can only be nonnegative, $G_{jj} \ge 0$, since $F$ must not decrease as $\psi_j$ moves into the allowed region. In both cases $G_{jj}\psi_j = 0$. So at every minimum, interior or on the boundary,
$$G \Lambda = 0, \qquad G_{jj}\, \psi_j = 0 \text{ for every } j \quad (G_{jj} = 0 \text{ whenever } \psi_j > 0).$$

*The trace.* Since $\Sigma\, \Sigma^{-1} = I$,
$$\operatorname{tr}(R\, \Sigma^{-1}) - p = -\operatorname{tr}\bigl((\Sigma - R)\Sigma^{-1}\bigr) = -\operatorname{tr}\bigl(\Sigma^{-1}(\Sigma - R)\Sigma^{-1}\Sigma\bigr) = -\operatorname{tr}(G \Sigma) = -\operatorname{tr}(G \Lambda \Lambda^{\mathsf{T}}) - \operatorname{tr}(G \Psi).$$
The first term is zero because $G\Lambda = 0$. The second is $\sum_j G_{jj} \psi_j$, because $\Psi$ is diagonal, and it is zero because every product $G_{jj}\psi_j$ is. So $\operatorname{tr}(R\, \Sigma^{-1}) = p$ at every maximum likelihood solution, including one with a uniqueness on the boundary, and the trace and $-p$ cancel in $F$, leaving the log of a ratio of determinants.

*Check.* For one, two and three factors, scikit-learn's fit to the nine tests has $\lvert G\Lambda \rvert$ below $10^{-12}$ and $\lvert G_{jj} \rvert$ below $2 \times 10^{-7}$ in every entry, $\operatorname{tr}(R\, \Sigma^{-1}) = 9.000000$, and $F$ equal to the log-determinant ratio. The four-factor fit is different. scikit-learn's iteration stops with the uniqueness of addition at 0.014 and the conditions not yet satisfied (its largest $\lvert G_{jj} \rvert$ is 0.007, and $F$ is 0.0174). Minimizing $F$ directly with every $\psi_j \ge 0$, from 20 seeded starts, finds the maximum on the boundary. There the uniqueness of addition is exactly 0, with $G_{jj} = 0.0064 > 0$ as the boundary condition allows; every other uniqueness is above 0.19; every $\lvert G_{jj}\psi_j \rvert$ is below $10^{-8}$; $F$ is 0.017327; and $\operatorname{tr}(R\, \Sigma^{-1}) = 9.000000$, as the proof says it must be. A uniqueness driven to zero is known as a **Heywood case**: the four factors claim all of the variance of addition and leave nothing for that test's own error, a sign that the model has more factors than the data support. R's `factanal` keeps every uniqueness at or above its default lower bound of 0.005 during the optimization (stats 4.6.0 source), so it cannot reach this boundary; scikit-learn 1.6.1 floors the uniquenesses at $10^{-12}$.

**Problem 2 (testing the number of factors).** Test whether $m$ factors suffice for the nine tests, for $m = 1$ to 4, and compare the verdict with the residual correlations.

*Approach.* The likelihood ratio statistic compares the fitted factor model with the unrestricted model, in which $\Sigma$ may be any covariance matrix and the maximum is at $\Sigma = R$. The difference in $-2 \log$-likelihood is $n F$. Under the hypothesis that $m$ factors suffice, it is approximately chi-squared, with degrees of freedom equal to the difference in the number of free parameters, $p(p+1)/2 - [pm + p - m(m-1)/2] = \tfrac12[(p - m)^2 - (p + m)]$, the count of the section on the general model. [[likelihood-ratio-wald-and-score-tests|Likelihood Ratio, Wald and Score Tests]] proves the large-sample chi-squared result for one parameter and states Wilks's theorem for several, which is the case here. The theorem's regularity conditions are not checked on this page, and they are in doubt where a uniqueness lies on its boundary, as for four factors. The usual form replaces $n$ by Bartlett's multiplier $n - 1 - (2p + 5)/6 - 2m/3$, which brings the distribution closer to the chi-squared in moderate samples. This is the statistic R's `factanal` computes (source of stats 4.6.0, read 23 November 2026 and again 26 December 2026), whose documentation cites Lawley and Maxwell (1971) among its references.

*Solution.* With $n = 301$ and $p = 9$, and the four-factor $F$ taken from the boundary maximum of Problem 1:

| Factors $m$ | Multiplier | Statistic | Degrees of freedom | p-value |
|---|---|---|---|---|
| 1 | 295.50 | 306.17 | 27 | $4 \times 10^{-49}$ |
| 2 | 294.83 | 127.72 | 19 | $4 \times 10^{-18}$ |
| 3 | 294.17 | 22.40 | 12 | 0.033 |
| 4 | 293.50 | 5.09 | 6 | 0.53 |

One and two factors are rejected decisively. Three factors are rejected at the 5% level as well: 22.40 exceeds the 95th percentile of the chi-squared distribution with 12 degrees of freedom, 21.03. Four factors are not rejected. Yet the three-factor model leaves no residual correlation above 0.042, and the fourth factor reduces the RMS residual only from 0.019 to 0.010 while producing the Heywood case of Problem 1, which makes its own statistic less reliable. The test answers whether the discrepancies are larger than sampling error, not whether they matter; with 301 children it detects residuals of a few hundredths. The four tests are read in order, $m = 1, 2, 3, 4$, each at the 5% level, stopping at the first that is not rejected, and this sequence needs no adjustment for multiple testing. The argument is the site's own. The hypotheses are nested: let $m_0$ be the smallest number of factors that suffices; then any larger number suffices too, and every hypothesis with fewer factors is false. The procedure reaches a true hypothesis with more than $m_0$ factors only after rejecting the one for $m_0$ itself, so it rejects some true hypothesis only if it rejects that one, which under the chi-squared approximation happens with probability at most 5%. (A correction that treats the four tests as unrelated claims, such as Holm's, would give the three-factor rejection an adjusted p-value of 0.067; it ignores the nesting.)

**Problem 3 (why the factor scores shrink and correlate).** scikit-learn's estimate of a child's factors is their conditional mean given the test scores. Derive its covariance, and explain the standard deviations 0.937, 0.835 and 0.812 and the correlations between 0.034 and 0.101 for the rotated three-factor solution of the nine tests.

*The estimate.* Under the normal model, $x$ and $f$ are jointly normal with $\operatorname{Cov}(x) = \Sigma$ and $\operatorname{Cov}(f, x) = \Lambda^{\mathsf{T}}$, so the conditional mean is $\hat{f} = \Lambda^{\mathsf{T}} \Sigma^{-1} x$ ([[multivariate-normal-distribution|The Multivariate Normal Distribution]] proves the conditional-distribution formula, its Theorem 6). scikit-learn writes it as $(I + \Lambda^{\mathsf{T}}\Psi^{-1}\Lambda)^{-1}\Lambda^{\mathsf{T}}\Psi^{-1} x$, the same matrix by the Woodbury identity; the script confirms the two agree to $10^{-15}$.

*Its covariance.* Under the model, $\operatorname{Cov}(\hat{f}) = \Lambda^{\mathsf{T}}\Sigma^{-1}\Sigma\,\Sigma^{-1}\Lambda = \Lambda^{\mathsf{T}}\Sigma^{-1}\Lambda$. In the sample the covariance of the scores is $\Lambda^{\mathsf{T}}\Sigma^{-1} R\, \Sigma^{-1}\Lambda$, and by the condition $G\Lambda = 0$ of Problem 1, $\Sigma^{-1}(\Sigma - R)\Sigma^{-1}\Lambda = 0$, that is, $R\, \Sigma^{-1}\Lambda = \Lambda$. So the two agree exactly at the maximum likelihood solution, and the sample standard deviations and correlations are the model's own predictions. For the rotated three-factor solution the diagonal of $\Lambda^{\mathsf{T}}\Sigma^{-1}\Lambda$ is 0.878, 0.697 and 0.659, whose square roots are 0.937, 0.835 and 0.812, and the off-diagonal entries give correlations of 0.034, 0.067 and 0.101.

*Why they shrink.* $\operatorname{Cov}(\hat{f}_l, f_l) = [\Lambda^{\mathsf{T}}\Sigma^{-1}\operatorname{Cov}(x, f)]_{ll} = [\Lambda^{\mathsf{T}}\Sigma^{-1}\Lambda]_{ll} = \operatorname{var}(\hat{f}_l)$. Since $f_l$ has variance 1, the correlation between the estimate and the factor is $\operatorname{var}(\hat{f}_l)/\operatorname{sd}(\hat{f}_l) = \operatorname{sd}(\hat{f}_l)$. The standard deviation of each estimated score is therefore exactly its correlation with the factor it estimates: 0.937 for the verbal factor, 0.835 for speed and 0.812 for the spatial factor. A conditional mean is a regression prediction, and a prediction varies less than the quantity predicted unless the prediction is perfect. The verbal factor, measured by three tests with communalities near 0.72, is estimated best.

*Why they correlate.* $\Lambda^{\mathsf{T}}\Sigma^{-1}\Lambda$ is not diagonal in general, even when $\Lambda$ is rotated so that the factors themselves are uncorrelated. Each test's specific part enters the estimates of every factor the test loads on. A plausible account of the largest correlation, 0.101, between the speed and spatial estimates, is that capitals loads on both (0.511 and 0.408) and feeds the same error into both estimates; this account is our interpretation, not tested here. A calculation is consistent with it: setting capitals' spatial loading to zero, with everything else unchanged, and recomputing $\Lambda^{\mathsf{T}}\Sigma^{-1}\Lambda$ lowers the speed-spatial correlation to 0.051, and setting its speed loading to zero lowers it to 0.055. The modified model no longer fits the data as well, so the calculation shows how much the cross-loading contributes in the formula, not that it is the only cause.

## A model of shared variance, fixed only up to rotation

Factor analysis separates what measurements share from what each measures alone, and most of what the nine tests show follows from that separation. On the nine tests, three factors account for the correlations to within 0.042, leaving each test a uniqueness of its own, from 0.243 for sentence completion to 0.749 for cubes. Because of the uniquenesses, the method models the correlations rather than the total variance: three principal components fitted to the same matrix claim larger communalities (mean 0.691 against 0.539) and reproduce the correlations less well. Because of the uniquenesses, too, the factors cannot be read off the scores: the estimated scores shrink, with standard deviations of 0.81 to 0.94 equal to their correlations with the factors. What the fit does not fix is the orientation of the factors, so the loadings and the names "verbal", "speed" and "spatial" rest on a chosen rotation; on these data the rotated groups match the blocks visible in the raw correlations, which, with the grouping commonly proposed for these tests, is the support the page offers for them; and the likelihood ratio test rejects three factors at the 5% level ($p = 0.033$) for residuals no larger than 0.042.

[[principal-component-analysis|Principal Component Analysis]] develops the unique, assumption-free summary of total variance that this page compared factor analysis with, and its rules for how many components to keep. [[multivariate-normal-distribution|The Multivariate Normal Distribution]] proves the conditional distributions behind the factor scores, and [[svd-in-statistics|The Singular Value Decomposition in Statistics]] proves the decomposition that scikit-learn's fit repeats at each step and that principal components rest on. [[latent-semantic-indexing|Latent Semantic Indexing]] applies a truncated singular value decomposition to the words of documents, a latent-dimension model with no specific parts. Confirmatory factor analysis and structural equation models, which state which loadings are zero and test that restriction, take the subject further; Rosseel (2012) describes their fitting in lavaan on these same nine tests.

## In Python

scikit-learn fits the model by maximum likelihood with `FactorAnalysis`, which can also apply varimax.

```python
import numpy as np
from sklearn.decomposition import FactorAnalysis

# X: the 301 x 9 test scores, in the order of the tables above
Z = (X - X.mean(0)) / X.std(0)                 # covariance of Z is the correlation matrix
fa = FactorAnalysis(n_components=3, rotation='varimax').fit(Z)

L = fa.components_.T                           # 9 x 3 loadings (column order and signs may differ)
psi = fa.noise_variance_                       # uniquenesses
print(np.round((L ** 2).sum(1) + psi, 3))      # communality + uniqueness: 1 for every test, to rounding
implied = L @ L.T + np.diag(psi)               # the model's correlation matrix
print(np.abs(np.corrcoef(Z.T) - implied).max())   # about 0.042
scores = fa.transform(Z)                       # estimated factor scores
```

`components_` holds one factor per row, so it is transposed to put the tests in rows. The code was run with scikit-learn 1.6.1; the 1.9.1 documentation (checked 23 November 2026) describes `FactorAnalysis` the same way, as a maximum likelihood fit with optional varimax or quartimax rotation whose `transform` returns the expected factor values. In the 1.6.1 source (read 26 December 2026), the rotation is raw varimax, without Kaiser normalization, and the uniquenesses are floored at $10^{-12}$. The factors come out in no particular order and with arbitrary signs, so the script that produced this page's numbers, `tools/experiments/data-science/factor-analysis.py`, sorts them by their sums of squared loadings and makes each factor's largest loading positive. It also checks the scikit-learn fit against a direct numerical minimization of the discrepancy $F$ and reproduces the varimax rotation independently. The scores are standardized with the population standard deviation (divisor $n$), so their covariance matrix is exactly the correlation matrix. The data are loaded by `tools/experiments/data-science/dsdata.py` from the Rdatasets copy described in the section on the nine tests; lavaan's `HolzingerSwineford1939`, whose variables x1 to x9 are these nine tests, gives correlations that agree with these to the third decimal.

## References

- Harman, H. H. (1976). *Modern Factor Analysis* (3rd ed.). University of Chicago Press. Cited from R Core Team (2026c).
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Authors' PDF, 12th printing; page numbers follow it.
- Holzinger, K. J., and Swineford, F. (1939). *A Study in Factor Analysis: The Stability of a Bi-Factor Solution* (Supplementary Educational Monographs, No. 48). University of Chicago. Cited from lavaan documentation (n.d.) and Rosseel (2012).
- Jöreskog, K. G. (1969). A general approach to confirmatory maximum likelihood factor analysis. *Psychometrika*, 34(2), 183–202. https://doi.org/10.1007/BF02289343 Cited from lavaan documentation (n.d.).
- Kaiser, H. F. (1958). The varimax criterion for analytic rotation in factor analysis. *Psychometrika*, 23(3), 187–200. https://doi.org/10.1007/BF02289233 Abstract only.
- Lawley, D. N., and Maxwell, A. E. (1971). *Factor Analysis as a Statistical Method* (2nd ed.). Butterworths. Cited from R Core Team (2026a).
- lavaan documentation (n.d.). HolzingerSwineford1939: Holzinger and Swineford dataset (9 variables). https://rdrr.io/cran/lavaan/man/HolzingerSwineford1939.html Accessed 26 December 2026.
- R Core Team (2026a). factanal: Factor analysis. R package stats, version 4.6.0, documentation and source (`src/library/stats/R/factanal.R`), accessed 23 November 2026 and 26 December 2026. https://stat.ethz.ch/R-manual/R-devel/library/stats/html/factanal.html
- R Core Team (2026b). varimax: Rotation methods for factor analysis. R package stats, version 4.6.0, documentation (`src/library/stats/man/varimax.Rd`), accessed 26 December 2026. https://svn.r-project.org/R/tags/R-4-6-0/src/library/stats/man/varimax.Rd
- R Core Team (2026c). Harman74.cor: Harman example 7.4. R package datasets, version 4.6.0, documentation (`src/library/datasets/man/Harman74.cor.Rd`), accessed 26 December 2026. https://svn.r-project.org/R/tags/R-4-6-0/src/library/datasets/man/Harman74.cor.Rd
- Rosseel, Y. (2012). lavaan: An R package for structural equation modeling. *Journal of Statistical Software*, 48(2), 1–36. https://doi.org/10.18637/jss.v048.i02
- scikit-learn developers (2025). sklearn.decomposition.FactorAnalysis. *scikit-learn 1.6.1*, docstring and source code (`sklearn/decomposition/_factor_analysis.py`) of the installed release. https://github.com/scikit-learn/scikit-learn/blob/1.6.1/sklearn/decomposition/_factor_analysis.py Consulted 26 December 2026.
- Spearman, C. (1904). "General intelligence," objectively determined and measured. *The American Journal of Psychology*, 15(2), 201–292. https://doi.org/10.2307/1412107 Page numbers follow the Classics in the History of Psychology transcription (York University), which marks the original pagination.
