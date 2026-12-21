---
title: The Bernoulli Model and Why Naive Bayes Works
summary: The second event model for Naive Bayes, which records only which terms a document contains and which it lacks. Its generative story and estimates, derived as maximum likelihood; the China/Japan example, where it disagrees with the multinomial model; its log odds as a linear classifier whose weights are the Binary Independence Model's; the two models on Reuters as the vocabulary grows, beside the textbook's and McCallum and Nigam's comparisons; when overcounted evidence leaves a decision unchanged and when it reverses it; the poor calibration of Naive Bayes probabilities, measured on Reuters, and recalibration; known biases and stronger classifiers; four worked problems.
tags: information retrieval, text classification, Naive Bayes, probabilistic models
parent: text-classification
---

The Bernoulli Naive Bayes model records which terms a document contains and lacks, estimating a term's class probability as $(N_{ct} + 1)/(N_c + 2)$; in its log odds, present terms get the Binary Independence Model's weights. On the China/Japan example it counts *Chinese* once and chooses *Japan* (0.191 for *China*; multinomial, 0.690). On the ten largest Reuters-21578 categories, with terms chosen by mutual information, it is best with 10 to 20 terms and falls to 0.648 micro-F1 with all 18,135 (multinomial: 0.835). Overcounted evidence can reverse a decision only where it conflicts with the rest, and always pushes probabilities toward 0 or 1. Multinomial probabilities of 0.999 to 0.999999 on Reuters were right 44.9 percent of the time. Limits: one collection; the causes of the Bernoulli model's decline and of the miscalibration are untested.

A test document reads *Chinese Chinese Chinese Tokyo Japan*. The multinomial Naive Bayes classifier of [[naive-bayes|Naive Bayes Classification]], trained on the four short documents of the textbook's China/Japan example, assigns it to *China* with probability 0.690. Three occurrences of *Chinese*, with help from the prior, outvote one each of *Tokyo* and *Japan*. That decision rests on two choices the model makes about documents. A word that occurs three times counts three times, and the words a document lacks count for nothing. The Bernoulli model makes both choices the other way, and it assigns the same document to *Japan*.

Naive Bayes needs a story of how a class generates a document, called its **event model**, and the story fixes what counts as evidence. The **multinomial** model draws a document's tokens one at a time from the class's distribution over the vocabulary, so a repeated word counts each time it occurs. The **Bernoulli** model, also called the multivariate Bernoulli model, flips one coin per vocabulary term and puts the term in the document if its coin comes up heads. It records which terms are present and also which are absent. As Manning, Raghavan and Schütze (2008, §13.4, p. 265) put it, "A critical step in solving a text classification problem is to choose the document representation." The two event models are two such representations of the same documents.

This page assumes the multinomial model, its smoothing and the China/Japan example as [[naive-bayes|Naive Bayes Classification]] presents them, and the term weight of the [[binary-independence-model|Binary Independence Model]]. It is the home of the Bernoulli event model and its estimates, the comparison of the two event models, the reasons Naive Bayes classifies well on a false independence assumption, and the calibration of its probabilities on Reuters. It follows Manning, Raghavan and Schütze (2008, §§13.3–13.4, pp. 263–270, and §13.5, pp. 271–275), McCallum and Nigam (1998) and Domingos and Pazzani (1997). The China/Japan numbers come from `tools/experiments/reuters/china_japan.py`, the Reuters numbers from `tools/experiments/reuters/reuters_more.py` (Reuters-21578 as distributed with NLTK 3.10.4, Python 3.11), and the figures from `tools/figures/bernoulli-naive-bayes.py`.

## The Bernoulli model: one coin per vocabulary term

The Bernoulli model generates a document of class $c$ by visiting every term of the vocabulary once (Manning, Raghavan and Schütze, 2008, §13.4, pp. 265–268). For each term $t$ it flips a coin that comes up heads with probability $P(t \mid c)$ and includes $t$ in the document if it does. The document is the set of terms that came up heads. How often a term occurs, and in what order, is not part of the model; the class itself is chosen first, with probability $P(c)$, as in the multinomial model.

For each class $c$ and each term $t$ of the vocabulary $V$ the model therefore has one parameter, $P(t \mid c)$, the probability that a document of class $c$ contains $t$ at least once. A document's probability given the class is a product over the *whole vocabulary*, one factor per coin:

$$P(d \mid c) = \prod_{t \in V} \begin{cases} P(t \mid c) & \text{if } t \in d, \\ 1 - P(t \mid c) & \text{if } t \notin d. \end{cases}$$

The product treats the coins as independent given the class. That is the Naive Bayes conditional independence assumption in its Bernoulli form, Manning, Raghavan and Schütze's Eq. 13.14 (§13.4, p. 266). Without it the model would need one parameter for each combination of term values and class, a number exponential in $\lvert V \rvert$; with it, one per term and class suffices (§13.4, pp. 265–268).

The parameters are estimated from document counts, smoothed by adding one to each of the coin's two outcomes (§13.3, Figure 13.3, p. 263):

$$\hat{P}(t \mid c) = \frac{N_{ct} + 1}{N_c + 2},$$

where $N_{ct}$ is the number of training documents of class $c$ that contain $t$ and $N_c$ is the number of training documents of class $c$. The prior is estimated as in the multinomial model, $\hat{P}(c) = N_c / N$ for $N$ training documents, since the first step of the story, choosing the class, is the same. A term's estimate counts documents, not tokens: in the China/Japan example *Chinese* occurs five times in the three *China* training documents, but it is in three documents, so $N_{ct} = 3$.

### Where the estimates come from

Without the added counts, the estimate is the fraction $N_{ct}/N_c$ of the class's documents that contain the term, and it is the [[maximum-likelihood-estimation|maximum likelihood estimate]]. The idea: each term's coin is flipped once for every training document of the class, and the coins of different terms are independent, so each coin can be estimated by itself. The value that makes a coin's observed flips most probable is its fraction of heads.

**The formal version.** Fix a class $c$ and a term $t$, and write $p = P(t \mid c)$. Among the $N_c$ training documents of the class, $N_{ct}$ contain the term and $N_c - N_{ct}$ do not. Under the model each document contributes a factor $p$ or $1 - p$ for this term, independently of the other documents and of the other terms. The part of the training set's probability that involves $p$ is therefore

$$L(p) = p^{\,N_{ct}} (1 - p)^{\,N_c - N_{ct}}, \qquad \log L(p) = N_{ct} \log p + (N_c - N_{ct}) \log (1 - p).$$

No constraint links $p$ to any other parameter, so no Lagrange multiplier is needed, unlike the multinomial derivation in [[naive-bayes|Naive Bayes Classification]], where a class's term probabilities had to sum to 1. For $0 < N_{ct} < N_c$, setting the derivative to zero gives

$$\frac{d}{dp} \log L(p) = \frac{N_{ct}}{p} - \frac{N_c - N_{ct}}{1 - p} = 0 \;\Longrightarrow\; N_{ct}(1 - p) = (N_c - N_{ct})\,p \;\Longrightarrow\; \hat{p} = \frac{N_{ct}}{N_c}.$$

The second derivative, $-N_{ct}/p^2 - (N_c - N_{ct})/(1 - p)^2$, is negative for $0 < p < 1$, so this is the maximum. When $N_{ct} = 0$ the function is $(1 - p)^{N_c}$, largest at $p = 0$, and when $N_{ct} = N_c$ it is $p^{N_c}$, largest at $p = 1$; both agree with the formula. `tools/experiments/reuters/china_japan.py` checks the maximum on a grid of 999 values of $p$ for five pairs of counts.

The check on the running example shows why the estimate cannot be used as it stands. All three *China* training documents contain *Chinese*, so the unsmoothed estimate is $3/3 = 1$, and the factor $1 - \hat{p}$ for a *China* document lacking *Chinese* is 0: every such document would be ruled out of the class, whatever else it contains. A term in no training document of a class gets $\hat{p} = 0$ and rules out the class for every document that contains it. The multinomial estimates fail the same way for unseen terms; the Bernoulli model adds the failure at the other end, for terms seen in every document.

**Smoothing as a posterior mean.** The smoothed estimate is the two-outcome case of the posterior mean derived in [[naive-bayes|Naive Bayes Classification]]. A coin has $B = 2$ outcomes, with counts $N_{ct}$ and $N_c - N_{ct}$. Under a uniform prior on $p$, the posterior mean of an outcome's probability is its count plus one, divided by the total count plus the number of outcomes, which gives $(N_{ct} + 1)/(N_c + 2)$; Manning, Raghavan and Schütze (2008, Figure 13.3, p. 263) describe the estimate as add-one smoothing with $B = 2$. [[probability-for-information-retrieval|Probability for Information Retrieval]] derives the same estimate directly as the mean of a Beta posterior. For *Chinese* in *China* it gives $4/5 = 0.8$ in place of 1.

**The same representation as the BIM.** The Bernoulli model is the document representation of the [[binary-independence-model|Binary Independence Model]], which Manning, Raghavan and Schütze (2008, §11.3, pp. 222–223) call "exactly the same as the multivariate Bernoulli Naive Bayes model". The BIM's probabilities $p_t$ and $u_t$ are Bernoulli parameters for the relevant and nonrelevant classes. The section on the linear form below shows that the two share their term weights as well.

## Where the two models disagree: the China/Japan example

The China/Japan example of Manning, Raghavan and Schütze (2008, Table 13.1, p. 261, and Example 13.2, p. 264) has three training documents of class *China* (*Chinese Beijing Chinese*, *Chinese Chinese Shanghai*, *Chinese Macao*), one of class *Japan* (*Tokyo Japan Chinese*), and the test document *Chinese Chinese Chinese Tokyo Japan*. The multinomial model assigns the test document to *China*. The Bernoulli model counts documents, so its estimates $(N_{ct} + 1)/(N_c + 2)$, with $N_c = 3$ for *China* and $N_c = 1$ for *Japan*, are:

| Term | China: $N_{ct}$ and estimate | Japan: $N_{ct}$ and estimate | In test? |
|---|---|---|---|
| Chinese | 3, 4/5 = 0.8 | 1, 2/3 | yes |
| Japan | 0, 1/5 = 0.2 | 1, 2/3 | yes |
| Tokyo | 0, 1/5 = 0.2 | 1, 2/3 | yes |
| Beijing | 1, 2/5 = 0.4 | 0, 1/3 | no |
| Macao | 1, 2/5 = 0.4 | 0, 1/3 | no |
| Shanghai | 1, 2/5 = 0.4 | 0, 1/3 | no |

**Example (reading the decision off the table).** The Bernoulli model chooses *Japan*, and the rows for the three terms of the test document already show why. *Chinese* is only slightly more likely in *China* (0.8 against 2/3), while *Tokyo* and *Japan* are far less likely there (0.2 against 2/3). With priors 3/4 and 1/4, the two scores are

$$\hat{P}(\textit{China} \mid d) \propto \tfrac{3}{4} \times 0.8 \times 0.2 \times 0.2 \times (1 - 0.4)^3 \approx 0.005,$$

$$\hat{P}(\textit{Japan} \mid d) \propto \tfrac{1}{4} \times \left(\tfrac{2}{3}\right)^3 \times \left(1 - \tfrac{1}{3}\right)^3 \approx 0.022,$$

as in the text's Example 13.2. The same calculation in natural logarithms, one row per coin, shows where the decision comes from (computed by `tools/experiments/reuters/china_japan.py`, rounded to three decimals):

| Factor | China | Japan | Difference, China − Japan |
|---|---|---|---|
| Prior | log 0.75 = −0.288 | log 0.25 = −1.386 | +1.099 |
| Chinese present | log 0.8 = −0.223 | log 2/3 = −0.405 | +0.182 |
| Tokyo present | log 0.2 = −1.609 | −0.405 | −1.204 |
| Japan present | −1.609 | −0.405 | −1.204 |
| Beijing absent | log 0.6 = −0.511 | log 2/3 = −0.405 | −0.105 |
| Macao absent | −0.511 | −0.405 | −0.105 |
| Shanghai absent | −0.511 | −0.405 | −0.105 |
| Total | −5.262 | −3.819 | −1.443 |

The log odds for *China* are −1.443, and normalizing the two scores gives $\hat{P}(\textit{China} \mid d) = 0.191$, against 0.690 under the multinomial model. The decisive difference is that the Bernoulli model counts *Chinese* once. In the multinomial model its three occurrences multiplied the odds for *China* by $(27/14)^3 \approx 7.2$. Here its single presence multiplies them by $0.8/(2/3) = 1.2$, a log contribution of 0.182. That is far too little to offset *Tokyo* and *Japan*, each of which is in the one *Japan* document and in none of the *China* documents and costs *China* 1.204.

**Example (misreading: "the absences decide the case").** They do not. The model counts absences: *Beijing*, *Macao* and *Shanghai* each appear in a *China* document, so their absence from the test document counts against *China*, 0.105 each. But the decision is *Japan* even without them. Leaving out the absent terms, the scores are 0.024 for *China* and 0.074 for *Japan*. The case turns on repetition, which the Bernoulli model ignores. In Problem 1 below the absences pull the other way, toward *China*, and still do not reverse the decision.

Which model is right depends on whether repetition and absence carry information in the collection at hand. McCallum and Nigam (1998, section on the multinomial model) give a case where repetition does. Their tokenizer maps every string of digits to one token, and every Reuters article is dated, so every article contains that token and its presence tells the Bernoulli model nothing. Articles about earnings, however, contain many more numbers than others, which only a model that counts occurrences can use.

## The linear form, and the BIM's term weights

The multinomial model's log odds are a weighted sum of term counts, as [[naive-bayes|Naive Bayes Classification]] shows. The Bernoulli model's log odds have the same shape, with presence in place of counts, and the shape connects the classifier to retrieval. The plan: taking logarithms splits the score into a part that is the same for every document and a sum over the terms the document contains.

**The formal version.** For two classes $c$ and $\bar{c}$, let $x_t = 1$ if term $t$ is in the document and 0 otherwise, and write $p_t = \hat{P}(t \mid c)$ and $u_t = \hat{P}(t \mid \bar{c})$. Each coin's factor can be written without cases as $p_t^{x_t} (1 - p_t)^{1 - x_t}$, so

$$\log P(d \mid c) = \sum_{t \in V} \Big[ x_t \log p_t + (1 - x_t) \log (1 - p_t) \Big] = \sum_{t \in V} \log (1 - p_t) + \sum_{t \in V} x_t \log \frac{p_t}{1 - p_t}.$$

The first sum does not depend on the document. Subtracting the same expression for $\bar{c}$ and adding the log of the prior ratio gives the log odds:

$$\log \frac{\hat{P}(c \mid d)}{\hat{P}(\bar{c} \mid d)} = \underbrace{\log \frac{\hat{P}(c)}{\hat{P}(\bar{c})} + \sum_{t \in V} \log \frac{1 - p_t}{1 - u_t}}_{\text{constant}} + \sum_{t \in d} \log \frac{p_t (1 - u_t)}{u_t (1 - p_t)}.$$

In words: start from the log odds of a document that contains no term at all, then add one **presence weight** for each term the document contains. The presence weight $\log \frac{p_t (1 - u_t)}{u_t (1 - p_t)}$ is the term weight $c_t$ of the [[binary-independence-model|Binary Independence Model]], with class $c$ in the role of "relevant". The BIM ranks documents by the sum of these weights over the query terms they contain, and it assumes that terms outside the query are equally likely in relevant and nonrelevant documents, which makes their weights zero. Bernoulli Naive Bayes sums the weights over every vocabulary term the document contains, adds the constant, and compares the total with zero. The two are one model put to two uses. A ranking compares documents with each other, so it can drop the constant; a decision compares one document's log odds with zero, so it cannot.

**The check on the running example.** The constant is the prior's $\log 3 = 1.099$ plus $\sum_t \log \frac{1 - p_t}{1 - u_t}$ over all six terms: $-0.511$ for *Chinese*, $-0.105$ for each of the three cities, and $+0.875$ for each of *Tokyo* and *Japan*, 2.023 in total. The presence weights are:

| Term | Presence weight $\log \frac{p_t(1 - u_t)}{u_t(1 - p_t)}$ |
|---|---|
| Chinese | 0.693 |
| Beijing, Macao, Shanghai | 0.288 |
| Tokyo, Japan | −2.079 |

The test document contains *Chinese*, *Tokyo* and *Japan*, so its log odds are $2.023 + 0.693 - 2.079 - 2.079 = -1.443$ (summed before rounding), as in the table of the previous section. `tools/experiments/reuters/china_japan.py` recomputes the products directly for all 64 possible documents over the six terms and finds the linear form equal to them in every case.

**Where the absences went.** In the linear form every absent term's factor sits in the constant, and a present term's weight removes its absence factor and adds its presence factor. The constant is the same for every document, so the absences shift the threshold that the sum of presence weights must clear, for all documents alike. With a large vocabulary the constant holds a term for every word, and almost every word is absent from any given document. A Reuters training story has a median of 38 distinct terms after processing, so with all 18,135 terms of the training vocabulary such a story is scored on about 18,100 absences (the site's arithmetic from the script's counts). This suggests, as the site's hypothesis, one way a large vocabulary can hurt the Bernoulli model. The Reuters experiment in the next section shows the loss of accuracy; it does not isolate this cause.

## The two models on Reuters as the vocabulary grows

The toy example shows that the two models can disagree; a collection is needed to say which one to use. Manning, Raghavan and Schütze (2008, §13.5, pp. 271–272) expect the Bernoulli model to need fewer terms. It is "particularly sensitive to noise features", terms that raise the error on new data when added, and it "requires some form of feature selection or else its accuracy will be low". Their experiment on Reuters-RCV1 trained on the first 100,000 documents, tested on the next 100,000 and averaged over five classes (§13.5.1, Figure 13.8, pp. 274–275). Against all 132,776 features, feature selection by mutual information raised F1 by about 0.1 for the multinomial model and by more than 0.2 for the Bernoulli model. The Bernoulli model peaked at ten features, where it beat the multinomial model; the multinomial model peaked at 100 and recovered somewhat with all features.

McCallum and Nigam (1998) compared the two event models on five collections and found the multinomial model "almost uniformly better" (Conclusions), reducing error by an average of 27 percent and sometimes by more than 50 percent. The pattern by vocabulary size held for most but not all of the five (Results, Figures 1–6). On the Yahoo science pages the multinomial model reached 54 percent accuracy at 1,000 words and the Bernoulli model 41 percent at 200; on the Industry Sector pages, 74 percent at 20,000 words against 46 percent at 1,000. On Newsgroups both did best with the full vocabulary, at 85 and 74 percent. On WebKB the Bernoulli model was marginally ahead, 87 percent at 100 words against 86 percent at 5,000. On ten Reuters categories its best precision-recall breakeven point was on average 4.8 points below the multinomial model's, and it fell off rapidly as the vocabulary grew, where the multinomial model's performance was more even.

**Example (which model gains from a larger vocabulary).** On Reuters-21578, as the number $k$ of terms each category's classifier keeps grows from 10 to all 18,135, the Bernoulli model loses (0.800 to 0.648 micro-F1) and the multinomial model ends higher than it began (0.781 to 0.835). The setting is that of [[naive-bayes|Naive Bayes Classification]]: the ten largest categories, the standard split of 7,769 training and 3,019 test stories, one binary classifier per category with add-one smoothing, and for each category the top $k$ terms by mutual information on the training stories ([[feature-selection|Feature Selection]]):

{{figure: vocabulary-size.svg | Notice that the two curves cross. Micro- and macro-averaged F1 of multinomial (circles, solid) and Bernoulli (squares, dashed) Naive Bayes on the Reuters test stories as the number of features per category grows on a log scale; the rightmost points use all 18,135 terms. The Bernoulli model is best with 10 to 20 features. Its macro-F1 falls at every larger size, to 0.396 with the full vocabulary; its micro-F1 falls to 0.629 at 5,000 and 10,000 features and ends at 0.648 with all 18,135 terms. The multinomial model dips between 50 and 100 features and is best with all of them.}}

The table gives selected sizes; the figure has all of them.

| Features per category | Bernoulli micro / macro F1 | Multinomial micro / macro F1 |
|---|---|---|
| 10 | 0.800 / 0.713 | 0.781 / 0.686 |
| 50 | 0.789 / 0.679 | 0.680 / 0.557 |
| 100 | 0.765 / 0.643 | 0.676 / 0.548 |
| 500 | 0.673 / 0.536 | 0.710 / 0.576 |
| 1,000 | 0.664 / 0.530 | 0.735 / 0.602 |
| 5,000 | 0.629 / 0.468 | 0.779 / 0.650 |
| All 18,135 | 0.648 / 0.396 | 0.835 / 0.721 |

The Bernoulli half of the textbook's expectation holds on Reuters-21578. The model is best with the smallest feature sets, and its macro-F1 falls at every step after 10. At every size from 10 to 200 features it beats the multinomial model with the same features on both averages, at 50 features by 0.789 against 0.680 micro-F1. The textbook's RCV1 result for the multinomial model, a gain of about 0.1 from selection, does not carry over. With all 18,135 terms the multinomial model reaches 0.835 micro-F1 and 0.721 macro-F1, higher on micro-F1 than any Bernoulli setting and higher on both averages than any of its own selected sets. Its curve falls from 0.781 micro-F1 at 10 features to 0.676 at 100 before rising, and [[feature-selection|Feature Selection]] traces that dip to the negatively associated terms that mutual information selects. With features chosen by the χ² statistic instead, the Bernoulli model's best result is 0.817 micro-F1 and 0.729 macro-F1, at 10 features: above the full multinomial model's 0.721 on macro-F1 and below its 0.835 on micro-F1.

**Why the two models part.** The sources give different reasons, and none was tested on these runs. Manning, Raghavan and Schütze (2008, §13.5.1, p. 275) explain the multinomial model's recovery by its use of occurrence counts, which lets it exploit "a larger number of features than the Bernoulli model"; their summary (Table 13.3, p. 268) has the Bernoulli model working best with short documents and few features. They add that ignoring counts makes the Bernoulli model err on long documents: it "may assign an entire book to the class China because of a single occurrence of the term China" (§13.3, p. 264). McCallum and Nigam (1998, Discussion) argue that a word is more likely to occur in a long document whatever its class, so the Bernoulli model should fit poorly where document lengths vary widely. They leave the test of that hypothesis to future work. They also reject the argument that counting absent words is an advantage of the Bernoulli model. The multinomial model, they argue, encodes the same information in its distributions: when a class's most probable word is missing, the document's other words are less probable in that class. The site's hypothesis from the linear form, that thousands of absences move the threshold, is a third candidate. Measuring the length of the misclassified Reuters stories, or the size of each category's constant, would help separate them.

## Why Naive Bayes classifies well on a false assumption

Both event models assume that terms occur independently given the class, and for text the assumption is false. Manning, Raghavan and Schütze (2008, §13.4, pp. 268–269) give *hong* and *kong*, and *london* and *english*, as "highly dependent terms", and note that the multinomial model also assumes the position of a word carries no information. Yet the same authors conclude that Naive Bayes's "classification decisions are surprisingly good" and sum it up: "NB classifiers estimate badly, but often classify well" (p. 269). The explanation is in what a decision requires.

**A decision needs only the right winner.** A classifier is correct on a document if the true class receives the highest score; the scores need not be accurate probabilities. Domingos and Pazzani (1997) make this exact for two classes under **zero-one loss**, the loss that counts only whether the chosen class is correct. Their Theorem 1 (§5, p. 113) states that the classifier is optimal for an example if and only if it picks the class whose true probability is at least $\tfrac12$. In symbols, with $p$ the true probability of class $+$ and with $r$ and $s$ the classifier's scores for $+$ and $-$, the condition is that $p \ge \tfrac12$ and $r \ge s$, or $p \le \tfrac12$ and $r \le s$. Its probability estimates, by contrast, are optimal under squared-error loss only where the independence assumption holds, and the authors show that this region is "a second-order infinitesimal fraction" of the region of zero-one optimality (p. 114). So the classifier "can be optimal under zero-one loss ... even when this assumption is violated by a wide margin" (abstract), and they prove it optimal for learning conjunctions and disjunctions, which violate it (§6.2, Theorems 7 and 8). It is not optimal for every concept: their Theorem 5 (§6.1) excludes m-of-n concepts.

**Overcounted evidence.** Dependent words that indicate a class are counted as independent evidence, so evidence they share is counted more than once. When *hong* and *kong* both appear, a classifier that treats them as independent adds both weights, though the second word adds little once the first is known. What overcounting does to a decision can be derived. Take two classes and write the true log odds of a document as $b + w$, where $w \ne 0$ is the log likelihood ratio of one piece of evidence and $b$ collects everything else, the prior included. A classifier that counts the evidence $k \ge 2$ times computes $b + k w$ instead.

- If $b$ is zero or has the same sign as $w$, both sums have the sign of $w$, so the decision is unchanged, and the overcounted sum is farther from zero, so the reported probability is more extreme than the true one.
- If $b$ and $w$ have opposite signs, the overcounted sum moves toward the side $w$ favors, and, ties aside, the decision reverses exactly when $\lvert w \rvert < \lvert b \rvert < k \lvert w \rvert$, the band where one count of the evidence loses to the rest and $k$ counts win.

Overcounting therefore changes a decision only when the overcounted evidence and the rest of the evidence point opposite ways, and then only inside that band; it changes the probability whenever $w \ne 0$. The prior is part of $b$, so a document falls under the first case only when its other evidence, prior included, already favors the side its correlated words favor. For a small category the prior counts against every document, and the first case cannot be taken for granted.

**Example (a duplicated feature).** Take one binary feature $x$ with $P(x = 1 \mid c) = 0.8$ and $P(x = 1 \mid \bar{c}) = 0.4$. Observing $x = 1$ multiplies the odds of $c$ by $0.8/0.4 = 2$, so $w = \log 2 = 0.693$. Suppose the data hold $k$ copies of the feature that always agree, as *hong* and *kong* nearly do. The copies carry no more information than one, so the true log odds given that all are 1 are $b + 0.693$, and Naive Bayes computes $b + 0.693k$.

- With equal priors, $b = 0$. The true posterior probability of $c$ is $2/3 = 0.667$. Naive Bayes reports $2^k/(2^k + 1)$: 0.800 for two copies, 0.889 for three and 0.999 for ten. The decision is right for every $k$, and the probability is always overstated.
- With a prior against the class, $b = -1$, the true log odds are $-1 + 0.693 = -0.307$ and the correct decision is $\bar{c}$, with $P(c \mid x) = 0.424$. With two copies Naive Bayes computes $-1 + 1.386 = 0.386$, reports 0.595, and decides $c$: here $0.693 < 1 < 1.386$, inside the band.

`tools/experiments/reuters/china_japan.py` checks the first case on a grid of priors $b$ from −3 to 3 in steps of 0.1 and copy counts from 2 to 10: every decision that the copies change has $b < 0$, the prior opposing the evidence. Domingos and Pazzani (1997, §4, pp. 111–112) analyze the same situation with equal priors and a third, independent attribute in the role of $b$. With one attribute duplicated, the classifier disagrees with the optimal decision "only in the two narrow regions" between two decision curves. Rennie, Shih, Teevan and Karger (2003, §3.2) give a text case inside the band. They suppose that *Boston* is as common in Boston documents as *San Francisco* is in San Francisco documents, and that *San* and *Francisco* rarely appear apart. The multinomial model then counts each occurrence of the second city's name twice, and a document with five occurrences of *Boston* and three of *San Francisco* is labeled "San Francisco". (Connecting these two cases to the band is the site's synthesis.)

## The probabilities are poorly calibrated

Overcounting moves a reported probability away from the true one even when the decision survives, as the duplicated feature shows, and Naive Bayes probabilities on real text are extreme. Manning, Raghavan and Schütze (2008, §13.4, p. 269) illustrate the pattern with a constructed case in which true probabilities of 0.6 and 0.4 become estimates of 0.99 and 0.01. They observe: "The winning class in NB classification usually has a much larger probability than the other classes and the estimates diverge very significantly from the true probabilities." A classifier is **calibrated** when, among the documents it gives probability about $q$, a fraction about $q$ are in the class.

**Example (what a reported 0.999 means).** On Reuters, when a multinomial Naive Bayes category classifier reports a probability between 0.999 and 0.999999 that a test story belongs to its category, the story belongs 44.9 percent of the time; the face value says at least 99.9 percent. The ten category classifiers, each trained with all 18,135 terms and add-one smoothing, produced a posterior probability for each of the 3,019 test stories, 30,190 probabilities in all. Grouping them by the probability reported and counting how many stories in each group are actually in the category:

{{figure: calibration.svg | Notice that in every group above 0.1 the bar falls far short of its diamond. This is the calibration of multinomial Naive Bayes on Reuters. The 30,190 posterior probabilities (ten categories times 3,019 test stories) are grouped by the value Naive Bayes reported. Bars show the share of each group's stories actually in the category, diamonds the average probability reported, and n the group's size. For a calibrated classifier the bars would reach the diamonds. Of the stories given 0.9 to 0.999, only 20 percent are in the category; of those given 0.999 to 1 − 10⁻⁶, 45 percent.}}

Of the 30,190 probabilities, 96.5 percent are below 0.001 or above 0.999. Of the 2,866 above $1 - 10^{-6}$, 85.5 percent belong to stories actually in the category; of the 314 between 0.999 and $1 - 10^{-6}$, only 44.9 percent do. The error runs both ways: of the 886 probabilities between $10^{-6}$ and 0.001, whose average is about 0.0001, 2.9 percent belong to stories in the category. The reported values are pushed toward 0 and 1. The order still carries information: across the eight groups of the figure, from the lowest reported probabilities to the highest, the share of stories in the category rises at every step, from 0.002 to 0.855. A higher score means a likelier member; the value of the score does not say how likely.

Two explanations are in the literature, and this experiment tests neither. Niculescu-Mizil and Caruana (2005, §4) attribute the push toward 0 and 1 to the independence assumption, whose mechanism the duplicated feature above shows in a constructed case. Their evidence is eight binary classification problems, none of them text (§3). Bennett (2000), as Manning, Raghavan and Schütze (2008, §13.7, p. 286) report, attributes it to the effect of document length.

**When the values matter.** Platt (1999, §1) names two uses that need calibrated probabilities: decisions made with a utility model, and classifiers whose outputs are combined into a larger decision. A third is the decision threshold. Naive Bayes decides at log odds 0, which is probability 0.5, and for *grain* on Reuters that threshold is far from the best one. [[classification-evaluation|Evaluating Classifiers]] shows that a threshold of 17.7 on the log odds, chosen on a development split, raises the *grain* classifier's test F1 from 0.710 to 0.807.

**Recalibration.** The usual repair fits, on held-out data, an increasing function that maps each score to the observed share of positives among documents with that score (Niculescu-Mizil and Caruana, 2005, §2). Platt (1999) fits a sigmoid, a [[logistic-regression|logistic curve]] in the score; this is known as Platt scaling. Isotonic regression, which Zadrozny and Elkan (2002) used, fits any non-decreasing function, and the pair-adjacent violators algorithm finds a step function (Niculescu-Mizil and Caruana, 2005, §2.2). For Naive Bayes, Niculescu-Mizil and Caruana found that "a sigmoid is not the right transformation" and isotonic regression "a better choice" (§4), with isotonic regression ahead when there is more calibration data (§5). Because the fitted function never decreases, recalibration changes the reported probabilities without reversing the order of any two documents. A sigmoid with a positive slope is strictly increasing and keeps the ranking exactly; a step function can merge neighboring scores into ties. Neither method was run on the Reuters scores. [[binary-classification-metrics|Binary Classification Metrics]] treats calibration and reliability diagrams on a medical dataset, and [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]] measures calibration with proper scores.

## Few parameters, known biases and stronger classifiers

**Few parameters.** The independence assumption reduces the parameters from a number at least exponential in the vocabulary size to one per term and class (Manning, Raghavan and Schütze, 2008, §13.4, pp. 265–268). The same authors note that weaker models "are often preferable when limited training data are available" (§13.5, p. 272), a point they develop as the bias-variance trade-off. Domingos and Pazzani (1997, abstract) report studies in artificial domains in which the classifier often outperforms more powerful ones "for common training set sizes and numbers of attributes". Ng and Jordan (2001), as Manning, Raghavan and Schütze (2008, §13.7, p. 286) report, show that Naive Bayes is "sometimes (although rarely)" better than discriminative methods because it reaches its optimal error rate more quickly.

**Known biases.** Rennie, Shih, Teevan and Karger (2003) trace two systematic errors in multinomial Naive Bayes for text. First, when one class has more training examples than another, the classifier "selects poor weights for the decision boundary" (§1), an effect they call skewed data bias (§3.1). Second, classes whose words are more dependent get larger weights, through the overcounting described above, so that the classifier "gives more influence to classes that most violate the independence assumption" (§3.2). Their corrections are to estimate each class's weights from the documents of all other classes (complement Naive Bayes), to normalize the weights, and to transform term counts as retrieval does: the logarithm of the count, inverse document frequency and length normalization (§4, Table 4). The authors describe the corrected classifier as approaching "the state-of-the-art accuracy" of the support vector machine on several text corpora (§1, p. 616). On the 90 categories of the Reuters-21578 ModApte split (Appendix), precision-recall breakeven rose from 0.739 to 0.844 micro-averaged and from 0.270 to 0.647 macro-averaged, against 0.887 and 0.694 for a linear support vector machine (Table 3, p. 622).

**Stronger classifiers.** Manning, Raghavan and Schütze (2008, §13.6, Table 13.9, pp. 281–282) report a published comparison by Li and Yang (2003) on the 90 classes of the Reuters-21578 ModApte split. Naive Bayes reached microaveraged F1 80 percent against 89 percent for a linear [[support-vector-machines|support vector machine]], a gap the textbook's authors call "a surprisingly small effectiveness penalty". Its macroaveraged F1 was 47 percent against 60, because it "does much worse" on small classes. On a different set of ten Reuters categories, [[vector-space-classification|Vector Space Classification]] measures a k-nearest-neighbor classifier with 30 neighbors above multinomial Naive Bayes on both averages, 0.894 against 0.884 micro-F1 and 0.745 against 0.703 macro-F1, with the number of neighbors compared on the test stories.

## Terms used on this page

- **Event model:** the story of how a class generates a document, which fixes what the classifier counts as evidence.
- **Multinomial model:** the event model that draws a document's tokens one at a time from the class's distribution over terms; repeated terms count repeatedly, and absent terms not at all.
- **Bernoulli model:** the event model that flips one coin per vocabulary term; a document is the set of terms whose coins came up heads, and both presence and absence count.
- **Presence weight:** the amount a present term adds to the Bernoulli log odds, $\log \frac{p_t (1 - u_t)}{u_t (1 - p_t)}$; the BIM's term weight $c_t$.
- **Zero-one loss:** a loss of 1 for a wrong decision and 0 for a right one; it ignores how far the reported probability is from the true one.
- **Calibrated:** a classifier is calibrated when, among the documents it gives probability about $q$, a fraction about $q$ are in the class.
- **Platt scaling, isotonic regression:** two ways of recalibrating scores on held-out data, by a fitted sigmoid and by a fitted non-decreasing step function.

## Worked problems

Problems 1 to 3 are adapted from Manning, Raghavan and Schütze (2008), Exercises 13.9 (its Bernoulli parts), 13.2 and 13.4, with new data. Problem 4 is posed on the running example, and `tools/experiments/reuters/china_japan.py` recomputes its numbers.

**Problem 1 (adapted from Exercise 13.9).** The training set has five documents. Three are in class *China*: *Taipei Taiwan*, *Taiwan Macao* and *Shanghai Shanghai*. Two are not: *Sapporo Osaka Osaka Taiwan* and *Japan Sapporo*. Estimate a Bernoulli Naive Bayes classifier and classify the test document *Taiwan Taiwan Sapporo*. Then compare the multinomial model's decision, and the Bernoulli model's using only the terms the document contains. The data are those of the multinomial worked problem in [[naive-bayes]].

*Solution.* Write $c$ for *China* and $\bar{c}$ for its complement. Decimals are rounded to three significant figures unless exact. The priors are $3/5$ and $2/5$. Each Bernoulli estimate is $(N_{ct} + 1)/(N_c + 2)$, with $N_c = 3$ and $N_{\bar{c}} = 2$. The Bernoulli model needs all seven terms, because the absent ones count:

| Term | $N_{ct}$ in $c$ | $\hat{P}(t \mid c)$ | $N_{ct}$ in $\bar{c}$ | $\hat{P}(t \mid \bar{c})$ | In test? |
|---|---|---|---|---|---|
| Taiwan | 2 | 3/5 | 1 | 1/2 | yes |
| Sapporo | 0 | 1/5 | 2 | 3/4 | yes |
| Taipei | 1 | 2/5 | 0 | 1/4 | no |
| Macao | 1 | 2/5 | 0 | 1/4 | no |
| Shanghai | 1 | 2/5 | 0 | 1/4 | no |
| Osaka | 0 | 1/5 | 1 | 1/2 | no |
| Japan | 0 | 1/5 | 1 | 1/2 | no |

A present term contributes its estimate and an absent term one minus its estimate:

$$\hat{P}(c \mid d) \propto \tfrac{3}{5} \cdot \tfrac{3}{5} \cdot \tfrac{1}{5} \cdot \left(\tfrac{3}{5}\right)^3 \cdot \left(\tfrac{4}{5}\right)^2 = \tfrac{3888}{390625} = 0.00995,$$

$$\hat{P}(\bar{c} \mid d) \propto \tfrac{2}{5} \cdot \tfrac{1}{2} \cdot \tfrac{3}{4} \cdot \left(\tfrac{3}{4}\right)^3 \cdot \left(\tfrac{1}{2}\right)^2 = \tfrac{81}{5120} = 0.0158.$$

The classifier assigns the document to $\bar{c}$: the odds for *China* are $49152/78125 = 0.629$, and $\hat{P}(c \mid d) = 49152/127277 = 0.386$. The odds factor by factor show what decided it. The prior ratio is $3/2$, for *China*. *Taiwan*, counted once, gives $(3/5)/(1/2) = 6/5$ for *China*, and *Sapporo* gives $(1/5)/(3/4) = 4/15$ against it; with the prior, $12/25$. The five absences give $(3/5)/(3/4) = 4/5$ each for *Taipei*, *Macao* and *Shanghai*, which are *China* terms, and $(4/5)/(1/2) = 8/5$ each for *Osaka* and *Japan*, which are not; together $(4/5)^3 (8/5)^2 = 4096/3125 = 1.311$. The odds are $\tfrac{12}{25} \times \tfrac{4096}{3125} = 0.629$. Using only the present terms, the odds would be $12/25$, with $\hat{P}(c \mid d) = 12/37 = 0.324$: the absences pull toward *China* but do not reverse the decision.

The multinomial model, worked in [[naive-bayes]], estimates from tokens, $(T_{ct} + 1)/(\sum_{t'} T_{ct'} + 7)$. Each class has 6 tokens, so it gives *Taiwan* $3/13$ in $c$ and $2/13$ in $\bar{c}$, a ratio of $3/2$, and *Sapporo* $1/13$ and $3/13$, a ratio of $1/3$. Its scores are $27/10985$ and $24/10985$, so it chooses *China*, with odds $9/8$ and $\hat{P}(c \mid d) = 9/17 = 0.529$. The two models disagree. Without the second *Taiwan* both would choose $\bar{c}$; the multinomial odds would be $3/4$. The multinomial model counts *Taiwan* twice, $\tfrac{3}{2} \cdot \left(\tfrac{3}{2}\right)^2 \cdot \tfrac{1}{3} = \tfrac{9}{8}$ with the prior. The Bernoulli model counts it once and at a weaker ratio, $6/5$, its ratio for *Sapporo* is stronger, $4/15$ against $1/3$, and the absences' $1.311$ toward *China* does not make up the difference.

**Problem 2 (adapted from Exercise 13.2).** Consider four documents: (1) *Paris, Texas, is smaller than Paris, France.* (2) *Paris, France, is smaller than Paris, Texas.* (3) *Paris, France, is smaller than Texas.* (4) *Texas is smaller than France.* Taking every word as a term, which of them have the same representation under the Bernoulli model, and which under the multinomial model?

*Solution.* Under the Bernoulli model a document is the set of terms it contains. Documents 1, 2 and 3 each contain exactly the six terms *paris*, *texas*, *is*, *smaller*, *than* and *france*, so they have the same representation; document 4 lacks *paris* and differs from them. Under the multinomial model a document is its bag of terms, with counts. Documents 1 and 2 both have *paris* twice and every other term once, so they are identical; document 3 has *paris* once and document 4 not at all, so each differs from every other. Neither model can tell document 1 from document 2, although one is true and the other false: the difference lies in word order, which both models discard. Only the multinomial model can tell document 3 from documents 1 and 2.

**Problem 3 (adapted from Exercise 13.4).** In the *China* class of the running example, the term *Chinese* has multinomial estimate $6/14 = 0.429$ and Bernoulli estimate $4/5 = 0.8$. Explain the difference, and say what each estimate approaches for a word such as *the* in a class of long documents.

*Solution.* The two numbers estimate different probabilities. The multinomial parameter is the probability that a token drawn from the class is *Chinese*, estimated from the share of the class's tokens that are *Chinese*: 5 of 8, smoothed to $(5 + 1)/(8 + 6)$. The Bernoulli parameter is the probability that a document of the class contains *Chinese* at least once, estimated from the share of the class's documents that contain it: all 3, smoothed to $(3 + 1)/(3 + 2)$. For a word as common as *the*, the multinomial estimate approaches the word's share of all tokens, which is small even for the most common word. The Bernoulli estimate approaches 1, because nearly every document of more than a few words contains it. Manning, Raghavan and Schütze (2008, Table 13.3, p. 268) give about 0.05 and about 1.0: about one token in twenty is *the*.

**Problem 4.** In the running example, a document is represented by which of the six vocabulary terms it contains, so there are $2^6 = 64$ possible documents. Find how many of them the Bernoulli classifier assigns to *China*, and describe them.

*Solution.* The linear form gives the log odds as the constant 2.023 plus the presence weights of the terms the document contains: 0.693 for *Chinese*, 0.288 for each of *Beijing*, *Macao* and *Shanghai*, and $-2.079$ for each of *Tokyo* and *Japan*. Split the documents by how many of *Tokyo* and *Japan* they contain.

- *Neither* (16 documents). The log odds are at least 2.023, so all 16 go to *China*, including the empty document.
- *Exactly one* (32 documents: two choices of the term, 16 choices of the rest). The log odds are $2.023 - 2.079 = -0.057$ (computed before rounding) plus the weights of the other terms present. With none of the other four terms the document goes to *Japan*. With any of them it goes to *China*, since the smallest of those weights, 0.288, exceeds 0.057. That is $2 \times 15 = 30$ documents for *China* and 2 for *Japan*.
- *Both* (16 documents). The log odds are $2.023 - 4.159 = -2.136$ plus at most $0.693 + 3 \times 0.288 = 1.556$ (again before rounding), so they are negative, and all 16 go to *Japan*.

In total $16 + 30 = 46$ of the 64 documents are assigned to *China* and 18 to *Japan*. The script enumerates all 64 and agrees. The test document *Chinese Chinese Chinese Tokyo Japan* is in the third group. The count also shows how far the constant leans toward *China*: a document must contain both *Tokyo* and *Japan*, or one of them and nothing else, to be assigned to *Japan*.

## A decision reads the sign of the log odds, a probability its size

Naive Bayes writes a document's evidence as a sum of log odds, and the event model decides what goes into the sum. The multinomial model adds a term once per occurrence; the Bernoulli model adds it once per document and adds every absence too. On the China/Japan example that choice alone reverses the decision. The independence assumption then miscounts dependent evidence. A decision reads only the sign of the total, so it survives the miscount wherever the overcounted evidence agrees with the rest. Where the two conflict it can reverse, inside a band of margins, as with a prior against the class or Rennie and colleagues' *San Francisco*. A probability reads the size of the total, so it carries the miscount wherever the evidence matters. On Reuters, a multinomial Naive Bayes probability of 0.999 to 0.999999 meant 44.9 percent, though the cause was not tested and the order of the scores stayed informative. Which event model suits a collection is an empirical question. On Reuters-21578 the Bernoulli model was best with 10 to 20 terms per category chosen by mutual information, and the multinomial model with all 18,135; the cause of the Bernoulli model's decline was not isolated.

[[feature-selection|Feature Selection]] derives mutual information and χ² from their definitions, works them by hand on *grain*, and shows why mutual information's negatively associated terms cost the multinomial model on Reuters. [[classification-evaluation|Evaluating Classifiers]] measures these classifiers by precision, recall and F1, micro- and macro-averaged, and finds the best decision threshold for *grain* far above the log odds of 0 at which Naive Bayes decides by default. [[vector-space-classification|Vector Space Classification]] classifies by position in the vector space, measures Rocchio and k nearest neighbors against Naive Bayes on Reuters, and introduces the support vector machine and its margin.

## References

- Bennett, P. N. (2000). Assessing the calibration of naive Bayes' posterior estimates. Technical Report CMU-CS-00-155, School of Computer Science, Carnegie Mellon University. Cited from Manning, Raghavan and Schütze (2008, §13.7).
- Domingos, P., and Pazzani, M. (1997). On the optimality of the simple Bayesian classifier under zero-one loss. *Machine Learning*, 29(2–3), 103–130.
- Li, F., and Yang, Y. (2003). A loss function analysis for classification methods in text categorization. In *Proceedings of ICML 2003*, 472–479. Cited from Manning, Raghavan and Schütze (2008, §13.6).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §11.3 (pp. 222–223), §§13.2–13.7 (pp. 258–286, Table 13.1, Example 13.2, Figures 13.3 and 13.8, Tables 13.3, 13.4 and 13.9, Exercises 13.2, 13.4 and 13.9). Cambridge University Press. Online edition (2009); page, figure, table and exercise numbers follow it.
- McCallum, A., and Nigam, K. (1998). A comparison of event models for Naive Bayes text classification. In *Learning for Text Categorization: Papers from the 1998 Workshop*, AAAI Technical Report WS-98-05, 41–48. Locations are its section names and figures.
- Ng, A. Y., and Jordan, M. I. (2001). On discriminative vs. generative classifiers: A comparison of logistic regression and naive Bayes. In *Advances in Neural Information Processing Systems 14 (NIPS 2001)*, 841–848. Cited from Manning, Raghavan and Schütze (2008, §13.7).
- Niculescu-Mizil, A., and Caruana, R. (2005). Predicting good probabilities with supervised learning. In *Proceedings of ICML 2005*, 625–632.
- Platt, J. C. (1999). Probabilistic outputs for support vector machines and comparisons to regularized likelihood methods. Published as "Probabilities for SV machines" in A. J. Smola, P. Bartlett, B. Schölkopf, and D. Schuurmans (Eds.), *Advances in Large Margin Classifiers* (2000), 61–74. MIT Press. Author's preprint of 26 March 1999.
- Rennie, J. D. M., Shih, L., Teevan, J., and Karger, D. R. (2003). Tackling the poor assumptions of Naive Bayes text classifiers. In *Proceedings of ICML 2003*, 616–623.
- Zadrozny, B., and Elkan, C. (2002). Transforming classifier scores into accurate multiclass probability estimates. In *Proceedings of KDD 2002*, 694–699. Cited from Niculescu-Mizil and Caruana (2005, §2.2).
