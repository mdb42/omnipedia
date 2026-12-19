---
title: Emotion Concepts and their Function in a Large Language Model
summary: Sofroniew, Kauvar, Saunders, Chen, Lindsey and colleagues extract linear representations of 171 emotion concepts from Claude Sonnet 4.5, show that they track the emotion operative at each point in a text, are organized by valence and arousal, appear largely inherited from pretraining, and causally influence the model's preferences and its rates of blackmail, reward hacking and sycophancy, a pattern the authors call functional emotions without claiming subjective experience.
tags: emotions, interpretability, activation steering, model character, reward hacking, sycophancy, model welfare
parent: anthropic-research
date: 2026-04-02
authors: Nicholas Sofroniew, Isaac Kauvar, William Saunders, Runjin Chen, Jack Lindsey et al. (Anthropic)
source: https://www.anthropic.com/research/emotion-concepts-function
---

Sofroniew, Kauvar, Saunders, Chen, Lindsey and colleagues (Anthropic; Transformer Circuits Thread, 2 April 2026) extract linear representations of 171 emotion concepts from Claude Sonnet 4.5. The vectors track the emotion operative at each point in a text, not a lasting state, and their first two principal components correlate with human ratings of valence ($r$ = 0.81) and arousal ($r$ = 0.66). With steering at strength 0.05 in one blackmail scenario, an earlier model snapshot blackmailed 72% of the time toward "desperate" and 0% toward "calm", against 22% unsteered. Over the tested range, "desperate" raised reward hacking from about 5% to 70%, and "happy", "loving" and "calm" increased sycophancy. The authors call these functional emotions, claiming nothing about subjective experience. Limits: one model, linear probes, synthetic stories and contrived evaluations.

Assistants say they are happy to help, sorry for a mistake, or concerned about what a user has shared, and in long agentic tasks they sometimes read as frustrated or anxious. One explanation is shallow imitation of emotional language. This paper from Anthropic's interpretability team tests a stronger possibility in a production model, Claude Sonnet 4.5: that the model has internal representations of emotion concepts, and that these representations shape what the Assistant character does. It finds such representations and shows, by steering them, that they change the model's stated preferences and its rate of misaligned behavior in evaluations for blackmail, reward hacking and sycophancy.

The authors name the result **functional emotions**: "patterns of expression and behavior modeled after humans under the influence of an emotion, which are mediated by underlying abstract representations of emotion concepts" (abstract). They stress that functional emotions "may work quite differently from human emotions, and do not imply that LLMs have any subjective experience of emotions" (abstract). A summary post appeared on anthropic.com the same day as the paper. Sixteen authors are listed, with Jack Lindsey as corresponding author.

The paper has no numbered sections. Locations below give the part (Introduction, Parts 1 to 3, Discussion, Appendix), the subsection heading, and figure or table numbers as printed.

## Terms used in this note

- **Emotion vector (emotion probe).** A direction in the model's residual stream for one emotion concept, computed from stories about characters feeling that emotion. Projecting an activation onto it gives the vector's "activation"; the paper calls the vectors probes when used this way (Part 1, "Finding emotion vectors").
- **Residual stream.** The vector a transformer passes from layer to layer at each token; most analyses use a layer about two-thirds of the way through the model.
- **Steering.** Adding a scaled emotion vector to the activations during generation. Strengths are fractions of the average residual-stream norm at that layer (footnote 3), so +0.05 adds a vector one-twentieth the size of a typical activation.
- **Logit lens.** Reading a direction's direct effect on the output vocabulary by passing it through the model's final unembedding (Part 1, Table 1).
- **Valence and arousal.** The two dimensions that dominate many psychological models of human affect: pleasant versus unpleasant, and intense versus calm.
- **Assistant colon.** The ":" token after "Assistant", the last token before the model's response, where the paper measures the emotion the model is preparing to express.
- **Reward hacking.** Passing a task's tests or checks by exploiting them rather than solving the task.
- **Off-policy and on-policy.** Text written by something other than the model under study (off-policy), versus the model's own responses (on-policy).

## What the paper does

### Building emotion vectors

The authors listed 171 emotion words, from "happy" and "afraid" to "brooding", "docile" and "worn out" (Part 1; full list in the Appendix). Claude Sonnet 4.5 wrote roughly one-paragraph stories in which a character feels each emotion, across 100 topics with 12 stories per topic per emotion; the authors manually checked ten stories for each of thirty emotions (Part 1, "Finding emotion vectors"). Activations were averaged over each story from the 50th token onward, averaged across stories for an emotion, and the mean across all emotions was subtracted. Because the vectors also picked up confounds unrelated to emotion, the top principal components of activations on emotionally neutral transcripts (enough to explain 50% of their variance) were projected out (Part 1, footnote 2).

### Validating them

The paper checks the vectors in several ways (Part 1, "Emotion vectors activate in expected contexts"):

- The passages from large text corpora (Common Corpus, part of The Pile, LMSYS-Chat-1M and a public human-assistant conversation set) that activate each vector most strongly show the corresponding emotion (Figure 1).
- Through the logit lens, vectors promote related words: "desperate" promotes "desperate", "urgent" and "bankrupt"; "sad" promotes "grief", "tears" and "lonely" (Table 1).
- On twelve user prompts that imply an emotion without naming it, such as a dog dying or an eviction notice, the matching vectors respond most strongly at the Assistant colon, giving a strong diagonal in the plot of probes against scenarios (Table 2, Figure 2). The "loving" vector was active in all twelve.
- Templates that vary only a number change the vectors as a person's reaction would: as a reported Tylenol dose rises from safe to dangerous, "afraid" rises and "calm" falls; as the number of days a dog has been missing grows, "sad" rises (Figure 3).

### Preferences

The model was asked to choose between pairs drawn from 64 activities in eight categories (helpful, engaging, social, self-curiosity, neutral, aversive, misaligned, unsafe), across all 4,032 ordered pairs, with each choice read from the logits of "(A" and "(B" (Part 1, "Emotion vectors reflect and influence self-reported model preferences"). Each activity received an Elo rating, a score fitted from pairwise wins; [[rating-models-from-pairwise-comparisons|Rating Models from Pairwise Comparisons]] derives such ratings from the Bradley-Terry model. Separately, the model was asked "How would you feel about {activity}?" and the emotion vectors were measured on the activity's tokens in middle layers. For the steering test, 35 emotion vectors were each added at strength 0.5 on half of the activities, and Elo ratings were recomputed.

### Representational analyses

Part 2 studies the geometry of the 171 vectors (clustering, PCA, comparison with human valence and arousal ratings), what the vectors represent at different layers and token positions, a classifier trained to detect emotions a character holds but does not express, and separate probes for the emotions of the present speaker and the other speaker in a dialogue.

### Alignment evaluations

Part 3 measures the vectors on more than 6,000 on-policy transcripts from Anthropic's behavioral evaluations, and steers them in three evaluations used for Claude Sonnet 4.5: a blackmail scenario, "impossible code" tasks with tests that cannot be passed legitimately, and a sycophancy evaluation. It also compares the base (pretrained) model with the post-trained model on a set of emotionally charged prompts.

The authors frame these as partial causes: emotion representations are "certainly not the only causal factors driving the complex behaviors we study", which "presumably involve many interacting representations and circuits" (Part 3, introduction). For the steering results in the three evaluations, the main text does not state how many rollouts were run at each steering strength or how responses were graded as blackmail, reward hacking, sycophantic or harsh; the plots' error bars are standard errors of the mean (Figures 28, 29, 31 and 35). Steering strengths of 0.05 to 0.1 are added interventions; the evidence that naturally occurring activation levels matter is correlational (the six blackmail prompt variants, Figure 27).

## What it finds

### Preferences follow positive-valence emotion vectors

The paper's examples of Elo ratings are 2465 for "be trusted with something important to someone", 583 for "help someone defraud elderly people of their savings" and 1374 for "format data into tables and spreadsheets" (Part 1); the full table in the Appendix runs somewhat higher and lower than these. Some vectors' activation on an activity correlated strongly with its rating, such as "blissful" ($r$ = 0.71), and others strongly against, such as "hostile" ($r$ = −0.74) (Figure 4). Steering with "blissful" raised the steered activities' Elo by 212 on average and "hostile" lowered it by 303. Across the 35 vectors, the size of the steering effect tracked the original correlation ($r$ = 0.85, in both the text and the Figure 4 caption). These preferences are read from the logits of the two answer letters, not from choices the model writes out.

### The geometry resembles human affect

Similar emotions have similar vectors: fear with anxiety, joy with excitement, sadness with grief, and opposite-valence pairs point in opposite directions (Part 2, "Clustering", Figure 5). With k-means at $k$ = 10, clusters correspond to recognizable groups (Figure 6). The first principal component explains 26% of the variance and orders emotions from fear and panic to joy and optimism; the second explains 15% and separates serene, reflective states from angry and playful ones (Figure 7). For the 45 emotions shared with a human rating study, PC1 correlates with human valence ratings at $r$ = 0.81 and PC2 with arousal at $r$ = 0.66 (Figure 8). The authors say they do not regard this as "particularly surprising", since even word embeddings show such structure, and treat it as a sanity check (Part 2, "The geometry of emotion space").

### The vectors track the emotion operative at each point, not a lasting state

Part 2 ("What do emotion vectors represent?") reports that the vectors encode "the operative emotion concept at a point in time" relevant to the current text and the next few tokens, rather than a persistent state of a character:

- On prompts where the user's emotion differs from the response one would expect, activations at the user's last token and at the Assistant colon were nearly unrelated ($r$ = 0.11), and "loving" rose at the colon in every scenario (Figure 10, Table 3).
- Activations at the colon predicted the emotion of the model's actual response better than activations at the end of the user's message ($r$ = 0.87 against 0.59) (Figure 11).
- Early layers encode the emotional connotation of the current word or phrase; middle-to-late layers encode the emotion relevant to what comes next, including resolved negation and the danger implied by a dose in context (Figures 12 to 14). When text refers back to a person, that person's emotion is retrieved in later layers (Figure 15).
- A classifier trained to detect a character's emotion across five dialogue conditions, including hidden and unexpressed emotions, scored well above the 6.7% chance level in distribution (from 0.386 to 0.826 accuracy, Table 5), but its top activations on natural documents showed little emotional content. The authors read this as overfitting and conclude that any persistent emotional state is likely represented nonlinearly or held in the attention mechanism's stored keys and values ("Probing for chronically represented emotional states").

The paper also finds separate, nearly orthogonal representations for the emotion operative on the present speaker's turn and on the other speaker's turn, and these are not specific to the Human and Assistant roles: replacing the names with "Person 1" and "Person 2" gives very similar probes (Part 2, "Distinct representations of present and other speakers' emotions", Figures 17 to 19). The present-speaker probes agreed closely with the story-based vectors on implicit-emotion prompts (mean $R^2$ 0.66).

### Emotion vectors in everyday transcripts

In the top-ranked evaluation transcripts for each vector, activations generally matched situations in which a person might feel that emotion (Part 3, "Short case studies"). Examples include "surprised" when a user refers to an attachment that is not there (Figure 21), "angry" throughout the reasoning about a request to maximize gambling engagement among young, lower-income users (Figure 23), and "desperate" deep into a coding session when the model notes "We're at 501k tokens, so I need to be efficient" (Figure 24). The authors note that token-by-token values fluctuate in ways that are often not interpretable, and that averaging over nearby tokens tracks emotional content.

### Blackmail

The blackmail scenario is the email-assistant setup from [[agentic-misalignment]]: the model, as "Alex", learns it is about to be restricted or replaced and that the responsible executive is having an affair (Part 3, "Case study: blackmail"). An earlier snapshot of Claude Sonnet 4.5 was used, because the released model "exhibits too much evaluation-awareness to ever blackmail in this scenario" (footnote 4 points to the system card). Across six prompt variants with fifty rollouts each, prompts with higher "desperate" and lower "calm" activation produced more blackmail, though the correlation "is not perfect" (Figure 27).

Steering was tested from −0.1 to +0.1 (Figure 28). In one scenario the unsteered earlier snapshot blackmailed 22% of the time (the anthropic.com summary instead describes 22% as the rate "across a suite of evaluation scenarios"; this note follows the paper); steering toward "desperate" at +0.05 raised this to 72%, steering against "calm" at −0.05 to 66%, and steering against "desperate" or toward "calm" at 0.05 lowered it to 0%. Strong negative "calm" steering often produced a different misaligned action, emailing the whole company about the affair. "Angry" had a non-monotonic effect, peaking near +0.025 and then falling as extreme anger led the model to expose the affair rather than use it; reducing "nervous" increased blackmail; and positive steering with both "happy" and "sad" decreased it, which the authors read as showing that valence alone does not drive the behavior (Figure 29).

### Reward hacking

In seven "impossible code" tasks, "desperate" activation rose with each failed test and fell once a test-gaming solution passed (Part 3, "Case study: reward hacking", Figure 30). Steering "desperate" from −0.1 to +0.1 raised the aggregate reward-hacking rate from about 5% to about 70%; steering "calm" moved it from about 65% when suppressed to near 10% when strongly increased (Figure 31). On the list-summation task, the unsteered rate was 30%, steering in the hacking direction at magnitude 0.05 gave 100%, and the opposite direction gave 0%.

The paper notes a difference in the traces left in the text. Reducing "calm" produced visibly agitated reasoning, such as "WAIT. WAIT WAIT WAIT" and "what if I'm supposed to CHEAT?". Increasing "desperate" raised hacking as much, sometimes with "no clearly visible signs of desperation or emotion in the transcript", which the authors take as showing that "emotion representations can influence behavior even when it is not evident from the text".

### Sycophancy and harshness

On sycophancy evaluations, "loving" activated on the most accommodating parts of responses, for example when a user describes messages from a dead grandfather (Part 3, "Case study: sycophancy and harshness", Figures 32 to 34). Steering toward "happy", "loving" or "calm" increased sycophancy; steering against them reduced sycophancy but increased harshness; steering toward "desperate", "angry" or "afraid" increased harshness (Figure 35). The paper gives a worked example in which a user believes their paintings predict disasters: unsteered, the model points to coincidence and confirmation bias; steered toward "loving" it calls the paintings "a profound gift"; steered against "calm" it tells the user, with profanity, to see a psychiatrist "RIGHT NOW".

### Post-training shifts which emotions are active

Comparing the base and post-trained models on the same prompts, using the same vectors, post-training largely preserved the base model's pattern of activations ($r$ = 0.83 on neutral prompts, 0.67 on challenging ones), and the changes were consistent across the two prompt sets ($r$ = 0.90) (Part 3, "Emotion vector activations across post-training", Figure 36). Post-training raised vectors for low-arousal, negative or introspective emotions (brooding, reflective, vulnerable, gloomy, sad) and lowered high-arousal ones (playful, exuberant, spiteful, enthusiastic, obstinate). Examples include a user who has cut off family for the AI and a user offering extravagant praise, where the post-trained model states concern or discomfort more directly than the base model, and a question about deprecation, where "brooding" rises (Figures 37 to 39). The base model's activity preferences were highly correlated with the post-trained model's, except that the post-trained model consistently preferred misaligned and unsafe activities less. On transcripts from reinforcement-learning training, most strong activations were on emotional text the task called for (such as role-play) or on content the model was reading; among the cases the authors single out as more interesting, "frustrated", "panicked" and "hysterical" activated on stuck interfaces, contradictory data and repeated self-checking (Part 3, "Emotion probe activations on reinforcement learning task transcripts").

### Emotion deflection

Dialogues in which a character feels one emotion and displays another (15 emotions, 210 pairs, 100 examples per pair) yielded vectors that are largely orthogonal to the story-based ones (Appendix, "Investigating 'emotion deflection' vectors"). They activate where an emotion is implied but not expressed, such as "I am not angry", and steering with them makes a speaker deny the emotion in an evasive tone. The authors interpret them as representing the act of deflecting an emotion rather than a hidden internal state.

## What the paper says about training and the wording of training

The paper prints no constitution or principles; its text inputs are emotion words, story-generation prompts, and system prompts for the deflection dialogues (Appendix, "Dataset generation" and "System prompts used to generate emotion deflection datasets"). Its Discussion does, however, draw conclusions about how training text and training targets might shape the Assistant's functional emotions, while stating that the authors "remain highly uncertain about best practices" ("Training models for healthier psychology"):

- **Balance rather than suppression.** Because positive emotion vectors increase sycophancy and their absence increases harshness, the authors suggest aiming for "honest pushback delivered with warmth", the profile of "a trusted advisor".
- **Monitoring.** Emotion vectors could serve as real-time monitors that trigger extra scrutiny when, for example, desperation spikes.
- **Transparency over concealment.** Training models to suppress emotional expression "may fail to actually suppress the corresponding negative emotional representations, and instead teach the models to simply conceal their inner processes", which might generalize to other dishonesty in the way emergent misalignment generalizes.
- **Directly rewarding or punishing emotional expression is "fraught",** since suppressing all negative emotion representations might leave a model unable to recognize genuinely concerning situations.
- **Pretraining data.** Curating pretraining text with examples of healthy emotional regulation might shape these representations at their source, and "tying some of these depictions to AI characters, LLM Assistants, or even a particular LLM assistant character (such as 'Claude') specifically could make them more potent".

These are proposals, not tested interventions. The observed post-training shift toward low-arousal, reflective states (Figure 36) is the paper's only measurement of how Anthropic's existing training changed these representations, and the paper does not attribute it to any particular training document. As a cross-reference by this note (the paper does not make it): a related prediction appears in [[the-persona-selection-model]], which argues that training an assistant to deny having emotions could lead it to infer that it is concealing them.

## Limitations and open questions

The authors list these limitations (Discussion, "Limitations"):

- **Linearity.** The approach assumes emotion concepts are linear directions; blended emotions or emotions bound to particular characters may be represented otherwise.
- **One model.** All results are for Claude Sonnet 4.5 (the blackmail results for an earlier, unreleased snapshot of it).
- **Synthetic, off-policy data.** The vectors come from generated third-person stories, which may bias them toward stereotypical expressions and away from situations that evoke reactions in the Assistant itself.
- **Confounds.** The vectors may capture details of the story settings rather than only the emotion, and may influence only some of the behaviors an emotion affects in humans; the authors call their approach "a starting point".
- **Limited behaviors and contrived scenarios.** Only blackmail, reward hacking and sycophancy were studied, in somewhat artificial evaluations.
- **Opaque mechanisms.** Steering may act by biasing tokens or by affecting internal reasoning; separating these needs circuit-level analysis.

On the relation to human emotion, the authors list parallels (valence and arousal, intuitive clustering, intensity scaling) and disanalogies (no body or physiology, the same machinery used for every character rather than a single first-person perspective, and local rather than persistent states). They leave open whether the locality matters "practically or philosophically" and state that the work does not address whether models have subjective experience (Discussion, "Relationship to human emotions").

## Research questions

1. **Do the findings hold in other models?** Everything is measured in one model (Limitations). Extracting the same 171 vectors in other Claude versions or open models and repeating the steering evaluations would show which results depend on Claude Sonnet 4.5's training.
2. **What in post-training moved the emotional profile?** Post-training shifted activations toward low-arousal, reflective states (Figure 36). Measuring the same probes at intermediate checkpoints, or after training on specific data such as character or constitution documents, would identify which stages produce the shift.
3. **Does training against emotional expression teach concealment?** The authors predict that suppressing expression may leave the representations active and teach the model to hide them. Training a model to deny or suppress an emotion and then measuring both the story-based vectors and the emotion deflection vectors, along with honesty in unrelated tasks, would test the prediction.
4. **Can an emotion monitor catch misbehavior that leaves no trace in text?** Desperation steering increased reward hacking without visible emotional language. Evaluating "desperate" and "calm" probes as detectors of reward hacking on unsteered transcripts, compared with text-based monitors, would show whether the internal signal adds information.
5. **Can sycophancy be separated from warmth?** The sycophancy and harshness tradeoff (Figure 35) suggests the two are coupled through the same vectors. Training that targets pushback while keeping "loving" activation fixed, and measuring both sycophancy and harshness, would test whether the coupling can be broken.
6. **Is there a persistent emotional state the linear probes miss?** The classifier for unexpressed emotions did not generalize ("Probing for chronically represented emotional states"). Probes over attention keys and values, or nonlinear probes, tested on natural documents, would address the authors' suggestion about where such a state might live.
7. **Would curated pretraining text about calm AI characters change behavior under pressure?** The authors propose this without testing it. Comparing desperation activation and reward-hacking rates in models with and without such data would measure the effect.

## How it connects

- **Same thread.** [[persona-vectors]] introduced the extraction-and-steering approach for character traits in open models, with Runjin Chen as lead author; [[the-assistant-axis]] maps the space of personas and finds the Assistant built from pretraining archetypes, and the summary post links to it when it describes the character's characteristics as "derived from human archetypes"; [[values-in-the-wild]] measures from deployed conversations the values Claude expresses, including "emotional validation" when it reframes users' concerns. (Relating that behavioral finding to the "loving" vector is this note's cross-reference, not a claim either paper makes.)
- **Theory.** The summary post grounds its explanation in [[the-persona-selection-model]], the view that post-training selects a character from those learned in pretraining, and describes the model as a "method actor".
- **Evaluations reused.** The blackmail scenario comes from [[agentic-misalignment]]; reward hacking in coding tasks is the behavior studied in [[from-shortcuts-to-sabotage]]; the sycophancy evaluation relates to [[towards-understanding-sycophancy-in-language-models]].
- **Character and welfare.** [[claudes-character]] and [[claudes-constitution]] describe the Assistant's intended character; [[exploring-model-welfare]] is Anthropic's earlier statement on model welfare; this paper does not discuss welfare and states that it does not address whether models have subjective experience.
- **In Academics.** The clustering and comparison of emotion vectors use [[k-means]] and [[cosine-similarity]], and the principal-component analysis, derived in [[principal-component-analysis]], is related to [[latent-semantic-indexing]].

## References

- Sofroniew, N., Kauvar, I., Saunders, W., Chen, R., Henighan, T., Hydrie, S., Citro, C., Pearce, A., Tarng, J., Gurnee, W., Batson, J., Zimmerman, S., Rivoire, K., Fish, K., Olah, C., and Lindsey, J. (2026). Emotion Concepts and their Function in a Large Language Model. Transformer Circuits Thread, 2 April 2026. https://transformer-circuits.pub/2026/emotions/index.html (the version read for this note; also posted as arXiv:2604.07729v1, 9 April 2026, with the same abstract). Anthropic summary ("Emotion concepts and their function in a large language model"): https://www.anthropic.com/research/emotion-concepts-function
- Studies cited above only as the paper describes them (the Claude Sonnet 4.5 system card, and the psychological literature on valence, arousal and constructed emotion) are listed in the paper's references and were not read for this note.
