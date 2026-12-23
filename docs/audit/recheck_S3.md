# Recheck of audit S3 (docs/audit/report_S3.md)

Checker: Claude Code (Opus 5.6), report only. Date: 23 Dec 2026, 00:14. HEAD 3b1fe96 (T-31), clean tree.
No file was changed except this report, so docs/STATUS.md is not updated. The build, scripts and tests ran in scratch copies.
Held-out data: only published macros, tables and score summaries were read. Nothing was run with `--final`.

## 0. Build and result

| Item | Result |
|---|---|
| PDF build (latexmk, fresh copy of HEAD) | succeeds, **28 pages** (25 at S3); no LaTeX or BibTeX warning, no overfull box |
| check_paper | **11 of 11 PASS** |
| Fonts | all embedded, no Type 3 |
| make_artifacts, run in a clean clone | 33 files, identical to paper_ieee/generated/ |
| Tests | 142 passed (test_make_artifacts_later, test_check_paper_strict only; the full suite was not run) |
| S3 findings | **21 FIXED, 1 PARTLY (N7), 2 OPEN (N1, N2)** of 24 |
| New problems | **0 MUST FIX, 2 SHOULD FIX, 7 NOTE** (section 5) |

File names below are in paper_ieee/sections/ unless a path is given.

## 1. MUST FIX

| ID | Status | Evidence |
|---|---|---|
| M1 | FIXED | method.tex:22-29 names three exposures and says that no retrieval score existed. limitations.tex:38-42 names them too. docs/ledger.csv row A2 lists them. The numbers (29 Oct; 51 of 150, 45 labelled; 35 runs, three to Gemini) match spec note (kk) items 2 and 3 |
| M2 | FIXED | main.tex:31: "so the rule we set in advance recommends the fixed setup". method.tex:275-277 now says what NO-GO recommends, as spec_v1.2.md does |

## 2. SHOULD FIX

| ID | Status | Evidence |
|---|---|---|
| S1 | FIXED | discussion.tex:14-24 and results_rq1.tex:62-75 limit the bound to the primary choice set, bge-m3 and hybrid retrieval, and give 0.042, 0.034, 0.036, 0.055 and 0.040. The list is not complete: see R1 |
| S2 | FIXED | discussion.tex:70-74 limits the sentence to MMLongBench-Doc documents with text on every page |
| S3 | FIXED | results_rq4.tex:4-8, discussion.tex:84-90 and conclusion.tex:24-27 all say "only in part" and that the evidence is weak. The bold answer names set and models; the Conclusion gives the Haiku containment result. The bold clause on the other setups holds: on held-out set 1, D/M1-384 has the highest recall of the primary setups in RQ4 (Table III) but a low F1 with Gemini (Table VII) |
| S4 | FIXED | "mainly" now applies to F1 only: main.tex:38, intro.tex:59-60, results_rq6.tex:6-8, discussion.tex:61-62, conclusion.tex:37-38, ledger H5 |
| S5 | FIXED | discussion.tex:90-92: "that pair also differs in chunker" |
| S6 | FIXED | discussion.tex:28-30: "the results point to", with "(descriptive)" in the same sentence |
| S7 | FIXED | main.tex:32, 35 and 37 and intro.tex:48-52 carry labels; main.tex:33 says "with the primary gold". Abstract: 249 words |
| S8 | FIXED | New ledger rows C11, C12, C13, F7, cited at results_rq1.tex:22, results_robust.tex:36 and 47, results_rq4.tex:36 |
| S9 | FIXED | A script expanded every macro in the text. Single digits remain only for ranks (results_benchmark.tex:14, results_rq1.tex:53), k (method.tex:234) and temperature (method.tex:365, 367), which rule 6.8 allows |
| S10 | FIXED | results_rq2.tex:5-10: the bold answer gives 209 to 439 tokens and the HR and Industrial exceptions |

## 3. NOTE

| ID | Status | Evidence |
|---|---|---|
| N1 | OPEN | 28 pages, three more than before. D-9 plans the cut for paper_conf |
| N2 | OPEN | availability.tex:5 names tag paper-v2.0; it exists neither locally nor on GitHub. The author creates it before submission (STATUS, question 3) |
| N3 | FIXED | All arXiv-only entries print "arXiv:<number>" (main.bbl of the fresh build) |
| N4 | FIXED | references.bib, spearman: pages 72--101 |
| N5 | FIXED | references.bib, ouyang2024omnidocbench: DOI and URL added. Crossref returns the same title and pages; the URL answers |
| N6 | FIXED | writing_rules.md 6.1 now allows "I" in the Acknowledgment only |
| N7 | PARTLY | main.tex:61, \clearpage: Availability and Acknowledgment are now together on page 27, no longer split or stretched. The appendix before them is now loose: see R3 |
| N8 | FIXED | generated/rq3_erratum.tex:13 prints "R@4,000" |
| N9 | FIXED | results_rq2.tex:28 gives the Indian document (-0.71 to -0.88) |
| N10 | FIXED | results_rq2.tex:62-66 and discussion.tex:48 name Pharmaceuticals on pdfplumber; results_rq2.tex:37-38 and intro.tex:49-51 say "pooled" |
| N11 | FIXED | results_robust.tex:4 is a statement |
| N12 | FIXED | related.tex:57: "clear gains" |

## 4. Reader test (S3, section 7)

| RQ | Status | Evidence |
|---|---|---|
| RQ1 | FIXED | The paragraphs on seeds, budgets and RQ6 PDFs point to Table XIII (results_rq1.tex:81, 91, 111) |
| RQ2 | FIXED | S10 |
| RQ4 | FIXED | S3; new Table VIII holds the correlations. Its caption needs a change: see R2 |
| RQ6 | FIXED | The caption of Table XI says that no row measures the tool's gain. One detail is wrong: see R4 |

The AI disclosure still says that the author checked every number, sentence and reference (main.tex:70-71). Only the author can
confirm this before submission (STATUS, question 4).

## 5. New problems from the fixes

### SHOULD FIX

**R1. The list of upper ends above 0.030 reads as complete, but is not.**
- Where: results_rq1.tex:67-71 ("At 1,250 tokens, the upper ends are ...") and discussion.tex:18-22.
- Missing at 1,250 tokens: BM25 alone on tuning, 0.033 (Table XIX), and nomic dense without the Indian documents, 0.035 (Table XIII).
- Missing at other budgets (Table XIII): 0.038 at 750 tokens (certain-only gold) and at 2,000 (held-out set 1).
- Also, discussion.tex:19-21 does not say that the extension and nomic values come from tuning (rule 2.4). Results does.
- Fix: write "for example" or "up to 0.055", and add "on tuning data" in the Discussion.

**R2. The caption of Table VIII promises more than the table holds.**
- Where: generated/rq4_correlation.tex:4 (source: make_artifacts.py, FLOATS): "each answer measure".
- Problem: containment with Gemini is missing, and neither table nor text says why. The T-31 report says it was never computed.
- Fix: "the answer measures for which it was computed", or one sentence in RQ4.

### NOTE

- **R3.** Layout: \clearpage pushes the appendix floats onto their own pages. Page 22 holds only the small Table XVI, page 25 only
  Table XXIII, and most of the right column of page 18 is empty. This explains much of the growth to 28 pages.
- **R4.** Caption of Table XI: "the first two rows of each set have no retrieved context". In the two MMLongBench sets, the two
  indented rows (file-name types) have none either. "All rows but the last two" would be right.
- **R5.** The paper now says that held-out set 1 was "not fully unseen" (limitations.tex:38), but method.tex:84 still calls its
  documents "unseen", and main.tex:27, intro.tex:45, related.tex:93 and conclusion.tex:9 call both sets "sealed" without a
  qualifier. One definition of "sealed" in Terms (method.tex:68) would settle it.
- **R6.** Rule 6.3 asks for a one-sentence bold answer. RQ2 now has four bold sentences (results_rq2.tex:5-10) and repeats its
  interval result in lines 41-43. RQ4 and RQ6 have two each.
- **R7.** results_rq1.tex:16-19 gives the original and full grids without a status label; the new ledger row C11 calls them secondary.
- **R8.** The bound paragraph (results_rq1.tex:61-71) cites only Table XII. The upper ends of the primary set and the minimum
  detectable effects are in Table XIII.
- **R9.** docs/STATUS.md:6 and 85 still say that T-31 waits for its commit; it is 3b1fe96.

Outside this audit: paper_conf/sections/method.tex:6 still has the sentence of M1 ("One exposure came earlier"). STATUS, question 5,
records it.
