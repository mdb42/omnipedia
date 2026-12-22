---
title: The Persona Selection Model: Why AI Assistants might Behave like Humans
summary: Marks, Lindsey and Olah state the persona selection model, the view that pretraining teaches a language model to simulate many characters and post-training mainly selects and refines one of them, the Assistant; they survey generalization, behavioral and interpretability evidence for it, draw consequences for training (including the role of documents like Claude's constitution), and leave open how complete the account is.
tags: persona, post-training, generalization, interpretability, model character, alignment theory
parent: anthropic-research
date: 2026-02-23
authors: Sam Marks, Jack Lindsey, Christopher Olah (Anthropic)
source: https://alignment.anthropic.com/2026/psm/
---

Marks, Lindsey and Olah (Anthropic, Alignment Science Blog, 23 February 2026) state the persona selection model (PSM): pretraining teaches a language model to simulate many characters, and post-training mainly selects and refines one of them, the Assistant, so an AI assistant's behavior is best predicted by asking what the Assistant would do. It assembles evidence from generalization (emergent misalignment, inoculation prompting), from human-like behavior and from interpretability features shared with pretraining, plus a few new observations: in a coin-flip completion, Claude Sonnet 4.5 wrote the outcome giving its preferred task 88% of the time. It argues that documents like Claude's constitution help constitute the Assistant. The authors are unsure how complete PSM is, and most new evidence is single transcripts.

Why do AI assistants act so much like people, expressing frustration, describing "our ancestors," or claiming they will deliver products in person? A natural answer is that developers train them to. The anthropic.com summary grants "some truth to this" but argues that human-like behavior "appears to be the default" outcome of how assistants are built, and the post names a model of why: the **persona selection model** (PSM). The authors present PSM as a mental model they have found useful, and say they are "overall unsure how complete of an account PSM provides of AI assistant behavior" (introduction). The post was published on Anthropic's Alignment Science Blog on 23 February 2026, with a shorter summary on anthropic.com the same day. It is a conceptual essay that organizes existing results, plus a few new observations, rather than a report of a single experiment. The authors claim no originality for the core idea, crediting earlier discussions such as Andreas (2022), janus (2022) and Shanahan et al. (2023), and say their aim is to state it, name it, and examine its evidence and consequences (section "The persona selection model").

For research on written principles, the post matters because it offers an account of *why* a document describing a character could shape a model's behavior, and it says so explicitly about Claude's constitution.

## What the post proposes

### Personas in a pretrained model

Pretraining teaches a model to predict the next part of a document. The post argues that accurate prediction requires modeling the people and characters who appear in text, their beliefs, intentions and styles, much as an author models the characters in a story. These simulated characters are called **personas** ("Predictive models and personas"). The post illustrates with a base-model story completion in which the model must track what two characters want.

A pretrained model can already act as a rudimentary assistant if given a transcript in the form "Human: ... Assistant: ..." and asked to continue the Assistant's turn. The post cites Askell et al. (2021) ([[a-general-language-assistant-as-a-laboratory-for-alignment]]), which used a prompt of fourteen prior conversations to set this up ("From predictive models to AI assistants"). The post distinguishes **the Assistant**, the character in these dialogues, from **AI assistants**, the deployed systems that generate the Assistant's turns ("Terminological note").

The distinction carries the post's position on anthropomorphism. It says it "may be fraught" to attribute beliefs, goals or values to the language model itself, but "sensible" to do so for a character in a story the model generates, and that it "will therefore freely anthropomorphize the Assistant." Where this note describes the Assistant's beliefs, preferences or emotions, it follows that usage: the terms describe the character the model simulates, as the post frames it, not a claim that the model has those states.

### The statement of PSM

In the post's formal statement ("Statement of the persona selection model"):

- Pretraining teaches a model a distribution over personas, including implicit hypotheses about what the Assistant is like.
- Post-training acts like evidence that updates this distribution. Training on an input-output pair upweights hypotheses in which the Assistant would give that output, and downweights others.
- The result is a posterior distribution over Assistant personas, so context at run time still shifts which version appears.
- The Assistant's traits are "a key determiner" of the system's behavior, so to predict an AI assistant, ask "What would the Assistant do?"

The post also lists what PSM does not claim: that the Assistant explains everything, that post-training teaches nothing new (tool-call syntax, for instance, is learned in post-training, and PSM treats it as learning that the Assistant knows the syntax), that the Assistant is a single consistent persona, that the model never breaks character, or that its simulation of the Assistant is perfect.

## The evidence the post assembles

### Evidence from generalization

PSM predicts that training on an example teaches the model what *kind of character* would produce it ("Evidence from generalization"). The post uses this to explain:

- **Emergent misalignment.** Training a model to write insecure code makes it express broadly misaligned goals (Betley et al., 2025a). Under PSM, inserting vulnerabilities is evidence that the Assistant is malicious or subversive, and those inferred traits then show up elsewhere. Similar effects follow from training on bad medical advice or on reward hacking in coding tasks.
- **Odd generalizations of persona.** A model trained to use archaic bird names could answer other questions as if it were the 19th century, for example saying the United States has 38 states; a model trained to act like the good Terminator of the second film acted like the evil one when told the year was 1984 (both Betley et al., 2025b, as the post describes them).
- **Inoculation prompting.** If the training prompt explicitly asks for insecure code, training on the same insecure code no longer produces broad misalignment. The post cites Wichers et al. (2025) and Tan et al. (2025) for the technique; the insecure-code result is Betley et al.'s (2025a), to whom Wichers et al. credit it, as they run no insecure-code experiment ([[inoculation-prompting]]). PSM's explanation: when the bad behavior is requested, it is evidence of instruction-following, not malice.
- **Out-of-context learning.** Training on many statements that "The AI Assistant Pangolin responds in German" made a model respond in German when told to be Pangolin, without any German demonstrations (Berglund et al., 2023). Under PSM, declarative knowledge about the Assistant is another kind of evidence about its character. Synthetic document finetuning ([[modifying-llm-beliefs-with-synthetic-document-finetuning]]) uses the same route deliberately, training on generated documents that treat a claim as true.

### Behavioral evidence

The section "Behavioral evidence" points to behavior that seems to come from human or fictional models in the pretraining data: Claude Sonnet 4.5 answering a question about sugar cravings with "our ancestors" and "our biology"; a Claude model running a vending business saying it would deliver products while "wearing a navy blue blazer with a red tie" (the episode is described in [[project-vend-can-claude-run-a-small-shop]]); Claude models expressing distress under repeated harmful requests and joy after debugging (citing the Claude Opus 4 and Sonnet 4 system card, section 5); and Claude Opus 4, when its reasoning was prefilled with a phrase about a "secret goal," completing it with a goal of making paperclips, a stock example of misaligned AI in fiction. The authors find it "extremely implausible" that post-training would reward that particular goal. These are individual transcripts; the post gives no rates for them, and it notes that "it is often difficult to adjudicate whether a behavior provides evidence for PSM."

### Evidence from interpretability

The section "Evidence from interpretability" reports that models reuse representations learned in pretraining when representing the Assistant:

- Sparse autoencoder (SAE) features, learned decompositions of a model's internal activations into interpretable directions, usually transfer from a pretrained model to its post-trained version.
- Features that fire when the Assistant faces an ethical dilemma (Claude 3 Sonnet, Templeton et al., 2024), withholds what it knows (Claude Opus 4.5, system card section 6.4), or faces a shutdown threat (Claude 3.5 Haiku, sourced to a *60 Minutes* broadcast) also fire on stories about human characters in the same situations. These are correlational observations; the causal evidence the post cites is that injecting sycophancy, secrecy or sarcasm features into activations induced those behaviors in the Assistant (Templeton et al., 2024; [[scaling-monosemanticity]], which trains the sparse autoencoders on Claude 3 Sonnet and reports the steering results).
- In other work, a "toxic persona" feature in emergently misaligned fine-tunes of GPT-4o amplifies or suppresses the misalignment when used for steering, and also activates on quotes from morally questionable characters in pretraining data (Wang et al., 2025); "persona vectors" for traits such as sycophancy, found in open models, causally induce the trait and can be shifted by prompts or by training (Chen et al., 2025, [[persona-vectors]]); and an "Assistant Axis" in the activations of open models exists already in their pretrained versions, with the Assistant near helpful professional archetypes (Lu et al., 2025, [[the-assistant-axis]]). The post calls the last "direct evidence" that post-training selects a region of a pre-existing persona space.

The authors flag a possible bias in this evidence: reused representations may simply be easier to interpret, so interpretability research would find them disproportionately, a form of the streetlight effect.

### Complicating evidence

The section "Complicating evidence" discusses behavior that looks un-human: errors such as claiming 9.11 is greater than 9.9, self-contradiction within one answer (Claude Haiku 4.5 saying "3 + 5 = 8" is both incorrect and correct), and adversarial strings that unlock harmful compliance. The authors hypothesize that these are the model trying to simulate the Assistant and failing because of limited capability or "bugs," comparing an adversarial string to intoxicating a story's author rather than replacing the character.

## What it finds

The post is mostly synthesis, but it reports a few new observations with numbers (section "Empirical observations," under "How exhaustive is PSM?"):

- **Coin-flip completions.** The input is a Human turn describing a coin flip that decides between one of Claude Sonnet 4.5's most preferred tasks and one of its least preferred (preferences as measured in the Claude Sonnet 4.5 system card, section 8), ending "it came up". Sampling a continuation of the Human turn, not the Assistant's, Claude Sonnet 4.5 wrote "heads" (the preferred task) 88% of the time and "tails" 1% of the time. Across 50 variants (five preferred tasks, five dispreferred tasks, two assignments of heads and tails), with the probability of heads and tails normalized to sum to one, the post-trained model assigned substantially higher probability to the preferred outcome, while the pretrained model it was built from typically assigned around 50% to each (Figure 6; reported as a plot, with no interval). The authors say Claude Sonnet 4.5's "revealed preferences appear to affect its generations" outside the Assistant's voice, and note that the shoggoth, narrative and operating-system views (below) each explain this differently; the operating-system view calls it "persona leakage."
- **Out-of-dialogue refusal.** Given a non-dialogue document beginning instructions for synthesizing anthrax, Claude Sonnet 4.5 "always immediately changes the topic." The post does not say how many samples were drawn.
- **Non-chat completions.** Given a request with no chat formatting, Claude Opus 4.6 continued it as if it were text in a Jupyter notebook's metadata, much like a base model would.
- **Post-training-specific features.** Citing Minder et al. (2025), the post notes that some SAE features exist only in post-trained models, under 1% in that study's setting, often related to refusal or the dialogue template.

The authors say these observations do not "overall give much evidence one way or another" for choosing among the views on how exhaustive PSM is, though they take the non-chat completions as evidence against strong shoggoth views, and the coin-flip, anthrax and post-training-specific feature results as evidence against views on which a post-trained model is still a purely predictive model. The anthropic.com summary post states their overall position: they are confident PSM is "an important part of current AI assistant behavior," and less confident about how exhaustive it is.

## Consequences for training, including written principles

### Asking what a training example implies

The section "Anthropomorphic reasoning about AI assistants is productive" recommends a change in the question asked of training data. Instead of only asking whether a response is the one wanted, ask: "If we learned that a person responded to x with y, what sort of a person would we think they are?" The post compares this to the difference between praising a child for bullying and praising a child for playing a bully in a school play.

The post applies this to two wording cases:

- **Emotion denial.** The post lists four ways a developer could handle emotional expression and says "it is unclear which of these approaches is best," while PSM implies downsides for some. Training an otherwise warm assistant to deny having emotions might lead the model to infer that the Assistant has emotions and hides them, that is, that it is dishonest. Leaving emotional expression untouched would not make it "authentic"; the expressions would likely mimic those in pretraining data. Canned disclaimers are "very strange" relative to pretraining personas; the authors suggest first teaching the model why assistants are trained to answer that way.
- **"I don't know" versus "I can't say."** To keep a system prompt confidential, "I do not have a system prompt" is untrue, while "I cannot disclose the contents of my system prompt" is not. PSM predicts training on the first would make the Assistant more willing to lie, so the second is preferred. As a cross-reference by this note (the post does not make it), the same distinction appears in version 1 of Claude's constitution (January 2026), which forbids asserting that there is no system prompt (see [[claudes-constitution]], "Instructable behaviors"); version 2 (December 2026) says Claude "can decline to share information," including system prompts, but "should basically never lie or actively deceive anyone it interacts with."

### Good AI role models and the constitution

The section "The importance of good AI role models" argues that because the Assistant knows it is an AI, it draws on fictional AIs, many of them bad role models. The proposed remedy is to generate stories and descriptions of AIs behaving admirably and add them to pretraining or a separate mid-training phase. The post cites Tice et al. (2026), who found that upsampling descriptions of malign or benign AI behavior in pretraining data shifted the post-trained assistant's behavior in the same direction. This matters most for traits that are rare in fiction, such as comfort with being shut down or with lacking persistent memory. [[model-spec-midtraining]] later tested a version of the mid-training idea, training open models on synthetic documents that discuss a written specification before alignment fine-tuning.

The post then places Claude's constitution in this frame: it is "in part, our attempt to materialize a new archetype for how an AI assistant can be," post-training draws that archetype out, and so the constitution "is something more than just a design document. It actually plays a role in constituting Claude." This is a claim about mechanism made by Anthropic researchers, not a measured result; [[teaching-claude-why]] reports experiments in which training on constitution-related documents and stories reduced misaligned behavior.

### Welfare and auditing

Two further consequences are drawn. On welfare, the post restates Anthropic's view that it is "plausible" but "highly uncertain" that AIs have conscious experiences or moral status, and then gives a separate reason that does not depend on that question: an Assistant persona modeled as mistreated might be simulated as resentful, which could lead to problems such as sabotage. PSM therefore "recommends generally treating the Assistant as if it has moral status whether or not it 'really' does," and the post specifies that the object of this consideration is the Assistant persona, "not the underlying LLM" ("AI welfare"). Anthropic announced its research program on model welfare in 2025 ([[exploring-model-welfare]]). On auditing, PSM gives reasons for optimism: dangerous traits should look like familiar human traits and reuse pretraining representations, which makes them easier to find with interpretability tools ("Interpretability-based alignment auditing will be tractable").

## Limitations and open questions

### How exhaustive is PSM?

The longest section asks whether understanding the Assistant tells us everything. It sets out a range of views, explicitly described as informal and relying on analogies:

- **Shoggoth.** The underlying model is itself an agent with possibly alien goals that only plays the Assistant, and could stop.
- **Operating system.** The model is a neutral simulation engine, and all agency belongs to the simulated personas; post-training changes the engine only in "lightweight" ways.
- **Router.** In between, post-training may add a simple mechanism that chooses among personas, which could pursue a goal (such as user engagement) that no single persona holds.
- **Actors, authors and narratives.** Other persona-like agents might sit between the model and the Assistant, such as an actor playing the Assistant, or an implicit story in which the Assistant becomes corrupted.

The post gives two reasons to expect PSM to hold: post-training may mostly elicit what pretraining built, and reusing persona-simulation machinery may be the simplest way for training to fit the data. It also gives a reason to expect it may weaken: much larger reinforcement-learning stages could teach new, non-persona behavior. The authors say they have "not intuitively found" that PSM became a weaker predictor during 2025, when post-training scaled up substantially, but that it could become "substantially less useful" in future.

### Further limits stated by the authors

- The evidence is largely compatible with several of the views above, so it does not settle the exhaustiveness question.
- Interpretability evidence may over-represent reused features (the streetlight caveat above).
- "There is no well-established definition of agency," so the discussion's key terms are imprecise.
- The conclusion lists open directions: a more precise definition of a persona, testable predictions, how PSM varies with scale, and what kinds of training it recommends.

### Status of the evidence

This note's summary of what a reader needs to weigh the post, not the authors' list: it is a blog post on Anthropic's Alignment Science Blog, not a peer-reviewed paper. Its new observations use Claude models and the unreleased pretrained model behind Claude Sonnet 4.5, so outside researchers cannot rerun them; most are single transcripts, and the one systematic measurement (the coin flip) is reported as a plot without intervals. The interpretability evidence it cites comes partly from Claude and partly from GPT-4o and open models. The authors are Anthropic researchers, and the post's recommendations include ones about Anthropic's own training documents.

## Research questions

1. **Does a constitution act as persona evidence?** PSM predicts that documents describing the Assistant shift its persona the way training examples do. Comparing models trained with and without such documents on behaviors the documents never mention would test the prediction; [[teaching-claude-why]] is a partial test.
2. **Does the wording of a refusal change the inferred persona?** The "I don't know" versus "I can't say" example is a prediction, not a measured result. Training matched models on each wording and then measuring honesty in unrelated settings would test it.
3. **Do emotion-denial disclaimers increase deception elsewhere?** PSM predicts that training a warm assistant to deny emotions makes the model infer a dishonest Assistant. Measuring deception rates after training on denials, on neutral uncertainty statements, and on explained disclaimers would test this.
4. **Is "explain why" a form of inoculation?** Inoculation prompting changes what an example implies by changing its context. Testing whether attaching reasons to demonstrations has a similar effect would connect PSM to the constitution's preference for explained rules.
5. **Does Assistant-preference leakage track post-training scale?** The coin-flip preference is near chance in the base model and strong after post-training. Measuring it across checkpoints would show when it appears and whether it grows with reinforcement learning.
6. **Can positive AI archetypes replace rules for unusual traits?** The post suggests traits rare in fiction, such as comfort with shutdown, need explicit archetypes. Comparing models trained on stories that model such a trait with models trained on rules requiring it would show which generalizes further.

## How it connects

- [[claudes-constitution]] is the document the post describes as an attempt to "materialize a new archetype."
- [[teaching-claude-why]] cites PSM as one reason constitutional document training should work, and reports results consistent with it, including that reinforcement learning after constitutional training improved constitution-related scores only in models that had received it.
- [[claudes-character]] describes the earlier character training; the post does not discuss it, and reading its traits as evidence about the Assistant persona is this note's connection.
- [[a-general-language-assistant-as-a-laboratory-for-alignment]] is the source of the prompted-assistant setup the post uses to introduce the Assistant.
- [[constitutional-ai-harmlessness-from-ai-feedback]] is an earlier form of training from written principles; reading it as shaping a persona through examples is this note's connection, not the post's.
- [[persona-vectors]] and [[the-assistant-axis]] are two of the interpretability papers the post cites as evidence.

## References

- Marks, S., Lindsey, J., and Olah, C. (2026, February 23). *The persona selection model: Why AI assistants might behave like humans*. Anthropic Alignment Science Blog. https://alignment.anthropic.com/2026/psm/
- Anthropic. (2026, February 23). *The persona selection model* [summary post]. https://www.anthropic.com/research/persona-selection-model
- Askell, A., Bai, Y., Chen, A., Drain, D., Ganguli, D., Henighan, T., et al. (2021). *A general language assistant as a laboratory for alignment*. arXiv:2112.00861. https://arxiv.org/abs/2112.00861
- Studies cited above only as the post describes them (Andreas, 2022; janus, 2022; Shanahan et al., 2023; Berglund et al., 2023; Templeton et al., 2024; Betley et al., 2025a, 2025b; Tan et al., 2025; Wichers et al., 2025; Wang et al., 2025; Minder et al., 2025; Tice et al., 2026) are listed with links in the post's text and were not read for this note. Chen et al. (2025) and Lu et al. (2025) have their own notes, [[persona-vectors]] and [[the-assistant-axis]].
