---
title: The Text Classification Problem
summary: What text classification is and how it is set up. Standing queries as classifiers, hand-written rules versus supervised learning, binary, multiclass, and multilabel tasks, training and test data, and the applications that make classification one of the most widely deployed uses of retrieval methods.
tags: information retrieval, text classification, machine learning
topic: text-classification
---

An analyst wants to follow news about multicore computer chips. Running the same search every morning is tedious, so the search is saved and run automatically on each day's new articles. Matching documents are delivered, and the rest are discarded. That saved search is a **standing query**, and it divides each day's news into two classes: relevant to multicore chips, and not (Manning, Raghavan, and Schütze, 2008, ch. 13). Written as keywords, such as `multicore AND (chip OR processor)`, it will miss articles that say *multi-core* or *dual-core CPU*. It can be refined by hand, but each refinement adds a rule that someone must maintain. Could the system instead learn the distinction from examples of articles that do and do not belong?

That is **text classification**: assigning documents to categories fixed in advance. The ranking models of [[probabilistic-retrieval|probabilistic retrieval]] answered a query that someone typed once. A classifier answers the same question of every document that arrives.

Here is the route. First we state the problem and fill in each symbol with Reuters-21578, the news collection that runs through this unit. Then we survey the shapes the task takes. Next we compare three ways to classify, including a three-word rule that beats a learned classifier on the category *grain*. Finally we look at the representation and at where classification is used.

## The problem, stated formally

What exactly does a classifier learn? Manning, Raghavan, and Schütze (2008, §13.1) define the problem formally. Given:

- a **document space** $\mathbb{X}$, the set of all possible documents, each represented in some way, for instance as a bag of terms;
- a fixed set of **classes** $\mathbb{C} = \{c_1, \dots, c_J\}$, also called categories or labels;
- a **training set** $\mathbb{D}$ of labeled documents $\langle d, c \rangle$, each document paired with its correct class,

a learning method produces a **classifier** $\gamma: \mathbb{X} \to \mathbb{C}$ that maps documents to classes.

The experiments in this topic fill in each symbol concretely:

- **Documents.** Reuters-21578 news stories, each represented as the bag of its stemmed terms after [[stop-words|stop words]] are removed. A median training story has 58 tokens and 38 distinct terms.
- **Classes.** The collection's topic categories, such as *earn*, *grain*, and *ship*.
- **Training and test sets.** The 7,769 stories of the standard training split, and the 3,019 stories of the test split.
- **Learning method.** [[naive-bayes|Naive Bayes]] or one of the [[vector-space-classification|vector space classifiers]]. The classifier it produces for *grain* is a function that reads a story and answers yes or no.

A common misreading is that the goal is to label the training stories correctly. That is trivial: a lookup table of the 7,769 stories does it perfectly and knows nothing about story 7,770. The aim is to label *new* documents correctly. A classifier that memorizes its training set and fails on new documents is said to **overfit**. Whether it generalizes is measured on a **test set** of labeled documents kept apart from training. [[classification-evaluation|Evaluating classifiers]] measures how much training data flatters a classifier.

## Variants

Which shape does the Reuters task take? The task comes in several:

- **Binary** classification assigns each document to one of two classes: spam or not, relevant to the standing query or not.
- **Multiclass** (one-of) classification assigns each document to exactly one of several classes, such as the language of a document, or the star rating of a review.
- **Multilabel** (any-of) classification assigns each document to any number of classes, including none. A news story about a wheat export deal can be about *grain*, *wheat*, and *trade* at once. Multilabel problems are usually decomposed into one binary classifier per class, each deciding independently whether its class applies.
- **Hierarchical** classification assigns documents to classes arranged in a taxonomy, such as the subject headings of a library or a product catalog, where the structure can be used to share evidence between related classes.

The classes in the standard ModApte split of the Reuters-21578 collection, used for the experiments in this topic, are multilabel. A story can belong to several of 90 topic categories, so classifiers for it are built one class at a time. Of the 10,788 stories in the split, 9,160 carry exactly one category, 1,173 carry two, and the rest between three and fifteen. The experiments use the ten largest categories, whose sizes differ by a factor of sixteen:

{{figure: reuters-categories.svg | The ten largest Reuters-21578 categories, with the number of training stories (upper bars) and test stories (lower bars) labeled with each. Earn alone has 2,877 training stories; corn has 181. A classifier for a small category sees few positive examples and is judged on few test stories.}}

The labels also overlap. Of the 283 stories labeled *wheat*, 280 are also labeled *grain*, and of the 237 labeled *corn*, 235 are. Of the 582 *grain* stories, 146 are about neither wheat nor corn.

**Check your understanding.** Nearly every *wheat* story is a *grain* story. Should a classifier for *wheat* then find its job easier or harder than one for *grain*?

Harder. A *wheat* classifier must learn not "is this about grain?" but the narrower "is this about wheat in particular?". Its positive examples share grain vocabulary with negative ones, such as grain stories about rice. In [[naive-bayes|Naive Bayes classification]], F1 is 0.583 on *wheat* and 0.495 on *corn*, against 0.710 on *grain*.

## Three ways to classify

How should the function $\gamma$ be built? There are three broad answers.

**Manual classification.** People read documents and assign classes. Editors classified documents this way in library catalogs, in the Yahoo! web directory, and in the legal and medical indexes described in [[search-in-professional-domains|search in professional domains]]. Manual classification is accurate when done by experts, but it is slow and expensive, and it cannot keep up with large or fast-moving collections.

**Hand-written rules.** An expert writes rules, often Boolean expressions over terms, that assign classes. Well-crafted rules can be very accurate, and for narrow, stable categories they remain in use. But they are expensive to write and maintain. Each rule needs someone who understands both the domain and the rule language, and rules must be revised as vocabulary changes.

**Supervised learning.** People label a training set, and an algorithm learns the classifier. Labeling requires domain knowledge but no technical skill. The effort shifts from writing rules to labeling examples, which is cheaper and can be repeated whenever the categories or vocabulary change. Learned classifiers are now the standard approach. Sebastiani (2002) described how they became dominant in research from the early 1990s. They reached effectiveness comparable to that of human experts with far less expert labor.

### A rule against a learner

Is learning always the better choice? Hand-written rules should not be underestimated. For the Reuters category *grain*, consider the rule "assign *grain* if the story contains *grain*, *wheat*, or *corn*", applied to stemmed terms. It was chosen without looking at the test stories. It scores as follows (computed by `tools/experiments/reuters/reuters_more.py`):

| | Precision | Recall | F1 |
|---|---|---|---|
| Rule, on the 7,769 training stories | 0.837 | 0.891 | 0.864 |
| Rule, on the 3,019 test stories | 0.895 | 0.799 | 0.844 |
| Naive Bayes, all 18,135 terms, on the test stories | 0.566 | 0.953 | 0.710 |

Three words beat a classifier trained on the whole vocabulary. The rule is precise because these words rarely occur outside grain stories.

**Check your understanding.** The rule misses 30 of the 149 grain stories in the test set. Before reading on, what might those stories say instead?

Most of them name a particular grain instead: rice (14 of them), maize (9), or barley (5). A learned classifier can pick up such words from its training stories, which helps explain its recall of 0.953.

The learned classifier finds almost every grain story but also assigns many others. That is a bias in where its decision threshold sits. [[classification-evaluation|Evaluating classifiers]] shows that moving the threshold, chosen on held-out training data, raises its F1 to 0.807.

The comparison is fair to the rule only for a category that a few words define. No short list of words defines *acq* (acquisitions) or *money-fx*, so equally good rules for them are likely to be much harder to write. Writing them for all 90 categories, and maintaining them as the news changes, is the cost that learning avoids.

In practice the approaches are often combined. Rules handle cases that must never be wrong, learned classifiers handle the rest, and people review uncertain cases. Their labels then become new training data.

## The bag-of-words representation

Most text classifiers in this course represent a document the way the [[vector-space-model|vector space model]] does: as a bag of terms, possibly weighted. Every distinct term becomes a **feature**. A collection may have tens of thousands of features, most absent from any given document. The Reuters training stories have 18,135 distinct terms, and the median story uses 38 of them. That high dimensionality has two consequences:

- Classifiers must handle features that occur rarely in training. That is the role of smoothing in [[naive-bayes|Naive Bayes]].
- It is often useful to reduce the number of features, the subject of [[feature-selection|feature selection]].

## Where classification is used

Why does the problem deserve a unit of its own? Classification is among the most widely deployed applications of retrieval methods:

- **Spam filtering**, the most familiar binary classifier, which began moving to statistical methods in the late 1990s (see [[search-applications|search applications]]);
- **Routing and topic categorization** of news, support tickets, and documents into the queues or folders where they belong;
- **Sentiment analysis**, deciding whether a review or post is positive or negative, or how many stars it gives, as in my [[goodreads-rating-prediction|Goodreads project]];
- **Language identification**, an early step of [[document-delineation|text processing]];
- **Vertical selection** in web search, deciding whether a query should trigger news, image, or shopping results (see [[how-web-search-answers-a-query|how a web search engine answers a query]]);
- **Content moderation and safety**, flagging documents that violate policies;
- **Technology-assisted review** in legal discovery, classifying documents as responsive or not.

Each of these replaces a judgment that would otherwise require a person to read every document. That is the economic reason classification is so widely used. It is also why its errors, the topic of [[classification-evaluation|evaluating classifiers]], matter.

## What we have learned

A text classifier is a function from documents to classes fixed in advance, learned from labeled examples and judged on documents it has not seen. Reuters-21578 supplies this unit's data: multilabel categories that differ in size and overlap. Three words beat Naive Bayes on *grain*, so learning is not automatically better than a rule. What learning buys is scale.

Which learning method, then? The simplest probabilistic answer applies Bayes' rule to the words of a document. [[naive-bayes|Naive Bayes classification]] builds it step by step.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 13 introduction and section 13.1. Cambridge University Press.
- Sebastiani, F. (2002). Machine learning in automated text categorization. *ACM Computing Surveys*, 34(1), 1–47.
