---
title: Contrastive Training for Retrieval
summary: The loss that trains a bi-encoder to retrieve, worked on Cranfield query 185. InfoNCE as a softmax classification among one positive passage and sampled negatives, with the problems it was reached from; the optimal score proved to be a log density ratio, with the divergence bound and the mutual-information bound and its condition; the gradient, worked in exact fractions on a batch of three and checked two ways; in-batch negatives and the false negatives they bring; the temperature, the floor it puts under cosine scores and how many negatives share the push; what more random negatives change; noise-contrastive estimation; twenty training steps on Cranfield. Four worked problems.
tags: information retrieval, dense retrieval, contrastive learning, InfoNCE, bi-encoder, negative sampling, temperature
parent: text-embeddings-and-dense-retrieval
---

InfoNCE, the contrastive loss, trains a bi-encoder to pick a query's positive passage among candidates. For unrestricted scores, the optimal score, proved here, is the log ratio of the chances of drawing a passage as the query's positive and as a negative, plus a term in the query, so the negatives define what is learned. Cosine scores at temperature 1 floor the loss at 4.94 with 1,023 negatives. On Cranfield at the pinned model's temperature, one random negative gives 56.4% of relevant pairs almost no gradient. Twenty steps with 15 in-batch negatives raised the MiniLM checkpoint's nDCG@10 from 0.084 to 0.152 (median, 30 seeds), one negative to 0.131; raw cosines lowered it to 0.071. Limits: one collection, one small network, training on the abstracts searched.

Before it was trained on pairs of texts, the network behind this site's pinned encoder could barely tell a relevant abstract from any other. That network, the six-block MiniLM checkpoint, gives a Cranfield query a cosine of 0.835 on average with the abstracts judged relevant to it and 0.832 with the rest. After its makers trained it on pairs of related texts, the pair-trained MiniLM gives query 185, *experimental studies on panel flutter*, a cosine of 0.751 with abstract 856, *some experimental studies of panel flutter at mach 1.3*, and cosines of 0.200 and 0.143 with two abstracts judged relevant to other queries, *scale models for thermo-aeroelastic research* and a paper on heat conduction into a double-layer slab. The training that made this difference is a classification. The pinned model's card describes it in those terms: "given a sentence from the pair, the model should predict which out of a set of randomly sampled other sentences, was actually paired with it in our dataset". The network is charged the negative logarithm of the probability it gave the right one.

That loss is the **contrastive loss**, also called **InfoNCE**, the name van den Oord, Li and Vinyals (2018, §2.3) gave it. The passage paired with a query is its **positive**, written $p^+$; the other candidates are **negatives**, $p^-_1, \dots, p^-_n$. The loss matters because both dense retrievers the library examines were trained with it: the pair-trained MiniLM over cosines, with the other passages of each batch as negatives (its model card and `train_script.py`), and the dense passage retriever of Karpukhin et al. (2020, equation 2) over dot products. What the encoder learns to put near a query is decided by this loss, and above all by which passages it is given as negatives.

This page assumes the bi-encoder, pooling and the networks of [[sentence-and-passage-encoders|Sentence and Passage Encoders]], the softmax as [[building-self-attention|Building Self-Attention Step by Step]] and [[multinomial-and-softmax-regression|Multinomial and Softmax Regression]] use it, Gibbs' inequality from [[cross-entropy-and-kl-divergence|Cross-Entropy and Kullback–Leibler Divergence]], and [[mutual-information|Mutual Information]]. It is the site's home of the contrastive loss: its optimal score and bounds, its gradient, in-batch negatives and the temperature. It follows van den Oord, Li and Vinyals (2018, §2.3 and Appendix A.1), Poole et al. (2019, §2.3), Henderson et al. (2017, §4.4 and §4.6) and Chen et al. (2020, §2.1 and §5). The numbers on Cranfield and in the worked problems are computed by `tools/experiments/dense/contrastive-training-for-retrieval.py` in the site's repository, which fails if a number it checks is missing from the page. Three come from other scripts: the cosines before training, 0.835 and 0.832, from `sentence-and-passage-encoders.py` beside it, which this script reads and checks, and BM25's 0.368 from the script of [[dense-passage-retrieval|Dense Passage Retrieval]]. The training runs are made by `toytrain.py`.

## The loss classifies the positive among the candidates

The contrastive loss is the cross-entropy of a softmax classifier whose classes are the candidate passages of one query. Suppose a query $q$ comes with $n + 1$ candidate passages, of which exactly one, $p^+$, is relevant. For query 185 with abstracts 856, 184 and 5 as candidates, $n = 2$ and the positive is abstract 856. Number the candidates $p_0, p_1, \dots, p_n$ with $p_0 = p^+$. The encoder gives each a score $s_j = s(q, p_j)$: a dot product of the two vectors, or a cosine divided by a constant, as the section on temperature discusses. The model's probability that candidate $j$ is the relevant one is the softmax of the scores,

$$P_j = \frac{e^{s_j}}{\sum_{k=0}^{n} e^{s_k}} ,$$

and the loss for this query is the cross-entropy of that distribution against the truth, which puts all its mass on candidate 0:

$$\mathcal{L} = -\ln P_0 = -\ln \frac{e^{s(q, p^+)}}{e^{s(q, p^+)} + \sum_{j=1}^{n} e^{s(q, p^-_j)}} = -s_0 + \ln \sum_{k=0}^{n} e^{s_k} .$$

This is the loss of an $(n+1)$-way classifier, with one difference from the usual kind: the classes are not fixed. They are whatever passages happen to be the candidates, and each "class" is represented by a vector computed by the passage encoder, not by a row of a weight matrix.

Three properties follow at once from the formula.

- The loss is never negative, and it is zero only in the limit where the positive's score exceeds every negative's by an unbounded margin.
- If the encoder scores every candidate equally, $P_0 = 1/(n+1)$ and the loss is $\ln(n + 1)$. That is the loss of a guess, and the natural reference point: $\ln 2 = 0.693$ with one negative, $\ln 128 = 4.852$ with 127.
- Only differences of scores matter. Adding any quantity that depends on the query alone to all of its scores leaves every $P_j$ unchanged; Henderson et al. (2017, §4.4) note this invariance for their loss.

**One loss, reached from several problems.** The loss was in use under several names before it had one. Huang et al. (2013, §3.3, equations 5 to 7) trained a web-search model, DSSM, on clickthrough logs: they multiplied the cosine of a query's and a document's vectors by a "smoothing factor" $\gamma$, set on held-out data, took a softmax over the clicked document and four randomly selected unclicked ones, and minimized the negative log-likelihood of the clicked documents. Sohn (2016, §3) came to it from learning image embeddings. There the triplet loss compares an example with one negative at a time, which he argues makes updates unstable and convergence slow, since "towards the end of training, most randomly selected negative examples can no longer yield non-zero triplet loss error"; his multi-class N-pair loss compares the example with many negatives at once. Henderson et al. (2017, §4.3 and §4.4) trained a dot-product model that matches an email to a reply with it. Van den Oord, Li and Vinyals (2018, §2.3) named it InfoNCE and tied it to mutual information. Chen et al. (2020, §2.1) call the version with cosine scores and a temperature NT-Xent, the normalized temperature-scaled cross-entropy, and credit its earlier use to Sohn, to van den Oord and colleagues and to Wu et al. The retrieval papers mostly call it the negative log-likelihood of the positive passage (Karpukhin et al., 2020, equation 2). In the terms of [[learning-to-rank|learning to rank]] it is a listwise loss: ListNet's top one cross-entropy, with all of the target probability on the positive.

## The optimal score is a log ratio of two densities

If the encoder could represent any score function, the expected loss would be smallest when the score is the logarithm of how much more likely a passage is to be drawn as the query's positive than to be drawn as a negative, plus any term in the query alone. A loss says what the encoder is rewarded for, so this result says what contrastive training is aiming at.

The argument gives the candidates a probability model. The positive is drawn from the distribution of passages relevant to the query, and each negative is drawn independently from some fixed "noise" distribution over passages. Given the $n + 1$ candidates in a random order, Bayes' rule says how probable it is that each one is the positive, and the softmax can match that probability exactly when the score is the logarithm of a ratio of the two densities.

**The formal version.** Let $\pi(p \mid q)$ be the probability of drawing passage $p$ as the positive for $q$, and $\nu(p)$ the probability of drawing it as a negative. Draw the positive from $\pi(\cdot \mid q)$ and $n$ negatives independently from $\nu$, and put the positive at a position $J$ chosen uniformly from $0, \dots, n$. The probability of seeing the candidates $p_0, \dots, p_n$ with the positive at position $j$ is

$$\frac{1}{n+1}\; \pi(p_j \mid q) \prod_{l \ne j} \nu(p_l) = \frac{1}{n+1}\; \frac{\pi(p_j \mid q)}{\nu(p_j)} \prod_{l=0}^{n} \nu(p_l) .$$

The product over all $l$ and the factor $1/(n+1)$ are the same for every $j$. So by Bayes' rule the posterior probability that position $j$ holds the positive is

$$\Pr(J = j \mid p_0, \dots, p_n, q) = \frac{r(q, p_j)}{\sum_{k=0}^{n} r(q, p_k)}, \qquad r(q, p) = \frac{\pi(p \mid q)}{\nu(p)} .$$

This is the argument of van den Oord, Li and Vinyals (2018, §2.3, equation 5). Now compare it with the model's $P_j = e^{s_j} / \sum_k e^{s_k}$. The expected loss is the expected cross-entropy between the true posterior and the model's distribution, and a cross-entropy is smallest when the two distributions are equal: the difference between a cross-entropy and its minimum is a Kullback–Leibler divergence, which is zero only then, as [[cross-entropy-and-kl-divergence|Cross-Entropy and Kullback–Leibler Divergence]] proves. The two are equal for every set of candidates when $e^{s(q, p)}$ is proportional to $r(q, p)$, with a constant that may depend on $q$:

$$s^*(q, p) = \ln \frac{\pi(p \mid q)}{\nu(p)} + c(q) .$$

In words, the loss rewards a score that says how much more likely a passage is to be drawn as this query's positive than to be drawn as a negative. The optimal score does not depend on the number of negatives $n$, as van den Oord, Li and Vinyals (2018, §2.3) note. It does depend on the noise distribution $\nu$, with two consequences that later sections meet on real data. A passage that is common among the negatives has its score pushed down, whatever its content. And the negatives decide what the encoder learns to tell apart, which is why [[hard-negatives-and-distillation|Hard Negatives and Distillation]] is given to the choice of negatives.

Which quantity the optimal score is depends on where the negatives come from. If they are drawn uniformly from the collection, $\nu$ is a constant and the optimal score is $\ln \pi(p \mid q)$ up to a term in $q$ alone: the logarithm of the probability that the passage is the query's positive, with nothing subtracted for a popular passage. If they are drawn from the distribution of passages *as positives*, $m(p) = \sum_q \Pr(q)\, \pi(p \mid q)$, then $\ln(\pi(p \mid q) / m(p))$ is the pointwise mutual information of the query and the passage. In-batch negatives, described below, are draws of the second kind. [[word-embeddings|Word Embeddings]] proves the corresponding result for single words, where a simpler loss with one binary decision per pair leads to the same quantity shifted by a constant. Worked problem 2 checks the optimal score on a two-passage example.

**Removing the noise distribution from the optimum.** The dependence on $\nu$ can be cancelled inside the loss. Ma and Collins (2018, Figure 1) put $\bar s(q, p) = s(q, p) - \ln \nu(p)$ in the softmax in place of $s$. By the result above, the trained $\bar s$ then tends to $\ln(\pi(p \mid q)/\nu(p)) + c(q)$, so $s$ itself tends to $\ln \pi(p \mid q) + c(q)$, the conditional log-probability with no term for $\nu$. This needs $\nu$ to be known. Henderson et al. (2017, §4.6) met the uncorrected form in practice and repaired it after training, as the section on in-batch negatives describes; the site reads their repair as a correction of the same shape, with a language model's probability in place of $\nu$.

**A bound on how low the loss can go.** The loss of a uniform guess is $\ln(n+1)$. No score function gets further below that than the divergence between the two distributions the candidates are drawn from:

$$\ln(n + 1) - \mathbb{E}[\mathcal{L}] \;\le\; \mathrm{KL}(\pi \,\|\, \nu) = \sum_p \pi(p \mid q) \ln \frac{\pi(p \mid q)}{\nu(p)} ,$$

for one query $q$, any score function, and any $n$, where the expectation is over the positive drawn from $\pi(\cdot \mid q)$ and $n$ negatives drawn independently from $\nu$. In plain words: the encoder can tell the positive from the negatives only to the extent that positives and negatives are differently distributed.

The proof uses one general inequality. For two distributions $P$ and $Q$ on the same set and any function $T$ with $\mathbb{E}_Q[e^T]$ finite,

$$\mathbb{E}_P[T] \le \mathrm{KL}(P \,\|\, Q) + \ln \mathbb{E}_Q[e^T] .$$

To see it, let $Q'$ be the distribution with probabilities $Q'(x) = Q(x)\, e^{T(x)} / \mathbb{E}_Q[e^T]$. A Kullback–Leibler divergence is never negative, so $0 \le \mathrm{KL}(P \,\|\, Q') = \sum_x P(x) \ln \frac{P(x)}{Q(x)} - \mathbb{E}_P[T] + \ln \mathbb{E}_Q[e^T]$, which is the inequality rearranged.

Now apply it. Let $P$ be the distribution of the candidates $(p_0, \dots, p_n)$ as the loss sees them, $p_0$ from $\pi(\cdot \mid q)$ and the rest from $\nu$, and let $Q$ be the distribution in which all $n + 1$ are drawn from $\nu$. The two differ only in the first coordinate, so $\mathrm{KL}(P \,\|\, Q) = \mathrm{KL}(\pi \,\|\, \nu)$. Take

$$T(p_0, \dots, p_n) = \ln \frac{(n+1)\, e^{s(q, p_0)}}{\sum_{k=0}^{n} e^{s(q, p_k)}} .$$

Under $P$, $\mathbb{E}_P[T] = \ln(n+1) - \mathbb{E}[\mathcal{L}]$, by the definition of the loss. Under $Q$ the $n + 1$ candidates are exchangeable, so each has the same expected share of the softmax, and the shares sum to 1: $\mathbb{E}_Q\big[e^{s_0} / \sum_k e^{s_k}\big] = 1/(n+1)$, which gives $\mathbb{E}_Q[e^T] = 1$ and $\ln \mathbb{E}_Q[e^T] = 0$. The general inequality then reads $\ln(n+1) - \mathbb{E}[\mathcal{L}] \le \mathrm{KL}(\pi \,\|\, \nu)$.

**The bound on mutual information.** The name InfoNCE comes from a consequence of that bound. Suppose the negatives are independent draws from the marginal distribution of positives, $\nu = m$. Averaging the inequality over queries, the right side becomes $\sum_q \Pr(q)\, \mathrm{KL}(\pi(\cdot \mid q) \,\|\, m)$, which is the mutual information $I(q; p)$ between a query and its positive, as [[mutual-information|Mutual Information]] defines it. So

$$I(q; p) \ge \ln(n + 1) - \mathcal{L}_{n+1} ,$$

where $\mathcal{L}_{n+1}$ is the expected loss with $n + 1$ candidates, for any score function. Van den Oord, Li and Vinyals (2018, §2.3) state this bound, "which becomes tighter as N becomes larger", with a derivation in their Appendix A.1 that uses an approximation (their equation 8). Poole et al. (2019, §2.3, equation 10 and footnote 2) prove it without one, for candidates that are independent samples of positive pairs, each query scored against the passages of all the pairs. Poole et al. also note, crediting van den Oord et al., that the right side can never exceed $\ln(n + 1)$, since the loss is never negative. So the bound is loose whenever the true information exceeds $\ln(n + 1)$, however good the encoder: minimizing the loss raises a lower bound on the information the two vectors share, and the number of negatives caps how much of it the loss can register. The condition matters. With negatives drawn any other way, $\ln(n+1) - \mathcal{L}$ is bounded by the divergence above and need not be a bound on mutual information.

## The gradient pushes each negative in proportion to its probability

The gradient of the contrastive loss pulls a query toward its positive and pushes it away from each negative with a weight equal to the probability the model gave that negative. Training moves the encoder's weights down this gradient, which reaches the weights through the scores and then through the vectors, so we take it in those two steps.

**With respect to the scores.** From $\mathcal{L} = -s_0 + \ln \sum_k e^{s_k}$,

$$\frac{\partial \mathcal{L}}{\partial s_j} = -[j = 0] + \frac{e^{s_j}}{\sum_k e^{s_k}} = P_j - y_j ,$$

where $y_j$ is 1 for the positive and 0 for a negative. This is the familiar gradient of softmax cross-entropy: predicted probability minus target. The positive's score is pushed up in proportion to $1 - P_0$, the probability the model failed to give it. Each negative's score is pushed down in proportion to $P_j$, the probability the model wrongly gave it. The pushes sum to zero, since $\sum_j (P_j - y_j) = 0$.

**With respect to the vectors.** Take the score to be a dot product divided by a temperature $\tau$, $s_j = \vec{q} \cdot \vec{p}_j / \tau$ (with $\tau = 1$ this is the plain dot product of the dense passage retriever). Then $\partial s_j / \partial \vec{q} = \vec{p}_j / \tau$ and $\partial s_j / \partial \vec{p}_j = \vec{q} / \tau$, and by the chain rule

$$\frac{\partial \mathcal{L}}{\partial \vec{q}} = \frac{1}{\tau} \sum_{j=0}^{n} (P_j - y_j)\, \vec{p}_j = \frac{1}{\tau} \Big( \sum_{j=0}^{n} P_j \vec{p}_j - \vec{p}^{\,+} \Big), \qquad \frac{\partial \mathcal{L}}{\partial \vec{p}_j} = \frac{1}{\tau} (P_j - y_j)\, \vec{q} .$$

The first formula has a plain reading. $\sum_j P_j \vec{p}_j$ is the average candidate vector under the model's own beliefs. Gradient descent moves the query vector along $\vec{p}^{\,+} - \sum_j P_j \vec{p}_j$: toward the positive and away from where the model currently thinks the answer is. When the model is already right, $P_0$ is near 1, the average is near $\vec{p}^{\,+}$, and the step is near zero. Written out, the step is along $(1 - P_0)\,\vec{p}^{\,+} - \sum_{j=1}^{n} P_j \vec{p}_j$. That is the shape of Rocchio's update in [[relevance-feedback|relevance feedback]], which moves a query toward the judged relevant documents and away from the nonrelevant ones; here the nonrelevant side is weighted by the probabilities the model wrongly gave it. The second formula says the positive passage is pulled toward the query with weight $1 - P_0$ and each negative is pushed away from it with weight $P_j$. A negative the model already ranks far below the positive has $P_j$ near zero and is hardly moved. Chen et al. (2020, §5.1 and Table 2) make the same point from the gradients of several losses: cross-entropy weighs the negatives "by their relative hardness" and the other objectives they compare do not, so those need negatives mined for them.

**For a whole batch.** With $B$ queries, row $i$ of a score matrix $S$ holds the scores of query $i$ against a common list of passages, and the batch loss is the mean of the $B$ row losses. Write $\mathbf{Q}$ for the matrix whose rows are the query vectors, $\mathbf{P}$ for the passage vectors, $S = \mathbf{Q}\mathbf{P}^{\mathsf{T}} / \tau$, and $G$ for the matrix of row-wise softmax probabilities minus the matrix $Y$ that has a 1 where row $i$'s positive is. Applying the two formulas row by row and summing,

$$\frac{\partial \mathcal{L}}{\partial \mathbf{Q}} = \frac{1}{B\tau}\, G\, \mathbf{P}, \qquad \frac{\partial \mathcal{L}}{\partial \mathbf{P}} = \frac{1}{B\tau}\, G^{\mathsf{T}} \mathbf{Q} .$$

A passage's gradient collects a term from every query that scored it, as a positive for one and a negative for the others.

**Through length normalization.** Most encoders, the pinned model among them, divide each vector by its length before scoring. If $\vec{x} = \vec{u} / \lvert \vec{u} \rvert$ and $\vec{g} = \partial \mathcal{L} / \partial \vec{x}$ is the gradient with respect to the unit vector, the gradient with respect to the raw vector is

$$\frac{\partial \mathcal{L}}{\partial \vec{u}} = \frac{1}{\lvert \vec{u} \rvert} \big( \vec{g} - (\vec{g} \cdot \vec{x})\, \vec{x} \big) .$$

To derive it, differentiate $x_a = u_a / \lvert \vec{u} \rvert$ with respect to $u_b$, using $\partial \lvert \vec{u} \rvert / \partial u_b = u_b / \lvert \vec{u} \rvert$:

$$\frac{\partial x_a}{\partial u_b} = \frac{[a = b]}{\lvert \vec{u} \rvert} - \frac{u_a u_b}{\lvert \vec{u} \rvert^3} = \frac{1}{\lvert \vec{u} \rvert} \big( [a = b] - x_a x_b \big) ,$$

and then $\partial \mathcal{L} / \partial u_b = \sum_a g_a\, \partial x_a / \partial u_b = (g_b - (\vec{g} \cdot \vec{x}) x_b) / \lvert \vec{u} \rvert$. The bracket removes from $\vec{g}$ its component along $\vec{x}$. The result is orthogonal to $\vec{u}$: lengthening a vector does not change any cosine, so the loss has no slope in that direction. The script checks this formula, and the orthogonality, on the batch of three below.

## The gradient worked by hand on a batch of three

A batch of three queries and three passages in two dimensions, with dot-product scores and $\tau = 1$, shows every quantity of the gradient in exact fractions. Passage $j$ is the positive of query $j$. The vectors are chosen so that every exponential is a rational number:

$$\vec{p}_1 = (1, 1), \quad \vec{p}_2 = (1, 0), \quad \vec{p}_3 = (0, 1); \qquad \vec{q}_1 = (\ln 2, \ln 3), \quad \vec{q}_2 = (\ln 4, -\ln 2), \quad \vec{q}_3 = (0, \ln 3) .$$

Numerically the query vectors are $(0.693, 1.099)$, $(1.386, -0.693)$ and $(0, 1.099)$.

**Scores.** For query 1, $e^{\vec{q}_1 \cdot \vec{p}_1} = e^{\ln 2 + \ln 3} = 6$, $e^{\vec{q}_1 \cdot \vec{p}_2} = 2$ and $e^{\vec{q}_1 \cdot \vec{p}_3} = 3$. Doing the same for the other two queries gives the matrix of exponentiated scores, rows for queries and columns for passages:

| | $\vec{p}_1$ | $\vec{p}_2$ | $\vec{p}_3$ | Row sum |
|---|---|---|---|---|
| $\vec{q}_1$ | 6 | 2 | 3 | 11 |
| $\vec{q}_2$ | 2 | 4 | 1/2 | 13/2 |
| $\vec{q}_3$ | 3 | 1 | 3 | 7 |

**Probabilities.** Dividing each row by its sum:

| | $\vec{p}_1$ | $\vec{p}_2$ | $\vec{p}_3$ |
|---|---|---|---|
| $\vec{q}_1$ | 6/11 | 2/11 | 3/11 |
| $\vec{q}_2$ | 4/13 | 8/13 | 1/13 |
| $\vec{q}_3$ | 3/7 | 1/7 | 3/7 |

The positives are on the diagonal. Query 3 has a problem: passage 1 scores exactly as high as its own positive, so the model gives each a probability of 3/7.

**Losses.** The three row losses are $\ln(11/6) = 0.606$, $\ln(13/8) = 0.486$ and $\ln(7/3) = 0.847$. The batch loss is their mean,

$$\mathcal{L} = \tfrac{1}{3} \ln \Big( \tfrac{11}{6} \cdot \tfrac{13}{8} \cdot \tfrac{7}{3} \Big) = \tfrac{1}{3} \ln \tfrac{1001}{144} = 0.646 ,$$

against $\ln 3 = 1.099$ for a uniform guess.

**Gradient with respect to the scores.** Subtracting 1 on the diagonal gives $G$:

| | $\vec{p}_1$ | $\vec{p}_2$ | $\vec{p}_3$ |
|---|---|---|---|
| $\vec{q}_1$ | −5/11 | 2/11 | 3/11 |
| $\vec{q}_2$ | 4/13 | −5/13 | 1/13 |
| $\vec{q}_3$ | 3/7 | 1/7 | −4/7 |

Each row sums to zero.

**Gradient with respect to the query vectors.** For each query, $\partial \mathcal{L}_i / \partial \vec{q}_i = \sum_j G_{ij} \vec{p}_j$ (its own loss, before the factor $1/B$):

- $\vec{q}_1$: $-\tfrac{5}{11}(1,1) + \tfrac{2}{11}(1,0) + \tfrac{3}{11}(0,1) = (-\tfrac{3}{11}, -\tfrac{2}{11})$.
- $\vec{q}_2$: $\tfrac{4}{13}(1,1) - \tfrac{5}{13}(1,0) + \tfrac{1}{13}(0,1) = (-\tfrac{1}{13}, \tfrac{5}{13})$.
- $\vec{q}_3$: $\tfrac{3}{7}(1,1) + \tfrac{1}{7}(1,0) - \tfrac{4}{7}(0,1) = (\tfrac{4}{7}, -\tfrac{1}{7})$.

Gradient descent moves each query against its gradient. Query 1 moves along $(\tfrac{3}{11}, \tfrac{2}{11})$, toward its positive $(1, 1)$. Query 3 is the instructive one. The model's average passage for it is $\tfrac{3}{7}(1,1) + \tfrac{1}{7}(1,0) + \tfrac{3}{7}(0,1) = (\tfrac{4}{7}, \tfrac{6}{7})$, its positive is $(0, 1)$, and it moves along the difference, $(-\tfrac{4}{7}, \tfrac{1}{7})$: up a little, toward its positive, and strongly to the left, away from the passage that tied with it. The negative that the model confuses with the positive is the one that shapes the step.

**Gradient with respect to the passage vectors.** For the batch loss, $\partial \mathcal{L} / \partial \vec{p}_j = \tfrac{1}{3} \sum_i G_{ij} \vec{q}_i$. For passage 1 this is $\tfrac{1}{3}\big({-\tfrac{5}{11}} \vec{q}_1 + \tfrac{4}{13} \vec{q}_2 + \tfrac{3}{7} \vec{q}_3\big) = (0.037, -0.081)$; for passages 2 and 3 it is $(-0.136, 0.208)$ and $(0.099, -0.127)$. Passage 1 is pulled toward query 1, whose positive it is, and pushed away from queries 2 and 3.

**The check.** The script computes all of this in exact fractions. It then compares the gradients with central finite differences of the loss, which agree to within $10^{-10}$, and with PyTorch's automatic differentiation, which agrees to within $10^{-16}$.

**One step.** Moving every vector one unit against its gradient (a learning rate of 1, large, for illustration) lowers the batch loss from 0.646 to 0.497. The probabilities of the three positives go from 0.545, 0.615 and 0.429 to 0.583, 0.752 and 0.514. Query 3's tie is broken.

**The other direction.** The matrix can also be read by columns: for each passage, which of the three queries is its own? Dividing each column of the first table by its sum gives the diagonal 6/11, 4/7 and 6/13, and the loss $\tfrac{1}{3} \ln\big(\tfrac{11}{6} \cdot \tfrac{7}{4} \cdot \tfrac{13}{6}\big) = \tfrac{1}{3} \ln \tfrac{1001}{144} = 0.646$, equal to the row loss here by coincidence of the numbers. Some training scripts average the two directions. The script that trained the pinned model does so for pairs without an explicit hard negative, with a comment crediting the symmetric loss to CLIP (`train_script.py`); for triples with a hard negative it uses the query-to-passage direction alone.

## In-batch negatives make many negatives cheap

In-batch negatives score every query of a batch against every passage of the batch, as the batch of three did, and that is what makes contrastive training with many negatives affordable. Encoding a passage is the expensive step: a forward pass through the transformer and, in training, a backward pass. If each of $B$ queries came with its own positive and its own $n$ negatives, a batch would need $B(1 + n)$ passage encodings. With **in-batch negatives**, the batch is $B$ pairs $(q_i, p_i^+)$, and the positive of every other pair serves as a negative for query $i$. The encoder runs on $B$ queries and $B$ passages, and one matrix product gives all $B^2$ scores. Each query has $n = B - 1$ negatives.

| Batch size $B$ | Texts encoded | Scores | Negatives per query | Texts encoded if each query had its own $B - 1$ negatives |
|---|---|---|---|---|
| 3 | 6 | 9 | 2 | 12 |
| 128 | 256 | 16,384 | 127 | 16,512 |
| 1,024 | 2,048 | 1,048,576 | 1,023 | 1,049,600 |

At a batch of 128, sharing saves a factor of 64.5 in encodings. Sohn (2016, §3.2 and Figure 2) made the same count for image embeddings, $2N$ passes for $N$ pairs against $(N+1)N$ for $N$ queries with their own negatives. Henderson et al. (2017, §4.4) describe the device for their reply-suggestion model, treating the responses of the other examples in the batch as negatives, and note that the negatives a given input sees change at every pass because the batches are reshuffled. [[dense-passage-retrieval|Dense Passage Retrieval]] trained with a batch of 128. The pinned model's card gives a batch of 1,024.

In-batch negatives have two properties that follow from the derivation of the optimal score.

**They are drawn from the positives' distribution.** A negative for query $i$ is the positive of some other training pair. So the noise distribution $\nu$ is the distribution of passages that appear as positives, not of all passages, and a passage that is the answer to many training queries is over-represented among the negatives. The optimal score subtracts $\ln \nu(p)$, so such popular passages are scored down. Henderson et al. (2017, §4.6) observed this in their system: "common responses with high prior likelihood appear more often as negative examples", and the model came to favor "specific and long responses instead of short and generic ones". They corrected it by adding to each reply's score its log-probability under a language model, times a weight tuned in online experiments (their equation 6).

**Some of them are not negatives at all.** Nothing guarantees that the positive of another query is irrelevant to this one. Sohn's batches avoided the problem by construction, since each of his $N$ pairs came from a different class (2016, §3.2); a batch of queries and passages has no classes to separate. On Cranfield the judgments let us count. Draw two different queries and one relevant abstract for each: the probability that the second query's abstract is also judged relevant to the first is 0.68%. That is small for one pair and adds up over a batch. In a batch of $B$ pairs there are $B(B-1)$ in-batch negatives, so the expected number of false ones is 0.38 at $B = 8$, 6.8 at $B = 32$ and 111 at $B = 128$, a little under one per query. Over 30 seeds of 2,000 random batches each, the share of batches with at least one false negative has a median of 0.263 at $B = 8$ (quartiles 0.258 and 0.272) and 0.996 at $B = 32$ (0.995 and 0.997).

**Example (false negatives in a batch of three).** Cranfield queries 1 and 2 both concern aeroelastic problems of high-speed aircraft, and they share relevant abstracts. Put the pairs (query 185, abstract 856), (query 1, abstract 184) and (query 2, abstract 12) in a batch. Abstract 12 is judged relevant to query 1 as well, and the encoder gives it a cosine of 0.595 with query 1, against 0.653 for query 1's own positive. At the temperature the pinned model was trained with, the loss assigns query 1 a probability of 0.763 for its positive and 0.237 for abstract 12, and its gradient pushes query 1 away from an abstract that answers it. Query 2's row holds two more false negatives, since abstracts 184 and 856 are both judged relevant to query 2; the encoder already gives query 2's own positive a probability of 0.998, so they cost little here. The batch loss is 0.091, where the same batch with an unrelated third pair has a loss of 0.0005. What to do about such negatives is part of [[hard-negatives-and-distillation|Hard Negatives and Distillation]].

## Temperature sets how many negatives share the push

With dot-product scores, as in the dense passage retriever, the encoder can make a score as large as it likes by lengthening its vectors. With cosine scores it cannot: a cosine lies between $-1$ and $1$. That bound keeps the loss from becoming small, by an amount that is easy to compute, and dividing the cosines by a temperature removes it.

**The floor.** Let the scores be cosines divided by a temperature, $s_j = \cos(\vec{q}, \vec{p}_j) / \tau$. The best the encoder can do for one query is a cosine of 1 with the positive and $-1$ with every negative. Since $P_0$ increases with the positive's score and decreases with each negative's, no other arrangement gives a larger $P_0$, and so

$$\mathcal{L} \ge -\ln \frac{e^{1/\tau}}{e^{1/\tau} + n\, e^{-1/\tau}} = \ln\big( 1 + n\, e^{-2/\tau} \big) .$$

At $\tau = 1$, raw cosines, the floor is high:

| Negatives $n$ | $\tau$ | Floor $\ln(1 + n e^{-2/\tau})$ | Loss of a uniform guess, $\ln(n+1)$ |
|---|---|---|---|
| 2 | 1 | 0.240 | 1.099 |
| 127 | 1 | 2.90 | 4.852 |
| 1,023 | 1 | 4.94 | 6.931 |
| 1,023 | 0.5 | 2.98 | 6.931 |
| 1,023 | 0.2 | 0.0454 | 6.931 |
| 1,023 | 0.1 | 0.00000211 | 6.931 |

With 1,023 negatives and raw cosines, a perfect encoder still has a loss of 4.94. It can never be more confident than $P_0 = e^{-4.94}$, less than 1%, and since every negative keeps a share of the probability, every negative keeps pushing, however far away it already is. The floor is reached only if every negative sits at the single point opposite the query, and with in-batch negatives in a batch of three or more that cannot hold for every query at once. If it did, each query would coincide with its own positive, and each passage would be opposite every other query, hence opposite every other passage; but two passages that are both opposite a third are equal, not opposite.

Dividing by a small $\tau$ stretches the range of scores from $[-1, 1]$ to $[-1/\tau, 1/\tau]$ and removes the floor. The pinned model's training script multiplies cosines by a scale of 20, which is $\tau = 0.05$; its help text reads "Use 20 for cossim, and 1 when you work with unnormalized embeddings with dot product". With 1,023 negatives the floor at that scale is $1023\, e^{-40}$, about $4 \times 10^{-15}$. DSSM's "smoothing factor" played the same part, a multiplier on cosines set on held-out data (Huang et al., 2013, §3.3).

**Three Cranfield pairs.** Take query 185 with abstract 856, query 1 with abstract 184, and query 3 (on heat conduction in composite slabs) with abstract 5, each abstract judged relevant to its query and to none of the other two. The pinned model gives these cosines:

| | Abstract 856 | Abstract 184 | Abstract 5 |
|---|---|---|---|
| Query 185 | 0.751 | 0.200 | 0.143 |
| Query 1 | 0.217 | 0.653 | 0.304 |
| Query 3 | 0.155 | 0.201 | 0.605 |

The encoder plainly has these right: each diagonal entry is at least twice any other in its row. Yet at $\tau = 1$ the loss of the batch is 0.814, and the probabilities of the three positives are 0.471, 0.425 and 0.434. Differences of half a unit between scores are not much to a softmax. At $\tau = 0.05$ the same cosines give a loss of 0.0005.

**Temperature decides which negatives matter.** The share of the total push on the negatives that goes to negative $j$ is $P_j / \sum_{k \ge 1} P_k = e^{s_j} / \sum_{k \ge 1} e^{s_k}$, a softmax over the negatives alone. As $\tau \to \infty$ all scores shrink to zero and the shares become equal, $1/n$ each. As $\tau \to 0$ the largest score dominates: if negative $h$ has the highest cosine and the next highest is lower by $\delta > 0$, every other share is at most $e^{-\delta/\tau}$ times that of $h$, which tends to zero, so the whole push goes to the single hardest negative.

The script measures this on Cranfield. For each of the 1,612 relevant query-abstract pairs it takes every abstract not judged relevant to the query as a negative, a median of 1,391 of them, and computes the shares at seven temperatures. The **effective number of negatives** is the reciprocal of the sum of the squared shares: it is $n$ when the shares are equal and 1 when one negative has it all.

| $\tau$ | Effective number of negatives (median) | Share of the hardest negative (median) | Mean loss |
|---|---|---|---|
| 1 | 1,371.7 | 0.001 | 6.98 |
| 0.5 | 1,317.9 | 0.002 | 6.74 |
| 0.2 | 987.4 | 0.005 | 6.11 |
| 0.1 | 319.2 | 0.024 | 5.36 |
| 0.05 | 18.1 | 0.185 | 5.20 |
| 0.02 | 1.6 | 0.770 | 9.25 |
| 0.01 | 1.1 | 0.969 | 17.75 |

At $\tau = 1$ all 1,391 negatives push about equally. At $\tau = 0.05$ the push is spread as if over about 18 equally weighted negatives, mostly the abstracts nearest the query. At $\tau = 0.01$ a single abstract takes 97% of it. Of the seven temperatures, the mean loss is lowest at 0.05, the one the encoder was trained with; the site reads this as the mark of scores fitted at that scale, which these measurements do not test. A very low temperature makes training depend on one negative per query, which is a risk when that negative may be a relevant abstract nobody judged.

**What the published comparisons found.** Chen et al. (2020, §5.1 and Table 5) trained image representations (ResNet-50 on ImageNet, with the softmax over 4,096 examples) at four temperatures with cosine scores and measured the accuracy of a linear classifier on the learned vectors: 59.7% at $\tau = 0.05$, 64.4% at 0.1, 60.7% at 0.5 and 58.0% at 1, and 57.2% and 57.0% without normalization at $\tau = 10$ and 100. They conclude that "without normalization and proper temperature scaling, performance is significantly worse". Their table also gives the entropy of the softmax, 1.0 at $\tau = 0.05$ against 8.3 at 1, a measure of spread like the effective number above, and at the lowest temperature, where the softmax was most concentrated, the representation was not the best. Gao, Yao and Chen (2021, Appendix D and Table D.1) trained sentence embeddings and report Spearman correlations (times 100) on the development set of the STS benchmark: 86.2 for cosine at $\tau = 0.05$ against 85.9 for a dot product, 82.0 at 0.1 and 64.0 at $\tau = 1$. Both tables give one number per setting, with no spread over repeated runs. In both, raw cosines did worst of the normalized settings, and the best temperature differed: 0.1 for the image model, 0.05 for the sentence model.

## What more random negatives change

The optimal score does not depend on the number of negatives, yet with more random negatives each training pair carries more gradient. The gradient explains the difference: a negative teaches in proportion to the probability $P_j$ the model gives it, and a few random negatives are usually too easy to be given any.

The script measures this with the pinned model as a fixed scorer at $\tau = 0.05$. For each of the 1,612 relevant pairs it draws $n$ negatives at random from the abstracts not judged relevant, computes the loss, the probability of the positive, and the length of the gradient with respect to the query vector, $\lvert \sum_j P_j \vec{p}_j - \vec{p}^{\,+} \rvert / \tau$, and averages over the pairs. The table gives the median over 30 seeds.

| Negatives $n$ | Mean loss | Mean $P_0$ | Mean gradient length | Share of pairs with $P_0 > 0.99$ | $\ln(n+1)$ | $\ln(n+1) - \text{loss}$ (the InfoNCE estimate) |
|---|---|---|---|---|---|---|
| 1 | 0.200 | 0.897 | 2.29 | 0.564 | 0.693 | 0.493 |
| 7 | 0.795 | 0.667 | 6.27 | 0.177 | 2.079 | 1.284 |
| 31 | 1.660 | 0.431 | 9.58 | 0.041 | 3.466 | 1.806 |
| 127 | 2.799 | 0.234 | 11.99 | 0.006 | 4.852 | 2.053 |
| 255 | 3.446 | 0.159 | 12.83 | 0.002 | 5.545 | 2.099 |
| 511 | 4.138 | 0.102 | 13.43 | 0.001 | 6.238 | 2.100 |
| 1,023 | 4.871 | 0.061 | 13.83 | 0.000 | 6.931 | 2.060 |

The seeds agree closely: at $n = 1$ the interquartile range of the mean loss over the 30 seeds is 0.022.

Three things are in the table.

- **With one random negative, more than half the pairs teach almost nothing.** For 56.4% of the pairs the encoder already gives the positive a probability above 0.99, so the gradient from that pair is almost zero. With 127 negatives that share is 0.6%. More negatives make it more likely that at least one of them is hard enough to matter.
- **The gradient grows with the number of negatives.** Its mean length is 2.29 with one negative and 13.83 with 1,023. Each step carries more correction.
- **The distance below a uniform guess levels off.** The last column is $\ln(n+1)$ minus the loss, the quantity the mutual-information bound is about. It is not a bound on mutual information here, because this experiment does not meet the bound's condition: the negatives are drawn uniformly from the abstracts not judged relevant, not from the distribution of positives. It is how far below a uniform guess this encoder gets. With one negative it cannot exceed $\ln 2 = 0.693$, and it is 0.493. It rises to 2.100 at 511 negatives and is 2.060 at 1,023. The plateau is the encoder's, not the cap's: at 1,023 negatives the cap is 6.931. For scale, if Cranfield's 1,612 relevant pairs are taken as equally likely, the mutual information between query and relevant abstract is 4.35 nats.

The published effects of batch size are consistent with this mechanism, though none of them isolates it. Henderson et al. (2017, §5.2 and Table 2) report that their dot-product model, asked to pick the true reply among 100 candidates, was right first time for 48% of emails when trained with batches of 25 and 52% with batches of 50, one number per setting, with no spread reported. The ablation of Karpukhin et al. (2020, §5.2 and Table 3), on the development set of Natural Questions, raised top-20 retrieval accuracy from 69.1% with 7 in-batch negatives to 70.8% with 31 and 73.0% with 127, one number per setting, with no spread reported; the authors offer a reason of their own, that in-batch training "produces more pairs and thus increases the number of training examples, which might contribute to the good model performance". Chen et al. (2020, §5.2 and Figure 9) found, for image representations, that larger batches "have a significant advantage" when training is short, 100 epochs, and that with longer training "the gaps between different batch sizes decrease or disappear, provided the batches are randomly resampled", each bar a single run; their reading is that "larger batch sizes provide more negative examples, facilitating convergence". Not every study found an effect. Gao, Yao and Chen (2021, Appendix A) searched batch sizes from 64 to 512 for sentence embeddings and found their method "not sensitive to batch sizes as long as tuning the learning rates accordingly", which they suggest is "probably" because their models start from pretrained checkpoints.

Even 1,023 random negatives leave the mean $P_0$ at 0.061 on this collection. The site's reading, untested, is that Cranfield's abstracts are all about aerodynamics, so that many abstracts not judged relevant to a query are close to it. Whether those are hard negatives or unjudged positives is the question [[hard-negatives-and-distillation|Hard Negatives and Distillation]] takes up.

## Noise-contrastive estimation: the binary version of the idea

The "NCE" in InfoNCE is **noise-contrastive estimation**, a method from statistics for a different problem: fitting a probability model whose normalizing constant cannot be computed. Gutmann and Hyvärinen (2010, §2) generate artificial noise samples and train a logistic regression to tell data from noise, using the model's log-density inside the classifier; in their words, the idea is "learning by comparison". A hard problem of density estimation becomes a problem of classification. The classifier's input is $\ln p_m(u) - \ln p_n(u)$, the model's log-density minus the noise's (their equation 5), and at the optimum the model density equals the data density (their Theorem 1). They show that this gives a consistent estimator of the model's parameters (Theorem 2) and that the normalizing constant can be estimated as one more parameter. The site notes the parallel: the logistic classifier, too, ends with the log ratio of data to noise as its score, as the optimal contrastive score does.

That version is a binary decision per sample: data or noise. The loss of this page is the other variant, a choice of one among $n + 1$. Ma and Collins (2018) analyze the two for conditional models and call them the binary and the ranking objectives. They prove that the ranking objective gives consistent estimates under weaker assumptions (their Theorem 3.1, stated formally in their §4): the binary objective needs the model's normalizer to be the same for every input, or the score function to be able to absorb it, and the ranking objective does not. Both reach the efficiency of maximum likelihood as the number of negatives grows. For a retriever the ranking objective fits the task: it depends only on differences between one query's scores, so a normalizer that varies from query to query never enters it, and a retriever uses only the order of a query's scores. The site reads a result of Henderson et al. (2017, §5.2) as a measured advantage of the same kind: training with in-batch negatives and a softmax gave "a consistent 20% reduction in error rate" in picking the true reply, against training the same model as a classifier with a sigmoid loss.

The binary variant, simplified further, is the negative sampling that trains word vectors, and [[word-embeddings|Word Embeddings]] derives it.

## Twenty training steps on Cranfield

The other sections measure a finished encoder. To see the loss do its work, the script `toytrain.py` trains one, at the smallest scale that shows an effect.

**What full-scale training takes, and what is done here.** The pinned model's card reports 100,000 steps at a batch of 1,024 on a TPU v3-8, sampling by weight from datasets that hold 1,170,060,424 training tuples in all, with texts cut at 128 tokens. The dense passage retriever was trained on about 59,000 Natural Questions questions for up to 40 epochs, and its experiments ran on eight 32GB graphics processors (Karpukhin et al., 2020, §5 and §6.1). Training on MS MARCO, the large passage-ranking collection that is among the pinned model's training data, is likewise out of reach of a laptop processor; the effectiveness numbers for training at that scale are those the papers report. What a laptop can do is twenty steps.

- **The network.** The MiniLM checkpoint, the six-block network that has had no training on pairs (`nreimers/MiniLM-L6-H384-uncased`, revision `3276f0fac9d818781d7a1327b3ff818fc4e643c0`) and the starting point of the pinned model. [[sentence-and-passage-encoders|Sentence and Passage Encoders]] shows that its pooled vectors retrieve almost nothing. All of its weights are trained, through mean pooling and length normalization.
- **The pairs.** The title of a Cranfield abstract as the "query" and the abstract without its title as the "passage": 1,392 pairs. No Cranfield query and no relevance judgment is used.
- **The training.** Batches of 16 pairs, 20 steps, so 320 pairs are seen, with the loss of this page over in-batch negatives, the AdamW optimizer at a learning rate of $5 \times 10^{-5}$, and dropout left on as the checkpoint configures it. Titles are cut at 32 word pieces and bodies at 64.
- **The test.** The trained network embeds the 1,400 abstracts and the 225 Cranfield queries, cut at 64 word pieces, and abstracts are ranked by cosine. Before any training this gives an nDCG@10 of 0.084 and a recall@100 of 0.263. [[sentence-and-passage-encoders|Sentence and Passage Encoders]] reports 0.034 and 0.168 for the same checkpoint, which there reads 256 word pieces. The cut is the whole difference: the same evaluation run at 256 word pieces gives 0.034 and 0.168 again.
- **Three conditions, 30 seeds each.** *All negatives*: $\tau = 0.05$ and all 15 in-batch negatives. *One negative*: $\tau = 0.05$, with each query's loss computed against its positive and one of the other passages chosen at random. *Raw cosine*: $\tau = 1$ with all 15 negatives. The seeds are 0 to 29. A seed fixes the batches and the dropout generator, which are therefore the same in all three conditions, and that is what justifies comparing the conditions seed by seed; a second generator, seeded separately, picks the one negative kept in the second condition.

| Condition | Loss at step 1 | Loss, last 5 steps | nDCG@10, median [quartiles] | Recall@100, median [quartiles] |
|---|---|---|---|---|
| No training | | | 0.084 | 0.263 |
| All 15 negatives, $\tau = 0.05$ | 2.49 | 1.45 | 0.152 [0.147, 0.157] | 0.444 [0.438, 0.457] |
| One negative, $\tau = 0.05$ | 0.56 | 0.33 | 0.131 [0.127, 0.136] | 0.391 [0.374, 0.406] |
| All 15 negatives, $\tau = 1$ | 2.76 | 2.58 | 0.071 [0.066, 0.076] | 0.249 [0.236, 0.266] |

{{figure: toy-training.svg | nDCG@10 on Cranfield's 225 queries after twenty training steps, one dot per seed, for the three conditions; the horizontal line is the network before training. Notice that every run at the low temperature lies above the line, that the runs with 15 negatives sit higher than the runs with one though the two clouds overlap, and that training on raw cosines leaves the network below where it started in all but one run.}}

The losses are medians over the 30 seeds. The two loss columns of different rows are not comparable with each other, since a loss against one negative starts near $\ln 2$ and a loss against 15 starts near $\ln 16 = 2.77$.

Three results.

- **In this run, twenty steps changed what the vectors are for.** With all 15 negatives at $\tau = 0.05$, nDCG@10 goes from 0.084 to a median of 0.152 and recall@100 from 0.263 to 0.444. Every one of the 30 runs ends above the checkpoint as it was before training; the lowest scores 0.134 and the highest 0.166. The network has seen 320 title-abstract pairs and no query.
- **In this run, more negatives per query helped, with the same data and the same number of steps.** With one negative per query the median is 0.131. The comparison is paired, since both conditions see the same batches: the run with 15 negatives is ahead in all 30 seeds, by a median of 0.018 (the smallest difference is 0.006 and the largest 0.051), which a two-sided sign test puts at $p = 2^{-29}$, about $1.9 \times 10^{-9}$. The two clouds of runs overlap, with the one-negative runs reaching 0.149 at best, so it is the pairing by seed that makes the difference plain.
- **On raw cosines, twenty steps did harm.** At $\tau = 1$ the loss moves from 2.76 to 2.58 in twenty steps, having started near $\ln 16 = 2.77$; its floor of $\ln(1 + 15 e^{-2}) = 1.11$ is far below and is not what stopped it. The vectors it produces retrieve worse than the checkpoint's own: a median nDCG@10 of 0.071, below the checkpoint's 0.084 in 29 of the 30 seeds. The site's reading, which these runs do not test, is the one the temperature section suggests: at $\tau = 1$ the gradient is spread almost evenly over the negatives, so a few steps move the vectors without sorting them.

Three cautions limit what these runs show. The gains are large relative to the starting point and small in absolute terms: about 0.15 is far below BM25's 0.368 and the pinned model's 0.382. BM25 reads whole abstracts and the pinned model 256 word pieces; scored as these runs are, at 64 word pieces, the pinned model gives 0.357. The distance from about 0.15 to 0.357, at the same cut and from the same starting checkpoint, is what the pinned model's full-scale training adds to twenty steps on 320 pairs. The pairs come from the same abstracts that are then searched, so the runs adapt the network to this collection and say nothing about transfer to another. And 15 negatives against one is a narrow range; the reported benefits of large batches concern hundreds or thousands.

## Terms used on this page

- **Contrastive loss, InfoNCE:** the cross-entropy of a softmax over one positive and $n$ negatives, $-\ln P_0$.
- **Positive, negative:** the passage paired with a query in training; any other candidate it is scored against.
- **Noise distribution:** the distribution $\nu$ the negatives are drawn from.
- **In-batch negatives:** the positives of the other pairs in a training batch, used as each query's negatives.
- **False negative:** a negative that is in fact relevant to the query.
- **Temperature:** the divisor $\tau$ of the scores before the softmax; a scale of 20 is $\tau = 0.05$.
- **Effective number of negatives:** the reciprocal of the sum of the squared shares of the push on the negatives.
- **Noise-contrastive estimation:** fitting a model by classifying data against noise samples, as a binary decision or, in its ranking form, as a choice among candidates.

## Worked problems

These problems are the site's own, posed on small exact cases to exercise each result of the page. The script recomputes each number under "Worked problems" or in the section the problem refers to.

**Problem 1 (a loss by hand, and the effect of temperature).** A query has four candidates with scores 2, 1, 0 and −1 before any scaling, the first being the positive. Compute the loss, the probability of the positive and the share of the push that falls on the hardest negative, at $\tau = 1$ and at $\tau = 1/2$.

*Solution.* At $\tau = 1$ the exponentials are $e^2 = 7.389$, $e = 2.718$, $1$ and $e^{-1} = 0.368$, with sum 11.475. So $P_0 = 7.389 / 11.475 = 0.644$ and the loss is $-\ln 0.644 = 0.440$. The three negatives hold $2.718 + 1 + 0.368 = 4.086$ of the sum, and the hardest holds $2.718 / 4.086 = 0.665$ of that. At $\tau = 1/2$ the scores double to 4, 2, 0, −2, with exponentials 54.598, 7.389, 1 and 0.135 and sum 63.123. Now $P_0 = 54.598 / 63.123 = 0.865$, the loss is 0.145, and the hardest negative's share is $7.389 / 8.524 = 0.867$. Halving the temperature made the same scores look more decisive and moved the push further onto the hardest negative, as the limits in the temperature section predict.

**Problem 2 (the optimal score).** A collection has two passages. For a certain query the positive is passage $a$ with probability 0.8 and passage $b$ with probability 0.2. Negatives are drawn from the two passages with equal probability, and there is one negative. What difference of scores $s(q, a) - s(q, b)$ minimizes the expected loss, and what is that loss?

*Solution.* By the result on the optimal score, $s^*(q, p) = \ln(\pi(p \mid q) / \nu(p)) + c(q)$, so the optimal difference is $\ln(0.8/0.5) - \ln(0.2/0.5) = \ln 4 = 1.386$. To check it directly, let $\delta$ be the difference. There are four cases for (positive, negative). When they are the same passage, probability $0.8 \times 0.5 + 0.2 \times 0.5 = 0.5$, the two scores are equal and the loss is $\ln 2$ whatever $\delta$ is. When the positive is $a$ and the negative $b$, probability 0.4, the loss is $\ln(1 + e^{-\delta})$. When the positive is $b$ and the negative $a$, probability 0.1, it is $\ln(1 + e^{\delta})$. The expected loss is $0.5 \ln 2 + 0.4 \ln(1 + e^{-\delta}) + 0.1 \ln(1 + e^{\delta})$. Setting its derivative to zero, $-0.4/(1 + e^{\delta}) + 0.1\, e^{\delta}/(1 + e^{\delta}) = 0$, gives $e^{\delta} = 4$. The script confirms the minimum numerically on a grid. At $\delta = \ln 4$ the expected loss is 0.597, against $\ln 2 = 0.693$ for equal scores, so the best possible score gets 0.096 below a uniform guess. The divergence bound says this distance cannot exceed $\mathrm{KL}(\pi \,\|\, \nu) = 0.8 \ln 1.6 + 0.2 \ln 0.4 = 0.193$, and it does not. With a single query there is no mutual information between query and passage to speak of, which is why the bound is stated here with the divergence.

**Problem 3 (the temperature floor).** An encoder with cosine scores is trained with a batch of 1,024 and in-batch negatives. What is the smallest possible loss at $\tau = 1$, and at the pinned model's $\tau = 0.05$? At $\tau = 1$, what is the largest probability the model can ever give a positive?

*Solution.* Each query has $n = 1{,}023$ negatives. The floor is $\ln(1 + n e^{-2/\tau})$. At $\tau = 1$: $e^{-2} = 0.1353$, $1 + 1023 \times 0.1353 = 139.4$, and $\ln 139.4 = 4.94$. The largest possible $P_0$ is $1/139.4$, about 0.007. A uniform guess has loss $\ln 1024 = 6.93$, so the whole range available to training is from 6.93 down to 4.94. At $\tau = 0.05$: $e^{-40}$ is about $4.2 \times 10^{-18}$, and the floor is $\ln(1 + 1023 \times e^{-40})$, about $4 \times 10^{-15}$: no restriction at all.

**Problem 4 (one gradient step).** In the batch of three, apply one step of gradient descent with learning rate 1 to query 3 alone, leaving everything else fixed. What are its new scores, and does its positive now win?

*Solution.* The batch loss is the mean of three row losses, and only row 3 depends on $\vec{q}_3$, so $\partial \mathcal{L} / \partial \vec{q}_3 = \tfrac{1}{3}(\tfrac{4}{7}, -\tfrac{1}{7})$. The step gives $\vec{q}_3' = (0, \ln 3) - (\tfrac{4}{21}, -\tfrac{1}{21}) = (-\tfrac{4}{21}, \ln 3 + \tfrac{1}{21})$. Its new scores are $\vec{q}_3' \cdot \vec{p}_1 = \ln 3 - \tfrac{3}{21}$, $\vec{q}_3' \cdot \vec{p}_2 = -\tfrac{4}{21}$ and $\vec{q}_3' \cdot \vec{p}_3 = \ln 3 + \tfrac{1}{21}$. The positive, passage 3, now scores higher than passage 1 by $\tfrac{4}{21} = 0.190$: the tie is broken in the right direction. The step lowered the score of the confusing negative by $\tfrac{3}{21}$ and raised the positive's by $\tfrac{1}{21}$, three times as much movement away from the negative as toward the positive, because the negative shares a coordinate with the positive and only the other coordinate can separate them.

## The negatives decide what contrastive training teaches

The contrastive loss asks the encoder to pick each query's passage out of a set of candidates and charges it the negative logarithm of the probability it gave the right one. What it rewards is set by the negatives at every level the page examined. The best possible score, proved here, is the logarithm of how much more likely a passage is as this query's positive than as a negative, so the noise distribution, not the number of negatives, fixes the target; in-batch negatives make that target the pointwise mutual information, score popular passages down and bring in relevant passages as negatives: 0.68% of random in-batch negatives on Cranfield, and three of six in a batch built from two queries that share abstracts. The gradient weighs each negative by the probability the model gave it, so with one random negative more than half the Cranfield pairs gave the pinned model almost nothing to learn, and in twenty training steps fifteen negatives beat one in all 30 seeds. Cosine scores need a temperature, and the temperature decides how many of the negatives share the push: on raw cosines all of them share it almost equally, and the same twenty steps left the network worse than it began in 29 of 30 seeds, for a reason these runs do not test. The mutual-information reading of the loss holds only when the negatives are drawn from the distribution of positives, and the general bounds and the consistency of the ranking objective are cited, not proved, here. The measurements are of one small network on one collection of 1,400 abstracts.

The pages that take the subject further each start from one of these results. [[dense-passage-retrieval|Dense Passage Retrieval]] sets out the retriever that Karpukhin and colleagues trained with this loss and tests the pinned model against BM25 and BM25F. [[hard-negatives-and-distillation|Hard Negatives and Distillation]] shows that the gradient is bounded by the loss, so negatives the encoder already separates teach nothing, and replaces missing labels with a cross-encoder's scores. [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] bounds what one vector per passage can hold, however it is trained, and [[evaluating-embedding-models|Evaluating Embedding Models]] measures trained encoders as first-stage retrievers.

## References

- Chen, T., Kornblith, S., Norouzi, M., and Hinton, G. (2020). A simple framework for contrastive learning of visual representations. In *Proceedings of the 37th International Conference on Machine Learning (ICML 2020)*, PMLR 119, 1597–1607. Section, table and figure numbers follow arXiv:2002.05709, version 3.
- Gao, T., Yao, X., and Chen, D. (2021). SimCSE: Simple contrastive learning of sentence embeddings. In *Proceedings of EMNLP 2021*, 6894–6910. Appendix and table numbers follow arXiv:2104.08821, version 4.
- Gutmann, M., and Hyvärinen, A. (2010). Noise-contrastive estimation: A new estimation principle for unnormalized statistical models. In *Proceedings of the 13th International Conference on Artificial Intelligence and Statistics (AISTATS 2010)*, PMLR 9, 297–304.
- Henderson, M., Al-Rfou, R., Strope, B., Sung, Y.-H., Lukács, L., Guo, R., Kumar, S., Miklos, B., and Kurzweil, R. (2017). Efficient natural language response suggestion for Smart Reply. arXiv:1705.00652.
- Huang, P.-S., He, X., Gao, J., Deng, L., Acero, A., and Heck, L. (2013). Learning deep structured semantic models for web search using clickthrough data. In *Proceedings of the 22nd ACM International Conference on Information and Knowledge Management (CIKM 2013)*, 2333–2338. The authors' full version.
- Karpukhin, V., Oğuz, B., Min, S., Lewis, P., Wu, L., Edunov, S., Chen, D., and Yih, W. (2020). Dense passage retrieval for open-domain question answering. In *Proceedings of EMNLP 2020*, 6769–6781. arXiv:2004.04906; section and table numbers follow version 3.
- Ma, Z., and Collins, M. (2018). Noise contrastive estimation and negative sampling for conditional models: Consistency and statistical efficiency. In *Proceedings of EMNLP 2018*, 3698–3707. Theorem and figure numbers follow arXiv:1809.01812, version 1.
- Poole, B., Ozair, S., van den Oord, A., Alemi, A. A., and Tucker, G. (2019). On variational bounds of mutual information. In *Proceedings of the 36th International Conference on Machine Learning (ICML 2019)*, PMLR 97, 5171–5180. Section and equation numbers follow arXiv:1905.06922, version 1.
- sentence-transformers (n.d.). *sentence-transformers/all-MiniLM-L6-v2*. Model card and `train_script.py` at revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 (accessed 21 December 2026).
- Sohn, K. (2016). Improved deep metric learning with multi-class N-pair loss objective. In *Advances in Neural Information Processing Systems 29 (NIPS 2016)*, 1857–1865.
- van den Oord, A., Li, Y., and Vinyals, O. (2018). Representation learning with contrastive predictive coding. arXiv:1807.03748; section and equation numbers follow version 2.
