# Paper 1: writing rules (read before writing or editing ANY section)

## 1. Process (Claude Code)
1. Never commit or push. Never read sealed held-out data. Never edit spec/ (spec is additions-only, by Aman).
2. Every number comes from a macro in paper_ieee/generated/numbers.tex. Never type a number by hand, never round one
   yourself, never use a dev-only number. No macro -> stop and report; a new macro only if make_artifacts computes it
   from locked files.
3. After each section: build, run check_paper, report page count + every macro used + any sentence you were unsure of.
   Do not change other sections.
4. Do not invent: no new claims, results, citations, datasets or settings beyond the brief and the repo.

## 2. Claims and wording (agreed rules, non-negotiable)
1. Status label on every finding: pre-registered (RQ1; RQ2 on held-out set 2), descriptive (benchmark, RQ2 tuning,
   extension, nomic), post hoc (RQ3, RQ4, RQ5, RQ6; RQ5 design committed together with results).
2. "significant"/"tested" only where a test ran. Otherwise "on tuning, X scored higher".
3. "did not beat", never "is worse"; "no detectable gain", never "no gain"; "scored lower" only when the whole interval
   is below 0. Never "never helps", never "significantly worse".
4. Always name set (tuning / held-out set 1 / held-out set 2), budget and measure (hybrid Recall@1,250) with the number.
5. Every chunker: "library default" or "our setting". Chunk size is a TARGET (merge rule): 10.6% to 16.1% of
   LangChain-recursive-256 chunks in the three scored sets exceed 256 tokens; the largest has 943 (held-out set 2,
   Docling), the next largest 602. Never "max 602" (spec notes (kk) item 5 and (oo)). Macros: \ChunkSizeShareRange,
   \ChunkSizeHeldOutTwoDoclingLargest, \ChunkSizeHeldOutTwoDoclingNextLargest.
6. Oracle: "one-direction split-half oracle (choose on one half, score on the other), ties broken by name".
   Never "cross-fitted". Never the name "Option A".
7. The tool has two modes. Default: Docling for every PDF. Fast: pdfplumber, or Docling (with OCR) for the whole PDF if
   any page has no text layer. RQ6 tested fast mode only. The tool decides ONLY the parser,
   and only in fast mode; nothing implying per-document chunker choice.
8. Question provenance per source: Indian questions are LLM-generated; never "all questions written by people".
9. The gold-rule change of held-out set 2 stated exactly (amended after gold counts, before scoring).
10. RQ6 reported as it came out, incl. the pdfplumber group (evidence +, F1 about 0).
11. Closed-book result shows only instruction-following; the memory check is the evidence on memorisation.
12. MDE: "about 0.04 to 0.08" in text (\RobBoundMDERange), 3 decimals in tables. Seed ranges differ from locked values
    because of the tie-break (name vs random); say so once.
13. Conclusion: only what we did and found, RQ1-RQ6. Future work goes in Discussion, never in the Conclusion.

## 3. Originality (plagiarism, incl. paraphrase and mosaic)
1. Never copy or closely paraphrase sentences from any paper, dataset card, README or library doc.
   Read, close, then write the idea in new words with the citation.
2. No direct quotes at all (none are needed in this paper).
3. Describe others' methods by what they do, cite at first mention, and do not follow their paper's structure.
4. Dataset descriptions: our own words + citation + licence.
5. Figures and tables are ours, built from our data. No reproduced figures.
6. Full and conference versions: never submitted at the same time; if both are published, the later one cites the
   earlier and states the difference.

## 4. References
1. Every reference must exist: verified by DOI or official URL before it goes into the .bib.
   No reference from memory. Unverifiable: removed and reported.
2. Cite what we actually used: datasets, parsers (pdfplumber, Docling), LangChain, bge-m3, nomic, BM25, RRF, bootstrap,
   Holm, the two source papers (Adaptive Chunking; Singh et al., the source of the Indian questions only).
3. Software cited with version (as in requirements/run records). Models with exact names and access dates.
4. IEEE numeric style [1], numbered in order of first citation; ranges as [4]-[6].

## 5. IEEE format
1. IEEEtran conference mode. All template guidance text removed.
2. Title and abstract: no math, symbols, special characters or footnotes. Results in the abstract are given in words;
   only unsigned text-mode macros are allowed there (no gaps or intervals). Abstract one paragraph, about 150-250 words,
   with Index Terms after it.
3. "Fig. 1", "Table I" (Roman numerals), "Section III", "Eq. (1)". Captions: tables above, figures below.
4. Every table/figure referenced in the text before it appears and readable in greyscale.
5. Fonts embedded (pdffonts), no Type 3 fonts; PDF eXpress before submission; venue page limit.
6. Acknowledgments contains the AI disclosure (section 7 below).

## 6. Style
1. Plain English, short sentences, active voice with "we" (single author: "we" is accepted; be consistent). "I" only in the
   Acknowledgment.
2. One term per concept, defined once in Method's glossary (setup, budget, oracle, gap, tool, baseline,
   held-out set 1, held-out set 2) and never varied. The idea under test is "per-document selection"; where a noun for the
   procedure is needed, "a selection method". Never "chooser" (T-36).
3. Results pattern per RQ: question -> bold one-sentence answer -> table/figure -> status + limits.
4. First sentence of each paragraph states its point (a reader skimming first sentences gets the story).
5. Numbers: signs explicit for differences (+0.237, −0.007); intervals as [−0.045, 0.023]; 3 decimals for recall/F1;
   thousands with comma (1,250).
6. Avoid filler and AI-tell words: delve, crucial, notably, leverage, comprehensive, novel, robust (unless a robustness
   check is meant), seamless, pivotal, landscape, "it is worth noting", "in conclusion".
   No hype ("state-of-the-art", "groundbreaking"). Few dashes; no rhetorical questions.
7. No claim stronger than its evidence; every limitation stated once, plainly, in Limitations.
8. Counts from zero to ten are words in running text, with the word form of the count macro (\RQfourSetupsWord prints
   "seven"; larger values stay digits). Digits stay in tables and captions, and for budgets, sizes, settings, ranks and measures.

## 7. Disclosures that must appear (check all before submission)
1. AI use (Acknowledgments): which systems (Claude via Claude.ai, and Claude Code), which sections, what level (drafting
   text from the author's results and notes; LaTeX; analysis code and review), and that the author checked every number,
   sentence and reference. Keep separate from Gemini/Haiku, which are study subjects described in Method.
2. Data licences per source used (ViDoRe V3 annotations CC BY 4.0; ...); MMLongBench not redistributed. PeerQA is not a
   data source: name it only as a dropped design (replaced by ViDoRe V3 before any PeerQA PDF was downloaded).
3. Pre-registration and every deviation (deviations table, F19).
4. Single runs vs repeats; hosted models not repeatable; model settings per part.
5. Compute and hardware (measured RAM/time), versions, code availability, what is not distributable.
6. The 10 audit disclosures (fix list "KEPT FOR PAPER") and F32-F35 as accepted known limitations
   (spec note (kk) item 12), not as open items.

## 8. Before submission
Similarity check (target well under the venue limit; check any single source high match); every reference verified;
check_paper passes; S3 audit; Aman's 10-number hand check; pdffonts + PDF eXpress; ORCID; AI-use answer on the submission
form matches the Acknowledgments; anonymise if the venue is double-blind (author, repo link, acknowledgments).

## 9. Strict mode of check_paper
A section file whose first line is `% rules: strict` is also checked for the points below (main.tex with that line: its
abstract only). Files without the marker are checked as before.
1. No digit outside macros, \ref, \label, \cite, \input and comments, unless it belongs to one of the allowed names
   below or the line ends with `% num-ok`. A name must stand alone (Recall@50 is not Recall@5); case does not matter, and
   a space equals ~. Result numbers, budgets and chunk sizes always need macros.
2. None of the banned phrases listed here (from sections 2 and 6; any case; a final * matches any word ending). Rules
   that depend on context, such as "significant" only where a test ran, stay a reading check.
3. No placeholders, also not in comments: TODO, XXX, NEW1 (any number), <...>.
4. Every \cite key is in references.bib.
5. In abstract, results (also results_*.tex) and conclusion, every paragraph has a comment `% ledger: <IDs>` (separated by commas), and every
   ID is in the id column of docs/ledger.csv.

```names
RQ1
RQ2
RQ3
RQ4
RQ5
RQ6
F1
M1
Hit@1
Lift@5
Recall@5
Recall@10
MRR
held-out set~1
held-out set~2
BM25
bge-m3
nomic-embed-text-v1.5
Qwen3-8B
Qwen3-Embedding-0.6B
Gemini~3.5
gemini-3.5-flash-lite
Claude Haiku~5.5
claude-haiku-5-5
ViDoRe~V3
CUAD
QASPER
FinanceBench
OHR-Bench
UniDoc-Bench
MP-DocVQA
MMLongBench-Doc
```

```banned
is worse
no gain
never helps
significantly worse
max 602
cross-fit*
Option A
all questions written by people
delve*
crucial*
notably
leverag*
comprehensive*
novel
robust
seamless*
pivotal
landscape
it is worth noting
in conclusion
state-of-the-art
groundbreaking
```
