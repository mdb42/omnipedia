---
title: Tokenization
summary: Splitting a character sequence into tokens. Words, tokens, types, and terms; apostrophes, hyphens, numbers, and names; languages without spaces and with long compounds; and subword tokenization.
tags: information retrieval, text processing, tokenization
topic: text-processing-and-indexing
---

Consider one sentence and three ways of splitting it into pieces:

> O'Neill's state-of-the-art C++ library wasn't released until 3/20/91 (see www.example.com).

| Method | Output |
|---|---|
| Split on whitespace | `O'Neill's` `state-of-the-art` `C++` `library` `wasn't` `released` `until` `3/20/91` `(see` `www.example.com).` |
| Lowercase, keep runs of letters and digits | `o` `neill` `s` `state` `of` `the` `art` `c` `library` `wasn` `t` `released` `until` `3` `20` `91` `see` `www` `example` `com` |
| NLTK's default word tokenizer, `word_tokenize` | `O'Neill` `'s` `state-of-the-art` `C++` `library` `was` `n't` `released` `until` `3/20/91` `(` `see` `www.example.com` `)` `.` |

Splitting on whitespace leaves punctuation attached, so `(see` and `see` are different tokens. Keeping runs of letters and digits removes the punctuation but destroys `C++` (now just `c`), splits the date into three numbers, and turns *wasn't* into `wasn` and `t`. NLTK's tokenizer, which follows the conventions of the Penn Treebank, keeps the hyphenated phrase, the programming language, the date, and the address intact, and splits the possessive and the contraction into separate tokens. None of these outputs is simply correct. Each makes different queries possible, and the tokenizer applied to queries must make the same choices as the one applied to documents, or they will not match.

**Tokenization** is the step that chops a character sequence into these pieces. This article defines the vocabulary used for its output, surveys the problems it faces in English and in other languages, and describes subword tokenization, which neural models use instead of words.

## Words, tokens, types, and terms

Manning, Raghavan, and Schütze (2008, §2.2) distinguish four related notions:

- A **token** is an instance of a sequence of characters, grouped as a useful unit, at a particular position in a document.
- A **type** is the class of all tokens with the same character sequence.
- A **term** is a type, possibly normalized, that is included in the index's dictionary.
- A **word**, in ordinary usage, is any of these, which is why the more precise terms are needed.

For the phrase *to sleep perchance to dream* there are five tokens, four types (*to* appears twice), and, if *to* is a stop word, three terms. The distinction matters because each stage counts something different. Document length is measured in tokens. Vocabulary size is measured in types. The index dictionary contains terms, which are types after [[token-normalization|normalization]] and [[stemming-and-lemmatization|stemming]] have merged some of them and [[stop-words|stop-word removal]] has discarded others.

## Problems in English

English separates most words with spaces, which makes tokenization look easy. The difficulties are in the exceptions, and they are common enough to matter.

**Apostrophes.** *O'Neill*, *O'Neill's*, *aren't*, and *the boys'* each use the apostrophe differently. Should *O'Neill* be one token, two (`o` and `neill`), or the joined form `oneill`? A user who searches for *O'Neill* may type any of these forms, so a consistent rule is more important than which rule is chosen. Manning, Raghavan, and Schütze (2008, §2.2.1) use this example to show that even simple cases have no obviously right answer.

**Hyphens.** Hyphens join elements that may or may not be a single word: *co-education*, *Hewlett-Packard*, *state-of-the-art*, *e-mail*. Splitting at hyphens lets *state of the art* match *state-of-the-art*, but it also lets *Hewlett* match alone. Keeping hyphenated forms whole fails when the user omits the hyphen, as people often do. A common solution indexes the hyphenated form and its parts, or treats a hyphenated query as a phrase query over the parts.

**Names and phrases containing spaces.** *San Francisco*, *New York University*, and *Los Angeles-based* are single concepts split by whitespace. Tokenizing them as separate words loses the distinction between *New York University* and a document that mentions *New York* and *a university*. That distinction is normally recovered with phrase queries over a [[phrase-queries|positional index]] rather than at tokenization time, but some systems recognize known multi-word names and index them as single tokens as well.

**Numbers, dates, and codes.** Dates (*3/20/91*, *Mar 20, 1991*, *1991-03-20*), version numbers (*3.2.1*), product codes (*B-52*), IP addresses (*100.2.86.144*), and tracking numbers combine digits and punctuation in ways no general rule handles well. Older systems often ignored numbers entirely. Modern systems usually index them, because people search for model numbers, error codes, and statute citations, and often normalize recognizable types such as dates into a standard format so that different spellings match.

**Technical tokens.** Programming languages (*C++*, *C#*, *.NET*), email addresses, URLs, hashtags, and chemical formulas all contain characters a general tokenizer treats as delimiters. A system serving technical users needs explicit rules or exception lists for them.

## Approaches

Most tokenizers for space-separated languages are **rule-based**: regular expressions or finite-state automata that recognize token patterns, together with exception lists for known abbreviations and special forms. The Unicode Standard defines default rules for word boundaries in Unicode Standard Annex #29, covering many scripts at once (though not the word segmentation of Chinese, Japanese, or Thai, described below), and the standard tokenizer of the Lucene search library implements those rules. Rules are fast and deterministic, so the same rules can be applied identically at indexing and query time, which is why search engines prefer them to statistical tokenizers for space-separated text.

## Languages without spaces

Chinese and Japanese are written without spaces between words, and Thai has no spaces between words within a sentence. For these languages, tokenization means **word segmentation**, and it is ambiguous. Manning, Raghavan, and Schütze (2008, §2.2.1) give the example of the two characters 和尚. As a single word they mean *monk*. As two words, 和 and 尚, they mean *and* and *still*. Only context decides.

There are two main strategies:

- **Segment into words** using a dictionary, a statistical model trained on segmented text, or both. The simplest dictionary method, **maximum matching**, scans left to right and takes the longest dictionary word at each position. It works well on ordinary text but fails on ambiguous sequences and on words missing from the dictionary, such as new names.
- **Index character n-grams** instead of words, usually overlapping pairs of characters. Every two-character word is then indexed exactly, and longer words are matched as sequences of overlapping pairs. No segmentation decisions are made, so no segmentation errors can occur, but the index is larger, and pairs that span a word boundary produce spurious matches.

Experiments on Chinese retrieval have found that overlapping character bigrams perform about as well as word segmentation, and that combining the two often performs best (Kwok, 1997). Japanese adds another complication: it mixes three scripts, kanji, hiragana, and katakana, and the same word may be written in more than one of them, so a query in one script may need to match documents in another.

## Compounds

German, Dutch, Swedish, Finnish, and other languages form long compound words by joining their parts without spaces. Manning, Raghavan, and Schütze cite the German *Lebensversicherungsgesellschaftsangestellter*, 'life insurance company employee'. A query for *Versicherung* (insurance) will not match the compound unless the compound is split into its parts. **Decompounding** uses a dictionary of known words and rules for the linking elements between them (such as the *s* in *Lebens-*). Braschler and Ripplinger (2004) found that decompounding improved German retrieval substantially, more than stemming did. Finnish and Turkish go further: they are **agglutinative**, building long words from many suffixes, so a single word can carry what English expresses in a phrase. For such languages, tokenization and morphological analysis cannot be separated.

## Subword tokenization

An inverted index can add a new term whenever one appears, but a neural language model cannot. It needs a fixed vocabulary of a few tens of thousands of units, and with whole words as units, a word not in that vocabulary, such as a new name, a rare technical term, or a misspelling, cannot be represented. Neural models solve this with **subword tokenization**. Frequent words remain whole, and rare words are split into frequent pieces.

The most widely used method is **byte-pair encoding** (BPE). It originated as a data compression algorithm (Gage, 1994) and was adapted for tokenization by Sennrich, Haddow, and Birch (2016). BPE starts with a vocabulary of single characters and repeatedly merges the most frequent adjacent pair. Their example uses a training corpus containing *low* five times, *lower* twice, *newest* six times, and *widest* three times, with `</w>` marking the end of a word:

| Step | Merge | Pair count | Words after the merge |
|---|---|---|---|
| 0 | | | `l o w </w>`, `l o w e r </w>`, `n e w e s t </w>`, `w i d e s t </w>` |
| 1 | `e` + `s` | 9 | `n e w es t </w>`, `w i d es t </w>` |
| 2 | `es` + `t` | 9 | `n e w est </w>`, `w i d est </w>` |
| 3 | `est` + `</w>` | 9 | `n e w est</w>`, `w i d est</w>` |
| 4 | `l` + `o` | 7 | `lo w </w>`, `lo w e r </w>` |
| 5 | `lo` + `w` | 7 | `low </w>`, `low e r </w>` |

After five merges the vocabulary contains `est</w>` and `low`, so an unseen word such as *lowest* is tokenized as `low` + `est</w>`. Each merge is chosen by counting: *es* appears in both *newest* and *widest*, 6 + 3 = 9 times. When pairs tie, as `e s`, `s t`, and `t </w>` do at step 1, an implementation's tie-breaking rule decides. A real tokenizer applies tens of thousands of merges learned from a large corpus.

Two related methods are common. **WordPiece**, used by BERT, chooses merges that most increase the likelihood of the training data rather than by raw frequency (Schuster and Nakajima, 2012; Wu et al., 2016). The **unigram language model** method starts from a large set of candidate subwords and repeatedly removes those whose removal reduces the likelihood of the corpus the least (Kudo, 2018). The SentencePiece toolkit implements both BPE and the unigram method directly on raw text, treating spaces as ordinary characters (each space becomes the visible symbol ▁), so the same procedure works for languages with and without spaces (Kudo and Richardson, 2018).

For classical inverted indexes, subword units are rarely the indexing unit, because a query term split into common fragments matches far too many documents. They matter to retrieval in two ways. Neural rankers and dense retrievers see text only through their subword vocabularies, so the way a domain's vocabulary is split affects how well the model understands it. And some learned sparse retrieval models build inverted indexes whose terms are the subword vocabulary of a neural model. The units of the index then come from the tokenizer of a language model, not from a linguistic rule.

## Documents and queries alike

Every choice in this article has a defensible alternative. What cannot be defended is tokenizing documents and queries inconsistently. Query processing may add steps of its own, such as the [[token-normalization|asymmetric expansion]] of query terms, but it must start from the same token boundaries as indexing. If documents are tokenized with NLTK and queries are split on whitespace, the query `(see` will not match the term `see`, and `wasn't` in a query will not match `was` and `n't` in the index. The [[designing-a-modular-search-engine|modular design]] article recommends a single analysis component shared by indexing and querying for exactly this reason. After tokenization, tokens pass to [[stop-words|stop-word removal]] and [[token-normalization|normalization]], which decide which of them become terms.

## References

- Braschler, M., and Ripplinger, B. (2004). How effective is stemming and decompounding for German text retrieval? *Information Retrieval*, 7(3–4), 291–316.
- Gage, P. (1994). A new algorithm for data compression. *The C Users Journal*, 12(2), 23–38.
- Kudo, T. (2018). Subword regularization: Improving neural network translation models with multiple subword candidates. In *Proceedings of ACL 2018*, 66–75.
- Kudo, T., and Richardson, J. (2018). SentencePiece: A simple and language independent subword tokenizer and detokenizer for neural text processing. In *Proceedings of EMNLP 2018: System Demonstrations*, 66–71.
- Kwok, K. L. (1997). Comparing representations in Chinese information retrieval. In *Proceedings of SIGIR 1997*, 34–41.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 2.2. Cambridge University Press.
- Schuster, M., and Nakajima, K. (2012). Japanese and Korean voice search. In *Proceedings of ICASSP 2012*, 5149–5152.
- Sennrich, R., Haddow, B., and Birch, A. (2016). Neural machine translation of rare words with subword units. In *Proceedings of ACL 2016*, 1715–1725.
- The Unicode Consortium. Unicode Standard Annex #29: Unicode Text Segmentation. https://www.unicode.org/reports/tr29/
- Wu, Y., Schuster, M., Chen, Z., et al. (2016). Google's neural machine translation system: Bridging the gap between human and machine translation. arXiv:1609.08144.
