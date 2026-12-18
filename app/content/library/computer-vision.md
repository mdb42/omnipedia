---
title: Computer Vision
summary: How programs extract information from images. Images as arrays of numbers and the main vision tasks, why a plain network suits images poorly, convolution worked by hand on a handwritten 7 with ReLU and max pooling, convolutional networks from LeNet-5 to AlexNet, MNIST, ImageNet and what its benchmark did and did not measure, a seeded experiment in which shifting test digits by one pixel costs logistic regression 54 points of accuracy and a small convolutional network 37, and the shortcuts and biases that limit vision models in practice. Worked problems on equivariance, why pooling is only partly invariant, and training on shifted digits.
tags: data science, computer vision, convolutional neural networks, convolution, image classification, ImageNet, deep learning
parent: artificial-intelligence-in-data-science
---

Convolution slides a small kernel of weights across an image, $F_{ij} = \sum_{u,v} K_{uv} X_{i+u,\,j+v}$; with the same weights at every position it is equivariant to shifts up to the image border, and $2 \times 2$ max pooling adds only partial invariance. In a seeded experiment on scikit-learn's 8 by 8 digits (30 random half splits, medians), logistic regression, a 64-unit MLP and an 810-parameter convolutional network score 0.961, 0.971 and 0.973 on test digits as drawn, but shifting them one pixel cuts accuracy to 0.422, 0.454 and 0.601. Training on shifted copies raises the network to 0.923 on shifted digits. The article also covers MNIST, ImageNet and AlexNet (15.3% top-5 error in 2012), and shortcut learning and unequal error rates across groups, which aggregate test accuracy does not reveal.

To a program, the handwritten 7 below is 64 numbers. It comes from the digits data shipped with scikit-learn, 1,797 images of 8 by 8 pixels made from digits that people wrote on preprinted forms (Alpaydin and Kaynak, 1998). Each digit was scanned as a 32 by 32 black-and-white bitmap, and each of the 64 numbers counts the inked pixels in one 4 by 4 block of it, from 0 (background) to 16 (full ink), so it acts as a gray level:

```text
 0  0  7  8 13 16 15  1
 0  0  7  7  4 11 12  0
 0  0  0  0  8 13  1  0
 0  4  8  8 15 15  6  0
 0  2 11 15 15  4  0  0
 0  0  0 16  5  0  0  0
 0  0  9 15  1  0  0  0
 0  0 13  5  0  0  0  0
```

A person sees a horizontal bar at the top, a short bar crossing the middle, and a stroke falling to the lower left, and so a 7. Nothing in the table says "bar" or "stroke". **Computer vision** is the part of artificial intelligence that builds programs to get from arrays like this one to statements about what they show: which digit, whether there is a pedestrian in front of the car, where the tumor's boundary lies. This article describes the representation, the operation at the center of modern vision models, **convolution**, worked by hand on this 7, the networks built from it, the benchmark that made them famous, an experiment on what they do and do not buy, and the ways vision models fail.

## Images as arrays

A grayscale image of height $H$ and width $W$ is an $H \times W$ array of intensities. A color image stores three such arrays, one each for red, green and blue, so it is an $H \times W \times 3$ array; James, Witten, Hastie and Tibshirani (2021, §10.3) call such a three-dimensional array a **feature map**, with two spatial axes and a third **channel** axis. A photograph of 4,000 by 4,000 pixels therefore holds 48 million numbers. A video is a sequence of such arrays over time. The pixel values are usually rescaled before modeling, to the interval 0 to 1 or to mean 0 and standard deviation 1, for the same reasons inputs are standardized in any [[k-nearest-neighbors|distance-based]] or [[multilayer-perceptron|gradient-trained]] model.

The array is all a program receives, which is why vision was long considered hard. Lighthill's 1972 survey of artificial intelligence found that "even the recognition of printed and typewritten characters posed a quite surprising degree of difficulty, while the recognition of handwritten characters appears completely out of reach" (Lighthill, 1973, §3). The rest of this article is in part the story of how that changed.

## The tasks

Vision systems are built for several kinds of output.

| Task | Input | Output | Example |
|---|---|---|---|
| Image classification | an image | one label (or a ranked list of labels) for the whole image | which digit; which of 1,000 object categories |
| Object detection | an image | a labeled box around each object of interest | pedestrians and cyclists in a street scene |
| Segmentation | an image | a label for every pixel, or a division into regions | the outline of an organ in a scan |
| Captioning | an image | a sentence describing it | "a dog sitting on grass" |
| Generation | text, noise or another image | a new image | an image from a written description; see [[generative-ai|Generative AI]] |

The ImageNet challenge discussed below ran classification, single-object localization and object detection tasks (Russakovsky et al., 2015, §2). Segmentation comes in two forms: **semantic segmentation** assigns a class label to each pixel ("road", "car", "sky"), while segmentation in the older, unsupervised sense divides an image into coherent regions without naming them, which is [[introduction-to-unsupervised-learning|clustering]] applied to pixels. Captioning and generation join vision to language, and the [[natural-language-processing|language article]] covers the other half.

## Why a plain network suits images poorly

Any supervised method can be applied to images by flattening each one into a vector, 64 numbers for the digits, and treating the pixels as ordinary inputs. [[logistic-regression|Logistic regression]] on the 64 digit pixels is already accurate, about 96% in the experiment below. LeCun, Bottou, Bengio and Haffner (1998, §II) explain why this approach does not scale to real images. First, a fully connected layer needs a weight for every pair of pixel and unit, so on images of several hundred pixels a first layer of 100 units already has several tens of thousands of weights, and such a network has no built-in invariance to shifts or local distortions of the input, which they call its main deficiency. Second, such a network ignores the image's layout: "the input variables can be presented in any (fixed) order without affecting the outcome of the training", whereas in images "variables (or pixels) that are spatially or temporally nearby are highly correlated" (LeCun et al., 1998, §II). A model that treats pixel (3, 4) and pixel (3, 5) as unrelated inputs must learn separately, from data, that a stroke is a stroke wherever it falls.

## Convolution worked by hand

A **filter**, or **kernel**, is a small array of weights. Convolution slides it across the image and, at each position, multiplies the kernel's weights by the pixels beneath them and adds the products. With a $3 \times 3$ kernel $K$ and image $X$, the output at row $i$ and column $j$ is

$$F_{ij} = \sum_{u=0}^{2} \sum_{v=0}^{2} K_{uv} \, X_{i+u,\, j+v}.$$

The output array $F$ is again called a **feature map**. If the kernel stays entirely inside the image (a "valid" convolution), an $8 \times 8$ image gives a $6 \times 6$ map. Strictly, this formula is cross-correlation; the convolution of signal processing flips the kernel first, using $K_{2-u,\,2-v}$. Neural network libraries compute the formula above and call it convolution, and since the kernel's weights are learned, the flip makes no difference to what a network can represent.

Take the kernel

$$K = \begin{pmatrix} -1 & 0 & 1 \\ -1 & 0 & 1 \\ -1 & 0 & 1 \end{pmatrix},$$

a vertical-edge detector (the Prewitt kernel). It subtracts the column on the left of each $3 \times 3$ window from the column on the right, so it is large and positive where the image gets brighter from left to right, large and negative where it gets darker, and near zero where the image is uniform. For the window whose top-left corner is at row 1, column 2 (counting from 0), the pixels and their products with $K$ are

$$\begin{pmatrix} 7 & 7 & 4 \\ 0 & 0 & 8 \\ 8 & 8 & 15 \end{pmatrix} \longrightarrow \begin{pmatrix} -7 & 0 & 4 \\ 0 & 0 & 8 \\ -8 & 0 & 15 \end{pmatrix}, \qquad F_{1,2} = -7 + 4 + 8 - 8 + 15 = 12.$$

Doing the same at all 36 positions gives the feature map

```text
 14  15  11  25   3 -39
 15  11  12  24  -8 -39
 19  17  19   9 -31 -32
 19  33  16 -20 -29 -19
 20  44   1 -42 -21  -4
 22  36 -16 -36  -6   0
```

The positive values trace the left edge of the 7, where ink begins; the negative values trace its right edge, where ink ends. The diagonal of large negative values from the top right to the bottom center is the right-hand side of the falling stroke. The same kernel transposed, with $-1$s in the top row and $1$s in the bottom, responds to horizontal edges instead, and for this image it is largest (33) at the upper edge of the short bar across the middle.

Two more operations complete the basic building block. A **ReLU** replaces negative values by zero, keeping only the "ink begins here" responses ([[activation-functions|Nonlinear Activation Functions]] covers ReLU and its alternatives). **Max pooling** then divides the map into $2 \times 2$ blocks and keeps the largest value of each, halving the height and width:

$$\text{ReLU, then pool:}\quad \begin{pmatrix} 15 & 25 & 3 \\ 33 & 19 & 0 \\ 44 & 1 & 0 \end{pmatrix}.$$

{{figure: convolution-worked.svg | The handwritten 7 (left), the 6 × 6 map produced by the vertical-edge kernel, with positive responses in blue along the left edge of the ink and negative responses in orange along the right edge, the map after ReLU, and the 3 × 3 result of 2 × 2 max pooling. The yellow box marks the window worked in the text and the map entry it produces, 12.}}

The pooled map says, coarsely, where in the image there are left edges of strokes: strongly in the lower left and the upper middle, hardly at all on the right. Pooling discards exactly where within each $2 \times 2$ block the edge was, which is the point. In LeCun et al.'s words, once a feature has been detected "its exact location becomes less important. Only its approximate position relative to other features is relevant" (1998, §II.A).

## Convolutional networks

A **convolutional neural network** (CNN) is a neural network whose early layers are convolutions. Instead of fixing kernels such as the edge detector above, it learns their weights by [[multilayer-perceptron|backpropagation]], like any other weights. LeCun et al. (1998, §II.A) name the three architectural ideas: **local receptive fields** (each unit sees only a small patch of the layer below), **shared weights** (the same kernel is applied at every position, so a feature learned in one place is detected everywhere), and spatial **subsampling**, of which pooling is the common modern form. A layer applies many kernels at once, producing one feature map per kernel, and the next layer's kernels look across all of those maps, so that later layers combine edges into strokes, strokes into parts and parts into objects. After several such layers the maps are flattened and passed to ordinary fully connected layers that make the final prediction.

Weight sharing is what makes the approach economical. The small network trained in the experiment below has 8 kernels of $3 \times 3$ weights plus a bias each, 80 parameters, followed by a dense layer from the $3 \times 3 \times 8 = 72$ pooled values to 10 classes, 730 parameters: 810 in all. A network with one fully connected hidden layer of 64 units on the same images needs 4,810.

Shared weights also give convolution a useful property. LeCun et al. (1998, §II.A) put it this way: "if the input image is shifted, the feature map output will be shifted by the same amount, but will be left unchanged otherwise". Convolution is **equivariant** to shifts: move the 7 one pixel to the right and its edge map moves one pixel to the right too. Pooling then makes the summary partly **invariant**, unchanged by small shifts, though only partly, since a shift that crosses a pooling block boundary still changes the result.

## An experiment: shifting the digits by one pixel

How much does that matter in practice? The experiment trains three classifiers on half of the 1,797 digits and tests them on the other half, as drawn and shifted by one pixel in each of four directions, over 30 random splits. The classifiers are multinomial [[logistic-regression|logistic regression]] on the 64 pixels, a [[multilayer-perceptron|multilayer perceptron]] with one hidden layer of 64 ReLU units (scikit-learn's `MLPClassifier`), and the small convolutional network described above (8 learned $3 \times 3$ kernels, ReLU, $2 \times 2$ max pooling, a softmax output), written in NumPy for this article, checked against finite differences (largest relative error $1.6 \times 10^{-5}$), and trained with Adam for 60 epochs. None of them saw a shifted image in training.

| Model | Parameters | Accuracy, test digits as drawn | Accuracy, shifted one pixel | Drop |
|---|---|---|---|---|
| Logistic regression | 650 | 0.961 (IQR 0.008) | 0.422 (IQR 0.013) | 0.539 |
| MLP, 64 hidden units | 4,810 | 0.971 (IQR 0.008) | 0.454 (IQR 0.024) | 0.518 |
| Small CNN | 810 | 0.973 (IQR 0.011) | 0.601 (IQR 0.031) | 0.373 |

Values are medians over the 30 splits; the shifted accuracy is the mean over the four directions, and the drop is the median of the per-split differences.

{{figure: shift-accuracy.svg | Test accuracy of three classifiers on 899 handwritten digits, as drawn (circles) and shifted by one pixel (squares), with medians and interquartile ranges over 30 splits. All three are about equally accurate on digits drawn the way they were trained on. A one-pixel shift costs logistic regression and the MLP more than half their accuracy; the convolutional network loses much less, but still loses over a third.}}

On digits like the training digits, the three models are nearly equally good, and the convolutional network's advantage is small. On shifted digits the difference is large: logistic regression and the MLP fall to about 42% and 45%, the convolutional network to 60%. The network's structure, not its size, accounts for this: it has fewer parameters than the MLP. The experiment also shows the limit of that structure. On images only eight pixels wide, a shift of one pixel moves the digit by an eighth of its width, and one layer of $2 \times 2$ pooling absorbs only part of that. The network is more robust to shifts, not immune to them.

The standard remedy is to show the model what it should ignore. **Data augmentation** replicates each training image with small natural distortions such as shifts, zooms, rotations and flips, a form of regularization that James et al. (2021, §10.3.4) compare in spirit to ridge regression. LeCun et al. (1998, §III.B) did this for their digit recognizer, adding 540,000 randomly distorted copies to the 60,000 training images.

## MNIST, ImageNet and AlexNet

**MNIST.** The benchmark that LeCun et al. (1998, §III.A) assembled from two US National Institute of Standards and Technology databases, one written by Census Bureau employees and one by high-school students, is the Modified NIST set: 60,000 training and 10,000 test images of handwritten digits, size-normalized and centered in $28 \times 28$ fields. Their convolutional network LeNet-5 reached a test error of 0.95% on it (§III.B), and the same paper reports a recognizer of this kind deployed commercially to read checks. Neural networks had been reading handwritten digits since LeCun and colleagues' work on postal ZIP codes at the end of the 1980s (LeCun et al., 1989); MNIST, which the 1998 paper describes in full, became a widely used test set.

**ImageNet.** Digits are a small, clean problem. Deng, Dong, Socher, Li, Li and Fei-Fei (2009) set out to build a dataset at the scale of the visual world: an image collection organized by the noun hierarchy of the WordNet lexical database, with the goal of an average of 500 to 1,000 clean, full-resolution images for most of WordNet's roughly 80,000 noun concepts. At publication it held 3.2 million images in 5,247 categories, collected from the web and checked by workers on Amazon Mechanical Turk (Deng et al., 2009, abstract and §3). From 2010 the **ImageNet Large Scale Visual Recognition Challenge** (ILSVRC) used a subset of 1,000 categories with about 1.2 million training images and ran as an annual competition (Russakovsky et al., 2015, §1 and §3.1). Between 2010 and 2014 the winning classification error fell from 28.2% to 6.7% (Russakovsky et al., 2015, §6.1). Classification error on ImageNet is usually reported as **top-5 error**, the share of test images whose correct label is not among the model's five most probable labels, since many images contain several objects and some categories are hard to tell apart.

**AlexNet.** The largest single step came in 2012. Krizhevsky, Sutskever and Hinton (2012) trained a convolutional network with 60 million parameters and 650,000 neurons, in five convolutional layers, some followed by max pooling, and three fully connected layers ending in a 1,000-way softmax. Several of its choices became standard: ReLU activations, which they report trained several times faster than tanh units (§3.1); **dropout**, which zeroes each hidden unit's output with probability 0.5 during training, to reduce overfitting in the fully connected layers (§4.2); data augmentation by cropping and reflecting the images (§4.1); and training on graphics processors, two of them for five to six days (§1). A variant entered in ILSVRC-2012 achieved a winning top-5 test error of 15.3%, against 26.2% for the second-best entry (abstract). The 2014 winner, GoogLeNet, was again a convolutional network, with a design that allowed its builders to increase both its depth and its width (Russakovsky et al., 2015, §5.1).

**What the benchmark measured.** Russakovsky et al. (2015, §6.4) compared the 2014 winner, GoogLeNet, with people. One expert annotator who had trained on 500 images labeled 1,500 test images with a top-5 error of 5.1%, against 6.8% for GoogLeNet on the same images; a second annotator, trained on 100 images, had 12.0% on 258 images, with the largest share of the errors (48.8%) coming from failing to consider the correct category among the 1,000 at all. The comparison is often summarized as "computers surpassed humans on ImageNet" in the years after, and the details show why such summaries need care: the human figure comes from one or two trained annotators, and top-5 error on a fixed set of categories is a narrow task. Geirhos et al. (2020, §6.1) make the general point: a dataset like ImageNet was intended to measure object recognition, but models can score well on it by means other than recognizing objects the way people do, and "a dataset is useful only for as long as it is a good proxy for the ability one is actually interested in".

## Where vision models fail

**Shortcuts.** Geirhos et al. (2020) collect many cases of what they call **shortcut learning**: decision rules that perform well on standard benchmarks but "fail to transfer to more challenging testing conditions, such as real-world scenarios" (abstract). A classifier that has seen cows mostly on grass may fail on a cow at the beach, because "grass" was a reliable predictor in its training data (§1, §4.1). Networks trained to detect pneumonia in chest X-rays did better on new scans from the hospital systems they were trained on than on scans from other systems in 3 of 5 comparisons; a network could identify the hospital system of a scan almost perfectly (99.95% and 99.98% of test scans for two of the three systems), for example from a metal token that technicians place in the corner of the image, and because the systems' pneumonia rates differed greatly, such cues could stand in for the disease (Zech et al., 2018, abstract and Figure 2). Geirhos et al. (2020, §1) cite the case as a model that learned the hospital rather than the disease. Standard ImageNet-trained networks also rely heavily on texture, so an image of a cat with the surface texture of an elephant is classified as an elephant (§4.2). The shift experiment above is a small, controlled case of a related failure: models that do well on data like their training data and fail under a change that leaves the correct answer unchanged.

**Adversarial examples and small perturbations.** Shifting an image by a few pixels, rotating it, adding a little noise or blur, or changing the background can change a network's prediction completely, and adversarial examples, tiny changes chosen deliberately, can derail it while remaining invisible to people (Geirhos et al., 2020, §4.3 and §5).

**Unequal performance across groups.** Buolamwini and Gebru (2018) evaluated three commercial systems that classify the gender of a face on a benchmark balanced by gender and skin type. All three had their highest error rates for darker-skinned women, up to 34.7%, while the largest error for lighter-skinned men was 0.8% (abstract and Table 4). They also found the two face datasets they examined composed overwhelmingly of lighter-skinned subjects, 79.6% and 86.2% (abstract). The [[ai-risks-and-ethics|risks article]] takes up how such disparities are measured and why they arise.

None of these failures is visible in an aggregate accuracy on a test set drawn like the training set. Checking a vision model means testing it on the conditions it will meet: other hospitals, other cameras, other lighting, other populations, and deliberately shifted or corrupted versions of the test images.

## Worked problems

These problems were written for this article and use its handwritten 7 and its shift experiment. The script `tools/experiments/data-science/computer-vision.py` computes every number in them and asserts it.

**Problem 1 (equivariance, proved and checked).** *Prove LeCun et al.'s statement that shifting the input shifts the feature map by the same amount, state exactly where it fails on a finite image, and check it on the 7 shifted one pixel to the right.*

*Solution.* Let $X'$ be the image shifted right by one column, $X'_{r,\,c} = X_{r,\,c-1}$ for $c \ge 1$, with column 0 filled with background. The valid map of $X'$ at row $i$ and column $j \ge 1$ is

$$F'_{ij} = \sum_{u=0}^{2}\sum_{v=0}^{2} K_{uv}\,X'_{i+u,\,j+v} = \sum_{u=0}^{2}\sum_{v=0}^{2} K_{uv}\,X_{i+u,\,j-1+v} = F_{i,\,j-1},$$

because every column the window touches, $j + v \ge 1$, is a shifted column of $X$. The same kernel at every position is what makes the second sum the original map: with a different kernel at each position, as in a fully connected layer, the step fails. Two parts of the map are not covered. Column 0 of $F'$ uses the filled-in background column, so it is new, and the original's last column, 5, has no counterpart, because the image's last column was pushed out of the frame. For the 7, columns 1 to 5 of the shifted map equal columns 0 to 4 of the original exactly. The new column 0 is $(0, 4, 6, 6, 2, 0)$, and the lost column 5 is $(-39, -39, -32, -19, -4, 0)$, the strong right-edge responses of the top bar and the falling stroke; the only ink pushed out of the frame is a single pixel of value 1 in the top row. The script also checks the identity, for right and downward shifts, on 200 random images and kernels. Convolution is equivariant up to the border, and on an 8 by 8 image the border is a large share of the map.

**Problem 2 (why pooling is only partly invariant).** *Compute the pooled map of the shifted 7 and compare it with the original. Then shift by two pixels.*

*Solution.* After ReLU and $2 \times 2$ pooling, the shifted 7 gives

$$\begin{pmatrix} 15 & 15 & 25 \\ 19 & 33 & 9 \\ 22 & 44 & 0 \end{pmatrix} \quad\text{against}\quad \begin{pmatrix} 15 & 25 & 3 \\ 33 & 19 & 0 \\ 44 & 1 & 0 \end{pmatrix},$$

and 7 of the 9 entries differ. A shift of one pixel moves each response across the boundary of a pooling block whenever it sat in the block's right-hand column, so the block that holds the maximum changes, and the layer passes on a different summary. A shift of two pixels, a whole block, is different: the pooled map of the 7 shifted by two pixels is the original pooled map moved one block to the right, with a new first column $(4, 6, 2)$. So $2 \times 2$ pooling is not invariant to shifts in general; it turns a shift by its own width into a shift of the pooled map, and leaves other shifts to the layers after it. That is one reason the convolutional network of the experiment loses 37 points on shifted digits rather than 0: neither the pooling nor the dense layer after it is invariant to a one-pixel shift, and the border loses a column. LeCun et al. (1998, §II.A) describe pooling as reducing sensitivity to shifts and distortions, which is the correct, weaker claim.

**Problem 3 (does showing the shifts fix the problem?).** *Train logistic regression and the small convolutional network on each training half together with its four one-pixel shifts, 4,490 images, and test as before. Give the network 12 epochs, the same number of gradient steps as 60 epochs on the original training half.*

*Solution.* Medians over the 30 splits:

| Model, trained on shifted copies too | Test digits as drawn | Shifted one pixel |
|---|---|---|
| Logistic regression | 0.890 (IQR 0.011) | 0.761 (IQR 0.006) |
| Small CNN | 0.974 (IQR 0.011) | 0.923 (IQR 0.015) |

Augmentation helps both models on shifted digits: logistic regression rises from 0.422 to 0.761 and the network from 0.601 to 0.923. The two models differ in what it costs. The network keeps its accuracy on digits as drawn (0.974, against 0.973 without augmentation), while logistic regression falls from 0.961 to 0.890. A likely reason, not tested here, is that a linear classifier has one weight per pixel for each class, and a weight cannot favor ink at pixel (3, 4) for unshifted 7s and at (3, 5) for shifted ones without blurring both. The network detects a stroke with the same kernel wherever it is, so learning the shifted copies costs it little. Augmentation and architecture are complements: the data say which changes should not matter, and weight sharing makes those changes cheap to learn. With the same number of gradient steps, the augmented network is still 5 points below its unshifted accuracy, so this experiment does not show how far longer training would close the gap.

## Open questions

- **How much would a second convolutional layer add?** The experiment's network has one layer of 8 kernels. Adding a second convolution and pooling stage, with the parameter count held near 810, and repeating the 30 splits with and without augmentation, would separate the effect of depth from that of size on shifted digits.
- **How much of the remaining gap is training length?** Problem 3 matched gradient steps. Training the augmented network for 60 epochs on 4,490 images, five times the steps, would show whether its shifted accuracy approaches its accuracy on digits as drawn.
- **Does global average pooling remove the shift sensitivity?** Replacing the dense layer by an average over each feature map's positions makes the network nearly invariant to shifts by construction. Measuring its accuracy as drawn and shifted on the same splits would show what that invariance costs on digits whose position carries information.
- **Do the vision results carry to larger images?** On 8 by 8 digits a one-pixel shift moves an eighth of the image. Repeating the experiment on MNIST's 28 by 28 digits with shifts of one to four pixels would show how the accuracy loss scales with the shift as a share of the image.

## Where it leads

Images are not the only data with structure a network can exploit: [[natural-language-processing|Natural Language Processing]], the next article of the unit, treats text, where attention plays the role that convolution plays here. The neural network articles of this collection, from [[introduction-to-neural-networks|Introduction to Neural Networks]] to [[multilayer-perceptron|The Multilayer Perceptron]], prove the training method the network above uses. Convolutional architectures beyond this overview (residual networks, normalization, transfer learning), detection and segmentation have no articles of their own yet; they are natural subjects for a later collection on deep learning. The evolutionary computing course's [[neuroevolution|Neuroevolution]] trains networks without gradients, and the library's [[anthropic-research]] notes on interpretability ask what trained networks compute internally. For vision models in particular, the Distill [[original-distill-circuits-thread|Circuits thread]] tried to reverse engineer the convolutional network InceptionV1 neuron by neuron, reporting curve and high-low frequency detectors and equivariant copies of features, learned counterparts of the hand-set edge kernel above. Reading features off single neurons gets harder when a network stores more features than it has neurons, which [[toy-models-of-superposition|Toy Models of Superposition]] demonstrates in small networks and argues is the main obstacle to that approach.

## In Python

The worked convolution is one call in SciPy, whose `correlate2d` computes the formula above (and `convolve2d` the flipped version, which for this kernel gives the same map with the signs reversed):

```python
import numpy as np
from scipy.signal import correlate2d
from sklearn.datasets import load_digits

img = load_digits().images[7]                 # the 7, gray levels 0-16
K = np.array([[-1, 0, 1]] * 3)                # vertical-edge (Prewitt) kernel
F = correlate2d(img, K, mode="valid")         # 6 x 6 feature map
pooled = np.maximum(F, 0).reshape(3, 2, 3, 2).max(axis=(1, 3))
print(F.astype(int), pooled.astype(int), sep="\n\n")
```

Real convolutional networks are built with a deep learning library such as PyTorch (whose `torchvision` package adds image datasets, transforms and pretrained models) or Keras, which provide convolution, pooling, automatic differentiation and GPU training. The worked example, the network written from scratch, its gradient check and the shift experiment are computed by `tools/experiments/data-science/computer-vision.py` in the site's repository; the library's [[building-self-attention|Building Self-Attention Step by Step]] shows the same from-scratch approach for the attention layers used in language models.

## References

- Alpaydin, E., and Kaynak, C. (1998). Optical Recognition of Handwritten Digits [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C50P49. The scikit-learn digits are a copy of its test part.
- Buolamwini, J., and Gebru, T. (2018). Gender shades: Intersectional accuracy disparities in commercial gender classification. In *Proceedings of the 1st Conference on Fairness, Accountability and Transparency*, PMLR 81, 77–91.
- Deng, J., Dong, W., Socher, R., Li, L.-J., Li, K., and Fei-Fei, L. (2009). ImageNet: A large-scale hierarchical image database. In *IEEE Conference on Computer Vision and Pattern Recognition* (pp. 248–255).
- Geirhos, R., Jacobsen, J.-H., Michaelis, C., Zemel, R., Brendel, W., Bethge, M., and Wichmann, F. A. (2020). Shortcut learning in deep neural networks. *Nature Machine Intelligence*, 2(11), 665–673. Read in the arXiv version, arXiv:2004.07780v5.
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer. §10.3.
- Krizhevsky, A., Sutskever, I., and Hinton, G. E. (2012). ImageNet classification with deep convolutional neural networks. In *Advances in Neural Information Processing Systems 25* (pp. 1097–1105).
- LeCun, Y., Boser, B., Denker, J. S., Henderson, D., Howard, R. E., Hubbard, W., and Jackel, L. D. (1989). Backpropagation applied to handwritten zip code recognition. *Neural Computation*, 1(4), 541–551. Cited by attribution; not read for this article.
- LeCun, Y., Bottou, L., Bengio, Y., and Haffner, P. (1998). Gradient-based learning applied to document recognition. *Proceedings of the IEEE*, 86(11), 2278–2324.
- Lighthill, J. (1973). Artificial intelligence: A general survey. In *Artificial Intelligence: A Paper Symposium*. Science Research Council. Report dated July 1972.
- Russakovsky, O., Deng, J., Su, H., et al. (2015). ImageNet large scale visual recognition challenge. *International Journal of Computer Vision*, 115(3), 211–252. Read in the arXiv version, arXiv:1409.0575v3.
- Zech, J. R., Badgeley, M. A., Liu, M., Costa, A. B., Titano, J. J., and Oermann, E. K. (2018). Variable generalization performance of a deep learning model to detect pneumonia in chest radiographs: A cross-sectional study. *PLoS Medicine*, 15(11), e1002683. https://doi.org/10.1371/journal.pmed.1002683
