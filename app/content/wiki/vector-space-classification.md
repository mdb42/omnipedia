---
title: Vector Space Classification
summary: Classifying documents by their position in the vector space of terms. The contiguity hypothesis, Rocchio classification with class centroids and its linear boundary derived, k nearest neighbors and its Voronoi regions, both worked on a two-dimensional example with an interactive demo, why Rocchio fails for diffuse classes, kNN's accuracy as k varies on Reuters, a comparison with Naive Bayes, and linear classifiers and the bias-variance trade-off measured on simulated data.
tags: information retrieval, text classification, vector space model, nearest neighbors
topic: text-classification
---

The grain classifier of [[naive-bayes|Naive Bayes classification]] decides by asking which class would most probably have generated a story's words. A different approach asks which training stories the new one most resembles. In the [[vector-space-model|vector space model]], every story is a weighted term vector, and [[cosine-similarity|cosine similarity]] measures how alike two stories are. If the stories most similar to a new one are about grain, should it be called a grain story?

That is the idea of **vector space classification**: if documents of the same class lie near one another in the vector space, a new document can be classified by where it falls. It reuses the representation built for retrieval rather than a probabilistic model of text.

Here is the route. First we state the assumption the idea rests on. Then we build its two classic methods, Rocchio and k nearest neighbors, on a small example in two dimensions where their decision regions can be drawn. Next we compare both with Naive Bayes on ten Reuters categories. Finally we see that Rocchio and Naive Bayes are both linear classifiers, and use the bias-variance trade-off to explain when a flexible classifier beats them. [[classification-evaluation|Evaluating classifiers]] defines the micro- and macro-averaged F1 used throughout.

## The contiguity hypothesis

When does it make sense to classify by position? Vector space classifiers rest on the **contiguity hypothesis**: documents in the same class form a contiguous region of the space, and regions of different classes do not overlap (Manning, Raghavan, and Schütze, 2008, ch. 14). Whether it holds depends on the representation. With TF-IDF vectors, documents about grain share vocabulary such as *wheat*, *tonnes*, and *harvest*, and so cluster together. A class defined by something other than topic, such as the author's gender or a document's date, may not form a region at all, and no vector space classifier will learn it well.

Real document vectors have thousands of dimensions, which cannot be drawn. The geometry of the two methods is the same in any number of dimensions, so this article illustrates them in a plane. In the example below, each point is a training document of class A (circles) or class B (squares). Class A forms one cloud in the middle. Class B forms two clouds, one on each side, as a class made of two distinct subtopics would. A new document, the star, sits at $(2.4, 5.8)$. The coordinates are in `tools/experiments/reuters/toy2d.py`, which computes every number quoted for the example.

## Rocchio classification

The simplest way to summarize where a class lives is a single point in its middle. **Rocchio classification** represents each class by its **centroid**, the average of the vectors of its training documents,

$$\vec{\mu}(c) = \frac{1}{\lvert D_c \rvert} \sum_{d \in D_c} \vec{v}(d),$$

where $D_c$ is the set of training documents in class $c$. A new document is assigned to the class whose centroid is nearest. The method adapts the centroid computation of [[relevance-feedback|Rocchio relevance feedback]] to classification. Training is a single pass to compute the centroids, and classification needs one distance or similarity per class.

### Its boundary is a hyperplane

What does the boundary between two classes look like? Here is the idea in one sentence. The points exactly as far from A's centroid as from B's form a hyperplane, the one that cuts the segment between the two centroids at its midpoint and at right angles (Manning, Raghavan, and Schütze, 2008, §14.2). Every point on A's side of it is closer to A's centroid.

So Rocchio is a **linear classifier**: a document $\vec{x}$ goes to A when $\vec{w} \cdot \vec{x} > b$, for a weight vector $\vec{w}$ pointing from B's centroid toward A's and a threshold $b$. One valid choice, which we check on the example below, is

$$\vec{w} = 2(\vec{\mu}_A - \vec{\mu}_B), \qquad b = \lVert \vec{\mu}_A \rVert^2 - \lVert \vec{\mu}_B \rVert^2.$$

When documents are length-normalized and the centroids are length-normalized as well, as in the Reuters experiment below, the classifier compares cosines instead: A wins when $\vec{x} \cdot \hat{\mu}_A > \vec{x} \cdot \hat{\mu}_B$. That comparison is also linear, with $\vec{w} = \hat{\mu}_A - \hat{\mu}_B$ and $b = 0$.

### On the example

The six A points have centroid $(5.000, 6.117)$ and the eight B points $(5.025, 4.975)$. The B centroid lies in the middle of the picture, between B's two clouds and near none of its points.

**Check your understanding.** The star at $(2.4, 5.8)$ sits inside B's left-hand cloud. Which class will Rocchio give it?

Class A. Its distance to A's centroid (2.619) is a little less than to B's (2.752), even though every one of its three nearest training points is a B point. B's centroid has been pulled to the middle by B's right-hand cloud.

The linear form agrees. The weights are $\vec{w} = 2\big((5.000, 6.117) - (5.025, 4.975)\big) = (-0.050, 2.283)$ and $b = 12.412$. The boundary is the almost horizontal line $-0.050\,x + 2.283\,y = 12.412$, or $y \approx 5.44 + 0.022\,x$. Everything above it is assigned to A, and the star lies above it.

That line is a poor separator for these classes. Rocchio misclassifies 4 of the 14 training points it was built from:

- two A points just below the line, $(4.6, 5.2)$ and $(5.4, 5.4)$;
- two B points above it, $(2.0, 6.4)$ and $(7.6, 5.8)$.

Its weakness is the assumption that one point can represent a class. That works when a class's documents form one roughly spherical cloud. It fails when a class is spread out or made of several separate groups, as B is here. In a binary setup for text, the "not in class" side is exactly that kind of class. The centroid of all non-grain stories averages together earnings reports, acquisitions, currency news, and everything else, and lies near none of them (Manning, Raghavan, and Schütze, 2008, §14.2). On Reuters, the length-normalized centroid of the grain stories and that of all other stories have a cosine of 0.448 with each other.

## k nearest neighbors

If one point per class is too crude, why not keep all of them? **k nearest neighbors** (kNN) keeps every training document and classifies a new document by looking at the $k$ training documents most similar to it. In its simplest form, the class held by the majority of the neighbors wins. A common refinement weights each neighbor's vote by its similarity, so closer neighbors count more. kNN needs no training at all, and it can represent classes of any shape, since a class is just the set of regions where its examples lie. It is not a linear classifier.

With $k = 1$, every training point claims the region of the plane that is closer to it than to any other training point. These regions are the cells of the **Voronoi tessellation** of the training set. The decision boundary is made of the cell edges that separate points of different classes (Manning, Raghavan, and Schütze, 2008, §14.3). It is piecewise linear, and as complicated as the data.

Back to the star. Its three nearest neighbors are all B points, at distances 0.721, 0.825, and 1.342, and kNN assigns it to B for every odd $k$ from 1 to 7. kNN follows B's two clouds where Rocchio's single line cannot:

{{figure: toy-boundaries.svg | Notice the star: inside B's left cloud, it is assigned to A by Rocchio and to B by kNN. The panels show the same fourteen training points, class A as circles and class B as squares, with the regions each classifier assigns to A (blue) and B (orange). Rocchio's boundary is a nearly horizontal line between the two centroids (plus and cross), which cuts through both classes. kNN with k = 1 follows the Voronoi cells of the points and gives every training point its own class. With k = 5 and k = 7 the boundary is smoother.}}

The choice of $k$ matters. With $k = 1$, the classifier copies the label of the single most similar document, which makes it sensitive to noise and to mislabeled training examples. A natural thought is that more neighbors always make a more reliable vote. Larger values do smooth over noise. But if $k$ is too large, the neighborhood takes in documents from other classes, and the classifier drifts toward predicting the most common classes.

**Check your understanding.** Classify each training point from the other thirteen, the **leave-one-out** test. Each of B's clouds has four points. kNN makes no errors with $k = 1$, 3, or 5. What happens to the B points with $k = 7$?

All eight are misclassified. Once one B point is held out, its seven nearest neighbors are the three remaining points of its own cloud and then four A points, which are nearer than the far cloud. So A wins the vote, 4 to 3. Rocchio, refitted without each held-out point, makes 9 leave-one-out errors. Small odd values such as 3 or 5 are common, and values from 10 to 100 are also used for text.

{{demo: classifier-boundaries | Drag any training point or the star, or focus one with Tab and move it with the arrow keys. The shading shows the regions of the chosen classifier, the dashed line is always Rocchio's boundary, and the readout counts Rocchio's training errors and kNN's leave-one-out errors. Notice that moving B's right-hand cloud toward A drags B's centroid with it and swings Rocchio's line, while kNN's regions change only near the points that moved.}}

kNN's cost falls at classification time, when the new document must be compared with the training documents. With an [[inverted-index|inverted index]] over the training set, only training documents sharing a term with the new one are compared. The accumulation is the same as in [[computing-vector-scores|computing vector scores]]. In effect, kNN classification is a search with the new document as the query.

## A comparison on Reuters

The toy example favors kNN by design. Does real news? The three classifiers were run on ten Reuters-21578 categories, with the same training and test stories and the same text processing as in [[naive-bayes|Naive Bayes classification]]. The categories are not the ten largest used elsewhere in this unit. They are the two largest, *earn* and *acq*, the running example *grain*, and the seven categories ranked 11th to 17th by training size: *money-supply*, *dlr*, *sugar*, *oilseed*, *coffee*, *gnp*, and *gold*, with 94 to 140 training stories each. That mixes very large categories with small ones, and some of the small ones overlap larger categories: 60 of the 124 *oilseed* training stories are also labeled *grain*. One binary classifier was built per category, and Naive Bayes was retrained and evaluated on the same ten categories. The details:

- **Representation.** For the vector space methods, documents were length-normalized TF-IDF vectors with logarithmic term frequency.
- **Rocchio.** A story's cosine similarity was compared with two length-normalized centroids, one for the category's training stories and one for all other training stories.
- **kNN.** Each neighbor's vote was weighted by its cosine similarity. The category was assigned when the neighbors in it held more than half the total weight.

**Check your understanding.** Given what the example showed about diffuse classes, which of the three methods should do worst?

Rocchio, whose "not in category" centroid averages every other kind of story. The results:

| Classifier | Micro-F1 | Macro-F1 |
|---|---|---|
| Rocchio | 0.724 | 0.485 |
| kNN, $k = 1$ | 0.752 | 0.678 |
| kNN, $k = 5$ | 0.829 | 0.749 |
| kNN, $k = 10$ | 0.860 | 0.755 |
| Multinomial Naive Bayes | 0.884 | 0.703 |
| kNN, $k = 30$ | 0.894 | 0.745 |

Rocchio did worst, as the diffuse "not in category" class predicts, and by a wide margin on macro-F1. With a single neighbor, kNN was noisy and fell below Naive Bayes on both averages. With 5 neighbors it passed Naive Bayes on macro-F1 but not yet on micro-F1, and with 30 it was the best of the three on both. Its macro-F1 of 0.745 at $k = 30$, against 0.703 for Naive Bayes, suggests that its advantage is larger on the small categories, which carry more weight in the macro average. A plausible reason is that kNN can follow the shape of a small class's region rather than averaging the class away.

### How kNN depends on k

If 30 neighbors beat 10, would 100 beat 30? Sweeping $k$ from 1 to 100 shows the trade-off between noise and over-smoothing on real data (computed by `tools/experiments/reuters/reuters_knn.py`, which reproduces the table above):

{{figure: knn-k.svg | Notice that the two curves part company for large k. This is micro- and macro-averaged F1 of similarity-weighted kNN on the Reuters test stories as k grows from 1 to 100 (log scale), with Naive Bayes (dashed) and Rocchio (dotted) for reference. Both measures rise steeply up to about k = 7. Micro-F1 then keeps rising more slowly, to 0.898 at k = 75; macro-F1 peaks at 0.758 at k = 7, stays near 0.75 up to k = 30, and then falls, to 0.641 at k = 100, well below Naive Bayes.}}

For micro-F1, dominated by the large categories, 100 neighbors are as good as 30: it stays between 0.894 and 0.898 over that range. Macro-F1 falls much faster, because the decision rule requires more than half of the neighbors' similarity weight to lie in the category. Take *oilseed*, with 124 training stories out of 7,769. Pooled over the *oilseed* test stories, 49 percent of their 5 nearest neighbors are labeled *oilseed*, but only 24 percent of their 100 nearest, while half of those 100 are labeled *grain*. Its F1 falls from 0.568 with 5 neighbors to 0.118 with 100. The neighborhood grows past the size of the class's region, which is the failure the example showed with $k = 7$. A per-category threshold, or $k$ chosen on held-out data, would soften it.

The per-category results show where the methods differ:

| Category | Rocchio F1 | kNN, $k = 30$, F1 | Naive Bayes F1 |
|---|---|---|---|
| earn | 0.949 | 0.962 | 0.948 |
| acq | 0.907 | 0.863 | 0.953 |
| grain | 0.599 | 0.818 | 0.710 |
| money-supply | 0.307 | 0.737 | 0.698 |
| dlr | 0.335 | 0.648 | 0.476 |
| sugar | 0.270 | 0.746 | 0.619 |
| oilseed | 0.285 | 0.413 | 0.512 |
| coffee | 0.418 | 0.857 | 0.807 |
| gnp | 0.188 | 0.759 | 0.643 |
| gold | 0.589 | 0.653 | 0.667 |

Rocchio is competitive only on the two largest categories, and on *acq* it beats kNN. Those categories hold 58 percent of the training stories between them. So they are well described by their own centroid, and the "everything else" centroid of each is less diffuse than for a small category. On the seven small categories Rocchio's F1 is below 0.6 throughout, and on *money-supply*, *sugar*, *coffee*, and *gnp* it is less than half of kNN's. kNN beats Naive Bayes on five of the seven small categories. It loses narrowly on *gold* and clearly on *oilseed*, the category whose neighborhoods fill with *grain* stories.

These results agree with the broader literature. In Yang and Liu's (1999) comparison on Reuters, support vector machines and kNN were the strongest of the methods tested, and Naive Bayes the weakest. The largest differences were on categories with few training examples. The comparison here has limits:

- Naive Bayes was not tuned.
- Rocchio's negative centroid could be improved.
- kNN's threshold could be adjusted per category.

## Linear classifiers and the bias-variance trade-off

Why should a classifier that stores every example beat two that learn a model? Start with what the two models have in common. Rocchio and Naive Bayes are both linear classifiers. Each defines, for a pair of classes, a hyperplane in the term space and assigns documents according to which side they fall on. They differ only in how they choose the hyperplane. Rocchio takes it from the two centroids, as above, and Naive Bayes from the log ratios of term probabilities, as derived in [[naive-bayes|Naive Bayes classification]].

Other linear methods choose it more directly. **Support vector machines** choose the hyperplane that separates the classes with the largest margin. Joachims (1998) found that they substantially outperformed the methods then standard for text, and they remained the strongest text classifiers for many years. **Logistic regression** chooses it to maximize the likelihood of the training labels. It usually produces much better calibrated probabilities than Naive Bayes.

The comparison between linear classifiers and kNN illustrates the **bias-variance trade-off** (Manning, Raghavan, and Schütze, 2008, §14.6):

- A linear classifier has high bias. It can only draw a flat boundary, and it errs consistently where the true boundary is curved. In exchange it has low variance, since small changes in the training data move the boundary little.
- kNN has low bias, since it can follow any boundary. It has high variance, since its decisions depend on exactly which training documents lie nearby.

### Measured on simulated data

Which effect wins? The trade-off can be measured where the true distribution is known. Two two-dimensional problems were simulated, each with class A a round Gaussian cloud centered at $(5, 6)$ with standard deviation 0.8:

- **One cloud.** Class B is a similar cloud centered at $(5, 4.2)$. The best possible boundary is the straight line $y = 5.1$, halfway between the centers, and even it misclassifies 13.0 percent of points, because the clouds overlap.
- **Two clouds.** Class B is split evenly between clouds at $(1.8, 5.2)$ and $(8.2, 5.2)$, like the example above. No straight line separates it from A.

For each problem, 30 training sets of 20 points per class were drawn with seeds 0 to 29. Each classifier was trained on each set, and its error was measured on the same 4,000 fresh points (2,000 per class).

**Check your understanding.** On the one-cloud problem, where a straight line is the right shape, which should err more: Rocchio or kNN with one neighbor?

kNN with one neighbor, because its boundary chases the particular training points it was given. The table gives the median test error over the 30 runs, with the interquartile range:

| Classifier | One cloud, median (IQR) | Two clouds, median (IQR) |
|---|---|---|
| Rocchio | 0.129 (0.127–0.136) | 0.356 (0.335–0.373) |
| kNN, $k = 1$ | 0.188 (0.174–0.204) | 0.054 (0.047–0.069) |
| kNN, $k = 5$ | 0.146 (0.139–0.158) | 0.043 (0.039–0.048) |
| kNN, $k = 15$ | 0.135 (0.131–0.143) | 0.072 (0.060–0.110) |

On the one-cloud problem, Rocchio is essentially optimal. Its median error of 0.129 matches the best possible 0.130 (the difference is sampling noise in the test points), and its interquartile range is the narrowest in the table. kNN with one neighbor errs half again as often.

On the two-clouds problem the roles reverse. Rocchio's bias dominates, and it misclassifies about a third of the points. No straight line separates the classes, so more data would not cure that. Meanwhile kNN with five neighbors errs on 4.3 percent. With 15 neighbors and only 20 points per class, about 10 in each of B's clouds, error rises again. A plausible reason is the one the example showed: the neighborhoods are larger than a cloud and reach across into A.

The figure shows the variance directly, for the one-cloud problem:

{{figure: variance.svg | Notice that the Rocchio lines barely move while the 1NN boundaries wander. These are decision boundaries learned from five different training sets of 20 points per class, drawn from the same one-cloud distribution, for Rocchio (left) and 1NN (right). The dotted gray line is the best possible boundary. The five Rocchio lines stay straight and near it, tilting a little from one training set to the next. The five 1NN boundaries each follow their own training points.}}

With a single neighbor, the variance dominates. Raising $k$ trades some of that variance for bias. On Reuters the trade improved macro-F1 up to about $k = 7$ and micro-F1 up to about $k = 40$. Which side of the trade-off wins depends on the data. Here, kNN's flexibility beat the two linear classifiers. But a well-trained linear classifier such as a support vector machine usually matches or beats kNN on text, whose many features make classes close to linearly separable. It also classifies far faster. Today, fine-tuned neural language models dominate it. They learn a nonlinear representation of the text on which a simple final layer can separate the classes.

## What we have learned

Vector space classification places documents in the space retrieval already built and classifies them by position. Rocchio summarizes each class by its centroid, which gives a linear boundary, the perpendicular bisector between two centroids. That fails for diffuse classes, as the star in B's left cloud and the "not in category" side of every Reuters category show. kNN keeps every training document and votes among the nearest. It follows classes of any shape, at the cost of variance and a choice of $k$. On ten Reuters categories, kNN with 30 neighbors reached 0.894 micro-F1 and 0.745 macro-F1, ahead of Naive Bayes at 0.884 and 0.703, and Rocchio trailed both.

This closes the unit on text classification. Every method in it learned from documents that someone had labeled. What can be learned from a collection when nobody has labeled anything, and the groups themselves must be found? That is clustering, and it rests on a hypothesis close to this article's contiguity hypothesis. [[cluster-hypothesis|Clustering and the cluster hypothesis]] begins the next unit.

## References

- Joachims, T. (1998). Text categorization with support vector machines: Learning with many relevant features. In *Proceedings of ECML 1998*, 137–142.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 14. Cambridge University Press.
- Yang, Y., and Liu, X. (1999). A re-examination of text categorization methods. In *Proceedings of SIGIR 1999*, 42–49.
