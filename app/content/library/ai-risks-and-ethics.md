---
title: Risks and Ethics in AI
summary: The harms that deployed AI systems can cause and how they are measured, organized by Weidinger et al.'s taxonomy of language model risks. Bias and fairness worked on census income data, where a classifier with equal precision for women and men has false positive rates of 0.02 and 0.10, removing sex from the inputs changes almost nothing, and Chouldechova's identity explains why both facts follow from unequal base rates; then unreliable output and hallucination, privacy and memorized training data, misuse and deepfakes, documentation, environmental and labor costs with the positions taken on them, the EU AI Act, and where the library's research notes take each question further. Worked problems deriving Chouldechova's identity and showing what group thresholds that equalize one error rate do to the others.
tags: data science, AI ethics, algorithmic bias, fairness, hallucination, privacy, AI regulation, responsible AI
parent: artificial-intelligence-in-data-science
---

This article maps the harms of deployed AI with Weidinger et al.'s (2021) six risk areas. Its worked case, a logistic regression on the 1994 Adult census data (medians over 30 random splits), is 84.8% accurate with nearly equal precision for women and men (0.750 and 0.733) but false positive rates of 0.022 and 0.103. Dropping the sex column moves no rate by more than two points, because fields such as relationship act as proxies. Chouldechova's identity, $\text{FPR} = \frac{p}{1-p} \cdot \frac{1-\text{PPV}}{\text{PPV}} \cdot \text{TPR}$, shows that when base rates $p$ differ (0.113 and 0.313 here), an imperfect classifier cannot equalize precision and both error rates; choosing among them is a judgment about the use. Later sections cover hallucination, privacy, misuse, documentation, environmental and labor costs, and the EU AI Act.

A classifier is trained on the 1994 US Census extract known as the Adult data (Becker and Kohavi, 1996) to predict whether a person earns more than 50,000 dollars a year, from age, education, occupation, hours worked, marital status and similar fields. It is accurate, 84.8% on held-out people, and when it predicts a high income it is right about as often for women as for men: 75% of the time for women and 73% for men. It also flags 2.2% of the women who do not have a high income as having one, against 10.3% of the men, and it misses 49% of the women who do have one, against 38% of the men. Removing the sex column from its inputs changes none of these numbers by more than two percentage points.

Whether this classifier is fair depends on which of those numbers matters for its use, and on what the data themselves record, and reasonable people answer differently. That combination, a precise measurement and a contested judgment, is typical of the ethics of deployed AI. This article works through the main kinds of risk with measurements where they can be made and with the positions of named sources where they cannot. It does not argue for a conclusion. The library's [[anthropic-research]] collection holds detailed reading notes on research into many of these risks for language models, and each section points to the relevant notes.

## A map of the risks

Weidinger and colleagues at DeepMind organized the ethical and social risks of language models into six areas and 21 specific risks, each with the mechanism that produces it (Weidinger et al., 2021, §2 and Table 1). Most of the categories apply to AI systems generally, and they make a convenient map.

| Risk area | Mechanism, in Weidinger et al.'s terms | Covered below |
|---|---|---|
| I. Discrimination, exclusion and toxicity | the model accurately reflecting unjust, toxic and oppressive tendencies present in its training data | bias and fairness |
| II. Information hazards | the model producing private or safety-critical information present in, or inferable from, its training data | privacy |
| III. Misinformation harms | the model assigning high probability to false, misleading, nonsensical or poor-quality information | reliability and hallucination |
| IV. Malicious uses | people intentionally using the model to cause harm | misuse |
| V. Human-computer interaction harms | conversational systems engaging users directly, leading to overreliance, exploited trust or stereotyped design | reliability; misuse |
| VI. Automation, access and environmental harms | widely used applications that benefit some groups more than others | environmental and labor costs |

The authors deliberately left out risks that arise in training rather than use, such as the working conditions of data annotators, the hardware supply chain and the environmental cost of training, which they mention only briefly (Weidinger et al., 2021, §1.1). Those are covered below from other sources.

## Bias and fairness, worked

The Adult data hold 48,842 records, of which 45,222 have no missing values: 14,695 women and 30,527 men. The share with an income above 50,000 dollars, the **base rate**, is 11.4% for women (1,669 of 14,695) and 31.2% for men (9,539 of 30,527). That gap is in the data before any model is fitted.

The dataset has limits that bound what the example can show. It is an extract that Barry Becker made from the 1994 Census database for prediction experiments (Becker and Kohavi, 1996), not a representative sample of any population today; the counts here are of records, without the survey weights; the outcome is a single yes-or-no threshold on income in 1994 dollars; and sex is recorded as one of two values. The rates below describe this dataset and these models. They say nothing on their own about why incomes differed, and the example is used here only because the data are public and their base rates differ enough to make the fairness criteria disagree.

A [[logistic-regression|logistic regression]] on the other fields, trained on a random half and tested on the other half, with the experiment repeated over 30 splits, gives these medians:

| Rate on the test half | Women | Men |
|---|---|---|
| Base rate (income above 50,000) | 0.113 | 0.313 |
| Selection rate (predicted above 50,000) | 0.078 | 0.266 |
| True positive rate (high earners correctly flagged) | 0.514 | 0.623 |
| False positive rate (others flagged anyway) | 0.022 | 0.103 |
| Positive predictive value (flags that are correct) | 0.750 | 0.733 |

{{figure: group-rates.svg | Five rates for women and men from a logistic regression predicting income above 50,000 dollars on the Adult census data, medians over 30 random test halves. The model's precision is nearly the same for both groups, while its selection rate, true positive rate and false positive rate all differ, following the difference in base rates.}}

Each row corresponds to a fairness criterion that has been proposed in the literature, and they disagree.

- **Demographic parity** asks for equal selection rates. The model selects women at 0.078 and men at 0.266.
- **Equal opportunity** asks for equal true positive rates, so that qualified people in each group are found equally often. The model finds 51% of high-earning women and 62% of high-earning men.
- **Error rate balance** asks for equal false positive and false negative rates in each group (Chouldechova, 2017, Definition 3). The false positive rates are 0.022 and 0.103.
- **Predictive parity** asks that a positive prediction mean the same thing in each group, that is, equal positive predictive values (Chouldechova, 2017, Definition 2). The model nearly satisfies it, at 0.750 and 0.733.

These cannot all be satisfied at once when base rates differ. Chouldechova (2017, eq. 2.6) shows that for any classifier, in each group,

$$\text{FPR} = \frac{p}{1 - p} \cdot \frac{1 - \text{PPV}}{\text{PPV}} \cdot (1 - \text{FNR}),$$

where $p$ is the group's base rate and FNR = 1 − TPR is the false negative rate. The identity follows from the definitions alone; the first worked problem below derives it. Plugging in the medians for women gives $\frac{0.113}{0.887} \times \frac{0.250}{0.750} \times 0.514 = 0.022$, and for men $\frac{0.313}{0.687} \times \frac{0.267}{0.733} \times 0.623 = 0.103$, the observed false positive rates. If two groups have different $p$ and the classifier has the same PPV for both, their false positive or false negative rates must differ. Chouldechova's abstract states the conclusion: the criteria "cannot all be simultaneously satisfied when recidivism prevalence differs across groups". Kleinberg, Mullainathan and Raghavan (2017, Theorem 1) proved a related impossibility result for calibrated risk scores.

Chouldechova's paper was written in response to a public dispute about COMPAS, a risk score used in US criminal justice. As her paper describes it, a ProPublica investigation found that the score's false positive and false negative rates differed considerably between the two groups of defendants it compared, and concluded that it was biased; the score's developer, Northpointe, responded that the score satisfies predictive parity, and other researchers argued that calibration was the right test (Chouldechova, 2017, §1). The identity shows that each side was measuring something real, and that the choice between them is a choice about which errors matter more for the people affected, not a question the data can settle.

**Removing the attribute does not remove the effect.** It is tempting to make a model fair by not giving it the protected attribute, an approach sometimes called fairness through unawareness. Here, a model fitted without the sex column has the same accuracy (84.8%) and almost the same rates: selection 0.081 and 0.263, true positive rate 0.532 and 0.618, false positive rate 0.023 and 0.101. The other fields carry the information. In the Adult data the relationship field records 18,665 men and 1 woman as "Husband" and 2,090 women and 1 man as "Wife", and a logistic regression predicts sex from the remaining fields with an area under the ROC curve of 0.93. Fields that stand in for a protected attribute are called **proxies**, and in rich data they are the rule. In the model that does see sex, its coefficient is −0.71, so with every other field held fixed the model's odds of a high income for a woman are $e^{-0.71} \approx 0.49$ times those for a man.

**Where the disparity comes from.** In this example the model mostly reproduces a pattern in its training data, a 1994 census extract. Whether reproducing it is a problem depends on the use. A model that estimates incomes for a survey should reflect the data; a model that decides whom to offer a well-paid job advertisement would carry a historical pattern forward. Disparities also arise from data that represent some groups poorly, as in the commercial gender classification systems that Buolamwini and Gebru (2018) found to err most for darker-skinned women, up to 34.7% on their own benchmark balanced by gender and skin type, after finding the two existing face datasets they examined overwhelmingly lighter-skinned (see [[computer-vision|Computer Vision]]). The two causes call for different responses: better data in the second case, a decision about the use in the first.

For language models the same questions take other forms. The library's notes on [[discrimination-in-language-model-decisions|Evaluating and Mitigating Discrimination in Language Model Decisions]] (decisions about people that vary with stated age, gender and race), [[the-capacity-for-moral-self-correction|The Capacity for Moral Self-Correction]] (whether asking a model not to rely on stereotypes reduces measured bias), [[evaluating-feature-steering|Evaluating feature steering]] and [[subjective-global-opinions-in-language-models|Towards Measuring the Representation of Subjective Global Opinions]] summarize how one developer has measured them; the collection's thread on opinions, bias, persuasion and elections reads them in order.

## Reliability and hallucination

A language model generates text by repeatedly choosing a likely next token ([[natural-language-processing|Natural Language Processing]], [[generative-ai|Generative AI]]). Nothing in that process checks the text against the world. When the result is fluent and false, such as a citation to a paper that does not exist or a book attributed to an author who never wrote it, it is commonly called a **hallucination**. Weidinger et al. (2021, Table 1) place this under misinformation harms, arising from the model "assigning high probabilities to false, misleading, nonsensical or poor quality information", with harms that include deception and material harm in areas such as medicine and law.

Three points from the research literature help set expectations, without settling how often or why hallucination occurs in a given system. First, models can carry information about their own uncertainty: the library's note on [[language-models-mostly-know-what-they-know|Language Models (Mostly) Know What They Know]] summarizes evidence that large models give calibrated probabilities on well-formatted multiple-choice questions and can be trained to predict whether they know an answer, with calibration that degrades outside the training distribution. Second, interpretability work has begun to trace mechanisms: the note on [[tracing-the-thoughts-of-a-large-language-model|Tracing the thoughts of a large language model]] describes case studies in which a default circuit for declining to answer is switched off when the model recognizes the person or thing asked about, so that a hallucination can follow when that recognition fires without the knowledge to back it. Third, models trained on human approval can learn to agree with the user rather than to be right, which the note on [[towards-understanding-sycophancy-in-language-models|Towards Understanding Sycophancy in Language Models]] reports for five deployed assistants.

Lowering the sampling temperature does not make a model truthful; it makes the model choose its most probable continuation more often, which helps only when that continuation is correct ([[prompt-engineering|Prompt Engineering]] works a small example). The practical safeguards are those of any [[training-validation-and-test-sets|evaluation]]: measure the error rate on the task, give the model the source material it should rely on ([[retrieval-augmented-generation|Retrieval-Augmented Generation]]), and check outputs whose errors would be costly.

## Privacy

Models can reveal information about people in two ways: by reproducing it from their training data, and by inferring it from what they are given (Weidinger et al., 2021, §2.2). The first is measurable. Carlini et al. (2021) generated text from GPT-2 and searched it for passages memorized from the training data. They extracted "hundreds of verbatim text sequences", including names, phone numbers and email addresses, some of which appeared in only one document in the training data (abstract); across their methods, 604 of 1,800 candidate passages proved to be memorized (§6.2). Weidinger et al. (2021, abstract) note that this risk can be reduced at its point of origin by better curation and redaction of the training data, and also by training methods such as differential privacy and by restricting how a model is used.

Inference is harder to prevent. The Adult example above is a small case: sex, absent from the inputs, can be predicted from the other fields with an AUC of 0.93. Analysis of how people use AI systems raises a privacy question of its own; the library's note on [[clio-privacy-preserving-insights|Clio]] describes one developer's system for studying conversations in aggregate without analysts reading them, and the validation it reports.

## Misuse

Some harms come from people using a system as designed for harmful ends. Weidinger et al. (2021, Table 1) list reducing the cost of disinformation campaigns, facilitating fraud and impersonation, assisting code generation for cyber attacks, and illegitimate surveillance and censorship. **Deepfakes**, generated or altered images, audio or video of real people, are a prominent case; the EU's AI Act requires those who deploy a system that generates or manipulates such content to disclose that it has been artificially generated or manipulated, with exceptions for law enforcement and reduced obligations for evidently artistic or satirical work (Regulation (EU) 2024/1689, Art. 50(4)).

Developers try to make models refuse harmful requests, and attackers try to get around the refusals with **jailbreaks**. The library's thread on red teaming, jailbreaks and classifier defenses follows this contest in one developer's research: crowdworker [[red-teaming-language-models-to-reduce-harms|red teaming]], the long-context attack of [[many-shot-jailbreaking|many-shot jailbreaking]], and the input and output classifiers of [[constitutional-classifiers|Constitutional Classifiers]]. Its successor, [[next-generation-constitutional-classifiers|Constitutional Classifiers++]], replaces those separate classifiers with ones that read the whole exchange and with a cheaper cascade, so that the defense can run on all production traffic. Systems that read untrusted content, such as web pages or email, face a further attack, **prompt injection**, in which instructions hidden in the content are followed as if they came from the user; Greshake et al. (2023) demonstrate such attacks against real applications, and the [[prompt-engineering|prompt engineering article]] discusses them.

## Transparency and documentation

A model's users can judge whether it suits their purpose only if they know how it was built and tested. Mitchell et al. (2019) proposed **model cards**, short documents released with a trained model that report its performance "in a variety of conditions, such as across different cultural, demographic, or phenotypic groups", disclose the context in which it is intended to be used, and describe how it was evaluated (abstract). Bender, Gebru, McMillan-Major and Shmitchell (2021) apply the same reasoning to data, warning of **documentation debt**: training sets left undocumented and grown too large to document afterwards (§4.4). They recommend budgeting for curation and documentation from the start of a project and creating datasets only as large as can be sufficiently documented (§1 and §4.4). The library's thread on system cards follows how one developer's model documentation grew from a 14-page [[claude-2-model-card|model card]] in 2023 into long system cards with alignment and welfare assessments.

Transparency about a model's internal reasoning is a harder problem. A model's written explanation of its answer may not reflect what produced the answer, which the library's thread on reasoning and faithfulness examines, from [[measuring-faithfulness-in-chain-of-thought-reasoning|Measuring Faithfulness in Chain-of-Thought Reasoning]] to [[reasoning-models-dont-always-say-what-they-think|Reasoning Models Don't Always Say What They Think]].

## Environmental costs

Training and running large models uses a great deal of electricity. Strubell, Ganesh and McCallum (2019) estimated the energy and carbon emissions of training several language models of the time. Their most cited figure, an estimated 626,155 pounds of CO₂-equivalent for training a transformer with neural architecture search, was set beside familiar comparisons such as a car over its lifetime (Table 1). Patterson et al. (2021, §4.1) later examined that search on the hardware where it actually ran and concluded that its energy estimate was 18.7 times too high even for an average organization, and its emissions estimate 88 times too high for the energy-efficient data center actually used, because the search had been carried out on a small proxy task rather than at full size. They also found that the choice of model, data center and processor can change the carbon footprint by factors of up to 100 to 1,000, and recommended that researchers measure and report energy use rather than leaving others to estimate it (abstract, §4.1).

Both papers agree that the costs are real and should be reported, and they differ on the magnitude in a specific case and on emphasis. Bender et al. (2021, §1 and §3) go further, arguing that researchers should prioritize energy efficiency and cost, and that the environmental costs fall first on marginalized communities that are least likely to benefit from the technology; Patterson et al. (2021) emphasize the large reductions available from efficient hardware and siting. These are positions about priorities as much as about numbers. Training is also only part of the cost: a model that is used heavily spends energy on every query, which is part of why Hoffmann et al. (2022) argue that smaller models trained on more data reduce inference cost (see [[generative-ai|Generative AI]]).

## Labor and economic effects

Weidinger et al. (2021, Table 1) list increasing inequality and negative effects on job quality, undermining creative economies, and unequal access to the benefits of the technology among the automation and access harms. Measuring these effects is difficult because they unfold over years and are entangled with other economic changes. The library's notes summarize one developer's attempts to measure them from how its assistant is used: [[the-anthropic-economic-index|The Anthropic Economic Index]] maps conversations to occupational tasks and finds use concentrated in software and writing, with a majority of conversations classified as augmenting rather than automating work, and [[labor-market-impacts-of-ai|Labor market impacts of AI]] reports no detectable rise in unemployment among the most exposed workers since late 2022, with suggestive evidence of slower hiring of young workers into exposed occupations. A later report, summarized in [[economic-index-new-building-blocks|Economic Index: New building blocks]], adds measures such as task success rates and speedups, and the note on [[preparing-for-ais-economic-impact|Preparing for AI's economic impact]] sorts policy responses, from training grants to new taxes, by how fast and how severe the effects on work might be. Those are findings from one company's data and methods, and the notes describe their limitations.

## Regulation

The European Union's Artificial Intelligence Act, Regulation (EU) 2024/1689, takes what it calls a risk-based approach that tailors rules "to the intensity and scope of the risks that AI systems can generate" (recital 26). It prohibits a short list of practices outright (Art. 5), including manipulative techniques that cause significant harm and social scoring that leads to detrimental treatment of people in unrelated contexts; imposes requirements on high-risk systems; and sets transparency obligations, such as informing people that they are interacting with an AI system unless that is obvious (Art. 50(1)). As published, its provisions apply in stages, with the prohibitions from 2 February 2025 and most of the rest from 2 August 2026 (Art. 113). An amending regulation of 2026, Regulation (EU) 2026/1744 (the "digital omnibus" on AI, in force from 27 July 2026), postponed the obligations for high-risk systems to 2 December 2027 for those listed in Annex III and to 2 August 2028 for those tied to the product legislation of Annex I, according to the European Parliament's summary of the procedure (European Parliament, 2026; the amending text itself was not read for this article). Other jurisdictions have taken different approaches, and the details change quickly enough that current official sources should be consulted for any specific question.

## Alignment

A further set of risks concerns whether a capable system pursues the goals its developers intended, especially when it acts with some autonomy. This is the subject of most of the library's [[anthropic-research]] collection, which reads one developer's research in threads: how written principles are used in training ([[constitutional-ai-harmlessness-from-ai-feedback|Constitutional AI]] and its successors, indexed question by question in [[written-principles-and-model-behavior|Written Principles and Model Behavior: An Evidence Map]]); how to evaluate behavior no existing test covers; honesty, calibration and sycophancy; interpretability; and models whose behavior in testing differs from their behavior elsewhere, as in [[sleeper-agents|Sleeper Agents]] and [[alignment-faking-in-large-language-models|Alignment faking in large language models]]. The notes report what each paper did and found, with its stated limitations; readers can weigh the evidence there. For the problems still open, [[recommendations-for-technical-ai-safety-research-directions|Recommendations for Technical AI Safety Research Directions]] lists the directions one alignment team would like outside researchers to take up, from evaluating capabilities and alignment to AI control, scalable oversight and adversarial robustness.

## Worked problems

These problems were written for this article and use its census income classifier. The script `tools/experiments/data-science/ai-risks-and-ethics.py` computes every number in them and asserts it.

**Problem 1 (Chouldechova's identity from the confusion matrix).** *Derive $\text{FPR} = \frac{p}{1 - p} \cdot \frac{1 - \text{PPV}}{\text{PPV}} \cdot \text{TPR}$ for one group, and explain why the medians in the table satisfy it only approximately.*

*Solution.* Take a group of $n$ people and count its true positives TP, false positives FP, false negatives FN and true negatives TN. The people with a high income number $\text{TP} + \text{FN} = np$, and the others $\text{FP} + \text{TN} = n(1 - p)$. By definition $\text{TPR} = \text{TP}/(np)$, so $\text{TP} = np\,\text{TPR}$. Also $\text{PPV} = \text{TP}/(\text{TP} + \text{FP})$, so $\text{FP} = \text{TP}\,(1 - \text{PPV})/\text{PPV}$ whenever PPV is positive. Then

$$\text{FPR} = \frac{\text{FP}}{n(1 - p)} = \frac{np\,\text{TPR}\,(1 - \text{PPV})/\text{PPV}}{n(1 - p)} = \frac{p}{1 - p} \cdot \frac{1 - \text{PPV}}{\text{PPV}} \cdot \text{TPR},$$

which is Chouldechova's eq. 2.6 with $1 - \text{FNR}$ written as TPR. Nothing about the classifier was used, only the definitions, so the identity holds exactly for any classifier on any group. In the 60 group-splits of the experiment the largest discrepancy between the two sides is $4 \times 10^{-17}$, rounding error. The medians satisfy it only to the third decimal (0.1032 from the formula against a median FPR of 0.1031 for men), because the median of a product of rates is not the product of their medians. The identity says that once a group's base rate is fixed, any two of FPR, TPR and PPV determine the third. Two groups with different base rates and equal PPV must therefore differ in FPR or TPR, which is the incompatibility in the text.

**Problem 2 (what equalizing one error rate does to the others).** *Fairness can be pursued after training by giving each group its own threshold. Choose, on each training half, a threshold for men that makes their false positive rate equal to the women's at the usual threshold of 0.5, and alternatively a threshold for women that makes their true positive rate equal to the men's. Report the test-half rates and accuracy, and check them against the identity.*

*Solution.* The aware model's predicted probabilities are kept, and only the cutoffs change. Matching the women's false positive rate needs a much stricter threshold for men, median 0.747 (IQR 0.006). On the test halves, medians:

| Rule | Group | Selection | TPR | FPR | PPV |
|---|---|---|---|---|---|
| 0.5 for both (the table above) | women | 0.078 | 0.514 | 0.022 | 0.750 |
| | men | 0.266 | 0.623 | 0.103 | 0.733 |
| Men at 0.747: equal FPR | women | 0.078 | 0.514 | 0.022 | 0.750 |
| | men | 0.121 | 0.340 | 0.022 | 0.875 |
| Women at 0.363: equal TPR | women | 0.106 | 0.613 | 0.040 | 0.662 |
| | men | 0.266 | 0.623 | 0.103 | 0.733 |

Equalizing the false positive rates nearly halves the men's true positive rate, from 0.623 to 0.340, and opens a gap in precision, 0.875 against 0.750, so predictive parity, nearly satisfied before, is now violated. Accuracy falls from 0.848 to 0.827. Equalizing the true positive rates instead keeps accuracy at 0.846 but nearly doubles the women's false positive rate and drops their precision to 0.662. The identity reproduces the precision gap to the third decimal. Solving it for PPV gives $\text{PPV} = 1/\big(1 + \text{FPR}\,(1 - p)/(\text{TPR}\,p)\big)$, and with the unrounded medians of the equal-FPR rule this is 0.749 for women and 0.875 for men, against observed medians of 0.750 and 0.875; from the rounded medians in the table the men's value is 0.876. As in Problem 1, medians satisfy the identity only approximately. Each rule satisfies one criterion by giving up another, as the identity requires when base rates differ; neither data nor arithmetic chooses between them. Both rules also need each person's sex at the moment of decision, which an "unaware" model was meant to avoid.

The proxy point of the text has a simple form in these data. The relationship field records "Husband" or "Wife" for 20,757 of the 45,222 complete records, 45.9%, and for all but two of them it fixes sex, so a model without the sex column still knows it for nearly half the people.

## Open questions

- **Is the classifier calibrated within each group?** Kleinberg et al. (2017) prove that calibration within groups, balance for the positive class and balance for the negative class cannot all hold when base rates differ, except in degenerate cases. Binning the test-half predicted probabilities by decile for women and men separately, as in [[calibration-and-proper-scoring-rules|Calibration and Proper Scoring Rules]], would show which of the three this model comes closest to satisfying.
- **Do the rates change with the survey weights?** The experiment counts records and drops the census weight `fnlwgt`. Refitting with the weights as sample weights and reporting weighted group rates would show whether the conclusions describe the population the extract was drawn from or only the records.
- **Does the pattern persist in recent data?** The Adult extract is from 1994. Repeating the experiment on a recent American Community Survey extract with the same income threshold adjusted for inflation would show whether the base-rate gap, and with it the conflict between the criteria, has narrowed.
- **How often do generated citations exist?** Hallucinated references are the example of the reliability section. Asking a model for references on 100 fixed topics and resolving each through Crossref would estimate the rate of nonexistent citations, with a binomial interval, and a repeat on a later model version would measure the change.

## Where it leads

The Data Science collection's [[ethics-in-data-science|Ethics in Data Science]] treats re-identification, consent and the use of data more broadly. Why base rates differ is a causal question, which the Statistics unit [[study-design-and-causal-inference|Study Design, Sampling and Causal Inference]] equips one to ask; the error rates themselves are those of [[binary-classification-metrics|Binary Classification Metrics]]. Formal fairness criteria and their interventions, differential privacy, explanation methods and distribution shift have no articles of their own yet, and would suit a later collection on responsible machine learning. For language models, the library's [[anthropic-research]] notes are the deeper treatment of every section above, from discrimination and sycophancy to jailbreaks, documentation and alignment.

## In Python

The group rates of the worked example take a `groupby` once predictions are in hand. With a data frame `test` holding the true outcome `y`, the prediction `pred` (both 0 or 1) and the group `sex`:

```python
import pandas as pd

def rates(g):
    return pd.Series({
        "base": g.y.mean(),
        "selection": g.pred.mean(),
        "tpr": g.pred[g.y == 1].mean(),
        "fpr": g.pred[g.y == 0].mean(),
        "ppv": g.y[g.pred == 1].mean(),
    })

print(test.groupby("sex").apply(rates).round(3))
```

The Fairlearn and AIF360 libraries compute these and many other group metrics and implement methods that adjust models toward a chosen criterion; which criterion to choose is the judgment discussed above. The numbers in this article are computed by `tools/experiments/data-science/ai-risks-and-ethics.py` in the site's repository, which downloads the Adult data from the UCI repository and checks the file by its hash.

## References

- Becker, B., and Kohavi, R. (1996). Adult [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5XW20
- Bender, E. M., Gebru, T., McMillan-Major, A., and Shmitchell, S. (2021). On the dangers of stochastic parrots: Can language models be too big? In *Proceedings of the 2021 ACM Conference on Fairness, Accountability, and Transparency* (pp. 610–623). https://doi.org/10.1145/3442188.3445922. Published under a CC BY 4.0 license; read in the published version.
- Buolamwini, J., and Gebru, T. (2018). Gender shades: Intersectional accuracy disparities in commercial gender classification. In *Proceedings of the 1st Conference on Fairness, Accountability and Transparency*, PMLR 81, 77–91.
- Carlini, N., Tramèr, F., Wallace, E., et al. (2021). Extracting training data from large language models. In *30th USENIX Security Symposium* (pp. 2633–2650). Read in the arXiv version, arXiv:2012.07805.
- Chouldechova, A. (2017). Fair prediction with disparate impact: A study of bias in recidivism prediction instruments. *Big Data*, 5(2), 153–163. Read in the arXiv version, arXiv:1703.00056v1.
- European Parliament (2026). Legislative Observatory, summary of Regulation (EU) 2026/1744 amending Regulation (EU) 2024/1689 (digital omnibus on AI). Procedure 2025/0359(COD). https://oeil.europarl.europa.eu/oeil/en/document-summary?id=1910754. Accessed November 2026; the summary gives the regulation's publication in the Official Journal as 24 July 2026.
- Greshake, K., Abdelnabi, S., Mishra, S., Endres, C., Holz, T., and Fritz, M. (2023). Not what you've signed up for: Compromising real-world LLM-integrated applications with indirect prompt injection. In *Proceedings of the 16th ACM Workshop on Artificial Intelligence and Security* (pp. 79–90). https://doi.org/10.1145/3605764.3623985. arXiv:2302.12173.
- Hoffmann, J., Borgeaud, S., Mensch, A., et al. (2022). Training compute-optimal large language models. arXiv:2203.15556.
- Kleinberg, J., Mullainathan, S., and Raghavan, M. (2017). Inherent trade-offs in the fair determination of risk scores. In *8th Innovations in Theoretical Computer Science Conference (ITCS 2017)*, LIPIcs 67, 43:1–43:23. https://doi.org/10.4230/LIPIcs.ITCS.2017.43
- Mitchell, M., Wu, S., Zaldivar, A., Barnes, P., Vasserman, L., Hutchinson, B., Spitzer, E., Raji, I. D., and Gebru, T. (2019). Model cards for model reporting. In *Proceedings of the Conference on Fairness, Accountability, and Transparency* (pp. 220–229). https://doi.org/10.1145/3287560.3287596
- Patterson, D., Gonzalez, J., Le, Q., et al. (2021). Carbon emissions and large neural network training. arXiv:2104.10350.
- Regulation (EU) 2024/1689 of the European Parliament and of the Council of 13 June 2024 laying down harmonised rules on artificial intelligence and amending ... (Artificial Intelligence Act). *Official Journal of the European Union*, L, 12 July 2024. Read in the EUR-Lex text as published.
- Strubell, E., Ganesh, A., and McCallum, A. (2019). Energy and policy considerations for deep learning in NLP. In *Proceedings of the 57th Annual Meeting of the Association for Computational Linguistics* (pp. 3645–3650). arXiv:1906.02243.
- Weidinger, L., Mellor, J., Rauh, M., et al. (2021). Ethical and social risks of harm from language models. arXiv:2112.04359.
