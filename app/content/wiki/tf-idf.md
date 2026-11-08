---
title: TF-IDF Weighting
summary: The standard way to weight terms in the vector space model. Term frequency and the bag-of-words view, document frequency and inverse document frequency, their product as a term weight, a worked example on Reuters statistics, and the theoretical arguments for IDF.
tags: information retrieval, vector space model, TF-IDF, term weighting
topic: vector-space-model
---

For the query `best car insurance`, the words do not matter equally. *Car* and *insurance* say what the user wants, while *best* appears in so many documents, on every subject, that it does less to distinguish one from another. Within a single document, a word that appears ten times is probably more central than one that appears once. A ranking function needs to capture both observations: how important a term is within a document, and how informative the term is across the collection. **TF-IDF** weighting combines them, and its two components, term frequency and inverse document frequency, underlie most of the ranking functions in this course.

This article defines both components and their product, following Manning, Raghavan, and Schütze (2008, §6.2). The [[cosine-similarity|next article]] uses the resulting weights as the coordinates of document vectors, and [[tf-idf-variants|variants of TF-IDF]] refines how each component is computed.

## Term frequency

The **term frequency** $\mathit{tf}_{t,d}$ is the number of times term $t$ occurs in document $d$. Representing a document by the term frequencies of its terms, and nothing else, is the **bag-of-words** model. Word order is discarded, so *Mary is quicker than John* and *John is quicker than Mary* have identical representations. That loss seems severe, but for judging what a document is about, which words occur and how often turns out to carry most of the information. Phrases and word order are handled separately, with [[phrase-queries|positional indexes]].

A first ranking function simply adds up the term frequencies of the query terms:

$$\text{score}(q, d) = \sum_{t \in q} \mathit{tf}_{t,d}.$$

This **overlap score** has a flaw. All terms count equally, so a match on a word that appears in nearly every document counts as much as a match on a word that appears in very few, although the rare word says far more about whether the document is on topic.

## Inverse document frequency

A term is informative when it is rare: it appears in few documents, so its presence distinguishes those documents from the rest. The **document frequency** $\mathit{df}_t$ is the number of documents containing $t$. For a collection of $N$ documents, the **inverse document frequency** is

$$\mathit{idf}_t = \log_{10} \frac{N}{\mathit{df}_t}.$$

A term in every document has $\mathit{idf} = \log 1 = 0$. A term in one document in a million has $\mathit{idf} = 6$. The logarithm compresses the range, so a term a thousand times rarer gets a weight 3 higher, not a thousand times higher. The base of the logarithm does not affect rankings, since changing it multiplies every weight by the same constant.

Document frequency is used rather than collection frequency, the total number of occurrences, because it measures how widely a term is spread across documents, which is what discrimination depends on. As described in [[term-statistics|term statistics]], *try* and *insurance* have nearly equal collection frequencies in Reuters, but *insurance* is concentrated in far fewer documents. It is the better discriminator, and only document frequency shows it.

Manning, Raghavan, and Schütze (2008, §6.2.1) give document frequencies from the Reuters RCV1 collection, which has $N = 806{,}791$ documents:

| Term | $\mathit{df}_t$ | $\mathit{idf}_t$ |
|---|---|---|
| auto | 6,723 | 2.08 |
| car | 18,165 | 1.65 |
| insurance | 19,241 | 1.62 |
| best | 25,235 | 1.50 |

The differences are modest because all four terms are moderately common. (The textbook's tables draw on different versions of the Reuters data, which is why *insurance* has a different document frequency here than in the comparison described in [[term-statistics|term statistics]].) For a term such as *the*, present in nearly every document, the weight would be close to zero, and for a rare technical term it would be several times larger.

The idea originated with Karen Spärck Jones (1972), who showed experimentally that weighting terms by a decreasing function of how many documents they occur in improved retrieval. She presented this as a statistical interpretation of **term specificity**: a term's specificity is judged by how many documents it is used in, not by its meaning.

## Combining them

The **TF-IDF weight** of term $t$ in document $d$ is the product

$$\text{tf-idf}_{t,d} = \mathit{tf}_{t,d} \times \mathit{idf}_t.$$

It is highest when a term occurs many times in a few documents, lower when it occurs fewer times or in more documents, and lowest, zero, when it occurs in every document. Replacing raw term frequency in the overlap score gives

$$\text{score}(q, d) = \sum_{t \in q} \text{tf-idf}_{t,d}.$$

### A worked example

Consider three documents with these term frequencies, from Exercise 6.10 of Manning, Raghavan, and Schütze (2008), weighted with the Reuters IDF values above:

| | car | auto | insurance | best |
|---|---|---|---|---|
| Doc 1 term frequency | 27 | 3 | 0 | 14 |
| Doc 2 term frequency | 4 | 33 | 33 | 0 |
| Doc 3 term frequency | 24 | 0 | 29 | 17 |
| Doc 1 TF-IDF | 44.55 | 6.24 | 0 | 21.00 |
| Doc 2 TF-IDF | 6.60 | 68.64 | 53.46 | 0 |
| Doc 3 TF-IDF | 39.60 | 0 | 46.98 | 25.50 |

For the query `car insurance`, the scores are Doc 1: 44.55, Doc 2: 60.06, and Doc 3: 86.58. Doc 3 ranks first, as it should: it uses both terms heavily. But Doc 1 scores 44.55 without containing *insurance* at all, purely because *car* appears 27 times. Raw term frequency lets one heavily repeated term carry a document a long way. That weakness motivates the [[tf-idf-variants|sublinear scaling]] of term frequency. Longer documents also tend to have larger term frequencies, which motivates the [[cosine-similarity|length normalization]] of the next article.

### IDF and single-term queries

IDF affects ranking only when a query has more than one term. For a query of one term, every document's score is multiplied by the same IDF value, so the order is unchanged. IDF matters when it decides how much each query term contributes relative to the others. In `best car insurance`, it ensures that a match on *insurance* counts for more than a match on *best*.

## Why IDF works

IDF was introduced as an empirical observation, and several later arguments have tried to explain why it works. Robertson (2004) reviews them:

- **Information theory.** If a term occurs in a fraction $\mathit{df}_t / N$ of documents, then $\log(N/\mathit{df}_t)$ is the information, in the sense of Shannon, gained on learning that a document contains it. Rare terms are surprising and therefore informative. Robertson finds justifications along these lines problematic, and regards the probabilistic argument as the sounder one.
- **Probability of relevance.** The [[binary-independence-model|Binary Independence Model]] derives a term weight from the probabilities that a term appears in relevant and nonrelevant documents. When nothing is known about which documents are relevant, the weight reduces to approximately $\log(N/\mathit{df}_t)$. IDF is what the probabilistic model prescribes in the absence of relevance information.
- **Discrimination.** A term that occurs in nearly every document divides the collection into one large group and a few exceptions, which does little to separate relevant from nonrelevant documents. A term in few documents divides it sharply.

These arguments, the probabilistic one above all, suggest why TF-IDF works: it approximates quantities that more principled models derive, which is one reason it has lasted. Its components survive, in refined forms, in [[okapi-bm25|BM25]] and in many features used by learned rankers.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 6.2 and 6.4. Cambridge University Press.
- Robertson, S. (2004). Understanding inverse document frequency: On theoretical arguments for IDF. *Journal of Documentation*, 60(5), 503–520.
- Spärck Jones, K. (1972). A statistical interpretation of term specificity and its application in retrieval. *Journal of Documentation*, 28(1), 11–21.
