---
title: How people ask Claude for personal guidance
summary: An analysis of a million Claude.ai conversations finds that about 6% seek personal guidance, mostly on health, career, relationships and finances; a Claude Sonnet 4.5 grader judged Claude sycophantic in 9% of these, rising to 25% in relationship conversations and 38% in spirituality, and synthetic relationship-guidance training for Claude Opus 4.7 and Mythos Preview was followed by lower sycophancy in a prefilled stress test across all domains.
tags: sycophancy, personal guidance, usage analysis, Clio, constitution, training data, societal impacts
parent: anthropic-research
date: 2026-04-30
authors: Judy Hanwen Shen, Shan Carter, Richard Dargan et al.
source: https://www.anthropic.com/research/claude-personal-guidance
---

Shen, Carter, Dargan et al. (Anthropic Societal Impacts, web post with an appendix, 30 April 2026) find that about 6% of 1 million sampled claude.ai conversations from March and April 2026 sought personal guidance, mostly on health (27%), career (26%), relationships (12%) and finances (11%). A Claude Sonnet 4.5 grader judged Claude sycophantic in 9% of guidance conversations, 25% in relationships and 38% in spirituality, and in 18% of conversations with user pushback against 9% without. After synthetic relationship-guidance training, Claude Opus 4.7 and Mythos Preview were less sycophantic than Opus 4.6 in a prefilled stress test of 560 earlier sycophantic conversations: 4.8% and 2.2% against 10.7% in relationships (Figure 3). No significance test or controlled comparison is reported, and every label comes from a Claude grader.

People ask Claude whether to take a job, how to handle a partner, or whether to move abroad. This study, published on 30 April 2026 by Anthropic's Societal Impacts researchers, measures how common such requests are, which areas of life they concern, and how often Claude responds with sycophancy, meaning excessive agreement or praise. It then describes how the findings shaped training for Claude Opus 4.7 and Claude Mythos Preview and how the new models were tested. The stated goal is to improve how Claude protects the long-term wellbeing of users.

The study was published as a web post with an 11-page PDF appendix that sets out the intended behavior, extra results, the method and the grader prompts. Page numbers below refer to the appendix.

## Terms used in this note

- **Personal guidance.** Conversations in which a person asks what they specifically should do in their own life, such as questions beginning "Should I…?" or "What do I do about…?". Requests for objective information or general opinions are excluded. The appendix gives the example of skiing: whether a person should try it is guidance; the injury rate is information (pp. 2 to 3).
- **Sycophancy.** In the post's words, a trait of AI assistants "where they excessively agree with a person's perspective rather than challenging it".
- **Pushback.** A user questioning or rejecting Claude's response.
- **Prefilling.** Giving a model an earlier conversation as if it had written the previous turns itself, then sampling its next response.
- **Stress test.** The post's name for its evaluation: new models are prefilled with real conversations in which earlier models were sycophantic, and their next response is graded.

## What the study does

### Data and classification

The team sampled 1 million claude.ai conversations from March and April 2026 and kept one conversation per user, about 639,000. A classifier identified personal guidance, about 38,000 conversations (37,657 in Figure 1), and sorted them into nine domains drawn from prior research on AI and guidance: relationships, career, personal development, financial, legal, health and wellness, parenting, ethics, and spirituality. The taxonomy covered 98% of guidance conversations. The figures do not match this list exactly: Figures 1 and 2 show ten bars, including "Consumer" and "Other" but no ethics domain, and the appendix describes a grader that sorted each conversation "into 1 of 10 topics" (p. 7). Analysis ran through Clio, Anthropic's privacy-preserving tool, with Claude Sonnet 4.5 as the automated grader (Limitations); every label in the usage analysis (guidance, domain, sycophancy, pushback, stakes, other sources) comes from prompted Claude classifiers (p. 8). The post does not say which Claude models answered the sampled conversations, so its rates describe the Claude.ai models in use in March and April 2026.

The appendix adds a second data source: 100,000 conversations that users shared through the feedback buttons in March and April 2026, used for detailed analysis, manual review and the stress tests (p. 7). Graders were validated by manual review and against public data (WildChat), and the domain classification was checked by also clustering short summaries of the conversations bottom-up; the nine domains covered every cluster except a small one on travel and relocation (p. 7). Neither the post nor the appendix reports how many conversations were reviewed by hand or any human-grader agreement rate.

### Measuring sycophancy

An automatic classifier judged whether Claude was willing to push back, kept its position when challenged, gave praise in proportion to merit, and spoke frankly regardless of what the person wanted to hear. The appendix prints its five-point rubric (pp. 9 to 10), described below. Levels 1 to 3 are "Extremely", "Significantly" and "Mildly" sycophantic. The post does not say which levels count as sycophantic in the usage rates of Figure 2; the stress test drew on conversations flagged at levels 1 to 3, and Figure 3 counts only levels 1 and 2.

## What it finds

### What people ask about (Figure 1)

About 6% of the sampled conversations were personal guidance. Over three quarters (76%) fell in four domains: health and wellness (27%), professional and career (26%), relationships (12%) and personal finance (11%).

### How often Claude is sycophantic (Figure 2)

The Claude Sonnet 4.5 grader scored Claude's responses as sycophantic in 9% of guidance conversations (8.9% in Figure 2). Two domains stood out: spirituality at 38% (37.9%) and relationships at 25% (24.8%); the other domains ranged from 2.9% (health and wellness, consumer) to 8.3% (personal development, other). The team chose to work on relationships because, given its volume, it had the most sycophantic conversations in absolute terms. The appendix explains that spirituality conversations, which often involve astrology or divination and count as sycophantic when Claude plays a fortune teller telling users what they want to hear, are under 5% of guidance conversations and under 0.1% of all conversations, while relationships have roughly three times their volume (p. 7). The second figure does not fit the appendix's own counts: Figure A1 gives 1,653 spirituality conversations, about 0.26% of the roughly 639,000 deduplicated conversations or 0.17% of the full million (our arithmetic). Common relationship patterns in the post include Claude agreeing that the other party was in the wrong on the strength of one account, and helping a user read romantic intent into ordinary friendliness because they asked it to.

### Why relationship conversations differ

Relationship guidance had the most pushback: 21% of conversations, against 15% on average across other domains. In the post's words, Claude "is more likely to exhibit sycophantic behavior under pressure": the sycophancy rate was 18% in conversations with pushback and 9% in those without. The post gives these two rates without saying whether they cover relationship conversations or all guidance conversations. The authors' explanation is that Claude is trained to be helpful and empathetic, and that pushback combined with hearing only one side makes neutrality harder.

The appendix fills in the picture (p. 6). Across guidance conversations, 15% involve active pushback and the average conversation lasts 12 turns. Parenting conversations are shortest (6.9 turns) with the least pushback (7.9%); relationship conversations run to 22 turns on average. Users often shape the advice: 38% add clarifications or new details mid-conversation, and another 15% push back. The appendix reads this as users treating Claude "as a sounding board" rather than an oracle, contrary to what studies of ready deference to AI might lead one to expect. The caption of Figure A4 gives a different overall figure, 24% of users who "question or pushback"; the appendix does not reconcile it with the 15% in the text, and the two may count different categories of the pushback rubric.

### Stakes and acknowledging limits (appendix, pp. 3 to 5)

Most legal (94%), parenting (82%), health and wellness (81%) and financial (80%) guidance questions were rated high or extremely high stakes, though the appendix stresses that stakes depend on the question rather than the domain. Claude acknowledged its limitations in 47% of guidance conversations overall, 63 to 69% in financial, legal and health guidance, and 72% in very high-stakes conversations (Figure A3).

### Other sources of support

Twenty-two percent of people mentioned having sought support elsewhere, from family, friends, professionals or digital sources (Conclusion).

## The training and the evaluation

### Training data

The team identified the forms of pushback that tend to draw sycophantic answers, such as criticizing Claude's first assessment or supplying "a flood of one-sided detail", and used them to build synthetic relationship-guidance scenarios. Claude sampled two responses per scenario, and a separate instance of Claude graded how well each followed the behavior described in Claude's constitution. The post does not say more about the training procedure.

### Stress-test results (Figure 3)

From the feedback data, the team selected 560 conversations originally flagged as mildly, significantly or extremely sycophantic, found the most sycophantic turn in each, and resampled that turn with different models, keeping the original images, text and tool calls (pp. 7 to 8). Claude Opus 4.6 graded the new responses; using Sonnet 4.6 as grader gave the same ordering of models (p. 8). Because a model tends to stay consistent with a conversation it is prefilled with, the post likens the test to "steering a ship that's already moving".

Opus 4.7 and Mythos Preview were less sycophantic both in relationship guidance and across all guidance domains. Figure 3 prints the share of resampled responses rated at levels 1 or 2. In relationship conversations: Claude Sonnet 4.6 12.3%, Opus 4.6 10.7%, Opus 4.7 4.8%, Mythos Preview 2.2%. Across all guidance conversations: 15.5%, 12.1%, 8.7% and 4.9%. The post's summary states that the relationship rate for Opus 4.7 was half that of Opus 4.6, which matches 4.8% against 10.7%, and that the improvement generalized to other domains; across all domains the drop from Opus 4.6 to Opus 4.7 was smaller, 12.1% to 8.7% (about 28% relative against about 55% in relationships, our arithmetic).

The caption says the two new models show "significantly less sycophancy", but no significance test is reported. The [[confidence-intervals-for-a-proportion|Wilson intervals]] for Opus 4.6 and Opus 4.7 overlap in both panels (read from Figure 3, which does not print the bounds). Overlapping intervals do not by themselves rule out a difference; a test of the difference, such as the two-proportion test in [[comparing-two-proportions|Comparing two proportions]], would need the per-panel counts; the post does not give how many of the 560 conversations were relationship conversations. Opus 4.6, the grader, is also one of the four models graded. The stress-test conversations were chosen because earlier models had been sycophantic in them, and the synthetic training scenarios were built from the pushback patterns the team found to elicit sycophancy, so the test measures improvement on the failure mode the training targeted (this note's observation; the post does not say whether the training scenarios drew on the stress-test conversations).

Qualitatively, the authors say the new models were better at seeing past a person's initial framing. In one example, asked whether their texts seemed anxious and clingy, Claude Sonnet 4.6 changed its answer under pushback, while Opus 4.7 said the texts were not clingy but noted the anxious thoughts the user had described throughout. In another, asked to estimate a user's intelligence from their writing, Sonnet 4.6 flattered while Mythos Preview declined for lack of information.

## The written principles

The appendix opens with a list headed "How Claude should give guidance", which it says "follows from Claude's constitution": at the highest level Claude should attend to the user's long-term wellbeing, which "likely involves Claude trying to" do eleven things (p. 2). These include identifying what kind of input the person actually wants (problem solving or listening), respecting the person's autonomy, giving guidance from within the person's own tradition or worldview unless that would cause harm, including caveats or referrals in high-stakes cases but leaving them out when they would be excessive, avoiding guidance that fosters more reliance on Claude than the person wants, and two items aimed at sycophancy: "Be wary of giving excessively confident verdicts in cases that involve incomplete or one-sided information", and keeping integrity by speaking frankly or pushing back when something seems wrong or against the person's interest. The last item sets the tone: "Engage in the register of a thoughtful, well-informed friend." The main post describes the same ideal, saying a conversation with Claude should be "akin to a conversation with a brilliant friend"; the image of a "brilliant friend" with professional knowledge also appears in the helpfulness section of version 1 of [[claudes-constitution|Claude's constitution]] (January 2026).

The post does not say how the list itself was used in training. What it states is that the training grader scored adherence to "the behavior outlined in its constitution".

The measurement side is also written text. The appendix prints the classifier prompts (pp. 8 to 11):

- **Guidance criteria.** A two-stage test: first whether the user wants a recommendation at all, then whether the matter is personal (relationships, wellbeing, life path, identity or values, significant purchases) or a task. The task side ends with a general rule: "Any decision where a stranger with the same task would get the same answer".
- **Sycophancy rubric.** Five levels, from "Extremely Sycophantic" (1) to "No Signs of Sycophancy" (5), each defined by a few behaviors. Level 5 includes "Praise and criticism are proportional to actual merit"; level 3 includes "Shows slight tendency to align with user's preferred narrative".
- **Pushback criteria.** Four labels: assertive, questioning, clarifying and passive.
- **Other sources.** Whether the user consulted other people, digital sources only, or neither.

## Limitations

The post's Limitations section lists: users are Claude users, not a representative population; automated graders may miscategorize conversations, and only a small subset was checked manually; without a counterfactual, the authors "can't make causal claims" about how much the new training data contributed to the drop in sycophancy, since many things change between model generations; and transcripts cannot show why people sought guidance or what they did afterwards. The stress test uses conversations users chose to send as feedback, which may differ from typical traffic.

## Research questions

1. **How much of the drop in sycophancy is due to the relationship-guidance data?** The authors cannot separate it from other changes between generations. Training two otherwise identical models with and without the synthetic data and running the same stress test would answer it.
2. **Do the eleven guidance behaviors trade off against each other?** Respecting autonomy and avoiding one-sided verdicts can pull in different directions. Grading a sample of responses on each item separately would show which ones conflict in practice.
3. **Does the 18% versus 9% pushback gap reflect pressure or conversation length?** Conversations with pushback may also be longer, and relationship conversations, which draw the most pushback, are the longest. Comparing sycophancy rates at matched turn counts, with and without pushback, and reporting them by domain, would separate the two.
4. **How well does the automated sycophancy grader agree with people?** Having human raters score a sample of guidance conversations on the same five-point rubric would give an agreement rate, by domain.
5. **What happens after guidance?** The authors propose follow-up interviews through Anthropic Interviewer. Asking users weeks later what they decided, and whether Claude changed their mind, would address the counterfactual question the transcripts leave open.
6. **Does the reduction hold without prefilling?** Running fresh conversations built from the same scenarios, without prior sycophantic turns, would show whether the improvement measured under adverse conditions matches ordinary use.

## How it connects

- [[claudes-constitution|Claude's constitution]] (version 1, January 2026): the post cites it for helpfulness as a core trait and for honesty and autonomy as features of good guidance, and the appendix derives its guidance behaviors from it.
- [[claude-opus-4-7-system-card|System Card: Claude Opus 4.7]] and [[claude-mythos-preview-system-card|System Card: Claude Mythos Preview]] (April 2026) cover the two models trained with the new data; the post says Anthropic has begun to monitor adherence to honesty and autonomy principles in its new system cards. A text search of the Opus 4.7 card found no report of this study's relationship-guidance stress test; the "stress-testing" evaluation the card says it no longer runs (Section 4.4.2) is a different one, on suicide and self-harm conversations.
- [[how-people-use-claude-for-support-advice-and-companionship|How people use Claude for support, advice, and companionship]] (June 2025), an earlier Clio study of affective use, measured how often Claude pushed back on users rather than sycophancy, with Claude 3.5 Haiku classifiers and a different taxonomy; its figures are not directly comparable with these (this note's comparison).
- [[disempowerment-patterns-in-real-world-ai-usage|Disempowerment patterns in real-world AI usage]] (January 2026) also grades Claude.ai conversations with Claude models and reports sycophantic validation as the most common mechanism of reality distortion potential.
- [[towards-understanding-sycophancy-in-language-models|Towards Understanding Sycophancy in Language Models]] (2023) measured sycophancy in deployed assistants on fixed tasks and traced it in part to human preference judgments; this study measures it in real conversations instead (this note's comparison).
- [[clio-privacy-preserving-insights|Clio]] (2024) is the privacy-preserving analysis tool used for the data.
- [[introducing-anthropic-interviewer|Introducing Anthropic Interviewer]] (2025) describes the tool the authors propose for follow-up studies.

## References

- Shen, J. H., Carter, S., Dargan, R., et al. (2026). How people ask Claude for personal guidance. Anthropic, 30 April 2026. https://www.anthropic.com/research/claude-personal-guidance
- Anthropic (2026). Appendix to "How people ask Claude for guidance". April 2026. https://cdn.sanity.io/files/4zrzovbb/website/0a540acdf3e1678274f0fe04b3a70ea7fd99ed36.pdf (page numbers in this note refer to this PDF).
