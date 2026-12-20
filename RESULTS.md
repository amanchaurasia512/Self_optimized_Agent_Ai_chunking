# Results

Main findings, with numbers copied from the result notes in `spec/spec_v1.2.md` (the spec is the authority; this
file is a summary). Each finding names the run it comes from.

**Traceability marks**
- ✅ **checked**: the run record exists in `runs/`, and the number matches its summary or its output file.
- ☑️ **run record**: the run record exists; the number was not re-checked against the output.
- ⚠️ **no run record**: the step that produced the number writes no run record (the inputs may be traceable).
  This applies to the gold placement, the scorer sanity tests, the held-out gold-drop and size-by-source reports,
  the AQ analysis and judge, and the document-level checks.

## Status of each result

The status is the word the spec uses (`spec/spec_v1.2.md` unless named). Where the spec does not use pre-registered,
descriptive, diagnostic or post hoc, the column says "not labelled" and quotes what the spec says instead; no status
is assigned here that the spec does not give.

| Result (section) | Status | Spec wording and line |
|---|---|---|
| RQ1 primary, held-out 1: best single, oracle, gap, GO/NO-GO (§1) | pre-registered | "Held-out evaluation plan, frozen before opening" :155-168; result :197-201 |
| RQ1 tuning winner applied unchanged, held-out 1 (§1) | pre-registered | plan item (a) :163-164 |
| RQ1 full grid and original grid, held-out 1 (§1) | pre-registered (secondary) | "Secondary: the full grid" :169; result :203 |
| RQ2 on tuning, per source (§2) | descriptive | "RQ2 on tuning … is descriptive" :1741 |
| RQ2 size by source, held-out 1 (§2) | descriptive | "Descriptive only, no tests" :363 |
| RQ5(b) chunker size vs default (§2) | not labelled | "Specified after the held-out scores existed (disclosed)" :251 |
| RQ5(a) parser settings (§3) | not labelled; scanned part descriptive | question "added 2026-11-05" after P3 :101; "design frozen before running" :215; scanned "Reported descriptively" :249 |
| Scorer sanity (§4) | not labelled | run before scorer_v1 was frozen :109-114 |
| RQ4 answer quality (§5) | not labelled | "design frozen before running"; "Uses the held-out set a third time … disclosed" :269-271 |
| Gold coverage and held-out accounting (§6) | not labelled | "reporting" :337, :388 |
| RQ3 fixed-k (RQ3 section) | diagnostic | "Diagnostic only; no decision is changed" :325-327 |
| RQ3 controls: budget sweep, random floor | diagnostic; intervals descriptive | :764, :791; result :861 |
| Supplementary tables 8.1-8.5 | descriptive | "read-only, descriptive" :525 |
| 8.6 without the Indian documents, tuning | descriptive | "read-only, descriptive" :650 |
| 8.6 without the Indian documents, held-out | not labelled | asked by the author after held-out 1, "no decision changes" :679-685 |
| 8.7 GOLDEN_200 | descriptive; stopped (deviation) | :606; "stopped after batch 1 … deviation" :667 |
| §9 extension: RQ1 with 32 setups | not labelled | "added after the main study" :823-825; result :1075 |
| §9 extension: vs reference, table questions, @750 and @2,000 | descriptive | :1036, :1047, :1096, :1102 |
| §9 extension: diagnostics added after the first look | post hoc | "Post-hoc (added after the first …)" :1111-1123 |
| §10 second embedder (nomic) | not labelled | "design before any code", tuning only :1163-1165; result :1201 |
| §11 held-out 2: RQ1 per set | not labelled | "replication, design before any document is opened" :1252 |
| §11 held-out 2: pooled gap | not labelled | "secondary" :1432, :1437 |
| §11 held-out 2: RQ2, all held-out 2 | not labelled | "confirmatory RQ2 rule … fixed before held-out set 2" :1742 |
| §11 held-out 2: RQ2 per corpus | descriptive | :1446, :1651 |
| §12 agent test 4: LLM comparison | not in paper 1 | "reference only, not in paper 1" :1702, :1712; `spec/agent_v1.md:274` |
| §13 agent test 4 runs 1 and 2 (Gemini) | descriptive | "A test of the tool, not a research claim" :1237-1238; runs "compared descriptively" :1823 |
| RQ6 (agent run 3), Gemini tool vs baseline (§14) | post hoc | "post hoc in status, though fixed before running" :1827; run records and roles, note (bb) :1958 |
| RQ6, Claude Haiku 5.5 comparisons (§14) | post hoc; outside the Holm family | :1827; Haiku settings, note (u) :1853 |
| Phase 3 analyses: seeds, gain bounds, RQ1 at 750 and 2,000, RQ6 oracle, document types, note (l) third group, closed-book (§15) | post hoc, descriptive | "All are post hoc and descriptive, outside every Holm family" note (ff) :2002 |
| Memory check (§15) | post hoc, descriptive | note (kk) item 13 :2049; result note (ll) :2051 |

## 1. Main question: per-document choice versus one fixed setup (held-out)

Source: P4-FINAL-20261106-1 on scores P3-FINAL-20261106-1. Hybrid, Recall@1,250. ✅ Checked against the run record
summary and `data/results/p4/P4-FINAL-20261106-1_primary_setups.csv`.

| | Value |
|---|---|
| Primary choice set | 26 setups, 17 documents, 530 questions |
| Best single | pdfplumber / method1_tree_T384, **0.772** (15 of 26 setups statistically tied) |
| Same chunker on Docling | docling / method1_tree_T384, 0.752, statistically tied with the best (the agent's thorough-mode setup) |
| Split-half oracle | 0.765 |
| Gap (oracle − best single) | **−0.007 [−0.045, 0.023]**; raw maximum gap 0.058 (inflated by selection, reference only) |
| Decision (rule frozen before opening) | **NO-GO** for a per-document chooser; recommendation: one fixed setup |
| Tuning winner applied unchanged | docling / langchain_recursive_size256: 0.715, rank 20 of 26, tied with the best |
| Full grid (98 setups) | gap −0.056 [−0.108, −0.010] |
| Original grid | gap −0.042 [−0.084, 0.002] |

More choices make per-document choice worse, because the selection rests on few questions per document. Limits:
17 scorable documents, some with very few questions. Hindi (no gold), UniDoc (page-level gold only) and semantic
(out of memory on Kaggle) are not covered.

## 2. Chunk size

- On held-out, LangChain's library default against the tuned size (RQ5b, P5-LOCAL-20261110-2 ✅, checked against
  `data/results/rq5/P5-LOCAL-20261110-2_chunker.csv`):
  - Docling: 0.610 → 0.733, **+0.123 [0.057, 0.196]**.
  - pdfplumber: 0.648 → 0.748, **+0.100 [0.038, 0.186]**.
  - Both are significant after Holm over 8 comparisons: **Holm p < 0.01** (2,000 resamples; spec Errata
    2026-11-12).
- Own chunkers, starting size 512 against the tuned size (256 or 384): differences −0.015 to +0.047, none significant
  after Holm. The closest are method1_tree on pdfplumber, +0.047 [−0.000, 0.104], and fixed_token on pdfplumber,
  +0.035 [−0.001, 0.070]. (P5-LOCAL-20261110-2 ✅)
- Within each source (reporting). Tuning report P3-SIZESRC-20261112-1 ✅, the CSVs are byte-identical to the
  earlier output. The held-out report on P3-FINAL-20261106-1 is ⚠️ no run record (it needs `--final`).
  - Tuning: every source and parser has a negative size-recall correlation at every budget (rho −0.61 to −0.97;
    CUAD 6, Indian 3, OHR-Bench 10 documents). Best sizes are 209–439 tokens.
  - Held-out OHR-Bench (12 documents): rho −0.84 to −0.93, best sizes 216–318.
  - Held-out CUAD (3 documents): the correlation weakens as the budget grows.
  - Held-out Indian has 1 document. FinanceBench is not interpretable.
- Answers agree on the large-chunk penalty (section 5).

## 3. RQ5(a): parser settings

- **Digital** (5 PDFs, 306–308 questions; P3-RQ5D-20261110-1 ☑️ (clean re-run P3-RQ5D-20261208-1, identical), P5-LOCAL-20261110-1 ✅): no variant beats its
  default. Every difference is below 0.01, every interval reaches 0, and every Holm p ≥ 0.29. Parser choice still
  matters (descriptive, not tested): Docling 0.827 against pdfplumber 0.798 on this sample.
- **Scanned** (10 MP-DocVQA PDFs):
  - Recall: Tesseract against the Docling default on 8 PDFs / 34 shared questions gives 0.786 vs 0.765, **+0.02
    [−0.05, 0.08], Holm p 0.50**, no difference. Runs P3-RQ5S-20261111-1 ☑️ (clean re-run P3-RQ5S-20261208-1, identical), P5-LOCAL-20261111-1 ✅, and the
    rerun P5-LOCAL-20261112-1 ✅ (identical).
  - Gold placement after the 2026-11-11 fix: Docling default 49 exact / 47 certain, Tesseract 41 / 43,
    pdfplumber 0. ⚠️ no run record; `p1_gold_match` writes none.
  - `ocr_rapidocr` and `ocr_scale_double` gave text byte-identical to the default on all 10 documents, so they are
    not separate settings. The extractions are P1-RQ5-KN01-20261109-* ☑️; the identity check is ⚠️ no run record.
  - Conclusion: on scans the defaults are fine. The decisive parser choice is scan detection (pdfplumber reads
    nothing), not the OCR settings.
  - **Withdrawn** (2026-11-11, answer-list bug): "Docling default 0 of 112 located exactly, Tesseract 65 / 18
    certain". The RQ5(a) result note of 2026-11-10 still contains these numbers; the correction note supersedes it.

## 4. Scorer sanity (before freezing scorer_v1)

- **Floor test:** P3-LOCAL-20261105-1 ☑️ (clean re-run P3-FLOOR-20261208-1, identical). Random cuts scored 0.14–0.17 lower everywhere.
  - Rule written before the run (non-overlapping separate intervals): FAIL in all 6 parser × retriever cases.
  - Amended paired rule: PASS in all 6 cases (upper ends −0.079 to −0.111; random cuts lower in 16–18 of 19
    documents). Both results are reported. ⚠️ The paired re-analysis has no run record of its own (log:
    `runs/tests/test_p3_sanity_floor_damage.txt`; the clean re-run's log,
    `runs/tests/test_p3_sanity_floor_damage_clean-20261208.txt`, is identical).
- **Damage test:** PASS. Splitting every table lowered Recall@1,250 by 0.08–0.10 on 112 table questions
  (11 Docling documents), and changed other questions by at most 0.01. ⚠️ The spec names no run id; log as above.

## 5. Answer quality (AQ)

Answers come from P6-LOCAL-20261110-1…3 ☑️ (gemini-3.5-flash-lite). ⚠️ The analysis (`aq_run --stage analyse`)
and the Qwen3-8B judge (run on Kaggle) have no run records. The numbers come from the files in `data/results/aq/`,
committed in a6278ca.

- **Held-out** (114 questions, 17 documents). Primary measure: token F1, best setup method1_tree T256 with F1
  0.393. Against it:
  - fixed_token 1024: **+0.123 [0.050, 0.210], Holm p < 0.01** (2,000 resamples, Holm over 6 comparisons; spec
    Errata 2026-11-12).
  - method1_tree T384: +0.065 [0.010, 0.137], Holm p 0.025. This runs opposite to the recall tie; it is reported,
    not claimed.
  - langchain_default: +0.048 [0.002, 0.099], Holm p 0.176, not significant (recall showed a significant +0.10 to
    +0.12).
- **Tuning:** no significant differences.
- **Spearman, F1 against Recall@1,250 across setups:** tuning 0.75, held-out 0.43. The judge (secondary measure)
  gives 0.75 and 0.64. Answers confirm the large-chunk penalty but do not separate the small-chunk setups.
- **Scanned** (25 questions, 10 documents): the best setup (Docling default, recursive 256) scores above all five
  Tesseract setups; one difference is significant after Holm (+0.243, Holm p 0.036); weak evidence (25 questions).
- **Judge check** (40 cases): the first pass gave 70% agreement, kappa 0.48 (FAIL). A second, non-blind pass on the
  12 disagreements gave 95%, kappa 0.86. The judge is therefore a **secondary** measure only. ⚠️ no run record.
- p = 0.000 in an output table means no bootstrap resample crossed zero: a two-sided p below 2/2000 = 0.001, before
  Holm.

## 6. Coverage of the gold (reporting)

Gold-drop report: tuning P3-GOLDDROP-20261112-1 ✅, the CSVs are byte-identical to the earlier output. The
held-out counts are ⚠️ no run record (they need `--final`). Main questions, with QASPER and UniDoc excluded:

- **Questions lost:**

| Split | Docling | pdfplumber |
|---|---|---|
| Tuning | 84/970 (8.7%) | 92/970 (9.5%) |
| Held-out | 121/742 (16.3%) | 205/742 (27.6%) |

- **Where the held-out gap comes from:** mostly Indian (2% vs 14%) and OHR-Bench held_out_c (22% vs 37%). Recall
  comparisons on shared questions therefore don't show Docling's coverage advantage on held-out.
- **Scanned (scanned_rq5):** pdfplumber loses 110/110, Docling default 64/110 (58%), Tesseract 67/110 (61%).
- **Held-out documents:** 31 → 17 in the main evaluation. Removed: 2 with no gold source (Hindi pair), 9 with
  page-level gold only (UniDoc), 3 with QASPER questions only. This matches P3-FINAL-20261106-1 ✅ and
  P4-FINAL-20261106-1 ✅ (`documents_left_out: []`). ⚠️ The accounting itself has no run record.

## 7. Scope

- No Hindi or multilingual claim: the held_out_hindi track has no question source. The Hindi OCR check was drafted
  but not run.

## RQ3: fixed-k diagnostic

P3-FIXEDK-20261112-1 ✅, tuning, main questions; descriptive, no intervals or tests. The best chunk size depends
on the measure.

- Recall@5: fixed_token 1024 is best on both parsers (0.904).
- Recall@10: fixed_token 896 is best (Docling 0.964, pdfplumber 0.968).
- Hit@1 and MRR barely separate sizes (Docling Hit@1 range about 0.53–0.62). Best Hit@1: Docling method1_tree
  T384 0.622, pdfplumber recursive 1024 0.632. Best MRR: Docling method1_tree T1024 0.742, pdfplumber recursive
  1024 0.748.
- Recall@4,000 tokens: small chunks are best (Docling method1_tree T384 prefix 0.925, pdfplumber sentence 5 0.928;
  best sizes about 220–380 tokens).
- With a fixed number of chunks, larger chunks read more text, so fixed-k favours them. At an equal token budget
  the ranking reverses.
- Superseded `_v10` / `_v11` settings are left out, as in P4 (spec Errata 2026-11-14, fixed-k). With them, the
  three Docling winners were the `_prefix_v11` settings (Hit@1 0.624, MRR 0.743, Recall@4,000 0.932).

### Controls: budget sweep and random floor (P3-SWEEP-20261118-1 ✅ checked against the CSV; clean re-run P3-SWEEP-20261208-1, identical)

Tuning only, 19 documents, main questions, hybrid retrieval, 28 settings per parser; diagnostic (spec note "RQ3
controls", amended; result note 2026-11-18). Source: `data/results/p3/budget_sweep_tuning_tests.csv` (24 tested rows)
and `budget_sweep_tuning_crossover.csv`.

| Measure (size 256 − size 1,024) | Range over 4 families × 2 parsers | Holm |
|---|---|---|
| Recall@1,250 | +0.113 to +0.203 | all 8 significant |
| Recall@5 | −0.088 to −0.137 | all 8 significant |
| Lift@5 (Recall@5 − random floor) | +0.106 to +0.150 | all 8 significant |

- All 24 tested comparisons are significant after Holm (largest Holm p 0.036; p = 0.000 means below 2/2000 before
  Holm).
- No crossover up to 4,000 tokens in any of the 8 family–parser pairs. Not tested: the recall difference shrinks with
  the budget, from +0.31 to +0.40 (mean +0.345) at 250 tokens to +0.02 to +0.05 at 4,000.
- At k = 5, size 1,024 reads 3.5 to 4.0 times the tokens of size 256. Its recall lead under fixed k reverses once the
  random floor is subtracted: large chunks win at fixed k because they read more text.

## 8. Supplementary tables

Source: spec note "Supplementary analyses for the paper (2026-11-14)". Read-only and descriptive; no decision changes.
Outputs and scripts: `data/results/supplementary-20261114/`. ⚠️ Sections 8.1–8.5 and 8.7 write no run record; their
inputs are the run ids named in each table. Section 8.6 has run records.

### 8.1 Index cost at 384 tokens (mean per document)

From P4-LOCAL-20261105-1 (tuning, 19 documents) and P4-FINAL-20261106-1 (held-out, 17 documents), full-grid setup
tables. Recall is hybrid Recall@1,250.

| Split | Parser | Setting | Chunks | Index tokens | Tokens / chunk | Recall |
|---|---|---|---|---|---|---|
| Tuning | Docling | method1_tree T384 | 121.2 | 35,789 | 295 | 0.789 |
| | | recursive 384 | 109.2 | 35,794 | 328 | 0.768 |
| | | langchain_recursive 384 | 117.1 | 35,792 | 306 | 0.797 |
| | pdfplumber | method1_tree T384 | 100.5 | 31,855 | 317 | 0.783 |
| | | recursive 384 | 93.8 | 31,855 | 339 | 0.785 |
| | | langchain_recursive 384 | 101.5 | 31,855 | 314 | 0.767 |
| Held-out | Docling | method1_tree T384 | 214.7 | 63,545 | 296 | 0.752 |
| | | recursive 384 | 194.1 | 63,552 | 327 | 0.701 |
| | | langchain_recursive 384 | 204.8 | 63,549 | 310 | 0.710 |
| | pdfplumber | method1_tree T384 | 173.1 | 56,179 | 325 | 0.772 |
| | | recursive 384 | 162.9 | 56,179 | 345 | 0.736 |
| | | langchain_recursive 384 | 180.6 | 56,179 | 311 | 0.749 |

Index tokens are the same for all three chunkers (no overlap, no prefix). **method1_tree does not reduce chunk
count**: it makes 6–11% more chunks than recursive. Its gain is recall, not storage. Per-document values were not
saved by P4.

**LLM tokens.** Source: spec note "LLM chunker cost (2026-11-19)". Gemini tokens from the run records P2-P2-KN03-20261103-13,
-14 and -15 ✅ (summed from their cost stages; the chunk files of all 25 tuning documents name these runs), with index
tokens and recall from P4-LOCAL-20261105-1 ✅ (`data/results/p4/P4-LOCAL-20261105-1_full_setups.csv`). Totals over 25
tuning documents; per document over the 19 scored ones. Paid credits 0.

| Setting | Parser | Input tokens | Output tokens | LLM tokens / doc | Index tokens / doc | Recall |
|---|---|---|---|---|---|---|
| llm_regex_run1 | Docling | 271,032 | 964 | 10,744 | 35,788 | 0.607 |
| llm_regex_run2 | Docling | 271,032 | 826 | 10,740 | 35,788 | 0.629 |
| llm_regex_run3 | Docling | 271,032 | 835 | 10,740 | 35,788 | 0.621 |
| llm_regex_run1 | pdfplumber | 274,997 | 1,104 | 10,891 | 31,855 | 0.656 |
| llm_regex_run2 | pdfplumber | 274,997 | 1,136 | 10,893 | 31,855 | 0.651 |
| llm_regex_run3 | pdfplumber | 274,997 | 1,043 | 10,893 | 31,855 | 0.648 |

Index tokens are the same for all no-overlap chunkers, so the LLM tokens are the only cost difference. By the spec
v1.1 cost formula (index + LLM tokens), llm_regex costs about 30% more per document on Docling and 34% more on
pdfplumber, with recall among the lowest (all six runs are among the 22 lowest of the 100 full-grid setups). Every other tested setup uses no LLM.

### 8.2 Retriever: BM25-only and dense-only (primary 26 setups, Recall@1,250)

p4_analyse's own functions on P3-LOCAL-20261105-4 (tuning) and P3-FINAL-20261106-1 (held-out); the hybrid rows
reproduce P4-LOCAL-20261105-1 and P4-FINAL-20261106-1 exactly. The tuning primary scope is computed here for the
first time.

| Split | Retriever | Best single | Recall | Tied | pdfplumber method1_tree T384 | Gap [95%] | Rule |
|---|---|---|---|---|---|---|---|
| Held-out | hybrid | pdfplumber / method1_tree_T384 | 0.772 | 15 | best | −0.007 [−0.045, 0.023] | NO-GO |
| Held-out | BM25 | pdfplumber / langchain_recursive_256 | 0.779 | 15 | 0.756, tied | −0.029 [−0.079, 0.013] | NO-GO |
| Held-out | dense | pdfplumber / method1_tree_T384 | 0.775 | 14 | best | −0.003 [−0.074, 0.055] | NO-GO |
| Tuning | hybrid | docling / langchain_recursive_256 | 0.802 | 20 | 0.783, tied | −0.001 [−0.032, 0.030] | NO-GO |
| Tuning | BM25 | docling / langchain_recursive_256 | 0.804 | 15 | 0.756, tied | −0.005 [−0.037, 0.033] | NO-GO |
| Tuning | dense | pdfplumber / langchain_recursive_256 | 0.783 | 9 | 0.775, tied | −0.015 [−0.048, 0.016] | NO-GO |

The RQ1 conclusion does not depend on the retriever. The best single changes only under BM25. The hybrid winner of
each split stays tied with the best under every retriever. On the full and original grids no gap interval is above 0.

### 8.3 Pre-registration timeline (IST)

Commit times from git; push times from GitHub's activity API (only pushes and the branch creation on main; no force
push, so the published history was never rewritten). Run times from the run records' `created_at`.

| Event | Commit / run | Committed | First pushed |
|---|---|---|---|
| Spec v1 | 607d29c | 10-26 21:57:51 | 10-26 21:58:16 |
| Spec v1.1 (chunker pool, oracle, gap) | de4aff3 | 11-01 18:49:27 | 18:49:30 |
| v1.1: method 1 defined before any retrieval result | a4c30f7 | 11-02 17:03:35 | 17:03:38 |
| Spec v1.2: method 1 rules A1–A11 | 4584c8f | 11-04 12:05:37 | 12:05:40 |
| Rules A5b, A12 | 5503874 | 11-04 12:34:40 | 12:34:43 |
| Amendment A13 (line blocks) | f92ba8c | 11-04 23:30:30 | 23:30:33 |
| Amendment: S14 floor, S10 tie rule | a89b9ff | 11-05 11:03:12 | 11:03:14 |
| RQ5 added (after P3) | e59c69c | 11-05 11:15:51 | 11:15:54 |
| **scorer_v1 frozen** | 448173c | 11-05 11:21:57 | 11:22:00 |
| Grid extension after the first official run | 6032033 | 11-05 12:09:04 | 12:09:07 |
| Method 1 v1.2 (A9 on the whole prefix) | 93d7e16 | 11-05 17:12:21 | 17:12:24 |
| P4 v2 (tuning) | a781ff7 | 11-05 23:19:35 | 23:19:38 |
| **Held-out plan frozen** | 305da55 | 11-05 23:44:12 | **23:44:15** |
| Held-out extraction / chunking | P1-LOCAL-20261106-1 / P2-P4-KN01-* | runs 11-06 00:30 / from 00:44 | — |
| Held-out gold | a2c87c6 | 11-06 14:13:08 | 14:13:11 |
| **`--final` scoring** | P3-FINAL-20261106-1 | run 11-06 14:27:20 | — |
| Held-out analysis | P4-FINAL-20261106-1 | run 11-06 15:29:07 | — |
| Held-out result | 0d42cd0 | 11-06 15:37:49 | 15:37:52 |
| RQ5(a) design frozen | 8116310 | 11-08 10:36:05 | 10:36:09 |
| AQ design frozen | 479a55c | 11-10 12:11:12 | 12:11:15 |
| AQ code (answers on 11-10, see 8.5) | e5a924a | 11-10 12:17:35 | 12:17:37 |
| Correction (MP-DocVQA answers) | 3d5407e | 11-11 23:11:20 | 23:11:23 |
| AQ result | a6278ca | 11-12 15:57:42 | 15:58:06 |
| Held-out gold-drop and size-by-source reports (`--final`, no run record) | 5a6b52d | 11-12 18:02:31 | 18:02:35 |
| Errata | 3b9ecd6 / 56bd9ae | 11-12 22:55:13 / 11-14 14:41:01 | 22:55:16 / 14:41:05 |
| `--final` reproduction runs (by the author) | P3-SIZESRC-20261114-2 / P3-GOLDDROP-20261114-2 | runs 11-14 13:36 / 13:41 | — |

### 8.4 Datasets

Licences checked on each dataset's official page (2026-11-14; ViDoRe V3 and MMLongBench-Doc on 2026-12-17).

| Dataset | Source | Licence | How the questions were made |
|---|---|---|---|
| CUAD v1 | The Atticus Project (HF theatticusproject/cuad) | CC BY 4.0 | Contracts labelled by hand for 41 clause types |
| QASPER | AllenAI (HF allenai/qasper) | CC BY 4.0 | NLP practitioners wrote questions from title and abstract; others answered with evidence |
| OHR-Bench v2 | opendatalab/OHR-Bench | CC BY 4.0 (questions); PDFs under their own licences | GPT-4o generated from page ground truth; rule, LLM and manual filtering (arXiv 2412.02592) |
| UniDoc-Bench | Salesforce/UniDoc-Bench | **CC BY-NC 4.0** | GPT-4.1 generated, Gemini-2.5-Pro grounding check, 3 human annotators with expert adjudication (arXiv 2510.03663) |
| FinanceBench | PatronusAI/financebench | **CC BY-NC 4.0** (annotations); PDFs are public SEC filings | Written by financial-analyst annotators (arXiv 2311.11944) |
| MP-DocVQA | rubentito/mp-docvqa (read from lmms-lab/MP-DocVQA) | MIT at the source; the lmms-lab copy states none | Reused from SP-DocVQA |
| Indian regulatory (GOLDEN_200) | github.com/shubham-61291/pre_generation_rag_retrieval_benchmark (commit 654c512); arXiv 2609.31660 | Apache-2.0 (repository); PDFs are Government of India documents, no licence stated | LLM-generated against verbatim evidence, 10% manual spot-check, deduplicated, no inter-annotator agreement |
| ViDoRe V3 (held-out set 2: HR, Industrial, Pharmaceuticals) | HF vidore/vidore_v3_hr, vidore_v3_industrial, vidore_v3_pharmaceuticals | CC BY 4.0 (annotations, qrels, metadata; dataset cards); documents under their publishers' licences (public domain, CC BY 4.0 or Distribution Statement A; spec v1.2 :1323-1324), given per document in `documents_metadata["license"]` | Dataset card: queries are either written by humans or made by a synthetic-data (LLM) pipeline (field `query_generator`: "human" or "sdg"; `query_generation_pipeline` names the pipeline); each query has human-verified relevant pages and human bounding boxes; the `answer` field is "merged from human annotations using an LLM". The share of human vs synthetic queries in our 286 eligible queries is not counted here. Gold here: the boxes of each query's score-2 pages (spec v1.2, "Held-out set 2: ViDoRe V3") |
| MMLongBench-Doc (RQ6) | HF yubo2333/MMLongBench-Doc; github.com/mayubo2333/MMLongBench-Doc | **CC BY-NC 4.0** (data; GitHub README badge; the dataset card states none); code Apache-2.0 by badge, but the README notice says "The data and code are intended and licensed for research use only" | GitHub README: questions "either curated from existing datasets or newly-annotated by expert-level annotators"; 22.5% are designed to be unanswerable. Used here: text and/or table questions and all unanswerable ones (spec v1.2 :1828) |
| CUAD v1, RQ6 mixed set | as CUAD v1 | CC BY 4.0 | 50 contracts not used elsewhere, 30% of pages replaced by images with no text layer, 3 questions per contract by the agent test 4 sampling rule (spec v1.2 :1828) |

- The two CC BY-NC sources allow research use; files derived from them keep the attribution and non-commercial
  terms. One such file is tracked: data/results/aq/sample.csv holds one FinanceBench question and its reference.
  Several tracked files hold question, reference, answer or document text from other sources; NOTICE.md lists them by
  source, with the licence of each and "unknown" where none is stated (the OHR-Bench, Indian and MP-DocVQA documents
  themselves). data/results/aq/answers.jsonl (model answers) is checksummed but not distributed. The project's own
  code is under the MIT License (LICENSE, added 2026-11-18); it does not cover the third-party data and text, which
  keep their sources' terms (NOTICE.md). (This corrects the earlier "The repository has no licence of its own".)
- **GOLDEN_200 provenance gaps:** the generating LLM, prompt and date; who spot-checked which questions and with what
  result; the corpus manifest (source URLs, retrieval dates, PDF hashes) the README describes; any licence for the four
  PDFs; any release tag or DOI. The Indian questions are LLM-generated, lightly checked gold.

### 8.5 Compute

From 650 run records. Hours are wall-clock time of recorded stages, not core-hours or measured GPU use.

| | Study runs | Test runs |
|---|---|---|
| GPU hours (Kaggle T4) | **19.5** (P3 embedding 13.4, P1 extraction 3.1, P2 chunking 3.1) | 0.35 |
| CPU hours | **10.8** (Kaggle CPU 5.3, laptop 5.5) | 0.64 |
| Gemini calls, LLM chunkers | 360 (4.0 M input tokens) | 0 |
| Gemini calls, AQ answers | 640 in run records (P6-LOCAL-20261110-1…3), 2,301 answers in total | 0 |
| Gemini calls, agent answers | 86 | 0 |
| LlamaParse | 1,711 credits (P1-LOCAL-20261028-*) | 0 |

- ⚠️ Not in any run record:
  - The Qwen3-8B judge: 2,301 judgements on Kaggle, GPU time unknown.
  - 1,661 AQ answers. They were made on 2026-11-10 before P6-1 started, by the unpaced code at e5a924a. Its runs
    most likely stopped on rate-limit errors before writing a record; no log survives.
- The P6 runs record `uncommitted_changes: true` (pacing added). Prompt, model (gemini-3.5-flash-lite), temperature 0,
  budget, setups and context building are identical across both code versions.
- The 500-call daily limit applies per API key. On 11-10 the author switched to further free-tier keys after keys hit
  the limit.

**All run records to 17 Dec 2026** (fix list F14). Same stage rules as above (GPU hours: stages on a GPU; CPU hours:
the others; rules of `data/results/supplementary-20261114/tools/tables.py`, split by `created_at`), applied to every
record in `runs/` (406) and `runs/tests/` (510); recomputed 2026-12-20 from the run records, not a locked file. The 14 Nov column has 271 records, 3
more than the table above (P4 records written later that day); its hours are the same.

| | Study, to 14 Nov | Study, 15 Nov-17 Dec | Test runs, all |
|---|---|---|---|
| Run records | 271 | 135 | 510 |
| GPU hours (Kaggle T4) | 19.5 | **9.0** (agent: RQ6 and agent test 4 index and contexts 4.4; P3 embedding: held-out 2, extension, second embedder 3.6; P1 0.6; P2 0.3) | 0.35 |
| CPU hours | 10.8 | **5.3** (laptop) | 2.7 |
| Gemini calls, LLM chunkers | 360 | 0 | 0 |
| Gemini calls, AQ answers in run records | 640 | 0 | 0 |
| Gemini answer calls in agent sessions (agent test 4, RQ6, closed-book, memory check) | (86, counted as above) | 1,894 in run records (1,793 answers + 101 failed calls, 100 of them the 401 run A-LOCAL-20261213-7); plus 342 tool answers of A-LOCAL-20261208-19, whose record was never closed | 61 (59 answers + 2 failed) |
| qwen2.5:3b answer calls (agent test 4) | 0 | 100 | 4 |
| Claude Haiku 5.5 batches: input / output tokens, cost | 0 | 11.39 M / 0.63 M, USD 0.73 | 0.11 M / 0.01 M, USD 0.01 |
| LlamaParse credits | 1,711 | 0 | 0 |

- ⚠️ Not in any run record: the 342 RQ6 tool answers of A-LOCAL-20261208-19 (status "running"; 668 − 27 − 299, from
  data/rq6/tool/answers_gemini-3.5-flash-lite.jsonl) and the calls of the unfinished A-LOCAL-20261213-6; the Qwen3-8B judge's GPU time; 200 of the 300 qwen2.5:3b answers (§12); the 1,661 AQ
  answers above. Gemini answer tokens are in the answer files, not in the run records.
- Hours are wall-clock time of recorded stages; an agent answer session records no stages, so its pacing waits are
  not in the hours.

### 8.6 Robustness: tuning results without the Indian documents

Source: `scripts/robust_no_indian.py` (spec notes "Robustness: tuning results without the Indian documents" and
"Robustness without the Indian documents, held-out"), hybrid, Recall@1,250, existing scores only.
- Tuning: P4-NOINDIAN-20261114-1 ✅ (clean re-run P4-NOINDIAN-20261208-1, identical) on P3-LOCAL-20261105-4. The three Indian documents are 3 of 19 tuning documents
  but 570 of 860 questions; results average documents first. The rows with all documents reproduce 8.2 exactly.
- Held-out: P4-FINAL-NOINDIAN-20261114-1 ✅ (clean re-run P4-FINAL-NOINDIAN-20261208-1, identical) on P3-FINAL-20261106-1 (run by the author's request with `--final`),
  leaving out indian_d2_ccs_conduct_rules (171 of 530 questions). The rows with all documents reproduce
  P4-FINAL-20261106-1 exactly.

| Split, scope | All documents: best single, recall | Tied | Gap [95%] | Without Indian: best single, recall | Tied | Gap [95%] |
|---|---|---|---|---|---|---|
| Tuning, primary (26) | docling / langchain_recursive_256, 0.802 | 20 | −0.001 [−0.032, 0.030] | docling / langchain_recursive_512, 0.791 | 15 | −0.014 [−0.044, 0.014] |
| Tuning, full (100) | docling / langchain_recursive_256, 0.802 | 32 | −0.015 [−0.046, 0.016] | docling / langchain_recursive_512, 0.791 | 24 | −0.034 [−0.066, −0.003] |
| Tuning, original (44) | docling / langchain_recursive_512, 0.801 | 7 | −0.034 [−0.066, −0.003] | docling / langchain_recursive_512, 0.791 | 5 | −0.055 [−0.086, −0.025] |
| **Held-out, primary (26)** | pdfplumber / method1_tree_T384, 0.772 | 15 | −0.007 [−0.045, 0.023] | pdfplumber / method1_tree_T384, 0.758 | 17 | −0.007 [−0.047, 0.028] |
| Held-out, full (98) | pdfplumber / method1_tree_T256_prefix, 0.773 | 23 | −0.056 [−0.108, −0.010] | pdfplumber / method1_tree_T256_prefix, 0.761 | 26 | −0.070 [−0.127, −0.022] |
| Held-out, original (42) | docling / sentence_5, 0.756 | 17 | −0.042 [−0.084, 0.002] | docling / sentence_5, 0.749 | 12 | −0.050 [−0.094, −0.006] |

Documents and questions: tuning 19 / 860 with, 16 / 290 without; held-out 17 / 530 with, 16 / 359 without.

- RQ1: NO-GO in every scope, on both splits, with and without the Indian documents. On tuning,
  langchain_recursive_256 drops to 3rd and stays tied. On held-out, the best single is unchanged and the main gap is
  the same (−0.007); the tuning winner docling / langchain_recursive_256 stays rank 20 and tied. Without the Indian
  documents per-document choice looks worse, not better.
- RQ2 on held-out was not rerun: it needs the chunk files, and the RQ5(b) tuned size is chosen on tuning only.
- RQ2: the pooled size-recall correlation stays negative for both parsers at every budget (rho −0.92 to −0.97 with,
  −0.87 to −0.95 without); best sizes 215–404 vs 216–402 tokens. The RQ5(b) tuned size is the same in all 8
  family-parser pairs, so RQ5(b) is unaffected. The per-source rows for CUAD and OHR-Bench cannot change.

### 8.7 GOLDEN_200 question validity (tuning, batch 1 only)

Source: spec notes "GOLDEN_200 validity check (tuning only)" and "GOLDEN_200 validity check stopped after batch 1".
⚠️ No run record (reporting step, no LLM call). Labels by the author in `data/results/golden_check/labels.csv`
(unchanged); the report output is in `report.txt` there. Valid means the question is clear and the gold evidence
really answers it. 20 random questions per document (seed 42), about 600 characters of Docling context shown.

| Document | Labelled | Invalid | Invalid rate [Wilson 95%] | Unsure | Invalid or unsure [Wilson 95%] |
|---|---|---|---|---|---|
| indian_d1 | 20 | 3 | 0.150 [0.052, 0.360] | 8 | 0.550 [0.342, 0.742] |
| indian_d3_fundamental_rules | 20 | 9 | 0.450 [0.258, 0.658] | 0 | 0.450 [0.258, 0.658] |
| indian_d4_rti_act | 20 | 8 | 0.400 [0.219, 0.613] | 0 | 0.400 [0.219, 0.613] |
| **Overall** | 60 | **20** | **0.333 [0.227, 0.459]** | 8, 0.133 [0.069, 0.242] | 0.467 [0.346, 0.591] |

- **Deviation:** the author stopped the check after batch 1, having judged the questions poor on reading. The
  expansion rule fixed before labelling (due for all three documents, 3 or more invalid of 20) and the reason
  review added after batch 1 were not carried out.
- Limits: one rater; short context (the only note, on one invalid question, says the shown text was not enough), so
  the rate does not separate question defects from context length; held-out indian_d2 was not checked.
- Section 8.6 shows that the RQ1 and RQ2 conclusions hold without the Indian documents.

## 9. Extension: planned chunkers built after the main study

Source: spec note "Extension result (2026-11-19)". P4-EXT-20261119-2 on scores P3-EXT-KN01-20261118-2 plus
P3-LOCAL-20261105-4. **Tuning only**; the extension does not use the held-out set. Hybrid, Recall@1,250, seed 42,
2,000 resamples. The first run, P4-EXT-20261119-1, is kept as a test (`data/results/ext/tests/`).

**New setups against the tuning best single** (docling/langchain_recursive_256; Holm over the 6). ✅ Checked against
`data/results/ext/P4-EXT-20261119-2_versus_reference.csv`.

| Setup | Recall | New − best [95%] | Holm p | Without Indian: new − best [95%] | Holm p |
|---|---|---|---|---|---|
| Docling paragraph_group | 0.791 | −0.010 [−0.059, 0.044], tied | 0.710 | −0.003 [−0.061, 0.056], tied | 0.940 |
| Docling dynamic_token | 0.745 | −0.055 [−0.108, −0.003] | 0.082 | −0.044 [−0.106, 0.015], tied | 0.268 |
| pdfplumber dynamic_token | 0.717 | −0.086 [−0.170, −0.011] | 0.075 | −0.087 [−0.180, 0.004], tied | 0.174 |
| Docling docling_hybrid | 0.719 | −0.081 [−0.122, −0.039] | < 0.01 | −0.075 [−0.124, −0.028] | 0.008 |
| Docling section_table | 0.653 | −0.148 [−0.208, −0.078] | < 0.01 | −0.127 [−0.197, −0.051] | < 0.01 |
| pdfplumber section_table | 0.618 | −0.184 [−0.253, −0.119] | < 0.01 | −0.158 [−0.228, −0.092] | < 0.01 |

None beats the best. dynamic_token is lower, but not significant after Holm.

**RQ1 with 32 setups.** ✅ Checked against `data/results/ext/P4-EXT-20261119-2_rq1.csv`. The original primary result
(26 setups, 0.802, gap −0.001 [−0.032, 0.030]) was reproduced exactly first.

| Scope | Best single | Gap [95%] | Decision |
|---|---|---|---|
| 32 setups, all documents (19 documents, 860 questions) | docling/langchain_recursive_256, 0.802 (22 tied) | +0.001 [−0.039, 0.042] | **NO-GO** |
| 32 setups, without Indian (16 documents, 290 questions) | docling/langchain_recursive_512, 0.791 (16 tied) | −0.016 [−0.048, 0.014] | **NO-GO** |

**Table questions** (107 OHR-Bench questions, Docling, 9 documents; descriptive). ✅ Checked against
`P4-EXT-20261119-2_table_questions.csv` and `_table_pairs.csv`: method1_tree T512 0.860, T384 0.810, dynamic_token
0.779, section_table 0.716. Only section_table − T512 excludes 0: −0.145 [−0.280, −0.008].

**Diagnostics: no bugs.** ⚠️ No run record (read-only, as the supplementary analyses). ✅ Numbers checked against
`data/results/ext/diagnostics/`.
- paragraph_group, dynamic_token (both parsers) and pdfplumber section_table sit on the RQ2 size–recall curve, so
  their results follow from chunk size (`size_curve.csv`).
- Docling section_table sits below the curve: −0.095 at measured size, −0.086 at token-weighted size (post-hoc).
  It has 5,363 one-row chunks (5,171 under 100 tokens). Row chunks are 1,329 of the 2,538 chunks ranked above the
  gold chunk on its 211 far-below questions (post-hoc; `rules_summary.csv`, `posthoc_above_gold_summary.csv`).
- **docling_hybrid caveat:** what was scored is HybridChunker plus our span mapping. 1,383 of 3,400 HybridChunker
  chunks could not be located in the frozen extraction (1,246 of them tables serialised differently), and their text
  was joined to neighbouring chunks. The result reflects the mapping as much as the chunker; it is not a test of
  HybridChunker as used directly (`rules_summary.csv`, `posthoc_unlocated_summary.csv`).
- Post-hoc (added after the first results, `posthoc_*.csv`): token-weighted sizes, causes of unlocated HybridChunker
  chunks, and what ranks above the gold chunk.
- Known edge cases, reported, not fixed:
  - dynamic_token: 1 D5 cut by tokens, and 1 chunk under 128 tokens before a table.
  - section_table: no prefix cap. One 1,056-token header prefix takes 84% of one question's budget; the largest
    prefix share is 88%.
  - the \x9f limitation.

No frozen result or decision changes.

## 10. Robustness: second embedder (nomic)

Source: spec note "Robustness embedder result (2026-11-20)". P4-ROB-20261120-1 on scores P3-ROB-KN01-20261119-2
(nomic-ai/nomic-embed-text-v1.5, revision e9b6763, Kaggle T4) and P3-LOCAL-20261105-4 (bge-m3, recomputed on the
same setups). **Tuning only**. Main questions (QASPER excluded), seed 42. The dense ranking is the only change;
chunks, gold, BM25, the bge-m3 tokenizer as ruler and scorer_v1 are unchanged; hybrid = BM25 + dense, RRF k = 60.
✅ Every number checked against `data/results/rob/P4-ROB-20261120-1_*.csv`.

**Verdicts: all 16 hold** (`_verdicts.csv`; "holds" as fixed in the design: RQ1 NO-GO, RQ2 Spearman < 0 at every
budget, RQ3 signs as with bge-m3).

| Conclusion | Variant | Embedder | Verdict | Detail |
|---|---|---|---|---|
| RQ1 NO-GO (hybrid) | all tuning | bge-m3 | holds | gap +0.002 [−0.030, 0.035] |
| RQ1 NO-GO (dense) | all tuning | bge-m3 | holds | gap −0.015 [−0.046, 0.015] |
| RQ2 Spearman < 0 at every budget | all tuning | bge-m3 | holds | 6 of 6 negative |
| RQ3 signs (R@1,250 > 0, R@5 < 0, Lift@5 > 0) | all tuning | bge-m3 | holds | 24 of 24 as expected |
| RQ1 NO-GO (hybrid) | all tuning | nomic | holds | gap −0.000 [−0.036, 0.034] |
| RQ1 NO-GO (dense) | all tuning | nomic | holds | gap −0.012 [−0.056, 0.036] |
| RQ2 Spearman < 0 at every budget | all tuning | nomic | holds | 6 of 6 negative |
| RQ3 signs (R@1,250 > 0, R@5 < 0, Lift@5 > 0) | all tuning | nomic | holds | 24 of 24 as expected |
| RQ1 NO-GO (hybrid) | without Indian | bge-m3 | holds | gap −0.016 [−0.048, 0.013] |
| RQ1 NO-GO (dense) | without Indian | bge-m3 | holds | gap −0.026 [−0.063, 0.008] |
| RQ2 Spearman < 0 at every budget | without Indian | bge-m3 | holds | 6 of 6 negative |
| RQ3 signs (R@1,250 > 0, R@5 < 0, Lift@5 > 0) | without Indian | bge-m3 | holds | 24 of 24 as expected |
| RQ1 NO-GO (hybrid) | without Indian | nomic | holds | gap −0.020 [−0.056, 0.017] |
| RQ1 NO-GO (dense) | without Indian | nomic | holds | gap −0.022 [−0.074, 0.035] |
| RQ2 Spearman < 0 at every budget | without Indian | nomic | holds | 6 of 6 negative |
| RQ3 signs (R@1,250 > 0, R@5 < 0, Lift@5 > 0) | without Indian | nomic | holds | 24 of 24 as expected |

**RQ1** (26 primary setups, Recall@1,250; 19 documents / 860 questions, without Indian 16 / 290; `_rq1.csv`).

| Embedder | Variant | Retriever | Best single, recall | Tied | Oracle | Gap [95%] | Rule |
|---|---|---|---|---|---|---|---|
| nomic | all tuning | hybrid | docling / langchain_recursive_384, 0.809 | 17 | 0.808 | −0.000 [−0.036, 0.034] | NO-GO |
| nomic | all tuning | dense | docling / recursive_256, 0.758 | 11 | 0.747 | −0.012 [−0.056, 0.036] | NO-GO |
| nomic | without Indian | hybrid | docling / langchain_recursive_384, 0.809 | 10 | 0.788 | −0.020 [−0.056, 0.017] | NO-GO |
| nomic | without Indian | dense | docling / recursive_256, 0.745 | 12 | 0.723 | −0.022 [−0.074, 0.035] | NO-GO |
| bge-m3 | all tuning | hybrid | docling / langchain_recursive_256, 0.802 | 21 | 0.804 | +0.002 [−0.030, 0.035] | NO-GO |
| bge-m3 | all tuning | dense | pdfplumber / langchain_recursive_256, 0.783 | 9 | 0.768 | −0.015 [−0.046, 0.015] | NO-GO |
| bge-m3 | without Indian | hybrid | docling / langchain_recursive_512, 0.791 | 15 | 0.774 | −0.016 [−0.048, 0.013] | NO-GO |
| bge-m3 | without Indian | dense | pdfplumber / langchain_recursive_256, 0.763 | 12 | 0.737 | −0.026 [−0.063, 0.008] | NO-GO |

The bge-m3 RQ1 row is recomputed in a fresh random stream (the primary scope run alone), so its oracle and gap
differ slightly from P4-NOINDIAN-20261114-1 (same best single, same decision); the bge-m3 RQ3 tests reproduce the
stored results exactly. (Reference, primary scope in P4-NOINDIAN-20261114-1: hybrid oracle 0.801, gap −0.001
[−0.032, 0.030], 20 tied; without Indian oracle 0.777, gap −0.014 [−0.044, 0.014], 15 tied; see 8.2 and 8.6. The
bge-m3 dense rows match 8.2 in best single and tied count.)

**RQ2** (pooled Spearman of measured size against hybrid recall, per parser and budget 750 / 1,250 / 2,000, over the
34 embedded setups, 17 per parser; `_rq2.csv`). bge-m3 is recomputed on the same 34 setups, so it differs from the
full-grid values in 8.6.

| Embedder | Variant | Spearman range (6 values) | Per parser | Best sizes (tokens) |
|---|---|---|---|---|
| nomic | all tuning | −0.951 to −0.804 | docling −0.887 to −0.804; pdfplumber −0.951 to −0.934 | 215–305 |
| nomic | without Indian | −0.941 to −0.752 | docling −0.836 to −0.752; pdfplumber −0.941 to −0.904 | 216–304 |
| bge-m3 | all tuning | −0.946 to −0.738 | docling −0.946 to −0.738; pdfplumber −0.924 to −0.863 | 215–404 |
| bge-m3 | without Indian | −0.890 to −0.642 | docling −0.875 to −0.642; pdfplumber −0.890 to −0.784 | 216–402 |

**RQ3** (size 256 − 1,024 for the four size-swept families × 2 parsers, hybrid; Holm over the 24 per embedder and
variant; 19 documents, without Indian 16; `_rq3.csv`). Ranges of the difference over the 8 family-parser pairs:

| Embedder | Variant | Recall@1,250 | Recall@5 | Lift@5 | Signs as expected | Holm p > 0.05 |
|---|---|---|---|---|---|---|
| nomic | all tuning | +0.101 to +0.268 | −0.099 to −0.062 | +0.101 to +0.165 | 24 of 24 | 0 (max 0.040) |
| nomic | without Indian | +0.092 to +0.258 | −0.114 to −0.071 | +0.111 to +0.179 | 24 of 24 | 3 (max 0.066) |
| bge-m3 | all tuning | +0.113 to +0.203 | −0.137 to −0.088 | +0.106 to +0.150 | 24 of 24 | 0 (max 0.036) |
| bge-m3 | without Indian | +0.095 to +0.186 | −0.156 to −0.104 | +0.117 to +0.159 | 24 of 24 | 5 (max 0.069) |

Without the Indian documents some comparisons have Holm p above 0.05: for bge-m3, 5 of the 8 Lift@5 comparisons
(0.055–0.069); for nomic, 3 comparisons, all Docling (langchain_recursive Recall@5, method1_tree Recall@1,250 and
method1_tree Lift@5, each 0.066). Their 95% intervals all exclude 0. The "holds" rule is about signs, as fixed in
the design, so these do not change a verdict; they are reported, not hidden.

RQ1, RQ2 and RQ3 hold with nomic as the dense embedder, with and without the Indian documents. Nothing replaces
the bge-m3 results; no frozen result or decision changes.

## 11. Held-out set 2 (replication, ViDoRe V3)

Source: spec note "Held-out set 2: step 4 results (2026-11-24)". Scores P3-H2-20261124-1 (drop-rule primary), -2
(drop-rule sensitivity), -3 (certain-only); p4_analyse P4-H2-20261124-1 to -3; h2_analyse P4-H2-20261124-4 to -7.
53 documents, 286 queries, box-level gold; hybrid, Recall@1,250, 13 primary setups per parser. ☑️ run record.

| Set | Docs / questions | Best single, recall | Oracle | Gap [95%] | Rule |
|---|---|---|---|---|---|
| Held-out 1 | 17 / 530 | pdfplumber / method1_tree_T384, 0.772 | 0.765 | −0.007 [−0.045, 0.023] | NO-GO |
| H2 primary | 52 / 229 | docling / method1_tree_T256, 0.836 | 0.792 | −0.045 [−0.096, 0.002] | NO-GO |
| H2 sensitivity | 52 / 240 | docling / method1_tree_T256, 0.838 | 0.789 | −0.049 [−0.101, −0.001] | NO-GO |
| H2 certain-only | 29 / 95 | docling / langchain_recursive_256, 0.916 | 0.895 | −0.021 [−0.058, 0.018] | NO-GO |
| Pooled (secondary) | 69 / 759 | oracle − tuning winner | | −0.014 [−0.059, 0.030] | NO-GO |

- The pooled gap (split-half oracle minus the tuning winner) is not the per-set gap (oracle minus the best single).
- Tuning winner applied unchanged: rank 2, 3 and 1 on held-out 2 (0.828, 0.826, 0.916), tied with the best;
  rank 20 on held-out 1.
- Exclusion (7 questions on 11 HR pages): −0.042 [−0.093, 0.006] with, −0.053 [−0.105, −0.005] without; NO-GO.
- RQ2 (per parser and budget): all 18 Spearmans negative (holds); at 2,000, 5 of the 6 intervals include 0. Primary
  docling −0.885 / −0.830 / −0.148, pdfplumber −0.714 / −0.599 / −0.231 (750 / 1,250 / 2,000).
- Dropped documents: 1 (primary, sensitivity), 23 (certain-only).

## 12. Agent test 4: LLM comparison (reference only, not in paper 1)

Source: spec notes "Agent test 4: LLM comparison" (2026-11-23) and the two 2026-11-24 notes; `llm_summary.json`.
300 questions (150 digital, 150 scanned), budget 1,250, same contexts for both models. ⚠️ Gemini has a run record
(A-LOCAL-20261123-2); qwen2.5:3b has one for 100 of 300 answers (A-LOCAL-20261123-3); 200 have none (disclosed).

| | Gemini 3.5 Flash-Lite | qwen2.5:3b |
|---|---|---|
| F1 digital / scanned | 0.276 / 0.397 | 0.158 / 0.224 |
| Answer contained digital / scanned | 0.173 / 0.473 | 0.080 / 0.413 |
| "not found" digital / scanned | 0.500 / 0.420 | 0.667 / 0.320 |
| Median input / output tokens | 1,215.5 / 3 | 1,248 / 14 |
| Median answer seconds | 4.617 (includes pacing wait) | 27.952 |

- Context contained: digital 0.54, scanned 0.64. F1 difference Gemini − qwen: digital +0.117 [0.070, 0.167],
  scanned +0.173 [0.116, 0.235], Holm p < 0.001. No step-A or step-B failures.
- Gemini times include the 4.3 s pacing wait and are not comparable with qwen's.

## 13. Agent test 4: runs 1 and 2, Gemini only (descriptive)

Source: spec notes "Agent test 4 (scaled)" (2026-11-20) and "Agent test 4, run 2" (26 Nov and 7 Dec 2026); the
locked summaries `data/agent_test4/llm_summary.json` (run 1, Gemini part only) and
`data/agent_test4/run2_langchain_recursive_size256_overlap0_noprefix/llm_summary.json` (run 2), both in
`docs/paper_checksums_v1.4.txt`. A test of the tool, not a research claim; no test between the runs was specified.
Same 100 unseen documents (50 digital, 50 scanned), 300 questions, thorough mode (Docling), hybrid retrieval at
1,250 tokens, gemini-3.5-flash-lite with the same prompt and 4.3 s pacing. The qwen2.5:3b comparison (§12) stays out
of paper 1.

| | Run 1: method1_tree T384 | Run 2: LangChain recursive 256 (tool default) |
|---|---|---|
| Run records | A-LOCAL-20261123-1 (contexts), -2 (answers) | A-LOCAL-20261127-1 (index), -2 (contexts), -3 and A-LOCAL-20261207-1 (answers) |
| Gold contained in context, digital / scanned | 0.54 / 0.64 | 0.58 / 0.633 |
| Token F1, digital / scanned | 0.276 / 0.397 | 0.294 / 0.394 |
| Answer contained, digital / scanned | 0.173 / 0.473 | 0.200 / 0.447 |
| "not found", digital / scanned | 0.500 / 0.420 | 0.440 / 0.433 |
| Median input / output tokens | 1,215.5 / 3 | 1,214 / 3 |
| Median answer seconds [IQR] | 4.617 [3.793, 6.454] | 4.299 [4.035, 4.551] |
| Step A / step B failures | 0 / 0 | 0 / 0 |

- ⚠️ The two `llm_summary.json` files are written by a report step with no run record. The run records above cover
  the contexts and answers they are computed from, and the files are locked by SHA-256.
- Run 1's outputs were not hashed when written; they were locked on 7 Dec 2026 (spec note of that date).
- Run 2's answers came in two sessions, 27 Nov (180 of 300, stopped on Gemini's per-minute limit) and 7 Dec. The
  10-day gap is disclosed because a hosted model can change behind the same name.
- Answer seconds include the pacing wait. By token count, no run 1 answer reached the 256-token cap (longest 252).
  Run 1 stored no finish reasons.

## 14. RQ6: the tool versus library defaults on unseen PDFs (agent run 3, post hoc)

Source: spec v1.2 "RQ6 test, agent run 3" (:1827) and notes (u) to (ee); reported runs A-LOCAL-20261209-4
(measures), -5 (analyse) and -6 (Haiku summary) at commit eef352a, byte-identical to A-LOCAL-20261208-24 to -26;
locked in `docs/paper_checksums_v1.5.txt`. ✅ checked against `data/rq6/A-LOCAL-20261209-5_analysis_comparisons.csv`,
`..._analysis.json` and `data/haiku/A-LOCAL-20261209-6_haiku_summary.json`. Budget 1,250 tokens, hybrid retrieval.
Tool: the agent's choice (LangChain recursive 256 on pdfplumber, Docling for pages without a text layer); baseline:
LangChain defaults. MMLongBench-Doc (126 documents) and 50 CUAD contracts with 30% of pages turned into images
("mixed"). Document bootstrap, 2,000 resamples; Gemini comparisons Holm-corrected, Haiku outside the Holm family.

Retrieval, document means of all setups:

| Setup | Evidence page hit (MMLongBench, 94 docs / 282 q) | Word for word (MMLongBench) | Gold contained (mixed, 50 / 150) |
|---|---|---|---|
| tool | 0.826 | 0.756 | 0.553 |
| baseline | 0.589 | 0.756 | 0.233 |
| top_method1_tree | 0.844 | 0.857 | 0.533 |
| top_recursive | 0.881 | 0.817 | 0.507 |
| top_fixed_token | 0.811 | 0.822 | 0.480 |

Tool minus baseline [95%], Holm p:

| Set, measure | Docs / questions | Gemini 3.5 Flash-Lite | Claude Haiku 5.5 (outside Holm, p) |
|---|---|---|---|
| MMLongBench, evidence page hit | 94 / 282 | +0.237 [0.155, 0.333], < 0.01 | — |
| MMLongBench, word for word | 56 / 112 | −0.001 [−0.084, 0.073], 1.000 | — |
| mixed, gold contained | 50 / 150 | +0.320 [0.240, 0.407], < 0.01 | — |
| MMLongBench answerable, F1 | 95 / 286 (Haiku 287) | +0.064 [0.022, 0.111], < 0.01 | +0.060 [0.021, 0.104], 0.003 |
| MMLongBench answerable, answer contained | 95 / 286 (287) | +0.065 [0.003, 0.131], 0.108 | +0.098 [0.017, 0.178], 0.022 |
| MMLongBench answerable, not found | 95 / 286 (287) | −0.096 [−0.175, −0.019], 0.060 | −0.180 [−0.263, −0.096], < 0.001 |
| MMLongBench unanswerable, not found | 107 / 231 | −0.003 [−0.036, 0.031], 1.000 | −0.001 [−0.064, 0.058], 0.955 |
| mixed, F1 | 50 / 150 | +0.148 [0.108, 0.190], < 0.01 | +0.057 [0.035, 0.079], < 0.001 |
| mixed, answer contained | 50 / 150 | +0.120 [0.067, 0.173], < 0.01 | +0.080 [0.020, 0.153], 0.010 |
| mixed, not found | 50 / 150 | −0.333 [−0.407, −0.260], < 0.01 | −0.220 [−0.300, −0.147], < 0.001 |

- Failures: none in the tool's contexts and answers; the baseline has 1 Gemini answer failure and 107 contexts
  replaced by a re-run (clarification (y)). Gemini answers stopped at the 256-token cap: 4 of 668 (tool), 4 of 667
  (baseline).
- Haiku p values are shown as the summary gives them (0.0 shown as < 0.001).

## 15. Phase 3: post hoc analyses (notes (ff), (gg), (hh); memory check (kk) 13 and (ll))

Source: spec notes (ff) to (ll); reported runs listed in note (ii) item 2; outputs locked in
`docs/paper_checksums_v1.7.txt` (the memory check in `docs/paper_checksums_v1.8.txt`). ✅ checked against the output files named.
All post hoc and descriptive, outside every Holm family.

**1. RQ1 with 20 seeds** (P4-MC-20261213-1): seed 42 reproduces 27 of 27 locked analyses. No seed gives GO in any of
the 29 scopes (27 locked, 2 added). Gaps across scopes and seeds: −0.057 to +0.040. Tuning, all documents, primary
choice set: locked −0.001, with random ties +0.003 to +0.011. Added scopes, oracle minus the tuning winner: held-out 1
+0.035 to +0.040, held-out 2 −0.029 to −0.020.

**2. Size of gain ruled out** (P4-BOUND-20261213-1), primary choice set, upper end of the 95% interval / minimum
detectable effect: held-out 1 0.023 / 0.049; held-out 2 drop rule 0.002 / 0.070, sensitivity −0.001 / 0.071,
certain-only 0.018 / 0.055; tuning 0.030 / 0.045.

**3. RQ1 at 750 and 2,000 tokens** (side tables P4-H2-20261213-7 and -13; tuning winner re-chosen at each budget:
D/LangChain recursive 256 at 750, P/LangChain recursive 256 at 2,000):

| Budget, set | Docs / questions | Best single, recall | Oracle | Gap [95%] | Rule | Tuning winner recall (rank) |
|---|---|---|---|---|---|---|
| 750, held-out 1 | 17 / 530 | P/method1_tree T384, 0.722 | 0.691 | −0.032 [−0.106, 0.028] | NO-GO | 0.664 (8) |
| 750, H2 drop rule | 52 / 229 | D/method1_tree T256, 0.743 | 0.707 | −0.035 [−0.082, 0.017] | NO-GO | does not fit at 750 |
| 750, H2 sensitivity | 52 / 240 | D/method1_tree T256, 0.750 | 0.728 | −0.022 [−0.073, 0.036] | NO-GO | does not fit at 750 |
| 750, H2 certain-only | 29 / 95 | D/fixed_token 256, 0.804 | 0.818 | +0.014 [−0.007, 0.038] | NO-GO | does not fit at 750 |
| 2,000, held-out 1 | 17 / 530 | P/method1_tree T256, 0.867 | 0.874 | +0.007 [−0.028, 0.038] | NO-GO | 0.824 (2) |
| 2,000, H2 drop rule | 52 / 229 | D/method1_tree T512, 0.895 | 0.869 | −0.026 [−0.065, 0.005] | NO-GO | 0.877 (12) |
| 2,000, H2 sensitivity | 52 / 240 | D/method1_tree T512, 0.887 | 0.853 | −0.034 [−0.078, 0.000] | NO-GO | 0.869 (12) |
| 2,000, H2 certain-only | 29 / 95 | D/LangChain recursive 256, 0.949 | 0.927 | −0.022 [−0.037, −0.008] | NO-GO | 0.870 (20) |

- Pooled (secondary): not computable at 750 (the tuning winner does not fit in held-out 2, note (gg) 1); at 2,000
  −0.008 [−0.035, 0.015], NO-GO (P4-H2-20261213-15).
- HR-page exclusion: 750 −0.032 [−0.079, 0.023] with, −0.001 [−0.049, 0.047] without (P4-H2-20261213-8); 2,000
  −0.028 [−0.068, 0.006] with, −0.028 [−0.068, 0.005] without (-14); NO-GO in all four.
- Ranks are those of the side tables (`rank` then `int()`; fix list F32).

**4. RQ1's oracle on the RQ6 PDFs** (A-LOCAL-20261213-2; 4 setups with the same parsed text):

| Measure, gap | Docs / questions | Gap [95%], seed 42 | Gain detected: seed 42 / of 20 seeds |
|---|---|---|---|
| Evidence page hit, oracle − tool | 94 / 282 | +0.013 [−0.001, 0.028] | no / 9 |
| Evidence page hit, oracle − best single (top_recursive) | 94 / 282 | −0.021 [−0.036, −0.007] | no / 0 |
| Gold contained, oracle − tool (= best single) | 50 / 150 | −0.029 [−0.051, −0.006] | no / 0 |

**5. RQ6 by document type** (A-LOCAL-20261213-3): documents with no text layer (MMLongBench 26, mixed 3), routed to
Docling with some text (13, 47), kept on pdfplumber (87, 0). Gemini, tool minus baseline: evidence page hit +0.917
[0.771, 1.000] (no text layer, 16 documents), −0.025 [−0.300, 0.275] (Docling, some text, 10), +0.116 [0.049, 0.186]
(pdfplumber, 68); gold contained on mixed +0.889 [0.667, 1.000] (no text layer, 3) and +0.284 [0.213, 0.362]
(Docling, 47). On pdfplumber documents tool and baseline share the parser; Gemini F1 there +0.004 [−0.023, 0.034].

**7. Note (l), third group** (A-LOCAL-20261213-4, reproducing A-LOCAL-20261209-5 for the two earlier groups): 35
mixed questions whose gold location could not be determined: gold contained tool 0.394, baseline 0.000, difference
+0.394 [0.212, 0.568] (22 documents).

**6. Duplicate document** (note (ff) 6): the two guidebook files never enter the same comparison; nothing recomputed.

**8. Closed-book check** (A-LOCAL-20261216-2; sample A-LOCAL-20261213-5, 100 questions; Gemini, empty context):
every answer was "not found" (F1 0.000 MMLongBench answerable, 0.005 mixed). The same questions with the tool's
context: F1 0.156 and 0.240; baseline 0.191 and 0.117. The 107 existing empty-context answers: Gemini 107 "not
found"; Haiku 101 "not found" and 6 declining in other words. The prompt tells the model to answer only from the
context, so this shows instruction-following, not the absence of memorised knowledge.

**Memory check** (note (kk) 13; answers A-LOCAL-20261217-1, analysis A-LOCAL-20261217-2, re-run at a clean commit
A-LOCAL-20261217-3 with byte-identical outputs, note (ll); ✅ checked against
`data/rq6/posthoc/A-LOCAL-20261217-3_memory.csv` and `_memory_rows.csv`; locked in `docs/paper_checksums_v1.8.txt`, F08): same 100 questions, own knowledge allowed, the document's
file name given. Document means:

| Set | Docs / questions | F1 | Answer contained | Not found | Tool F1 / baseline F1 |
|---|---|---|---|---|---|
| MMLongBench answerable | 32 / 46 | 0.000 | 0.000 | 0.909 | 0.156 / 0.191 |
| mixed | 23 / 25 | 0.080 | 0.000 | 0.652 | 0.240 / 0.117 |
| MMLongBench unanswerable | 27 / 29 | — | — | 0.889 ("not found" rate) | — |

- On the 29 unanswerable questions Gemini answered 3 instead of "not found" (document mean 11.1%).
- Hex-named MMLongBench documents (11 documents, 19 questions): not found 0.875 (answerable, 8 documents / 15
  questions) and 0.750 (unanswerable, 4 / 4); descriptive names: 0.921 and 0.913.

## Spec corrections

The spec's Errata (2026-11-12) corrects:
- "Holm p < 0.001" to "Holm p < 0.01" for RQ5(b) and AQ;
- the 2026-11-06 claim that rti_act_en duplicates tuning D4 (different file by SHA-256 and page count);
- the 2026-11-10 RQ5(a) scanned numbers, by pointing to the 2026-11-11 correction.

The spec's Errata (2026-11-14) corrects the RQ5(a) digital sample size "307–308 questions" to "306–308"
(docling_table_mode_switched has 306 shared questions; found by the reproduction check).

The spec's Errata (2026-11-18) corrects the AQ held-out langchain_default line from +0.047 [0.001, 0.099] to
+0.048 [0.002, 0.099]: data/results/aq/analysis_held_out_vs_best.csv holds 0.0475 [0.0015, 0.099], rounded half up
to 3 decimals, as in the paper table. Holm p 0.176 and the conclusion are unchanged.

The spec's Errata (2026-11-18) also covers the repeated line "A document is picked at most once…" (spec v1.2 lines
21–22, 23–24 and 44–45): it is one rule, stated once, and the old lines stay as written.
