# Recheck of audit S3 (docs/audit/report_S3.md)

Checker: Claude Code (Opus 5.6), report only. Date: 23 Dec 2026, 09:00. HEAD 3cf896e, clean tree.
This is a second pass. It replaces the recheck of 00:14 on 3b1fe96, which stays in git at 3cf896e. The paper did not change between
the two commits. Every finding was checked again from the sources; section 6 lists where the two passes differ.
No file was changed except this report, so docs/STATUS.md is not updated. The build, scripts and tests ran in scratch copies.
Held-out data: only published macros, tables and score summaries were read. Nothing was run with `--final`.

## 0. Build and result

| Item | Result |
|---|---|
| PDF build (latexmk, fresh copy of HEAD) | succeeds, **28 pages** (25 at S3); no LaTeX or BibTeX warning, no overfull box |
| check_paper | **11 of 11 PASS** |
| Fonts | all embedded, no Type 3 |
| make_artifacts, run in a clean clone | 33 files, identical to paper_ieee/generated/ |
| Tests | 372 passed, 0 failed, **15 not run** (tests/agent/test_ask_mode.py: they need data/gold/spans_docling.jsonl, which also holds held-out set 1, so it was not copied) |
| S3 findings | **22 FIXED, 0 PARTLY, 2 OPEN (N1, N2)** of 24 |
| New problems | **0 MUST FIX, 3 SHOULD FIX, 8 NOTE** (section 5) |

File names below are in paper_ieee/sections/ unless a path is given.

## 1. MUST FIX

| ID | Status | Evidence |
|---|---|---|
| M1 | FIXED | method.tex:22-29 and limitations.tex:38-42 name all three exposures and say that no retrieval score existed; ledger A2 lists them. The numbers match spec note (kk), items 2 and 3 (spec_v1.2.md:2034-2035). Two other phrases do not fit the new text yet: see R3 |
| M2 | FIXED | main.tex:31: "so the rule we set in advance recommends the fixed setup". method.tex:275-277 says what NO-GO recommends, as spec_v1.2.md:167-168 does |

## 2. SHOULD FIX

| ID | Status | Evidence |
|---|---|---|
| S1 | FIXED | results_rq1.tex:62-75 and discussion.tex:14-24 limit the bound to the primary choice set, bge-m3 and hybrid retrieval, and give 0.042, 0.034, 0.036, 0.055 and 0.040. The largest of the 27 upper ends is 0.0300 (gain_bounds.csv). The new list of exceptions has its own problem: see R1 |
| S2 | FIXED | discussion.tex:70-74 limits the sentence to MMLongBench-Doc documents with text on every page |
| S3 | FIXED | results_rq4.tex:4-8, discussion.tex:84-90 and conclusion.tex:24-27 all say "only in part" and that the evidence is weak. The bold answer names set and models, and it holds: D/FT-1024 is lowest in recall (0.551) and in F1 with both models, and neither model orders the other six setups as recall does (analysis_held_out.csv; Table XXII) |
| S4 | FIXED | "mainly" now applies to F1 only: main.tex:38, intro.tex:59-60, results_rq6.tex:6-8, discussion.tex:61-62, conclusion.tex:37-38, ledger H5 |
| S5 | FIXED | discussion.tex:90-92: "that pair also differs in chunker" |
| S6 | FIXED | discussion.tex:28-30: "the results point to", with "(descriptive)" in the same sentence |
| S7 | FIXED | Labels at main.tex:32, 35 and 37 and intro.tex:48-54; "with the primary gold" at main.tex:33 and intro.tex:50. Abstract: 249 words |
| S8 | FIXED | New ledger rows C11, C12, C13 and F7, cited at results_rq1.tex:22, results_robust.tex:36 and 47, results_rq4.tex:36 |
| S9 | FIXED | A script expanded every macro in the text. Whole numbers up to ten stay digits only as ranks (results_benchmark.tex:14, results_rq1.tex:53), k (method.tex:234) and temperature (method.tex:365, 367); rule 6.8 allows these |
| S10 | FIXED | results_rq2.tex:5-10: the bold answer gives 209 to 439 tokens and the HR and Industrial exceptions |

## 3. NOTE

| ID | Status | Evidence |
|---|---|---|
| N1 | OPEN | 28 pages, three more than at S3. D-9 plans the cut for paper_conf |
| N2 | OPEN | availability.tex:5 names tag paper-v2.0; it exists neither locally nor on GitHub. The author creates it before submission (STATUS, question 3) |
| N3 | FIXED | Every arXiv-only entry prints "arXiv:<number>" (main.bbl of the fresh build) |
| N4 | FIXED | references.bib, spearman: pages 72--101. Crossref gives only the first page; the T-31 report says the last page was read from a scan |
| N5 | FIXED | references.bib, ouyang2024omnidocbench: DOI and URL added. Crossref returns the same title and pages for the DOI |
| N6 | FIXED | writing_rules.md 6.1 allows "I" in the Acknowledgment only |
| N7 | FIXED | main.tex:61, \clearpage: Availability and Acknowledgment are together on page 27, neither split nor stretched. The cost is in R6 |
| N8 | FIXED | generated/rq3_erratum.tex:13 prints "R@4,000" |
| N9 | FIXED | results_rq2.tex:28 gives the Indian document, -0.71 to -0.88; the source file agrees |
| N10 | FIXED | results_rq2.tex:62-66 and discussion.tex:48 name Pharmaceuticals on pdfplumber; results_rq2.tex:37-38, intro.tex:49-51 and discussion.tex:45-46 say "pooled" |
| N11 | FIXED | results_robust.tex:4 is a statement |
| N12 | FIXED | related.tex:57: "clear gains" |

## 4. Reader test (S3, section 7)

| RQ | Status | Evidence |
|---|---|---|
| RQ1 | FIXED | The paragraphs on seeds, budgets and RQ6 PDFs point to Table XIII (results_rq1.tex:81, 91, 111) |
| RQ2 | FIXED | S10; see also R5 |
| RQ4 | FIXED | S3, and the new Table VIII holds the correlations; see R2 and R4 |
| RQ6 | FIXED | The caption of Table XI says that no row measures the tool's gain; see R7 |

The disclosure still says that the author checked every number, sentence and reference (main.tex:70-71). Only the author can confirm
this before submission (STATUS, question 4).

## 5. New problems from the fixes

### SHOULD FIX

**R1. The list of upper ends above 0.030 reads as complete, but leaves out the largest value.**
- Where: results_rq1.tex:67-71 ("At 1,250 tokens, the upper ends are ...") and discussion.tex:18-22.
- Missing, and nowhere in the paper: dense retrieval alone on held-out set 1 with the **original grid**, +0.026 [-0.036, **0.100**]
  (spec_v1.2.md:552-553; supplementary-20261114/retriever_summary.csv). The 0.055 given is the primary choice set only, which the text
  does not say. The sentence before it says that the larger grids stay below the bound, which holds for hybrid retrieval only.
- Also missing at 1,250 tokens: dense, held-out set 1, full grid 0.044; dense, tuning, original grid 0.042; BM25, tuning 0.033
  (Table XIX); nomic dense without the Indian documents 0.035 (Table XIII).
- At other budgets (Table XIII): 0.038 at 750 tokens (certain-only gold) and 0.038 at 2,000 (held-out set 1).
- discussion.tex:19-21 does not say that the extension and nomic values come from tuning data (rule 2.4). Results does.
- Fix: say that these are examples for the primary choice set, add the 0.100, and add "on tuning data" in the Discussion. The 0.100
  needs a macro. All of these gaps are still NO-GO.

**R2. The caption of Table VIII promises more than the table holds.**
- Where: generated/rq4_correlation.tex:4 (source: make_artifacts.py, FLOATS): "each answer measure".
- Problem: containment with Gemini is missing, and neither table nor text says so. Containment is where the Haiku result differs
  (0.00 on tuning), so a reader will ask. The T-31 report says it was never computed.
- Fix: "the answer measures for which it was computed", or one sentence in RQ4.

**R3. Two phrases do not fit the exposures that the paper now lists.**
- Where: method.tex:84 calls the documents of held-out set 1 "unseen documents". limitations.tex:38 says the set was "not fully
  unseen", and method.tex:22-29 says how.
- "Sealed" has no definition: main.tex:27, intro.tex:45, related.tex:26 and 93, conclusion.tex:9, method.tex:68 and 84.
- Fix: "new documents" at method.tex:84, and define "sealed" once in Terms (method.tex:68) with a pointer to the exposures.

### NOTE

- **R4.** results_rq4.tex:5-7 now says in bold that D/FT-1024 is lowest in recall. This is true, but no table or text gives its recall:
  Table III holds only the 26 primary setups. A recall column in Table VII or VIII would show it.
- **R5.** The bold RQ2 answer (results_rq2.tex:5-10) gives the intervals and the exceptions but not the pre-registered result, that the
  sign rule holds (line 37). It was missing before T-31 too; with the exceptions added, the answer now reads weaker than the test.
  It has three bold sentences, and RQ4 and RQ6 have two each; rule 6.3 asks for one. Lines 41-43 repeat the interval result.
- **R6.** Layout: \clearpage pushes the appendix floats onto their own pages. Page 22 holds only the small Table XVI, page 25 only
  Table XXIII, and most of the right column of page 18 is empty. This explains much of the growth to 28 pages.
- **R7.** Caption of Table XI: "the first two rows of each set have no retrieved context" is true but incomplete. In the two
  MMLongBench sets, the two indented rows (file-name types) have none either. "All rows but the last two" would cover them.
- **R8.** results_rq1.tex:16-19 gives the original and full grids without a status label; the new ledger row C11 calls them secondary.
- **R9.** The bound paragraph (results_rq1.tex:61-71) cites only Table XII. The upper ends of the primary set and the minimum
  detectable effects are in Table XIII.
- **R10.** docs/STATUS.md:6 and 85 still say that T-31 waits for its commit; it is 3b1fe96.
- **R11.** paper_conf/sections/method.tex:6 still has the sentence of M1 ("One exposure came earlier"). Not from the fixes; STATUS,
  question 5, records it.

## 6. Differences from the first recheck (3cf896e)

| Point | First recheck | Now |
|---|---|---|
| N7 | PARTLY | FIXED: the reported fault is gone; the loose appendix is a new problem (R6) |
| Upper ends (R1) | suggested "up to 0.055" | wrong: the largest is 0.100 |
| "Unseen" and "sealed" (R3; was R5) | NOTE | SHOULD FIX: Method contradicts Limitations |
| Bold sentences in RQ2 (R5; was R6) | four | three |
| R4 and the sign rule in R5 | not reported | new |

Not repeated from S3: the 25-macro sample, the comparison with cited abstracts (T-31 changed one phrase in related.tex) and the
DOI check of all references (only the two changed entries were looked up).
