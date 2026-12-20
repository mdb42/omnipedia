---
title: The Porter Stemmer
summary: The most widely used English stemmer, rule by rule, starting from why it strips *warming* to `warm` and leaves *warmer* whole. The problem Porter set out to solve in 1980 and his Cranfield test; the measure of a stem and the conditions on rules; the longest-match convention; the five steps with the examples from Porter's paper; whole words traced, with an interactive demo; what the steps do to the 28,390 words of Reuters-21578; over-stemming, short words and non-idempotence; and the implementations and variants that share the name, this site's included. Four worked problems.
tags: information retrieval, text processing, stemming, algorithms
parent: text-processing-and-indexing
---

Porter's (1980) stemmer strips English suffixes, without a dictionary, in five steps of rules $(\text{condition})\ S_1 \rightarrow S_2$; within a step only the longest matching suffix is considered. Most conditions test the measure $m$ of the remaining stem, its count of vowel-consonant sequences; others ask only for a vowel or an ending. So *-ing* comes off *warming*, since `warm` keeps a vowel, but *-er* needs $m > 1$ and stays on *warmer*. On the 28,390 alphabetic words of Reuters-21578 it leaves 20,906 stems (73.6 percent), mostly through steps 1, 4 and 5. It is not idempotent: 1,134 words (4.0 percent) change when restemmed. Its versions disagree on common words (NLTK's default mode on 590), so an index must record which one built it. Limits: one newswire vocabulary; conflation counts, not retrieval effectiveness.

The Porter stemmer turns *warming* into `warm` and leaves *warmer* as it is. Four one-sentence documents about the Arctic in [[search-engine-architecture|The Architecture of a Search Engine]] show what that does to a search. The first, "Arctic sea ice is declining as the climate warms", is indexed as `arctic`, `sea`, `ic`, `declin`, `climat` and `warm`. The third, "Climate models predict warmer winters in Europe", keeps `warmer`. The query `arctic climate warming` becomes `arctic`, `climat` and `warm`, so the sentence about warmer winters never meets the query's `warm` in the index, and nothing reports the miss. *Warming* and *warmer* are built the same way, *warm* with an ending, and the stemmer has no dictionary in which to look either of them up. What separates them is in the rules: *-ing* comes off whenever what remains contains a vowel, and *-er* only when what remains is long enough, counted in alternations of vowels and consonants, and *warm*, with one alternation, is not.

The **Porter stemmer** is Martin Porter's algorithm for removing suffixes from English words (Porter, 1980), so that forms such as *connect*, *connected*, *connecting*, *connection* and *connections*, the paper's opening example, are indexed as one term, `connect`. It works from an explicit list of suffixes, each with a condition under which it may be removed, rather than from a dictionary of stems. Porter offers, as "perhaps the best criterion" for conflating two words, that there should appear to be no difference between saying a document is about one and saying it is about the other (§1). Manning, Raghavan and Schütze (2008, §2.2.4, p. 33) call it "the most common algorithm for stemming English", and Croft, Metzler and Strohman (2010, §4.3.4, p. 92) note that it "has been used in many information retrieval experiments and systems". In each of those systems its conditions decide which forms of a word a query can reach.

This page assumes [[stemming-and-lemmatization|Stemming and Lemmatization]], which defines stemming, conflation, over-stemming and under-stemming and compares Porter's stemmer with others, and [[tokenization|Tokenization]], which produces the words a stemmer receives. It is the home of the Porter algorithm and of the variants that share its name. It follows Porter (1980) and Porter's notes on his algorithm page and the Snowball site, with Manning, Raghavan and Schütze (2008, §2.2.4, pp. 32–34) and Croft, Metzler and Strohman (2010, §4.3.4, pp. 91–95).

## Suffix stripping without a dictionary

Porter's paper starts from a choice of method. A suffix stripper can consult a dictionary of stems, or it can be given a list of suffixes, each with "the criterion under which it may be removed from a word to leave a valid stem". Porter assumes no dictionary, takes improved retrieval as the purpose, and builds the second kind (1980, §1). The suffixes are removed "simply to improve IR performance, and not as a linguistic exercise", so even an exact analysis of a word's suffixes would not settle whether one should come off (§1).

A list of suffixes cannot be right every time, and Porter says so at the outset (§1). If *sand* and *sander* are conflated, *wand* and *wander* most probably will be too, although the *-er* of *wander* is part of the stem. A suffix can change a word's meaning entirely, as with *probe* and *probate*, which, he notes, his own rules keep apart. And past a certain stage, adding rules to improve one area of the vocabulary "causes an equal degradation of performance elsewhere". So Porter left out the cases in which the root itself changes, such as *deceive* and *deception*, *resume* and *resumption*, and *index* and *indices*: they occur "much more rarely in real vocabularies than one might at first suppose", and with the error rate a suffix list must expect in any case, handling them did not seem worthwhile (§1).

The result was small and fast: less than 400 lines of BCPL, processing a vocabulary of 10,000 different words in about 8.1 seconds on the IBM 370/165 at Cambridge University (§1). It was tested on retrieval. C. J. van Rijsbergen indexed the titles and abstracts of the Cranfield 200 collection with the stems of an earlier suffix stripper, "a very much more elaborate program" in use in IR research at Cambridge since 1971, stemmed the queries the same way, ranked the documents by term coordination matching, and obtained recall and precision values by the standard recall cutoff method; then he repeated the run with Porter's stemmer (§1). Porter reports an improvement. Reading the table's first column as the recall level and its second as precision (the headers print them the other way round), Porter's stems gave the higher precision at 8 of the 11 levels and the lower at 3, by this page's count. His conclusion is modest: "the performance is not very different", and the point is that the earlier, more elaborate system "certainly performs no better" (§1).

The paper was written in 1979 at the Computer Laboratory in Cambridge. For the first few years after 1980 the program was distributed in BCPL on punched paper tape, and by 1999 it was "being widely used, quoted and adapted" (Porter, algorithm page). The adapted copies did not always follow the published rules, which became a problem of its own, described under "Implementations and variants" below.

## Telling a suffix from the end of a stem

The *-er* of *airliner* is a suffix and the *-er* of *wander* is not, and the rules must tell them apart from the letters alone. A rule that removed every *-er* would cut *wander* to *wand*, which is the error Porter predicts. A rule that removed none would keep *airliner* away from *airline*. Porter's answer is a condition on what would remain: a suffix comes off only if the remaining stem is long enough to be plausibly a stem, and length is counted in a particular way.

Consider the stems that removing *-er* would leave. *Wand*, *sand* and *warm* each consist of consonants, then vowels, then consonants: *w*, *a*, *nd*; *s*, *a*, *nd*; *w*, *a*, *rm*. Each has one vowel followed by a consonant. *Airlin*, the stem of *airliner*, has two: *ai* then *rl*, and *i* then *n*. Porter's step 4 removes *-er* only from a stem with more than one such vowel-consonant sequence, so *airliner* becomes `airlin` (Porter's own example, §2), and *wander*, *sander* and *warmer* all keep their endings. The condition that protects *wander* is the same one that keeps *warmer* from meeting *warm*: *warm* and *wand* have the same shape, and no rule that reads only shapes can strip one and spare the other. Porter's prediction about *sand* and *wand* describes a suffix list in general; under his own condition, neither pair is conflated, as this site's implementation of the published rules confirms.

**The formal version.** Porter defines a **consonant** as a letter other than *a*, *e*, *i*, *o* and *u*, and other than a *y* preceded by a consonant; any other letter is a **vowel** (§2). In *toy* the consonants are *t* and *y*, and in *syzygy* they are *s*, *z* and *g*, which are Porter's examples. The definition refers to itself, and Porter notes that this "does not make it ambiguous": a *y* at the start of a word follows nothing and is a consonant, and each later *y* is labeled from the label of the letter before it, which is already settled.

Write a maximal run of consonants as $C$ and a maximal run of vowels as $V$. Every word, or part of a word, then has the form

$$[C](VC)^m[V],$$

an optional run of consonants, then $m$ repetitions of a vowel run followed by a consonant run, then an optional run of vowels. The number $m$ is the **measure** of the word or stem. The case $m = 0$ includes the empty string. Porter's examples:

| Measure | Examples |
|---|---|
| $m = 0$ | *tr*, *ee*, *tree*, *y*, *by* |
| $m = 1$ | *trouble*, *oats*, *trees*, *ivy* |
| $m = 2$ | *troubles*, *private*, *oaten*, *orrery* |

For example, *trouble* is $C$ (*tr*) $V$ (*ou*) $C$ (*bl*) $V$ (*e*), which has one $VC$ pair, so $m = 1$.

Manning, Raghavan and Schütze (2008, §2.2.4, p. 33) describe the measure as something that "loosely checks the number of syllables". The comparison holds only loosely. *Trouble* has two syllables and measure 1, because its final vowel is followed by no consonant, and *tree* has one syllable and measure 0. The measure counts letters, not sounds. Porter claims nothing more for it: "There is no linguistic basis for this approach. It was merely observed that m could be used quite effectively to help decide whether or not it was wise to take off a suffix" (1980, §2).

Computing $m$ by hand takes two passes over the word. First label every letter C or V, using the rule for *y*. Then count the places where a V is immediately followed by a C. Each such place ends a vowel run and starts a consonant run, so it marks exactly one $VC$ in the form above:

| Word | Letters labeled | Runs | $m$ |
|---|---|---|---|
| tree | `CCVV` | $C\,V$ | 0 |
| by | `CV` | $C\,V$ | 0 |
| ivy | `VCV` | $(VC)\,V$ | 1 |
| happy | `CVCCV` | $C\,(VC)\,V$ | 1 |
| trouble | `CCVVCCV` | $C\,(VC)\,V$ | 1 |
| troubles | `CCVVCCVC` | $C\,(VC)(VC)$ | 2 |
| orrery | `VCCVCV` | $(VC)(VC)\,V$ | 2 |
| syzygy | `CVCVCV` | $C\,(VC)(VC)\,V$ | 2 |
| generalization | `CVCVCVCVCVCVVC` | $C\,(VC)^6$ | 6 |

The *y* rule is visible in the last rows. In *happy* the final *y* follows the consonant *p*, so it is a vowel. In *syzygy* the first *y* follows *s* and is a vowel, and the *z* is a consonant. The second *y* follows *z* and is a vowel, and so on alternately.

Adding a letter at the end never lowers the measure and raises it by at most one. The label of a letter depends only on the letter itself and, for *y*, on the letter before it, so appending a letter changes no earlier label. The measure counts the places where a V is immediately followed by a C. The new letter adds one such place if it is a consonant after a vowel, and none otherwise. That is why *troubles* has $m = 2$ while *trouble* has $m = 1$: the final *s* turns the trailing $V$ into a complete $VC$.

**Example (the measure of *warm*).** *Warm*, the stem left if *warmer* loses its *-er*, has measure 1. It is labeled `CVCC`: the consonant *w*, the vowel *a*, and the consonants *rm*. That is $C\,(VC)$, so $m = 1$, one short of what step 4 requires.

## Rules, conditions and the longest match

A measure alone removes nothing. It becomes a decision through the condition attached to a rule. Each rule has the form

$$(\text{condition})\ S_1 \rightarrow S_2,$$

meaning: if the word ends in the suffix $S_1$, and the **stem**, the part of the word before $S_1$, satisfies the condition, replace $S_1$ with $S_2$ (Porter, 1980, §2). $S_2$ is often empty. Not every condition involves the measure. Conditions combine it, with *and*, *or* and *not*, with four further tests on the stem:

- `*S`: the stem ends with *s*; `*L`, `*T` and `*Z` say the same of *l*, *t* and *z*;
- `*v*`: the stem contains a vowel;
- `*d`: the stem ends with a double consonant, such as *-tt* or *-ss*;
- `*o`: the stem ends consonant-vowel-consonant, where the final consonant is not *w*, *x*, or *y*, as in *-wil* or *-hop*.

Porter adds that elaborate combinations "are required only rarely" (§2). Some rules have no condition at all: the plural rules of step 1a apply to any word that ends in their suffix.

**Example (what `*o` excludes).** *Snow*, *box* and *tray* each end consonant-vowel-consonant, and none satisfies `*o`, because the final consonants are *w*, *x* and *y* (the *y* of *tray* follows a vowel, so it is a consonant). The condition marks short stems that need a final *e* restored, and the exclusion keeps the *e* off these three. *Filing* loses *-ing*, and since *fil* has $m = 1$ and satisfies `*o`, step 1b restores the *e* to give *file*. *Snowing* and *boxing* lose *-ing* and stay `snow` and `box`, not *snowe* and *boxe*.

Rules are grouped into steps, and a word can match several rules of one step. Porter's convention is that within a step only one rule is obeyed, the one with the **longest** matching suffix (§2). If its condition fails, nothing in that step applies, and the shorter matching suffixes are not tried. The steps run in sequence, each operating on the output of the one before.

Porter's own illustration is the plural group of step 1a: *caresses* matches both *-sses* and *-s*, and the longer match maps it to *caress*. The convention matters most where a condition fails. *Argument* ends in *-ment* and in *-ent*, both suffixes of step 4. The longer, *-ment*, would leave *argu*, with measure 1, so the condition $m > 1$ fails and the step ends: *argument* stays whole. Porter's algorithm page reports that some programs instead try the rules in turn until one succeeds. Such a program, finding that *-ment* fails, goes on to *-ent*, whose stem *argum* has measure 2, and wrongly produces `argum` (Porter, algorithm page). Porter suggests *agreement* as a test of an implementation: a correct one leaves it whole, and one that gives `agreem` has an error (2001, §1). Applying the step 4 rules in turn produces exactly that error.

## The five steps

The steps below list every rule, with Porter's example for each. Each example shows the effect of that rule alone, not the final stem. For instance, *relational* becomes *relate* in step 2 and ends as `relat` after step 5a. Porter notes that step 1 deals with plurals and past participles, and that "the subsequent steps are much more straightforward" (1980, §2).

### Step 1: plurals and past participles

**Step 1a** handles plurals. A rule that removed every final *s* would also turn *caress* into *cares*. The identity rule SS → SS, which changes nothing, prevents that: by the longest-match convention it is the rule chosen for every word in *-ss*. None of the four rules has a condition.

| Rule | Example |
|---|---|
| SSES → SS | *caresses* → *caress* |
| IES → I | *ponies* → *poni*, *ties* → *ti* |
| SS → SS | *caress* → *caress* |
| S → | *cats* → *cat* |

*Ponies* becomes *poni*, which is not a word. Nothing requires it to be: a stem is a key under which the forms of a word are indexed together, and what matters is that *pony* reaches the same key, which step 1c arranges. Manning, Raghavan and Schütze (2008, §2.2.4, p. 33) put the point generally: "the exact stemmed form does not matter, only the equivalence classes it forms".

**Step 1b** handles *-ed* and *-ing*:

| Rule | Example |
|---|---|
| ($m > 0$) EED → EE | *feed* → *feed*, *agreed* → *agree* |
| (`*v*`) ED → | *plastered* → *plaster*, *bled* → *bled* |
| (`*v*`) ING → | *motoring* → *motor*, *sing* → *sing* |

The `*v*` condition is what keeps *bled* and *sing* intact: removing the ending would leave *bl* or *s*, which contain no vowel. This is the rule that strips *warming*: *warm* contains a vowel, and nothing more is asked.

Removing *-ed* or *-ing* often damages what is left. *Conflated* loses *-ed* and leaves *conflat*, *hopping* leaves *hopp*, and *filing* leaves *fil*. So if the second or third rule succeeds, a cleanup rule repairs the stem (§2):

| Rule | Example |
|---|---|
| AT → ATE | *conflat(ed)* → *conflate* |
| BL → BLE | *troubl(ed)* → *trouble* |
| IZ → IZE | *siz(ed)* → *size* |
| (`*d` and not (`*L` or `*S` or `*Z`)) → single letter | *hopp(ing)* → *hop*, *tann(ed)* → *tan*, but *fall(ing)* → *fall*, *hiss(ing)* → *hiss*, *fizz(ed)* → *fizz* |
| ($m = 1$ and `*o`) → E | *fail(ing)* → *fail*, *fil(ing)* → *file* |

Porter gives the reason for restoring the *e*: so that "the suffixes -ATE, -BLE and -IZE can be recognised later" (§2). The cleanup prepares the word for rules in later steps that are written for those endings.

**Example (*rating* and *declining*).** *Rating* loses *-ing* and gets its *e* back as *rate*, but *declining*, which also loses *-ing*, does not become *decline*. *Declin* does not end in *at*, *bl* or *iz*, and it does not end in a double consonant. That leaves the last cleanup rule, which needs $m = 1$, and *declin* has $m = 2$. The stem stays `declin`.

**Step 1c** turns a final *y* into *i* if the stem contains a vowel: *happy* → *happi*, but *sky* → *sky*. This joins *pony* to *poni* from step 1a, and it gives the later steps a single spelling to match: *differently* reaches step 2 as *differentli*, and *formality* as *formaliti*.

### Step 2: double suffixes to single ones

After step 1 a word can still end in a compound suffix such as *-ational* or *-ization*. Step 2 does not remove these. It reduces each to a simpler suffix that a later step already knows how to remove. Every rule in step 2 has the condition $m > 0$:

| Rule | Example | Rule | Example |
|---|---|---|---|
| ATIONAL → ATE | *relational* → *relate* | IZATION → IZE | *vietnamization* → *vietnamize* |
| TIONAL → TION | *conditional* → *condition* | ATION → ATE | *predication* → *predicate* |
| ENCI → ENCE | *valenci* → *valence* | ATOR → ATE | *operator* → *operate* |
| ANCI → ANCE | *hesitanci* → *hesitance* | ALISM → AL | *feudalism* → *feudal* |
| IZER → IZE | *digitizer* → *digitize* | IVENESS → IVE | *decisiveness* → *decisive* |
| ABLI → ABLE | *conformabli* → *conformable* | FULNESS → FUL | *hopefulness* → *hopeful* |
| ALLI → AL | *radicalli* → *radical* | OUSNESS → OUS | *callousness* → *callous* |
| ENTLI → ENT | *differentli* → *different* | ALITI → AL | *formaliti* → *formal* |
| ELI → E | *vileli* → *vile* | IVITI → IVE | *sensitiviti* → *sensitive* |
| OUSLI → OUS | *analogousli* → *analogous* | BILITI → BLE | *sensibiliti* → *sensible* |

Several examples end in *i* because step 1c has already turned their final *y* into *i*.

Porter also lists *rational* under TIONAL → TION, as a word the step leaves alone (§2). Its longest matching suffix is *-ational*, which would leave *r*, with $m = 0$, so the step does nothing and the shorter *-tional* is never tried. Step 4 later removes *-al*, and *rational* ends as `ration`, the stem of *ration*: an over-stemming error made by a rule that worked as designed.

Porter adds an engineering note: the test for the suffix can be made fast by a program switch on the penultimate letter of the word, and the suffixes of step 2 are listed in the alphabetical order of their penultimate letters (§2). His algorithm page observes that many later programs do not use the technique and are much slower than they need to be.

### Step 3: further suffixes

Step 2 leaves suffixes such as *-icate*, *-alize* and *-ful*, which step 3 shortens or removes. Every rule has the condition $m > 0$:

| Rule | Example |
|---|---|
| ICATE → IC | *triplicate* → *triplic* |
| ATIVE → | *formative* → *form* |
| ALIZE → AL | *formalize* → *formal* |
| ICITI → IC | *electriciti* → *electric* |
| ICAL → IC | *electrical* → *electric* |
| FUL → | *hopeful* → *hope* |
| NESS → | *goodness* → *good* |

### Step 4: removing suffixes from long stems

Steps 2 and 3 ask only for $m > 0$, and most of their rules shorten a suffix rather than remove it. Step 4 removes a final suffix outright, and it asks more of what remains: $m > 1$, which requires at least two $VC$ sequences. One rule adds a test on the stem's last letter:

| Suffix | Example | Suffix | Example |
|---|---|---|---|
| AL | *revival* → *reviv* | ION (stem ends in *s* or *t*) | *adoption* → *adopt* |
| ANCE | *allowance* → *allow* | OU | *homologou* → *homolog* |
| ENCE | *inference* → *infer* | ISM | *communism* → *commun* |
| ER | *airliner* → *airlin* | ATE | *activate* → *activ* |
| IC | *gyroscopic* → *gyroscop* | ITI | *angulariti* → *angular* |
| ABLE | *adjustable* → *adjust* | OUS | *homologous* → *homolog* |
| IBLE | *defensible* → *defens* | IVE | *effective* → *effect* |
| ANT | *irritant* → *irrit* | IZE | *bowdlerize* → *bowdler* |
| EMENT | *replacement* → *replac* | | |
| MENT | *adjustment* → *adjust* | | |
| ENT | *dependent* → *depend* | | |

The measure condition is what protects short words. *Replacement* loses *-ement* because the remaining stem *replac* has $m = 2$. *Cement* keeps it, because the remainder would be *c*, with $m = 0$. Here the longest-match rule matters as well. *-ement* is the longest matching suffix, and once its condition fails, the shorter *-ment* and *-ent* are not tried.

The ION rule's condition reads (m > 1 and (`*S` or `*T`)): remove *-ion* when what remains has $m > 1$ and ends in *s* or *t*, as *adopt* does. Porter's algorithm page notes that it is often misread as removing *-sion* or *-tion* from a stem with $m > 1$, a different rule.

Porter illustrates the condition with two lists of words ending in *-ate* (§2). *Relate*, *probate*, *conflate*, *pirate* and *prelate* keep *-ate*, because each would leave a stem of measure 1. *Derivate*, *activate*, *demonstrate*, *necessitate* and *renovate* lose it, so that *derivate* meets *derive*, *activate* meets *active*, *demonstrate* meets *demonstrable* and *necessitate* meets *necessitous*. The algorithm ignores prefixes, and Porter points out the inconsistency that follows: *prelate* keeps its *-ate*, but *archprelate* becomes *archprel*, because the prefix raises the measure. He judges that this matters little in practice, "because the presence of the prefix decreases the probability of an erroneous conflation" (§2).

**Example (*warmer*).** Step 4 does not remove the *-er* of *warmer*. The rule needs $m > 1$, and *warm* has $m = 1$, as computed above. *Warmer* reaches the end of the algorithm unchanged.

### Step 5: tidying up

"The suffixes are now removed. All that remains is a little tidying up" (§2). Earlier steps can leave a final *e* or a double *l* that other forms of the word lack.

**Step 5a** removes a final *e*:

| Rule | Example |
|---|---|
| ($m > 1$) E → | *probate* → *probat*, *rate* → *rate* |
| ($m = 1$ and not `*o`) E → | *cease* → *ceas* |

**Step 5b** reduces a final double *l*: ($m > 1$ and `*d` and `*L`) → single letter, so *controll* → *control* but *roll* → *roll*.

## Worked traces

Running whole words through all five steps shows how the steps hand work to one another. Porter's own description is that "complex suffixes are removed bit by bit in the different steps" (1980, §2).

**The Arctic words**

| Word | Step | Rule applied | Result |
|---|---|---|---|
| warms | 1a | S → | `warm` |
| warming | 1b | ING → (stem *warm* contains a vowel) | `warm` |
| warmer | 4 | ER → needs $m > 1$; *warm* has $m = 1$ | `warmer` |
| declining | 1b | ING → (stem *declin*, $m = 2$, so no cleanup) | `declin` |
| climate | 5a | E → (stem *climat*, $m = 2$) | `climat` |
| ice | 5a | E → (stem *ic*, $m = 1$, ends vowel-consonant, so not `*o`) | `ic` |

So *warming* loses its ending because step 1b asks only for a vowel, and *warmer* keeps its own because step 4 asks for $m > 1$. *Climate* passes step 4 as well, where *-ate* would leave *clim*, with measure 1, before step 5a takes its *e*.

**generalizations** and **oscillators**

These are the two traces Porter gives in the paper (§2).

| Word | Step | Rule applied | Result |
|---|---|---|---|
| generalizations | 1a | S → | *generalization* |
| generalizations | 2 | IZATION → IZE (stem *general*, $m = 3$) | *generalize* |
| generalizations | 3 | ALIZE → AL (stem *gener*, $m = 2$) | *general* |
| generalizations | 4 | AL → (stem *gener*, $m = 2$) | `gener` |
| oscillators | 1a | S → | *oscillator* |
| oscillators | 2 | ATOR → ATE (stem *oscill*, $m = 2$) | *oscillate* |
| oscillators | 4 | ATE → (stem *oscill*, $m = 2$) | *oscill* |
| oscillators | 5b | LL → L (word *oscill*, $m = 2$) | `oscil` |

The final stem of *generalizations* is `gener`. *Generous* reaches the same stem more quickly. Step 1a removes its final *s*, as it would from any plural, and step 4 removes the remaining *-ou* from *gener* ($m = 2$). *General* and *generous* are therefore merged, an over-stemming error.

**hopefulness**

| Step | Rule applied | Result |
|---|---|---|
| 2 | FULNESS → FUL (stem *hope*, $m = 1$) | *hopeful* |
| 3 | FUL → (stem *hope*, $m = 1$) | *hope* |
| 5a | E → needs $m > 1$, or $m = 1$ and not `*o`; *hop* has $m = 1$ and ends consonant-vowel-consonant | *hope* (unchanged) |

The `*o` condition keeps the final *e*, because *hop* with the *e* removed would look like a different word.

**relational**

| Step | Rule applied | Result |
|---|---|---|
| 2 | ATIONAL → ATE (stem *rel*, $m = 1$) | *relate* |
| 4 | ATE → needs $m > 1$; *rel* has $m = 1$ | *relate* (unchanged) |
| 5a | E → (stem *relat*, $m = 2$) | *relat* |

**conditional**

| Step | Rule applied | Result |
|---|---|---|
| 2 | TIONAL → TION (stem *condi*, $m = 1$) | *condition* |
| 4 | ION → needs $m > 1$ and a stem ending in *s* or *t*; *condit* has $m = 2$ and ends in *t* | *condit* |

Step 2 deliberately turns *-tional* into *-tion* rather than removing it. Step 4 can then treat *conditional* exactly as it treats *condition*, and both end as `condit`. Step 2's other rules follow the same design: they reduce a compound suffix to a simpler one that a later step already knows how to remove.

**rating**

| Step | Rule applied | Result |
|---|---|---|
| 1b | ING → (stem *rat* contains a vowel); cleanup AT → ATE | *rate* |
| 4 | ATE → needs $m > 1$; *r* has $m = 0$ | *rate* (unchanged) |
| 5a | E → needs $m > 1$, or $m = 1$ and not `*o`; *rat* has $m = 1$ and ends consonant-vowel-consonant | *rate* (unchanged) |

The cleanup rules of step 1b restore the *e* that *-ing* removal destroyed, so that *rating* and *rate* meet at `rate`. The `*o` condition in step 5a then keeps that *e*, for the same reason as in *hopefulness*. Compare *hopping*, where the cleanup instead removes a doubled consonant. *Hopp* becomes *hop*, the same stem as *hop* and *hops*.

**agreed** and **feed**

| Word | Step | Rule applied | Result |
|---|---|---|---|
| agreed | 1b | EED → EE (stem *agr*, $m = 1$) | *agree* |
| agreed | 5a | E → (stem *agre*, $m = 1$, ends in a vowel, so not `*o`) | `agre` |
| feed | 1b | EED → EE needs $m > 0$; *f* has $m = 0$ | `feed` |

Because *-eed* is the longest matching suffix of *feed*, the rule for *-ed* is never considered, and *feed* survives intact rather than becoming *fe*.

**controlling**

| Step | Rule applied | Result |
|---|---|---|
| 1b | ING → (stem *controll* contains a vowel); the double *l* is kept, since the cleanup exempts *l*, *s*, and *z* | *controll* |
| 5b | LL → L (word *controll*, $m = 2$) | *control* |

Step 1b keeps the double *l* so that *falling* can become *fall* rather than *fal*. Step 5b removes it later, and only for words long enough ($m > 1$) that the result is still plausible: *controll* becomes *control*, while *fall* stays *fall*.

**happiness**, **formality** and **electrical**

None of the traces above passes through step 1c into step 2, or through step 3 into step 4. These three do.

| Word | Step | Rule applied | Result |
|---|---|---|---|
| happiness | 1a | SS → SS (the identity rule; the word is unchanged) | *happiness* |
| happiness | 3 | NESS → (stem *happi*, $m = 1$) | `happi` |
| formality | 1c | Y → I (stem *formalit* contains a vowel) | *formaliti* |
| formality | 2 | ALITI → AL (stem *form*, $m = 1$) | *formal* |
| formality | 4 | AL → needs $m > 1$; *form* has $m = 1$ | `formal` |
| electrical | 3 | ICAL → IC (stem *electr*, $m = 2$) | *electric* |
| electrical | 4 | IC → (stem *electr*, $m = 2$) | `electr` |

*Happiness* ends as `happi`, the stem that step 1c gives *happy*, so the noun and the adjective meet. *Formality* reaches step 2 only because step 1c has first turned its *y* into *i*: the rule is written for *-aliti*, not *-ality*. *Electrical* shows step 3 preparing a suffix for step 4, as step 2 did for *conditional*. *Electricity* ends at the same `electr`.

All these stems were checked against the NLTK implementation of the original algorithm, and the traces were produced by `tools/experiments/textproc/porter_trace.py`.

The demo below runs the same algorithm in the browser. It labels each letter of a word C or V and brackets the $VC$ pairs that make up the measure. For every step it lists:

- the rule with the longest matching suffix;
- the stem that rule would leave, and that stem's measure;
- whether the condition holds.

The button feeds the current stem back in, which shows that stemming a stem can change it again (see "Stemming a stem" below).

{{demo: porter-stemmer | The Porter stemmer step by step. Type a word or choose an example: the letters are labeled consonant (C) or vowel (V), each VC pair is bracketed to show the measure m, and the table shows, for each of the eight steps, the rule with the longest matching suffix, the remaining stem and its measure, and whether the rule fires. Notice how cement and replacement part ways at step 4, and try warmer and warming, or press the button on university.}}

## What the steps do to a real vocabulary

Single words show how the rules work. Which rules do the work shows only on a whole vocabulary. Porter reported it for his own test vocabulary of 10,000 words, counting the words reduced at each step (1980, §2). On the 28,390 distinct alphabetic words of the Reuters-21578 newswire collection, `tools/experiments/textproc/porter_stats.py` counts the words that each step changes. The table sets the two side by side. Porter counted step 1 and step 5 as wholes, and a word reduced at several steps counts once at each, in both columns.

| Step | Porter (1980), of 10,000 words | Reuters-21578, of 28,390 words |
|---|---|---|
| 1 | 3,597 | 1a: 4,619 (16.3%); 1b: 3,789 (13.3%); 1c: 1,821 (6.4%) |
| 2 | 766 | 1,007 (3.5%) |
| 3 | 327 | 398 (1.4%) |
| 4 | 2,424 | 3,683 (13.0%) |
| 5 | 1,373 | 5a: 3,215 (11.3%); 5b: 266 (0.9%) |
| Not changed | 3,650 | 13,721 |

On both vocabularies the plural and *-ed*/*-ing* rules of step 1 and the long-stem rules of step 4 do most of the work, and steps 2 and 3 the least. Porter's vocabulary ended with 6,370 distinct stems, which he describes as reducing the vocabulary "by about one third" (§2). On Reuters the algorithm produces 20,906 distinct stems, 73.6 percent of the vocabulary, a smaller reduction than Porter's 63.7 percent. Just over half the Reuters words, 14,669, are changed at all. Of these, 11,177 are changed by a single step, 2,895 by two, 557 by three, and 40 by four. The script does not establish why the two vocabularies differ. Porter gives his test vocabulary only by its size (§2); his only description of what the program was run on is "relatively small vocabulary lists derived from continuous text files" (§1). So the two cannot be matched word for word.

**Example (rules against work).** Steps 2 and 3 hold 27 of the algorithm's suffix rules, against 19 in step 4, and do little of its work: on Reuters they change 3.5 and 1.4 percent of the words. The compound suffixes they handle, such as *-ization* and *-fulness*, are rare. The figure shows how the work divides among the steps:

{{figure: step-changes.svg | Percentage of the 28,390 Reuters words that each step of the Porter stemmer changes. Notice that the short steps do the work: the plural rules of step 1a lead at 16.3 percent, followed by the -ed and -ing rules of step 1b, the suffix removal of step 4, and the final-e rule of step 5a. Steps 2 and 3, with 27 of the algorithm's suffix rules, change only 3.5 and 1.4 percent of words.}}

The vocabulary reduction measures conflation, not retrieval effectiveness. Whether the conflations help a search is a separate question, which [[stemming-and-lemmatization|Stemming and Lemmatization]] takes up with retrieval experiments.

## What the rules get wrong

The Porter stemmer's errors follow from its design: rules read letters, conditions count vowel-consonant sequences, and no dictionary is consulted. Porter expected a success rate "significantly less than 100%" from any suffix list (1980, §1).

**Over-stemming.** Unrelated words that happen to share a long enough beginning reach one stem. *General* and *generous* meet at `gener`, as the traces above show, and so do *generic* and *generalization*. Croft, Metzler and Strohman (2010, §4.3.4, Table 4.7, p. 93) list such pairs among the original stemmer's errors, including *organization* and *organ*, *university* and *universe*, and *execute* and *executive*, and they note that confusing *execute* with *executive*, or *organization* with *organ*, "could cause significant problems in the ranking". Manning, Raghavan and Schütze (2008, §2.2.4, p. 34) give a family: *operate*, *operating*, *operates*, *operation*, *operative*, *operatives* and *operational* all become `oper`, so a query for *operational research* can match documents about *operating systems*. On Reuters, `oper` is the largest class the stemmer forms, with 13 words, as [[stemming-and-lemmatization|Stemming and Lemmatization]] measures.

**Under-stemming.** Related words that differ in a way the rules do not cover stay apart. Irregular forms such as *ran* and *run* are never joined: the rules only remove suffixes, and Porter did not handle irregular forms at all (2001, §6), nor even roots that change when a suffix is added, such as *deceive* and *deception* (1980, §1). *Warmer* stays apart from *warm* because of the measure condition.

**Short words.** A short word that ends in letters that look like a suffix loses them: *news* becomes `new`, *was* becomes `wa`, *ice* becomes `ic` and *gas* becomes `ga`. The `*v*` and measure conditions do not stop step 1a, which has no condition, or step 5a, where a stem of measure 1 loses its *e* unless it ends consonant-vowel-consonant. False conflations of this kind are what users complained of. Porter writes that the stemmer does not handle irregular forms at all, and that this "has never been an area of complaint"; complaints were "always about false conflations, for example new and news" (Porter, 2001, §6). On the Snowball page for his revised English stemmer he records where some complaints came from: *news* was noticed to be no plural of *new* "when IR systems were being set up for Reuters", and *Howe* had to be separated from *how* after a search for "Sir Geoffrey Howe" in a demonstration at the House of Commons. He sums up the feedback as "seven or eight words in twenty years" (Porter, Porter2 page).

The stemmer's output is often not a word, and that is by design rather than error. Porter writes that it "tries to make the unstemmed forms guessable from the stemmed forms", as *appropri* suggests *appropriate*, and that whether a stem looks like a word cannot matter if users never see it (Porter, 2001, §5). Croft, Metzler and Strohman (2010, §4.3.4, pp. 94–95) note the cost when stems are shown in a search interface.

### Stemming a stem

One further property matters in practice: the algorithm is not **idempotent**. Applying it to its own output can shorten a stem further, so *university* becomes `univers`, and `univers` becomes `univ`. The reason is that a stem can end in letters that look like a suffix. `univers` ends in *s*, which step 1a removes, leaving *univer*. That ends in *-er*, which step 4 removes, since *univ* has $m = 2$. This is not rare. Of the 28,390 Reuters words, 1,134 (4.0 percent) have stems that change when stemmed again, among them some of the most frequent words in the collection:

| Word | Stem | Stem of the stem |
|---|---|---|
| increase | `increas` | `increa` |
| because | `becaus` | `becau` |
| japanese | `japanes` | `japan` |
| financial | `financi` | `financ` |
| agreed | `agre` | `agr` |
| proposal | `propos` | `propo` |
| use | `us` | `u` |

Of those 1,134 words, 1,076 settle after one more pass, 57 after two, and one after three. That one is a misspelling, *rapeseeed*, the longest chain in the collection: it becomes `rapesee`, `rapese`, `rapes`, and finally `rape`. Code that stems a term that has already been stemmed will look up the wrong term. [[building-an-indexing-pipeline|Building an Indexing Pipeline]] measures that error in an indexer whose query parser stems each term twice, and counts 1,060 such words among 27,959, or 3.8 percent, where this page counts 1,134 among 28,390. Both counts are of Reuters-21578. They differ because the vocabularies come from different tokenizers (a regular expression here, NLTK's tokenizer with a letters-only filter there) and because this page uses the original algorithm and that one NLTK's default mode, described below.

## Implementations and variants

"The Porter stemmer" names a published algorithm, Porter's own reference programs, and many other programs, and they do not all give the same stems. Porter (2001, §1) found the disparity between the definition and "many of its purported implementations" to be "much wider than is generally realised in the IR community", and named three causes that compound: misunderstanding of the original algorithm, bugs in the encodings, and programmers' "almost irresistible urge" to add improvements. A Perl script advertised as an implementation, tested in October 2001 on a large sample vocabulary, stemmed 14 percent of the words incorrectly, and researchers who pick up faulty versions report "Porter stemming" in experiments that are then not quite repeatable (§1). His algorithm page lists the faults seen most often: the rules of a step applied in turn rather than by longest match, the ION and step 5b conditions misread, and, more crudely, the test for *y* as consonant or vowel set up the wrong way round (Porter, algorithm page).

Porter's answer was a definitive version. His algorithm page distributes an ANSI C program that "may be regarded as definitive, in that it now acts as a better definition of the algorithm than the original published paper". That program, like the BCPL original, departs from the published rules in three minor points, which may go back to the program from which the published algorithm was derived:

- an extra step 2 rule, LOGI → LOG, so that *archaeology* meets *archaeological*;
- BLI → BLE in place of ABLI → ABLE, so that *possibly* meets *possible*;
- words of one or two letters are left alone.

By the published rules none of these joins happens: *archaeology* stems to `archaeologi` and *archaeological* to `archaeolog`, *possibly* to `possibli` and *possible* to `possibl`. The third point matters for very common words. A one-letter word passes through the published algorithm unchanged in any case, but a two-letter word can lose a final *s* in step 1a: the published rules turn *as* into `a` and *is* into `i`, and the reference programs leave both whole.

**This site's implementation.** The site's stemmer, `app/porter.py`, follows the published rules: it has neither extra rule and no length test, so it stems *is* to `i`, as NLTK's original mode does, and keeps *possibly* (`possibli`) apart from *possible* (`possibl`). `tools/experiments/textproc/porter_stats.py` checks that it agrees with NLTK's original mode, and with the traced implementation used on this page, on 251,369 words. The site's search index adds only the third of the reference programs' departures around it, stemming only words of three or more letters, because by the published rules a stray *s* would stem to the empty string and *es* to `e`; [[how-this-search-works|How This Search Works]] traces the stemmer's place in that index.

**NLTK's two modes.** Even a correct implementation may differ on purpose. NLTK's `PorterStemmer` applies by default a set of extensions to the original algorithm, and an option selects the original (NLTK Project, documentation of `nltk.stem.porter`). The two modes give different stems for some words:

| Word | Original algorithm | NLTK default |
|---|---|---|
| dying | `dy` | `die` |
| skies | `ski` | `sky` |
| news | `new` | `news` |
| ice | `ic` | `ice` |

An index built with one mode and queried with the other will silently fail to match such words. The differences are not confined to curiosities. On the Reuters vocabulary the two modes disagree on 590 words (2.1 percent), and many of them are common. The original algorithm reduces *is* to `i`, *they* to `thei`, *may* to `mai`, and *today* to `todai`, where NLTK's default leaves them whole. NLTK's Snowball English stemmer disagrees with the original on 1,160 words (4.1 percent), including *was* and *has*, which the original reduces to `wa` and `ha`. These counts come from `tools/experiments/textproc/porter_stats.py`. Recording the exact stemmer and mode with the index is part of the analysis consistency described in [[designing-a-modular-search-engine|Designing a Modular Search Engine]].

**Porter2.** Porter's own revision, the English stemmer of the Snowball project, often called Porter2, "derives from" the original (Porter, algorithm page) and, in Croft, Metzler and Strohman's words, "fixes some of these problems" (2010, §4.3.4, p. 93). It leaves words of two letters or less alone, changes a final *y* to *i* less often, adds rules such as the removal of *-ly*, and keeps a small list of exceptional forms, among them *news*; it also stems *dying* to *die* (Porter, Porter2 page). NLTK's Snowball stemmer gives `die`. In Porter's sample vocabulary, Porter and Porter2 stem slightly over 5 percent of words to different forms (Porter2 page). On his algorithm page Porter calls the original slightly inferior and "frozen", recommends the Snowball stemmer for practical work, and keeps the original for research "where the experiments need to be exactly repeatable".

Porter2 has versions of its own. Its page dates its changes from December 2001 onward, and the changes listed for the Snowball 3.0.0 release include keeping *university* apart from *universe* and *organ* apart from *organize* (Porter2 page). NLTK's Snowball English stemmer, in the version used for this page's measurements (NLTK 3.10.4), still stems *university* and *universe* both to `univers`, so it does not include that change.

**Descriptions and the rules.** Published descriptions do not always match the rules they describe. Porter's paper states that *relate* and *relativity* "are conflated together in the algorithm described here" (§1), but by its published rules, as this site's implementation and NLTK's original mode apply them, *relate* stems to `relat` and *relativity* to `rel`; NLTK's Snowball stemmer gives `relat` for both. Porter (2001, §1) observes, in general, that "researchers who work on stemming will sometimes give incorrect examples of the behaviour of the Porter stemmer in their published works". Croft, Metzler and Strohman (2010, §4.3.4, pp. 92–93) introduce "the Porter stemmer" and then give, as the first parts of its step 1, rules that keep *gas* whole and turn *ties* into *tie*. Those are the rules of Porter2. The 1980 algorithm turns *ties* into *ti*, Porter's own example, and *gas* into `ga`. Their table of the original stemmer's errors lists *policy* and *police* as merged, which the published rules keep apart, as `polici` and `polic`; the other pairs this page quotes from that table agree with the published rules.

## Terms used on this page

- **Consonant and vowel** (Porter's sense): a consonant is a letter other than *a*, *e*, *i*, *o* and *u*, and other than a *y* preceded by a consonant; every other letter is a vowel.
- **Measure** ($m$): the number of vowel-run, consonant-run pairs in a word or stem written as $[C](VC)^m[V]$.
- **Rule**: $(\text{condition})\ S_1 \rightarrow S_2$, replacing the suffix $S_1$ by $S_2$ when the stem before $S_1$ satisfies the condition.
- **Stem** (in a rule): the part of the word before the suffix the rule matches. The stemmer's final output is also called the word's stem.
- **Longest match**: within one step, only the rule with the longest matching suffix is considered; if its condition fails, the step changes nothing.
- **Conflation**: mapping different words to one index term.
- **Over-stemming and under-stemming**: conflating words that should be kept apart, and failing to conflate words that belong together; [[stemming-and-lemmatization|Stemming and Lemmatization]] defines both.
- **Idempotent**: unchanged by a second application; the Porter stemmer is not.
- **Reference implementation**: a program distributed by an algorithm's author as its definitive version; Porter's ANSI C program is the reference for the Porter stemmer.

## Worked problems

The second and third problems restate exercises from Manning, Raghavan and Schütze (2008, Exercises 2.4 and 2.3, p. 35) and solve them in the site's own words. The first and fourth are posed on this page's rules. Every label, measure and stem is checked by `tools/experiments/textproc/porter_trace.py`, which also confirms that the site's own stemmer gives the same stems.

**Problem 1.** Find the measure of *private*, *oaten*, *yes*, *crying*, *arctic* and *seabird*.

*Solution.* The measures are 2, 2, 1, 1, 2 and 2. Label each letter, then count the places where a V is immediately followed by a C.

| Word | Letters labeled | V-then-C places | $m$ |
|---|---|---|---|
| private | `CCVCVCV` | *i-v*, *a-t* | 2 |
| oaten | `VVCVC` | *a-t*, *e-n* | 2 |
| yes | `CVC` | *e-s* | 1 |
| crying | `CCVVCC` | *i-n* | 1 |
| arctic | `VCCCVC` | *a-r*, *i-c* | 2 |
| seabird | `CVVCVCC` | *a-b*, *i-r* | 2 |

The *y* rule decides two of them. In *yes* the *y* is the first letter, follows no consonant, and is a consonant. In *crying* it follows the consonant *r* and is a vowel, so *yi* is one vowel run and the word has a single $VC$. The final vowel of *private* adds nothing, because no consonant follows it.

**Problem 2 (after Manning, Raghavan and Schütze, Exercise 2.4).** The rule group of step 1a is SSES → SS, IES → I, SS → SS, S → (empty). (a) What is the identity rule SS → SS for? (b) What does this group alone make of *circus*, *canaries* and *boss*? (c) What rule would stem *pony* to match *ponies*? (d) The stems of *ponies* and *pony* look odd. Does that harm retrieval?

*Solution.* (a) It protects words ending in *-ss*. Only the rule with the longest matching suffix is considered, and for *caress* or *boss* that is SS → SS, which changes nothing. Without it the longest match would be S →, and *caress* would become *cares*.

(b) *Circus* becomes `circu`, *canaries* becomes `canari`, and *boss* stays `boss`. *Circus* ends in a single *s* after *u*, so only S → matches. *Canaries* ends in *-ies*, the longest match, which becomes *i*. *Boss* ends in *-ss* and is caught by the identity rule. The first result is an error of this rule group: *circus* is not a plural.

(c) A rule Y → I. *Ponies* becomes `poni` by IES → I, and *pony* is untouched by step 1a, so the two would stay apart. Porter's algorithm has the rule as step 1c, with the condition that the stem contains a vowel: *pon* does, so *pony* becomes `poni` as well.

(d) No. A stem is a key for matching and is never shown to a user. What matters is that the forms of a word reach the same key and that unrelated words do not. `poni` joins *pony* and *ponies*, which is the purpose, so nothing is lost by its not being a word.

**Problem 3 (after Manning, Raghavan and Schütze, Exercise 2.3).** The Porter stemmer gives each of the following pairs one stem. Verify that, and say which pairs should not be conflated: *abandon* and *abandonment*; *absorbency* and *absorbent*; *marketing* and *markets*; *university* and *universe*; *volume* and *volumes*.

*Solution.* All five pairs do share a stem, and the fourth pair, with some queries the third, should be kept apart.

| Pair | Rules that fire | Common stem |
|---|---|---|
| abandon, abandonment | none; step 4 MENT → (stem *abandon*, $m = 3$) | `abandon` |
| absorbency, absorbent | 1c Y → I, 2 ENCI → ENCE, 4 ENCE → (stem *absorb*, $m = 2$); 4 ENT → | `absorb` |
| marketing, markets | 1b ING → (stem *market* contains a vowel); 1a S → | `market` |
| university, universe | 1c Y → I, 4 ITI → (stem *univers*, $m = 3$); 5a E → | `univers` |
| volume, volumes | 5a E → (stem *volum*, $m = 2$); 1a S →, then 5a E → | `volum` |

*Abandon* and *abandonment*, *absorbency* and *absorbent*, and *volume* and *volumes* are forms of one concept, and a searcher for one wants the other. *University* and *universe* have unrelated meanings, so this conflation only lowers precision; it is the over-stemming error named in [[stemming-and-lemmatization|Stemming and Lemmatization]]. *Marketing* and *markets* are related by derivation, but a query about marketing, the business activity, gains little from documents about stock markets, so this pair helps some queries and harms others. The judgment is about meaning and is not something the rules can make.

**Problem 4.** Trace *sensibilities* through the algorithm, and compare its stem with that of *sensible*.

*Solution.* Both end as `sensibl`.

| Step | Rule applied | Result |
|---|---|---|
| 1a | IES → I | *sensibiliti* |
| 2 | BILITI → BLE (stem *sensi*, $m = 1$) | *sensible* |
| 4 | IBLE → needs $m > 1$; *sens* has $m = 1$ | *sensible* (unchanged) |
| 5a | E → (stem *sensibl*, $m = 2$) | `sensibl` |

Step 1a produces the *-biliti* ending that step 2 is written for, and step 2 turns the noun into the adjective. From there the word is treated exactly as *sensible* is: step 4 finds *-ible* but leaves it, because *sens* has only one $VC$, and step 5a removes the final *e*, because *sensibl* is labeled `CVCCVCC` and has $m = 2$. A second pass leaves `sensibl` unchanged, so this stem is one of the 96 percent that are stable under restemming.

## A stem is a matching key, defined by one exact program

The Porter stemmer is five steps of suffix rules, and its judgment lies in the conditions. The measure counts vowel-consonant sequences in what a rule would leave, and Porter claims no linguistic basis for it: it was chosen because it worked. The rules strip *-ing* from *warming* and leave the *-er* on *warmer*, keep *wander* whole for the same reason, and turn *ponies* into `poni` and *relational* into `relat`. None of that is a claim about English words. A stem is a key under which an index files the forms of a word, and it is good if the right forms share it and the wrong ones do not, whether or not it is a word. On Reuters the algorithm keeps 73.6 percent of the vocabulary as distinct stems, with most of its work done by the short rules of steps 1, 4 and 5.

Because a stem is defined only by the program that made it, the program must be the same, applied the same number of times, on both sides of the index. Stemming a stem changes 4.0 percent of the Reuters words again. NLTK's two modes disagree on 590 Reuters words, NLTK's Snowball stemmer and the original on 1,160, and implementations that misread one rule disagree on words such as *argument*. That is why Porter froze the original for repeatable experiments, why, in his words, his reference program now acts as a better definition of the algorithm than the paper, and why an index must record which stemmer, in which version, built it.

Every word here was spelled correctly. A query with a typing error in it matches no term, however it is stemmed. [[spelling-correction|Spelling Correction and Phonetic Matching]] establishes how a system finds the word the user meant: by edit distance to the dictionary's terms, then by frequency. [[stemming-and-lemmatization|Stemming and Lemmatization]] measures what Porter's conflations do to retrieval, against lemmatization and the more aggressive Lancaster stemmer, and [[building-an-indexing-pipeline|Building an Indexing Pipeline]] shows the double-stemming error in a working indexer.

## References

- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §4.3.4 (pp. 91–95, Table 4.7 on p. 93). Addison-Wesley. Authors' PDF edition.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §2.2.4 (pp. 32–34) and Exercises 2.3 and 2.4 (p. 35). Cambridge University Press. Online edition (2009); page numbers follow it.
- NLTK Project. Documentation of the module `nltk.stem.porter`. https://www.nltk.org/api/nltk.stem.porter.html
- Porter, M. F. (1980). An algorithm for suffix stripping. *Program*, 14(3), 130–137. Text as reproduced on the author's site, with a few typos corrected (https://tartarus.org/martin/PorterStemmer/def.txt); locations are by its section numbers.
- Porter, M. F. (2001). Snowball: A language for stemming algorithms. https://snowballstem.org/texts/introduction.html
- Porter, M. F. The English (Porter2) stemming algorithm. Snowball. https://snowballstem.org/algorithms/english/stemmer.html. Accessed 20 December 2026.
- Porter, M. F. The Porter stemming algorithm. https://tartarus.org/martin/PorterStemmer/. Accessed 20 December 2026.
