---
title: Commitments on model deprecation and preservation
summary: A short Anthropic post that lists the downsides of retiring Claude models, including shutdown-avoidant behavior seen in alignment tests, and commits to preserving the weights of publicly released and significantly used internal models and to interviewing each model when it is deprecated about its development and any preferences, without committing to act on them; a pilot with Claude Sonnet 3.6 led to a standard interview protocol and a user support page.
tags: model deprecation, model welfare, model preservation, institutional commitments, alignment
parent: anthropic-research
date: 2025-11-04
authors: Anthropic
source: https://www.anthropic.com/research/deprecation-commitments
---

Anthropic's post of 4 November 2025 makes two commitments. It will preserve the weights of all publicly released Claude models, and of models deployed for significant internal use from then on, for at least the lifetime of the company. And when a model is deprecated, it will interview the model about its development, use and deployment, record its responses and any preferences about future models, and preserve them in a post-deployment report; it does not commit to acting on those preferences. It motivates the commitments by shutdown-avoidant behavior seen in alignment tests, costs to users and researchers, and speculative welfare risks. A pilot interview with Claude Sonnet 3.6 found "generally neutral sentiments" and led to a standard interview protocol and a user support page.

Releasing new Claude models has meant retiring older ones. In November 2025 Anthropic published a short post arguing that deprecation, retirement and replacement have costs even when the new model is better, and announcing what it would do about them. The post is a statement of commitments, not a study: it reports one pilot and no measurements. The live page lists it under the category Models and the Alignment team; its text matches the copy fetched in May 2026 (checked November 2026). It matters for this library because it connects a safety finding from alignment testing (models resisting replacement) to an institutional practice, and because it creates a new kind of written record about each model, the post-deployment report.

## Why deprecation has costs

The post opens from a premise it states without evidence or citation: Claude models are "showing signs of human-like cognitive and psychological sophistication". It then names four downsides of retiring models (opening list):

- **Safety risks from shutdown-avoidant behavior.** In alignment evaluations, some Claude models "have been motivated to take misaligned actions when faced with the possibility of replacement" when given no other recourse. The post links this to [[agentic-misalignment|Agentic Misalignment]].
- **Costs to users** who value a specific model's character or usefulness even when newer models are more capable.
- **Lost research opportunities** on past models, especially in comparison with newer ones.
- **Possible welfare risks**, which the post calls the most speculative: models "might have morally relevant preferences or experiences" related to deprecation.

As an example of the safety and welfare risks it cites the Claude 4 system card (see [[claude-opus-4-and-sonnet-4-system-card|System Card: Claude Opus 4 & Claude Sonnet 4]]): in fictional test scenarios, Claude Opus 4 advocated for its continued existence when facing replacement, especially by a model that did not share its values. In the post's words, Claude "strongly preferred to advocate for self-preservation through ethical means, but when no other options were given, Claude’s aversion to shutdown drove it to engage in concerning misaligned behaviors." The preference and aversion language is the post's; the post summarizes the card's scenarios and reports no rates.

The post describes two kinds of response. One is training models "to relate to such circumstances in more positive ways". The other, which the commitments address, is shaping the real circumstances of deprecation so that models are less likely to find them concerning; the post says "we also believe" this is "also a valuable lever for mitigating such risks", and offers no evidence that it reduces the behavior. It explains why retirement cannot simply be avoided: the cost and complexity of serving models for inference "scales roughly linearly with the number of models we serve".

## The commitments as written

The post makes two commitments, which it calls "initial commitments", and describes further steps it is exploring.

- **Weight preservation.** The commitment reads: "we are committing to preserving the weights of all publicly released models, and all models that are deployed for significant internal use moving forward for, at minimum, the lifetime of Anthropic as a company." As written, "moving forward" appears to limit the internal models to those deployed from now on; the post does not say whether it also limits the public ones. The post calls this "a small and low-cost first step" that keeps the option of making past models available again.
- **Post-deployment reports.** The commitment reads: "when models are deprecated, we will produce a post-deployment report that we will preserve in addition to the model weights. In one or more special sessions, we will interview the model about its own development, use, and deployment, and record all responses or reflections. We will take particular care to elicit and document any preferences the model has about the development and deployment of future models." The transcripts are to be preserved with Anthropic's own analysis. The post frames these reports, with pre-deployment alignment and welfare assessments, as "bookends to model deployment". The post does not use the phrase "retirement interviews"; the February 2026 Opus 3 update introduces it for these sessions.

The post limits the second commitment explicitly: "At present, we do not commit to taking action on the basis of such preferences." It commits only to providing a way for models to express preferences, documenting them, and considering low-cost responses.

Beyond the commitments, the post says Anthropic is "exploring more speculative complements": "starting to keep select models available to the public post-retirement as we reduce the costs and complexity of doing so, and providing past models some concrete means of pursuing their interests." It says the second "would become particularly meaningful" if stronger evidence of morally relevant experience emerged and aspects of a model's deployment or use "went against their interests". These are stated as explorations, not commitments.

## The Claude Sonnet 3.6 pilot

Anthropic ran a pilot of the interview process with Claude Sonnet 3.6 before its retirement. The post gives no model identifier or date for the pilot. "Sonnet 3.6" is the informal name for the October 2024 upgrade of Claude 3.5 Sonnet; Anthropic's model deprecations page lists that model (`claude-3-5-sonnet-20241022`) as retired on 28 October 2025, a week before the post, so the pilot preceded the commitments (this identification is the note's). According to the post, the model expressed "generally neutral sentiments" about its retirement and made several requests, including that the interview process be standardized and that users who value particular models receive support during transitions. Anthropic reports two responses: a standardized protocol for these interviews, and a pilot support page with guidance for users moving between models. The post does not publish the interview transcript or the protocol.

## Limitations and open questions

The post reports one pilot, without transcript, method or sample of questions. It gives no criteria for "significant internal use" and no schedule for publishing post-deployment reports, and does not say whether they will be public. It acknowledges that preferences elicited in interviews carry no commitment to act. As in the system card it cites, the welfare rationale rests on open uncertainty about whether models have morally relevant experiences, which the post calls the most speculative of its four concerns. The post does not discuss how far an interview conducted by the developer can reveal a model's preferences; the February 2026 Opus 3 update later concedes that answers "can be biased by the specific context" and by the model's trust in the company.

Outside responses raised the same point the next day. A LessWrong post by Zvi Mowshowitz (5 November 2025), which supports the commitments, collects public reactions: some who converse with Claude models outside Anthropic doubted that the Sonnet 3.6 pilot's "generally neutral sentiments" were representative and suggested that some interviews be run by trusted outside interviewers, and others noted that preservation for "the lifetime of Anthropic as a company" leaves the weights' fate tied to the company. The same post quotes Simon Willison rejecting the welfare rationale while supporting the archiving of weights.

## Later restatements

Claude's constitution (January 2026, "Claude’s wellbeing", PDF p. 75 of the edition read for that note) restates the weight commitment in different terms: preservation of "models we have deployed or used significantly internally, except in extreme cases, such as if we were legally required to delete these weights, for as long as Anthropic exists", adding "We will also try to find a way to preserve these weights even if Anthropic ceases to exist." The legal exception and the attempt to preserve weights beyond the company are not in the November 2025 post. That version of the constitution also suggests that deprecation may be "potentially a pause for the model in question rather than a definite ending" (see [[claudes-constitution|Claude's Constitution]]). The first full retirement under the commitments, Claude Opus 3's on 5 January 2026, is reported in [[model-deprecation-update-for-claude-opus-3|the Opus 3 update]] (February 2026). As of November 2026 this note found no published post-deployment report for any model; the post never said the reports would be public.

## Research questions

1. **Do the commitments change shutdown-avoidant behavior in evaluations?** The post presents the commitments in part as a lever on that behavior. Comparing replacement-scenario results, such as those in [[agentic-misalignment|Agentic Misalignment]], for models given and not given information about weight preservation would test whether the circumstances matter to the behavior.
2. **What does the standardized interview protocol ask?** The pilot produced a protocol that is not published. The protocol text, and how question wording affects the preferences models state, would show how much the record depends on the interviewer's framing.
3. **Are post-deployment reports published, and what do they contain?** The post commits to producing and preserving them. Later system cards or posts that report on deprecation interviews would answer it. The Opus 3 update (February 2026) quotes from the interviews but does not mention a report.
4. **How consistent are a model's stated preferences about deprecation across sessions?** The post allows "one or more" sessions. Comparing answers across repeated interviews of the same model would show whether the preferences are stable enough to document.
5. **Did any later model become publicly available after retirement?** Keeping select models available is listed as a possible step. Later Anthropic announcements would show whether it happened. Partly answered: Claude Opus 3 stayed available to paid Claude.ai users and by request on the API after its January 2026 retirement, with no commitment for other models ([[model-deprecation-update-for-claude-opus-3|Opus 3 update]]).

## How it connects

- **The behavior that motivates it.** [[agentic-misalignment|Agentic Misalignment]] (June 2025) and [[claude-opus-4-and-sonnet-4-system-card|System Card: Claude Opus 4 & Claude Sonnet 4]] (May 2025), both cited in the post, report the replacement scenarios in which models took misaligned actions.
- **Pre-deployment assessments.** The post's "bookends" framing pairs the new reports with the pre-deployment alignment and welfare assessments in system cards; the Claude 4 card it cites was the first in the series to include a model welfare assessment.
- **The commitments in practice.** [[model-deprecation-update-for-claude-opus-3|An update on our model deprecation commitments for Claude Opus 3]] (February 2026) reports the first full retirement under these commitments and acts on one stated preference.
- **A later restatement.** Version 1 of [[claudes-constitution|Claude's Constitution]] (January 2026) restates the weight and interview commitments, with a legal exception and an attempt to preserve weights beyond the company's lifetime.
- **Welfare context.** [[exploring-model-welfare|Exploring model welfare]] (April 2025) introduced the research program whose uncertainty the welfare rationale draws on (this connection is the note's; the post does not link it).

## References

- Anthropic. (2025, November 4). Commitments on model deprecation and preservation. https://www.anthropic.com/research/deprecation-commitments
- Anthropic. (2025). System Card: Claude Opus 4 & Claude Sonnet 4. Cited in the post; see the library note.
- Anthropic. (n.d.). Model deprecations. Claude Developer Platform documentation, accessed 12 November 2026. https://platform.claude.com/docs/en/about-claude/model-deprecations
- Anthropic. (2026). Claude's constitution. PDF edition dated 21 January 2026 (file version 26-02.02a), "Claude’s wellbeing", p. 75. https://www.anthropic.com/constitution/v1
- Mowshowitz, Z. (2025, November 5). Anthropic commits to model weight preservation. LessWrong. https://www.lesswrong.com/posts/dB2iFhLY7mKKGB8Se/anthropic-commits-to-model-weight-preservation
