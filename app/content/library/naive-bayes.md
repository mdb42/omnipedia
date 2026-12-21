---
title: Naive Bayes Classification
summary: Multinomial Naive Bayes, on the textbook's four-document China/Japan example and the Reuters-21578 category grain. Bayes' rule as a classifier, the generative story and its two independence assumptions, the relative-frequency estimates derived as maximum likelihood, add-one smoothing derived as the posterior mean under a uniform Dirichlet prior, how the smoothing constant decides the example, computing in log space, Naive Bayes as a linear classifier with the weights of grain, the training and classification procedures and their cost, results on the ten largest Reuters categories with the smoothing constant chosen on a development split, and five worked problems.
tags: information retrieval, text classification, Naive Bayes, probabilistic models
parent: text-classification
---

Multinomial Naive Bayes picks the class with the largest log prior plus summed log term probabilities, assuming tokens independent given the class and position irrelevant. Its relative frequencies are proved maximum likelihood estimates, and add-one smoothing is derived as the posterior mean, not the mode, under a uniform Dirichlet prior. For two classes it is a linear classifier. On the textbook's China/Japan example, unsmoothed estimates choose Japan, add-one smoothing China (probability 0.690), and the decision flips at smoothing constant 0.573. On the ten largest Reuters-21578 categories, add-one gives micro-F1 0.835 and macro-F1 0.721; a constant of 3, best for micro-F1 on a development split, gives 0.874 and 0.731 on the test stories. Limits: the independence assumptions are false, repeated words count independently, and probabilities are poorly calibrated.

The Reuters-21578 news collection has 3,019 test stories, and 149 of them are labeled *grain*. A classifier built from the word counts of 7,769 labeled training stories, in one pass over them, flags 251 test stories as grain. It finds 142 of the 149, and 109 of the stories it flags are about something else. The classifier is Naive Bayes, and every one of its decisions comes from counting words and applying Bayes' rule. A four-document example from Manning, Raghavan and Schütze (2008, §13.2) shows each step of such a decision by hand, and this page carries it through every section.

**Naive Bayes** classifies a document with Bayes' rule, under the assumption that its terms are independent of one another once the class is known. Training is counting, and classification adds one number per token for each class, so the whole method takes one pass over the data; Manning, Raghavan and Schütze (2008, §13.4, p. 270) name that efficiency as its main strength and note that it is often used as a baseline in text classification research. Its independence assumption is the one the [[binary-independence-model|Binary Independence Model]] makes for relevance. The assumption is false for text, yet in the textbook's words Naive Bayes classifiers "estimate badly, but often classify well" (same section, p. 269). Its parameters are counts, divided, and where the counts are small or zero, the way they are smoothed can reverse a decision.

This page assumes Bayes' rule and the Beta prior as [[probability-for-information-retrieval|Probability for Information Retrieval]] presents them, the likelihood as [[maximum-likelihood-estimation|Maximum Likelihood Estimation]] defines it, and the setting of [[text-classification-problem|The Text Classification Problem]]: training and test sets, and one binary classifier per Reuters category. It is the home of the multinomial event model's estimates, of the Dirichlet posterior and its mean (add-one smoothing as a Bayesian estimate), and of the linear form of multinomial Naive Bayes. It follows Manning, Raghavan and Schütze (2008, §§13.2, 13.4 and 14.4), with Bishop (2006, §2.2) for the multinomial and Dirichlet distributions. The China/Japan numbers are computed by `tools/experiments/reuters/china_japan.py`, the Reuters numbers by `tools/experiments/reuters/reuters_more.py`, and the figures by `tools/figures/naive-bayes.py`; logarithms are natural, and decimals are rounded to three places unless stated.

## The China/Japan example: four training documents and one test document

Manning, Raghavan and Schütze (2008, §13.2, Table 13.1, p. 261) use four training documents, three in class *China* ($c$) and one not ($\bar{c}$, called *Japan* on this page), and one test document:

| Document | Text | Class |
|---|---|---|
| 1 | Chinese Beijing Chinese | China |
| 2 | Chinese Chinese Shanghai | China |
| 3 | Chinese Macao | China |
| 4 | Tokyo Japan Chinese | Japan |
| test | Chinese Chinese Chinese Tokyo Japan | ? |

The test document pulls two ways. It says *Chinese* three times, a word that makes up 5 of the 8 tokens of the *China* documents. It also contains *Tokyo* and *Japan*, which occur only in the *Japan* document. Every section below computes something on this China/Japan example, and the answer depends on choices that look like details: whether counts are smoothed, by how much, and what is done with a word the training documents never contained.

## From Bayes' rule to a classifier

A classifier for the China/Japan example needs the probability of each class given the document. The probability that document $d$ belongs to class $c$ follows from Bayes' rule:

$$P(c \mid d) = \frac{P(d \mid c)\, P(c)}{P(d)}.$$

To classify, choose the class with the highest posterior probability, the **maximum a posteriori** (MAP) class. $P(d)$ is the same for every class, so it can be dropped without changing which class wins (Manning, Raghavan and Schütze, 2008, §13.4, eqs. 13.9–13.10, p. 265):

$$c_{\text{map}} = \arg\max_{c \in \mathbb{C}} P(d \mid c)\, P(c),$$

where $\mathbb{C}$ is the set of classes. $P(c)$, the **prior**, is how common the class is. $P(d \mid c)$ is the probability of seeing this document if it belongs to class $c$, and estimating it is the difficulty. A document is a sequence of tokens $\langle t_1, t_2, \dots, t_{n_d} \rangle$, and there are far too many possible sequences to estimate their probabilities from examples. Even the five-token test document is one of $6^5 = 7{,}776$ sequences over the example's six-term vocabulary, and the training set contains none of them. A model is needed that gives a probability to a sequence it has never seen.

## The generative story and its two independence assumptions

Naive Bayes supplies that model by describing how a document of class $c$ could have been produced (Manning, Raghavan and Schütze, 2008, §13.4, pp. 265–268):

1. Choose the class $c$, with probability $P(c)$.
2. For each position $k = 1, \dots, n_d$, draw a term $t_k$ from the class's distribution over the vocabulary, $P(t \mid c)$, independently of every other position.

The story is not a claim about how people write. Its use is that it names exactly what must be estimated: one prior per class and one distribution over the vocabulary per class. As stated, it generates tokens, not whole documents; the textbook notes that a complete document model would also need a distribution over lengths (p. 268). This page adds one, $P(n_d)$, and assumes it is the same for every class. Under the story, the probability of a particular document is then

$$P(d \mid c) = P(n_d) \prod_{k=1}^{n_d} P(t_k \mid c).$$

The length term is the same for every class, so like $P(d)$ it cannot change which class wins, and it is dropped. Two assumptions are packed into step 2 (Manning, Raghavan and Schütze, 2008, §13.4, pp. 266–267):

- **Conditional independence.** Given the class, a token tells nothing about any other token.
- **Positional independence.** The distribution is the same at every position, so word order carries no information and the document may as well be a bag of words.

This is the **multinomial** model, one of two **event models** for Naive Bayes; a term occurring three times contributes its probability three times. The product above is the probability of the tokens in their given order. The probability of the bag of words, the counts alone, is that product times the number of orderings with those counts, the multinomial coefficient $n_d! / \prod_t \mathrm{tf}_{t,d}!$, where $\mathrm{tf}_{t,d}$ is the number of times term $t$ occurs in $d$. The coefficient depends only on the document, so it too cannot change which class wins. The textbook omits it and remarks that its model should perhaps be called a sequence model, and gives it the multinomial name because the two are computationally identical (§13.4, footnote 4, p. 267, and §13.4.1, p. 270). The likelihood of a set of tokens depends on them only through the counts, which are a sufficient statistic for the term probabilities (Bishop, 2006, §2.2, eq. 2.30, p. 75): that is the precise sense in which a bag of words loses nothing this model could use ([[sufficient-statistics|Sufficient Statistics]]).

Each class's distribution $P(t \mid c)$ is a unigram language model, and the product is the probability that the model generates the document. Manning, Raghavan and Schütze (2008, §13.2.1, p. 262) point out that multinomial Naive Bayes is formally identical to the query likelihood model of [[language-models-for-retrieval|Language Models for Retrieval]], with the roles exchanged: there one query is scored under a model for each document, and here one document is scored under a model for each class.

Both assumptions are false. The textbook's examples of highly dependent terms are *hong* and *kong*, and *london* and *english* (§13.4, pp. 268–269), and *China sues France* and *France sues China* are different sentences with one bag of words (p. 267). Lewis (1998, §6, p. 11), reviewing the assumption's use in retrieval, writes that the independence assumptions "almost never hold for natural data sets, and certainly not for textual data", and dates the retrieval literature on Naive Bayes back almost forty years before his paper (§1, p. 4). It is the assumption of the [[binary-independence-model|Binary Independence Model]], and "naive" for the same reason. Why a classifier built on it still classifies well is the subject of [[bernoulli-naive-bayes|The Bernoulli Model and Why Naive Bayes Works]].

With both assumptions, the classifier becomes

$$c_{\text{map}} = \arg\max_{c} \; P(c) \prod_{k=1}^{n_d} P(t_k \mid c).$$

## Estimating the parameters by relative frequency

The generative story leaves one prior per class and one distribution over the vocabulary per class to be estimated from the training set. The natural estimates are relative frequencies (Manning, Raghavan and Schütze, 2008, §13.2, p. 259):

$$\hat{P}(c) = \frac{N_c}{N}, \qquad \hat{P}(t \mid c) = \frac{T_{ct}}{\sum_{t' \in V} T_{ct'}},$$

where $N_c$ is the number of training documents in class $c$, $N$ the total number of training documents, $V$ the vocabulary of the training documents, and $T_{ct}$ the number of occurrences of term $t$ in the training documents of class $c$, counting repeats.

### Why relative frequencies: the maximum likelihood estimates

The relative frequencies are the **maximum likelihood** estimates: the values that make the training data most probable under the generative story. In one sentence: if 5 of a class's 8 training tokens are *Chinese*, the distribution that makes those tokens most probable gives *Chinese* probability 5/8, because each term gets the share of the tokens it actually had. [[maximum-likelihood-estimation|Maximum Likelihood Estimation]] treats the method in general, and Bishop (2006, §2.2, eqs. 2.31–2.33, pp. 75–76) gives the same derivation for a single multinomial.

**The formal version.** The plan: write the probability of the whole training set under the generative story, see that it splits into one piece for the priors and one piece for each class's term distribution, and maximize each piece under the constraint that its probabilities sum to 1.

Write $\pi_c = P(c)$ and $\theta_{ct} = P(t \mid c)$. A training document $d$ of class $c$ has probability $\pi_c \, P(n_d) \prod_k \theta_{c t_k}$, and the training documents are independent, so the logarithm of the probability of the training set is a sum over documents. Class $c$ contributes a factor $\pi_c$ once for each of its $N_c$ documents, and term $t$ contributes a factor $\theta_{ct}$ once for each of its $T_{ct}$ occurrences in those documents:

$$\ell(\pi, \theta) = \sum_{c} N_c \log \pi_c \;+\; \sum_{c} \sum_{t \in V} T_{ct} \log \theta_{ct} \;+\; \sum_{d} \log P(n_d).$$

The last sum contains no parameter. The constraints are $\sum_c \pi_c = 1$ and, for each class, $\sum_t \theta_{ct} = 1$. Each constraint involves one group of parameters, and each group appears in one piece of $\ell$, so the pieces can be maximized separately.

*The term probabilities of one class.* Fix a class and write $\theta_t$ for $\theta_{ct}$. The piece to maximize is $\sum_t T_{ct} \log \theta_t$ subject to $\sum_t \theta_t = 1$. A term with $T_{ct} = 0$ does not appear in the sum, so any probability given to it is taken from terms that do appear and lowers the sum: the maximum gives it $\theta_t = 0$. For the terms that occur, introduce a Lagrange multiplier $\lambda$ for the constraint and set the derivative of the Lagrangian to zero:

$$\frac{\partial}{\partial \theta_t} \Big[ \sum_{t'} T_{ct'} \log \theta_{t'} - \lambda \big( {\textstyle\sum_{t'}} \, \theta_{t'} - 1 \big) \Big] = \frac{T_{ct}}{\theta_t} - \lambda = 0 \quad\Longrightarrow\quad \theta_t = \frac{T_{ct}}{\lambda}.$$

Every $\theta_t$ is proportional to its count, and the terms with a count of zero fit the same formula. Summing over $t$ and using the constraint, $1 = \sum_t \theta_t = \sum_t T_{ct} / \lambda$, so $\lambda = \sum_{t'} T_{ct'}$ and

$$\hat{\theta}_t = \frac{T_{ct}}{\sum_{t'} T_{ct'}},$$

the relative frequency above.

*The stationary point is the maximum.* Write $T = \sum_{t'} T_{ct'}$ and $p_t = T_{ct}/T$ for the relative frequencies, and let $\theta$ be any other distribution over the vocabulary. If $\theta_t = 0$ for some term with $p_t > 0$, the training tokens have probability zero under $\theta$ and there is nothing to prove, so assume $\theta_t > 0$ for every such term. Using $\log x \le x - 1$ for $x > 0$ and summing only over terms with $p_t > 0$,

$$\sum_t T_{ct} \log \theta_t - \sum_t T_{ct} \log p_t = T \sum_t p_t \log \frac{\theta_t}{p_t} \le T \sum_t p_t \Big( \frac{\theta_t}{p_t} - 1 \Big) = T \Big( \sum_{t:\, p_t > 0} \theta_t - 1 \Big) \le 0.$$

So no distribution gives the training tokens a higher probability than the relative frequencies do. Equality needs $\theta_t = p_t$ for every term, since $\log x = x - 1$ only at $x = 1$. This argument is Gibbs' inequality, which [[cross-entropy-and-kl-divergence|Cross-Entropy and Kullback–Leibler Divergence]] proves for any two distributions on a finite alphabet. As a numerical check, the script draws 2,000 random distributions over the six terms (seeded) and finds none that gives the *China* tokens a higher probability.

*The priors.* The piece to maximize is $\sum_c N_c \log \pi_c$ subject to $\sum_c \pi_c = 1$. Assume every class has at least one training document, so every $N_c > 0$. With a multiplier $\kappa$,

$$\frac{\partial}{\partial \pi_c} \Big[ \sum_{c'} N_{c'} \log \pi_{c'} - \kappa \big( {\textstyle\sum_{c'}} \, \pi_{c'} - 1 \big) \Big] = \frac{N_c}{\pi_c} - \kappa = 0 \quad\Longrightarrow\quad \pi_c = \frac{N_c}{\kappa}.$$

Summing over the classes, $1 = \sum_c \pi_c = \sum_c N_c / \kappa = N/\kappa$, so $\kappa = N$ and $\hat{P}(c) = N_c/N$. The inequality above, with classes in place of terms and $N_c$ in place of $T_{ct}$, shows that this too is the maximum.

On the China/Japan example the counts are:

| Term | $T_{ct}$, China | $T_{ct}$, Japan |
|---|---|---|
| Chinese | 5 | 1 |
| Beijing | 1 | 0 |
| Shanghai | 1 | 0 |
| Macao | 1 | 0 |
| Tokyo | 0 | 1 |
| Japan | 0 | 1 |
| Total | 8 | 3 |

The priors are $\hat{P}(c) = 3/4$ and $\hat{P}(\bar{c}) = 1/4$. The maximum likelihood estimates for *China* are $5/8 = 0.625$ for *Chinese*, $1/8 = 0.125$ for each of the three city names, and **zero** for *Tokyo* and *Japan*. For the *Japan* class they are $1/3$ each for *Chinese*, *Tokyo* and *Japan*, and zero for the cities.

**Example (one zero decides).** With these estimates the test document *Chinese Chinese Chinese Tokyo Japan* is assigned to *Japan*. Its probability under *China* is $\tfrac{3}{4} \times 0.625^3 \times 0 \times 0 = 0$, whatever its three occurrences of *Chinese* contribute, and either zero alone would be enough. Under *Japan* its score is $\tfrac{1}{4} \times (1/3)^5 = 0.00103$.

### Zero estimates and add-one smoothing

The zero for *Tokyo* in the *China* class is not evidence that *Tokyo* cannot occur in a China document. It records that the term did not occur among eight training tokens. Yet one such zero vetoes the class outright, and no amount of evidence from other terms can outweigh it. Manning, Raghavan and Schütze (2008, §13.2, p. 260) put the cause as sparseness: "The training data are never large enough to represent the frequency of rare events adequately." The same happens on Reuters. The term *shr* (shares) occurs 3,322 times in training stories outside *grain* and never in a grain story, so without smoothing any story containing *shr* would have probability zero under *grain*.

**Add-one smoothing**, or Laplace smoothing, adds 1 to every count (same page, eq. 13.7):

$$\hat{P}(t \mid c) = \frac{T_{ct} + 1}{\sum_{t' \in V} T_{ct'} + B},$$

where $B = \lvert V \rvert$ is the vocabulary size, added to the denominator so that the probabilities still sum to 1. Every term then has a nonzero probability in every class. The textbook reads the added counts as "a uniform prior (each term occurs once for each class) that is then updated as evidence from the training data comes in" (p. 260), and the posterior-mean derivation below makes that reading exact. A more general form adds a constant $\alpha > 0$ instead of 1, giving $(T_{ct} + \alpha)/(\sum_{t'} T_{ct'} + \alpha B)$. This is **additive** or add-$\alpha$ smoothing, which Chen and Goodman (1998, §2.1, p. 9) trace to Lidstone (1920), Johnson (1932) and Jeffreys (1948).

With $B = 6$, the smoothed estimates for the China/Japan example are:

| Term | China, $(T_{ct} + 1)/(8 + 6)$ | Japan, $(T_{ct} + 1)/(3 + 6)$ |
|---|---|---|
| Chinese | 6/14 = 0.429 | 2/9 = 0.222 |
| Beijing | 2/14 = 0.143 | 1/9 = 0.111 |
| Shanghai | 2/14 = 0.143 | 1/9 = 0.111 |
| Macao | 2/14 = 0.143 | 1/9 = 0.111 |
| Tokyo | 1/14 = 0.071 | 2/9 = 0.222 |
| Japan | 1/14 = 0.071 | 2/9 = 0.222 |

Smoothing moves probability from seen to unseen terms, and it moves more in the small class. The *Japan* class has only three training tokens, so its six added counts outnumber them two to one: its estimate for *Chinese* falls from 0.333 to 0.222. The *China* class, with eight real tokens against six added ones, changes less: *Chinese* falls from 0.625 to 0.429.

The test document has *Chinese* three times, *Tokyo* once and *Japan* once:

$$\hat{P}(c \mid d) \propto \tfrac{3}{4} \cdot \left(\tfrac{3}{7}\right)^3 \cdot \tfrac{1}{14} \cdot \tfrac{1}{14} = 0.000301,$$

$$\hat{P}(\bar{c} \mid d) \propto \tfrac{1}{4} \cdot \left(\tfrac{2}{9}\right)^3 \cdot \tfrac{2}{9} \cdot \tfrac{2}{9} = 0.000135.$$

The classifier now chooses *China*; the textbook gives the two scores as about 0.0003 and 0.0001 (§13.2, Example 13.1, p. 261). Dividing each by their sum restores the $P(d)$ dropped earlier and gives $\hat{P}(\textit{China} \mid d) = 0.690$. Smoothing reversed the decision.

### Add-one smoothing as a posterior mean

Adding one to every count can look like an arbitrary repair, but it is the exact answer to a well-posed question. Maximum likelihood picks the single distribution that makes the training tokens most probable. A Bayesian estimate starts instead from a prior belief about which distributions are plausible, weighs every distribution by how well it explains the tokens, and averages. If every distribution over the vocabulary is equally plausible beforehand, the average gives term $t$ the probability $(T_{ct} + 1)/(\sum_{t'} T_{ct'} + B)$. The derivation below shows this in three steps: the posterior is again a Dirichlet distribution, the probability of the next token is its mean, and the mean is a ratio of counts.

**The formal version.** Fix a class, and write $\theta = (\theta_1, \dots, \theta_B)$ for its term distribution and $T_t$ for the count $T_{ct}$. The set of all such $\theta$, with $\theta_t \ge 0$ and $\sum_t \theta_t = 1$, is called the simplex. The **Dirichlet distribution** with parameters $a_1, \dots, a_B > 0$ is the probability density on the simplex

$$p(\theta) = \frac{1}{Z(a)} \prod_{t=1}^{B} \theta_t^{\,a_t - 1}, \qquad Z(a) = \frac{\prod_t \Gamma(a_t)}{\Gamma\big(\sum_t a_t\big)},$$

where $\Gamma$ is the gamma function, which satisfies $\Gamma(x + 1) = x\,\Gamma(x)$, and $Z(a)$ is the integral of the product over the simplex, the constant that makes the density integrate to 1 (Bishop, 2006, §2.2.1, eq. 2.38, p. 76). With every $a_t = 1$ the product is 1, so the density is constant: every distribution is equally plausible. That is the uniform prior. With every $a_t$ equal to one value $\alpha$, the prior is called symmetric.

*Step 1: the posterior is again a Dirichlet distribution.* Take the prior to be Dirichlet with parameters $\alpha_t$. Given $\theta$, the training tokens of the class have probability $\prod_t \theta_t^{T_t}$. By Bayes' rule the density of $\theta$ given the tokens is proportional to the likelihood times the prior:

$$p(\theta \mid \text{tokens}) \;\propto\; \prod_t \theta_t^{T_t} \cdot \prod_t \theta_t^{\,\alpha_t - 1} = \prod_t \theta_t^{\,T_t + \alpha_t - 1}.$$

This is the Dirichlet density with parameters $a_t = T_t + \alpha_t$: each count has been added to its prior parameter, which is why the Dirichlet is called conjugate to the multinomial (Bishop, 2006, §2.2.1, eqs. 2.40–2.41, p. 77).

*Step 2: the probability of the next token is the posterior mean.* The classifier needs the probability that a token of this class is term $t$. Given $\theta$ that probability is $\theta_t$, and $\theta$ is uncertain, so by the law of total probability

$$P(\text{next token is } t \mid \text{tokens}) = \int \theta_t \; p(\theta \mid \text{tokens}) \, d\theta = E[\theta_t \mid \text{tokens}].$$

*Step 3: the mean of a Dirichlet distribution.* Let $A = \sum_s a_s$. Multiplying the density by $\theta_t$ raises the exponent of $\theta_t$ by one, which gives the product for parameters $a$ with $a_t$ replaced by $a_t + 1$. Its integral is the constant $Z$ for those parameters, so

$$E[\theta_t] = \frac{1}{Z(a)} \int \theta_t \prod_s \theta_s^{\,a_s - 1} \, d\theta = \frac{\Gamma(a_t + 1)}{\Gamma(a_t)} \cdot \frac{\Gamma(A)}{\Gamma(A + 1)} = \frac{a_t}{A},$$

where every other factor of $Z$ cancels and the last step uses $\Gamma(x + 1) = x\,\Gamma(x)$ twice. Bishop (2006, Appendix B, eq. B.17, p. 687) lists the same mean.

*The result.* With $a_t = T_{ct} + \alpha$ for every term, $A = \sum_{t'} T_{ct'} + \alpha B$ and

$$P(\text{next token is } t \mid \text{tokens}) = \frac{T_{ct} + \alpha}{\sum_{t'} T_{ct'} + \alpha B}.$$

With $\alpha = 1$, the uniform prior, this is add-one smoothing; with general $\alpha$, a symmetric Dirichlet prior, it is add-$\alpha$ smoothing. In words: the smoothed estimate is the average of $\theta_t$ over every distribution on the simplex, weighted by its posterior density (prior times likelihood), and $\alpha$ is the number of imaginary occurrences of each term that the prior contributes. On the China/Japan example the *China* class has counts $(5, 1, 1, 1, 0, 0)$, so its posterior under the uniform prior is Dirichlet with parameters $(6, 2, 2, 2, 1, 1)$, which sum to 14. The posterior means are $6/14$, $2/14$ and $1/14$, the *China* column of the table above. The script evaluates the ratio of the two constants $Z$ directly, for both classes, and obtains the add-one estimates.

**Example (the mode is not the mean).** "Add-one smoothing is the most probable distribution under a uniform prior" is not correct. Under the uniform prior the posterior density is proportional to $\prod_t \theta_t^{T_t}$, which is the [[likelihood-function|likelihood]] itself, so its most probable point is the maximum likelihood estimate, zeros included: $5/8$ for *Chinese* and 0 for *Tokyo*. Add-one smoothing is the posterior *mean* under the uniform prior. It is the most probable point under a different prior, the symmetric Dirichlet with every $\alpha_t = 2$: then the posterior is proportional to $\prod_t \theta_t^{T_t + 1}$, and the maximization of the previous section, with $T_t + 1$ in place of $T_t$, gives $(T_t + 1)/(\sum_{t'} T_{t'} + B)$. Bishop's general mode, $(a_t - 1)/(A - B)$ (Appendix B, eq. B.20, p. 687), gives the same two answers.

The same derivation reaches beyond this page. A prior whose parameters are proportional to the collection's term frequencies, instead of equal, gives the Dirichlet smoothing of [[language-models-for-retrieval|Language Models for Retrieval]], and [[probability-for-information-retrieval|Probability for Information Retrieval]] works the two-outcome case, the Beta prior. [[latent-dirichlet-allocation|Latent Dirichlet Allocation]] is built on Dirichlet priors of the same kind. In the statistics collection, [[conjugate-priors|Priors, Posteriors and Conjugate Families]] works out the spread of the *China* posterior and the probability of the next two tokens, and [[choosing-priors|Choosing a Prior]] compares add-one with other priors and chooses a prior's strength from data.

### How the smoothing constant changes the decision

Smoothing could be read as a technicality for avoiding zeros, with 1 as the natural amount to add. On the China/Japan example the constant $\alpha$ decides the answer. Near $\alpha = 0$ the log odds of *China* against *Japan* fall without limit, because $\hat{P}(\textit{Tokyo} \mid c)$ approaches zero: they are $-8.170$ at $\alpha = 0.01$ and $-3.450$ at $\alpha = 0.1$. The decision changes from *Japan* to *China* at $\alpha = 0.573$, and add-one smoothing gives log odds of 0.799.

**Example (the limit of heavy smoothing).** If $\alpha$ is made enormous, so that the added counts swamp the real ones, *China* wins by $\log 3 = 1.099$ in log odds. Each estimate $(T_{ct} + \alpha)/(\sum_{t'} T_{ct'} + 6\alpha)$ tends to $1/6$ as $\alpha$ grows, in both classes. The term evidence then cancels and only the prior's 3-to-1 ratio remains. The approach is not from below: the log odds pass above the limit, to 1.457 at $\alpha = 10$, before falling back toward it. The figure plots the log odds as $\alpha$ varies.

{{figure: toy-smoothing.svg | Notice that the decision changes sign with the smoothing constant α (log scale). Below about α = 0.57 the near-zero estimates for Tokyo and Japan in the China class dominate and Japan wins. Add-one smoothing (α = 1) gives log odds of 0.799 in favor of China. As α grows very large every term becomes equally likely in both classes and only the prior's log 3 = 1.10 remains.}}

With eight and three training tokens, the counts cannot settle the question, and the smoothing constant does. It sets how far the classifier trusts sparse counts, so it is a parameter like any other and should be chosen on held-out data. The Reuters results below show what that looks like on a real collection.

## Computing in log space

The China/Japan scores of 0.000301 and 0.000135 are already small after five tokens, and longer documents make them smaller. A product of probabilities falls below the smallest positive double-precision number, about $4.9 \times 10^{-324}$, and becomes zero: the textbook warns of this floating-point underflow (Manning, Raghavan and Schütze, 2008, §13.2, p. 258). With a probability of $10^{-4}$ per token, the product reaches zero after 81 factors (the script multiplies until the product is zero and counts), and the mean training story in the Reuters experiments below has 87.5 tokens after processing. Token probabilities vary widely, so this arithmetic does not say how many Reuters stories would underflow, which was not measured; it shows only that a product of a typical story's length can, when its tokens are that improbable. Taking logarithms turns the product into a sum, and because the logarithm is increasing it preserves which class wins (eq. 13.4, p. 259):

$$c_{\text{map}} = \arg\max_{c} \left[ \log \hat{P}(c) + \sum_{k=1}^{n_d} \log \hat{P}(t_k \mid c) \right].$$

Each token adds evidence for or against each class, weighted by its log probability, and the prior is a starting bias toward common classes. For the China/Japan example:

| Contribution | China | Japan |
|---|---|---|
| Prior | log 3/4 = −0.288 | log 1/4 = −1.386 |
| Chinese (3 times) | 3 × (−0.847) = −2.542 | 3 × (−1.504) = −4.512 |
| Tokyo (once) | −2.639 | −1.504 |
| Japan (once) | −2.639 | −1.504 |
| Score | −8.108 | −8.907 |

*China* wins by 0.799, the logarithm of the ratio 0.000301/0.000135 computed above.

**Example (the words alone favor Japan).** Three occurrences of *Chinese* against one each of *Tokyo* and *Japan* do not, by themselves, favor *China*. *Japan* gains 1.135 on each of *Tokyo* and *Japan*, 2.270 in all. *China* gains 0.657 on each of the three occurrences of *Chinese*, 1.970 in all. On the words alone, *Japan* leads by 0.300. *China* wins only because the prior favors it by a further 1.099. The textbook's reading of the example, that "the three occurrences of the positive indicator Chinese in d5 outweigh the occurrences of the two negative indicators Japan and Tokyo" (§13.2, Example 13.1, p. 261), holds, by this page's arithmetic, only with the prior added in.

## Naive Bayes as a linear classifier

For two classes the decision depends only on the difference of the two log scores, the **log odds**. Subtracting the two sums and grouping the tokens by term, so that a term occurring $\mathrm{tf}_{t,d}$ times contributes $\mathrm{tf}_{t,d}$ times (Manning, Raghavan and Schütze, 2008, §14.4, eq. 14.5, pp. 302–303):

$$\log \frac{\hat{P}(c \mid d)}{\hat{P}(\bar{c} \mid d)} = \underbrace{\log \frac{\hat{P}(c)}{\hat{P}(\bar{c})}}_{b} + \sum_{t \in V} \mathrm{tf}_{t,d} \underbrace{\log \frac{\hat{P}(t \mid c)}{\hat{P}(t \mid \bar{c})}}_{w_t}.$$

The document is assigned to $c$ when $b + \sum_t w_t \, \mathrm{tf}_{t,d} > 0$. That is a weighted sum of the document's term counts compared with a threshold, a hyperplane in the space of term-count vectors, so multinomial Naive Bayes is a **linear classifier**, in the same family as the Binary Independence Model's sum of term weights and the classifiers of [[vector-space-classification|Vector Space Classification]]. The textbook writes the threshold as $-b$, on the other side of the inequality. Each weight $w_t$ is the log of how many times more probable the term is in one class than in the other, and it can be read directly as that term's vote.

For the China/Japan example the weights are:

| Term | $w_t$ | Count in test document | Contribution |
|---|---|---|---|
| Chinese | log (6/14)/(2/9) = 0.657 | 3 | 1.970 |
| Beijing, Shanghai, Macao | log (2/14)/(1/9) = 0.251 | 0 | 0 |
| Tokyo | log (1/14)/(2/9) = −1.135 | 1 | −1.135 |
| Japan | log (1/14)/(2/9) = −1.135 | 1 | −1.135 |
| Bias $b$ | log 3 = 1.099 | | 1.099 |
| Log odds | | | 0.799 |

Terms absent from the document contribute nothing, whatever their weights. That is a property of the multinomial model, and the main contrast with the [[bernoulli-naive-bayes|Bernoulli model]], in which absences count.

**Repeats count in full.** The linear form makes one consequence of conditional independence plain: every occurrence of a term adds its whole weight, so each further *Chinese* adds 0.657 to the log odds, and the evidence of a repeated term grows without limit. Lewis (1998, §5.2, p. 10) calls this the multinomial model's disadvantage: it assumes independence "between multiple occurrences of the same word, an assumption which is strikingly violated for real data", and therefore "assigns extreme posterior log odds to long documents". He expects it to hurt ranking across documents most, and calls the problem "somewhat less extreme for classification tasks", where the classes' log odds can be compared for each document separately. The Dirichlet posterior gives one way to see the overcount, on this page's reading: [[conjugate-priors|Priors, Posteriors and Conjugate Families]] shows for the *China* class that two occurrences of a rare word are more probable together than the square of the smoothed estimate, because the first occurrence is evidence that the word is less rare than estimated, while the multinomial classifier multiplies in the same smoothed estimate for every repeat. [[bernoulli-naive-bayes|The Bernoulli Model and Why Naive Bayes Works]] measures how far Naive Bayes probabilities on Reuters are pushed toward 0 and 1, without testing the cause.

**The weights of *grain*.** On a real category the weights show what the classifier has learned. For the Reuters category *grain*, trained on all 7,769 training stories with add-one smoothing over the 18,135-term vocabulary:

{{figure: grain-weights.svg | Notice who the votes come from. These are the ten largest and ten smallest weights of the multinomial Naive Bayes classifier for the Reuters category grain, with each term's occurrences in grain and in other training stories. The positive weights belong to grain vocabulary such as wheat, maize (maiz), barley (barlei) and durum. The negative weights belong to earnings reports: shr (shares), qtr (quarter), rev (revenue) and dividend, which never occur in grain stories.}}

The positive weights include the crops a reader would expect: *wheat* (5.923), *maiz* (5.26), *barlei* (5.15) and *durum* (5.35), and further down *rice* (4.81; 102 occurrences in grain stories, 7 elsewhere). Beside them stand short words that occur in grain stories and nowhere else in training: *enrol* (33 times), *gao* (24), *cert* (23), *awb* (22) and *iwc* (20). The largest weight, 6.19, goes to *feedgrain*, 50 times in grain stories and never elsewhere.

Smoothing caps such weights. For a term that never occurs outside the class, the add-one weight is $\log(T_{ct} + 1)$ plus a constant that depends only on the two classes' token totals: here $\log(648{,}409/67{,}879) = 2.257$, from 630,274 tokens outside grain and 49,744 in it, each plus the vocabulary of 18,135. So *feedgrain* gets $\log 51 + 2.257 = 6.189$, and a term seen in grain stories $n$ times and nowhere else receives exactly $\log(n + 1) + 2.257$, which grows only with the logarithm of its count (the site's arithmetic from the script's counts). Without smoothing its weight would be infinite after a single occurrence. The most negative weights mark other subjects, above all the earnings reports of *earn*, the largest category in the test set: *shr* ($-5.85$, 3,322 occurrences outside grain and none in it), *qtr*, *rev* and *dividend*. In this classifier the strongest evidence that a story is not about grain is evidence that it is about something specific.

The bias is $b = \log(433/7{,}336) = -2.830$, since 433 of the 7,769 training stories are about grain. A story must collect about 2.8 nats of evidence before the classifier will assign it to the category.

**Example (one word against the prior).** A story whose only vocabulary term was a single *wheat* would be assigned to *grain*. The weight of *wheat* is 5.923 (781 occurrences in grain stories, 19 elsewhere), so the story's log odds are $-2.830 + 5.923 = 3.093$, above zero. One strongly grain-specific term outweighs the prior; a real story's other terms add their own votes.

## The training and classification procedures

Everything above fits in two short procedures, which Manning, Raghavan and Schütze (2008, §13.2, Figure 13.2, p. 260) give as pseudocode.

**Training.** Given the labeled training documents:

1. Collect the vocabulary $V$, the set of distinct terms in the training documents, and let $B = \lvert V \rvert$.
2. For each class $c$, count its training documents $N_c$ and set the prior to $N_c/N$.
3. For each class $c$ and each term $t \in V$, count the occurrences $T_{ct}$ of $t$ in the class's documents, repeats included, and set $\hat{P}(t \mid c) = (T_{ct} + 1)/(\sum_{t'} T_{ct'} + B)$.

**Classification.** Given a new document $d$:

1. Extract its tokens, keep those that are in $V$, and keep them as a sequence, so that a term occurring three times is kept three times.
2. For each class, add the logarithm of the prior and the logarithm of $\hat{P}(t \mid c)$ for each kept token.
3. Return the class with the largest sum.

Two details of the first classification step matter. The tokens are a sequence and not a set, because the multinomial model counts every occurrence. And a token that is not in $V$ is dropped, because the model has no parameter for it; the textbook defines the tokens of a document as those "that are part of the vocabulary we use for classification" (p. 258).

**Example (a test token outside the vocabulary).** The document *Chinese Chinese Chinese Tokyo Japan Osaka* is classified exactly as the test document was: *China*, with log odds 0.799. *Osaka* occurs in no training document, so it is not in $V$ and is dropped before scoring. That is the right treatment, since a word never seen in training is evidence for neither class.

**Example (an unseen word given a smoothed probability).** "An unseen word gets the smoothed probability of a term with count zero" is wrong for a word outside the vocabulary. Smoothing gives $1/(\sum_{t'} T_{ct'} + B)$ to a term of $V$ that did not occur in class $c$. Applying it to *Osaka* would multiply the *China* score by $1/14$ and the *Japan* score by $1/9$, and so change the log odds by $\log(9/14) = -0.442$, from 0.799 to 0.357. The word would count against *China* only because *China* has more training tokens. Two such words would lower the log odds to $0.799 - 2 \times 0.442 = -0.085$ and change the decision to *Japan* on no evidence at all.

## The cost of training and classification

Naive Bayes is cheap because both procedures are counting. Training reads every token once, to count it, and then computes a probability for every term in every class: time $\Theta(\lvert \mathbb{D} \rvert L_{\text{ave}} + \lvert \mathbb{C} \rvert \lvert V \rvert)$, where $\Theta$ means proportional up to constant factors, $\mathbb{D}$ is the training set and $L_{\text{ave}}$ the average document length. Classifying a document of $L_a$ tokens adds one log probability per token per class, time $\Theta(\lvert \mathbb{C} \rvert L_a)$, and grouping the tokens by term reduces that to $\Theta(L_a + \lvert \mathbb{C} \rvert M_a)$, where $M_a$ is the number of distinct terms (Manning, Raghavan and Schütze, 2008, §13.2, Table 13.2, pp. 261–262; Problem 4 below). The textbook argues that $\lvert \mathbb{C} \rvert \lvert V \rvert < \lvert \mathbb{D} \rvert L_{\text{ave}}$ in general, so training is linear in the time it takes to read the data; since any method must read the data at least once, Naive Bayes "can be said to have optimal time complexity", and its efficiency is "one reason why NB is a popular text classification method" (p. 262).

## Results on the ten largest Reuters-21578 categories

On real news the classifier does well on the large categories and assigns the small ones too often. The experiments use the ten largest categories of Reuters-21578, in the ModApte split distributed with NLTK (version 3.10.4, run under Python 3.11.0): 7,769 training stories and 3,019 test stories. A story can carry several categories, so one binary classifier was trained for each category. The text was processed in four steps:

- lowercased and split into alphabetic words;
- filtered with a short [[stop-words|stop list]], the 33 words of Lucene's English list plus *said*;
- stripped of one-letter tokens;
- stemmed with the original [[porter-stemmer|Porter algorithm]], as NLTK implements it.

With all 18,135 terms of the training vocabulary and add-one smoothing, multinomial Naive Bayes reached a micro-averaged F1 of 0.835 and a macro-averaged F1 of 0.721 on the test stories. The table gives each category's F1:

| Category | F1 | Category | F1 |
|---|---|---|---|
| acq | 0.953 | interest | 0.706 |
| earn | 0.948 | money-fx | 0.703 |
| crude | 0.818 | wheat | 0.583 |
| ship | 0.765 | trade | 0.532 |
| grain | 0.710 | corn | 0.495 |

The two largest categories in the test set, *earn* (1,087 stories) and *acq* (acquisitions, 719), reach F1 of 0.948 and 0.953. The errors are lopsided: every category's recall is above 0.84, while precision falls as low as 0.35 for *corn*, so the classifier assigns the smaller categories too often. *Wheat* and *corn* are among the hardest. Nearly every wheat or corn story is also labeled *grain* (280 of 283 and 235 of 237 across the whole collection), so a plausible reading, not tested by the script, is that their classifiers must separate stories that share the vocabulary of grain. [[classification-evaluation|Evaluating Classifiers]] gives the full counts and shows how far raising the decision threshold above zero helps: for *grain*, a threshold chosen on a development split lifts F1 from 0.710 to 0.807. [[vector-space-classification|Vector Space Classification]] compares Naive Bayes with Rocchio and nearest-neighbor classifiers on Reuters.

### Choosing the smoothing constant on a development split

The China/Japan example showed that $\alpha$ can flip a decision, and on Reuters it changes the scores too: add-one is a reasonable choice but not the best one for micro-F1. To choose $\alpha$ without looking at the test stories, the training stories were split at random (seed 790) into 80 percent for training and 20 percent for development, and $\alpha$ was varied from 0.001 to 30:

{{figure: reuters-alpha.svg | Notice the cliff to the right of α = 3. Micro- and macro-averaged F1 of multinomial Naive Bayes on Reuters as the smoothing constant α varies from 0.001 to 30, on a development split of the training stories (circles) and on the test stories with the full training set (squares). Both measures are best between α = 1 and α = 3 and collapse for larger values. The dotted line marks add-one smoothing.}}

On the development split, $\alpha = 3$ gave the best micro-F1 (0.862) and $\alpha = 1$ the best macro-F1 (0.748), with $\alpha = 3$ close behind (0.745). At $\alpha = 10$ and above both collapsed, macro-F1 falling to 0.351 at $\alpha = 10$. Values below 1 were worse and nearly flat, micro-F1 between 0.780 and 0.810.

A plausible cause of the collapse, which the experiment does not test, is that heavy smoothing flattens the small categories' term distributions toward uniform and erases their distinctive terms, leaving the prior against a small category to decide almost everything, as in the limit computed for the China/Japan example. The counts make the mechanism plausible for *grain*: at $\alpha = 10$ the added counts, $10 \times 18{,}135 = 181{,}350$, are 3.6 times the 49,744 real tokens of the grain stories but less than a third of the 630,274 tokens of the other stories (the site's arithmetic). The experiment shows the collapse, not its cause.

On the test stories, with the full training set, $\alpha = 3$ is also the best value for micro-F1: it rises from 0.835 to 0.874, and macro-F1 from 0.721 to 0.731. So the development split chose the value that was best on test for micro-F1, though for macro-F1 it preferred $\alpha = 1$, which is second on test. This is one split; no interval was computed. [[classification-evaluation|Evaluating Classifiers]] measures how far F1 varies across folds at $\alpha = 1$. The best value depends on the collection, its vocabulary size and its class sizes, so it is tuned rather than assumed. The other Reuters experiments of this collection keep $\alpha = 1$, so that their numbers stay comparable with this page's.

## Terms used on this page

- **Prior** $P(c)$: the probability of a class before the document is seen, estimated as $N_c/N$.
- **Maximum a posteriori (MAP) class**: the class with the highest probability given the document.
- **Event model**: the model of how a class generates a document; the multinomial model draws one term per position, the Bernoulli model one presence or absence per vocabulary term.
- **Conditional independence**: tokens independent of one another given the class.
- **Positional independence**: the same term distribution at every position of a document.
- **Maximum likelihood estimate**: the parameter values that make the training data most probable; here, relative frequencies.
- **Add-one (Laplace) smoothing**: adding 1 to every count; **add-$\alpha$ smoothing** adds a constant $\alpha > 0$.
- **Dirichlet distribution**: a density over distributions on a finite vocabulary; with every parameter 1 it is the uniform prior.
- **Log odds**: the difference of the two classes' log scores; positive means the first class wins.
- **Linear classifier**: a classifier that compares a weighted sum of the features with a threshold.
- **Vocabulary** $V$: the distinct terms of the training documents, $B$ in number.
- **Development split**: training documents held out to choose a parameter, so that the test documents are not used for it.

## Worked problems

Problem 1 is adapted from Manning, Raghavan and Schütze (2008), Exercise 13.9 (its multinomial parts, p. 284), with new documents. Problems 2 and 4 are adapted from Exercises 13.7 and 13.8 (p. 284) and posed on the China/Japan example. Problem 3 is the site's own. Problem 5 is adapted from Exercise 13.10 (pp. 284–285), with new words and probabilities. The script `tools/experiments/reuters/china_japan.py` checks the numbers of every problem; fractions are exact, and decimals are rounded as elsewhere on the page, to three decimal places, or to three significant figures for numbers below 0.01.

**Problem 1 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 13.9).** The training set has five documents. Three are in class *China*: *Taipei Taiwan*, *Taiwan Macao* and *Shanghai Shanghai*. Two are not: *Sapporo Osaka Osaka Taiwan* and *Japan Sapporo*. Estimate a multinomial Naive Bayes classifier with add-one smoothing, and classify the test document *Taiwan Taiwan Sapporo*. Only the parameters the test document needs have to be estimated.

*Solution.* Write $c$ for *China* and $\bar{c}$ for its complement. Three of the five documents are in $c$, so $\hat{P}(c) = 3/5$ and $\hat{P}(\bar{c}) = 2/5$. The vocabulary has seven terms (Taipei, Taiwan, Macao, Shanghai, Sapporo, Osaka, Japan), so $B = 7$. The documents of $c$ hold $2 + 2 + 2 = 6$ tokens, and those of $\bar{c}$ hold $4 + 2 = 6$, so both denominators are $6 + 7 = 13$. The test document needs only *Taiwan* and *Sapporo*:

| Term | $T_{ct}$ in $c$ | $\hat{P}(t \mid c)$ | $T_{ct}$ in $\bar{c}$ | $\hat{P}(t \mid \bar{c})$ |
|---|---|---|---|---|
| Taiwan | 2 | (2 + 1)/13 = 3/13 | 1 | (1 + 1)/13 = 2/13 |
| Sapporo | 0 | (0 + 1)/13 = 1/13 | 2 | (2 + 1)/13 = 3/13 |

The test document has *Taiwan* twice and *Sapporo* once:

$$\hat{P}(c \mid d) \propto \tfrac{3}{5} \cdot \left(\tfrac{3}{13}\right)^2 \cdot \tfrac{1}{13} = \tfrac{27}{10{,}985} = 0.00246, \qquad \hat{P}(\bar{c} \mid d) \propto \tfrac{2}{5} \cdot \left(\tfrac{2}{13}\right)^2 \cdot \tfrac{3}{13} = \tfrac{24}{10{,}985} = 0.00218.$$

The classifier assigns the document to *China*, narrowly. Normalizing, $\hat{P}(c \mid d) = 27/(27 + 24) = 9/17 = 0.529$, and the log odds are $\log(9/8) = 0.118$. The words alone point the other way. Each *Taiwan* is worth a factor $(3/13)/(2/13) = 3/2$ for *China* and the one *Sapporo* a factor $(1/13)/(3/13) = 1/3$, so the words give $(3/2)^2 \times 1/3 = 3/4$, log odds $-0.288$, and the prior's factor $3/2$ (log odds 0.405) tips the decision: $3/4 \times 3/2 = 9/8$. With equal priors the document would go to $\bar{c}$. The repeated *Shanghai* and *Osaka* change only the denominators; the Bernoulli model, which records presence alone, ignores them. [[bernoulli-naive-bayes|The Bernoulli Model and Why Naive Bayes Works]] works the exercise's Bernoulli parts.

**Problem 2 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 13.7).** The priors are estimated as the fraction of training documents in each class, not as the fraction of training tokens. Explain why.

*Solution.* The generative story chooses a class once for each document, in its first step, and then draws all the document's tokens from that class. The prior is therefore the probability that a document belongs to the class, and the maximum likelihood derivation on this page gives its estimate as $N_c/N$, a ratio of document counts. The fraction of tokens estimates a different quantity, the probability that a token picked at random from the collection lies in a document of the class. That quantity depends on how long each class's documents are. In the China/Japan example the two differ: *China* has 3 of 4 documents but 8 of 11 tokens, so the document prior gives a bias of $\log(3/1) = 1.099$ and a token prior would give $\log(8/3) = 0.981$. The decision would not change here (the log odds would be $0.799 - 1.099 + 0.981 = 0.681$), but a class with a few very long documents would be given a prior far above its share of the documents, and the classifier decides about documents.

**Problem 3.** In the China/Japan example, the test document has $n$ occurrences of *Chinese* and one each of *Tokyo* and *Japan*. Find every $n$ for which the classifier chooses *China*.

*Solution.* By the linear form, the log odds are the bias plus each term's weight times its count:

$$1.099 + 0.657\,n - 1.135 - 1.135 = 0.657\,n - 1.171.$$

This is positive exactly when $n > 1.171/0.657 = 1.78$. So the classifier chooses *China* for every $n \ge 2$ and *Japan* for $n = 0$ and $n = 1$. The values are $-1.171$, $-0.515$, $0.142$ and $0.799$ for $n = 0, 1, 2, 3$, computed from unrounded weights. One occurrence of *Chinese* is not enough to outweigh *Tokyo* and *Japan* even with the prior's help, and two are. Every further occurrence adds the same 0.657, so the log odds grow without bound in $n$, the credit for repeats that Lewis (1998, §5.2) calls the multinomial model's disadvantage.

**Problem 4 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 13.8).** The classification procedure of this page adds one log probability per token per class. If the document has $L_a$ tokens and $M_a$ distinct terms, that takes time proportional to $\lvert \mathbb{C} \rvert L_a$ after the tokens are extracted. Modify it to take time proportional to $L_a + \lvert \mathbb{C} \rvert M_a$.

*Solution.* Make one pass over the tokens and build a table of the count $\mathrm{tf}_{t,d}$ of each distinct term, which takes time proportional to $L_a$. Then, for each class, add $\mathrm{tf}_{t,d} \log \hat{P}(t \mid c)$ once for each distinct term, which takes time proportional to $M_a$ per class. The sums are unchanged, because a term occurring $\mathrm{tf}_{t,d}$ times contributed the same logarithm $\mathrm{tf}_{t,d}$ times; this is the grouping by term that produced the linear form. The test document of the China/Japan example has $L_a = 5$ tokens and $M_a = 3$ distinct terms. The original procedure performs $2 \times 5 = 10$ additions of log probabilities, and the modified one $2 \times 3 = 6$ multiplications and additions, for the same scores $-8.108$ and $-8.907$. The saving grows with how often a document repeats its terms.

**Problem 5 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 13.10).** Words are to be classified as English or not English. A source emits four words: *xfo* with probability 2/5 and *ucx* with probability 2/5, both not English, and *fox* with probability 1/10 and *cub* with probability 1/10, both English. The features are the letters b, c, f, o, u and x, treated as the terms of a multinomial model. The training set reflects the source exactly. An estimate that comes out as zero is replaced by 0.01, and no other estimate is changed. (i) Compute the priors and the letter probabilities. (ii) Classify the word *fox*. (iii) Classify *fox* again with a model that drops positional independence and estimates a separate letter distribution for each of the three positions.

*Solution.* (i) The priors are $P(\text{English}) = 1/10 + 1/10 = 1/5$ and $P(\text{not English}) = 4/5$. Within the English class, *fox* and *cub* are equally likely, so the class's letters are f, o, x, c, u, b in equal proportion. Within the other class, *xfo* and *ucx* are equally likely, giving x, f, o, u, c, x.

| Letter | $\hat{P}(\text{letter} \mid \text{English})$ | $\hat{P}(\text{letter} \mid \text{not English})$ |
|---|---|---|
| b | 1/6 | 0, replaced by 0.01 |
| c | 1/6 | 1/6 |
| f | 1/6 | 1/6 |
| o | 1/6 | 1/6 |
| u | 1/6 | 1/6 |
| x | 1/6 | 2/6 = 1/3 |

(ii) For *fox*, with letters f, o, x:

$$\text{English: } \tfrac{1}{5} \cdot \tfrac{1}{6} \cdot \tfrac{1}{6} \cdot \tfrac{1}{6} = \tfrac{1}{1080} = 0.000926, \qquad \text{not English: } \tfrac{4}{5} \cdot \tfrac{1}{6} \cdot \tfrac{1}{6} \cdot \tfrac{1}{3} = \tfrac{1}{135} = 0.00741.$$

The classifier says *fox* is not English, by a factor of 8, although *fox* is one of the two English words. Its letters f and o are as common in the non-English words as in the English ones, x is twice as common there, and the prior favors that class 4 to 1.

(iii) With a distribution for each position, the English class has f or c first, o or u second, and x or b third, each with probability 1/2. So $P(\textit{fox} \mid \text{English}) = (1/2)^3 = 1/8$, and the English score is $\tfrac{1}{5} \cdot \tfrac{1}{8} = 1/40 = 0.025$. In the other class the first letter is x or u, the second f or c, and the third o or x. Neither f first nor o second occurs, so each of those two probabilities is zero and is replaced by 0.01, while x third has probability 1/2. The score is $\tfrac{4}{5} \times 0.01^2 \times \tfrac{1}{2} = 4 \times 10^{-5}$. The classifier now says English, by a factor of exactly 625. Here position carries the information: f and o are common in the non-English words but never in the places where *fox* has them. Positional independence threw that away. The size of the margin, though, is set by the replacement value: with 0.001 in place of 0.01 the factor would be 62,500. For documents, with thousands of positions and little regularity in what appears where, the positional model would have far too many parameters to estimate, which is one of the textbook's two reasons for pooling the positions; the other, that position by itself carries no information about the class (§13.4, p. 267), is the one this example contradicts.

## Where counts are sparse, smoothing decides

Naive Bayes is Bayes' rule with a generative story in which each token is drawn independently given the class. Its estimates are counts, divided, and in log space it is a linear classifier whose weights read as votes. Where the counts are large, they decide: 781 occurrences of *wheat* in grain stories give it a weight that one occurrence in a story can carry past the prior. Where the counts are small or zero, the decision rests on what the classifier assumes in their place. An unsmoothed zero vetoes a class; add-one smoothing, the posterior mean under a uniform prior, reverses the China/Japan decision; the constant $\alpha$ moves it again, and in the limit leaves only the class prior; a term seen only in grain stories gets a weight set by the logarithm of its count plus a constant of the smoothing; and on Reuters, with 7,769 training stories, the choice between $\alpha = 1$ and $\alpha = 3$ moves micro-F1 from 0.835 to 0.874. Smoothing is the classifier's stated belief about the terms it has not seen in a class, and it is a parameter to be chosen on held-out data, not a fixed repair.

The multinomial model counts every occurrence of a term and ignores the terms a document lacks. [[bernoulli-naive-bayes|The Bernoulli Model and Why Naive Bayes Works]] sets out the event model that records only which terms a document contains, shows that it reverses the China/Japan decision, and explains why a classifier built on a false independence assumption still picks the right class while its probabilities, measured on Reuters, are badly calibrated. [[feature-selection|Feature Selection]] keeps the terms that depart most from independence of the class and finds that mutual information's choices hurt the multinomial model and traces the dip to negatively associated terms. [[classification-evaluation|Evaluating Classifiers]] measures these classifiers and moves their threshold, and [[choosing-priors|Choosing a Prior]] treats the choice of a smoothing prior's strength as a question in its own right.

## References

- Bishop, C. M. (2006). *Pattern Recognition and Machine Learning*. Springer. Section 2.2, "Multinomial Variables" (eqs. 2.30–2.33, pp. 74–76), Section 2.2.1, "The Dirichlet distribution" (eqs. 2.37–2.41, pp. 76–77), and Appendix B, "Dirichlet" (eqs. B.16–B.20, p. 687).
- Chen, S. F., and Goodman, J. (1998). An empirical study of smoothing techniques for language modeling. Technical Report TR-10-98, Center for Research in Computing Technology, Harvard University. Section 2.1, "Additive smoothing" (pp. 9–10).
- Jeffreys, H. (1948). *Theory of Probability* (2nd ed.). Clarendon Press. Cited from Chen and Goodman (1998, §2.1).
- Johnson, W. E. (1932). Probability: deductive and inductive problems. *Mind*, 41, 421–423. Cited from Chen and Goodman (1998, §2.1).
- Lewis, D. D. (1998). Naive (Bayes) at forty: The independence assumption in information retrieval. In *Machine Learning: ECML-98*, Lecture Notes in Computer Science 1398, 4–15. Springer.
- Lidstone, G. J. (1920). Note on the general case of the Bayes–Laplace formula for inductive or a posteriori probabilities. *Transactions of the Faculty of Actuaries*, 8, 182–192. Cited from Chen and Goodman (1998, §2.1).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §13.2 (pp. 258–262), §13.4 (pp. 265–270), §14.4 (pp. 301–303) and Exercises 13.7–13.10 (pp. 284–285). Cambridge University Press. Online edition (2009); page, equation and exercise numbers follow it.
