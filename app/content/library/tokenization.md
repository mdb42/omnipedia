---
title: Tokenization
summary: Splitting a document's characters into the tokens an index stores. Words, tokens, types and terms; what early tokenizers discarded and the general strategy that replaced them; apostrophes, hyphens, names, numbers and technical strings in English; four tokenizers (whitespace, this site's, Unicode UAX #29, NLTK) on hard cases and on the 10,788 Reuters-21578 stories; word segmentation for Chinese by maximum matching and by character bigrams; decompounding; subword tokenization by byte-pair encoding, WordPiece and the unigram model; why documents and queries must be cut alike, and why a split is easier to repair than a join. Four worked problems.
tags: information retrieval, text processing, tokenization
parent: text-processing-and-indexing
---

Tokenization cuts text into the tokens an index stores; the cut decides which queries match which documents, so documents and queries must be cut alike (Manning, Raghavan and Schütze, 2008, §2.2.1). On the 10,788 Reuters-21578 stories, four tokenizers give between 37,871 types (this site's) and 84,873 (whitespace), because of punctuation, numbers and clitics. A query word split into several tokens can be matched as a phrase; a query that splits what the documents' tokenizer joined is harder to serve. Chinese, Japanese and Thai need word segmentation, where maximum matching fails on ambiguous strings and character bigrams avoid segmenting. Compounding languages need decompounding. Neural models build unseen words from subword pieces (byte-pair encoding). Limits of the site's measurements: one English newswire collection, pinned tool versions, and vocabulary counts, not retrieval effectiveness.

Tokenizing English looks easy until a sentence fights back. For the four Arctic sentences of [[search-engine-architecture|The Architecture of a Search Engine]], it meant lowercasing the text, splitting it into words and discarding punctuation, and that worked because the sentences held nothing but plain words. This sentence holds a name with an apostrophe, a hyphenated phrase, a programming language, a contraction, a date and a web address, and three ways of cutting it give three different lists of pieces:

> O'Neill's state-of-the-art C++ library wasn't released until 3/20/91 (see www.example.com).

| Method | Output |
|---|---|
| Split on whitespace | `O'Neill's` `state-of-the-art` `C++` `library` `wasn't` `released` `until` `3/20/91` `(see` `www.example.com).` |
| Lowercase, keep runs of letters and digits | `o` `neill` `s` `state` `of` `the` `art` `c` `library` `wasn` `t` `released` `until` `3` `20` `91` `see` `www` `example` `com` |
| NLTK's default word tokenizer, `word_tokenize` | `O'Neill` `'s` `state-of-the-art` `C++` `library` `was` `n't` `released` `until` `3/20/91` `(` `see` `www.example.com` `)` `.` |

None of the three is simply right: each makes a different set of queries possible. **Tokenization** is the task of chopping a character sequence, within a chosen document unit, into pieces called tokens, perhaps throwing away some characters, such as punctuation, as it goes (Manning, Raghavan and Schütze, 2008, §2.2.1). It matters because the tokens are what the index can match. Manning, Raghavan and Schütze give five candidate tokenizations of *O'Neill* (`neill`, `oneill`, `o'neill`, `o'` `neill`, `o` `neill`) and point out that a Boolean query `neill AND capital` matches a sentence about O'Neill under three of them and not under the other two. The choice of tokens is a choice of matches, made before any query is seen.

This page assumes [[document-delineation|From Bytes to Documents]], which turns files into decoded text and chooses the document unit, and the vocabulary of [[what-is-information-retrieval|What Information Retrieval Is]]. It is the home of the distinction between tokens, types and terms, of the hard cases of English tokenization, of word segmentation and maximum matching, and of subword tokenization as an indexing question. It follows Manning, Raghavan and Schütze (2008, §2.2.1, pp. 22–26, and §2.5) and Croft, Metzler and Strohman (2010, §4.3.2, pp. 87–90), with Sennrich, Haddow and Birch (2016, §3.2) for byte-pair encoding.

## Words, tokens, types and terms

To compare tokenizers, we need to say exactly what they count, and the everyday word *word* covers several different things. Manning, Raghavan and Schütze (2008, §2.2.1, pp. 22–23) separate three of them:

- A **token** is an instance of a sequence of characters in a particular document, grouped together as a useful unit for processing.
- A **type** is the class of all tokens containing the same character sequence.
- A **term** is a type, perhaps normalized, that is included in the [[inverted-index|index's]] dictionary.

A **word**, in ordinary usage, can mean any of these, which is why the precise names are needed.

**Example (counting the three).** The phrase *to sleep perchance to dream* has five tokens and four types, since *to* appears twice. If *to* is a stop word, left out of the dictionary, there are three terms: *sleep*, *perchance* and *dream* (Manning, Raghavan and Schütze, 2008, p. 23).

Each stage of an indexing pipeline counts one of the three. Document length is measured in tokens, and even that count depends on the tokenizer: the sentence about O'Neill's library is 10 tokens split on whitespace, 20 as runs of letters and digits, and 15 under NLTK. Vocabulary size is measured in types. The dictionary holds terms: the types left after [[token-normalization|normalization]] and [[stemming-and-lemmatization|stemming]] have merged some of them and [[stop-words|stop-word removal]] has discarded others.

## What early tokenizers discarded, and a more general strategy

The simplest tokenizers decided what a word was by its shape. Croft, Metzler and Strohman (2010, §4.3.2, p. 87) describe the rule of many early systems: a word was any sequence of alphanumeric characters of length 3 or more, ended by a space or other special character, with all uppercase letters converted to lowercase. Under that rule the sentence

> Bigcorp's 2007 bi-annual report showed profits rose 10%.

becomes `bigcorp 2007 annual report showed profits rose`. The possessive, the prefix *bi* and the figure *10* are gone. The authors judge that the rule was adequate for experiments with small test collections but "does not seem appropriate for most search applications", because too much information is discarded.

What was discarded mattered to real searchers. Croft, Metzler and Strohman (2010, p. 88) list cases taken from a small sample of web queries: short words that matter in some queries, usually in combination with other words (*xp*, *ma*, *pm*, *world war II*), words written both with and without hyphens (*e-bay*, *wal-mart*, *t-shirts*), apostrophes in names and possessives (*rosie o'donnell*, *master's degree*), and numbers, decimals included (*nokia 3250*, *quicktime 6.5 pro*, and a query that was nothing but a patent number). Most of these are strings that a length-3 alphanumeric rule drops or breaks: *xp*, *pm* and the *II* of *world war II* fall under the length limit, *e-bay* loses its *e*, and *quicktime 6.5 pro* loses its version number. The numbers pass through the rule, but they are on the list because searchers ask for them.

The alternative they propose does not make the tokenizer cleverer. It makes it more literal, and leaves the hard judgments to later stages. If complicated issues are left to other processes, they argue, the most general strategy is one in which hyphens, apostrophes and periods are word terminators like spaces, everything is lowercased, and every token is indexed, including single characters such as *s* and *o* (p. 89). A query `"o'connor"` then becomes the phrase `o connor`, and `"rx-7"` becomes `rx 7`. Relating *rx7* to *rx-7*, or recognizing that a string is a name or a date, is left to stemming, information extraction and query transformation. Where there is not enough data for query transformation to make those connections reliably, rules go back into the tokenizer. For TREC collections, the authors state that a rule removing apostrophes (*O'Connor* to `oconnor`, *Bob's* to `bobs`) is very effective, and one removing the periods of abbreviations made of single letters (*I.B.M.* to `ibm`, while *Ph.D.* stays `ph d`) effective; they report no numbers for either (pp. 89–90).

The strategy loses little that a query needs, because of what an index with positions can recover. If `o'connor` is stored as `o` followed by `connor`, a query processed the same way finds it as a phrase over adjacent positions ([[phrase-queries|Phrase and Proximity Queries]]). Manning, Raghavan and Schütze (2008, §2.2.1, note 3) make the point from the query's side: a query word that the tokenizer splits into several terms can be handled by joining them with AND or as a phrase, but it is harder for a system to handle the opposite case, where the user typed as two words something the documents' tokenizer kept as one.

## Hard cases in English

English separates most words with spaces, so its difficulties lie in the exceptions, and the exceptions are common.

The three ways of cutting the sentence about O'Neill's library each fail somewhere. Splitting on whitespace leaves punctuation attached, so `(see` and `see` are different tokens, and a query for *see* misses the sentence. Keeping runs of letters and digits removes the punctuation but reduces `C++` to `c`, the same token as the letter; it splits the date into three numbers and turns *wasn't* into `wasn` and `t`. NLTK's tokenizer follows the conventions of the Penn Treebank: it keeps the hyphenated phrase, the programming language, the date and the address intact, and it splits the possessive and the contraction into tokens of their own. Whatever a tokenizer does to documents it must do to queries too, or the two will not meet. The cases below take the difficulties one kind at a time.

**Apostrophes.** Manning, Raghavan and Schütze (2008, §2.2.1, p. 23) build their discussion on the sentence *Mr. O'Neill thinks that the boys' stories about Chile's capital aren't amusing*, whose four apostrophes mark a name, two possessives and a contraction. Splitting on every character that is not a letter or digit gives `o` `neill`, which looks acceptable, and `aren` `t`, which looks wrong. Whichever rule is chosen, a searcher may type any of the forms, so the rule must be applied to queries exactly as to documents; with no processing of the query, `o'neill AND capital` would match under only one of the five tokenizations of *O'Neill*.

**Hyphens.** In English the hyphen does several jobs: splitting vowels (*co-education*), joining names (*Hewlett-Packard*) and grouping words for the reader (*the hold-him-back-and-drag-him-away maneuver*). The first is arguably one token, the last several words, and the middle case is unclear, so hyphens are handled by a classifier or, more often, by heuristics such as allowing short hyphenated prefixes but not longer hyphenated forms (Manning, Raghavan and Schütze, 2008, §2.2.1, p. 24). Splitting at hyphens and keeping positions lets a phrase query `lower case` match *lower-case*. It cannot make either match *lowercase*, which is one token; for that the system must know that the word is sometimes written as two (p. 25). Some Boolean systems, among them Westlaw and Lexis-Nexis, widen a hyphenated query to all three forms, so that *over-eager* searches for *over-eager*, *"over eager"* and *overeager*; this depends on users typing the hyphen, since the other two forms are not widened (p. 25).

This site's own query parser takes the splitting route. Its tokenizer splits `k-means` into `k` and `means`; in a query with no quotation marks or operators, the parts are scored as separate optional words, and inside quotation marks they form a phrase (`app/query.py`, `parse_atom` and `_parse_free`). [[how-this-search-works|How This Search Works]] measures what the difference does to the number of pages that match.

**Names and phrases containing spaces.** Whitespace can also split what should be one unit: names such as *San Francisco* and *Los Angeles*, borrowed phrases such as *au fait*, compounds written both joined and apart (*white space*, *whitespace*), phone numbers and dates such as *Mar 11, 1983* (Manning, Raghavan and Schütze, 2008, pp. 24–25). The cost is in retrieval: a search for *York University* that mainly returns documents about *New York University*. Positions help with part of this. With a [[phrase-queries|positional index]], a phrase query keeps *New York University* together, so it no longer matches a document that merely mentions *New York* and *a university*. But a phrase query for *York University* still matches *New York University*, because the two words are adjacent there too; telling those apart needs the longer name recognized as a unit. Manning, Raghavan and Schütze (2008, p. 25) note that these cases interact with the handling of phrase queries. Hyphens and spaces can even interact, as in an air-fare advertisement for *San Francisco-Los Angeles*.

**Numbers, dates and codes.** These combine digits and punctuation in ways no general rule handles well: dates (*3/20/91*, *Mar 20, 1991*, *1991-03-20*), version numbers (*3.2.1*), aircraft names (*B-52*), IP addresses (*100.2.86.144*) and package tracking numbers. One option is to leave numbers, monetary amounts and URLs out of the index, since they greatly expand the vocabulary. Manning, Raghavan and Schütze (2008, p. 24) judge that this comes "at a large cost in restricting what people can search for": someone searching a bug database may want the line number where an error occurs. Items with a clear semantic type, such as the date of an email, are often indexed separately as document metadata (their §6.1).

**Technical tokens.** Programming languages (*C++*, *C#*, *.NET*), aircraft names such as *B-52*, a television title such as *M\*A\*S\*H*, email addresses, URLs, hashtags and chemical formulas all contain characters that a general tokenizer treats as delimiters. Manning, Raghavan and Schütze (2008, p. 24) name programming languages (*C++*, *C#*), aircraft names (*B-52*) and a television title (*M\*A\*S\*H*) as tokens to recognize as terms, and email addresses, URLs, IP addresses and package tracking numbers as strings a tokenizer should probably keep whole. Hashtags and chemical formulas raise the same problem. A system serving technical users needs explicit rules or exception lists for them. Here splitting is not a repair waiting to happen: the plus signs of *C++* are discarded, not split off, and no phrase query can bring them back.

## Rule-based tokenizers and Unicode word boundaries

Most tokenizers for space-separated languages are rule-based. They recognize token patterns with regular expressions or finite-state automata and add exception lists for known abbreviations and special forms. Rules are deterministic, so the same rules give the same tokens at indexing time and at query time, which is the property that matching needs.

The Unicode Standard defines default rules for word boundaries in Unicode Standard Annex #29 (UAX #29), one set of rules for many scripts at once. The annex does not attempt the dictionary-based word segmentation that Chinese, Japanese and Thai need, described in the section on languages written without spaces. The standard tokenizer of the Lucene search library implements its rules (Apache Software Foundation, Lucene 10 documentation for `StandardTokenizer`).

### Four tokenizers on the hard cases

The hard cases are easiest to compare side by side. The table below runs them through three rule-based tokenizers:

- **this site's own search tokenizer** (`tokens` in `app/search.py`), which lowercases, removes accents, drops a possessive *'s*, names Greek letters, keeps a decimal or version number such as *3.14* or *3.2.1* as one token, and otherwise keeps runs of the letters *a* to *z* and digits;
- **the Unicode default word boundaries of UAX #29**, computed with the `regex` module for Python, whose word-boundary mode follows that annex;
- **NLTK's `word_tokenize`**, in version 3.9.1 of the toolkit. Its rules change between versions: version 3.10.4 gives the same rows in the table below but slightly different counts on Reuters (1,549,352 tokens and 62,828 types).

Splitting on whitespace is left out of the table, because it returns every one of these strings unchanged.

| Input | This site's search | UAX #29 | NLTK |
|---|---|---|---|
| `state-of-the-art` | `state` `of` `the` `art` | `state` `of` `the` `art` | `state-of-the-art` |
| `O'Neill's` | `o` `neill` | `O'Neill's` | `O'Neill` `'s` |
| `wasn't` | `wasn` `t` | `wasn't` | `was` `n't` |
| `3.14` | `3.14` | `3.14` | `3.14` |
| `1,000.50` | `1` `000.50` | `1,000.50` | `1,000.50` |
| `3/20/91` | `3` `20` `91` | `3` `20` `91` | `3/20/91` |
| `U.S.A.` | `u` `s` `a` | `U.S.A` | `U.S.A` `.` |
| `C++` | `c` | `C` | `C++` |
| `www.example.com` | `www` `example` `com` | `www.example.com` | `www.example.com` |
| `jo@example.com` | `jo` `example` `com` | `jo` `example.com` | `jo` `@` `example.com` |
| `#IR2026` | `ir2026` | `IR2026` | `#` `IR2026` |
| `naïve` | `naive` | `naïve` | `naïve` |
| `ﬁnd` (ligature) | `find` | `ﬁnd` | `ﬁnd` |
| `研究生命起源` | (nothing) | `研` `究` `生` `命` `起` `源` | `研究生命起源` |

Each tokenizer carries a different idea of what a token is.

- **UAX #29** never breaks between letters joined by an apostrophe or a period, or between digits joined by a period or a comma. It therefore keeps contractions, decimals, abbreviations and host names whole, and splits at every hyphen and slash. It treats each Chinese character as a separate word, since it does no dictionary segmentation.
- **NLTK** applies English-specific conventions. It splits off the possessive *'s* and the *n't* of contractions, which keeps *was* matchable, and it leaves hyphenated words and dates whole.
- **This site's tokenizer** is the bluntest of the three, and the site's pages are in English. It is close to the general strategy of Croft, Metzler and Strohman, with two rules added (the comparison is this page's): it drops a possessive *'s* where their rule would index a lone `s`, and it keeps decimal and version numbers whole, so that a title such as *Opus 5.5* is not confused with *Opus 5*. A comma is still a boundary, so *1,000.50* becomes `1` and `000.50`. Its accent and ligature folding comes from the Unicode [[token-normalization|normalization]] it applies first. It cannot index Chinese at all: a query word in a script the index does not hold keeps its folded form and matches nothing (`_stems` in `app/search.py`).

Of the three, only NLTK keeps `C++`. UAX #29 reduces it to `C` and this site's tokenizer to `c`, so under either of them a search for the language also matches the letter. The decimal rule is the reverse decision: keeping *5.5* whole means that a query for *5* does not match it, a loss accepted because the two titles must stay apart. The script `tools/experiments/textproc/tokenizers.py` runs all three tokenizers on every string of the table, calling the site's own tokenizing function for the first column.

### The same choice on 10,788 Reuters stories

A hard case is rare in any one sentence, but a collection has many sentences. On the 10,788 stories of Reuters-21578, the four tokenizers produce between 37,871 and 84,873 types; the counts are from `tools/experiments/textproc/tokenizers.py`. The column "lowercased types" lowercases each type afterwards, to separate the effect of splitting from the effect of [[token-normalization|case folding]].

**Example (most types, most tokens).** Whitespace splitting produces the most types, because punctuation stays attached to words and multiplies their forms. NLTK produces the most tokens, because it makes separate tokens of punctuation marks and of clitics such as *'s* and *n't*.

| Tokenizer | Tokens | Types | Lowercased types |
|---|---|---|---|
| Split on whitespace | 1,378,305 | 84,873 | 73,249 |
| UAX #29 | 1,403,026 | 60,203 | 49,530 |
| NLTK `word_tokenize` | 1,549,426 | 62,856 | 52,230 |
| This site's search | 1,436,924 | 37,871 | 37,871 |

Under whitespace splitting, *said* appears as `said` 16,662 times, but also as `said.` 7,885 times and `said,` 614 times: three types for one word, and a query for *said* that matches only the first. Stripping punctuation from the two ends of each whitespace token collapses 19,026 types.

The site's tokenizer has the fewest types, mainly because it breaks numbers at their commas and slashes, and identifiers at every other punctuation mark: *1,000.50* becomes `1` and `000.50`. Reuters is full of such figures, each of which would otherwise be a type of its own. Under UAX #29, 18,373 types (30.5 percent) contain a digit, against 8,697 (23.0 percent) under the site's tokenizer, and that difference of 9,676 is most of the gap of 11,659 between the two lowercased vocabularies. Of the site's 8,697, 7,131 are decimals such as *000.50*, which its number rule keeps whole. A financial newswire may well want its figures searchable whole, so the smaller vocabulary is not simply better; the counts measure the size of the dictionary, not the quality of retrieval.

## Languages written without spaces

Every tokenizer above leans on spaces, and Chinese and Japanese are written without spaces between words; Thai has none between words within a sentence. For these languages, tokenization means **word segmentation**, and segmentation is ambiguous. Manning, Raghavan and Schütze (2008, §2.2.1, Figure 2.4) give the two characters 和尚: as one word they mean *monk*, as two words, 和 and 尚, *and* and *still*. Only context decides.

There are two main strategies (Manning, Raghavan and Schütze, 2008, pp. 25–26):

- **Segment into words** before indexing, using a large vocabulary and taking the longest match, with heuristics for unknown words, or using machine-learned sequence models such as hidden Markov models or conditional random fields trained on hand-segmented text. Because a string can have several segmentations, every such method makes mistakes sometimes, and none guarantees a consistent, unique tokenization.
- **Index short character sequences** instead of words, usually overlapping pairs of characters, whether or not a pair crosses a word boundary. Manning, Raghavan and Schütze give three reasons this appeals for Chinese: a single character is more like a syllable than a letter and usually carries some meaning; most words are short, the commonest length being two characters; and the writing system has no standard for word breaking, so it is not always clear where boundaries belong.

In practice the two have settled by language. Character bigram indexes are "perhaps the most standard approach to indexing Chinese", although some systems segment, and segmentation is most usual for Japanese (Manning, Raghavan and Schütze, 2008, §2.5, pp. 45–46).

### Maximum matching worked through

The longest-match method is called **maximum matching**, and a small example shows both how it works and how it fails. The string 研究生命起源 means 'research the origin of life'. Suppose the dictionary contains 研究 (*research*), 研究生 (*graduate student*), 生命 (*life*), 命 (*fate*) and 起源 (*origin*), with no word longer than three characters. **Forward maximum matching** starts at the left and, at each position, tries the longest candidate first:

| Position | Candidates tried, longest first | Taken |
|---|---|---|
| 1 | 研究生, 研究, 研 | 研究生 |
| 4 | 命起源, 命起, 命 | 命 |
| 5 | 起源, 起 | 起源 |

The result, 研究生 / 命 / 起源, reads 'graduate student / fate / origin'. The greedy first choice took 研究生 because it is a longer dictionary word than 研究, and that choice stranded 命.

**Example (matching from the right).** **Backward maximum matching** runs the same procedure from the right end, taking the longest dictionary word that ends at each position. Here it produces the intended 研究 / 生命 / 起源:

| Ending at | Candidates tried, longest first | Taken |
|---|---|---|
| 6 | 命起源, 起源 | 起源 |
| 4 | 究生命, 生命 | 生命 |
| 2 | 研究 | 研究 |

Neither direction is right in general. One simple rule, adopted here as this page's own convention and used in its problems, runs both directions and, when they disagree, prefers the segmentation with fewer words, and then the one with fewer single characters. Statistical segmenters resolve such cases by scoring whole segmentations with word and context probabilities instead of committing greedily.

The bigram alternative indexes 研究, 究生, 生命, 命起 and 起源. Every two-character word is indexed exactly, and a longer word is matched as a sequence of overlapping pairs. A query for 生命 (*life*) or 研究 (*research*) matches exactly, with no segmentation decision to get wrong: the bigrams never commit to a join, so no join can be wrong. The pairs 究生 and 命起 are not words, and they are the price. A string of six characters gives five overlapping bigrams against three words, so the index holds more entries, and a query that happens to contain one of the spurious pairs matches this text without reason. (The worked example is computed by `tools/experiments/textproc/tokenizers.py`.)

On about 170 MB of TREC-5 Chinese news with 28 long queries, overlapping character bigrams matched short-word segmentation in precision and retrieved about 5% more relevant documents, with an index term space three times as large (Kwok, 1997). On the 170 MB TREC Chinese collection with 54 queries, Kwok (1999) reports that good retrieval does not depend on accurate segmentation, since approximate segmentation into short words will do, and that combining the ranked lists from short words mixed with single characters and from bigrams gave the best results, at a substantial cost.

Japanese adds a complication of its own. It mixes Chinese characters, two syllabaries (hiragana and katakana) and Western characters, and the same word may be written in more than one of them; a user may type a whole query in hiragana because it is easier to type, as Western users type in lowercase (Manning, Raghavan and Schütze, 2008, §2.2.3, p. 31). Matching across scripts is an equivalence decision, the subject of [[token-normalization|Token Normalization]].

## Compound words

Some languages do have spaces but pack several words between them. German writes compound nouns without spaces: *Computerlinguistik*, 'computational linguistics', or *Lebensversicherungsgesellschaftsangestellter*, 'life insurance company employee' (Manning, Raghavan and Schütze, 2008, §2.2.1, p. 25). A query for *Versicherung* (insurance) cannot match the second unless the compound is split into its parts. Here the writing system, not the tokenizer, has made the join, and only splitting can undo it.

**Decompounding** splits such words, usually by checking whether a word can be divided into words that appear in a vocabulary, allowing for linking elements such as the *s* in *Lebens-*; Manning, Raghavan and Schütze (2008, p. 25) judge that German retrieval systems "greatly benefit" from such a module. Braschler and Ripplinger (2004) measured how much on a German test collection built from the CLEF 2000 and 2001 campaigns, with 85 topics. Against a system without stemming, stemming raised mean average precision by up to 23% for short queries and up to 11% for long ones, and they found that decompounding contributed more than stemming: it added a further 16% to 34% for short and 9% to 28% for long queries over stemming alone (§10, pp. 313–314; that these figures are measured against stemming alone is this page's reading of their Table 2). The decompounding methods differed among themselves more than the stemmers did, so the degree of splitting has to be chosen with care.

Character sequences can stand in for linguistic splitting here too. Manning, Raghavan and Schütze (2008, §2.5, p. 46) report the results of Hollink et al. (2004) across eight European languages, as percent changes in mean average precision over a baseline system: compound splitting gained 25% for Swedish, 15% for German and only 4% for Dutch, while indexing within-word character 4-grams in place of any language-particular method gained 37% for Finnish, 27% for Swedish and 20% for German. Short overlapping pieces find the parts of a compound without knowing where its boundaries are, as character bigrams do for Chinese.

## Subword tokenization

An inverted index can add a new term whenever one appears. A neural model cannot: its vocabulary is fixed when it is trained. Sennrich, Haddow and Birch (2016, §1) note that the vocabulary of neural translation models was typically limited to 30,000 to 50,000 words, while translation is an open-vocabulary problem: a new name, a rare technical term or a misspelling has no entry. **Subword tokenization** solves this by keeping frequent words whole and splitting rare words into frequent pieces, so that every word can be written with units the model has.

The most widely used method, **byte-pair encoding** (BPE), began as data compression. Gage's (1994) algorithm repeatedly replaces the most frequent pair of bytes in a sequence with a single unused byte. Sennrich, Haddow and Birch (2016, §3.2) adapted it to word segmentation by merging characters or character sequences instead of bytes. Each word starts as a sequence of characters plus an end-of-word symbol, and at each step every occurrence of the most frequent adjacent pair is replaced by a new symbol. The final vocabulary is the initial characters plus one symbol per merge, so the number of merges is the method's only hyperparameter. For efficiency, pairs that cross word boundaries are not considered, which means that BPE as they define it runs on words that an ordinary tokenizer has already produced.

Their example (the code of their Algorithm 1) uses a training corpus containing *low* five times, *lower* twice, *newest* six times and *widest* three times, with `</w>` marking the end of a word:

| Step | Merge | Pair count | Words after the merge |
|---|---|---|---|
| 0 | | | `l o w </w>`, `l o w e r </w>`, `n e w e s t </w>`, `w i d e s t </w>` |
| 1 | `e` + `s` | 9 | `n e w es t </w>`, `w i d es t </w>` |
| 2 | `es` + `t` | 9 | `n e w est </w>`, `w i d est </w>` |
| 3 | `est` + `</w>` | 9 | `n e w est</w>`, `w i d est</w>` |
| 4 | `l` + `o` | 7 | `lo w </w>`, `lo w e r </w>` |
| 5 | `lo` + `w` | 7 | `low </w>`, `low e r </w>` |

Each merge is chosen by counting. The pair *es* appears in both *newest* and *widest*, 6 + 3 = 9 times. When pairs tie, as `e s`, `s t` and `t </w>` do at step 1, an implementation's tie-breaking rule decides.

**Example (an unseen word).** The word *lowest* never appeared in the training corpus, and after these five merges it is tokenized as `low` + `est</w>`. A new word is segmented by starting from its characters, `l o w e s t </w>`, and replaying the merges in the order they were learned: merges 1 to 3 build `est</w>` and merges 4 and 5 build `low`. Both units are in the vocabulary, so the unseen word is built from familiar pieces instead of being unrepresentable. Because every word can fall back to its characters, applying the learned merges to new text leaves no unknown symbols, except characters never seen in training and the rare symbol whose every training occurrence was merged into a larger one, such as `safeguar` inside `safeguard` (Sennrich, Haddow and Birch, 2016, §3.2, note 3). With one encoding learned jointly for two languages, a segment seen only in the other language's training text can also be unknown; they report such segments in 0.05% of test tokens (§4, note 10). A real tokenizer applies tens of thousands of merges learned from a large corpus. [[bpe-tokenized-shakespeare-gpt|BPE Tokenization for the Shakespeare GPT]] puts such a tokenizer in front of a small language model and shows the cost of the vocabulary's size: most of the model's parameters move into its embedding table and output layer.

Two related methods are common:

- **WordPiece**, used by BERT, chooses merges that most increase the likelihood of the training data, rather than by raw frequency (Schuster and Nakajima, 2012; Wu et al., 2016).
- The **unigram language model** method starts from a large set of candidate subwords and repeatedly removes those whose removal reduces the likelihood of the corpus the least (Kudo, 2018).

The SentencePiece toolkit implements both BPE and the unigram method and trains them directly on raw sentences (Kudo and Richardson, 2018). It treats spaces as ordinary characters, each space becoming the visible symbol ▁, so the same procedure needs no prior word tokenizer and works for languages with and without spaces.

For classical inverted indexes, subword units are rarely the indexing unit, because a query term split into common fragments matches far too many documents. They matter to retrieval in two other ways. Neural rankers and dense retrievers see text only through their subword vocabularies ([[sentence-and-passage-encoders|Sentence and Passage Encoders]] follows a text from its word pieces to one vector), so the way a domain's vocabulary is split affects how well the model represents it. And some [[learned-sparse-retrieval|learned sparse retrieval]] models, such as SPLADE (Formal, Piwowarski and Clinchant, 2021), build inverted indexes whose terms are the subword vocabulary of a neural model. The units of the index then come from the tokenizer of a language model, not from a linguistic rule.

## Documents and queries tokenized alike

Every choice on this page has a defensible alternative; tokenizing documents and queries differently has none. Manning, Raghavan and Schütze (2008, §2.2.1, p. 24) put it as a rule: always do the exact same tokenization of document and query words, generally by processing queries with the same tokenizer, which guarantees that a sequence of characters in a text will always match the same sequence typed in a query. Croft, Metzler and Strohman (2010, §4.3.2, p. 88) draw the same conclusion from their query examples: if different tokenizing processes are used, "many of the index terms used for documents will simply not match the corresponding terms from queries", and mistakes in tokenizing "become obvious very quickly through retrieval failures".

Suppose documents are tokenized with NLTK and queries are split on whitespace. The query token `(see` will not match the term `see`, and `wasn't` in a query will not match `was` and `n't` in the index. Query processing may add steps of its own, such as the [[token-normalization|asymmetric expansion]] of query terms, but it must start from the same token boundaries as indexing. [[designing-a-modular-search-engine|Designing a Modular Search Engine]] builds a single analysis component, shared by indexing and querying, for exactly this reason.

## Terms used on this page

- **Token**: an instance of a character sequence at a position in a document, grouped as a unit for processing.
- **Type**: the class of all tokens with the same character sequence.
- **Term**: a type, perhaps normalized, that is included in the index's dictionary.
- **Clitic**: a piece of a word that behaves like a separate word, such as the *'s* of a possessive or the *n't* of a contraction.
- **Word segmentation**: dividing text written without spaces into words.
- **Maximum matching**: segmentation that takes, at each position, the longest dictionary word, scanning forward from the left or backward from the right.
- **Character bigram**: a pair of adjacent characters, indexed in place of words.
- **Decompounding**: splitting a compound word into the words it is made of.
- **Subword tokenization**: splitting words into units from a fixed vocabulary, so that rare words are spelled with frequent pieces.
- **Byte-pair encoding (BPE)**: subword tokenization learned by repeatedly merging the most frequent adjacent pair of symbols.

## Worked problems

Manning, Raghavan and Schütze's (2008) Exercise 2.2, which asks for normalized forms, is solved in [[token-normalization|Token Normalization]]. The four problems below are posed on this page's own examples and use each of its methods once. Every result is computed by `tools/experiments/textproc/tokenizers.py`.

**Problem 1 (tokens, types, terms).** The line *to be or not to be that is the question* is lowercased and split at spaces. Count its tokens and types. Then count its terms if the words *to*, *be*, *or*, *not*, *that*, *is* and *the* are stop words.

*Solution.* The line has 10 tokens, one for each word occurrence. *To* and *be* occur twice each, so there are $10 - 2 = 8$ types: *to*, *be*, *or*, *not*, *that*, *is*, *the*, *question*. Seven of the eight types are stop words, which leaves one term, `question`. A document's length would be recorded as 10, its contribution to the vocabulary as 8, and its contribution to the dictionary as 1.

**Problem 2 (four tokenizers, one sentence).** Tokenize the sentence below with each of the four tokenizers of this page and count the tokens. Then give the tokens each produces for a query `AT&T`.

> Dr. O'Brien e-mailed 2,500.75 dlrs to AT&T's U.K. office on 12/31/86.

*Solution.*

| Tokenizer | Tokens | Output |
|---|---|---|
| Split on whitespace | 11 | `Dr.` `O'Brien` `e-mailed` `2,500.75` `dlrs` `to` `AT&T's` `U.K.` `office` `on` `12/31/86.` |
| This site's search | 18 | `dr` `o` `brien` `e` `mailed` `2` `500.75` `dlrs` `to` `at` `t` `u` `k` `office` `on` `12` `31` `86` |
| UAX #29 | 15 | `Dr` `O'Brien` `e` `mailed` `2,500.75` `dlrs` `to` `AT` `T's` `U.K` `office` `on` `12` `31` `86` |
| NLTK | 15 | `Dr.` `O'Brien` `e-mailed` `2,500.75` `dlrs` `to` `AT` `&` `T` `'s` `U.K.` `office` `on` `12/31/86` `.` |

Each row follows from the rules of the tokenizer that produced it.

- Whitespace splitting leaves the final period on the date, so the last token is `12/31/86.` and not the date.
- This site's tokenizer breaks at every character that is not a letter or a digit, except a period between digits. The name gives `o` and `brien`, the amount `2` and `500.75` (the comma breaks it, the decimal point does not), and the date three numbers. It drops the possessive *'s*, so *AT&T's* gives `at` and `t`.
- UAX #29 keeps letters joined by an apostrophe or a period, and digits joined by a comma or a period. So *O'Brien*, *2,500.75* and the inner period of *U.K.* survive, while the hyphen, the ampersand and the slashes are boundaries. The trailing period of *Dr.* and of *U.K.* is dropped.
- NLTK keeps the hyphenated word and the date whole, keeps the periods of the abbreviations *Dr.* and *U.K.*, and splits off the possessive and the sentence's final period as tokens of their own.

UAX #29 and NLTK both produce 15 tokens, but only seven of them are the same strings: `O'Brien`, `2,500.75`, `dlrs`, `to`, `AT`, `office` and `on`. Equal counts do not mean equal tokens.

The query `AT&T` becomes `at` `t` under this site's tokenizer, `AT` `T` under UAX #29, and `AT` `&` `T` under NLTK. Under this site's tokenizer the document's *AT&T's* gave exactly the query's two tokens. Under NLTK it gave `AT` `&` `T` `'s`, which begins with the query's three. Under UAX #29 it gave `AT` `T's`, and the document holds `T's` where the query has `T`. So, considering tokenization alone, the query matches the sentence as a phrase under this site's tokenizer and under NLTK, and under UAX #29 only if a later step removes the possessive. (On this site a later step intervenes as well: *at* is on its stop list, so of the query's two tokens only `t` is an index term; [[stop-words|Stop Words]] takes up what such removals cost.)

**Problem 3 (maximum matching in both directions).** The string `thetabledownthere` is to be segmented with the dictionary *the*, *theta*, *table*, *bled*, *down*, *own*, *there*, whose longest word has five letters. Run forward and backward maximum matching, and apply this page's rule for a disagreement.

*Solution.* Forward matching tries the longest candidate first at each position:

| Position | Candidates tried, longest first | Taken |
|---|---|---|
| 1 | theta | theta |
| 6 | bledo, bled | bled |
| 10 | ownth, ownt, own | own |
| 13 | there | there |

Backward matching takes the longest dictionary word that ends at each position:

| Ending at | Candidates tried, longest first | Taken |
|---|---|---|
| 17 | there | there |
| 12 | edown, down | down |
| 8 | table | table |
| 3 | the | the |

Forward matching gives *theta / bled / own / there* and backward matching gives the intended *the / table / down / there*. The greedy first choice of *theta* over *the* strands the rest, as 研究生 did in the Chinese example. The rule's two preferences do not settle this case: both segmentations have four words, and neither contains a single character. A segmenter that scores whole segmentations by how probable their words are would be needed to prefer the second.

**Problem 4 (byte-pair encoding continued).** Continue the byte-pair encoding example from five merges to ten. A tie goes to the pair met first when the four words are scanned in the order *low*, *lower*, *newest*, *widest*, each from left to right. Then tokenize *newest*, *widest* and *lower*, and the unseen words *lowest*, *newer* and *wider*.

*Solution.* After merge 5 the corpus is `low </w>` (5 times), `low e r </w>` (2), `n e w est</w>` (6) and `w i d est</w>` (3). The pair counts are 6 for each of `n e`, `e w` and `w est</w>`, 5 for `low </w>`, 3 for each of `w i`, `i d` and `d est</w>`, and 2 for each of `low e`, `e r` and `r </w>`.

| Step | Merge | Pair count | Words after the merge |
|---|---|---|---|
| 6 | `n` + `e` | 6 | `ne w est</w>` |
| 7 | `ne` + `w` | 6 | `new est</w>` |
| 8 | `new` + `est</w>` | 6 | `newest</w>` |
| 9 | `low` + `</w>` | 5 | `low</w>`, `low e r </w>` |
| 10 | `w` + `i` | 3 | `wi d est</w>` |

At step 6 the three pairs with count 6 tie, and `n e` is met first. Merging it leaves `ne w` and `w est</w>` tied at 6, and `ne w` comes first. At step 9 the largest remaining count is 5, for `low </w>`. That merge joins `low` to the end-of-word mark only where the mark follows it directly, so `low e r </w>` is unchanged. At step 10 the three pairs of *widest* tie at 3, and `w i` is met first.

A word is tokenized by replaying the ten merges, in order, on its characters:

| Word | Tokens after ten merges |
|---|---|
| newest | `newest</w>` |
| widest | `wi` `d` `est</w>` |
| lower | `low` `e` `r` `</w>` |
| lowest (unseen) | `low` `est</w>` |
| newer (unseen) | `new` `e` `r` `</w>` |
| wider (unseen) | `wi` `d` `e` `r` `</w>` |

The most frequent training word has become a single token. *Lowest* is still two tokens, the same as after five merges: merge 9 does not apply to it, because in *lowest* the symbol `low` is followed by `est</w>` and not by `</w>`. *Newer* reuses `new`, which was learned from *newest*, and spells out the ending *er* in single characters, because no merge has built it.

## A token boundary decides what can match

A tokenizer decides which strings the index can tell apart, and no way of deciding is neutral. On the same Reuters stories, four reasonable tokenizers produced between 37,871 and 84,873 types, and the differences came from punctuation, numbers and clitics. Two constraints run through every case on this page. The first is consistency: documents and queries must be cut the same way, or a string typed in a query never meets the same string in a document. The second is an asymmetry. A split can be bridged later, because positions let a phrase query reassemble `o connor` or `lower case`. A join is harder to undo: unless the index also stores the parts, a query for one part cannot find the joined token. A discarded character, like the plus signs of *C++*, is gone for every query. On this page's reading, the same asymmetry runs through the general strategy's splitting at punctuation and indexing of one-letter tokens, the rules worth adding (for strings whose meaning splitting would destroy: *C++*, *5.5* against *5*), the use of character bigrams where word boundaries are uncertain, and the fallback of subword tokenizers to characters. The sources give their own reasons for each: Croft, Metzler and Strohman that nearly everything in a document can matter to some query, Sennrich, Haddow and Birch an open vocabulary.

Once a collection is a stream of tokens, it can be counted, and the counts are regular. [[term-statistics|Term Statistics: Zipf's Law and Heaps' Law]] measures on Reuters-21578 how a few types account for a large share of all tokens while new types keep appearing however much text has been read, and how those laws predict the size of the index. [[stop-words|Stop Words]] uses the same counts to decide which frequent tokens to leave out of the dictionary and what that costs phrase queries. [[token-normalization|Token Normalization]] decides which of the remaining types should count as one term, and [[stemming-and-lemmatization|Stemming and Lemmatization]] carries those merges from spelling to morphology.

## References

- Apache Software Foundation. *Apache Lucene* 10 documentation: class `org.apache.lucene.analysis.standard.StandardTokenizer`. https://lucene.apache.org/core/
- Braschler, M., and Ripplinger, B. (2004). How effective is stemming and decompounding for German text retrieval? *Information Retrieval*, 7(3–4), 291–316.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §4.3 (pp. 86–90). Addison-Wesley. Authors' PDF edition.
- Formal, T., Piwowarski, B., and Clinchant, S. (2021). SPLADE: Sparse lexical and expansion model for first stage ranking. In *Proceedings of SIGIR 2021*, 2288–2292.
- Gage, P. (1994). A new algorithm for data compression. *The C Users Journal*, 12(2), 23–38. Cited from Sennrich, Haddow and Birch (2016).
- Hollink, V., Kamps, J., Monz, C., and de Rijke, M. (2004). Monolingual document retrieval for European languages. *Information Retrieval*, 7(1), 33–52. Cited from Manning, Raghavan and Schütze (2008).
- Kudo, T. (2018). Subword regularization: Improving neural network translation models with multiple subword candidates. In *Proceedings of ACL 2018*, 66–75.
- Kudo, T., and Richardson, J. (2018). SentencePiece: A simple and language independent subword tokenizer and detokenizer for neural text processing. In *Proceedings of EMNLP 2018: System Demonstrations*, 66–71.
- Kwok, K. L. (1997). Comparing representations in Chinese information retrieval. In *Proceedings of SIGIR 1997*, 34–41. Abstract only.
- Kwok, K. L. (1999). Employing multiple representations for Chinese information retrieval. *Journal of the American Society for Information Science*, 50(8), 709–723. Abstract only.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §2.2 (pp. 22–35, including the exercises) and §2.5 (pp. 45–46). Cambridge University Press. Online edition (2009).
- Schuster, M., and Nakajima, K. (2012). Japanese and Korean voice search. In *Proceedings of ICASSP 2012*, 5149–5152.
- Sennrich, R., Haddow, B., and Birch, A. (2016). Neural machine translation of rare words with subword units. In *Proceedings of ACL 2016*, 1715–1725. arXiv version (1508.07909).
- The Unicode Consortium. Unicode Standard Annex #29: Unicode Text Segmentation. https://www.unicode.org/reports/tr29/
- Wu, Y., Schuster, M., Chen, Z., et al. (2016). Google's neural machine translation system: Bridging the gap between human and machine translation. arXiv:1609.08144.
