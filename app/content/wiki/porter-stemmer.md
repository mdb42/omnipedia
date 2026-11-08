---
title: The Porter Stemmer
summary: The most widely used English stemmer, rule by rule. The measure of a stem, the conditions on rules, the five steps of suffix removal with the examples from Porter's paper, worked traces, and the algorithm's known faults and variants.
tags: information retrieval, text processing, stemming, algorithms
topic: text-processing-and-indexing
---

Martin Porter's suffix-stripping algorithm (Porter, 1980) is short enough to print on two pages, and it has been the most widely used English stemmer in retrieval systems for over four decades. Its rules are simple, and their power comes from how they are conditioned. Each rule removes or replaces a suffix only if what remains is long enough, measured in a specific way, to be plausibly a stem. That condition is what lets the algorithm turn *replacement* into `replac` while leaving *cement* alone.

This article presents the algorithm in full, following Porter's paper and using its own examples, then traces several words through it. The [[stemming-and-lemmatization|stemming and lemmatization]] article compares Porter's algorithm with other stemmers and summarizes its effect on retrieval.

## Consonants, vowels, and the measure

Porter defines a **vowel** as one of *a*, *e*, *i*, *o*, *u*, or a *y* that follows a consonant. Any other letter is a **consonant**. So *y* is a consonant in *yes* and *toy*, and a vowel in *by* and *happy*.

Write a maximal run of consonants as $C$ and a maximal run of vowels as $V$. Every word then has the form

$$[C](VC)^m[V],$$

an optional initial run of consonants, then $m$ repetitions of a vowel run followed by a consonant run, then an optional final run of vowels. The number $m$ is the **measure** of the word or stem. Roughly, it counts syllables that end in a consonant, but it is computed from letters alone, not from pronunciation. Porter's examples:

| Measure | Examples |
|---|---|
| $m = 0$ | *tr*, *ee*, *tree*, *y*, *by* |
| $m = 1$ | *trouble*, *oats*, *trees*, *ivy* |
| $m = 2$ | *troubles*, *private*, *oaten*, *orrery* |

For example, *trouble* is $C$ (*tr*) $V$ (*ou*) $C$ (*bl*) $V$ (*e*), which has one $VC$ pair, so $m = 1$.

## Rules and conditions

Each rule has the form

$$(\text{condition})\ S_1 \rightarrow S_2,$$

meaning: if the word ends in the suffix $S_1$, and the **stem**, the part of the word before $S_1$, satisfies the condition, replace $S_1$ with $S_2$. $S_2$ is often empty. Conditions combine the measure with four further tests on the stem:

- `*S`: the stem ends with *s* (and similarly for other letters);
- `*v*`: the stem contains a vowel;
- `*d`: the stem ends with a double consonant, such as *-tt* or *-ss*;
- `*o`: the stem ends consonant-vowel-consonant, where the final consonant is not *w*, *x*, or *y*, as in *-wil* or *-hop*.

Within each step, when several rules match, only the one with the **longest** matching suffix is considered, and if its condition fails, nothing in that step applies. The steps run in sequence, each operating on the output of the one before.

## The five steps

The steps below list every rule, with Porter's example for each. Each example shows the effect of that rule alone, not the final stem: *relational* becomes *relate* in step 2 and ends as `relat` after step 5a.

### Step 1: plurals and past participles

**Step 1a** handles plurals:

| Rule | Example |
|---|---|
| SSES → SS | *caresses* → *caress* |
| IES → I | *ponies* → *poni*, *ties* → *ti* |
| SS → SS | *caress* → *caress* |
| S → | *cats* → *cat* |

**Step 1b** handles *-ed* and *-ing*:

| Rule | Example |
|---|---|
| ($m > 0$) EED → EE | *feed* → *feed*, *agreed* → *agree* |
| (`*v*`) ED → | *plastered* → *plaster*, *bled* → *bled* |
| (`*v*`) ING → | *motoring* → *motor*, *sing* → *sing* |

The `*v*` condition is what keeps *bled* and *sing* intact: removing the ending would leave *bl* or *s*, which contain no vowel. If the second or third rule succeeds, a cleanup rule restores endings that the removal damaged:

| Rule | Example |
|---|---|
| AT → ATE | *conflat(ed)* → *conflate* |
| BL → BLE | *troubl(ed)* → *trouble* |
| IZ → IZE | *siz(ed)* → *size* |
| (`*d` and not (`*L` or `*S` or `*Z`)) → single letter | *hopp(ing)* → *hop*, *tann(ed)* → *tan*, but *fall(ing)* → *fall*, *hiss(ing)* → *hiss*, *fizz(ed)* → *fizz* |
| ($m = 1$ and `*o`) → E | *fail(ing)* → *fail*, *fil(ing)* → *file* |

**Step 1c** turns a final *y* into *i* if the stem contains a vowel: *happy* → *happi*, but *sky* → *sky*.

### Step 2: double suffixes to single ones

Every rule in step 2 has the condition $m > 0$:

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

Several examples end in *i* because step 1c has already turned their final *y* into *i*: *differently* reaches step 2 as *differentli*.

### Step 3: further suffixes

Every rule has the condition $m > 0$:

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

Step 4 removes a final suffix when the remaining stem has $m > 1$, which requires at least two $VC$ sequences:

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

The measure condition is what protects short words. *Replacement* loses *-ement* because the remaining stem *replac* has $m = 2$. *Cement* keeps it, because the remainder would be *c*, with $m = 0$. Here the longest-match rule matters as well: *-ement* is the longest matching suffix, and once its condition fails, the shorter *-ment* and *-ent* are not tried.

### Step 5: tidying up

**Step 5a** removes a final *e*:

| Rule | Example |
|---|---|
| ($m > 1$) E → | *probate* → *probat*, *rate* → *rate* |
| ($m = 1$ and not `*o`) E → | *cease* → *ceas* |

**Step 5b** reduces a final double *l*: ($m > 1$ and `*d` and `*L`) → single letter, so *controll* → *control* but *roll* → *roll*.

## Worked traces

Running whole words through all five steps shows how the steps combine.

**generalizations**

| Step | Rule applied | Result |
|---|---|---|
| 1a | S → | *generalization* |
| 2 | IZATION → IZE (stem *general*, $m = 3$) | *generalize* |
| 3 | ALIZE → AL (stem *gener*, $m = 2$) | *general* |
| 4 | AL → (stem *gener*, $m = 2$) | *gener* |

The final stem is `gener`. *Generous* reaches the same stem in a single step, because step 4 removes *-ous* from *gener*. *General* and *generous* are therefore merged, an over-stemming error.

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

All these stems were checked against the NLTK implementation of the original algorithm.

## Strengths and faults

Porter's own evaluation reduced a vocabulary of 10,000 words to 6,370 distinct stems, shrinking the vocabulary by about a third. On the Cranfield 200 test collection, retrieval with its stems was slightly better than with a much more elaborate suffix-removal system, though the difference was small (Porter, 1980). The vocabulary reduction measures conflation, not retrieval effectiveness. It needs no dictionary and runs in one pass per step, and it conflates far less aggressively than iterative stemmers such as Lancaster. Its typical errors, over-stemming derived words such as *general* and *generous* and under-stemming irregular forms such as *ran* and *run*, are described in [[stemming-and-lemmatization|stemming and lemmatization]]. The original algorithm also gives odd results on some short words: *news* becomes `new`, *was* becomes `wa`, and *ice* becomes `ic`.

One further property matters in practice: the algorithm is not **idempotent**. Applying it to its own output can shorten a stem further, so *university* becomes `univers`, and `univers` becomes `univ`. Code that stems a term that has already been stemmed will look up the wrong term, as [[building-an-indexing-pipeline|my first indexer]] did.

## Implementations and variants

Porter later observed that many published implementations of his algorithm contained errors, and he distributed reference implementations to address this. Those reference implementations themselves depart from the published rules in three minor points, inherited from his original BCPL program: they add a step 2 rule LOGI → LOG, replace ABLI → ABLE with BLI → BLE, and leave words of one or two letters alone, apart from removing a final *s*, as Porter documents on his algorithm page. "The Porter stemmer" can therefore mean the published algorithm or the reference code. Even correct implementations may differ deliberately. NLTK's `PorterStemmer`, for instance, applies by default a set of extensions to the original algorithm, and an option selects the original. The two modes give different stems for some words:

| Word | Original algorithm | NLTK default |
|---|---|---|
| dying | `dy` | `die` |
| skies | `ski` | `sky` |
| news | `new` | `news` |
| ice | `ic` | `ice` |

An index built with one mode and queried with the other will silently fail to match such words. Recording the exact stemmer and mode with the index is part of the analysis consistency described in [[designing-a-modular-search-engine|designing a modular search engine]].

Porter's own revision, the English stemmer of the Snowball project and often called Porter2, fixes several faults of the original. For example, it leaves *news* and *dying* as `news` and `die`. For new systems it is generally preferred to the original algorithm (Porter, 2001).

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 2.2.4. Cambridge University Press.
- Porter, M. F. (1980). An algorithm for suffix stripping. *Program*, 14(3), 130–137.
- Porter, M. F. (2001). Snowball: A language for stemming algorithms. https://snowballstem.org/texts/introduction.html
- Porter, M. F. The Porter stemming algorithm. https://tartarus.org/martin/PorterStemmer/
