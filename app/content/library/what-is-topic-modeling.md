---
title: What Is Topic Modeling
summary: What a topic model is and what it is for. Synonymy and polysemy, the two failures of word matching behind it; topics as probability distributions over words and documents as mixtures of topics, worked on six toy documents with a sea topic and a travel topic, and a second fit that groups the words differently; how LSI, pLSA, LDA and NMF differ in what they factor and how they fit it; mixed membership against hard and soft clusters, and found topics against given categories; preparing text; uses in exploration, retrieval, classification and recommendation; four worked problems, including the query boat under both fits.
tags: information retrieval, topic modeling, unsupervised learning
parent: topic-modeling
---

A topic model describes a collection by a few topics, each a probability distribution over words, and each document as a mixture of topics, so a document's word distribution is its topics averaged with its own weights. The best of 20 pLSA fits to six toy documents has a sea topic (*ship* 0.4, *boat* 0.2, *ocean* 0.4) and a travel topic (*voyage* 0.6, *trip* 0.4). It gives $d_3$, which says only *ship*, probability 0.2 for *boat*, and makes $d_1$ two-thirds sea; under either topic alone, $d_1$'s words have probability 0. Unlike k-means clusters, membership is mixed; unlike classes, topics are found, not given. Limits: topics are patterns of co-occurrence, not meanings; the model cannot tell $d_3$ from $d_2$, which says *boat*; six of 20 starts reached this fit.

Six short documents use five words between them. The first, $d_1$, says *ship ocean voyage*; the others, $d_2$ to $d_6$, say *boat ocean*, *ship*, *voyage trip*, *voyage* and *trip*. Manning, Raghavan and Schütze (2008, §18.4, Example 18.4) give this collection as a term-document matrix. Two of the documents, $d_2$ (*boat ocean*) and $d_3$ (*ship*), are about the sea, yet they share no word, so a search for *boat* finds $d_2$ and misses $d_3$. The evidence that they belong together lies elsewhere in the collection. *Ship* and *boat* never occur in the same document, but *ocean* occurs with *ship* in $d_1$ and with *boat* in $d_2$, and indirect evidence of this kind is what a topic model is built to use.

A **topic model** turns it into a description of the whole collection. It finds a few groups of words that tend to occur in the same documents, the **topics**, and describes each document by how much of each group it contains. On a real collection the groups are often recognizable: of the twenty topics that [[latent-dirichlet-allocation|Latent Dirichlet Allocation]] finds in Reuters news stories, one is led by *bank*, *rate*, *banks*, *market* and *money*, and another by *offer*, *share*, *shares*, *merger* and *board*. A document described by its topics can be reached through words it never uses, which is what retrieval needs against mismatched vocabulary. A collection too large to read can be summarized by its topics, which Blei (2012, p. 78) presents as what the method makes possible: to "organize and summarize electronic archives at a scale that would be impossible by human annotation".

This page assumes [[vector-space-model|The Vector Space Model]] and [[vector-space-model-limits|Strengths and Limits of the Vector Space Model]], which traces word matching's failures to the model's one axis per term, and it draws on [[k-means|The k-means Algorithm]] and [[model-based-clustering|Model-Based Clustering and the EM Algorithm]] for hard and soft clusters. It is the home of the six documents, of the picture of topics as distributions and documents as mixtures that the pages on individual topic models share, and of preparing text for them. It follows Manning, Raghavan and Schütze (2008, §18.4), Blei (2012), Hofmann (1999, §3) and Blei, Ng and Jordan (2003, §1 and §4). The numbers on the six documents come from `plsa_toy.py`, `plsa_trace.py` and `iir_lsi.py`, and the Reuters word lists, stop list and topic masses from `reuters_lda.py` and its output `reuters_lda20_topics.json`, all in `tools/experiments/topics/` in the site repository; the figure comes from `tools/figures/what-is-topic-modeling.py`.

## Synonymy and polysemy: two failures of word matching

Word matching fails in two opposite ways, and Deerwester, Dumais, Furnas, Landauer and Harshman (1990, §2) named both as the problems latent semantic indexing, the first of the topic models in this collection, was designed to overcome. Manning, Raghavan and Schütze (2008, §18.4) motivate it with the same pair.

**Synonymy.** Different words can refer to the same thing, so a query for *car* misses a document that says only *automobile*, Manning, Raghavan and Schütze's example. Deerwester and colleagues use the word "in a very general sense", for the many ways of referring to the same object, and say that synonyms tend to lower recall. Furnas, Landauer, Gomez and Dumais (1987, abstract, p. 964, and Table I, p. 966) found the variation "surprisingly large": asked to name objects in five application-related domains, "in every case two people favored the same term with probability <0.20".

**Polysemy.** One word can carry several meanings, so a query matches documents that share the word and nothing else. Deerwester and colleagues give *chip*, and Manning, Raghavan and Schütze give *charge*, which can occur beside *steed* or beside *electron*. Deerwester and colleagues call polysemy "one factor underlying poor 'precision'".

[[vector-space-model-limits|Strengths and Limits of the Vector Space Model]] traces both failures to one assumption: each term is its own axis, at right angles to every other, so the model sees no relation between *car* and *auto* and puts both senses of *jaguar* on one axis. A topic model replaces the word axes with topics learned from co-occurrence. Words that occur in the same company tend to fall into the same topic, so a document that uses either can match a query that uses the other. A word with two senses can belong to two topics, and the other words of a document decide which one produced it. Hofmann (1999, §3.4, pp. 291–292) illustrates this on 1,568 abstracts about clustering, modeled with 128 topics: the two topics most likely to produce *segment* are one about images and one about speech, and in each of two sample abstracts the topic chosen for *segment* is the one that fits the abstract's meaning.

Neither remedy reads meaning. Deerwester and colleagues say plainly that by the "semantic structure" their method finds they "mean here only the correlation structure in the way in which individual words appear in documents" (note 1). What a topic model learns about words is which of them occur together, and the rest of this page follows what that buys and what it costs.

## Topics as distributions, documents as mixtures

A **topic** is a probability distribution over a fixed vocabulary, in Blei's (2012, p. 78) definition, and a document is a mixture of topics: its words are imagined as drawn from several topics in proportions particular to that document. Blei's example is a *Science* article on how many genes an organism needs to survive, which draws on words about genetics, about evolutionary biology and about data analysis. Fitting a topic model works backward from the words to the topics and the mixtures that would plausibly have produced them. The topics are **latent**: never observed, and inferred from the way words co-occur across many documents.

### The six documents

The six documents, from Manning, Raghavan and Schütze (2008, §18.4, Example 18.4), use five words:

| Document | Words |
|---|---|
| $d_1$ | *ship ocean voyage* |
| $d_2$ | *boat ocean* |
| $d_3$ | *ship* |
| $d_4$ | *voyage trip* |
| $d_5$ | *voyage* |
| $d_6$ | *trip* |

The best fit of [[probabilistic-latent-semantic-analysis|Probabilistic Latent Semantic Analysis]] with two topics to the six documents, found by EM from 20 random starts (`plsa_toy.py`), has these topics:

| Topic | *ship* | *boat* | *ocean* | *voyage* | *trip* |
|---|---|---|---|---|---|
| sea | 0.4 | 0.2 | 0.4 | 0 | 0 |
| travel | 0 | 0 | 0 | 0.6 | 0.4 |

Its mixtures make $d_2$ and $d_3$ entirely sea, $d_4$ to $d_6$ entirely travel, and $d_1$ two-thirds sea and one-third travel. The fit's log-likelihood is −10.55; [[probabilistic-latent-semantic-analysis|Probabilistic Latent Semantic Analysis]] derives the algorithm and checks the fit by hand.

The mixture picture says that a document's word distribution is its topics' distributions averaged with the document's own weights. With $P(w \mid z)$ the probability of word $w$ in topic $z$ and $P(z \mid d)$ the weight of topic $z$ in document $d$,

$$P(w \mid d) = \sum_z P(w \mid z)\, P(z \mid d).$$

In words: to draw a word for $d$, pick a topic with the document's weights, then a word from that topic. For $d_1$, rounded to three decimals,

$$P(\text{ship} \mid d_1) = \tfrac{2}{3} \times 0.4 + \tfrac{1}{3} \times 0 = 0.267, \qquad P(\text{voyage} \mid d_1) = \tfrac{2}{3} \times 0 + \tfrac{1}{3} \times 0.6 = 0.2.$$

Doing this for every word and document is a matrix product: a words-by-documents table of probabilities equals a words-by-topics table times a topics-by-documents table.

{{figure: factorization.svg | The six-document example as a matrix product. Left, each document's observed word frequencies. Next, the fitted model's word probabilities, which equal the topics (a 5-by-2 table) times the mixtures (a 2-by-6 table). Notice that two topics cannot reproduce every document exactly: d2 contains "boat" and "ocean" but its fitted distribution spreads over all three sea words, and d1's fitted distribution gives "boat" probability although d1 does not contain it.}}

**Example (a word the document does not contain).** $d_1$ does not contain *boat*, yet the model gives *boat* probability $\tfrac{2}{3} \times 0.2 + \tfrac{1}{3} \times 0 = 0.133$ in $d_1$, through the sea topic. The same holds for $d_3$, which contains only *ship*: entirely sea, it gets the sea topic's 0.2 for *boat*. That is how a topic model meets synonymy on this collection. A query for *boat* can reach $d_3$ through the sea topic, though the word never appears in it, and the only link between the two words in the data is *ocean*, which shares a document with each.

The model is not a copy of the data. $d_2$ says *boat* and *ocean* once each, and the model gives it the sea topic's distribution, with 0.4 of its probability on *ship*. Two topics cannot give six documents six distributions of their own, so documents with the same mixture get the same distribution.

### A second fit that groups *ship* with travel

The six documents do not settle the topics by themselves. EM climbs the likelihood from a starting point and stops where its steps cannot improve, and from 20 random starts it stopped at four different log-likelihoods. Only six of them reached the sea and travel topics of the best fit (`plsa_trace.py`, which asserts the counts and the solutions).

**Example (the second-best fit).** Two of the 20 starts stopped at log-likelihood −11.37, with one topic of *ship* $\tfrac{2}{7}$, *voyage* $\tfrac{3}{7}$ and *trip* $\tfrac{2}{7}$ and another of *boat* $\tfrac{1}{3}$ and *ocean* $\tfrac{2}{3}$. Here *ship* is a travel word, $d_3$ is entirely travel, and $d_1$ is two-thirds travel. The pairs of words in the data allow both groupings: *ship* shares exactly one document with *ocean* and one with *voyage*, both times in $d_1$. The likelihood prefers the sea grouping, −10.55 against −11.37, but a single run of EM can end at either. Worked problem 4 shows what the second fit does to the query *boat*.

### Probabilities for every word

In the best pLSA fit to the six documents, the travel topic gives *boat* exactly 0, and [[probabilistic-latent-semantic-analysis|Probabilistic Latent Semantic Analysis]] shows that EM keeps a parameter at 0 once it gets there. Blei, Ng and Jordan (2003, §5.4, p. 1006) note that maximum likelihood estimates assign zero probability to words unseen in training, and so zero probability to any new document containing one; their smoothed LDA places a Dirichlet prior on the topics, which keeps every word's probability positive in every topic. In practice a topic is still read by its few most probable words, which need not carry most of its probability: in 18 of the twenty Reuters topics of [[latent-dirichlet-allocation|Latent Dirichlet Allocation]], the ten most probable words carry less than half.

[[latent-semantic-indexing|Latent Semantic Indexing]] reaches a related representation by linear algebra instead of probability. Its dimensions are not distributions: in Manning, Raghavan and Schütze's (2008, §18.4, Example 18.4) decomposition of the six documents, documents have negative coordinates, and the rank-2 approximation of the matrix gives $d_2$ −0.39 of *trip* (`iir_lsi.py`). Hofmann (1999, §3.3, p. 291) gives this as a reason for a probabilistic model: LSA's approximation "may even contain negative entries" and its directions have "no obvious interpretation", while pLSA's are word distributions.

## Four models that factor the term-document matrix

Each of the four models in the table below approximates the term-document matrix by a product of small factors that pass through a few dimensions: terms are related to the dimensions, and the dimensions to documents. They differ in what the factors may contain, in what the fit optimizes, and in what happens to a document that arrives later:

| Model | Factors | Entries | Fitted by | A new document |
|---|---|---|---|---|
| [[latent-semantic-indexing|LSI]] (1990) | term patterns × weights × document patterns | any sign | least squares (SVD) | folded in by a projection |
| [[probabilistic-latent-semantic-analysis|pLSA]] (1999) | $P(w \mid z)$ × $P(z \mid d)$ | probabilities | maximum likelihood (EM) | folded in by tempered EM with the topics fixed |
| [[latent-dirichlet-allocation|LDA]] (2003) | $\phi$ × $\theta$, with Dirichlet priors | probabilities | Bayesian inference (sampling or [[variational-inference-for-lda|variational]]) | has a probability under the model |
| NMF (1999; [[topic-models-beyond-lda|beyond LDA]]) | nonnegative × nonnegative | nonnegative weights | least squares or KL divergence | fitted with the topics fixed |

The dates are those of Deerwester and colleagues (1990), Hofmann (1999), Blei, Ng and Jordan (2003) and, for NMF, Lee and Seung (1999), as [[topic-models-beyond-lda|Topic Models Beyond LDA]] cites them; NMF is contemporary with pLSA, not a step after LDA. The fold-in entries follow Manning, Raghavan and Schütze (2008, §18.4, eq. 18.21) for LSI and Hofmann (1999, §4.2, p. 295) for pLSA; for NMF, scikit-learn 1.5.2's `NMF.transform` fits a new document's weights with the topic matrix held fixed (source checked 21 December 2026).

Read from the top, the first three rows follow their authors' own stated reasons for each step. Hofmann (1999, abstract and §3.3) presents pLSA as LSA recast on "a solid foundation in statistics": it maximizes the likelihood of the word counts, which amounts to minimizing a cross-entropy, instead of minimizing squared error, so every factor is a probability. Blei, Ng and Jordan (2003, §1, p. 994, and §4.3, p. 1001) then name two problems of pLSA, both from its having one free mixture per training document and no model of where mixtures come from: the number of parameters "grows linearly" with the number of training documents, which they report leads to overfitting, and "there is no natural way" to assign probability to a document outside the training set. In their account LDA answers both by drawing every document's mixture from one Dirichlet distribution. Manning, Raghavan and Schütze (2008, §18.5) tell the same sequence, calling LDA "a more satisfactory formal basis" than Hofmann's "initial probabilistic extension". Nonnegative matrix factorization keeps the nonnegativity of pLSA without its probabilities, and [[topic-models-beyond-lda|Topic Models Beyond LDA]] shows that with the KL divergence it reproduces pLSA's best fit on the six documents.

## Mixed membership against hard and soft clusters

A topic model, like [[text-clustering|text clustering]], is unsupervised: no categories or labeled examples are given, and people interpret what it finds. The difference lies in what a document may be. [[k-means|K-means]] assigns each document to exactly one cluster. A topic model lets each document draw its words from several topics at once, a **mixed-membership** model.

**Example (a document no hard cluster fits).** Suppose each of the six documents had to come from one topic, sea or travel. $d_1$ (*ship ocean voyage*) cannot: the sea topic gives *voyage* probability 0 and the travel topic gives *ship* and *ocean* probability 0, so under either topic alone $d_1$'s words have probability 0. As a mixture, two-thirds sea and one-third travel, its words have probability 0.0142 (Worked problem 3). Each word still comes from one topic, which is how Hofmann (1999, §3.5, p. 293) describes the aspect model: a topic can "explain some fraction of the words occurring in a document" and give the others zero probability, "because these other words can be taken care of by other factors".

**Example (topic weights are not uncertainty about one cluster).** "Soft clustering" has two senses. In the broad sense of Manning, Raghavan and Schütze (2008, chapter 16 introduction), any assignment in which "a document has fractional membership in several clusters" is a soft clustering, and they count two topic models among them: LSI, which "can be viewed as soft clustering" with each dimension read as a cluster and a document's value on it as its fractional membership (§18.4), and the "latent analysis" of pLSA and LDA (§16.6, pointing to §18.5). In that sense a topic model is a soft clustering. The misreading is narrower: to take a topic model's weights the way a model-based clustering's are taken, as uncertainty about which one cluster produced the document, as in [[model-based-clustering|Model-Based Clustering and the EM Algorithm]]. The formulas look the same, and Hofmann (1999, §3.5, pp. 292–293) notes that a probabilistic clustering model's word distribution for a document is algebraically the same sum over classes. The difference is what the weights mean. In a clustering model a document was produced by one cluster, and the weights express uncertainty about which; Hofmann notes that by Bayes' rule they concentrate on a single cluster as the document grows longer. In a topic model the weights are proportions of one document's words, and a long document keeps them. On the six documents the difference is absolute: a clustering model with the sea and travel distributions as its two clusters cannot produce $d_1$ at all, whatever probabilities it puts on them. Blei, Ng and Jordan (2003, §4.2, p. 1000) make the same contrast with the mixture of unigrams, which assumes "each document exhibits exactly one topic", an assumption they find "often too limiting to effectively model a large collection of documents".

Mixed membership also bears on polysemy. One word can have probability in several topics, and in each document the mixture weights decide which topic most likely produced it.

## Found topics against given categories

The topics also differ from the classes of [[text-classification-problem|The Text Classification Problem]], which are fixed in advance and learned from labeled examples. The Reuters categories were defined by people for a purpose. A topic model finds whatever patterns of co-occurrence are strongest in the collection, and those can cut across the categories people would choose. In the twenty Reuters topics of [[latent-dirichlet-allocation|Latent Dirichlet Allocation]], the single category of earnings reports appears as four topics: results tables, dividend announcements, stock splits and the prose of quarterly reports. [[text-clustering|Text Clustering]] finds the same kind of split with k-means: of ten runs on six categories of Reuters stories, the one with the lowest residual sum of squares put most earnings reports into four nearly pure clusters, each with its own wording. That a hard clustering and a mixed-membership model both divide the category by kind of announcement and its wording is this site's observation from the two experiments; neither method was told that earnings reports are one category.

That the topics resemble subjects at all is, in Blei's account, a consequence of how language is used, not a property the model guarantees. Blei (2012, p. 79, note c) calls the name "topic models" "retrospective": the topics "are interpretable for almost any collection that is analyzed", and that they look like topics "has to do with the statistical structure of observed language and how it interacts with the specific probabilistic assumptions of LDA". Not every topic does: one of the twenty Reuters topics has no coherent subject, and [[evaluating-topic-models|Evaluating Topic Models]] shows how a coherence score flags it.

## Preparing text for a topic model

The probabilistic models read each document as word counts, ignoring order. Blei, Ng and Jordan (2003, §1, p. 994) state this **bag-of-words** assumption as exchangeability: the probability of a document is unchanged when its words are permuted. Blei (2012, p. 82) calls it "unrealistic" but reasonable when the goal is the broad thematic structure of a collection, and not appropriate for goals such as generating language; extensions of LDA model word order. Preparation follows the [[text-processing-and-indexing|Text Processing and Indexing]] pipeline, with these differences in emphasis.

**Very frequent words.** The commonest words make up a large share of any collection's tokens, and [[stop-words|Stop Words]] measures the share on Reuters. The original LDA experiments removed a standard list of stop words (Blei, Ng and Jordan, 2003, §6, p. 1007; §7.1, p. 1011, a list of 50). The Reuters fit on [[latent-dirichlet-allocation|Latent Dirichlet Allocation]] removed scikit-learn's English stop list and a few words particular to Reuters, among them *said*, *mln*, *dlrs* and *pct* (`reuters_lda.py`). Whether a long, collection-specific list helps is less clear. Schofield, Magnusson and Mimno (2017, §4 and §5, pp. 433–436) trained LDA on two collections, New York Times articles and State of the Union addresses, with stop words kept, removed before training, and removed afterward from the fitted model. Removing them after training was "generally just as effective" as removing them before, and they conclude that beyond the most frequent words a corpus-specific stop list "provides relatively little utility to training a model".

**Very rare words.** A word that occurs in only one document links no two documents, so it gives no evidence of a pattern across the collection. Blei, Ng and Jordan (2003, §7.1, p. 1011) removed words that occurred only once from their AP data, and the site's Reuters fit kept only words in at least 5 stories and at most half of them (`reuters_lda.py`).

**Stemming.** Stemming merges word forms before the model sees them. Schofield and Mimno (2016, abstract, p. 287; setup, p. 290; §7, p. 298), training LDA on four corpora (arXiv articles, New York Times articles, IMDb biographies and Yelp reviews) with nine or more models per setting, found that stemmers produced "no meaningful improvement in likelihood and coherence" and could make topics less stable across runs. In most cases the model already grouped common words with the same root. Light treatments, such as removing a plural *s*, seemed to fare better than strong stemmers.

**Weighting.** LSI factors whatever matrix it is given. Deerwester and colleagues' example used raw frequencies (§4.1), and [[latent-semantic-indexing|Latent Semantic Indexing]] applies it on Cranfield to logarithmic term frequency times [[tf-idf|IDF]], normalized. pLSA and LDA define probabilities over word occurrences, so they take raw counts.

## What topic models are used for

Blei (2012, p. 79) lists the uses of the annotations a topic model gives each document as information retrieval, classification and corpus exploration, and Blei, Ng and Jordan (2003, §7) test LDA on modeling documents, classification and collaborative filtering.

- **Exploring a collection.** A topic model gives an overview of a collection too large to read: which subjects it covers, in what proportions, and, with extensions such as the dynamic topic model, how they change over time (Blei, 2012, p. 82). Blei (2012, p. 84) adds that making the structure useful "requires careful attention to information visualization and the corresponding user interfaces". He reports work in political science, bibliometrics and psychology that uses topic models to measure a variable of interest, "a difficult task for unsupervised learning that must be carefully validated", and imagines rather than reports uses in history, sociology, linguistics, legal studies and comparative literature.
- **Retrieval.** LSI was proposed as a retrieval model, matching queries and documents in its reduced space (Deerwester and colleagues, 1990, §4 and §5). Hofmann (1999, §4.2, pp. 294–295) retrieved with LSI and with pLSA by combining the latent similarity with the word-matching score. Wei and Croft (2006) used LDA in the language-modeling approach to retrieval, and Manning, Raghavan and Schütze (2008, §18.5) summarize them as finding that it "significantly" outperforms the query likelihood model but does "not perform quite as well" as the relevance model, which, they note, does additional processing for each query, unlike LDA. [[topic-models-beyond-lda|Topic Models Beyond LDA]] gives their method, a topic estimate mixed with the document's own word statistics, and their published results.
- **Features for other tasks.** A document's topic proportions are a short, dense description of it. Blei, Ng and Jordan (2003, §7.2, pp. 1012–1013) trained support vector machines on Reuters-21578 for two binary tasks, earnings against the rest and grain against the rest, using a 50-topic LDA model fitted to all the documents without their labels. The collection held 8,000 documents and 15,818 words (p. 1012). The topic features cut the number of features by 99.6 percent with "little reduction in classification performance"; "in almost all cases the performance is improved with the LDA features", and they add that the results "need further substantiation".
- **Recommendation.** LDA is not tied to text (Blei, Ng and Jordan, 2003, §2, p. 995). In §7.3 (p. 1014) they treated each user of the EachMovie data as a document and the movies the user liked as its words, and predicted a held-out movie; LDA gave the best predictive perplexity of the models they compared.

## Terms used on this page

- **Topic:** a probability distribution over a fixed vocabulary (Blei, 2012).
- **Mixture:** a document's topic proportions $P(z \mid d)$; a document's word distribution is its topics averaged with these weights.
- **Latent:** never observed; inferred from which words occur in the same documents.
- **Synonymy, polysemy:** different words for the same thing; one word with several meanings.
- **Mixed membership:** a document's words drawn from several topics at once, as opposed to a hard clustering (one cluster per document) or a model-based clustering (weights that express uncertainty about one cluster).
- **Soft clustering:** in the broad sense, any fractional membership of a document in several clusters; in the narrow sense, the posterior weights of a model-based clustering.
- **Log-likelihood:** the logarithm of the probability a fitted model gives the collection's words; EM raises it until its steps cannot.
- **Folding in:** fitting a new document's or query's representation with the topics or dimensions held fixed.
- **Smoothing:** giving every word some probability, so that unseen words and new documents are not given probability 0.
- **Bag of words, exchangeability:** reading a document as word counts, so that permuting its words leaves its probability unchanged.

## Worked problems

The problems use the six documents, the two topics of the best fit (sea: *ship* 0.4, *boat* 0.2, *ocean* 0.4; travel: *voyage* 0.6, *trip* 0.4) and its mixtures ($d_1$ two-thirds sea; $d_2$ and $d_3$ sea; $d_4$ to $d_6$ travel). The numbers of Problems 1 to 3 are asserted by `plsa_toy.py`, and the second fit used in Problem 4 by `plsa_trace.py`, both in `tools/experiments/topics/`.

**Problem 1 (the model's word distribution for every document).** Write out $P(w \mid d)$ for all six documents, and compare $d_2$'s with its observed word frequencies.

Each column is the document's mixture applied to the two topics. For $d_1$ it is $\tfrac{2}{3}(0.4, 0.2, 0.4, 0, 0) + \tfrac{1}{3}(0, 0, 0, 0.6, 0.4)$. A document that is entirely one topic takes that topic's distribution unchanged. Rounded to three decimals:

| | $d_1$ | $d_2$ | $d_3$ | $d_4$ | $d_5$ | $d_6$ |
|---|---|---|---|---|---|---|
| ship | 0.267 | 0.4 | 0.4 | 0 | 0 | 0 |
| boat | 0.133 | 0.2 | 0.2 | 0 | 0 | 0 |
| ocean | 0.267 | 0.4 | 0.4 | 0 | 0 | 0 |
| voyage | 0.200 | 0 | 0 | 0.6 | 0.6 | 0.6 |
| trip | 0.133 | 0 | 0 | 0.4 | 0.4 | 0.4 |

Every column sums to 1, as a distribution must. The table is the product of the 5-by-2 table of topics and the 2-by-6 table of mixtures, the factorization in the figure. $d_2$ (*boat ocean*) has observed frequencies $(0, 0.5, 0.5, 0, 0)$, and the model gives it $(0.4, 0.2, 0.4, 0, 0)$. The model moves 0.4 of $d_2$'s probability to *ship*, a word $d_2$ does not contain, because with two topics $d_2$ can only take the sea topic's distribution.

**Problem 2 (the query *boat*).** Rank the six documents by the probability the model gives the word *boat*, and compare with word matching.

From the *boat* row of the table, $d_2$ and $d_3$ tie at 0.2, $d_1$ follows at 0.133, and the three travel documents have 0. Word matching finds $d_2$ alone, the only document that contains *boat*. The model also reaches $d_3$ (*ship*) and $d_1$, which is the gain against synonymy. It also shows a loss. The model cannot tell $d_2$, which says *boat*, from $d_3$, which does not, since both are entirely sea and so have the same distribution. Retrieval with topic models therefore combines the topic estimate with exact matching, as Hofmann (1999, §4.2) did with pLSA, and [[topic-models-beyond-lda|Topic Models Beyond LDA]] works out Wei and Croft's (2006) combination for this same query.

**Problem 3 (what the mixture buys for $d_1$).** Compute the probability of $d_1$'s three words, *ship ocean voyage*, under its mixture, and under each of the two assignments of $d_1$ to a single topic.

Under the mixture, $P(\text{ship} \mid d_1) = P(\text{ocean} \mid d_1) = \tfrac{2}{3} \times 0.4 = \tfrac{4}{15}$ and $P(\text{voyage} \mid d_1) = \tfrac{1}{3} \times 0.6 = \tfrac{1}{5}$, so the three words have probability $\tfrac{4}{15} \times \tfrac{4}{15} \times \tfrac{1}{5} = 0.0142$ (to four decimals). If $d_1$ were entirely sea, *voyage* would have probability 0, and if it were entirely travel, *ship* and *ocean* would. Either single topic gives the document's words probability 0, so with these topics the mixture is the only description under which $d_1$ is possible at all. Within the mixture each word still has one source: the sea topic is the only one that gives *ship* and *ocean* any probability, and travel the only one for *voyage*. Two of the three words come from the sea and one from travel, the proportions of the mixture.

**Problem 4 (the query *boat* under the second fit).** Repeat Problem 2 with the second-best fit, whose topics are *ship* $\tfrac{2}{7}$, *voyage* $\tfrac{3}{7}$, *trip* $\tfrac{2}{7}$ and *boat* $\tfrac{1}{3}$, *ocean* $\tfrac{2}{3}$, and whose mixtures put $d_1$ two-thirds in the first topic, $d_2$ entirely in the second, and $d_3$ to $d_6$ entirely in the first.

Only the second topic gives *boat* any probability, so a document's probability of *boat* is $\tfrac{1}{3}$ times its weight on that topic. $d_2$ gets $\tfrac{1}{3} = 0.333$ and $d_1$ gets $\tfrac{1}{3} \times \tfrac{1}{3} = \tfrac{1}{9} = 0.111$ (to three decimals). $d_3$, now entirely in the topic of *ship*, *voyage* and *trip*, gets 0, as do the travel documents. Under this fit the query *boat* no longer reaches $d_3$: the model instead gives $d_3$ probability $\tfrac{3}{7}$ for *voyage*. Which documents a word reaches depends on which grouping the fit settled on, and the six documents support both.

## What co-occurrence buys and what it cannot tell apart

A topic model sees only how often each word occurs in each document, so what it learns about words is which of them occur together. That is enough to relate words that never meet: on the six documents the sea topic gives $d_3$, which says only *ship*, a 0.2 chance of *boat*, though the only link in the data between *ship* and *boat* is *ocean*, and a mixture describes $d_1$ where any single topic gives its words probability 0. The same source sets the limits. Documents with the same mixture get the same word distribution, so the model cannot tell $d_2$, which says *boat*, from $d_3$; where the company is ambiguous, as for *ship* in $d_1$, the fit can settle on another grouping, and the query *boat* then misses $d_3$. On Reuters the strongest patterns of co-occurrence divided the editors' category of earnings reports by kind of announcement. What a topic contains is evidence about how words are used together, which often matches what people would call a subject, and the model does not guarantee that it will.

[[latent-semantic-indexing|Latent Semantic Indexing]] finds the first such factorization with the singular value decomposition, proves the Eckart–Young theorem for it, and tests it for retrieval on Cranfield. [[probabilistic-latent-semantic-analysis|Probabilistic Latent Semantic Analysis]] makes every factor a probability and derives the EM algorithm that found the fits on this page, with its local optima. [[latent-dirichlet-allocation|Latent Dirichlet Allocation]] draws each document's mixture from a shared Dirichlet distribution, derives collapsed Gibbs sampling for it, and reports twenty topics found in Reuters, and [[variational-inference-for-lda|Variational Inference for LDA]] derives variational inference, the method behind the Reuters fit. [[evaluating-topic-models|Evaluating Topic Models]] asks how a model can be judged without a right answer, by held-out likelihood, by people and by coherence scores, and finds that they disagree on Reuters. [[topic-models-beyond-lda|Topic Models Beyond LDA]] reports where topics helped retrieval, as smoothing beside exact word matching, and follows the models that came after LDA.

## References

- Blei, D. M. (2012). Probabilistic topic models. *Communications of the ACM*, 55(4), 77–84.
- Blei, D. M., Ng, A. Y., and Jordan, M. I. (2003). Latent Dirichlet allocation. *Journal of Machine Learning Research*, 3, 993–1022.
- Deerwester, S., Dumais, S. T., Furnas, G. W., Landauer, T. K., and Harshman, R. (1990). Indexing by latent semantic analysis. *Journal of the American Society for Information Science*, 41(6), 391–407. Authors' preprint; sections as numbered there.
- Furnas, G. W., Landauer, T. K., Gomez, L. M., and Dumais, S. T. (1987). The vocabulary problem in human-system communication. *Communications of the ACM*, 30(11), 964–971.
- Hofmann, T. (1999). Probabilistic latent semantic analysis. In *Proceedings of the Fifteenth Conference on Uncertainty in Artificial Intelligence (UAI 1999)*, 289–296.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 18. Cambridge University Press.
- Schofield, A., and Mimno, D. (2016). Comparing apples to apple: The effects of stemmers on topic models. *Transactions of the Association for Computational Linguistics*, 4, 287–300.
- Schofield, A., Magnusson, M., and Mimno, D. (2017). Pulling out the stops: Rethinking stopword removal for topic models. In *Proceedings of the 15th Conference of the European Chapter of the Association for Computational Linguistics, Volume 2: Short Papers*, 432–436.
- Wei, X., and Croft, W. B. (2006). LDA-based document models for ad-hoc retrieval. In *Proceedings of SIGIR 2006*, 178–185. Cited from Manning, Raghavan and Schütze (2008, §18.5).
