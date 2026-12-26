---
title: Machine Learning
summary: A collection on machine learning, from methods that learn from labeled examples and how to evaluate a model on data it has not seen, through decision trees, ensembles and neural networks, to unsupervised learning.
tags: machine learning, model evaluation, supervised learning, unsupervised learning, decision trees, neural networks, ensembles
type: topic
order: 8
---

Machine learning fits models that predict or describe data, and judges them by how well they do on data they have not seen. This collection covers the classical methods: how to evaluate a model honestly, the methods that learn from labeled examples and those that find structure without labels, decision trees, neural networks from a single neuron to the multilayer perceptron, and ensembles that combine many models into one. It begins with the methods that learn from labeled examples and the best possible classifier they are measured against, then turns to how a model is evaluated on data it has not seen, which every later comparison depends on. Regression, the oldest supervised method, is treated in the [[statistics|Statistics]] collection, in [[regression-in-practice|Regression in Practice]] and the theory beneath it. The wider field these methods belong to, with vision, language and generative models, is the subject of the [[artificial-intelligence|Artificial Intelligence]] collection.

## How these articles are written

Each article teaches one method from first principles and derives the results it uses, with every symbol defined. Examples use public data that anyone can obtain, such as the datasets shipped with scikit-learn or the UCI Machine Learning Repository, or synthetic data generated with a fixed random seed. Every number in an article is produced by a script in the site's repository (`tools/experiments/data-science/`), and the figures are drawn from the same scripts' output, so each example can be rerun and checked. Definitions and results are cited to standard textbooks, chiefly James, Witten, Hastie and Tibshirani, *An Introduction to Statistical Learning* (2nd ed., 2021), and to the original papers where a method has one.

Some methods are already treated in depth by the [[information-retrieval|Information Retrieval]] collection, written for text. Where that is so, the articles here link to the existing article instead of repeating it: for example [[k-means]], [[hierarchical-clustering]], [[naive-bayes]], [[classification-evaluation|evaluating classifiers]] and [[significance-testing|significance tests]].

## [[supervised-learning|Supervised Learning]]

Methods that learn from labeled examples to predict a label or a number for new ones. The overview derives the best possible predictions, the regression function and the Bayes classifier, and computes the Bayes error rate of a simulated problem that the later articles use as a benchmark. Three classifiers built on different ideas follow: nearness, probability and a separating margin. k-nearest neighbors is worked with distances, scaling, weighted votes and the curse of dimensionality computed; support vector machines are derived from the maximal margin to soft margins and kernels. Naive Bayes is covered by the Information Retrieval collection's article, written for text, and the overview works its Gaussian version for measurements by hand on the wine data.

- [[introduction-to-supervised-learning|Introduction to Supervised Learning]]
- [[k-nearest-neighbors|K-Nearest Neighbors]]
- [[naive-bayes|Naive Bayes Classification]]
- [[support-vector-machines|Support Vector Machines]]

## [[evaluating-model-performance|Evaluating Model Performance]]

A model is only as good as the evidence that it works on data it has not seen. These articles cover the bias-variance tradeoff, the metrics and loss functions used for classification and regression, the division of data into training, validation and test sets, cross-validation and the bootstrap, and how to choose among candidate models. [[classification-evaluation|Evaluating Classifiers]] treats several of the same ideas for text classification.

- [[bias-variance-tradeoff|The Bias-Variance Tradeoff]]
- [[binary-classification-metrics|Binary Classification Metrics]]
- [[classification-loss-functions|Loss Functions for Classification]]
- [[regression-loss-functions|Loss Functions for Regression]]
- [[training-validation-and-test-sets|Training, Validation, and Test Sets]]
- [[cross-validation|Cross-Validation]]
- [[bootstrap-method|The Bootstrap Method]]
- [[model-selection|Model Selection]]

## [[tree-models-in-practice|Decision Trees]]

Trees predict by asking a sequence of yes-or-no questions about the inputs. They are easy to read, handle numbers and categories alike, and are the building block of the strongest ensemble methods. These articles derive how a tree chooses its splits, by residual sum of squares for numeric outcomes and by the Gini index or entropy for categories, how a large tree is pruned back by cost-complexity pruning and cross-validation, and why averaging many decorrelated trees in a random forest reduces their variance. The examples include breast cancer biopsies, the diabetes study, the Challenger flights and a three-class wine dataset.

- [[introduction-to-decision-trees|Introduction to Decision Trees]]
- [[regression-trees|Regression Trees]]
- [[classification-trees|Classification Trees]]

## [[ensemble-techniques|Ensemble Techniques]]

Combining many models often beats the best single one, provided the members are better than chance and their errors differ. These articles work out those conditions for votes and averages, then the three standard methods: bagging averages models fitted to bootstrap samples and reduces their variance, boosting fits simple models in sequence, each aimed at the errors of the ensemble so far, and stacking learns how to combine different kinds of model from their cross-validated predictions. AdaBoost is derived from the exponential loss and gradient boosting from gradient descent, both worked by hand. The examples include breast cancer biopsies, the diabetes study and Friedman's simulated regression problem.

- [[introduction-to-ensemble-models|Introduction to Ensemble Models]]
- [[bagging|Bagging]]
- [[random-forests|Random Forests]]
- [[boosting|Boosting]]
- [[stacking|Stacking]]

## [[artificial-neural-networks|Artificial Neural Networks]]

From the single perceptron, a linear classifier much like logistic regression, to networks with hidden layers and nonlinear activations that can approximate a wide range of functions. The introduction shows that one neuron fitted to two breast cancer measurements is logistic regression, and builds XOR from three threshold units. The perceptron article proves the convergence theorem in the form that follows Novikoff's argument and checks its bound on iris flowers, then finds breast cancer data that are separable yet take the rule 234 epochs. The activation functions are derived with their gradients, and in a ten-layer network on the breast tumors, measured layer by layer over 30 seeds, sigmoid units ended no lower than the loss of predicting the base rate after 50 epochs, while tanh and ReLU units with matched initializations ended below the sigmoid at every seed. The multilayer perceptron article derives backpropagation, works it by hand on one tumor, checks it by finite differences, and trains a network written in NumPy against logistic regression and scikit-learn over 30 seeded datasets or splits: eight hidden units beat logistic regression on all 30 two-moons datasets; on the breast cancer and wine data neither logistic regression nor scikit-learn's network differed significantly from it; and without early stopping a 73,985-parameter network's test log loss rose in 25 of 30 splits, not significantly by the corrected resampled t-test. Deeper networks are taken further in [[language-models-from-scratch|Language Models from Scratch]], in the Artificial Intelligence collection.

- [[introduction-to-neural-networks|Introduction to Artificial Neural Networks]]
- [[single-layer-perceptron|The Single-Layer Perceptron]]
- [[activation-functions|Nonlinear Activation Functions]]
- [[multilayer-perceptron|The Multilayer Perceptron]]

## [[unsupervised-learning|Unsupervised Learning]]

Methods that find structure in data without labels: groups of similar instances, dense regions and the points that fall outside them, and a smaller number of underlying dimensions. The overview puts all three questions to the wine data with the cultivar hidden, shows how much the answers depend on scaling, works the silhouette by hand, and checks the clusters by resampling, where a clustering of the raw measurements that mixes the cultivars has the higher median stability. K-means and hierarchical clustering are covered by the Information Retrieval collection's articles, written for text, along with [[clustering-evaluation|measures for comparing clusterings]]. DBSCAN is worked from its original definitions on twelve points and on the eruptions of the Old Faithful geyser; principal components are derived as eigenvectors of the covariance or correlation matrix and through the singular value decomposition, treated in [[svd-in-statistics|The Singular Value Decomposition in Statistics]]; and factor analysis is fitted to nine mental ability tests from 1939 and compared with principal components on the same correlations.

- [[introduction-to-unsupervised-learning|Introduction to Unsupervised Learning]]
- [[k-means|K-Means Clustering]] (see also [[k-means-in-practice]])
- [[hierarchical-clustering|Hierarchical Clustering]]
- [[dbscan-outlier-detection|Detecting Outliers Using DBSCAN]]
- [[factor-analysis|Factor Analysis]]
- [[principal-component-analysis|Principal Component Analysis]]

## References

- Hastie, T., Tibshirani, R., and Friedman, J. (2009). *The Elements of Statistical Learning: Data Mining, Inference, and Prediction* (2nd ed.). Springer.
- James, G., Witten, D., Hastie, T., and Tibshirani, R. (2021). *An Introduction to Statistical Learning with Applications in R* (2nd ed.). Springer.
