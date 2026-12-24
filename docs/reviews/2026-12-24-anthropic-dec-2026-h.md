## Batch H review: 7 corporate announcement notes

I applied guide v5's "Essays, policy posts and filings" section. I compared the writer's saved copies with the live pages: all ten main URLs (including the four IPO posts) returned 200 on 23–24 December and contained every key figure. My copies are in `C:/Users/mdelb/AppData/Local/Temp/claude/fd4543406a0af893/af94ea68-bddd-418a-a812-76c5e9873ded/scratchpad/anth/review/H/`.

**Checks that apply to all seven notes:**
- **Form:** no banned words, no em dashes and no CR line endings. Every `[[link]]` target exists, and each References section holds entries only.
- **Titles:** `tools/search/test_search.py` passes the own-title check for all 957 pages, so every Batch H title is the top result for itself. This was BM25F alone, because the local dense index is stale. The only failure is "split suggestion", which the writer's report says comes from other batches' pages.
- **Roles skipped in every memo:** the methodologist and interpretability roles, because these are announcements with no measurements or claims about model internals.

---

### 1. anthropics-initial-public-offering

- **Verdict:** ship after fixes made.
- **Version of record:** the four anthropic.com posts (s1-sec 26 Oct, roadshow-launch 10 Nov, anthropic-prices-initial-public-offering 18 Nov, ipo-close 20 Nov 2026).
  - The S-1, its amendments, the 424B4 and the 8-K were not read. EDGAR refused the requests and I did not try to get round it.
  - The filing details in the note (file no. 333-299633, accession 0001628280-26-067168, amendments of 2, 10 and 17 Nov, 424B4 of 19 Nov, draft statements from 1 June) come from the writer's EDGAR full-text-search results. I checked them against `edgar_fts*.json`. That search service answered and was not the blocked document server, so I don't count it as a workaround, but the coordinator may want to confirm that reading.
- **Blind summary:**
  - S-1 filed 26 Oct; listing planned on the Nasdaq Global Select Market as "ANT".
  - Roadshow: 825M shares at $70–78.
  - Priced at $83, above the range, and enlarged to 980M shares. Trading began 19 Nov.
  - Closed 20 Nov with the underwriters' option of 147M shares exercised: 1.127B shares, about $93.5B gross, about $91.6B of it to Anthropic.
  - A concurrent Class N private placement to seven companies raised about $26.0B; about $119.5B in total. The posts say nothing about governance.
  - The note matched this.
- **IPO arithmetic, all of which I recomputed:**
  - Share totals:
    - 801,351,354 + 23,648,646 = 825,000,000
    - 956,351,354 + 23,648,646 = 980,000,000
    - 980M + 147M = 1,127M
    - 956,351,354 + 147M = 1,103,351,354
  - Underwriters' options: 123.75M is 15% of 825M; 147M is 15% of 980M.
  - Proceeds:
    - 1,127M × $83 = $93.541B
    - 1,103,351,354 × $83 = $91.578B
    - 313,253,007 × $83 = $25.99999958B
    - $93.541B + $26.000B = $119.54B
  - Banks: 2 + 8 + 7 + 5 = 22.
  - All correct. No claim in the note rests on the S-1 text, and the note says so.
- **Edits:**
  - Research question 2: "suppliers and cloud partners" (the note's own label) changed to "seven chip, cloud and software companies".
  - Limitations: the sentence said the "Class N terms" might not have "survived the offering", but they had never been described before it. It now asks what the Class N terms are, and whether the Trust's authority and the fund commitment survived.
- **Sentence the authors would most object to:** none material. The closest was the "suppliers" label, fixed as above.
- **Skeptic's strongest objection:** the issuer's own notices hide the governance terms that matter (Class N rights, the Trust's powers). The note says exactly that, and defers to the S-1.
- **Pre-mortem:** a reader takes the S-1 metadata as if the note had read the S-1. The note labels it "document not read".
- **Could not verify:** S-1 contents, Class N rights, whether stockholders approved the fund.
- **Contradictions with the collection page or other notes:** none.

### 2. christopher-stubbs-joins-the-long-term-benefit-trust

- **Verdict:** ship after fixes made.
- **Version of record:** the post of 21 Oct 2026 (live copy matches), plus the Public Benefit Report landing page (canonical URL /public-benefit-report, as the reference gives it).
- **Blind summary:**
  - Harvard physicist Christopher Stubbs (Dean of Science 2018–24; High-Z team 1998; Rubin Observatory; JASON) joins the Trust.
  - Quotes from Stubbs, Daniela Amodei and the chair, Neil Buddy Shah.
  - The Trust "has the authority to appoint a majority of Anthropic's board", and trustees are independent.
  - The first Public Benefit Report was published "this week", measured against five pillars the trustees helped define.
  - The fund commitment is restated. Stubbs joins Shah, Fontaine and Bernanke.
  - The note differed in one place: it said "the Trust has four trustees", but the post only names the people he joins.
- **Edits:**
  - Summary: "names the four current trustees" changed to "names the three trustees he joins".
  - Body: "With Stubbs the Trust has four trustees…" changed to name the trustees he joins and say the post does not state whether that is all of them.
- **Sentence the authors would most object to:** none. Before and after are the trustee-count sentence above.
- **Skeptic (legitimacy):** the Trust's powers are described only by the company it oversees. The note gives that fact and the absence of any linked charter.
- **Pre-mortem:** the inferred trustee count. Fixed.
- **Checked:**
  - All quotes.
  - Date gaps: 3 days to the fund post, 5 days to the S-1.
  - The pillar list.
  - Linked claims in august-2026-risk-report (RSP v3.2 lets the Trust request external review, not yet used) and focus-areas-for-the-anthropic-institute (agenda written with the Trust).
- **Could not verify:** the trustees' assessment in the report; the Bernanke appointment post, whose saved copy is a "Not Found" page.

### 3. investing-in-the-public-benefit

- **Verdict:** ship after fixes made.
- **Version of record:** the post of 18 Oct 2026 (live copy matches).
- **Blind summary:**
  - 5% of shares committed, subject to stockholder approval, to a wholly owned LLC fund.
  - 2% more at the board's discretion per 50% value rise above a baseline.
  - No lobbying or political giving.
  - The $200M labor commitment; the founders' 80% pledge; about half of employees in the donation match.
  - "Roughly 20%" of shares in total; details to come.
  - The note matched this.
- **Edit:** "The fund is for what the company cannot easily do" (the note's paraphrase) changed to the post's "increased flexibility and scale".
- **Sentence the authors would most object to:** that paraphrase. Fixed.
- **Skeptic:** a pledge is not a donation, and the 20% figure is not broken down. The note already says both.
- **Pre-mortem:** a reader treats the 5% as done. The note keeps "subject to stockholder approval" and the board's discretion.
- **Not read:** the Economic Futures Research Fund agenda post that the post links.

### 4. expanding-the-gsa-partnership

- **Verdict:** ship after fixes made.
- **Version of record:** the post of 27 Oct 2026; the 12 Aug 2025 OneGov post; the claude.com article confirming Claude for Government went generally available on September 30, 2026.
- **Blind summary:**
  - 40% off Claude Enterprise, Claude for Government and the API, on all purchase channels, including state, local, tribal and territorial governments.
  - Estimated $1B in savings, no minimum spend.
  - About 500 organizations; weekly active users up about eightfold since February; usage about 20-fold in a year.
  - Seven bullet examples (Utah is the only named one).
  - FedRAMP and DoD Impact Level authorizations.
- **Writer's suspected discrepancies:**
  - The SLTT bullet is not a use case: confirmed.
  - The post's typo ("countries largest"): it is in a part the note does not quote, so no action.
- **Edits:**
  - Lead: "unsourced except for one named state pilot" was wrong, because Utah is named but not sourced either. Now: none linked to a source, only Utah named.
  - Utah: the self-reported caveat is now attached to the hours figure, with the post's full quote.
  - SLTT bullet: now quoted as the post's "SLTT cyber defense program", noted as a program rather than a use of Claude.
  - 2025 offer: now marked as the note's connection. The post does not link it; the page shows it only in a "related" card.
- **Sentence the authors would most object to:** "unsourced except for one named state pilot". Fixed as above.
- **Skeptic:** vendor-selected, unsourced figures. The note equips the reader to judge this.
- **Pre-mortem:** a reader cites the $1B as an independent estimate. The note says it has no stated method.

### 5. advancing-the-model-hardware-standard-with-arm

- **Verdict:** ship after fixes made.
- **Version of record:** the post of 16 Dec 2026; the August preview post (live version with the 16 Dec update note); Arm's newsroom post (datePublished 2026-12-16).
- **Blind summary:**
  - Arm is named a "leading co-developer" of MHS, after working with Anthropic and HHMI Janelia "for the past year".
  - Arm extended MHS to networked fleets and low-power devices.
  - Partners: Infineon, NXP, Universal Robots, AWS (Strands Agents) and Oracle.
  - Plan to open-source the standard. No measurements.
  - The note matched this.
- **Writer's suspected discrepancies:**
  - "For the past year" against Arm's "last March": not confirmed. "Last March" is ambiguous in a December post, and both are approximate. The note reports both without asserting a conflict, which is right.
  - Oracle "is exploring" (Anthropic) against "has joined the MHS research preview" (Arm): both true. I added Arm's wording in a clause.
- **Edit:** the Oracle clause above.
- **Sentence the authors would most object to:** none.
- **Skeptic:** the safety design is asserted, not evaluated. The note says so.
- **Pre-mortem:** a reader takes MHS safety limits as evaluated. Covered.
- **Not read:** the MHS specification and Device Connect.

### 6. donating-agent-skills-to-the-agentic-ai-foundation

- **Verdict:** ship after fixes made.
- **Version of record:** the post of 22 Oct 2026, plus the MCP donation post of 9 Dec 2025, which confirms the AAIF was co-founded with Block and OpenAI ("last year").
- **Blind summary:**
  - Agent Skills donated to the AAIF: name, logo, GitHub organization and agentskills.io domain.
  - More than 70 platforms; 1M skills published; nearly 280M installed.
  - Launched October 2025; published as an open standard December 2025.
  - Maintained by engineers serving as individuals; lead maintainers Soria Parra and Murag.
  - Proposed roadmap.
  - The note matched this.
- **Edit:** the "governance documents, which the post does not link" sentence now adds that the post links the specification, its GitHub repository and a Discord server.
- **Sentence the authors would most object to:** none.
- **Skeptic:** vendor neutrality is only a stated commitment. Covered.
- **Not read:** the agentskills.io specification.

### 7. open-call-for-guest-investigators-in-the-life-sciences

- **Verdict:** ship after fixes made.
- **Version of record:** the post of 22 Oct 2026, plus the program page.
- **Blind summary:**
  - Call for principal investigators at academic, nonprofit and government labs in five fields.
  - Projects of 8–12 weeks with Anthropic researchers, at no cost.
  - Joint publication with data and code open-sourced; investigators keep rights to their data and follow-on work.
  - Public information only; applications open about 14 days. No results reported.
  - The note matched this.
- **Writer's suspected discrepancies:**
  - "Our models and harnesses" against "research models and internal harnesses": confirmed as a difference in specificity. The note's "Which models" section reports it correctly.
  - Notification "about 14 days after close" against "aim to decide within 14 days": both reported, attributed to each page.
- **Edit:** the Life Sciences Verification Program was described as giving "vetted scientists" access, which is the note's inference. Now: scientists can apply for "direct access to our most capable publicly available models for biology", quoting the post.
- **Sentence the authors would most object to:** the "vetted scientists" wording. Fixed.
- **Skeptic:** selective publication of outcomes. The note raises it as an open question.
- **Pre-mortem:** a reader assumes unreleased models are in use. The note says neither page names the models.
- **Biology check:** no operational detail.

---

### Ledger lines

```
anthropics-initial-public-offering	research-1	four IPO posts; arithmetic verified; S-1 unread (EDGAR refused), metadata only; Class N wording fixed
christopher-stubbs-joins-the-long-term-benefit-trust	research-1	trustee count no longer inferred; quotes and dates checked
investing-in-the-public-benefit	research-1	fund paraphrase replaced by post's wording; terms and conditions checked
expanding-the-gsa-partnership	research-1	sourcing claim corrected; Utah self-report scoped; SLTT bullet labeled; 2025 link marked as note's
advancing-the-model-hardware-standard-with-arm	research-1	Oracle verb from Arm added; past-year vs last-March not a discrepancy
donating-agent-skills-to-the-agentic-ai-foundation	research-1	governance-link sentence corrected; figures and dates checked
open-call-for-guest-investigators-in-the-life-sciences	research-1	verification-program description now quotes post; model wording checked
```

### Suggested links from existing notes

The writer's list, all targets checked as existing:
- august-2026-risk-report → christopher-stubbs-joins-the-long-term-benefit-trust (its Trust/RSP v3.2 sentence)
- focus-areas-for-the-anthropic-institute → christopher-stubbs-joins-the-long-term-benefit-trust
- trustworthy-agents-in-practice → donating-agent-skills-to-the-agentic-ai-foundation (its MCP/AAIF bullet)
- early-progress-on-accelerating-drug-development → open-call-for-guest-investigators-in-the-life-sciences
- Weaker, and to be marked as the note's own connection if used:
  - project-fetch-phase-two and how-claude-performs-on-robotics-tasks → advancing-the-model-hardware-standard-with-arm (the MHS post cites neither)
  - labor-market-impacts-of-ai → investing-in-the-public-benefit (the fund post links only the Economic Futures agenda)

### Collection-page placement

- All seven go under 2026 in the by-year list.
- MHS could also go in the Agents/tools thread, beside Agent Skills.
- Guest investigators goes at the end of the Claude for science thread.
- The IPO, Stubbs and public-benefit notes would fit a governance thread if the coordinator creates one. Otherwise they go by year only.

### Other notes

- I ran no git commands and did not touch the collection page, the evidence map, other notes or the vault.
- The IPO note is 1,191 words for four posts of about 1,500 words combined. It is proportionate because of the arithmetic check.
- Titles keep the collection's sentence-case post-title convention.
