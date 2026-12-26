---
title: The Single-Layer Perceptron
summary: The perceptron, a threshold unit trained by a rule that changes its weights only on mistakes, worked on Fisher's iris flowers. The decision boundary and the bias; the rule traced by hand on AND, why the learning rate does not matter from zero weights and how rounding breaks that, and the rule as stochastic gradient descent; the convergence theorem proved by Novikoff's argument, its bound checked on iris; XOR and cycling; separable breast cancer data that take 1,335 mistakes; the perceptron, its averaged form and logistic regression compared over 30 splits with corrected tests. Worked problems on the XOR cycle, a second convergence proof and the constant input.
tags: data science, perceptron, neural networks, linear classifier, convergence theorem, linear separability
parent: artificial-neural-networks
---

The perceptron, a threshold unit whose weights change only when it misclassifies an example, makes, from zero weights, at most $(R/\gamma)^2$ mistakes, where $R$ is the length of the longest input with a constant 1 appended and $\gamma$ the margin of a separating unit weight vector on those augmented inputs, whatever the number of examples, their dimension or their order (proved here by Novikoff's argument). Separating setosa irises from the other species by raw petal size, 30 random orders needed a median of 8 mistakes (interquartile range 4 to 11.8) against a bound of 747.7, and 2 (1 to 4) against 75.0 with centered inputs. On XOR, which no line separates, the rule never settles. The breast cancer training tumors were separable in all 30 splits, yet the first took 1,335 mistakes. Logistic regression had a higher test accuracy than the plain perceptron stopped after 100 epochs in 26 of 30 splits (median 0.9766 against 0.9649), not significantly by a corrected resampled t-test (p = 0.13). The bound was loose: every run compared with it (AND, iris, the first breast cancer split) stayed below half of it. Limits: the classifier comparison is on one dataset with overlapping splits, and its tests were chosen after the results; scikit-learn 1.6.1.

Fisher's iris data record four measurements on 150 flowers, 50 from each of three species. Plotted by petal length against petal width, the 50 flowers of *Iris setosa* sit in a tight cluster with petals no longer than 1.9 cm and no wider than 0.6 cm, while every flower of the other two species has petals at least 3.0 cm long and 1.0 cm wide. A straight line can be drawn between the groups in many ways. The **perceptron** finds one of them by trial and error. It starts with all its weights at zero, which puts every flower on the line, where it counts as a mistake, visits the flowers one at a time, and nudges the line whenever a flower is on the wrong side. In 30 runs that visited the flowers in different random orders, it needed a median of 8 nudges before every flower was on the correct side (interquartile range 4 to 11.8), and never more than 20.

A perceptron is one artificial neuron, as [[introduction-to-neural-networks|Introduction to Artificial Neural Networks]] describes it, with a step activation and a learning rule that changes the weights only after a mistake. It matters for two reasons. Its rule comes with a proof that it succeeds: whenever a separating hyperplane with a positive margin exists, the rule finds one after finitely many mistakes. And the rule has the same form as stochastic gradient descent on the log loss, with a hard 0 or 1 in place of a probability, so the gap between the perceptron and [[logistic-regression|logistic regression]] shows what a smooth loss adds.

This page assumes the artificial neuron and the history of the perceptron from [[introduction-to-neural-networks|Introduction to Artificial Neural Networks]], logistic regression and its fitting from [[logistic-regression|Logistic Regression]], and the margin notation of [[classification-loss-functions|Loss Functions for Classification]]. It is the site's home of the perceptron learning rule, the perceptron criterion, the perceptron convergence theorem and the averaged perceptron. It follows Hastie, Tibshirani and Friedman (2009, §4.5 and §4.5.1, and Exercise 4.6), Novikoff (1962) and Freund and Schapire (1999, §3.1 and §5).

## The perceptron as a classifier

A perceptron with inputs $\mathbf{x} = (x_1, \ldots, x_n)$, weights $\mathbf{w}$ and bias $b$ computes the weighted sum $z = \mathbf{w}^{\mathsf{T}}\mathbf{x} + b$ and outputs

$$\hat{y} = \operatorname{step}(z) = \begin{cases} 1 & \text{if } z \geq 0, \\ 0 & \text{if } z < 0. \end{cases}$$

The single layer of the name is the one layer of adjustable weights between the inputs and the output; there are no hidden units. The perceptron of Rosenblatt (1958) was a more elaborate system. A retina of sensory units fed association units, through a projection area except in some models, and the connections into the association area were "assumed to be random" (p. 389). Learning changed the "value" of the association units, which made their impulses to the response units more or less effective (pp. 391–392); [[introduction-to-neural-networks|Introduction to Artificial Neural Networks]] describes the system. The perceptron taught today, and treated here, is that last learned layer on its own: in the words of Novikoff (1962, p. 615), "a single threshold element acting on a weighted set of inputs."

The perceptron's **decision boundary** is the set of inputs with $z = 0$, a hyperplane: a line for two inputs, a plane for three. The weight vector $\mathbf{w}$ is perpendicular to it and points toward the side the perceptron calls 1. The value of $z$ at a point is proportional to the point's signed distance from the boundary, which is $z / \lVert \mathbf{w} \rVert$ (Hastie, Tibshirani and Friedman, 2009, §4.5, eq. 4.40). Changing the weights tilts the boundary; changing the bias slides it without tilting.

### Why the bias is needed

A perceptron without a bias cannot compute the AND function of two binary inputs, which outputs 1 only for $(1, 1)$. Without a bias, $z = w_1 x_1 + w_2 x_2$ and the boundary passes through the origin. Then the input $(0, 0)$ has $z = 0$ whatever the weights are, so a perceptron without a bias outputs 1 for it and gets AND wrong. No choice of weights helps: the input at the origin is always on the boundary.

The opposite convention, output 0 at $z = 0$, does not rescue AND either. The origin is then always classified 0, which AND wants, but $(1, 0)$ and $(0, 1)$ need $w_1 \leq 0$ and $w_2 \leq 0$, and then $(1, 1)$ has $z = w_1 + w_2 \leq 0$ and is also classified 0. Under that convention a bias-free perceptron does compute OR (with $\mathbf{w} = (1, 1)$), and it fails on AND and on every function that must output 1 at the origin, such as NAND. The script confirms both conventions over a grid of weights from $-3$ to 3.

With a bias the boundary can move away from the origin; $x_1 + x_2 - 1.5 = 0$, for example, separates $(1, 1)$ from the other three inputs. It is standard to absorb the bias into the weights by appending a constant input 1 to every example, $\tilde{\mathbf{x}} = (\mathbf{x}, 1)$ and $\tilde{\mathbf{w}} = (\mathbf{w}, b)$, so that $z = \tilde{\mathbf{w}}^{\mathsf{T}} \tilde{\mathbf{x}}$. The bias is then learned like any other weight, and the **augmented inputs** $\tilde{\mathbf{x}}$ are the ones the convergence theorem measures.

## The learning rule

The perceptron learning rule changes the weights only after a mistake. Start from some weights, often all zero. Visit the training examples one at a time; for an example $(\mathbf{x}_i, y_i)$ with $y_i \in \{0, 1\}$, compute the prediction $\hat{y}_i$, and update

$$\mathbf{w} \leftarrow \mathbf{w} + r\,(y_i - \hat{y}_i)\,\mathbf{x}_i, \qquad b \leftarrow b + r\,(y_i - \hat{y}_i),$$

where $r > 0$ is the **learning rate**. A correct prediction makes $y_i - \hat{y}_i = 0$ and changes nothing. A missed positive ($y_i = 1$, $\hat{y}_i = 0$) adds $r\,\mathbf{x}_i$ to the weights, which raises $z$ for this example by $r \lVert \mathbf{x}_i \rVert^2 + r$ (counting the bias) and moves the boundary toward putting it on the positive side; a false positive subtracts the same amount. One pass through all the examples is an **epoch**, and training repeats epochs until one passes with no mistakes, or until a limit on the number of epochs is reached.

Hastie et al. (2009) title §4.5.1 "Rosenblatt's Perceptron Learning Algorithm", and Freund and Schapire (1999, §2) credit its invention to Rosenblatt. It is not the learning analyzed in the 1958 paper, whose alpha, beta and gamma systems reinforce active units: in the alpha system "an active cell simply gains an increment of value for every impulse" (Rosenblatt, 1958, p. 392). The paper also describes experiments with positive reinforcement "when the response happens to be correct, and negative reinforcement when the response is wrong" (p. 395), and bivalent systems in which "an active unit may either gain or lose in value" (p. 402), but it does not analyze an update made only on mistakes. The convergence theorem below concerns the error-correction form, which Novikoff (1962, p. 616) calls "the method known as 'error correction'".

**Example (a smaller learning rate makes a more careful perceptron).** It does not, when the weights start at zero. Every update adds $\pm r\,\tilde{\mathbf{x}}_i$, so after any sequence of updates the weights are $r$ times what they would be with $r = 1$, and multiplying all the weights by a positive number does not change the sign of $z$ at any point. By induction over the updates, a run with any $r$ makes the same mistakes as the run with $r = 1$ and ends at $r$ times its weights. Computed in exact fractions, the runs on AND with $r = 1/10$ and $r = 1/2$ make the same 11 mistakes as the trace below and end at one tenth and one half of its weights.

In double-precision floating point the argument holds for $r = 0.5$, which binary arithmetic represents exactly, but not for $r = 0.1$: sums of 0.1 carry rounding error, and in the fourth epoch the input $(1, 0)$, whose $z$ is exactly 0 in exact arithmetic and is predicted 1, gets $z = -2.8 \times 10^{-17}$ and is predicted 0. That run stops after 8 mistakes in 4 epochs, at $\mathbf{w} = (0.2, 0.1)$ and $b = -0.2$ (to the printed precision), a different boundary. On AND every exact $z$ is a multiple of $r$, so rounding can change a prediction only where the exact $z$ is 0: the rule's ties at $z = 0$ are what make it sensitive to rounding. From nonzero starting weights the learning rate does matter, because it sets the size of the updates relative to the starting point.

### Tracing the rule on AND

The rule's run on AND starts from $\mathbf{w} = (0, 0)$, $b = 0$, with $r = 1$, and visits the inputs in the order $(0,0)$, $(0,1)$, $(1,0)$, $(1,1)$ in every epoch. The first epoch goes:

| Input | Target | $z$ | Prediction | Update | Weights after, bias after |
|---|---|---|---|---|---|
| (0, 0) | 0 | 0 | 1 | $b \mathrel{-}= 1$ | (0, 0), −1 |
| (0, 1) | 0 | −1 | 0 | none | (0, 0), −1 |
| (1, 0) | 0 | −1 | 0 | none | (0, 0), −1 |
| (1, 1) | 1 | −1 | 0 | add (1, 1), $b \mathrel{+}= 1$ | (1, 1), 0 |

The second epoch makes three mistakes, on $(0, 0)$, $(0, 1)$ and $(1, 1)$, ending at $\mathbf{w} = (2, 1)$, $b = -1$. The following epochs make 3, 2 and 1 mistakes, and the sixth makes none. The final perceptron has $\mathbf{w} = (2, 1)$ and $b = -3$, after 11 updates in all:

| Input | $z = 2x_1 + x_2 - 3$ | Prediction | AND |
|---|---|---|---|
| (0, 0) | −3 | 0 | 0 |
| (0, 1) | −2 | 0 | 0 |
| (1, 0) | −1 | 0 | 0 |
| (1, 1) | 0 | 1 | 1 |

{{figure: and-trace.svg | The perceptron's decision boundary on the AND inputs after epochs 1, 3 and 6, with the side it calls 1 shaded. The triangle is the one input with target 1. After epoch 1 the boundary passes through (0, 0) and all four inputs are on the side called 1; after epoch 3, (1, 0), on the boundary, and (1, 1) are; by epoch 6 only (1, 1) is, lying exactly on the boundary.}}

The final boundary passes exactly through $(1, 1)$, which is classified 1 only because the step function outputs 1 at $z = 0$. The rule stops at the first weights that make no mistakes on the training data, however close to the boundary an example sits. Nothing in it prefers a boundary with room to spare, which is what the [[support-vector-machines|support vector machine]] adds.

### The rule as stochastic gradient descent

The perceptron rule can be derived as the minimization of a loss. Write the labels as $\tilde{y}_i = +1$ or $-1$ instead of 1 or 0. An example is misclassified when $\tilde{y}_i\,\tilde{\mathbf{w}}^{\mathsf{T}}\tilde{\mathbf{x}}_i \leq 0$. The **perceptron criterion**, in the form of Hastie et al. (2009, §4.5.1, eq. 4.41), is

$$D(\tilde{\mathbf{w}}) = -\sum_{i \in \mathcal{M}} \tilde{y}_i\, \tilde{\mathbf{w}}^{\mathsf{T}} \tilde{\mathbf{x}}_i,$$

summed over the set $\mathcal{M}$ of misclassified examples. Each term is nonnegative and proportional to the example's distance from the boundary, so $D$ measures how badly the misclassified examples are misclassified, and it is zero exactly when there are none. With $\mathcal{M}$ held fixed, the gradient of the term for example $i$ is $-\tilde{y}_i \tilde{\mathbf{x}}_i$, and a step against it is $\tilde{\mathbf{w}} \leftarrow \tilde{\mathbf{w}} + r\,\tilde{y}_i\,\tilde{\mathbf{x}}_i$. Taking such a step after each misclassified example, rather than summing over all of them first, is **stochastic gradient descent** (Hastie et al., 2009, eq. 4.44).

Since $y_i - \hat{y}_i = \tilde{y}_i$ for a misclassified example and 0 otherwise, this is the 0/1 rule above with the same learning rate. The two forms differ only for an example lying exactly on the boundary: the 0/1 rule, whose step function outputs 1 at $z = 0$, counts it as correct when its label is 1, while the $\pm 1$ form counts every example with $\tilde{y}_i\,\tilde{\mathbf{w}}^{\mathsf{T}}\tilde{\mathbf{x}}_i = 0$ as a mistake. The convergence theorem below, and every run on iris and breast cancer data on this page, use the $\pm 1$ form.

## The convergence theorem

The perceptron rule only changes the weights on mistakes, and each change can undo the progress made on other examples. That it nevertheless stops on separable data is the **perceptron convergence theorem**. Novikoff (1962, p. 615) called it "among the first theorems proved by Rosenblatt and his collaborators" and "one of the most often re-proved results in the field", and wrote that the earlier proofs' "somewhat cloudy statements" had at one time caused doubt among "reasonable men" that the theorem was true. He set out to give "an extremely short, and more notably, transparent proof", one "which isolates out the principle on which the theorem depends" (p. 615). Freund and Schapire (1999, §3.1, Theorem 1) state the theorem in the form below and credit its first proofs to Block (1962) and Novikoff (1962).

**Assumptions.** Use the $\pm 1$ labels and the augmented inputs $\tilde{\mathbf{x}}_i$, which include the constant 1. Suppose the data are **linearly separable with margin** $\gamma > 0$: there is a weight vector $\mathbf{u}$ of length $\lVert \mathbf{u} \rVert = 1$ such that

$$\tilde{y}_i\, \mathbf{u}^{\mathsf{T}} \tilde{\mathbf{x}}_i \geq \gamma \quad \text{for every example } i.$$

Every example is on the correct side of the hyperplane $\mathbf{u}^{\mathsf{T}}\tilde{\mathbf{x}} = 0$, at least $\gamma$ from it. Let $R = \max_i \lVert \tilde{\mathbf{x}}_i \rVert$ be the length of the longest augmented input. Run the rule with $\tilde{\mathbf{w}}_0 = \mathbf{0}$ and $r = 1$, visiting the examples in any order.

**Theorem.** Under these assumptions the rule makes at most $(R/\gamma)^2$ mistakes. After the last of them, every example is classified correctly.

In words: the number of mistakes is at most the squared ratio of the longest input's length to the margin. The proof tracks two quantities after each mistake. The weights' component along $\mathbf{u}$ grows by at least $\gamma$, while their squared length grows by at most $R^2$; since a component cannot exceed the length, the mistakes must stop.

**Proof.** Let $\tilde{\mathbf{w}}_k$ be the weights after the $k$-th mistake, made on some example $(\tilde{\mathbf{x}}, \tilde{y})$, so that $\tilde{\mathbf{w}}_k = \tilde{\mathbf{w}}_{k-1} + \tilde{y}\,\tilde{\mathbf{x}}$.

*The weights move toward $\mathbf{u}$ at a steady rate.* Taking the inner product of the update with $\mathbf{u}$,

$$\mathbf{u}^{\mathsf{T}}\tilde{\mathbf{w}}_k = \mathbf{u}^{\mathsf{T}}\tilde{\mathbf{w}}_{k-1} + \tilde{y}\,\mathbf{u}^{\mathsf{T}}\tilde{\mathbf{x}} \geq \mathbf{u}^{\mathsf{T}}\tilde{\mathbf{w}}_{k-1} + \gamma,$$

by the margin assumption. Starting from $\mathbf{u}^{\mathsf{T}}\tilde{\mathbf{w}}_0 = 0$ and applying this $k$ times, $\mathbf{u}^{\mathsf{T}}\tilde{\mathbf{w}}_k \geq k\gamma$.

*The length of the weights grows slowly.* Expanding the squared length of the update,

$$\lVert \tilde{\mathbf{w}}_k \rVert^2 = \lVert \tilde{\mathbf{w}}_{k-1} \rVert^2 + 2\,\tilde{y}\,\tilde{\mathbf{w}}_{k-1}^{\mathsf{T}}\tilde{\mathbf{x}} + \tilde{y}^2 \lVert \tilde{\mathbf{x}} \rVert^2 \leq \lVert \tilde{\mathbf{w}}_{k-1} \rVert^2 + R^2.$$

The middle term is at most zero because the example was misclassified, which is exactly the condition $\tilde{y}\,\tilde{\mathbf{w}}_{k-1}^{\mathsf{T}}\tilde{\mathbf{x}} \leq 0$; and $\tilde{y}^2 = 1$ and $\lVert \tilde{\mathbf{x}} \rVert \leq R$. Starting from $\lVert \tilde{\mathbf{w}}_0 \rVert = 0$, $\lVert \tilde{\mathbf{w}}_k \rVert^2 \leq kR^2$.

*The two are incompatible for large $k$.* By the Cauchy–Schwarz inequality and $\lVert \mathbf{u} \rVert = 1$, $\mathbf{u}^{\mathsf{T}}\tilde{\mathbf{w}}_k \leq \lVert \tilde{\mathbf{w}}_k \rVert$. Combining the two bounds,

$$k\gamma \;\leq\; \mathbf{u}^{\mathsf{T}}\tilde{\mathbf{w}}_k \;\leq\; \lVert \tilde{\mathbf{w}}_k \rVert \;\leq\; \sqrt{k}\,R,$$

so $\sqrt{k} \leq R/\gamma$, that is, $k \leq (R/\gamma)^2$. The number of mistakes is bounded, so after finitely many there are no more: once an epoch passes without a mistake, every example is classified correctly and the weights never change again. $\square$

The heart of the argument is a race. The component of the weights along $\mathbf{u}$ grows linearly in the number of mistakes, while their length can grow only like its square root. Novikoff (1962, p. 618) put it as a lower bound on the squared length of the weights growing like $n^2$ against an upper bound growing like $n$, after $n$ corrections, which "are incompatible for $n$ sufficiently large". His version uses one constant $\theta > 0$ both as the margin in its hypothesis and as the threshold below which a correction is made (p. 616), allows any starting weights, and leaves the constant implicit. The bound $(R/\gamma)^2$ is what the same two inequalities give with the margin $\gamma$ in the hypothesis, corrections whenever $\tilde{y}\,\tilde{\mathbf{w}}^{\mathsf{T}}\tilde{\mathbf{x}} \leq 0$, and zero starting weights.

The bound depends on the data only through $R$ and $\gamma$: not on the number of examples, the number of inputs, or the order in which the examples are visited. Freund and Schapire (1999, §3.1) single out the independence from dimension as the result's significance. The bound counts mistakes, not epochs, so a run can take many epochs that each make few mistakes. It is a worst case. And it guarantees only that the training data end up separated, by whichever separating hyperplane the run happens to reach.

### The bound checked on AND and iris

The convergence bound was computed on AND and on the iris flowers, and the rule was run against it. For each problem, $\gamma$ is the largest margin of any unit vector $\mathbf{u}$ in the augmented space, found by solving the quadratic program "minimize $\lVert \mathbf{w} \rVert^2$ subject to $\tilde{y}_i \mathbf{w}^{\mathsf{T}}\tilde{\mathbf{x}}_i \geq 1$" (then $\gamma = 1/\lVert \mathbf{w} \rVert$); this gives the tightest bound the theorem allows. The program is the hard-margin support vector machine of Hastie et al. (2009, §4.5.2, eq. 4.48) with one difference: here the bias is a coordinate of the augmented weight vector and is penalized with the others, which eq. 4.48 does not do, so $\gamma$ is a margin in the augmented space rather than the distance between the classes in the plane of the inputs. The rule was then run in 30 random orders (seeds 0 to 29), each epoch a fresh shuffle, until an epoch passed without a mistake.

| Problem | $R$ | $\gamma$ | Bound $(R/\gamma)^2$ | Mistakes: median (IQR) | Max |
|---|---|---|---|---|---|
| AND | 1.732 | 0.2425 | 51.0 | 17.5 (15.0–20.0) | 22 |
| Iris, setosa or not, raw petal sizes | 7.342 | 0.2685 | 747.7 | 8.0 (4.0–11.8) | 20 |
| Iris, petal sizes centered | 3.476 | 0.4014 | 75.0 | 2.0 (1.0–4.0) | 6 |

Every run in the table stayed below half its bound; the closest was AND, at most 22 mistakes against 51. The iris rows show the bound's sensitivity to how the inputs are expressed. With raw petal measurements in centimeters, the longest augmented input has length 7.34, mostly because a petal 6.9 cm long is far from the origin, and the constant input 1 is small beside the measurements. Subtracting the mean petal length (3.758 cm) and width (1.199 cm) moves the data around the origin, roughly halves $R$ (to 0.47 of its raw value) and increases $\gamma$, cutting the bound tenfold.

The runs needed fewer mistakes too. The same seeds give the same visiting orders for both, so the counts pair by order: raw inputs took more mistakes than centered ones in 28 of the 30 orders and as many in 2, 5.9 more on average. A paired t-test with the order as the unit gives a Holm-adjusted $p < 0.001$, within a family of eight tests that covers every comparison this page tests (this one, the normalized inputs of Worked problem 2, and the six pairs of classifiers on the breast cancer data); the family was declared after the counts and accuracies had been seen. [[k-nearest-neighbors|K-Nearest Neighbors]] shows how much the scale of the inputs matters for distances; for the perceptron it enters through $R$ and $\gamma$.

{{figure: iris-bound.svg | Left: the 150 iris flowers by petal length and width. The solid line is the boundary of the unit vector u with the largest margin γ in the augmented space; the dashed line is where one run of the perceptron stopped, the first line it found with every flower on its correct side. Right: mistakes made before convergence in 30 random orders (dots, log scale) against the theorem's bound (bars), for raw and centered inputs.}}

## When no separating hyperplane exists

The convergence theorem needs a margin, and without one the perceptron rule never stops changing the weights.

**XOR** is the standard example: the targets are 0 for $(0, 0)$ and $(1, 1)$ and 1 for $(0, 1)$ and $(1, 0)$. Suppose a perceptron computed it. Then $(0, 0)$ needs $b < 0$; $(1, 0)$ and $(0, 1)$ need $w_1 + b \geq 0$ and $w_2 + b \geq 0$; and $(1, 1)$ needs $w_1 + w_2 + b < 0$. Adding the middle two gives $w_1 + w_2 + 2b \geq 0$, so $w_1 + w_2 + b \geq -b > 0$, contradicting the last. No weights work, so XOR is not **linearly separable**.

Among points in general position (no three on a line), four are the fewest for which a labeling can fail to be linearly separable. Any three points not on a line can be split by a line in every possible way, since each labeling or its complement puts at most one vertex of the triangle on its own side, and a line can cut off one vertex. No four points can be split in every way, because half-spaces in the plane have VC dimension 3 (Theorem 3 of [[vc-dimension|The VC Dimension]]). With points on a line it happens already with three: 0, 1 and 2 on a line, labeled 1, 0, 1. The script checks every labeling of one triangle and the three points on a line by linear programming.

Run on XOR from zero weights in the fixed order above, the rule makes 3 mistakes in each of the first two epochs and 4 in every epoch after that, for as long as it was run (1,000 epochs). From the start of the third epoch on, the weights return to $\mathbf{w} = (-1, 0)$, $b = 0$ at the start of every epoch and go round the same cycle; Worked problem 1 traces it by hand and proves that it never ends. Hastie et al. (2009, §4.5.1), summarizing Ripley (1996), list this among the rule's problems: on data that are not separable the algorithm does not converge, and cycles develop that "can be long and therefore hard to detect." How long the cycles are on real overlapping data, and whether shuffled orders produce cycles at all, was not measured here.

XOR also has a place in the subject's history. [[introduction-to-neural-networks|Introduction to Artificial Neural Networks]] shows how one hidden layer of threshold units computes it. Goodfellow, Bengio and Courville (2016, §1.2.1) name the XOR function as the most famous limitation of linear models and write that "Critics who observed these flaws in linear models caused a backlash against biologically inspired learning in general", citing Minsky and Papert's *Perceptrons* (1969); "This was the first major dip in the popularity of neural networks."

### Separable data with a small margin: breast cancer

Separable data can take the perceptron rule many mistakes when the margin is small. Ripley's list, as Hastie et al. (2009, §4.5.1) give it, says so: "The 'finite' number of steps can be very large. The smaller the gap, the longer the time to find it." The bound shows why it can: it grows with $1/\gamma^2$. The breast cancer data (Wolberg, Mangasarian, Street and Street, 1993) describe 569 tumors by 30 measurements of their cell nuclei. In 30 random stratified splits into 398 training and 171 test tumors, with the inputs standardized on the training part, a linear program found that the training tumors were linearly separable in all 30.

For the first split $\gamma = 0.0565$ and $R = 19.77$, so the theorem allows up to 122,415 mistakes. The rule needed 1,335 mistakes and 234 epochs to separate those training tumors, about one hundredth of the bound. Whether $R$ and $\gamma$ rank the 30 splits by the mistakes they need was not measured here: the script computes them for the first split only. Run for 100 epochs on each split, the rule was still making mistakes in the hundredth epoch in 26 of the 30 splits; the other 4 had converged. Across the 30 splits the hundredth epoch had a median of 7.5 mistakes, ranging from 0 to 13. Each of those mistakes moves the boundary, so the weights a run ends with depend on where it was stopped.

{{figure: bc-mistakes.svg | Mistakes per epoch for the perceptron on the 398 training tumors of the first breast cancer split. The data are linearly separable, but the margin is small: the count falls from 23 in the first epoch to about 10 within a few epochs, then stays between 1 and 15 from epoch 6 to the end of the 100 shown; the rule first completes an epoch without a mistake in epoch 234.}}

### The averaged perceptron and logistic regression on the test tumors

Stopping a run after a fixed number of epochs leaves whatever weights the last update produced. The **averaged perceptron** predicts instead with the average of the weight vectors over all the steps of training, one per example visited, so a weight vector that survives many visits without a mistake counts for more. Freund and Schapire (1999, §5) tested it beside their voted perceptron on the NIST handwritten digits, with polynomial kernels, and found that voting and averaging "perform better than using the last vector", "especially true prior to convergence of the perceptron updates", while their analysis "applies only to random vectors" and does not explain the effect of averaging. The script compares four classifiers on the 171 test tumors of each split: the plain and averaged perceptrons after 100 epochs (the site's own code), scikit-learn's `Perceptron` with its defaults apart from the seed (each split's own), which stops by its own rule, and logistic regression with scikit-learn's default L2 penalty ($C = 1$):

| Classifier | Test accuracy: median (IQR) | Lowest |
|---|---|---|
| Perceptron, final weights | 0.9649 (0.9532–0.9708) | 0.9298 |
| Averaged perceptron | 0.9708 (0.9591–0.9766) | 0.9298 |
| scikit-learn `Perceptron`, defaults, split's seed | 0.9649 (0.9532–0.9708) | 0.9181 |
| Logistic regression (L2, $C = 1$) | 0.9766 (0.9708–0.9825) | 0.9532 |

By the corrected resampled t-test described below, with Holm's correction, no difference between any two of the four classifiers is significant (the smallest unadjusted p is 0.13). Logistic regression was more accurate than the plain perceptron in 26 of the 30 splits, tied in 3 and less accurate in 1, by a median of 1.2 percentage points (two tumors out of 171) and a mean of 1.4. The 30 splits share tumors, so their differences are not independent, and a plain paired t-test, which treats them as independent, overstates the evidence ($p = 3.1 \times 10^{-6}$). The corrected resampled t-test of Nadeau and Bengio (2000, §3), with the split as the unit, estimates the variance of the mean difference as $(1/30 + 171/398)$ times the variance of the 30 differences, in place of the plain test's $1/30$, to allow for the overlap. It gives $p = 0.13$, and 0.80 after Holm's correction in the page's family of eight; the authors note that the correction can overestimate or underestimate the variance, so the p-value is approximate. The averaged perceptron beat the plain one in 16 splits, tied in 8 and lost in 6 (unadjusted $p = 0.51$). Across all six pairs the Holm-adjusted p-values are 0.80 or more, to two decimals. On this dataset, then, the medians order the classifiers as the table shows, but the 30 splits do not establish that order.

## The perceptron and logistic regression

A single neuron with a sigmoid activation, trained to minimize the log loss, is logistic regression. Trained one example at a time by stochastic gradient descent, its update is

$$\mathbf{w} \leftarrow \mathbf{w} + r\,(y_i - p_i)\,\mathbf{x}_i, \qquad p_i = \sigma(\mathbf{w}^{\mathsf{T}}\mathbf{x}_i + b),$$

because the derivative of the log loss with respect to $z$ is $p_i - y_i$, as derived in [[logistic-regression|Logistic Regression]]. The perceptron rule has the same form with the hard prediction $\hat{y}_i$ in place of the probability $p_i$.

The difference shows on one example. With weights giving $z = 0.2$ for some example, logistic regression's probability is $p = 0.5498$. If the true label is 0, the perceptron's error term is $-1$ and logistic regression's is $-0.5498$. If the label is 1, the perceptron's is 0, no update at all, while logistic regression's is $0.4502$, still pushing an example that is barely on the correct side further from the boundary. Logistic regression learns from every example in proportion to how wrong its probability is; the perceptron learns only from mistakes, and all mistakes count the same.

The two also behave differently on separable data. The perceptron stops at the first separating hyperplane. Unpenalized logistic regression has no finite maximum likelihood estimate there: the likelihood keeps rising as the weights grow, the problem of separation described in [[logistic-regression|Logistic Regression]]. Theorem 4 of [[deviance-and-inference-for-glms|Deviance and Inference for Generalized Linear Models]] proves that, for a design matrix of full column rank, the estimate exists exactly when no nonzero direction separates the classes, even with ties allowed. A penalty, such as scikit-learn's default, gives it a unique answer. The [[support-vector-machines|support vector machine]] instead picks the separating hyperplane with the largest margin. The margin is also one of the two quantities the convergence bound turns on, a connection this page draws: the quadratic program that gave the tightest bound on iris is a hard-margin support vector machine with the bias penalized.

In the margin notation of [[classification-loss-functions|Loss Functions for Classification]], with $m = \tilde{y}z$, the perceptron criterion charges $\max(0, -m)$ per example, the logistic loss $\ln(1 + e^{-m})$ and the hinge loss of the support vector machine $\max(0, 1 - m)$. [[empirical-risk-minimization|Empirical Risk Minimization]] treats the logistic and hinge losses as surrogates for the error rate and proves which of them have the Bayes classifier's sign at their minimum. The perceptron's loss is zero for any correctly classified example, however close to the boundary; the hinge loss keeps charging until the margin reaches 1; the logistic loss never quite reaches zero.

The step function also explains why the rule trains only one unit. Its derivative is zero wherever it exists, so a small change to a weight changes no output, and no gradient reaches a unit whose output feeds another; the perceptron rule sidesteps this for a single unit by updating from the output's mistakes directly. Hastie et al. (2009, §11.3) give the history in these terms: early neural network models used the step function, and once networks were treated as tools for nonlinear statistical modeling "the step function is not smooth enough for optimization", so it was replaced by the sigmoid. [[activation-functions|Nonlinear Activation Functions]] takes up the functions that replaced it.

## Terms used on this page

- **Perceptron**: one threshold unit, $\hat{y} = 1$ if $\mathbf{w}^{\mathsf{T}}\mathbf{x} + b \geq 0$ and 0 otherwise, trained by the perceptron learning rule.
- **Decision boundary**: the hyperplane $\mathbf{w}^{\mathsf{T}}\mathbf{x} + b = 0$ that separates the inputs the perceptron calls 1 from those it calls 0.
- **Augmented input**: an input with a constant (here 1) appended, so that the bias becomes one more weight.
- **Learning rate** $r$: the factor by which each update is multiplied.
- **Epoch**: one pass through all the training examples.
- **Perceptron criterion**: minus the sum of $\tilde{y}_i\,\tilde{\mathbf{w}}^{\mathsf{T}}\tilde{\mathbf{x}}_i$ over the misclassified examples, which the rule minimizes by stochastic gradient descent.
- **Linearly separable with margin** $\gamma$: some unit vector $\mathbf{u}$ puts every augmented example on its correct side, at least $\gamma$ from the hyperplane $\mathbf{u}^{\mathsf{T}}\tilde{\mathbf{x}} = 0$.
- **Averaged perceptron**: the perceptron that predicts with the average of its weight vectors over all steps of training.
- **Corrected resampled t-test**: Nadeau and Bengio's test for a mean difference over repeated random splits, which enlarges the variance estimate to allow for the overlap between splits.

## Worked problems

The problems extend the page on its own examples. Problem 2 is adapted from an exercise of Hastie et al. (2009); the computations in it, and every number in the three problems, are the script's.

**Problem 1 (the XOR cycle by hand).** Run the 0/1 rule on XOR from $\mathbf{w} = (0, 0)$, $b = 0$ with learning rate 1, in the order $(0,0), (0,1), (1,0), (1,1)$, and show that from the third epoch on the weights repeat with period one epoch, so the rule never stops.

*Solution.* Epoch 1 starts at $\mathbf{w} = (0, 0)$, $b = 0$. At $(0, 0)$, $z = 0$, the prediction is 1 and the target 0, so $b$ becomes $-1$. At $(0, 1)$, $z = -1$, the prediction 0 misses the target 1, so $\mathbf{w} = (0, 1)$, $b = 0$. At $(1, 0)$, $z = 0$, the prediction 1 is correct. At $(1, 1)$, $z = 1$, the prediction 1 misses the target 0, so $\mathbf{w} = (-1, 0)$, $b = -1$. Three mistakes. Epoch 2 starts there. At $(0, 0)$, $z = -1$, correct. At $(0, 1)$, $z = -1$, a missed 1: $\mathbf{w} = (-1, 1)$, $b = 0$. At $(1, 0)$, $z = -1$, a missed 1: $\mathbf{w} = (0, 1)$, $b = 1$. At $(1, 1)$, $z = 2$, a false 1: $\mathbf{w} = (-1, 0)$, $b = 0$. Three mistakes. Epoch 3 starts at $\mathbf{w} = (-1, 0)$, $b = 0$:

| Input | Target | $z$ | Prediction | Weights after, bias after |
|---|---|---|---|---|
| (0, 0) | 0 | 0 | 1 | (−1, 0), −1 |
| (0, 1) | 1 | −1 | 0 | (−1, 1), 0 |
| (1, 0) | 1 | −1 | 0 | (0, 1), 1 |
| (1, 1) | 0 | 2 | 1 | (−1, 0), 0 |

Four mistakes, and the epoch ends exactly where it began. The rule is deterministic, so the next epoch, starting from the same weights and visiting the same inputs in the same order, repeats this one, and so does every epoch after it: four mistakes per epoch forever. The script finds this cycle by running 1,000 epochs; the argument here proves it for all of them. It needs no property of XOR beyond its trace. The general fact that the rule never settles on data that are not linearly separable is simpler still, since an epoch without a mistake would exhibit weights that compute the labels.

**Problem 2 (a second convergence proof, adapted from Hastie et al., 2009, Exercise 4.6).** Normalize every augmented input to length one, $\mathbf{z}_i = \tilde{\mathbf{x}}_i/\lVert \tilde{\mathbf{x}}_i \rVert$. (a) Show that separability implies a vector $\boldsymbol{\beta}_{\text{sep}}$ with $\tilde{y}_i\, \boldsymbol{\beta}_{\text{sep}}^{\mathsf{T}} \mathbf{z}_i \geq 1$ for every $i$. (b) Show that the update $\boldsymbol{\beta} \leftarrow \boldsymbol{\beta} + \tilde{y}_i \mathbf{z}_i$ on a mistake reduces $\lVert \boldsymbol{\beta} - \boldsymbol{\beta}_{\text{sep}} \rVert^2$ by at least 1, so the rule makes at most $\lVert \boldsymbol{\beta}_{\text{start}} - \boldsymbol{\beta}_{\text{sep}} \rVert^2$ mistakes. Compute the bound for the iris flowers and compare it with the margin bound.

*Solution.* (a) If $\mathbf{u}$ separates the data, $\tilde{y}_i \mathbf{u}^{\mathsf{T}}\tilde{\mathbf{x}}_i > 0$ for every $i$, and dividing by $\lVert \tilde{\mathbf{x}}_i \rVert$ keeps the sign, so $m = \min_i \tilde{y}_i \mathbf{u}^{\mathsf{T}}\mathbf{z}_i > 0$ (a minimum over finitely many positive numbers). Then $\boldsymbol{\beta}_{\text{sep}} = \mathbf{u}/m$ has $\tilde{y}_i \boldsymbol{\beta}_{\text{sep}}^{\mathsf{T}}\mathbf{z}_i \geq 1$ for all $i$.

(b) Let the mistake be on $\mathbf{z}_i$, so $\tilde{y}_i \boldsymbol{\beta}_{\text{old}}^{\mathsf{T}}\mathbf{z}_i \leq 0$. Expanding,

$$\lVert \boldsymbol{\beta}_{\text{new}} - \boldsymbol{\beta}_{\text{sep}} \rVert^2 = \lVert \boldsymbol{\beta}_{\text{old}} - \boldsymbol{\beta}_{\text{sep}} \rVert^2 + 2\tilde{y}_i \boldsymbol{\beta}_{\text{old}}^{\mathsf{T}}\mathbf{z}_i - 2\tilde{y}_i \boldsymbol{\beta}_{\text{sep}}^{\mathsf{T}}\mathbf{z}_i + \tilde{y}_i^2 \lVert \mathbf{z}_i \rVert^2.$$

The second term is at most 0 (a mistake), the third at most $-2$ by (a), and the last equals 1. So the squared distance falls by at least 1 at every mistake. It cannot fall below zero, so there are at most $\lVert \boldsymbol{\beta}_{\text{start}} - \boldsymbol{\beta}_{\text{sep}} \rVert^2$ mistakes, after which every example is classified correctly. The script checks the fall of at least 1 at every mistake of one run on the normalized iris inputs.

This proof tracks the distance to a separating vector instead of the race between a component and a length, and it allows any starting weights. From $\boldsymbol{\beta}_{\text{start}} = \mathbf{0}$ the bound is $\lVert \boldsymbol{\beta}_{\text{sep}} \rVert^2$, smallest for the shortest $\boldsymbol{\beta}_{\text{sep}}$, which is $1/\gamma_z$ times the unit vector of largest margin $\gamma_z$ on the normalized inputs. The bound is then $1/\gamma_z^2$, which is Novikoff's $(R/\gamma)^2$ for data with $R = 1$: on normalized inputs the two theorems coincide.

Normalizing divides each example by a positive number, so it keeps every separating hyperplane through the origin of the augmented space, but it changes the geometry the bounds measure. On the raw iris petals, normalized, $\gamma_z = 0.1045$ and the bound is 91.6, against 747.7 for the unnormalized inputs; in 30 random orders the normalized rule made exactly 2 mistakes every time, fewer than the unnormalized rule in all 30 orders (paired t-test with the order as the unit, Holm-adjusted $p < 0.001$ in the page's family of eight). Centered and then normalized, $\gamma_z = 0.2482$ and the bound is 16.2, with a median of 2 mistakes (IQR 1 to 3, at most 5), against a median of 2 (IQR 1 to 4, at most 6) for centered inputs alone; that comparison was not tested. On this site's reading, normalizing helps because in the unnormalized update a long input moves the weights further, and long inputs are what inflate $R$ in the margin bound; the runs here do not isolate that cause.

**Problem 3 (the size of the constant input).** The augmented input appends a constant 1. Replace it by a constant $c$ and recompute the bound and the mistakes on the raw iris petals for $c = 0.5, 1, 2, 4, 8$. Which $c$ gives the smallest bound, and why does a smallest bound exist?

*Solution.* A larger $c$ changes nothing about which hyperplanes separate the data, since the bias weight can shrink by the same factor, but it changes the geometry the theorem measures: a separating direction can now put more of its unit length into the bias coordinate, which raises the margin $\gamma$, while the longest input also grows, which raises $R$. With the same quadratic program and the same 30 orders as for the bound on iris:

| $c$ | $R$ | $\gamma$ | Bound $(R/\gamma)^2$ | Mistakes: median (IQR) | Max |
|---|---|---|---|---|---|
| 0.5 | 7.290 | 0.1458 | 2,500.7 | 20.5 (13.3–26.0) | 46 |
| 1 | 7.342 | 0.2685 | 747.7 | 8.0 (4.0–11.8) | 20 |
| 2 | 7.543 | 0.4239 | 316.7 | 6.0 (3.0–8.8) | 11 |
| 4 | 8.301 | 0.5569 | 222.2 | 5.0 (5.0–5.0) | 7 |
| 8 | 10.812 | 0.6231 | 301.1 | 15.0 (15.0–17.0) | 19 |

The margin rises with $c$ but levels off, since it can never exceed the margin attainable with an unlimited bias, while $R$ eventually grows like $c$, so the bound grows for large $c$. As $c \to 0$ the margin falls to zero, because no line through the origin separates setosa from the rest: their ratios of petal width to length overlap (0.067 to 0.375 for setosa, 0.244 to 0.471 for the others), and a line through the origin can only split the flowers by that ratio. So the bound is large at both ends and has a minimum in between; of the values tried, $c = 4$ gives the smallest bound, about half the length of the longest petal vector (7.27).

The median mistakes are also smallest at $c = 4$ and larger at both ends, but they do not follow the bound in order: at $c = 8$ the bound (301.1) is below that at $c = 2$ (316.7), while the median mistakes are 15 against 6. These differences in mistakes were not tested. One reading of the pattern, the site's and untested: each update changes the bias term $b = \beta c$ by $c^2$, where $\beta$ is the weight on the constant input, so with $c$ too small many updates are spent sliding the boundary into place, and with $c$ too large each update slides it too far. The constant 1 is a convention, not the best choice; centering the inputs, as on the iris rows above, cut the bound further (to 75.0) than any $c$ tried.

## The margin sets the perceptron's guarantee

The perceptron learns from mistakes alone, and what its rule can promise depends on the data only through the margin of separation and the length of the inputs. When the classes are separable with margin $\gamma$, it stops after at most $(R/\gamma)^2$ mistakes, whatever the number of examples, their dimension or their order; when no hyperplane separates them it never settles, as the XOR cycle shows. The bound is a worst case. Every run compared with it (AND, iris and the first breast cancer split) stayed below half of it, that split at 1,335 mistakes against 122,415, and the counts followed it only in part: centering and normalizing the iris petals each lowered the bound and significantly cut the mistakes, but centering and then normalizing lowered the bound from 75.0 to 16.2 with the median unchanged at 2, and across the constants of Worked problem 3 the mistakes and the bound were smallest at the same $c$ (a difference in mistakes not tested) without falling in the same order. On the 30 breast cancer splits, neither the averaged perceptron nor logistic regression (L2, $C = 1$) differed significantly in test accuracy from the plain perceptron stopped after 100 epochs, by the corrected resampled t-test. The rule's step function passes no gradient, so the rule trains a single unit only.

[[activation-functions|Nonlinear Activation Functions]] establishes what replaces the step in networks with hidden layers: smooth functions whose derivatives carry a usable gradient through many layers, and initializations matched to them. [[multilayer-perceptron|The Multilayer Perceptron]] derives backpropagation, which carries those gradients to every weight, and compares networks with a hidden layer against logistic regression on seeded splits, the breast cancer data among them.

## In Python

scikit-learn implements the rule in `sklearn.linear_model.Perceptron`:

```python
from sklearn.datasets import load_iris
from sklearn.linear_model import Perceptron

iris = load_iris()
X = iris.data[:, 2:4]                    # petal length and width (cm)
y = (iris.target == 0).astype(int)       # 1 = setosa

clf = Perceptron(random_state=0).fit(X, y)
print(clf.coef_, clf.intercept_)         # the weights and the bias
print(clf.score(X, y))                   # 1.0: the classes are separable
```

In scikit-learn 1.6.1, `Perceptron()` is stochastic gradient descent on the perceptron loss with a constant learning rate and no penalty. Its defaults shuffle the data every epoch (`random_state=0` is itself the default), use a learning rate `eta0` of 1, and stop after at most `max_iter=1000` epochs, or earlier once the training loss has failed to fall by `tol=1e-3` for `n_iter_no_change=5` epochs (classes and defaults checked in the code of scikit-learn 1.6.1, which runs the article's script, on 26 December 2026; the block printed 1.0 under that version). The rule itself fits in a few lines of NumPy, with the bias absorbed as a constant input:

```python
import numpy as np

def perceptron(X, y, epochs=100, seed=0):
    """y in {-1, +1}. Returns weights for the inputs followed by the bias."""
    Xa = np.column_stack([X, np.ones(len(y))])
    w = np.zeros(Xa.shape[1])
    rng = np.random.default_rng(seed)
    for _ in range(epochs):
        mistakes = 0
        for i in rng.permutation(len(y)):
            if y[i] * (Xa[i] @ w) <= 0:      # wrong side, or on the boundary
                w += y[i] * Xa[i]
                mistakes += 1
        if mistakes == 0:
            break
    return w
```

On the raw iris petals with setosa as $+1$ and seed 0, it returns $(-0.8, -1.6, 4.0)$, the run drawn as the dashed line in the iris figure. The numbers in this article, including the convergence bounds, the XOR cycle, the breast cancer comparison and its tests, are computed by `tools/experiments/data-science/single-layer-perceptron.py` in the site's repository, which asserts them.

## References

- Block, H. D. (1962). The perceptron: A model for brain functioning. I. *Reviews of Modern Physics*, 34(1), 123–135. Cited from Freund and Schapire (1999, §3.1).
- Fisher, R. A. (1936). Iris [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C56C76
- Freund, Y., and Schapire, R. E. (1999). Large margin classification using the perceptron algorithm. *Machine Learning*, 37(3), 277–296.
- Goodfellow, I., Bengio, Y., and Courville, A. (2016). *Deep Learning*. MIT Press. §1.2.1. https://www.deeplearningbook.org
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. §4.5, §11.3 and Exercise 4.6. Page numbers follow the authors' corrected 12th printing (13 January 2017).
- Minsky, M., and Papert, S. (1969). *Perceptrons: An Introduction to Computational Geometry*. MIT Press. Cited from Goodfellow, Bengio and Courville (2016, §1.2.1).
- Nadeau, C., and Bengio, Y. (2000). Inference for the generalization error. In *Advances in Neural Information Processing Systems 12 (NIPS 1999)*. https://proceedings.neurips.cc/paper_files/paper/1999/hash/7d12b66d3df6af8d429c1a357d8b9e1a-Abstract.html
- Novikoff, A. B. J. (1962). On convergence proofs for perceptrons. In *Proceedings of the Symposium on the Mathematical Theory of Automata* (Vol. 12, pp. 615–622). Polytechnic Institute of Brooklyn.
- Ripley, B. D. (1996). *Pattern Recognition and Neural Networks*. Cambridge University Press. Cited from Hastie, Tibshirani and Friedman (2009).
- Rosenblatt, F. (1958). The perceptron: A probabilistic model for information storage and organization in the brain. *Psychological Review*, 65(6), 386–408.
- scikit-learn developers (2025). Perceptron. *scikit-learn 1.6.1*. https://scikit-learn.org/1.6/modules/generated/sklearn.linear_model.Perceptron.html Consulted as the class documentation and code (`sklearn/linear_model/_perceptron.py`) of the installed 1.6.1 release, 26 December 2026.
- Wolberg, W., Mangasarian, O., Street, N., and Street, W. (1993). Breast Cancer Wisconsin (Diagnostic) [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5DW2B
