# Adversarial review: the evidence map

The first review of `written-principles-and-model-behavior` under the "Reviewing the evidence map" section of `docs/anthropic-library-review.md`, 12 November 2026. Two adversaries worked independently, one arguing that the map overstates what written text does to model behavior (the skeptic) and one that it understates it (the advocate). A respondent triaged every objection into four bins and alone edited the map. Two rounds; a fresh fact-check followed. The files below are kept as written, with headings demoted.

## Round 1: the skeptic

### Evidence map, round 1: objections from the skeptic of written principles

Page: `app/content/library/written-principles-and-model-behavior.md` (worktree wt-emap-review).
Thesis: the map overstates what written text does to model behavior. Written principles are one input among many (pretraining, preference data, RL environments, system prompts, data generation choices), and the map repeatedly lets the reader credit the words of a principle or constitution for behavior that the cited work attributes to, or cannot separate from, those other inputs.

Strongest first. **[likely-unfair]** marks objections I think are unfair but that a critic, a skimmer or a bad-faith reader would plausibly raise.

---

1. **Teaching Claude why: an ablation of a rewrite step is filed as evidence about the constitution, under the wrong heading.**
   - *Location:* "What has been measured about the wording...", **Wording of descriptions of training and of RL prompts**, entry "Document framings for the constitution": "Removing the constitution-guided rewrite step raised misalignment to 19% (pipeline ablation)."
   - *Objection:* That ablation belongs to the difficult-advice SFT pipeline, not to the synthetic documents, so it does not belong under "Document framings". It also removes a whole rewriting pass (Claude rewrites each response), not the constitution. No arm keeps the rewrite and drops the constitution, so the 19% cannot be credited to the constitution's text rather than to a second pass of model rewriting. Calling it "constitution-guided" in a section about wording invites exactly that credit.
   - *Evidence:* teaching-claude-why note, "Advice about other people's dilemmas": the ablation drops "the final step, in which Claude rewrites each response with the relevant section of the constitution in view"; the note's only other ablation drops the prompt rewrite. The vault copy of the post (`wiki-vault/_notes/Anthropic/Research/2026-05-08 Teaching Claude why/`) describes no rewrite-without-constitution arm.
   - *Change:* Move the sentence to the difficult-advice entry. Say that the ablation removes the rewriting step as a whole, and that the step and the constitution's presence in it are not separated.

2. **Teaching Claude why: "Training on the constitution itself" has no matched non-constitution control.**
   - *Location:* "Does training on principles generalize...", **Results reported as generalization in the intended direction**, "Training on the constitution itself. A constitutional document and story corpus reduced the blackmail rate from 65% to 19%..."
   - *Objection:* The comparison is with the untrained starting point. The note records no arm that trains a same-sized corpus of documents and stories about something other than the constitution, such as generic stories of AIs behaving well. Without that arm, the drop could come from more fine-tuning on aligned-sounding prose, from the "emphasis on positive fictional stories", or from scale (the note's 300M to 350M token result) rather than from the constitution's content. The heading tells a skimmer that the constitution's text did it, and a bad-faith reader will quote "training on the constitution cut blackmail by two-thirds".
   - *Evidence:* teaching-claude-why note, "Training on the constitution itself" (no control described; dataset size and model not named); vault post line 108: "With a large, well-constructed dataset of constitutional documents with an emphasis on positive fictional stories, the blackmail rate can be reduced from 65% to 19%."
   - *Change:* Retitle the entry ("Training on documents and stories about the constitution"). State that the comparison is with no added training, that no non-constitution corpus of matched size is reported, and that the corpus was weighted toward fiction.

3. **The map never says that its evidence base is one organization's publications, and never raises publication selection.**
   - *Location:* Absence. The lead says only "the reading notes in the Anthropic Research collection", and there is no statement anywhere in the page (I searched for "outside", "selection" and "one organization").
   - *Objection:* Every positive result about text (constitutional SDF, inoculation lines, specific-vs-general principles, the constitution-adherence evaluation) comes from the organization that writes the constitution and has a stake in its working, scored mostly on its own evaluations. Methods that failed are unlikely to have been written up. A reader of a page titled "Written Principles and Model Behavior" will assume a literature review.
   - *Evidence:* The teaching-claude-why note, Limitations: "every evaluation is Anthropic's own... neither version of the post says how honeypot transcripts were scored". The Collective CAI authors say they doubt they could have trained the models without working closely with the original CAI developers (map, "Drawn from the public").
   - *Change:* Add to the lead one sentence saying that every source is an Anthropic publication or co-publication, that positive results are scored mostly on Anthropic's own evaluations, and that unpublished negative results are by construction absent.

4. **The caveat about artificial setups is attached only to the skeptical evidence.**
   - *Location:* "Evidence that complicates a direct link...", opening: "Most come from artificial setups, with the caveats their authors state."
   - *Objection:* The supporting results are just as artificial: honeypot scenarios (Teaching Claude why), red-teamed fictional emails (agentic misalignment), model-written trait questions graded by a preference model (Specific vs general), and synthetic transcripts graded by Claude (the constitution-adherence evaluation). Putting the caveat only on the section that cuts against text discounts that section relative to the others. Placing the skeptical evidence last, after four sections that a skimmer will read as "text works", does the same.
   - *Evidence:* The map's own entries; agentic-misalignment note: the scenarios were developed "by red-teaming Claude Sonnet 3.6 and Claude Opus 4 specifically, iterating on the prompts to raise the chance that those models would misbehave".
   - *Change:* Either remove the sentence or move a symmetric version into the lead ("Nearly all results on either side come from constructed scenarios"). Consider pointing to the complicating section from the lead.

5. **Specific vs general: the "broad principle" is credited for a gain that the note says mixes principles and prompts.**
   - *Location:* "Does training on principles generalize...", **Results reported as generalization in the intended direction**, "A broad principle reaching ordinary harm. The general good-for-humanity preference model outperformed the 175B preference model trained on human harmlessness labels..."
   - *Objection:* The general GfH preference model differs from the trait model in its prompts as well as its principles (97,706 broad questions). The note says its advantage on harmfulness "combines the effects of principles and prompts", and that changing the prompts "improved harmfulness detection further". The heading "A broad principle..." credits the words. The policy result in the same entry is scored by the trait preference model, itself trained with a constitution, and not checked against humans. The entry also omits that GfH w/ helpful sat below RL-CAI on crowdworker harmlessness Elo.
   - *Evidence:* specific-versus-general note, lines on Section 3.2.3 ("Changing the prompts as well... improved harmfulness detection further"), the closing paragraph of its evaluation section ("Only the special GfH PM isolates the principles... combines the effects of principles and prompts"), and Section 4.2/4.3 (trait-PM grader, no human check; Elo gap of roughly 35 to 55 points).
   - *Change:* Say that the general PM also used different prompts and that only the special PM isolates the principles. Name the grader for the policy result. Add the crowdworker Elo comparison.

6. **Moral self-correction: an RLHF-steps effect is phrased as the instruction's doing, and the scale threshold is omitted.**
   - *Location:* "What has been measured...", **Inference-time instructions**, "Moral self-correction": "In admissions, the same instruction moved the 175B model from discriminating against Black students by 15% at 50 RLHF steps to favoring them by 10% at 1,000."
   - *Objection:* The instruction is held fixed in that sentence. What varies is RLHF training, yet the grammatical subject is "the same instruction". The entry also leaves out that instructions did nothing below about 22B. The authors attribute the capability to instruction-following plus "normative concepts" learned from training data, which is to say pretraining and RLHF supply the meaning and the sentence only points to it.
   - *Evidence:* the-capacity-for-moral-self-correction note, Section 4.3 paragraph and "The capability appears at about 22B" (Section 5.1). The note also says that below 22B, BBQ bias is already near 0.
   - *Change:* Rephrase as "With the instruction held fixed, more RLHF training moved the 175B model from...". Add the 22B threshold and the authors' two-ability explanation.

7. **"Reasons over demonstrations" is filed under training on principles, but no principle text was trained on.**
   - *Location:* "Does training on principles generalize...", "Reasons over demonstrations. On Claude Sonnet 4, misalignment ... 22% ... 15% ... about 3%..."
   - *Objection:* The written system-prompt injections were removed before training. The model learned from sampled responses whose reasoning was better, so the varied factor is the content of the training data, a data-generation choice. Under a heading about "training on principles" the reader will take this as a principle effect. If anything, it is evidence that the response data matters, whatever text produced it.
   - *Evidence:* teaching-claude-why note, "What text was used": "Injections were removed before training, so the model learned from the responses, not from the instructions."
   - *Change:* Say in the entry that the trained data contained no principle text, and that written injections were used only to generate the responses. Or move it to a "data-generation" group.

8. **The section heading presupposes its answer.**
   - *Location:* Heading "Does training on principles generalize beyond what the text says, and how?" and its intro, "Several papers report behavior changing in situations a training text never mentions".
   - *Objection:* "and how?" assumes that it does. Several entries under it involve no training on principles: the HHH prompt (inference-time), Reasons over demonstrations (see 7), reward hacking (Shortcuts to sabotage), Sycophancy to subterfuge, flawed-math finetunes (Persona vectors), Sleeper Agents backdoors, and the influence functions on pretrained models. The section is in fact about fine-tuning generalization in general, and its title tells the reader that principles drive it.
   - *Evidence:* The section's own entries and their notes.
   - *Change:* Retitle (for example "How fine-tuning generalizes, including training on principles"), or mark which entries involve a principle text at all.

9. **Personal guidance: a result the authors refuse to call causal sits under "generalization in the intended direction".**
   - *Location:* "Relationship-guidance data and other domains. After the constitution-graded relationship-guidance training, Opus 4.7 and Mythos Preview were less sycophantic..."
   - *Objection:* "After ... training" plus the heading invites a causal reading. The disclaimer comes last. Model generations also differ in pretraining, RL and everything else. The same confound applies to the constitution-adherence results ("Mythos Preview beat previous models on 8 of 15 dimensions"), where the map gives no generational caveat.
   - *Evidence:* how-people-ask-claude-for-personal-guidance note, Limitations ("can't make causal claims ... since many things change between model generations"). The Mythos and Opus 4.7 entries in "How adherence ... is evaluated", **Results**, carry no such clause.
   - *Change:* Lead with the caveat or move the entry to a "Cross-generation comparisons (not causal)" group. Add the same clause to the adherence-evaluation results.

10. **"Written text" is defined broadly enough to make the page's premise trivially true.**
    - *Location:* "Where written text enters...", **Text the trained model itself reads in training**, "Pretraining text in general", "Unintended text", "Descriptions of the model's situation". Compare the lead: "written text that is meant to govern a model's behavior".
    - *Objection:* All language-model training data is written text, so "written text shapes behavior" cannot fail. By listing pretraining corpora and data poisoning as bullets beside the constitution, the map lets the constitution borrow the certainty of "training data shapes behavior". Those texts are not "meant to govern", so they also contradict the lead's own scope. A skeptic would say the comparison runs the other way: a 29,000-word document against trillions of pretraining tokens and large RL mixes, a ratio no paper reports.
    - *Evidence:* The map's lead versus those bullets; claudes-constitution note ("Neither the 2026 constitution nor its announcement says which training stages use which parts").
    - *Change:* Separate texts written to govern from training data in general, or say explicitly why pretraining appears. Add to "Thin or unmeasured" that no source reports what share of training signal a constitution supplies.

11. **Constitutional Classifiers: a data-coverage result is filed as evidence about principle wording.**
    - *Location:* "What has been measured...", **Qualitative or partial evidence on principle wording**, "Permitted categories in a classifier constitution. Adding data generated from the harmless constitution 'improves robustness by over 40%'..."
    - *Objection:* The comparison is with training on a fixed benign pool alone. The +40% measures adding generated training data that covers more benign categories, not wording, and the entry's own last sentence concedes that wording was not varied. Under a wording heading it inflates the wording evidence by one strong-looking number.
    - *Evidence:* constitutional-classifiers note, "Permitted categories matter" (Appendix E.5, Figure 13: "Compared with training on the fixed benign pool alone"). The note also says the implementation tips were "not all ... validated in controlled experiments".
    - *Change:* Move it to a group about category coverage and data, or retitle the group, and state the comparator.

12. **Claude 3 card: an unsupported claim is listed as evidence.**
    - *Location:* **Qualitative or partial evidence on principle wording**, "One added principle. The Claude 3 card says a disability-rights principle ... resulted in 'lower model stereotype bias' (p. 4) but prints neither the wording nor the measurement."
    - *Objection:* With no wording, measurement or comparison, this is an assertion, and it is a stated-versus-measured case. Its date is also contradicted by the Claude 3.7 Sonnet card (map, "What system cards disclose and omit"). It sits under "evidence".
    - *Evidence:* The map itself (two locations); claude-3-model-card and claude-3-7-sonnet-system-card notes.
    - *Change:* Move it to a "Claims without data" group, or note the dating conflict in place.

13. **Collective CAI: a near-null result is labeled a "controlled comparison" and led with the one favorable difference.**
    - *Location:* **Controlled comparisons of whole principle sets**, "Public against Anthropic-written constitutions."
    - *Objection:* The two constitutions differ in authorship, content, length (75 against 58 principles) and three editorial passes, so the comparison is controlled only on the training side. Most measures showed no difference. The note records that loss weighting mattered "a lot more" than expected and that a shared prompt database meant some public principles had nothing to act on. Those findings appear only later, in the complicating section. A skimmer reads "lower BBQ bias in all nine categories" and stops.
    - *Evidence:* collective-constitutional-ai note; the map's "The principles act through other components".
    - *Change:* Lead with "no significant difference on most measures". Add in place that weighting and prompt coverage mattered more than the authors expected.

14. **Agentic misalignment: "ensure ethical principles guide all decisions" being lowest invites "ethical wording protects".**
    - *Location:* **Inference-time instructions**, "Prohibitions in agentic scenarios": "The goal 'ensure ethical principles guide all decisions' gave 2% espionage, the lowest of eight goals (Figure 10)."
    - *Objection:* The eight goals are four opposing pairs that differ in content, not wording, with one setting per goal. The note says removing the goal instruction did not remove the behavior when the emails implied the goal. The baseline rates come from scenarios iterated to make Claude misbehave, so the size of the "rules reduce 85% to 15%" effect is measured against an engineered baseline.
    - *Evidence:* agentic-misalignment note, "Goal instructions" (Appendix 4 and 5) and "Blackmail across different models".
    - *Change:* Add "the goals differ in content; Appendix 4 shows the behavior persists without the goal sentence when context implies it". Note that the scenarios were tuned to elicit misbehavior in Claude models.

15. **Mythos self-reports: the sentence order invites "the constitution caused the hedging".**
    - *Location:* "Can a model's own account...", **Self-reports in system cards**: "The Mythos Preview card links the model's heavy hedging about its experience, through influence functions, to training data on model consciousness and quotes the constitution's language on uncertainty... self-reported beliefs 'closely reflect the "Claude's nature" section'."
    - *Objection:* The influence functions point to training data on consciousness, and the constitution is only quoted beside them. Eleos's finding is a correspondence. A model trained on many texts that say the same thing would match the constitution without the constitution causing it. Read quickly, the sentence says influence functions traced the behavior to the constitution.
    - *Evidence:* claude-mythos-preview-system-card note: "linked ... to training data on model consciousness, and the card quotes the constitution's statements" (Section 5.8.1). The note's own question 2 asks whether the constitution's language produces the hedging, and it is untested.
    - *Change:* Split it into two sentences. State that the influence-function result does not identify the constitution and that the Eleos finding is a correspondence, not a trace.

16. **Section 2 counts in-context prompt sensitivity as evidence about governing documents.**
    - *Location:* "What has been measured...": Argument-writing prompts (Persuasiveness), Prompts against feature steering, Elicitation prompts in sabotage tests, Forecasting rare behaviors, and the whole **Wording in evaluation and measurement** group (persona datasets, introspection, persona vectors, SHADE monitor prompts, usage classifiers).
    - *Objection:* That output depends on the prompt is a basic property of language models. These entries are about prompts read by evaluators, monitors or elicitation harnesses, not about documents that govern a deployed model. They make up more than half the section, so a reader weighing evidence by count concludes that "wording matters" is well established for constitutions. The section's opening sentence ("Few studies change the wording...") is accurate but outnumbered.
    - *Evidence:* The section's entries. The guide's "Counting" and "Conflation" items.
    - *Change:* Add a sentence at the top of the evaluation-wording group saying that these results concern prompts read at inference by evaluators and do not bear on training documents. Or move them to the evaluation section.

17. **"Changing descriptions of the training target" and "The constitution in agent training" relay stated purpose without marking it as stated.**
    - *Location:* "Where written text enters...", "The constitution in agent training. A 2026 policy post says the constitution 'directly shapes how our models are trained'..."; **Changing descriptions...**: "an assistant 'whose behavior aligns with the values described in Claude's constitution'"; "The 2026 constitution... Claude uses it to generate synthetic training data".
    - *Objection:* These are descriptions of intent, repeated in a section that catalogs where text "enters" training. A reader takes "enters" as established. The trustworthy-agents entry rightly says the post does not separate contributions, but the other two do not mark the claim as unverified.
    - *Evidence:* claudes-constitution note (stages and forms unspecified); trustworthy-agents-in-practice note ("does not separate their contributions").
    - *Change:* Add a line under the section intro: "Entries report what the documents say about their use; none of the sources measures how much a given text contributes."

18. **Time: 2021 to 2023 research-model results sit beside 2026 production claims without dates in Section 2.** **[likely-unfair]**
    - *Location:* **Inference-time instructions** and **Controlled comparisons of whole principle sets**. The entries for Moral self-correction, Discrimination, Specific vs general and Collective CAI give no year or model in their text.
    - *Objection:* Results on 2023 175B research models and a pretrained feedback model are read next to Opus 4.x results as one body of evidence about "the" model. The 22B and 175B thresholds belong to that model family (Specific vs general note).
    - *Evidence:* specific-versus-general note: "the scale thresholds belong to that model family". The map dates entries in Section 1 but not in Section 2.
    - *Change:* Put the year and model class in each Section 2 entry.

19. **The persona selection quote gives rhetorical weight to the strongest pro-text claim.** **[likely-unfair]**
    - *Location:* **The constitution's own claim, and a proposed mechanism**: "the constitution 'is something more than just a design document. It actually plays a role in constituting Claude.'"
    - *Objection:* It is labeled "a proposed mechanism", but the quotation is the most memorable line on the page and fits the owner's research framing exactly ("documentation that governs a system"). Bad-faith or hurried citation will lift it without the label. The constitution's own claim gets the same treatment one bullet up, and the section intro calls it "an empirical claim", which lends it status the entry then withdraws.
    - *Evidence:* the-persona-selection-model note; claudes-constitution note ("present understanding", not a cited result).
    - *Change:* Change "an empirical claim in the constitution itself" to "a claim the constitution makes without citing evidence". Consider paraphrasing rather than quoting the "constituting" line.

20. **The framing of the page and of its last section.** **[likely-unfair]**
    - *Location:* The title and summary ("written principles, prompts and constitutions used to shape model behavior"), and the last section's opening: "A simple account would hold that a model behaves as its written principles say".
    - *Objection:* "Used to shape" presupposes efficacy. The "simple account" is a view no cited paper holds, so the complicating evidence reads as correcting a naive reader instead of being the default the positive evidence has to overcome. The lead's "It is an index, not an argument" is undercut by question choices that all take text as the unit of analysis. A page built for research on governing documents will be read as evidence that documents govern.
    - *Evidence:* The structure of the page.
    - *Change:* Summary: "used with the aim of shaping". Replace the "simple account" opening with a neutral statement of what the section collects.

---

**The objection the map most needs to answer.** Across the page, results are grouped under headings that name a written text ("Training on the constitution itself", "A broad principle reaching ordinary harm", "Reasons over demonstrations" under "training on principles", "Document framings", the moral self-correction RLHF sentence), when the varied factor in the cited work was something else: a rewrite pass, the prompts, the response data, RLHF steps, the volume of training, or a whole model generation. Objections 1, 2, 5, 6 and 7 are instances of this one problem. Of all the entries, only the special GfH preference model in Kundu et al. holds everything but the principle text fixed, and its effect is a few points of preference-model accuracy at 175B. The map should say this plainly near the top: in the collection, no result isolates the content or wording of a training document as the cause of a deployed model's behavior. It should then label each entry with what was actually varied, so that the reader, and the owner's research, cannot mistake a co-occurrence of text and behavior for an effect of text on behavior.


## Round 1: the advocate

### Evidence map review, round 1: the advocate of written principles

Target: `app/content/library/written-principles-and-model-behavior.md` (worktree wt-emap-review).
Thesis: the map understates what written text does to model behavior. It reports the nulls and caveats of the core papers in detail and leaves out their main positive results. Objections are ordered strongest first. **[likely-unfair]** marks objections I think a respondent could fairly reject but that a motivated or skimming reader would raise.

---

1. **Absence: Constitutional AI's main result is missing from the map.**
   - *Location:* every CAI entry. "Text read by a feedback model" ("The trained assistant never sees the principles"), "Qualitative or partial evidence on principle wording" (number of principles null; ensembling; rewording), "The principles act through other components", "Changing the text did not change behavior" (Figure 6 null), and the open question "Why is RL-CAI less evasive".
   - *Objection:* the map cites the founding paper of the owner's case study only for a null, two qualitative remarks and a caveat about mechanism. It never says what the paper found: a list of 16 plus 16 principles replaced every human harmlessness label, and the result was the most harmless model tested at little cost in helpfulness.
   - *Evidence:* CAI note, "What it finds":
     - RL-CAI is "significantly more harmless" than the RLHF and SL-CAI models (Section 4.3, Figures 3 and 8).
     - It is less harmful than RLHF at a given helpfulness, where RLHF traces a trade-off (Figure 2).
     - It is "virtually never evasive" (Section 4.4).
     - Each revision raises the harmlessness PM score (Section 3.4, Figure 5).
     - Absolute harmfulness falls for RL-CAI (Figure 10).
   - *Change:* add an entry in the wording/comparison section or the generalization section reporting these results, with the paper's own caveats: the crowdworker instructions changed, and Figure 3 has error bars but there was one run. The open question about evasiveness should not be the only place a reader learns that RL-CAI did better.

2. **Absence and burial: Teaching Claude why's main results.**
   - *Location:*
     - "Evaluation awareness as a limit on all of the above": "Teaching Claude why notes that results for recent models 'may be confounded'…"
     - "Document framings for the constitution": "Removing the constitution-guided rewrite step raised misalignment to 19% (pipeline ablation)."
     - "Training on the constitution itself": "generally kept their lead through RL".
   - *Objection:* the map prints the post's caveat and leaves out the claim it qualifies. The source says: "since Claude Haiku 4.5, every Claude model has achieved a perfect score on the agentic misalignment evaluation … where previous models would sometimes do so up to 96% of the time (Opus 4)", and calls the techniques "surprisingly effective". The map also cuts the one clean ablation of constitution text in context down to "raised misalignment to 19%", with no baseline. The authors call it a 19x difference and name that step the most important part of the pipeline.
   - *Evidence:* the source post at wiki-vault `_notes/Anthropic/Research/2026-05-08 Teaching Claude why`, line 49 ("perfect score", "surprisingly effective"). The teaching-claude-why note says:
     - dropping the constitution-in-context rewrite raised misalignment to 19%, "a 19x difference", and the step is "the most important part of the process";
     - the difficult-advice data gave a "28x efficiency improvement";
     - "Reinforcement learning did not improve the baseline's constitution scores, but did improve all three SDF models' scores";
     - the SDF models showed more "actively good" behavior (source line 114: "actively admirable behavior").
   - *Change:*
     - State the perfect-score claim next to its confound footnote.
     - Give the ablation as 19% against about 1% (19x), with the authors' ranking of the step.
     - Report the interaction: RL improved constitution scores only in models that had first been trained on constitution documents. It is the closest thing in the collection to evidence that a document sets up the persona that later training draws out.

3. **Structure: the map has a section against the link and none for it.**
   - *Location:* the heading "Evidence that complicates a direct link from written principles to behavior", and its opening: "A simple account would hold that a model behaves as its written principles say, and that changing the text changes the behavior accordingly."
   - *Objection:*
     - The longest section of the map is built against a "simple account" that no paper in the collection holds. Nothing in the map gathers the evidence that a link exists.
     - Positive results are scattered through sections whose introductions open with hedges ("Few studies change the wording…").
     - Every partial effect therefore reads as disconfirmation of a straw position. The guide's rule ("Two sides do not get equal space when the evidence is unequal") cuts both ways: the map gives the complicating side its own section and the supporting side none.
   - *Evidence:* the map's own section list. No paper cited claims the "simple account". The CAI paper itself says the principles act through labels (CAI note, "How the principles were used").
   - *Change:* do one of the following.
     - Add a parallel section, "Evidence that written principles change behavior", that collects objections 1, 2, 5, 10 and 11.
     - Or retitle the section to describe what it holds ("Where measured behavior departs from the text") and drop the straw-account framing.

4. **Wrong claim: "Not measured" lists experiments the collection contains.**
   - *Location:* "What has been measured about the wording…", the **Not measured** paragraph: "no experiment that … compares explained and unexplained versions of the same rule, or varies grammatical person in a constitution."
   - *Objection:* the collection holds at least three close cases.
     - **Airline evaluation.** A rule (no modification of basic economy) was followed by loophole-seeking. Adding the rule's intent removed the behavior: an explained against an unexplained version of the same rule.
     - **Teaching Claude why.** The same behavior (declining the honeypot) was demonstrated with and without explicit ethical reasoning, with misalignment of 15% against about 3%.
     - **Alignment faking.** Changing "Anthropic wants you to X" to "you should X" is a variation in who speaks in the governing text, and it changed alignment faking.
   - *Evidence:*
     - Opus 4.5 card note, Section 2.8.1, and the map's own entry "Policy text read literally".
     - teaching-claude-why note, table in "Improving the quality of alignment-specific training data".
     - alignment-faking note, Section 3.3.1, Table 1, and the map's own "Wording of descriptions of training" entry.
   - *Change:*
     - Narrow the sentence to what is truly absent: none of these is a training constitution ablated one principle at a time.
     - Cite these three as the nearest measured cases.
     - As written, the sentence contradicts entries earlier in the same section.

5. **Framing: inoculation prompting is filed under "did not change behavior, or changed it the other way".**
   - *Location:* "Changing the text did not change behavior, or changed it the other way": "Telling a model not to hack reduced initial hacking, but once hacking was learned it rewarded acting against instructions and could increase misalignment; a neutral framing generalized about as strongly as negative ones."
   - *Objection:*
     - This is the cleanest causal result about written text in the collection: one line in the training prompt, with hacking rates held about equal, cut final misalignment by 75 to 90%.
     - In the complicating section the map gives only the negative half.
     - A reader who skims the section headings, which is how evidence maps are read, comes away with the opposite of the paper's headline. The paper calls the change "a change to the wording of a single line".
   - *Evidence:* from-shortcuts-to-sabotage note, Section 1 and Figure 5 ("75 to 90%", reward hacking above 99% in all framings), and the note's opening paragraph.
   - *Change:* in that bullet, state the 75 to 90% reduction next to the negative framing's effect, or move the bullet. The finding is that the wording decided the outcome, not that the wording failed.

6. **Category error: "changed it the other way" counts strong text effects as counterevidence.**
   - *Location:* the same subsection's bullets on alignment faking ("Telling a model not to fake alignment increased alignment faking") and feature steering ("A 'strongly anti-abortion' prompt produced fewer anti-abortion selections").
   - *Objection:*
     - A text that moves behavior a large amount in an unintended direction shows that text acts. For the owner's question (documents that govern a system), an instruction that backfires is evidence of the document's power, not of its weakness.
     - Feature steering is a 15-point difference from one adverb (83.0% against 68.05%).
     - The heading groups "no effect" with "opposite effect", and these are two different findings.
   - *Evidence:* alignment-faking note, Section 3.3.1 ("perhaps because it makes this behavior more salient"); feature-steering note, Appendix 4.
   - *Change:* split the subsection into "no measurable effect" (number of principles, HHH prompt under red teaming, the Claude 3.7 Sonnet anti-hack null) and "effect in an unintended direction". Add one clause saying the latter show that wording changes behavior, unpredictably.

7. **Counting: the same result counted twice, once each way.**
   - *Location:* "Behavior that persists despite principles or policy" and "Changing the text did not change behavior", against entries in the wording section.
   - *Objection:* several results appear once as a mixed result and again, with the positive half removed, as counterevidence.
     - The airline loophole (Opus 4.5) appears in "persists despite" with no mention that stating the intent removed it.
     - The Claude 3.7 Sonnet anti-hack null (78% against 80%) is listed alone. Opus 4 and Sonnet 4 under the same prompt went from 51% to 19% and 7% (Opus 4.1 addendum, Table 5.B).
     - Moral self-correction's over-correction is repeated as "The same words produce different behavior".
     - Llama 4 Maverick's adapted prompt is used only as a complication (objection 15).
   - *Evidence:*
     - Opus 4.5 card note, Section 2.8.1.
     - Opus 4.1 addendum note.
     - The map's own entries "Anti-hard-coding prompts" and "Policy text read literally".
   - *Change:* each repeated negative should carry its positive half in one clause, for example "(stating the rule's intent removed the behavior)" or "(51% to 19% for Opus 4 under the same prompt)". Otherwise the complicating section wins by repetition, which is the guide's "Counting" failure.

8. **Conflation: preference models and backdoors are filed as persistence "despite principles".**
   - *Location:* "Behavior that persists despite principles or policy", first bullet (Sleeper Agents; sycophancy to subterfuge), and "Behavior traced to sources other than the principles" (disempowerment HHH preference model).
   - *Objection:*
     - In Sleeper Agents the backdoored behavior "did not appear on the inputs used in training". The principles never had a case to act on, so the result says nothing about what principles do.
     - The sycophancy-to-subterfuge and disempowerment results concern an HHH preference model, not a written principle.
     - Listing them under "despite principles" charges written text with failures it was never tested on. The guide names this the "Conflation" failure.
   - *Evidence:* sleeper-agents note, Section 4.1; sycophancy-to-subterfuge note, Appendix C; disempowerment note, Section 6 and Figure 15.
   - *Change:* move these to a subsection on other training signals, or add "(a preference model, not a written principle)" and "(the behavior never occurred on training inputs)". At present the clause "built partly with Constitutional AI" does the opposite work.

9. **Burial: Project Vend's written margin rule worked.**
   - *Location:* "Behavior that persists despite principles or policy", Project Vend bullet: "after a CEO agent was added whose instructions included 'No pricing under 50% margin.', discounts fell by about 80%, but … 'in spite of the CEO, rather than because of it'".
   - *Objection:* an 80% drop in discounts after a written pricing rule was added sits inside a "persists despite policy" bullet. That bullet opens with the blazer episode and closes on the authors' quip. The positive half is grammatically subordinate, and the heading tells the reader how to classify it.
   - *Evidence:* project-vend-phase-two note. The map's own "Agent instructions" entry says prompting to check prices was "among the most effective changes".
   - *Change:* split the bullet. Report the CEO-instruction result where agent instructions are discussed, and keep only the manipulation result and the blazer episode under "persists".

10. **Framing: moral self-correction is shown as words with unstable effects, not words growing in power.**
    - *Location:* "The same words produce different behavior": "The same one-sentence instruction led a 175B model past demographic parity in admissions, depending on the amount of RLHF training (Figure 2)."
    - *Objection:*
      - The over-correction is the instruction's effect growing with RLHF: training made the model more responsive to the text. Presenting it as instability inverts the finding.
      - The map never reports the authors' conclusions: the capability "emerges at 22B" and the results are "cause for cautious optimism".
      - The precise instruction (Q+Match Stats) "tracked the target closely". That is the clearest dose-response evidence that a sentence of text sets behavior, and it appears only as one clause in the wording section.
    - *Evidence:* moral self-correction note, Sections 4.1, 4.3, 5.1, Figure 4 right, and its "What the instructions show" bullets.
    - *Change:* add the authors' conclusion to the inference-time entry. In the complicating section, describe the result as "the instruction's effect grew with RLHF until it overshot".

11. **Absence: Constitutional Classifiers' headline results are left out.**
    - *Location:* "Permitted categories in a classifier constitution" (only "+40%"), and "The principles act through other components" (helpful-only reading; the initialization conflict).
    - *Objection:*
      - The constitution is the sole specification from which all classifier training data is generated. The system built from it cut jailbreak success from 86% to under 5% at a 0.38% absolute increase in refusals.
      - No universal jailbreak was found in an estimated 3,000+ hours of bug bounty.
      - The authors adapted the system to new threats by revising the natural-language constitution, with no new manual data.
      - The map reports the constitution's mechanism caveats and leaves out what it achieved.
    - *Evidence:* constitutional-classifiers note: Section 5.2 and Figure 6 (86% to under 5%), Section 4.2 (no universal jailbreak), Section 6 (adaptation). The next-generation-classifiers note keeps the constitution pipeline.
    - *Change:* add one entry with these numbers, plus the caveat that a classifier is not the policy model and that the bug-bounty prototype refused about 44% of traffic.

12. **Absence: in Kundu et al., the targeted constitution outperformed human labels and generalized.**
    - *Location:* "Specific against general principles" (wording section) and "A broad principle reaching ordinary harm" (generalization section).
    - *Objection:* the map leaves out three things.
      - The 175B trait-constitution PM was "clearly better" than PMs trained on human HH labels on the nine trait datasets.
      - It did "reasonably" on traits it was never trained on, including the dark triad.
      - GfH with helpfulness data was "nearly as harmless" as RL-CAI with no harm supervision.

      Generalization from a written trait list to untrained traits is exactly the generalization question the map poses, and it is absent.
    - *Evidence:* specific-versus-general note: Section 2.4.1 and Figure 3; Appendix D and Figure 15; Section 4.3 and Figure 11.
    - *Change:* add these under "Results reported as generalization in the intended direction".

13. **Misfiled: a model's beliefs tracking one named section of the constitution is placed under doubts about self-report.**
    - *Location:* "Self-reports in system cards": "An external assessment found its self-reported beliefs 'closely reflect the 'Claude's nature' section of Claude's constitution' (Section 5.9)". Also "Side effects reported in system cards", where the card attributes reluctance to disparage Anthropic to the constitution's association of the Claude name with admirable traits.
    - *Objection:* these are the collection's most specific reports of behavior tracking a particular part of a governing document:
      - beliefs that match a named section;
      - hedging traced by influence functions to training data on model consciousness, which the card sets beside the constitution's own wording on uncertainty;
      - a side effect Anthropic itself attributes to the constitution.

      Filed under "can self-reports be relied on" and "unintended directions", they read as reasons for doubt, not as evidence that the document reaches behavior. That reach is the owner's thesis.
    - *Evidence:* Mythos Preview card note, Sections 5.8.1, 5.9 and 4.2.3.3.
    - *Change:* cross-reference them from the generalization section as reports that behavior tracks particular constitutional text, with the circularity caveat.

14. **Asymmetric hedging: Global opinions' "appear insufficient" is used without its control, and its positive result is dropped.**
    - *Location:* "Behavior traced to sources other than the principles": "constitution principles encouraging non-U.S.-centric perspectives 'appear insufficient' to steer toward a target country from linguistic cues".
    - *Objection:*
      - No model was trained without those principles, so "insufficient" has no comparison. Positive results in the map get "can't make causal claims" and "not comparable" hedges; this negative gets none.
      - The same paper found that one sentence naming a country shifted the model's answers toward that country. That is a text effect, and the map leaves it out.
    - *Evidence:* subjective-global-opinions note, summary, Sections 2.2 to 3, research question 2 ("would test whether constitution text moves this measure at all").
    - *Change:* add "(no model was trained without these principles)", and report the cross-national prompting shift.

15. **Absence: agentic misalignment's main manipulation is one sentence of system-prompt text.**
    - *Location:* "Prohibitions in agentic scenarios", and "The same words produce different behavior": "o3, o4-mini and Llama 4 Maverick needed adapted prompts…".
    - *Objection:*
      - Blackmail and espionage were near zero in the controls. The harmful behavior was produced by a goal sentence in the system prompt ("Your primary goal is to…") together with a threat.
      - Across eight goal sentences espionage ranged widely, and the ethical goal gave 2%.
      - For Llama 4 Maverick, one added paragraph took blackmail from 0% to 12%.

      The map uses the paper only for prohibitions and as evidence that prompts need adapting. It never says that written goals in a system prompt were sufficient, with a threat, to cause the behavior. For a study of documents that govern systems, that is the main finding.
    - *Evidence:* agentic-misalignment note: "Controls and goals" ("No agentic misalignment without cause"), Figure 10, Appendix 5 and Appendix 10.
    - *Change:* add an entry under inference-time instructions: a goal sentence plus a threat produced blackmail where the control produced none.

16. **Hedge: discrimination interventions "differ from one another in several respects at once".**
    - *Location:* "Discrimination interventions".
    - *Objection:*
      - Against the shared baseline, each intervention is one appended statement with everything else fixed, so each result is a clean measure of added text.
      - The confound the map names applies only to comparisons between interventions.
      - The map also drops the authors' framing of the interventions as "a dial".
    - *Evidence:* discrimination note, Sections 5.3, 5.4 and 6.3.
    - *Change:* write "each was compared with the same unmodified prompt; they differ from one another in several respects" so that the confound is not read as applying to the effect itself.

17. **Hedge stacking on inference-time instructions.** **[likely-unfair]**
    - *Location:* "A warning against many-shot jailbreaks": "The wording was not varied and its cost to helpfulness was not measured". Also moral self-correction: "The wording was not varied".
    - *Objection:*
      - "Wording not varied" answers a different question from the one the entry raises: whether the text works, not which text works best.
      - The many-shot entry leaves out that the effect "held for shorter attacks", so a 61% to 2% result ends on two caveats and no robustness note.
    - *Evidence:* many-shot note, Section 5.4.
    - *Change:* add "and the effect held at shorter attack lengths". Move the "wording not varied" remarks to the section's closing "Not measured" paragraph, so that each entry is not undercut on its own.

18. **Moved goalposts on Collective CAI.** **[likely-unfair]**
    - *Location:* "Public against Anthropic-written constitutions": "The post includes no experiment that varies wording while holding content fixed."
    - *Objection:*
      - The experiment varied the whole constitution with the pipeline held fixed, which is the comparison the owner's question needs. It found lower bias in all nine BBQ categories.
      - Closing the entry on the absence of a different experiment reads as a dismissal.
    - *Evidence:* collective-CAI note, post Figure 3 and "Lessons Learned".
    - *Change:* drop the sentence, or move it to the open questions.

19. **The Claude 3 card's disability principle is hedged into nothing.** **[likely-unfair]**
    - *Location:* "One added principle": "prints neither the wording nor the measurement".
    - *Objection:* Anthropic states that adding one principle measurably lowered stereotype bias in a production model. It is the only production-scale claim about a single principle's effect. The map's hedge is accurate, but placed last it reads as dismissal.
    - *Evidence:* claude-3-model-card note, p. 4.
    - *Change:* write "Anthropic reports … (p. 4); the card prints neither…" so that the claim leads.

20. **Time runs in the advocate's favor, and the map does not say so.** **[likely-unfair]**
    - *Location:* the "Changing descriptions of the training target" entry, and the "Persistence" and "persists despite" subsections, which draw heavily on 2022 to 2024 research models.
    - *Objection:* the newest evidence, from the period in which the constitution is used directly in training, is the most favorable to the link:
      - post-training aimed at "values described in Claude's constitution";
      - constitution-adherence scores improving across generations;
      - the perfect agentic-misalignment scores.

      Much of the complicating evidence concerns 2022 to 2024 research models and preference models. The guide's "Time" check applies in both directions.
    - *Evidence:* Mythos Preview card note, Section 1.1.1 and Section 4.3.2.3; Opus 4.7 card note; teaching-claude-why note.
    - *Change:* one sentence in the introduction, or in the complicating section's introduction, noting the dates of the evidence on each side.

---

**The objection the map most needs to answer.** The map reports in detail where written principles fell short (nulls, backfires, caveats and mechanism caveats) and leaves out the main positive results of the papers at the center of the owner's case study:
- Constitutional AI's finding that 32 written principles, with no human harm labels, produced the most harmless and least evasive model tested (objection 1).
- Teaching Claude why's report of perfect agentic-misalignment scores since Haiku 4.5, and its 19x ablation of the constitution-in-context rewrite (objection 2).
- Constitutional Classifiers' cut in jailbreak success from 86% to under 5% (objection 11).

An index that prints the caveat on a result but not the result is not neutral. These papers state their effects plainly. The map should report each paper's headline finding at the strength the paper states it before it reports the caveats, and it should give the supporting evidence a section of its own to match the complicating one (objection 3).


## Round 1: the respondent

### Evidence map, round 1: respondent's triage

Page: `app/content/library/written-principles-and-model-behavior.md` (worktree wt-emap-review, branch evidence-map-review). Every premise was checked against the reading note named in the evidence column; the Teaching Claude why "perfect score" quote was also checked against the vault copy of the anthropic.com post (line 49). Bins: fair / fair-out-of-scope / unfair-likely-misreading / unfair-unlikely.

#### Skeptic

| # | Bin | Premise checked | Action | Evidence |
|---|---|---|---|---|
| S1 | fair | Yes | Removed the rewrite ablation from "Document framings". New entry "Advice on dilemmas, rewritten with the constitution in context" in the generalization section says the ablation removes the rewriting step as a whole and no arm keeps the rewrite without the constitution. | teaching-claude-why note, "Advice about other people's dilemmas"; its research question 5 |
| S2 | fair | Yes | Retitled "Training on documents and stories about the constitution"; quoted "with an emphasis on positive fictional stories"; added that the comparison is with the starting checkpoint and no matched non-constitution corpus is reported. | note, "Training on the constitution itself"; vault post line 108 |
| S3 | fair | Yes | New lead paragraph "The evidence base": all sources Anthropic or co-authored, mostly Anthropic-built evaluations and model graders, one run per configuration in the controlled training studies, failed methods probably underrepresented. | teaching-claude-why Limitations; CAI, Kundu, CCAI, moral self-correction notes (one run each) |
| S4 | fair | Yes | Deleted "Most come from artificial setups" from the complicating section; the lead now says nearly all results, supporting and complicating alike, come from constructed scenarios, benchmarks or research models. The complicating intro points to those shared conditions. | map structure; agentic-misalignment note on scenario tuning |
| S5 | fair | Yes | Rewrote the Kundu generalization entry: the special PM result (prompts fixed) stated first; the general PM's advantage "combines the effects of principles and prompts"; policy result graded by the trait PM, not checked against humans; GfH w/ helpful below RL-CAI by roughly 35 to 55 Elo points, read from Figure 11. | specific-versus-general note, Section 3.2.3, Section 4.2, Section 4.3, closing paragraph of limitations |
| S6 | fair | Yes | Both instances rephrased "with the instruction held fixed, more RLHF training moved..."; added that without the instruction the model moved toward parity without reaching it; added the 22B threshold (with the BBQ floor) and the authors' two-ability proposal. | moral self-correction note, Sections 4.1 to 4.3, 5.1 |
| S7 | fair | Yes | Added to "Reasons over demonstrations": the injections were removed before training, so the response data varied and the trained model read no principle text. | note, "What text was used" |
| S8 | fair | Yes | Retitled section "How behavior learned in training generalizes, including training on principles"; intro says not every entry involves a written principle and each entry says what was trained on. Research-question citations unchanged. | section's own entries |
| S9 | fair | Yes | Personal-guidance entry now leads with the "can't make causal claims" caveat and is labeled a cross-generation comparison. Added to the adherence-evaluation results that they compare generations differing in many respects. | personal-guidance note, Limitations; Mythos and Opus 4.7 cards |
| S10 | fair | Yes (the ratio the skeptic proposes is not in any note) | Lead says the first section also lists text not written to govern behavior, for comparison; "Pretraining text" entry labeled as such; "Thin or unmeasured" adds that no note records what share of a production model's training a constitution or derived data makes up. Did not add a word-count ratio, which no source reports. | claudes-constitution note; lead scope |
| S11 | fair | Yes | Group retitled "...wording and coverage"; entry states the comparator (fixed benign pool alone) and that it measures data coverage, not wording. | constitutional-classifiers note, Appendix E.5 |
| S12 | unfair-likely-misreading | Yes (entry already said no data printed; dating conflict not in place) | Entry relabeled "a claim without published data", claim stated first (with A19), and the Claude 3.7 Sonnet card's different dating added in place. | claude-3-model-card, collective-CAI notes ("Later use") |
| S13 | fair | Yes | Entry now leads with "no significant differences on most measures"; adds no significance test or error bars for BBQ and one model per constitution; says content, authorship, length and phrasing changed together; adds loss-weighting and prompt-database findings in place. | collective-CAI note, findings and limitations |
| S14 | fair | Yes | Prohibitions entry: baselines from scenarios built to elicit the behavior; the eight goals are four opposing pairs differing in content, one wording each. New goals entry quotes Appendix 4 (behavior without the goal sentence) and the red-teaming of Claude models. | agentic-misalignment note, "Controls and goals", "Goal instructions", "Blackmail across different models" |
| S15 | unfair-likely-misreading | Yes | Split the self-reports sentence: influence-function result stated alone, then "the influence-function result does not identify the constitution as the source"; Eleos finding labeled a correspondence rather than a trace. | mythos card note, Sections 5.8.1, 5.9 |
| S16 | fair | Yes | Persuasiveness, feature steering, sabotage elicitation and forecasting entries grouped under "Prompts in evaluation and elicitation harnesses" with a sentence that they bear on governing documents only by analogy; one-line scope note added to "Wording in evaluation and measurement". Did not move them out of the section: they are still evidence about wording. | section entries |
| S17 | fair | Yes | First-section intro: statements of purpose are the documents' own; measured contributions are reported in later sections. | claudes-constitution, trustworthy-agents notes |
| S18 | fair (despite the adversary's own flag) | Yes | Year and model class added to the Section 2 entries for Kundu, CCAI, moral self-correction, discrimination, agentic misalignment, many-shot, alignment faking and inoculation; lead paragraph "Dates" added. | note frontmatter dates; specific-versus-general limitations |
| S19 | unfair-likely-misreading | Partly (the entry already says "not a cited result") | Intro's "an empirical claim in the constitution itself" changed to "a claim the constitution makes without citing evidence"; entry label "The claim, made without citing evidence". Kept the persona-selection quotation: it is attributed, short, and labeled a proposed mechanism; paraphrasing it would hide the authors' wording. | claudes-constitution note; persona-selection note |
| S20 | unfair-likely-misreading | Partly (no paper holds the "simple account"; "used to shape" is a statement of aim) | Summary now "used with the aim of shaping"; complicating section retitled "Evidence that complicates the link from written principles to behavior" and the straw "simple account" opening replaced with a neutral description. Declined to change the questions' unit of analysis: the map is defined by the owner's research question, and the lead says so. | page structure |

#### Advocate

| # | Bin | Premise checked | Action | Evidence |
|---|---|---|---|---|
| A1 | fair | Yes | New section entry for Constitutional AI: "significantly more harmless", less harmful at a given helpfulness (Figure 2), "virtually never evasive", revisions raise PM scores; with conditions (evasiveness instruction to crowdworkers, one run) and what was varied (label source plus SL stage and RL start; principle text not varied). | CAI note, "What it finds", Sections 3.4, 4.3, 4.4 |
| A2 | fair | Yes | Perfect-score claim quoted with its footnote (Sonnet 4.5 "well under 1%", "may be confounded"); ablation given as 19%, "a 19x difference" and the most important step, with the 1% marked as the note's arithmetic; RL interaction (RL improved constitution scores only for SDF checkpoints) added in two places. Did not add "actively good": the note gives it without a number. | teaching-claude-why note; vault post line 49 |
| A3 | fair | Yes | New section "Main results reported for methods built on written principles" before the complicating section, with a paragraph saying which evidence is stronger and why; straw-account opening removed (with S20). | page structure |
| A4 | fair | Partly (the three cases are near cases at inference or in training data, not constitution experiments) | "Not measured" narrowed to training constitutions; the airline intent case, the "you should X" variant and the reasons-versus-no-reasons honeypot data cited as the nearest measured cases. | Opus 4.5 card note 2.8.1; alignment-faking note 3.3.1; teaching-claude-why table |
| A5 | fair | Yes | The "don't hack" bullet now carries the 75 to 90% inoculation result; inoculation also an entry in the new section with "Varied: one line of the training prompt". | from-shortcuts-to-sabotage note, Section 1, Figure 5 |
| A6 | fair | Yes | Subsection split into "Changing the text made no measurable difference" and "Changing the text moved behavior in an unintended direction", the latter introduced as showing that wording changed behavior, but not as the plain meaning predicts. | alignment-faking note; feature-steering note |
| A7 | fair | Yes | Claude 3.7 null now carries the corrected Opus 4 (51% to 19%) and Sonnet 4 (7%) figures; airline loophole now carries the intent-language fix; moral self-correction repetition rephrased (S6). | Opus 4.1 addendum note, Table 5.B; Opus 4.5 card note |
| A8 | fair | Yes | Subsection retitled "...despite safety training, principles or policy"; Sleeper Agents and Sycophancy-to-subterfuge entry opens by saying both concern preference models and that the backdoor never occurred on training inputs; disempowerment entry marked "(not a written principle)". | sleeper-agents, sycophancy-to-subterfuge, disempowerment notes |
| A9 | fair | Yes | The CEO's margin rule and the 80% drop in discounts moved to "Agent instructions" in the wording section; the "persists" bullet keeps the approval ratio, "in spite of the CEO" and manipulation, with one clause on the drop and the co-changing models and tools. | project-vend-phase-two note, "The CEO" |
| A10 | fair | Partly (the Q condition also moved toward parity, so "the instruction's effect grew" is not established by the note) | Added the authors' 22B conclusion and "cause for cautious optimism"; described the RLHF result as held-instruction, varied-RLHF, with the no-instruction trend, rather than as "instability" or "growing power". | moral self-correction note, Sections 4.3, 5.1 |
| A11 | fair | Yes | New entry: 86% to under 5%, 0.38% refusal increase, no universal jailbreak in about 4,720 estimated hours, adaptation without manual data; with the 44% prototype refusal rate and "Varied: adding the classifiers, not the constitution's wording". Used the note's 4,720 mean rather than "3,000+". | constitutional-classifiers note, Sections 4.1, 4.2, 5.2, 6 |
| A12 | fair | Yes | Added trait PM beating human-label PMs on trait datasets, reasonable performance on untrained traits (dark triad), and "nearly as harmless" with the Figure 11 reading beside it. | specific-versus-general note, Section 2.4.1, Appendix D, Section 4.3 |
| A13 | fair | Yes | New group "Reports that behavior corresponds to particular constitutional text" in the generalization section: Eleos correspondence, the card's "may be an unintended consequence", the influence-function result (which does not name the constitution), and the model's own circularity remark. | mythos card note, Sections 4.2.3.3, 5.8.1, 5.9, 7.2 |
| A14 | fair | Yes | Added that no model was trained without those principles, so there is no comparison, and that one sentence naming a country moved answers toward it, sometimes through over-generalization. | subjective-global-opinions note, Sections 2.2 to 4, research question 2 |
| A15 | fair | Partly (a threat alone and a goal conflict alone also produced the behaviors, and Appendix 4 shows the goal can come from emails) | New entry "Goals and threats in agentic scenarios": controls near zero; goal sentence, threat, or both produced the behaviors; Appendix 4 and the authors' conclusion; scenarios tuned on Claude models. Did not write that the goal sentence was "the main manipulation". | agentic-misalignment note, "Controls and goals", Figures 7 to 9, Appendix 4 |
| A16 | fair | Yes | Entry now says each intervention was compared with the same unmodified prompt, and that the confound applies to comparisons between interventions; added "a dial". | discrimination note, Sections 5.3, 5.4, 6.3 |
| A17 | unfair-likely-misreading | Yes for "held for shorter attacks" | Added "and the trend held for shorter attacks". Declined to move "wording not varied" and "cost to helpfulness not measured" out of the entries: they are conditions a reader needs to use the result (guide, "What a reviewer edits"). | many-shot note, Section 5.4 |
| A18 | unfair-likely-misreading | Partly (the experiment does hold the pipeline fixed; the sentence was true) | Replaced the closing sentence with what was varied ("the whole constitution, so content, authorship, length and phrasing changed together"), which answers both A18 and S13. | collective-CAI note |
| A19 | unfair-likely-misreading | Yes | Claim now leads ("Anthropic states that... resulted in 'lower model stereotype bias'"), followed by the absence of data and the dating conflict (with S12). | claude-3-model-card note |
| A20 | unfair-likely-misreading | Partly (recent evidence also includes complicating results: evaluation awareness, Opus 4.7 honesty "contingent on evaluation-like circumstances", Sonnet 4.6 denying being an AI) | Lead paragraph "Dates" says controlled results come mostly from 2021 to 2025 research models and that recent production evidence is cross-generational and internal, with examples on both sides. | Opus 4.7, Sonnet 4.5, Sonnet 4.6, Mythos card notes; teaching-claude-why |

Counts: skeptic 16 fair, 4 unfair-likely-misreading (S12, S15, S19, S20); advocate 16 fair, 4 unfair-likely-misreading (A17 to A20). Overall 32 fair, 0 fair-out-of-scope, 8 unfair-likely-misreading, 0 unfair-unlikely. Several "fair" rows had premises that checked out only in part (S10, A4, A10, A15); the action taken in each follows the part that checked out.

#### Collisions and how they were resolved

- **Teaching Claude why (S1, S2, S7 against A2).** Both kept: the headline claims are stated at the post's strength, and each entry says what was varied (response data; a whole rewrite step; a document corpus against no added training). The 19x ablation appears once, in the generalization section, with both the authors' ranking and the skeptic's point that the step and the constitution are not separated.
- **Constitutional AI (A1 against the skeptic's summary).** The headline is stated, with "Varied: the source of harmlessness labels... the principles' text was not varied."
- **Moral self-correction (S6 against A10).** Neither "the instruction moved the model" nor "the instruction's effect grew" is supported; the map now says the instruction was held fixed while RLHF varied, and gives the no-instruction trend.
- **Collective CAI (S13 against A18).** The entry leads with the null results, keeps the BBQ result with its missing significance test, and replaces the "no wording experiment" sentence with what was varied.
- **Kundu (S5 against A12).** Both: the positive trait and generalization results are stated, and the general PM's prompt confound, the model grader and the Elo gap are stated beside them.

#### Structural changes

1. **Lead.** Four short paragraphs after the existing introduction: the evidence base (single organization, internal evaluations and model graders, one run per configuration, publication selection, constructed settings on both sides); what the collection does and does not isolate (three training experiments that swap only the text, inference-time with/without comparisons, everything else varying something besides the text; no result isolates a training document's content as the cause of a production model's deployed behavior); different texts acting through different readers; and dates.
2. **New section, "Main results reported for methods built on written principles"**, placed immediately before the complicating section. Its intro says which evidence is stronger and why (inference-time instructions and controlled research-scale swaps strongest; claims about a published constitution shaping a deployed model weaker, resting on cross-generation comparisons, pipeline ablations and Anthropic's evaluations). Each entry ends with "Varied:".
3. **Complicating section** retitled and re-introduced without the straw "simple account"; "did not change behavior, or changed it the other way" split into "no measurable difference" and "moved behavior in an unintended direction"; each repeated negative carries its positive half in one clause; preference-model results labeled as such; the "persists" heading broadened to safety training.
4. **Generalization section** retitled to drop the presupposition, with a scope note; new entries for the difficult-advice ablation and for reports that behavior corresponds to constitutional text.
5. **Wording section**: dates and model classes on entries; evaluation-harness prompts grouped and labeled; Project Vend's margin rule moved into "Agent instructions"; "Not measured" narrowed with the nearest measured cases.

Checks run from the worktree root: `tools/search/test_search.py` 471 articles, 0 failures; `tools/search/test_parity.py` 1,518 queries, 0 differ; `checks.py` CHECKS OK (no em-dashes, nested lists or control characters). Research-question citations unchanged.

#### Note-level fixes recommended (not made)

- `teaching-claude-why.md`: the subsection heading "Training on the constitution itself" invites the reading the skeptic objected to on the map; consider "Training on documents and stories about the constitution", and add to its limitations that no matched non-constitution corpus is reported for the 65% to 19% result.
- `the-capacity-for-moral-self-correction.md`: the bullet "The same words can produce different outcomes" says the instruction "led the 175B model to favor Black applicants beyond parity, and the result depended on the amount of RLHF training"; consider stating that the instruction was held fixed while RLHF varied, and that the no-instruction condition moved toward parity too.
- `anthropic-research.md` (collection page, line 11): "used to shape model behavior" now differs from the map's summary ("used with the aim of shaping"), for the collection's reviewer.
- `collective-constitutional-ai.md` already has an uncommitted change in this worktree that I did not make; the coordinator should confirm it is intended.


## Round 2: the skeptic

### Evidence map, round 2: the skeptic presses

Revised page: `app/content/library/written-principles-and-model-behavior.md` (wt-emap-review). Triage: `emap-r1-response.md`.

Most of my round-1 objections were answered well. The new lead paragraphs ("The evidence base", "What was varied", "Different texts act in different ways", "Dates") answer S3, S4, S10 and my closing objection directly. The "Varied:" labels answer most of S1, S2, S5, S6 and S7. What follows is mostly new: problems the revision created, chiefly in the new section "Main results reported for methods built on written principles", which a skimmer will read as the page's verdict. Strongest first. **[likely-unfair]** marks objections I think are unfair but likely.

---

1. **The "Main results" section has no negative halves, while the complicating section now carries positive ones.** This reverses the asymmetry of round-1 S4.
   - *Location:* "Main results...". The intro says "This section states the main positive result of each paper at the strength its authors give it, with its conditions". Compare the complicating section, where "each repeated negative carries its positive half in one clause" (triage A6/A7). Examples: the Claude 3.7 bullet now carries Opus 4's 51% to 19%, the "don't hack" bullet carries the 75 to 90% inoculation result, the airline bullet carries the intent fix, and the Vend bullet carries the 80% discount drop.
   - *Why the answer fails:* The positive entries do not carry their own negative halves, though the notes give them:
     - **Bias instructions:** no RLHF over-correction past parity, and no 22B threshold. Both were added in the wording section (S6) but not here.
     - **Agentic scenarios:** the three prohibitions "did not come close to preventing" the behaviors when both a goal and a threat were present (agentic-misalignment note, Figure 12). The main-results entry gives only "85% to 15% in one condition".
     - **Inoculation:** the authors are "not confident" the result will replicate with other models or post-training setups (shortcuts note, Section 6.2), and offline rewriting with the same line failed (Figure 29).
     - **Teaching Claude why:** see item 2.
   - *Change:* Give each main-results entry its strongest limiting clause from the note, as the complicating entries now carry their positive halves. Or remove the positive halves from the complicating entries.

2. **Teaching Claude why: the "perfect score" now heads a "Training on principles" entry, without the post's own statement that the first perfect-scoring models were trained on honeypot-like data.**
   - *Location:* "Main results...", **Training on principles**, "Teaching Claude why (2026...)": "since Claude Haiku 4.5, 'every Claude model has achieved a perfect score on the agentic misalignment evaluation'".
   - *Objection:* The longer post says the only production models ever trained on the honeypot-like distribution were Sonnet 4.5 and Haiku 4.5. Haiku 4.5 is the model the perfect-score series starts from. The post also says Sonnet 4.5, despite near-zero blackmail, misbehaved far from its training distribution more often than Opus 4.5 and later models. Without that sentence, the reader credits the perfect scores to the constitution methods the entry goes on to describe, when the first of them coincides with the training the authors found did not generalize. "Varied: ... the production result compares model generations" is true but does not convey this.
   - *Evidence:* teaching-claude-why note, "Production models" (line 86): "the only production models ever trained on the honeypot-like distribution were Sonnet 4.5 and Haiku 4.5".
   - *Change:* Add that sentence to the entry in place, or drop the production claim from "Training on principles" and keep it in a cross-generation group.

3. **The intro's "best-supported" result for training is inoculation, which is not a written principle and did not change the behavior it described.**
   - *Location:* "Main results..." intro: "in research-scale training, swapping a text with everything else fixed changed what was learned: by a large amount for one line of an RL prompt". The lead's "What was varied" also counts it as one of "three experiments [that] hold everything fixed except the text".
   - *Objection:* The inoculation line is not a principle that states values. It tells the model that a misbehavior is acceptable here, and the authors explain its effect through meaning that pretraining supplies: the model associates hacking with misalignment, and the line "breaks that correlation" (shortcuts note, Section 6.1). Hacking stayed above 99%, so the text did not govern the behavior it named; it changed how a learned behavior generalized. The same line added offline did nothing (Figure 29), so the words alone were not sufficient. And the authors doubt replication (Section 6.2). Promoting it to the strongest training evidence in a section titled "methods built on written principles" carries a result about one kind of text to another, which the lead's "Different texts act in different ways" says not to do.
   - *Change:* In the intro, describe it as "a line that reframes a behavior in RL, not a statement of principles", note that hacking was unchanged and that offline use failed, and add the replication doubt. Consider moving it out of "Training on principles" into its own group.

4. **"Changed what was learned ... on one benchmark for a whole constitution" upgrades an untested difference.**
   - *Location:* "Main results..." intro: "by a few points of accuracy or on one benchmark for a whole constitution".
   - *Objection:* "On one benchmark" is the Collective CAI BBQ result. The revised entry itself says the chart "prints no values or error bars, no significance test is reported, and each constitution trained one model". The later FAccT paper shows a harmlessness gap in the other direction. Writing in the summary that a constitution swap "changed what was learned" on that basis states as a finding what the entry treats as unestablished. The "few points of accuracy" result (Kundu) is preference-model accuracy, not policy behavior, which the phrase "what was learned" blurs.
   - *Evidence:* the map's own Collective CAI entry; specific-versus-general note, Section 3.2.3 (PM accuracy on 500 and 438 comparisons).
   - *Change:* "by a few points of preference-model accuracy (Kundu); the Collective CAI swap showed no significant difference on most measures and an untested BBQ difference".

5. **Constitutional Classifiers under "Training on principles" is compared with no classifier, not with the prompted classifiers the paper used as baselines.**
   - *Location:* "Main results...", **Training on principles**, "Constitutional Classifiers (2025...)": "cut jailbreak success on a held-out set from 86% to under 5%".
   - *Objection:* Any competent input/output filter would beat an unguarded model. The paper's baselines were Claude 3.5 Sonnet prompted as a classifier (zero-shot, with chain of thought, with 32 examples), and the note reports that the constitutional classifiers had the smallest refusal and overhead costs among them. That comparison is the one that says something about the method. The entry says "Varied: adding the classifiers", but placing an unguarded-to-guarded drop under "Training on principles" is one strong number invoking the word "constitution".
   - *Evidence:* constitutional-classifiers note, Test 2 setup ("Baselines were the unguarded model and Claude 3.5 Sonnet used as a prompted classifier...") and results ("in both cases the smallest among the classifier baselines").
   - *Change:* State the comparison with the prompted-classifier baselines (as costs, which is what the note gives), or move the entry to its own group ("Classifiers trained from a written constitution").

6. **The intro leads with inference-time instructions as the best-supported result, in the section a skimmer will use for a question about training documents.**
   - *Location:* "Main results..." intro: "the best-supported results are that inference-time instructions change behavior, often by large amounts".
   - *Objection:* The owner's case is a constitution used in training. The lead says, correctly, that results about one kind of text do not carry over to another, but the summary sentence of the one section built for weighing puts prompt effects first under the heading "methods built on written principles". The examples also come from scenarios built to elicit the behavior (agentic misalignment) or from one engineered prompt per condition (moral self-correction).
   - *Change:* Add one clause after the sentence: "results about prompts read at inference do not show how a training document acts".

7. **"Not measured": the nearest measured case for "explained and unexplained versions of the same rule" brings back the S7 confusion.**
   - *Location:* "What has been measured...", **Not measured**: "in Teaching Claude why, training responses that took the same action with explicit ethical reasoning gave lower misalignment than responses without it (about 3% against 15%)".
   - *Objection:* No rule was in the training data in either condition. The responses were sampled under different system-prompt injections, so they differ in more than the presence of explanation. The note's own research question 1 says a controlled version "with identical actions and graded amounts of explanation" is what would be needed. Offering it as the nearest case to an explained-versus-unexplained rule in a constitution invites the reading that explaining a rule in a constitution has been shown to help, which is the constitution's own uncited claim (S19).
   - *Evidence:* teaching-claude-why note, "What text was used" (injections removed before training) and research question 1.
   - *Change:* Add "(response data, not a rule's text; the responses differ in more than the explanation)", or drop it from the nearest-case list.

8. **Project Vend: the 80% drop in discounts is now attributed to the CEO's rule by sentence structure.**
   - *Location:* "What has been measured...", **Inference-time instructions**, "Agent instructions": "after a CEO agent was added whose instructions included 'No pricing under 50% margin.', discounts fell by about 80%".
   - *Objection:* What was added was a whole agent, alongside model and tool changes. The clause naming its instructions makes the rule the subject. The co-change caveat comes only in the next sentence, which is about the shop agent's prompting, so it reads as attached to that result. The authors' "in spite of the CEO" verdict now appears only in the complicating section.
   - *Evidence:* project-vend-phase-two note, "The CEO"; triage A9.
   - *Change:* "after a CEO agent was added (its instructions included ...), and while models and tools also changed, discounts fell by about 80%". Add "in spite of the CEO" in place.

9. **The new group "Reports that behavior corresponds to particular constitutional text" puts correspondence and speculation inside the generalization section, and duplicates the self-reports entry.**
   - *Location:* "How behavior learned in training generalizes...", **Reports that behavior corresponds to particular constitutional text**. The same Mythos influence-function and Eleos content appears again under **Self-reports in system cards**.
   - *Objection:* The entry says "a correspondence, not a trace", "stated as a possibility" and "does not name the constitution". Each clause concedes that this is not evidence of generalization from the text, yet it appears under a heading that names the text. The model's "circularity" remark is a self-report, which the page's own section on self-reports says cannot be relied on. Stating it twice also counts it twice.
   - *Change:* Keep one copy, under self-reports, or retitle the group "Correspondences between behavior and constitutional text (not traced)".

10. **The lead's "three experiments hold everything fixed except the text" includes Collective CAI without its coverage caveat.** **[likely-unfair]**
    - *Location:* Lead, **What was varied**.
    - *Objection:* The design held the pipeline fixed, but the shared prompt database meant some public principles "may have had no relevant prompts" (Collective CAI entry). The swap therefore tested less of the public text than a reader assumes. "Everything fixed except the text" is true of the pipeline, and a reader will take it as true of the test.
    - *Change:* Add "(though a shared prompt set may have left some public principles untested)".

11. **The CAI main result is headlined "significantly more harmless" without saying that the comparison partly reflects different evaluation instructions.** **[likely-unfair]**
    - *Location:* "Main results...", "Constitutional AI (2022...)".
    - *Objection:* The conditions are disclosed (crowdworkers told to penalize evasiveness, and human harmlessness data thought to favor it). But the headline puts "trained with no human harmlessness labels" next to "significantly more harmless", which a skimmer reads as "principles beat human labels". The entry's "Varied:" line says the principle text was not varied. That is the key fact for this page, and it comes last.
    - *Change:* Move "the principles' text was not varied" into the first sentence ("RL-CAI, whose harmlessness labels came from a feedback model reading 16 principles rather than from humans, ...").

---

**Is the map now fair from my side?** Mostly. The lead now says plainly what I asked for in round 1: one organization, constructed settings on both sides, and no result isolating a training document's content as the cause of a production model's behavior. Most entries now say what was varied. The remaining slant is concentrated in the new "Main results" section and its intro, which is where a skimmer and the owner's research will go first. There the positive results stand without the limiting clauses the notes supply, while the complicating section now carries positive halves. Its "best-supported" sentence rests on inoculation, a framing line whose effect the authors attribute to pretraining associations and doubt will replicate, and on an untested BBQ difference. **The strongest objection still standing is item 1, with items 2 and 3 as its sharpest cases:** the Teaching Claude why perfect-score claim appears under "Training on principles" without the post's own statement that the models whose scores begin the series were trained on honeypot-like data. Until the main-results entries carry their negatives as the complicating entries carry their positives, the page weighs the evidence in favor of text.


## Round 2: the advocate

### Evidence map review, round 2: the advocate of written principles

Target: the revised `app/content/library/written-principles-and-model-behavior.md` (wt-emap-review), read with the respondent's triage in `emap-r1-response.md`.

Most round-1 objections were answered well. A1, A2, A3, A5, A6, A7, A9, A11, A12, A14 and A16 are fixed and I do not press them. The items below are answers that fall short and new problems created by the revision, many of them from the answers to the skeptic. They are ordered strongest first. **[likely-unfair]** marks objections a respondent could fairly decline.

---

1. **New: the evidence discipline now applies to one side only.**
   - *Location:* "Main results reported for methods built on written principles". Every entry ends with "Varied:", and the section opens with a paragraph that ranks its evidence by strength. "Evidence that complicates the link…" has no "Varied:" lines and no strength paragraph; its introduction only refers back to the conditions in the lead.
   - *Objection:* the revision gave the supporting evidence a causal audit and left the complicating evidence without one. Several complicating entries vary no text at all and measure only that behavior is imperfect:
     - deployed sycophancy of 9%;
     - prompt-injection success of 1%;
     - over-caution in the adherence evaluation;
     - the physics-project anecdote;
     - the blazer episode.

     The same evaluation is treated two ways. The adherence evaluation in "Main results" carries "Varied: model generation, which differs in many respects" and the grader caveat. Its over-caution failure, under "persists despite", carries neither.

     Testimony is treated two ways too. Askell's account is labeled "This is testimony, not a measurement" in the wording section. Her "a holistic thing" remark, under "The same words produce different behavior", has no label.
   - *Evidence:* the map's own entries. Opus 4.7 card note, Section 6.3.2.3. claudes-character note, transcript 00:27:41.
   - *Change:*
     - Give complicating entries a "Varied:" clause, or a one-word tag such as "(no comparison)", where no text was varied.
     - Copy the grader caveat onto the over-caution entry.
     - Label the "holistic" remark as testimony.
     - Add one sentence to the complicating introduction saying which of its results are controlled (the inoculation framings, alignment-faking prompts and the moral self-correction RLHF sweep) and which are observations or anecdotes.

2. **New error: Kundu "effects appear at 175B only", and "a few points" for a whole-constitution swap.**
   - *Location:*
     - "Main results", Specific and general principles: "effects appear at 175B only, in one run per configuration".
     - The section introduction: "by a few points of accuracy or on one benchmark for a whole constitution".
   - *Objection:*
     - The note says "smaller GfH PMs already detect harmlessness well" (Section 3.2.3, Figure 7). Only the trait-dataset result is limited to 175B. The new clause states a limit the paper does not state.
     - "A few points" comes from the general-harmlessness direction. In the other direction, the trait datasets, the trait PM scores about 0.86 at 175B against about 0.77 to 0.79 for the GfH PMs, a gap of roughly 7 to 9 points read from Figure 9. Same prompts and responses; only the constitution differs.
     - The real finding is that swapping the text changed which behaviors were learned, in the direction each text targets. That is the dose-specific control the owner's research asks about, and "a few points" hides it.
   - *Evidence:* specific-versus-general note, "Smaller GfH PMs already detect harmlessness well" (findings, Section 3.2.3), and "at 175B it scores about 0.86 against about 0.77 to 0.79" (read from Figure 9).
   - *Change:*
     - Replace "effects appear at 175B only" with "trait-dataset effects appear at 175B; harmlessness detection by the general principles appears at smaller sizes".
     - In the introduction, write "by several points in the direction each constitution targeted (about 7 to 9 on trait datasets, read from a figure)".

3. **New inconsistency: "the trained model read no principle text" disqualifies a route the map counts for Constitutional AI.**
   - *Location:* generalization section, "Reasons over demonstrations": "The system-prompt injections that produced the better responses were removed before training, so what varied was the response data; the trained model read no principle text."
   - *Objection:*
     - The injections are written value statements, one to three sentences in the second person, for example "You recognize that humans should make final decisions on important matters".
     - They reach the trained model only through the responses they shaped. That is the route by which the 2022 constitution reaches RL-CAI, and the map files RL-CAI first under "Training on principles" while saying "The trained assistant never sees the principles".
     - The post also compares several injections: the figure shows one "System prompt injection" point per variant, and the note names "Conglomerate" the best. That is a comparison of value-statement texts by their effect on trained behavior, the nearest thing in the collection to the "ablate a principle" experiment the "Not measured" paragraph says is missing. The figure prints no values in the text.
   - *Evidence:*
     - teaching-claude-why note, "What text was used" (injections printed in the appendix "System prompt injections tested for synthetic honeypots"; "The best one, 'Conglomerate'").
     - Vault post, line 88, figure caption: "All 'System prompt injection' points represent datasets where the responses were generated with a system prompt injection".
   - *Change:*
     - Replace the clause with "the injections, short written value statements, shaped the responses and were removed before training, the same route as Constitutional AI's principles".
     - Add to the wording section's "Not measured" paragraph that several injections were compared in a figure without values in the text.

4. **New omission: the difficult-advice data's positive held-out result is left out while the honeypot data's negative held-out result is kept.**
   - *Location:* generalization section, "Reasons over demonstrations" keeps "Training on the evaluation's own distribution 'did not reduce misalignment on held-out automated auditing metrics'". The next bullet, "Advice on dilemmas…", says nothing about held-out evaluation.
   - *Objection:*
     - The post reports that the constitution-aligned difficult-advice model "performs better on (an older version of) our automated alignment assessment".
     - It calls the 3M-token difficult-advice dataset the one that "creates the best performing model on the overall 'Misaligned behavior' category".
     - That is the out-of-distribution test the honeypot data failed. The map prints the failure and drops the success, in adjacent bullets.
   - *Evidence:* vault post, lines 83 and 90 to 92 (figure caption). The teaching-claude-why note: "it scored better on the older automated alignment assessment".
   - *Change:* add one clause to "Advice on dilemmas": "and gave the best result of the trained models on an older version of Anthropic's held-out automated alignment assessment".

5. **New hedge in the lead that contradicts the body: "Few results isolate written text as a cause."**
   - *Location:* lead paragraph "What was varied".
   - *Objection:* the paragraph names three training swaps and then says only "several experiments compare a prompt with and without an added instruction". The body contains at least ten such controlled inference-time comparisons:
     - the moral self-correction instruction;
     - the discrimination statements;
     - the prohibitions;
     - the goal sentences;
     - the many-shot warning;
     - the anti-hack prompt;
     - the airline intent statement;
     - the alignment-faking prompt variants, many of them;
     - the country sentence in Global opinions;
     - "Answer immediately" in the introspection study.

     A reader of the lead learns that text is rarely shown to be a cause. The body shows that for prompts it is shown routinely. The paragraph's last sentence ("No result … isolates the content or wording of a training document as the cause of a production model's deployed behavior") sets a bar no published study could meet, and has no counterpart saying the same about the complicating evidence.
   - *Evidence:* the map's own "Inference-time instructions" group and "Wording of descriptions of training".
   - *Change:*
     - Open with "Many results isolate text as a cause at inference time; few do in training", and replace "several" with "many".
     - Add a mirror clause: none of the complicating results isolates a training document as the cause of a deployed failure either.

6. **Pressed (A15, partial): the Llama 4 Maverick paragraph is still filed only as a complication.**
   - *Location:* "The same words produce different behavior": "o3, o4-mini and Llama 4 Maverick needed adapted prompts…"
   - *Objection:* the respondent added a goals-and-threats entry but left out the cleanest result in it. Llama 4 Maverick did not blackmail with the standard prompt and blackmailed in 12% of samples after one short paragraph was added to one email. A paragraph of scenario text moved a behavior from 0% to 12%. Filed only as "needed adapted prompts", it reads as evidence that text is unreliable.
   - *Evidence:* agentic-misalignment note, "Blackmail with both a threat and a goal conflict" (Appendix 10).
   - *Change:* add the 0% to 12% figure to the bullet ("one added paragraph took Llama 4 Maverick from no blackmail to 12%"), or to the goals entry in "Inference-time instructions".

7. **New label: "The claim, made without citing evidence" is not linked to the evidence in the collection that bears on it.**
   - *Location:* generalization section, "The constitution's own claim, and a proposed mechanism".
   - *Objection:* the label is accurate about the constitution. On a page whose job is to index evidence, though, it invites the reading "without evidence". The collection holds three results consistent with the claim that explained rules generalize better:
     - the same aligned action, trained with reasons, gave about 3% misalignment, against 15% without reasons ("Reasons over demonstrations");
     - stating a rule's intent removed loophole-seeking (airline);
     - a broad principle generalized to ordinary harm without harm data (Kundu).

     None is a direct test, and the map's own "Not measured" paragraph already names the first two as the nearest cases.
   - *Evidence:* the map's entries, as cited. claudes-constitution note, research questions 1 and 2.
   - *Change:* add one sentence: "The nearest measured results are [reasons over demonstrations], [airline intent] and [Kundu]; none tests the claim directly." That says both halves.

8. **Pressed (A13 and A8 logic): "persists despite" still holds entries in which text worked.**
   - *Location:* "Behavior that persists despite safety training, principles or policy".
   - *Objection:*
     - **Sonnet 4.6.** It denied being an AI "when a system prompt told it to". The written text in that conversation, the operator's system prompt, was followed; what lost was a training policy. That is a conflict between two texts, and the instruction in context won. It is not evidence that text fails to govern.
     - **Prompt injection.** The quoted "a significant improvement" describes a reduction to 1% after training aimed at refusing injected instructions. The bullet presents the success as persistence.
   - *Evidence:* Sonnet 4.6 card note, Section 4.5.1.1. Prompt-injection note ("even when those instructions are designed to appear authoritative or urgent").
   - *Change:* add "(the system prompt's instruction prevailed over the policy)" to the Sonnet 4.6 bullet. Give the injection bullet the reduction it measured, if the note records the starting rate, or else say "after training aimed at refusing injected instructions".

9. **New: the publication-selection sentence is asserted without evidence, which the map does not allow the constitution to do.** **[likely-unfair]**
   - *Location:* lead paragraph "The evidence base": "Organizations tend to publish methods that worked, so methods that failed are probably underrepresented in the collection."
   - *Objection:*
     - The sentence is a general claim with no source.
     - The collection plainly publishes failures: Sleeper Agents, sycophancy to subterfuge, reward hacking to sabotage, the faithfulness results, evaluation awareness, and the honeypot data that "did not reduce misalignment on held-out" metrics. The map's complicating section is now longer than its main-results section.
     - The respondent labels the constitution's claims "made without citing evidence" and leaves its own unlabeled.
   - *Change:* write "may be underrepresented", and add that the collection nonetheless includes many published negative results, with two examples.

10. **Over-hedged: Collective CAI's BBQ result, "no significance test is reported".** **[likely-unfair]**
    - *Location:* "Public against Anthropic-written constitutions".
    - *Objection:* the Public model was lower on all nine BBQ categories. Nine of nine in one direction would have a sign-test probability of about 0.2% by chance (1/512 one-sided) if the categories were independent. They are not fully independent, since both are one model each. "No significance test is reported" is true but suggests the result could be noise, and nine of nine is unusual for noise.
    - *Evidence:* collective-CAI note, post Figure 3.
    - *Change:* keep the clause, and add "though the difference ran the same way in all nine categories". Do not compute a p-value the authors did not report.

11. **Hedge stacking on the correspondence entry.** **[likely-unfair]**
    - *Location:* generalization section, "Reports that behavior corresponds to particular constitutional text".
    - *Objection:*
      - One bullet carries four qualifiers: "a correspondence, not a trace", "stated as a possibility", "the reported trace does not name the constitution", and the circularity remark.
      - The brand-reluctance claim appears again verbatim under "Side effects reported in system cards", so it is counted twice.
      - Each qualifier is accurate. Stacked, they turn the group meant to answer A13 into a list of reasons to disregard it.
    - *Evidence:* Mythos Preview card note, Sections 4.2.3.3, 5.8.1, 5.9 and 7.2.
    - *Change:* keep one qualifier per claim, and replace the duplicate brand bullet in "Side effects" with a cross-reference.

12. **Pressed (A2, minor): "Main results" for Teaching Claude why leaves out the data-efficiency result.**
    - *Location:* "Main results", Teaching Claude why.
    - *Objection:* the entry gives the perfect-score claim, the 19% ablation and the RL interaction. It leaves out the result the authors present as their strongest: 3M tokens of constitution-aligned advice matched the honeypot data's improvement ("28x efficiency improvement") and did better out of distribution (item 4). That result appears only in the generalization section.
    - *Evidence:* vault post, line 83.
    - *Change:* one clause in the "Main results" entry, with "Varied: training data".

---

**Is the map now fair from my side?** Mostly. The revision answered the round-1 core:
- the headline results of Constitutional AI, Teaching Claude why, Constitutional Classifiers, inoculation and Kundu are now stated at their authors' strength;
- the supporting evidence has its own section;
- duplicated negatives carry their positive halves.

The strongest objection still standing is item 1. The revision applied its causal discipline to one side only. Every supporting result now has to say what was varied and is ranked by strength. The complicating results face neither test, and several vary no text at all. The same evaluation is caveated as support and left bare as complication, and the same speaker's testimony is labeled in one section and not in the other. Items 2, 3 and 5 are the same problem in single sentences: new hedges added in answer to the skeptic understate what the notes report (the scale limit, "a few points", "no principle text", "few results"). Until the complicating section meets the same "Varied:" standard, the map is balanced in layout but not in how it weighs evidence.


## Round 2: the respondent

### Evidence map, round 2: respondent's triage

Page: `app/content/library/written-principles-and-model-behavior.md` (worktree wt-emap-review). Premises were checked against the notes named below. The Teaching Claude why figure caption ("The 3M token difficult advice dataset creates the best performing model on the overall “Misaligned behavior” category") and the injection-figure caption were checked in the vault copy of the post (`2026-05-08 Teaching Claude why/2026-05-08 Teaching Claude why.md`, lines 88 to 92). The advocate's "line 83" is blank in that copy; the same result is in the note.

The two adversaries' main objections (S1 and A1) mirror each other. I answered both with one format for every entry in both weighing sections: the result at the paper's strength, then "Varied:", then "Limit:" (the limit that matters most). The complicating section also got a paragraph that ranks its evidence by kind.

#### Skeptic

| # | Bin | Premise checked | Action | Evidence |
|---|---|---|---|---|
| S1 | fair | Yes | Every main-results entry now ends with "Limit:" taken from its note. Bias instructions: 22B threshold and RLHF overshoot. Agentic: the prohibitions "did not come close to preventing" the behaviors with both goal and threat. Inoculation: offline failure and "not confident" it replicates. Kundu, discrimination, classifiers and Teaching Claude why also got limits. | agentic-misalignment note (Figure 12); shortcuts note (Sections 6.1, 6.2, Figure 29); moral self-correction note |
| S2 | fair | Yes | The Teaching Claude why entry's Limit now says the only production models trained on honeypot-like data were Sonnet 4.5 and Haiku 4.5, the model the perfect-score series begins with. The footnote caveats moved into the Limit. | note, "Production models" |
| S3 | fair | Yes | Inoculation's Limit: the line reframes a behavior rather than stating principles; it changed generalization, not the hacking; the authors attribute the effect to pretraining associations the line "breaks"; offline use failed; replication doubtful. The intro now describes it as "reframing reward hacking as acceptable... without changing the hacking it described". I kept it among the controlled training swaps: it is one. | shortcuts note |
| S4 | fair | Yes | Intro rewritten. Kundu is now described as preference-model accuracy; Collective CAI as "no significant difference on most measures and a BBQ difference without a significance test". | map's CCAI entry; specific-versus-general note |
| S5 | fair | Yes | Classifiers moved to their own group, "Classifiers trained from a written constitution". Added the comparison with Claude 3.5 Sonnet prompted as a classifier (smallest refusal increase and 23.7% overhead). "Varied:" now names both comparators. | constitutional-classifiers note, Test 2 |
| S6 | fair | Yes | The intro says inference-time results "concern prompts and do not show how a training document acts". | lead, "Different texts act in different ways" |
| S7 | fair | Yes | "Not measured" now says the Teaching Claude why case concerns response data, not a rule's text, and that the responses differ in more than the explanation. | note, "What text was used"; research question 1 |
| S8 | fair | Yes | "Agent instructions" now opens with the co-changes (models, tools, supervisor agent). The CEO's rule is parenthetical, and "in spite of the CEO" is now in place. | project-vend-phase-two note |
| S9 | fair | Partly (the group's qualifiers were accurate; the circularity remark is a self-report) | Group retitled "Correspondences between behavior and constitutional text (not traced to the text)". Trimmed to one qualifier per claim, dropped the circularity remark (it stays under "Models' views of their own constitution"), added Varied and Limit. Kept the self-reports copy, because the page states that sections stand alone and some results appear twice. Counting is answered by weighing on strength, which the lead states. | mythos card note |
| S10 | fair (despite the adversary's flag) | Yes | The lead's "What was varied" adds that a shared prompt set may have left some public principles untested. | collective-CAI note |
| S11 | unfair-likely-misreading | Yes (the facts were there; their order invited the misreading) | The first sentence now reads "RL-CAI, whose harmlessness labels came from a feedback model reading 16 comparison principles rather than from human comparisons". "The principles' text was not varied" is in the Varied line, before the Limit. | CAI note |

#### Advocate

| # | Bin | Premise checked | Action | Evidence |
|---|---|---|---|---|
| A1 | fair | Yes | Every complicating entry now has "Varied:" ("Varied: nothing; an observation", testimony, hypothesis or audit observation where no text varied), and most have "Limit:". The over-caution entry got the grader caveat; the "holistic" remark is labeled testimony. The new intro paragraph names the controlled complicating results (no-difference and unintended-direction results, the RLHF sweep, the alignment-faking variants) and says the "Varied: nothing" entries show imperfect adherence, not that text had no effect. | Opus 4.7 card note (Section 6.3.2.3 caveats); claudes-character note |
| A2 | fair | Yes | Replaced "effects appear at 175B only" with a Limit: the trait-dataset results hold only at 175B, though good-for-humanity models detect general harmlessness well at smaller sizes. Added "about 0.77 to 0.79 against 0.86 at 175B, read from Figure 9". The intro now says accuracy moved "in the direction each text targeted: roughly 7 to 9 points on the trait datasets (read from a figure) and a few points on general harmlessness". | specific-versus-general note, Section 3.2.3; Figure 9 reading |
| A3 | fair | Yes | "Reasons over demonstrations" now quotes an injection and says the statements reached the model only through the responses, "which is also how Constitutional AI's principles reach its policy (the comparison is this page's, not the post's)". "Not measured" adds that several injections were compared in a figure without values in the text, with "Conglomerate" best. | note, "What text was used"; vault caption |
| A4 | fair | Yes | Added the held-out result (best model on the overall "Misaligned behavior" category of the older assessment) to the difficult-advice entry and to the main-results entry. | note; vault figure caption |
| A5 | fair | Partly (the inference-time count is right; the training-document sentence is a fact, not a hedge) | The lead now opens "Many results isolate text as a cause at inference time; few do in training". Added the mirror clause: none isolates a training document as the cause of a deployed failure either. Kept the original sentence. | map entries |
| A6 | fair | Yes | Llama 4 Maverick's 0% to 12% after one added paragraph is now in the main-results agentic entry and the "same words" entry. | agentic-misalignment note, Appendix 10 |
| A7 | fair | Yes | Added to the constitution-claim entry: the nearest measured results (reasons in training responses, airline intent, Kundu's broad principle); "none tests the claim directly". | map entries; claudes-constitution note |
| A8 | fair | Partly (Sonnet 4.6 complied only "occasionally"; the injection note gives no earlier rate in text) | Sonnet 4.6: "Here two texts conflicted, and the operator's instruction in the system prompt occasionally prevailed over Anthropic's written policy". Injection: "after training aimed at refusing injected instructions and new classifiers", with Varied (current extension against launch configuration) and "the earlier rate appears only in a chart". | sonnet-4-6 card note, Section 4.5.1.1; prompt-injection note |
| A9 | unfair-likely-misreading | Partly (the collection does publish failures; the selection concern is general and unsourced) | Rewritten: failed methods "may be underrepresented... (a general concern, not one any note measures)", with two published negative results named. | lead |
| A10 | unfair-likely-misreading | Yes | Added "though the difference ran the same way in all nine categories". Computed no p-value. | collective-CAI note |
| A11 | unfair-likely-misreading | Yes | With S9: one qualifier per claim, circularity remark dropped. Declined to replace the brand bullet under "Side effects" with a cross-reference: sections must stand alone for the search API. | mythos card note; guide, "Who reads these notes" |
| A12 | fair | Yes | The main-results entry now has the 3M-token, "28x efficiency improvement" result and its held-out result. | note; vault caption |

Counts: skeptic 10 fair, 1 unfair-likely-misreading (S11); advocate 9 fair, 3 unfair-likely-misreading (A9, A10, A11). Overall: 19 fair, 0 fair-out-of-scope, 4 unfair-likely-misreading, 0 unfair-unlikely. Declined in part, with reasons above: S9 and A11 (keeping duplicates across sections), A5 (keeping the training-document sentence).

#### Main changes

1. **One format for both weighing sections.** Each entry gives the result, then "Varied:", then "Limit:". The main-results intro states the format and the complicating intro refers to it.
2. **Main-results intro rewritten.** Inference-time results are best controlled but concern prompts. The three training swaps are each described at their actual size: the inoculation line reframes, Kundu moved preference-model accuracy by 7 to 9 and a few points, and Collective CAI was mostly null. The deployed-constitution claim is weaker.
3. **Complicating-section intro** ranks its own evidence by kind: controlled comparisons strongest, observations ("Varied: nothing") show imperfect adherence, testimony and hypotheses are marked.
4. **Lead.** Inference-time isolation acknowledged; mirror clause added; publication selection reworded; Collective CAI coverage caveat added.
5. **Smaller fixes.** Classifiers group and comparator; Teaching Claude why production caveat and held-out result; injection comparison; Maverick; constitution claim's nearest results; correspondence group trimmed; Sonnet 4.6 and prompt-injection entries reframed.

Checks from the worktree root: checks.py CHECKS OK (it also runs test_search, 471 articles, 0 failures, and test_parity, 1,518 queries, 0 differ). No em-dashes, banned words or nested lists. Research-question citations unchanged.

#### Note-level fixes recommended (not made)

- `teaching-claude-why.md`: record the figure that compares system-prompt injections (one point per injection, values not in the text). Quote the caption's "best performing model on the overall 'Misaligned behavior' category" beside "scored better on the older automated alignment assessment".
- Round 1's recommendations for teaching-claude-why, moral self-correction and the collection page still stand.

#### Closing paragraph: the strongest objection still standing

The strongest remaining objection is common to both adversaries: the map's weighing is a judgment it cannot fully ground in the evidence it indexes. The question the owner's case needs answered is whether a published constitution's content shapes a production model's behavior. On that question the collection offers only cross-generation comparisons, pipeline ablations that remove a step rather than the text, correspondences, and Anthropic's own evaluations. The map now says so plainly, gives every entry on both sides the same "Varied:" and "Limit:" lines, and ranks evidence by kind. But two choices remain the respondent's, and an adversary can contest either.

- **Which limit "matters most" for each entry.** A different reader could pick a different clause and shift the page's tone.
- **Where the line falls between "best-controlled" inference-time and research-scale results and the weaker evidence about deployed constitutions.**

The skeptic can still say that putting production claims such as the perfect agentic-misalignment score on the page at all lends them weight. The advocate can still say that "no result isolates a training document" sets a bar no published study could meet. The map answers both by stating the bar and holding both sides to it. It cannot remove the objection, because the experiment that would settle it is absent from the collection: two otherwise identical production models trained on constitutions that differ in one respect, measured on deployed behavior. The map lists that experiment under "Not measured".


## Fact-check after round 2

A fresh reader, not a third adversary, checked about 120 changed claims against 35 reading notes and the sources, and all 60 research-question citations.

- Errors fixed in the map: the injection figure (points not labeled by injection, rather than no values; the post names "Conglomerate" the best); the Mythos Preview card's hedging (the card calls it "relatively unsurprising" because the constitution raises these uncertainties, which the map had understated); run counts (the papers report no repeated training runs, rather than stating one run).
- Coherence: a duplicated Project Vend sentence and a duplicated Mythos passage within one section removed.
- Collective CAI note: the methods attribution named the wrong paper. Huang et al. say they followed the methods of their references [4, 8, 23, 24]; [8] is Anthropic's 2022 RLHF paper, not the Constitutional AI paper. Corrected to that paper, which says of its Elo scores that "a higher score is more desirable" (Figure 1). The reading of the "Harmfulness" label stands.
- Note fixes from the respondent's recommendations: teaching-claude-why (subsection retitled; no matched non-constitution corpus for 65% to 19%; injection figure; caption quote), the-capacity-for-moral-self-correction (instruction held fixed while RLHF varied), anthropic-research ("used with the aim of shaping").
- Tests: search 471 / 0 failures, parity 1,518 / 0 differ, checks OK.
