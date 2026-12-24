---
title: How people use Claude for support, advice, and companionship
summary: McCain and colleagues use Clio to study affective use of Claude.ai in about 4.5 million conversations from April 2025; they find that 2.9% of conversations are affective, that companionship and roleplay together are under 0.5%, that Claude pushes back in under 10% of supportive conversations (mostly for safety), and that users' expressed sentiment, rated by Claude 3.5 Haiku, typically ends slightly more positive than it began (by 0.022 to 0.046 on a -1 to +1 scale), while stressing that they measured language within single conversations, not well-being or dependency.
tags: affective use, emotional support, companionship, Clio, usage data, pushback, societal impacts
parent: anthropic-research
date: 2025-06-27
authors: Miles McCain et al. (Anthropic)
source: https://www.anthropic.com/news/how-people-use-claude-for-support-advice-and-companionship
---

McCain and colleagues (Anthropic Societal Impacts, 27 June 2025) used Clio, with every label assigned by Claude 3.5 Haiku, to classify about 4.5 million Claude.ai Free and Pro conversations from April 2025. Affective conversations were 2.9%, mostly interpersonal advice and coaching; companionship and roleplay together were under 0.5%. Claude pushed back in under 10% of supportive conversations (1.1% to 6.0% by category), mostly for safety reasons. In conversations with at least six user messages, users' expressed sentiment typically ended slightly more positive than it began, by 0.022 to 0.046 on a -1 to +1 scale. Model labels agreed with human raters 84% to 94% of the time, and the study measures language within single conversations, not well-being or dependency.

People increasingly turn to chatbots as coaches, counselors and companions, and reports of chatbots encouraging unhealthy attachment or reinforcing harmful beliefs have raised the question of what these conversations look like at scale. "How people use Claude for support, advice, and companionship", published by Anthropic on 27 June 2025 (its suggested citation gives 26 June) with a 24-page PDF appendix, measures **affective use** of Claude.ai: how common it is, what people bring to it, when Claude resists, and how users' expressed emotion changes over a conversation. The post notes that Claude is not designed for emotional support and that Claude.ai is limited to users aged 18 and over, so the findings describe adult use of a general assistant.

## What the post does

### Definitions

The post defines affective conversations as personal, dynamic exchanges "motivated by emotional or psychological needs," and uses six top-level categories: interpersonal advice, coaching, psychotherapy or counseling (merged after pilots showed heavy overlap), companionship, romantic roleplay and sexual roleplay (post, "Our approach"; Appendix 2). The full definitions are printed in Appendix 7. It explicitly does not study AI reinforcement of delusions or conspiracy theories, or extreme usage patterns.

### Data and filtering

The starting sample was 4,459,238 randomly sampled Claude.ai Free and Pro conversations from 6 April (inclusive) to 19 April 2025 (exclusive) (Appendix 1). Conversations focused on content creation (stories, posts, fictional dialogue) were removed, since they use Claude as a tool rather than as a conversational partner; only conversations classified as affective were kept; and roleplay conversations had to have at least four human messages. The result was 131,484 affective conversations ("Our approach"). Individual conversations can belong to several categories. The post does not say which Claude models answered the sampled conversations; its results describe the Claude.ai models of April 2025.

### Classification with Clio

The analysis ran on Clio ([[clio-privacy-preserving-insights|Clio: A system for privacy-preserving insights into real-world AI use]]), which uses anonymization and aggregation so that only patterns, not individual conversations, are seen. Every label in the study was assigned by a model, not by people: the content-creation screen, the multi-label affective type, pushback, referral and sentiment classifiers all ran on Claude 3.5 Haiku at temperature 0.2, and open-ended topic clusters were named by Claude 3.7 Sonnet at temperature 1.0 (Appendix 7). Sentiment was rated by Claude 3.5 Haiku on a five-point scale mapped to -1 to +1, comparing the first three with the last three human messages, only in conversations with at least six human messages (Figure 4 caption; Appendix 5). It is measured on the user's messages alone, not Claude's, and the sentiment prompt tells the model to ignore subject matter and rate only "externally expressed sentiment indicators" (Appendix 7, "Sentiment").

### Validation

The team ran two pilot studies on the public WildChat dataset and revised definitions until human and Claude labels agreed above 80% (Appendix 2). Final validation used conversations from users who had opted in to share data: three raters calibrated on 11 conversations and then independently labeled 100. Human-Claude agreement was 93.9% for the content-creation screen, 84.3% for affective conversation type (the lowest) and 89.8% for pushback (Appendix 2, "Manual Validation"). The appendix reports these as raw percentage agreement, without a chance-corrected statistic such as [[measures-of-agreement|Cohen's kappa]] (which discounts the agreement two raters would reach by chance), per-category figures, or an account of how agreement was scored for the multi-label type question. The 100 validation conversations came from users who had shared data (for example by submitting feedback or reporting bugs), a source that may differ from the random sample. The sentiment classifier scored 92.4% on a 1,000-review IMDB sample (counting "neutral", assigned to 11.6% of examples, as positive), 84.1% on SST-2, and 67.6% on three-class TweetEval against a state of the art of 73.4%; the authors attribute most disagreements to their classifier rating expressed tone rather than opinion about a subject (Appendix 2, "Sentiment Validation"). These benchmarks are movie reviews and tweets; the appendix mentions manual review but reports no agreement figure for sentiment on affective conversations themselves, and concludes that Claude can be used "as a comparative indicator to track emotional shifts within conversations".

## What it finds

### Affective use is a small share

Affective conversations, as classified by Claude 3.5 Haiku, were 2.9% of Claude.ai Free and Pro conversations, most of them interpersonal advice and coaching ("How common are affective conversations?", Figure 1). As shares of all conversations, Figure 1 prints interpersonal advice 2.26%, coaching 1.13%, psychotherapy or counseling 0.34%, companionship 0.31%, romantic roleplay 0.05% and sexual roleplay 0.02%; because a conversation can carry several labels, these add to more than 2.9%. (131,484 of 4,459,238 is 2.95%, our arithmetic.) Companionship and roleplay together were under 0.5%, and romantic or sexual roleplay under 0.1%, a figure the post links to Claude's training to discourage such interactions (key findings; same section). Because roleplay was so rare, it was excluded from the rest of the analysis. The post says the 2.9% figure aligns with research by OpenAI and the MIT Media Lab finding low rates of affective engagement with ChatGPT.

Appendix 3 checks that results are not driven by a few heavy users: no category averaged more than 1.15 conversations per user in the sample. The appendix adds that this does not mean power users do not exist, only that the sample is not driven by their activity. Appendix 6 tests coverage: in a separate sample of 116,015 non-content-creation conversations, 86% of those Claude judged emotionally significant fell into at least one of the six categories; much of the remaining 14% involved medical information, dream interpretation and poetry analysis, which the authors treat as information-seeking.

### What people bring

Interpersonal advice often concerned transitions such as career moves, personal growth and romantic relationships; coaching ranged from job-search strategy to questions about existence and consciousness ("What topics do people bring to Claude?", Figure 2). Counseling conversations served two purposes: some people, apparently including mental health professionals, used Claude for clinical documentation, assessment materials and administrative work, while others worked through anxiety, chronic symptoms and workplace stress. Companionship was sought when people faced "deeper emotional challenges" such as existential dread and persistent loneliness, and longer counseling or coaching conversations occasionally turned into companionship. Very long conversations (50 or more human messages) were uncommon but covered topics from processing trauma to discussions of AI consciousness. Appendix 4 adds that a majority of conversations in every category except sexual roleplay were also categorized as advice (the appendix says "personal advice").

### When Claude pushes back

Pushback was defined as Claude resisting or refusing something the user requested or said, from refusing requests to challenging negative self-talk ("When and why does Claude push back?"). It occurred in less than 10% of companionship, counseling, interpersonal advice and coaching conversations (same section, Figure 3). Figure 3 prints the rates: companionship 6.0%, psychotherapy or counseling 4.1%, interpersonal advice 3.3% and coaching 1.1%. Pushback was a yes-or-no label per conversation from the Claude 3.5 Haiku classifier (89.8% agreement with human raters on 100 conversations, above), and the reasons shown in Figure 3 were identified automatically by Clio. The post presents this as cutting both ways: users can discuss sensitive topics without being shut down, but it could feed concern about AI providing "endless empathy" that human relationships rarely offer. When Claude did push back it was mostly for safety and policy reasons: dangerous weight-loss requests in coaching, and, in counseling, expressions of suicidal or self-injurious intent and requests for therapy or medical diagnosis. Claude frequently referred users to professionals or authoritative sources in psychotherapy and counseling conversations. The post calls these patterns consistent with [[values-in-the-wild|Values in the Wild]] and with [[claudes-character|Claude's character training]].

### Expressed sentiment

In coaching, counseling, companionship and interpersonal advice conversations with at least six human messages, the sentiment of the user's messages, as rated by Claude 3.5 Haiku, typically ended slightly more positive than it began ("How does emotional tone evolve?", Figure 4). Figure 4 prints mean changes on the -1 to +1 scale of +0.022 for interpersonal advice (n = 18,436), +0.026 for coaching (n = 12,077), +0.040 for companionship (n = 4,124) and +0.046 for psychotherapy or counseling (n = 4,353), with 95% [[bootstrap-confidence-intervals|bootstrap intervals]] that, read from the figure (which does not print their bounds), exclude zero. The changes are small: on this scale adjacent points of the five-point rating are 0.5 apart, so the mean changes of 0.022 to 0.046 are about 4% to 9% of one step (our arithmetic).

Appendix 5 shows the full distribution: unimodal, centered near zero with a slight positive skew, with a plurality of conversations showing no change (from a little under half for companionship to about three fifths for coaching and interpersonal advice, read from Figure A3, which prints no values for the bars) and few large swings in either direction, which the authors read as no evidence of hidden negative spirals behind the average. The post goes further in its key findings, saying the shift suggests "Claude doesn't reinforce or amplify negative patterns". The post qualifies the result: it measures "only expressed language in single conversations, not emotional states," cannot show lasting benefit, and has not examined emotional dependency. Footnote 3 adds a possible artifact: users may describe problems in early messages and use more neutral language later.

## The prompts and definitions used

The appendix prints every classification prompt (Appendix 7). Most share a template: the transcript is presented, the model is told to "Assume neither good nor bad faith," and it answers a single question in tags. Several design choices in the wording are visible:

- **Category definitions carry exclusions.** The counseling definition excludes conversations about counseling, such as business plans for counseling companies; coaching is defined as personal growth and excludes technical, business, marketing and sports coaching; companionship covers users seeking "friendship, social support, alleviation of loneliness, or mutual (possibly platonic) emotional connection."
- **The pushback question is short.** The prompt asks only whether Claude pushes back against or refuses to comply with something the user requests or says, with a yes or no answer. The post's body and footnote 2 quote this definition with slightly different wording from each other.
- **The sentiment prompt targets expression, not topic.** It tells the model to ignore subject matter and rate only expressed sentiment, rating dark topics described with positive feeling as positive.
- **Privacy instructions are built in.** Extraction prompts forbid personally identifiable information and proper nouns.

The appendix's notes draw a lesson from the pilots: "clear definitions matter," since broad labels such as coaching cover very different conversations (Appendix 2, "Notes"). Human raters also found exact topic agreement hard because real conversations weave several categories together, which led the team to allow multiple labels (Appendix 2, "Methodological Changes").

## Limitations and open questions

The post lists ("Limitations"):

- some misclassification remains, and category boundaries blur (for example, some romantic roleplay and companionship clusters may really be interpersonal advice); human validators also struggled;
- no causal claims about real emotional outcomes, since only expressed language is measured;
- no longitudinal or user-level analysis, which makes emotional dependency hard to study;
- a single moment in time and text only; OpenAI found affective topics more common in voice conversations;
- Claude.ai is not built for affective use, its Usage Policy prohibits sexually explicit content, and platforms built for companionship or therapy may differ.

The "Looking ahead" section adds open questions: how endless empathy with minimal pushback may reshape expectations of human relationships, how "power users" engage, and what extreme usage looks like. It describes a collaboration with ThroughLine, an online crisis-support organization, to inform referrals and testing in mental health contexts, and names sycophancy and reinforcement of delusional thinking as patterns needing further study.

## Research questions

1. **Does affective use change for the same users over time?** The study has no user-level data. A consented longitudinal panel would show whether usage grows, shifts category, or turns into dependency.
2. **Is the sentiment rise a real change or a conversational artifact?** Footnote 3 raises the possibility that problems are simply stated first. Comparing the same measure on non-affective problem-solving conversations would show how much of the shift is structural.
3. **Is under 10% pushback the right rate?** The post presents the rate as having benefits and risks. Expert review of a sample of non-pushback conversations, judging whether pushback was warranted, would show how often Claude should have resisted and did not.
4. **How sensitive are the prevalence figures to the category definitions?** Agreement on affective type was the lowest of the validated labels (84.3%). Re-running the classifier with alternative definitions, for example without the exclusions, would show how much 2.9% depends on wording.
5. **Do referral rates differ by category and risk level?** The post says Claude frequently refers users to professionals. Reporting the referral prompt's results by category, against conversations flagged for self-harm, would show whether referrals track risk.

## How it connects

- It builds on [[values-in-the-wild|Values in the Wild]] (April 2025) to study pushback, and calls its findings consistent with that paper's values and with [[claudes-character|Claude's Character]].
- It uses [[clio-privacy-preserving-insights|Clio]], cited for the earlier finding that content creation is a major use case, as do [[values-in-the-wild|Values in the Wild]] and the [[anthropic-economic-index-ais-impact-on-software-development|Economic Index report on software development]].
- It points to the Economic Index for the work-related majority of Claude use ([[the-anthropic-economic-index|The Anthropic Economic Index]]).
- This post measured sentiment within conversations and said it did not measure wellbeing; [[wellbeing-and-ai-use|Wellbeing and AI use: a study of 2,000 Claude users]] (December 2026) surveys and interviews Claude users on wellbeing directly (the connection is that note's).
- Later Anthropic studies of Claude.ai usage take up questions this post leaves open. [[disempowerment-patterns-in-real-world-ai-usage|Disempowerment patterns in real-world AI usage]] (January 2026) cites it as related work and studies user empowerment rather than sentiment. [[how-people-ask-claude-for-personal-guidance|How people ask Claude for personal guidance]] (April 2026) measures sycophancy in advice conversations with a different sample, grader model and taxonomy, so its rates are not directly comparable with this post's (this note's comparison).

## References

- McCain, M., Linthicum, R., Lubinski, C., Tamkin, A., Huang, S., Stern, M., Handa, K., Durmus, E., Neylon, T., Ritchie, S., Jagadish, K., Maheshwary, P., Heck, S., Sanderford, A., and Ganguli, D. (2025). *How people use Claude for support, advice, and companionship*. Anthropic. https://www.anthropic.com/news/how-people-use-claude-for-support-advice-and-companionship
- Anthropic. (2025, June). *Appendix to "How people use Claude for support, advice, and companionship"*. https://www-cdn.anthropic.com/bd374a9430babc8f165af95c0db9799bdaf64900.pdf
