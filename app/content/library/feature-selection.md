---
title: Feature Selection
summary: Choosing which terms a text classifier should use. Why and how to select features, per class or shared; the two-by-two table of a term and a class; mutual information and the χ² statistic derived to formulas in four counts, with the bounds on mutual information proved, worked cell by cell for wheat and grain in Reuters-21578 and for the textbook's export and poultry; scores earned by absence (the term lt); frequency; the terms each measure picks for grain; selection curves for multinomial Naive Bayes on ten Reuters categories, with an experiment tracing mutual information's dip to negatively associated terms; selecting on training data only; five worked problems.
tags: information retrieval, text classification, feature selection, mutual information
parent: text-classification
---

Feature selection keeps per class the $k$ terms scoring highest by a measure of each term's two-by-two table of document counts with the class. Mutual information is proved zero only under independence and at most the class entropy (≤ 1 bit); χ² is derived in four counts. Both reward association in either direction; χ² favors rarer terms than mutual information. For *grain* both rank *wheat* first (0.124 bits; χ² 3,677.9). With multinomial Naive Bayes on the ten largest Reuters-21578 categories, no set chosen by mutual information, χ² or frequency beat all 18,135 terms (micro-F1 0.835, macro-F1 0.721). Mutual information fell to 0.680 micro-F1 at 50 features, traced to terms whose absence marks the class; positively associated terms alone scored 0.820 (macro-F1 0.759). Limits: one collection; sizes chosen on test stories.

The grain classifier of [[naive-bayes|Naive Bayes Classification]] reads every one of the 18,135 distinct terms in the 7,769 Reuters-21578 training stories, and most of them tell it little about grain. *Wheat* occurs in 243 of those stories, and 227 of them are about grain. *From* occurs in 210 of the 433 grain stories, but also in 2,782 of the other 7,336; chance alone would put it in 166.8 grain stories. A classifier given only terms like *wheat* would be smaller and cheaper to train. Whether it would also be more accurate is a question the Reuters experiments below answer, and the answer depends on how the terms are chosen.

**Feature selection** keeps a subset of the terms that occur in the training set and uses only that subset as features, discarding the rest before the classifier is trained (Manning, Raghavan and Schütze, 2008, §13.5, p. 271). It is a step of training: the standard measures score each term by its association with the class labels. It matters for two reasons. A smaller vocabulary makes training and classification cheaper, and removing terms whose apparent association with a class is an accident of the training set can make the classifier more accurate on new documents.

This page assumes the multinomial model of [[naive-bayes|Naive Bayes Classification]], the Bernoulli model of [[bernoulli-naive-bayes|The Bernoulli Model and Why Naive Bayes Works]], and entropy as [[entropy|Entropy]] defines it. It is the home of the two-by-two table of a term and a class, of mutual information and the χ² statistic as selection scores in their counting forms, and of the feature selection experiments on Reuters-21578. It follows Manning, Raghavan and Schütze (2008, §13.5, pp. 271–279), with Yang and Pedersen (1997) and Forman (2003) for comparisons across measures. The Reuters numbers are computed by `tools/experiments/reuters/fs_worked.py` (the cell-by-cell tables and the worked problems) and `tools/experiments/reuters/reuters_more.py` (rankings, selection curves and accuracy), on the ModApte split of Reuters-21578 as distributed with NLTK 3.10.4. The text processing is the one [[naive-bayes|Naive Bayes Classification]] describes: lowercased alphabetic tokens of two or more letters, a short stop list, and NLTK's implementation of the original Porter stemmer. The figures are made by `tools/figures/feature-selection.py`.

## Why select features: efficiency and noise features

Manning, Raghavan and Schütze (2008, §13.5, pp. 271–272) give feature selection two purposes. The first is efficiency: a smaller effective vocabulary makes training and applying a classifier cheaper, which they note matters most for classifiers that, unlike Naive Bayes, are expensive to train. The second is accuracy: selection "often increases classification accuracy by eliminating noise features" (p. 271).

A **noise feature** is a term that, when added to the document representation, increases the classification error on new data (p. 271). The authors' example is a rare term with no real connection to a class whose few training occurrences happen to fall in that class. A learner may then assign test documents that contain the term to the class, generalizing from an accident of the training set, which is overfitting. The authors describe selection as replacing a complex classifier, which uses every feature, with a simpler one, and they connect the advantage of simpler models when training data are limited to the bias-variance trade-off (p. 272), which [[vector-space-classification|Vector Space Classification]] takes up. Of the two Naive Bayes models they single out the Bernoulli model as "particularly sensitive to noise features" (p. 272), a claim the Reuters experiments below measure.

## Selecting the top k terms for each class

The basic algorithm treats each class separately (Manning, Raghavan and Schütze, 2008, Figure 13.6, p. 271). For a class $c$:

1. Extract the vocabulary of the training documents.
2. For each term $t$ in it, compute a utility score $A(t, c)$ from the training documents.
3. Keep the $k$ terms with the largest scores and discard the rest.

The three scores this page studies are mutual information, the χ² statistic and frequency (p. 272), and each is computed from the same four counts for the term and the class, set out in the next section. A multilabel collection such as Reuters, where a story can belong to several categories, is classified by one binary classifier per category, and each classifier gets its own $k$ terms. Every experiment on this page is run that way. The source gives no default for $k$; the experiments below try ten values from 10 to 10,000 features per category, and the scripts break ties in a score alphabetically.

### One feature set for many classifiers

A system with many classifiers may want one feature set shared by all of them, so that each document is represented once. Manning, Raghavan and Schütze (2008, §13.5.4, p. 278) describe three ways to build it:

- compute one statistic per term over all the classes at once, for example χ² for the table with one row per class and two columns, term present and term absent, and keep the $k$ terms with the highest values;
- compute the two-class score of the term for each class and combine the scores into one figure of merit, for example their average, and keep the $k$ terms with the highest figures; Yang and Pedersen (1997, §§2.3–2.4) combined per-class mutual information and χ² in two ways, an average weighted by the class priors and the maximum over the classes;
- select the top $k/n$ terms for each of the $n$ classifiers and pool the $n$ lists into one set.

The authors add that accuracy often decreases when $n$ classifiers share $k$ features, compared with $n$ separate sets of $k$, and that the efficiency of a common document representation may be worth the loss (p. 278). In the site's reasoning, a one-of classifier that compares the classes' scores for one document, as multinomial Naive Bayes does, needs a shared set: each class's score is a sum over the document's terms, and two sums over different vocabularies are not comparable.

## The two-by-two table of a term and a class

Every selection score on this page starts from one table per term and class. For a term $t$ and a class $c$, every training document falls into one of four cells, according to whether it contains the term and whether it belongs to the class:

| | In class $c$ | Not in class $c$ | Total |
|---|---|---|---|
| Contains $t$ | $N_{11}$ | $N_{10}$ | $N_{1.}$ |
| Lacks $t$ | $N_{01}$ | $N_{00}$ | $N_{0.}$ |
| Total | $N_{.1}$ | $N_{.0}$ | $N$ |

The first subscript records the term and the second the class. $N_{1.} = N_{11} + N_{10}$ is the number of documents containing the term, $N_{.1} = N_{11} + N_{01}$ the number in the class, $N_{0.} = N_{01} + N_{00}$ the number lacking the term, and $N_{.0} = N_{10} + N_{00}$ the number outside the class. The counts are of documents, not of tokens: a story that mentions a term five times counts once. For the term *wheat* and the Reuters category *grain*, counted over the 7,769 training stories:

| | In *grain* | Not in *grain* | Total |
|---|---|---|---|
| Contains *wheat* | 227 | 16 | 243 |
| Lacks *wheat* | 206 | 7,320 | 7,526 |
| Total | 433 | 7,336 | 7,769 |

*Wheat* appears in 243 stories, 227 of them about grain. A term that told nothing about the class would be spread across the columns in proportion to the column totals. Since 433/7,769 = 5.6 percent of stories are about grain, about 5.6 percent of the stories containing such a term would be, or 13.5 of 243. Each score below measures, in its own way, how far an observed table departs from that.

## Mutual information

Mutual information turns the departure of a term's table from independence into a single number, using information theory. It measures how much knowing whether a term occurs in a document reduces uncertainty about whether the document belongs to the class. Let $U$ be a random variable that is 1 if the document contains term $t$ and 0 otherwise, and $C$ one that is 1 if the document is in class $c$ and 0 otherwise. The **mutual information** (MI) of the two is

$$I(U; C) = \sum_{e_t \in \{1, 0\}} \sum_{e_c \in \{1, 0\}} P(U = e_t, C = e_c) \log_2 \frac{P(U = e_t, C = e_c)}{P(U = e_t)\, P(C = e_c)},$$

in bits (Manning, Raghavan and Schütze, 2008, §13.5.1, Equation 13.16, p. 272). The ratio inside the logarithm compares how often a cell occurs with how often it would occur if term and class were independent, and the sum weights each cell's logarithm by the cell's probability. The measure is zero when the term's occurrence is independent of the class, and it is never negative; both facts are proved below.

### From the definition to four counts

The definition is in probabilities, and the training set supplies counts. Each probability is estimated by its relative frequency, which is its maximum likelihood estimate: the joint probability of a cell by the cell's count over $N$, and each marginal probability by the row or column total over $N$. For the cell with term value $e_t$ and class value $e_c$,

$$P(U = e_t, C = e_c) = \frac{N_{e_t e_c}}{N}, \qquad P(U = e_t) = \frac{N_{e_t .}}{N}, \qquad P(C = e_c) = \frac{N_{. e_c}}{N},$$

so the ratio inside the logarithm is

$$\frac{P(U = e_t, C = e_c)}{P(U = e_t)\,P(C = e_c)} = \frac{N_{e_t e_c}/N}{(N_{e_t .}/N)(N_{. e_c}/N)} = \frac{N\,N_{e_t e_c}}{N_{e_t .}\,N_{. e_c}}.$$

The two factors of $1/N$ in the denominator leave one factor of $N$ in the numerator. Each cell is paired with its own row total and column total: $N_{11}$ with $N_{1.}$ and $N_{.1}$, $N_{01}$ with $N_{0.}$ and $N_{.1}$, $N_{10}$ with $N_{1.}$ and $N_{.0}$, and $N_{00}$ with $N_{0.}$ and $N_{.0}$. Writing out the four terms of the definition gives the computing formula

$$I = \frac{N_{11}}{N} \log_2 \frac{N N_{11}}{N_{1.} N_{.1}} + \frac{N_{01}}{N} \log_2 \frac{N N_{01}}{N_{0.} N_{.1}} + \frac{N_{10}}{N} \log_2 \frac{N N_{10}}{N_{1.} N_{.0}} + \frac{N_{00}}{N} \log_2 \frac{N N_{00}}{N_{0.} N_{.0}}.$$

This is Manning, Raghavan and Schütze's Equation 13.17 (p. 272), the definition with relative frequencies in place of probabilities. In terms of the four cell counts alone, $N_{1.} = N_{11} + N_{10}$, $N_{0.} = N_{01} + N_{00}$, $N_{.1} = N_{11} + N_{01}$, $N_{.0} = N_{10} + N_{00}$ and $N$ is the sum of all four.

A cell with a count of zero contributes zero, since $x \log x \to 0$ as $x \to 0$. The other three cells still contribute, so an implementation must skip only the empty cell, not the whole term.

### Bounds: zero only under independence, at most the class entropy

Two bounds give the measure a scale. Write $p_{ij}$ for the four joint probabilities, $p_{i.}$ for the two probabilities of the term variable and $p_{.j}$ for the two of the class variable, so that $I = \sum_{i,j} p_{ij} \log_2 \frac{p_{ij}}{p_{i.}\,p_{.j}}$, summed over the cells with $p_{ij} > 0$.

**Mutual information is never negative, and it is zero only under independence.** The proof uses the inequality $\ln x \le x - 1$ for $x > 0$, with equality only at $x = 1$, the same inequality [[naive-bayes|Naive Bayes Classification]] uses to show that relative frequencies maximize the likelihood. Applying it to $x = p_{i.}\,p_{.j}/p_{ij}$ in each cell,

$$-I = \sum_{i,j} p_{ij} \log_2 \frac{p_{i.}\,p_{.j}}{p_{ij}} \le \frac{1}{\ln 2} \sum_{i,j} p_{ij} \Big( \frac{p_{i.}\,p_{.j}}{p_{ij}} - 1 \Big) = \frac{1}{\ln 2} \Big( \sum_{i,j:\, p_{ij} > 0} p_{i.}\,p_{.j} - 1 \Big) \le 0.$$

The last step holds because the products $p_{i.}\,p_{.j}$ over all four cells sum to $(p_{1.} + p_{0.})(p_{.1} + p_{.0}) = 1$. So $I \ge 0$. Equality in the first step requires $p_{ij} = p_{i.}\,p_{.j}$ in every cell with $p_{ij} > 0$. Equality in the second requires the products over those cells to sum to 1, so $p_{i.}\,p_{.j} = 0$ in any cell with $p_{ij} = 0$. Together they say $p_{ij} = p_{i.}\,p_{.j}$ in every cell, which is independence. Conversely, under independence every ratio inside the logarithm is 1 and $I = 0$. Individual cells can contribute negative amounts, as the *wheat* table below shows, but the total cannot be negative.

**Mutual information is at most the entropy of the class.** The [[entropy|entropy]] of the class variable is $H(C) = -\sum_j p_{.j} \log_2 p_{.j}$, the uncertainty in bits about whether a document is in the class before anything is known about it. Split the logarithm, $\log_2 \frac{p_{ij}}{p_{i.}\,p_{.j}} = \log_2 \frac{p_{ij}}{p_{i.}} - \log_2 p_{.j}$, and sum the second part over $i$ first:

$$I = \sum_{i,j} p_{ij} \log_2 \frac{p_{ij}}{p_{i.}} - \sum_{j} p_{.j} \log_2 p_{.j} = H(C) + \sum_{i,j} p_{ij} \log_2 \frac{p_{ij}}{p_{i.}}.$$

Each ratio $p_{ij}/p_{i.}$ is a conditional probability, at most 1, so every term of the remaining sum is zero or negative and $I \le H(C)$. Equality requires every nonzero cell to have $p_{ij} = p_{i.}$, that is, each row of the table to have only one nonzero cell: knowing whether the term occurs then settles the class. The remaining sum is the negative of the uncertainty about the class that is left once the term is known, so mutual information is the reduction in uncertainty described above. By the symmetry of the definition, $I \le H(U)$ as well. ([[mutual-information|Mutual Information]] proves both bounds, and that the quantity is never negative, for variables with any finite number of values.) A two-valued variable has entropy at most 1 bit, by the same inequality $\ln x \le x - 1$:

$$H(C) - 1 = \sum_{j:\, p_{.j} > 0} p_{.j} \log_2 \frac{1}{2\,p_{.j}} \le \frac{1}{\ln 2} \sum_{j:\, p_{.j} > 0} p_{.j} \Big( \frac{1}{2\,p_{.j}} - 1 \Big) \le \frac{1}{\ln 2} \Big( \frac{2}{2} - 1 \Big) = 0,$$

with equality when $p_{.1} = p_{.0} = \tfrac{1}{2}$. So $I \le 1$ bit. Manning, Raghavan and Schütze (2008, §13.5.1, p. 273) state the two ends in words: the measure is zero when the term's distribution is the same in the class as in the whole collection, and it is largest when the term is a perfect indicator of the class. The proof adds that a perfect indicator of *not* being in the class reaches the same maximum.

For *grain*, 433 of the 7,769 training stories are in the class, so $H(C) = -\tfrac{433}{7769} \log_2 \tfrac{433}{7769} - \tfrac{7336}{7769} \log_2 \tfrac{7336}{7769} = 0.310$ bits. No term can score more than that for *grain*.

### *Wheat* and *grain* cell by cell

**Example (the cell that carries the score).** Of the four cells of the *wheat* table, the one that contributes most to the term's mutual information with *grain* is the cell of stories that contain *wheat* and are about grain. It holds 227 stories where independence predicts 13.5, nearly 17 times as many. The cell of *wheat* stories outside grain is far below its prediction too, but it holds only 16 stories, so its weight in the sum is small. Each cell contributes one term of the sum (computed by `fs_worked.py`; ratios to four decimals, contributions to five):

| Cell | $N_{e_t e_c}/N$ | Ratio $N N_{e_t e_c} / (N_{e_t .} N_{. e_c})$ | $\log_2$ of ratio | Contribution |
|---|---|---|---|---|
| contains, in grain | 227/7,769 = 0.0292 | 7,769 × 227 / (243 × 433) = 16.7609 | +4.0670 | +0.11883 |
| contains, not in grain | 16/7,769 = 0.0021 | 0.0697 | −3.8421 | −0.00791 |
| lacks, in grain | 206/7,769 = 0.0265 | 0.4911 | −1.0259 | −0.02720 |
| lacks, not in grain | 7,320/7,769 = 0.9422 | 1.0300 | +0.0427 | +0.04023 |
| Total | | | | 0.12395 bits |

The first cell dominates: stories containing *wheat* are 16.8 times as likely to be about grain as independence predicts. Two contributions are negative, because those cells occur less often than independence predicts. The total is positive, as the first bound requires. With 0.124 bits, *wheat* ranks first among all 18,135 terms for *grain*. That is 40 percent of the 0.310 bits a perfect predictor of *grain* would score.

### The textbook's example: *export* and *poultry*

The scale of mutual information depends on the class, and the textbook's own example shows how much. Manning, Raghavan and Schütze (2008, §13.5.1, Example 13.3, p. 273) take the class *poultry* and the term *export* in the Reuters-RCV1 collection:

| | In *poultry* | Not in *poultry* | Total |
|---|---|---|---|
| Contains *export* | $N_{11} = 49$ | $N_{10} = 27{,}652$ | 27,701 |
| Lacks *export* | $N_{01} = 141$ | $N_{00} = 774{,}106$ | 774,247 |
| Total | 190 | 801,758 | 801,948 |

Cell by cell, as for *wheat* (probabilities to seven decimals, contributions to eight, computed by `fs_worked.py`):

| Cell | $N_{e_t e_c}/N$ | Ratio $N N_{e_t e_c} / (N_{e_t .} N_{. e_c})$ | $\log_2$ of ratio | Contribution |
|---|---|---|---|---|
| contains, in poultry | 49/801,948 = 0.0000611 | 801,948 × 49 / (27,701 × 190) = 7.4661 | +2.9004 | +0.00017722 |
| contains, not in poultry | 0.0344810 | 0.9985 | −0.0022 | −0.00007629 |
| lacks, in poultry | 0.0001758 | 0.7687 | −0.3796 | −0.00006674 |
| lacks, not in poultry | 0.9652820 | 1.0001 | +0.0001 | +0.00007635 |
| Total | | | | 0.00011054 bits |

So $I \approx 0.0001105$ bits, the textbook's value (p. 273). Stories containing *export* are 7.5 times as likely to be about poultry as independence predicts, a strong association, yet the score is about a thousandth of *wheat*'s. The second bound explains why. Only 190 of the 801,948 documents are about poultry, so $H(C) = 0.00320$ bits, and no term can score more than that for *poultry*. *Export* reaches 3.5 percent of the bound. When features are selected class by class, only the order of the scores among the terms of one class matters, so the difference in scale between classes does no harm. When per-class scores are averaged into one figure of merit for a shared feature set, it does matter: by this page's reasoning, the classes with the larger bound can then dominate the average.

### A high score can come from absence: the term `lt`

**Example (a high score does not mean the term is common in the class).** A natural assumption is that a term with high mutual information occurs often in the class. It need not. Mutual information rewards any departure from independence, in either direction, and the fourth-ranked term for *grain* is evidence against the class:

| | In *grain* | Not in *grain* | Total |
|---|---|---|---|
| Contains `lt` | 2 | 4,316 | 4,318 |
| Lacks `lt` | 431 | 3,020 | 3,451 |

`lt` is not a word. It is what tokenization leaves of the HTML entity `&lt;`, which the Reuters files use for the opening angle bracket around company names and ticker symbols. It appears in more than half the training stories, and only 2 of them are about grain. Its mutual information of 0.06573 bits comes from the two cells that record negative association. Grain stories lack `lt` 2.24 times as often as independence predicts, which contributes +0.06458 bits, and other stories contain it slightly more often than predicted, which contributes +0.04559. The other two cells subtract 0.04443. The presence of `lt` is strong evidence against *grain*, and its absence is mild evidence for it, since almost every grain story lacks it.

The distinction matters for selection. Whether `lt`'s score is worth anything depends on whether the classifier reads the absence of a term, which the Bernoulli model does and the multinomial model does not; the accuracy experiment below measures the difference. The symmetry is not peculiar to mutual information: Forman (2003, notes to Table 1, p. 1293) observes that χ², information gain and his bi-normal separation are "naturally symmetric with respect to negatively correlated features."

### Information gain and pointwise mutual information

Mutual information in this sense, an expectation over all four cells, is what Yang and Pedersen (1997, §2.2) call **information gain**, as Manning, Raghavan and Schütze (2008, §13.7, p. 286) note: the entropy of the class minus its average entropy once the term's presence or absence is known. Yang and Pedersen define it over all the categories at once; for one class against the rest it is the quantity above, and Problem 3 proves the equality. The name "mutual information" is sometimes used instead for the *pointwise* quantity $\log \frac{P(t, c)}{P(t)\,P(c)}$, which looks at the one cell of documents that contain the term and are in the class (Manning, Raghavan and Schütze, 2008, §13.5.1, footnote 5, p. 272). Yang and Pedersen's "mutual information" is the pointwise one (§2.3).

The two behave differently. In Yang and Pedersen's experiments, with a nearest-neighbor classifier and a linear least-squares classifier on Reuters-22173, information gain and χ² were the most effective measures (§4.3, §6, Table 1) and pointwise mutual information performed poorly. They attribute its failure to "a bias favoring rare terms and a strong sensitivity to probability estimation errors" (§6), and they list as a difference between the two that information gain uses the absence of a term while their mutual information does not (§5, Table 1). Comparisons across papers must check which quantity is meant. This page connects their observation with the `lt` example: the use of absence, one of the two differences they list between information gain and their mutual information, is the property that the multinomial experiment below finds costly.

## The χ² statistic

The χ² statistic measures the same departure from independence with a statistical test instead of information theory. (The two are relatives: [[cross-entropy-and-kl-divergence|Cross-Entropy and Kullback–Leibler Divergence]] proves that a divergence between two distributions that are close is about half a chi-square statistic, and the fifth worked problem of [[mutual-information|Mutual Information]] compares the two scores for *wheat* and *from*.) The **χ² test** of independence asks whether the term's occurrence and the class's occurrence are independent ([[chi-square-test-of-independence|The Chi-Square Test of Independence]] gives its theory for tables of any size). It compares the observed count in each cell with the count expected if they were (Manning, Raghavan and Schütze, 2008, §13.5.2, Equation 13.18, p. 275):

$$X^2 = \sum_{e_t \in \{0, 1\}} \sum_{e_c \in \{0, 1\}} \frac{(N_{e_t e_c} - E_{e_t e_c})^2}{E_{e_t e_c}},$$

where the expected count $E_{e_t e_c}$ is $N$ times the product of the two marginal probabilities, which simplifies to the row total times the column total divided by $N$. For *wheat* and *grain* (computed by `fs_worked.py`):

| Cell | Observed | Expected | $(O - E)^2 / E$ |
|---|---|---|---|
| contains, in grain | 227 | 243 × 433 / 7,769 = 13.54 | 3,364.3 |
| contains, not in grain | 16 | 243 × 7,336 / 7,769 = 229.46 | 198.6 |
| lacks, in grain | 206 | 7,526 × 433 / 7,769 = 419.46 | 108.6 |
| lacks, not in grain | 7,320 | 7,526 × 7,336 / 7,769 = 7,106.54 | 6.4 |
| Total | | | $X^2 = 3{,}677.9$ |

As with mutual information, the cell for documents that contain the term and are in the class carries most of the weight. *Wheat* ranks first by χ² for *grain*, as it does by mutual information.

### The direct formula, derived

For a two-by-two table the four cells collapse to a direct formula (Manning, Raghavan and Schütze, 2008, §13.5.2, Equation 13.19, p. 276),

$$X^2 = \frac{N (N_{11} N_{00} - N_{10} N_{01})^2}{(N_{11} + N_{01})(N_{11} + N_{10})(N_{10} + N_{00})(N_{01} + N_{00})}.$$

The authors leave the equivalence of the two forms as an exercise (Exercise 13.14, p. 285), and the derivation below gives it. The observed and expected tables have the same row and column totals, so the four differences between them are one number with alternating signs. Factoring its square out of the sum leaves a sum of reciprocals that can be added up exactly.

**The formal version.** Write $D = N_{11} N_{00} - N_{10} N_{01}$. Assume all four totals $N_{1.}, N_{0.}, N_{.1}, N_{.0}$ are positive, so that every expected count is positive; otherwise $X^2$ is not defined.

*Step 1: the first difference.* Put $N_{11} - E_{11}$ over the denominator $N$ and expand, using $N = N_{11} + N_{10} + N_{01} + N_{00}$:

$$N_{11} - E_{11} = N_{11} - \frac{N_{1.}\,N_{.1}}{N} = \frac{N_{11}(N_{11} + N_{10} + N_{01} + N_{00}) - (N_{11} + N_{10})(N_{11} + N_{01})}{N}.$$

The numerator is $N_{11}^2 + N_{11}N_{10} + N_{11}N_{01} + N_{11}N_{00} - N_{11}^2 - N_{11}N_{01} - N_{10}N_{11} - N_{10}N_{01} = N_{11}N_{00} - N_{10}N_{01}$. So $N_{11} - E_{11} = D/N$.

*Step 2: the other three differences.* The expected counts in the first row sum to the row total: $E_{11} + E_{10} = N_{1.}(N_{.1} + N_{.0})/N = N_{1.}$, which is also $N_{11} + N_{10}$. Hence $N_{10} - E_{10} = -(N_{11} - E_{11}) = -D/N$. The first column gives $N_{01} - E_{01} = -(N_{11} - E_{11}) = -D/N$, from $E_{11} + E_{01} = N_{.1}(N_{1.} + N_{0.})/N = N_{.1} = N_{11} + N_{01}$. The second row then gives $N_{00} - E_{00} = -(N_{01} - E_{01}) = +D/N$, from $E_{01} + E_{00} = N_{0.} = N_{01} + N_{00}$. All four differences have the same magnitude $\lvert D \rvert / N$, so all four squared differences equal $D^2/N^2$. This is the general form of the equal magnitudes the textbook observes in its example (Exercise 13.15, p. 285).

*Step 3: the sum of reciprocals.* Each expected count is $E_{e_t e_c} = N_{e_t .} N_{. e_c}/N$, so

$$X^2 = \frac{D^2}{N^2} \sum_{e_t, e_c} \frac{1}{E_{e_t e_c}} = \frac{D^2}{N^2} \cdot N \Big( \frac{1}{N_{1.}} + \frac{1}{N_{0.}} \Big) \Big( \frac{1}{N_{.1}} + \frac{1}{N_{.0}} \Big) = \frac{D^2}{N} \cdot \frac{N}{N_{1.} N_{0.}} \cdot \frac{N}{N_{.1} N_{.0}} = \frac{N D^2}{N_{1.}\,N_{0.}\,N_{.1}\,N_{.0}},$$

using $1/N_{1.} + 1/N_{0.} = (N_{0.} + N_{1.})/(N_{1.}N_{0.}) = N/(N_{1.}N_{0.})$ and the same for the columns. Writing the four totals as sums of cells gives the formula above.

For *wheat*, $D = 227 \times 7{,}320 - 16 \times 206 = 1{,}658{,}344$ and $D/N = 213.46$. That is the common difference in the table: $227 - 13.54 = 213.46$ and $229.46 - 16 = 213.46$. The direct formula gives the same 3,677.9. Step 2 also shows why the table has one degree of freedom: with the totals fixed, one difference determines the other three. And $D$ is zero exactly when the table matches independence, and it is squared, so χ², like mutual information, rewards association in either direction.

### χ² for *export* and *poultry*

For the textbook's *export* and *poultry* (Manning, Raghavan and Schütze, 2008, Example 13.4, p. 276), cell by cell:

| Cell | Observed | Expected | $(O - E)^2 / E$ |
|---|---|---|---|
| contains, in poultry | 49 | 27,701 × 190 / 801,948 = 6.6 | 274.40 |
| contains, not in poultry | 27,652 | 27,701 × 801,758 / 801,948 = 27,694.4 | 0.07 |
| lacks, in poultry | 141 | 774,247 × 190 / 801,948 = 183.4 | 9.82 |
| lacks, not in poultry | 774,106 | 774,247 × 801,758 / 801,948 = 774,063.6 | 0.00 |
| Total | | | $X^2 = 284.3$ |

Every observed count differs from its expected count by $D/N = 42.44$, where 6.6 documents are expected to contain *export* and be about poultry and 49 are observed. The direct formula gives the same value, $X^2 \approx 284$, as the textbook reports. That is far above 10.83, the value that a χ² variable with one degree of freedom exceeds with probability 0.001 (Table 13.6, p. 277), so independence is rejected at the 0.001 level. *Export* is strongly associated with *poultry*, though its mutual information with the class, computed above, is tiny on an absolute scale.

### A test used as a ranking score

χ² is a statistical test used here as a ranking score, and the two uses ask different questions. Manning, Raghavan and Schütze (2008, §13.5.2, p. 277) note two statistical objections to the use: a test with one degree of freedom should carry the Yates continuity correction, and running one test per term means that many rejections will be wrong by chance. They judge that the objections matter little as long as χ² only ranks features and is not used to make statements about dependence. When the significance level is used, they matter: [[false-discovery-rate|The False Discovery Rate and the Benjamini–Hochberg Procedure]] tests every Reuters term against grain with a correction for the many tests, and [[q-values|q-Values and the Share of True Nulls]] shows that χ² p-values can be far too small in the extreme tail, where those corrections work, so both use Fisher's exact test. Yang and Pedersen (1997, §2.4) and Forman (2003, §2.1, p. 1292) make the related point that χ² is unreliable when some expected counts are very small, which is common for rare terms.

The ranking itself has a bias of its own. A test of significance measures how sure we can be that an association exists, not how much the term tells about most documents. A term that occurs in only a few documents, all of them in the class, is highly significant but is absent from almost every document of the class. So χ² selects more rare terms than mutual information does (Manning, Raghavan and Schütze, 2008, §13.5.5, p. 278). Problem 1 below shows the disagreement on four terms of a small Reuters category.

## Frequency

The simplest score keeps the terms that occur in the most documents of the class, the $N_{11}$ cell alone. It costs almost nothing to compute, and it removes rare terms, among them the typical noise feature, a rare term whose few occurrences fall in one class by accident. But it keeps common words that occur in every class, which have no power to distinguish one. Manning, Raghavan and Schütze (2008, §13.5.3, p. 277) give the days of the week in newswire as their example.

Frequency can be counted in two ways (same section). **Document frequency** in the class is the number of the class's documents that contain the term, which is $N_{11}$. **Collection frequency** in the class is the number of the term's tokens in the class's documents, the count $T_{ct}$ of [[naive-bayes|Naive Bayes Classification]]. The authors judge document frequency more appropriate for the Bernoulli model, whose parameters are estimated from document counts, and collection frequency for the multinomial model, whose parameters are estimated from token counts. The frequency curve in this page's experiment uses document frequency with the multinomial model; collection frequency was not tried.

*From* shows the weakness. It occurs in 210 of the 433 grain stories, but also in 2,782 others. The 210 is not far above the 166.8 grain stories expected by chance. Its mutual information is 0.00175 bits and its χ² 19.3, ranking 340th and 605th for *grain*, yet frequency puts it in its top ten. Frequency in the class measures presence, not discrimination.

The sources disagree about how much that costs. In the textbook's RCV1 experiment, frequency-based selection "performs a lot worse than MI and χ² and should not be used", though the authors add that when many thousands of features are selected it often does well (§13.5.3, pp. 277–278). Yang and Pedersen (1997, §4.3 and §6) found that thresholding on a term's document frequency in the whole training collection, a related measure that uses no class labels, did about as well as information gain and χ² until about 90 percent of the terms were removed. On Reuters-21578, frequency did better than either labeled score over most of the range, as the accuracy section below shows.

## What each measure selects for *grain*

In practice the three lists share their core and differ at the edges. For the Reuters category *grain*, the ten terms each measure chose from the training stories, after stemming (computed by `reuters_more.py`):

| Measure | Top ten terms |
|---|---|
| Mutual information | agricultur, corn, crop, depart, export, grain, lt, tonn, usda, wheat |
| χ² | agricultur, barlei, corn, crop, farmer, grain, maiz, tonn, usda, wheat |
| Frequency | agricultur, corn, export, from, grain, ha, mln, tonn, wheat, year |

χ² picks the most specific vocabulary, such as *barley*, *maize* and *farmer*. Frequency picks generic words that happen to be common in grain stories, such as *from*, *has* (stemmed to `ha`), *mln* and *year*. Mutual information's list includes `lt`, which it ranks fourth because the term's absence is informative. χ² gives `lt` a value of 564.3 and ranks it 13th, outside its top ten. The example is a reminder that feature selection inherits every artifact of [[tokenization|tokenization]].

The textbook's remark that χ² prefers rarer terms can be seen by plotting every term's score against the number of training stories that contain it:

{{figure: scores-by-df.svg | Notice that χ²'s colored top terms sit further left, among rarer terms. The panels show mutual information (left) and χ² (right) for every term and the category grain, against the number of training stories containing the term, both on log scales. The 50 top-scoring terms under each measure are colored. The median document frequency of the top 50 is 178.5 stories for mutual information (shown rounded as 178 in the figure) and 63 for χ². The isolated point at the far right is lt, which occurs in more than half the stories.}}

Under χ², the 50 selected terms for *grain* have a median document frequency of 63; under mutual information, 178.5. The two lists share 37 of their 50 terms. The preference is relative, not extreme: none of χ²'s top 100 terms for *grain* occurs in fewer than six training stories. That fits a finding of Yang and Pedersen (1997, §4.4, Figures 3 and 4): on their Reuters collection, a term's information gain and its χ² value (their category-averaged forms) were both strongly correlated with its document frequency, and they conclude that both measures, judged against the whole vocabulary, favor common terms over rare ones (§5, Table 1).

All three measures score each term alone. Manning, Raghavan and Schütze (2008, §13.5.5, p. 279) call them greedy: they may select a term that adds nothing to terms already selected, as *kong* adds little once *hong* is chosen, and the non-greedy alternatives are rarely used in text classification because of their computational cost. Forman (2003, §6, p. 1303) makes the same point: with ten duplicates of a predictive feature, each copy would be selected. [[mutual-information|Mutual Information]] measures the effect on Reuters with conditional mutual information, as the information *corn* adds about grain once *wheat* is known.

## The effect on accuracy on Reuters

The top-ten lists for *grain* look sensible, but with mutual information, χ² and frequency as they stand, none of them made a better multinomial classifier on Reuters than the full vocabulary did. Multinomial Naive Bayes with add-one smoothing was trained on the ten largest Reuters categories, one binary classifier per category, with the top $k$ features per category under each measure, and evaluated on the 3,019 standard test stories. Each run is deterministic, so there is no run-to-run variation to report. Results are given as micro-averaged F1, which pools the decisions of all ten classifiers before computing F1, so that the large categories dominate it, and macro-averaged F1, the mean of the ten per-category F1 values, which weights every category equally ([[classification-evaluation|Evaluating Classifiers]] defines both).

**Example (fifty features against all of them).** With 50 features per category chosen by mutual information, the multinomial classifier scores 0.680 micro-F1, far below its all-term 0.835. Manning, Raghavan and Schütze (2008, §13.5.1, pp. 274–275) report that on Reuters-RCV1 a few well-chosen features beat the full vocabulary, so the opposite might have been expected. The curves show the whole picture:

{{figure: selection-curves.svg | Notice the dip in the mutual information curve between 50 and 500 features. Micro- and macro-averaged F1 of multinomial Naive Bayes on the Reuters test stories against the number of features per category (log scale), for mutual information, χ², frequency, and mutual information restricted to positively associated terms. The dashed line is the classifier with all 18,135 terms. Mutual information and χ² both dip sharply between 50 and 500 features. Restricting mutual information to positive terms removes the dip, and at 50 features its macro-F1 of 0.759 is above the full vocabulary's 0.721.}}

The table gives six of the ten sizes the script tried:

| Features per category | MI micro / macro F1 | χ² micro / macro F1 | Frequency micro / macro F1 |
|---|---|---|---|
| 10 | 0.781 / 0.686 | 0.787 / 0.638 | 0.742 / 0.652 |
| 50 | 0.680 / 0.557 | 0.798 / 0.716 | 0.771 / 0.659 |
| 100 | 0.676 / 0.548 | 0.746 / 0.651 | 0.776 / 0.666 |
| 500 | 0.710 / 0.576 | 0.711 / 0.576 | 0.792 / 0.668 |
| 1,000 | 0.735 / 0.602 | 0.723 / 0.587 | 0.778 / 0.649 |
| 5,000 | 0.779 / 0.650 | 0.781 / 0.654 | 0.807 / 0.686 |
| All 18,135 | 0.835 / 0.721 | | |

With these three measures, no feature set beat using all the features, on either average. The curves are not even monotonic. Mutual information does worst at 100 features, where its micro-F1 is 0.676. χ² does best at small sizes, with its highest micro-F1 at 20 features and its highest macro-F1, 0.716, at 50, and then falls, to its lowest micro-F1 at 200 features and its lowest macro-F1 at 500. Frequency, the crudest measure, had the highest micro- and macro-F1 of the three at every size the script tried from 100 to 10,000 features.

The textbook reports a different result on a larger collection, under other conditions. On Reuters-RCV1, training on the first 100,000 documents and computing F1 on the next 100,000, averaged over five classes, mutual information selection with 10 to 100 features raised F1 by about 0.1 for the multinomial model, compared with all 132,776 features, and by more than 0.2 for the Bernoulli model (Manning, Raghavan and Schütze, 2008, §13.5.1, pp. 274–275, Figure 13.8). In that experiment χ² reached about the same peak as mutual information but later, at 300 features, which the authors suggest is "probably because the rare, but highly significant features it selects initially do not cover all documents in the class" (§13.5.5, p. 279). On Reuters-21578 χ² did best at 20 to 50 features, and mutual information had its highest macro-F1 at 10 (its highest micro-F1, 0.802, came only at 10,000); between 20 and 500 features mutual information dipped far below χ².

### Why mutual information falls with the multinomial model: an experiment

The textbook itself points at the cause. Manning, Raghavan and Schütze (2008, Exercise 13.12, p. 285) state that "the feature selection method in Equation (13.16) is most appropriate for the Bernoulli model" and ask why. On the evidence of the experiment below, the reason on Reuters is the one `lt` illustrates. Mutual information rewards negative association as well as positive, so it selects terms whose *absence* indicates the class. A multinomial classifier reads only the terms present in a document: a term the document lacks adds nothing to its score, as [[naive-bayes|Naive Bayes Classification]] shows. A negatively associated term in the feature set therefore contributes only when it is present, which is when it counts against the class, and it never contributes the evidence of absence that made it rank highly. In this page's explanation, such features waste much of a small budget. Among the top 50 terms by mutual information, 29 are negatively associated for *earn*, 15 for *acq*, and between 6 and 12 for each of the other eight categories. An independent observation points the same way: Forman (2003, §2.1, p. 1294) reports that in a study by Mladenic and Grobelnik (1999) the odds ratio gave the best F-measure for multinomial Naive Bayes, "which works primarily from positive features."

The explanation predicts that restricting mutual information to positively associated terms, those with $N_{11} N_{00} > N_{10} N_{01}$, should remove the dip. It does. The script implements the restriction by giving every other term a score below any positive term's, so the restricted list is the positively associated terms in order of mutual information, followed, once those run out, by the rest in alphabetical order. Every category has more than 2,000 positively associated terms, so the restriction holds up to 2,000 features; at 5,000 and 10,000 features most categories' lists are padded with other terms.

| Features per category | MI, positive terms only, micro / macro F1 | MI, all terms, micro / macro F1 |
|---|---|---|
| 10 | 0.744 / 0.635 | 0.781 / 0.686 |
| 50 | 0.820 / 0.759 | 0.680 / 0.557 |
| 100 | 0.822 / 0.747 | 0.676 / 0.548 |
| 500 | 0.798 / 0.707 | 0.710 / 0.576 |
| 1,000 | 0.788 / 0.695 | 0.735 / 0.602 |
| 5,000 (padded) | 0.799 / 0.705 | 0.779 / 0.650 |
| 10,000 (padded) | 0.834 / 0.724 | 0.802 / 0.681 |

At 50 features per category, the restricted measure scores 0.820 micro-F1 and 0.759 macro-F1, against 0.680 and 0.557 for unrestricted mutual information. Its macro-F1 is above the full vocabulary's 0.721, so on Reuters, once the measure suits the classifier, selection does improve the average over categories, as in the textbook's experiment. Micro-F1 stays below the full vocabulary's 0.835. The restricted measure beats unrestricted mutual information at every size from 20 to 10,000 features, and loses only at 10. The experiment supports the explanation for mutual information; χ² also rewards negative association, and whether its fall after 50 features has the same cause was not tested.

One caution applies to all of these comparisons. The numbers were read off the test set at ten values of $k$, so the best of them is an optimistic estimate of what a value of $k$ chosen in advance would give. The point is the shape of the curves, not the best value.

The [[bernoulli-naive-bayes|Bernoulli model]] reads absent terms as well as present ones, and with mutual information it behaves as the textbook leads one to expect. Its accuracy is highest with 10 to 20 features per category (0.800 micro-F1 and 0.713 macro-F1 at 10), and it falls to 0.648 and 0.396 with all 18,135 terms. Measured against each model's own full vocabulary, selection helped the Bernoulli model on Reuters far more than any measure helped the multinomial model, which is consistent with the sensitivity to noise features the textbook ascribes to it.

### What selection buys

The Reuters selection curves still show the main practical value of selection. With only 50 features per category, 0.3 percent of the vocabulary, χ² selection came within 0.006 of the full model's macro-F1 (0.716 against 0.721). It was 0.037 below it on micro-F1, and the result was sensitive to the exact number of features: at 100 features χ² fell to 0.746 micro-F1.

Larger comparisons in the literature report the same kind of result with other classifiers. Yang and Pedersen (1997, §4.3) found that information gain, document frequency and χ² could each remove 90 percent or more of the unique terms with either an improvement or no loss in 11-point average precision, for a nearest-neighbor classifier and a linear least-squares classifier on their split of Reuters-22173. With information gain the nearest-neighbor classifier's vocabulary fell from 16,039 terms to 321, a 98 percent reduction, and its average precision rose from 87.9 to 89.2 percent. Forman (2003) compared twelve measures on 229 two-class problems from Reuters, TREC, OHSUMED and other collections, with a linear support vector machine. His new measure, bi-normal separation (the difference between the inverse normal cumulative distribution function evaluated at the term's rates in the class and outside it; Table 1, p. 1293), "outperformed the others by a substantial margin in most situations", and the margin widened for classes much smaller than their complement (abstract, p. 1289). When only 20 to 50 features could be kept, information gain was his best choice (§4, p. 1298). In a brief pilot study he also found the traditional (not multinomial) Naive Bayes model "fairly sensitive to feature selection, having its performance peak at a much lower number of features selected" (§3, p. 1298).

Selection buys efficiency cheaply. Whether it also improves accuracy depends on the classifier, the collection and the measure, and on Reuters the Bernoulli model gained far more from it than the multinomial model did.

## Selecting features on training data only

Feature selection uses the class labels, so it is part of training, and it must see only training labels. Suppose features are selected using all the labeled data, and the data are then split for training and testing, or for cross-validation. The test labels have then influenced which features the classifier sees, and the test results overstate how the classifier will do on new data. Selection must be repeated inside each training split, using only that split's labels, and the number of features $k$, if it is tuned, must be tuned the same way ([[classification-evaluation|Evaluating Classifiers]] covers held-out testing and cross-validation). All the term counts on this page come from the 7,769 training stories only. The choice among the values of $k$ above was not made that way, which is why those comparisons carry the caution stated with them.

## Terms used on this page

- **Feature selection**: keeping a subset of the training vocabulary as the classifier's features and discarding the rest.
- **Noise feature**: a term whose inclusion increases the classification error on new documents.
- **Utility score** $A(t, c)$: the number by which a measure ranks term $t$ for class $c$.
- **Two-by-two table**: the counts $N_{11}, N_{10}, N_{01}, N_{00}$ of training documents by whether they contain the term and whether they are in the class.
- **Mutual information** (expected mutual information): the four-cell sum of this page, in bits; Yang and Pedersen's **information gain**.
- **Pointwise mutual information**: the logarithm of one cell's ratio of observed to expected probability.
- **χ² statistic**: $\sum (O - E)^2 / E$ over the four cells, a test of independence used as a score.
- **Document frequency** and **collection frequency** in a class: the number of the class's documents that contain the term, and the number of its tokens in them.
- **Positively** and **negatively associated** term: one with $N_{11} N_{00} > N_{10} N_{01}$, occurring in a larger share of the class's documents than of the others, and one with the reverse.
- **Micro-** and **macro-averaged F1**: F1 of the decisions pooled over all categories, and the mean of the per-category F1 values.

## Worked problems

Problems 1 to 4 are adapted from Manning, Raghavan and Schütze (2008), Exercises 13.5 (p. 279), 13.11, 13.13 and 13.16 (p. 285). Problem 1 is posed on new data, four terms of the Reuters-21578 category *coffee*, and Problems 2 to 4 carry the *grain* numbers of this page. Problem 5 is the site's own. (The textbook's own table for Exercise 13.5 has a row, *producers*, that sums to 99,795 rather than 100,000.) Exercises 13.14 and 13.15, the equivalence of the two χ² formulas and the equal magnitude of the four differences, are proved in the χ² section. `fs_worked.py` recomputes every number in the problems except the ranks in Problem 5, which come from `reuters_more.py`.

**Problem 1 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 13.5).** Of the 7,769 Reuters training stories, 111 are about *coffee*. Four stemmed terms have these counts with the class:

| Term | $N_{00}$ | $N_{01}$ | $N_{10}$ | $N_{11}$ |
|---|---|---|---|---|
| brazil | 7,536 | 65 | 122 | 46 |
| council | 7,512 | 89 | 146 | 22 |
| produc | 7,135 | 50 | 523 | 61 |
| dauster | 7,658 | 96 | 0 | 15 |

Select two of the four terms by (i) χ², (ii) mutual information, (iii) frequency.

*Approach.* Check the table first: every row sums to 7,769, and every row has $N_{01} + N_{11} = 111$ coffee stories. Then compute each score from the counting formulas of this page. For each term the expected count $E_{11} = N_{1.} N_{.1}/N$ shows how many coffee stories would contain it by chance.

| Term | $E_{11}$ | χ² | Mutual information (bits) | $N_{11}$ |
|---|---|---|---|---|
| brazil | 2.40 | 821.2 | 0.02023 | 46 |
| council | 2.40 | 165.9 | 0.00599 | 22 |
| produc | 8.34 | 364.5 | 0.01635 | 61 |
| dauster | 0.21 | 1,036.9 | 0.01203 | 15 |

For *brazil*, for example, $N_{1.} = 122 + 46 = 168$ and $N_{.1} = 111$, so $E_{11} = 168 \times 111/7{,}769 = 2.40$, and the direct formula gives

$$X^2 = \frac{7{,}769 \times (46 \times 7{,}536 - 122 \times 65)^2}{111 \times 168 \times 7{,}658 \times 7{,}601} = 821.2,$$

with $D = 46 \times 7{,}536 - 122 \times 65 = 338{,}726$.

*Result.* (i) By χ² the two terms are *dauster* and *brazil*. (ii) By mutual information they are *brazil* and *produc*. (iii) By document frequency in the class, $N_{11}$, they are *produc* and *brazil*. Because the counts come from the stories themselves, collection frequency can be counted too: the four stems occur 216 (*produc*), 158 (*brazil*), 41 (*dauster*) and 32 (*council*) times in the coffee stories, so it selects the same two.

*Why the measures disagree.* *Dauster* is a surname: the stories name Jorio Dauster as Brazil's coffee chief and president of the IBC. It occurs in only 15 training stories, all of them about coffee, where 0.21 would be expected, so the departure from independence is extremely significant and χ² ranks it first of the four. But it is present in only 15 of the 111 coffee stories, so knowing whether it occurs says little about the other 96, and mutual information ranks it third. This is χ²'s preference for rare terms in miniature.

**Problem 2 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 13.11).** Find the values of mutual information and of χ² when the term and the class are completely independent, and when they are completely dependent.

*Independent.* Every observed count equals its expected count, so every ratio inside a logarithm is 1 and $I = 0$, and every difference $N_{e_t e_c} - E_{e_t e_c}$ is zero, so $X^2 = 0$. Equivalently $D = N_{11}N_{00} - N_{10}N_{01} = 0$.

*Completely dependent.* Suppose the term occurs in exactly the documents of the class, so $N_{10} = N_{01} = 0$. Then knowing the term settles the class, and by the second bound $I = H(C)$, the entropy of the class. For χ², the totals are $N_{1.} = N_{.1} = N_{11}$ and $N_{0.} = N_{.0} = N_{00}$, so the direct formula gives

$$X^2 = \frac{N\,(N_{11} N_{00})^2}{N_{11} \cdot N_{11} \cdot N_{00} \cdot N_{00}} = N.$$

The other complete dependence, a term that occurs in exactly the documents outside the class ($N_{11} = N_{00} = 0$), gives the same two values, since both measures are unchanged when the two rows are exchanged. For *grain*, a term occurring in exactly the 433 grain stories would score $I = 0.310$ bits and $X^2 = 7{,}769$. *Wheat*, the best real term, reaches 0.124 bits and 3,677.9, which are 40 and 47 percent of those maxima.

**Problem 3 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 13.13).** Information gain is defined as the entropy of the class distribution in the whole training set, minus the weighted average of the entropies of the class distribution in the documents that contain the term and in those that do not, each weighted by its share of the documents. Show that information gain equals mutual information, and check it on *wheat*.

In the notation of the bounds above, the documents with term value $i$ are a share $p_{i.}$ of the training set, and within them the class distribution is $p_{ij}/p_{i.}$ for $j = 1, 0$. The entropy of that distribution is $-\sum_j \frac{p_{ij}}{p_{i.}} \log_2 \frac{p_{ij}}{p_{i.}}$, so the weighted average of the two entropies is

$$\sum_i p_{i.} \Big( -\sum_j \frac{p_{ij}}{p_{i.}} \log_2 \frac{p_{ij}}{p_{i.}} \Big) = -\sum_{i,j} p_{ij} \log_2 \frac{p_{ij}}{p_{i.}}.$$

Information gain is therefore $H(C) + \sum_{i,j} p_{ij} \log_2 \frac{p_{ij}}{p_{i.}}$, which is exactly the expression for $I$ obtained in the proof of the second bound. For *wheat*: $H(C) = 0.31027$ bits. Among the 243 stories containing *wheat*, 227 are about grain, an entropy of 0.35022 bits, and among the 7,526 without it, 206 are, an entropy of 0.18104 bits. The weighted average is $(243 \times 0.35022 + 7{,}526 \times 0.18104)/7{,}769 = 0.18633$, and $0.31027 - 0.18633 = 0.12394$ bits. With unrounded entropies the difference is 0.12395 bits, the mutual information of the *wheat* table. Learning that a story contains *wheat* raises the entropy of the class among those stories, from 0.31027 to 0.35022 bits, and only the average over both groups falls ([[entropy|Entropy]] discusses this case).

**Problem 4 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 13.16).** Mutual information and χ² do not distinguish terms that are positively associated with the class from terms that are negatively associated. Give a way to rule out the negative indicators.

Keep a term only if it occurs in a larger share of the class's documents than of the other documents, $N_{11}/N_{.1} > N_{10}/N_{.0}$, and rank the terms that pass by the measure as before. The condition has an equivalent form in the quantity $D$ of the χ² derivation. Multiplying out, $N_{11} N_{.0} > N_{10} N_{.1}$ reads $N_{11}(N_{10} + N_{00}) > N_{10}(N_{11} + N_{01})$, and cancelling $N_{11}N_{10}$ from both sides leaves $N_{11} N_{00} > N_{10} N_{01}$, that is, $D > 0$. By step 1 of that derivation this is the same as $N_{11} > E_{11}$: the term and the class occur together more often than independence predicts. For *wheat*, $D = 1{,}658{,}344 > 0$ and the term is kept. For `lt`, $D = 2 \times 3{,}020 - 4{,}316 \times 431 = -1{,}854{,}156 < 0$ and the term is dropped. This is the restriction used in the accuracy experiment, where it removed the dip in the mutual information curve.

**Problem 5.** The term *from* occurs in 210 of the 433 grain training stories and in 2,782 of the 7,336 others. Compute its mutual information and χ² with *grain* cell by cell, and say whether its association with *grain* is statistically significant at the 0.001 level.

The table is $N_{11} = 210$, $N_{10} = 2{,}782$, $N_{01} = 433 - 210 = 223$ and $N_{00} = 7{,}336 - 2{,}782 = 4{,}554$, with $N_{1.} = 2{,}992$ and $N_{0.} = 4{,}777$.

| Cell | Ratio | $\log_2$ of ratio | MI contribution | Expected | $(O - E)^2/E$ |
|---|---|---|---|---|---|
| contains, in grain | 1.2593 | +0.3326 | +0.00899 | 166.8 | 11.21 |
| contains, not in grain | 0.9847 | −0.0223 | −0.00797 | 2,825.2 | 0.66 |
| lacks, in grain | 0.8376 | −0.2557 | −0.00734 | 266.2 | 7.02 |
| lacks, not in grain | 1.0096 | +0.0138 | +0.00807 | 4,510.8 | 0.41 |
| Total | | | 0.00175 bits | | 19.3 |

Each observed count differs from its expected count by $D/N = 43.24$. The mutual information is 0.00175 bits, under 1 percent of the 0.310-bit maximum, and the term ranks 340th. The χ² value of 19.3 is above 10.83, so the association is significant at the 0.001 level: *from* really is somewhat more common in grain stories, 210 against an expected 166.8. It still ranks 605th by χ². Significance says that an association exists, not that it is strong enough to be useful.

## Association with the class is not usefulness to the classifier

Mutual information and χ² measure how far a term's two-by-two table with a class departs from independence, and frequency measures how often the term occurs in the class; none of them measures what a particular classifier will do with the term. Mutual information gave `lt` the fourth-highest score for *grain* for its absence, which multinomial Naive Bayes never reads; keeping only positively associated terms lifted the multinomial model at 50 features from 0.680 to 0.820 micro-F1, while the Bernoulli model, which reads absence, did best with mutual information's 10 or 20 top terms. χ² rated *dauster* above *brazil* for *coffee* for a significance that says little about 96 of the 111 coffee stories, and it found *from* significant at the 0.001 level while ranking it 605th. Frequency kept *from* for its presence alone. A score ranks associations; which associations are useful depends on the evidence the classifier reads and on how many of the class's documents the selected terms cover. On the textbook's RCV1 experiment mutual information did help the multinomial model, so the lesson is not that one measure is wrong, but that a measure and a classifier are chosen together, and on training data only.

[[classification-evaluation|Evaluating Classifiers]] defines the micro- and macro-averages used throughout and shows why they disagree, one following the large categories and the other weighing every category equally, and it measures how much testing on training documents overstates a classifier. [[mutual-information|Mutual Information]] gives the general theory of the measure for variables with any number of values, including what one term adds once another is known, the question greedy selection ignores. [[false-discovery-rate|The False Discovery Rate and the Benjamini–Hochberg Procedure]] treats the choice of terms associated with *grain* as thousands of simultaneous tests and controls the share of false discoveries among them.

## References

- Forman, G. (2003). An extensive empirical study of feature selection metrics for text classification. *Journal of Machine Learning Research*, 3, 1289–1305.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §13.5 (pp. 271–279, Figure 13.6, Examples 13.3 and 13.4, Figure 13.8, Table 13.6), Exercises 13.5 (p. 279) and 13.11–13.16 (p. 285), and §13.7 (p. 286). Cambridge University Press. Online edition (2009); page, equation and exercise numbers follow it.
- Mladenic, D., and Grobelnik, M. (1999). Feature selection for unbalanced class distribution and Naive Bayes. In *Proceedings of ICML 1999*, 258–267. Cited from Forman (2003, §2.1).
- Yang, Y., and Pedersen, J. O. (1997). A comparative study on feature selection in text categorization. In *Proceedings of ICML 1997*, 412–420. Copy without page numbers; locations are its section, figure and table numbers.
