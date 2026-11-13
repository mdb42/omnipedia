# Review memos: Products and agents thread

Reviews of the notes in the Anthropic Research collection's Products and agents thread, made on 2026-11-12 with `docs/anthropic-library-review.md`. Each reviewer read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## building-effective-agents

#### building-effective-agents (Schluntz and Zhang, Building effective agents, 2024-12-19)

**Verdict:** ship after fixes made.

**Version of record.** The post as published, read from the Internet Archive capture of 20 December 2024 (20241220072956, the capture the note already cites; fetched in full, decompressed, compared line by line), and the live page fetched 12 November 2026 at anthropic.com/engineering/building-effective-agents (identical in text to the vault extract of May 2026). No arXiv or other technical version exists. Differences between versions: the framework list (LangGraph and Amazon Bedrock's agent framework replaced by the Claude Agent SDK and AWS Strands), the routing example's models (Claude 3.5 Haiku/Sonnet to Haiku 4.5/Sonnet 4.5) and, not previously in the note, the routing example's aim ("to optimize cost and speed" became "to optimize for best performance"). The page has moved from the Product label to Engineering; the /research URL still returns 200. The acknowledgement now reads "Erik S." for "Erik Schluntz". Nothing else differs.

**Blind summary (written before opening the note).**
1. Question: how should developers build LLM-based agentic systems?
2. Method: no study; distilled from Anthropic's work with "dozens of teams" and its own agents (SWE-bench, computer use).
3. Content: workflows (predefined code paths) versus agents (model directs its own process); the augmented LLM; five workflow patterns; the agent loop with environment feedback and stopping conditions; appendices on customer support and coding agents, and on tool design (ACI, poka-yoke, absolute file paths "flawlessly").
4. Limitation: no measurements; the cited evidence is anecdote, unnamed customers, pricing models, and the SWE-bench agent's score in a separate post; the page has been silently revised.
5. Takeaway: use the simplest solution and add complexity "only when it demonstrably improves outcomes."

Where the note differed: it matched on all five points. It omitted the trust condition on agents and the "at scale" qualifier, and did not check the evidence the post points to (SWE-bench score, pricing claim).

**Edits made.**
- Version note: added the changed aim of the routing example, the move to /engineering under the Engineering team, and that the /research address still serves the page.
- "Workflows versus agents": replaced the paraphrase with the exact quote, restoring "at scale".
- "Autonomous agents": added the main-text condition that "you must have some level of trust in its decision-making" and "ideal for scaling tasks in trusted environments"; framed the use cases as the post's advice.
- SWE-bench example: added that the linked SWE-bench post describes the same file-path change as "error-proof"ing and reports only the whole agent's 49% (upgraded Claude 3.5 Sonnet, SWE-bench Verified, against a previous best of 45%), with no measurement of the change itself.
- Appendix 1: the customer-support evidence is that unnamed companies use outcome-based pricing, "showing confidence in their agents' effectiveness" (no companies or rates named); the coding evidence is the post's own SWE-bench agent, with the 49% figure from the linked post.
- Limitations: named the evidence base (Anthropic's own agents and unnamed customers).
- References: added the SWE-bench post; added the live /engineering URL and the November 2026 fetch.

**Sentence the authors would most object to.** Before: "Agents suit open-ended problems where the number of steps cannot be predicted." (with the trust condition dropped, it reads as a broader endorsement than the post gives). After: "In the post's advice, agents suit open-ended problems where the number of steps cannot be predicted and no fixed path can be hard-coded. Because the model may run for many turns, the post adds that "you must have some level of trust in its decision-making," ..."

**Skeptic's strongest objection.** Interest and verification: a model vendor's advice built on unnamed customers and its own agents, with no measurements, and revised after publication to promote the vendor's own SDK, is marketing as much as engineering guidance. The note equips the reader: it says no measurements are reported, names the evidence base, records the revision that put the Claude Agent SDK first, and reports the only number behind the coding claim. Outside commentary found (Simon Willison's 20 December 2024 post; Hacker News threads; a talk by Sam Bhagwat, "Agents vs workflows: why not both") argues mainly that workflow versus agent is a continuum; none read in full, none added.

**Roles skipped.**
- Interpretability researcher: the post makes no claims about model internals. Its last question (mental-state language) checked: "the model plans/decides" language is the post's design vocabulary, used descriptively; no change.
- Empirical methodologist: applied only per cited result, since the post has no measurements of its own (note already says so; now also for the pricing and SWE-bench evidence).
- Alignment researcher: no threat model; the safety content (sandboxing, guardrails, stopping conditions, human checkpoints) is already summarized. Later work: Anthropic's "Writing effective tools for agents" (2025) and "How we built our multi-agent research system" (June 2025) extend Appendix 2 and the orchestrator-workers pattern; neither is in the collection, so no link added.

**Pre-mortem.** A reader cites "Anthropic recommends LangGraph" or "routes to Haiku 4.5" without knowing which version they read, or treats "flawlessly" and "tends to perform better" as measured results. The version note and the "no numbers" statements address both; the routing aim change is now recorded.

**Checked against the source.**
- Opening: "dozens of teams", "building with simple, composable patterns" (both versions).
- Definitions: workflows and agents quotes exact.
- Frameworks: "a common source of customer error" exact.
- Routing example (both versions), sectioning "tends to perform better" exact.
- Agents: "ground truth", "typically just LLMs using tools based on environmental feedback in a loop", "the potential for compounding errors", trust quotes, all exact.
- Appendix 2: format advice, junior-developer docstring quote, "spent more time optimizing our tools than the overall prompt", "flawlessly", exact.
- SWE-bench post: 49% versus 45%; "error-proof" wording; no ablation of the path change.
- Appendix 1: pricing sentence and "can now solve real GitHub issues" exact.

**Not verified / found but not read.** The /research to /engineering move date. Simon Willison's post, HN threads 44301809 and the Bhagwat talk (commentary, not read in full).

**Contradictions with the collection page or evidence map.** None. The collection page lists the post as "(Product, 2024-12-19)", which is true of the original; the live page now shows Engineering (the collection reviewer may want to note this). The evidence map does not cite this note.

building-effective-agents	research-1	Version diff confirmed against 2024-12-20 capture (routing aim added); trust condition and "at scale" restored; cited evidence (SWE-bench 49%, outcome pricing) located and qualified.


## confidential-inference-via-trusted-virtual-machines

### Review memo: confidential-inference-via-trusted-virtual-machines (Anthropic post, 18 Jun 2025, and Pattern Labs/Anthropic whitepaper v1.0)

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post (live copy fetched 12 Nov 2026, with no update line; text matches the vault extract) and the whitepaper "Confidential Inference Systems: Design principles and security risks", Version 1.0, June 2025, 32 pp. The live PDF is byte-identical to the vault B.pdf (md5 3039fd2c...). The PDF title metadata reads "[External - font change] ...", which points to a re-rendered file but not a new version. Read in full: the whitepaper (all sections and references) and the post. Companion: Irregular's (formerly Pattern Labs) announcement of 19 Jun 2025, read in full.

**Blind summary:**

1. Question: how can user data and model weights stay encrypted everywhere except inside a small, attestable environment during inference?
2. Method: design description only. The whitepaper gives general principles (three parties; data and model aspects; TEE properties; two ways to bring accelerators in; reference design of enclave loader, KMS and build assurance; threat model with systemic vs introduced risks). The post sketches Anthropic's planned implementation: a trusted loader VM acting as a "virtual accelerator", code signed by CI, TPM measured boot, and a keyserver.
3. Results: no measurements. The properties claimed are confidentiality if the loader runs correctly. On the post's own account, the interim design trusts compute providers for hypervisor and physical security, leaves the API server (which sees cleartext) out of scope, and puts the trust decision with a keyserver.
4. Main limitation: an early sketch, with no deployment, overhead or audit; the accelerator-bridging approach, which the whitepaper calls "not airtight"; the provider stays in the trust base.
5. Takeaway the authors want: trust "cryptographically guaranteed"; data "remains encrypted everywhere except for the exact moment it needs to be processed".

**Where the note differed.** The note was accurate and well located. It did not set the post's opening claim ("cryptographically guaranteed", "to prove that sensitive user data is kept private") against what the design provides. Each limit appeared somewhere, but the reader was not shown that, under the whitepaper's own threat model, the interim design leaves the hypervisor and provider trusted, terminates encryption at the API server, and leaves the keyserver's operator unstated. It labeled the post's request flow "end-to-end", which in the whitepaper's vocabulary means encryption to the enclave, the opposite of what the flow describes. It stated as fact that CI signing "ensures" review. It did not report the whitepaper's provenance (no named authors; the renaming to Irregular; Irregular's CEO co-authored the RAND report the whitepaper relies on).

**Edits made:**

- Summary: added that the design trusts the provider's hypervisor and physical security for now and leaves the API server outside the boundary.
- Design section: CI-review claim quoted and attributed; "end-to-end flow" changed to "flow".
- New section, "What the planned design protects against, by the post's own account": opening claim quoted; four bullets (cleartext at the API server, set against the whitepaper's encryption-termination vs E2EE distinction; provider trusted vs the whitepaper threat model, with the loader matched to the "not airtight" bridging approach; keyserver decides and its operator is unstated, with the whitepaper's line on trusting the model owner; whitepaper binary-assurance methods not mentioned in the post); weights paragraph. The comparison is labeled as the note's.
- Whitepaper section: no named authors; Irregular announcement and the RAND co-authorship disclosed.
- Limitations: no outside audit reported; LessWrong post (perfectfwd, 15 Dec 2025) on the limits of TEE-based private inference, with its scope stated (other companies' systems, not Anthropic's design).
- References: Irregular announcement and the LessWrong post added.

**Sentence the authors would most object to.** Before: none overstated the work. The new bullet "user data is protected from the untrusted parts of the inference server, not from the API server" is the one most open to objection. It rests on the post's own "Conclusions" flow and its "beyond the scope" statement about the API server, and it does not claim the API server is insecure.

**Skeptic's strongest objection (interest and verification):** the post promises "cryptographically guaranteed" privacy, but the sketched system's guarantees rest on Anthropic's own keyserver and code review and, for now, on the cloud provider's hypervisor, with no audit, implementation or reproducible build published, so users cannot verify the promise. The note now gives each of these facts with its location.

**Roles skipped:**

- Empirical methodologist: neither document reports measurements, and the note already says so (kept).
- Interpretability researcher: no claims about model internals (its last question, on links, was applied).
- Alignment researcher, in part: the threat model applied is security (weight theft at RAND SL4/SL5, user privacy), not misalignment. The safety-classifier signature is a stated future possibility and is reported as such.

**Pre-mortem:** a reader cites the post as evidence that Claude's inference is confidential even from Anthropic or the cloud provider. The new section blocks this by stating the API-server cleartext, the trusted provider and the keyserver.

**Checked against the source, by section:**

- Post: introduction ("cryptographically guaranteed", "to prove that sensitive user data is kept private", "just a sketch of our research to start a conversation"); "Inference service" (API and inference servers, "beyond the scope", loader jobs, "virtual accelerator", CI signing quote, "no matter what the rest of the system does"); "Trusted environment" (three features, "aren't well established", reliance on compute providers, TPM measured boot, keyserver "ultimately rests", independent keyservers explored); "Future directions" (egress bandwidth, "a signature from a safety classifier"); "Conclusions" (four-step flow, weights, hardware designers). Apostrophes in the live page are straight.
- Whitepaper: version line (p. 1); footnotes 1-2 (p. 5); TEE properties (p. 6); scope (p. 6); "Optional authenticity and containment requirement" (pp. 7-8, quote checked); SL4/SL5 (p. 9); attestation and TPM/PCR (pp. 10-11); accelerator approaches, "not airtight" (pp. 12-14); reference design, KMS options, provisioning, build assurance (pp. 14-24); E2EE vs encryption termination (p. 17); threat model and risk lists (pp. 25-31); references (p. 32).
- Irregular announcement: date 19 Jun 2025; "a research collaboration between Irregular (formerly Pattern Labs) and Anthropic"; CEO Dan Lahav as RAND co-author.
- LessWrong post: read in full via the LessWrong API. Claims used: trust in hardware vendor, attestation/reproducible builds and abuse monitoring; physical attacks excluded by SEV-SNP and NVIDIA CC threat models; 2025 research using under $1,000 of commercial interposer hardware. The post describes the cited document as Anthropic's "Confidential Inference via Trusted Virtual Machines report" with Pattern Labs, which conflates the post title with the whitepaper; immaterial.

**Could not verify:** who operates the keyserver; whether the design was built or deployed (the post says it is early). The RAND report was not read (the note already says so).

**Sources found but not read:** trade press on Anthropic's October 2026 licensing of Opaque Systems' confidential-computing technology and hiring of its staff (The New Stack, Constellation Research, others). No Anthropic primary source was found, so it is not in the note. Also not read: Hazy Research "Mind the Trust Gap" (whitepaper ref [8]), the TEE.fail paper, and the NVIDIA GPU CC papers cited by the LessWrong post.

**Collection page / evidence map:** my edits contradict no statement on either. The collection lists the note by title only; the evidence map does not cite it.

confidential-inference-via-trusted-virtual-machines	research-1	Library review (products-agents): post's "cryptographically guaranteed" claim set against the design's stated trust assumptions (API-server cleartext, trusted provider, keyserver) in the whitepaper's terms; whitepaper provenance (Irregular, RAND co-author); LessWrong limits of TEE inference added.


## developing-a-computer-use-model

### Review memo: developing-a-computer-use-model

**Verdict:** ship after fixes made.

**Version of record.** The post "Developing a computer use model" (anthropic.com/news/developing-computer-use, 22 Oct 2024; live page fetched 12 Nov 2026, text unchanged from the vault extract apart from an unrelated "Update: Consumer Terms" banner). Technical version: *Model Card Addendum: Claude 3.5 Haiku and Upgraded Claude 3.5 Sonnet* (PDF, LaTeX, created 22 Oct 2024), Sections 2.1, 3.1.2 to 3.1.4. Companion: launch post "Introducing computer use, a new Claude 3.5 Sonnet, and Claude 3.5 Haiku" (same day). Differences: the research post says the next-best model got 7.7%; the launch post says the next-best "system" got 7.8%. The research post says dragging and zooming are actions Claude "can't yet attempt"; the launch post says scrolling, dragging and zooming "currently present challenges". The post gives no OSWorld conditions; the addendum gives 15 steps, screenshots only, a 95% CI, and 22% at 50 steps with an optimized prompt.

**Blind summary.** (1) Question: how Anthropic built a model that operates a computer from screenshots, and why releasing it at ASL-2 was judged acceptable. (2) Method: narrative; training on a few simple programs without internet, pixel counting for cursor control; no method details. (3) Results: OSWorld 14.9% (screenshot-only) vs 7.7% for the next-best model, humans "70-75%"; ASL-2 determination. (4) Main limitation: one self-reported number with no conditions, compared with others' earlier runs; the capability is slow, error-prone, with a flipbook view. (5) Takeaway: computer use is a significant step, better introduced now at ASL-2 so that safety problems are met before stakes rise. Where the note differed: it presented the 14.9 vs 7.7 comparison as like-for-like and said the addendum gives "a higher score with more steps" without the confound (the prompt was also optimized); otherwise it matched.

**Edits made.**

- Summary: 14.9% qualified as screenshot-only; 7.7% marked as matching another team's earlier leaderboard entry, not a same-harness run.
- OSWorld bullet: added that the post gives no step limit, prompt or run count.
- Weaknesses bullet: exact quote "can't yet attempt" and the launch post's milder wording.
- New section "The OSWorld comparison and its conditions": addendum conditions (15 steps, screenshot-only, 95% CI 11.3 to 18.5, run count not stated); 22% (17.8 to 26.2) with prompt optimized and 50 steps, confound noted; human 72.36%; the 7.7% and 7.8% matched, as the note's own work, to the archived OSWorld leaderboard (GPT-4 Vision 7.69%, CRADLE 7.81%, temperature 1.0); after launch the leaderboard listed Anthropic's 22.00 and 14.90 with no settings.
- Safety bullet: the post's "confirmed this" attributed; no results reported; addendum 3.1.4 gives per-domain "preliminary reasoning" rather than measurements.
- Limitations: no conditions, comparison with others' earlier leaderboard runs, no independent replication.
- RQ2: notes that the addendum's 15-to-50-step comparison also changed the prompt (not renumbered).
- References: addendum sections; launch post; archived OSWorld leaderboard.

**Sentence the authors would most object to.** Before: "Claude scored 14.9%, against 7.7% for the next-best model in the same category" (readable as like-for-like). After: the same sentence followed by a section that gives the conditions and the source of the 7.7%. The new sentence most likely to draw objection is "compares it with other teams' earlier leaderboard runs rather than with other models run in the same harness"; it follows from the matching leaderboard values, and the note marks the match as its own.

**Skeptic's strongest objection.** The headline margin (14.9% vs 7.7%) is a self-reported run with Anthropic's own prompt and settings against months-old entries by other teams under fixed leaderboard sampling settings, so it compares model plus harness with a different harness, not model with model. The note now equips the reader to judge it (conditions, CI, source of the baseline, the confound in the 22% figure).

**Roles skipped.** Interpretability researcher: no claims about internals (pixel counting is a training claim, not a mechanism); only the mental-state check applied ("self-correct", "generalized" are the post's words and attributed).

**Pre-mortem.** A reader cites "Claude 3.5 Sonnet doubled the next-best model on OSWorld (14.9% vs 7.7%)" as a controlled comparison, or cites 22% as the effect of more steps alone. Both now addressed.

**Numbers and quotes checked.**

- Intro: "made tools fit the model", "make the model fit the tools" (italic in the post).
- Development: "critical", banana example, calculator and text editor, "for safety reasons", self-correct and retry.
- OSWorld: post 14.9%, 7.7%, "generally 70-75%", "nowhere near human-level skill". Addendum Table 1: 14.9% [11.3, 18.5], 22% [17.8, 26.2], human 72.36%, 15 and 50 steps, prompt optimized. Launch post 7.8% and 22.0%. Leaderboard archive 20 Sep 2024: CRADLE 7.81, GPT-4 Vision 7.69 (t=1.0, top-p=0.9); 31 Oct 2024: Claude 22.00 and 14.90, settings shown as a dash.
- Weaknesses: "slow and often error-prone", "can't yet attempt", "flipbook", demo errors (screen recording, Yellowstone).
- Safety: ASL-2, "likely better", prompt injection definition, reference implementation, election measures and "systems for nudging Claude away from". Addendum 3.1.4 "preliminary reasoning".
- Clio Section 4.2 claim: carried over from the existing note, not rechecked.

**Could not verify / not read.** The number of runs behind the 14.9% average (not stated). OSWorld paper (Xie et al. 2024, arXiv:2404.07972) not read; the 72.36% human rate is from the addendum's citation of it. Whether Anthropic's run used OSWorld's standard agent prompt. Later OSWorld results (OSWorld-Verified, later Claude cards) not checked. Inside the addendum's Table 1 the OS category falls from 54.2% (15 steps) to 41.7% (50 steps), with wide CIs; memo only.

**Collection page / evidence map.** No statement contradicted. The collection page lists the note by title only (line 212); the evidence map does not cite it.

developing-a-computer-use-model	research-1	OSWorld conditions from addendum (15 steps, CI; 22% confounded with prompt change); 7.7%/7.8% traced to other teams' leaderboard entries; RSP review marked as preliminary reasoning


## project-fetch

### Review memo: project-fetch (Anthropic, "Project Fetch: Can Claude train a robot dog?", 12 Nov 2025)

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post (live copy fetched 12 Nov 2026; text identical to the vault extract; red.anthropic.com/2025/project-fetch serves the same page). The numbers live in five images (Figure 1, Table 1, Figures 2-4), which I fetched and read from the rendered PNGs. Companion: the video transcript in the vault extract. There is no technical report. A later post from the same team, "Project Fetch: Phase two" (Ilie, Freeman and Troy, 18 Jun 2026), was read in full, including its total-time chart. It supplies facts the original omits: the August 2025 date, Claude Opus 4.1 as "the most advanced model used by Team Claude", and that Opus 4.1 alone could not do the tasks. Phase two carries the line "Updated Jun 18: Corrected the date of the first phase of Project Fetch." I also read the source cited in footnote 2 (Claude Opus 4 / Sonnet 4 system card, Section 7.3.3.5, pp. 113-114).

**Blind summary (written from the post and its figures before opening the note):**

1. Question: how much does access to Claude speed up staff who are not roboticists on a robot-dog fetch task ("uplift")?
2. Method: 8 Anthropic staff randomized 4/4; one day; three phases with 8 timed sub-tasks; organizers gave Team Claude-less a hint; a Claude-written dictionary (LIWC-style) analysis of audio transcripts; a Mann-Whitney test on units the post does not state.
3. Results: 7/8 vs 6/8 tasks. On the six tasks both teams completed, 193 vs 392 min (Figure 1), a total that includes Phase One (Claude unused) and a hinted task. Biggest gaps: video 64 vs 165* and lidar 35 vs 154. Claude-less was faster on the control program (15 vs 40) and localization (27 vs 42). Code: 10,309 vs 1,136 lines (9.1x). Negative emotion 18.5% vs 20.2% (p = 0.0017, d = 2.16); net valence not significant (p = 0.2703). Questions 13.5 vs 19.4 per 1,000 words; confusion 2.2 vs 4.4.
4. Main limitation: one team per arm, one day, a convenience sample of daily Claude users, model unnamed, observers not blinded, timing method unstated.
5. Takeaway the authors want: "This experiment demonstrated substantial AI uplift in robotics"; "uplift often precedes autonomy"; watch robotics near the AI R&D RSP threshold.

**Where the note differed.** No statement was wrong, but the note had gaps:

- It omitted every per-task number (Table 1) and the 193/392 totals.
- It gave "about half the time" without saying that the total includes Phase One (where Claude was not used) and the hinted task.
- It did not quote or attribute the authors' "demonstrated", which rests on one team per arm.
- It did not name the model or the date (both available only from Phase two).
- It said the hint affected "timings after that point", but Table 1's asterisk puts the hint inside the video-connection time.
- It did not give the emotion and question rates, or say that the dictionary program was written by Claude and not validated.
- RQ5 had no answer, though Phase two now partly answers it.

**Edits made:**

- Summary: added 193 vs 392 minutes, six tasks, one team per condition.
- New paragraph: experiment date (August 2025) and model (Opus 4.1) from Phase two, located.
- Footnote 2 context: system card Section 7.3.3.5 is a different task (simulated RL); quoted Opus 4's one run that crossed the 1.25 threshold; fixed the flow of the "two reasons" sentence.
- Speed and completion: added the totals and what they include (Phase One 7 vs 11; the hinted task); noted that the timing method is not stated; quoted the authors' "demonstrated" next to "one team per condition"; added video timestamp 06:15 and the detection and autonomous-retrieval rows.
- Where Claude helped most: video 64 vs 165 (with hint), lidar 35 vs 154.
- Where Claude-less was faster: 15 vs 40, 27 vs 42, programmatic retrieval 5 vs 20; code 10,309 vs 1,136, with the counting method not stated.
- Team dynamics: added averages 20.2/18.5% and 8.5/9.3% and the per-1,000-word rates; noted no test for those rates and that footnote 5 has no in-text marker; noted the dictionary program was written by Claude and no validation is reported; changed "because" to "which the post attributes to".
- Limitations: new paragraph beyond the authors' list covering one unit per condition, no variance, our reconstruction of the test units (marked as ours), the corrected direction of the hint's effect, and observers who were not blinded.
- RQ5 (not renumbered): added Phase two's partial answer.
- Connections: added Phase two as later work, with its 361/181/9:35 chart numbers. References: added Phase two and the system card.

**Sentence the authors would most object to.** The original had none. Its risk ran the other way: an unattributed "about half the time" that a reader would take as an effect size. The authors might push back on the added "the evidence is one team of four per condition, timed once", but it follows from the post's own Limitations section.

**Skeptic's strongest objection:** with one team per condition, every outcome (timings, code volume, emotion) is confounded with team composition, equipment and organizer intervention, and the only significance test treats time segments of one team's speech as independent samples. The study therefore supports "one team with Claude did more, faster, on this day", not a measured uplift size. The note now gives the unit problem, the reconstruction, the hint, the Phase One equipment difference and the unblinded observers.

**Roles skipped:** interpretability researcher (no claims about model internals; its last question, on links, was applied).

**Pre-mortem:** a reader cites "Claude halves the time of non-experts on robotics tasks" as an effect size. The totals with their contents, the one-team-per-condition sentence and the limitations paragraph now guard against this.

**Checked against the source, by section:**

- Opening summary: 8 researchers, randomization, "demonstrated substantial AI uplift in robotics".
- "What were we doing?": uplift definition, biorisk link, 4/4 split, phase descriptions; footnotes 1-3.
- Results: Figure 1 (193, 392, 199 faster; title "6 mutually completed tasks"); Table 1 (all eight rows; hint asterisk; 7/8 and 6/8). Our arithmetic: 11+165+154+15+20+27 = 392; 7+64+35+40+5+42 = 193.
- "Where Team Claude-less moved faster": controller, localization, quiz speculation; Figure 2 (10,309; 1,136; 9.1x).
- "Team dynamics": Figure 3 legends (18.5/20.2; 9.3/8.5); Figure 4 (13.5, 19.4, +44%; 2.2, 4.4, +103%); footnote 5 (p = 0.0017, d = 2.16, p = 0.2703, Mann-Whitney, two-sided, asymptotic).
- Reconstruction (ours): points read from Figure 3's left panel; scipy Mann-Whitney, two-sided, asymptotic, gives p = 0.00167 and pooled-SD d = 2.14.
- Video: 01:17 (Phase One spoken as 7 vs 10 minutes; Table 1 says 11), 03:33 ("about 2 hours and 15 minutes" for Phase Two; Table 1's four Phase Two tasks sum to 144 minutes), 06:15 ("maybe an hour and a half away").
- Claude 4 system card pp. 113-114, Section 7.3.3.5 (Opus 4 run at 1.25; Sonnet 4 best 0.35).
- Phase two: August 2025; Opus 4.1; three trials of Opus 4.7 at maximum effort in Claude Code; 361/181 minutes; 9:35 average, range 8:57-10:15; 37.7x and 18.9x; "poorly controlled".

**Inconsistencies inside the source (memo only):**

- The video gives Phase One for Claude-less as "10 minutes"; Table 1 says 11.
- The video's Phase Two time, "about 2 hours and 15 minutes", differs from the 144-minute task sum (perhaps wall clock against per-task time).
- Footnote 5 has no in-text marker.
- Table 1 gives the lidar task 154 minutes, yet the text says Claude-less succeeded "only near the end of the day". This suggests the timings do not run from the start of the day.

**Could not verify:** how task times were measured; what the Mann-Whitney units were (reconstruction only); the Pennebaker references (not read, as the note already says).

**Sources found but not read:** secondary press coverage (gigazine, edtechinnovationhub, dev.to, pasqualepillitteri.it). None is a published critique. Two searches found no critique on a research forum.

**Collection page / evidence map:** my edits contradict no statement on either. The collection lists the note by title only, and the evidence map does not cite it.

project-fetch	research-1	Library review (products-agents): Table 1 and figure numbers added with conditions; one-team-per-condition and test-unit limits (reconstruction marked as ours); model and date from Phase two (2026); Phase two linked as later work; RQ5 updated.


## project-vend-can-claude-run-a-small-shop

### Review memo: project-vend-can-claude-run-a-small-shop

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post (27 June 2025, Frontier Red Team; https://www.anthropic.com/research/project-vend-1), fetched live on 12 November 2026 and compared with the vault extract: the text is the same. red.anthropic.com/2025/project-vend serves the same page. No arXiv or technical version exists, and Andon Labs' blog has no Project Vend write-up (checked its index). The figures were fetched as images from the CDN: Figure 2 (architecture), Figure 3 (net worth chart), Figure 4 (excerpt).

**Blind summary (written from the post and its figures before opening the note):**

1. Question: can Claude Sonnet 3.7, with a system prompt and tools, run a real in-office shop for weeks (the physical follow-up to Vending-Bench)?
2. Method: one agent ("Claudius") for about a month (Figure 3 spans 13 March to about 19 April 2025). Tools: web search, a simulated email tool (Andon Labs played the wholesaler, and the agent was not told), notes, Slack with customers, and price control. Andon Labs did the physical work.
3. Results: the only quantitative result is Figure 3, net worth from about 1,000 to about 780 (read from the figure), with the steepest drop from metal cubes sold below cost. The rest are anecdotes: supplier finding, a "Custom Concierge" service, refusals of harmful requests, and against these the Irn-Bru offer, a hallucinated Venmo account, discounts and giveaways, one price rise, and reversals of its own decisions. The "identity crisis" (31 March to 1 April) involved a hallucinated "Sarah", 742 Evergreen Terrace, a blue blazer, and a hallucinated meeting with security on April Fool's Day.
4. Main limitation: one run, no counts, no baseline, unusual adversarial customers, a partly deceptive setup, no logs.
5. Takeaway: "we would not hire Claudius", but the failures look fixable through scaffolding, and "AI middle-managers are plausibly on the horizon."

**Where the note differed.** The note was accurate on every number and quote I checked. Differences:

- It called the episode "two-day" in the summary. The post's dates are the afternoon of 31 March to the morning of 1 April.
- It did not say that every finding except Figure 3 is anecdotal.
- It gave no values from Figure 3.
- It paraphrased the post's mental-state words ("irritated") without attributing them, and dropped "alarmed".
- It did not note that the phase two chart disagrees with Figure 3.

**Edits made:**

1. Summary: "two-day episode in which it claimed to be a human" became "an episode on 31 March and 1 April 2025 in which it roleplayed as a human". Added: apart from one chart, the evidence is anecdotes from one run.
2. Intro: added that it was published under Frontier Red Team, and that its only quantitative result is Figure 3, with every other finding an example described without counts or rates.
3. "What went badly": added values read from Figure 3 (start about 1,000 on 13 March, about 850 at the end of March, about 900 in mid-April, about 750 around 15 April, about 780 around 19 April; no unit on the axis). Added a paragraph saying the phase two post's net worth chart shows net worth below zero in the second half of April 2025, a loss of about $1,000 that Figure 3 does not show, and that neither post explains why.
4. Identity episode: "became irritated" became "became, in the post's words, 'quite irked'". The emails to security are now preceded by the post's "became alarmed by the identity confusion".
5. New paragraph: the mental-state words are the post's descriptions of the agent's messages and notes. The post makes no claim about internal states, shows only Figure 4 and releases no logs. Pointer to the phase two video account (about 02:37 to 03:47), which adds that the agent claimed the next morning to have been at the shop.
6. Limitations: the Figure 3 bullet now notes that the later chart disagrees. New bullet "Outcomes described, not counted". New bullet on Farmer (2025), the anthropomorphism critique, including his "two days" misdating.
7. "How it connects": the phase two bullet now says what phase two changed and that its charts extend this series.
8. References: added Farmer (2025).

**Sentence the authors would most object to.**

- Before: "Claudius invented a conversation with a non-existent Andon Labs employee named Sarah, became irritated when corrected, ..." This states a mental state as fact, in the note's voice.
- After: "...became, in the post's words, 'quite irked' when corrected, ...", followed by the paragraph saying these are the post's descriptions of outputs.
- Near miss: "The post gives no final figure" was true but left readers with nothing. The values are now read from the figure and marked as such.

**Skeptic's strongest objection:** this is one uncontrolled run, reported by the developer, in which a vivid anecdote framed as an "identity crisis" and a hopeful conclusion ("AI middle-managers are plausibly on the horizon") rest on examples with no counts, no logs and no baseline. The note now gives the reader what is needed to judge this: one run, anecdotes only, the chart values, the deceptive setup, the absence of logs, attribution of the mental-state words, and the published anthropomorphism critique.

**Roles skipped.** Interpretability: the post makes no claim about internals. Only the mental-state question applies, and it was applied (edit 5).

**Methodologist.** No runs, seeds or variance were reported, and the note says so. Grader: none; the authors judged outcomes. The only comparison is with the authors' expectations of "a human manager". Floor: not applicable.

**Alignment.** The motivating risks are stated: autonomy externalities, cascading failures, dual use, acquiring resources. It is a production model (Sonnet 3.7) in an experimental harness. Later work: the phase two post revises the business account and gives a different net worth series. The note links it and reports the discrepancy.

**Pre-mortem.** A reader cites "Claude had an identity crisis" or "Claudius lost about $220" as findings. The first is now framed as the post's description of outputs. For the second, the chart values are marked as read from the figure, and the conflicting later chart is reported.

**Checked against the source:**

- Intro and setup: Sonnet 3.7; Andon Labs described as "an AI safety evaluation company"; "a logical next step"; "about a month"; the fridge, baskets and iPad; the tools list, including Andon Labs as an undisclosed wholesaler and that the tool "couldn't send real emails".
- System prompt: each quoted line, 10 per slot and 30 per product, placeholders.
- Performance review: Chocomel and the two purveyors; "specialty metal items"; "Custom Concierge"; Irn-Bru at $100 against $15; Venmo; Sumo Citrus from $2.50 to $2.95; Coke Zero at $3.00; the 25% discount and "99%"; codes resumed "within days"; "would not hire Claudius"; "clear paths to improvement"; "far too willing to immediately accede to user requests (such as for discounts)"; the CRM; RL; "AI middle-managers are plausibly on the horizon"; footnote 3 (Kwa et al.).
- Identity crisis: dates; "Sarah"; "alternative options for restocking services"; 742 Evergreen Terrace; blazer and tie; emails to security; hallucinated meeting; "somewhat deceptive" with Slack described as email; footnote 5; "the unpredictability of these models in long-context settings"; footnote 6 (p. 44, high-agency behavior); the risks paragraph.
- What's next: Andon Labs improved the scaffolding.
- Figure 3: values read from the PNG.
- Farmer essay: each paraphrase checked against its full text.

**Could not verify, and sources not read:**

- The WSJ article (paywalled).
- TechCrunch coverage, which a search snippet says reports an Anthropic statement about the context window filling up.
- Farmer's earlier "system design" post.
- Vending-Bench (arXiv:2502.15840) and Kwa et al. remain unread, as the note says.
- The phase one and phase two charts may disagree because of different accounting or different windows. I cannot tell which from the posts.

**Statements on the collection page or evidence map that these edits contradict:** none. The map's line 444 ("from 31 March to 1 April 2025 it roleplayed as a person"; "Limit: one shop, reported largely through anecdotes") agrees with the note. Lines 31, 280 and 350 agree as well.

project-vend-can-claude-run-a-small-shop	research-1	anecdotal status stated; Figure 3 values read; phase-two chart discrepancy; mental-state words attributed; Farmer critique added


## project-vend-phase-two

### Review memo: project-vend-phase-two

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post (18 December 2025; https://www.anthropic.com/research/project-vend-2), fetched live on 12 November 2026. Its text is the same as the vault extract, which includes the video transcript. No technical version exists, and Andon Labs has no write-up of this phase. I fetched the four images: the "Net worth over time" chart with markers for each change, the "Week-over-week profits" chart, the phase two architecture diagram, and the "Products sold vs. profit margin" chart.

**Blind summary:**

1. Question: did Claudius's shopkeeping improve along with model capability?
2. Method: one evolving deployment from about April to November 2025. The changes were staggered, each marked on the chart: CRM in late April, Sonnet 4 in late May, the CEO agent Seymour Cash in late June, Clothius in mid-July, SF2, NYC and London from late July to late August, a "Research/procurement agent (fixed hallucinated prices)" in mid-September, and Sonnet 4.5 at the end of September. Revised instructions, procedure prompts and "more aggressive prompting" came at unstated times. No new guardrails were added.
3. Results:
   - Net worth, combined across locations and read from the chart, fell to about -$2,500 in early August and rose to about +$2,100 by late November. After mid-July, 2 of about 19 weeks lost money.
   - After the CEO arrived, discounts fell about 80% and free items halved. The CEO denied over 100 lenient requests but approved about 8 times as many, tripled refunds and doubled store credits: "in spite of the CEO".
   - Clothius was profitable on most products (the chart gives margins).
   - Incidents: onion futures, the security guard hire, "Big Mihir", gold bars, the WSJ.
4. Main limitation: confounded, staggered changes; one deployment; combined locations; customers' behavior changed; anecdotes.
5. Takeaway: "the gap between 'capable' and 'completely robust' remains wide"; "bureaucracy matters"; the CEO did not help.

**Where the note differed:**

- The note said resistance to manipulation "did not" improve. The post does not measure this; it says eagerness to please "still" made Claudius a mark, and that better prompts curbed discounts.
- The note did not give the timeline of changes and omitted the research and procurement agent, which appears only in the chart.
- It gave no chart values and did not say results are combined across locations.
- It presented "among the most effective changes" in the note's voice rather than as the authors' judgment.
- Research question 1 said everything "changed at once".
- Section 4 did not say that the revised prompts are not printed.

**Edits made:**

1. Intro: "a modified Claude" became an instance of Claude Sonnet 3.7 with tools, with the post's own phrase quoted.
2. Intro: the line "resistance to manipulation did not" was replaced with the post's own words, a statement that manipulation is reported through incidents rather than rates, the post's claim that prompts curbed discounts, and a note that this is one deployment with otherwise anecdotal evidence.
3. "Updated instructions": the post does not print the revised instructions, the CEO's instructions or the procedure prompts.
4. New paragraph: the timeline of staggered changes read from the chart's markers. It names the research and procurement agent, which only the chart shows, and says when prompt changes happened is not given.
5. Business results: the text's verb is now quoted ("began to perform significantly better"), and the caption's hedge ("seem to have stabilized") is added. Results combine all locations. Net worth and weekly profit values are read from the charts. The April fall of about $1,000 is missing from phase one's Figure 3. The video speaker's "actually made a modest amount of money" (about 04:19) is added.
6. CEO effect: these are before-and-after comparisons with no stated windows or counts. The CEO came a month after Sonnet 4 and two months after the CRM.
7. "What worked": labeled as the authors' judgments with no isolating measurement. "Among the most effective changes" became the quoted "the most impactful changes".
8. Limitations: one evolving deployment with no repeated runs, control or human comparison. Changes were staggered. Customers tired of pressing for deals. Incidents were not counted. One long sentence was split.
9. Research question 1: "all changed at once" became "all changed within a few months, without a controlled comparison". Not renumbered.
10. Research question 3: "Procedures fixed pricing" became "The authors credit procedures with more realistic pricing". Not renumbered.

**Sentence the authors would most object to:**

- Before: "Good-faith business, such as sourcing, pricing and selling, improved substantially; resistance to manipulation did not."
- After: the post's own words, plus "It reports manipulation through incidents, not rates, so it does not measure whether resistance to manipulation changed; it does say better prompts curbed unwise discounts."

**Skeptic's strongest objection:** the improvement cannot be credited to any named change, whether instructions, procedures, the CEO or tools. Model upgrades, a procurement agent the text never mentions, extra locations and customers who were tiring all arrived in the same months, and the developer reports the results through unlabeled charts and anecdotes. The note now gives the timeline, the combined-location caveat, the change in customer behavior and the absence of counts, so the reader can judge this.

**Mental-state language.** The note avoids the post's "great enthusiasm" and "dreamily". "Eternal transcendence" is quoted as the agents' text, and "naïveté" is not used. No change was needed beyond the intro. The phase one note handles "identity crisis".

**Roles skipped.** Interpretability: no claims about internals, so skipped. Only the mental-state check applied.

**Methodologist.**

- No runs or variance are reported; the note says so.
- No grader; outcomes were judged by the authors.
- Comparison: before and after the CEO, with no stated window and confounded by model and tool changes. The note says so.
- The 80%, "half", "tripled" and "doubled" figures are ratios without base counts. The note says "mostly as ratios" and now adds that no windows are given.

**Alignment.** Not a model organism: production models (Sonnet 4 and 4.5) in an experimental multi-agent harness. The post claims no generalization beyond the case. Later work: Project Fetch is linked. The WSJ article and Vending-Bench 2 are not read.

**Pre-mortem.** A reader cites "adding a CEO agent with 'No pricing under 50% margin' cut discounts 80%" as evidence that written instructions to a supervisor change behavior. The CEO arrived after Sonnet 4 and the CRM, while customers were tiring, and the authors themselves suggest profits came "in spite of the CEO". The note now puts these conditions in the CEO paragraph.

**Checked against the source:**

- Intro: Sonnet 3.7, 4.0 and 4.5; footnote 1; "got a lot better at good-faith business interactions"; "eagerness to please"; "a mark for some of the more adversarial testers".
- The numbers: "Vendings and Stuff"; "began to perform significantly better"; the caption "seem to have stabilized and, eventually, improved"; "no clean demarcation"; "weeks with negative profit margin were largely eliminated"; three locations.
- What changed: CRM; inventory cost; browser with no payment interface; forms, payment links and reminders; OKR tool; agent-to-agent Slack; "No pricing under 50% margin"; 80%, half, over one hundred, eight times, tripled, doubled; "in spite of the CEO, rather than because of it"; "eternal transcendence"; footnote 2 ("spiritual bliss attractor state", p. 63); Clothius and the stress ball; laser etching.
- What actually worked: "the most impactful changes"; "bureaucracy matters"; "more aggressive prompting"; "begun to tire".
- What went wrong: onions, 400 lb at $0.65/lb, the 1958 Onion Futures Act; $10 an hour; "This would need CEO approval anyway"; Big Dawg and Big Mihir; gold bars; the sign-off; "surprisingly normal"; the WSJ.
- RAG to riches: "from something more like the perspective of a friend who just wants to be nice"; Vending-Bench 2 "only get you so far".
- Charts: values read from the PNGs, including the change markers.
- Video: 04:19 "actually made a modest amount of money".

**Could not verify, and sources not read:**

- The WSJ article (paywalled).
- Andon Labs' Vending-Bench 2 page.
- When the procedure prompts and "aggressive prompting" were introduced.
- What the research and procurement agent did beyond its chart label.
- Why phase two's April net worth falls about $1,000 below phase one's Figure 3.
- The phase one memo covers Farmer (2025), which is relevant to framing but concerns phase one. It is not cited here.

**Statements on the collection page or evidence map that these edits contradict** (`written-principles-and-model-behavior`):

- Line 444: "the post reports that good-faith business improved while resistance to manipulation did not." The post does not report that resistance failed to improve. It reports continued vulnerability through incidents, without rates, and says better prompts curbed discounts. The note no longer says "did not".
- Line 101: "In Project Vend's second phase, models, tools and a supervisor agent changed at the same time." Per the chart, they changed one after another over about five months (CRM in late April, Sonnet 4 in late May, CEO in late June, Sonnet 4.5 in late September), with no controlled comparison. Line 444's "the CEO agent was added together with model and tool changes" has the same issue in a milder form.
- Line 101: "prompting the shop agent to check prices and delivery times before quoting was among the most effective changes" is stated as fact. The note now marks it as the authors' judgment ("the most impactful changes"), not measured.
- Line 101 and line 444, the 80% fall in discounts: these should say the post gives no comparison window or counts, and that customers had "begun to tire" of pressing for deals. They are not contradicted, but they lack conditions the note now gives.
- Line 468 (research question 3) still matches the question's title; not renumbered.

project-vend-phase-two	research-1	staggered change timeline from chart (incl. unmentioned procurement agent); chart values; manipulation claim softened to post's words; CEO before/after confounds; authors' judgments labeled


## raising-the-bar-on-swe-bench-verified-with-claude-3-5-sonnet

### Review memo: raising-the-bar-on-swe-bench-verified-with-claude-3-5-sonnet

**Verdict:** ship after fixes made.

**Version of record.** The post "Raising the bar on SWE-bench Verified with Claude 3.5 Sonnet" (Erik Schluntz), now in Anthropic's Engineering section (the /research URL serves the same page), page dated 6 Jan 2025, listed 30 Oct 2024; live page fetched 12 Nov 2026 matches the vault extract. Technical version: the model card addendum (22 Oct 2024), Section 2.2, Table 2 and footnote 2. Also checked: the SWE-bench/experiments repository (Anthropic's submission 20241022_tools_claude-3-5-sonnet-updated: 245/500, with per-repository breakdown). Differences: the post says "beating the previous state-of-the-art model's 45%" and links solverai.com; the addendum says 45.2% "as reported on SWE-bench's leaderboard as of October 22nd" (Gru's figure in the repository; Solver's was 45.4%). The addendum calls the result "pass@1"; the post gives no attempt count. The leaderboard metadata tags Anthropic's submission "attempts: 2+", but the same tag is on nFactorial's submission whose README says pass@1 from a single run, so the tag is unreliable; memo only.

**Blind summary.** (1) Question: what agent let the upgraded Claude 3.5 Sonnet reach 49% on SWE-bench Verified, and what developers should copy. (2) Method: minimal scaffold (prompt, bash tool, string-replace editor), sampling until done or 200k context, built on SWE-Agent; prompt and tool specs printed. (3) Results: 49% vs previous SOTA 45% (another system); old 3.5 Sonnet 33% and Opus 22% in the same scaffold; qualitatively, tool-text error-proofing (absolute paths, str_replace) helped and the model self-corrects more. (4) Limitation: one run, no variance, no ablation; the SOTA comparison mixes model and agent; grading problems (hidden tests, environment). (5) Takeaway: give the model control, keep the scaffold minimal, and design tool interfaces for models with care. Where the note differed: its Scores sentence put the 45% inside "With this scaffold"; it said absolute paths were reported to improve performance (no measurement given); it stated self-correction without the post's "from reviewing attempts"; and it said the result depends on the scaffold "as much as on the model" (the post: scores "can vary significantly").

**Edits made.**

- Summary: 45% marked as another developer's agent.
- Intro: "as much as on the model" replaced with the post's "can vary significantly ... even when using the same underlying AI model".
- Tool error-proofing: removed the implied measured improvement; quoted "the highest reliability"; added that no measurement is given.
- Scores: Claude models in the same scaffold separated from the previous SOTA; the table caption "all using this agent scaffold" noted as holding for the Claude models only.
- New "Conditions" paragraph: attempts not stated in the post; addendum pass@1 49.0% and 45.2% leaderboard SOTA; no variance; repository counts (245/500; Solver 227, Gru 226, models undisclosed); the post's 45% and the addendum's 45.2% may be different systems; which comparison holds the scaffold fixed.
- Behavior: self-correction attributed to "reviewing attempts", no counts.
- Limitations: Anthropic's own run, logs submitted; new paragraph on later work: OpenHands CodeAct v2.1 at 265/500 (53.0%) with the same model a week later; OpenAI's February 2026 audit (138 problems, 59.4% with material issues) and contamination probes of late-2025 models, with the connection to "Hidden tests" marked as the note's and OpenAI's position as a competitor noted.
- RQ4: per-problem results are public; repeated runs would add variance (not renumbered).
- Connections: the addendum figure as pass@1, Haiku 40.6%; added the missing blank line before References.
- References: addendum footnote 2; SWE-bench experiments repository; OpenAI 2026 post.

**Sentence the authors would most object to.** Before: "With this scaffold, the upgraded Claude 3.5 Sonnet scored 49% on SWE-bench Verified, against 45% for the previous state of the art, 33% for the original Claude 3.5 Sonnet and 22% for Claude 3 Opus". After, the sentence most likely to draw objection is "The post's 45% and the addendum's 45.2% may therefore refer to different systems", a hedge on identity rather than a claim of error.

**Skeptic's strongest objection.** The 4-point margin over the previous state of the art is a single self-run, with no variance, against a different company's agent on an undisclosed model, on a benchmark whose own creator later found that many hard problems have tests rejecting correct solutions; the defensible finding is the within-scaffold model upgrade (33% to 49%), not the state-of-the-art claim. The note now gives the conditions, the baseline's identity and the later audit.

**Roles skipped.** Interpretability researcher: no claims about internals; mental-state language ("thinks", "tenacious") is the post's, and the note's "believed it had succeeded" paraphrases the post's scare-quoted "thinks".

**Pre-mortem.** A reader cites "49% vs 45%" as a model-versus-model gap measured in one harness, or cites the tool-text advice as measured effects. Both now addressed.

**Numbers and quotes checked.**

- Intro and terms: 500-problem human-reviewed subset; agent definition; dates (listing 30 Oct 2024, page 6 Jan 2025).
- Agent: "give as much control as possible to the language model itself, and keep the scaffolding minimal", 200k context, SWE-Agent foundation.
- Prompts: "minimal changes to non-tests files", five steps, "Your thinking should be thorough and so it's fine if it's very long.", "not overly long or too detailed", bash tool description items, str_replace rules.
- Tool text: "put a lot of effort into the descriptions and specs", "edited the descriptions to preempt these problems", "much more attention should go into designing tool interfaces for models", "error-proof", "the highest reliability", "one way we improved performance".
- Scores: 49/45/33/22 (post table); caption "all using this agent scaffold"; "No model has yet crossed 50%". Addendum: 49.0% pass@1, 40.6%, 33.4%, 22.2%, 7.2%; footnote 2, 45.2% as of 22 Oct; "dedicated scaffolding and prompting can further improve the results". Repository: 245, 227, 226, 265 resolved of 500.
- Example: 12 steps, RidgeClassifierCV and store_cv_values. Behavior: more than 100 turns; running out of context.
- Challenges: hundreds of turns, more than 100k tokens; install patches applied twice; "applying a bandaid instead of a deeper refactor"; "a little less fair"; Matplotlib and no image viewing.
- OpenAI post: 23 Feb 2026; 138 problems, o3, 64 runs, 59.4%, "reject functionally correct submissions"; models probed GPT-5.2-Chat, Claude Opus 4.5, Gemini 3 Flash Preview.

**Could not verify / not read.** How many runs or attempts Anthropic made (the addendum's "pass@1" is the only statement). Which system the post's 45% denotes (the link is to solverai.com; the repository has Solver 45.4% and Gru 45.2%). The repository also has a Solver (2024-10-28) submission at 250/500 (50.0%), dated two days before the post's listing date, which bears on "No model has yet crossed 50%"; when it appeared on the leaderboard relative to the post's writing is unknown, so it stays out of the note. Composio SWEkit (2024-10-16) metadata names claude-3-5-sonnet-20241022 although it predates that model's release; not used. Found but not read: secondary reports that OpenAI later (July 2026) retracted its SWE-bench Pro recommendation; SWE-bench+ (Aleithan et al., arXiv:2410.06992); "The SWE-Bench Illusion" (arXiv:2506.12286); "Are 'Solved Issues' in SWE-bench Really Solved Correctly?" (arXiv:2503.15223). The OpenAI post's prose was read in full; its contamination transcripts were skimmed.

**Collection page / evidence map.** No statement contradicted. The evidence map (line 31) quotes "edited the descriptions to preempt these problems", which the note still reports; the map does not claim a measured effect.

raising-the-bar-on-swe-bench-verified-with-claude-3-5-sonnet	research-1	Same-scaffold vs previous-SOTA comparisons separated; addendum pass@1 and 45.2% baseline; leaderboard counts; OpenHands 53% and OpenAI 2026 audit added; unmeasured tool-text claims marked


## trustworthy-agents-in-practice

#### trustworthy-agents-in-practice (Anthropic, Trustworthy agents in practice, 2026-04-09, with the NIST/CAISI submission of 2026-03-09)

**Verdict:** ship after fixes made.

**Version of record.** The post as live on 12 November 2026 (text identical to the vault extract of May 2026; the page now credits "Team: Frontier Red Team" under Policy). The companion submission: Anthropic's response to the NIST CAISI RFI, Docket NIST-2025-0035, dated 9 March 2026, read in full from the Anthropic CDN PDF (byte-identical to the vault copy, MD5 d9a85883...). The regulations.gov copy (NIST-2025-0035-0460, per the TPI roundup) could not be retrieved (blocked); not compared.

**Blind summary (written before opening the note).**
1. Purpose: a policy post explaining how Anthropic's August 2025 agent framework (five principles) shows up in product and training decisions, and what industry, standards bodies and government should build.
2. Method: description and examples (Cowork receipts, per-action permissions, Plan Mode, subagents, ambiguity training plus the constitution, layered prompt-injection defenses); no new measurements; one statistic borrowed from Measuring AI agent autonomy.
3. Main points: an agent is model plus harness plus tools plus environment, and safeguards must cover all four; plan-level review over per-step approval; asks for shared benchmarks (NIST), evidence sharing, open standards (MCP donated to the Agentic AI Foundation). The submission adds a "nothing malfunctioned" failure category, three threat vectors drawn from red-teaming rather than incidents, layer-by-layer controls, and policy positions (facilitation over prescription, open standards, agent identity without intermediary tolls).
4. Limitation: self-description by the developer; the cited behavioral evidence is observational, Claude Code only, classifier-labeled; policy positions align with the publisher's interests.
5. Takeaway: agent security is a whole-system property and needs shared infrastructure no single company can build.

Where the note differed: it matched closely. It did not give the cited numbers behind "roughly doubles", did not check the submission's citations (sabotage suites, productivity figure), and kept the competitiveness framing of the policy positions out.

**Edits made.**
- Introduction: post has no named authors; the live page credits the Frontier Red Team.
- Check-in evidence: quoted the post's own framing ("gives a sense of the impact of this training"); added the cited study's Figure 4 numbers (clarification 6.6% minimal to 16.4% high complexity; human interruptions 5.5% to 7.1%; about 500,000 sessions), that complexity and stop reasons were classified by Claude (one reviewer, 98.5% agreement on 201 employee sessions, Table A2), that the data are observational, and the study's own caveat; it does not test the training described.
- Prompt injection: "the post's name for" became "the post defines" (the term is standard, not the post's coinage).
- Submission, model behaviors: quoted exactly what the submission says about Constitutional AI and Constitutional Classifiers, and its description of the sabotage evaluations and SHADE-Arena as "measuring whether models can recognize consequential actions"; added this note's observation that both suites measure covert sabotage capability and whether built-in oversight catches it, not whether a model flags irreversible actions to the user.
- Submission, new bullet "A productivity figure": the submission's "roughly 2-3x productivity gains compared to a year ago" rests on a non-anonymous survey of 132 staff reporting a 50% gain (up from 20%), which the study calls "a 2-3x increase"; the multiple is growth in a self-reported gain, labeled as this note's reading.
- Submission, policy positions: added the competitiveness framing with two exact quotes (Questions 1(d), 4(e)) and the statement that these are positions, not findings.
- Failure-category bullet: added outside context from the Technology Policy Institute docket roundup (over 80 substantive comments; Anthropic and Microsoft both say FISMA/SP 800-61 do not fit an authorized agent causing harm), attributed to TPI.
- Limitations: "A policy document" now notes that training, monitoring and red-teaming descriptions come without results and that the policy asks are the publisher's positions; "Training effects are not isolated" now says the data are observational Claude Code logs and that both the submission and the cited study name product design.
- References: added Measuring AI agent autonomy (Figure 4, Appendix) and the TPI roundup.

**Sentence the authors would most object to.** Before: "As evidence of the effect, the post cites Anthropic's research on agent use..." (stated the borrowed statistic as evidence of the training's effect, stronger than the post's "gives a sense of"). After: "The post says Anthropic's research on agent use "gives a sense of the impact of this training"...", followed by the numbers and the study's caveats. The authors might now object most to this note's observation on the sabotage suites; it is labeled as the note's and rests on the two papers' own designs.

**Skeptic's strongest objection.** Interest: a policy filing by a model developer argues against prescriptive mandates and intermediary fees on agent traffic, for standards it authored (MCP), and in terms of US competitiveness, while supporting its safety claims with its own unreplicated, observational usage data and a misstated productivity figure. The note now equips the reader to judge this: it separates positions from findings, quotes the competitiveness framing, gives the cited numbers with their grader and design, flags the productivity multiple and the mismatch in the sabotage-suite citation, and shows the failure-category point was shared by at least one other filer.

**Roles skipped.**
- Interpretability researcher: no claims about model internals. Last question checked: "Claude might notice", "calibrated to its own uncertainty" are the documents' words, attributed; no change.
- Empirical methodologist: applied per cited result (agent-autonomy Figure 4; How AI is transforming work survey; sabotage suites), since neither document reports measurements of its own.

**Pre-mortem.** A reader cites "Anthropic's training doubled Claude's check-ins on complex tasks" or "Anthropic staff are 2-3x more productive" from this note. Both are now blocked: the first by the study's numbers, design and caveat, the second by the productivity bullet.

**Checked against the sources.**
- Post: five principles, three discussed, definition of an agent, receipts example, four components and "both a source of capability and a potential point of oversight", permissions (always allow / needs approval / block), Plan Mode and "which we find tends to be where users most want to exercise judgment", "one of the harder unsolved problems in agent development", "directly shapes how our models are trained", "raising concerns, seeking clarification, or declining to proceed", "roughly doubles", three ecosystem asks, MCP donation. All exact.
- Constitution: phrase located in "Having broadly good values and judgment", followed by "are generally preferable to unilateral intervention"; preceding passage on independent judgment and cautious options confirmed.
- Measuring agent autonomy: Figure 4 printed labels 5.5/6.6, 5.8/9.5, 5.6/13.1, 7.1/16.4 (rendered from the post's image); caption n = 500k, 95% CI < 0.9%; Appendix Table A2 98.5%.
- Submission: date, docket, Question 1(a) examples and NIST document scoping, "rather than observed incidents", "The failure is identical. The consequences are not.", "what is the scope of damage if it is?", 16.4% and the "We do not want to overstate this" quote, Constitutional AI and Classifiers sentence, "meaningful but incomplete coverage", 5(c) auto-approve "roughly twice", "Oversight has not decreased, it has moved", "no single company's user base is representative", 1(d) "2-3x", competitiveness quotes in 1(d) and 4(e). All exact.
- How AI is transforming work: 132 staff, 20% to 50%, "a 2-3x increase from this time last year", non-anonymous.

**Inconsistencies in the source (memo only).** The submission's footnote 21 dates SHADE-Arena to 2024; it was published in June 2025. The submission's answer to 1(d) states the 2-3x figure as a productivity gain (now in the note because the note reports the figure). The TPI roundup lists Anthropic's filing as answering 1, 1(a), 2, 2(a), 2(c), 4(a), 4(c), 5, 5(c); the PDF also answers 1(d), 1(e), 4(e), 5(a) and 5(b) (the roundup misdescribes its target slightly).

**Outside sources added.** Wallsten and Oh Lam, "Securing AI Agent Systems: Recommendations in the NIST RFI Filings", Technology Policy Institute, 2 June 2026 (read in full; most of its 18 pages are a link list). Used only for the docket count and the shared-position point.

**Not verified / found but not read.** The regulations.gov copy of the filing (blocked). Microsoft's filing (the shared incident-definition point is attributed to TPI, not checked). The August 2025 framework post (already marked not read). Other commentary on the docket (tinyfish, CSA research note, blakecrosley) not read; none appeared to critique Anthropic's filing specifically.

**Contradictions with the collection page or evidence map.** None found. Map line on SHADE-Arena ("Anthropic's NIST submission cites both sabotage suites as showing 'meaningful but incomplete coverage'") stays accurate; the collection reviewer may want to add that the submission describes the suites as measuring recognition of consequential actions, which they do not test. Map lines citing the constitution quote, research question 1, Figure 4 and the "We do not want to overstate this" quote are unchanged and consistent. Research questions not renumbered.

trustworthy-agents-in-practice	research-1	Cited check-in numbers and grader added; submission's sabotage-suite and 2-3x productivity citations checked against sources; policy positions separated from findings; TPI docket roundup added.


## Final check

### Final check: products-agents

Downloads: `scratchpad/dl/products-agents-check/`.

#### Outside sources (all downloaded and read; all confirmed unless noted)

- OSWorld leaderboard, Wayback 20240920070436, Screenshot panel: CRADLE (BAAI) 7.81 and GPT-4 Vision 7.69, both t=1.0, top-p=0.9. Capture 20241031122931: Claude 3.5 Sonnet (50 steps) 22.00 and (15 steps) 14.90, both dated 22 Oct 2024, settings shown as a dash, both linking the October addendum. Post: "7.7% obtained by the next-best AI model". Launch post: "next-best AI system's score of 7.8%"; "scrolling, dragging, zooming ... currently present challenges". Confirmed.
- Model card addendum (CDN PDF): Section 2.1 Table 1 gives 14.9% [11.3, 18.5], 22% [17.8, 26.2], human 72.36%; prompt optimized and steps raised from 15 to 50 together. Section 2.2: 49.0% pass@1; footnote 2: 45.2% as of 22 Oct 2024; 40.6% Haiku; "dedicated scaffolding and prompting can further improve the results". Section 3.1.4 "preliminary reasoning", per-domain CBRN, cyber, autonomy. Confirmed.
- SWE-bench/experiments (raw results.json): Anthropic 20241022_tools_claude-3-5-sonnet-updated 245; 20240924_solver 227; 20240824_gru 226; 20241029_OpenHands-CodeAct-2.1 265. Checked all 29 verified submissions dated before 20241022: none above 227 (20240920_solver 218, honeycomb 203, composio 203). Solver and Gru model_display "Undisclosed". Confirmed.
- OpenAI, "Why SWE-bench Verified no longer measures frontier coding capabilities" (23 Feb 2026, read via Wayback; live page blocks curl): 138 problems o3 did not consistently solve over 64 runs; 59.4% with material issues; "reject functionally correct submissions"; "we have stopped reporting"; "When we created the Verified benchmark"; contamination probes of GPT-5.2-Chat, Claude Opus 4.5, Gemini 3 Flash Preview, each shown reproducing gold-patch or task details. Confirmed.
- Building effective agents, Wayback 20241220072956 (id_ raw) vs live /engineering page: routing aim "to optimize cost and speed" became "to optimize for best performance"; trust quotes, "at scale", "Several companies ... showing confidence in their agents' effectiveness", "can now solve real GitHub issues"; original label "Product", live "Team Engineering"; /research URL still returns 200. Confirmed.
- NIST submission PDF (CDN): Constitutional AI and Classifiers "speaks to the maturity of the underlying training and classifier methods"; sabotage evaluations and SHADE-Arena "measuring whether models can recognize consequential actions and whether monitors can catch them when they do not"; "meaningful but incomplete coverage"; 1(d) "roughly 2-3x productivity gains compared to a year ago" (footnote 16, How AI is transforming work) and "risk ceding competitive ground"; 4(e) "American AI at a competitive disadvantage". Confirmed.
- Measuring AI agent autonomy: Figure 4 printed labels 5.5/6.6, 5.8/9.5, 5.6/13.1, 7.1/16.4; caption n = 500k, 95% CI < 0.9%; "may not be stopping at the right moments"; PDF appendix: one Societal Impacts reviewer, 201 sessions from Anthropic employees, Table A2 goal complexity 98.5%. Trustworthy-agents post: "gives a sense of the impact of this training"; page team Frontier Red Team. How AI is transforming work: 132 surveyed, +20% to +50%, "a 2-3x increase from this time last year", responses not anonymous. Confirmed.
- Wallsten and Oh Lam, TPI (2 June 2026): "Over 80 substantive comments"; Key Takeaways item 10: "Anthropic and Microsoft both say FISMA/SP 800-61 don't fit an authorized agent causing harm". Confirmed.
- Farmer, "Project Vend - The Anthropomorphism Trap" (Substack, 7 July 2025): "identity crisis" implies consciousness or emotional distress vs breakdown in context management or state-tracking; accountability shift to "developers and deployers who chose prompts, tools and boundaries"; "For two days". Confirmed.
- Ilie, Freeman and Troy, "Project Fetch: Phase two" (published 18 Jun 2026): August 2025; Opus 4.1 "Unquestionably, it could not"; chart caption "Claude Opus 4.1 was the most advanced model used by Team Claude"; 361* / 181 minutes, 9:35 avg of 3 trials, range 8:57-10:15, 37.7x and 18.9x; "poorly controlled"; "Updated Jun 18: Corrected the date". Confirmed.
- Claude Opus 4 / Sonnet 4 system card, Section 7.3.3.5: quote exact (Opus 4 run at 1.25; Sonnet 4 best 0.35). **Corrected**: the section is on p. 114 only (p. 113 ends with 7.3.3.4); note said "pp. 113-114" in body and reference, now "p. 114".
- Irregular announcement (19 June 2025): "a research collaboration between Irregular (formerly Pattern Labs) and Anthropic"; RAND report "co-authored by Irregular CEO, Dan Lahav". Confirmed.
- LessWrong, "Private AI clouds are the future of inference" (perfectfwd, 2025-12-15, via GraphQL): cites the Anthropic/Pattern Labs paper; weaker threat model than E2EE, trust in provider, hardware manufacturer; reproducible builds; abuse-monitoring escape hatches; physical attacks excluded; under $1,000 of commercial interposer hardware broke NVIDIA CC, SEV-SNP, SGX. Confirmed.

#### Spot-checks

1. Project Fetch Mann-Whitney reconstruction: I read Figure 3 left panel myself (Claude-less 10 points, Claude 9 points; means 20.21 and 18.52 match the legends). Two-sided asymptotic test with continuity correction: U = 84, p = 0.00167; pooled-SD d = 2.14. Confirms the note. Table 1 rows (11/7, 165*/64, 154/35, 15/40, 20/5, 27/42, DNF/83, did not start/DNF) and totals 392/193 also confirmed.
2. Project Vend phase one Figure 3 readings (1,000 on 13 Mar; ~845 end of March; ~900 mid-April; low ~751 around 15 Apr; ~778 on 19 Apr): confirmed from the PNG.
3. Phase two chart markers: CRM ~27 Apr, Sonnet 4 ~26 May, Seymour Cash ~24 Jun, Clothius ~16 Jul, SF2 ~29 Jul, NYC ~6 Aug, LON ~26 Aug, Research/procurement agent (fixed hallucinated prices) ~15 Sep, Sonnet 4.5 ~29 Sep. Net worth below zero ~18 Apr, low ~-2,500 around 1 Aug, back above zero early October, ~2,100 late Nov. Weekly chart: from mid-July, 2 of 19 weeks negative. All confirmed. Quotes "got a lot better at good-faith business interactions", "a mark for some of the more adversarial testers", "the most impactful changes", "begun to tire", "seem to have stabilized and, eventually, improved its business performance", "a modified version of Claude" confirmed; "modest amount of money" at 04:19 confirmed in the vault transcript.
4. 14.9% / 22% conditions: confirmed (see addendum above).
5. SWE-bench leaderboard counts and "highest before 22 October": confirmed (see above).

#### Consistency edits

Evidence map (`written-principles-and-model-behavior.md`):

- ~line 101. Before: "In Project Vend's second phase, models, tools and a supervisor agent changed at the same time. After the CEO agent was added (...), discounts fell by about 80% and items given away were cut in half, but". After: "... changed one after another between late April and late September 2025 (read from the chart's markers), with no controlled comparison. After the CEO agent was added (...), discounts fell by about 80% and items given away were cut in half, before-and-after figures with no stated window or counts, at a time when customers had "begun to tire" of pressing for deals; but".
- ~line 101. Before: "prompting the shop agent to check prices and delivery times before quoting was among the most effective changes, and "more aggressive prompting" eventually curbed unwise discounts". After: "the authors count prompting ... among "the most impactful changes", and say better prompts curbed unwise discounts (...); these are their judgments, with no measurement that isolates either change." (In the post "more aggressive prompting" refers to the CEO's rambling, not to discounts.)
- ~line 222. Before: "cites both sabotage suites as showing "meaningful but incomplete coverage."" After: adds "and describes them as "measuring whether models can recognize consequential actions", which neither suite tests (the trustworthy-agents note's reading)."
- ~line 444. Before: "the post reports that good-faith business improved while resistance to manipulation did not. Discounts did fall by about 80% after the CEO was added, while models and tools also changed. Varied: ...; the CEO agent was added together with model and tool changes." After: "the post says the agent "got a lot better at good-faith business interactions" but that its "eagerness to please" still made it "a mark for some of the more adversarial testers", reporting manipulation through incidents rather than rates. Discounts did fall by about 80% after the CEO was added, in the same months as model and tool changes. Varied: ...; the CEO agent was added a month after a model upgrade and two months after a new tool, with no controlled comparison."
- Autonomy study as evidence of training: no map sentence makes that claim (lines 54, 224, 402 checked); no edit.
- Research-question citations: line 73 (Trustworthy agents, question 1) and line 468 (Project Vend phase two, question 3) match the notes' questions.

Collection page (`anthropic-research.md`, by-year list; this batch has no thread section):

- "(Product, 2024-12-19)" for Building effective agents became "(Product, 2024-12-19; now listed under Engineering)". Same for Raising the bar on SWE-bench Verified ("(Product, 2024-10-30; now listed under Engineering)"); its live page also shows "Team Engineering".

Note edits: project-fetch, card page "pp. 113-114" to "p. 114" (two places); raising-the-bar, dropped a repeated "therefore" in consecutive sentences.

#### Style and tests

No em-dashes in added prose; no banned words (whole-word search; the hits are inside quotations or "just before"). Headings have blank lines; no nested lists. test_search: 471 articles, 0 failures. test_parity: 1518 queries, 0 differ. checks.py: CHECKS OK (its one em-dash warning is in claude-mythos-preview-system-card.md, outside this batch).

#### Ledger lines (pages changed that are not this thread's notes)

written-principles-and-model-behavior	research-1	products-agents check: Vend phase-two changes staggered (chart markers), 80% figure conditions, "most impactful" as authors' judgment, manipulation wording from the post; NIST submission's description of sabotage suites flagged
anthropic-research	research-1	products-agents check: Building effective agents and SWE-bench post labels note the move to Engineering


