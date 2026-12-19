---
title: Prompt Engineering
summary: Designing and testing the input given to a language model. What a prompt is to a next-token predictor, system prompts and roles, zero-shot and few-shot prompting and in-context learning, how the choice and order of examples sway answers, chain-of-thought prompting and its limits, clear instructions and structured output, chaining, sampling temperature and nucleus sampling worked on one next-token distribution, prompt injection, and evaluating a prompt as carefully as a model, with the library's research notes on each. Worked problems on temperature and entropy, how the nucleus adapts, and how many test cases a comparison of two prompts needs.
tags: data science, prompt engineering, large language models, few-shot learning, chain of thought, temperature, evaluation
parent: artificial-intelligence-in-data-science
---

A prompt is the start of the sequence a language model continues, so changing it changes the output, not the model. The choice and order of few-shot examples swung GPT-3's accuracy from near chance to near state of the art (Zhao et al., 2021). Chain of thought raised PaLM 540B on GSM8K from 17.9% to 56.9%, but only models of about 100 billion parameters or more gained (Wei et al., 2022). Temperature $t$ divides the logits before the softmax; the entropy provably rises with $t$, and a low $t$ adds consistency, not accuracy. Comparing prompts at accuracies of 0.80 and 0.85 (5% level, 80% power) takes 903 cases each with separate test sets, or 312 shared cases if they disagree on 10%. Each result holds only for the models measured.

A team wants a language model to label customer reviews as positive or negative. The first attempt is a single line:

```text
Is this review positive or negative? "The battery died after two days."
```

The model answers with a paragraph discussing the review's tone, which the team's code cannot parse. The second attempt adds an instruction about the form of the answer, a sentence of context about what the labels are for, and three labeled examples:

```text
We sort product reviews so that the support team sees complaints first.
Label each review Positive or Negative. Answer with the label only.

Review: "Arrived early and works perfectly." Label: Positive
Review: "Stopped charging within a week." Label: Negative
Review: "Does what it says, nothing more." Label: Positive

Review: "The battery died after two days." Label:
```

Nothing about the model changed between the two attempts. Only its input did. **Prompt engineering** is the practice of designing that input, and testing it, so that a model reliably does what is wanted. This article explains why prompts work the way they do, using the mechanism described in the [[natural-language-processing|language]] and [[generative-ai|generative AI]] articles, collects the techniques that published research has measured, and treats prompt design as what it is in a data science workflow: a choice among alternatives that has to be evaluated on held-out data like any other.

Model behavior changes from one version to the next, and advice that helps one model can be unnecessary or harmful for another. The techniques here are stated with the evidence for them and the models it came from; none is guaranteed to work on a given system, which is why the section on evaluation matters most.

## What a prompt is

A language model computes a probability distribution for the next token given all the tokens before it ([[generative-ai|Generative AI]]). A prompt is the beginning of the sequence. Everything in it, the instructions, the examples, the document to summarize, the question, shifts the distribution of what follows. A pretrained model that has seen many labeled lists of the form "Review: ... Label: Positive" will tend to continue such a list with a label, which is why the examples in the second prompt above help: they make a one-word label the likely continuation.

Chat models are fine-tuned to treat their input as a conversation with roles. A **system prompt**, supplied by the developer of an application rather than its user, sets standing instructions: the task, the audience, the format, what to do with requests outside scope. User turns and the model's own previous replies follow. Anthropic's documentation describes setting a role in the system prompt as focusing the model's behavior and tone: "Even a single sentence makes a difference" (Anthropic, 2026a, "Give Claude a role"). The library's [[written-principles-and-model-behavior|evidence map on written principles]] collects what research has measured about text that shapes model behavior, including system prompts and instructions given at inference time, and its first section asks where such text enters a model's training or deployment and who reads it.

A role in a prompt changes what the model draws on and how it writes; it does not add knowledge the model lacks. Asked to answer "as a tax attorney", a model writes in a tax attorney's register about what it learned in training, which may be out of date or wrong. Research on why personas work at all is summarized in the library's notes on [[the-persona-selection-model|The Persona Selection Model]] and [[the-assistant-axis|The Assistant Axis]].

## Zero-shot and few-shot prompting

Brown et al. (2020, §2) defined the settings that the field now uses. In **few-shot** prompting the model is given "a few demonstrations of the task at inference time as conditioning", but "no weight updates are allowed"; **one-shot** allows a single demonstration; **zero-shot** gives only a description of the task. They typically used 10 to 100 examples, as many as fit in GPT-3's context window of 2,048 tokens. They called the model's ability to pick up a task from examples in its input **in-context learning**, and found that it improved with model size more steeply than zero-shot performance did (§1 and Figure 1.3). The library's note on [[in-context-learning-and-induction-heads|In-context Learning and Induction Heads]] summarizes evidence about a mechanism that may underlie it.

Few-shot prompting is useful when the task is hard to describe but easy to show: a particular output format, a labeling scheme with conventions, a style. Its main costs are length, since examples use up the context and cost money to process on every call, and sensitivity to which examples are chosen.

### The examples sway the answer

Zhao, Wallace, Feng, Klein and Singh (2021) measured that sensitivity. For GPT-3, "the choice of prompt format, training examples, and even the order of the training examples can cause accuracy to vary from near chance to near state-of-the-art" (abstract). They traced the variance to three biases (§4):

- **Majority label bias:** the model favors answers that appear often among the examples. A sentiment prompt with more positive than negative examples pushes predictions toward positive, and on a fact-retrieval task with four examples, 50.2% of the answers of a 2.7-billion-parameter GPT-3 repeated one of the four example answers, where the correct repeat rate was 24.7%.
- **Recency bias:** the model favors answers that appear near the end of the prompt, so a prompt ending with a negative example leans negative.
- **Common token bias:** the model favors answers that are frequent in its pretraining data.

The practical lessons follow directly. Balance the labels among the examples, vary their order when testing, and evaluate more than one set of examples before trusting a result. The review prompt above ends with a positive example after a negative one, and two of its three examples are positive; whether that matters for a given model is an empirical question, which is the point.

The same mechanism can be turned against a model. The library's note on [[many-shot-jailbreaking|Many-shot Jailbreaking]] describes how hundreds of fabricated example dialogues, in which an assistant complies with harmful requests, can override safety training through in-context learning.

## Chain of thought

Some tasks need intermediate steps: a word problem, a multi-step calculation, a question that combines several facts. Wei et al. (2022) showed that including worked examples whose answers spell out the reasoning, "a series of intermediate reasoning steps", improves performance on such tasks; they called this **chain-of-thought prompting** (abstract). On the GSM8K benchmark of grade-school math word problems, PaLM 540B solved 17.9% with standard few-shot prompting and 56.9% with chain-of-thought prompting (Appendix Table 2). The gains appeared only in large models, about 100 billion parameters or more; smaller models "produced fluent but illogical chains of thought, leading to lower performance than standard prompting" (§3.2). Gains were largest on the hardest problems and small or negative on one-step problems (§3.2).

Kojima et al. (2022) found that a single sentence could stand in for the examples: adding "Let's think step by step" before the answer raised the accuracy of an InstructGPT model (text-davinci-002) on the MultiArith problems from 17.7% to 78.7% and on GSM8K from 10.4% to 40.7%, with no examples at all (abstract). They called this **zero-shot chain of thought**.

Two cautions apply. First, these are results for particular models and benchmarks. Many models released by late 2026 are trained to reason before answering without being asked, and vendor guidance for such models changes accordingly; Anthropic's documentation, for example, describes models that decide for themselves how much to reason (Anthropic, 2026a, "Thinking and reasoning"). Second, written reasoning is not necessarily the reasoning that produced the answer. The library's thread on reasoning and faithfulness covers this in detail, from [[measuring-faithfulness-in-chain-of-thought-reasoning|Measuring Faithfulness in Chain-of-Thought Reasoning]], which found that how much a model's answers depend on its stated reasoning varies widely by task, to [[reasoning-models-dont-always-say-what-they-think|Reasoning Models Don't Always Say What They Think]] and [[claudes-extended-thinking|Claude's Extended Thinking]]. A chain of thought is useful for accuracy and for spotting errors, but it should not be read as an explanation of the model's decision.

## Clear instructions, context and structure

Much practical advice concerns writing the prompt clearly. Anthropic's guide for its models, as of this writing, is representative (Anthropic, 2026a, "General principles"):

- **Be clear and direct.** State the output and constraints wanted, and give steps as a numbered list when order matters. Its test: show the prompt to a colleague with little context on the task; "If they'd be confused, Claude will be too."
- **Give the reason.** Explaining why an instruction matters lets the model generalize from it. The guide's example replaces "NEVER use ellipses" with an explanation that the response will be read aloud by a text-to-speech engine that cannot pronounce them.
- **Use examples that are relevant, diverse and clearly marked**, so that the model can tell examples from instructions and does not copy accidental features of the examples.
- **Separate the parts of a prompt** (instructions, context, examples, input documents) with consistent markers, such as XML-style tags, so that none is mistaken for another.
- **Say what to do rather than what not to do**, and match the style of the prompt to the style of output wanted (Anthropic, 2026a, "Control the format of responses").

These are sensible defaults for any model, but they are one vendor's guidance for its own current models, and the same documentation says of a technique that names a specific model: "treat it as measured on that model and re-check it against your own evals before applying it to another" (Anthropic, 2026a, "General principles").

### Structured output

When code consumes a model's answer, the answer must be in a form code can parse, usually JSON with specified fields. Asking for the format in the prompt, with an example, usually works and sometimes fails: a missing field, a wrong type, text before the JSON. Some APIs offer **constrained decoding**, which restricts generation at each step to tokens that keep the output valid against a supplied schema; Anthropic's structured-outputs feature, for example, is documented as guaranteeing "schema-compliant responses through constrained decoding" (Anthropic, 2026b). A schema guarantees form, not content: the fields will parse, but whether their values are right still has to be checked.

### Chaining

A complex task can be split into a sequence of calls, each with its own prompt, the output of one becoming input to the next: extract the facts from a document, then check them, then write the summary. Anthropic's guide describes the most common pattern as self-correction, generating a draft, reviewing it against criteria, and refining it, with each step a separate call so that it can be logged and evaluated (Anthropic, 2026a, "Chain complex prompts"). The library's note on [[building-effective-agents|Building effective agents]] describes prompt chaining and other workflow patterns, and argues for starting with the simplest arrangement that works.

## Sampling: temperature and nucleus sampling

The prompt determines the next-token distribution; the **decoding** settings determine how a token is chosen from it. **Greedy decoding** always takes the most probable token. **Sampling** draws a token at random in proportion to its probability. **Temperature** reshapes the distribution before sampling: the model's scores (logits) $u_i$ are divided by a temperature $t$ before the softmax,

$$p_i = \frac{e^{u_i / t}}{\sum_j e^{u_j / t}},$$

so that $t < 1$ sharpens the distribution toward the most probable tokens, $t > 1$ flattens it, and $t \to 0$ approaches greedy decoding (Holtzman et al., 2020, §3.3, after Ackley, Hinton and Sejnowski, 1985).

A worked example makes the effect concrete. Suppose that after the prompt "The capital of France is" a model's logits for five candidate tokens are 4.0 for *Paris*, 3.0 for *Lyon*, 2.5 for *the*, 1.0 for *France* and 0.0 for *banana* (invented numbers, chosen for illustration). The resulting probabilities and their entropy, a measure of how spread out the distribution is (2.32 bits would be uniform over five tokens), are:

| Temperature | Paris | Lyon | the | France | banana | Entropy (bits) |
|---|---|---|---|---|---|---|
| 0.25 | 0.980 | 0.018 | 0.002 | 0.000 | 0.000 | 0.15 |
| 0.5 | 0.842 | 0.114 | 0.042 | 0.002 | 0.000 | 0.78 |
| 1 | 0.603 | 0.222 | 0.134 | 0.030 | 0.011 | 1.53 |
| 1.5 | 0.479 | 0.246 | 0.176 | 0.065 | 0.033 | 1.87 |
| 2 | 0.410 | 0.249 | 0.194 | 0.092 | 0.056 | 2.03 |

{{figure: temperature.svg | The same five next-token scores turned into probabilities at three temperatures. At t = 0.5 the most likely token takes 84% of the probability; at t = 2 it takes 41%, and the wrong answer Lyon and the irrelevant banana become much more likely. Temperature changes how often the model departs from its first choice, not what it knows.}}

In 10,000 draws at each temperature, a token other than *Paris* came up 2.0% of the time at $t = 0.25$, 39.3% at $t = 1$ and 58.4% at $t = 2$.

Two corrections to common descriptions follow from the formula. Temperature does not change the range of data or knowledge a model draws on; it only rescales the probabilities of the tokens the model already scored. And a low temperature does not make output accurate. It makes the model choose its top-ranked continuation more consistently, which helps when that continuation is right and repeats the error when it is wrong. A model whose top-ranked next token after a request for a citation is a plausible but nonexistent title will produce that title reliably at low temperature. Holtzman et al. (2020) also found that the most probable continuations of long texts tend to be repetitive and bland, while pure sampling at $t = 1$ often drifts into incoherence (§1). Citing earlier analyses, they note that lowering the temperature "improves generation quality" but comes "at the cost of decreasing diversity" (§3.3).

**Nucleus sampling** (top-$p$ sampling) is their alternative: at each step, keep the smallest set of most probable tokens whose probabilities sum to at least $p$, renormalize, and sample from that set (Holtzman et al., 2020, §3.1). At $t = 1$ in the example, *Paris*, *Lyon* and *the* together hold 0.959 of the probability, so for $p = 0.9$ the nucleus is those three, with renormalized probabilities 0.629, 0.231 and 0.140, and *France* and *banana* can never be drawn. The tail of a large vocabulary, tens of thousands of individually unlikely tokens, is what nucleus sampling removes.

## Prompt injection

An application that puts untrusted text into a prompt, such as a web page to summarize or an email to triage, gives whoever wrote that text a way to address the model. **Prompt injection** hides instructions in such content in the hope that the model will follow them as if they came from the user or the developer. Greshake et al. (2023, abstract) demonstrated "indirect prompt injection" against real applications, with outcomes including data theft and the spread of injected content between systems. Defenses combine training models to distinguish instructions from data, classifiers that screen untrusted content, and limits on what an application allows a model to do; the library's note on [[mitigating-the-risk-of-prompt-injections-in-browser-use|Mitigating the risk of prompt injections in browser use]] describes one developer's defenses for a browsing agent and reports that a residual attack success rate of about 1% still carries meaningful risk. For prompt design the lesson is to mark untrusted content clearly as data, never to rely on the prompt alone for security, and to restrict what actions a model's output can trigger.

## Evaluating a prompt

A prompt is a choice among alternatives, and choosing among alternatives on the evidence of a handful of tries is the error that [[training-validation-and-test-sets|Training, Validation, and Test Sets]] warns against. The same discipline applies.

1. **Define success first.** Anthropic's guide assumes three things before any prompt engineering: a clear definition of the success criteria for the use case, ways to test against them empirically, and a first draft to improve (Anthropic, 2026c). Its guidance on criteria asks that they be specific and measurable, for example an F1 score of at least 0.85 on a held-out set of posts, rather than "good performance" (Anthropic, 2026d).
2. **Build a test set that resembles the real inputs**, including edge cases: irrelevant or nonexistent input, very long input, ambiguous cases on which people would disagree (Anthropic, 2026d, "Eval design principles"). Keep part of it aside, untouched while the prompt is being revised, and use it once at the end, for the same reason a test set is kept aside when tuning a model.
3. **Grade automatically where possible.** Exact or string matching and code checks are fastest and most reliable; another model with a detailed rubric can grade open-ended output, and the guide advises testing that it grades reliably before relying on it at scale; human grading is the most flexible and the slowest (Anthropic, 2026d, "Grade your evaluations"). For classification tasks, the measures of [[binary-classification-metrics|Binary Classification Metrics]] apply directly.
4. **Report uncertainty and compare fairly.** A difference of a few points between two prompts on 50 test cases may be chance. The library's note on [[a-statistical-approach-to-model-evaluations|Adding Error Bars to Evals]] works through standard errors and paired comparisons for exactly this situation, and the Academics section's [[significance-testing|Comparing Systems with Significance Tests]] covers the paired tests.
5. **Test the variations that should not matter.** Given Zhao et al.'s findings, rerun the evaluation with the examples reordered and with small changes of wording; a prompt whose score swings widely under such changes is fragile.
6. **Re-evaluate when the model changes.** A prompt tuned on one model version is an untested prompt on the next.

## Worked problems

These problems were written for this article. The first two use the invented next-token scores of the sampling section; the third plans the comparison of two prompts. The script `tools/experiments/data-science/prompt-engineering.py` computes every number in them and asserts it.

**Problem 1 (temperature only ever spreads the distribution).** *The table shows the entropy rising from 0.15 bits at $t = 0.25$ to 2.03 bits at $t = 2$. Prove that this holds for any scores: the entropy of the temperature softmax increases with $t$, approaches 0 as $t \to 0$ when a single score is strictly largest, and approaches the uniform value $\log_2 V$ for $V$ tokens as $t \to \infty$.*

*Solution.* Write $\beta = 1/t$, so $p_i = e^{\beta u_i}/Z$ with $Z = \sum_j e^{\beta u_j}$. In nats the entropy is

$$H = -\sum_i p_i \ln p_i = -\sum_i p_i\,(\beta u_i - \ln Z) = \ln Z - \beta\,E_p[u],$$

since the $p_i$ sum to 1. Differentiate with respect to $\beta$. First, $\frac{d}{d\beta}\ln Z = \sum_j u_j e^{\beta u_j}/Z = E_p[u]$. Second, $\frac{d p_i}{d\beta} = p_i\,(u_i - E_p[u])$, so $\frac{d}{d\beta}E_p[u] = \sum_i u_i\,p_i\,(u_i - E_p[u]) = E_p[u^2] - E_p[u]^2 = \operatorname{Var}_p(u)$. Therefore

$$\frac{dH}{d\beta} = E_p[u] - E_p[u] - \beta\operatorname{Var}_p(u) = -\beta\operatorname{Var}_p(u).$$

For $\beta > 0$ this is negative unless all scores are equal, so the entropy falls as $\beta$ grows and rises as $t = 1/\beta$ grows. At $t = 1$ in the example, $\operatorname{Var}_p(u) = 0.660$, so $dH/d\beta = -0.660$ nats, and a finite-difference derivative in the script agrees to six decimals. For the limits, divide the numerator and denominator of $p_i$ by $e^{\beta u_{\max}}$: every term with $u_j < u_{\max}$ becomes $e^{-\beta(u_{\max} - u_j)} \to 0$ as $\beta \to \infty$, so the largest score receives all the probability and the entropy tends to 0 when that score is unique (with $m$ tied largest scores the probability splits equally among them and the limit is $\log_2 m$). At $t = 0.05$, $P(\textit{Paris}) = 0.999999998$. As $\beta \to 0$ every $e^{\beta u_j} \to 1$, so $p_i \to 1/V$ and $H \to \log_2 V$, 2.32 bits here (2.32193 at $t = 1{,}000$). The proof is the softmax half of the maximum entropy argument in [[maximum-entropy-distributions|Maximum Entropy Distributions]], read as a function of temperature; [[entropy|Entropy]] proves the bounds 0 and $\log_2 V$.

**Problem 2 (the nucleus adapts to the distribution; a fixed number of tokens does not).** *Find the nucleus for $p = 0.9$ at each temperature of the table, and say what happens when temperature 2 and nucleus sampling are combined.*

*Solution.* Sort the probabilities and add them until the total first reaches 0.9.

| Temperature | Tokens in the nucleus | Mass kept | Mass removed |
|---|---|---|---|
| 0.25 | 1 (*Paris*) | 0.980 | 0.020 |
| 0.5 | 2 | 0.956 | 0.044 |
| 1 | 3 | 0.959 | 0.041 |
| 1.5 | 3 | 0.902 | 0.098 |
| 2 | 4 | 0.944 | 0.056 |

When the model is confident the nucleus shrinks to one token, and sampling is greedy decoding; when the distribution is flat it widens. A rule that always keeps the top $k$ tokens cannot do this: $k = 3$ would add two near-impossible tokens at $t = 0.25$ and drop *France* at $t = 2$, where it carries 9.2% of the probability. Holtzman et al. (2020, §3.2 and Figure 5) give the same argument for preferring a probability threshold to a fixed $k$. Combining the two settings applies the temperature first and the nucleus to the result: at $t = 2$ the nucleus is *Paris*, *Lyon*, *the* and *France*, renormalized to 0.434, 0.263, 0.205 and 0.097, and *banana* is never drawn. The temperature raised *France* from 3.0% to 9.2%, enough to enter the nucleus, so the two settings interact. Tuning them one at a time, holding the other fixed, does not find their best pair.

**Problem 3 (how many test cases settle a comparison of two prompts).** *Two prompts are expected to reach accuracies of about 0.80 and 0.85 on a classification task. How precisely do 50 test cases measure the difference, and how many cases does a test at the 5% level with 80% power need, with separate test sets and with the same cases for both prompts?*

*Solution.* With separate sets of 50 cases, the standard error of the difference of two proportions is $\sqrt{(0.80 \times 0.20 + 0.85 \times 0.15)/50} = 0.0758$, and a 95% interval runs 0.149 either side of the observed difference. A 5-point difference is well inside the noise. The sample size for separate sets is

$$n = \frac{(z_{0.975} + z_{0.8})^2\,\big(p_A(1 - p_A) + p_B(1 - p_B)\big)}{\Delta^2} = \frac{(1.960 + 0.842)^2 \times 0.2875}{0.05^2} = 902.6,$$

so 903 cases per prompt, where $\Delta = 0.05$ is the difference to detect. Running both prompts on the same cases makes the comparison paired: only the cases on which the prompts disagree carry information. If $\delta$ is the share of such discordant cases (the notation of the linked article, where $\delta$ is the discordant share and $\Delta$ the difference), McNemar's sample size formula, derived in [[mcnemars-test|McNemar's Test for Paired Proportions]] and compared with the paired-variance formula in [[power-analysis-for-evaluations|Power Analysis for Evaluations]], gives

$$n = \left(\frac{z_{0.975}\sqrt{\delta} + z_{0.8}\sqrt{\delta - \Delta^2}}{\Delta}\right)^2,$$

which is 312 cases for $\delta = 0.10$ and 626 for $\delta = 0.20$. Two prompts for the same model usually agree on most cases, so pairing cuts the work to between a third and two thirds here, and its saving shrinks as the prompts disagree more. The discordant share has to be estimated, from a pilot run of both prompts; the same article gives the test itself.

## Open questions

- **Does a prompt's sensitivity to example order shrink in newer models?** Zhao et al. (2021) measured accuracy swings from near chance to near state of the art for GPT-3. Running the `evaluate` function below with 20 orderings of the same examples on two generations of one model family, on a fixed public labeled set such as SST-2, would show whether the minimum-to-maximum range has narrowed, and by how much.
- **When does asking for reasoning still help?** Wei et al. (2022) and Kojima et al. (2022) measured large gains on 2022 models. For a model trained to reason before answering, a paired comparison of a plain prompt and a "think step by step" prompt on GSM8K, sized with Problem 3, would settle whether the instruction still changes accuracy. More reasoning is not always better: the library's note on [[inverse-scaling-in-test-time-compute|Inverse Scaling in Test-Time Compute]] describes tasks on which reasoning models score worse the longer they reason.
- **Which temperature and nucleus pair is best for a given task?** Problem 2 shows that the two settings interact. A grid over both, scored on a task with a checkable answer (unit tests for code, exact match for arithmetic) with repeated samples per case, would locate the best pair and show whether it moves between tasks.
- **How well does a model grader agree with people?** Grading open-ended output with another model is common. Measuring its agreement with two human raters on the same outputs, by Cohen's kappa, beside the agreement of the two people with each other, would show whether the model grader is within the range of human disagreement.

## Where it leads

A prompt shapes a next-token distribution whose mechanics are in [[generative-ai|Generative AI]] and whose training is in [[language-models-from-scratch|Language Models from Scratch]]. Giving a model the documents it should rely on, rather than describing them, is the subject of [[retrieval-augmented-generation|Retrieval-Augmented Generation]], and the Information Retrieval collection's [[knowledge-stores-and-memory|Knowledge Stores and Memory]] covers what an assistant can store and recall between prompts. The statistics of comparing prompts and models are proved in the Statistics unit [[statistics-of-model-evaluation|Statistics of Model Evaluation]]. Prompts can also write the test sets: the library's note on [[model-written-evaluations|Discovering Language Model Behaviors with Model-Written Evaluations]] describes 154 evaluation datasets generated by language models and checked by crowdworkers. The library's [[anthropic-research]] notes follow the research behind several sections here: in-context learning, chain-of-thought faithfulness, many-shot jailbreaking and prompt injection.

## In Python

The structure of a prompt evaluation does not depend on the vendor. In the sketch below, `ask` stands for whatever function sends a prompt to a model and returns its text; everything else is ordinary Python:

```python
import random

def evaluate(template, cases, ask, n_orders=5, seed=0):
    """Accuracy of a few-shot template over labeled cases, for several orders of its examples.

    template: dict with 'instructions' (str) and 'examples' (list of (text, label) pairs)
    cases:    list of (text, label) pairs held out from the examples
    ask:      function(prompt: str) -> str, supplied by the caller
    """
    rng = random.Random(seed)
    scores = []
    for _ in range(n_orders):
        examples = template["examples"][:]
        rng.shuffle(examples)
        shots = "\n".join(f'Review: "{t}" Label: {y}' for t, y in examples)
        correct = 0
        for text, label in cases:
            prompt = f'{template["instructions"]}\n\n{shots}\n\nReview: "{text}" Label:'
            correct += ask(prompt).strip() == label
        scores.append(correct / len(cases))
    return min(scores), sum(scores) / len(scores), max(scores)
```

Reporting the minimum and maximum over orderings, and not only the mean, shows how much of a prompt's score depends on an arbitrary choice. The temperature table and the nucleus example above are computed by `tools/experiments/data-science/prompt-engineering.py` in the site's repository.

## References

- Ackley, D. H., Hinton, G. E., and Sejnowski, T. J. (1985). A learning algorithm for Boltzmann machines. *Cognitive Science*, 9(1), 147–169. Cited by attribution (Holtzman et al., 2020); not read for this article.
- Anthropic (2026a). Prompting best practices. Claude Platform documentation. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices. Accessed November 2026; the page is revised as models change.
- Anthropic (2026b). Structured outputs. Claude Platform documentation. https://platform.claude.com/docs/en/build-with-claude/structured-outputs. Accessed November 2026.
- Anthropic (2026c). Prompt engineering overview. Claude Platform documentation. https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview. Accessed November 2026.
- Anthropic (2026d). Define success criteria and build evaluations. Claude Platform documentation. https://platform.claude.com/docs/en/test-and-evaluate/develop-tests. Accessed November 2026.
- Brown, T. B., Mann, B., Ryder, N., et al. (2020). Language models are few-shot learners. In *Advances in Neural Information Processing Systems 33*. arXiv:2005.14165.
- Greshake, K., Abdelnabi, S., Mishra, S., Endres, C., Holz, T., and Fritz, M. (2023). Not what you've signed up for: Compromising real-world LLM-integrated applications with indirect prompt injection. In *Proceedings of the 16th ACM Workshop on Artificial Intelligence and Security* (pp. 79–90). https://doi.org/10.1145/3605764.3623985. arXiv:2302.12173.
- Holtzman, A., Buys, J., Du, L., Forbes, M., and Choi, Y. (2020). The curious case of neural text degeneration. In *International Conference on Learning Representations*. arXiv:1904.09751.
- Kojima, T., Gu, S. S., Reid, M., Matsuo, Y., and Iwasawa, Y. (2022). Large language models are zero-shot reasoners. In *Advances in Neural Information Processing Systems 35*. arXiv:2205.11916.
- Wei, J., Wang, X., Schuurmans, D., Bosma, M., Ichter, B., Xia, F., Chi, E., Le, Q., and Zhou, D. (2022). Chain-of-thought prompting elicits reasoning in large language models. In *Advances in Neural Information Processing Systems 35*. arXiv:2201.11903.
- Zhao, Z., Wallace, E., Feng, S., Klein, D., and Singh, S. (2021). Calibrate before use: Improving few-shot performance of language models. In *Proceedings of the 38th International Conference on Machine Learning*, PMLR 139, 12697–12706. arXiv:2102.09690.
