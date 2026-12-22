# Audit S3: the paper text (paper_ieee/)

Auditor: Claude Code (Opus 5.6), report only. Date: 22 Dec 2026, 21:30. HEAD 1b5d2dd, clean tree.
No file was changed except this report, so docs/STATUS.md is not updated. The build and all scripts ran in a scratch folder.
Held-out data: only the published score, analysis and record files behind the macros were read. No PDF, extracted text or
question file of a held-out document was opened, and nothing was run with `--final`.

## 0. Build and result

| Item | Result |
|---|---|
| PDF build (latexmk, fresh copy) | succeeds, **25 pages**; same text as the main.pdf in the working folder |
| check_paper | 11 of 11 PASS (checks 1 to 6, S1 to S5) |
| Fonts | all embedded, no Type 3 |
| Numbers | 25 of 25 macros match (section 3) |
| Overlap with cited abstracts | longest shared run 6 words; none of 8 or more (section 6) |
| Findings | **2 MUST FIX, 10 SHOULD FIX, 12 NOTE** |

File names below are in paper_ieee/sections/ unless a path is given.

## 1. MUST FIX

**M1. Method denies an exposure that the paper's own deviations table lists.**
- Where: method.tex:22-23; also limitations.tex:38-39 (incomplete) and docs/ledger.csv row A2 (limits column).
- Problem: the text says "One exposure came earlier" (the tree structure), "but no questions, answers or scores".
- Evidence: spec_v1.2.md note (kk) records two more exposures before scoring.
  - Item 2: on 29 Oct, after the split was locked, gold placements of some held-out set 1 **questions** were reviewed by hand
    (51 of 150 rows, 45 labelled), without recorded permission.
  - Item 3: the held-out Indian document was chunked in 35 development runs, and its text went to Gemini in three of them.
  - Both are in generated/deviations.tex (rows of 2026-12-17), and method.tex:148-149 says 16 of the 50 fitted placements come
    from held-out set 1. No score existed in either case, so RQ1 stands, but the sentence is false.
- Fix: name all three exposures in Method and Limitations, and say that no retrieval score existed at the time.

**M2. The abstract turns NO-GO into "not worth building".**
- Where: main.tex:31, "by the rule we set in advance, a per-document chooser is not worth building".
- Problem: this is stronger than Results and contradicts Discussion.
- Evidence:
  - discussion.tex:4-5: NO-GO means "we found no evidence for choosing ..., not that no chooser can succeed".
  - method.tex:269-270 defines only what GO would mean.
  - results_rq1.tex:104-114 cannot exclude a small gain over the tool. Ledger C4 and C10 set the same limits.
  - The rule itself (spec_v1.2.md:167-168) says: "otherwise no-go, and the fixed setup is the recommendation".
- Fix: "so the rule we set in advance recommends the fixed setup". This wording came from the author in T-30, so it is their call.

## 2. SHOULD FIX

**S1. The bound on missed gains has more exceptions than the one stated.**
- Where: discussion.tex:14-17 ("rule out gains above about 0.030", "The bound has one exception"); results_rq1.tex:61-66.
- Evidence: Table XI has upper ends above 0.030 at 1,250 tokens: 0.042 (four extra chunkers, hybrid, tuning), 0.034 and 0.036
  (nomic), 0.055 (dense only, held-out set 1). With random ties it reaches 0.040, which Results says and Discussion does not.
- Fix: limit the bound to the primary choice set, the main embedder and hybrid retrieval, and mention the 0.042.

**S2. "Answer F1 did not follow" contradicts RQ4.**
- Where: discussion.tex:67-68, about digital PDFs in general.
- Evidence: in RQ4 (digital, held-out set 1) D/M1-256 beats the 1,024-token setup in F1 by +0.123, Holm p < 0.01
  (results_rq4.tex:16-19). The support given in the paragraph is RQ6 only (+0.004 [-0.023, 0.034]).
- Fix: say it for the MMLongBench-Doc documents with text on every page.

**S3. RQ4 has two different answers.**
- Where: results_rq4.tex:4-6 ("Only in part"), discussion.tex:81 ("in part, and the evidence is weak"), conclusion.tex:24-26
  ("answer F1 rose with recall for both models").
- Problem: the Conclusion gives only the supporting half. It leaves out "weak evidence", and that containment does not follow
  recall on tuning with Haiku (rho 0.00). Ledger F3 says "weak evidence".
- Also: the bold answer in results_rq4.tex names neither model nor set. With Haiku on tuning, LC-def is lowest, not the setup with
  the largest chunks (Table XXI).

**S4. "Mainly" covers more in some sections than in others.**
- Where: main.tex:37-39 and intro.tex:57-59 apply "mainly on PDFs with pages that lack a text layer" to evidence and F1.
  results_rq6.tex:6 says "The gains". conclusion.tex:36-37 says it of F1 only.
- Evidence: Table IX. On MMLongBench-Doc PDFs with text on every page, evidence-page hits rise by +0.116 [0.049, 0.186] over
  68 documents, about a third of the total evidence gain (68 x 0.116 of 94 x 0.237). F1 there is +0.004.
- Fix: use the Conclusion's form everywhere.

**S5. Discussion drops the chunker difference in the scanned F1 result.**
- Where: discussion.tex:87-88.
- Evidence: results_rq4.tex:73 and ledger F5 say the pair "differs in chunker as well as OCR". Discussion presents it as an OCR pair.

**S6. "The room for improvement lies in the tool's fixed chunker rather than in per-document choice" is too strong.**
- Where: discussion.tex:23-24.
- Evidence: results_rq6.tex:94 calls the chunker comparison "descriptive; no tests", and the best single setup is chosen on the
  questions it is scored on. Results also says a small gain from choosing per document cannot be excluded.
- Fix: "the results point to", with the word descriptive in the same sentence.

**S7. Status labels are missing in the abstract and introduction.**
- Where: main.tex:31-32 (small chunks; descriptive on tuning) and 34-35 (fixed number of chunks; RQ3 is post hoc);
  intro.tex:48-51 (same two findings). intro.tex:53 and 57 do carry labels.
- Rule: writing_rules 2.1, a label on every finding. The abstract also gives the RQ2 intervals without "primary gold" (ledger D2).
  With certain-only gold the pattern differs: pdfplumber includes zero at 750 tokens, and Docling excludes it at 2,000 (Table V).
- Note: the abstract has 248 words, so labels need cuts elsewhere.

**S8. Text without a matching ledger row.**

| Place | Content | Row cited | Gap |
|---|---|---|---|
| results_robust.tex:25-35 | extension chunkers against the best single setup; HybridChunker mapping | C7 | C7 covers only the NO-GO (STATUS, open question 1) |
| results_robust.tex:42-45 | nomic readings of RQ2 and RQ3 | C7 | as above |
| results_rq1.tex:16-21 | original and full grid; Pareto fronts | C1 | C1 covers the primary choice set only |
| results_rq4.tex:20-30 | LC-def comparison, tuning result, containment | F1 | F1 covers the 1,024-token comparison only |

Every other paragraph of Results, Discussion and Conclusion fits its rows. Rows A3, A4, I1 and I2 are never cited in a comment;
their content is in Method and Limitations, where comments are not required.

**S9. Counts are printed as digits, which reads badly for zero and one.** Macros print digits, so this needs word macros.
- Zero: discussion.tex:44 ("for 0 at 2,000") and 59 ("the gold of 0 scanned questions"); results_rq2.tex:42; results_rq1.tex:73
  ("0 of 20 seeds"); limitations.tex:44; method.tex:367.
- One: results_rq2.tex:31, 41 and 44; results_rq4.tex:71; method.tex:83, 260 and 368 ("For 1 question").
- Mixed in one sentence: method.tex:234 ("4 chunker families and two parsers"). results_rq3.tex:39 writes "four".
- 68 single-digit counts in all. writing_rules.md does not contain this rule; it comes from the audit brief.

**S10. The RQ2 answer does not answer the whole question.**
- Where: intro.tex:27-28 asks which size is best and whether this holds across sources. The bold answer (results_rq2.tex:5-8) gives
  no size and does not mention sources.
- Evidence: the best sizes (209 to 439 tokens) come in line 20, and the exceptions (HR, Industrial) only in the last paragraph
  (54-62).

## 3. Numbers: 25 random macros

Drawn with a fixed seed (20261222) from the 1,321 macros in MACROS_RESULTS.md: one from each of its 23 groups, then two more.
Own code, no call to make_artifacts. "Recomputed" means from rows below the reported value; "read" means the source file already
holds the final value, so only transcription and rounding were checked.

| # | Macro | Paper | Found | How |
|---|---|---|---|---|
| 1 | RQonePrimaryGapWidth | 0.068 | 0.0684 | recomputed, high minus low |
| 2 | RQoneHTwoSensitivityTied | 11 | 11 | recomputed, count of tied rows |
| 3 | RQonePooledDocuments | 69 | 69 | recomputed, document rows |
| 4 | RQoneHRCheckPages | 11 | 11 | read |
| 5 | RQoneHTwoSensitivityTuningWinnerTied | tied | True | read |
| 6 | RQtwoHTwoDropRulePdfplumberTwoZeroZeroZero | -0.231 | -0.2308 | read |
| 7 | RQthreePdfplumberRecallOneZeroScore | 0.968 | 0.9676 | recomputed, question rows; best setting FT-896 confirmed |
| 8 | RQfourDoclingLangchainRecursiveSizeFiveOneTwoDiff | +0.010 | 0.0103 | read |
| 9 | RQfiveBMethodOneTreeDoclingHolm | 0.816 | 0.8160 | recomputed, Holm over the 8 p-values |
| 10 | RobDenseOnlyHeldOutOneGapCI | [-0.074, 0.055] | [-0.0744, 0.0551] | read |
| 11 | RobSeedsHeldOutOneWithoutIndianOriginalLowRange | -0.080 to -0.066 | -0.0801 to -0.0662 | read |
| 12 | RobBoundHeldOutTwoCertainOnlyOriginalUpper | 0.024 | 0.0243 | read |
| 13 | RobBudgetTwoZeroZeroZeroHeldOutOneGap | +0.007 | +0.0073 | recomputed, oracle minus best |
| 14 | RobRQsixEvidencePageHitOracleMinusToolDocuments | 94 | 94 | recomputed, documents with a value |
| 15 | RQsixToolMixedTokensReadMean | 1,174 | 1174.12 | recomputed, question rows |
| 16 | RQsixHaikuMixedAnswerContainedDocuments | 50 | 50 | read |
| 17 | RQsixHaikuTypeDoclingSomeTextMixedFOneQuestions | 141 | 141 | read |
| 18 | AgentTestHaikuRunOneDigitalAnswerContained | 0.193 | 0.193 | read |
| 19 | ClosedBookMMLongBenchUnanswerableBaselineNotFound | 0.926 | 0.9259 | recomputed, question rows |
| 20 | MemoryDescriptiveNameMMLongBenchUnanswerableNotFound | 0.913 | 0.9130 | recomputed, question rows |
| 21 | ChunkSizeHeldOutTwoDoclingDocuments | 52 | 52 | read |
| 22 | ComputeLaptopHours | 10.9 | 10.920 | recomputed, sum of study laptop rows |
| 23 | HardwareFixedTokenPeakRAM | 1.2 | 1.163 | recomputed, MB / 1024 |
| 24 | RQfourHaikuHeldOutDoclingMethodOneTreeTThreeEightFourFOne | 0.290 | 0.290 | read |
| 25 | RQfiveBChoiceRQoneFiveTwelve | 0.801 | 0.8010 | recomputed, raw tuning scores, 860 questions |

**No mismatch.** 13 were recomputed and 12 read. Bootstrap intervals were not drawn again here.
Extra check: D/FT-1024 also has the lowest recall of the seven RQ4 setups (raw scores: 0.560 held-out set 1, 0.604 tuning), so
"scored lowest in answer F1 as well as in recall" holds with Gemini.

## 4. Rules

| Rule | Result |
|---|---|
| Banned phrases | none (check S2, and a reading) |
| "significant" only where a test ran | holds for our results (RQ3 control, RQ4, RQ5, RQ6, nomic RQ3, discussion.tex:84) |
| "scored lower" only with the whole interval below zero | holds in all 8 uses; each interval checked |
| Status labels | complete in Results and Conclusion; gaps in S7 |
| Counts as words | S9 |

## 5. Tables, figures, citations

- All 24 tables and 3 figures are referenced in the text, and no reference is undefined.
- All 43 cite keys resolve, and all 43 entries are cited.
- All 19 DOIs resolve, and their titles match. The six web pages cited for software, models and Nomic Embed answer.
- Reference details to complete: N3 to N5.

## 6. Overlap with cited abstracts

Every section, main.tex included, was compared by script with the abstracts of 32 cited papers, fetched today: arXiv for most,
also ACL Anthology for six, Crossref for Santos, Semantic Scholar for El Bachyr.
- **No run of 8 or more identical words.** Longest: 6, "an LLM-regex splitter and a" (Adaptive Chunking, related.tex:8), then
  5, "resolves cross-references before embedding" (StrucChunk, related.tex:55).
- Each sentence in Related Work was also read against its abstract; all are supported.
- Not compared: 11 references without a fetched abstract (BM25, RRF, bootstrap, Holm, Spearman, Tesseract, and the pages of
  pdfplumber, LangChain, HybridChunker, Gemini and Claude Haiku). The paper names them but does not describe their findings. Full papers were not compared, so a similarity
  service is still needed.

## 7. Reader test (question, answer and evidence within a minute)

| RQ | Result | Where it fails |
|---|---|---|
| RQ1 | mostly | The answer and Table IV come at once. Nine paragraphs follow, and those on seeds, budgets and RQ6 PDFs (results_rq1.tex:60-122) never point to Table XII, which holds their numbers six pages later |
| RQ2 | partly | S10 |
| RQ3 | yes | |
| RQ4 | partly | S3; the correlations are only in the text, not in a table |
| RQ5 | yes | |
| RQ6 | yes | Table X (memory check) looks as if the baseline beats the tool; the explanation is in the last lines (125-127), not in the caption |

## 8. IEEE

| Check | Result |
|---|---|
| Title and abstract | no math, symbols, citations or footnotes; one paragraph, 248 words |
| Template text | none left |
| AI disclosure | meets the policy (read today at the IEEE Author Center): in the acknowledgments, names the system, the sections and the level of use |

The disclosure says the author checked every number, sentence and reference. That must be true at submission (STATUS, question 5).

## 9. NOTE

- **N1.** 25 pages is far beyond a usual conference limit. D-9 already plans the cut to paper_conf.
- **N2.** availability.tex:5: tag paper-v2.0 does not exist, locally or on GitHub (404). The repository itself is public. STATUS,
  question 4.
- **N3.** references.bib: 12 arXiv-only entries print no "arXiv" label, only a URL (for example [2], [3], [4]). qwen3 and
  qwen3embedding do print the number. Use one form.
- **N4.** references.bib, spearman: prints "p. 72", the first page only. Add the last page after checking it at the source.
- **N5.** references.bib, ouyang2024omnidocbench has no URL or DOI, unlike the other CVF entry.
- **N6.** main.tex:64-73 uses "I", the paper uses "we". Allowed, but rule 6.1 asks for consistency.
- **N7.** Page layout: the availability statement is split over pages 18 to 22 between appendix tables, and the Acknowledgment on
  page 23 is stretched. A \clearpage before it would help.
- **N8.** Table VI prints "R@4000"; the text prints "R@4,000".
- **N9.** results_rq2.tex:23-31 covers OHR-Bench, CUAD and FinanceBench of held-out set 1 but not the Indian document. Its rho is
  also negative (-0.71 to -0.88), so nothing is hidden, but the reader may ask.
- **N10.** "The effect fades as the budget grows" holds for the pooled values with the primary gold. Pharmaceuticals on pdfplumber
  goes the other way (-0.522, -0.692, -0.687).
- **N11.** results_robust.tex:4 opens with a question; rule 6.6 bans rhetorical questions.
- **N12.** related.tex:57 uses "significant gains" for another paper's result. The abstract says "significantly boosts"; "clear
  gains" would avoid our reserved word.

## 10. Consistency across sections

| Result | Abstract | Introduction | Results | Discussion | Conclusion |
|---|---|---|---|---|---|
| RQ1 | M2 | ok | ok | S1 | ok |
| RQ2 | S7 | S7 | S10 | ok | ok |
| RQ3 | S7 | S7 | ok | ok | ok |
| RQ4 | not mentioned | question only | S3 | S5 | S3 |
| RQ5 | ok | ok | ok | ok | ok |
| RQ6 | S4 | S4 | S4 | S2, S6 | ok |

RQ4 is missing from the abstract by choice (T-28).
