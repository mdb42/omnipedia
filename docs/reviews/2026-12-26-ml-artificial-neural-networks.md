# Machine Learning part 5, Artificial Neural Networks, under the revised guide (2026-12-26)

The fifth part of the Machine Learning collection's wording pass, after Supervised Learning, Evaluating Model
Performance, Decision Trees and Ensembles. Pages: `artificial-neural-networks` (the part's page),
`introduction-to-neural-networks`, `single-layer-perceptron`, `activation-functions` and `multilayer-perceptron`.

## Method

As in parts 1 to 4: one writer per page under the shared brief (with four lines added from part 4: where a family of
tests ends, untested comparisons marked where they are made, counts over 10^m printed to m places, and one reading on
many pages decided once), an independent reviewer (fact diff against the live page, scripts rerun from a separate
checkout, sources and scikit-learn 1.6.1 checked), a fix round by the writer and a re-check by the same reviewer. The
part's page was written from the final articles. Scripts ran under the system Python 3.13 and reproduced their
committed output before the pass; the appended blocks change no earlier output line, except one corrected label in
`single-layer-perceptron.py` (below).

## Tests

The three articles that run experiments now declare one family of tests each, with Holm's correction, and say that the
family was set after the numbers were known: eight on The Single-Layer Perceptron, six on Nonlinear Activation
Functions and fourteen on The Multilayer Perceptron. Comparisons over splits that share data use the corrected
resampled t-test of Nadeau and Bengio (2000), as The Bias-Variance Tradeoff does; comparisons over independent datasets
use plain paired tests.

What changed on the pages:
- Single-Layer Perceptron: logistic regression beat the perceptron in 26 of 30 breast cancer splits, which the old page
  reported as a win; by the corrected test the difference is not significant (unadjusted p = 0.13, 0.80 after Holm),
  and no pair of the four classifiers differs significantly.
- Activation Functions: leaky ReLU "prevented" whole layers of dead units on the old page. No leaky run collapsed
  against 5 ReLU runs (not significant, Holm-adjusted p = 0.125), and the five seeds that collapsed with ReLU diverged
  with the leak instead: the leak changed how runs failed more than how many.
- Multilayer Perceptron: on two moons, eight hidden units beat logistic regression on all 30 datasets. On breast cancer
  and wine, neither logistic regression nor scikit-learn's network differed significantly from the NumPy network
  (those two were not tested against each other). Without early stopping, the 73,985-parameter network's test log loss
  rose in 25 of 30 splits, not significant by the corrected test (unadjusted p = 0.12); the old page reported it as
  overfitting without a test.

## Other errors fixed in the old pages

- Introduction: "no single neuron computes XOR" holds for monotone (nondecreasing) activations only; ISLR's history
  quoted with its hedges ("part of the reason", "some niche problems"); unsourced physiology replaced by McCulloch and
  Pitts, ESL and ISLR; Cybenko's theorem with its conditions; the Parker (1985) entry copied from ESL's bibliography
  (TR-87), from which it is cited.
- Single-Layer Perceptron: the convergence bound needs zero starting weights and the margin on inputs with the constant
  1 appended; a learning rate of 0.1 does not end at 0.1 times the rate-1 weights in double precision (a rounding of
  z = -2.8e-17 stops the run after 8 mistakes), and the script's own label said it did; the AND-trace caption placed
  (0, 0) on the wrong side; Rosenblatt (1958) described with its reinforcement of correct responses and its bivalent
  systems; Novikoff quoted exactly.
- Activation Functions: Glorot and Bengio's saturation mechanism is their hypothesis, not a finding; "a dead unit cannot
  be revived" was false; "at most 1.6" was 1.64; a table cell rounded twice (0.06553 printed as 0.065); Goodfellow et
  al.'s ReLU recommendation is in §6.1 and the introduction to §6.3; a code comment showed output the code does not
  print.
- Multilayer Perceptron: epoch 73 is the median epoch whose weights were kept, not the stopping epoch (training ran 50
  epochs past it in 29 of 30 splits; in one, the 1,000-epoch limit came first); the separability claim rested on
  another page's 398-tumor splits, and the script now checks that all 569 tumors and 178 wines are linearly separable;
  the gradient-check table's relative difference defined as the script computes it.
- Part page: the same corrections where it quoted the articles; "unit" and "Academics section" wording and a site-plan
  paragraph removed.
- Machine Learning (collection page): its entry for this part repeated three of the old claims ("add nothing",
  "74,000 parameters", "overfits in its probabilities") and said ReLU units "fit their data"; corrected to the
  articles' findings. The collection page is otherwise unchanged until its own rewrite.

## Sources not consulted

The publisher refused automated downloads of Hornik (1991) and Leshno et al. (1993), and no mirror was used: their
claims on The Multilayer Perceptron are unchanged from the November text and were not rechecked in this pass.

## Scripts and bibliography

Each article's script gained appended blocks asserting every number the page credits to it (from 14 to 21 checked
values on the introduction, 32 to 71 assert statements on the perceptron, 69 to 112 on activations, 55 to 98 on the
multilayer perceptron). Bibliography: the Parker id now aliases to the entry ESL gives; the scikit-learn Perceptron
documentation is cited at version 1.6.1 (two older ids alias to it); a prose line under the old part page's References
heading, parsed as a work, is recorded as removed. Lock refreshed.

## Records

Ledger: five `guide-rewrite-1` rows. Briefs, memos, reviews and fact diffs are archived in the owner's private notes,
with the untested causes and experiments the pages name.
