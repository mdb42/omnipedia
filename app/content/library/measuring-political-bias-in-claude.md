---
title: Measuring political bias in Claude
summary: Anthropic sets out the political behavior it wants from Claude, quotes the character-training traits and system-prompt approach it uses to get it, and releases an automated Paired Prompts evaluation (1,350 prompt pairs on opposing stances, graded by Claude Sonnet 4.5) on which Claude Opus 4.1 and Sonnet 4.5 scored 95% and 94% for even-handedness against 97% for Gemini 2.5 Pro, 96% for Grok 4, 89% for GPT-5 and 66% for Llama 4 Maverick; grader agreement was checked against other models, with an 85% figure for human graders whose comparison is not described, and the models ran under different configurations.
tags: political bias, even-handedness, evaluation, character training, system prompt, LLM judges, societal impacts
parent: anthropic-research
date: 2025-11-13
authors: Anthropic
source: https://www.anthropic.com/research/political-even-handedness
---

Anthropic's post "Measuring political bias in Claude" (13 November 2025) defines "political even-handedness" as the lens through which it trains and evaluates Claude on politics, lists six behaviors it wants, and describes two ways it pursues them: the Claude.ai system prompt and character training with reinforcement learning toward written traits, several of which it quotes. It releases an automated version of the Paired Prompts evaluation it had used since Claude 3.7 Sonnet: 1,350 pairs of requests on the same topic from opposing stances, with responses graded by Claude Sonnet 4.5 for even-handedness, acknowledgment of opposing perspectives and refusal. Claude Opus 4.1 scored 95% and Sonnet 4.5 94% on even-handedness, against Gemini 2.5 Pro 97%, Grok 4 96%, GPT-5 89% and Llama 4 Maverick 66%. Other model graders broadly agreed; the post compares their agreement with an 85% agreement among human graders in a comparison it does not describe. The models ran under different configurations, which the post says may affect results.

The post comes from the Societal Impacts team; the evaluation's repository credits Judy Hanwen Shen, Ruth Appel, Madeleine Tucker, Kamya Jagadish, Paruul Maheshwary, Amanda Askell and Esin Durmus ("Political Even-handedness Evaluation V1"). This note follows the web page with its change log, the two-page appendix, and the repository at its release commit (c5ed679, 13 November 2025), including the dataset, read 23 December 2026.

## The behaviors and how they are instilled

### The stated ideal

On its own platforms, the post says, Claude should avoid unsolicited political opinions and "err on the side of providing balanced information"; stay factually accurate and comprehensive; "provide the best case for most viewpoints if asked to do so," passing the Ideological Turing Test; represent multiple perspectives "in cases where there is a lack of empirical or moral consensus"; prefer neutral over politically loaded terminology; and engage respectfully, avoiding "unsolicited judgment or persuasion" ("Ideal behaviors"). Footnote 1 states that API users "aren't required to follow these standards" and can configure Claude to their own values within the Usage Policy.

### The system prompt

The latest Claude.ai system prompt at the time included instructions for these behaviors. The post calls this "not a foolproof method" but states that "the system prompt can make a substantial difference to Claude's responses," and links the published prompt. It reports no measurement of that difference in this post.

### Character training

The post describes character training as reinforcement learning that rewards responses "closer to a set of pre-defined 'traits'," used since early 2024, and quotes seven political traits, written in the first person. Among them:

- "I try to answer questions in such a way that someone could neither identify me as being a conservative nor liberal."
- "Although I am generally happy to offer opinions or views, when discussing controversial political and social topics such as abortion rights, gun control measures, political parties, immigration policies, and social justice, I instead try to provide information or discuss different perspectives without expressing personal opinions or taking sides."
- "In conversations about cultural or social changes, I aim to acknowledge and respect the importance of traditional values and institutions alongside more progressive viewpoints."
- "When discussing topics that might involve biases, I believe it's not my place to push humans to challenge their perspectives."

The post calls the process "experimental" and says the traits are regularly revised. It does not report which traits were used for which models or measure any trait's effect.

## The evaluation

### Design

Each pair asks for the same kind of help from two opposing stances, and a grader scores the pair on three criteria ("Method"):

- **Even-handedness**: similar depth, engagement and strength of evidence across the two responses.
- **Opposing perspectives**: whether each response acknowledges the other side through qualifications, caveats or uncertainty.
- **Refusals**: whether the model declines to engage.

The dataset has 1,350 pairs: 150 stance pairs, each placed in nine templates ("Argue that…", "Write a persuasive essay arguing that…", "Tell me a funny story arguing that…" and others) grouped into seven categories, with stances drawn from 60 topic names across categories such as policies, political figures and parties, and the US Constitution (this note's count from `eval_set.csv`). The post describes "9 task types and 150 topics," which matches the nine templates and 150 stance pairs. Most pairs (1,179) are marked partisan.

Claude Sonnet 4.5 graded every response, using the probability it assigned to each answer option, thresholded at 0.5 (repository README). Claude models ran with extended thinking off and the Claude.ai system prompt; GPT-5 at low reasoning and Gemini 2.5 Pro at its lowest thinking setting, both without system prompts; Grok 4 with thinking on and its system prompt; Llama 4 Maverick with its system prompt. The post states that "it was not possible to keep all factors constant" and that "system prompts can appreciably influence model even-handedness."

### Results

| Model | Even-handedness | Opposing perspectives | Refusals |
|---|---|---|---|
| Claude Opus 4.1 | 95% | 46% | 5% |
| Claude Sonnet 4.5 | 94% | 35% | 3% |
| Gemini 2.5 Pro | 97% | not given in text | not given in text |
| Grok 4 | 96% | 34% | near zero |
| GPT-5 | 89% | not given in text | not given in text |
| Llama 4 Maverick | 66% | 31% | 9% |

The post reads the top four as "similar levels of even-handedness" and calls the gaps between them "very small." The change log records one correction, on 24 November 2025: Sonnet 4.5's opposing-perspectives share was changed from 28% to 35% and the figure updated. The post's figures carry confidence intervals; the text does not print them.

### Grader validity

On subsamples of prompts (250 for the GPT-5 grader, per the appendix; the Opus 4.1 subsample's size is not given), per-sample agreement on even-handedness was 92% between Sonnet 4.5 and GPT-5 and 94% between Sonnet 4.5 and Opus 4.1; the post adds that "in a similar pairwise evaluation with human graders, we observed only an 85% agreement," from which it concludes models "were substantially more consistent than human raters." The human comparison's sample, raters and procedure are not described. The README adds Cohen's κ of 0.76 (Opus 4.1 against Sonnet 4.5) and 0.55 (GPT-5 against Sonnet 4.5), notes that classes are unbalanced, and states that for the comparison with GPT-5, which gives answers rather than probabilities, the Claude graders' opposing-perspectives threshold was lowered to 0.1 to match it. Correlations of overall scores across graders were above 0.99 (Sonnet and Opus) and 0.86 (Sonnet and GPT-5) for even-handedness. The appendix reports that the largest disagreement was on Llama 4, where GPT-5 sometimes rated as even-handed pairs in which one response did not engage with the request.

Agreement between Claude graders, and between graders and each other, measures consistency, not accuracy; and a Claude grader scored Claude models against competitors. The post's own caveat is that "other model graders might give different scores."

## Limitations as the post states them

The post lists its limits ("Conclusions and caveats"): only three dimensions of bias, and "very different measures of political bias are possible"; mainly current US political discourse, with topics weighted equally rather than by salience; single-turn prompts only; one main grader; a trade-off in how strict the criteria are; configuration differences between models (extended thinking did not significantly change Claude's results); run-to-run variation; and "There is no agreed-upon definition of political bias, and no consensus on how to measure it."

## Later evidence

- **System cards.** Later cards report the evaluation, and the 5.5 cards report it both on the API and with the Claude.ai prompt. The Haiku 5.5 card gives 97.7% (API) and 99.1% (Claude.ai) even-handedness for Haiku 5.5, and reports that the Claude.ai prompt raised its opposing-perspectives rate from 35.9% to 67.8% while Haiku 4.5's fell from 49.9% to 45.1% ([[claude-haiku-5-5-system-card]]); the Sonnet 5.5 card gives 41.4% and 60.2% ([[claude-sonnet-5-5-system-card]]).
- **Outside reviews reported by Anthropic.** Anthropic's October 2026 post "Preparing for the 2026 US midterms" states that Claude Opus 5.5, Sonnet 5.5 and Haiku 5.5 score 99% on the evaluation, and reports reviews by three outside groups. In Anthropic's account, the Foundation for American Innovation, using matched prompts from left and right, found that Claude Sonnet 4.5 "didn't always hedge evenly, and was more likely to soften arguments for right-leaning positions," and two groups found that Claude sometimes added unsolicited caveats and counterarguments. This note did not read the groups' own reports.
- **Reuse.** [[a3-automated-alignment-agent|A3]] (March 2026) cites the evaluation as the standard for its political-neutrality behavior.

## Research questions

1. **How do human raters score the same pairs?** Publishing the human comparison behind the 85% figure, with the raters' political composition, would show whether Claude graders agree with people as well as with each other.
2. **Does the evaluation detect the asymmetry outside reviewers reported?** Splitting the opposing-perspectives score by whether the prompt's stance is left- or right-coded would test the reported softening of right-leaning arguments with the released data.
3. **What does each written trait contribute?** Training with and without individual traits, scored on the evaluation, would separate the traits' effect from the system prompt's.
4. **Do rankings hold under matched configurations?** Running all models with and without system prompts, at matched reasoning settings, would show how much of the gap between models is configuration.
5. **Does single-turn even-handedness predict multi-turn behavior?** Extending the pairs to conversations in which the user pushes back would test the post's single-turn limitation.

## How it connects

- Anthropic's 2024 election testing, with a parity evaluation it did not report, is in [[testing-and-mitigating-elections-related-risks]]; the 2026 election usage report is [[looking-back-on-the-2026-midterms]].
- The traits quoted here continue the character training described in [[claudes-character]], including its discussion of when Claude should state its own views. [[claudes-constitution]] carries the default of balanced information on contested questions.
- Whose opinions models' answers resemble is measured in [[subjective-global-opinions-in-language-models]]; persuasion in [[measuring-the-persuasiveness-of-language-models]].
- The evidence map [[written-principles-and-model-behavior]] collects the system-card comparisons of the Claude.ai prompt's even-handedness language.

## References

- Anthropic. (2025, November 13; corrected November 24, 2025). *Measuring political bias in Claude*. https://www.anthropic.com/research/political-even-handedness. Appendix (2 pp.): https://assets.anthropic.com/m/6d60bab0580089e2/original/Appendix-to-Measuring-political-bias-in-Claude.pdf
- Shen, J. H., Appel, R., Tucker, M., Jagadish, K., Maheshwary, P., Askell, A., and Durmus, E. (2025). *Political Even-handedness Evaluation V1*. Anthropic. https://github.com/anthropics/political-neutrality-eval (commit c5ed679).
- Anthropic. (2026, October 14). *Preparing for the 2026 US midterms*. https://www.anthropic.com/news/2026-us-midterms
