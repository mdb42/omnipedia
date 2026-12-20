---
title: Token Normalization
summary: Mapping tokens that differ superficially to the same index term. Equivalence classes against asymmetric query expansion, on a five-document example; case folding, its heuristic alternatives and truecasing, measured on the 10,788 Reuters-21578 stories; why lowercasing is not Unicode case folding; punctuation inside tokens; accents and diacritics; the four Unicode normalization forms, worked code point by code point; spelling variants, transliteration, scripts and dates; the rules applied one after another to Reuters, with what this site's own search does. Four worked problems, including Manning, Raghavan and Schütze's Exercise 2.2.
tags: information retrieval, text processing, normalization, Unicode
parent: text-processing-and-indexing
---

Token normalization merges tokens that should match into one index term, either as equivalence classes applied alike to documents and queries (cheap, symmetric, fixed at indexing time) or by asymmetric query expansion (more expressive, but only as complete as its table and paid on every query). Every merge trades precision for recall. On the 10,788 Reuters-21578 stories, case folding cuts the types from 60,203 to 49,530, 17.7 percent. Most of what it merges is position (*oil*, *Oil*, *OIL*); the harm sits in words such as *Fed*, *May* and *US*, and deleting periods after folding merges *U.S* with the pronoun *us*. Lowercasing is not Unicode case folding, and only the compatibility forms NFKC and NFKD merge ligatures and full-width characters. Limits: one nearly all-ASCII English collection; vocabulary counts, not retrieval effectiveness.

Lowercasing looks like the most harmless step in indexing. When [[search-engine-architecture|The Architecture of a Search Engine]] indexed its four Arctic sentences, it lowercased them without comment, so the query `arctic` matched the capitalized *Arctic* of d1, d2 and d4. In the Reuters-21578 news stories the same step merges *oil*, *Oil* and *OIL*, which differ only because of sentence position and all-capital headlines. It also merges *Fed*, the Federal Reserve, with *fed*, the past tense of *feed*. Merges of this kind reach real searchers. Manning, Raghavan and Schütze (2008, §2.2.3, p. 29, note 5) report that in August 2005 the top result on Google for the query *C.A.T.* was a site about cats, and they explain the example as two merges: deleting the periods turns the acronym into *CAT*, and lowercasing turns *CAT* into *cat* (p. 30). After [[tokenization|Tokenization]], *U.S.A.* and *USA*, *résumé* and *resume*, *Fed* and *fed* are pairs of different strings, and an index that stores strings exactly treats each pair as two words. Deciding which pairs to merge means deciding, before any query is typed, which differences a searcher will care about.

**Token normalization** is the process of canonicalizing tokens so that matches occur despite superficial differences in their character sequences (Manning, Raghavan and Schütze, 2008, §2.2.3, p. 28). The authors avoid the common name *term normalization*, because they reserve *term* for what the process produces (note 4). Normalization decides most of what counts as "the same word" in an index, short of the suffix stripping of [[stemming-and-lemmatization|stemming]]. Each merge helps the searcher who typed the other form and hurts the one who meant the difference: merging *U.S.A.* and *usa* helps, and merging *Windows* and *windows* conflates an operating system with part of a house.

This page assumes the vocabulary of tokens, types and terms from [[tokenization|Tokenization]], and code points as [[document-delineation|From Bytes to Documents]] introduces them. It is the home of equivalence classing and asymmetric expansion, of case folding and truecasing, of diacritic removal, and of the Unicode normalization forms as an indexing question. It follows Manning, Raghavan and Schütze (2008, §2.2.3, pp. 28–32) and Croft, Metzler and Strohman (2010, §4.1, p. 73, and §4.3.2, pp. 87–89), with Unicode Standard Annex #15 for the normalization forms and the Unicode Standard (Version 18.0, §3.13 and §5.18) for case folding.

## Equivalence classes and asymmetric expansion

Two tokens that differ as strings can be made to match in two ways, and Manning, Raghavan and Schütze (2008, §2.2.3, pp. 28–29) describe both.

The first creates **equivalence classes**. A normalization rule, such as "delete periods" or "convert to lowercase", is applied to every token in both documents and queries. All tokens that the rule maps to the same string fall into one class, and the index stores only that string. *U.S.A.* and *USA* both become `usa`, so either form in a query finds both forms in documents. The classes are implicit: nobody lists them, because they are whatever strings the rules happen to make identical (p. 28). That is the method's economy, and it also limits what it can express. The authors point out that it is only easy to write rules of this sort that remove characters. A rule can map *anti-discriminatory* to *antidiscriminatory* by deleting the hyphen, but nothing in the classes tells a system when to add one back (p. 28). And every class is symmetric: if *Windows* and *windows* are merged, a search for either finds both.

The second keeps distinctions in the index and maintains relations between unnormalized tokens instead. The usual way indexes the tokens as they are and keeps a **query expansion** list, which records for each query term the index terms it should match; the query term then becomes a disjunction of several postings lists. The alternative expands at index construction, so that a document containing *automobile* is indexed under *car* as well (p. 28). Either way there are more postings to store and merge, and the authors call both methods considerably less efficient than equivalence classing. The first adds an expansion dictionary and work at query time, and the second adds space for postings. They add that expanding the postings was traditionally seen as the greater disadvantage, but that with modern storage costs the flexibility of distinct postings lists is appealing (pp. 28–29).

The flexibility lies in asymmetry. Expansion lists can overlap without being identical, so the relation from query term to index term need not run both ways (p. 29). Their example (Figure 2.6, p. 28):

| Query term | Matches index terms |
|---|---|
| `window` | `window`, `windows` |
| `windows` | `Windows`, `windows`, `window` |
| `Windows` | `Windows` |

A user who types the capitalized `Windows` probably means the operating system, and gets only that. A user who types `window` or `windows` gets the singular and the plural. No equivalence class can say this, because a class would have to contain `Windows` for the query `windows` and exclude it for the query `window`.

### Five documents, two approaches

A five-document collection makes the difference concrete. The documents are:

1. *Windows crashed again*
2. *clean the windows*
3. *a window seat*
4. *WINDOWS update failed*
5. *the window of opportunity*

Under case folding as an equivalence class, the index holds `window` (documents 3 and 5) and `windows` (documents 1, 2 and 4). Under asymmetric expansion, the index keeps the case of each token, and the table above decides which terms each query reads.

**Example (one query, two answers).** The query `window` retrieves only documents 3 and 5 under case folding, because the singular and the plural are different strings. Under expansion it retrieves documents 2, 3 and 5, because the table sends `window` to `windows` as well. The full comparison:

| Query | Asymmetric expansion | Case-folded classes |
|---|---|---|
| `window` | 2, 3, 5 | 3, 5 |
| `windows` | 1, 2, 3, 5 | 1, 2, 4 |
| `Windows` | 1 | 1, 2, 4 |

Expansion gives the query `Windows` the operating-system story alone, while case folding cannot tell it from the query `windows`. But expansion misses document 4. Its all-capital `WINDOWS` appears nowhere in the table, and an expansion table is only as complete as its entries. Equivalence classes have the opposite weakness: they never miss a form the rule covers, and they never keep apart two forms the rule merges. (The example is computed by `tools/experiments/textproc/normalization.py`.)

The two methods can be combined, and the costs above suggest how; the division is this page's reasoning, not a rule from the sources. A merge that almost never hurts, such as making the two stored forms of *é* identical, costs nothing at query time when it is done in the index. A relation that holds only for some searchers, such as *car* and *automobile*, is safer as expansion, which can be changed without rebuilding the index. Manning, Raghavan and Schütze (2008, §2.2.3, p. 29) leave the balance open: the best amount of equivalence classing or query expansion "is a fairly open question". Doing some "definitely seems a good idea", they write, but doing a lot "can easily have unexpected consequences of broadening queries in unintended ways", and their example is the *C.A.T.* query that found cats.

## Case folding

**Case folding** maps every letter to one case, usually lowercase. Manning, Raghavan and Schütze (2008, §2.2.3, p. 30) call it a common strategy, and often a good idea: it lets *Automobile* at the start of a sentence match a query `automobile`, and it helps a web search engine whose users type `ferrari` when they want the car. Croft, Metzler and Strohman (2010, §4.1, p. 73) start from the "find" command of a word processor, where a search for *computer hardware* fails on a sentence that begins *Computer hardware* unless the user asks the program to ignore case. Ignoring case, they note, increases the probability of finding a match, and many search engines do not distinguish between uppercase and lowercase letters.

Case sometimes carries meaning, and folding destroys it. Many proper nouns come from common nouns and differ from them only in case (Manning, Raghavan and Schütze, 2008, p. 30; Croft, Metzler and Strohman, 2010, §4.3.2, p. 88):

- companies, as in *General Motors* and *general motors*, or *Apple* and *apple*;
- government organizations, as in *the Fed* and *fed*;
- person names, as in *Bush* and *bush*, or *Black* and *black*.

Acronyms that coincide with words are a further case: *MIT* and *mit* (German for *with*), *CAT* (the company) and *cat*, *US* and *us*.

### Folding some tokens, and truecasing

For English, Manning, Raghavan and Schütze (2008, p. 30) describe an alternative to lowercasing every token. The simplest heuristic lowercases the words at the beginning of a sentence and every word of a title that is all capitals or in which most or all words are capitalized. Those words are usually ordinary words capitalized by position, and a capital in the middle of a sentence is left alone, which is usually correct. The same decision can be made more accurately by a machine-learned sequence model with more features, which is known as **truecasing**.

Lita, Ittycheriah, Roukos and Kambhatla (2003) define truecasing as restoring case information to badly cased or uncased text, and their opening example shows what is at stake: "us rep. james pond showed up riding an it and going to a now meeting" (§1). Their truecaser is a trigram language model trained on two news corpora of 500 million tokens each, and it distinguishes four classes of words: all lowercase, first letter uppercase, all capitals, and mixed case (§2, §3). On current news stories, its output agreed with the case of the original articles about 98 percent of the time (§3.1). They evaluate it on named-entity recognition and content extraction and apply it to machine translation output; none of these is retrieval.

For search, both sources doubt that getting case right is worth much. Manning, Raghavan and Schütze (2008, p. 30) judge that truecasing "probably doesn't help if your users usually use lowercase regardless of the correct case of words", so lowercasing everything "often remains the most practical solution". Croft, Metzler and Strohman (2010, §4.3.2, p. 89) go further: apart from information extraction, which needs the text's capitalization and punctuation and must therefore run before case is discarded, "capitalization is rarely important for searching", and text can be lowercased for indexing. Capitalized words are used in queries quite often, they add, but in queries where the capitals do not reduce ambiguity; a word such as *Apple*, common in examples but less so in real queries, can be left to query reformulation or to the popularity of pages.

### What case folding merges in Reuters

In the Reuters stories, most of what folding merges is harmless, by the count of merged groups. Split into tokens by the Unicode word-boundary rules described in [[tokenization|Tokenization]], the 10,788 stories have 60,203 distinct types. Lowercasing them leaves 49,530, a reduction of 17.7 percent. Manning, Raghavan and Schütze (2008, §5.1, Table 5.1, p. 87) report nearly the same proportion for the much larger Reuters-RCV1: case folding, applied after numbers have been removed, cuts 17 percent of its distinct terms and 3 percent of its nonpositional postings. From the table's counts, 473,723 terms become 391,523 and 100,680,242 postings become 96,969,056, reductions of 17.4 and 3.7 percent. The 17.7 percent measured here includes the types that contain digits. [[stop-words|Stop Words]] sets out the rest of that table.

The Reuters reduction comes from 8,232 groups of types that differ only in case. In 8,031 of those groups, every form has one of three shapes:

- all lowercase, as in *oil*;
- a capital first letter, as in *Oil*;
- all capitals, as in *OIL*.

Sentence-initial capitals and Reuters' all-capital headlines produce exactly that pattern, so most of what folding merges is variation due to position. The three shapes are three of the four classes of Lita and colleagues' truecaser (the correspondence is this page's), and the fourth, mixed case such as *McCartney*, accounts for the other 201 groups, each of which holds at least one mixed-case form.

The textbooks' examples of harm are rare in this collection. *Bush* occurs 3 times and *bush* twice, and *Apple* and *apple* twice each. The risk is in words whose capitalized form is a different word and frequent. Counting occurrences in the collection:

| Capitalized form | Count | Lowercase form | Count | Merge |
|---|---|---|---|---|
| OPEC | 457 | opec | 6 | harmless (also *Opec*, 56) |
| Fed | 368 | fed | 14 | harmful (also *FED*, 236) |
| May | 1,030 | may | 865 | mixed: the month and the verb |
| US | 56 | us | 147 | harmful |
| IT | 198 | it | 8,747 | mostly harmless here |

The headline problem cuts both ways. *IT* in Reuters is almost always the pronoun in an all-capital headline, not information technology, so folding it is correct. But *MAY*, which occurs 233 times and nearly always in a headline, could be either the month or the verb. The counts come from `tools/experiments/textproc/normalization.py`.

**Example (folding cannot be undone later).** If the index folds case, no later stage, such as the ranking function, can still tell the month in a headline from the verb. After folding, the month, the verb and the headline form are all the term `may`, and the index records nothing else about them. Merges like *May* and *may* are the case for the heuristic of folding only sentence-initial and headline capitals; the opposite case, that searchers' capitals seldom tell such forms apart (users type lowercase, for Manning and colleagues; the capitals they do type rarely reduce ambiguity, for Croft and colleagues), is the one both textbooks make for folding everything.

### Lowercasing is not case folding

A natural assumption is that case folding means calling a lowercase function, but outside the unaccented Latin alphabet it does not. The Unicode Standard distinguishes the two. Case folding maps characters of different case to a single form for caseless matching, and it "is more than just conversion to lowercase" (Unicode Standard, Version 18.0, §5.18.4):

- The German *ß* is already lowercase, so lowercasing *Straße* leaves it unchanged. Case folding maps it to *strasse*, so that it matches the capitalized spelling *STRASSE*, which is how the default case mappings uppercase it (§5.18.2).
- Turkish has both a dotted and a dotless *i*, each with its own capital. The capital *İ* (dotted) lowercases to *i* with a combining dot, two code points, unless the software applies Turkish-specific rules. Default folding also maps the undotted capital *I* to the dotted *i*, where Turkish requires the dotless *ı*. The standard hard-codes the default folding of these two letters for the best default matching and provides alternate foldings for Turkic languages, noting that language information is often not available when strings are compared (§5.18.4).

A search system for such languages needs language-aware folding.

The difference is visible at the level of code points. Python's `lower()` implements Unicode lowercasing and `casefold()` implements default case folding:

| Input | Code points | `lower()` | `casefold()` |
|---|---|---|---|
| Straße | `53 74 72 61 DF 65` | straße | strasse |
| İstanbul | `130 73 74 ...` | i̇stanbul, 9 code points (`69 307 73 ...`) | i̇stanbul, the same |
| ﬁnd | `FB01 6E 64` | ﬁnd (unchanged) | find |
| ＡＢＣ１ | `FF21 FF22 FF23 FF11` | ａｂｃ１ (still full-width) | ａｂｃ１ |

Code points are in hexadecimal without the U+ prefix. Case folding expands *ß* and also the *ﬁ* ligature, but neither function turns full-width letters into ordinary ones. That is the job of the compatibility normalization described below.

Folding and normalization also have to be interleaved, not just ordered, because neither step preserves the work of the other. The standard's own example: case folding maps the precomposed *Å* to the precomposed *å*, but maps *A* followed by a combining ring to *a* followed by the same ring, and the two results are different strings although they are canonically equivalent (§3.13.5). It therefore defines a **canonical caseless match** as equality of `NFD(toCasefold(NFD(X)))`, and a **compatibility caseless match**, which also ignores compatibility differences, as equality of `NFKD(toCasefold(NFKD(toCasefold(NFD(X)))))`, with the second round of folding needed because decomposing a compatibility character such as U+3392 SQUARE MHZ can produce letters that must be folded again (D145, D146). The normalization forms these formulas use are the subject of the section on Unicode normalization below.

## Punctuation within tokens

Case is not the only difference between *U.S.A.* and `usa`. Tokenization decides where tokens end; normalization decides what to do with punctuation that remains inside them. Common rules delete periods in abbreviations (*U.S.A.* to `usa`, *Ph.D.* to `phd`). They also handle hyphens consistently, for example mapping *anti-discriminatory* and *antidiscriminatory* to one form (Manning, Raghavan and Schütze, 2008, §2.2.3, p. 28). Each rule has exceptions:

- numbers, such as *3.14*;
- version strings, such as *2.0*;
- identifiers in which punctuation is significant, such as *C++* and *.NET*.

A system can therefore apply punctuation rules only to tokens that look like words. Even then, a word-like abbreviation can collide with a word. Deleting the periods of *C.A.T.* is the first half of the merge that sent the query *C.A.T.* to a site about cats (pp. 29–30), and on Reuters the same deletion merges *U.S* with the pronoun *us*, as the measurements in the section on choosing how far to normalize show.

The choice made by [[tokenization|Tokenization]] constrains this one. This site's tokenizer treats every period between letters as a boundary, so *U.S.A.* becomes the three tokens `u`, `s` and `a` before any rule that deletes periods could see it whole, and the query `usa` does not match it (`tokens` in `app/search.py`).

## Accents and diacritics

In English, as Manning, Raghavan and Schütze (2008, §2.2.3, p. 29) put it, diacritics "have a fairly marginal status", and *cliché* might well match *cliche*, and *naïve* match *naive*. Removing marks in the index does that, and it also lets *resume* match *résumé* and *Universitat* match *Universität*. The standard method uses Unicode decomposition: each character is split into a base letter and combining marks, and the marks are deleted. Applied to *Universität naïve résumé*, it produces *Universitat naive resume*. Some letters, such as the Danish *ø* and the Polish *ł*, have no decomposition, so the method leaves them as they are; a system that wants them to match *o* and *l* needs a rule of its own.

Removing diacritics conflates words that differ only in their marks, and in many languages the marks are a regular part of the writing system. A few words differ only in their accents, as the Spanish *peña* ('cliff') and *pena* ('sorrow') are (p. 29). Even so, the authors argue that the important question is usually not prescriptive or linguistic but how users are likely to write queries. Many users type words without diacritics, "whether for reasons of speed, laziness, limited software, or habits born of the days when it was hard to use non-ASCII text on many computer systems", and for these users folding every word to its unaccented form may serve best (p. 29).

Some languages give users a second way to omit a mark. German has a convention by which a vowel with an umlaut can be written as a two-vowel digraph, and the authors want *Schütze* and *Schuetze* to be equivalent (p. 31). Mark removal alone does not achieve that: it maps *Schütze* to `schutze`, which is not the digraph spelling. This site's search shows the gap. Its folding maps *Schütze* to `schutze` and leaves *Schuetze* as `schuetze`, so a page that spells the name one way is not found by a query that spells it the other (`fold` in `app/search.py`).

Decomposition assumes that each accented letter is stored in one known way. It is not, and that is the subject of the next section.

## Unicode normalization

Unicode often provides more than one way to encode what is visibly the same text. *é* can be stored as the single code point U+00E9, or as the letter *e* followed by U+0301, a combining acute accent. The string *résumé* is six code points in the first form and eight in the second. The two look identical on screen, and they do not match as strings.

Unicode Standard Annex #15 (§1.1) defines two kinds of equivalence between such sequences. **Canonical equivalence** holds between characters or sequences that represent the same abstract character and should always look and behave the same when correctly displayed: the two encodings of *é*, or the ohm sign and the Greek capital omega. **Compatibility equivalence** is weaker. It holds between characters that represent the same abstract character but may differ in appearance or behavior, such as the ligature *ﬁ* and the letters *fi*, or a superscript digit and an ordinary one. Four **normalization forms** bring text to a single representation under one of the two equivalences:

- **NFD** (canonical decomposition) separates base letters from combining marks, which makes it the form from which marks can be deleted.
- **NFC** (canonical composition) decomposes and then recomposes to precomposed characters where they exist. Typical strings of precomposed accented characters are already in NFC, and the annex notes that W3C specifications recommend NFC for all content (§1.2).
- **NFKD** and **NFKC** apply the compatibility mappings as well, which merge characters that differ only in presentation. The ligature *ﬁ* becomes *fi*, full-width letters and digits become ordinary ones (*ＡＢＣ１* becomes *ABC1*), and superscript digits become ordinary digits.

**Example (which form makes what equal).** Every one of the four forms makes the two spellings of *résumé* equal as strings, as long as both spellings get the same form: both composed forms give six code points, and both decomposed forms give eight. NFC leaves *ﬁnd* alone. The ligature is a compatibility character, not a canonical variant, so only NFKC and NFKD turn it into *find*.

The four forms applied to a few strings show what each one does. The numbers are lengths in code points:

| Input | As stored | NFC | NFD | NFKC | NFKD |
|---|---|---|---|---|---|
| résumé, precomposed | 6 | résumé, 6 | 8 | résumé, 6 | 8 |
| résumé, combining accents | 8 | résumé, 6 | 8 | résumé, 6 | 8 |
| Ångström, with U+212B | 8 | Ångström (U+00C5), 8 | 10 | Ångström (U+00C5), 8 | 10 |
| ﬁnd | 3 | ﬁnd, 3 | 3 | find, 4 | 4 |
| ＡＢＣ１ | 4 | ＡＢＣ１, 4 | 4 | ABC1, 4 | 4 |
| x² | 2 | x², 2 | 2 | x2, 2 | 2 |

The Ångström row shows a quieter case. Unicode has a separate code point, U+212B ANGSTROM SIGN, that is canonically equivalent to the letter *Å* (U+00C5). The annex calls such characters singletons: they never remain in text after normalization, so even NFC replaces it (§1.2, Figure 3). The last three rows change only under the compatibility forms. (Computed with Python's `unicodedata` module in `tools/experiments/textproc/normalization.py`.)

### Compatibility normalization in an index

The compatibility forms erase distinctions, and the standard warns against applying them everywhere. UAX #15 states that NFKC and NFKD "must not be blindly applied to arbitrary text": they prevent round-trip conversion to many legacy character sets and may remove distinctions important to the meaning of the text. A superscript *²* in mathematical text is one such distinction. The annex compares the two forms to uppercase and lowercase mappings, "useful in certain contexts for identifying core meanings" (§1.2). The Unicode Standard (§5.18.4) gives both sides. Where case distinctions are not important, it says, compatibility distinctions are generally ignored as well, and text can be normalized to NFKC or NFKD after case folding, erasing both kinds of distinction; but such normalization should generally be done only on a restricted repertoire, such as identifiers.

Lucene applies them to arbitrary text all the same, and the same passages suggest why that need not contradict the warning. Its ICU normalization filter combines NFKC normalization, case folding and the removal of default-ignorable characters by default (Apache Software Foundation, Lucene 10.0.0 documentation for `ICUNormalizer2Filter`), the mapping the Unicode Standard calls NFKC_Casefold (§3.13.5, D147). The standard adds that a folded string normally does not replace the original, because the substitution may erase information; the original is stored beside a folded version used for fast comparison (§5.18.4). An inverted index has that shape: its terms are folded keys used only for matching, and the documents are kept and shown as written. The reading is this page's, not the standard's. A system whose users need the distinctions, such as superscripts in mathematics, indexes NFC text instead.

Without compatibility normalization, characters of these kinds never match the ordinary letters a user types. Ligatures are one source: [[document-delineation|From Bytes to Documents]] describes how text extracted from PDF files can carry ligature glyphs such as *ﬁ* that an extractor must map back to their letters.

### This site's normalization

This site's search folds page text and query words with one function. Text that is pure ASCII is lowercased. Other text is decomposed with NFKD; a short table then spells in ASCII the Latin letters that NFKD leaves whole (*ß* and *ẞ* as *ss*, *æ* as *ae*, *œ* as *oe*, *ø* as *o*, *ł* as *l*, *đ* and *ð* as *d*, *þ* as *th*, and the dotless *ı* as *i*); the combining marks are deleted; and the result is lowercased (`fold` and `_LETTERS` in `app/search.py`). Tokens are then cut as runs of the letters *a* to *z* and digits, after a possessive *'s* is dropped and Greek letters are replaced by their names, and a number such as *3.14* stays one token (`tokens`). So *ﬁnd* becomes `find`, *ＡＢＣ１* becomes `abc1`, *x²* becomes `x2`, *İstanbul* becomes `istanbul`, and both encodings of *Ångström* become `angstrom`. *Straße* and *STRASSE* are both `strasse`, and *łódź* is `lodz`, the same term as a query typed *Lodz*. A query word goes through the same functions before it is looked up (`SearchIndex._stems`), so each of these words is one term on both sides.

Three of the distinctions on this page survive. *Schütze* becomes `schutze` and *Schuetze* stays `schuetze`, so a page that spells the name one way is not found by a query that spells it the other; the umlaut convention of German is a rule this folding does not have. *U.S.A.* becomes the three tokens `u`, `s` and `a`, so the query `usa` does not find it. And a word in a script outside *a* to *z* and the digits, such as Cyrillic *привет* or Chinese *检索*, yields no tokens on the page side; as a query word it keeps its folded form, a term no page holds, so it matches nothing. The site's pages are in English, where such words are rare. Each of these is the behavior of `fold`, `tokens` and `_stems` in `app/search.py`, where a reader can check it.

## Other variation

Several further kinds of variation are usually handled by normalization or expansion.

- **Spelling variants.** British and American spellings (*colour*, *color*), and forms such as *ne'er* and *never*, can be merged by rules or by a variant table (Manning, Raghavan and Schütze, 2008, §2.2.3, p. 30).
- **Transliterations.** Names written in another script can have variant transliteration standards, giving *Chebyshev* and *Tchebycheff*, or *Beijing* and *Peking*. One way of dealing with them uses heuristics to equivalence class or expand terms with phonetic equivalents, of which the best known is Soundex (p. 32), described with [[spelling-correction|phonetic matching]].
- **Writing systems.** Japanese mixes Chinese characters, two syllabaries and Western characters, and the same word may be written in more than one of them; a word may be written in katakana for emphasis, or sometimes in hiragana and sometimes in Chinese characters. A user may type a whole query in hiragana because it is easier, "just as Western end users commonly use all lowercase", so successful retrieval requires equivalence classing across the writing systems (p. 31).
- **Function words in other languages.** French writes *the* as *le*, *la*, *l'* or *les*, depending on the gender and number of the noun and on whether the next word begins with a vowel, and a system may want to class them together (p. 31).
- **Dates and times.** Recognizing *March 20, 1991*, *3/20/91* and *1991-03-20* as one date, and indexing it in a standard form, requires parsing rather than character substitution. It also requires a locale convention: Manning, Raghavan and Schütze (p. 30) point out that *3/12/91* is March 12, 1991 in the United States and 3 December 1991 in Europe. Items with a clear semantic type, such as the date of an email, are often indexed separately as document metadata (§2.2.1, p. 24).
- **Synonyms.** *Car* and *automobile* are different words with one meaning. Manning, Raghavan and Schütze (p. 28) handle them with hand-built lists and the relations between unnormalized tokens described above, not with equivalence classes, and treat them further with [[query-expansion|query expansion]].

## Choosing how far to normalize: the Reuters sequence

Every rule on this page increases recall and risks precision, and how much each rule merges depends on the collection. The figure applies the rules one after another to the Reuters tokens.

**Example (two rules that change nothing here).** NFKC and diacritic removal leave the size of the Reuters vocabulary unchanged. The collection contains a single non-ASCII character, a stray *ü* inside the token `growth.üside`. NFKC does not alter it, and removing its diaeresis changes that one type into `growth.uside`, which merges with no other. UAX #15 (§1.3) notes that text containing only ASCII characters is left unaffected by all the normalization forms, and with one exception Reuters is such text, so the count of types stays the same through both steps:

{{figure: vocabulary-stages.svg | Distinct terms in Reuters-21578 as normalization rules are added one after another, with the percentage change at each step. Notice the two flat steps: NFKC and diacritic removal leave the count unchanged, because the collection is ASCII apart from a single *ü*. Case folding removes 17.7 percent of the vocabulary and deleting periods and apostrophes a further 6.1 percent. Porter stemming, shown hatched for comparison, removes another 18.5 percent, about as much as case folding.}}

The two flat steps are a property of this collection, not of the rules. On text extracted from PDFs, or on any collection in a language other than English, the same two steps merge many types.

Deleting periods and apostrophes after case folding is the riskiest step in the sequence. It does merge true variants, but it also makes two harmful merges:

- It turns *U.S* into `us`, the same term as the pronoun *us* (147 occurrences) and the capitalized *US* (56). The tokenizer keeps the inner period of *U.S.* and drops the final one, so the form *U.S* occurs 5,675 times.
- It turns *it's* into `its`.

The measurements suggest three working rules, which are this page's reading of the cases above:

1. **Apply equivalence-class rules identically to documents and queries.** An equivalence class exists only if both sides are mapped to the same term.
2. **Keep irreversible choices conservative.** A distinction removed from the index cannot be restored at query time, while query expansion can be revised at any time. Merges that should rarely be made belong at query time, such as case for acronyms, and diacritics in languages where they are lexical.
3. **Measure.** Query logs show how people type, and an evaluation collection shows whether a rule helps. The methods of [[retrieval-evaluation|evaluation]] apply to normalization rules as much as to ranking functions.

Measuring may find less than the first two rules lead one to expect. Manning, Raghavan and Schütze (2008, §2.2.3, p. 29) observe that one can worry about many details of equivalence classing, "but it often turns out that providing processing is done consistently to the query and to documents, the fine details may not have much aggregate effect on performance". A rule that changes a few frequent words, such as *U.S* and *us*, can matter a great deal to the queries that contain them and little to an average over many queries.

## Terms used on this page

- **Token normalization**: canonicalizing tokens so that matches occur despite superficial differences in their character sequences.
- **Equivalence class**: the set of tokens that a normalization rule maps to the same term, applied alike to documents and queries.
- **Query expansion (asymmetric)**: keeping distinctions in the index and listing, for each query term, the index terms it should match; the lists need not be symmetric.
- **Case folding**: mapping letters of different case to one form; in Unicode, the mapping designed for caseless matching, which differs from lowercasing.
- **Truecasing**: restoring the correct case of each word from its context with a statistical model.
- **Diacritic**: a mark added to a letter, such as an accent or an umlaut.
- **Code point**: the number Unicode assigns to a character, written U+ followed by hexadecimal digits.
- **Canonical equivalence**: two encodings of the same abstract character that should look and behave the same, such as *é* precomposed and *e* plus a combining accent.
- **Compatibility equivalence**: a weaker equivalence between characters that may differ in appearance, such as the ligature *ﬁ* and *fi*.
- **NFC, NFD, NFKC, NFKD**: the four Unicode normalization forms; C composes, D decomposes, and K applies compatibility mappings as well.

## Worked problems

The first problem is Exercise 2.2 of Manning, Raghavan and Schütze (2008, §2.2, p. 35). The other three are posed on this page's own examples. Every result is computed by `tools/experiments/textproc/normalization.py`, which uses the tokenizers of [[tokenization|Tokenization]].

**Problem 1 (normalized forms for five words).** Suggest a normalized form for each of *'Cos*, *Shi'ite*, *cont'd*, *Hawai'i* and *O'Rourke*, with the word itself allowed as an answer.

*Solution.* The exercise asks for a judgment, so the answer is a recommendation with its reasons. The rule sequence of this page (case folding, then deleting periods and apostrophes) gives one consistent answer: `cos`, `shiite`, `contd`, `hawaii` and `orourke`. The table sets it beside what three tokenizers do with the same strings.

| Word | Fold and delete the apostrophe | This site's search | UAX #29 | NLTK |
|---|---|---|---|---|
| 'Cos | `cos` | `cos` | `Cos` | `'Cos` |
| Shi'ite | `shiite` | `shi` `ite` | `Shi'ite` | `Shi'ite` |
| cont'd | `contd` | `cont` `d` | `cont'd` | `cont` `'d` |
| Hawai'i | `hawaii` | `hawai` `i` | `Hawai'i` | `Hawai` `'` `i` |
| O'Rourke | `orourke` | `o` `rourke` | `O'Rourke` | `O'Rourke` |

The NLTK column is from version 3.9.1. The tokenizer's treatment of apostrophes is not stable across versions: version 3.10.4 gives `'` `Cos` for the first word and leaves *Hawai'i* whole. That instability is itself an argument for normalizing these forms by an explicit rule.

The reasons, word by word:

- **Shi'ite** and **Hawai'i** are each also written without the apostrophe, as *Shiite* and *Hawaii*. Deleting the apostrophe maps both spellings of each to one term, `shiite` and `hawaii`, which is what a searcher typing either spelling needs. Splitting at the apostrophe does not: `shi` `ite` and `hawai` `i` match neither *Shiite* nor *Hawaii*.
- **O'Rourke** is normally written with its apostrophe, but a searcher may type the name without it. The form `orourke` matches the queries `O'Rourke` and `ORourke`. The split form `o` `rourke` matches `O'Rourke` and `O Rourke`, and it lets the name match a bare *Rourke*. Either is defensible if documents and queries are treated alike. `orourke` is the more precise.
- **cont'd** abbreviates *continued*. Deleting the apostrophe gives `contd`, which matches the other common abbreviation *contd.* and does not match *continued*. Mapping it to `continued` needs a table of abbreviations, which is asymmetric expansion and not a normalization rule.
- **'Cos** is an informal *because*. Folding gives `cos`, and so do two of the three tokenizers after lowercasing. That term collides with the abbreviation of *cosine* and with the island of Cos. Keeping the leading apostrophe, as this version of NLTK does, avoids the collision and then misses the spelling *cos*, which is the same word. The suggested form is `cos`, with the collision accepted as the price.

No single rule is clearly right for all five. *Shi'ite* and *Hawai'i* argue for deleting apostrophes, and the same rule turns *it's* into `its`, one of the two harmful merges found on Reuters.

**Problem 2 (repairing the expansion table).** In the five-document collection, the expansion table missed document 4, *WINDOWS update failed*. Extend the table so that a search for the operating system finds it. Give the documents each of the three queries then retrieves and the number of postings lists each query reads.

*Solution.* The index keeps case, so `WINDOWS` is an index term of its own, with the postings list 4. An all-capital form can stand for the operating system or for the plural in a headline, so it is added to the rows of both `Windows` and `windows`, and not to the row of `window`:

| Query term | Matches index terms | Documents | Lists read |
|---|---|---|---|
| `window` | `window`, `windows` | 2, 3, 5 | 2 |
| `windows` | `Windows`, `windows`, `window`, `WINDOWS` | 1, 2, 3, 4, 5 | 4 |
| `Windows` | `Windows`, `WINDOWS` | 1, 4 | 2 |

The query `Windows` now retrieves both operating-system stories and still excludes the three documents about panes and seats. The query `windows` retrieves the whole collection. The repair costs one more postings list on two of the three queries, and it had to be made by hand: the table was complete only for the forms someone thought of.

**Problem 3 (one word stored four ways).** A collection stores the word *fiancé* in four ways: *ﬁancé* with the ligature U+FB01 and a precomposed *é*; the same with *e* followed by the combining accent U+0301; *FIANCÉ* in capitals; and the unaccented *fiance*. Give the length of each in code points under the four normalization forms. Find how many distinct strings remain after lowercasing, after case folding, after NFKC followed by case folding, and after this page's full sequence.

*Solution.* The ligature is one code point, and only the compatibility forms split it into *f* and *i*. The accented letter is one code point when composed and two when decomposed.

| Stored form | As stored | NFC | NFD | NFKC | NFKD |
|---|---|---|---|---|---|
| ﬁancé, precomposed é | 5 | 5 | 6 | 6 | 7 |
| ﬁancé, combining accent | 6 | 5 | 6 | 6 | 7 |
| FIANCÉ | 6 | 6 | 7 | 6 | 7 |
| fiance | 6 | 6 | 6 | 6 | 6 |

- Lowercasing leaves four distinct strings. It changes only the capitals, and *fiancé* from the third form still differs from the two ligature forms and from *fiance*.
- Case folding leaves three. It expands the ligature, so the first and third forms both become the six code points of *fiancé* with a precomposed *é*. The second form keeps its combining accent and is a different string of seven code points: the case the Unicode Standard's definition of a canonical caseless match exists to catch.
- NFKC followed by case folding leaves two: the three accented forms are now one string, and *fiance* is the other.
- The full sequence (NFKD, remove the combining marks, case-fold) leaves one, `fiance`.

Each step merges what the one before could not, and the last merge is the one with a cost: in French *fiancé* and the verb form *fiance* are different words.

**Problem 4 (nine types through two rules).** Apply case folding, and then the deletion of periods and apostrophes, to the nine types *U.S.A.*, *USA*, *usa*, *U.S*, *us*, *US*, *it's*, *its* and *Its*. Give the classes after each rule and say which merges are harmful.

*Solution.* Case folding leaves six classes: `u.s.a.`, `usa` (from *USA* and *usa*), `u.s`, `us` (from *us* and *US*), `it's`, and `its` (from *its* and *Its*). The merge of *US* with *us* is harmful, since one is the country and the other the pronoun. The other two merges join forms of one word.

Deleting periods and apostrophes leaves three classes: `usa` (now also from *U.S.A.*), `us` (now also from *U.S*), and `its` (now also from *it's*). The merge of *U.S.A.* with *USA* is the one the rule is meant for. The merge of *U.S* with the pronoun is harmful, and it is the larger of the two country merges on Reuters, where *U.S* occurs 5,675 times. The merge of *it's* with *its* joins a contraction to a possessive.

Nine types have become three terms. One of the three, `usa`, holds only forms of one word.

## What counts as the same word is decided before the query

Normalization decides, for every searcher in advance, which differences between strings will be ignored. An equivalence class writes that decision into the index, where no later stage can reverse it: once *May*, *MAY* and *may* are the term `may`, the ranking function cannot tell the month from the verb, and once *²* is *2*, no query can ask for the superscript. Asymmetric expansion keeps the distinction and decides per query, at the price of a table that must list every form and of more postings read on every query. Manning and colleagues argue that for accents the question is how people write queries, not linguistics, and the cases on this page suggest the same holds for every merge: users who type `ferrari`, omit accents or spell *Schütze* as *Schuetze* make the case for merging, and the *C.A.T.* query that found cats, the *Fed* that is not *fed*, and the *U.S* that became *us* make the case for restraint. Unicode adds a layer below the words, where one visible character can be several strings and lowercasing is not the same as folding, and its normalization forms make those strings equal, the compatibility forms at a cost the standard itself warns about. On Reuters, case folding removed 17.7 percent of the types, almost all of them harmless variants of position, and the harm sat in a handful of frequent words.

Every rule here compares whole words. *Connected*, *connecting* and *connection* remain three terms, though a searcher would usually accept any of them. [[stemming-and-lemmatization|Stemming and Lemmatization]] separates the removal of word endings by rule from mapping a word to its dictionary form, and measures both on the Reuters vocabulary. [[porter-stemmer|The Porter Stemmer]] works through the rules of the most widely used English stemmer. [[spelling-correction|Spelling Correction and Phonetic Matching]] handles the variants that no rule anticipates, at query time, and [[query-expansion|Query Expansion]] carries the asymmetric approach from word forms to related words. [[how-this-search-works|How This Search Works]] follows this site's own folding into its index.

## References

- Apache Software Foundation. *Apache Lucene* 10.0.0 documentation: class `org.apache.lucene.analysis.icu.ICUNormalizer2Filter`. https://lucene.apache.org/core/ Accessed 20 December 2026.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §4.1 (p. 73) and §4.3.2 (pp. 87–89). Addison-Wesley. Authors' PDF edition; page numbers follow it.
- Lita, L. V., Ittycheriah, A., Roukos, S., and Kambhatla, N. (2003). tRuEcasIng. In *Proceedings of ACL 2003*, 152–159.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §2.2.1 (p. 24), §2.2.3 (pp. 28–32), Exercise 2.2 (p. 35) and §5.1 (Table 5.1, p. 87). Cambridge University Press. Online edition (2009); page and exercise numbers follow it.
- The Unicode Consortium. Unicode Standard Annex #15: Unicode Normalization Forms, revision 58 (Unicode 18.0.0). https://www.unicode.org/reports/tr15/ Accessed 20 December 2026.
- The Unicode Consortium. *The Unicode Standard*, Version 18.0, §3.13.5 (Default Caseless Matching) and §5.18 (Case Mappings). https://www.unicode.org/versions/Unicode18.0.0/ Accessed 20 December 2026.
