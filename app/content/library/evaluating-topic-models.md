---
title: Evaluating Topic Models
summary: How a topic model is judged without a right answer, and how many topics to fit. Held-out perplexity, derived and computed on six toy documents, with the exact LDA probability against its variational bound and document completion; word and topic intrusion, in which people judge topics; the coherence scores UMass, PMI and NPMI, worked by hand on two Reuters topics; perplexity and coherence on Reuters for five numbers of topics, where they disagree and scikit-learn's perplexity points the other way; how the number of topics is chosen; evaluation by a task; four worked problems.
tags: information retrieval, topic modeling, evaluation, coherence
parent: topic-modeling
---

Lacking a right answer, a topic model is judged by held-out perplexity, by people spotting intruding words, and by coherence scores such as NPMI, which stand in for people. For pLSI, LDA and the correlated topic model on news and Wikipedia articles, Chang and colleagues (2009) found that better held-out likelihood brought no more interpretable topics. For LDA fitted once per topic count to 7,769 Reuters stories, held-out perplexity by document completion fell at every step, from 1,517 at 5 topics to 1,066 at 80. Mean NPMI of the ten top words peaked at 20 topics (0.251) and fell to 0.122 at 80, while scikit-learn's reported perplexity rose. NPMI flagged the one junk topic (−0.329). Limits: one run per setting, coherence counted in the training stories, no human judges.

Twenty topics that [[latent-dirichlet-allocation|Latent Dirichlet Allocation]] found in Reuters news stories include one that no reader would call a subject. Its most probable words are *department*, *dutch*, *guilders*, *credit* and *hughes*. Reading the list is how it was noticed. A number can flag it too: its coherence score, defined below, is the only negative one of the twenty. Another number, the perplexity that scikit-learn reports for the same kind of model, read at face value says that five topics fit the held-out stories better than twenty, and that twenty fit them no better, on a roughly comparable count, than a model that knows only how common each word is. Both numbers are computed correctly. They answer different questions, and no number on this page settles whether twenty was the right number of topics.

**Evaluating a topic model** means deciding what "good" should mean for a model that, like a [[clustering-evaluation|clustering]], was asked to find structure no one specified, and then measuring it. Chang and colleagues (2009, §3) put the difficulty plainly: "There is no gold-standard list of topics to compare against for every corpus." A model must still be judged, to choose the number of topics, to compare algorithms and to decide which topics are worth reading. Three kinds of evidence are **intrinsic**, judging the model by its own predictions and topics: how well it predicts text it has not seen, how interpretable people find its topics, and automatic scores built to stand in for those people. A fourth kind is **extrinsic**, judging the topics by how much they help a task such as classification or retrieval.

This page assumes [[latent-dirichlet-allocation|Latent Dirichlet Allocation]], whose twenty Reuters topics it evaluates, [[probabilistic-latent-semantic-analysis|Probabilistic Latent Semantic Analysis]], whose best fit of six toy documents it scores, and [[variational-inference-for-lda|Variational Inference for LDA]], whose bound it compares with the exact probability. [[perplexity-and-source-coding|Perplexity and Source Coding]] is the site's home of perplexity in general, and [[mutual-information|Mutual Information]] of pointwise mutual information. This page is the home of held-out perplexity for topic models, document completion, the word- and topic-intrusion tasks with their scores, and the coherence measures UMass, PMI and NPMI. It follows Blei, Ng and Jordan (2003, §7.1 and §7.2), Wallach, Murray, Salakhutdinov and Mimno (2009, §4 to §7), Chang and colleagues (2009, §3 and §4), Newman, Lau, Grieser and Baldwin (2010, §4 and §6), Mimno, Wallach, Talley, Leenders and McCallum (2011, §3 to §5), Lau, Newman and Baldwin (2014, §4 to §6) and Hoyle and colleagues (2021). The experiments are `reuters_lda.py`, `reuters_perplexity.py`, `reuters_perplexity_baselines.py`, `reuters_coherence_hand.py` and `plsa_trace.py` in `tools/experiments/topics/` in the site's repository, and the exact LDA probabilities of the six documents come from `variational-inference-for-lda.py` beside them. The figures are drawn by `tools/figures/evaluating-topic-models.py`.

## Held-out perplexity

A probabilistic topic model assigns a probability to any document, so it can be scored by the probability it gives to documents it was not fitted to. A model that has learned something general about a collection should give high probability to new documents from the same source. That is why the test documents are [[training-validation-and-test-sets|held out]]. The standard summary is **perplexity**, the inverse of the geometric mean probability per word on a held-out set of documents:

$$\mathrm{perplexity} = \exp\left( - \frac{\sum_d \log p(\mathbf{w}_d)}{\sum_d N_d} \right),$$

where $\mathbf{w}_d$ is the sequence of words in held-out document $d$ and $N_d$ its length. Lower is better. A perplexity of 2,000 means the model is, on average, as uncertain about each word as if it were choosing uniformly among 2,000 equally likely words. Blei, Ng and Jordan (2003, §7.1, p. 1008) used this definition to compare LDA with pLSI and simpler models, and they state their aim: with the documents treated as unlabeled, the goal was "density estimation", high likelihood on a held-out test set. They add (p. 1008, note 3) that they "simply use perplexity as a figure of merit for comparing models". [[perplexity-and-source-coding|Perplexity and Source Coding]] proves the measure's properties and reads it as the length of a code.

### Where the formula comes from

Perplexity converts the model's average surprise per word into the number of equally likely words that would surprise it as much. The formula is easier to trust once its steps are separated.

1. **Score the held-out text.** The model's log-likelihood of the test set is $\sum_d \log p(\mathbf{w}_d)$. It is negative, and it grows more negative with every additional word, so it cannot be compared between test sets of different sizes.
2. **Average per word.** Dividing by the number of words, $\sum_d N_d$, gives the average log-probability per word. If the model gave every word the same probability $p$, this average would be $\log p$.
3. **Undo the logarithm.** Exponentiating the average gives the geometric mean probability per word, $\bar{p}$.
4. **Invert.** Perplexity is $1/\bar{p}$. For a model that spreads its probability evenly over $m$ words, $\bar{p} = 1/m$ and the perplexity is exactly $m$: perplexity is the size of the uniform choice that would be equally hard to predict.

Two reference points follow. A model that ignores the data and spreads probability evenly over a vocabulary of $V$ words has perplexity $V$. A model that knows each word's overall frequency but nothing about documents, the **unigram model**, does better. A topic model has to beat the unigram model before its topics can be said to add anything to word frequencies about how words group in documents.

### Perplexity on the six documents

The six documents of [[latent-semantic-indexing|Latent Semantic Indexing]] (*ship ocean voyage*, *boat ocean*, *ship*, *voyage trip*, *voyage*, *trip*) hold ten word occurrences: *ship* twice, *boat* once, *ocean* twice, *voyage* three times, *trip* twice. The table scores four models on these same ten words, the ones the models were fitted to, with natural logarithms.

**Example (the perplexity of a uniform model).** A model that gives each of the five words probability $1/5$, whatever the document, has perplexity exactly 5 on these ten words, by step 4: a uniform choice among five words. The first row of the table confirms it.

| Model | Log-likelihood | Perplexity |
|---|---|---|
| Uniform over the 5 words | $10 \log \tfrac{1}{5} = -16.094$ | 5.000 |
| Unigram, $P(w)$ = overall frequency | $-15.571$ | 4.745 |
| pLSA with 2 topics (best fit) | $-10.549$ | 2.872 |
| Each document its own word distribution | $-6.068$ | 1.835 |

For the unigram row, the probabilities of *ship*, *boat*, *ocean*, *voyage* and *trip* are 0.2, 0.1, 0.2, 0.3 and 0.2. The log-likelihood is $2 \log 0.2 + \log 0.1 + 2 \log 0.2 + 3 \log 0.3 + 2 \log 0.2 = -15.571$, and the perplexity is $e^{15.571/10} = 4.745$. The pLSA row is the best fit of [[probabilistic-latent-semantic-analysis|Probabilistic Latent Semantic Analysis]], a sea topic (*ship* 0.4, *boat* 0.2, *ocean* 0.4) and a travel topic (*voyage* 0.6, *trip* 0.4). Knowing that a document is about the sea narrows each of its words to about three equally likely choices.

**Example (the lowest perplexity is not the best model).** The last row gives each document a distribution equal to its own word frequencies, and it has the lowest perplexity of all. It is not the best model. It has learned nothing that would help predict a new document, and it gives every word a document did not use probability zero. On the words it was fitted to, a model that contains another as a special case can only score as well or better, so more parameters always look better there, which is why perplexity is measured on held-out text. The numbers are from `plsa_trace.py`.

### The probability of a held-out document under LDA

pLSA's probabilities on the six documents were simple to compute. For LDA, computing $p(\mathbf{w}_d)$ is itself hard, because it averages over every topic mixture $\theta$ the document might have had, weighted by the Dirichlet prior:

$$p(\mathbf{w}_d) = \int p(\theta \mid \alpha) \prod_{i=1}^{N_d} \sum_k \theta_k\, \phi_{k, w_{d,i}}\, d\theta,$$

where $\phi_{k,w}$ is the probability of word $w$ in topic $k$, as in [[latent-dirichlet-allocation|Latent Dirichlet Allocation]]. Multiplying out the product of sums gives one term for each assignment $z$ of topics to the document's words, $K^{N_d}$ terms in all. Each term has a closed form by the Dirichlet integral of that page. With $n_k$ the number of words the assignment gives to topic $k$, $n_{\cdot}$ the vector of those counts, and $B$ the multivariate Beta function,

$$p(\mathbf{w}_d) = \sum_{z} \frac{B(n_{\cdot} + \alpha)}{B(\alpha)} \prod_{i=1}^{N_d} \phi_{z_i, w_{d,i}}.$$

For the six documents, none longer than three words, the sum can be carried out, and it shows what an approximation costs. With $K = 2$, $\alpha = 0.1$ and the two topics that variational EM fitted in [[variational-inference-for-lda|Variational Inference for LDA]], the exact log-probability of the ten words is $-14.766$, a perplexity of $e^{1.4766} = 4.378$. The variational lower bound on the same quantity is $-15.217$, which gives $4.580$. A bound below the log-probability gives a perplexity above the true one.

Both are well above pLSA's 2.872 in the table. The topics differ, but that is not the reason: with pLSA's own two topics the LDA log-probability is $-16.151$, against pLSA's $-10.549$. The reason follows from the formula. For fixed topics, pLSA scores each training document at the one mixture that maximizes its probability, while LDA averages that same probability over mixtures drawn from the prior, and an average never exceeds the maximum.

For a Reuters story of 171 words and 20 topics the sum has $20^{171}$ terms, and it must be estimated. Wallach, Murray, Salakhutdinov and Mimno (2009) compared estimators on two synthetic and three real collections. The harmonic mean method, used in several topic-modeling papers for its ease (§4.2), "wildly overestimated" the log-probability on every dataset (§6.2), and they conclude that several methods in use "are inaccurate and can change the results of model comparison" (§7). Their Chib-style estimator and "left-to-right" algorithm performed well (§6.2). scikit-learn (version 1.5.2, checked 21 December 2026) instead reports perplexity from a variational lower bound on the likelihood, which gives an upper bound on the true perplexity rather than the value. Its bound also includes a term for the topic-word distributions themselves, with consequences shown in the Reuters experiment below.

### Document completion

A simpler measure than the full probability of a held-out document is **document completion**: split each test document's words in two, infer the document's topic proportions $\hat{\theta}$ from the first half, and score the second half with $p(w) = \sum_k \hat{\theta}_k \phi_{k,w}$, which needs no integral. Wallach and colleagues (2009, §5) describe it as estimating "the probability of the second half of a document, given the first", after Rosen-Zvi, Griffiths, Steyvers and Smyth (2004, §4.2), who scored test papers' words after giving their model a varying number of each paper's other words.

The split answers a problem that Blei, Ng and Jordan (2003, §7.1, p. 1012) raise about pLSI. A new document has no fitted mixture, and the "folding-in" remedy refits one to the test document itself, which in their words gives pLSI "an unfair advantage by allowing it to refit $k - 1$ parameters to the test data". Document completion also fits a mixture, but scores only words that the fit did not see (the site's connection).

For example, the Reuters test story `test/14826` is about Asian exporters' fears of damage from trade friction between the United States and Japan. It has 342 words after preprocessing. Of these, 171 chosen at random, among them *japan* eight times and *trade* six times, are used to infer its mixture, and the other 171 are scored.

Document completion is not exact either. The version used on this page takes $\hat{\theta}$ as a point estimate, from scikit-learn's variational inference on the first half. Wallach and colleagues tested a related point-estimate method, "estimated $\theta$" (§5.1), and found that it "did not achieve results close to" those of annealed importance sampling, their accurate but costly reference (§6.3), and that it understated how much worse a model became when its topics were perturbed (§6.4). They found the "left-to-right" algorithm close to the reference at much less cost (§6.3).

Perplexity also measures prediction, not meaning. A model can predict words well with topics no person would find sensible, and whether that happens is a question for people.

## How people judge topics

Chang, Gerrish, Wang, Boyd-Graber and Blei (2009) measured interpretability directly, with two tasks given to workers on Amazon Mechanical Turk (§3, §4.3):

- **Word intrusion.** Show the five most probable words of a topic plus one *intruder*, a word that is probable in another topic but not this one. If the topic is coherent, people readily spot the word that does not belong. If it is a jumble, they guess.
- **Topic intrusion.** Show a document's title and first few sentences, the three topics most probable in it, and one improbable topic, each topic as its eight most probable words. People who can spot the intruding topic find the document's assigned topics meaningful.

### Building and scoring an intrusion item

The construction is precise (Chang and colleagues, 2009, §3.1). For word intrusion, the intruder is drawn at random from words with two properties:

- low probability in the topic, "to reduce the possibility that the intruder comes from the same semantic group";
- high probability in some other topic, "to ensure that the intruder is not rejected outright due solely to rarity".

The six words are shuffled. The intruding topic of the second task is chosen at random from the model's other topics of low probability for the document (§3.2).

**Example (a word-intrusion item).** Here is an item built from the Reuters "Oil markets" topic of [[latent-dirichlet-allocation|Latent Dirichlet Allocation]]: *crude, dividend, gulf, oil, bpd, opec*. The intruder is *dividend*. The topic's top five words are *oil*, *opec*, *bpd*, *crude* and *gulf*. *Dividend* is in the bottom half of the oil topic's words and among the ten most probable words of the dividend and stock-split topics, so it meets both conditions. `reuters_coherence_hand.py` finds 89 such candidates for this topic. A reader who spots *dividend* at once is giving evidence that the other five form a subject.

Each item is shown to several people, eight in the original study (§4.3). If $\omega$ is the true intruder and $i_s$ the word chosen by person $s$ of $S$, the topic's **model precision** is the fraction who found it (their eq. 1):

$$\mathrm{MP} = \frac{1}{S} \sum_{s=1}^{S} \mathbf{1}(i_s = \omega).$$

As an illustration of the arithmetic, not a measurement: if seven of eight readers chose *dividend*, the oil topic would score $7/8 = 0.875$. A topic where readers guess at random among six words would score about $1/6$. No readers were recruited for this page. A topic can score low because a word of its own looks out of place: in one of Chang and colleagues' New York Times topics, 87.5% of subjects chose *taxis*, which "did not fit in with the other political words in the topic" (§4.3, Figure 4).

Topic intrusion is scored by the **topic log odds**, the average over people of $\log \hat{\theta}_{d, j^*} - \log \hat{\theta}_{d, j_s}$. Here $\hat{\theta}_d$ is the model's estimate of document $d$'s topic proportions, $j^*$ the true intruding topic and $j_s$ the one person $s$ chose. The score is 0 when everyone finds the intruder, and more negative the more probable the topics people mistook for it (their eq. 2, §4.3).

### Likelihood against interpretability

Chang and colleagues fitted pLSI, LDA and the correlated topic model (CTM) with 50, 100 and 150 topics to 8,447 New York Times articles and to 10,000 Wikipedia articles (§4.1). By predictive log-likelihood on a held-out fifth of each collection, CTM was best "in most cases", followed by LDA (§4.2, Table 1). With people, CTM's topics "fare worst" on both tasks (Figures 3 and 6). Plotting the human scores against predictive likelihood across the fitted models, they found that higher likelihood did not raise agreement with people, with regression lines sloping downward, "implying that the models are often trading improved likelihood for lower interpretability" (§4.3, Figure 5). They conclude that likelihood-based measures are "negatively correlated" with their measures of topic quality (§5). Their tentative reading for CTM is that its correlations between topics confound the word-intrusion task (§4.3).

The study has its own limits. Each comparison rests on nine fitted models per collection, and Hoyle and colleagues (2021, §5) judge that eight annotators per item, the number Chang and colleagues used, is too few for adequate statistical power. Later work builds on its central point, that a model tuned for held-out likelihood alone is not thereby tuned for readable topics: Newman and colleagues (2010, §2) and Mimno and colleagues (2011, §1) cite it as the reason to look beyond perplexity, and Hoyle and colleagues (2021, §1) as the reason the field adopted coherence scores. Finding categories for people to interpret is, in Hoyle and colleagues' words, the models' "dominant use" (§1, note 2).

## Coherence scores

Human evaluation is slow and costly. Chang and colleagues (2009, §5) closed by naming, as "an intriguing possibility", models that optimize their measures through "a computational proxy that simulates human judgments". Newman and colleagues (2010, §2) cite their result as showing "the need for further exploring measures other than perplexity", and built such a proxy. In the words of Hoyle and colleagues (2021, §1), held-out perplexity "disagrees with human interpretability (Chang et al., 2009). Consequently, the field adopted automated coherence metrics". Most **coherence** scores rate a topic by how often its top words occur together. A coherent topic's words belong to one subject, so they tend to appear in the same documents.

- **PMI coherence** (Newman and colleagues, 2010, §4.2) averages, or takes the median of, the pointwise mutual information between pairs of a topic's ten top words, $\mathrm{PMI}(w_i, w_j) = \log \frac{P(w_i, w_j)}{P(w_i)\,P(w_j)}$, estimated from co-occurrence within a sliding window of ten words over more than two million English Wikipedia articles. Against 237 topics, each rated by nine people on a three-point scale, it was "the most consistent performer" of the scores they tried, "approaching or surpassing" the agreement between the people themselves (§5, §6). They found "no clear answer" between mean and median (§6).
- **UMass coherence** (Mimno and colleagues, 2011, §4.2, eq. 1) counts co-occurrence in the documents the model was fitted to, with no outside corpus. With $D(w)$ the number of documents containing $w$ and $D(w_i, w_j)$ the number containing both, it sums $\log \frac{D(w_i, w_j) + 1}{D(w_j)}$ over ordered pairs of top words with $w_j$ ranked above $w_i$. The measure is asymmetric. Two experts at the National Institute of Neurological Disorders and Stroke rated 148 topics, fitted to grant and paper abstracts from the National Institutes of Health, as good, intermediate or bad (§3). As a predictor of the good ones, the score had an area under the ROC curve of 0.87, against 0.79 for the topic's size and 0.64 for PMI (§4.2).
- **NPMI coherence** normalizes each pair's PMI by $-\log P(w_i, w_j)$ (Bouma, 2009, §3.1). Bouma introduced it for collocation extraction, to give the measure fixed bounds and, he hoped, to "reduce some of the low frequency bias" of PMI (§3). It ranges from −1, for words that occur but never together, through 0, for independence, to 1, for words that occur only together. Lau, Newman and Baldwin (2014) compared the scores against people's judgments of the topics from Chang and colleagues' study. NPMI on a sliding window over a large reference corpus had the best correlation with people's ratings when whole models were compared (§4.2), and was one of the two most consistent methods for single topics, where the best methods correlated with people's ratings better than one rater did with the rest (§5.2).

For a topic with top words $w_1, \dots, w_n$, NPMI coherence is the average over pairs of

$$\mathrm{NPMI}(w_i, w_j) = \frac{\log \dfrac{P(w_i, w_j)}{P(w_i)\,P(w_j)}}{-\log P(w_i, w_j)}.$$

Each piece has a reading:

- The ratio inside the logarithm compares how often the two words share a document with how often they would if they were independent. Its logarithm, the PMI, is positive for words that attract each other.
- PMI has no fixed scale. Since $P(w_i)$ and $P(w_j)$ are each at least $P(w_i, w_j)$, PMI is at most $-\log P(w_i, w_j)$, reached when each word appears only with the other, and that ceiling is higher for rarer pairs (Bouma, 2009, §2.2 and §3.1). NPMI divides by the ceiling. [[feature-selection|Feature Selection]] reports the same bias as one of the causes Yang and Pedersen give for pointwise mutual information's poor showing as a score for choosing terms.
- In the UMass score, $(D(w_i, w_j) + 1) / D(w_j)$ estimates the conditional probability of $w_i$ given $w_j$: the share of documents with the higher-ranked word that also contain the lower-ranked one. The 1 is added so that a pair that never co-occurs gives a finite logarithm. Mimno and colleagues (§4.2) read their score's advantage over PMI as evidence that what matters is "the conditional probability of each word given the each of the higher-ranked words".

The formulas are easiest to see on real topics.

### Two Reuters topics scored by hand

Take the top five words of two topics from the twenty-topic Reuters model of [[latent-dirichlet-allocation|Latent Dirichlet Allocation]]. Probabilities are estimated from the 7,769 training stories, by counting the stories that contain each word and each pair, with natural logarithms throughout. This is UMass's way of counting, applied to NPMI too, not the Wikipedia window of Newman and colleagues or Lau and colleagues. First, the "Energy production" topic, whose document frequencies are *oil* 730, *gas* 275, *energy* 237, *reserves* 274 and *production* 515:

| Pair $w_j$, $w_i$ | $D(w_j)$, $D(w_i)$ | $D(w_i, w_j)$ | UMass term | PMI | NPMI |
|---|---|---|---|---|---|
| oil, gas | 730, 275 | 207 | −1.256 | 2.081 | 0.574 |
| oil, energy | 730, 237 | 147 | −1.596 | 1.887 | 0.476 |
| gas, energy | 275, 237 | 84 | −1.174 | 2.304 | 0.509 |
| oil, reserves | 730, 274 | 74 | −2.276 | 1.056 | 0.227 |
| gas, reserves | 275, 274 | 51 | −1.666 | 1.660 | 0.330 |
| energy, reserves | 237, 274 | 22 | −2.333 | 0.968 | 0.165 |
| oil, production | 730, 515 | 169 | −1.457 | 1.251 | 0.327 |
| gas, production | 275, 515 | 74 | −1.299 | 1.401 | 0.301 |
| energy, production | 237, 515 | 76 | −1.124 | 1.576 | 0.341 |
| reserves, production | 274, 515 | 49 | −1.701 | 0.992 | 0.196 |

In each pair the first word is the higher-ranked one, the $w_j$ of the UMass definition, whose frequency $D(w_j)$ goes in the UMass denominator. PMI and NPMI do not depend on the order. For the first row:

- $P(\text{oil}) = 730/7769 = 0.0940$, $P(\text{gas}) = 275/7769 = 0.0354$, and $P(\text{oil}, \text{gas}) = 207/7769 = 0.0266$.
- The words share a document $0.0266 / (0.0940 \times 0.0354) = 8.0$ times as often as independence would predict, so the PMI is $\log 8.0 = 2.081$.
- Dividing by $-\log 0.0266 = 3.625$ gives NPMI 0.574.
- The UMass term is $\log \frac{D(w_i, w_j) + 1}{D(w_j)} = \log(208/730) = -1.256$, with *oil* as $w_j$.

Over the ten pairs, UMass coherence is the sum, $-15.88$, and NPMI coherence the mean, $0.344$.

Second, the incoherent topic, with top words *department* (430 stories), *dutch* (97), *guilders* (37), *credit* (342) and *hughes* (19). Four of its ten pairs never occur in the same story: *department* with *guilders*, and *hughes* with *dutch*, *guilders* and *credit*.

**Example (a pair that never co-occurs).** A pair of words that never share a story gets NPMI −1, the bottom of the scale. Its PMI is the logarithm of zero, and NPMI is defined as −1 in that case, the limit as the joint probability falls to zero (Bouma, 2009, §3.1). Such a pair gets a UMass term of $\log(1/D(w_j))$, as low as $\log(1/430) = -6.06$ here. Only *dutch* and *guilders* go together strongly (29 shared stories, NPMI 0.740). The topic's UMass coherence is $-37.50$ and its NPMI coherence $-0.282$. Both measures separate the two topics by a wide margin, and they agree on the order. The UMass score, though, has no fixed scale on which to say how good $-15.88$ is.

### What the pair matrix shows

{{figure: npmi-pairs.svg | NPMI for every pair among the top ten words of the two topics. In "Energy production" every pair is positive, most between 0.2 and 0.7. In the incoherent topic 21 of the 45 pairs are −1, words that never share a story. Notice the few strong positive cells, pairs such as "dutch" and "guilders" or "hughes" and "baker" that do belong together, while the common words "department" and "credit" are weakly positive with many others: the topic is several unrelated fragments.}}

With all ten top words, as in the rest of this page, the two topics score 0.391 and −0.329. The pair matrix shows why the second is junk in a way the single number does not. Its words fall into groups whose members share stories: *department*, *credit*, *bonus*, *ccc* and *turkey*, every pair of them positive; *hughes*, *baker* and *court*; and *dutch* and *guilders*. Every pair at −1 joins two different groups, though some words, such as *department* and *court*, also share stories across these groups. The topic is not a weak subject but several small ones joined together. Mimno and colleagues (2011, §3.1) list this among the flaws their experts found, an "intruded" topic: "two or more unrelated sets of related words, joined arbitrarily". The match is the site's reading of the matrix.

### What coherence scores cannot show

Coherence scores are proxies for people, validated against particular human judgments of particular models and collections. Four findings limit what they, and the judgments behind them, can show.

- **Intrusion and ratings measure different things topic by topic.** Lau and colleagues (2014, §6) found that people's word-intrusion scores and their ratings of the same topics correlated only moderately for single topics, $r \approx 0.6$: one mildly odd word can be picked as the intruder in a topic people rate coherent, and an intruder unlike everything else is easy to find in a topic that is not. Mimno and colleagues (2011, §4.3) found the second case among their experts' bad topics: "some bad topics can have a high accuracy". Whether readers would find an intruder in the Reuters junk topic was not tested.
- **A score that becomes a target may stop measuring.** Mimno and colleagues (2011, §5) built a model to raise their own score, and anticipated that optimizing it "could break the association between coherence metric and topic quality". Their experts' ratings still followed the score (an area under the ROC curve of 0.83 for the new model, 0.80 for LDA), but the share of topics marked bad fell only from 16.5% to 13.5%, a difference "not significant at p = 0.05" (§5.2).
- **Validation for older models does not carry to newer ones.** Hoyle and colleagues (2021) reviewed forty neural topic-modeling papers and found none that used human evaluations of coherence (§3, Table 2). Comparing one classical and two neural models with fifteen or more crowdworkers per topic, they found that NPMI "declares D-VAE the unequivocal victor", "a very different story from the human judgments" (§6.2). In their resampling test, even the best automated scores reported a significant difference between two sets of topics with no meaningful human difference "roughly one-fifth of the time" (§6.2, Table 4).
- **High coherence can mean narrow or formulaic topics.** In the same study, topics with higher NPMI had words that fewer respondents reported knowing (a correlation of −0.29, §6.3), and among the topics with high NPMI and low human ratings was a New York Times topic of financial terms such as *inc*, *earns*, *qtr* and *nyse*, which the authors describe as terms "that frequently appear together" in that newspaper (Table 5). The Reuters model has a topic of the same kind, "Earnings tables" (*loss profit qtr revs oper*), whose NPMI of 0.383 is second among the twenty (the site's comparison); no reader rated it.

Hoyle and colleagues (2021, abstract) conclude that their results call "into question the validity of fully automatic evaluations independent of human judgments".

## Perplexity and coherence on Reuters by number of topics

The [[latent-dirichlet-allocation|LDA model of Reuters]] was fitted to the 7,769 training stories with five numbers of topics, $K$ = 5, 10, 20, 40 and 80, and evaluated on the 3,019 test stories. The settings are those of the twenty-topic model: a vocabulary of 6,855 words, priors $\alpha = \beta = 1/K$, and 30 passes of batch variational inference, in scikit-learn 1.5.2, with the copy of Reuters-21578 that NLTK 3.10.4 reads. Each $K$ was fitted once, with one random seed, so no run-to-run spread was measured. Held-out perplexity was measured by document completion (Rosen-Zvi and colleagues, 2004; Wallach and colleagues, 2009):

- each test story's words were split in half at random, once, with a fixed seed;
- the story's topic proportions were inferred from the first half;
- the second half was scored with the fitted topics, 78,587 words in all from the 3,017 stories long enough to split.

The inferred proportions serve as a point estimate, a kind of estimator that did poorly in Wallach and colleagues' comparisons, but one that scores only held-out words. Coherence is the mean NPMI of each topic's ten most probable words, with probabilities estimated from document co-occurrence in the training stories, as in the hand-worked tables.

| Topics $K$ | Held-out perplexity (document completion) | scikit-learn's reported test perplexity | Mean NPMI |
|---|---|---|---|
| 5 | 1,517 | 2,158 | 0.203 |
| 10 | 1,339 | 2,240 | 0.242 |
| 20 | 1,174 | 2,376 | 0.251 |
| 40 | 1,096 | 2,916 | 0.208 |
| 80 | 1,066 | 4,319 | 0.122 |

For scale, the same 78,587 held-out words have perplexity 6,855 under the uniform distribution over the vocabulary. Under the unigram distribution of the training stories, with 1 added to each count, they have 2,238. Even five topics cut the unigram perplexity by a third; twenty cut it nearly in half.

{{figure: by-k.svg | Left: held-out perplexity by number of topics, by document completion (circles) and as reported by scikit-learn (squares), on a log scale of K. Notice that the two measures move in opposite directions. Right: mean NPMI coherence of the top ten words, which rises to a peak at 20 topics and then falls.}}

Held-out perplexity by document completion fell at every step, and by less at each step: by 178 from 5 to 10 topics and by 30 from 40 to 80. More topics let the model predict new stories' words better, with diminishing returns over this range. With one run per setting, the smallest of these differences are the likeliest to lie within run-to-run variation, which was not measured.

Mean NPMI was highest at 20 topics, 0.251, only a little above its 0.242 at 10, and fell to 0.122 at 80. With one run per setting, whether the peak lies at 10 or 20 is not settled. The site's reading, untested here: with five or ten topics the collection's 90 categories (counted in [[text-classification-problem|The Text Classification Problem]]) must share topics, so some topics cover several subjects and their top words co-occur less, and with 40 or 80 topics some topics split into narrow, sometimes accidental word groups. Inspecting the topics at each $K$, or refitting with other seeds, would test it.

**Example (the lowest perplexity does not pick the number of topics).** Held-out perplexity falls at every step of the table, but that does not make 80 topics the right choice for reading them. Mean NPMI fell from 0.251 at 20 topics to 0.122 at 80. A model can keep predicting words better while its topics grow less coherent, the pattern Chang and colleagues found with people, here with NPMI standing in for them.

### What scikit-learn's perplexity computes

On Reuters, scikit-learn's own perplexity rose with the number of topics while the document-completion figure fell. Read naively, scikit-learn's figure would say that five topics fit best and that every larger model overfits. From 10 topics on it is no better than the unigram model's 2,238, a model with no topics at all, although scikit-learn scores whole test stories rather than their second halves, so that comparison is approximate. The document-completion measure puts every one of these models well below the unigram model.

What scikit-learn computes explains how the two measures can part. Its `perplexity` method (version 1.5.2, `_approx_bound`, read on 21 December 2026) exponentiates minus a variational bound divided by the number of test words, and the bound has three parts: the expected log-probability of the words, a term for each document's topic proportions, and a term for the topic-word distributions themselves, a sum with one part per topic that does not depend on the documents scored. Hoffman, Blei and Bach (2010, §4, eq. 16) measured held-out perplexity from a bound without that last term, with the topics fitted to training documents and then held fixed, and scikit-learn's source describes its implementation as "modified from Matthew D. Hoffman's onlineldavb code". Dividing a term for the whole model by the words of the test set charges each test word for the topics, and more topics mean more parts in the sum. The page's scripts print only scikit-learn's total, so how much of the rise each part causes is not computed here.

The episode shows why an evaluation number should be understood before it is trusted. The convenient figure from the library, read as held-out perplexity, would have pointed to five topics, and only its code shows what it computes.

### Scoring topics one by one

Coherence is also useful topic by topic, to flag topics not worth reading. Apart from one topic, scores among the twenty ranged from 0.391 for "Energy production" (*oil*, *gas*, *energy*, *reserves*, *production*) down to 0.076 for "Metals and mixed", the topic of metals and European currencies. One topic scored −0.329: *department*, *dutch*, *guilders*, *credit*, *hughes*, *court*, *baker*, *bonus*, *ccc*, *turkey*. These words rarely occur in the same stories, and no reader would call them a subject. On this model, coherence flagged exactly the topic that reading did. It is also one of the two smallest topics, each with an average weight of 2.0%. Mimno and colleagues (2011, §4.1) found a topic's size, the number of words assigned to it, a good indicator of quality, though a weaker one than their coherence score; one model is not a test of that.

The same measure was applied to [[latent-semantic-indexing|Latent Semantic Indexing]] on the same stories, scoring the ten terms with the largest positive weight in each of 20 dimensions. It gave a mean of 0.097, against 0.251 for LDA with 20 topics. The site's reading: LSI's dimensions are contrasts between groups of words, with positive and negative weights, not groups of words in their own right, so their top terms are not built to form a subject, and the score reflects that.

## Choosing the number of topics

No method settles $K$, and nothing on this page shows that twenty was the right number for Reuters. The practice the site recommends, from the evidence above:

- fit several values and compare coherence, held-out likelihood or both, expecting them to disagree, as they did on Reuters;
- read the topics, since a model with a few junk topics or with obviously merged subjects is evidence about $K$ that no score above replaces;
- check stability by refitting with different random starts and seeing whether the same topics reappear, since a fit can stop at different solutions (on the six documents, 20 starts of pLSA's EM stopped at four log-likelihoods, as [[probabilistic-latent-semantic-analysis|Probabilistic Latent Semantic Analysis]] shows); this check was not run on Reuters;
- let the purpose decide, as Hoyle and colleagues (2021, §7) argue in calling for evaluation that is "needs-driven" rather than "methods-driven".

Nonparametric models, described in [[topic-models-beyond-lda|Topic Models Beyond LDA]], infer the number of topics from the data. They have parameters of their own, though, that influence how many they find.

## Judging topics by a task

Extrinsic evaluation judges topics by what they do for a task. Blei, Ng and Jordan (2003, §7.2, pp. 1012–1013) evaluated LDA that way on Reuters-21578: they fitted a 50-topic model to about 8,000 stories without their labels and trained support vector machines to separate *earn* from the other stories and *grain* from the other stories, once on the 50 variational parameters that LDA's inference gives each story and once on all the words. They report "little reduction in classification performance" from the topic features, and in almost all cases an improvement, while noting that "these results need further substantiation". Chang and colleagues (2009, §5) recommend that practitioners developing topic models "focus on evaluations that depend on real-world task performance rather than optimizing likelihood-based measures".

A task result answers only for its task, and none of this page's experiments measures LDA by one. The task-based results among the topic-modeling pages are of other kinds: [[latent-semantic-indexing|Latent Semantic Indexing]] is tested by retrieval on Cranfield, and [[topic-models-beyond-lda|Topic Models Beyond LDA]] works topic-based smoothing of document models on the six documents and reports retrieval results measured on TREC collections.

## Terms used on this page

- **Coherence score**: a number computed from how often a topic's top words occur together, built to stand in for people's judgment of the topic.
- **Document completion**: held-out evaluation that infers a test document's topic proportions from part of its words and scores the rest.
- **Extrinsic evaluation**: judging topics by how much they help a task such as classification or retrieval.
- **Intrinsic evaluation**: judging a model by its own predictions and topics.
- **Model precision**: the share of people who pick the true intruder in a word-intrusion item.
- **NPMI**: pointwise mutual information divided by $-\log P(w_i, w_j)$, so that it runs from −1 to 1.
- **Perplexity**: the inverse of the geometric mean probability per word on held-out text.
- **PMI**: pointwise mutual information, the logarithm of how much more often two words occur together than independence predicts.
- **Topic intrusion**: a task in which people pick the topic that does not belong to a document among four shown.
- **Topic log odds**: the average log ratio of the model's weight for the true intruding topic to its weight for the topic a person picked.
- **UMass coherence**: a sum over ordered pairs of top words of the logarithm of a smoothed conditional probability, counted in the training documents.
- **Unigram model**: a model that gives each word its overall frequency, whatever the document.
- **Word intrusion**: a task in which people pick the word that does not belong among a topic's top five words and one intruder.

## Worked problems

These four problems are posed on the six documents and on the Reuters counts printed on this page. Their arithmetic is checked in `plsa_trace.py`.

**Problem 1 (document completion by hand).** Use the best pLSA fit of the six documents (sea: *ship* 0.4, *boat* 0.2, *ocean* 0.4; travel: *voyage* 0.6, *trip* 0.4) to score two held-out documents by document completion, taking the first word as the observed half and the second as the half to be predicted: *ship boat*, and *ship trip*.

The perplexity is 5 for *ship boat* and infinite for *ship trip*. In both, the observed half is *ship*. Folding it in with the topics fixed gives a mixture that is entirely sea: *ship* has probability 0 in the travel topic, so its posterior is 1 for the sea topic whatever the starting mixture, and the mixture becomes $(1, 0)$.

For *ship boat*, the held-out word has probability $P(\text{boat}) = 1 \times 0.2 + 0 \times 0 = 0.2$. With one held-out word the perplexity is the inverse of its probability, $1/0.2 = 5$, no better than the uniform model.

For *ship trip*, $P(\text{trip}) = 1 \times 0 + 0 \times 0.4 = 0$. The log-probability is $-\infty$ and the perplexity is infinite. One impossible word is enough to make the held-out score of the whole test set infinite. This is the overfitting of [[probabilistic-latent-semantic-analysis|Probabilistic Latent Semantic Analysis]] seen through the evaluation measure, and it is the practical reason held-out comparisons need a model that gives no word probability zero, as LDA's pseudo-counts on the topics ensure.

**Problem 2 (one pair of the incoherent topic).** In the 7,769 training stories, *dutch* occurs in 97, *guilders* in 37, and both in 29. *dutch* is the higher-ranked word in the topic. Compute the pair's PMI, NPMI and UMass term, and the UMass term of *department* (430 stories) with *guilders*, which never share a story.

The probabilities are $P(\text{dutch}) = 97/7769 = 0.01249$, $P(\text{guilders}) = 37/7769 = 0.00476$ and $P(\text{dutch}, \text{guilders}) = 29/7769 = 0.00373$. The ratio to independence is

$$\frac{29/7769}{(97/7769)(37/7769)} = \frac{29 \times 7769}{97 \times 37} = 62.8,$$

so the two words share a story 63 times as often as chance would have it, and the PMI is $\log 62.8 = 4.140$. The normalizer is $-\log(29/7769) = 5.591$, so $\mathrm{NPMI} = 4.140 / 5.591 = 0.740$, the value in the pair matrix. The UMass term has the higher-ranked word's count in the denominator: $\log \frac{29 + 1}{97} = -1.174$.

For *department* and *guilders* the co-document count is 0. The NPMI is $-1$, and the UMass term is $\log \frac{0 + 1}{430} = -6.06$, the lowest term in the topic. One pair of the topic is more strongly associated than any pair in the "Energy production" table, whose largest NPMI is 0.574, and another never co-occurs at all. That is the pattern of fragments that the figure shows.

**Problem 3 (scoring the two intrusion tasks).** These panels are invented to show the arithmetic; no readers were recruited. Eight readers see a word-intrusion item and six pick the true intruder. Eight readers see a topic-intrusion item for a story whose three shown topics have weights 0.35, 0.33 and 0.19, with an intruding topic of weight 0.002; six pick the intruder and two pick the topic with weight 0.19. Compute the model precision and the topic log odds.

The model precision is the share who found the intruder, $6/8 = 0.75$. For the topic log odds, each reader contributes $\log \hat\theta_{d,j^*} - \log \hat\theta_{d,j_s}$, the log weight of the true intruder minus the log weight of the topic that reader chose. The six who chose the intruder contribute 0. Each of the two who chose the 0.19 topic contributes $\log 0.002 - \log 0.19 = -4.554$. The average over the eight readers is $2 \times (-4.554) / 8 = -1.138$. Had the two chosen the topic with weight 0.35, the score would have been lower still, since mistaking a more prominent topic for the intruder is the worse error.

**Problem 4 (from perplexity back to log-probability).** In the Reuters table, the 20-topic model has held-out perplexity 1,174 on 78,587 words, and the unigram model has 2,238. Find the average log-probability per word under each, the total held-out log-likelihood of the 20-topic model, and the factor by which the topic model raises the geometric mean probability of a word.

Perplexity is the exponential of minus the average log-probability, so the averages are $-\log 1174 = -7.068$ and $-\log 2238 = -7.713$ nats per word. The total for the topic model is $-7.068 \times 78{,}587$, about $-555{,}500$ (the perplexity is rounded to four figures, so the last digits are not meaningful). The difference of the averages is $0.645$ nats per word, and the geometric mean probability per word is $2238 / 1174 = 1.91$ times the unigram model's. For comparison, the uniform model's average is $-\log 6855 = -8.833$.

## Each score answers its own question

Each measure on this page answers a narrower question than whether a topic model is good. Perplexity measures prediction of held-out words, and on the words a model was fitted to, a model that memorizes each document wins. People judge topics by spotting intruders, and in Chang and colleagues' study better likelihood did not bring topics they found more readable. Coherence scores stand in for people only as far as they were validated. On Reuters, NPMI singled out the junk topic that reading found and, in one run per setting, was highest at 20 topics while perplexity kept improving. In Hoyle and colleagues' study it declared a winner that people did not. scikit-learn's perplexity, a bound that also charges each test word for the topics themselves, rose with the number of topics while held-out prediction improved; how much of the rise that charge causes was not separated here. Choosing among these is choosing what the topics are for. [[clustering-evaluation|Evaluating Clusterings]] reaches the same point for clusterings: what a measure counts decides what it rewards.

[[topic-models-beyond-lda|Topic Models Beyond LDA]] describes the models that came after LDA, scores nonnegative matrix factorization on the same Reuters stories with the same coherence measure (a mean NPMI of 0.288 at 20 topics, against LDA's 0.251), and reports the retrieval experiments in which topic models smoothed document models. [[variational-inference-for-lda|Variational Inference for LDA]] derives the bound whose gap made the variational perplexity of the six documents 4.580 against the exact 4.378.

## References

- Blei, D. M., Ng, A. Y., and Jordan, M. I. (2003). Latent Dirichlet allocation. *Journal of Machine Learning Research*, 3, 993–1022.
- Bouma, G. (2009). Normalized (pointwise) mutual information in collocation extraction. In *Proceedings of the Biennial GSCL Conference*, 31–40.
- Chang, J., Gerrish, S., Wang, C., Boyd-Graber, J., and Blei, D. M. (2009). Reading tea leaves: How humans interpret topic models. In *Advances in Neural Information Processing Systems 22 (NIPS 2009)*, 288–296. Authors' copy.
- Hoffman, M. D., Blei, D. M., and Bach, F. (2010). Online learning for latent Dirichlet allocation. In *Advances in Neural Information Processing Systems 23 (NIPS 2010)*, 856–864.
- Hoyle, A., Goel, P., Hian-Cheong, A., Peskov, D., Boyd-Graber, J., and Resnik, P. (2021). Is automated topic model evaluation broken? The incoherence of coherence. In *Advances in Neural Information Processing Systems 34 (NeurIPS 2021)*, 2018–2033. arXiv version 3 (27 October 2021); sections as numbered there.
- Lau, J. H., Newman, D., and Baldwin, T. (2014). Machine reading tea leaves: Automatically evaluating topic coherence and topic model quality. In *Proceedings of EACL 2014*, 530–539.
- Mimno, D., Wallach, H. M., Talley, E., Leenders, M., and McCallum, A. (2011). Optimizing semantic coherence in topic models. In *Proceedings of EMNLP 2011*, 262–272.
- Newman, D., Lau, J. H., Grieser, K., and Baldwin, T. (2010). Automatic evaluation of topic coherence. In *Proceedings of NAACL-HLT 2010*, 100–108.
- Rosen-Zvi, M., Griffiths, T., Steyvers, M., and Smyth, P. (2004). The author-topic model for authors and documents. In *Proceedings of UAI 2004*, 487–494.
- Wallach, H. M., Murray, I., Salakhutdinov, R., and Mimno, D. (2009). Evaluation methods for topic models. In *Proceedings of ICML 2009*, 1105–1112.
