---
title: Nonlinear Activation Functions
summary: The functions that neural network units apply to their weighted sums, and what their derivatives do to training. The step, sigmoid, tanh, ReLU, leaky ReLU, GELU and softmax with their derivatives; vanishing gradients derived from the chain rule and measured layer by layer in a ten-layer network on the breast cancer data, where sigmoid units learn nothing in 50 epochs; the Glorot and He initializations and the variance recursion behind them; dying ReLUs at a learning rate that is too large, and what a leak does and does not change; softmax computed stably, with its Jacobian and the cross-entropy gradient; and which function to use where.
tags: data science, neural networks, activation functions, sigmoid, ReLU, GELU, softmax, vanishing gradients
parent: artificial-neural-networks
---
An activation function is the fixed nonlinear function a unit applies to its weighted sum. Of the seven functions' derivatives derived here, the sigmoid's never exceeds 0.25, and the gradient of the cross-entropy through a softmax is the predicted probabilities minus the one-hot target. In a network with ten hidden layers of 64 units on the 569 Wisconsin breast tumors (30 seeds, 50 epochs of minibatch gradient descent), sigmoid units with Glorot's initialization shrank the gradient about 3.9-fold per layer at initialization, and none of their runs ended below the loss of predicting the base rate (median 0.6609 against 0.6603). Tanh with Glorot's initialization and ReLU with He's reached medians of 0.0020 and 0.0003, below the sigmoid's at every seed (sign tests, Holm-adjusted $p < 10^{-7}$). At learning rate 1.0, a layer of dead units froze 5 of 30 three-layer ReLU networks; with leaky ReLU none froze (not significant), and those five seeds diverged instead. Limits: one dataset, training loss only, plain gradient descent; GELU was not trained.

Two networks are trained on the same breast cancer data, 569 tumors described by 30 standardized measurements of their cell nuclei (Wolberg, Mangasarian, Street and Street, 1993). Both have ten hidden layers of 64 units and one output unit that gives the probability of malignancy. Both are trained by the same stochastic gradient descent for 50 passes through the data, from 30 random starts each. They differ in the function each hidden unit applies to its weighted sum, with the starting weights scaled to suit it. With the sigmoid function, the median training loss after 50 epochs is 0.6609, slightly above the 0.6603 achieved by ignoring the measurements and predicting the overall rate of malignancy, 37.3%, for every tumor: it has learned nothing. With the rectified linear function, $\max(0, z)$, it is 0.0003. Over the 30 starts, the middle half of the sigmoid runs ended between 0.6605 and 0.6614, and the middle half of the ReLU runs between 0.0002 and 0.0004.

That function is the **activation function**, $g$ in the neuron $a = g(\mathbf{w}^{\mathsf{T}}\mathbf{x} + b)$ of [[introduction-to-neural-networks|Introduction to Artificial Neural Networks]]. It has two jobs. It must be nonlinear, or a network of any depth collapses into a single linear model, as the introduction proves. And because networks are trained by gradient descent, with gradients computed by the chain rule through every layer, its derivative must carry a usable signal back. In the two networks above, the sigmoid's derivative is at most 0.25 and ReLU's is 1 wherever the unit is active, and the gradient that reaches the first of ten layers has been multiplied by such a factor at each layer above it.

This page assumes the neuron, layers and the collapse of stacked linear layers from [[introduction-to-neural-networks|Introduction to Artificial Neural Networks]], the step unit and its learning rule from [[single-layer-perceptron|The Single-Layer Perceptron]], and the sigmoid link and cross-entropy of [[logistic-regression|Logistic Regression]] and [[classification-loss-functions|Loss Functions for Classification]]. It is the site's home of the activation functions and their derivatives, of vanishing gradients and the variance recursion behind the Glorot and He initializations, of dead ReLU units, and of the softmax's derivative; [[multilayer-perceptron|The Multilayer Perceptron]] is the home of backpropagation. The page follows Glorot and Bengio (2010), He, Zhang, Ren and Sun (2015, §2.2), Goodfellow, Bengio and Courville (2016, §6.3), James, Witten, Hastie and Tibshirani (2021, §§10.1–10.2) and Hastie, Tibshirani and Friedman (2009, §11.3).

## The step function passes no gradient

The perceptron of [[single-layer-perceptron|The Single-Layer Perceptron]] uses the step function, 1 for $z \geq 0$ and 0 otherwise. It is nonlinear, but its derivative is zero everywhere except at $z = 0$, where it does not exist. A small change to any weight changes no output, so gradient descent gets no information from it, and a hidden layer of step units cannot be trained by backpropagation. The perceptron rule sidesteps this for a single unit by updating directly from mistakes, but it has no way to assign blame to hidden units. Hastie, Tibshirani and Friedman (2009, §11.3) note that in early neural network models the units fired when their input passed a threshold, a step function, and that once networks were treated as tools for nonlinear statistical modeling, "the step function is not smooth enough for optimization"; hence it was replaced by the sigmoid.

## The sigmoid and its derivative of at most 0.25

The **sigmoid** or logistic function,

$$\sigma(z) = \frac{1}{1 + e^{-z}},$$

rises smoothly from 0 to 1, with $\sigma(0) = 0.5$ and $\sigma(-z) = 1 - \sigma(z)$. It is the link of [[logistic-regression|logistic regression]], and as an output unit it turns a weighted sum into a probability. Its derivative has a convenient form. Differentiating $(1 + e^{-z})^{-1}$,

$$\sigma'(z) = \frac{e^{-z}}{(1 + e^{-z})^2} = \frac{1}{1 + e^{-z}} \cdot \frac{e^{-z}}{1 + e^{-z}} = \sigma(z)\,\big(1 - \sigma(z)\big),$$

so the derivative is available from the output alone. It is largest at $z = 0$, where it equals $0.5 \times 0.5 = 0.25$, and it falls off quickly on both sides (values to four decimal places, the last to two significant figures):

| $z$ | −3 | −1 | 0 | 1 | 3 | 5 | 10 |
|---|---|---|---|---|---|---|---|
| $\sigma(z)$ | 0.0474 | 0.2689 | 0.5000 | 0.7311 | 0.9526 | | |
| $\sigma'(z)$ | 0.0452 | 0.1966 | 0.2500 | 0.1966 | 0.0452 | 0.0066 | 0.000045 |

A unit whose weighted sum is far from zero is **saturated**: its output is pinned near 0 or 1, and its derivative is so small that the gradient flowing through it almost vanishes. Two other properties matter in hidden layers. The derivative is never more than 0.25, so every sigmoid layer a gradient passes through multiplies it by a factor of at most 0.25 from the activation, and unless the weights make up the difference, the gradient shrinks by a factor of four or more per layer; the section on vanishing gradients measures this, and Worked problem 2 predicts the factor from the weights' variance. And the outputs are always positive, with a mean near 0.5 rather than 0, which shifts the weighted sums of the next layer. Glorot and Bengio (2010, §3.1) observed that in deep sigmoid networks with random initialization the top hidden layer was driven to saturation at 0 early in training, and the depth-five network never escaped it; their abstract attributes this to the sigmoid's "mean value", and in the body they offer the mechanism as a hypothesis.

{{figure: curves.svg | Left: the step (dotted), sigmoid, tanh, ReLU and GELU (dashed) activation functions. Right: their derivatives. The sigmoid's derivative never exceeds 0.25, tanh's peaks at 1 at the origin, and both fall toward zero as the input grows in either direction. ReLU's derivative is exactly 0 for negative inputs and 1 for positive ones; GELU's is a smooth version of the same step, dipping slightly below zero and overshooting above one.}}

## The hyperbolic tangent, a rescaled sigmoid

The **hyperbolic tangent**,

$$\tanh(z) = \frac{e^{z} - e^{-z}}{e^{z} + e^{-z}},$$

has the same S shape as the sigmoid but runs from −1 to 1 and passes through the origin. It is a rescaled sigmoid. Multiplying the numerator and denominator by $e^{-z}$ gives $\tanh(z) = (1 - e^{-2z})/(1 + e^{-2z})$, and $2\sigma(2z) - 1 = 2/(1 + e^{-2z}) - 1$ is the same fraction, so

$$\tanh(z) = 2\,\sigma(2z) - 1,$$

which the script confirms numerically to within $4 \times 10^{-16}$ on $[-6, 6]$. Its derivative is $\tanh'(z) = 1 - \tanh^2(z)$, equal to 1 at the origin, 0.4200 at $z = \pm 1$, 0.0099 at $\pm 3$ and $1.8 \times 10^{-4}$ at $\pm 5$. LeCun, Bottou, Orr and Müller (1998, §4.4) prefer sigmoids symmetric about the origin for the same reason that inputs should be normalized: their outputs, which are the next layer's inputs, are more likely to average near zero, unlike the logistic function's, which are always positive. They add that "symmetric sigmoids such as hyperbolic tangent often converge faster than the standard logistic function." Goodfellow et al. (2016, §6.3.2) give a second reason: tanh is close to the identity near zero, so a tanh network with small activations trains like a linear model. Its derivative is up to four times larger than the sigmoid's. But it saturates as well: for large $|z|$ the derivative of tanh falls faster than the sigmoid's (at $z = 5$, $1.8 \times 10^{-4}$ against 0.0066).

## Vanishing gradients

The gradient that reaches a layer of a network is a product of one factor per layer above it. Backpropagation, derived in [[multilayer-perceptron|The Multilayer Perceptron]], computes for each layer $l$ the vector $\boldsymbol{\delta}^{(l)} = \partial L / \partial \mathbf{z}^{(l)}$, the gradient of the loss with respect to that layer's weighted sums, from the layer above:

$$\boldsymbol{\delta}^{(l)} = \big(W^{(l+1)}\,\boldsymbol{\delta}^{(l+1)}\big) \odot g'(\mathbf{z}^{(l)}),$$

where $\odot$ multiplies entry by entry and $W^{(l+1)}$ is the matrix of weights from layer $l$ to layer $l+1$. The gradient for layer $l$'s weights is its input times $\boldsymbol{\delta}^{(l)}$. Unrolled over a stack of layers, the gradient reaching the first layer is a product: one weight matrix and one diagonal matrix of derivatives $g'$ for every layer above it. If those factors are typically smaller than 1 in size, the product shrinks geometrically with depth and the early layers barely learn; if larger, it grows and training becomes unstable. These are the **vanishing** and **exploding gradient** problems. Glorot and Bengio (2010, §4.2.1) note that the effect recalls the issues raised for recurrent networks by Bengio, Simard and Frasconi (1994), since a recurrent network unfolded through time is a very deep network, and they study it in deep feed-forward networks. For the sigmoid, every derivative factor is at most 0.25, and ten of them multiply to at most $0.25^{10} \approx 9.5 \times 10^{-7}$, before the weights are counted.

### Measured layer by layer

The ten-layer network on the 569 breast tumors was set up with three activations and two ways of drawing the initial weights. The **uniform** scheme draws each weight from $U[-1/\sqrt{n}, 1/\sqrt{n}]$, where $n$ is the number of inputs to the unit, the "commonly used heuristic" of Glorot and Bengio (2010, eq. 1). The second scheme is matched to the activation; the section on initialization matched to the activation explains it. For each of 30 random initializations (seeds 0 to 29), the gradient of the cross-entropy over all 569 tumors was computed for every layer's weights before any training. The medians of their sizes (Frobenius norms), with the standard deviations of the layers' activations:

| Activation, initialization | Layer 1 | Layer 10 | Layer 1 / layer 10 | Activation SD, layer 1 | Activation SD, layer 10 |
|---|---|---|---|---|---|
| sigmoid, uniform | $3.8 \times 10^{-9}$ | 0.066 | $5.8 \times 10^{-8}$ | 0.126 | 0.072 |
| sigmoid, Glorot | $9.1 \times 10^{-7}$ | 0.192 | $4.7 \times 10^{-6}$ | 0.163 | 0.122 |
| tanh, uniform | 0.0037 | 0.0052 | 0.71 | 0.423 | 0.0027 |
| tanh, Glorot | 0.554 | 0.556 | 1.00 | 0.515 | 0.213 |
| ReLU, uniform | $5.2 \times 10^{-5}$ | $6.4 \times 10^{-5}$ | 0.81 | 0.348 | 0.0001 |
| ReLU, He | 0.404 | 1.25 | 0.32 | 0.857 | 0.715 |

{{figure: gradient-norms.svg | Size of the loss gradient for each layer's weights in a ten-layer network at initialization, median over 30 initializations, on a log scale. With sigmoid units the gradient shrinks geometrically from the output down, by a factor of about four per layer with Glorot's initialization and about six with the uniform one. With tanh and ReLU it stays level across layers, at a usable size with the initialization matched to the activation (solid lines); with the uniform heuristic (dotted) it is level but tiny.}}

**The sigmoid rows show the vanishing gradient in its pure form.** From layer 10 down to layer 1, the gradient falls by a factor of about 3.9 per layer with Glorot's initialization (the geometric mean of the nine ratios), close to the factor of 4 that the sigmoid's maximum derivative imposes, and the first layer's gradient is about five millionths of the tenth's. With the uniform scheme the factor is about 6.4. Neither initialization tried here rescues the sigmoid, and Worked problem 2 shows why for Glorot's: its weights pass the signal on at constant scale, so the whole loss per layer comes from the activation's slope.

**The tanh and ReLU rows with the uniform scheme show a second, different failure.** The gradients do not shrink from layer to layer (across layers 1 to 10 they vary by factors of 1.5 for tanh and 1.6 for ReLU), but all of them are small, and the reason is visible in the last two columns: the signal itself fades on the way forward. The standard deviation of the activations falls from 0.42 in the first tanh layer to 0.0027 in the tenth, and for ReLU from 0.35 to 0.0001. Each layer multiplies the second moment of its weighted sums by roughly $n\,\mathrm{Var}(w)$, and the uniform scheme gives $\mathrm{Var}(w) = 1/(3n)$, so each tanh layer shrinks it by a factor of about three, and each ReLU layer, which also discards the negative half, by about six. Glorot and Bengio (2010, eq. 15) give the same product, $n\,\mathrm{Var}(w) = 1/3$, for the heuristic and note that it makes the variance of the back-propagated gradient depend on the layer. Worked problem 1 derives the two factors and measures them in these networks: 0.30 and 0.16 per layer, against $1/3$ and $1/6$.

### Initialization matched to the activation

An initialization that holds the signal's scale fixed from layer to layer removes the second failure, and the right scale depends on the activation. Glorot and Bengio (2010, §4.2.1, eqs. 10–12) derived the variance that keeps both the forward activations and the backward gradients at a constant scale under the hypothesis that the units are in their linear regime at initialization, as tanh is near zero: $\mathrm{Var}(w) = 1/n_{\text{in}}$ for the forward pass, $1/n_{\text{out}}$ for the backward one, and as a compromise $\mathrm{Var}(w) = 2/(n_{\text{in}} + n_{\text{out}})$. Their **normalized initialization** draws weights from

$$U\!\left[-\frac{\sqrt{6}}{\sqrt{n_{\text{in}} + n_{\text{out}}}},\; \frac{\sqrt{6}}{\sqrt{n_{\text{in}} + n_{\text{out}}}}\right]$$

(their eq. 16), now usually called **Glorot** or **Xavier** initialization. A ReLU passes only the positive half of its input, which halves the second moment when the weighted sums are symmetric about zero, so He et al. (2015, §2.2, eq. 10) derived the correction for rectifiers: weights drawn from a normal distribution with mean zero and standard deviation $\sqrt{2/n_{\text{in}}}$, called **He** initialization. In the table, tanh with Glorot's scheme has nearly equal gradients in every layer (layer 1 to layer 10 ratio 1.00; across the ten layers within a factor of 1.12), and ReLU with He's keeps them within a factor of 3.1. The sigmoid row with Glorot's scheme still fails to pass a usable gradient, because the scheme assumes a unit with slope 1 at the origin, and the sigmoid's slope there is 0.25.

### What vanishing gradients do to training

The ten-layer networks on the 569 breast tumors were then trained by stochastic gradient descent (batches of 32, learning rate 0.05) for 50 epochs from the same 30 initializations, each with its matched scheme. The training loss, median and interquartile range:

| Activation | Epoch 1 | Epoch 10 | Epoch 50 |
|---|---|---|---|
| sigmoid, Glorot | 0.6609 (0.6606–0.6619) | 0.6609 (0.6604–0.6622) | 0.6609 (0.6605–0.6614) |
| tanh, Glorot | 0.1054 (0.0990–0.1151) | 0.0394 (0.0367–0.0431) | 0.0020 (0.0013–0.0102) |
| ReLU, He | 0.1673 (0.1369–0.1952) | 0.0190 (0.0136–0.0244) | 0.0003 (0.0002–0.0004) |

{{figure: deep-training.svg | Training cross-entropy over 50 epochs for the ten-layer networks, median of 30 runs with the interquartile range shaded, on a log scale. The sigmoid network never leaves the loss of predicting the overall rate of malignancy for every tumor (dashed line); the tanh and ReLU networks fit the training data within a few epochs.}}

The sigmoid network sits at the loss of the constant prediction for the whole run: at epoch 50 its 30 runs ended between 0.6603 and 0.6672, and none below the constant prediction's 0.6603. At initialization the first layer's gradient is less than two millionths of the output layer's ($9.1 \times 10^{-7}$ against 0.562), and the site reads the flat curve as the output layer settling on the base rate while those layers barely move; the script did not record the layers' weight changes, so that reading is untested. The tanh and ReLU networks fit the training tumors almost perfectly (largest final losses over the 30 runs 0.0299 and 0.0036). Each seed fixes the initialization draw and the order of the minibatches, so the three activations can be compared seed by seed: the sigmoid network ended with a higher loss than tanh and than ReLU at all 30 seeds, and tanh higher than ReLU at all 30 (exact sign tests, the seed as the unit; Holm-adjusted $p < 10^{-7}$ each, in the family of six tests on this page, declared after these medians and counts were known). Fitting the training data this closely is not the goal of a real analysis, where a network this large overfits; [[multilayer-perceptron|The Multilayer Perceptron]] shows how validation data and early stopping deal with that. Here the training loss only measures whether learning happens.

Even at ten layers, the sigmoid failed here. Glorot and Bengio (2010, abstract) conclude that the sigmoid "is unsuited for deep networks with random initialization", Goodfellow et al. (2016, §6.3.2) that its use in the hidden units of feed-forward networks "is now discouraged" because its widespread saturation makes gradient-based learning difficult, and James et al. (2021, §10.1) that the sigmoid was favored in early networks while "the preferred choice in modern neural networks is the ReLU."

## The rectified linear unit

The **rectified linear unit** (ReLU) is

$$\operatorname{ReLU}(z) = \max(0, z), \qquad \operatorname{ReLU}'(z) = \begin{cases} 1 & z > 0, \\ 0 & z < 0. \end{cases}$$

At $z = 0$ the derivative does not exist, and implementations use 0 or 1. Nair and Hinton (2010, §4), who used rectified units in place of binary units in restricted Boltzmann machines and in the classifiers fine-tuned from them, took the gradient to be 0 for $z \leq 0$, as does the network code behind this page. With real-valued inputs and weights, a weighted sum is rarely exactly zero, so the choice seldom matters. Glorot, Bordes and Bengio (2011, abstract) then report that deep rectifier networks give equal or better performance than tanh networks and can reach their best performance without unsupervised pre-training on purely supervised tasks with large labeled datasets.

ReLU's advantages follow from its derivative. A unit that is active passes the gradient back unchanged, with a factor of exactly 1 rather than at most 0.25, so a path through active units does not shrink the gradient through the activation; Glorot et al. (2011, §3.1) put it as "there is no gradient vanishing effect due to activation non-linearities of sigmoid or tanh units" on the active paths. The function is a comparison, with no exponential to compute. And it is exactly zero for every negative input, so a layer's activations are **sparse**: for a given input, many units are off. James et al. (2021, §10.1) note that a ReLU "can be computed and stored more efficiently than a sigmoid activation."

A derivative of 1 does not free ReLU networks of gradient problems. The weights still multiply the gradient at every layer, and the uniform row of the table shows a ReLU network whose gradients are all below $10^{-4}$ because its initialization shrinks the forward signal. The derivative of 1 removes the activation's contribution to vanishing gradients, not the weights'; He initialization addresses the second.

### Dying ReLUs

ReLU's zero derivative for negative inputs has a cost of its own. If a unit's weighted sum is negative for every training example, its output is always 0, its derivative is always 0, and no gradient ever reaches its incoming weights: the unit is **dead**. Its own weights cannot move; only a change in the layers below it, which alters its inputs, can bring it back. Maas, Hannun and Ng (2013, §2) raise this possibility: an optimizer "will not adjust the weights of a unit that never activates initially." If every unit in a layer dies, no gradient passes that layer at all, nothing below it can learn, and the layers above it see the same all-zero input for every example, so the network can do no better than a constant prediction. Glorot et al. (2011, §3.1) hypothesize that the hard zeros do no harm "so long as the gradient can propagate along some paths", that is, as long as some units in each layer are active; a layer with none active is the case where it cannot. A learning rate so large that one update throws a unit's bias or weights far into the negative region is one way to reach it.

To see this, a network with three hidden layers of 64 ReLU units was trained on the 569 tumors for 20 epochs from 30 He initializations (seeds 0 to 29), once with a moderate learning rate of 0.1 and once with a deliberately large one of 1.0. Each run was classed as diverged (the weights overflowed to infinity), collapsed (some hidden layer with all 64 units inactive on every tumor), or trained:

| Learning rate, activation | Diverged | Collapsed | Trained | Units inactive on every tumor (trained runs) |
|---|---|---|---|---|
| 0.1, ReLU | 0 | 0 | 30 | median 1 of 192, max 4 |
| 1.0, ReLU | 15 | 5 | 10 | median 4, max 25 |
| 1.0, leaky ReLU | 19 | 0 | 11 | median 11, max 26 |

At learning rate 0.1, the inactive units of trained runs were mostly inactive already at initialization (median 1, max 4 at initialization), and training added at most two to any run. At learning rate 1.0, half the ReLU runs blew up and 5 collapsed: a whole layer died, and their training losses froze between 0.6604 and 0.6649, near the 0.6603 of predicting the base rate. Diverged or collapsed, 20 of the 30 ReLU runs failed at learning rate 1.0 and none at 0.1 (exact McNemar test over seeds, Holm-adjusted $p < 10^{-5}$). The learning rate is the problem here, and lowering it is the fix; the collapsed runs show the specific failure that the zero derivative allows.

### Leaky ReLU

The **leaky ReLU** gives negative inputs a small slope $\alpha$ instead of zero:

$$\operatorname{LeakyReLU}(z) = \begin{cases} z & z > 0, \\ \alpha z & z \leq 0, \end{cases} \qquad \text{equivalently } \max(0, z) + \alpha \min(0, z),$$

with derivative 1 or $\alpha$. Maas et al. (2013, §2) use $\alpha = 0.01$, the value in the network code here; Goodfellow et al. (2016, §6.3.1) describe the same form with $\alpha$ fixed to "a small value like 0.01", and He et al. (2015, §2.1) make $\alpha$ a learned parameter, the parametric ReLU. The shorter form $\max(\alpha z, z)$ is also common and is correct only for $0 \le \alpha \le 1$; for larger $\alpha$ it chooses the wrong branch. Because the derivative is never zero, a unit whose weighted sum is negative on every input still receives a gradient, at a fraction $\alpha$ of the rate, and can recover. Maas et al. (2013, §3.1) found leaky and standard rectifier networks to perform similarly in their speech recognition experiments.

In the experiment above, leaky ReLU at learning rate 1.0 never collapsed, against 5 collapsed ReLU runs. At 30 seeds the difference is not significant (exact McNemar test, 5 of 5 discordant seeds, $p = 0.0625$, Holm-adjusted $p = 0.125$), and the seed-by-seed outcomes show why the count alone misleads: all five seeds on which ReLU collapsed diverged with the leak. Leaky ReLU diverged in 19 runs against ReLU's 15, also not a significant difference (6 of 8 discordant seeds, $p = 0.29$, Holm-adjusted $p = 0.29$), and its trained runs still had units negative on every tumor, 11 in the median, each still receiving a gradient at a hundredth of the rate. The leak removes the zero-slope trap by construction, but it did not make the learning rate good: none of the five collapsed seeds trained with it, and of the other seeds, two that diverged without the leak trained with it while one went the other way.

## GELU

The **Gaussian error linear unit** (GELU) of Hendrycks and Gimpel (2016) weights its input by the probability that a standard normal variable falls below it:

$$\operatorname{GELU}(z) = z\,\Phi(z), \qquad \operatorname{GELU}'(z) = \Phi(z) + z\,\varphi(z),$$

where $\Phi$ and $\varphi$ are the standard normal distribution function and density. In the authors' words (abstract), it "weights inputs by their value, rather than gates inputs by their sign as in ReLUs." For large positive $z$, $\Phi(z) \approx 1$ and GELU behaves like the identity; for large negative $z$ it goes to zero. In between it is smooth and, unlike the step, sigmoid, tanh, ReLU and leaky ReLU, not monotone: it dips to a minimum of −0.1700 at $z = -0.752$, so its derivative is negative for every $z$ below −0.752, reaching its lowest value, −0.1289, at $z = -\sqrt{2}$, and rises slightly above 1 on the positive side, peaking at 1.1289 at $z = \sqrt{2}$ (Worked problem 4 derives these points). At $z = -3, -1, 0, 1, 3$, GELU takes the values −0.0040, −0.1587, 0, 0.8413 and 2.9960, and its derivative −0.0119, −0.0833, 0.5000, 1.0833 and 1.0119.

Hendrycks and Gimpel (2016, §2) give two approximations: $0.5\,z\,\big(1 + \tanh[\sqrt{2/\pi}\,(z + 0.044715\,z^3)]\big)$, which the script finds within $4.7 \times 10^{-4}$ of the exact function on $[-6, 6]$, and the cruder $z\,\sigma(1.702\,z)$, within 0.0203; they used the first in all their experiments (§4). They report that GELU matched or exceeded ReLU and ELU across the computer vision, natural language processing and speech tasks they tried (§1), and the 2023 revision of the paper adds (Appendix B) that GELU came to be used in BERT and GPT, "becoming the default activation for state-of-the-art Transformers." The Library's note on [[softmax-linear-units|Softmax Linear Units]] describes a paper that replaced the activation in transformer MLP layers with a softmax linear unit, built from the sigmoid approximation of GELU by putting a softmax in place of the sigmoid, to make neurons easier to interpret. The feed-forward layers of the small GPT in [[assembling-the-transformer-block|Assembling the Transformer Block]] use ReLU, as the original Transformer did. GELU was not trained in this page's experiments, so how it compares with ReLU on the breast cancer networks, or whether its small negative slope acts like a leak at learning rate 1.0, was not measured.

## Softmax

The functions so far act on one weighted sum at a time. The **softmax** acts on a whole vector $\mathbf{z} = (z_1, \ldots, z_K)$, one score per class, and returns a probability distribution:

$$p_k = \frac{e^{z_k}}{\sum_{j=1}^{K} e^{z_j}}, \qquad k = 1, \ldots, K.$$

The exponential makes every $p_k$ positive, the division makes them sum to one, and larger scores get larger probabilities. For $\mathbf{z} = (0, 1, 2)$ the exponentials are 1, 2.7183 and 7.3891, summing to 11.1073, and the probabilities are $(0.0900, 0.2447, 0.6652)$. The largest score gets the most probability but not all of it. The softmax is the output layer of a network for $K$ classes and the link of [[multinomial-and-softmax-regression|multinomial logistic regression]] (James et al., 2021, eq. 10.13; Hastie et al., 2009, eq. 11.6), and it turns attention scores into weights in [[building-self-attention|Building Self-Attention]].

Three properties follow from the definition.

**Only differences matter.** Adding the same constant $c$ to every score multiplies the numerator and the denominator by $e^c$: $(5, 6, 7)$ gives the same probabilities as $(0, 1, 2)$. This is what makes softmax computable. Evaluated as written, $(1000, 1001, 1002)$ overflows, since $e^{1000}$ exceeds the largest double-precision number, and the result is undefined (NaN); subtracting the largest score first, so the exponentials are of $(-2, -1, 0)$, gives the correct $(0.0900, 0.2447, 0.6652)$. The network code behind this page and scikit-learn's multilayer perceptron (version 1.6.1) both subtract the largest score.

**Scale sets confidence.** Dividing the scores by a **temperature** $T$ before the softmax sharpens the distribution when $T < 1$ and flattens it when $T > 1$: for $(0, 1, 2)$, $T = 0.5$ gives $(0.0159, 0.1173, 0.8668)$ and $T = 2$ gives $(0.1863, 0.3072, 0.5065)$. [[maximum-entropy-distributions|Maximum Entropy Distributions]] gives the temperature a meaning: it proves that the softmax at a given temperature has the greatest entropy among all distributions on the classes with the same expected score.

**With two classes it is the sigmoid.** For $K = 2$, $p_1 = e^{z_1}/(e^{z_1} + e^{z_2}) = 1/(1 + e^{-(z_1 - z_2)}) = \sigma(z_1 - z_2)$, so a two-output softmax is a one-output sigmoid applied to the difference of the scores.

### The derivative, and why softmax pairs with cross-entropy

The softmax's derivative is a matrix, because every probability depends on every score. Differentiating $p_i = e^{z_i}/S$, with $S = \sum_j e^{z_j}$, by the quotient rule gives $\partial p_i/\partial z_i = p_i(1 - p_i)$ and $\partial p_i/\partial z_j = -p_i p_j$ for $j \neq i$; in matrix form the Jacobian is $\operatorname{diag}(\mathbf{p}) - \mathbf{p}\mathbf{p}^{\mathsf{T}}$. At $\mathbf{z} = (0, 1, 2)$:

$$\frac{\partial \mathbf{p}}{\partial \mathbf{z}} = \begin{pmatrix} 0.0819 & -0.0220 & -0.0599 \\ -0.0220 & 0.1848 & -0.1628 \\ -0.0599 & -0.1628 & 0.2227 \end{pmatrix}.$$

Each row sums to zero, because the probabilities always sum to one. The softmax is almost always followed by the **cross-entropy** loss, $L = -\ln p_y$ for true class $y$ (see [[classification-loss-functions|Loss Functions for Classification]]; [[cross-entropy-and-kl-divergence|Cross-Entropy and Kullback–Leibler Divergence]] gives its theory). Writing $L = -z_y + \ln \sum_j e^{z_j}$ and differentiating,

$$\frac{\partial L}{\partial z_k} = -[k = y] + \frac{e^{z_k}}{\sum_j e^{z_j}} = p_k - [k = y],$$

so the gradient of the loss with respect to the scores is $\mathbf{p} - \mathbf{y}$, with $\mathbf{y}$ the one-hot vector of the true class. If the true class is the third, the loss is $-\ln 0.6652 = 0.4076$ and the gradient is $(0.0900, 0.2447, -0.3348)$, matching central finite differences to four decimal places. The same simplification occurs for a sigmoid output with the binary cross-entropy, where the gradient is $p - y$; its terms are the $y_i - p_i$ of the score equations in [[logistic-regression|Logistic Regression]]. The derivative $p_k(1 - p_k)$ that saturates on its own cancels against the logarithm in the loss, so a confidently wrong output produces a large gradient, not a vanishing one (Worked problem 3 puts a number on it). Glorot and Bengio (2010, §4.1) found that the log-likelihood cost with softmax outputs "worked much better (for classification problems) than the quadratic cost which was traditionally used," and that plateaus in the training criterion are less present with it.

## Choosing an activation

The output layer's activation is fixed by what the network predicts, together with the loss it is trained on, because each pair below gives the output gradient in the same simple form:

| Task | Output activation | Loss | Gradient at the output |
|---|---|---|---|
| Numerical outcome | identity, $g(z) = z$ | squared error $\tfrac12(\hat{y} - y)^2$ | $\hat{y} - y$ |
| Two classes | sigmoid | binary cross-entropy | $p - y$ |
| $K$ classes | softmax | cross-entropy | $\mathbf{p} - \mathbf{y}$ |

For hidden layers the choice is less fixed. Goodfellow et al. (2016, §6.1, Fig. 6.3; §6.3) recommend ReLU as the default for most feed-forward networks, and it is scikit-learn's default (version 1.6.1). When a sigmoid-shaped unit must be used, they report that tanh "typically performs better than the logistic sigmoid", and that sigmoid-shaped units are more common outside feed-forward networks, in recurrent networks, many probabilistic models and some autoencoders (§6.3.2). Leaky ReLU and its relatives guarantee every unit a gradient, though in this page's experiment the leak changed how runs failed at a bad learning rate more than how many failed (19 of 30 with the leak, 20 without; 2 against 1 discordant seeds, untested). GELU's authors report (2023 revision, Appendix B) that it became the default in transformers. In every case the initialization should match the activation: Glorot's derivation assumes units that are linear near zero, as tanh is, and He's covers ReLU and, with a factor $1/(1 + \alpha^2)$ in the variance, the leaky and parametric forms (He et al., 2015, §2.2).

| Function | Range | Derivative | Largest derivative | Notes |
|---|---|---|---|---|
| step | {0, 1} | 0 (undefined at 0) | none | no gradient; perceptron only |
| sigmoid | (0, 1) | $\sigma(1 - \sigma)$ | 0.25 | saturates; not centered; binary outputs |
| tanh | (−1, 1) | $1 - \tanh^2$ | 1 | saturates; centered |
| ReLU | [0, ∞) | 0 or 1 | 1 | cheap, sparse; units can die |
| leaky ReLU | (−∞, ∞) | $\alpha$ or 1 | 1 | every unit receives a gradient |
| GELU | [−0.17, ∞) | $\Phi + z\varphi$ | 1.13 | smooth, not monotone; transformers |
| softmax | (0, 1), sums to 1 | $\operatorname{diag}(\mathbf{p}) - \mathbf{p}\mathbf{p}^{\mathsf{T}}$ | | multiclass outputs |

## Terms used on this page

- **Activation function**: the fixed function $g$ a unit applies to its weighted sum, $a = g(z)$.
- **Saturated unit**: one whose weighted sum lies where the activation is nearly flat, so its derivative is near zero.
- **Vanishing and exploding gradients**: the shrinking or growth of the gradient with depth, because the gradient reaching a layer is a product of one weight matrix and one matrix of activation derivatives per layer above it.
- **Uniform initialization**: weights from $U[-1/\sqrt{n}, 1/\sqrt{n}]$, with $n$ the unit's number of inputs.
- **Glorot (Xavier) initialization**: weights from $U[-\sqrt{6/(n_{\text{in}} + n_{\text{out}})}, \sqrt{6/(n_{\text{in}} + n_{\text{out}})}]$, variance $2/(n_{\text{in}} + n_{\text{out}})$.
- **He initialization**: weights from a normal distribution with mean zero and standard deviation $\sqrt{2/n_{\text{in}}}$.
- **Dead unit**: a ReLU unit whose weighted sum is negative on every training example, so it receives no gradient; a **collapsed** run here has a hidden layer of dead units.
- **Temperature**: a divisor $T$ of the scores before a softmax; $T < 1$ sharpens the distribution, $T > 1$ flattens it.

## Worked problems

The problems extend the page on its own networks and functions. The page's script prints every number in them and asserts it.

**Problem 1 (the variance recursion behind Glorot and He).** For a layer $z_j = \sum_{i=1}^{n} w_{ij} a_i$ with $n$ inputs, weights drawn independently with mean zero and variance $\mathrm{Var}(w)$, independent of the inputs, derive how the second moment of the weighted sums changes from layer to layer for a unit that is linear near zero and for a ReLU. Deduce the factors $1/3$ and $1/6$ for the uniform scheme and He's variance $2/n$, and check them on the ten-layer networks.

*Solution.* With independent, mean-zero weights, the cross terms of $z_j^2$ have expectation zero, and

$$\mathbb{E}[z_j^2] = \sum_{i=1}^{n} \mathbb{E}[w_{ij}^2]\,\mathbb{E}[a_i^2] = n\,\mathrm{Var}(w)\,\mathbb{E}[a^2],$$

where $\mathbb{E}[a^2]$ is the average second moment of the layer's inputs. Everything depends on how the activation turns the previous layer's $\mathbb{E}[z^2]$ into $\mathbb{E}[a^2]$.

- A unit that is linear near zero, such as tanh for small $z$, has $a \approx z$, so $\mathbb{E}[a^2] \approx \mathbb{E}[z^2]$ and each layer multiplies the second moment by $n\,\mathrm{Var}(w)$.
- A ReLU keeps $z$ where it is positive and sets it to zero elsewhere. If the previous layer's weighted sums are symmetric about zero, which weights drawn from a distribution symmetric about zero guarantee (both schemes here are), half of $\mathbb{E}[z^2]$ comes from the positive side, so $\mathbb{E}[a^2] = \tfrac12\mathbb{E}[z^2]$ and each layer multiplies the second moment by $\tfrac12 n\,\mathrm{Var}(w)$.

The uniform scheme draws from $U[-1/\sqrt{n}, 1/\sqrt{n}]$, whose variance is $(2/\sqrt{n})^2/12 = 1/(3n)$, so $n\,\mathrm{Var}(w) = 1/3$: a factor of $1/3$ per tanh layer (while the sums are small) and $1/6$ per ReLU layer. Holding the ReLU factor at 1 needs $\tfrac12 n\,\mathrm{Var}(w) = 1$, that is $\mathrm{Var}(w) = 2/n$, He's choice. Measured on the 569 tumors, as the geometric mean of the ratio of $\mathbb{E}[z^2]$ from each hidden layer to the next, median over the 30 initializations, the factors are 0.304 for tanh with the uniform scheme, 0.161 for ReLU with the uniform scheme and 0.965 for ReLU with He's, close to $1/3$, $1/6$ and 1. For tanh with Glorot's scheme, $n\,\mathrm{Var}(w) = 64 \times 2/128 = 1$, and the measured factor is 0.755: once the sums are no longer small, tanh flattens them, $|\tanh z| < |z|$, which the linear approximation ignores. The same algebra, run backward, gives $n_{\text{out}}\mathrm{Var}(w)\,\mathbb{E}[g'(z)^2]$ per layer for the gradients, which is why Glorot and Bengio compromise between $1/n_{\text{in}}$ and $1/n_{\text{out}}$.

**Problem 2 (predicting the sigmoid's factor of 3.9).** The sigmoid network with Glorot's scheme loses a factor of about 3.9 in gradient size per layer. Predict the factor from the backward version of the recursion.

*Solution.* Backward, $\delta^{(l)}_i = g'(z^{(l)}_i)\sum_j w_{ij}\delta^{(l+1)}_j$, and the same independence argument gives $\mathbb{E}[(\delta^{(l)})^2] = n_{\text{out}}\mathrm{Var}(w)\,\mathbb{E}[g'(z)^2]\,\mathbb{E}[(\delta^{(l+1)})^2]$, treating the derivative as independent of the incoming error. With Glorot's scheme between two layers of 64, $n_{\text{out}}\mathrm{Var}(w) = 1$, so the error's second moment shrinks by $\mathbb{E}[\sigma'(z)^2]$ per layer and its size by a factor of $1/\sqrt{\mathbb{E}[\sigma'(z)^2]}$. In the forward passes the weighted sums stay near zero, where $\sigma'$ is close to its maximum of 0.25, and averaged over the ten hidden layers and the 569 tumors, $\mathbb{E}[\sigma'(z)^2] = 0.0553$ (median over the 30 initializations). The predicted factor is $1/\sqrt{0.0553} = 4.25$ per layer; the measured one, for the weight gradients, is 3.9. Measured on the errors $\boldsymbol{\delta}^{(l)}$ themselves, from layer 10 down to layer 1, the factor is 4.28 per layer, as predicted. The weight gradients shrink a little less, by 3.9, because the gradient of a layer's weights also multiplies by that layer's inputs, and the first layer's inputs are the standardized measurements, with second moment 1, larger than the sigmoid outputs that feed the other layers (second moment 0.26). Over layers 2 to 10 alone the weight gradients shrink by 4.15 per layer. The prediction shows where the factor comes from: the weights are scaled to pass the signal on unchanged, so all of the loss is the activation's slope, a little below its maximum of 0.25. For ReLU with He's scheme the same formula gives $2 \times \mathbb{E}[g'(z)^2] = 2 \times 0.502 = 1.00$, no loss per layer.

**Problem 3 (why the output pairs with cross-entropy).** For a sigmoid output with target $y = 1$ and weighted sum $z = -5$, a confidently wrong prediction, compare the gradient with respect to $z$ under the cross-entropy and under the squared error $\tfrac12(p - y)^2$.

*Solution.* Here $p = \sigma(-5) = 0.006693$. Under the cross-entropy, $\partial L/\partial z = p - y = -0.9933$, derived in the section on softmax and cross-entropy. Under the squared error, the chain rule gives $\partial L/\partial z = (p - y)\,\sigma'(z) = (p - y)\,p(1 - p)$, with $p(1 - p) = 0.006648$, which comes to $-0.006604$ (computed from the unrounded values), about 150 times smaller. The factor $p(1 - p)$ that the cross-entropy cancels is exactly the saturated derivative, so the squared error learns slowest from the examples it gets most wrong. At $z = 0$ the two gradients are $-0.5$ and $-0.125$, a ratio of 4. This is consistent with the plateaus that Glorot and Bengio (2010, §4.1) report for the quadratic cost.

**Problem 4 (where GELU bends).** Find where GELU's derivative is smallest and largest, and where GELU itself is smallest.

*Solution.* Differentiate $\operatorname{GELU}'(z) = \Phi(z) + z\varphi(z)$ once more, using $\Phi' = \varphi$ and $\varphi'(z) = -z\varphi(z)$:

$$\operatorname{GELU}''(z) = \varphi(z) + \varphi(z) - z^2\varphi(z) = \varphi(z)\,(2 - z^2).$$

Since $\varphi > 0$, the second derivative vanishes exactly at $z = \pm\sqrt{2}$, is positive between them and negative outside, so $\operatorname{GELU}'$ has its minimum at $-\sqrt{2}$ and its maximum at $\sqrt{2}$. With $\varphi(\sqrt2) = e^{-1}/\sqrt{2\pi} = 0.14676$ and $\Phi(\sqrt2) = 0.92135$, the maximum is $0.92135 + \sqrt2 \times 0.14676 = 1.1289$, and by symmetry ($\Phi(-z) = 1 - \Phi(z)$) the minimum is $0.07865 - 0.20755 = -0.1289$. Because $\operatorname{GELU}'(z) - \tfrac12$ is odd, the two extremes always sum to 1. GELU itself is smallest where $\operatorname{GELU}'(z) = 0$, that is $\Phi(z) = -z\varphi(z)$. That equation has exactly one root. On $(-\infty, -\sqrt2)$, $\operatorname{GELU}'$ decreases from its limit 0 at $-\infty$, so it is negative there; on $(-\sqrt2, \sqrt2)$ it increases strictly from $-0.1289$ to $1.1289$, so it crosses zero once; on $(\sqrt2, \infty)$ it decreases toward its limit 1 and stays above 1. The root, found by bisection, is $z = -0.7518$, where $\operatorname{GELU}(z) = -0.1700$. As $z \to -\infty$, $\operatorname{GELU}'(z) \to 0$ from below, which is the small negative slope the figure shows on the left.

## Training runs through the activation's slope

The gradient that reaches a layer passes through the slope of every activation above it, as well as every weight matrix, because it is a product of one weight matrix and one set of activation slopes per layer. The step function's zero slope gives nothing to learn from. At initialization, the sigmoid's slope of at most 0.25 shrank the gradient by about 3.9 per layer in the ten-layer network on the breast tumors with Glorot's weights, and since those weights pass the signal at constant scale, the variance recursion attributes the whole loss to the slope (predicted 4.25 per layer, measured 4.28 on the errors). The weights are the other half of the product: tanh and ReLU units with the uniform initialization kept their gradients level across layers but tiny, and of the two schemes tried for each, only the one matched to the activation, Glorot's for tanh and He's for ReLU, gave gradients a usable size. A ReLU unit whose weighted sum is never above zero has slope zero on every example; at a learning rate of 1.0 that froze whole layers in 5 of 30 three-layer networks, and with a leak, which gives every unit a slope, those five seeds diverged instead of training. At the output, the slope that saturates on its own is cancelled by the logarithm of the cross-entropy, so a confidently wrong sigmoid output at $z = -5$ gets a gradient about 150 times larger than under the squared error. These measurements are on one dataset, on training loss, with plain gradient descent at fixed learning rates.

[[multilayer-perceptron|The Multilayer Perceptron]] derives backpropagation, the algorithm that multiplies these slopes and weights layer by layer, checks it by finite differences, and compares networks of ReLU units with logistic regression and scikit-learn over 30 seeded datasets or splits, with paired tests. [[maximum-entropy-distributions|Maximum Entropy Distributions]] proves the property of the softmax that gives its temperature a meaning, and [[multinomial-and-softmax-regression|Multinomial and Softmax Regression]] treats the model a softmax output layer fits.

## In Python

The functions and their derivatives in NumPy, with the softmax computed stably:

```python
import numpy as np
from scipy.special import erf

def sigmoid(z):
    return 1 / (1 + np.exp(-z))          # derivative: s * (1 - s)

def relu(z):
    return np.maximum(z, 0)              # derivative: (z > 0)

def leaky_relu(z, alpha=0.01):
    return np.where(z > 0, z, alpha * z)

def gelu(z):
    return 0.5 * z * (1 + erf(z / np.sqrt(2)))

def softmax(Z):
    Z = Z - Z.max(axis=-1, keepdims=True)    # only differences matter
    E = np.exp(Z)
    return E / E.sum(axis=-1, keepdims=True)

print(softmax(np.array([1000.0, 1001.0, 1002.0])).round(4))   # [0.09   0.2447 0.6652]
```

The block printed the value in its comment under NumPy 2.2.5 on 26 December 2026. This sigmoid raises an overflow warning for large negative inputs (its result, 0, is still right); the version in the site's network code splits positive and negative inputs to avoid it. In scikit-learn, `MLPClassifier` and `MLPRegressor` take `activation="relu"` (the default), `"tanh"`, `"logistic"` or `"identity"` for the hidden layers, and choose the output activation from the task: a logistic output for binary or multilabel classification, a softmax for more than two classes, the identity for regression. They initialize every layer, whatever its activation, with Glorot's uniform bound $\sqrt{6/(n_{\text{in}} + n_{\text{out}})}$, or $\sqrt{2/(n_{\text{in}} + n_{\text{out}})}$ for `"logistic"`, and draw the biases from the same range; there is no option for He's initialization. (Options, outputs and initialization checked in the code of scikit-learn 1.6.1 on 26 December 2026.) How that initialization behaves in a deep ReLU network was not measured here. The numbers in this article are computed by `tools/experiments/data-science/activation-functions.py` in the site's repository, using the network code in `tools/experiments/data-science/nnet.py`.

## References

- Bengio, Y., Simard, P., and Frasconi, P. (1994). Learning long-term dependencies with gradient descent is difficult. *IEEE Transactions on Neural Networks*, 5(2), 157–166. Cited from Glorot and Bengio (2010).
- Glorot, X., and Bengio, Y. (2010). Understanding the difficulty of training deep feedforward neural networks. In *Proceedings of the Thirteenth International Conference on Artificial Intelligence and Statistics*, PMLR 9, 249–256.
- Glorot, X., Bordes, A., and Bengio, Y. (2011). Deep sparse rectifier neural networks. In *Proceedings of the Fourteenth International Conference on Artificial Intelligence and Statistics*, PMLR 15, 315–323.
- Goodfellow, I., Bengio, Y., and Courville, A. (2016). *Deep Learning*. MIT Press. https://www.deeplearningbook.org. Online edition, accessed 26 December 2026.
- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer. Corrected 12th printing (13 January 2017).
- He, K., Zhang, X., Ren, S., and Sun, J. (2015). Delving deep into rectifiers: Surpassing human-level performance on ImageNet classification. In *Proceedings of the IEEE International Conference on Computer Vision* (pp. 1026–1034). arXiv:1502.01852. The arXiv version 1 was consulted.
- Hendrycks, D., and Gimpel, K. (2016). Gaussian error linear units (GELUs). arXiv:1606.08415. Version 5 (2023).
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer. Corrected printing of 21 June 2023.
- LeCun, Y., Bottou, L., Orr, G. B., and Müller, K.-R. (1998). Efficient BackProp. In G. B. Orr and K.-R. Müller (Eds.), *Neural Networks: Tricks of the Trade* (Lecture Notes in Computer Science 1524, pp. 9–50). Springer.
- Maas, A. L., Hannun, A. Y., and Ng, A. Y. (2013). Rectifier nonlinearities improve neural network acoustic models. In *ICML Workshop on Deep Learning for Audio, Speech and Language Processing*.
- Nair, V., and Hinton, G. E. (2010). Rectified linear units improve restricted Boltzmann machines. In *Proceedings of the 27th International Conference on Machine Learning* (pp. 807–814).
- Wolberg, W., Mangasarian, O., Street, N., and Street, W. (1993). Breast Cancer Wisconsin (Diagnostic) [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5DW2B
