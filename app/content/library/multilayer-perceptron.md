---
title: The Multilayer Perceptron
summary: Feed-forward networks with hidden layers, built and trained from scratch in NumPy. The forward pass in matrix form, the cross-entropy loss, gradient descent and minibatches; backpropagation derived with the chain rule and worked by hand on one tumor; gradients checked by finite differences; why starting weights must be random; the network compared with logistic regression on two moons and also with scikit-learn's MLPClassifier on breast cancer and wine data, over 30 seeded datasets or splits, with paired tests; overfitting in a 73,985-parameter network and early stopping; the universal approximation theorem, a ReLU construction and what the theorem does not promise; scikit-learn's accuracy-based early stopping.
tags: data science, neural networks, multilayer perceptron, backpropagation, gradient descent, early stopping, universal approximation
parent: artificial-neural-networks
---

Backpropagation computes every gradient of a feed-forward network's loss in one backward pass, sending each unit's error back through the forward weights and scaling it by the slope of the unit's activation; a weight's gradient is the error at its destination times the activation at its source. A NumPy version matched central finite differences to a relative $4.4 \times 10^{-10}$. On 30 simulated two-moons datasets, one hidden layer of 8 ReLU units beat logistic regression on all 30 (median test accuracy 0.9358 against 0.8614; paired t-test, Holm-adjusted $p < 0.001$). On breast cancer and wine data, both linearly separable, neither logistic regression nor scikit-learn's network differed significantly from the NumPy network in accuracy or log loss over 30 splits. One hidden layer can approximate any continuous function on a compact set; the theorem fixes neither the number of units nor how to find the weights. Limits: three small datasets; tests over splits that share data are approximate; without early stopping a 73,985-parameter network's test log loss rose in 25 of 30 splits, not significantly by the corrected resampled t-test.

Two hundred points in the plane form two interleaving crescents, the "two moons" of scikit-learn's `make_moons`, with enough noise that the crescents overlap a little. No straight line separates them, so [[logistic-regression|logistic regression]], whose boundary is a line, classified a median of 86.1% of fresh test points correctly over 30 simulated datasets. A multilayer perceptron with one hidden layer of eight units, trained on the same points, bent its boundary around the crescents and classified a median of 93.6% correctly, more than logistic regression on every one of the 30 datasets. On the breast cancer biopsies used throughout this collection, the same kind of network did not differ significantly from logistic regression, and its median test log loss was a little higher. The difference lies in the data: the crescents need a bent boundary, while a flat one separates all 569 tumors, in their 30 measurements, without error.

A **multilayer perceptron** (MLP) is a feed-forward network with one or more hidden layers of units between the inputs and the output, each unit applying a nonlinear [[activation-functions|activation function]] to a weighted sum of the layer before ([[introduction-to-neural-networks|Introduction to Artificial Neural Networks]] describes the structure). The name is historical. The units are not perceptrons, whose step activation gives no gradient, and the network is not trained by the perceptron rule of [[single-layer-perceptron|The Single-Layer Perceptron]]. It is trained by gradient descent, with the gradients computed by **backpropagation**, which gets the derivative of the loss with respect to every weight from one backward pass of a few matrix products per layer, the same kind of work as the forward pass.

This page assumes the network structure of [[introduction-to-neural-networks|Introduction to Artificial Neural Networks]], the perceptron and the linear separability of the breast cancer data from [[single-layer-perceptron|The Single-Layer Perceptron]], the activations and initialization schemes of [[activation-functions|Nonlinear Activation Functions]], and the likelihood and gradient of [[logistic-regression|Logistic Regression]]. It is the site's home of backpropagation, gradient checking, the starting values of a network, early stopping for networks and the universal approximation theorem. It follows Hastie, Tibshirani and Friedman (2009, §§11.3–11.5) and James, Witten, Hastie and Tibshirani (2021, §§10.1, 10.2 and 10.7).

## The forward pass

The forward pass of a multilayer perceptron computes its outputs layer by layer, for all the examples at once. Write the training data as a matrix $X$ with one row per example and one column per input, $n$ rows and $p$ columns. A network with $L$ layers of weights has, for each layer $l = 1, \ldots, L$, a weight matrix $W^{(l)}$ of shape $n_{l-1} \times n_l$, whose column $j$ holds the incoming weights of unit $j$, and a bias vector $\mathbf{b}^{(l)}$ of length $n_l$. Here $n_0 = p$ and $n_l$ is the number of units in layer $l$. Starting from $A^{(0)} = X$, each layer computes

$$Z^{(l)} = A^{(l-1)} W^{(l)} + \mathbf{1}\,\mathbf{b}^{(l)\mathsf{T}}, \qquad A^{(l)} = g\big(Z^{(l)}\big),$$

where $\mathbf{1}$ is a column of $n$ ones (adding the bias to every row) and the activation $g$ is applied to every entry. Row $i$ of $Z^{(l)}$ holds the weighted sums of layer $l$ for example $i$, and row $i$ of $A^{(l)}$ its activations. The last layer replaces $g$ with the output function: a sigmoid for two classes, giving one probability per example, a softmax for $K$ classes, giving a row of $K$ probabilities, or the identity for a numerical outcome (see [[activation-functions|Nonlinear Activation Functions]]). Computing every layer in turn, from the inputs to the output, is the **forward pass**. Processing all examples as rows of one matrix turns the work into a few matrix products per layer, which is how the network on this page and scikit-learn's both run.

## The loss

Training a multilayer perceptron chooses the weights and biases, collected into one long vector $\boldsymbol{\theta}$, to make a loss small on the training data. For two classes with labels $y_i \in \{0, 1\}$ and predicted probabilities $p_i$, the usual loss is the mean **cross-entropy**,

$$L(\boldsymbol{\theta}) = -\frac{1}{n}\sum_{i=1}^{n} \big[\,y_i \ln p_i + (1 - y_i) \ln (1 - p_i)\,\big],$$

the negative log-likelihood of [[logistic-regression|logistic regression]] divided by $n$. For $K$ classes it is $-\frac{1}{n}\sum_i \ln p_{i, y_i}$, the mean negative log of the probability given to the true class, and for a numerical outcome it is usually the mean squared error. [[cross-entropy-and-kl-divergence|Cross-Entropy and Kullback–Leibler Divergence]] explains the name cross-entropy and proves that this loss is an average negative log-likelihood. [[classification-loss-functions|Loss Functions for Classification]] and [[regression-loss-functions|Loss Functions for Regression]] discuss these criteria; James et al. (2021) use squared error for a numerical response (§10.1) and the cross-entropy for classes (§10.2), and Hastie et al. (2009, §11.4) the same pair. With a softmax output and the cross-entropy, Hastie et al. (2009, §11.4) note that the network "is exactly a linear logistic regression model in the hidden units": its output layer is the model of [[multinomial-and-softmax-regression|Multinomial and Softmax Regression]], with the last hidden layer's activations as its inputs.

## Gradient descent

A multilayer perceptron's loss has no closed-form minimum, and unlike the log-likelihood of logistic regression it is not convex, so it has multiple solutions (James et al., 2021, §10.7) and in Hastie et al.'s words possesses "many local minima" (2009, §11.5.5). Some of the multiplicity is exact: permuting the units of a hidden layer, together with their incoming and outgoing weights, leaves the function unchanged, so every solution comes with many equivalent copies (Worked problem 3 proves this and gives a lower bound on their number). Because the solution found depends on the starting weights, Hastie et al. (2009, §11.5.5) advise trying several random starts, suggest that averaging the predictions of the resulting networks is probably better than keeping the one with the lowest error, and name bagging as another approach; [[bagging|Bagging]] shows when such averages help.

Networks are fitted by **gradient descent**. The gradient $\nabla L(\boldsymbol{\theta})$, the vector of partial derivatives of the loss with respect to every parameter, points in the direction in which the loss increases fastest. A small step the other way,

$$\boldsymbol{\theta} \leftarrow \boldsymbol{\theta} - \eta\, \nabla L(\boldsymbol{\theta}),$$

decreases the loss if the **learning rate** $\eta$ is small enough (James et al., 2021, eq. 10.27). Repeated, the steps descend until the gradient is nearly zero, at a minimum or a flat region. Too small a learning rate makes progress slow; too large a one overshoots and can diverge: in [[activation-functions|Nonlinear Activation Functions]], at learning rate 1.0, half of the 30 three-layer ReLU networks diverged.

Computing the exact gradient needs a pass over all $n$ examples. **Stochastic gradient descent** instead estimates it from a small random **minibatch** of examples, takes a step, and moves on to the next minibatch; one pass through the whole training set in minibatches is an **epoch** (James et al., 2021, §10.7.2). The steps are noisier but far cheaper, so many more of them can be taken. The network on this page uses minibatches of 32, shuffled afresh each epoch, and a fixed learning rate. Refinements such as momentum and the Adam optimizer adapt the step to the history of the gradients; scikit-learn's `MLPClassifier` uses Adam by default, and [[bigram-language-model|The Bigram Language Model]] trains with Adam in PyTorch.

## Backpropagation

Gradient descent on a multilayer perceptron needs the derivative of the loss with respect to every weight in every layer, and the obvious way to get them is too slow. A central finite difference, described in the section on checking gradients, needs two forward passes per weight: for the 73,985-parameter network of the overfitting experiment in the section on early stopping, 147,970 forward passes for a single step. **Backpropagation** computes all of the derivatives with one pass backward through the network, using the chain rule and the quantities already stored by the forward pass. Rumelhart, Hinton and Williams (1986, p. 533) presented it as "a new learning procedure" that "repeatedly adjusts the weights of the connections in the network so as to minimize a measure of the difference between the actual output vector of the net and the desired output vector"; Hastie et al. (2009, bibliographic notes to Ch. 11, p. 415) credit the algorithm to Werbos (1974) and Parker (1985) as well as to Rumelhart, Hinton and Williams.

### One unit at a time

Backpropagation is two applications of the chain rule to one quantity per unit. Consider one example and a unit $j$ in layer $l$, with weighted sum $z_j^{(l)} = \sum_i a_i^{(l-1)} w_{ij}^{(l)} + b_j^{(l)}$ and activation $a_j^{(l)} = g(z_j^{(l)})$. Define the unit's **error**

$$\delta_j^{(l)} = \frac{\partial L}{\partial z_j^{(l)}},$$

how much the loss would change per unit change in the unit's weighted sum.

*From errors to weight gradients.* The weight $w_{ij}^{(l)}$ affects the loss only through $z_j^{(l)}$, and $\partial z_j^{(l)} / \partial w_{ij}^{(l)} = a_i^{(l-1)}$, so

$$\frac{\partial L}{\partial w_{ij}^{(l)}} = \delta_j^{(l)}\, a_i^{(l-1)}, \qquad \frac{\partial L}{\partial b_j^{(l)}} = \delta_j^{(l)}.$$

The gradient of a weight is the error at its destination times the activation at its source.

*From errors in one layer to errors in the layer below.* The weighted sum $z_i^{(l-1)}$ of unit $i$ in the layer below affects the loss through its activation $a_i^{(l-1)}$, which feeds every unit $j$ of layer $l$. Summing over those paths,

$$\delta_i^{(l-1)} = \sum_j \frac{\partial L}{\partial z_j^{(l)}}\,\frac{\partial z_j^{(l)}}{\partial a_i^{(l-1)}}\,\frac{\partial a_i^{(l-1)}}{\partial z_i^{(l-1)}} = \Big(\sum_j w_{ij}^{(l)}\,\delta_j^{(l)}\Big)\, g'\big(z_i^{(l-1)}\big).$$

Each unit's error is the weighted sum of the errors of the units it feeds, using the same weights as the forward pass but run backward, times the slope of its own activation. These are the **back-propagation equations** of Hastie et al. (2009, eq. 11.15), there written for one hidden layer and squared-error loss.

*At the output.* The recursion needs a starting point. For a sigmoid output with the cross-entropy loss, $L = -[y \ln p + (1 - y)\ln(1 - p)]$ with $p = \sigma(z)$, and since $\sigma'(z) = p(1 - p)$,

$$\delta^{(L)} = \frac{\partial L}{\partial p}\,\frac{\partial p}{\partial z} = \left(-\frac{y}{p} + \frac{1 - y}{1 - p}\right) p\,(1 - p) = p - y.$$

For a softmax output with the cross-entropy, the same cancellation gives the vector $\mathbf{p} - \mathbf{y}$, with $\mathbf{y}$ the one-hot vector of the true class ([[activation-functions|Nonlinear Activation Functions]] derives it), and for an identity output with the loss $\tfrac12(\hat{y} - y)^2$ the derivative is $\hat{y} - y$ directly. [[logistic-regression|Logistic Regression]] gives the sigmoid case as the gradient of its log-likelihood. In all three, the output error is prediction minus target.

### In matrix form

Backpropagation over a minibatch turns the one-unit equations into matrix products. For a minibatch of $n$ examples and the mean loss, let $\Delta^{(l)}$ be the $n \times n_l$ matrix of errors, row $i$ for example $i$. Then

$$\Delta^{(L)} = \tfrac{1}{n}\,(P - Y), \qquad \frac{\partial L}{\partial W^{(l)}} = A^{(l-1)\mathsf{T}}\,\Delta^{(l)}, \qquad \frac{\partial L}{\partial \mathbf{b}^{(l)}} = \Delta^{(l)\mathsf{T}}\,\mathbf{1},$$

$$\Delta^{(l-1)} = \big(\Delta^{(l)}\, W^{(l)\mathsf{T}}\big) \odot g'\big(Z^{(l-1)}\big),$$

where $P$ and $Y$ hold the predictions and targets, the factor $1/n$ comes from averaging the loss, the bias gradient sums each column of $\Delta^{(l)}$ over the examples, and $\odot$ multiplies entry by entry. The matrix $A^{(l-1)\mathsf{T}}\Delta^{(l)}$ has the shape of $W^{(l)}$, and its entry $(i, j)$ is $\sum_{\text{examples}} a_i^{(l-1)} \delta_j^{(l)}$, the one-unit formula summed over the minibatch.

The algorithm is therefore: run the forward pass, storing every $Z^{(l)}$ and $A^{(l)}$; compute $\Delta^{(L)}$ at the output; run the recursion down to layer 1, computing each layer's weight and bias gradients as its error matrix becomes available; then update all the weights with one gradient descent step. Each layer costs one matrix product forward and two backward (one for the weight gradient, one to pass the errors down), so the backward pass costs a small multiple of the forward pass whatever the number of weights.

**Misreading (the output layer is updated first).** Because the backward pass starts at the output, it is natural to think that the output weights change first and the input weights last. Only the computation runs in that order: the gradients near the output are computed first, but no weight changes until every gradient is known, and then one step updates all the layers together. The worked example on tumor 0 that follows computes all nine gradients from the same starting weights before taking its step.

### Worked by hand

The backward pass can be followed number by number on a network small enough to draw. Take a network with two inputs, two ReLU hidden units and a sigmoid output, and one example: tumor 0 of the breast cancer data (Wolberg, Mangasarian, Street and Street, 1993), malignant, so $y = 1$, with its mean radius and mean texture standardized over all 569 tumors, $\mathbf{x} = (1.0971, -2.0733)$. The weights are chosen by hand: hidden unit 1 has weights 1 and 0.5 from the two inputs and bias 0; hidden unit 2 has weights −0.5 and 1 and bias −1; the output has weights 1.5 and −2 from the hidden units and bias −0.5.

**Forward.** The hidden weighted sums are

$$z_1 = 1(1.0971) + 0.5(-2.0733) + 0 = 0.0604, \qquad z_2 = -0.5(1.0971) + 1(-2.0733) - 1 = -3.6219.$$

The ReLU passes the first and zeroes the second: $a_1 = 0.0604$, $a_2 = 0$. The output's weighted sum is $z = 1.5(0.0604) - 2(0) - 0.5 = -0.4094$, so $p = \sigma(-0.4094) = 0.3991$, and the loss is $-\ln 0.3991 = 0.9187$. The network gives this malignant tumor a 40% chance of malignancy.

**Backward.** The output error is $\delta = p - y = -0.6009$. The output weights' gradients are this error times the hidden activations, $(-0.6009 \times 0.0604,\; -0.6009 \times 0) = (-0.0363, 0)$, and the output bias's is −0.6009. The hidden errors are the output error times the output weights times the ReLU slopes, which are 1 for the active unit and 0 for the inactive one:

$$\delta_1 = 1.5 \times (-0.6009) \times 1 = -0.9014, \qquad \delta_2 = -2 \times (-0.6009) \times 0 = 0.$$

The hidden weights' gradients are these errors times the inputs: for hidden unit 1, $(1.0971 \times -0.9014,\; -2.0733 \times -0.9014) = (-0.9889, 1.8689)$, and bias gradient −0.9014; for hidden unit 2, all zero. A negative gradient means increasing the weight lowers the loss, so the step will raise the weight from radius to unit 1 and lower the weight from texture, both of which raise $z_1$ for this smooth, large tumor, and raise the output weight from unit 1. Hidden unit 2 is off for this tumor and gets no gradient from it at all: a ReLU unit learns only from the examples that activate it.

{{figure: hand-network.svg | The 2-2-1 network on tumor 0. Forward values are in white: hidden unit 1 is barely active, hidden unit 2 is switched off by its ReLU, and the output gives probability 0.3991 to a malignant tumor. Backward errors δ = ∂L/∂z are in yellow: the output's error p − y flows back through the weight 1.5 to hidden unit 1, and nothing flows to hidden unit 2.}}

A single gradient step with learning rate 0.5 changes the prediction for this tumor from 0.3991 to 0.9871 and the loss from 0.9187 to 0.0129 (Worked problem 1 carries the step through). A learning rate that large on a single example is only for illustration; in training, each step averages the gradient over a minibatch, and the many tumors pull the weights in different directions.

## Checking the gradients

A backpropagation implementation with a mistake in it often still trains, slowly or badly, so its gradients should be checked against a definition that is hard to get wrong. The **central finite difference** perturbs one parameter $\theta_k$ by a small $h$ in each direction and measures the change in the loss,

$$\frac{\partial L}{\partial \theta_k} \approx \frac{L(\theta_k + h) - L(\theta_k - h)}{2h},$$

with an error proportional to $h^2$. It needs two forward passes per parameter, far too slow for training but fine for a check on a small network. For the hand-worked example, with $h = 10^{-6}$ in double precision, the nine backpropagated gradients agree with the finite differences to within $1.3 \times 10^{-10}$. For the NumPy network code used in this page's experiments, checked on 20 tumors and on 20 wines:

| Network | Parameters | Largest absolute difference | Relative difference |
|---|---|---|---|
| 30-8-4-1, tanh | 289 | $9.3 \times 10^{-11}$ | $1.8 \times 10^{-10}$ |
| 30-8-4-1, ReLU | 289 | $1.2 \times 10^{-10}$ | $1.6 \times 10^{-10}$ |
| 13-8-3 softmax, tanh | 139 | $2.8 \times 10^{-10}$ | $4.4 \times 10^{-10}$ |

The relative difference is the largest absolute difference divided by the sum of the largest gradient sizes from the two methods. Agreement to about ten digits is what rounding allows with this $h$; an error in the code typically shows up as a disagreement in the first or second digit of some gradients. For ReLU networks, a check can fail spuriously if a weighted sum lies within $h$ of zero, where the function has a kink.

## Starting values

The starting weights of a multilayer perceptron must be different random values. If every hidden unit in a layer starts with the same weights, every unit computes the same output, receives the same error, and gets the same update, so the units stay identical forever and the layer acts as one unit (Worked problem 3 proves it). A 30-16-1 tanh network with every weight started at 0.05 was trained for 200 epochs on the breast cancer data: at the end, the largest difference between any two hidden units' weights was exactly zero, and a network with a single hidden unit, carrying the sum of the sixteen output weights, gave the same predictions to within $7 \times 10^{-16}$. Starting all weights at zero is worse still for ReLU units: every hidden weighted sum is zero, the ReLU's slope there is taken as zero, and the hidden layer's gradient is exactly zero, so it never moves. Hastie et al. (2009, §11.5.1) note both points: exact zero weights give "zero derivatives and perfect symmetry, and the algorithm never moves", while starting with large weights "often leads to poor solutions." They recommend random values near zero, so that sigmoid-like units start in their nearly linear range and the network starts close to a linear model and becomes nonlinear as the weights grow. How near zero matters more as networks deepen: [[activation-functions|Nonlinear Activation Functions]] measures the effect in ten-layer networks and shows how the Glorot and He initializations, which the NumPy network on this page uses, keep signals at a usable scale.

The inputs should be standardized for a related reason. The scale of the inputs sets the effective scale of the first layer's weights, and with inputs of mean zero and standard deviation one, a single range of starting weights suits every input (Hastie et al., 2009, §11.5.3). The breast cancer measurements range from values below 0.03 (the standard error of the fractal dimension) to areas above 4,000; unstandardized, a few large inputs would dominate every weighted sum.

## A network from scratch

The NumPy network used in the experiments on this page is about 110 lines of NumPy, not counting comments and docstrings, in `tools/experiments/data-science/nnet.py` in the site's repository. Its core is the forward pass, the backward pass and the training loop:

```python
import numpy as np

def forward(params, X, g):
    A, Z = [X], []
    for l, (W, b) in enumerate(zip(params["W"], params["b"])):
        Z.append(A[-1] @ W + b)
        if l < len(params["W"]) - 1:
            A.append(g(Z[-1]))
    P = 1 / (1 + np.exp(-Z[-1]))         # sigmoid output (two classes)
    return P, A, Z

def backward(params, A, Z, P, y, g_prime):
    n = len(y)
    D = (P - y.reshape(-1, 1)) / n       # output errors, mean loss
    grads_W, grads_b = [], []
    for l in reversed(range(len(params["W"]))):
        grads_W.insert(0, A[l].T @ D)
        grads_b.insert(0, D.sum(axis=0))
        if l > 0:
            D = (D @ params["W"][l].T) * g_prime(Z[l - 1])
    return grads_W, grads_b

def train(params, X, y, g, g_prime, lr=0.05, epochs=100, batch=32, seed=0):
    rng = np.random.default_rng(seed)
    for _ in range(epochs):
        order = rng.permutation(len(y))
        for start in range(0, len(y), batch):
            idx = order[start:start + batch]
            P, A, Z = forward(params, X[idx], g)
            gW, gb = backward(params, A, Z, P, y[idx], g_prime)
            for l in range(len(gW)):
                params["W"][l] -= lr * gW[l]
                params["b"][l] -= lr * gb[l]
    return params
```

The version in the repository adds a softmax output for more than two classes, a numerically stable sigmoid, the initialization schemes, and early stopping: after each epoch it computes the loss on a separate validation set, keeps a copy of the weights from the epoch with the lowest validation loss, stops when that loss has not improved for a set number of epochs (the **patience**), and returns the copy.

The comparisons on two moons, on breast cancer and wine, and in the overfitting experiment form one family of fourteen paired tests, declared after the results were known: four on two moons, eight on breast cancer and wine, two in the overfitting experiment. Each p-value is reported unadjusted and, where it matters, after Holm's correction within that family.

### Where hidden layers help: two moons

On the two-moons problem a hidden layer of eight units beat logistic regression on every dataset. For each of 30 seeds, 200 training points, 200 validation points and 5,000 test points were drawn from `make_moons` with noise 0.25. Logistic regression (no penalty) was fitted to the training points, and networks with one hidden layer of 2, 8 or 64 ReLU units were trained by minibatch gradient descent (learning rate 0.1, He initialization), with early stopping on the validation points (patience 100 epochs, at most 3,000).

| Model | Test accuracy: median (IQR) |
|---|---|
| Logistic regression | 0.8614 (0.8584–0.8626) |
| Network, 2 hidden units | 0.8640 (0.8587–0.8731) |
| Network, 8 hidden units | 0.9358 (0.9328–0.9395) |
| Network, 64 hidden units | 0.9359 (0.9326–0.9375) |

{{figure: moons-boundaries.svg | Decision boundaries on the first of the 30 two-moons datasets, with the 200 training points; the titles give that dataset's test accuracy and the median over all 30. Logistic regression draws a line. Two ReLU units can bend it only where a unit switches on, and here they barely bend it at all (0.858 for both). Eight units fold the boundary around the tips of the crescents; sixty-four give a similar, somewhat smoother fold.}}

The datasets are independent draws, so each comparison is a paired t-test on the test accuracies with the dataset as the unit. Eight hidden units were more accurate than logistic regression on all 30 datasets, by 0.0708 on average, and more accurate than two units on 29 (both Holm-adjusted $p < 0.001$ in the page's family of fourteen tests). Two units were above logistic regression on 20 datasets, below on 8 and tied on 2, with a median above it but a mean below it by 0.0065, because one two-unit network ended at 0.4978, about the accuracy of guessing (without that dataset the mean difference is +0.0058); the difference is not significant (unadjusted $p = 0.60$, Holm-adjusted 1). Sixty-four units (257 parameters) against eight (33) were below on 17 datasets, above on 11 and tied on 2, a mean difference of 0.0044 that is not significant ($p = 0.18$, Holm-adjusted 1). The mean is pulled by the two datasets on which the 8-unit network ended lowest, at 0.8658 and 0.8736, near logistic regression's level; on those two, sixty-four units were ahead by 0.0636 and 0.0690, and without them the mean difference is −0.0001. The script does not record why those three small networks ended so low.

Two units are too few for a reason that can be counted. Each hidden ReLU unit switches on along a line in the plane, and inside each region cut out by those lines the network computes an affine function, so its boundary there is straight. Two units cut the plane into at most four regions, so the boundary has at most four straight pieces; eight lines cut it into as many as $1 + 8 + 28 = 37$. That sixty-four units lost no significant accuracy to eight on 200 points is, on the site's reading, the work of early stopping on the validation points; this experiment did not train them without it.

### Where they do not: breast cancer and wine

On the breast cancer and wine data, neither logistic regression nor scikit-learn's network differed significantly from the NumPy network. The breast cancer data have 569 tumors and 30 measurements. In each of 30 splits (seeds 0 to 29), the tumors were divided at random, stratified by diagnosis, into 341 for training, 114 for validation and 114 for testing, and standardized using the training part. Three models were fitted to the training part: the NumPy network with one hidden layer of 16 ReLU units (513 parameters; learning rate 0.05, patience 50, at most 1,000 epochs, early stopping on the validation part); logistic regression with scikit-learn's default L2 penalty; and scikit-learn's `MLPClassifier` with one hidden layer of 16 units, up to 1,000 epochs, and its other settings at their defaults in scikit-learn 1.6.1 (ReLU, the Adam optimizer, an L2 penalty of 0.0001, and stopping when the training loss stops improving). The NumPy network kept the weights of a median epoch 73 (IQR 48 to 140), the epoch of lowest validation loss; in 29 of the 30 splits training ran 50 epochs past it before stopping, and in the other (best epoch 990) the limit of 1,000 epochs came first.

| Model | Test accuracy: median (IQR) | Test log loss: median (IQR) |
|---|---|---|
| NumPy network, 30-16-1 | 0.9649 (0.9561–0.9803) | 0.0858 (0.0693–0.1166) |
| Logistic regression | 0.9737 (0.9649–0.9825) | 0.0764 (0.0680–0.1050) |
| scikit-learn `MLPClassifier`, 16 units | 0.9737 (0.9649–0.9803) | 0.0763 (0.0606–0.1206) |

The 30 splits reuse the same 569 tumors, so their results are not independent, and a plain paired t-test across splits would overstate the evidence. The comparisons use the corrected resampled t-test of Nadeau and Bengio (2000, §3), which multiplies the variance of the 30 differences by $1/30 + 114/341$ (the test part over the training part) in place of the plain test's $1/30$, to allow for the overlap; the authors note that this correction can overestimate or underestimate the variance, so the p-values are approximate. [[bias-variance-tradeoff|The Bias-Variance Tradeoff]] uses the same test. Compared split by split with the NumPy network, logistic regression was more accurate in 13 splits, less accurate in 8 and tied in 9 ($p = 0.64$), and had lower log loss in 20 of the 30, by a median of 0.0084 and a mean of 0.0081 ($p = 0.53$). scikit-learn's network was more accurate in 15, less in 7 and tied in 8 ($p = 0.58$), with lower log loss in 17, by a mean of 0.0095 ($p = 0.52$). All four Holm-adjusted p-values in the page's family of fourteen tests, declared after the results were known, are 1. On 114 test tumors, one tumor is 0.9 percentage points of accuracy. Whether a weight-decay penalty chosen on the validation part would close the NumPy network's slightly higher median log loss was not measured here.

The wine data (Aeberhard and Forina, 1992) have 178 wines, 13 chemical measurements and three cultivars, so the network ends in a softmax over three outputs (13-16-3, 275 parameters). With 106 wines for training, 36 for validation and 36 for testing in each split, all three models had a median test accuracy of 0.9722 (IQR 0.9722 to 1.0000), one wrong wine in 36. Logistic regression and the NumPy network tied on accuracy in 19 of the 30 splits, logistic regression ahead in 8 and behind in 3; scikit-learn's network tied in 18, ahead in 7 and behind in 5. The median test log losses were 0.0747 for the NumPy network, 0.0686 for logistic regression and 0.0654 for scikit-learn's network. Logistic regression's log loss was lower than the network's in 17 splits, by a median of 0.0081 and a mean of 0.0242, the mean larger because of a few large differences; scikit-learn's network's was lower in 17. With the corrected test (variance factor $1/30 + 36/106$), none of the four differences is significant (unadjusted $p$ = 0.63 and 0.64 for logistic regression's accuracy and log loss, 0.82 and 0.66 for scikit-learn's network; all Holm-adjusted 1 in the family of fourteen).

These outcomes fit a property of the two datasets: both are linearly separable. A linear program finds a hyperplane that separates all 569 tumors in their 30 measurements without error, so every training part of every split is separable too, as [[single-layer-perceptron|The Single-Layer Perceptron]] found for its own 30 training sets; the same check finds each wine cultivar separable from the other two in all 178 wines. A linear boundary therefore already makes no training errors, and the site's reading is that a hidden layer had no bias to remove and could add only variance; no experiment here isolates that cause. Separability does not make logistic regression perfect: its median test accuracy was 0.9737, so what limits it on these tumors is estimating the boundary from 341 of them, not the boundary's shape. The two-moons problem is the opposite case: ample data from a boundary that no line can follow.

## Overfitting and early stopping

A multilayer perceptron with enough units can fit its training data almost perfectly, noise included, which is the high-variance end of the [[bias-variance-tradeoff|bias-variance tradeoff]]. To see it, a much larger network, 30-256-256-1 with 73,985 parameters, more than 200 for each of the 341 training tumors, was trained on the same 30 breast cancer splits for 1,000 epochs without stopping (learning rate 0.05, minibatches of 32, He initialization), recording the loss on the training and validation parts after every epoch.

{{figure: loss-curves.svg | Training and validation cross-entropy for the 30-256-256-1 network on the first breast cancer split, both axes logarithmic. The two fall together for about ten epochs. The training loss then keeps falling toward zero, while the validation loss levels off, reaches its minimum at epoch 38 and creeps upward for the rest of the run.}}

On the first split, the validation loss reached its lowest value, 0.0423, at epoch 38, when the training loss was 0.0165; by epoch 1,000 the training loss was 0.0002 and the validation loss had risen to 0.0515. The two curves read as a diagnosis: while both fall, more training helps; once the validation curve turns up while the training curve keeps falling, further epochs fit the training tumors and not the population. Hastie et al. (2009, §11.5.2) recommend a validation set for deciding when to stop, "since we expect the validation error to start increasing." Over the 30 splits:

| Quantity | At the epoch of lowest validation loss | At epoch 1,000 |
|---|---|---|
| Epoch | median 23.5 (IQR 12.3–42.5) | 1,000 |
| Training loss | | 0.0002 (0.0002–0.0003) |
| Validation loss | 0.0709 (0.0414–0.1091) | 0.1446 (0.0587–0.2531) |
| Test log loss | 0.0840 (0.0602–0.1153) | 0.1430 (0.0808–0.1933) |
| Test accuracy | 0.9737 (0.9649–0.9803) | 0.9649 (0.9561–0.9737) |

The test log loss was higher at the end than at the best validation epoch in 25 of the 30 splits, by a median of 0.0509 and a mean of 0.0581. The corrected resampled t-test, which allows for the splits sharing tumors (variance factor $1/30 + 114/341$), does not find the rise significant (unadjusted $p = 0.12$, Holm-adjusted 1 in the page's family of fourteen); a plain paired t-test, which ignores the overlap, gives $p < 0.001$ and overstates the evidence. Test accuracy changed much less: it was higher at the end in 7 splits, lower in 8 and the same in 15 ($p = 0.75$). In these splits, then, the change showed in the probabilities and hardly in the decisions. The log loss of a single tumor, $-\ln p$ for the probability given to its true class, grows without bound as that probability falls to zero, so a few confident mistakes can raise it while the count of mistakes stays the same; that this is what happened here is the site's reading, since the script does not record the per-tumor probabilities. Accuracy alone would have shown almost none of the change.

**Early stopping** trains while watching a validation loss and keeps the weights from the epoch where it was lowest. Hastie et al. (2009, §11.5.2) note that in early developments of neural networks an early stopping rule was used, "either by design or by accident", to avoid overfitting, and that since training starts from nearly linear small weights, stopping early "has the effect of shrinking the final model toward a linear model." The stopping epoch is chosen on the validation data, which makes the validation loss at that epoch an optimistic estimate, the winner's curse described in [[training-validation-and-test-sets|Training, Validation, and Test Sets]]; that is why the table judges the result on test data that played no part in the choice. The other common remedies limit the weights directly. **Weight decay** adds a penalty $\lambda \sum w^2$ to the loss, the network analogue of ridge regression (Hastie et al., 2009, §11.5.2), which [[ridge-and-lasso-regression|Ridge and Lasso Regression]] derives for linear models, and is the `alpha` parameter of scikit-learn's networks. **Dropout** sets the activations of a random fraction of the units in a layer to zero, afresh each time a training example is processed, which James et al. (2021, §10.7.3) say "prevents nodes from becoming over-specialized"; [[scaling-the-shakespeare-gpt|Scaling the Shakespeare GPT]] applies it in a transformer. Reducing the number of units or layers lowers the capacity to overfit, as for any model.

**Misreading (a smaller learning rate prevents overfitting).** A smaller learning rate makes each step smaller, so with a fixed number of epochs the weights travel less far from their nearly linear start, which acts like stopping earlier. For small rates the weights follow approximately the same path more slowly (exactly so only in the limit of very small steps; minibatch noise makes the paths differ), so on this reasoning a smaller rate delays overfitting rather than preventing it. The reasoning is the site's, and this page did not measure it.

## Universal approximation

A network with one hidden layer can approximate any continuous function on a closed and bounded set of inputs as closely as desired, given enough units. Cybenko (1989) proved this for the unit cube. In his Theorem 2, for any continuous sigmoidal activation $\sigma$ (one that tends to 1 as its input goes to $+\infty$ and to 0 as it goes to $-\infty$), sums of the form

$$G(\mathbf{x}) = \sum_{j=1}^{N} \alpha_j\, \sigma(\mathbf{y}_j^{\mathsf{T}}\mathbf{x} + \theta_j)$$

are dense in the continuous functions on $[0, 1]^p$: for any continuous $f$ and any $\varepsilon > 0$ there is such a sum with $|G(\mathbf{x}) - f(\mathbf{x})| < \varepsilon$ for every $\mathbf{x}$ in the cube. That sum is exactly a network with one hidden layer of $N$ sigmoid units and a linear output. Hornik, Stinchcombe and White (1989) obtained related results at about the same time. Hornik (1991) extended the result to any continuous, bounded and nonconstant activation, on any compact set of inputs (and, for approximation in $L^p$ norms rather than uniformly, to any bounded and nonconstant one), and Leshno, Lin, Pinkus and Schocken (1993) gave the cleanest condition: a network with a locally bounded, piecewise continuous activation can approximate any continuous function "if and only if the network's activation function is not a polynomial." ReLU qualifies. The same paper stresses that the bias terms are needed; without them the result fails.

For ReLU units in one dimension, an approximation can be written down directly. The function

$$f_N(x) = f(0) + \sum_{j=0}^{N-1} c_j \max(0,\; x - j/N)$$

is piecewise linear with a bend at each knot $j/N$, and choosing $c_0$ as the slope of the first piece and each later $c_j$ as the change of slope at knot $j/N$ makes it pass through $f$ at all $N + 1$ knots. It is a network with one hidden layer of $N$ ReLU units with input weight 1 and biases $-j/N$. For $f(x) = \sin(2\pi x)$ on $[0, 1]$, with the largest error measured on a grid of 100,001 points:

| Hidden units $N$ | 2 | 4 | 8 | 16 | 32 | 64 |
|---|---|---|---|---|---|---|
| Largest error | 1.0000 | 0.2105 | 0.0704 | 0.0188 | 0.0048 | 0.0012 |

(With $N = 2$ every knot falls on a zero of the sine, so the network is identically zero, and the error is the sine's full height.) The error falls by about four each time $N$ doubles, as the standard bound for linear interpolation, $\max|f''|/(8N^2) = (2\pi)^2/(8N^2)$, predicts (Worked problem 2 derives it); at $N = 64$ the two agree to three decimal places.

{{figure: relu-approximation.svg | Networks of 4 and 16 ReLU units built to pass through sin(2πx) (dashed) at equally spaced knots (dots). Each unit adds one bend. Four units give a zigzag with largest error 0.211; sixteen follow the curve to within 0.019.}}

The theorem is often quoted as if it explained why networks work, and it promises much less than that. It is a statement about existence. It does not say how many hidden units are needed; Cybenko himself wrote that "we suspect quite strongly that the overwhelming majority of approximation problems will require astronomical numbers of terms," because of the curse of dimensionality. The ReLU construction for the sine suggests why, for constructions of this kind: a grid of knots fine enough to follow a function in one dimension needs $N$ units, and a grid of the same spacing in $p$ dimensions has $N^p$ cells, each needing its own piece. It does not say that gradient descent will find the approximating weights from a random start. And it says nothing about learning from data: a network flexible enough to represent any function is flexible enough to represent the noise in a finite sample, as the 73,985-parameter network did on the breast cancer data, where its median training loss fell to 0.0002 by epoch 1,000 while its median validation loss rose from 0.0709 at its lowest to 0.1446. Why large networks that fit their training data exactly can still predict well is a question the classical generalization bounds do not answer either ([[uniform-convergence|Why Classical Bounds Do Not Explain Deep Networks]]); the Library's note on [[superposition-memorization-and-double-descent|Superposition, Memorization, and Double Descent]] describes one study of how a small network moves from memorizing to generalizing as its training set grows. Whether test loss on the breast cancer tumors rises and falls again as a single hidden layer widens without early stopping was not measured here. James et al. (2021, §10.2) add that one large hidden layer can approximate most functions in theory, but "the learning task of discovering a good solution is made much easier with multiple layers each of modest size"; this page did not test that claim, for instance by comparing networks of one, two and three hidden layers with equal numbers of parameters on the two moons.

## Terms used on this page

- **Multilayer perceptron (MLP)**: a feed-forward network with one or more hidden layers of units, each applying a nonlinear activation to a weighted sum of the layer before.
- **Forward pass**: computing every layer's weighted sums and activations in turn, from the inputs to the output.
- **Cross-entropy**: the mean negative log of the probability a model gives to the true class; the loss used for classification here.
- **Gradient descent**: repeated small steps against the gradient of the loss; the step size is the **learning rate**.
- **Stochastic gradient descent, minibatch, epoch**: gradient steps estimated from small random subsets (minibatches) of the training data; one pass through all of it is an epoch.
- **Backpropagation**: computing the gradient of the loss with respect to every weight by passing errors backward through the network with the chain rule.
- **Error of a unit** ($\delta$): the derivative of the loss with respect to the unit's weighted sum.
- **Central finite difference**: the change in the loss when one parameter moves by $\pm h$, divided by $2h$; used to check backpropagated gradients.
- **Early stopping, patience**: keeping the weights from the epoch of lowest validation loss, and stopping once that loss has not improved for a set number of epochs, the patience.
- **Weight decay**: a penalty on the sum of squared weights, added to the loss.
- **Dropout**: setting a random fraction of a layer's activations to zero at each training step.
- **Corrected resampled t-test**: Nadeau and Bengio's test of a mean difference over repeated random splits of one dataset, which enlarges the variance to allow for the overlap between splits.
- **Holm's correction**: a step-down adjustment of the p-values of a family of tests that keeps the chance of any false rejection in the family at or below the chosen level.

## Worked problems

The script asserts every number in these problems.

**Problem 1 (the gradient step on tumor 0, carried through).** Apply one gradient descent step with learning rate 0.5 to the hand-worked 2-2-1 network, and recompute the forward pass to confirm the new prediction of 0.9871.

*Solution.* Each parameter moves by $-0.5$ times its gradient. Hidden unit 1's weights become $1 - 0.5(-0.9889) = 1.4945$ and $0.5 - 0.5(1.8689) = -0.4345$, and its bias $0 - 0.5(-0.9014) = 0.4507$. Hidden unit 2 had zero gradients and keeps its weights $(-0.5, 1)$ and bias $-1$. The output weights become $1.5 - 0.5(-0.0363) = 1.5181$ and $-2$ (unchanged, its gradient was 0), and the output bias $-0.5 - 0.5(-0.6009) = -0.1995$. Forward again:

$$z_1 = 1.4945(1.0971) - 0.4345(-2.0733) + 0.4507 = 2.9910, \qquad z_2 = -3.6219 \text{ (unchanged)},$$

so $a_1 = 2.9910$ and $a_2 = 0$, and the output's weighted sum is $1.5181 \times 2.9910 - 0.1995 = 4.3413$, giving $p = \sigma(4.3413) = 0.9871$ and loss $-\ln 0.9871 = 0.0129$. (The intermediate values are rounded for display; the script carries full precision.) Most of the gain came through hidden unit 1, whose weighted sum rose from 0.0604 to 2.9910: its own weights moved in the direction that raises $z_1$ for this tumor, and its bias rose too. The step is large because the gradient is large: the output error $p - y = -0.6009$ is a confident mistake, and the cross-entropy passes it back undiminished. Hidden unit 2 stays off for this tumor, and nothing in this step can turn it on.

**Problem 2 (the error of the ReLU interpolant).** Prove the bound $\max|f''|/(8N^2)$ for the linear interpolant on knots spaced $h = 1/N$ apart, and compare it with the errors in the table.

*Solution.* Fix one interval $[a, a + h]$ and a point $x$ strictly inside it. Let $L$ be the line through $(a, f(a))$ and $(a + h, f(a + h))$, and $e(t) = f(t) - L(t)$, which vanishes at both ends. Define

$$G(t) = e(t) - e(x)\,\frac{(t - a)(t - a - h)}{(x - a)(x - a - h)}.$$

$G$ vanishes at $t = a$, $t = a + h$ and $t = x$. By Rolle's theorem $G'$ vanishes at a point between $a$ and $x$ and at another between $x$ and $a + h$, and by Rolle's theorem again $G''$ vanishes at some $\xi$ between them. Since $L'' = 0$ and the quadratic's second derivative is 2,

$$0 = G''(\xi) = f''(\xi) - \frac{2\,e(x)}{(x - a)(x - a - h)}, \qquad\text{so}\qquad e(x) = \frac{f''(\xi)}{2}\,(x - a)(x - a - h).$$

The product $(x - a)(a + h - x)$ is largest at the midpoint, where it equals $h^2/4$, so $|e(x)| \leq \max|f''|\,h^2/8$. For $f(x) = \sin(2\pi x)$, $\max|f''| = (2\pi)^2$ and $h = 1/N$, which gives the bound. Its values for $N = 2, 4, 8, 16, 32, 64$ are 1.2337, 0.3084, 0.0771, 0.0193, 0.0048 and 0.0012, against the measured errors 1.0000, 0.2105, 0.0704, 0.0188, 0.0048 and 0.0012. The bound is nearly attained once $N$ is large, because the sine's peak at $x = 1/4$ is then a knot (for $N = 4, 8, \ldots, 64$), and the two intervals beside it have their midpoints within $h/2$ of it, where $|f''|$ is nearly its maximum $(2\pi)^2$ and nearly constant across the short interval; for small $N$ the knots fall where $|f''|$ is far from its maximum. The bound needs $f''$ to exist and be bounded; it says nothing about a target with a corner between two knots.

**Problem 3 (symmetries of the weights).** Prove that a hidden layer started with identical units stays identical under gradient descent, and show that every 30-16-1 network shares its function with a very large number of other weight vectors.

*Solution.* *Identical units stay identical.* Suppose that in a network with one hidden layer, every hidden unit $j$ has the same incoming weights $\mathbf{w}_j = \mathbf{w}$, the same bias $b_j = b$ and the same outgoing weight $v_j = v$. Then for every example all hidden units have the same weighted sum $z_j = z$ and activation $a_j = g(z)$. Their errors are $\delta_j = v\,\delta^{\text{out}}\,g'(z)$, the same for every $j$, and their gradients, $\delta_j \mathbf{x}$ for the incoming weights, $\delta_j$ for the bias and $\delta^{\text{out}} a_j$ for the outgoing weight, are the same too, summed over any minibatch. One step therefore changes every unit by the same amount, and the units are identical again after it. By induction on the steps they are identical forever, and the layer computes what one unit with outgoing weight $16v$ would. That is the finding of the experiment in the section on starting values: after 200 epochs from all weights 0.05 the largest difference between units was exactly zero. The argument also needs the outgoing weights to start equal; random input weights alone break the symmetry.

*Equivalent weights.* Reordering the 16 hidden units, each carrying its incoming weights, bias and outgoing weight, changes no output, so a weight vector with no two hidden units equal has at least $16! = 20{,}922{,}789{,}888{,}000$ arrangements computing the same function. For tanh units there is more: since $\tanh(-z) = -\tanh(z)$, negating a unit's incoming weights, bias and outgoing weight also changes nothing, which gives at least $2^{16} \times 16!$, about $1.37 \times 10^{18}$, equivalent weight vectors when no two units are equal or opposite and none has all its weights zero. These are lower bounds: the page does not prove that there are no other equivalent weight vectors, and there can be others (a unit whose outgoing weight is zero may have any incoming weights). For ReLU units, $\operatorname{ReLU}(cz) = c\operatorname{ReLU}(z)$ for $c > 0$, so multiplying a unit's incoming weights and bias by $c$ and dividing its outgoing weight by $c$ changes nothing, and each solution lies on a continuum of equivalent ones. None of this is a failure of training: it means that a network's individual weights are not identifiable, and that only the function they compute can be compared between runs.

## Flexibility pays only where the boundary needs it

A hidden layer lets a network represent boundaries that no single unit can, and backpropagation makes the gradient for every weight cost a small multiple of a forward pass. On the data here, the extra flexibility helped where no line separates the classes (the two moons) and showed no significant gain on two datasets that are linearly separable; that separability is the reason is our reading, which no experiment here tests. On the two moons, whose boundary no line can follow, one hidden layer of eight ReLU units was more accurate than logistic regression on all 30 datasets. On the breast cancer and wine data, which a flat boundary already separates, neither logistic regression nor scikit-learn's network differed significantly from the NumPy network over 30 splits, and on the breast cancer data a 73,985-parameter network trained to epoch 1,000 without stopping had a higher test log loss than at its best validation epoch in 25 of 30 splits, a rise the test that allows for the splits' shared tumors does not find significant. The universal approximation theorem makes the same point from the other side: one hidden layer can approximate any continuous function on a compact set, and nothing in the theorem says that gradient descent will find it or that it will predict new data well. Representing a function, finding it by training, and generalizing from a sample are separate questions, and enough units guarantee only the first.

The multilayer perceptron is the base of more specialized networks. James et al. (2021) describe convolutional networks, whose filters reuse the same weights on every patch of an image (§10.3.1), and recurrent networks, which reuse the same weights at every step of a sequence (§10.5). [[assembling-the-transformer-block|Assembling the Transformer Block]] gives each position of a transformer a small network of its own and adds residual connections, which give the gradient an uninterrupted path to every earlier layer, and layer normalization, which keeps activations at a standard scale. The [[language-models-from-scratch|Language Models from Scratch]] collection builds a character-level GPT step by step in PyTorch, where `loss.backward()` computes the backward pass written out by hand here. What the MLP layers of a transformer compute is a question several of the Library's reading notes follow: [[a-mathematical-framework-for-transformer-circuits|A Mathematical Framework for Transformer Circuits]] studies transformers with the MLP layers removed, [[softmax-linear-units|Softmax Linear Units]] changes the MLP activation function and reports that more of the neurons become quickly interpretable, and [[towards-monosemanticity|Towards Monosemanticity]] trains sparse autoencoders on the 512-neuron MLP layer of a one-layer transformer and recovers features that humans and an automated judge find far more interpretable than the neurons. [[uniform-convergence|Why Classical Bounds Do Not Explain Deep Networks]] shows why the classical bounds cannot account for how well networks with more parameters than examples predict. [[neuroevolution|Neuroevolution]] trains networks without gradients, by evolving their weights and structure.

## In Python

scikit-learn's `MLPClassifier` and `MLPRegressor` implement the multilayer perceptron with backpropagation:

```python
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

data = load_breast_cancer()
X_train, X_test, y_train, y_test = train_test_split(
    data.data, data.target, test_size=0.2, stratify=data.target, random_state=0)

model = make_pipeline(
    StandardScaler(),
    MLPClassifier(hidden_layer_sizes=(16,), activation="relu", alpha=1e-4,
                  max_iter=1000, random_state=0))
model.fit(X_train, y_train)
print(model.score(X_test, y_test))          # 0.9649

mlp = model[-1]
print(mlp.n_iter_)                          # 391 epochs
print(mlp.loss_curve_[-1])                  # training loss after the last epoch
```

`hidden_layer_sizes` lists the sizes of the hidden layers only, so `(16,)` is one hidden layer of 16 units and `(16, 8)` two layers; the input and output sizes come from the data. `alpha` is the weight decay penalty. The standardization step sits inside the pipeline so that it is fitted on the training data only. By default the network trains until the training loss has failed to improve by at least `tol` (0.0001) for more than `n_iter_no_change` (10) epochs in a row, here after 391 epochs, a rule that looks only at the training data and so does nothing to prevent overfitting.

scikit-learn's own early stopping needs care. With `early_stopping=True`, it sets aside 10% of the training data, stratified by class, and stops when the score on it has not improved for more than `n_iter_no_change` epochs (10 by default), then restores the weights of the best epoch. That score is the validation **accuracy**, recorded in `validation_scores_`, not the validation loss, so it watches decisions rather than probabilities, and a rise in log loss like the one measured in the overfitting experiment can pass unnoticed. On a set of 46 tumors, accuracy also moves in coarse steps and can sit still for more than ten epochs while the network is still learning, especially with the small default learning rate of the Adam optimizer (0.001). On this one split, turning early stopping on with the other settings unchanged stopped training after 37 epochs at a test accuracy of 0.8772, against 0.9649 without it; with `n_iter_no_change=50` it ran 140 epochs and reached 0.9298. These three runs were not repeated over other splits or tested against each other. The early stopping in the site's NumPy network watches the validation loss, with a patience of 50 epochs, for this reason. (These defaults, the stratified validation split and the accuracy-based validation score were checked in the source code of scikit-learn 1.6.1, the version that computed the numbers, on 26 December 2026, and earlier against the scikit-learn 1.9.1 documentation on 23 November 2026.)

The numbers on this page, including the hand-worked pass, the gradient checks, the three comparisons and their paired tests, the overfitting experiment, the separability checks and the ReLU approximations, are computed by `tools/experiments/data-science/multilayer-perceptron.py` in the site's repository, using `tools/experiments/data-science/nnet.py`.

## References

- Aeberhard, S., and Forina, M. (1992). Wine [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5PC7J
- Cybenko, G. (1989). Approximation by superpositions of a sigmoidal function. *Mathematics of Control, Signals, and Systems*, 2(4), 303–314.
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. §§11.3–11.5. Consulted in the authors' corrected twelfth printing (January 2017).
- Hornik, K. (1991). Approximation capabilities of multilayer feedforward networks. *Neural Networks*, 4(2), 251–257.
- Hornik, K., Stinchcombe, M., and White, H. (1989). Multilayer feedforward networks are universal approximators. *Neural Networks*, 2(5), 359–366. Cited from Cybenko (1989) and Leshno et al. (1993).
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer. Ch. 10. Consulted in the authors' corrected printing of June 2023.
- Leshno, M., Lin, V. Ya., Pinkus, A., and Schocken, S. (1993). Multilayer feedforward networks with a nonpolynomial activation function can approximate any function. *Neural Networks*, 6(6), 861–867. Working-paper version, Stern School of Business IS-92-13, New York University (1992); the quoted abstract checked against the journal version.
- Nadeau, C., and Bengio, Y. (2000). Inference for the generalization error. In *Advances in Neural Information Processing Systems 12 (NIPS 1999)*. https://proceedings.neurips.cc/paper_files/paper/1999/hash/7d12b66d3df6af8d429c1a357d8b9e1a-Abstract.html
- Parker, D. B. (1985). *Learning Logic*. Technical Report TR-87, MIT Center for Research in Computational Economics and Management Science. Cited from Hastie, Tibshirani and Friedman (2009, bibliographic notes to Ch. 11).
- Rumelhart, D. E., Hinton, G. E., and Williams, R. J. (1986). Learning representations by back-propagating errors. *Nature*, 323, 533–536.
- scikit-learn developers (2025). MLPClassifier. *scikit-learn 1.6.1*, `sklearn/neural_network/_multilayer_perceptron.py`. Source code and docstring read in the installed package on 26 December 2026.
- scikit-learn developers (2026). MLPClassifier. *scikit-learn 1.9.1 documentation*. https://scikit-learn.org/stable/modules/generated/sklearn.neural_network.MLPClassifier.html (checked 23 November 2026).
- Werbos, P. J. (1974). *Beyond Regression: New Tools for Prediction and Analysis in the Behavioral Sciences*. PhD thesis, Harvard University. Cited from Hastie, Tibshirani and Friedman (2009, bibliographic notes to Ch. 11).
- Wolberg, W., Mangasarian, O., Street, N., and Street, W. (1993). Breast Cancer Wisconsin (Diagnostic) [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5DW2B
