---
title: Conditional Probability and the Law of Total Probability
summary: How the probability of an event changes when another event is known to have occurred. The definition and its reading as a restricted population; why a conditional probability obeys the axioms; P(A | B) against P(B | A); the multiplication and chain rules, with draws without replacement; independence restated; the law of total probability as a tree and Bayes' theorem for reversing a condition; crude rates and standardization as total probability; and confounding and Simpson's paradox. Worked on obesity, diabetes, age and smoking among NHANES adults.
tags: statistics, biostatistics, probability, conditional probability, multiplication rule, chain rule, law of total probability, Bayes theorem, independence, confounding, Simpson's paradox, NHANES
topic: probability
---

Among the 2,103 obese adults in this unit's NHANES population, 435 have been diagnosed with diabetes: 20.7%. Among the 3,018 adults who are not obese, 349 have: 11.6%. Knowing that a randomly chosen adult is obese nearly doubles the probability of diabetes. Turn the question around. Among the 784 adults with diabetes, 435 are obese: 55.5%. Same 435 people, very different number. The first figure is the probability of diabetes **given** obesity; the second is the probability of obesity given diabetes. They answer different questions, and mistaking one for the other is among the commonest errors in reading medical statistics.

This article defines conditional probability and develops the three results built on it. The multiplication rule computes the probability that several things happen together, one step at a time. The law of total probability computes the probability of an event by breaking the population into groups, and it explains why an overall comparison can contradict every comparison within the groups. Bayes' theorem reverses a conditional probability, turning $P(B \mid A)$ into $P(A \mid B)$; the [[screening-and-diagnostic-tests|next unit]] develops it for diagnostic tests. The rules of [[rules-of-probability|The Rules of Probability]] are used throughout, and the examples continue with the same 5,121 adults: $H$ is hypertension, $O$ obesity (body mass index of 30 or more) and $D$ diagnosed diabetes.

## The definition

For events $A$ and $B$ with $P(B) > 0$, the **conditional probability of $A$ given $B$** is

$$P(A \mid B) = \frac{P(A \cap B)}{P(B)}.$$

The reasoning behind the formula is clearest with a finite population. Learning that $B$ occurred rules out every outcome outside $B$; the outcomes in $B$ remain, and nothing in the information favors one of them over another, so they keep their relative probabilities. The probability of $A$ becomes the share of $B$'s probability that lies in $A$. With equally likely outcomes, this is a ratio of counts:

$$P(A \mid B) = \frac{\text{number of outcomes in } A \cap B}{\text{number of outcomes in } B},$$

so conditioning on $B$ amounts to treating $B$ as a new, smaller population. For the opening example,

$$P(D \mid O) = \frac{435}{2{,}103} = 0.2068, \qquad P(D \mid O^c) = \frac{349}{3{,}018} = 0.1156, \qquad P(O \mid D) = \frac{435}{784} = 0.5548.$$

The unconditional probabilities are $P(D) = 0.1531$ and $P(O) = 0.4107$. Grinstead and Snell (1997, §4.1) motivate the definition in the same way, by requiring that the outcomes left after the information arrives keep their relative probabilities.

### A conditional probability is a probability

For fixed $B$, the function $A \mapsto P(A \mid B)$ satisfies the three axioms, so every rule of the previous article holds for it.

*Proof.* Nonnegativity: $P(A \cap B) \ge 0$ and $P(B) > 0$. Normalization: $P(S \mid B) = P(S \cap B)/P(B) = P(B)/P(B) = 1$. Additivity: if $A_1, A_2, \ldots$ are mutually exclusive, so are $A_1 \cap B, A_2 \cap B, \ldots$, and their union is $(A_1 \cup A_2 \cup \cdots) \cap B$; dividing the additivity of $P$ by $P(B)$ gives $P(\bigcup A_i \mid B) = \sum P(A_i \mid B)$. $\square$

In particular $P(A^c \mid B) = 1 - P(A \mid B)$: given obesity, the probability of no diabetes is $1 - 0.2068 = 0.7932$. What does **not** hold is any rule that changes the condition. $P(A \mid B) + P(A \mid B^c)$ need not equal 1 ($0.2068 + 0.1156$ does not), and $P(A \mid B)$ need not equal $P(B \mid A)$.

### The two directions

$P(D \mid O)$ and $P(O \mid D)$ share a numerator and differ in the denominator:

$$P(D \mid O) = \frac{P(O \cap D)}{P(O)}, \qquad P(O \mid D) = \frac{P(O \cap D)}{P(D)},$$

so $P(O \mid D)/P(D \mid O) = P(O)/P(D)$. The two directions agree only when the two events are equally common. Here obesity is 2.7 times as common as diabetes, and the probabilities differ by the same factor. The asymmetry is sharper with hypertension: 79.3% of the adults with diabetes have hypertension ($P(H \mid D) = 622/784 = 0.7934$), but only 22.3% of those with hypertension have diabetes ($P(D \mid H) = 622/2{,}795 = 0.2225$). A statement such as "most diabetic adults are hypertensive" says nothing directly about how likely a hypertensive adult is to be diabetic.

In medicine the confusion has a standard form. The probability that a test is positive given disease (its sensitivity) is reported by the test's developers, while the patient and the doctor need the probability of disease given a positive test. The two can differ by an order of magnitude when the disease is rare, and the calculation that connects them is Bayes' theorem, below.

## The multiplication rule

Rearranging the definition gives the **multiplication rule**:

$$P(A \cap B) = P(B)\,P(A \mid B) = P(A)\,P(B \mid A).$$

It computes a joint probability in two stages: first the probability of one event, then the probability of the other in the population where the first has occurred. For obesity and diabetes, $P(O \cap D) = P(O)\,P(D \mid O) = 0.4107 \times 0.2068 = 0.0849$, which matches the direct count $435/5{,}121$.

Applied repeatedly, it becomes the **chain rule**:

$$P(A_1 \cap A_2 \cap \cdots \cap A_n) = P(A_1)\,P(A_2 \mid A_1)\,P(A_3 \mid A_1 \cap A_2) \cdots P(A_n \mid A_1 \cap \cdots \cap A_{n-1}),$$

whenever $P(A_1 \cap \cdots \cap A_{n-1}) > 0$, which by monotonicity makes every conditioning event on the right positive.

*Proof.* By induction on $n$. For $n = 2$ it is the multiplication rule. If it holds for $n - 1$ events, apply the multiplication rule to the two events $A_1 \cap \cdots \cap A_{n-1}$ and $A_n$, and expand the first factor by the induction hypothesis. $\square$

The chain rule is the natural tool for sampling **without replacement**, where each draw changes the population for the next. Draw three adults one after another without replacement, and let $D_i$ be the event that the $i$th is diabetic. After a diabetic adult is drawn, 783 diabetic adults remain among 5,120:

$$P(D_1 \cap D_2 \cap D_3) = \frac{784}{5{,}121} \times \frac{783}{5{,}120} \times \frac{782}{5{,}119} = 0.003577.$$

Drawing with replacement would make the draws independent and give $(784/5{,}121)^3 = 0.003588$, barely different, because removing one or two people hardly changes a population of 5,121. A simulation of 100,000 triples drawn without replacement, repeated with 30 seeds, gave a median of 0.003625 (interquartile range 0.003452 to 0.003737), in agreement with the exact value. The complement rule gives the probability that at least one of the three is diabetic: the probability that none is, by the chain rule, is 0.60738, so at least one occurs with probability 0.39262. The difference between with and without replacement becomes large only when the sample is a sizable fraction of the population, the situation of the finite population correction in [[normal-approximation-to-the-binomial|The Normal Approximation to the Binomial]].

## Independence, restated

The previous article defined $A$ and $B$ to be independent when $P(A \cap B) = P(A)\,P(B)$. When $P(B) > 0$, dividing by $P(B)$ shows that this is equivalent to

$$P(A \mid B) = P(A):$$

learning that $B$ occurred does not change the probability of $A$. By the complement result of the previous article, it is then also true that $P(A \mid B^c) = P(A)$ when $P(B^c) > 0$, so independence means that $A$ has the same probability whether or not $B$ occurs.

The NHANES conditions are far from independent. The probability of diabetes is 0.2225 among adults with hypertension and 0.0696 among those without, against 0.1531 overall; for obesity it is 0.2068 and 0.1156. Comparing $P(A \mid B)$ with $P(A \mid B^c)$ in this way is the starting point of [[relative-risk-and-odds-ratio|Relative Risk and the Odds Ratio]], which turns the comparison into a single number.

## The law of total probability

Diabetes is far more common among older adults. Divide the population into three age groups, $A_1$ (18 to 39), $A_2$ (40 to 59) and $A_3$ (60 and over). The groups are mutually exclusive and together make up the whole population, which makes them a **partition** of $S$. The **law of total probability** says that the overall probability of $D$ is a weighted average of the probabilities within the groups, weighted by the groups' sizes:

$$P(D) = \sum_{i=1}^{k} P(A_i)\,P(D \mid A_i).$$

*Proof.* Because the $A_i$ partition $S$, the events $D \cap A_1, \ldots, D \cap A_k$ are mutually exclusive and their union is $D$: each outcome of $D$ lies in exactly one group. By additivity, $P(D) = \sum P(D \cap A_i)$, and by the multiplication rule each term is $P(A_i)\,P(D \mid A_i)$. $\square$

The calculation is conveniently laid out as a tree, with one branch per group and then one per outcome. The probability of reaching a leaf is the product of the probabilities along its path, by the multiplication rule, and the probability of $D$ is the sum over the leaves that end in $D$.

{{figure: age-tree.svg | The law of total probability as a tree. The first branches split the 5,121 adults by age group, with the share of the population in each; the second give the probability of diagnosed diabetes within the group. Multiplying along a path gives the probability of that age group and diabetes together, and the three products sum to the overall probability, 0.1531. Two thirds of it comes from the oldest group.}}

| Age group | $P(A_i)$ | $P(D \mid A_i)$ | $P(A_i)\,P(D \mid A_i)$ |
|---|---|---|---|
| 18–39 | 0.3285 (1,682 adults) | 0.0202 (34 diabetic) | 0.0066 |
| 40–59 | 0.3042 (1,558) | 0.1341 (209) | 0.0408 |
| 60 and over | 0.3673 (1,881) | 0.2876 (541) | 0.1056 |
| Total | 1 | | 0.1531 |

The sum is exactly $784/5{,}121 = 0.1531$. The rule is most useful in the other direction, when the overall probability is unknown and the group probabilities are known, or when the same group probabilities are to be combined with different weights. Two such uses follow.

### Bayes' theorem

Which age group does a randomly chosen diabetic adult come from? The tree gives $P(D \mid A_i)$; the question asks for $P(A_i \mid D)$. The definition of conditional probability, with the multiplication rule in the numerator and total probability in the denominator, gives **Bayes' theorem**:

$$P(A_i \mid D) = \frac{P(A_i)\,P(D \mid A_i)}{\sum_{j=1}^{k} P(A_j)\,P(D \mid A_j)}.$$

The numerator is one leaf of the tree, and the denominator is the sum of the leaves ending in $D$. For the oldest group,

$$P(A_3 \mid D) = \frac{0.1056}{0.1531} = 0.6901,$$

which matches the count $541/784$. Although only 37% of the adults are 60 or over, 69% of the diabetic adults are; the youngest group, a third of the population, supplies 4.3% of them. Grinstead and Snell (1997, §4.1) derive the theorem in this form, calling the partition's events hypotheses and $D$ the evidence: $P(A_i)$ is the prior probability of a hypothesis and $P(A_i \mid D)$ its posterior probability once the evidence is seen.

Bayes' theorem is the calculation that connects the accuracy of a diagnostic test to what a positive result means for a patient. With a partition into "disease" and "no disease" and the evidence "positive test," it turns sensitivity and specificity into the probability of disease given a positive result, as developed in [[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]] after [[sensitivity-and-specificity|Sensitivity and Specificity]]. The same theorem ranks documents in [[probability-for-information-retrieval|Probability for Information Retrieval]] and classifies text in [[naive-bayes|Naive Bayes]].

### Crude rates and standardization

The law of total probability is the formula behind two results of the previous unit. A crude death rate is the weighted average of the age-specific rates with the population's own age distribution as weights, the observation from which [[rates-in-public-health|Rates in Public Health]] starts: it is total probability with "death" for $D$. A directly standardized rate keeps the age-specific rates and replaces the weights with those of a standard population: total probability, computed for a population that does not exist, to answer "what would the overall rate be if this population had the standard's ages?" [[direct-and-indirect-standardization|Direct and Indirect Standardization]] develops the method. The same device, applied to a comparison between two groups, exposes confounding.

## Confounding and Simpson's paradox

Former smokers have more diabetes than adults who never smoked: 275 of 1,188 (23.1%) against 397 of 3,025 (13.1%), a ratio of 1.76. Is smoking history responsible for that much of a difference? The two groups differ in another way: former smokers are older, with a mean age of 58.3 years against 47.4, and 57% of them are 60 or over against 31% of never smokers. Age raises the probability of diabetes on its own, so part of the difference may be due to age alone.

By the law of total probability applied within each smoking group (conditional probabilities obey the same rules), the probability of diabetes in a group is a weighted average of its age-specific probabilities, with that group's own age distribution as weights:

$$P(D \mid \text{former}) = \sum_{i} P(A_i \mid \text{former})\,P(D \mid \text{former} \cap A_i).$$

| Age group | Former: share | Former: $P(D)$ | Never: share | Never: $P(D)$ | Ratio |
|---|---|---|---|---|---|
| 18–39 | 0.1726 | 0.0293 (6/205) | 0.3792 | 0.0183 (21/1,147) | 1.60 |
| 40–59 | 0.2525 | 0.1633 (49/300) | 0.3071 | 0.1238 (115/929) | 1.32 |
| 60 and over | 0.5749 | 0.3221 (220/683) | 0.3137 | 0.2750 (261/949) | 1.17 |
| All ages | | 0.2315 | | 0.1312 | 1.76 |

Within every age group former smokers still have more diabetes, but by factors of 1.60, 1.32 and 1.17, all smaller than the overall 1.76. The overall comparison is inflated because it puts most of the former smokers' weight on the oldest group, where diabetes is common, and most of the never smokers' weight on the younger groups. Giving the former smokers the never smokers' age distribution, while keeping their own age-specific probabilities, yields

$$0.3792 \times 0.0293 + 0.3071 \times 0.1633 + 0.3137 \times 0.3221 = 0.1623,$$

a ratio of $0.1623/0.1312 = 1.24$ to the never smokers. About two thirds of the excess in the crude comparison is explained by age.

{{figure: smoking-age.svg | Left: the age distributions of never smokers and former smokers among the NHANES adults; former smokers are concentrated in the oldest group. Right: the probability of diagnosed diabetes within each age group. Former smokers have more diabetes at every age, but by less than the overall comparison of 23.1% against 13.1% suggests, because that comparison weights the oldest group, where diabetes is commonest, far more heavily for former smokers.}}

A variable that is associated with the exposure (here, smoking history) and, separately, with the outcome (diabetes) can distort the comparison of the outcome between exposure groups; it is then called a **confounder**. Breslow and Day (1980, §3.4) give the epidemiologist's treatment. Age is the classic confounder, which is why [[rates-and-standardization|Rates and Standardization]] adjusts death rates for it and why the Mantel–Haenszel methods of [[relative-risk-and-odds-ratio|Relative Risk and the Odds Ratio]] adjust risk ratios for it.

The distortion can be strong enough to reverse the direction of a comparison. Suppose a hospital treats mostly severe cases and another mostly mild ones. The first can have the better survival in both severity groups and still the worse survival overall, because its patients are weighted toward the severe group where survival is low for everyone. A reversal of this kind, in which an association that holds within every group is reversed in the combined data, is known as **Simpson's paradox**, after Simpson (1951). In the NHANES example the direction survives and only the size changes; [[direct-and-indirect-standardization|Direct and Indirect Standardization]] shows a full reversal, in which U.S. death rates fell in every age group while the crude death rate rose.

Total probability also shows when a reversal is impossible.

*Proposition.* Let $E$ be an exposure and $A_1, \ldots, A_k$ a partition such that $E \cap A_i$ and $E^c \cap A_i$ have positive probability for every $i$. If the exposure groups have the same distribution over the groups of a partition, $P(A_i \mid E) = P(A_i \mid E^c)$ for every $i$, and $P(D \mid E \cap A_i) \ge P(D \mid E^c \cap A_i)$ for every $i$, then $P(D \mid E) \ge P(D \mid E^c)$.

*Proof.* Write $w_i$ for the common value of $P(A_i \mid E)$ and $P(A_i \mid E^c)$. By total probability within each exposure group,

$$P(D \mid E) - P(D \mid E^c) = \sum_i w_i\,\big[P(D \mid E \cap A_i) - P(D \mid E^c \cap A_i)\big] \ge 0,$$

since every weight and every bracket is nonnegative. $\square$

This is the logic of randomization in a clinical trial: assigning treatment by chance makes the treatment groups alike, in expectation, in the distribution of every other variable, measured or not, so none of them can confound the comparison. It is also the logic of standardization, which imposes a common distribution by calculation.

Two cautions apply to the smoking example. The data are cross-sectional, recording smoking and diabetes at the same visit, so they cannot show which came first; some former smokers may have quit after their diagnosis, which would raise diabetes among former smokers for a reason that has nothing to do with smoking's effects. And adjusting for age removes only the confounding by age. Former and never smokers differ in sex, weight and much else, and the ratio of 1.24 is not an estimate of the effect of having smoked. Adjusting for several variables at once is the work of regression models such as [[logistic-regression|Logistic Regression]].

## Corrections to the course notes

The unit's notes present the law of total probability with $\sum P(A \mid B_i)$ in one place, without the weights $P(B_i)$; the law needs them, $P(A) = \sum P(A \mid B_i)\,P(B_i)$, as in their other statements of it. The notes' example $P(\text{Disease}) = P(\text{Disease} \mid \text{Symptom})P(\text{Symptom}) + P(\text{Disease} \mid \text{No Symptom})P(\text{No Symptom})$ is a correct use of the law with a two-event partition. Their description of Simpson's paradox, an association within every category that reverses in the combined data, agrees with the one here; the explanation is the difference in the categories' weights, as the proposition above shows. The course's formula sheets do not cover this unit.

## Summary

| Result | Formula |
|---|---|
| Conditional probability | $P(A \mid B) = P(A \cap B)/P(B)$, for $P(B) > 0$ |
| Multiplication rule | $P(A \cap B) = P(B)\,P(A \mid B) = P(A)\,P(B \mid A)$ |
| Chain rule | $P(A_1 \cap \cdots \cap A_n) = P(A_1)\,P(A_2 \mid A_1) \cdots P(A_n \mid A_1 \cap \cdots \cap A_{n-1})$ |
| Independence | $P(A \mid B) = P(A)$, equivalently $P(A \cap B) = P(A)P(B)$ |
| Total probability | $P(D) = \sum_i P(A_i)\,P(D \mid A_i)$ for a partition $A_1, \ldots, A_k$ |
| Bayes' theorem | $P(A_i \mid D) = P(A_i)\,P(D \mid A_i) \big/ \sum_j P(A_j)\,P(D \mid A_j)$ |

## In Python

```python
import pandas as pd

# counts of adults and of diabetic adults by age group (NHANES 2017-2018 adults of this unit)
t = pd.DataFrame({'n': [1682, 1558, 1881], 'diabetic': [34, 209, 541]},
                 index=['18-39', '40-59', '60+'])
p_age = t.n / t.n.sum()                 # P(A_i)
p_d_given_age = t.diabetic / t.n        # P(D | A_i)
p_d = (p_age * p_d_given_age).sum()     # total probability: 0.1531
print(p_age * p_d_given_age / p_d)      # Bayes: P(A_i | D) = 0.0434, 0.2666, 0.6901
```

Every number in this article is computed by `tools/experiments/applied-statistics/conditional-probability-and-total-probability.py` in the site's repository, from the NHANES files loaded by `probdata.py`.

## References

- Breslow, N. E., and Day, N. E. (1980). *Statistical Methods in Cancer Research, Volume I: The Analysis of Case-Control Studies*, §3.4 (Confounding). IARC Scientific Publications No. 32. International Agency for Research on Cancer.
- Grinstead, C. M., and Snell, J. L. (1997). *Introduction to Probability* (2nd rev. ed.), §4.1 (Discrete conditional probability, independent events, Bayes' formula). American Mathematical Society.
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: DEMO_J, BPX_J, BPQ_J, BMX_J, DIQ_J and SMQ_J data files. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- Simpson, E. H. (1951). The interpretation of interaction in contingency tables. *Journal of the Royal Statistical Society, Series B*, 13(2), 238–241.
