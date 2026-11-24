---
title: CPPNs and HyperNEAT
summary: Indirect encodings for neuroevolution. Compositional pattern-producing networks build images and other patterns by composing simple functions of coordinates, and HyperNEAT reads such a network as the connection pattern of a much larger neural network laid out in space. Activation functions and the regularities they produce, Picbreeder, substrates, scaling to higher resolution without further evolution, ES-HyperNEAT, and the cost of a bias toward regularity.
tags: evolutionary computation, neuroevolution, indirect encoding, CPPN, HyperNEAT, generative encoding
topic: neuroevolution
---

A compositional pattern-producing network (CPPN; Stanley, 2007) draws a pattern by composing simple functions of position, so its regularities follow from its functions: if $x$ reaches the output only through quantities even in $x$, the pattern is exactly mirror-symmetric, and periodic functions make it repeat. HyperNEAT reads a CPPN as a weight for every pair of neurons placed by the experimenter, $w = \mathrm{CPPN}(x_1, y_1, x_2, y_2)$. A hand-built CPPN gives identical banded weights at 5 to 65 neurons per row. On Gauci and Stanley's (2007) 11 by 11 visual discrimination task, solutions within 0.25 of the target averaged 24 CPPN connections, and high-quality CPPNs queried at 55 by 55 without further evolution expressed 8.3 million connections on average. On irregular problems, direct encodings outperform HyperNEAT (Clune et al., 2011).

The XOR networks of this unit had a few connections, and [[neat-augmenting-topologies|NEAT]] gave each one its own gene. Now suppose a network must look at an 11 by 11 grid of light sensors and mark, on an 11 by 11 grid of outputs, where the larger of two objects lies. Connecting every sensor to every output takes $121 \times 121 = 14{,}641$ weights. Yet the right answer has an obvious structure. Every sensor should do the same thing: excite the outputs near its own position. A rule that is true for one sensor is true for all of them. This article is about genomes that state such a rule once, instead of discovering it 121 times over.

NEAT and the [[fixed-topology-neuroevolution|weight-evolving methods]] before it encode networks **directly**. Each connection is a gene, so the genome for this task would have 14,641 weights to tune, one at a time. A direct encoding cannot say "the same rule everywhere". An **indirect** (or generative) encoding can. Its genome is a compact description that is expanded into the phenotype, and one gene can affect many parts of it.

Biology works this way. The human genome holds far fewer genes than the brain has connections, so the genome cannot list connections one by one. It describes instead a process that produces them. The regularities of the body, its symmetry and its repeated parts, come from reusing the same genetic information in many places.

This article follows one line of indirect encodings, developed by Kenneth Stanley and his colleagues. First, **compositional pattern-producing networks** (CPPNs) represent a pattern as a composition of simple functions of position (Stanley, 2007); we build five by hand. Then **HyperNEAT** reads a CPPN as the connectivity pattern of a neural network whose neurons have positions in space (Stanley, D'Ambrosio, and Gauci, 2009). We query one CPPN at five resolutions and return to the 11 by 11 task. Finally we weigh what this bias toward regularity costs. Both methods are evolved with NEAT, and both depend on what NEAT contributes: growth from small networks, crossover by historical markings, and [[speciation-in-neat|speciation]].

## Patterns as compositions of functions

Stanley (2007) starts from developmental biology. In an embryo, cells learn where they are from chemical gradients, and later structures are laid out relative to earlier ones. His observation is that the result of this process can be described without simulating it.

Let $x$ be the left-right coordinate. A gradient that peaks at the midline and falls off on both sides is the basis of bilateral symmetry. It is simply a symmetric function of $x$, such as a Gaussian or $|x|$. A row of segments along the head-to-tail axis $y$ is a periodic function such as $\sin(y)$. Feed the output of a symmetric function into a periodic one, and the result is two sets of segments with opposite polarity, mirrored about the midline. Each composition creates a new coordinate frame that later functions can build on. So the order of composition plays the role of developmental time (Stanley, 2007, §3.2).

A composition of many functions is naturally drawn as a graph. Coordinates enter at the inputs. Each node applies a function to the weighted sum of its inputs, and the output is the value of the pattern at that point. That graph is a neural network in all but name, with one difference. An ordinary artificial neural network generally uses sigmoids (and sometimes Gaussians) at its nodes. The composition graph may use any of a set of canonical functions at each node. Stanley named it a **compositional pattern-producing network** to avoid implying that it models a brain. The functions of a gradient-trained network, set out in [[activation-functions|Nonlinear Activation Functions]], must also pass a usable derivative back through every layer; a CPPN's functions need not, because NEAT evolves its weights.

To draw a two-dimensional image, the CPPN is queried once per pixel with that pixel's coordinates, and the output sets its intensity. Each pixel is computed independently of every other. There is no simulated growth and no interaction between neighboring cells, and the cost is one network activation per point (Stanley, 2007, §3.2 and §3.5).

{{figure: cppn-composition.svg | A three-node CPPN with the pattern each node produces over the square, black for -1 and white for +1. Follow the patterns from left to right. The input x is a left-to-right gradient. A Gaussian node fed by x turns it into a bright vertical band, symmetric about the center line because the Gaussian is even. The output node adds the band (weight 3), the vertical gradient y (weight 2) and a bias of -1, and passes the sum through a sigmoid. Notice that the result is still symmetric, though no node asked for symmetry: a shape that fades toward the bottom.}}

Querying one pixel by hand shows what "compose" means. Write $\mathrm{gauss}(z) = e^{-z^2}$ for the Gaussian and $\mathrm{sigmoid}(z) = 2/(1 + e^{-z}) - 1$ for the signed sigmoid. The CPPN in the figure computes $\mathrm{sigmoid}(3\,\mathrm{gauss}(2.5x) + 2y - 1)$.

- At the point $(0.5, 0.5)$ the hidden node receives $2.5 \times 0.5 = 1.25$ and outputs $e^{-1.5625} = 0.2096$. The output node's sum is $3 \times 0.2096 + 2 \times 0.5 - 1 = 0.6288$, and the pixel's value is $\mathrm{sigmoid}(0.6288) = 0.3045$.
- At the mirror point $(-0.5, 0.5)$ the hidden node receives $-1.25$. Because the Gaussian is even, it outputs the same 0.2096, so every later value is identical.
- At the center the Gaussian peaks at 1, and the pixel is $\mathrm{sigmoid}(2) = 0.7616$.

Nothing in the network says "be symmetric". The symmetry is a consequence of an even function sitting between $x$ and everything downstream of it. (Values from `tools/experiments/evolution/cppn_worked.py`, rounded to four decimals.)

**Example (cosine and sine nodes).** Replacing the Gaussian node with a cosine node changes the pattern's shape and keeps its symmetry; replacing it with a sine node breaks the symmetry. The cosine is even, $\cos(-z) = \cos(z)$, so mirror points give the hidden node the same output. The sine is odd, $\sin(-z) = -\sin(z)$, so the hidden output changes sign at the mirror point. The output node then receives different sums on the two sides, wherever the sine is not zero.

The general statement takes one line. If the output can be written as $g(e(x), y)$ with $e$ even, then its value at $(-x, y)$ is $g(e(-x), y) = g(e(x), y)$, its value at $(x, y)$. So a pattern is mirror-symmetric whenever $x$ reaches the output only through quantities that are themselves even in $x$, such as $\mathrm{gauss}(wx)$, $\lvert x \rvert$ or the distance $d$. An even function of a mixed argument, such as $\mathrm{gauss}(2y - x)$, does not qualify.

The choice of activation functions is what gives CPPNs their bias toward natural-looking regularity. Stanley (2007, §2.2) lists the regularities he wanted an encoding to produce, and each has a simple functional source:

| Regularity | Function that produces it |
|---|---|
| Symmetry | an even function of a coordinate: a Gaussian, $\lvert x \rvert$, or the distance $d$ from the center |
| Repetition | a periodic function: $\sin$, or $y \bmod 1$ for repeated frames that are not themselves symmetric |
| Repetition with variation | a periodic function combined with a non-periodic one, so the copies differ by position |
| Imperfect symmetry | a symmetric function combined with an asymmetric gradient such as $x$ itself |

In the paper's main image experiments the CPPNs received $x$, $y$ and the distance $d$ from the center as inputs. Including $d$ biases the patterns toward symmetry, but only radial symmetry. Bilateral symmetry still has to be built from functions of $x$ (Stanley, 2007, Fig. 6).

### Five hand-built CPPNs

The script `tools/experiments/evolution/cppn_patterns.py` measures how exact these regularities are. It renders five CPPNs written by hand, not evolved, at 96 by 96 pixels over $x, y \in [-1, 1]$, and saves them as grayscale images. It also measures two regularities directly on the pixel grid:

- the **mirror error**, the largest difference between a pixel and its mirror image across $x = 0$;
- the **period error**, the largest difference between $f(x, y)$ and $f(x + p, y)$ for a stated period $p$.

As before, $\mathrm{gauss}(z) = e^{-z^2}$ and the sigmoid is the signed version $2/(1 + e^{-z}) - 1$.

**Example (which patterns are mirror-symmetric).** Of the five formulas in the table below, patterns 1, 3 and 5 have a mirror error of exactly 0. In each of them $x$ enters only through a quantity that is even in $x$: $\mathrm{gauss}(2.5x)$, $\lvert x \rvert$, or the distance $d$. Patterns 2 and 4 pass $x$ through $\sin(4\pi x)$, which is odd.

| CPPN | What the image shows | Mirror error | Period error |
|---|---|---|---|
| $\mathrm{sigmoid}(3\,\mathrm{gauss}(2.5x) + 2y - 1)$ | a bright vertical band at the center, fading toward the bottom | 0.000 | |
| $\sin(4\pi x)\,\mathrm{gauss}(2y)$ | four light and four dark vertical bars across the middle | 1.999 | 0.000 ($p = 0.5$) |
| $\sin(6\pi\lvert x \rvert)\,\mathrm{sigmoid}(4y)$ | stripes that mirror each other about the center line | 0.000 | |
| $\sin(4\pi x)\,\mathrm{gauss}(2y - x)$ | the same bump repeated four times, each copy higher than the last | 1.959 | 0.411 ($p = 0.5$) |
| $\sin(5\pi d)\,\mathrm{gauss}(1.5d)$ | concentric rings fading outward | 0.000 | |

{{figure: five-cppns.svg | The five hand-built CPPNs rendered at 96 by 96 pixels. Compare each image with its mirror image across the vertical center line. Pattern 1 is exactly mirror-symmetric, and pattern 2 repeats exactly every 0.5 in x. Pattern 3 mirrors a set of stripes about the center line. Pattern 4 repeats a bump whose height shifts from copy to copy. Pattern 5 depends only on the distance from the center, so it is symmetric about every axis through it.}}

Only the first of the five is a CPPN in the strict sense of Stanley's (2007) formulation, in which every node applies its function to a weighted sum of its inputs. The other four multiply two functions, a step outside that formulation. They are written as formulas so that each isolates one regularity. An evolved CPPN would have to produce a similar effect by composition instead.

Each image's regularity can be read off its formula:

- The first image is exactly symmetric because $x$ enters only through a Gaussian.
- The second repeats exactly with period 0.5 and is not symmetric, because the sine is odd. Its mirror error is the full range of the pattern.
- The third composes a symmetric function, $\lvert x \rvert$, into a periodic one. This is Stanley's example of two sets of segments with opposite polarity.
- The fourth shows repetition with variation. The sine places four bumps, and the Gaussian of $2y - x$ moves each one vertically by an amount that depends on $x$. The brightest pixel in the column of each crest lies at $y = -0.432$, $-0.179$, $0.053$ and $0.305$, so the motif repeats but no two copies are identical.
- The fifth is symmetric about both axes because it depends only on $d$.

Small formulas, a few nodes each, give patterns whose regularity is exact. The regularity follows from the functions chosen, not from anything set pixel by pixel.

{{demo: cppn-editor | A CPPN with two hidden nodes, rendered on the same 96 by 96 grid as the figures. Choose a node, change its function, and drag the weights of its incoming connections; H2 can also take H1 as input, so functions can be composed. Watch the readout, which gives the network as formulas and its left-right mirror error. Preset 1 is the article's first CPPN.}}

Two experiments with the demo make the table concrete. Start from preset 1.

- Give the hidden node H1 any weight from $y$. The band tilts, and the mirror error, 0.000 before, becomes positive. The reason is that $x$ now reaches the output through a sum that is no longer even in $x$.
- Or change H1's function from gauss to linear. The band becomes a left-to-right ramp, and the symmetry disappears for the same reason.

Symmetry survives any edit that keeps $x$ entering only through quantities that are even in $x$. Changing the weight from $x$ into H1 reshapes the pattern but leaves the mirror error at 0. So does changing the weights of the output node's existing connections from H1, $y$ and the bias. With any such weights the CPPN computes $\mathrm{sigmoid}(a\,\mathrm{gauss}(wx) + by + c)$, in which $x$ still enters only through the Gaussian. For this CPPN, then, a mutation of an existing weight can vary the pattern but cannot break its symmetry. Only a structural change can: a new connection that brings $x$ to the output in a way that is not even, such as one from $y$ into the Gaussian node or one from $x$ straight to the output, or a change of the hidden node's function to one that is not even.

That is the bias in action: in this CPPN, weight mutations preserve the regularity, and only some structural changes can break it. The next section describes how such networks are evolved.

## CPPN-NEAT and interactive evolution

Stanley (2007) evolved CPPNs with an extension of NEAT, **CPPN-NEAT**. It changes NEAT in two places (Stanley, 2007, §3.4):

- Node genes gain a field for the activation function. A new node created by mutation takes a random function from a canonical set, including Gaussian, sigmoid and periodic functions.
- The compatibility distance used for speciation gains a term counting how many activation functions differ between two genomes. So networks with different functions can fall into different species.

The experiments in that paper used **interactive evolution**. A person looks at the images of the current population and picks one or two parents for the next generation. Fitness is the person's judgment, so speciation was switched off, but structural mutation still complexified the CPPNs over the generations. Stanley reports evolved images that elaborate on a symmetric theme, represent imperfect symmetry, and repeat a motif with variation (Stanley, 2007, §4.2 to §4.4).

**Picbreeder** turned this into a public website (Secretan et al., 2011). Visitors evolve images by selecting from a population of CPPN-generated pictures and publish the ones they like. They can also continue evolving images that others published, a step the paper calls **branching**. Branching addresses a basic limit of interactive evolution: a single person can judge only so many generations before tiring. On Picbreeder one user's lineage can be picked up by another, so an image can be the product of selection by many people in turn. The paper discusses the strengths of the approach and its shortcomings.

So far a CPPN has drawn pictures. The step that matters for neuroevolution is to make it draw a network.

## HyperNEAT: a CPPN as a connectivity pattern

A CPPN that maps two coordinates to an intensity draws a picture. HyperNEAT makes it draw a network instead. Its key step is to give the CPPN the coordinates of **two** points and to read the output as the weight of a connection between them (Gauci and Stanley, 2007; Stanley, D'Ambrosio, and Gauci, 2009):

$$w = \mathrm{CPPN}(x_1, y_1, x_2, y_2).$$

Here $(x_1, y_1)$ is the position of the source neuron and $(x_2, y_2)$ the position of the target. A four-input CPPN describes a pattern inside a four-dimensional hypercube, and each point of that hypercube is a possible connection. Hence the name: hypercube-based NEAT.

The neurons themselves are not evolved. The experimenter places them in a geometric layout called the **substrate**, with coordinates in $[-1, 1]$. One example is a grid of input neurons in the plane with a grid of output neurons above it. A network is built from the substrate in three steps:

1. Every potential connection on the substrate is queried in turn.
2. By the convention of Gauci and Stanley (2007), a connection whose CPPN output has magnitude at most 0.2 is not expressed.
3. Larger magnitudes are rescaled to between zero and a maximum weight of 3, keeping the sign.

The CPPN is evolved with NEAT. Each CPPN is evaluated by building its substrate network and running that network on the task.

Because the weight is a function of the two neurons' positions, the geometry of the substrate becomes meaningful. Suppose a CPPN computes a function of $x_1 - x_2$. Then every source neuron gets the same pattern of connections relative to its own position: a convolution-like, repeated motif, discovered once and expressed everywhere. A convolutional network, worked by hand in [[computer-vision|Computer Vision]], builds the same kind of shared local rule into its design, one kernel applied at every position; HyperNEAT has to evolve it. A CPPN symmetric in $x_1$ gives mirror-image connections on the two sides of the substrate. The regularities of CPPN images become regularities of connectivity.

This only helps if the experimenter's layout matches the geometry of the task, for example by placing sensors where they are in the world. HyperNEAT's results depend on that choice.

**Example (a weight matrix that depends on the offset alone).** Suppose a CPPN's output depends on $x_1 - x_2$ alone, and the neurons are evenly spaced. In its weight matrix, with a row per input and a column per output, every row is the row above it, shifted by one place. With spacing $h$, input $i$ sits at $-1 + ih$ and output $j$ at $-1 + jh$, so the entry in row $i$ and column $j$ is a function of $(i - j)h$. Moving one row down and one column right leaves $i - j$ unchanged, so each diagonal holds a single value. The next section builds such a matrix.

### One CPPN, several resolutions

The second part of `cppn_patterns.py` shows the mechanism on a one-dimensional substrate. It has a row of $n$ input neurons at $x_1 \in [-1, 1]$ and a row of $n$ output neurons at $x_2 \in [-1, 1]$. The hand-built connective CPPN is

$$w(x_1, x_2) = 1.4\,\mathrm{gauss}\big(2.5\,(x_1 - x_2)\big) - 0.4.$$

It excites outputs near each input and weakly inhibits distant ones. The threshold and rescaling of Gauci and Stanley (2007), implemented in the script as a linear map, turn a raw output $r$ into a weight:

$$w = \begin{cases} 0 & \text{if } |r| \le 0.2, \\ \mathrm{sign}(r)\,\dfrac{|r| - 0.2}{1 - 0.2} \times 3 & \text{otherwise.} \end{cases}$$

So raw outputs from 0.2 to 1 in magnitude map linearly onto weights from 0 to 3. Here are three queries into the output neuron at $x_2 = 0$, from `cppn_worked.py`:

| Source $x_1$ | $x_1 - x_2$ | $\mathrm{gauss}(2.5(x_1 - x_2))$ | Raw $r$ | Expressed weight |
|---|---|---|---|---|
| 0 | 0 | 1.0000 | 1.000 | $(1 - 0.2)/0.8 \times 3 = 3.000$ |
| $-0.5$ | $-0.5$ | 0.2096 | $-0.107$ | none ($\lvert r \rvert \le 0.2$) |
| $-1$ | $-1$ | 0.0019 | $-0.397$ | $-(0.397 - 0.2)/0.8 \times 3 = -0.740$ |

Now take five neurons per row, with coordinates $-1, -0.5, 0, 0.5, 1$. The raw outputs are 1 on the diagonal, $-0.107$ for neighbors 0.5 apart, $-0.397$ at distance 1 and $-0.400$ beyond. After the 0.2 threshold and rescaling:

- the diagonal weights are 3.000;
- neighboring connections are not expressed, because their magnitude is below 0.2;
- the rest are $-0.740$ or $-0.750$.

The resulting matrix is a band: the same rule in every row, shifted.

{{figure: substrate-weights.svg | Above, the five-neuron substrate with every expressed connection: each input excites the output directly above it with weight 3 (solid) and inhibits every output at least 1 away with a weight of about -0.74 (dashed), while outputs 0.5 away get no connection. Below, the full weight matrix for 9, 17 and 65 neurons per row, with each input's row in the matrix and each output's column. Notice that the band of excitation, the unconnected gap beside it and the uniform inhibition beyond have the same width in coordinates at every resolution; only the number of connections that draw them grows.}}

Queried without change on rows of 5, 9, 17, 33 and 65 neurons, the same CPPN gives:

| Neurons per row | Potential connections | Expressed | Excitatory | $w(0 \to 0)$ | $w(-0.5 \to 0)$ | Most active output |
|---|---|---|---|---|---|---|
| 5 | 25 | 17 | 5 | 3.0 | 0 | $-0.5$ (tie) |
| 9 | 81 | 67 | 25 | 3.0 | 0 | $-0.5$ |
| 17 | 289 | 235 | 79 | 3.0 | 0 | $-0.5$ |
| 33 | 1,089 | 933 | 333 | 3.0 | 0 | $-0.5$ |
| 65 | 4,225 | 3,619 | 1,363 | 3.0 | 0 | $-0.5$ |

Two things stay fixed as the substrate grows. The first is the weight between two given positions. It is the same at every resolution, because it is a function of the positions and not of the indices. (The grids here are nested, so positions such as 0 and $-0.5$ exist at every size.)

The second is the network's behavior. The last column is a one-dimensional version of the visual discrimination task from the opening:

- a large object covers $[-0.75, -0.25]$, and a small one a third as wide is centered at 0.5;
- input activation is scaled by $8/(n - 1)$, so that a finer grid does not deliver more total input;
- the most active output should mark the center of the large object.

It does at every resolution from 9 upward. At 5 neurons both objects cover a single input node, so they are indistinguishable. The two centers tie at activation 4.520, and the script reports the first. At 65 neurons the network has 3,619 expressed connections, and none of them was set individually.

### Visual discrimination at nine million connections

Back to the 11 by 11 task from the opening. Gauci and Stanley (2007) demonstrated HyperNEAT on it. The substrate was two 11 by 11 sheets, a visual field of on-off sensors and a target field of outputs. The network had to make the output at the center of the larger of two squares the most active, where one square was three times the width of the other. Each CPPN was scored on 75 placements of the two objects. With a population of 100 for 300 generations, averaged over 20 runs, HyperNEAT found near-perfect and often perfect solutions. The comparison method, a NEAT variant that evolved the 14,641 weights directly, did not learn the task effectively.

The best CPPN of each generation was then queried at 33 by 33 and 55 by 55, with input activation scaled for the smaller cells. It was evaluated without further evolution on all valid object placements, many of which do not exist at 11 by 11. Two sheets of $55 \times 55$ neurons have up to $55^4 = 9{,}150{,}625$ connections. The networks scaled almost perfectly: after the second generation, performance at the higher resolutions was not significantly different from 11 by 11. High-quality CPPNs expressed 8.3 million connections on average at 55 by 55.

The genomes were small. Take the solutions with average distance from the target under 0.25. The average CPPN among them had only 24 connections, while its 11 by 11 substrate had on average 12,827 of the 14,641 possible connections. That is a ratio of about 534 (Gauci and Stanley, 2007, §5.1). Stanley, D'Ambrosio and Gauci (2009) give the full account of the method, with the visual discrimination task and a food-gathering robot task.

HyperNEAT, then, does what the opening asked for: a CPPN of a few dozen connections stated the rule once. But one part of the network was still chosen by hand.

## ES-HyperNEAT: letting the CPPN place the neurons

In HyperNEAT the experimenter decides how many hidden neurons there are and where they sit, and a poor choice limits what the CPPN can express. Risi and Stanley (2012) proposed **evolvable-substrate HyperNEAT** (ES-HyperNEAT). It deduces the placement and density of hidden neurons from information already implicit in the CPPN's pattern of weights.

Risi and Stanley (2012) give the algorithm in full. In outline, it examines the weight pattern at increasing resolution with a quadtree. It subdivides where the pattern varies and places neurons there, so regions where the pattern carries more information receive more neurons. The paper tests the method on multi-task, maze navigation and modular retina domains. It reports networks with neural topography and geometric regularity.

## The cost of a bias toward regularity

It is tempting to conclude that an indirect encoding is simply better. But it is a bet that the problem is regular, and the bet can fail.

Clune, Stanley, Pennock and Ofria (2011) measured what happens then. They used three problems whose regularity they could adjust:

- matching a target set of weights;
- mirroring input bits to outputs;
- evolving gaits for a simulated four-legged robot, made less regular by giving it faulty joints.

The direct-encoding controls were fixed-topology NEAT, and on the robot also NEAT itself. In all three problems, HyperNEAT's performance rose with the regularity of the problem, and it outperformed the controls on the most regular versions. When regularity was low, the direct encodings outperformed HyperNEAT.

**Example (90% regular target weights).** In one target-weights problem, 90% of the weights share one value and the other 10% have random values. In the early generations HyperNEAT brought its weights close to the common value, and then it stalled. Over the hundreds of generations that followed it did not discover how to make the exceptions needed for the other 10%. By generation 1,000 the direct encoding had caught up on this problem and was ahead on every less regular one. "The same value everywhere" is easy for a CPPN to express; scattered exceptions are not.

The authors' remedy, **HybrID**, runs HyperNEAT first and then refines the resulting weights with a direct encoding. It matched HyperNEAT on regular problems and outperformed it on problems with some irregularity. That suggests an indirect encoding may work best as the first stage of a search. It lays down the regular pattern, and a separate process, perhaps learning, adds the irregular details (Clune et al., 2011).

Two other limits follow from the design:

- **The substrate's geometry is supplied by the experimenter.** HyperNEAT is only as good as the layout's match to the task. ES-HyperNEAT relaxes this for hidden neurons, not for inputs and outputs.
- **Building the network costs time.** Querying a CPPN for every potential connection costs time proportional to the number of connections. Gauci and Stanley (2007) report 3.2 minutes on a 2.0 GHz processor to build an eight-million-connection network, though only 0.09 seconds to run it on one trial.

## Related ideas

A CPPN is an evolved function of coordinates, much as a [[program-trees-in-genetic-programming|genetic program]] is an evolved expression. The difference is that the CPPN is a graph of weighted sums and canonical functions, and it is grown by NEAT. Searching for variety rather than for one objective, as Picbreeder's users did, is the subject of [[map-elites-and-novelty-search|MAP-Elites and novelty search]]. The course's [[coevolving-soft-robots-with-neat|soft-robot project]] encoded its 5 by 5 voxel bodies directly, voxel by voxel, alongside NEAT controllers. [[evolutionary-robotics|Evolutionary robotics]] covers the wider field of evolving bodies and controllers.

## What we have learned

An indirect encoding states a rule once and expands it everywhere. A CPPN does this by composing simple functions of position: an even function between $x$ and the output makes a pattern exactly symmetric, as the mirror error of 0.000 showed, and a periodic one makes it repeat. HyperNEAT reads the same kind of network as a function from pairs of neuron positions to weights. One hand-built CPPN gave the same band of weights at every resolution from 5 to 65 neurons per row. On the visual discrimination task, the solutions within 0.25 of the target averaged 24 CPPN connections, against 12,827 connections on average in their 11 by 11 networks; queried at 55 by 55, high-quality CPPNs expressed 8.3 million connections on average. The price is a bias: when a problem is irregular, the direct encodings win, and even on target weights that were 90% regular HyperNEAT never made the exceptions.

Every method in this unit so far has evolved a network on a task that was cheap to evaluate, and has set every weight by evolution. Deep learning trains weights by gradient descent, and an evaluation is a full training run. [[evolutionary-neural-architecture-search|Evolutionary neural architecture search]] describes how evolution is used there to design only the architecture of a deep network, and how it compares with random search.

## References

- Clune, J., Stanley, K. O., Pennock, R. T., and Ofria, C. (2011). On the performance of indirect encoding across the continuum of regularity. *IEEE Transactions on Evolutionary Computation*, 15(3), 346–367.
- Gauci, J., and Stanley, K. O. (2007). Generating large-scale neural networks through discovering geometric regularities. In *Proceedings of the 9th Annual Conference on Genetic and Evolutionary Computation (GECCO 2007)*, 997–1004. ACM.
- Risi, S., and Stanley, K. O. (2012). An enhanced hypercube-based encoding for evolving the placement, density, and connectivity of neurons. *Artificial Life*, 18(4), 331–363.
- Secretan, J., Beato, N., D'Ambrosio, D. B., Rodriguez, A., Campbell, A., Folsom-Kovarik, J. T., and Stanley, K. O. (2011). Picbreeder: A case study in collaborative evolutionary exploration of design space. *Evolutionary Computation*, 19(3), 373–403.
- Stanley, K. O. (2007). Compositional pattern producing networks: A novel abstraction of development. *Genetic Programming and Evolvable Machines*, 8(2), 131–162.
- Stanley, K. O., D'Ambrosio, D. B., and Gauci, J. (2009). A hypercube-based encoding for evolving large-scale neural networks. *Artificial Life*, 15(2), 185–212.
