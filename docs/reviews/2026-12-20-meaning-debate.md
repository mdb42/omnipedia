# The "Meaning" debate (style guide, 2026-12-20)

The owner found the library "fixated on integrity and precision, with very little regard for reader delight,
demonstrated curiosity, a search for meaning", and asked for a Meaning section in the style guide, settled by a
multi-model debate, with their earlier IR drafts (`vault-library/information-retrieval/IR Draft Examples/IR-1 .../IR-1.1.*`) offered as
models of good informative writing. This records how the debate ran and what it settled. The full papers are in the
vault (`vault-claude/style-guide-meaning-debate-2026-12-20/`), not here, because they quote the unpublished
drafts.

## How it ran

- **Draft.** Claude Opus 5.5 (agent) wrote a first Meaning section: ten rules, a voice sentence, a new closing rule
  and three proposed checks (commit before this record on PR #383).
- **Reviewers.** Codex (`codex exec`, read-only, OpenAI), Gemini 4 Neon through the Antigravity CLI (sandboxed,
  read-only), and a separate Claude instance, each in an isolated folder holding the guide, the decisions file, six
  live pages (`detecting-outliers`, `dbscan-outlier-detection`, `vector-space-model`, `symmetric-groups`,
  `scaling-monosemanticity`, `information-retrieval`), three IR drafts with their two style lists, and the 21 lines
  matching "completes".
- **Round 1:** an independent position paper each (diagnosis, the IR drafts, rule by rule, voice, agents and people,
  rewrites of the `detecting-outliers` opening and of one closing, three recommendations). Gemini read seven of the
  files (no directory listing in its sandbox); it read the rest in round 2.
- **Round 2:** each read the other two papers and gave a final recommendation.

## What all three agreed on

1. **The diagnosis, narrowed.** The bodies of the best live pages already carry meaning (the 8 mm Hg diastolic
   paragraph, the masking passage, "the methods answer different questions", the clock image in `symmetric-groups`,
   the DBSCAN density failure). It is lost at the edges (results-first openings, map and placement paragraphs,
   recap-and-announce closings) and in **flat salience**: a paragraph gives a dozen verified numbers at the same
   volume, and the reader must find the one that matters.
2. **Necessity is the central rule.** Show the case a simpler approach gets wrong before the machinery that fixes it
   (the IR list's "build concepts through logical necessity rather than declaration"). It replaces the draft's "The
   question first", "The surprise named" and "Momentum", which would each have produced a formula: a rhetorical
   question per section, manufactured surprise, a "so what" sentence per result.
3. **Rules scoped by page type,** and **two voice modes**: an explaining colleague for articles and collection
   pages, an impartial analyst for reading notes, evidence maps and experiment reports. Voice defined by what the
   writing does, not by a disposition: "curious because they are" asks a model to perform curiosity, and models
   perform it with "remarkably" and rhetorical questions.
4. **A mechanism is a claim.** "Why it works" is the strongest rule, with a guard: derive the mechanism or locate it,
   and say so when a source measures an effect without establishing its cause.
5. **The colleague test leaves the style guide.** Matching a second reader's answers to the writer's rewards writing
   to one's own answers. In its place, for the pilot: a blind, cross-family transfer test (below).
6. **Every rewording needs a fact check.** All three demonstration rewrites changed or mis-scoped a fact without
   adding a numeral: an off-by-one ("the other 5,232" where 5,232 is the total), a masking claim stated more widely
   than the page's own Problem 3 allows, and a processing rule attributed to the survey rather than the site's table.
7. **The IR drafts: emulate the moves, not the length or register.** Worth taking: necessity, a sentence that
   interprets a formula (smoothing as balancing a document's evidence against the collection's), small counter-cases
   ("jaguar", invest/investigation), a named open tension in a field, synthesis across neighboring methods. Not worth
   taking: inflation, bare-label strength and limitation lists, recap closings, unsourced generalizations and the
   drafts' known errors. Net length on full articles: near zero (the moves cost a few hundred words, recovered from
   map paragraphs, table recitals and recaps); thin topic pages may grow by 150 to 300 words.

## Where they differed, and how the guide settles it

| Question | Positions | In the guide |
|---|---|---|
| A synthesis paragraph in every article | Claude and Gemini: yes; Codex: no quota, a worked comparison can do it | "Step back" applies where a page treats several methods; a worked comparison counts |
| What the deletion test protects | Codex: fact, inference, orientation, intuition, checks of understanding; Claude: not orientation (the map-paragraph loophole) or checks (against "Reference, not instruction") | Fact, inference, intuition |
| A first-sentence lint | Claude: 30 words on the opening only; Codex and Gemini: drop it (it passes the dense math sentence and fails honest empirical ones) | A review rule on the article view's first sentence, no lint |
| Writing about the writing | Codex: allow it where it helps; Claude and Gemini: a closed list of exemptions, and placement out of the prose | Closed exemptions; placement to be shown from front matter once the tabs exist |
| Tic-word flags | Claude and Gemini: flag them; Codex: score nothing | `performed-interest`, a flag for the reviewer, never a score |
| Testing more length in the pilot | Codex: a restrained and an expansive revision of several pages; Gemini: only on thin topic pages | Two pairs in the pilot (one topic page, one article) |

## Findings about live pages (not applied; content fixes wait for the owner)

- `vector-space-model`: "a document that matches only part of the query still appears, ranked below those that match
  more" is false under term weighting (one rare matching term can outrank two common ones).
- `detecting-outliers`: "The diastolic value is not a measurement at all" overstates: 8 mm Hg was a real reading, and
  the site's zeros-as-missing rule made it the mean. "Both are outliers by any rule" is a universal the page does
  not support. The local outlier factor's motivating case comes after its definitions.
- The draft's own cosine example ("doubling every count leaves its score unchanged") was false under sublinear
  term frequency; the guide now scales the vector instead.
- Of the 21 lines matching "completes", 7 are completion closings: irreducible polynomials, maximum entropy,
  multinomial regression, parsing Boolean queries, RSA, standard scores and subrings. The others are body prose, so
  the lint matches multi-word phrases only.
