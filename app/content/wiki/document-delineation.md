---
title: From Bytes to Documents
summary: The first stage of text processing. Decoding bytes into characters, identifying file formats and extracting their text, identifying languages, and deciding what counts as a single document.
tags: information retrieval, text processing, character encoding, document units
topic: text-processing-and-indexing
---

The word *résumé* is six characters long. Stored as UTF-8, it occupies eight bytes, because each *é* needs two:

```text
r     é        s     u     m     é
114   195 169  115   117   109   195 169
```

A program that reads those eight bytes but assumes they are in Windows-1252, the default encoding of many older Windows applications, will decode each of the two-byte sequences as two separate characters and produce *rÃ©sumÃ©*. Nothing fails. The indexer receives a valid string, tokenizes it, and stores fragments such as `rã` and `sumã`. Every query for *résumé* or *resume* will miss the document. Errors at this stage are invisible in the output and stay in the index until the document is decoded again from its original bytes, which is why the first step of text processing, turning bytes into a sequence of characters and deciding what those characters belong to, needs explicit checks.

This stage is sometimes called **document delineation**. It has four parts: decoding the character encoding, identifying the file format and extracting its text, identifying the language, and choosing the unit that will count as one document (Manning, Raghavan, and Schütze, 2008, §2.1).

## Characters and encodings

A computer stores text as numbers. A **character encoding** is the rule that maps between them.

**ASCII**, standardized in the 1960s, assigns the numbers 0 to 127 to unaccented Latin letters, digits, punctuation, and control characters. It fits in seven bits and covers English, but not *é*, *ß*, *ж*, or *中*. To cover other languages, many **single-byte code pages** used the remaining 128 values of an eight-bit byte for additional characters. ISO 8859-1 (Latin-1) and Windows-1252 cover Western European languages, while other code pages cover Cyrillic, Greek, and so on. A byte value such as 233 therefore means *é* in Latin-1 and something else entirely in a Cyrillic code page. The byte alone does not say which.

**Unicode** resolves this by assigning every character in every writing system a single number, its **code point**, written as U+ followed by hexadecimal digits: *é* is U+00E9, *€* is U+20AC, *中* is U+4E2D. A character as a reader perceives it can also be a sequence of code points: *é* can be stored either as U+00E9 or as *e* followed by U+0301, a combining acute accent, a difference that [[token-normalization|normalization]] must reconcile. Unicode defines what the characters are. Several **encoding forms** then define how code points become bytes:

| Character | Code point | UTF-8 bytes | UTF-8 length | UTF-16 length |
|---|---|---|---|---|
| A | U+0041 | `41` | 1 | 2 |
| é | U+00E9 | `C3 A9` | 2 | 2 |
| € | U+20AC | `E2 82 AC` | 3 | 2 |
| 中 | U+4E2D | `E4 B8 AD` | 3 | 2 |
| 😀 | U+1F600 | `F0 9F 98 80` | 4 | 4 |

**UTF-8**, designed by Ken Thompson and Rob Pike in 1992 (Pike and Thompson, 1993; Yergeau, 2003), uses one to four bytes per character. Its design has several properties that matter for text processing. Every ASCII file is already valid UTF-8, so existing English text needed no conversion. The first byte of each character announces how many bytes follow, and the following bytes always have the form `10xxxxxx`, which can never be mistaken for a first byte, so a program can find character boundaries starting from any point in a stream. And byte sequences that are invalid UTF-8 are easy to detect, which makes UTF-8 one of the few encodings that can be partly recognized from the bytes alone. It has become the dominant encoding on the web and the usual internal representation in text processing systems. **UTF-16**, used internally by Windows, Java, and JavaScript, uses two bytes for most characters and four for the rest.

### Detecting the encoding

The decoder must know the encoding before it can produce characters, and documents do not always say. The evidence, roughly in order of reliability, is the following, although each format defines its own precedence rules:

1. **Byte order marks**: a few bytes at the start of some files that identify UTF-8, UTF-16, or UTF-32. Browsers following the HTML standard let a byte order mark override any declaration.
2. **Declared encodings**: the `charset` parameter of an HTTP `Content-Type` header, a `<meta charset>` tag in HTML, or the encoding declaration of an XML file. Declarations are sometimes wrong, for instance when a file was converted and its header was not.
3. **Validity**: a file that is not valid UTF-8 is certainly not UTF-8.
4. **Statistical detection**: the distribution of byte values and byte pairs differs characteristically among encodings and languages. Detectors such as the one built for the Mozilla browser compare a document's byte statistics with profiles of known encodings (Li and Momoi, 2001).

### When decoding fails

Decoding errors take three common forms:

- **Mojibake**: valid text decoded with the wrong encoding, as in *rÃ©sumÃ©*. It produces plausible-looking garbage and passes every validity check.
- **Replacement characters**: a decoder that meets an invalid byte sequence can substitute U+FFFD, the replacement character (displayed as �). The text survives, but the affected words no longer match anything.
- **Silent deletion**: a decoder told to ignore errors drops the invalid bytes. *résumé* read as UTF-8 with errors ignored, from a file actually in Latin-1, becomes *rsum*.

All three corrupt index terms without raising an error. A robust indexer records how each document was decoded, counts decoding errors, and reports documents with many of them, since a sudden rise usually means a misidentified encoding rather than damaged files. The [[building-an-indexing-pipeline|pipeline article]] shows how a reasonable default in my own course code produced the third kind of failure.

## Formats and text extraction

Before text can be tokenized it has to be extracted from the file format that contains it, and formats differ greatly in how much work that takes. The order of extraction and decoding depends on the format: an HTML file is decoded into characters before its markup is parsed, while a PDF stores text in its own internal encodings that only the extractor can interpret.

**Identifying the format** usually relies on a declared type (a file extension or a MIME type such as `application/pdf`) checked against the file's **magic number**, the signature in its first bytes. PDF files begin with `%PDF-`. Word, Excel, and PowerPoint files in their modern formats are ZIP archives, beginning with the bytes `PK`, that contain XML documents. Extensions are easily wrong. The signature is much harder to fake by accident, though it can be ambiguous (`PK` identifies only a ZIP archive, not which format is inside), so careful systems check both.

**Extracting text** raises different problems in each format:

- **HTML** mixes content with markup, scripts, styles, and **boilerplate**: navigation menus, footers, advertisements, and links repeated on every page of a site. Indexing boilerplate makes every page of a site match the words in its menu. Boilerplate detection classifies blocks of a page as content or not using shallow features such as text density and link density (Kohlschütter, Fankhauser, and Nejdl, 2010). HTML structure is also useful evidence: titles, headings, and the anchor text of links can be indexed as separate fields and weighted more heavily in ranking.
- **PDF** describes where glyphs appear on a page, not the order in which they should be read. Unless the file is tagged with its logical structure, extractors must reconstruct reading order. In a two-column paper, reading straight across the page interleaves the two columns line by line. Extractors must also rejoin words hyphenated across line breaks, drop running headers, footers, and page numbers, and map ligature glyphs such as *ﬁ* back to their letters. A scanned PDF contains only images of pages and needs optical character recognition, which introduces its own errors.
- **Office documents** are structured XML inside an archive, so their text is easier to extract, but embedded objects such as charts, images, and other documents need their own handling.

Extraction should also collect **metadata**: title, author, creation date, and language where the format records them. Metadata supports fielded search and filtering, but embedded fields are often missing, stale, or inherited from a template (a report whose author is whoever created the template), so they need checking before they are trusted. General-purpose toolkits such as Apache Tika bundle format detection and extraction for hundreds of formats behind one interface.

## Language identification

Most later stages are language-specific. A stop-word list, a stemmer, and a tokenizer for German are wrong for Finnish, and applying an English stemmer to French produces nonsense stems. The language of each document, and sometimes of each passage, must therefore be identified before those stages run.

Language identification is a classification problem, and short sequences of characters are strong evidence for it. Cavnar and Trenkle (1994) built a profile of each language from its most frequent character **n-grams**, typically sequences of one to five characters, and classified a document by comparing its own n-gram profile with each language's. Sequences such as *th*, *ing*, and *the* are characteristic of English, *sch* and *ung* of German, *ção* of Portuguese. The method needs no dictionary and tolerates misspellings. Later identifiers replaced the profile comparison with statistical or neural classifiers, but most still use character or byte n-grams as their features. Scripts give an even simpler first cut: text in Cyrillic, Greek, Hangul, or Devanagari can be narrowed down from the Unicode code-point ranges alone.

The method has known weaknesses. Accuracy falls sharply on very short texts, such as queries, social media posts, and titles, because they contain few n-grams (Baldwin and Lui, 2010). Closely related languages such as Spanish and Portuguese, or Malay and Indonesian, share many n-grams. And many documents mix languages: an English paper quoting German, an email in Spanish with an English signature, a web page in Hindi with English navigation. Systems that care about such documents identify language per passage rather than per file.

## What counts as a document

The last decision is the **document unit**: what the index treats as one retrievable item. It is easy to take for granted that one file is one document, but the right unit depends on what people want returned (Manning, Raghavan, and Schütze, 2008, §2.1.2):

- An **email** may be one document, or its body and each attachment may be separate documents, or the message with all its attachments may be one. A mail archive file containing thousands of messages should certainly not be one document.
- A **book** as one document makes almost every query match it, somewhere among its hundreds of pages. Chapters, sections, or pages may be better units.
- A **presentation** exported as one HTML page per slide may need its pages recombined into a single document.
- A **web page** is usually one document, but a long page of frequently asked questions might be better treated as one document per question.

The choice involves the familiar trade-off. If units are too large, a query matches documents in which its terms appear far apart and unrelated, and precision falls. If units are too small, the terms of a query may be spread across several units, none of which matches the whole query, and recall falls. **Passage retrieval** offers a middle path. A system can index passages as separate units, or it can keep returning whole documents but score each one using its best-matching passages, so that a long document is credited for the part that actually discusses the query. Callan (1994) found that combining the best passage score with the whole-document score worked better than either alone. Structured formats such as XML make units explicit, since the markup can identify articles, sections, and paragraphs. Current retrieval-augmented generation systems face the same decision under a different name. They split documents into **chunks** for embedding, and the chunk size affects retrieval quality in the same way.

Whatever the unit, each one receives a **document identifier**, the number used in postings lists throughout the [[inverted-index|inverted index]]. The mapping from identifiers back to files, pages, or messages must be stored alongside the index, so that results can be shown to the user.

## Summary

Before tokenization begins, a document has been decoded from bytes, extracted from its format, assigned a language, and cut into the units the index will return. Each of these steps can fail silently, and each failure removes words from the index or adds wrong ones. The next article, on [[tokenization|tokenization]], takes the decoded character sequence and splits it into tokens.

## References

- Baldwin, T., and Lui, M. (2010). Language identification: The long and the short of the matter. In *Proceedings of NAACL-HLT 2010*, 229–237.
- Callan, J. P. (1994). Passage-level evidence in document retrieval. In *Proceedings of SIGIR 1994*, 302–310.
- Cavnar, W. B., and Trenkle, J. M. (1994). N-gram-based text categorization. In *Proceedings of the Third Annual Symposium on Document Analysis and Information Retrieval (SDAIR-94)*, 161–175.
- Kohlschütter, C., Fankhauser, P., and Nejdl, W. (2010). Boilerplate detection using shallow text features. In *Proceedings of WSDM 2010*, 441–450.
- Li, S., and Momoi, K. (2001). A composite approach to language/encoding detection. In *Proceedings of the 19th International Unicode Conference*.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 2.1. Cambridge University Press.
- Pike, R., and Thompson, K. (1993). Hello world or Καλημέρα κόσμε or こんにちは 世界. In *Proceedings of the Winter 1993 USENIX Conference*, 43–50.
- The Unicode Consortium. *The Unicode Standard*. https://www.unicode.org/standard/standard.html
- Yergeau, F. (2003). UTF-8, a transformation format of ISO 10646. RFC 3629, Internet Engineering Task Force.
