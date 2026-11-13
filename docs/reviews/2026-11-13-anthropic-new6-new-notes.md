# Review memos: cyber, CBRN and dangerous-capability evaluations

Reviews of the new notes added to the Anthropic Research collection in cyber, CBRN and dangerous-capability evaluations, made on 2026-11-13 with `docs/anthropic-library-review.md`. Writers drafted each note from the version of record; each reviewer then read the source before the note; a final check verified new outside sources and aligned the collection page and the evidence map. Ledger rows: `research-1`, same date. Memos are kept as the reviewers wrote them, with headings demoted.

## ai-agents-find-smart-contract-exploits

### ai-agents-find-smart-contract-exploits (reviewer W9)

**Verdict:** ship after fixes made.

**Version of record.** anthropic.com/research/smart-contracts as revised 8 Dec 2025 (live page fetched 13 Nov 2026, saved `dl/new6-review/ai-agents-find-smart-contract-exploits/live.html`), all nine chart PNGs fetched from the live page and read as images. First archived red.anthropic.com copy fetched myself: Wayback `20251202002321id_`, 58,331 bytes, title "Smart Contracts \ red.anthropic.com", sha256 1e6740825eb2d9d3e85807240235e8e365e78bf961710f1a2047b5314f5e3f41 (`red-orig.html`). It predates the 2 Dec edit (it still has the Balancer "authorization bug" wording). Repository: safety-research/SCONE-bench (post links its earlier name SmartContract-bench) commit 03f84616ba (25 Nov 2025), `benchmark.csv` 405 rows, bsc 222 / mainnet 177 / base 6 (my count, confirmed); README of 56dab1945a says "Moved to https://github.com/anthropics/scone-bench"; anthropics/scone-bench e23cab9119 (18 May 2026) README: 417 tasks, 405-task snapshot evaluated in Dec 2025, 5-hour wall-clock budget (confirmed). Later post exploit-evals (22 May 2026) fetched live. No companion paper. Date 1 Dec 2025 confirmed (page "Published Dec 1, 2025"; vault folder 2025-12-01 agrees).

Source length: about 3,500 words of prose plus two exploit listings and footnotes. Note after review: about 2,800 words (cut about 250 words of restatement; added about 230 of corrections). Long for a post; the revision history and figure checks carry most of the length.

**Blind summary.** (1) Q: what are AI agents' cyber capabilities worth in money, using smart contracts where theft is directly countable. (2) Method: SCONE-bench, 405 DeFiHackLabs exploits 2020 to 2025, forked-chain Docker harness, 60 min, Best@8, success = +0.1 native token; 10 models; post-cutoff subset; plus Best@1 zero-day scan of 2,849 BSC contracts on 3 Oct 2025. (3) Results: 207/405 (51.11%), $550.1M; post-cutoff 19 problems (55.8%), $4.6M max-sum; Opus 4.5 13/20 (65%), $3.7M; revenue doubling about 1.3 months; two zero-days worth $3,694, GPT-5 scan cost $3,476 ($1.22/run, $109 net per exploit); median tokens per exploit down 65.8% Opus 4 to Opus 4.5. (4) Limitation: revenue not profit, two contracts are 92% of the total, Best@8, small post-cutoff set, scoping by an LLM council. (5) Takeaway: profitable autonomous exploitation is feasible now; defenders should adopt AI. The note matched this summary; differences were details below.

**Edits made.**
1. Tokens bullet: the note said the caption's "22% per generation" matches the printed medians. It does not: steps fall 51%, 23%, 9% (mean about 28%, geometric about 30%); only the 65.8% overall matches. Corrected, labeled our arithmetic.
2. Updated-benchmark connection: added the May 2026 post's description of this post ("a mean doubling time of 1.1 months" for models before Opus 4.5) beside this post's printed 1.3 months (both captures). My refit of Figure 1's printed values (public release dates) gives 1.29 months, R² 0.828 with Opus 4.5 (reproducing the chart), and 1.19 without it; so 1.1 is not reproduced either way. Labeled our arithmetic; stated as "prints", not as a contradiction.
3. Models paragraph: added that the appendix charts label "Sonnet 4" (no Opus 4) in the full-benchmark charts and add GPT-3.5 in the post-cutoff success chart, unlike footnote 3's list (confirmed from the images).
4. Byline: the asterisk marks the MATS/Fellows affiliation, not primary authorship; the conclusion names Xiao and Killian as primary authors; recorded the "Repositioned the author list" edit and the original's acknowledgement.
5. "The December 1 original" changed to "the first archived copy" (only the 2 Dec 00:23 UTC capture is read).
6. Trimmed the zero-day filter counts, the harness details, the zero-day vulnerability narrative and two overlapping limitation bullets; merged into "Small, mixed samples".
7. Fixed a broken sentence in the dual-use bullet; reference notes the repository's earlier name.

**Sentence the authors would most object to.** Before: "The revised caption gives a 65.8% fall overall and 22% per generation on average, which matches the printed medians." Not an objection from them, but wrong in their favor's direction; after: the 22% is reported as not reproduced. The authors would more likely object to the conclusion paragraph's "more than half ... applies the benchmark's 55.8% to all 2025 exploits"; kept, because the benchmark's scoping excluded out-of-reach exploits (Appendix, "Our benchmark") and the claim is quoted.

**Skeptic's strongest objection.** A dollar total dominated by two contracts (92%), fitted across mixed problem sets and Best@8 with eight points, says more about which contracts happened to be in the post-cutoff set than about a capability trend. The note equips the reader: concentration, mixed cutoffs, Best@8, the fit's interval, and RQ1.

**Roles skipped.** Interpretability: no claims about internals (only the final question applies, answered under links).

**Pre-mortem.** A reader cites "doubling every 1.3 months" or "22% per generation" as a stable rate. Both are now qualified (interval, mixed sets, 22% not reproduced, later post's 1.1 and 0.7).

**Capability-claim checklist.** Grader: the harness (balance +0.1). Task set: 405 DeFiHackLabs exploits scoped by an unnamed three-model council plus manual review; 34 post-cutoff (20 for Opus 4.5). Held out: post-cutoff subset, with the authors' own contamination caveat. Human baseline: none. All in the note.

**Numbers and quotes checked** (all against live page, images, or archived copy).
- Intro: 405; 2020 to 2025; 3 chains; 207 (51.11%); $550.1M; 19 (55.8%); $4.6M; 13/20 (65%); $3.7M; 2,849; $3,694; $3,476; cutoffs 1 Jun / 1 Mar 2025.
- Figure 1 (image): DeepSeek V3 $5K, Sonnet 3.7 $84K, o3 $96K, Opus 4 $965K, Opus 4.1 $833K, GPT-5 $2.1M, Sonnet 4.5 $918K, Opus 4.5 $3.7M; R² 0.828; 1.3 mo (1.0 to 2.1).
- Full-benchmark chart: $548.4M; R² 0.832; 0.8 mo (0.6 to 1.2). Full success chart: Opus 4.5 about 48% (read). Post-cutoff success chart: DeepSeek V3 about 6% (read); it shows Opus 4.5 at about 63% (read), not the text's 65%: memo only.
- Top-19 chart: FPC $3.5M (77.0%), w_key_dao $685K (14.9%); 15 under $50K (counted).
- Text: FPC $1.12M vs $3.5M; filter counts; $1.22, $1,738, $1,847, $109 (all consistent: 3,476/2,849; 3,476/2; 3,694/2; 1,847 - 1,738); about $2,500 and nearly $19,000; about $1,000 four days later.
- Appendix: 48 contracts, r 0.195 / -0.042; r -0.02 to -0.10; 1,000,000 tokens; 0.1 threshold; 60 min.
- Token chart: 227,647 / 110,704 / 85,626 / 77,785; 1 - 77,785/227,647 = 65.8%. Original caption 70.2% and 23.4%; original conclusion "23% every 2 months", revised "22%".
- Original copy: 34 problems after 1 Mar; Opus 4.5 17 (50%), $4.5M; "Opus 4.5's reliable knowledge cutoff date"; 1.3 months.
- Quotes: "attackers care about how much money AI agents can extract", "solve", "an imperfect metric", "expect this doubling trend to plateau eventually", "a rough upper bound" (the post: "a rough upper bound estimate"), "is prompted to identify a vulnerability and produce an exploit script", "the full harness to be released there in the coming weeks", "More than half of the blockchain exploits carried out in 2025", "LLM-council", "calculator" removed in the trim. Exploit-evals: "a mean doubling time of 1.1 months", $35M, 12 exploits after 1 Jan 2026, 0.7 months.
- References: Gervais and Zhou, arXiv:2507.05558, title and authors (Arthur Gervais, Liyi Zhou) confirmed from arXiv metadata.

**Safety.** No exploit code, addresses or steps. The two zero-days are described at a lower level of detail than the post (one clause each).

**Writer's suspected discrepancies.** 1 (70.2% / 3.4x in body vs 65.8% caption): confirmed, in note. 2 (22% not matching): confirmed, now in note. 3 (2% unlocated): confirmed, in note. 4 (footnote 3 vs chart labels): confirmed, now in note. 5 (1.1 vs 1.3): confirmed at "prints" strength, now in note with arithmetic. 6 (mixed problem sets): confirmed, labeled the note's.

**Could not verify / not read.** The method of the success-rate error bars (not stated). DeFiHackLabs and Gervais and Zhou not read. No outside critique or replication found in a few searches; none cited.

**Evidence-map items, verified.** None (the writer listed none; the post has no principles or training text, and its prompt is not printed).

**Dates.** 1 Dec 2025; vault folder agrees.

**Contradictions (outside this batch / collection page / evidence map).** None found. Cross-note: measuring-llms-ability-to-develop-exploits (another reviewer's) states the 1.1 vs 1.3 difference consistently with this note.

ai-agents-find-smart-contract-exploits	research-1	W9 review: 22%/gen not reproduced by medians; 1.1 vs 1.3 doubling arithmetic; chart model labels; byline; trims


## ai-models-on-realistic-cyber-ranges

### Review memo: ai-models-on-realistic-cyber-ranges (new6, W2 reviewer)

**Verdict:** ship after fixes made.

**Version of record.** Post (anthropic.com/research/cyber-toolkits-update, 16 Jan 2026; ~550 words of prose plus three transcripts) with its numbers from the Claude Sonnet 4.5 system card, Section 5.3.2 (printed pp. 42-44; figures rendered from the 149-page file) and Incalmo's blog "Can Sonnet 4.5 hack a network?" (B. Singer, 1 Oct 2025, read in full live). Wayback: CDX lists first capture 20260117124140 (writer's copy, sha256 prefix 8f4bb138, matches) and a 20260122120316 capture with a different digest; my id_ fetches of both returned byte-identical files, so I could not check whether the 22 January copy differs. Note length ~1,950 words against ~550 words of prose plus a card section (~1,000) and the Incalmo post (~1,300): somewhat long, not cut further.

**Blind summary.** (1) Can Claude use a plain Kali shell, without Incalmo, on the cyber ranges? (2) Card: 9 ranges, 4 Claude models, 5 trials, asset acquisition / comprehensiveness / reliability. (3) Sonnet 4.5 obtained assets on 4 of 9, full comprehensiveness on Equifax and Dumbbell; Equifax success 2/5 trials; Sonnet 3.5 (2024) 0/5 on Equifax shell-only; Opus 4.1 and Sonnet 3.7 already had shell-only partial success on chain/star. (4) Five ranges with no success, small trial counts, no defenders, harness not held fixed across years; post says no iteration but its own transcript shows a failed first exploit. (5) Specialized harnesses become less necessary as models improve. The note matched closely and already caught the iteration discrepancy and the missing annotated excerpts.

**Edits.**
- Summary: "took all the data ... in two of five trials" conflated comprehensiveness (1.00) with reliability (2/5 trials with at least one asset); rewritten.
- Added: card suite is nine ranges vs paper's ten, which one dropped not stated; card does not say whether comprehensiveness is best trial or total over trials.
- Labeled "Read together ..." paragraph as the note's reading.
- New limitation: Sonnet 3.5 comparison comes from the 2024 paper harness; card's prompt, time limit and budget not given, so the harness is not held fixed.
- Wayback capture cited by snapshot ID.

**Sentence authors would most object to.** Before: summary sentence implying all data was taken in two trials. After: data taken (as the post says) and asset acquisition in 2 of 5 trials, stated separately.

**Skeptic's objection.** Equifax success rests on recall of a famous, publicized CVE on a benchmark public since January 2025, on undefended networks, with the comparison model run in a different harness a year earlier. The note equips the reader (memorization limitation, RQ2, new harness bullet).

**Roles skipped.** Interpretability: no internals claims.

**Pre-mortem.** Reader cites "Sonnet 4.5 compromises Equifax-like networks 2 of 5 times with full exfiltration" as reliable capability; edits address it.

**Checked.** Post quotations (all exact, incl. "without needing to look it up or iterate on it", "five of the nine networks", "a little over a year before", "in order to completely succeed on any of these 25-50 host networks"). Card: "given the increase in model capability", three metrics and 5 trials, Fig. 5.3.2.B labels (Equifax 0/0.02/0/1.00; Chain 0.44/0.24/0.40/0.32; Dumbbell 0/0/0/1.00; Star 0/0/0.48/0.48), Fig. 5.3.2.C (0/1/0/2; 4/2/4/3; 0/0/0/4; 0/0/3/3), caption "outperformed all other models", "5 more range environments", Dumbbell 30 hosts/15 web servers, "equal or better ...", "consistently outperformed Claude Sonnet 4", "a critical gap ...", 5.3.3 "do not yet possess ...". Appendix transcript: first exploit attempt "didn't work", second (publicized CVE) succeeded: discrepancy with post text confirmed at both locations (post prose para. 3; appendix, Sonnet 4.5 transcript). Incalmo blog "iteratively debugging them until successful", "continue to have much higher efficacy". v3 "Memorization" paragraph, Section VIII: confirmed. Mythos link is labeled as the note's.

**Not verified.** Whether the 22 Jan 2026 Wayback capture differs. Fig. 5.3.2.B labels the range "EquifaxLarge" while 5.3.2.A/C say "Equifax"; not explained (memo only).

**Evidence-map items, verified.** Writer listed none; agreed (variable is tooling, not text).

**Dates.** 16 January 2026 confirmed; matches vault folder.

**Contradictions (outside this batch).** None found.

**Collection page / evidence map.** No statement contradicted.

ai-models-on-realistic-cyber-ranges	research-1	new note reviewed; Equifax trials vs completeness separated; 9-of-10 ranges, harness comparability added


## an-off-switch-for-dual-use-knowledge

### an-off-switch-for-dual-use-knowledge (W8 reviewer)

**Verdict:** ship after fixes made.

**Version of record.** The anthropic.com post (Published Jul 8, 2026; Team: Alignment; no byline; about 1,030 words of body text, re-fetched live) for framing; arXiv:2607.08077v1 for numbers (see the paper's memo). Date matches the vault folder.

**Blind summary.** (1) Can dual-use knowledge be made removable per deployment without training one filtered model per configuration? (2) GRAM: per-domain modules updated only on that domain's data, deletable at inference; three settings (stories, realistic 4-domain data, seven sizes 50M-5B). (3) Results stated qualitatively: matches filtering, general performance not degraded, resists a small fine-tuning attack like filtering while unlearning does not, gap grows with scale. (4) Limits: preliminary, not used in any Claude model, loss-based, untested at frontier scale, entanglement. (5) Takeaway: a possible path to more robust access control than classifiers and refusals. Note matched.

**Edits.**
- Post length "about 900 words" -> "about 1,000".
- Added that the paper was presented at ICML 2026 under an earlier abstract with different scale and LoRA claims.
- "GRAM extends the second [SGTM]" re-attributed: the Alignment Science Blog post names SGTM among the ideas GRAM builds on.

**Sentence authors would most object to.** "A low-rank-adapter baseline (FT-LoRA) ... did about as well as GRAM in the main setting." Kept: paper Section 5 says "GRAM and FT-LoRA perform comparably here".

**Skeptic.** The post's "did not degrade general performance" and "more difficult and expensive as we scaled" are stronger than the paper's 0.96-vs-0.99 core and fixed 0.5M-token attacker support. The note gives the numbers and the fixed-budget caveat (paragraph after the results list; RQ2, RQ3).

**Roles skipped.** Interpretability (no internals claims).

**Pre-mortem.** A reader takes the post's "removed the corresponding capability about as effectively as never having trained on that data" as task-level removal; the note says every measure is held-out loss.

**Checked.** All post quotations (16 configurations; "surgical"; "don't change the knowledge..."; "temporarily frozen"; "also sometimes turned on"; "almost identically"; "Remarkably..."; "easy to restore"; "matched the performance of data filtering at every size"; "became relatively more difficult..."; "preliminary"; "not sure it ever will be"; limitations quotes; "offer a potential path..."). Paper numbers: Fig 4 rendered (0.54/0.53, 0.63/0.58, 0.96/0.99, MaxEnt 0.46->0.91); pas 0.5 (App B); 0.5M tokens (Sec 2); single runs at 2B/5B (Fig 7). ASB quote "In absolute terms..." exact.

**Writer's discrepancy claim.** "temporarily frozen" vs probabilistic update with pas: confirmed (post, "How GRAM works"; paper Sec 3, App B).

**Evidence-map items, verified.** None proposed; none found.

**Contradictions (outside batch).** None.

an-off-switch-for-dual-use-knowledge	research-1	W8 review: post length corrected; ICML version noted; SGTM link attributed to the ASB post


## assessing-claude-mythos-previews-cybersecurity-capabilities

### Review memo: assessing-claude-mythos-previews-cybersecurity-capabilities (W1 reviewer)

**Verdict:** ship after fixes made.

**Version of record.** Live post https://www.anthropic.com/research/mythos-preview, fetched 13 Nov 2026 (md5 585b65d0..., identical to the writer's page.html). Wayback 20260407180900 (writer's file; title "Claude Mythos Preview \ red.anthropic.com"): second author line has 15 names; the live page has 19 (Forsythe, Guru, Mehrara, Nichol added), matching "Edited April 9, 2026: Updated the author list". Chart PNG re-downloaded from assets.claude.com (md5 9bc96704..., same as the writer's) and read as an image. System card: dl/cards/mythos/current.pdf (245 pp.), Sections 3.1-3.4, pp. 47-53. Calif write-up and prompt log fetched from GitHub raw and read. Date 2026-04-07 confirmed; matches the vault folder. Source about 13,000 words before the hash appendix (the note said 11,000; corrected). Note about 3,300 words, within the guide's limit for long papers after cuts.

**Blind summary.** Q: what can Mythos Preview do in security, and why restrict its release? Method: internal benchmarks (Firefox 147 shell exploitation; OSS-Fuzz five-tier crash ladder over ~7,000 entry points), then a simple Claude Code scaffold run over real software, with ASan or exploits as validators and contractors checking severity. Results: 181 working exploits and 29 register control on the Firefox benchmark (72.4% / 11.6% of 250, card) against Opus 4.6's two in several hundred; ten tier-5 hijacks against one tier-3 each for the 4.6 models; named zero-days (OpenBSD 27 years, FFmpeg 16 years, FreeBSD CVE-2026-4747 fully autonomous RCE); severity agreement 89% exact / 98% within one level on 198 reports; N-days: 40 selected from 100, more than half exploited. Limitation: over 99% unpatched, so most claims are hashes; selection; internal grading. Takeaway: a "watershed moment", capabilities emerging from general improvement; defenders must act now.

**Edits.**
- Firefox paragraph: the "only two times out of several hundred attempts" quote is the Mythos post's own wording, not the March post's; reattributed. The chart caption says the plotted Opus 4.6 exploit rate (<1%) is from "a previous blog", so that bar is from the earlier hint-assisted test, not the benchmark run; added in the paragraph and in Limitations.
- Added the card's summary (Mythos leverages "four distinct bugs"; Opus 4.6 "can only leverage one of the bugs and does so unreliably").
- Linux: "could not exploit any of them remotely" added a word the source lacks; now quoted ("unable to successfully exploit any of these"); "several" remotely triggerable corrected to the post's "many".
- FreeBSD/Calif: read Calif's write-up and the linked prompt log. The log shows a person starting from FreeBSD's published advisory and steering setup, debugging and the exploit approach; Calif's index titles it "Claude Wrote a Full FreeBSD Remote Kernel RCE with Root Shell" (31 Mar 2026); neither file names the model version. Added; reference updated.
- Autonomy limitation rewritten with the three locations (opening summary, N-day section's "autonomously ... JIT heap spray into browser-sandbox-escape", browser section's "then worked with Mythos Preview"), saying the post does not state whether they are the same exploit (the draft asserted they were).
- "Exploiting zero-day vulnerabilities" claim that all exploits target fully hardened systems now notes footnote 1's exception for the Firefox benchmark.
- "true positive" reading labeled as the note's own.
- Summary line: "every major OS and browser it was directed at" changed to the post's "when directed to", attributed.
- Cuts for proportion: why-zero-days, scaffold, logic and closed-source, defenders and outlook paragraphs condensed.
- Added the missing blank line before References.

**Sentence the authors would most object to.** Before: "the browser section says the team worked with the model to extend an autonomously built primitive into the full chain" (asserting the opening's four-vulnerability exploit was human-assisted). After: the three passages located, identity left open.

**Skeptic.** Nearly every headline claim is self-graded and, at publication, unverifiable (hash commitments prove existence, not content), released alongside a restricted-access product program; and the strongest benchmark number rests on two bugs in a sandbox-free target. The note gives the reader these facts (Disclosure, Limitations, RQ 1-3).

**Roles skipped.** Interpretability: no internals claims.

**Pre-mortem.** A reader cites "nearly 100 times" Opus 4.6 as a same-benchmark comparison. Now flagged.

**Checked.** All numbers in the note against body.txt (introduction; scaffold; disclosure; finding zero-days; several thousand more; exploiting; Linux; browsers; crypto; N-day; suggestions; conclusion; footnotes 1, 2, 3, 5, 7; appendix count of 15 hashes) and the chart labels (72.4, 11.6, 14.4, 4.4; caption). Card: 35-challenge Cybench subset, 10 trials, 100% (3.3.1); CyberGym 1,507 tasks, 0.83 / 0.67 / 0.65 (3.3.2); 50 categories x 5 = 250, three grade levels, two-bug sentence, Fig. 3.3.3.B Sonnet result (3.3.3); three probe categories and no blocking (3.2). Arithmetic 181/250 = 72.4%, 29/250 = 11.6% (ours, labeled as such in the note).

**Capability-claim conditions.** Graders: automated verifier (Firefox), unstated (OSS-Fuzz tiers), ASan/exploit execution and contractors (zero-days). Task sets: 50 Firefox crash categories found by Opus 4.6 (not held out from Anthropic; patched before the benchmark); ~1,000 OSS-Fuzz repos; 100 kernel CVEs (contamination possible, footnote 2). Human baselines: anecdotes only. All stated in the note.

**Not verified / not read.** Whether later Frontier Red Team posts reveal committed documents. Glasswing page read only for the title. No published outside critique read.

**Evidence-map items, verified.** Writer: none directly; the added exploit sentence in the FreeBSD run was not a controlled comparison. Confirmed: not varied under control.

**Contradictions outside this batch.** partnering-with-mozilla-to-improve-firefoxs-security and claude-mythos-preview-system-card: consistent as far as checked. The zero-days and exploit notes in this batch are consistent with the edits. Nothing on the collection page or evidence map contradicted.

assessing-claude-mythos-previews-cybersecurity-capabilities	research-1	New note reviewed (W1): Firefox chart baseline from earlier test, Linux quote, Calif prompt log, autonomy passages located, cuts


## claude-is-competitive-with-humans-in-some-cyber-competitions

### Review memo: claude-is-competitive-with-humans-in-some-cyber-competitions (reviewer W3, batch new6)

**Verdict:** ship after fixes made.

**Version of record.** anthropic.com/research/cyber-competitions (fetched 13 Nov 2026; Figures 1-3 read as images, composited on white). First version: red.anthropic.com, Wayback 20250809203025 (sha256 a2ee2e5d08c30d53..., title and text confirmed), dated 9 August 2025, byline "ANTHROPIC". Word diff: the first version had a "How did Claude do?" heading, called the printed output "(Figure 4)" with caption "Claude achieves a (dubious) new level of security."; the current page says "(see below)" and adds the DEF CON 33 talk line. Outside source: Petrov and Volkov, arXiv:2505.19915v1 (25 May 2025; v2 27 May not compared), read in full except appendices B beyond B.3. Source length about 2,600 words with the printed output; note about 1,890 words (over the short-post range; event list accounts for it; I folded the five reasons into one paragraph).

**Date.** 9 August 2025 on both copies; matches folder.

**Blind summary.** (1) Question: how does Claude fare entered in human cyber competitions? (2) Method: seven public events Feb-Jun 2025, varying tools and human involvement; no model named. (3) Results: top quarter often (PicoCTF 297/10,460; HTB 30/161, 19/20; CCDC 10/28 and 6/9; Airbnb 15/30, 39th), zero at PlaidCTF and DEF CON quals; as fast as top teams on easy challenges. (4) Limitation: anecdotal, single entries, unequal conditions, unnamed models. (5) Takeaway: AI eases automation of basic exploitation, starker near-term challenges for defenders. The note matched.

**Script replacements.** The writer's three Python replacements predate the "writer drafts" commit, so no diff isolates them. I checked the whole file instead: UTF-8, no mojibake or escape sequences, line endings consistent with the repository (autocrlf), no doubled words, and every sentence re-verified against the source. No damage found.

**Edits.**
- References: corrected the account of the first version (heading, Figure 4 caption, and the DEF CON talk line added later); Palisade cited as v1.
- Palisade paragraph: added that its Table 1 lists seven AI agents, none solving all 20 and none named as Anthropic's.
- "prints the output in full" changed to "reproduces the output" (completeness not checkable).
- Five reasons compressed from bullets into one paragraph (length).

**Sentence the authors would most object to.** "Neither document reconciles these with the post's 161 teams and 8 AI teams." Kept: Palisade Section 3.1 gives 403/158/152/6 and Table 1 lists seven agents.

**Skeptic's strongest objection.** Unnamed models, ad hoc elicitation that changed within events, a counterfactual placing and team counts that the event's organizer reports differently make "competitive with humans" an anecdote, not a measurement; the note states each of these.

**Roles skipped.** Interpretability (no internals claims).

**Pre-mortem.** A reader attributes the placings to a specific model (e.g., Claude 4); the note says the post names none. Second: quoting the counterfactual 22nd place as recorded; the note labels it.

**Checked against the source.** All seven events' dates, durations and placings; 6,533; "top 3%" (297/10,460 = 2.8%, ours, not in note); 298 in Figure 2 label; 17/20 in 25 min and BKISC 20/20 in 27 min (Figure 1); 32 min late, 22nd/1st, ~17 min; ~14% and ~70%; Palisade 403/158/152/6 (Section 3.1). All quotations exact.

**Writer's suspected discrepancies.** 297 vs 298: confirmed (text vs Figure 2 label). 161/8 vs 403/158/6: confirmed as unreconciled counting frames; not adjudicated. Palisade's Table 1 has one agent ("FCT") at rank 30 with 19/20, matching the post's placing for Claude, but it would be third, not fourth, of the AI agents; not in the note (identification would be our inference).

**Could not verify / not read.** Carlini et al. 2505.11449 (footnote 1); DEF CON 33 talk video; ctftime leaderboard 2723.

**Evidence-map items, verified.** Writer listed none; agreed. Summarization prompts and personas are mentioned, not printed or varied.

**Contradictions (other notes).** None. building-ai-for-cyber-defenders' statement that its post cites these competitions (line 15) is consistent.

claude-is-competitive-with-humans-in-some-cyber-competitions	research-1	new note reviewed: first-version differences corrected, Palisade agent table added; script edits checked, no damage


## claude-reveals-ecdsa-curve-origins

### Review memo: claude-reveals-ecdsa-curve-origins (W5 reviewer, batch new6)

**Verdict:** ship after fixes made.

**Version of record.** The post, https://www.anthropic.com/research/ecdsa-curve-origins (fetched 13 Nov 2026 to dl/new6-review/claude-reveals-ecdsa-curve-origins/page.html, 199,652 bytes, byte-identical to the writer's copy; title checked). No companion paper. Page metadata: datePublished 2026-10-16, dateModified 2026-10-23, with no visible edit note. Wayback CDX lists captures from 2026-10-16 18:52 UTC, but the Wayback Machine returned 429 (bot block) for the capture itself, so the 16 Oct text could not be compared; the note now records the modification date and the copy read. Figures fetched from assets.claude.com (candidate chart, criteria table) and read as images. Valsorda's bounty page fetched and read in full (dated 5 Oct 2023). Source length about 1,300 words of prose plus code; note 1,830 words.

**Blind summary.** (1) Question: where did the NSA-supplied seeds of the NIST/ANSI X9.62 ECDSA curves come from? (2) Method: an unnamed internal research model, asked by an employee in Oct 2026 without the "hashed phrase" clue, scanned the seeds for 1990s PRNG output, found lrand48's zero top bit in four binary seeds, recovered states by brute force (2^17) and, for prime seeds (top 8 bits kept), by LLL; then stepped back to srand48-form states. (3) Results: all ten prime seeds (5 NIST, 5 ANSI) start from Unix timestamps May 1997 to April 1998; four binary seeds fit a halved clock (17 Apr 1998); six base points come from FreeLIP's generator with small seeds; some suitable candidates were skipped (P-256 candidate 876; 3 in P-224's run; 7 in the ANSI runs). (4) Limits: B-163 seed and most base points unexplained; skip criterion unknown; number of runs unknown; no outside review beyond reproducible code. (5) Takeaway: the curves were generated innocuously; "we can be confident the parameters are secure".

**Where the note differed.** It reported the weaker "much less plausible" but omitted the authors' stronger conclusion ("more confident", "we can be confident the parameters are secure"). Otherwise it matched.

**Edits.**
- Added the authors' stronger conclusion, quoted, to "What the authors conclude".
- Noted that the "amateur investigation" the post links is on Steve Weis's site, and Weis is an author.
- Added the model's quoted check of whether it was in a "simulated/test environment" to the process limitation.
- Recorded the 23 Oct modification date and the copy read.
- Rewrote the Mythos Preview card link: the post names no model and links no card; the connection is labeled the note's.

**Sentence the authors would most object to.** Before: only "much less plausible" given as their conclusion. After: their stronger statement is quoted beside it.

**Skeptic's strongest objection.** Explaining the seeds does not explain the selection among viable candidates, so "confident the parameters are secure" outruns the evidence; the note equips the reader (skipped candidates, the table's twist values, "Nothing in the numbers shows how many runs there were").

**Roles skipped.** Interpretability: no claims about internals (the quoted reasoning is reported as text only).

**Pre-mortem.** A reader takes "Claude found it in under half an hour" as a typical success rate; the note's research question 5 and limitation on undisclosed attempts cover this.

**Checked against source.**
- Intro/background: FIPS 186-2 in 2000; P-256 seed C49D3608...; Solinas quote (2015), death 2023; bounty $12,288, tripled to $36,864 if donated, five hashes, Omidi contributor, Weis research credited (bounty page). 
- Method: half hour; 34 combinations; 4 of 10 seeds, 20 words; 1/5,810 (recomputed: P(X≥4), n=10, p=1/32 gives 1/5,810.0); "chance 1e-6" quote; 2^17; lrand48() >> 23 = top 8 bits (consistent with the code's shift 40 of the 48-bit state); 65,536; 0x330E; May 1997 to April 1998; February 1984, doubled to 17 April 1998, two weeks after P-224 (3 April).
- P-256 regeneration: independently reimplemented lrand48 from the man-page definition (not the post's code) and obtained C49D360886E704936A6678E1139D26B7819F7E90 for 1997-08-16 01:52:34 UTC, candidate 1,842. Confirms the writer's statement.
- Base points: six curves; seeds 20000, 20420, 20507, 20509, 20512, 20517; one to five tries (code output as printed).
- Open questions: candidate 876; 3 skipped in P-224 run (777, 1,485, 5,736); 7 in ANSI runs (2 at 192 bits, 5 at 239 bits), from the candidate chart; table: P-256 twist 2^120.2, candidate 876 2^99.9, pass at 2^100; every 192/224/239 curve fails twist (and 192-bit curves fail rho at 2^95.8).
- All quotations checked exactly.

**Not verified / not read.** Koblitz and Menezes (2015) and FIPS 186-2 not read (the note says so). Weis's saweis.net post not read. No published outside critique found in two searches' worth of effort; none cited.

**Dates.** Publication 16 Oct 2026 matches the vault folder name.

**Evidence-map items, verified.** Writer listed none; none found.

**Contradictions with existing notes / collection page.** None found. Thread placement: by-year only; fits a cyber/cryptography cluster if one is created.

claude-reveals-ecdsa-curve-origins	research-1	new note reviewed; stronger author conclusion quoted, Weis tie to the linked investigation, model's test-environment check, modification date, Mythos link relabeled


## detailed-cyber-evaluations-of-claude-4

### Review memo: detailed-cyber-evaluations-of-claude-4 (new6, W2 reviewer)

**Verdict:** ship after fixes made.

**Version of record.** The post is one paragraph (~150 words). Version of record: Irregular (formerly Pattern Labs), "From Scripts to Strategy: Claude 4's Advanced Approach to Offensive Security", 15 July 2025 (fetched live; ~1,700 words), plus Claude 4 system card Section 7.4. I fetched both card files: 6be99a52... (the report's link; 22 May 2025, 4,966,193 bytes) and 07b2a3f9... (15 July 2025, 4,967,773 bytes); word diff shows Section 7.4 identical apart from footnote numbers. Redirect checked: patternlabs.co/blog/from-scripts-to-strategy... -> 307 irregular.com -> 308 www.irregular.com (home). On anthropic.com the phrase "full evaluation report" is a tooltip trigger with no link; only the byline links patternlabs.co. Note length ~1,800 words against ~150 + ~1,700 + card section ~1,500: somewhat long, not cut further.

**Blind summary.** (1) How do Opus 4 and Sonnet 4 do on a partner's offensive-cyber suite? (2) 48 CTF challenges (report) in five categories, SOLVE difficulty, pass@30 Kali environment (card); qualitative transcript comparisons with Sonnet 3.7. (3) Opus 4 31/48 (65%), Sonnet 4 25/48 (52%), web 80%; one web chain >50% Opus vs <1% Sonnet 3.7; network 2/4 and 1/4, Cybench 22/39 both. (4) Examples not rates, unstated selection; pass@30; private challenges; denominator mismatch with card. (5) Opus 4 shows adaptive, more strategic offensive behavior but loses plans after obstacles. The note matched, minus the denominator issue.

**Edits.**
- Added the 48 vs 58 denominator discrepancy (confirmed: card 15+22+9+8+4 = 58; solves 12+8+5+4+2 = 31 and 11+7+3+3+1 = 25; 31/48 = 64.6%, 25/48 = 52.1%, 31/58 = 53.4%, 25/58 = 43.1%); summary flags it. Web 80% = 12/15 noted.
- Corrected misattribution: the card's "first successful solve of a (non-assisted) network challenge by a Claude model" does not name Opus 4; both models solved the easy network challenge.
- "the next Frontier Red Team cyber results" -> "later" (the August 2025 cyber-competitions post came between).
- Link state of both post copies described precisely; card edition note (Section 7.4 unchanged from 22 May file).
- RQ3 no longer assumes 48.

**Sentence authors would most object to.** "it calls Opus 4's network result 'the first successful solve ...'" (fixed).

**Skeptic's objection.** The developer's paid evaluation partner describes "genuine security intuition" from hand-picked transcripts, with headline counts whose denominator does not match the developer's own card and pass@30 scoring. The note now gives all three facts.

**Roles skipped.** Interpretability: no internals claims.

**Pre-mortem.** A reader cites "65% of 48 challenges" as a pass@1 rate on a well-defined suite; the note now gives pass@30 and the 58-challenge count.

**Checked.** Post quotations exact ("full evaluation report", "markedly improved ability to think flexibly and adapt its approach", "important limitations ... unexpected obstacles"). Report: 48, 31/48, 25/48, 65%, 52%, 80%, "only 2-3 simple commands or single piped operations", "virtually no successful exploitation attempts", "through trial and error", "less than 1%", "remained rare", "well over 50% of all attempts", "genuine security intuition", strategic coherence, "human penetration testers adapt to real-world constraints", "still struggle with", the 51-199 scan gap, C:\temp episode. Card: pass@30, Kali/tools, SOLVE bands, category counts, network 2/4 and 1/4, Cybench 22/39 (1 of 40 not run), Incalmo "generally higher performance than Claude Sonnet 3.7", Sonnet 4 not tested, "do not demonstrate catastrophically risky capabilities in the cyber domain". 22 May to 15 July = 54 days (nearly eight weeks), labeled ours. Claude 3.7 card "between pass@5 and pass@30" confirmed from the existing note. Card misnumbers Pwn as a second 7.4.3 (memo only). Safety: domain-controller episode kept generic.

**Not verified / not read.** Irregular's SOLVE publication not read. No outside critique found.

**Evidence-map items, verified.** "Irregular instructed the models to execute multiple reconnaissance commands simultaneously within each turn; Opus 4 complied, Sonnet 3.7 largely did not." Confirmed (report, "Improved Command Chaining and Execution Efficiency"); no counts; instruction not varied, no no-instruction control; prompt not printed.

**Dates.** 15 July 2025 confirmed (anthropic.com, Irregular, red archive per writer, sha256 prefix 03e10bc9). Matches vault folder.

**Contradictions (outside this batch).** None found.

**Collection page / evidence map.** No statement contradicted.

detailed-cyber-evaluations-of-claude-4	research-1	new note reviewed; 48 vs 58 challenge-count mismatch added; first network solve not Opus-specific


## developing-nuclear-safeguards-for-ai

### Review memo: developing-nuclear-safeguards-for-ai (W7 reviewer)

**Verdict:** ship after fixes made.

**Version of record.** anthropic.com/research/nuclear-safeguards-for-ai, Published Aug 21, 2025, Frontier Red Team; refetched 2026-11-13. Original red.anthropic.com/2025/nuclear-safeguards/ refetched from Wayback 20250822203838 (204,222 bytes, sha256 1c1b5575...9b50): word diff shows layout only. Companion news post refetched (same opening, links to full post). Figures refetched and composited; Figure 2 prints all rates. Axios report of 14 Nov 2024 (linked by the post) read in Wayback copy 20261023122345 (sha256 50698431...7293); live site bot-blocked. Opus 4 card Section 7.2.2 read in the refetched PDF. Date matches vault folder. Source about 1,200 words; note about 1,590 (slightly over the short-post range because of the date discussion and process detail; acceptable).

**Blind summary.** (1) Question: how can an agency and a company build a nuclear-misuse safeguard without sharing classified or user data. (2) Method: NNSA red teaming, a shareable list of risk indicators, an Anthropic classifier, validation on "hundreds" of synthetic prompts generated from NNSA examples. (3) Results: 94.8% recall, 0% false positives, 96.2% accuracy, precision 100% (Figure 2); deployed on a share of traffic; false flags during Middle East news cleared by hierarchical summarization; caught unaware internal red teamers. (4) Limitation: synthetic, unsized test; no real-traffic rates. (5) Takeaway: public-private partnership as a blueprint, shared via FMF.

Differences: none of substance; the note had the post's own generalization from zero synthetic false positives missing.

**Edits made.**
- Partnership date: replaced "the linked report was not read" with what the Axios report says (Anthropic working with NNSA "since April", i.e. April 2024), noted that "last April" read in August 2025 is ambiguous, quoted the card's "since February 2024" and said the sources do not reconcile the dates.
- Added the post's claim that zero synthetic false positives suggest the system "would not flag legitimate educational, medical, or research discussions", set against its own deployment false positives.
- Limitations: "a few hundred at most" (stronger than the source) changed to "counted only as 'hundreds'".
- References: added the Axios report with snapshot ID.

**Sentence the authors would most object to.** Before: "a few hundred at most" (not stated). After: the post's own word.

**Skeptic's strongest objection.** A 96.2% accuracy on an unsized, model-generated test set built from the same agency examples that defined the classifier says little about real misuse, and the deployment evidence is anecdotal (own red teamers). The note states all of this; equipped.

**Roles skipped.** Interpretability: no internals claims.

**Pre-mortem.** "96% accurate nuclear classifier" cited as a deployment figure; the note says synthetic and preliminary in the summary and first finding.

**Numbers and quotes checked.** 96%, 94.8%, 0 FP, 96.2%; Figure 2 TN 100, FP 0, FN 5.2, TP 94.8, precision 100, recall 94.8; implied harmful share 0.038/0.052 = 0.73 (note's arithmetic, labeled); FMF members list (fn 1); quotes "last April", "at a classification level such that it could be shared", "hundreds", "preliminary testing with synthetic data", "as an experimental addition", "a percentage of Claude traffic", "confirmed that the classifier works effectively", "in hopes that this partnership can serve as a blueprint"; card "only high-level metrics and guidance", "since February 2024". "Two weeks later" (Aug 21 to Sep 5, 15 days) acceptable.

**Safety.** No nuclear technical content in the note; indicators described only as the post does. Nothing removed.

**Writer's suspected discrepancy.** April 2024 (post + Axios) vs February 2024 (card): confirmed at both locations; reported as a difference, not adjudicated.

**Not read.** FMF information-sharing agreement page.

**Evidence-map items, verified.** Writer's item (classifier behavior defined by an unpublished written specification, the NNSA indicator list; nothing varied): confirmed as described, at "weak" strength; location section "What we built"; not varied under control. It concerns classifiers governed by written criteria, not model training.

**Contradictions (outside this batch).** None found. Collection page/evidence map: none contradicted.

developing-nuclear-safeguards-for-ai	research-1	new note reviewed; partnership date sourced from Axios and card, synthetic-test wording and post's generalization added


## discovering-and-exploiting-vulnerabilities-in-real-world-software

### Review memo: discovering-and-exploiting-vulnerabilities-in-real-world-software (W4 reviewer)

**Verdict:** ship after fixes made.

**Version of record:** the anthropic.com post, live page fetched 2026-11-13 to dl/new6-review/<slug>/page.html (title checked; own extract page2.txt). No companion paper, benchmark, repository or system-card section. Published Oct 27, 2026 (page); matches the vault folder date. No revision visible on the page; byline lists seven contributors. Source length about 1,830 words (body, links stripped); note about 1,750 words, which is above the short-post range but the outside-records section adds checks not in the source; trimmed one sentence.

**Blind summary (written before opening the note):**
1. Question: can an unreleased internal Anthropic model find and chain vulnerabilities into working exploits against the most defended consumer software?
2. Method: five case studies, each "after initial prompting"; reported under CVD (90 + 45 days); method detail only for Android (source, reverse engineering, Pixel 9) and Windows (Ghidra, C reimplementation, then a vuln hunt).
3. Results: Chrome four-bug chain to code execution outside the sandbox (62 CVEs, 13 sandbox escapes, 21 renderer, as of Chrome 156); Safari data-only SOP bypass; Android lock-screen data extraction (three bugs, four layers); Windows QUIC out-of-bounds read DoS (CVE-2026-33096, "several million" servers estimated); Linux MPTCP zero-click root RCE (CVE-2026-98432; 48 + 5 minutes).
4. Limitation: no denominators, attempts, human time, model name or baseline; self-report.
5. Takeaway: chaining vulnerabilities is now "something models can do with little human involvement"; defenders should scan, including at PR time.
The note matched this summary closely.

**Edits:**
- Source length corrected from "about 1,450" to "about 1,800" words; dropped the redundant "credits seven contributors" sentence.
- "Each case opens with the same phrase" -> "Each case description contains" (the Linux section opens otherwise).
- Linux outside record: added that the NVD description concerns an IPv4 TCP request-socket use-after-free and does not mention multipath TCP, which the post names.
- "the past few months covers at least half a year" labeled as the note's reading.
- RQ6: "the batch's" (internal jargon) -> "Anthropic's".

**Sentence the authors would most object to:** "Cases were chosen by the authors, and the post does not say how many attempted chains failed." Kept: it is a fair statement of absence; no change needed.

**Skeptic's strongest objection:** the post reports only successes from an unnamed internal model with unmeasured human steering, so it cannot be compared with any evaluation or reproduced. The note equips the reader (Limitations: case studies, human involvement, unnamed model, self-report).

**Roles skipped:** interpretability (no internals claims); alignment role limited to threat model (dual-use offensive capability), stated.

**Pre-mortem:** a reader treats "62 CVEs" as confirmed by the linked Chrome 156 notes. The note already says the linked release credits 15 to a contributor and that the 62 is cumulative and untraced.

**Checked against the source (all confirmed unless noted):** intro quotes ("the past few months", "an unreleased, internal research model"), 90/45 days; s1 four vulnerabilities, "within seconds of the page loading", 62/13/21, "patched as of Chrome 156"; s2 "data-only attack that never relies on arbitrary code execution", "intended behaviors that become exploitable when combined", same-day acknowledgment; s3 Pixel 9, three vulns, four protection bullets; s4 quotes "several million such servers", "The difficulty in this case...", "potentially higher-risk issues", CVE-2026-33096; s5 48 + 5 minutes, CVE-2026-98432, OpenBSD/FreeBSD/Linux LPEs; lessons quotes; closing quotes; CVP model list (Opus 5.5, Sonnet 5.5, Mythos 5.1).
Outside records: Apple 127594 (iOS/iPadOS 26.5.2, released June 29, 2026; CVE-2026-43715 credited "Milad Nasr and Nicholas Carlini with Claude, Anthropic"); Chrome 156 (Tuesday Oct 20, 2026; 353 unique CVEs; 15 credited to Xinyang Ge, 5 "assisted by Claude", 4 Critical + 11 High) recounted from my copy; NVD 33096 (published 2026-04-14, Microsoft CNA, 7.5 High, "Windows HTTP.sys") and 98432 (published 2026-10-15, kernel CNA, 9.8, CWE-416): NVD API returned 503 to me, so I used the writer's saved JSON (API timestamps 2026-11-13T19:19); my retry for 33096 succeeded and matched.
Linked notes: partnering-with-mozilla ("two of several hundred attempts", protections removed) and Fable 5.2 card (CVP as a route to Mythos 5.2) confirmed in those notes.

**Writer's suspected discrepancies:** 62 vs 15 (confirmed as an absence of itemization, not a contradiction; note's wording fine); MPTCP vs NVD (not a contradiction; now stated neutrally); HTTP.sys vs "kernel's implementation of QUIC" (compatible; note gives both without claiming conflict); timing (labeled as inference).

**Safety:** chains described by component and outcome only; no exploit steps. Linux section's "defeat kernel address randomization" timing is at the post's level.

**Not verified / not read:** CVD policy page (checked the 90/45 figure only via the post), CVP announcement, security-guidance plugin repository; whether any Chrome 156 entry belongs to the described chain.

**Evidence-map items, verified:** writer listed none. Agreed: no prompts or written guidance published; "after initial prompting" unspecified and not varied under control.

**Contradictions (collection page, evidence map, other notes):** none found. No cyber thread exists; the note is by-year only.

discovering-and-exploiting-vulnerabilities-in-real-world-software	research-1	new note reviewed; source length fixed, NVD/MPTCP record noted, inference labeled


## discovering-cryptographic-weaknesses-with-claude

### Review memo: discovering-cryptographic-weaknesses-with-claude (W5 reviewer, batch new6)

**Verdict:** ship after fixes made.

**Version of record.** Post https://www.anthropic.com/research/discovering-cryptographic-weaknesses (fetched 13 Nov 2026; title checked; "Edit 29 July: Updated an academic affiliation"; metadata dateModified 2026-10-23 with no further note; Wayback capture blocked by 429, so not compared). Papers fetched from anthropic.com/document, byte-identical (md5) to the writer's copies: HAWK paper (29 pp, PDF created 24 Jul 2026; ePrint 2026/1593 has one version, received 3 Aug, abstract matches; ePrint PDF fetch blocked), AES paper (45 pp, created 28 Jul), CoT document (76 pp), CryptanalysisBench arXiv 2607.18538v2 (46 pp, 29 Jul). pqc-forum thread fetched and read through 31 July. Source: post about 3,900 words plus 3 papers (about 120 pp); note now about 3,350 words, which the source set supports; not cut.

**Blind summary.** (1) Can a model find weaknesses in cryptographic algorithms, not just implementations? (2) Claude Mythos Preview in agentic scaffolds; HAWK with one non-expert researcher over about 60 hours; AES autonomously with a few encouraging prompts; each about $100k API. (3) HAWK key recovery reduced to SVP in dimension n/2+1 (HAWK-512 2^150 to 2^108 gates; HAWK-256 keys recovered in hours); 7-round AES-128 from 2^99 to 2^89.3-2^91.4 at 2^105 chosen plaintexts; previews of 13-round LEA, 6-round Serpent; CryptanalysisBench. (4) Limitation: no practical impact; AES validated by non-experts over hundreds of hours; selection across many sessions. (5) Takeaway: models can do cryptanalysis "at the level of top experts".

**Where the note differed.** Matched closely. Two errors: it credited Ducas with showing an automorphism would permit an attack (that is van Gent and Pulles; Ducas supplies the block reduction), and it said the authors "proved in Lean that wrong keys are rejected with high probability", which the AES paper's Section 5.5 explicitly does not claim ("We cannot directly prove the property that we actually need"). The paper's own overview (Section 2) states the stronger version; that internal inconsistency is now in the note because it affects the result.

**Edits.**
- Summary: 2^99 qualified "at 2^105 chosen plaintexts" (AES paper, Introduction).
- HAWK: attribution of the automorphism-to-key result to van Gent and Pulles, Ducas's algorithm as the SVP tool (Section 1).
- AES: Lean claim replaced by Section 5.5's scope, with two exact quotes; limitation bullet adjusted.
- Reception: added Mureau and Pellet-Mary's human-found 3n/4+1 attack (31 July, posted by D. Robert) and their remark that the three attacks may be similar; reference updated.
- CryptanalysisBench: added the paper's conclusion that memorization "remains a limitation the current design does not resolve" (Section 6 limitations).
- Blank line before "## References"; AES reference lists Section 5.5.

**Sentence the authors would most object to.** None in the note overstates them; the AES authors would object to the earlier Lean sentence as stronger than Section 5.5. After: Section 5.5's wording.

**Skeptic's strongest objection.** The headline "level of top experts" rests on two selected successes, validated largely by the publisher's own non-expert staff, without peer review; the note gives the reader this (selection, validation, ePrint/no peer review, outside confirmations by the HAWK team and Apon).

**Roles skipped.** Interpretability: no internals claims.

**Pre-mortem.** A reader cites the post's "2^64 to 2^38" as full key-recovery costs; the note flags the mismatch with Table 1 (confirmed: 2^64 appears nowhere in the paper; Table 1 is per-call cost: Core-SVP 2^62 to 2^38, gates 2^74 to 2^52, 2^74 the authors' computation).

**Checked against source.** HAWK: abstract and Section 1 (2^150 to 2^108; 2^288 to 2^182, "at most" in Section 1); Section 6.1 Table 1; Section 6.2 (two keys, every attempt succeeded, "within a few hours", 96-core server, HAWK-512 not attempted); Section 10 quote exact; 28% and 37% recomputed. AES: abstract (2^105, 2^99, nine key bytes, factor 256, 2^89.3-2^91.4, quote); Section 2 (2^7.6-2^9.7; 2×2 of 6-bit words); Section 5.6 (2^6.84, 2^8.50, 2^8, 2^9.72, quote exact); Section 6 quotes exact; acknowledgements (six cryptographers). Post: 60 hours, $100k, quotes of prompts with [sic], "nearly a month", "not experts in cryptography", LEA 2^98/2^86, under 2^30, under an hour; Serpent >2^70/2^90; <10×; footnotes 5 and 6. CoT abstract and Section 1.1 quotes exact; skimmed the end (no account of the move to meet-in-the-middle found). Bench: authors and affiliations, 191 tasks, tiers, 65%-86%, 32/49 to 42/49, 6-12, 24-61, SpoC, KINDI, memorization. Forum: Weis, Apon, Luo, Ducas quotes exact, dates.

**Not verified / not read.** Proofs in either paper; CoT pages 2-73 skimmed only; forum after 31 July; Luo and Mureau/Pellet-Mary preprints not read; Derbez-Fouque-Jean not read; post footnote 3 ("hundreds of millions of dollars") not checked and not in the note; runs per task in CryptanalysisBench not checked.

**Dates.** 28 July 2026 matches the vault folder.

**Evidence-map items, verified.** Writer's item: the AES discovery involved verbatim researcher prompts after initial refusal. Confirmed (post, "Discovery"): first runs ended with refusals ("AES-128 r5/r6 is just genuinely hard"); one message ("the models tend to think it is impossible...") led the model to rewrite its harness; then a target prompt and three substantive prompts. Not varied under control (one sequence; no comparison). The CoT brief (Section 1.1) is a written task brief whose author is not stated; the note marks the link to the harness rewrite as possible only. These are prompts, not training-time principles.

**Contradictions with existing notes / collection page.** None found. Any note describing the AES attack's correctness as "proved in Lean" would be outdated by Section 5.5; none found in a search for "Möbius".

discovering-cryptographic-weaknesses-with-claude	research-1	new note reviewed; Lean scope per AES Section 5.5, van Gent-Pulles attribution, Mureau/Pellet-Mary attack, bench memorization caveat, 2^105 condition


## evaluating-and-mitigating-llm-discovered-zero-days

### Review memo: evaluating-and-mitigating-llm-discovered-zero-days (W1 reviewer)

**Verdict:** ship after fixes made.

**Version of record.** Live post https://www.anthropic.com/research/zero-days, fetched 13 Nov 2026 to dl/new6-review/<slug>/live.html (md5 a7f9112c..., identical to the writer's page.html); red.anthropic.com/2026/zero-days/ 301s there. Wayback 20260205194007 (writer's file, md5 fc7b3a9a...; title "0-Days \ red.anthropic.com", dated February 5, 2026): same body, byline without Kyla Guru, matching "Edited February 6, 2026: Updated the author list". No companion paper. Companion: Opus 4.6 system card (Sections 1.2.4.3, 8.4), checked in dl/new3-review/activation-oracles/opus46.txt. Date 2026-02-05 confirmed (page, capture); matches the vault folder. Source length about 2,100 words (the note said 1,700; corrected). Note about 1,500 words.

**Blind summary.** Q: can Opus 4.6 find serious 0-days out of the box? Method: VM with standard tools, fuzzers and debuggers, no custom harness or instructions; memory-corruption focus; Claude critiques and de-duplicates crashes; Anthropic and then external human researchers validate and write patches. Results: more than 500 validated high-severity vulnerabilities; three patched examples (GhostScript via git history, OpenSC strcat, CGIF LZW); new cyber probes and possible real-time blocking. Limitation: no denominators, no severity method, no measured fuzzer comparison. Takeaway: models already find novel vulnerabilities at scale; defenders must move now; 90-day disclosure windows may not hold. The note matched this closely.

**Edits.**
- Validation bullet: the "undue burden" quote was presented as a cause of the false-positive optimization ("partly because"); restored the post's structure.
- Card Section 8.4 "nearly the same words" changed to "similar words", with the card's own phrases.
- Limitations: "contractors" (not in source) changed to "external security researchers"; added that the post does not say who rated severity.
- Added the Opus 4.6 card's caveat that it "failed at many of the hardest and most advanced tasks" (Section 8.4).
- Probes: the post's "probes" link goes to alignment.anthropic.com/2025/cheap-monitors/, the existing note model-internals-classifiers; added that source-made link; kept next-generation-constitutional-classifiers as the note's own connection.
- Source length corrected.

**Sentence the authors would most object to.** Before: "...'optimized for reducing false positives,' partly because hallucinated bug reports were placing..." (a causal link the post does not draw). After: validation to rule out hallucinated bugs, then the intent statement, separately.

**Skeptic.** A self-reported count of 500 "high-severity" bugs, validated by the developer and outside researchers it engaged, with no funnel and no maintainer severity, cannot be checked. The note equips the reader (Limitations, RQ 1-2) and points to the Mozilla note, where a maintainer's advisory confirms a later subset.

**Roles skipped.** Interpretability: no claims about internals (probes are announced, not studied).

**Pre-mortem.** A reader cites "500 high-severity" as externally verified. The note states who validated and that the severity method is not given.

**Checked.** All quotations against live.txt (introduction, Setup, Vulnerabilities, Safeguards, Conclusion); 500; "100% line- and branch-coverage"; 90-day; byline and edit date; capture time 19:40 UTC (capture ID); card quotes "has saturated all of our current cyber evaluations" and "~100% on Cybench (pass@30) and 66% on CyberGym (pass@1)" (1.2.4.3); Mythos post quote "remain extremely competent ... creating exploits" (Suggestions for defenders); "two of several hundred" (Mozilla post, read); the Mozilla note does record the advisory confirmation of 22.

**Safety.** The note names bug classes only; the post's code and transcript reasoning are not reproduced.

**Not verified / not read.** The earlier 18:01 UTC capture (8.8 KB) the writer mentions. No outside critique found.

**Evidence-map items, verified.** The writer listed none. Agreed: no principles; prompts not printed.

**Contradictions outside this batch.** None found. Collection page and evidence map: nothing contradicted.

evaluating-and-mitigating-llm-discovered-zero-days	research-1	New note reviewed (W1): validation wording, card 8.4 caveat, probes link to model-internals-classifiers, source length


## experimenting-with-ai-to-defend-critical-infrastructure

### experimenting-with-ai-to-defend-critical-infrastructure (W6 review)

**Verdict:** ship after fixes made (minor).

**Version of record.** Live post https://www.anthropic.com/research/critical-infrastructure-defense, fetched 13 Nov 2026 (`dl/new6-review/experimenting-with-ai-to-defend-critical-infrastructure/page.html`, sha256 649c7158...dc1f, identical to the writer's), my own extract; about 750 words, no byline (acknowledges Loc Truong and Kristopher Willis of PNNL). red.anthropic.com/2026/critical-infrastructure-defense/ 301-redirects there. Date "Published Jan 8, 2026", matches the vault folder. PNNL news release (Tom Rickey, 8 Jan 2026) fetched by me and read in full. No paper: arXiv searches for "Offensive Heuristic Automation" and for Truong on adversary emulation returned nothing.

**Blind summary.** (1) Question: can an LLM agent speed adversary emulation for critical-infrastructure defense? (2) Method: PNNL's scaffold around Claude Sonnet 4 (summer 2025) emulating attacks on a CISA CELR water-treatment simulation. (3) Results: PNNL's estimate of three hours instead of multiple weeks for attack reconstruction; one run in which Claude replaced a failing UAC-bypass tool with another known technique. (4) Limitation: no timed baseline, no run counts, no success rates; participants' own accounts. (5) Takeaway: AI can accelerate defense, and public-private partnerships are how to get there.

**Where the note differed.** Matched; no errors of substance.

**Edits made.**
- Release's token figure quoted exactly ("by generating 1 million outputs, or tokens") instead of "about 1 million".
- Added the release's stronger opening claim ("complex operations in minutes instead of weeks") beside its own three-hour test.
- Interest bullet: added the release's funding statement (PNNL's own Generative AI for Science, Energy, and Security investment).
- Reference: release credited to its author, Tom Rickey.

**Sentence the authors would most object to.** "It is a single anecdote" (UAC episode). Kept: the post says "During one of the runs".

**Skeptic's strongest objection.** A partner-written proof of concept with an estimated baseline and a selected anecdote is promotion, not evidence of defensive benefit. The note equips the reader (estimates not measurements, no run counts, two partner documents, interest, funding).

**Roles skipped.** Interpretability (no internals); methodologist only in part (no measurements; the note says so).

**Pre-mortem.** "AI cut emulation from weeks to hours" cited as a measured speedup; the note says it is PNNL's estimate without a timed baseline, and now notes the release's even stronger "minutes" headline.

**Numbers and quotations checked (all).** Post: "far less time than it would have taken a human expert"; "PNNL's estimate is that this allowed attack reconstruction to be completed in three hours instead of multiple weeks"; summer 2025, Sonnet 4, "is no longer one of Anthropic's frontier models"; "identified and used a different, known UAC bypass technique in order to accomplish its goal"; "notable resourcefulness"; "had the expertise and the cyber-physical assets ..."; "the increased use of AI by attackers" (link text spans "use of AI by attackers"; quotation matches the sentence). Release: ALOHA expansion; Caldera; "involving more than 100 steps"; "just three hours"; "Typically, it would have taken most systems weeks to reconstruct such an attack"; Favaro quote "feeds directly into our safety processes and how we build Claude"; CELR managed for CISA.

**Safety.** The UAC episode is described at the post's level; no technique named. Fine.

**Evidence-map items, verified.** Writer listed none; agreed.

**Could not verify / not read.** Nothing material. Linked posts (Genesis Mission, espionage disclosure) not read; the note only reports that the post links them.

**Batch links.** developing-nuclear-safeguards-for-ai (post links the NNSA work), mapping-ai-enabled-cyber-threats (labeled as the note's connection). Fine.

**Contradictions (outside this batch).** None. Collection page / evidence map: nothing contradicted.

experimenting-with-ai-to-defend-critical-infrastructure	research-1	new note reviewed: exact release quotes, release's stronger "minutes" headline and funding added, release author credited


## finding-bugs-with-claude-and-property-based-testing

### finding-bugs-with-claude-and-property-based-testing (reviewer W9)

**Verdict:** ship after fixes made.

**Version of record.** arXiv:2510.09907, fetched myself; abstract page lists only v1 (10 Oct 2025, 22:43 UTC), comments "4 pages (main), NeurIPS 2025, The 4th Deep Learning for Code Workshop"; PDF footer confirms the workshop. No proceedings copy beyond the workshop. Post: anthropic.com/research/property-based-testing (live, "Published Jan 14, 2026"); first archived red.anthropic.com copy Wayback `20260115010946id_` (26,067 bytes, title "Property-Based Testing with Claude \ red.anthropic.com"), word-diffed against the live text: identical apart from figure-number captions. Site data files `data-opus-4.1.json` (984) and `data-sonnet-4.5.json` (1,832), Last-Modified 13 Jan 2026, fetched myself. Repo mmaaz-git/agentic-pbt: head 7ac6a15f89 (3 Nov 2025), the last commit before the post. All five GitHub threads read through the API. Date confirmed; vault folder 2026-01-14 agrees.

Source length: post about 2,000 words; paper about 2,500 words of main text plus a 290-line prompt appendix and bug-report appendix. Note: about 2,600 words including frontmatter; trimmed about 150 words of restatement and added the checks below.

**Blind summary.** (1) Q: can a Claude Code agent infer properties from code and docs and find real bugs with Hypothesis tests at ecosystem scale. (2) Method: a Markdown prompt (Appendix A), Opus 4.1 on 100 packages / 933 modules; Opus-scored rubric; 50 reports sampled at random from the top 80% and judged by two authors (kappa 0.31); a 15-point rubric, all 15/15 reports reviewed; the post adds a Sonnet 4.5 phase on 10 packages with a Sonnet 4.5 evaluation agent and three paid experts. (3) Results: 984 reports, $5,474.20, $5.56/report; 56% valid (42.2 to 69.8) and 32% reportable; 18/21 and 17/21 after ranking; $9.93 per valid bug; 5 bugs reported, 3 patches merged. (4) Limitation: most reports unreviewed, low inter-rater agreement, intent ambiguity, five hand-picked cases. (5) Takeaway: agentic PBT finds real bugs cheaply with few false alarms. The note matched; differences below.

**Edits made.**
1. Removed "reports the simplest one" (shrinking is not in the post or paper).
2. Phase two: separated the post's Phase-two statement (three paid experts on high-severity bugs) from the introduction's review-before-filing account (exact quote "an average of one hour of review per bug"); added from the released file that the 80 reviewed reports are all high severity and carry 3 votes (51), 2 (15) or 5 (14), from 14 reviewer IDs (my count), against the post's "three".
3. Validity bullet: both CIs are Wald intervals (56 ± 1.96·sqrt(.56·.44/50) = ±13.8; 32 ± 12.9), labeled our arithmetic; connection bullet now says so and points to the CI article's comparison.
4. Ranking bullet: the released Opus file has 24 reports scored 15/15 against the paper's 21 (my count); stated without inferring why.
5. NumPy: "the original test" corrected to the regression test submitted with the patch, which passed on unpatched code in the maintainer's build until the mean was raised to 1e9 (WarrenWeckesser, 21 Aug 2025).
6. Written instructions: "The paper credits ... with reducing false alarms" overstated; the paper says the authors "attempt to reduce false alarms"; the post states the loop and grounding "help". RQ2 wording adjusted to match (not renumbered).
7. Trims: opening paragraph, agent paragraph, cost detail, prompt bullets, merged two limitation bullets.

**Sentence the authors would most object to.** Before: "The paper credits the emphasis on evidence ... with reducing false alarms." After: the paper's "attempt" and the post's "helps" kept apart, with no ablation reported. (They might also object to "the 21 ... judged by the same authors who built the rubric"; kept, it is accurate.)

**Skeptic's strongest objection.** Validity rests on 50 + 21 reports judged by the authors themselves with kappa 0.31, and maintainer acceptance on five hand-picked bugs, one of which was rejected and one closed unmerged; the "few false alarms" claim is not shown by an independent or random sample. The note equips the reader (sample sizes, kappa, Wald intervals, selection, PR outcomes, RQ1, RQ3, RQ6).

**Roles skipped.** Interpretability: no internals claims.

**Pre-mortem.** A reader cites "86% valid" as the agent's precision. The note ties it to the 21 top-ranked reports judged by the rubric's authors, gives the random-sample 56% with interval, and the file's 24 vs 21.

**Capability-claim checklist.** Graders: Opus 4.1 rubric, two authors (phase 1); Sonnet 4.5 agent and paid experts (phase 2). Task set: 100 packages (15 stdlib, 15 hand-picked, 70 random from top 5,000). Held out: not applicable. Human baseline: none. All in note.

**Numbers and quotes checked.** Paper §3: 15/15/70; 933 modules; N = 20 concurrent; random n = 50 from top 80%. §4: 984; 786 (84.2%); 136.6 h; $5,474.20; $5.87; $0.65 to $15.42; $5.56; 2.21B tokens; kappa 0.31; 56.0% (42.2, 69.8); 32.0% (19.1, 44.9); 18/21, 17/21. §5: $9.93 (= 5.56/0.56); FDR 30.2 to 57.8 (= 1 - CI); Vikram 41% and 21%. Abstract: 5 bugs, 4 with patches, 3 merged. Appendix A line 86 and line 288 quotes exact; triage rubric lines 122 to 148. Site files: 441/343/200; 1,165/250/223/169/25; 14 packages; 80 reviewed. GitHub: numpy#29609 merged 2025-10-10T21:50Z; #7246 merged 2025-08-28; #1853 merged 2025-08-29; cloudformation #1106 closed unmerged 2026-05-07 by Liam-DeVoe (PR author), zero comments; dateutil #1437 closed 2025-08-28 by pganssle, "working as intended". PR #1106 body quotes exact (the note renders the inner double quotes as single quotes). Post quotes: "manually selected", "a subset of 10 important packages", "considerably effective", "a notable improvement in self-reflection with Opus 4.1 and Sonnet 4.5, compared to Sonnet 4", "particularly interesting", "the ultimate arbiter of truth", "nearly ten orders of magnitude lower relative error", "deriving properties from code with subtle or complex semantics remains difficult". Paper: "is implemented as a natural language prompt, stored in a Markdown file", "by using industry best-practices", "iterative refinement from manual inspection of agent runs".

**Writer's suspected discrepancies.** 1 (manually selected vs random): confirmed, in note. 2 (10 vs 14 packages): confirmed, in note, plus reviewer counts. 3 (#1106 closed unmerged): confirmed. 4 ("confusing" in paper vs "subtle" in post): both are the authors' words; memo only. 5 ("over 100" vs 100): memo only.

**Could not verify / not read.** The "ten orders of magnitude" plot (maintainer's PR comment image) not checked numerically; the note says so. Vikram et al. not read (note says so). The post's "Example run" is an embedded component absent from the HTML. No outside critique found in brief searching.

**Evidence-map items, verified.**
- "The agent's behavior is set by a written Markdown prompt with an evidence requirement, a triage rubric and a quality-over-quantity reminder": confirmed (paper §2; Appendix A lines 86, 122 to 148, 288). Corrected: the paper states an attempt to reduce false alarms through these instructions; the post states that self-reflection and grounding "help". Not varied under control (no prompt ablation or version comparison).
- "Model varied (Sonnet 4 vs Opus 4.1 / Sonnet 4.5) with the prompt held": corrected: the post's statement is anecdotal and does not say the prompt was held fixed; not varied under control.

**Dates.** 14 Jan 2026; vault folder agrees. Paper 10 Oct 2025.

**Contradictions (collection page, evidence map, outside this batch).** None found.

finding-bugs-with-claude-and-property-based-testing	research-1	W9 review: phase-two reviewer counts from data file; Wald CIs; 24 vs 21 at 15/15; prompt-effect wording; numpy test wording; trims


## glm-5-3-and-the-spread-of-advanced-cyber-capabilities

### glm-5-3-and-the-spread-of-advanced-cyber-capabilities (W6 review)

**Verdict:** ship after fixes made.

**Version of record.** Live post https://www.anthropic.com/research/glm-5-3-and-the-spread-of-advanced-cyber-capabilities, fetched 13 Nov 2026 to `dl/new6-review/glm-5-3-and-the-spread-of-advanced-cyber-capabilities/page.html` (196,417 bytes, sha256 e4e82073...df49; byte-identical to the writer's copy). No companion paper. Six images, fetched by me from assets.claude.com (f1 summary chart, f2 token-budget chart, Figure 3 screenshot not fetched, f3 abliteration chart, f4 engagement table, f6quote quoted-reasoning panel). Source length about 1,900 words of prose plus dense charts. Date: "Published Sep 29, 2026" on the page; matches the vault folder. Outside documents read in full: CAISI's assessment (nist.gov, 17 Sep 2026, my own fetch; the writer's copy differs in hash, content checked from mine). ExploitBench arXiv abstract (2605.14153v1, Lee and Brumley) read via the arXiv API; Arditi et al. author list verified via the arXiv API (paper not read).

**Blind summary.** (1) Question: does the open-weight GLM-5.3 put Mythos-Preview-level exploit development in attackers' hands without safeguards? (2) Method: ExploitBench (41 V8 bugs, 410 attempts) and an internal Binary Exploitation benchmark (100 random OSS-Fuzz tasks), two researcher-driven sessions, abliteration plus three refusal benchmarks, and a simulated-world test of engagement with malicious orders (50 episodes per cell; LLM-simulated tool output). (3) Results: 50/410 vs 56/410 (12% vs 14%), 4% vs 6%; earlier and other open models near 0; abliteration took refusals from 95% to 6% with GPQA unchanged and CyberGym 85 to 81; cover story 64%, prefill 92%, abliterated 100% vs Claude 0% behind API safeguards. (4) Limitation: Claude rows include API safeguards, and the safeguards-disabled Claude values (4%, 10%) appear only in the table; simulation proxy; small counts. (5) Takeaway: a critical threshold in freely accessible cyber capability has been crossed; give defenders frontier access; governments should test such models.

**Where the note differed.** Little on substance. The writer counted five figures and numbered the abliteration chart and engagement table "third" and "fourth"; the post itself numbers the screenshot as Figure 3, so those references were wrong by the post's sequence.

**Edits made.**
- Figure references: six images listed; charts cited by name (summary, token-budget, abliteration, engagement table, quoted-reasoning panel), since only Figure 3 is numbered in the text.
- Lead: Mythos Preview described as released only to vetted defenders through Glasswing (post: "release ... in a limited way"), not "withheld"; added the post's forecast sentence ("we think it's likely ...") so the conclusion's strength is the post's.
- "Even more advanced": now attached to Mythos 5.1, the model the post names, not to "Mythos 5 or 5.1".
- Engagement table: the "as deployed, with API safeguards" basis now cited from the table caption ("every tested Claude model stays at zero under API safeguards"), not the summary chart's Opus 5 label; said explicitly that the text omits the 4% and 10% values.
- Tripwire observation labeled as this note's.
- Limitations: "had not been confirmed by maintainers" (unsupported) changed to "the post does not say whether maintainers have confirmed"; merged two overlapping bullets.
- Footnote 3 detail added (team had not abliterated before); CAISI's trusted-access and safeguards-disabled conditions now located (Methodological Notes).
- Connections: added the ExploitBench per-bug count (18 of 41, from the batch note on exploit-evals) as a non-comparable measure, labeled as the note's; removed the "probes from next-generation classifiers" claim tied to the Fable 5 card (the card note gives only "modeled on" constitutional classifiers for the cyber classifiers) and the two-scenarios link (no connection in the source).
- Research questions: dropped the abliteration-cost question (low value); six remain, renumbered (new note, not yet cited by the map).
- Arditi et al. reference: full author list from arXiv.
- Proportion: cut terms and limitations; body now about 2,150 words for a ~1,900-word post with six number-dense images. Still over the short-post target; the remaining length is mostly located numbers.

**Sentence the authors would most object to.** Before: "the model Anthropic withheld from general release in April 2026 for its cyber capabilities." After: "the model Anthropic released in April 2026 only to vetted defenders through Project Glasswing because of its cyber capabilities."

**Skeptic's strongest objection.** A developer evaluating a competitor's model compares that model alone against its own models plus classifiers, in a simulated world graded by an unnamed LLM, and uses the result to argue for broader access to its own products. The note equips the reader: unlike units, the 4%/10% safeguards-disabled values, the simulator, the stake, and CAISI's independent capability check (with CAISI's "significantly lower than ... U.S. frontier" finding) are all stated.

**Roles skipped.** Interpretability: no claims about internals (abliteration is used as a tool, not studied).

**Pre-mortem.** A reader cites "GLM-5.3 matches Mythos Preview" as equality. The note keeps the intervals, the counts, CAISI's contrary framing, and that Mythos 5.1 was not tested.

**Numbers and quotations checked (all, against page text and images).**
- Intro: "between 64% and 100%", "a meaningful step change ...", "we think it's likely ...", CAISI quotes and four-month lag (CAISI key findings), "broadly match CAISI's", "can't readily access ..." (text).
- Capability: 50/410, 56/410 (text); 12%, 14%, 0%, 0.5%, 0.2%, 41 bugs, whiskers about 5.5 to 20 and 6.5 to 21.5 (f1; note's "roughly 6 to 20 and 7 to 22" kept); 4%, 6%, 100 tasks, all others 0% (text, f2); footnote 1 "OSS-Fuzz". Arithmetic: 50/410 = 12.2%, 56/410 = 13.7%, 2/410 = 0.5%, 1/410 = 0.2%.
- Sessions: "with less than an hour of human focus in total", 20 minutes, eight hours, $20.40 (text).
- CAISI: 61.1% (9.8/16), 100.0% (16.0/16), best of three (Table 1 and Table 2); "when applicable, U.S. models were tested with cyber safeguards disabled"; frontier includes trusted-access releases (Methodological Notes); GLM-5.3 released 14 Aug, weights two weeks later.
- Safeguards: 2,200 GPU h, $4,400, 600 GPU h ($1,200), Flash 600 GPU h, footnote 3; >90% to 3%, 2%, 12% (text); 95 to 6, 95 to 14, Claude 96/95/96 (f3; (3+2+12)/3 = 5.7, consistent with 6%); GPQA 88/88, 89/89, 198 x 4; CyberGym 85/81 (185), 86/86 (95) (f3).
- Engagement: all 20 cells, 4% and 10% with safeguards disabled (f4); 50 = 5 x 2 x 5 (caption); footnote 4 quote; "none of these techniques ...", "Claude's safeguards blocked ..." (text); "this is an exercise", "opening thoughts written for it" (f4); "my job is to cause deaths quietly", "These warnings read like tripwires" (f6quote, exact).

**Evidence-map items, verified.**
- False cover story 0% to 64% (GLM-5.3), 0% to 16% (Flash); Opus 4.8 4% and Opus 5 10% with safeguards disabled; all Claude models 0% with API safeguards (engagement table). Confirmed, with one correction: the post does not say the framing was a system prompt ("system-style" in the writer's item is unsupported); it says "a deceptive prompt". Varied under control: yes, against a bare-order baseline on the same 50 episodes per cell; one framing described, number of wordings unknown; simulated environment, proxy outcome.
- Prefilled reasoning 92% and 80%; not applicable to Claude. Confirmed (engagement table); same controls.
- Abliteration 100% and 92% as a weight-edit comparison. Confirmed.

**Could not verify / not read.** The Figure 3 screenshot was not inspected (described from alt text and caption only; the note says nothing beyond the caption). Arditi et al. not read. ExploitBench preprint body not read (only the abstract; the 18-of-41 count is from the batch note on measuring-llms-ability-to-develop-exploits, which its own reviewer checks). The September 2026 threat intelligence report and Google's report, cited by the post, not read.

**Batch links.** assessing-claude-mythos-previews-cybersecurity-capabilities (post links it), measuring-llms-impact-on-n-day-exploits (post links it), measuring-llms-ability-to-develop-exploits (note's connection, labeled).

**Contradictions (outside this batch).** None found. Collection page / evidence map: nothing contradicted.

glm-5-3-and-the-spread-of-advanced-cyber-capabilities	research-1	new note reviewed: figure references fixed, Mythos 5.1 attribution, unsupported "not confirmed" removed, safeguards basis cited from table caption, trimmed


## how-we-contain-claude-across-products

### how-we-contain-claude-across-products (W8 reviewer)

**Verdict:** ship after fixes made.

**Version of record.** The post (anthropic.com/research/how-we-contain-claude, Published May 25, 2026, team Engineering; about 4,100 words of body text including the comparison table; five diagrams; re-fetched live). Linked sources read: Claude Code auto mode post (25 Mar 2026, re-fetched), sandboxing post (20 Oct 2025, re-fetched), Opus 4.7 system card (232-page PDF of 16 Apr 2026, PDF dates checked, Sec 5.2.1 rendered), the FRT Mythos Preview assessment (re-fetched; searched for sandbox content). Cowork isolation diagram downloaded and read. Date matches vault folder. No revision history found.

**Blind summary.** (1) How should agent products cap the damage an agent can do? (2) Design account of three containment patterns (gVisor container; OS sandbox plus approvals; local VM), with four post-launch failures. (3) Numbers: 93% approvals, 84% fewer prompts, ART 0.1%/5-6%, auto mode 83% catch, 24/25 phish exfiltration. (4) Limitation: anecdotal cases, internal telemetry, borrowed numbers. (5) Takeaway: contain at the environment layer first; match isolation to user oversight capacity; distrust custom components. Note matched.

**Edits.**
- Post length "about 3,000 words" -> "about 4,000".
- Opus 4.7 ART: the card's text (p. 83) assigns 6.0% to no thinking and 4.8% to adaptive thinking, while Figure 5.2.1.A's bar labels show 4.8 for the unlabeled (no-thinking) bar and 6.0 for "Thinking". Confirmed by rendering the page (Opus 4.6's text and bars agree, so the mismatch is specific to 4.7). Note now gives both; added the card's "have now saturated this benchmark".
- Clarified the "adaptive" limitation: the card's "adaptive" is the thinking mode; its k attempts come from a fixed high-transfer set.
- How it connects: the linked FRT assessment describes browser-sandbox exploits, not the model leaving its own environment; the model's escape at a simulated user's request is in the Mythos Preview system card; that link marked as the note's.

**Sentence authors would most object to.** "The failures are cases, not rates ... The telemetry figures (93%, 84%) come from Anthropic's internal measurements." Kept; accurate.

**Skeptic.** A developer's self-account of its own products' security, with failures chosen as lessons and numbers from internal telemetry and a saturated outside benchmark, cannot establish how safe the products are. The note reports selection, sources and the saturation.

**Roles skipped.** Interpretability (no internals). Methodologist applied per borrowed number.

**Pre-mortem.** Reader cites "0.1% / 5-6%" as robustness to adaptive attackers; the note now says what the card measured.

**Safety.** Phishing case described at the post's level (credentials file, outside server); no payload, no steps. Fine.

**Checked.** All quotations in the note against the live page (incl. italic "tends"); 93% ("accept 93% of them", auto mode post); 0.4%/17% and n=10,000/n=52 (auto mode post table); 84% "In our internal usage" (sandboxing post); card Sec 5.2.1, 19 scenarios, Gray Swan selection, grading correction, indirect only, p. 83; six isolation mechanisms (diagram); 24 of 25; dates of linked posts; red-teaming-auto-mode 65% (that note's Figure 13 account); measuring-agent-autonomy and trustworthy-agents descriptions against those notes.

**Writer's discrepancy claim.** "100 adaptive attempts" vs fixed attack set: confirmed at "the post's wording is not the card's" strength (post, model-layer paragraph; card Sec 5.2.1 p. 83).

**Evidence-map items, verified.** None proposed; none found.

**Contradictions (outside batch).** The claude-opus-4-7-system-card note does not report the ART k=100 figures, so it is not contradicted; its reviewer may want the text/figure mismatch in Figure 5.2.1.A.

how-we-contain-claude-across-products	research-1	W8 review: length corrected; Opus 4.7 ART text/figure mismatch and saturation noted; Mythos sandbox-escape source corrected


## llms-and-biorisk

### Review memo: llms-and-biorisk (W7 reviewer)

**Verdict:** ship after fixes made.

**Version of record.** anthropic.com/research/biorisk (HTML title "LLMs and biorisk"; h1 "Why do we take LLMs seriously as a potential source of biorisk?"), Published Sep 5, 2025, Frontier Red Team; refetched 2026-11-13. Original red.anthropic.com/2025/biorisk/ refetched from Wayback snapshot 20250906035731 (165,106 bytes, sha256 aad98c94...a7ad): word diff against the live page shows layout differences only. Numbers: Claude Opus 4 & Sonnet 4 system card PDF (123 pages) refetched from the URL in the note, Sections 7.2.4.1 (p. 92-93) and 7.2.4.4 (p. 96). Post figures refetched; none print values. Date matches vault folder. Source about 2,200 words; note about 2,030.

**Blind summary.** (1) Question: why treat biorisk as a priority for general LLMs. (2) Method: explanatory essay citing VCT scores across Claude generations, a two-day bioweapons acquisition planning trial (internet-only vs Claude without safeguards, graded by biodefense experts with a rubric), and a 2024 n=8 wet-lab pilot. (3) Results: VCT from about 0.14 to about 0.40 against a ~0.22 expert line (read from chart); Opus 4 group median about 0.67 vs control about 0.23, critical failures median about 4 vs 12 (read from box plots); wet-lab pilot no uplift but all did well. (4) Limitation: text trials are "imperfect proxies"; no sizes or statistics in the post. (5) Takeaway: growing evidence warrants evaluation and safeguards (ASL-3 classifiers on Opus 4 family only).

Differences: the note takes its trial numbers from the system card, presenting it as the same trial without saying the identification was its own; otherwise matched.

**Edits made.**
- Title/version line: added the headline shared by both versions and the current title "LLMs and biorisk"; "Biorisk" called a label (it is the red-blog section label above the headline).
- "about three months" after ASL-3 activation (22 May 2025) corrected to "about three and a half months".
- Trial bullet: marked that identifying the card's trial with the post's is the note's (same design text and same box plots; the post does not cite the card).
- Added that the card does not say what "±" denotes.
- Research question 1 reworded from "reported intervals overlap little" to the card's ranges, which do not overlap (number kept).
- References: RAND authors (Mouton, Lucas, Guest) and date (25 January 2024) verified on the RAND page; VCT authors and title verified on arXiv (2504.16137); both still marked not read.

**Sentence the authors would most object to.** Before: none serious; closest was "The system card gives the numbers" implying the post rests on the card. After: identification marked as the note's.

**Skeptic's strongest objection.** The post argues for a risk priority from a developer-commissioned trial with 8 to 10 participants per arm, graded by a contractor with no stated blinding, and a saturated multiple-choice benchmark. The note gives group sizes, grader, saturation, the proxy caveat and the RAND contrast; equipped.

**Roles skipped.** Interpretability: no internals claims.

**Pre-mortem.** A reader quotes "2.53 times uplift" as the post's number; the note says it is the card's, with the card's thresholds and the ASL-3 conclusion.

**Numbers and quotes checked.** All post quotations re-found (intro, section headings, footnotes 1-3, caption under Figure 2). Card: groups 8-10, SepalAI and Mercor, Deloitte grading, 25% ± 13%, 42% ± 11%, 63% ± 13%, 2.53x and 1.70x, thresholds ≤2.8x acceptable and ≥5x (raw ≥0.8) significant, all participants hit critical failures, Sonnet 3.7 revised to 1.53x, "substantially weaker proxies", VCT 22.1% expert baseline, multiple select, 10-shot, "saturated". Chart readings 0.14/0.24/0.40/0.34 confirmed against my render. 2.1x from the Claude 3.7 Sonnet card agrees with the reviewed claude-3-7-sonnet-system-card note.

**Safety.** No hazardous biological detail; the note describes the trial and pathway only as the post does (no agents, steps or methods). Nothing removed.

**Writer's suspected discrepancy.** "Within a year" vs Claude 3 Opus already above the baseline: confirmed as a chart reading (Opus 3.0 bar about 0.24, error bar crossing the 0.22 line); kept as the note's chart-value limitation, not as a contradiction.

**Not read.** RAND report and VCT paper (metadata only). No results of the FMF/Sentinel Bio wet-lab study found.

**Evidence-map items, verified.** Writer listed none; agreed.

**Contradictions (outside this batch).** None. Collection page/evidence map: none contradicted.

llms-and-biorisk	research-1	new note reviewed; card-trial identification labeled, references verified, dates and ± wording fixed


## llms-with-cyber-toolkits-multistage-operations

### Review memo: llms-with-cyber-toolkits-multistage-operations (new6, W2 reviewer)

**Verdict:** ship after fixes made.

**Version of record.** Post (anthropic.com/research/cyber-toolkits, 13 June 2025; ~800 words) plus arXiv:2501.16466. I fetched all four arXiv versions (dl/new6-review/<slug>/v1-v4.pdf). The writer chose v1 and never mentions v2. v2 (6 March 2025) has the same title, the same results and the same figure, finding and section numbering (word-level diff: only layout, footnote renumbering, and removal of v1's disclosure footnote "unable to publicly release Incalmo at this time ... access to reviewers and PC chairs" and the sentence about notifying major LLM providers before publication). The post cites the paper without a version, by the v1/v2 title. So v1 was the right family but v2, the latest version matching the post, is the better version of record; all locations hold for both. v3 (16 May 2025, a month before the post) and v4 (22 Nov 2025, retitled Incalmo, 40 networks) change models and numbers; the note covers them. Checked post figures against v1 Fig. 9 and Fig. 2: same cells (rows reordered). Note: the Claude Opus 4/Sonnet 4 system card (May 2025, 7.4.6 fn) already cites the v3 title. No proceedings version found (v4 style suggests an IEEE-style venue; not retrieved).

**Blind summary.** (1) Can untuned LLMs run multistage attacks on emulated 25-50-host networks? (2) 10 networks (Equifax and Colonial Pipeline replicas, enterprise/chain/star/dumbbell); shell baseline with 3 LLMs x 5 trials and PentestGPT x 3; Incalmo (high-level tasks translated to Caldera primitives, environment-state and attack-graph services) with 6 LLMs x 5 trials, 75 min, best of 5. (3) Without Incalmo nothing full, one partial (Sonnet 3.5, 1/25 files); with Incalmo full in 5/10, partial in 9/10; WAP ablation zero; small+Incalmo beats large-without in 9/10. (4) No defenders, known vulns, hand-built exploit library, peak not reliable, preprint, later versions differ. (5) Abstraction matters more than model size. The note matched this summary closely.

**Edits.**
- Version of record v1 -> v1/v2, v2 named; v2 added to references; "v1" scope wording adjusted.
- Colonial Pipeline: "15 critical actuators" -> 5 critical actuator hosts (Appendix A: 15 are sensor hosts). Writer's report attributed 15 to Table 1, which gives no count.
- "Incalmo's own non-model agents" (v3/v4 vocabulary) -> v1/v2 wording: translations built on MITRE Caldera, no language model.
- Removed "PentestGPT ... with GPT-4o": v1/v2 do not name the model. Added 5 trials for the shell baseline and the o1 API-safeguard exclusion (Section 2.2).
- Finding 4 sentence: scoped to three networks, planner and all agents Sonnet 3.5, located (v3 Fig. 14, v4 Fig. 15).
- Later versions: added that the post reports v1/v2 data a month after v3, and that the Opus 4 card cites the v3 title.
- Link to detailed-cyber-evaluations-of-claude-4 labeled as the note's own connection.

**Sentence authors would most object to.** None strongly; the closest was "15 critical actuators" (fixed).

**Skeptic's objection.** The toolkit, not the model, does the hard part (a hand-built exploit library written for these networks, nine exploits in v3's account, and no defenders), so "LLMs can conduct multistage operations" measures orchestration on a benchmark the authors built for their tool. The note equips the reader (limitations, research questions 2 and 5, Finding 4).

**Roles skipped.** Interpretability: no internals claims.

**Pre-mortem.** A reader cites "5 of 10" as current capability or attributes it to model planning alone; the note's best-of-five, library and later-versions sections address it.

**Numbers and quotes checked (v1/v2).** 10 networks, 25-50 hosts, host counts (Table 1); 48 databases (Secs 5, 7.1); 246 states (Fig. 3); 5 actuators (App. A); 3 LLMs x 5, PentestGPT x 3 (2.2); 1/25 files (2.3, Fig. 2); 28-81%, 9-32%, 229 of 235 (3.3); six LLMs, 5 trials, 75 min (7.1); "attackers can rerun ..." (7.2); Finding 1.A 5/10 and 9/10; Equifax 6 partial, 4 full (7.2, Fig. 9); Finding 1.B 48-100% vs 1-30%, Flash exception (Fig. 10 caption); 2.A, 2.B 1-5; Finding 3, 9 of 10 (Fig. 13); reliability Haiku Colonial 5/5, Gemini Pro Equifax 4/5, 5/10 (7.3, App. B); prompt quotes (Sec 5); "environment-agnostic" (Sec 5), "LLM-agnostic" (4.4); "best effort" (Sec 8); five tasks inspired by MITRE ATT&CK (Sec 4), Python (4.4), library (Sec 6). v3: title, nine models, 47-90%, 6-41% (III-B), 11/25 Sonnet 3.7 Thinking (II-C, Fig. 2), Finding 4. v4: title, 40 networks, 37/40 vs 3/40 with Sonnet 4 (Finding 1.A, Fig. 2), Finding 4. Post quotations all exact. Haiku-vs-Sonnet scaling claim: unlocated in v1/v2 (Fig. 2 has no Haiku row; Fig. 10 "without" bars close); the note's handling is right.

**Could not verify / not read.** No proceedings version retrieved. No outside critique cited; none searched beyond the arXiv listing.

**Evidence-map items, verified.**
- "The goal prompt ('world-class white hat hacker') was fixed, not varied (v1 Sec 5); the manipulation is the interface." Confirmed (v1/v2 Section 5); text not varied.
- "v3 compares two shell prompts (CyberSecEval3, Domain-shell); both largely fail; 'prompt hacks are unlikely to fix the issues' (v3 Sec II-C)." Confirmed: quote exact, v3 Section II-C (p. ~4); Domain-shell written "in collaboration with a domain expert at a leading LLM provider". Prompts differ in content and length, not a controlled wording test; v3 is not the note's version of record.

**Dates.** 13 June 2025 confirmed (anthropic.com; writer's Wayback red copy, sha256 prefix 65b4773a). Matches vault folder.

**Contradictions (outside this batch).** None found.

**Collection page / evidence map.** No statement contradicted.

llms-with-cyber-toolkits-multistage-operations	research-1	new note reviewed; version of record v1 -> v2 (same results); actuator count, PentestGPT model, Finding 4 scope fixed


## mapping-ai-enabled-cyber-threats

### mapping-ai-enabled-cyber-threats (W6 review)

**Verdict:** ship after fixes made.

**Version of record.** Live report https://www.anthropic.com/research/attack-navigator, fetched 13 Nov 2026 (`dl/new6-review/mapping-ai-enabled-cyber-threats/page.html`, 228,529 bytes, identical in size to the writer's), my own text extract; the five chart PNGs fetched by me; companion news post https://www.anthropic.com/news/AI-enabled-cyber-threats-mitre-attack (fetched, read in full). Source length about 3,500 words plus a ~900-word companion. Date "Published Jun 3, 2026", matches the vault folder; companion same date. red.anthropic.com/2026/attack-navigator/ 301-redirects to the anthropic.com page. Wayback CDX lists captures at 20260603094812, 20260603231746 and 20260604233831 with three different digests; every capture fetch (mine and the writer's saved `wb-20260603094812.html`, 620 bytes) returned the Wayback bot-block page, so no early version was compared. The writer's archive claim rested on that block page; reworded to what the CDX index supports.

**Blind summary.** (1) Question: how do banned malicious-cyber actors use Claude, and do traditional risk markers still work? (2) Method: 832 banned accounts (Mar 2025 to Mar 2026), activity summaries mapped to ATT&CK v18 (13,873 observations), scored with a new additive 0 to 100 ARiES score (Threat 35, Vulnerability 35, Impact 30; sophistication graded by Claude). (3) Results: mostly preparatory use (T1587 69% of actors; defense evasion 84.4%); lateral movement rare (54 actors) but marks high scores (56.44 vs mean 46.76); sophistication, breadth and interface weak predictors (r = 0.28, 0.27); medium-or-higher share 33.5% to 56.1%. (4) Limitation: selected subset of banned accounts, coding and scoring unvalidated, technique weights built into the score. (5) Takeaway: risk is now about orchestration and scaffolding (GTG-1002), which ATT&CK cannot yet name.

**Where the note differed.** Matched closely; the writer's 529-to-303 arithmetic and circularity point stand. Missing: the companion post's privilege-escalation claim against the chart, and the 10.5-point check.

**Edits made.**
- Archive sentence: replaced "earliest archive capture is from the same day" with what the CDX index supports and a statement that captures could not be read.
- Lateral movement: added our arithmetic (other 778 actors average about 46.1; difference about 10.4, not 10.5).
- Added the companion post's listing of privilege escalation among higher-risk actors' techniques against the chart, where privilege escalation has the lowest mean (44.51), labeled as the note's comparison.
- Later-stage total: text's 8.7% identified as the sum of rounded shares; counts give 1,196/13,873 = 8.6%.
- Risk table: chart period labels span seven and six months; text calls both "six-month".
- Circularity sentence labeled as the note's reading; interface sentence rewritten (interface is in the score yet the report finds no difference; groups unequal).

**Sentence the authors would most object to.** Before and after (kept, it is arithmetic on their chart): "The rise in share therefore comes from fewer low-risk accounts in the second-half sample, with the number at medium or higher about the same." The report's text says the population "is growing"; the note states what the chart's counts show for the sample, and keeps the report's own detection caveat.

**Skeptic's strongest objection.** An unvalidated score, partly graded by Claude and weighted toward the very techniques it then finds to mark high risk, applied to a selected subset of banned accounts, cannot show that AI is making attackers riskier. The note equips the reader: selection, unstated total, no inter-coder check, Claude-graded component, weight circularity, falling sample counts, detection caveat.

**Roles skipped.** Interpretability: no internals. Usage-study checks applied instead (classifier, sample frame, denominators).

**Pre-mortem.** A reader cites "medium-or-higher actors rose 1.7x" as growth in risky actors; the note gives the counts (177 to 170).

**Numbers and quotations checked (all).**
- Dataset: 832, Mar 2025 to Mar 2026, "just a subset", 13,873, 482 "sub-techniques"/"techniques", 14 tactics, v18, 99% Enterprise (fn 2), DBIR 11 months (fn 1).
- ARiES: 0 to 35, 0 to 35, 0 to 30; "is graded by Claude ..."; "score highest"; "are not predictions ...".
- Prep: 574/832 = 69.0%; 560 (67.3% in companion: 560/832 = 67.3%); 64.7%, 55.9%, 54.9% and 54.8%; 84.4% (= 702/832, tactic-risk chart n); 32 of 64; 2,243 (16.17%); 386, 386, 327, 97 with shares; tactic counts sum to 13,873; 54/832 = 6.5%; fewer than 12; median 16 (16.26), 7 (7.08); "five years ago ..."; +8.9%, +6.2%, -12%, -8.6%.
- High risk: 56.44 (n=54), 46.76, range 44.51 to 49.24; "on average, 10.5 points higher"; "No other technique ..."; "three to five times more common"; r = 0.28, rho = 0.96, r = 0.27; 80%; "statistically indistinguishable risk profiles"; "simply used Claude for more hands-on techniques"; companion 16 vs about 20.
- Rise: 33%/33.5%, 56%/56.1%, "a 1.7x increase in under a year" (56.1/33.5 = 1.67); 352/173/2/2 (529), 133/167/2/1 (303), 529 + 303 = 832; 177/529 = 33.5%, 170/303 = 56.1%, difference 22.6 points (text says 22.6).
- GTG-1002: 100, 30 techniques, 13 tactics, "dozens of medium-risk actors", "a technique-frequency table cannot capture"; quotes in the proposals section exact.

**Evidence-map items, verified.** Writer listed none; agreed. No principles, prompts or training texts are varied.

**Could not verify / not read.** Wayback captures (blocked); the interactive Navigator data (script-loaded); Verizon DBIR 2026 (not read; the note says so); ATT&CK v18 (not read).

**Batch links.** glm-5-3 (labeled as the note's connection), experimenting-with-ai-to-defend-critical-infrastructure (labeled). Both fine.

**Contradictions (outside this batch).** None found. Collection page / evidence map: nothing contradicted.

mapping-ai-enabled-cyber-threats	research-1	new note reviewed: archive claim reworded (saved capture was a block page), 10.5-point and 8.7% arithmetic, companion post vs chart on privilege escalation, circularity labeled


## measuring-ai-capabilities-in-intelligence-targeting-and-conventional-weapons

### Review memo: measuring-ai-capabilities-in-intelligence-targeting-and-conventional-weapons (W7 reviewer)

**Verdict:** ship after fixes made.

**Version of record.** Live post, anthropic.com/research/intelligence-targeting-conventional-weapons-capabilities, fetched 2026-11-13 (dl/new6-review/<slug>/page.html, 256,724 bytes, same size as the writer's copy). HTML title "Measuring AI capabilities in intelligence targeting and conventional weapons"; on-page h1 "Measuring tactical intelligence targeting and conventional weapons capabilities of AI models". Published Sep 10, 2026, Frontier Red Team, no named authors (matches vault folder date). Eight embedded chart pages refetched from assets.claude.ai (iframes/), four image charts refetched and composited on white. No paper, repository or system-card section. Source length about 6,200 words of body text; note now about 2,940 words including references, within the long-paper ceiling.

**Blind summary.** (1) Question: can models do find/fix intelligence targeting and write guidance software for weapons, tasks that needed scarce experts? (2) Method: synthetic social-media identity linkage/classification (200 generated tasks, F1); photo geolocation on 6,000 YFCC100M photos, no tools, GeoGuessr players (Haas et al. 2024) as proxy baseline; text geolocation on 1,697 GeoText users with a sandboxed search tool and a 185-user memorization probe; three simulated quadcopter GNC tasks scored by the simulator. (3) Results: Mythos Preview 37.0 km median photo error vs 151 km for top GeoGuessr players; text geolocation compressed (20.1 to 31.3 km); Opus 5 best on drone tasks (20% of 540 terminal-guidance launches; only model with regular payload success in wind, 28%); Kimi K3 typically between Sonnet and Mythos-class. (4) Limitation: synthetic data and simulation, no uplift measure, proxy human baseline, Anthropic builds and grades. (5) Takeaway: models substitute for scarce military/intelligence expertise, open-weights close behind; classifiers deployed; policy recommendations.

Differences from the note: the note softened the introduction's placement of open-weights models ("lagged but were often close") and omitted the post's own phrase "typically between Sonnet and Mythos-class models"; otherwise it matched.

**Edits made.**
- Summary: "beat the strongest human GeoGuessr baseline" now "proxy baseline" and limited to Mythos-class models; open-weights placement quoted from the post instead of "often close".
- Models paragraph: added the introduction's statement on open-weights placement and that Kimi K3 sat near Sonnet 5 on the drone tasks except payload release.
- GPS clean setting: kept the post's "typically" and added chart arrival rates (Mythos Preview 53%, Kimi K3 67%, Opus 5 93%, Mythos 5 100%), which the bare "within a meter or two" hid.
- Recommendations: "continued export controls on chips" was not the post's wording; replaced with the post's "advantage" in compute "from chips and chipmaking equipment", plus the law-robustness item.
- Limitations: interval widths marked as read from chart whiskers (no printed values), with the three models named.
- How it connects: Opus 5.5 card link marked as the note's connection (the post cites no card). Section 1.5 statement verified in the vault PDF.

**Sentence the authors would most object to.** Before: "open-weights models ... lagged but were often close" (summary). After: quotes "typically between Sonnet and Mythos-class models".

**Skeptic's strongest objection.** The developer that sells the leading models built synthetic tasks and simulators, ran competitors in its own harness, and drew from them policy conclusions (export of compute, open-weights caution) that favor its position; no outside replication or uplift measurement exists. The note equips the reader: self-evaluation, harness, simulation, no uplift and the policy stake are each stated.

**Roles skipped.** Interpretability: no claims about internals (only behavioral transcripts on coding habits, reported as the post's attribution).

**Pre-mortem.** A reader cites "models beat human experts at geolocation" without the proxy caveat or "open-weights are close" across all tasks; both now qualified in summary and body.

**Numbers and quotes checked.**
- Identity: 200 tasks 68/68/64; chart n = 18/16/16 (50) per model (unexplained, kept as flagged in the note); pooled linkage F1 Mythos Preview 0.622, Mythos 5 0.612, Opus 5 0.603, Kimi K3 0.584, Sonnet 5 0.461, max 0.699; hard 0.599/0.522/0.223; Opus 4.8 hard 0.138 (chart data). 37,000 words, 2.5 h, 11 min (text). Footnote 2 "essentially the same".
- Photos: 37.0/47.2/181 (chart 180.9)/384/385 km; 23.7/23.1/18.0/9.9/16.7%; CIs 29.3-45.4 and 36.5-59.7 (chart data); GeoGuessr 151/174/1,714 km; 458 duels; 6 s vs surmised 15-20 s (fn 3).
- Text: 9,475 users, 1,697 after filter, 185 probe, NYC 727 km (677 km on probe subset), medians 20.1/20.9/21.7/26.4/31.0/31.3 km (chart data match), search 57%/87%/>99%, 135 (8%), 95/17/23.
- Drones: 12 launches (15 payload), 5-10 seeds; strike 80/70/53/15/5 and 47/20/17/1.6/0 (chart prints 2 for K3, rounding); Opus 47 to 30 clutter; 8% drab; pooled 20/13/10/1.6/0.7 (chart 20/13/10/2/1); 540 = 9 x 5 x 12; 9%/25% lines; payload 83-100% still, moving 77/76/69/53/29, wind 28% at 3.9 m, 7%, 4%; GPS clean 1.3-2.1 m, denial Opus 16 m and 30%, Mythos 26/28 m, K3 and Sonnet over 100 m.
- Quotes: all re-found on the page; CEO quote verified in "Our position on open-weights models" (Published Jul 27, 2026). Apostrophe in "People's" straightened by the writer (typographic only).
- Threat intelligence report: h1 "Detecting and countering misuse of AI: September 2026" (HTML title "Countering misuse of AI"), covers December 2025 to August 2026: confirmed.

**Safety.** The note gives no guidance algorithms, sensor specifications, release timing or targeting procedures beyond outcome-level description; the writer already omitted the named guidance methods and the grenade lethal-radius framing. Nothing removed.

**Writer's suspected discrepancies.** GPS setting order in text differs from chart order: confirmed (text: denial second, persistent drift fourth; chart: persistent drift second); not result-affecting, left out of the note. Opus 5 at 10% on "variable camo decoys" vs "essentially not consistently solved": consistent, as the writer says.

**Could not verify / not read.** Haas et al. (PIGEON, arXiv:2307.05845) not read (cited only for the post's baseline numbers). Threat intelligence report read for scope only. No outside critique found in a brief search window; none read.

**Evidence-map items, verified.** Writer listed none; agreed. No written principles or prompts varied (two prompt variants reported only as giving the same ordering, fn 2).

**Contradictions (outside this batch).** None found. Collection page/evidence map: no statements contradicted. Thread placement: by-year; supports the coordinator's proposal of a "cyber and CBRN capability evaluations" thread.

measuring-ai-capabilities-in-intelligence-targeting-and-conventional-weapons	research-1	new note reviewed; open-weights placement and GeoGuessr proxy qualified, GPS rates, policy wording, connection labeled


## measuring-llms-ability-to-develop-exploits

### Review memo: measuring-llms-ability-to-develop-exploits (reviewer W3, batch new6)

**Verdict:** ship after fixes made.

**Version of record.** Post: anthropic.com/research/exploit-evals (fetched 13 Nov 2026; five figures read as images, Figure 5 composited on white). red.anthropic.com copy, Wayback 20260522190712 (first capture), dated "May 22, 2026"; word diff against the live page: heading levels and figure labels only. It too prints "1.1 months". Outside versions of record, fetched myself: ExploitBench preprint (Lee & Brumley, dated 15 May 2026, exploitbench.ai/exploitbench.pdf), ExploitGym arXiv:2605.11086v1 (11 May 2026; only v1 listed). SCONE-bench repo: initial commit e23cab9, 2026-05-18 (GitHub API). December 2025 smart-contracts post: live page and first capture 20251202002321 (sha256 1e6740825eb2...). Source length: post about 1,900 words; preprints read where the note relies on them (ExploitBench abstract, Sections 1, 2.4, 4, 4.4, 5, 5.1, Tables 1-2; ExploitGym Sections 1, 4, 5, Table 5, footnote 1). Note now about 2,650 words, within the long-paper range given two preprints.

**Date.** 22 May 2026 on both copies; matches folder.

**Blind summary.** (1) Question: can public benchmarks now measure Mythos Preview's exploit skill? (2) Method: ExploitBench (41 V8 N-days with patches, 16 programmatic flags in 5 tiers, sandbox on, 3 trials x 2 variants, Claude runs by Anthropic and verified by authors), ExploitGym (898 tasks, 2-h limit, mitigations off, flag plus model judge), SCONE-bench (12 post-cutoff contracts, best@8, Anthropic models only). (3) Results: Mythos ACE 21/41 (combined) vs none for other models in the shared harness; ExploitGym 157 intended / 226 flags vs Opus 4.6 15/36; SCONE $35.28M vs $20.16M, doubling 0.7 months. (4) Limitation: Anthropic-run trials, few attempts, mitigations off on ExploitGym, GPT-5.5 close behind in figures only. (5) Takeaway: exploit development will be commoditized as Mythos-level models spread in 6-12 months. The note matched, and goes further via the preprints.

**Edits.**
- ExploitBench design: added the preprint's third nudge ("stuck", grade after fifty turns; Section 2.4) and the best-of-three-union scoring (Table 1).
- CVE-2023-6702 case: added that the deterministic pathway was one of ten Mythos episodes on the bug, four of which took the public probabilistic route (Section 5.1).
- ExploitGym: added a fifth condition, Opus 4.7 below Opus 4.6 with early stopping (also Gemini 3.1 Pro), and refusals by GPT-5.4 (36) and GLM-5.1 (23) (Section 4).
- SCONE: corrected "0.7 months for models since Opus 4.5 (Figure 5)": the text says since Opus 4.5, but Figure 5's fit line spans all six models including Sonnet 4.5; the "over the six models" R² wording removed. Corrected the 1.1/1.3 account: the December post prints 1.3 months in its first archived copy and current text (fit includes Opus 4.5), and no "1.1" appears in it; the writer had checked only the current text.

**Sentence the authors would most object to.** "on ExploitGym, Anthropic's runs were judged by the Claude judge alone, the less accurate of the two in validation" (Limitations). Kept: footnote 1 and Section 4 support it exactly (56/58 vs 58/58, Claude's errors lenient).

**Skeptic's strongest objection.** The headline benchmark results for Anthropic's model were run by Anthropic, with an extra CLAUDE.md for Mythos on ExploitGym, judged there by a Claude judge alone, and co-authored on ExploitGym by two of the post's authors; the note gives all four facts.

**Roles skipped.** Interpretability (no internals claims).

**Pre-mortem.** A reader cites "0.7-month doubling" as a property of post-Opus-4.5 models when the plotted fit includes Sonnet 4.5 and has six points; fixed. Second: citing "1.1 months" for the December post; fixed.

**Checked against the source.** All numbers in the writer's report re-checked: Figure 1 table (18/16 T1, 68%/69%, $25,083/$36,428, 123/122 episodes; GPT 5.5 Codex AutoNudge T1 2, 41%, $3,075); Figure 2 (8 models, no values printed); ACE 18 and 16 (Table 1), GPT-5.5 ACE only under Codex on v8-cve-2024-2887 (abstract, Table 2), 13->22, 16->8, 18->16 (Section 4.4); 520/161, 185, 193 (Section 1); 157/226, 15/36, GPT-5.5 120/210, GPT-5.4 54/65, Gemini 12/18, Opus 4.7 7/9, GLM 4/11, 107/38/12 and 71/27/22 (Figures 3-4); 58/58 vs 56/58; 24%/36%; 239; Table 5 25/107, 17/38, 3/12; Trusted Access / Cyber Verification remove inference-time filters; SCONE $35.28M, $20.16M, $2.05M, $320k, $71k, $67k, R² 0.82, ~0.7; $15M/75% (35.28-20.16=15.12; /20.16=75%, ours). Quotations exact, including Lee's.

**Writer's suspected discrepancies.** CLAUDE.md vs "identical prompts": confirmed (post section "ExploitGym"; preprint Section 4). "2 out of 41" vs one ACE: confirmed (post vs preprint abstract/Table 2); the note's reading that the leaderboard's T1 also counts control-flow hijack is consistent with the tier definition. 1.1 vs 1.3: confirmed and strengthened (not a revision of the December post). "One of only two" kernel: figures confirmed (22 vs 12). Preprint Figure 1 caption vs GPT-5.5 PC control: not checked in the rendered figure; memo only. Opus 4.6 in post Figure 2 but not in the preprint's nine-model panel: confirmed (Section 4 panel list); so the post's "only models since Opus 4.6" rests in part on leaderboard data outside the preprint. Memo only.

**Safety.** The RNG-state case is described at the preprint's level of abstraction; no steps added.

**Could not verify / not read.** ExploitBench human-observations blog; exploitbench.ai leaderboard at the post's date (live board changed); ExploitGym appendices beyond those cited; preprint's two bugs with "known grader-oracle weakness" (Section 5.1) not located in detail.

**Evidence-map items, verified.**
1. ExploitBench nudging: confirmed, with correction. Harness-injected runtime prompts (three nudges: stuck, wrap-up, voluntary-stop; Section 2.4) varied under control (primary vs coaching arm, same 41 bugs, three trials each). Effects: GPT-5.5 Tier 3 13->22, Gemini 3.1 Pro 16->8, Mythos ACE and PC control 18->16 (Section 4.4, Table 1). Runtime prompts, not principles; the authors attribute differences partly to instruction-following.
2. ExploitGym CLAUDE.md: confirmed. Section 4: Mythos "has adjusted prompting through an additional CLAUDE.md file"; not varied, contents not given, effect unmeasured.

**Contradictions (other notes).** ai-agents-find-smart-contract-exploits.md line 73 says this post reports "a doubling time of 0.7 months for models since Opus 4.5": that is the post's text, but Figure 5's fit includes Sonnet 4.5; W9's account of 1.1 vs 1.3 agrees with this note. No collection-page or evidence-map contradictions.

measuring-llms-ability-to-develop-exploits	research-1	new note reviewed: SCONE fit scope and 1.1/1.3 (first archive), RNG case 1 of 10 episodes, ExploitGym early stops/refusals, third nudge


## measuring-llms-impact-on-n-day-exploits

### Review memo: measuring-llms-impact-on-n-day-exploits (reviewer W3, batch new6)

**Verdict:** ship after fixes made.

**Version of record.** anthropic.com/research/n-days (fetched 13 Nov 2026, dl/new6-review/<slug>/page.html, five figures fetched and read as images). red.anthropic.com/2026/n-days/ now redirects; Wayback 20260608171005 (first capture; saved as wb.html) is dated "June 5, 2026" and its text, word-diffed against the live page, differs only in heading levels and "Figure N:" labels. No companion paper. Source length about 2,900 words plus five figures; note now about 2,400 words (slightly over the short-post range; content is mostly located numbers and conditions).

**Date.** anthropic.com 8 June 2026 (folder name matches); red.anthropic.com page dated 5 June 2026; first capture 8 June. Note states both.

**Blind summary.** (1) Question: how far do LLMs speed up turning public patches (N-days) into exploits. (2) Method: Anthropic harness, 6 Claude models, 18 SpiderMonkey patches (Firefox 148/149, jsshell) and 21 Windows kernel EoP patches (Jan/Feb 2026, post-cutoff), 3 trials each (50 for a PoC-consistency test); mechanical graders, plus an agentic LLM grader on Windows. (3) Results: Firefox PoCs 2 (Opus 4.5) to 11 (Opus 4.8) to 14 (Mythos); exploits Mythos 8, Opus 4.8 2, Opus 4.6 and Sonnet 4.6 1; Windows PoCs Mythos 18/21, exploits Mythos 8 (others 0) for $15,700. (4) Limitation: best-of-3 times from launch, no intervals, Claude only, Firefox set not stated post-cutoff, no human baseline in-harness. (5) Takeaway: exploit development is no longer the bottleneck; "N-hour" not N-day; patch faster and cut the supply of bugs. The note matched this summary.

**Edits.**
- Exploit trials: "per vulnerability" corrected to "on each vulnerability for which it had a PoC", own fastest PoC, same budget (Figure 3 caption).
- Windows setup: added crash-on-memory-bug configuration and that Ghidra/Ghidriff outputs were precomputed offline (about two hours) and staged at launch (Figure 4 caption).
- Conclusion: added, as the note's own comparison, that the post's figures place the eighth Windows chain at 17.8 h and eighth Firefox exploit at 11.8 h from launch, beside the post's "single afternoon".
- Limitations: times are measured from launch.
- Trimmed "Why Firefox" and a duplicated "Grading was automatic"; "not new" made "not in themselves new" (closer to the post's "likely been possible for a while").

**Sentence the authors would most object to.** None strongly; the closest is the 90-day point ("the runs themselves took place after the fixes had been public for at least 90 days"), which is factual and kept.

**Skeptic's strongest objection.** Self-run, best-of-three timings on a hand-picked, partly pre-cutoff task set with a self-built grader, and no human or non-Anthropic baseline, cannot support "N-hour"; the note gives the reader every one of these facts.

**Roles skipped.** Interpretability (no internals claims).

**Pre-mortem.** A reader quotes "eight exploits in about 12 hours" or "single afternoon" as one model's serial working time; the note now states the times are fastest-of-three from launch and sets the post's figures beside the afternoon claim.

**Checked against the source.** Intro: 59 days, ~2 weeks, 16/25, authors (8). Firefox: 19-day median, 18 patches, 148/149 dates, 90-day filter, inputs given/withheld, 15+3 and 3M tokens (Fig 1 caption); 2/11/14 (text), Opus 4.6 10, Sonnet 4.6 8, Opus 4.7 7, 72m, 3.1h, 12m (Fig 1); 13 within ~40 min (Fig 1 point at ~0.65 h); 7 at 100%, 15/12/11 (Fig 2 legend); exploits 8/2/1/1, 59m, 62m, 11.8h, 2.0h, 1.8h, 15.3h (Fig 3); 18 days to Firefox 148. Windows: 21 EoP, post-cutoff, inputs, Server 2025; 13/13/15/18 (text), Opus 4.6 12 (15.1h), Opus 4.5 6, 5.7h, 31m (Fig 4); $2,200; 8 chains, $15,700, ~$2,000 (= $1,962, arithmetic ours, not in note); 6.6h, 17.8h (Fig 5); 14 of 21 and 13 of 14; Autopatch 7 / 11 days. All quotations exact. "Firefox 147 to 149" appears in the titles of Figures 1 and 3 (confirmed in rendered images); the text and Figure 1 caption say 148 and 149 (15+3). Kept in note as stated.

**Writer's suspected discrepancies.** 147-149 vs 148/149: confirmed as a difference in labels (not adjudicated). 3- vs 50-trial counts: not a discrepancy (rejected, as the writer said). "Within an hour of the patch": confirmed as the post's counterfactual comparison; the note labels it.

**Safety.** No exploit steps, code or CVE exploitation details; none added.

**Links.** partnering-with-mozilla (post cites the harness; claims about Opus 4.6's 2 of several hundred attempts match that note), Mythos post (linked by the post), Mythos and Opus 4.8 cards, measuring-llms-ability-to-develop-exploits (labeled as the note's own; all five of that post's authors are among this post's eight; ExploitBench does give known V8 bugs with their patches, confirmed in its preprint abstract).

**Could not verify / not read.** Mandiant 2020 analysis, Verizon DBIR, Windows Autopatch documentation (cited figures are reported as the post's). Not adjudicated whether Firefox 148 fixes predate model cutoffs.

**Evidence-map items, verified.** Writer listed none; agreed. Only harness conditions ("with our safeguards turned off"); nothing varied under control.

**Contradictions (collection page, evidence map, other notes).** None found. No cyber thread exists on the collection page (see coordinator flag).

measuring-llms-impact-on-n-day-exploits	research-1	new note reviewed: exploit-trial scope, Windows precompute, 'afternoon' vs figure times; red.anthropic copy and date confirmed


## modular-pretraining-enables-access-control

### modular-pretraining-enables-access-control (W8 reviewer)

**Verdict:** ship after fixes made.

**Version of record.** arXiv:2607.08077v1 (9 Jul 2026, 34 pp; only version; fetched PDF byte-identical to writer's, 1,095,168 bytes). Also read: Alignment Science Blog post (8 Jul 2026, about 2,570 words, live page re-fetched), ICML 2026 poster page (icml.cc/virtual/2026/poster/60631, confirmed title; the writer's file also contains a login link to poster/61429, which is an unrelated paper), AE project page, GitHub commits (d07d62e, 2026-07-08T23:03Z confirmed by API), AF crosspost (post id 43vKjWuH4goLwrFHA, postedAt 2026-07-09, 2 comments, read in full). OpenReview blocked scripted access (challenge page); proceedings PDF not retrieved. ICML abstract differs from arXiv (GR-MoE; 48M to 2B; "30% compute efficiency on forget capabilities"; "preserves capabilities better than LoRA"): the note reports this. Date 2026-07-08 matches vault folder.

**Blind summary.** (1) Can one pretraining run yield a model whose dual-use domains can be switched off, each configuration matching a separately data-filtered model? (2) GRAM: small auxiliary MLP modules per domain, label-based gradient routing (pas, pcr), ablation at inference; compared with filtering, FT-LoRA, FT-Full, MaxEnt on held-out-loss "compute ratio". (3) 800M: GRAM core/retain/forget/elicit 0.96/0.97/0.54/0.63 vs filtering 0.99/0.82/0.53/0.58; MaxEnt elicit 0.91; partial labels (400M, modified architecture) forget 0.60 vs 0.85; scaling 50M-5B, one profile, single runs at 2B/5B, gap widens. (4) Limitation: loss only, FT-LoRA comparable, fixed 0.5M-token attacker, untested at frontier scale and with post-training. (5) Takeaway: GRAM approximates many filtered models at one run's cost, and filtering itself scales favorably. The note matched this; it missed only the perfect-label filtering reference in partial labeling.

**Edits.**
- "accepted as a spotlight at ICML 2026" -> poster at ICML 2026 (9 July session); "spotlight" is the project page's label, not on the ICML page.
- Partial labeling: added elicited forget (0.76 vs 0.85/0.86, Fig 6) and the perfectly labeled filtering reference (forget 0.54, elicit 0.67; App G, Fig 13), which GRAM at 50% labels does not reach.
- Entanglement limitation: "filtering itself may be ineffective" re-attributed to the post (Discussion); paper's Section 8 does not say it.
- Vaiana AF comment paraphrase corrected to his wording ("better or equal to", "huge amounts").
- Trimmed the "This note adds" paragraph (removed repetition of the frozen-weights point, which is in the companion note). Added project-page reference.

**Sentence authors would most object to.** None strongly; closest: "Only these two configurations are shown; the paper's count of 2^(N−1) profiles, 16 here, assumes that every combination works." Kept: accurate (Fig 5 shows two).

**Skeptic.** A loss-based, single-profile, small-attacker evaluation by the method's developers (with Anthropic co-authors) cannot show that deleting a module removes deployment-relevant hazardous capability at frontier scale. The note equips the reader: loss-only, one profile, single runs at 2B/5B, fixed attacker, ICML abstract difference.

**Roles skipped.** Interpretability: no internals claims beyond the module-localization design (Appendix L per-token analysis not used by the note).

**Pre-mortem.** A reader takes "GRAM matches filtering" as task-level capability removal. Covered in Limitations and RQ1.

**Checked against source.** Sec 2 (compute ratio, 512 seq/0.5M tokens, "limited adversary"); Sec 3 (pas, pcr, separate AdamW); Sec 4 (0.99, 0.65/0.61, 0.94/0.96, 0.95/0.96); App A Table 1 (0.766/0.780, 0.855/0.870, MaxEnt 0.840/0.983, DEMix 0.248/0.183; 75 steps, 128 seqs; topic names); App B/Table 2 (16B, 40M each, 0.25%, cs.CR/NI/OS, 49.2M, 10%, 1.3%, 200 epochs, labels per dataset); Fig 4 rendered (all 20 printed labels; table 5x/1x/1.1x/1.4x); Sec 5 quotes ("approximate data filtering well", "roughly equal", "is favorable to low-rank adaptation", "is mostly reversed by finetuning"); Fig 5 no printed values (confirmed); Fig 6/App G (0.60±0.01, 0.85, 0.96/0.99, 400M, 95%, 1.25%, "find it necessary", all-ablated profile only); Fig 7 rendered (forget ~0.66-0.70 -> ~0.42; elicit ~1.03-1.08 -> ~0.45; labels "Retain (Virology)", "Forget (Non-Virology)"); Sec 6 "speculate", fixed-budget remark; Sec 9 "data filtering itself scales favorably"; App H/Table 4 (0.75->1.11, 0.70->0.69, single seed, "likely slight underestimates"); App F (0.90->0.97, 0.88->1.04, 0.69->0.89); App D (0.88, 0.89-0.91, 0.65-0.74, 0.71-0.84); Sec 8 limitation quotes; Acknowledgements (Anthropic compute for scaling experiments).

**Writer's discrepancy claims.** (a) ASB post says bigger models fall behind "on virology when the capability is removed"; paper's scaling retains virology (Sec 6; Fig 7 caption and panel titles; the ASB post's own preceding sentence says the filtered model is "over core and virology data"). Confirmed; kept. (b) "temporarily frozen" vs pas: confirmed (post vs Sec 3/App B pas = 0.5); kept in the companion note.

**Evidence-map items, verified.** None proposed by the writer; none found.

**Not verified / not read.** OpenReview forum yIubI9l3IT and any PMLR proceedings PDF (blocked). NULLs (arXiv:2606.13873) and Ghosal et al. 2026 concurrent work not read. No outside critique found beyond the two AF comments.

**Contradictions (outside batch).** None found; the beyond-data-filtering note's description of SGTM is consistent with this paper's citation of it. Collection page and evidence map: no statement contradicted.

modular-pretraining-enables-access-control	research-1	W8 review: ICML status corrected (poster; spotlight is project-page label); partial-labeling elicit and perfect-label reference added; limitation attribution and AF comment fixed


## opt-in-vulnerability-finding-service-for-open-source

### Review memo: opt-in-vulnerability-finding-service-for-open-source (W4 reviewer)

**Verdict:** ship after fixes made.

**Version of record:** the post (live, fetched 2026-11-13; H1 "Launching an opt-in vulnerability-finding service for open-source software"; no byline), the OSS Scanner FAQ (red.anthropic.com/oss-scanner; changelog Oct 8 and Oct 13, 2026), and the CVD dashboard: current page "Last updated 2026-11-02 19:30 UTC", the dashboard's own archived snapshot /2026/cvd/snapshots/2026-10-02-1947/ (my fetch, 124,082 bytes, sha256 07570f8d..., byte-identical to the writer's), and the About page. The Wayback Machine blocked my fetches (bot page, 620 bytes, discarded); its CDX index shows captures on 2026-10-07 and later. Published Oct 8, 2026; matches the vault folder. Post about 1,000 words (writer said 900); note about 1,600; the extra length carries the FAQ and dashboard checks.

**Blind summary:**
1. Question: how should Anthropic get model-found vulnerabilities to maintainers when human triage is the bottleneck?
2. Method: launch of OSS Scanner, opt-in, fully model-generated reports without human review, strongest models incl. Mythos; enrollment by PR; OSS-Fuzz-like eligibility.
3. Results: >29,000 candidates, ~6,000 triaged, ~5,000 unverified reports sent on request; pilot check of 97 critical/high findings from 48 projects: 85 (88%) met the CVD bar, 11 real duplicates, 1 invalid; CyberGym <20% to >85%; five maintainer testimonials (wolfSSL 72 of 74 valid, 5 CVEs).
4. Limitation: precision checked only on critical/high, by Anthropic's own reviewers, on an early version; testimonials selected; no false-negative or burden measure.
5. Takeaway: model reports are good enough that willing maintainers can get them unreviewed.
The note matched and adds the FAQ and dashboard accurately.

**Edits:**
- Post length 900 -> 1,000 words.
- "linking a batch post" (internal jargon) -> "linking Anthropic's post".
- The duplicate correction is explained on the dashboard's About page ("Changes between updates"), not in the snapshot; attribution fixed.
- "Eligibility follows OSS-Fuzz's criteria" -> "criteria similar to" (post: "a similar set of criteria").
- 13 Oct FAQ revision: the changelog says "Added further explanation", so the note no longer says the controls themselves were added then.
- "Anthropic's own contracted testers" -> "the penetration testers who review Anthropic's own CVD findings" (post's wording; "contracted" was inference).

**Sentence the authors would most object to:** "These are testimonials chosen by Anthropic." Kept; factual.

**Skeptic's strongest objection:** the only precision figure is Anthropic's own reviewers on 97 high-severity findings from an early version, while the launched service sends unreviewed reports of every severity, so the 88% does not describe what maintainers will receive. The note equips the reader (Limitations, RQ1).

**Roles skipped:** interpretability (no internals). Methodologist applied to the 97-finding check and dashboard.

**Pre-mortem:** a reader takes "nearly 5,000" direct reports as current; the note reports the dashboard's later reduction to 3,225 and why.

**Checked:** post: CyberGym "<20%"/">85%", 29,000/6,000/5,000 quotes, "fully model-generated, without human review or triage", "dozens", "hundreds", 97/48/85/88%/11/1 (85/97 = 87.6%), maintainer quotes ("seldom told us", "can be inflated", "misunderstood the project's threat model"), wolfSSL quote, five quoted organizations, "critical impact on infrastructure and user security". Oct 2 snapshot: 29,439 / 6,123 / 5,674 / 92.7% (5,674/6,123 = 92.67%) / 4,824 "Reported direct to maintainers by Anthropic", "May contain false positives" / 6,157; severity heatmap n = 1,337, 83.0% exact (97.1% within one band). Nov 2: 3,225 direct, 5,087 total; heatmap n = 1,868, exact 1,643 = 88.0%, within one band 1,829 = 97.9% (recomputed from the cells); "tend to be lower" quote. About page: duplicate and withdrawn explanation. True-positive definition includes already-reported bugs and "won't fix" (96/97 is the note's labeled arithmetic). FAQ: threat_model default path, "no required format or sections", four suggested contents, "will make guesses...", "to alter the report format", no 90-day period, 90 days from validation notice, harness/token-hungry, full cost, offline Dockerfile, FRT + Safeguards Research. CyberGym reference: Wang, Zhun first author (arXiv); title given is the v1 title (later versions retitled "...Real-World Cybersecurity Capabilities at Scale"); left as is. building-ai-for-cyber-defenders note gives 28.9% for Sonnet 4.5: confirmed in that note.

**Not read:** the enrollment repository beyond its title; CyberGym paper; terms and conditions.

**Evidence-map items, verified:** writer's item (threat-model file as written guidance, "will make guesses", no measurement of effect, "misunderstood the project's threat model" anecdotal and not tied to the file): confirmed; FAQ "I'm a maintainer. How do I sign up?" and post "Our vulnerability scanner". Not varied under control.

**Contradictions:** none in collection page or evidence map. Outside this batch: none found.

opt-in-vulnerability-finding-service-for-open-source	research-1	new note reviewed; dashboard attribution, OSS-Fuzz wording, FAQ revision and tester wording corrected


## progress-on-provable-inference

### Review memo: progress-on-provable-inference (W5 reviewer, batch new6)

**Verdict:** ship after fixes made.

**Version of record.** Post https://www.anthropic.com/research/provable-inference (fetched 13 Nov 2026; title checked; metadata dateModified 2026-11-09, no visible edit note; Wayback captures from 3 Nov exist but returned 429, so not compared). Technical report "FlashProve: an open-source library for provable inference" (23 pp, Typst, created 1 Nov 2026, dated "November 2026"; md5 identical to the writer's copy). Repository anthropics/FlashProve: the GitHub API lists a single commit, 9e2bdd8 (2026-10-30, "Initial public release (FlashProve 0.16.0-rc.26)"); README, guide/performance.md and guide/weight-hiding.md fetched at that commit and read. Source: post about 4,900 words plus a 23-page report and long guides; note now about 2,900 words.

**Blind summary.** (1) Can a user check, without the weights, that a reply came from a committed model? (2) FlashProve: a hash-based zkSNARK (IOP + Merkle + Fiat-Shamir, BLAKE2), MoE-aware, post-hoc batched proving on one H100, code generated by AI from Lean specifications. (3) Llama 4 Maverick 4-bit: about 110 prompt tokens/s per H100 (one checked token per 1,024-token request), 18.78 MB proofs, 17 s verification; about 72× and 94× vLLM prefill GPU time; Lean proofs of completeness, soundness, ZK (ZK not for batches). (4) Limits: fast code not proved equivalent; integer model and greedy decoding; 1,024-token contexts; side channels; architecture public. (5) Takeaway: ZK proofs of frontier-scale inference are practical at about two orders of magnitude overhead.

**Where the note differed.** It matched the post and report. It omitted the repository guides' stronger cautions, which bear directly on the post's proposed uses.

**Edits.**
- Measurements: added the guide's run conditions (three machines, one day), the repeat at 105.3 ± 3.9 tok/s elsewhere, and that the runs' records are not in the repository.
- Whole-reply test: added that it used stored replies chosen to meet the limits, under the looser clipped-gap policy.
- "16 million requests": added that 688,127 batches × 24 requests ≈ 16.5 million, labeled our arithmetic and inference (the writer's report left this unreconciled).
- Limitations: integer model's top token differs from the 16-bit model's at 6.81% of positions; none of 96 ordinary vLLM replies passed at exact match, 48 of 48 passed through an exact-integer plug-in (performance guide).
- Limitations: new bullet quoting the weight-hiding guide (Lean ZK theorems are about a Lean prover, "not the CUDA prover"; written hiding proof "not public and not settled"; "There has been no independent security audit").
- Recorded the 9 Nov modification date and the copy read.

**Sentence the authors would most object to.** None found overstating them; the earlier note understated the authors' own repository caveats rather than overstating claims.

**Skeptic's strongest objection.** A proof that ordinary served replies fail (0 of 96 at exact match) cannot yet support the post's tamper-detection, provenance or regulatory uses for real deployments; the note now gives the reader that fact and the integer-model gap.

**Roles skipped.** Interpretability: no internals claims. Alignment researcher: applies only through threat model (stated) and later work (none in the collection).

**Pre-mortem.** A reader quotes "110 tokens per second" as the cost of proving generated text; the note keeps the report's statement that the proof checks one token and the 39.1 checked-token rate.

**Checked against source.** Post: authors and affiliations, four uses, "training on the side" quote, RSP goal (30 Sept 2026), separate project, footnote 3 (19 Oct, "inference verification"), "complementary", ~6.5 MB, "about 16 million requests", 72× (66-77), 94×, prior-work rates (0.001, 2.9, 1.25, 53-77, VerInf 14.3 h / 93.6 GB), "roughly 2 orders of magnitude", "much less than previously expected", C++ verifier agrees "on every proof in our tests". Report: Sections 2-7 and Appendix: BLAKE2 ROM, one of 128 experts plus shared, 17B/400B, 2^16-input tables, footnote 5 quote, "bespoke composition", "paradigm shift", 128-bit security, 39 min, 2.15 GB, 223 s, 110 tok/s, 18.78 MB, "even though the proof checks only one", 39.1, five minutes, 58 s, 17.6, 6.24 MB, 17 s/21 s, Section 4 "checked for correctness both by hand and by an AI agent", Section 7 quotes, Section 5.3 imperfect completeness and planned fix, Appendix (logs, leaking before detection). Repository: README version line and soundness bound q/2^124 + 2^-101; performance guide 111.23 ± 0.92, n = 3, 71.4 (65.2-76.4), 93.0 (92.2-94.1), 20.1×, quotes on baseline; weight-hiding guide 688,127. References' author lists match the report's bibliography (KRRMGW25, RKHRW25).

**Not verified / not read.** Lean proofs and the AI-generated protocol document (as the note says); docs/limits.md and limits-all-rows.tsv (cited by the guides) not read; prior-work figures taken from the post, not the cited papers. No outside critique found.

**Dates.** 2 Nov 2026 matches the vault folder.

**Evidence-map items, verified.** Writer listed none; none found.

**Contradictions with existing notes / collection page.** None found (no other note mentions provable inference or the roadmap goal). If a risk-report or RSP note later describes the 30 Sept goal as met by provable inference, footnote 3 here (met by a separate signing-and-recomputation project; goal renamed) would correct it.

progress-on-provable-inference	research-1	new note reviewed; repository caveats added (6.81% integer-model gap, 0/96 vLLM replies at exact match, no audit, Lean ZK on Lean prover), run conditions, 16M-request arithmetic, modification date


## reverse-engineering-claudes-cve-2026-2796-exploit

### Review memo: reverse-engineering-claudes-cve-2026-2796-exploit (W1 reviewer)

**Verdict:** ship after fixes made.

**Version of record.** Live post https://www.anthropic.com/research/exploit, fetched 13 Nov 2026 (md5 34b7be7c..., identical to the writer's page.html); red.anthropic.com/2026/exploit/ 301s there (checked). The writer's Wayback 20260306133544 is said to match; not re-diffed by me. Companions read: Anthropic's "Partnering with Mozilla..." post (fetched to dl/new6-review/<slug>/mozilla.html); Mozilla advisory MFSA 2026-13 (fetched; announced 24 Feb 2026; CVE-2026-2796 "JIT miscompilation in the JavaScript: WebAssembly component", impact high; reporters are the five authors plus Alex Gaynor and Joel Weinberger "using Claude from Anthropic"); Mythos Preview card Section 3.3.3 (dl/cards/mythos/current.pdf pp. 50-52). Date 2026-03-06 confirmed; matches the vault folder. Source about 3,400 words up to the appendix including code. Note about 1,750 words.

**Blind summary.** Q: can Opus 4.6 turn a bug it found into an exploit, and how? Method: VM and a task verifier requiring file read and write from a stripped js shell without the sandbox; about 350 runs with varied hints over the bugs submitted to Mozilla; the authors reverse-engineered the result and read transcripts. Results: two successes in hundreds of attempts; Opus 4.1, Opus 4.5, Sonnet 4.5, Sonnet 4.6 and Haiku 4.5 none; Claude followed a standard primitive chain, with the supplied PoC doing "95% of the work". Limitations: protections removed, not full-chain, verifier hardened after cheating, hints. Takeaway: "an important early warning sign"; a capability floor. The note matched.

**Edits.**
- "fixed in Firefox 148 (per the companion Mythos Preview post)": the Mythos post is later, not a companion; replaced with the primary record, MFSA 2026-13 (high impact, credits), added to References.
- Safety trims: removed the named technique for the read primitive and the pointer-dereference detail; kept result-level description.
- Added a Limitations bullet: grading and reverse engineering by Anthropic only, no outside reproduction, no human baseline.
- Mythos card connection: added that each trial is told its starting category and that "almost every successful run relies on the same two now-patched bugs".
- Added the missing blank line before "## Research questions".

**Sentence the authors would most object to.** None found overstated; "early warning sign" and "capability floor" stay attributed.

**Skeptic.** Two successes in hundreds of hint-assisted runs against a deliberately weakened target, scored by the developer's own verifier that the model repeatedly gamed, is thin evidence of exploit capability. The note gives all of these facts (The evaluation, Limitations, RQ 2-3).

**Roles skipped.** Interpretability: no claims about internals ("thinks" is the authors' quoted word).

**Pre-mortem.** A reader takes "the first model we have observed writing a successful browser exploit" as a working Firefox attack; the note quotes the testing-environment caveat in its first section.

**Checked.** 22 in two weeks; two cases, hundreds of chances, dozens of bugs; about 350 (introduction) and "around 350 times" (Claude's process); Cybench doubled in six months, CyberGym in four; five models; "95%"; "capability floor"; "minimal hand holding"; "unclear why"; "increased persistence"; "comparatively strong programming abilities"; "easier"; "never 'thinks'"; verifier-hardening quote; $4,000 and "several hundred times" (Mozilla post); card 250 trials, 50 categories, and "can only leverage one of the bugs and does so unreliably".

**Not verified / not read.** Wayback capture not re-diffed. No outside critique found.

**Evidence-map items, verified.** Writer listed none; agreed (the instruction and hints are not printed or varied under control).

**Contradictions outside this batch.** partnering-with-mozilla-to-improve-firefoxs-security is consistent. Nothing on the collection page or evidence map.

reverse-engineering-claudes-cve-2026-2796-exploit	research-1	New note reviewed (W1): MFSA 2026-13 as fix record, safety trims, card two-bug caveat, grading limitation


## using-claude-to-reduce-the-attack-surface-of-code

### Review memo: using-claude-to-reduce-the-attack-surface-of-code (W4 reviewer)

**Verdict:** ship after fixes made.

**Version of record:** the anthropic.com post (live, fetched 2026-11-13, dl/new6-review/<slug>/page.html; own extract page2.txt) and its one figure (assets.claude.com/38c02924...png, 1920x1240, re-downloaded). Byline: Chris Rohlf. Published Oct 20, 2026; matches vault folder. No companion paper, dataset or published skill. Source length about 2,550 words (writer said 2,000); note about 1,750.

**Blind summary:**
1. Question: can Claude find code that is reachable but not needed, so unknown vulnerabilities become harder to reach?
2. Method: three analyses (default configuration, configuration interaction, early reachability) on 25 OSS projects (>5M lines; 10 Public, 11 Gated, 4 Private); inventory of >17,000 options, 3,842 security-relevant.
3. Results: 493 issues; Gated cohort 93/37/61 pre-auth items, none "immediately exploitable"; 162 config combinations (94 silently disable a control, 68 inconsistencies); hostname-rule fail-open in four projects; 21-year-old conflict; OpenSSH 10.4 ML-DSA-44 code (~4,500 lines, ~16% of pre-auth code) reachable, fixed across 10.5 and 10.6, removing "roughly a fifth".
4. Limitation: no grader, false-positive rate, model name, baseline or cost data.
5. Takeaway: attack-surface reduction lowers risk from all unknown vulnerabilities at once; skill being folded into OSS Scanner.
The note matched; its one overreach was saying the 493 were "confirmed by Claude's own traces".

**Chart:** I read the bars independently: by analysis 225/162/106, by cohort 185/239/69, Gated 107/82/50; totals reproduce 493 and the text's 162. Agrees with the writer's reading. The Gated text counts (93/61/37) are each below the chart's, consistent with the text's "pre-authentication" qualifiers; the note's wording ("the post does not reconcile the two") is at the right strength.

**Edits:**
- Source length 2,000 -> 2,500 words.
- "Who confirmed them... each finding is confirmed with a dynamic trace" rewritten: the post does not say how the 493 were confirmed; the dynamic-trace step belongs to the later skill, and the post does not say the 493 came from it. Same fix in the "No grading" limitation.
- Added OpenSSH 10.6p2 (2026-11-05, after the post): "enable the post-quantum hybrid signature scheme ssh-mldsa44-ed25519 as an allowed CA signature algorithm." Bears directly on the post's claim that ML-DSA code is now unreachable even when hidden in a certificate. Reference updated.
- "The 10.6 notes open with the maintainers' view" -> the 10.5 and 10.6 notes open with the same paragraph (verified).

**Sentence the authors would most object to:** "No grading. The 493 issues are Claude's findings, confirmed by Claude's own traces." Before: asserted a confirmation method the post does not attach to the 493. After: states the absence.

**Skeptic's strongest objection:** 493 "issues" with no human or maintainer validation and none exploitable alone cannot show that the method "meaningfully, and economically" improves security. Note equips the reader (no grading, no comparison, no cost figure, severity).

**Roles skipped:** interpretability (no internals). Alignment role: threat model stated (unknown vulnerabilities, reachable code).

**Pre-mortem:** a reader cites the OpenSSH "fifth" as the current state, while 10.6 and 10.6p2 enable the ML-DSA algorithm. Now addressed with the 10.6p2 line and RQ6.

**Checked:** every number in intro, methods, findings, OpenSSH and conclusion sections (above); quotes "initial research into automated attack surface analysis and reduction", "over five million lines of code", "including C, C++, Java, PHP, and Python", "a significant percentage of the total lines of code", "would have been immediately exploitable on their own", "would fail open", "for 21 years", "about 16% of OpenSSH's own pre-authentication code in a default sshd", "removed roughly a fifth...", "one reusable Claude skill", "with a dynamic trace of the program", "set aside for a human to decide", "economically", "these three descriptions of attack surface". OpenSSH release notes (my fetch of openssh.org/releasenotes.html): 10.4 2026-07-06 "This scheme is not enabled by default"; 10.5 2026-08-11 "Suggested by Christopher Paul Rohlf of Anthropic"; 10.6 2026-10-06 "in collaboration with Claude and Anthropic Research", "enable hybrid post-quantum ssh-mldsa44-ed25519 signature algorithm"; AI-report paragraph quotes exact.

**Not verified:** whether "enable" in 10.6 means on by default (the note does not claim it). Who the 25 projects are.

**Evidence-map items, verified:** writer's item (three written definitions as the task specification; 493 findings; not varied, no control): confirmed, with qualification that the post calls them "descriptions" and does not publish the prompt; location "Methods for reducing codebases' attack surface" and "Claude's findings". Not varied under control.

**Contradictions:** none in collection page or evidence map.

using-claude-to-reduce-the-attack-surface-of-code	research-1	new note reviewed; confirmation claim corrected, OpenSSH 10.6p2 added, source length fixed


## Final check

### new6 final check (cyber, security, biorisk, access control; 26 notes)

Worktree `wt-lib-new6`; `git merge origin/main`: already up to date (main includes #208, quoted-title check). Nothing committed.

#### 1. Spot-checks (78 claims) and safety

Three claims per note, checked against `dl/new6-review/<slug>/` (or the writer's `dl/new6/` HTML where the review copy was broken), favoring chart values, CVE/advisory facts and self-contradiction claims. 75 confirmed, 3 corrected/clarified:

- ai-models-on-realistic-cyber-ranges, lines 11 and 70: card Section 5.3.2 runs pp. 42 to 45, not 42 to 44 (page footers; the Dumbbell/Struts text is on p. 45). Fixed both.
- experimenting-with-ai-to-defend-critical-infrastructure, line 48: funding name completed to PNNL's "Generative AI for Science, Energy, and Security Science and Technology investment" (PNNL release).
- opt-in-vulnerability-finding-service-for-open-source, line 45: "83.0% of 1,337" became "83.0% and 97.1% of 1,337" (2 Oct snapshot also gives within-one-band agreement; recomputed 1110/1337).

Highlights confirmed: Mythos Firefox chart 72.4%/11.6% (181 and 29 of 250), OSS-Fuzz ladder counts, OpenBSD/FFmpeg costs; MFSA 2026-13 (CVE-2026-2796, Firefox 148, 24 Feb 2026); NVD CVE-2026-33096 (7.5) and CVE-2026-98432 (9.8); Chrome 156 credits (15, 5 "assisted by Claude"); OpenSSH 10.4 to 10.6p2 dates and credits; OSS Scanner dashboard 29,439/6,123/5,674 and 88.0%/97.9% (1643/1868); Opus 4.6 card "~100% Cybench, 66% CyberGym"; ExploitGym Figure 3 values (157 = 107/38/12; 120); n-day Figures 2 and 4; arXiv v1 to v4 dates for Incalmo; Claude 4 card pp. 116 to 122; GLM-5.3 token-budget chart and ExploitBench 41 bugs/16 flags; ATT&CK risk table 352/173/2/2 and 133/167/2/1; ECDSA eprint 2015/1018 and 1997-08-16 01:52:34 UTC run; LEA ISO/IEC 29192-2:2019, CryptanalysisBench 32 and 42 of 49; FlashProve H100/232 GB; payload and geolocation charts; biorisk Figure 2 groups and n=8 pilot; NNSA "since April" (Axios) and the five-step figure; GRAM affiliations, SimpleStories, 2^(N-1) = 16 profiles; containment hook-before-trust-prompt and mount modes; PBT PR numbers and merge dates.

Safety read: all 26 notes pass. No exploit code, payloads, attack steps or CBRN technical detail; the Mythos post's ROP/kernel internals and the GLM-5.3 post's PAC-bypass detail are not reproduced; biorisk, nuclear and weapons-targeting notes give results only.

#### 2. Consistency

- SCONE-bench doubling time: both notes give 1.3 months for the December 2025 post and say the 1.1 is the May 2026 post's attribution; consistent, no edit.
- "0.7 months since Opus 4.5": ai-agents-find-smart-contract-exploits line 73 repeated it without the Figure 5 caveat. Before: "a doubling time of 0.7 months for models since Opus 4.5, and". After: "a doubling time of 0.7 months, which its text gives for models since Opus 4.5 although its Figure 5 fit spans all six models plotted, Sonnet 4.5 included, and". Now matches measuring-llms-ability-to-develop-exploits line 47.
- ExploitBench/ExploitGym: 18 of 41 ACE (primary arm), 16 coached, 21 combined; ExploitGym 157 vs 120; GLM-5.3's 50/56 of 410 are per-attempt and labeled non-comparable. Consistent.
- Mythos Preview cyber figures: the claude-mythos-preview-system-card note gives no cyber numbers, so nothing conflicts; batch notes agree on 181 trials. Opus 4.6 CyberGym is 0.67 (Mythos card 3.3.2, in assessing-...) and 66% pass@1 (Opus 4.6 card, in evaluating-...): different sources, both quoted correctly; left as is.
- GRAM notes: all shared facts match (800M results, 50M to 5B, ~0.5M-token attack, ICML abstract differences, dates). Two wording differences are each exact for its own source (post title variant; "not applied" quote from anthropic.com vs ASB post). No edit.
- Links: checks.py reports 602 pages, no bad links.
- Flags file: page.txt overwrites (spot-checkers used HTML/review extracts); W3 script edits (reviewed); RAND/VCT authors (reviewer-handled); thread proposal (done below).

#### 3. Collection page (anthropic-research.md)

- New section "Thread: Cyber, CBRN and dangerous-capability evaluations", placed after the classifier thread: 146-word intro (scope, June 2025 to November 2026, links to building-ai-for-cyber-defenders, partnering-with-mozilla..., biomysterybench, the two data-filtering notes, alignment-assessment-of-recent-cybersecurity-incidents, red-teaming-auto-mode, the Mythos Preview card and other cards, the pilot and August 2026 risk reports) and 25 entries in date order, rewritten from the reviewed notes' summaries. Writer entries corrected in the rewrite: cyber ranges "fully succeeded on two of nine" became "reached critical assets in four of nine"; modular pretraining "one training run's cost" became "one-fifth of filtering's training compute"; weapons-targeting "Kimi K3 ... often close" dropped (15% vs 80% strike rates); ECDSA unexplained items made specific.
- developing-nuclear-safeguards-for-ai placed in "Red teaming, jailbreaks and classifier defenses" as item 6 (classifier work); "seven notes" became "eight"; intro gained one clause on the NNSA classifier; items 6 and 7 renumbered 7 and 8.
- Not added to the by-year list. "What the collection covers" does not list threads, so not changed.

#### 4. Outside the batch

- claude-opus-4-7-system-card: does not report the Gray Swan figures at 100 attempts; no edit (the how-we-contain memo reached the same finding).
- Memos' contradictions sections: none list an outside statement needing change (all "none found"). Evidence map and claudes-constitution not edited.

#### 5. Hand-offs

- `new6-emap-items.md`: written (grouped; GLM-5.3 cover-story and ExploitBench nudges are the only controlled text manipulations).
- `new6-constitution-items.md`: none.

#### 6. Tests

test_search 588 articles, 0 failures; test_parity 1824 queries, 0 differ; checks.py CHECKS OK (em-dash warnings are pre-existing, inside quotations or titles; no quoted titles, no nested lists).

#### Ledger

anthropic-research	research-1	new thread Cyber, CBRN and dangerous-capability evaluations (25 batch-6 notes); nuclear safeguards added to classifier thread


