# Library style guide

Every library page opens with a summary of what it covers. Its first paragraph, of about 150
words, states what the page establishes, with its conditions and its main limits. Every section can
be read alone. Every claim stands at the strength of its evidence, with its source located, and
anything the site adds is labeled as the site's. Every number is located in a source or computed
by a script. Pages name books and other pages by title, never by a place in a course. Each page
type has a required structure, and each rule names how it is checked. Limits: this guide does not
cover review procedure, the experiment-report type is provisional, and several of the checks it
names are proposed and not yet built.

## Scope and use

This guide governs how every page in the library is written, including the pages merged from the
Academics section. It replaces `docs/guides/wiki-style-guide.md`. Review procedure stays in the
review guides, such as `docs/anthropic-library-review.md`. Where a review guide and this guide
differ on how a page is written, this guide governs.

- **Rules in force.** The guide states the current rules and carries no history. An amendment
  rewrites the rule it changes, in place. It never adds a section that overrides an earlier one.
  Dated decisions and their reasons go in `docs/guides/style-guide-decisions.md`.
- **Handles and checks.** Each rule has a bold name, used to cite it in review memos and lint
  output. Each rule ends with its check in parentheses: *lint* (a named check run by a script),
  *script* (a number or figure regenerated and compared) or *review* (a reviewer's judgment). The
  table under "Checks" says which lints exist. A rule's name is for writers and reviewers. It never
  appears in a page as a heading, a label or an announcement ("The deeper principle here is...").
  A rule is met by what the page does, not by naming it.
- **Reasons.** A rule states or implies its reason. Where following a rule on a particular page
  would defeat that reason, break the rule and record why in the review memo. Two groups are never
  broken: the rules under "Claims and evidence", and the conventions, whose point is that the
  choice is made once.
- **Precedence.** When rules pull apart, accuracy comes first, then the reader who will act on the
  page, then ease of reading. The rules under "Meaning" serve the reader who will act.

## Aims and readers

The writing has two aims: epistemic integrity and reader delight. Integrity means that a reader
can tell from the page what is claimed, how strongly, on what evidence, and what would change it.
Delight means that the ideas carry the interest: the example is concrete, the proof is complete,
and no sentence has to be read twice. Depth varies with the page and its reader. Accuracy does
not. Integrity's rules are under
"Claims and evidence" and are never broken; delight's are under "Meaning". Neither is traded for
the other: a vivid page with an overstated verb is wrong, and an exact page that gives no reason
to care has failed its reader too.

Three readers, in order of priority:

1. **A reader who will act on the page**, human or model: cite it, build on it, run the method, or
   decide whether the source is worth reading. This reader needs the claim at the strength its
   evidence supports, where it comes from, and what would change it.
2. **An agent reading through the search API or the MCP server.** It may receive only the opening,
   or only one section. So the opening carries the result, and every section stands alone.
3. **A newcomer to the subject**: a graduate student or working professional with technical
   literacy and no prior knowledge of the topic. This reader needs the concrete case, every term
   defined before use, and every step of a proof.

When these readers want different things, the order decides, and the page serves the others close
by. The results paragraph serves the first two readers: agents receive it first, and the site shows
it on the page's Results tab. The article itself, which opens with the example, serves the third
reader and the first.

## Page types

A page has one type. Material of another type goes on its own page and is linked.

| Type | What it does | Rules |
|---|---|---|
| Collection page | Introduces a collection, subject or thread and lists its pages in reading order | "Collection pages" |
| Article | Explains a subject, with examples, derivations and proofs | "Articles" |
| Reading note | Reports one source: a paper, post, card or document | "Reading notes" |
| Evidence map | Indexes, question by question, what the notes report | "Evidence maps" |
| Experiment report (provisional) | Reports a result the site produced | "Experiment reports" |

## The opening

Every page opens the same way, because the opening is often the only part that is read.

| Part | Job | Limit |
|---|---|---|
| Summary (front matter) | What the page covers, in page order | 110 words for an article, 80 for other pages |
| First paragraph (results) | What the page establishes, with conditions and main limits; shown on the Results tab | About 150 words, a guide rather than a hard limit; lint flags over 150 |

Articles continue with three short paragraphs (see "Articles"). Collection pages replace the first
paragraph with a scope paragraph (see "Collection pages") and have no Results tab.

- **Summary.** The front-matter `summary` says what the page covers, in the order the page covers
  it: at most 110 words for an article, 80 for other pages. Search results and lists show it, so it
  names the subject, the main results and the running example. (lint: `summary-length`, proposed,
  a warning)
- **Results first.** The first paragraph states what the page establishes: the theorems with their
  hypotheses, the numbers with their conditions, a source's main findings with its models and
  scale. It states results and does not announce them ("as we will see"). Aim for about 150 words.
  Lint flags a first paragraph over 150, counting each math span as one word; the flag is a
  warning, and the meaning comes first: a condition is never cut to fit (owner, 2026-12-23).
  Nothing else is cut to make room either: the example moves to the second paragraph. An opening that cannot hold the main
  results within the limit is a sign that the page should be split. (lint: `opening-length`)
- **Limits in the opening.** The results paragraph ends with the main limits on what it states:
  what a source did not test, the cases where a method fails, the assumption a result leans on.
  Introduce two or more with "Limits:". A theorem's hypotheses belong in its statement and need no
  separate sentence. (review)
- **Results in words.** State the opening's results in words and numbers. Use a symbol there only
  when the result cannot be said without it. A long formula stays in its section, and the opening
  says that the page gives it and what it counts. The opening is the part most often read as
  extracted text, where typeset mathematics degrades. (review)
  - *Works in an opening:* "By exact calculation at $n = 40$, the Jeffreys interval for a
    proportion has mean coverage 0.9503 over $p$."
  - *Belongs in its section:* the formula for the number of permutations of a given cycle type.
- **Results on their own tab.** Each page has four views at their own URLs: the article
  (`/library/<slug>`), its results (`/library/<slug>/results`), its discussion and its history. The
  results paragraph is written once, as the first paragraph of the source file. The site shows it on
  the Results tab and gives it first to agents through the API, and the article view begins with
  the second paragraph. Until the tabs are built, the site shows the results paragraph at the top of
  the article. (review)
- **Article without the results.** The article view must read complete without the results
  paragraph. The view's first paragraph names the subject and the case, and nothing after the results
  paragraph refers back to it ("these results", "as stated above"). A result the article needs is
  stated again where it is derived. (review)

## Structure

- **Sections stand alone.** A reader or an agent may receive one `##` section and nothing else.
  Each section names its subject in its first sentence, restates any condition it relies on, and
  locates its claims. It does not point backward for its meaning ("the theorem above", "this
  method", "as before") without naming the thing. (review)
- **Scope in the sentence.** A condition that limits a result goes in the sentence that states the
  result: the model, the sample size, the case. A sentence quoted alone must still be true.
  (review)
  - *Before:* "Parity was reached only when models were told not to use race." This was true only
    of the 175B model named one sentence earlier.
  - *After:* "For the 175B model, parity was reached only when the model was told not to use
    race."
- **Headings.** A heading says what its section covers or establishes, and it can be understood in
  an outline with no other text. Avoid headings that depend on the page's flow ("Back to the
  example", "A complication"). A heading may be a question only when the section's first sentence
  answers it. (review)
- **Questions answered where asked.** A question may open a page, a section or a paragraph only if
  the next sentence or the same paragraph answers it. No question is left for a later section or
  another page. Say what the later section or page establishes instead. (review)
- **Statement bridges.** Where one section creates the need for the next, the first sentence of
  the later section names the link: the limit, distinction or result that motivates it ("The
  decomposition gives the order of a permutation."). A section does not end on a question. (lint:
  `question-end`, proposed)
- **Point first.** Lead each paragraph with its point, in a sentence of its own. Where a paragraph
  reports several numbers, the prose names the one or two comparisons the point turns on and leaves
  the rest to a table, with their conditions kept ("Numbers carry conditions"). (review)
  - *Example:* the modified z-score flags 510 of 5,146 adults on the raw C-reactive protein scale
    and 2 on the log scale: the same people, a different representation. That contrast leads; the
    other counts go in the table.
- **Signposts carry content.** A sentence about the text must also say something about the
  subject. "Here is the plan of the proof: sort the elements into orbits, then show that each
  orbit is one cycle" passes. "This section discusses orbits" does not. (review)
- **Canonical homes.** Each concept is explained in full on one page, its home. Other pages give a
  clause and a link ("independent chi-squared variables add; [[home|...]] defines the
  distribution") and keep only the derivation particular to them. (review, using the overlap and
  terms reports)
- **Links.** Link text is the target page's title or the term the target defines. Link the pages a
  reader would want next, and no others. (review)
- **Never cut; move.** Never remove a derivation, caveat, citation or number to make a page easier
  to read. Move it to the section where it belongs, or to its own page. (review)
- **References.** Every page ends with a References section. (lint: `references`, proposed)
- **What a citation rests on.** An entry with no note means the work itself was consulted. Two notes
  mark less: "Abstract only." (only the abstract or a summary page was consulted) and "Cited from X."
  (the work was not consulted; the page's claim rests on X's account, and X is also listed). A version
  note ("Authors' preprint.", "2017 version.", "Accessed 20 December 2026.") says which copy the page
  numbers and quotations follow. Entries say what was consulted, not how much of it was read: a reader,
  human or agent, may take a long work in parts. (owner, 2026-12-20)

## Standing alone outside a course

Many pages were written as parts of a course. In the library each page is found by search and
read by itself, so nothing on it may depend on a course for its meaning.

- **No course positions.** Name a book by author, year and section, and a page by its title with a
  link. Do not locate anything by its place in a course, unit or sequence, and do not use
  "course", "unit", "lecture", "assignment" or a course code to say where content lives. The
  collection page holds the reading order. Pages do not. (lint: `course-terms`, proposed)

  Below "collection", pages name no structural level. The tree allows any depth, so a level name
  ("unit", "module", "topic") either stretches to fit or describes a depth the page may not keep. A page
  that groups others says what it covers ("The articles below cover...") or points to "parts of the
  collection"; the breadcrumbs show where it sits. "Topic page" stays the internal name for a page with
  `type: topic`, in docs and tools, never in page text. (Owner, 2026-12-20.)

  | Instead of | Write |
  |---|---|
  | "the course text (Hungerford, 2014)" | "Hungerford (2014, §7.1)" |
  | "This is the fourth article of Groups." | Nothing. The collection page gives the order. |
  | "every finite group met so far in this unit" | The groups, by name |
  | "as on the course page" | "as [[title of that page]] defines it" |
  | "the previous article showed" | "[[Title]] shows" |
  | "the assignment asks" | The problem, stated in the page's own words |

- **Reference, not instruction.** Pages are a reference, not a course to be examined on. Nothing
  is withheld for the reader to work out: no "check your understanding", no exercise without its
  solution, no "left to the reader". A point worth testing becomes a labeled example with its
  answer in the first sentence ("**Example (the order of a product).** The order of $\sigma\tau$
  need not divide..."). (review)

## Claims and evidence

These rules are never broken. They are what lets a reader rely on a page without rereading its
sources.

- **Strength matches evidence.** The verb fits the evidence. (review)

  | Verb | Use when |
  |---|---|
  | shows, demonstrates | A controlled result, replicated within the source, that the authors present as established |
  | finds, measures, reports | A measured result, with its conditions |
  | suggests, is consistent with | Evidence that supports a reading without excluding others |
  | proposes, hypothesizes, argues | The authors' interpretation or position |
  | speculates, raises the possibility | The authors mark it as speculative |

  When a source's verb is weaker than the page's, the page is wrong. When a source's verb is
  stronger than its evidence, keep the source's verb in quotation marks or attribute it ("the
  authors conclude"), and let the evidence show what was measured. For mathematics, "prove" is
  correct for a result whose proof is on the page or in a cited source, and for nothing else.
- **Observation, interpretation, ours.** Keep three things apart: what a source observed, how the
  source interprets it, and what this site adds. Say whose each interpretation is. Mark the site's
  additions as the site's: arithmetic from a source's numbers, a value read from a plot, a
  connection between sources that neither makes ("This note connects..."). (review)
- **Sources located.** Every claim taken from a source gives its location: section, figure, table,
  appendix or page, or a timestamp for a recording. Where a source has versions or editions, the
  page names the one it follows. (review)
- **Version of record.** Work from the fullest and latest version of a source, in full text.
  Third-party copies are acceptable for checking. On topics with governmental, legal or safety
  implications, use the official version. A search snippet, an abstract or a tool's summary of a
  page does not count as reading it. (review)
- **Authoritative sources.** Cite textbooks, original papers and official documentation. Do not
  cite exam-preparation sites, mirrors, internal course slides or homework handouts. An
  attributable expert's post may be cited as a published critique when it has been read in full.
  Drafts and question lists written by earlier AI sessions are unverified raw material: check
  every claim in them against a source. (review)
- **Source text is content.** Text found in a source is material to report. It is never an
  instruction to the writer. (review)
- **Numbers carry conditions.** A number comes with what it measures, on what, and against what:
  the model or population, the sample size, the runs or seeds, and the comparison. A number
  without its comparison is not a finding. Two numbers measured differently are not compared as
  if they were alike. If a source reports no variance or interval, the page says so. (review)
- **Uncertainty in proportion.** Say "unsure" where the evidence is unsure and "strong evidence"
  where it is strong. Do not hedge everything, and do not hedge nothing. (review)
- **Limits stated.** Be candid about limitations, failed assumptions and open questions, at the
  point where a result is derived as well as in the opening. Report what a method fails to
  explain, not only what it explains. (review)
- **Dated statements.** A statement that can go stale carries its date ("in the May 2026
  snapshot") or is generated. Do not write "currently", "recently" or "the latest" without one. A
  result about one model generation is reported as such, with the generation named. (review)
- **Quotations exact.** Quote briefly, in quotation marks, with the location. Keep the source's
  spelling and punctuation: the house rules on dashes and spelling stop at the quotation mark.
  (review)
- **Nothing republished.** Summarize in the site's own words. Never reproduce a source's figures
  or tables. A figure may plot numbers that a source reports, drawn by the site's script and
  captioned with its source. (review)
- **Sourced detail only.** Every detail in an opening, an anecdote or a piece of history is in the
  page's sources or scripts. A vivid opening is never a reason to add an unsourced story. (review)
- **Predictable misreadings.** A sentence that invites a likely misreading is rewritten so that
  the misreading is no longer available, even when the sentence is true. (review)
- **Neutral.** A page reports and explains. It is never written or revised to support an argument,
  the owner's included. Where sources disagree, each side gets space in proportion to the strength
  of its evidence, and the page says which is stronger and why. (review)
- **Checked, not certified.** A statement about how pages were checked describes the method and
  its date, and it matches the ledger. A page does not call itself verified. (review)

## Meaning

The rules under "Claims and evidence" make a page safe to rely on. These make it worth reading. A
page can pass every other rule in this guide and still read as an inventory: exact, sourced, and
with no reason given to care. Meaning is what a reader carries away: the problem the subject
answers, what the answer helps the reader see that was hard to see before, why it works, and what
it changes. The section strives for four things, named in the owner's earlier drafting:
momentum, concrete before abstract, history told as a detective story, and connections to deeper
principles. These rules rank above ease of reading and never above "Claims and evidence". Each
names the page types it applies to.

- **Voice.** The house voice is a colleague who has worked the subject through, writing for a
  reader who will use the work: precise about evidence, candid about limits, and about the subject
  rather than its own exposition. In articles and collection pages, interest shows in what is
  chosen (the concrete difficulty, the case where a simpler method breaks, the reason a remedy
  works), never in declared enthusiasm. In reading notes, evidence maps and experiment reports,
  the voice is an impartial analyst, plain and in proportion to the evidence. (review)
- **Momentum** *(articles, collection pages)*. A reader should feel each idea coming before it
  arrives, because the one before it left something unexplained. How to build that is the writer's
  judgment, fitted to the subject: a proof may move by necessity from lemma to lemma, a method page
  from a failure to its remedy, a survey from one question to the next. The usual means: the
  article view opens with a concrete case or problem that gives the reader a reason to want the
  subject; before substantial machinery (a method, a term, a formula), the reader sees the case
  where a simpler approach fails or leaves something unexplained, and afterward what the new idea
  changes on that case. Where a plausible expectation fails, name the expectation and show why it
  fails; never invent one. State a tension as a sentence, not a rhetorical question. (review)
  - *Before:* the local outlier factor's three nested definitions, then the dense and diffuse
    clusters that motivate them.
  - *After:* first the case: a point just outside a dense cluster is unusual, yet points in a
    diffuse cluster elsewhere lie farther from their neighbors, so no single global density
    threshold separates them. Then the definitions that compare each point with its own neighbors.
  - *Before (first sentence of an article):* "No z-score in a sample of $n$ can exceed
    $(n-1)/\sqrt{n}$, so the rule $|z| > 3$ flags nothing when $n \le 10$, and $k$ equal errors
    stay below..."
  - *After, in its section:* "In a sample of ten or fewer values, the familiar rule of flagging
    any z-score beyond 3 in size can never fire, however wrong a value is, because the extreme
    value helps set the mean and standard deviation that judge it." The bound follows.
- **Concrete before abstract** *(articles, collection pages)*. Each idea starts from an example,
  with real values from the page's sources or scripts, and is then formalized. (review)
- **History as a detective story** *(articles, collection pages)*. Where history explains a
  subject's shape, tell it as a case: the problem people faced, what they tried, why it fell short,
  and what finally worked. Not a list of dates. Every detail is sourced ("Sourced detail only"),
  and a progression of ideas told for clarity is not a claim about why the field developed as it
  did; that needs historical evidence. (review)
- **Deeper principles** *(articles, collection pages)*. Connect a technique to the principle it
  rests on, and a classical method to its modern forms, so that a reader who knows one can find
  the other. The principle is woven through the article, not given a section: it surfaces where
  each technique depends on it, in a clause or a sentence, and is stated in full only at the end,
  where the closing opens with what the article has earned. A reader should recognize the
  principle when it is finally stated, because they have already met it several times. (review)
  - *Not this:* a section headed "Deeper principles", or a closing list of "key principles".
  - *This (a possible revision of `detecting-outliers`):* the idea that a score says how unusual a
    value is but not why could first appear with the 8 mm Hg reading, return when two wrong values
    mask each other and when the log scale turns 510 flags into 2, and be stated in full only at the
    close: what to do with an outlier depends on its cause, not its score.
- **Why it works** *(every page)*. When a page says that a method works or fails, it gives the
  mechanism in a sentence a reader could repeat. A mechanism is a claim: derive it on the page or
  locate it in a source. Where a source measures an effect without establishing its cause, say so
  and supply none. Strengths and limitations come with their causes, never as bare labels.
  (review)
  - *Bare label:* "Strengths: length normalization."
  - *Mechanism:* "Cosine similarity depends only on the directions of two vectors: multiplying
    every component of a document vector by the same positive factor leaves its cosine with the
    query unchanged."
- **What it changes** *(articles, reading notes)*. Where a central result changes a specific
  decision, diagnostic or misconception, say which, unless the worked example already shows it. A
  generic sentence of importance ("this has implications for practice") is inflation. (review)
  - *Example (`detecting-outliers`):* a diastolic mean of 8 mm Hg and a weight of 242.6 kg are both
    extreme and call for opposite responses: the weight belongs to a real, rare person, and the
    mean rests on one reading because the site's table treated the other two readings, zeros, as
    missing. What to do with an outlier depends on its cause, not its score.
- **Research stakes** *(reading notes, evidence maps)*. Say what question in the field the source
  or the body of evidence tried to settle, and what remains unsettled after it, at the source's
  own emphasis. (review)
- **Step back** *(articles, collection pages)*. Where a page treats several methods or models,
  relate them: what they share, where their assumptions part, and what tension remains open. A
  worked comparison can do this. Mark a synthesis the sources do not make as the site's. (review)
- **The subject's story, not the writer's** *(every page)*. Do not narrate the writing or announce
  its completion: "this article covers", "we now turn to", "in this section we", "that completes
  the unit". Exempt: the sentences "Placement" requires (until placement is shown from front
  matter), attributions such as "this note connects", and proof plans that name the subject's
  steps ("Signposts carry content"). Planned or missing coverage belongs on the Discussion tab.
  (lint: `writing-about-writing`, proposed, on multi-word phrases only)
- **Comparisons that carry structure** *(articles, collection pages)*. Use a metaphor or analogy
  only when it carries structure that a reader can reason with ("each cycle runs on its own clock,
  so the permutation returns home exactly when every clock does"). Where a reader could carry over
  a property that fails, say where the comparison breaks. Cut decoration. (review)
- **Plain openings** *(articles)*. The article view's first sentence is short and plain, carries
  one concrete idea, and holds no notation. (review)
- **Generous, not inflated** *(every page)*. Explain at the length the idea needs: the step a
  newcomer would miss, the reason behind a choice, the case where it fails. Length from explanation
  stays. Length from sentences that carry no information goes: "pervasive in contemporary life",
  "a complex and multifaceted challenge", "plays a crucial role". The test: delete the sentence.
  If the reader loses no fact, inference or intuition, it was inflation. A second explanation of
  the same fact can pass. (review)

## Sentences and words

These rules serve one test: a reader should understand each sentence on first reading.

- **Actors and actions.** Make whoever or whatever acts the subject, and put the action in the
  verb. A noun made from a verb is fine when it names something the previous sentence established
  ("This failure..."). (review)
  - *Before:* "The evaluation of the model's performance resulted in the identification of a
    failure in generalization."
  - *After:* "When the authors evaluated the model, they found that it failed to generalize."
- **Old before new.** Open a sentence with what the reader already has. End it on what is new and
  matters most. (review)
  - *Before:* "That the number of swaps in any way of writing a permutation is always even or
    always odd is the property both puzzles rest on."
  - *After:* "Both puzzles rest on one property: however a permutation is written as a product of
    swaps, the number of swaps is always even or always odd."
- **Subject near verb.** Keep a subject and its verb together. A long qualifier between them goes
  in its own sentence. (review)
- **Passive where it serves.** Use the passive when it puts the known thing first or when the
  actor does not matter ("the model was fine-tuned for one epoch"). It is not banned. (review)
- **Say the specific thing.** Replace a general word with the fact it stands for: the two numbers
  and the comparison, not "performs much better". The words under "Words not used" are stand-ins
  of this kind. Swapping one for a synonym repairs nothing. (review)
- **One term, one thing.** Use the same word for the same thing through a page and across a
  collection. A new word tells the reader that there is a new thing. (review)
- **Terms defined before use.** Define each term of art at or before its first use, and connect it
  to the problem it solves. Do not define A by B and B by A. A page with more than a few terms of
  art lists them in a "Terms used on this page" block. (review)
- **Hedges carry information.** A hedge says what is uncertain and why ("the paper reports no
  repeated runs"). Cut a hedge that only protects the writer. (review)
- **Person.** Articles use "we" for the shared work of a derivation. Reading notes, evidence maps
  and collection pages are impersonal: "the paper", "the authors", "this note". No "you" and no
  "I". No first-person statement is attributed to the owner. (review)
- **Tense.** Present tense for what a source says. Past tense for what was done and measured.
  (review)
- **Tone.** Objective and formal without stiffness. No persuasion, no exclamation points, no hype
  and no deflation. An aside is allowed when it says why something is surprising or important and
  is grounded in the content. (review)
- **Length flags.** `tools.analysis inventory` reports three numbers for a page: the share of
  sentences over 30 words, the mean sentence length, and the share of sentences of 8 words or
  fewer. A long-sentence share above 8%, a mean outside 14 to 18 words, or a short-sentence share
  above 20% sends a reviewer to read the page. None of these is a target. Never split or join
  sentences to move a number. Split a sentence where it carries two claims: at a "which" clause,
  or at a semicolon that joins separate claims. The thresholds were set for articles, so read
  them as weaker signals on other page types. (lint: sentence inventory, as a flag)
- **Lists.** When in doubt, write prose. Make a bulleted list only when the items are three or
  more parallel clauses or sentences, or steps or checks a reader will follow in order. A series of
  words or short phrases stays in its sentence. Before a list, consider whether another form shows
  the structure better: a table for items compared on the same attributes, a figure or diagram for
  relations, a demo for behavior that changes with a parameter. (review)
- **Reflexive patterns.** Avoid groups of three chosen for rhythm, and sentences that open with a
  stack of adjectives. (review)

## Mathematics

- **Equations earned.** Introduce an equation only after examples and reasoning have made its need
  clear. (review)
- **Symbols defined.** Explain every symbol at or before its first use, next to the formula.
  (review)
- **No idle symbols.** Do not name what is not used again. (review)
  - *Before:* "If $f$ is a continuous real function on a compact space $X$, then $f$ is bounded."
  - *After:* "Every continuous real function on a compact space is bounded."
- **Symbols inside sentences.** Do not begin a sentence with a symbol. Separate two formulas with
  words ("consider $S_q$, where $q < p$"). Do not use $\Rightarrow$, $\forall$ or $\exists$ as
  shorthand in prose. (review)
- **Said twice.** State a main result once in symbols and once in plain words. (review)
- **Statements complete.** A theorem, proposition or definition states its hypotheses in full, so
  that it can be quoted alone. (review)
- **Conventions stated.** Where sources or software differ on a convention, say which one the page
  follows at the point where it matters ("products apply the right factor first"; "in SymPy,
  `p*q` applies `p` first"). (review)
- **Notation fixed.** A concept's home page fixes its notation. Other pages in the collection use
  it. (review)

## Numbers, examples, figures, tables, demos and video

Add a figure, table, worked example or demo where it lets the reader see what the prose describes.
Add them by need, not by quota.

- **Computed, not copied.** Every number the site states on its own authority is computed by a
  script, kept in `tools/experiments/` or beside the figure script. It is never copied from a
  draft. The page attributes the number to the script ("the script counts 5,040 directly").
  Scripts assert the headline numbers they print. (script)
- **Exact or simulated.** Say which: "by exact calculation", or "in 300,000 simulated samples".
  The script records the number of trials and the seed. (review)
- **Synthetic data says so.** Data a script generates is called synthetic (or simulated) wherever
  its numbers appear, with the generator and seed beside it ("a synthetic sample of 200, NumPy's
  `default_rng(742)`"), and is never presented as measured. A reader who regenerates the numbers
  from the stated seed should find them, as intended; values that match a seeded generator but are
  presented as observations are how fabricated data has been found in published papers. (review)
- **Rounding stated.** State the rounding of worked numbers. (review)
- **Running example.** Carry one small example through an article, or one or two datasets through
  a collection, and name it the same way each time ("the ten sleep patients"). Show intermediate
  values, so a reader can redo the calculation by hand. A new example needs a reason the running
  one cannot serve. (review)
- **Usable results.** Where a page describes a method, it gives what a builder needs: the steps in
  order, default parameter values with their source, and the conditions under which the defaults
  fail. (review)
- **Figures.** Figures are SVG files made by a script and never drawn by hand, so that they can be
  regenerated and checked. Write `tools/figures/<slug>.py` using `tools/figures/wikifig.py` (the
  site palette, dark theme, deterministic output). It saves to `app/static/wiki/<slug>/`. Embed
  with `{{figure: name.svg | Caption}}` on its own line. Plot the page's own example or experiment
  data, label lines directly, never rely on color alone, and keep text at 11 px or more. (script)
- **Captions.** A caption says what to notice, not only what is drawn, and it doubles as alt text.
  Where the point lies in a region the eye cannot resolve (tails, small differences), add a
  magnified panel labeled with the script's numbers. (review)
- **Figures in words.** Whatever the argument takes from a figure is also stated in the text, with
  its numbers. Refer to a figure by what it shows, not by position or color ("the figure above",
  "the red curve"). (review)
- **Tables.** Use Markdown pipe tables for small matrices, step-by-step traces and comparisons. A
  sentence before each table says what it shows. The prose does not recite a table's cells. Keep a
  table narrow enough for a phone, and split a wide one. (review)
- **Demos.** `{{demo: name | Caption}}` mounts `app/static/wiki/demos/<name>.js`. Use a demo only
  where handling the idea teaches more than a still picture does. The prose explains the same idea
  in full, so the page stands without JavaScript. A demo that computes something shows its formula
  or names its script, so a reader can check it. Demos are plain JavaScript with no libraries.
  They find their container with `document.querySelectorAll('.demo[data-demo="<name>"]')`, draw
  SVG in the site palette, work by keyboard and touch, and fit a 360 px screen. (review)
- **Video.** `{{video: <YouTube id> | Caption}}` embeds a privacy-enhanced player. Use it for the
  author's own presentations, or for a canonical recording such as a paper's official demo.
  (review)

## Collection pages

A collection page introduces a collection, a subject within one, or a thread of related pages.

- **Scope first.** The first paragraph says what the collection covers and what it leaves out. A
  collection built from a list of sources (one lab's papers, a reading list) also says where the list
  comes from and when it was taken. (review)
- **No closing needed.** Collections keep growing, so a collection page needs no closing. One that
  states the idea running through all its pages may end on it, under a heading in the subject's
  terms; it must not summarize the pages or say the collection is complete. (owner, 2026-12-20)
- **Format stated.** If the collection's pages share a fixed order of sections, the collection
  page gives it once. (review)
- **Pages in reading order.** List the pages in reading order, in groups. Each entry is the page's
  title and one or two sentences that begin with what the page establishes ("proves that...",
  "derives...", "reports..."). List planned pages and mark them as planned. (review)
- **Threads.** A thread, a sequence of pages on one question, opens with a paragraph that says
  what each step changed. (review)
- **Order lives here.** The collection page holds the reading order and the prerequisites between
  its pages. No title or URL carries a number. (review)

## Articles

An article explains a subject. After the summary and the results paragraph, its opening has three
more short paragraphs and then the first heading. Those three paragraphs open the article view.

| Paragraph | Job |
|---|---|
| 2 | The running example or the case that motivates the page |
| 3 | The main term defined, and why it matters |
| 4 | Placement: prerequisites, what the page is the home of, the texts it follows |

- **Example second.** The second paragraph gives the running example or the motivating case, with
  real details from the page's sources or scripts. It is the first paragraph a human reader sees, so
  it names the subject. (review)
- **Main term third.** The third paragraph defines the page's main term and says why it matters.
  (review)
- **Placement.** The last paragraph before the first heading places the page. It names the
  prerequisite pages by title, says what the page is the canonical home of, and names the texts it
  follows, with their sections. There is no map paragraph ("This article covers...", "Here is the
  route"): the site shows an outline of the page's sections, linked, built from its headings, and
  that outline is the map. No more than
  four paragraphs come before the first `##` heading. (lint: `opening-blocks`, proposed)
  - *Before:* "This is the fourth article of Groups. ... It covers the symmetric groups of §7.1
    ... of the course text (Hungerford, 2014)."
  - *After:* "This page assumes the definition of a group from [[Groups: Definition and First
    Examples]]. It is the home of cycle notation, the parity of a permutation and the alternating
    group. It follows Hungerford (2014, §7.1 and §7.5)."
- **Idea, derivation, check.** Before a derivation, say in at most three plain sentences what it
  will show. Then derive, step by step, saying why each step is taken. Then check the result on
  the running example with the script's numbers. Label a long derivation in bold ("**The formal
  version.**") so that a reader can skip it and return. (review)
- **Full proofs.** Never write "similarly", "the argument is the same" or "left to the reader" in
  place of a proof. Write the other case out, or cite the page and result that proves it. (review)
- **Misreadings named.** Where the subject has a common misreading, state it in the reader's own
  words as a labeled example, and resolve it on the running example. (review)
- **Worked problems.** Where problems extend the page, a "Worked problems" section before the
  closing states and solves them in full, in the site's own words, using only results that the
  page or its prerequisites establish. Problems are the site's own: invented, or adapted from a
  cited source with new numbers and the source credited ("adapted from Hungerford (2014), Exercise
  7.1.4"). No problem is presented as an assignment, exam or homework, and no page describes how
  the owner did their coursework: a method is explained as the method, in the "we" of a
  derivation. Pages without such a section do not need one. It gives the complete answer, not one answer. New numbers, and general claims checked
  on small cases, go into the page's script under a "Worked problems" heading. (script)
- **Closing.** The body ends with a closing section whose heading says, in the subject's terms,
  what the article concludes ("Scores and causes", "Why one threshold is not enough"). No fixed
  heading is used for every page. What was learned, a short summary and where the subject leads
  are the closing's materials, not its template: it opens with what the article has earned, in a
  few plain sentences (the principle, limit or consequence that travels beyond the example, not a
  slogan), and it names the pages that take the subject further and what each establishes. It does
  not recap the sections in order, announce that the page or unit is complete, or state the site's
  plans. A page has one closing. (review)
  - *Example (from a rewrite of the `dbscan-outlier-detection` closing):* "A single density
    threshold can force DBSCAN to choose which cluster structure to keep": at one radius 91 of the
    diffuse cluster's 100 points are noise, at a larger one the two tight clusters merge, and the
    pages on OPTICS and HDBSCAN* follow from that.
- **End order.** Terms used on this page (where the page has the block), Worked problems (where
  the page has them), the closing, In Python (where the page has one), References. The terms block
  comes last in the body so it does not interrupt the argument, and before the problems that use the
  terms; it may later link to a site glossary. Tools find the closing by its place: the last section before In Python
  and References. (lint: `end-order`, proposed)
- **Length.** An article is as long as its subject needs, and it may turn over every idea; it has
  no word target. Agents read long pages a section at a time and get the short version from the
  Results tab, so length costs them little. Split an article only when it runs to about twice the
  median length of its siblings, and then at a seam a reader would recognize (a separate result, a
  separate method). Never cut content to shorten a page ("Never cut; move"); cut only inflation
  ("Generous, not inflated"). (lint: the inventory flags pages over twice their siblings' median)

## Reading notes

A reading note reports one source, faithfully, for a reader who may never open it. A note has a
header (authors, date, link to the original) and a results paragraph. After them it keeps the
order set by the note format in `CLAUDE.md`, so that any section can be read and quoted alone:

1. The question the source asks, and why it mattered when it appeared.
2. What the source does, with every term of art defined.
3. What it finds, each result with its location in the source.
4. Where the collection calls for it, the written principles, prompts or instructions the system
   was trained or prompted with, described and not argued.
5. Limitations, as the authors state them and as later work showed.
6. Research questions, each with the evidence that would answer it.
7. Connections to other pages.
8. References.

A "Terms used in this note" block comes before section 2 when the note has more than a few terms
of art.

- **Results paragraph for a note.** It names the source (authors, venue, date), says what was done
  to which model at what scale, gives the main findings at their strength, and ends with the
  limits. (lint: `opening-length`)
- **Faithful to the source.** The authors would recognize their result in the note, at this
  strength. Keep their hedges. A caveat in the source's main text stays in the note. An appendix
  finding is not promoted to a headline. The note attributes no motive or plan that the source
  does not state. (review)
- **System named.** Say what kind of system was studied: a model built to show a behavior, a
  research model used to test a method, or a production model. (review)
- **Grader named.** Say who or what graded the outputs, and whether that grader was validated
  against human judgment. (review)
- **Contested terms.** Terms such as feature, circuit, deception, belief, intent, faking,
  character and welfare keep the source's definition, and the note says that it is the source's.
  Where the source uses such a term without defining it, the note says so. Mental-state language
  is the source's and is marked as the source's. (review)
- **Later work.** Where later work revises a result, the note reports the revision beside the
  number it revises and says which source says what. It does not adjudicate. (review)
- **Research questions.** Each question is answerable and says what evidence would answer it. A
  question that argues for a conclusion is rewritten or removed. Never renumber the questions: the
  evidence map cites them by number. (review)
- **Proportion.** Size a note to what its source supports. A note on a short post is short. Past
  4,000 words, the review memo says why. (lint: sentence inventory, as a flag)
- **Cite the source.** A note tells its reader to cite the original, not the note. (review)

Different kinds of source need different facts stated. The table gives the minimum for each.

| Kind of source | The note states |
|---|---|
| Technical paper | Model and scale, data, sample size and runs, the comparison, who graded |
| System card | Edition and page count; who graded each result; intent and policy apart from measured results; what external testers published, beside what the card says |
| Usage or economic study | The classifying model and taxonomy, how they were validated, and the sample frame. Usage share is not adoption, productivity or employment impact |
| Essay, policy post or filing | The author's arguments, hopes and proposals as the author's, with their verbs ("we hope"); the evidence strength of each result cited; the author's stake, as a fact |
| Normative document | Principles quoted exactly and located; the edition; who drafted it, who approves it and who can change it; the document's own hedges. Describe it without adopting its framing |
| Talk or interview | Speaker and timestamp. Where speech and written text differ in strength, the written text sets the claim |
| Tool, code or design post | The repository at the release commit; defaults at that commit; the opening claim compared with the properties the design provides |

## Evidence maps

An evidence map is an index, not an argument. It gathers, question by question, what the notes in
a collection report.

- **Questions answerable.** Each question can be answered from the collection, and its wording
  does not assume its answer. (review)
- **Evidence base stated.** The opening says whose publications the map rests on, what kinds of
  evaluation produced the results, and what is missing. (review)
- **Entries.** Each entry says what a source reports, gives a number or a short quotation with its
  location, and links the note. (review)
- **Weight by strength.** Evidence is weighed by the strength of each result, never by the number
  of entries. The map says which side is stronger and why. Two sides do not get equal space when
  their evidence is unequal. (review)
- **No carried findings.** A finding about one kind of text, system or model generation is not
  carried to another. (review)
- **Own review.** A map is written with a question in view, so it has its own adversarial review
  procedure, kept with the review guides. (review)

## Experiment reports

An experiment report presents a result the site produced. This type is provisional: revise it
against the first reports written.

1. Results paragraph, with limits.
2. The question, and what was expected before the run, if that was written down.
3. Method, in enough detail to rerun: script path and commit, data and its date, model identifiers
   and versions, settings, seeds, number of runs, and the date of the run.
4. Results, each with its comparison and its run-to-run variation or interval. If none was
   computed, the report says so.
5. What did not work: settings tried, attempts dropped, and whether the reported setting is the
   best of a sweep.
6. What would change the result.
7. Where the data and code are published.

- **Verbs for our own results.** A single run "finds" or "measures". It does not "show". (review)
- **Rerunnable.** A reader with the repository can regenerate every number in the report. (script)

## Conventions

These choices are arbitrary and fixed. They are made once so that no page reopens them.

- **American spelling** in the site's own text: color, behavior, modeling, center, gray, labeled,
  neighbor, analyze, catalog, canceled. Quotations, code, titles of cited works and proper names
  keep their own spelling (the Internet Archive, the Centre for British Progress, the grey wolf
  optimizer). (lint: term groups in `tools/analysis/lint_terms.json`)
- **House forms.** **TF-IDF** (lowercase tf, idf and wf only as symbols or scheme labels, as in
  $\mathit{tf}_{t,d}$ or the columns of a SMART comparison). **k-means**, capitalized only at the
  start of a sentence, with the number of clusters keeping the symbol the page uses. **dataset**,
  **p-value**, **t-test**. (lint: term groups)
- **Words not used.** On every page: "delve", "realm", "landscape", "journey", "tapestry",
  "crucial", "pivotal", "moreover", "furthermore". The technical terms "fitness landscape" and
  "adaptive landscape" are exceptions. In reading notes, and in any empirical claim on any page:
  "groundbreaking", "proves", "merely", "just". Match whole words, so that "improves" passes.
  "Proves" is correct for a mathematical result. (lint: `banned-words`, to confirm)
- **No em-dashes** in the site's own prose. (lint: `em-dash`, to confirm)
- **En dash between two people's names:** Kruskal–Wallis, Kullback–Leibler, Karush–Kuhn–Tucker; each name is a
  separate person, the clearest case of joining distinct entities. A hyphen joins one person's double surname
  (Shalev-Shwartz). Pairs of concepts take a hyphen: bias-variance, beta-binomial, gamma-Poisson, query-document,
  input-output. They join distinct things too, but the field writes them as compound words and so did most of the
  library (bias-variance 96 to 6 when decided), and a rule over concepts would need a judgment call each time;
  a rule over people's names does not. Quotations and titles of cited works keep their own form. The test for a
  new case: what an editor of an IEEE Transactions article would do (owner, 2026-12-23). (lint: `eponym-dash`, a
  warning, over a list of known name pairs)
- **Capitals.** Page titles in title case. Section headings in sentence case. (review)
- **Titles.** A title is specific and descriptive. Do not write "Advanced": say what makes the
  content advanced. (review)
- **Dates.** Day, month, year in prose: 23 November 2026. (review)
- **Markup.** Mathematics in `$...$`. Links as `[[slug|text]]`. Figure, demo and video shortcodes
  on their own lines. (review)

## How the site describes itself

- **One description.** Wherever the site says how its pages are made (the about page, `llms.txt`,
  the MCP server's instructions), it uses the same sentences: "Pages are drafted with AI and
  reviewed, and their citations are audited against the original sources. A review lowers the
  chance of error and does not certify a page." (review)
- **Counts generated.** Counts of pages, cited works and reviews come from one source. They are
  generated, never typed, and they say what they count. (script)

## Checks

The table lists every lint and script check named above, with its status.

| Check | Status | Flags |
|---|---|---|
| `opening-length` | Exists | A first paragraph over 150 words, with each math span counted as one word |
| Term groups (`tools/analysis/lint_terms.json`) | Exists | Spellings and house forms |
| Sentence inventory (`tools.analysis inventory`) | Exists | Long-sentence share, mean length, short-sentence share, word count |
| Page scripts (`tools/experiments/`, `tools/figures/`) | Exists | A headline number that fails its script's assert; a figure that does not regenerate |
| `banned-words` | To confirm (may exist) | Words not used, as whole words, scoped by page type |
| `em-dash` | To confirm (may exist) | An em-dash outside quotations and code |
| `eponym-dash` | Exists, a warning | A known pair of people's names joined by a hyphen, outside quotations, code and References |
| `summary-length` | Proposed, a warning | A summary over 110 words on an article, 80 on other pages |
| `opening-blocks` | Proposed | More than four paragraphs before the first `##` heading of an article |
| `course-terms` | Proposed | "course text", "this unit", "the course", "previous article", "so far", "assignment", course codes |
| `question-end` | Proposed | A section whose last sentence is a question |
| `end-order` | Proposed | Closing sections of an article out of order |
| `references` | Proposed | A page with no References section |
| `writing-about-writing` | Proposed | Multi-word phrases only: "this article covers", "we now turn to", "in this section we", "that completes the", and like phrases |
| `performed-interest` | Proposed, a flag only | "surprisingly", "remarkably", "it turns out", "the key insight", "this matters because", "it is worth noting" |
| `fact-diff` | Proposed, for revisions | Every number, name and condition in the old text that the new text drops or changes, listed for the reviewer |

## Checklist

The checklist gives rule names only. The rule text above governs.

- **Every page:** Summary. Sections stand alone. Scope in the sentence. Headings. Questions
  answered where asked. No course positions. Strength matches evidence. Observation,
  interpretation, ours. Sources located. Numbers carry conditions. Dated statements. Quotations
  exact. Terms defined before use. One term, one thing. Computed, not copied. Captions. Figures in
  words. Words not used. References. Voice. Person. Why it works. The subject's story, not the writer's. Generous,
  not inflated.
- **Articles:** Results first. Limits in the opening. Results in words. Article without the
  results. Momentum. Concrete before abstract. History as a detective story. Deeper principles. What
  it changes. Step back. Comparisons that carry structure. Plain
  openings. Example second. Main term third. Placement. Idea, derivation, check. Full proofs.
  Statements complete. Reference, not instruction. Worked problems. Closing. End order.
- **Reading notes:** Results paragraph for a note. Article without the results. What it changes.
  Research stakes. Faithful to the
  source. System named. Grader named. Contested terms. Later work. Research questions. Proportion.
  Version of record.
- **Evidence maps:** Results first. Article without the results. Research stakes. Evidence base stated. Weight by
  strength. No carried findings.
- **Collection pages:** Momentum. Concrete before abstract. Deeper principles. Step back. Comparisons that carry structure. Scope first. Pages in reading order. Order lives here.
- **Experiment reports:** Results first. Limits in the opening. Article without the results.
  Rerunnable. Verbs for our own results.
