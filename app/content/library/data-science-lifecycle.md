---
title: The Data Science Lifecycle
summary: How a data science project runs from a question to a deployed result, and the checks between its phases. The six phases of CRISP-DM from its 2000 guide, beside OSEMN and Microsoft's Team Data Science Process, and the checks the guides prescribe; reproducibility through scripts, pinned data, seeds and kept code; and one project, HbA1c as a screen for undiagnosed diabetes in NHANES adults, walked through every phase: a file-reading step that silently admits 123 adults whose fast did not meet the 8-to-24-hour criterion, an evaluation with intervals, and a deployed screen monitored by its positive rate under label shift, which tracks age-group changes but misestimates prevalence in young adults.
tags: data science, CRISP-DM, OSEMN, TDSP, data science process, reproducibility, deployment, monitoring, data drift, label shift, covariate shift, NHANES, HbA1c
parent: introduction-to-data-science
---

CRISP-DM's 2000 guide divides a data science project into six phases, from business understanding to deployment; OSEMN (2010) and Microsoft's Team Data Science Process (2016) put the same activities in the same order, and all three draw a cycle. CRISP-DM and TDSP also place checks between phases. Walked through them, an HbA1c screen for undiagnosed diabetes in 1,975 NHANES 2017–2018 adults has an ROC area of 0.889; at the 6.5% cut-off its sensitivity is 0.470 (95% interval 0.381 to 0.560) and its positive predictive value 0.684. If the file's stored zeros are misread, 123 adults without a valid 8-to-24-hour fast enter without an error and sensitivity reads 0.445; counting rows against the codebook catches it. Under label shift the 4.0% positive rate moves with prevalence, a cheap monitor: it follows real age-group shifts, but the prevalence corrected from it fails in young adults. Limits: one project; intervals ignore the survey design; the monitors were not compared.

A screening program wants to know whether a blood test that needs no fasting, HbA1c, can find adults who have diabetes and do not know it. The National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018 can answer it: of 9,254 participants, 1,975 adults qualify, and at the usual cut-off of 6.5% the test flags 79 of them, 54 of whom have a fasting glucose in the diabetic range. It misses 61 of the 115 who do. Each of these numbers rests on decisions made before any test was evaluated: what "has diabetes" means in the data, who counts as a person to be screened, and what a zero stored in a file means. One of those decisions, made wrongly, changes the answer without any error message, and nothing in the final table shows it.

Descriptions of the **data science lifecycle** divide a project into phases, from framing the question to using the result, so that a team can say where a project stands, what remains to be done, and what each phase must hand to the next. A project strings dozens of methods together, a join, a regression, a cut-off, and most of its decisions are not about methods at all: what exactly the question is, which data could answer it and what is wrong with them, what would count as a good enough answer, and what happens when the world the result was built for changes. A phase's output is also the input of every later phase, so an error that passes one hand-off is built on by everything after it, and a description of the process is worth most where it says what to check before moving on.

This page assumes the three kinds of question in [[why-data-science|Why Data Science]]; the statistics of the screening project are developed on the pages under [[screening-and-diagnostic-tests|Screening and Diagnostic Tests]]. It is the home of the CRISP-DM phases and their comparison with other process descriptions, of the checks between phases, and of the monitoring of a deployed screen under label shift. It follows the reference model of Chapman et al. (2000, pp. 13–34). Its numbers come from `tools/experiments/data-science/data-science-lifecycle.py`.

## CRISP-DM's six phases

The Cross-Industry Standard Process for Data Mining was conceived in late 1996 by three companies with data mining practices, Daimler-Benz, the software company ISL (later part of SPSS) and NCR, who wanted a process model that would be "non-proprietary and freely available" (Chapman et al., 2000, p. 3); its 1.0 guide appeared in 2000. It describes "the life cycle of a data mining project" in six phases (p. 13).

{{figure: crisp-dm-cycle.svg | The six phases of CRISP-DM, redrawn after Figure 2 of Chapman et al. (2000), with the subjects of the library that serve each. White arrows are the usual order; orange arrows are the returns to earlier phases that the guide's figure draws, between business and data understanding, between preparation and modeling, and from evaluation back to the question. The gray arrow is the outer cycle: a deployed result raises new questions.}}

- **Business understanding** "focuses on understanding the project objectives and requirements from a business perspective, then converting this knowledge into a data mining problem definition and a preliminary plan" (p. 13). The guide asks for the objectives to be stated in the client's terms and for "data mining success criteria" to be set in advance (p. 18). Whether the question asks for a description, a prediction or the effect of an intervention is decided here; [[why-data-science|Why Data Science]] explains why the choice matters.
- **Data understanding** "starts with an initial data collection and proceeds with activities in order to get familiar with the data, to identify data quality problems, to discover first insights into the data or to detect interesting subsets to form hypotheses" (p. 14). On this site that is [[exploratory-data-analysis|Performing Exploratory Data Analysis]], [[visualizing-one-feature|Visualizing Data with One Feature]] and the provenance questions of [[introduction-to-data-wrangling|Introduction to Data Wrangling]].
- **Data preparation** "covers all activities to construct the final dataset ... from the initial raw data", tasks that "are likely to be performed multiple times and not in any prescribed order" (p. 14). On this site that is [[cleaning-data|Cleaning Data]], [[structuring-data|Structuring Data]], [[enriching-data|Enriching Data]], and SQL for extraction ([[databases|Databases]]).
- **Modeling**: "various modeling techniques are selected and applied and their parameters are calibrated to optimal values"; because some techniques have their own requirements on the form of the data, "stepping back to the data preparation phase is often necessary" (p. 14). This is regression, supervised and unsupervised learning, trees, ensembles and neural networks ([[machine-learning|Machine Learning]]).
- **Evaluation** looks again at a model that "appears to have high quality from a data analysis perspective" and asks whether "it properly achieves the business objectives". A key objective is "to determine if there is some important business issue that has not been sufficiently considered" (p. 14). The technical side begins with [[training-validation-and-test-sets|Training, Validation, and Test Sets]]; the other side is a return to the original question.
- **Deployment** may be "as simple as generating a report or as complex as implementing a repeatable data mining process across the enterprise" (p. 14). Among its tasks the guide lists a plan for "monitoring and maintenance", which "are important issues if the data mining result becomes part of the day-to-day business and its environment" (p. 33).

The guide is explicit that the order is not fixed: "The sequence of the phases is not rigid. Moving back and forth between different phases is always required." Nor does the process end with deployment: "The lessons learned during the process and from the deployed solution can trigger new, often more focused business questions" (p. 13).

## Other descriptions of the process

CRISP-DM came from data mining in industry. Two later descriptions came from other settings, and the table lines up their phases against CRISP-DM's.

| CRISP-DM (2000) | OSEMN (2010) | Team Data Science Process (2016) |
|---|---|---|
| Business understanding | | Business understanding |
| Data understanding | Obtain | Data acquisition and understanding |
| Data preparation | Scrub | Data acquisition and understanding |
| | Explore | Data acquisition and understanding |
| Modeling | Model | Modeling |
| Evaluation | Interpret | Modeling; customer acceptance |
| Deployment | | Deployment; customer acceptance |

**OSEMN**, an acronym for obtain, scrub, explore, model and interpret, was proposed by Hilary Mason and Chris Wiggins in a blog post of 25 September 2010, "A Taxonomy of Data Science", as a taxonomy "of what a data scientist does, in roughly chronological order" (Mason and Wiggins, 2010). It is a list of activities rather than a project plan: it has no phase for framing the question or for deployment.

Microsoft's **Team Data Science Process** (TDSP) describes "five major stages that are executed iteratively": business understanding, data acquisition and understanding, modeling, deployment and customer acceptance (Microsoft, 2016). It is aimed at projects "that lead to building data products and intelligent applications", and says that exploratory and one-off analyses may not need every step. Its business understanding stage asks for "sharp" questions and lists five kinds that data science typically answers: "How much or how many? (regression)", "Which category? (classification)", "Which group? (clustering)", "Is this weird? (anomaly detection)" and "Which option should be taken? (recommendation)".

All three put the same activities in the same order, and all three draw them as a cycle. The differences are of emphasis. CRISP-DM and TDSP start with the client's problem and end with a result in use; OSEMN describes the analyst's own work between those points.

## Checks between phases

CRISP-DM and TDSP do more than order the work: each phase ends in a written output that the next phase can check before building on it. CRISP-DM's data understanding phase ends with a data quality report, which asks of the data, among other questions, "is the data complete (does it cover all the cases required)? Is it correct or does it contain errors and if there are errors how common are they?" (Chapman et al., 2000, p. 22). The modeling phase fixes how a model will be judged before it is built: "Before we actually build a model, we need to generate a procedure or mechanism to test the model's quality and validity" (p. 28). The evaluation phase includes a review of the whole process, which "covers quality assurance issues, e.g., did we correctly build the model? Did we only use attributes that we are allowed to use and that are available for future analyses?" (p. 31). Deployment adds the monitoring plan, because, in the guide's words, "A careful preparation of a maintenance strategy helps to avoid unnecessarily long periods of incorrect usage of data mining results" (p. 33).

TDSP puts a "Checkpoint Decision" after data acquisition, where the team may find that it needs more data or that "it’s possible the data does not exist to answer the question", and another after modeling, asking whether the model answers the question "sufficiently given the test data" (Microsoft, 2016). It also warns that a good result can itself be a warning sign: "Leakage is a major reason data scientists get nervous when they get really good predictive results." Mason and Wiggins add a related caution about validation in their modeling step: "Validation does not necessarily mean the model is ‘right.’"

None of these checks asks who wrote a step's code. The strongest of them compare a phase's output with something produced independently of it: the data publisher's documentation, a test design fixed in advance, data held out from fitting, labels collected after deployment. The screening project below shows what such comparisons catch, and what a comparison misses when it shares the faulty step.

## Reproducibility

Iteration has a cost: each return to an earlier phase must reproduce everything downstream of it. If cleaning changes, every model must be refitted and every number in the report recomputed, and doing that reliably requires that every step be recorded in a form a computer can rerun. Four practices used throughout this site make that possible.

- **Scripts rather than manual steps.** Every number in this collection comes from a script in `tools/experiments/`, and every figure from a script in `tools/figures/`. [[python-and-jupyter|Programming with Python and Jupyter]] shows what goes wrong when the record is a notebook whose cells were run out of order.
- **Pinned data.** The scripts download public files once and check each against a SHA-256 hash recorded in the code, so that a silent change to a published file stops the analysis instead of changing its results. [[data-engineering|Data Engineering]] explains the technique. Sculley et al. (2015, §3) describe the same hazard in production machine learning systems, where an input produced by another system can change at any time, and give "a versioned copy" of the input as a common mitigation.
- **Seeds and versions.** Random numbers come from generators created with fixed seeds ([[numpy|The NumPy Package]]), and [[python-packages-for-data-science|Python Packages and Environments]] shows the same lines of pandas giving different results, without an error, under pandas 2.2.3 and 3.1.1, which is why environments are pinned too.
- **The code that ran, not the request that produced it.** When a step's code is drafted with an AI assistant's help, the record of the step is the code as it was run, kept with the other scripts, not the prompt. A prompt cannot be relied on to reproduce its code. In a study of 829 programming problems from three benchmarks, Ouyang, Zhang, Harman and Wang (2024, §4.1.1) sent each problem's prompt five times to OpenAI's GPT-3.5 model (`gpt-3.5-turbo-0125`) at its default temperature of 1; for 47.56% to 75.76% of the problems, depending on the benchmark, the five programs did not agree on a single test output. At temperature 0, which the authors note is widely believed to make the output deterministic, the share was still 18.29% to 43.64% (§4.2). The study measured that one OpenAI model on code-generation benchmarks (contest, interview and short function problems), not on analysis code; that a prompt is not a record of its code is this site's inference from it.

Rerunning a kept script reproduces its numbers; it does not show that they are right. A script that misreads a file misreads it the same way on every run, as the next section's data understanding phase shows.

## The screening project walked through the phases

HbA1c, the share of hemoglobin carrying glucose, can be measured without fasting. [[screening-and-diagnostic-tests|Screening and Diagnostic Tests]] and the pages under it ask whether it can find adults who have undiagnosed diabetes. They are written as statistics articles, but together they make a complete project, and laying it over CRISP-DM shows what each phase involves on real data and where each check applies.

### Business understanding

The client in this case would be a screening program. Its question is whether a blood test that needs no fasting can replace or precede one that does. The success criteria have to be set by the client, not the analyst: a program that will confirm every positive result with a second test can accept more false positives than one that will start treatment on a single result, and the costs of the two errors decide the best cut-off, as [[roc-curves-for-diagnostic-tests|ROC Curves for Diagnostic Tests]] shows. The question is a prediction, not a causal question: nothing in it asks what would happen if anyone's HbA1c were changed.

The phase also fixes the **reference standard**, what "having diabetes" will mean in the data. The screening pages use the American Diabetes Association's fasting criterion, a fasting plasma glucose of 126 mg/dL or more, applied to a single measurement. That is a definition, not an independent fact about each person, and [[sensitivity-and-specificity|Sensitivity and Specificity]] shows how the same table reads differently when the other test is taken as the truth. The definition also sets a requirement that the data understanding phase must check: the glucose values counted must be fasting values.

### Data understanding

The data come from NHANES 2017 to 2018: public files from the National Center for Health Statistics for demographics, fasting glucose, HbA1c and a questionnaire on diabetes, with body measurements for comparison screens. Understanding them means reading their documentation. Fasting glucose was measured on a subsample, participants aged 12 and over who were examined in the morning session, and the subsample's weight variable is set to zero for two groups: the 145 who gave no blood specimen and the 180 who gave one but did not meet the criterion of a fast of 8 to less than 24 hours. The documentation adds that the glucose values of those 180 "are included in the dataset" (National Center for Health Statistics, 2020b). A zero weight is therefore the only mark in the glucose file that a glucose value was not taken after the required fast, and the codebook's frequency table gives the count to check against: 2,711 positive weights and 325 zeros among 3,036 records.

That zero is where the project can go wrong silently. pandas 2.2.3 reads every one of the 325 stored zeros as $5.4 \times 10^{-79}$, which is greater than zero (the script counts them). [[cleaning-data|Cleaning Data]] traces the cause to the conversion of the IBM mainframe number format that SAS transport files use, and reports the same reading up to pandas 3.1.1. The site's scripts read the files through a helper that restores the exact zeros. The data quality report's question, "Is it correct or does it contain errors", is answered here by comparison with the publisher's count, not by inspecting the code: a filter on positive weights must keep 2,711 records, and without the helper it keeps all 3,036.

### Data preparation

Preparation turns 9,254 survey participants into the 1,975 adults the analysis needs. Each step has a reason, and counting the rows at each one is the cheapest check that nothing unintended happened. The table gives the count after each step, with the stored zeros read correctly.

| Step | Rows kept |
|---|---|
| Participants in the demographics file | 9,254 |
| In the fasting glucose file | 3,036 |
| Fasted 8 to 24 hours (fasting weight above zero) | 2,711 |
| With a fasting glucose result | 2,711 |
| Aged 18 or over | 2,387 |
| Not pregnant | 2,371 |
| With an HbA1c result | 2,368 |
| Answered the diabetes question (yes, no or borderline) | 2,366 |
| Never told they have diabetes | 1,975 |

The last step defines the screening population: people already diagnosed are not the ones a screening program is for. Of the 1,975, 115 (5.8%) have a fasting glucose of 126 mg/dL or more. The step "with a fasting glucose result" removes no one, because all 145 participants without a result also have a zero weight and left at the step before. A step that removes nothing is worth keeping in the table: it shows that two conditions agree, and it would stop showing it if one of them changed. The script builds the population twice, once step by step for the table and once through the shared data code that the screening pages use, and checks that both give the same 1,975 people. The two routes share the file reader, so that agreement could not have caught a misread zero.

**Example (a filter that fails without an error).** Read without the helper, the fasting-weight filter keeps all 3,036 records, and the step "with a fasting glucose result" then removes only the 145 with no glucose value. The 180 participants who had not met the fasting criterion stay in, and after the remaining steps 123 of them are in the screening population, which grows to 2,098 adults. Thirteen of the 123 have a glucose of 126 mg/dL or more, but their glucose was not measured after an 8-to-24-hour fast, so the reference standard of the business understanding phase no longer holds for them. The screen's table becomes 57 true positives, 27 false positives, 71 missed and 1,943 true negatives: sensitivity 0.445 instead of 0.470, specificity 0.986 and positive predictive value 0.679. The code runs, prints no warning and gives plausible numbers, and the positive rate is 4.0% under either reading, so a later check on that rate would not notice. The row count against the codebook's 2,711 catches it at once, because the codebook was not produced by the reader.

### Modeling

Here the model is a single cut-off: flag everyone whose HbA1c is at or above some value. Choosing the cut-off is the modeling decision. Over all cut-offs, the area under the ROC curve is 0.889, the probability that a randomly chosen adult with a diabetic fasting glucose has a higher HbA1c than a randomly chosen adult without one. The cut-off that maximizes Youden's index, sensitivity plus specificity minus one, is 6.0%, with sensitivity 0.748 and specificity 0.883. The American Diabetes Association's diagnostic cut-off is 6.5%. Both values agree with [[roc-curves-for-diagnostic-tests|ROC Curves for Diagnostic Tests]], which develops them from the same data code.

### Evaluation

At the cut-off of 6.5%, the 1,975 adults fall into a 2 by 2 table:

| | Fasting glucose ≥ 126 | Fasting glucose < 126 | Total |
|---|---|---|---|
| HbA1c ≥ 6.5% | 54 | 25 | 79 |
| HbA1c < 6.5% | 61 | 1,835 | 1,896 |
| Total | 115 | 1,860 | 1,975 |

Sensitivity is $54/115 = 0.470$, specificity $1{,}835/1{,}860 = 0.987$, the positive predictive value $54/79 = 0.684$ and the negative predictive value $1{,}835/1{,}896 = 0.968$. The test flags 4.0% of the adults.

Evaluation in CRISP-DM's sense asks whether these numbers meet the objective, and here the answer depends on the objective. In these data the test misses more than half of the adults with a diabetic fasting glucose (61 of 115), and a positive result is right about two times in three. Both are estimates from one sample: Worked problem 1 puts intervals on them, and the interval for sensitivity reaches past one half. For a program that wants a cheap first step before confirmatory testing, a lower cut-off such as 6.0% finds more cases at the price of more false alarms. For a program that will act on a single result, the high specificity of 6.5% matters more. The statistics cannot settle that choice; they show its consequences. This is the "important business issue" CRISP-DM's evaluation phase is meant to catch.

The intervals here treat the adults as a simple random sample. NHANES is a clustered survey with weights, so intervals that respect its design would be somewhat wider and would describe the U.S. population rather than the examined adults; they were not computed here, and [[survey-weights|Survey Weights and the Horvitz–Thompson Estimator]] and [[clustered-standard-errors|Clustered Standard Errors]] give the methods.

### Deployment and monitoring

Suppose the screen is deployed. Its sensitivity and specificity were measured on one population, and the people it now sees may differ. Lipton, Wang and Smola (2018, §1) distinguish two simple ways a population can change. Under **covariate shift**, the distribution of the inputs changes but the probability of the outcome given the inputs does not. Under **label shift**, the share of people with the condition changes but the inputs given the condition do not, which the authors motivate by diagnosis, where "diseases cause symptoms". Label shift is the natural model for a screening test moved to a clinic where diabetes is more or less common.

If label shift holds, sensitivity and specificity carry over, but the predictive values do not, because they depend on prevalence through Bayes' theorem ([[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]]). The share of positive results changes too, and that share can be monitored without knowing anyone's fasting glucose. The table gives the exact values under label shift for three prevalences.

| Prevalence in the new population | Share flagged positive | PPV | NPV |
|---|---|---|---|
| 2.0% | 2.26% | 0.416 | 0.989 |
| 5.8% (the survey) | 4.00% | 0.684 | 0.968 |
| 15.0% | 8.19% | 0.860 | 0.913 |

A monitor that watches the positive rate is close kin to the check that Sculley et al. (2015, §7) call prediction bias. In a system working as intended, they write, it "should usually be the case that the distribution of predicted labels is equal to the distribution of observed labels", and a change in that comparison "can help to detect cases in which the world behavior suddenly changes, making training distributions drawn from historical data no longer reflective of current reality". They also give its limit: it "is by no means a comprehensive test, as it can be met by a null model that simply predicts average values of label occurrences without regard to the input features". A screen's positive rate can be compared with the rate seen when it was built, before any confirmatory results arrive. Under label shift the positive rate also gives back the new prevalence, by the Rogan–Gladen correction derived in [[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]]. Lipton, Wang and Smola's estimator solves the same kind of equation with a classifier's confusion matrix, and they note its antecedents in epidemiology (§2); for a test with two outcomes, the equation of their Lemma 1 combined with the law of total probability (§4) is the Rogan–Gladen equation, a connection this site draws.

Real shifts are less tidy. Treating two age groups of the same survey as if each were a new clinic tests the assumption on real data. Comparing the positive rate slice by slice follows Sculley et al. (2015, §7): "Slicing prediction bias by various dimensions isolate issues quickly".

| | Ages 18 to 39 | Ages 60 and over |
|---|---|---|
| Adults | 743 | 604 |
| Fasting glucose ≥ 126 | 12 (1.6%) | 62 (10.3%) |
| Flagged positive | 10 (1.35%) | 40 (6.62%) |
| Prevalence estimated from the positive rate (Rogan–Gladen) | 0.0% | 11.6% |
| PPV observed | 0.600 | 0.750 |
| PPV predicted from overall sensitivity and specificity | 0.364 | 0.800 |
| Sensitivity in the group | 0.500 | 0.484 |
| Specificity in the group | 0.9945 | 0.9815 |

The monitor works in the direction it should: the positive rate is a third of the survey's in the younger group and two-thirds higher in the older one. The corrections built on label shift work less well. In the older group the corrected prevalence, 11.6%, is close to the true 10.3%. In the younger group the positive rate, 1.35%, is almost exactly the overall false positive rate, so the correction returns a prevalence of essentially zero, and the predicted PPV of 0.364 is far from the observed 6 true positives among 10. Part of the reason is visible in the last row: the test's specificity is higher in young adults than overall (4 false positives among 731, where the overall rate would give about 10), a departure from the label shift assumption that the test behaves the same given the condition. Why specificity is higher in this group was not examined here. Twelve cases are also too few for any estimate to be precise: Worked problem 2 shows that the positive rate in 743 people cannot tell a prevalence of zero from one of 2%. [[predictive-values-and-bayes-theorem|Predictive Values and Bayes' Theorem]] analyzes these age groups in more detail.

The age groups are slices of one survey, not later populations. Whether the test's behavior given the condition holds over time, the assumption that label shift monitoring rests on, would need the same preparation and evaluation run on a later NHANES cycle, which was not done here. Nor was the positive-rate monitor compared with one that watches the whole distribution of HbA1c values, which could also respond to changes that are not label shift.

The lesson for deployment is the one CRISP-DM puts in its monitoring plan. A cheap signal, such as the positive rate, can show that something has changed. Deciding what has changed, and whether the model still meets its objective, requires new labeled data: in this case, confirmatory fasting glucose results for a sample of the people screened. Monitoring sends the project back to evaluation, and sometimes to the question.

## Communication

Every phase ends in communication with someone: the client in business understanding, the data's owners in data understanding, the eventual users in deployment. CRISP-DM's description of deployment makes the point that "even if the purpose of the model is to increase knowledge of the data, the knowledge gained will need to be organized and presented in a way that the customer can use it", and that in many cases "it is the customer, not the data analyst, who carries out the deployment steps" (Chapman et al., 2000, p. 14). The screening example shows how much the form matters: the same test is described by a sensitivity of 0.470, by "misses more than half", and by a positive predictive value that depends on where it is used, and each description suits a different reader. [[likelihood-ratios-for-diagnostic-tests|Likelihood Ratios for Diagnostic Tests]] gives a fourth: the factor by which a positive result multiplies the odds of the condition, the same for any patient.

## Worked problems

The three problems extend the evaluation and monitoring phases of the screening project. Their numbers are computed and checked by the review block of `tools/experiments/data-science/data-science-lifecycle.py`.

**Problem 1 (how sure is the evaluation?).** The evaluation reported four rates at the cut-off of 6.5%. Put 95% intervals on them and say which statements in the evaluation the data establish.

*Approach.* Each rate is a proportion of a fixed group: sensitivity of the 115 adults with a diabetic fasting glucose, specificity of the 1,860 without, the positive predictive value of the 79 flagged and the negative predictive value of the 1,896 not flagged. The Wilson interval, which [[confidence-intervals-for-a-proportion|Confidence Intervals for a Proportion]] derives by inverting the score test, keeps its coverage near the nominal level for small groups and for proportions near 0 or 1, where the simple interval $\hat p \pm 1.96\sqrt{\hat p(1-\hat p)/n}$ does not.

*Result.*

| Rate | Estimate | Wilson 95% interval |
|---|---|---|
| Sensitivity, 54/115 | 0.470 | 0.381 to 0.560 |
| Specificity, 1,835/1,860 | 0.987 | 0.980 to 0.991 |
| PPV, 54/79 | 0.684 | 0.575 to 0.776 |
| NPV, 1,835/1,896 | 0.968 | 0.959 to 0.975 |

*What is established.* That the test missed more than half of these 115 adults is a fact about the sample. That it misses more than half in the population sampled is not established: the interval for sensitivity runs to 0.560. That a positive result is right about two times in three is consistent with the interval for the PPV, which runs from a little over one half to about three quarters. The high specificity is the one rate pinned down tightly, because it rests on 1,860 people. The intervals treat the adults as a simple random sample; NHANES is a clustered survey, so intervals that respect its design would be somewhat wider. An evaluation that will decide a program's design should report its rates with intervals like these, since the client's success criteria are usually stated as thresholds the true rates must clear.

**Problem 2 (the corrected prevalence in young adults, with its uncertainty).** Derive the Rogan–Gladen correction and find how precisely the positive rate of the 743 young adults determines their prevalence.

*Derivation.* If a test with sensitivity $\text{Se}$ and specificity $\text{Sp}$ is applied to a population with prevalence $\pi$, a person tests positive either by having the condition and being detected or by not having it and being falsely flagged, so the positive rate is

$$a = \text{Se}\,\pi + (1 - \text{Sp})(1 - \pi).$$

Solving for $\pi$ gives $\pi = (a + \text{Sp} - 1)/(\text{Se} + \text{Sp} - 1)$, the Rogan–Gladen estimate when the observed positive rate is put in for $a$. It is a straight line in $a$ with slope $1/(\text{Se} + \text{Sp} - 1) = 1/0.456$, which is 2.19, so every error in the positive rate is more than doubled in the prevalence.

*Result.* The young adults' positive rate is $10/743 = 0.01346$. The overall false positive rate, $1 - \text{Sp} = 25/1{,}860$, is 0.01344, almost the same number, so the estimate is $0.00002/0.456$, essentially zero. The Wilson 95% interval for the positive rate is 0.0073 to 0.0246. Because the correction is a straight line, the same transformation applied to the ends of that interval gives an interval for the prevalence, from $-0.013$ to $0.0245$, or 0 to 2.45% once negative values are cut off. The true prevalence in the group, 1.6%, is inside it. The correction was not refuted by the data; the data in a group of this size cannot locate a prevalence near 2% at all. The interval counts only the sampling error of the positive rate. Treating sensitivity and specificity as estimates too, as they are, would widen it further.

**Problem 3 (how many screened people does the monitor need?).** The deployed screen flagged 79 of 1,975 adults, a rate of 4.00%, when it was built. If prevalence in the people it now screens changes and label shift holds, how many people must it screen before a one-sided test at the 5% level detects the change with 80% power?

*Approach.* By Problem 2's equation the new positive rate is $p_1 = \text{Se}\,\pi + (1 - \text{Sp})(1 - \pi)$. Treating the baseline rate $p_0 = 0.0400$ as known, the one-sample test of a proportion needs

$$n = \left(\frac{z_{0.95}\sqrt{p_0(1-p_0)} + z_{0.80}\sqrt{p_1(1-p_1)}}{p_1 - p_0}\right)^2,$$

with $z_{0.95} = 1.645$ and $z_{0.80} = 0.842$. [[tests-and-sample-size-for-a-proportion|Tests and Sample Size for a Proportion]] derives the two-sided form from the power of the test; the one-sided test puts $z_{0.95}$ where the two-sided one has $z_{0.975}$. The two square roots differ because the variance of a proportion moves with its mean.

*Result.*

| New prevalence | New positive rate | People needed |
|---|---|---|
| 15% | 8.19% | 175 |
| 10% | 5.91% | 747 |
| 3% | 2.71% | 1,272 |

*What it shows.* The monitor needs few people for a large change and many for a small one. The positive rate moves by $\text{Se} + \text{Sp} - 1 = 0.456$ times the change in prevalence, in either direction, so the 9.2-point rise to 15% moves it by 4.2 points and shows within a couple of hundred people, while the 2.8-point fall to 3% moves it by only 1.3 points and takes about seven times as many. Direction is not the cause: for a change of the same size a fall is detected slightly sooner, since a rise of 2.82 points, to 8.65%, would move the rate to 5.29% and need 1,574 people against 1,272, because a proportion nearer zero varies less. What the false positives do is set a floor. They are about 1.3% of everyone screened whatever the prevalence, so even if the condition disappeared the positive rate would fall only to 1.34%, a drop of 2.66 points that 250 people would detect; a rise has no such limit. A program planning its monitoring should choose the reporting period from numbers like these rather than from the calendar.

## A check sees only what it does not share

A project's result depends on decisions made in every phase, and the screening project shows that some of them can go wrong without any error. A misread zero in the data understanding phase let 123 adults without a valid fast into the analysis and moved sensitivity from 0.470 to 0.445, with code that ran cleanly and a positive rate that did not change. In the deployment simulated on young adults, the label-shift correction returned a prevalence of essentially zero where the true prevalence was 1.6%. In each case the check that worked drew on something the fault had not touched: the publisher's count of zero weights, and labeled data for the group. The checks that shared the faulty part could not be relied on: the second route that rebuilt the population used the same file reader and could not have seen the misread zero, and the positive rate, computed from the same flawed population, happened not to move. Rerunning a kept script reproduces a result, error included; finding an error takes a comparison with something independent of the step that made it, whoever or whatever wrote the code.

[[ethics-in-data-science|Ethics in Data Science]] takes up the obligations that come with data like these, collected about people under a survey's consent: re-identification, the limits of anonymization, and why calibration and equal error rates cannot all hold when base rates differ. [[careers-in-data-science|Careers in Data Science]] describes the roles that divide these phases among the people who do the work.

## References

- Chapman, P., Clinton, J., Kerber, R., Khabaza, T., Reinartz, T., Shearer, C., and Wirth, R. (2000). *CRISP-DM 1.0: Step-by-step data mining guide*. SPSS.
- Lipton, Z. C., Wang, Y.-X., and Smola, A. J. (2018). Detecting and correcting for label shift with black box predictors. In *Proceedings of the 35th International Conference on Machine Learning* (PMLR 80, pp. 3122–3130). arXiv:1802.03916.
- Mason, H., and Wiggins, C. (2010, September 25). A taxonomy of data science [Blog post]. *dataists*. http://www.dataists.com/2010/09/a-taxonomy-of-data-science/ (no longer online; read from the Internet Archive's copy of December 19, 2021).
- Microsoft (2016). Team Data Science Process lifecycle. Azure/Microsoft-TDSP repository, `Docs/lifecycle-detail.md`. https://github.com/Azure/Microsoft-TDSP (last changed 28 September 2017; accessed 26 December 2026).
- National Center for Health Statistics (2020a). *National Health and Nutrition Examination Survey 2017–2018*: DEMO_J, GLU_J, GHB_J, DIQ_J and BMX_J data files. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
- National Center for Health Statistics (2020b). *Plasma Fasting Glucose (GLU_J)*: data documentation, codebook and frequencies, NHANES 2017–2018. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/GLU_J.htm
- Ouyang, S., Zhang, J. M., Harman, M., and Wang, M. (2024). An empirical study of the non-determinism of ChatGPT in code generation. *ACM Transactions on Software Engineering and Methodology*. https://doi.org/10.1145/3697010. Consulted as arXiv:2308.02828v2 (17 October 2024).
- Sculley, D., Holt, G., Golovin, D., Davydov, E., Phillips, T., Ebner, D., Chaudhary, V., Young, M., Crespo, J.-F., and Dennison, D. (2015). Hidden technical debt in machine learning systems. In *Advances in Neural Information Processing Systems 28* (NeurIPS 2015) (pp. 2503–2511).
