# Final audit S4: published checklists, licences and secrets

- Date: 2026-12-17. Repository state: HEAD 2d3805b (main), working tree clean apart from untracked docs/audit/report_S1.md and report_S2.md.
- Auditor's scope: report only. No tracked file was changed, nothing was committed, no `--final` run, no LLM call.
  No document, question or gold text and no API key is quoted in this report.
- Sources checked directly: spec/spec_v1.md, spec_v1.1.md, spec_v1.2.md (all 2,031 lines), git history (282 commits),
  run records in runs/ (403 study, 510 test), pdfs/*.csv (metadata columns), requirements.txt, pyproject.toml,
  notebooks/kaggle/*.ipynb, NOTICE.md, .gitignore, `git ls-files`, docs/paper_checksums_v1.5/v1.7.txt,
  src/chunk, src/parse, src/eval/stats.py, paper_ieee/generated/*.tex. Earlier audit reports S1/S2 were not read.
- Sealing: no file of a held-out document was opened. Aggregate result tables only (RQ6 closed-book summary, whose
  documents are not in pdfs/split.csv). Checksum checks hash files; they do not display them.

---

## 1. Reproducibility (ML Reproducibility Checklist; ACL C-items)

### R1. Settings and how each was chosen — PASS

| Setting | Value | How chosen | Source |
|---|---|---|---|
| Tokenizer (the ruler) | bge-m3 rev 5617a9f, no special tokens, no truncation | fixed a priori | spec_v1.md:17-27 |
| Budgets | 750 / 1,250 (main) / 2,000 | fixed a priori; RQ1 run at 750 and 2,000 only post hoc (note ff 3) | spec_v1.md:33; spec_v1.2.md:2005 |
| Fit rule at 750 | only setups whose largest chunk is at most 750 tokens | spec v1; applied per scoring run; consequence decided after seeing 750 outputs (note gg) | spec_v1.md:35; spec_v1.2.md:2013-2015 |
| Post-processing | merge under 100, re-split over 1,024 (row chunks of section_table exempt) | a priori; exemption by amendment before scores | spec_v1.md:34; spec_v1.2.md:922-926 |
| Chunk sizes | 256-1,024 in steps of 128 (4 families), 512 + overlap 0/8/32/64, sentence 3/5/8 | v1/v1.1 grid; extended after the first tuning run (labelled) | spec_v1.2.md:115-123 |
| Primary RQ1 choice set | 13 settings x 2 parsers = 26 | chosen from tuning results, frozen before held-out | spec_v1.2.md:162-172 |
| Tuning winner | docling/langchain_recursive_size256_overlap0_noprefix | top mean on tuning (P4-LOCAL-20261105-1) | spec_v1.2.md:164, 1610 |
| Prefix cap | 10% of T | "fixed design setting" | spec_v1.2.md:66 |
| Retrieval | BM25 (k1 1.5, b 0.75), bge-m3 dense, hybrid RRF k = 60 | a priori | src/eval/score.py:16; spec_v1.2.md:767 |
| Tie rule / best single | paired document bootstrap, interval contains 0 = tie; survivors' top mean = best single | amended 2026-11-05 before any RQ1 result | spec_v1.2.md:95-97, 144-147 |
| Oracle | split-half cross-fitting, 200 splits | amended after the tuning dev run | spec_v1.2.md:148-150 |
| GO rule | lower end of the 95% gap interval above 0 | frozen before opening held-out | spec_v1.2.md:167-168 |
| Drop-rule threshold (H2 gold) | 0.604 word coverage | fitted on a 50-row review sample (P1-R07) | configs/gold_drop_rule.json; commit 9296bf9 |
| AQ sample | 20% of each PDF's questions, at least 1 | a priori | spec_v1.2.md:273 |
| Answer budget | 1,250 tokens, hybrid | a priori | spec_v1.2.md:278 |
| Seeds | 42 everywhere (bootstrap, samples, draws); RQ1 Monte Carlo 20 seeds | constant SEED = 42 | src/eval/stats.py:5; spec_v1.2.md:2003 |

Note: chunk sizes are targets; 11-16% of langchain_recursive 256 chunks exceed 256 tokens after the shared merge
step (note gg 2). The paper's grid table (paper_ieee/generated/grid.tex) lists settings but not how each was chosen.

### R2. Seeds stated — PASS
Seed 42 is a module constant (src/eval/stats.py:5) and is used by every sampling script found; no other fixed seed
was found by `grep default_rng|random_state` apart from seed-42 uses. RQ1 seed sensitivity (20 seeds) was run post hoc
(P4-MC-20261213-1).

### R3. One run versus several — FAIL
- Spec v1 (spec_v1.md:86) says: "Repeats: Code-only chunkers: 1 run; LLM-using parts: 2 to 3 runs."
- Several runs: llm_regex chunker only (3 runs, P2-P2-KN03-20261103-13/-14/-15).
- One run: everything deterministic (chunking, embedding, scoring, all bootstrap analyses); and every LLM-answer
  measure: RQ4 Gemini answers (one pass, temperature 0), agent test 4 runs 1 and 2 (Gemini; qwen2.5:3b once), RQ6
  Gemini answers, RQ6 Haiku answers (one batch, no temperature sent, so not deterministic; spec (p)), closed-book
  (one run after a failed attempt), Qwen3-8B judge.
- No spec note says that the 2-3 repeats were dropped for answer LLMs. Undisclosed deviation (see Section 5).

### R4. Error bars defined — PASS
95% percentile interval of a document-level (clustered) bootstrap, 2,000 resamples, seed 42, the same resamples for
every setup (paired) (src/eval/stats.py:2-19). Two-sided p = min(1, 2 min(P(d <= 0), P(d >= 0))), Holm on unrounded
values (spec_v1.2.md:1842). Spearman correlations over 7 setups (RQ4) are reported without a test (:799-800).
Held-out-2 pooled interval is stratified by set (:1434).

### R5. Compute per stage — FAIL
- RESULTS.md 8.5 and paper_ieee/generated/a5_compute.tex cover run records up to 2026-11-14 only (19.5 GPU h Kaggle T4,
  10.8 CPU h; wall-clock, not measured GPU use).
- Not summarised anywhere: held-out 2 Docling extraction (P1-H2-KN01-20261122-1, 2,238 s, T4) and embedding
  (P3-H2-KN02-20261123-1, 7,899 s, T4), EXT-KN01, ROB-KN01, AT4-KN01, the RQ6 Kaggle run (T4 x2, A-LOCAL-20261208-1
  to -16), laptop RQ6 steps, budget-sweep clean re-run (5,786 s CPU), Gemini calls of agent test 4 / RQ6 /
  closed-book, Haiku batch tokens (5,884 + 107 requests).
- Qwen3-8B judge GPU time: unknown (no run record). 1,661 of 2,301 RQ4 answers have no run record (disclosed).

### R6. Laptop package versions — PASS
requirements.txt: every line pinned with `==` (0 unpinned lines); pyproject.toml pins core dependencies, Docling
extra `docling==2.143.0`. Laptop run records since 2026-11-12 carry `environment.packages` (128 records).
Python 3.14.4. docs/environment.md documents `.venv-docling` differences.

### R7. Kaggle package versions — FAIL
- 189 Kaggle run records before the manifest change carry no `packages` block; only 12 + 16 later records do (16 with a
  full pip freeze, the RQ6 run). Only one Kaggle pip freeze is tracked (data/external/kaggle_out/EXT-KN01/); the
  others are under the git-ignored data/.
- Kaggle torch differs from the laptop (2.11.0+cu130 in RQ6 records vs 2.15.0 pinned). CUDA and driver versions are
  not recorded anywhere (docs/environment.md:62-66 says so).
- Install cells: 17 of 22 notebooks pin `docling==2.143.0`; p1-kn02 and p1-kn04 contain an unpinned pip line
  (P1-KN04 is the one Docling 2.144.0 record; its output was superseded by P1-KN06 per docs/environment.md:17-20).

### R8. Docling version — PASS
2.143.0 in every extraction used for results (docs/environment.md:15-20; RQ6 records `packages.docling` 2.143.0).
Settings: do_ocr true, table structure true, full-page OCR false, OcrAutoOptions, table mode ACCURATE
(paper_ieee/generated/docling_settings.tex; P1-RQ5-KN01-20261109-3).

### R9. Docling model weights — FAIL
Not recorded for any Docling run before 2026-12-09, including RQ6 on Kaggle (spec note dd 2). The RQ6 parsed texts are
locked by hash (checksums v1.6), which fixes the outputs but not the weights.

### R10. pdfplumber — PASS
0.11.10 in requirements.txt, environment.md and every `packages` block (laptop and Kaggle).

### R11. bge-m3 — PASS
BAAI/bge-m3 revision 5617a9f61b028005a4858fdac845db406aefb181, float32, normalised, max length 8,192, dim 1,024, in
every embedding record checked (e.g. A-LOCAL-20261208-1 `stack.embedder`).

### R12. Gemini 3.5 Flash-Lite settings — FAIL
- Agent test 4, RQ6, closed-book: recorded in full: model `gemini-3.5-flash-lite`, temperature 0, max_output_tokens
  256, thinking_level MINIMAL (thinking off refused with 400), pacing 4.286 s, key alias (A-LOCAL-20261216-1,
  A-LOCAL-20261123-2).
- RQ4 (P6-LOCAL-20261110-*) and llm_regex records hold only provider, model, SDK and `temperature_requested: 0`. The
  code at 3d5407e (src/chunk/llm.py:31-32) sends `GenerateContentConfig(temperature=0)` only: no output cap and no
  thinking setting, i.e. the model's default thinking.
- Spec note (u) says "Gemini keeps 256 as in agent test 4 and RQ4" (spec_v1.2.md:1853). For RQ4 this is not what the
  code did. The Haiku-vs-Gemini RQ4 comparison therefore compares different Gemini settings than RQ6.
- No snapshot: `model_version` in the answer files equals the alias (668 of 668 in data/rq6/baseline). The 10-day gap
  in agent test 4 run 2 is disclosed (spec_v1.2.md:1823).

### R13. Claude Haiku 5.5 settings — PASS
Recorded in A-LOCAL-20261208-15 and -22 `stack.params`: model `claude-haiku-5-5`, max_tokens 1,024 (raised from 256 by
note (u)), thinking disabled, effort low, no temperature; batch ids recorded; 5,884 succeeded, 0 errored
(A-LOCAL-20261208-16). `model_version` per answer is the alias (668 of 668), not a dated snapshot. anthropic SDK 2.17.0.

### R14. Qwen3-8B judge — FAIL
Spec (spec_v1.2.md:302-304) says the "exact weights revision [is] recorded in the run output". In
data/results/aq/judgements.jsonl, `judge_revision` is the repository name `Qwen/Qwen3-8B` in 2,301 of 2,301 rows, not
a revision. No run record exists (docs/environment.md:56).

### R15. Other models — PASS
nomic-embed-text-v1.5 rev e9b6763 (P3-ROB-KN01-20261119-1); Qwen3-Embedding-0.6B rev 97b0c61 (semantic chunker);
stanza 1.15.0; langchain-text-splitters 1.1.3; adaptive-chunking commit ea87ce8; qwen2.5:3b manifest digest recorded
in A-LOCAL-20261123-3.

### R16. Locked outputs verify — PASS
`sha256sum -c` on the 148 hash lines of docs/paper_checksums_v1.7.txt: all OK. docs/paper_checksums_v1.5.txt (lines
not naming gold or held-out files): all OK.

---

## 2. Data documentation (ACL B-items)

Counts are from pdfs/split.csv, pdfs/catalog.csv, the spec and run records. "Language" is blank in catalog.csv for
117 of 119 rows; English comes from the spec scope (spec_v1.md:91) and the ViDoRe eligibility rule (:1325).

| Dataset | Source | Licence / allowed use | Domains | Docs (set) | Questions | How questions and gold were made | Personal data |
|---|---|---|---|---|---|---|---|
| CUAD v1 | HF theatticusproject/cuad | CC BY 4.0 | legal contracts | 6 tuning, 3 held-out 1, 50 AT4, 50 RQ6 mixed | AT4 150; RQ6 150 | by hand, 41 clause types (RESULTS 8.4) | contracts name companies and signatories; 11 "Parties" questions with gold in data/agent_test4/questions.csv, 2 in data/results/aq/sample.csv (tracked) |
| QASPER | HF allenai/qasper | CC BY 4.0 | NLP papers | 3 tuning, 3 held-out 1 | excluded from main questions | human questions and evidence | author names in papers (not tracked) |
| OHR-Bench v2 | HF opendatalab/OHR-Bench | questions CC BY 4.0; PDFs per document, partly unknown | academic, administration, finance, law, manual, news, textbook | 10 tuning, 12 held-out 1 | in tuning 860 / held-out 530 | GPT-4o generated, then rule, LLM and manual filtering (RESULTS 8.4) | not assessed |
| UniDoc-Bench | HF Salesforce/UniDoc-Bench | CC BY-NC 4.0 (research, non-commercial) | 8 domains | 3 tuning, 9 held-out | page-level only, never scored | GPT-4.1 generated, Gemini-2.5-Pro check, 3 annotators (catalog licence field; RESULTS 8.4) | not assessed |
| FinanceBench | HF PatronusAI/financebench | annotations CC BY-NC 4.0; PDFs SEC filings | finance | 1 held-out (OOD) | 7, 1 kept | financial-analyst annotators | not assessed |
| MP-DocVQA | lmms-lab copy of rubentito/mp-docvqa | MIT at source; copy states none; images unknown | scanned industry documents | 10 scanned_rq5, 50 AT4 | 110; AT4 150 | reused SP-DocVQA human questions | scanned documents may hold names (not assessed) |
| Indian GOLDEN_200 | GitHub repo commit 654c512 | Apache-2.0 repo; PDFs unknown | regulations | 3 tuning, 1 held-out 1 | 570 of 860 tuning main questions | LLM-generated, 10% spot-check; own check: 20/60 invalid, 8/60 unsure (spec :671-674) | public rules |
| ViDoRe V3 | HF vidore/vidore_v3_{hr,industrial,pharmaceuticals} | annotations CC BY 4.0; documents public domain / CC BY 4.0 / Distribution A | HR, industrial, pharma | 53 held-out 2 | 286 eligible, 229 in the primary common set | **not documented in the repository** | not assessed |
| MMLongBench-Doc | per spec note (RQ6) | CC BY-NC 4.0, research only, not redistributed (spec :1828) | mixed long documents | 126 (RQ6) | 518 (287 answerable text/table, 231 unanswerable) | **not documented in the repository** | not assessed |
| Own Hindi pair | Government of India | public documents | regulation | 2 held_out_hindi | none (not evaluated) | n/a | none |

### D1. CUAD — FAIL
Source, licence, counts and question origin documented. No statement on personal data anywhere (NOTICE.md, RESULTS.md,
paper_ieee/sections/*.tex: no hit for "personal" or "privacy"), although tracked files hold CUAD "Parties" gold.
spec/paper_build_spec.md:124 lists personal data as a required statement.

### D2. QASPER — PASS
### D3. OHR-Bench v2 — PASS (LLM-generated questions documented; PDF licences "unknown" disclosed in NOTICE.md).
### D4. UniDoc-Bench — PASS (non-commercial licence and LLM generation documented; never scored; no text tracked).
### D5. FinanceBench — PASS (one tracked question carries the NC terms, NOTICE.md:13).
### D6. MP-DocVQA — PASS (licence ambiguity disclosed; scanned answer-list bug and correction documented).
### D7. Indian GOLDEN_200 — PASS (LLM-generated and provenance gaps disclosed; own validity check reported, stopped after batch 1 as a disclosed deviation).

### D8. ViDoRe V3 — FAIL
Licence, eligibility, counts and gold rule are documented (spec :1319-1345; NOTICE.md:16). How its queries were
written (human or LLM-generated) is not stated in RESULTS.md 8.4 (table lists 7 datasets, no ViDoRe), NOTICE.md or the
spec. Not checked against the ViDoRe V3 paper in this audit.

### D9. MMLongBench-Doc — FAIL
Licence and allowed use appear only in spec note "RQ6 test" (:1828). Absent from NOTICE.md and RESULTS.md 8.4; how the
questions were made is not documented. No MMLongBench text is tracked (docs/rq6_manifest.json holds repo, revision,
file names, hashes and question-list paths; RQ6 run records hold prompts, parser reasons and error messages only).

### D10. Own Hindi pair — PASS (not evaluated; scope note :408-412).

---

## 3. Leakage sheet per RQ (Kapoor & Narayanan)

### L1. RQ1 held-out 1: shared documents between selection and evaluation — PASS (with disclosed contact)
Splits are fixed in pdfs/split.csv; scripts refuse non-tuning documents without `--final`. Disclosed contacts with
held-out documents before scoring: tree structure of 12 of 13 H1 documents seen while writing tree rules R17-R22
(spec :7-10); D2 parser output viewed and a CPU timing test of the semantic chunker on D2 (spec_v1.1.md last lines;
commit ed45e45). RQ6 documents: no hash match with any other set (note cc 2); a byte-identical CUAD/OHR pair was
excluded before drawing (note i).

### L2. RQ1 rules chosen after seeing data — PASS
Tie rule, oracle, cost tie-break amended after the tuning dev run, before held-out (spec :138-153), labelled.
`--settings` added after held-out scoring only names the pre-registered set (:195-196), labelled.

### L3. Best single chosen and scored on the same data — PASS (disclosed)
Per design, the held-out best single is selected and scored on held-out questions while the oracle is cross-fitted;
this biases the gap downward (towards NO-GO). Stated in paper_ieee/sections/discussion.tex:5-7. The tuning winner
applied unchanged is also reported.

### L4. RQ1 at 750 and 2,000 — PASS (labelled post hoc)
Run after the 1,250 results (note ff 3, "analysis run after the 1,250 results were known"); the "does not fit" reporting
rule was decided after the 750 outputs were seen (note gg, heading). Both labelled. The paper's deviations table still
says "not run" (Section 5).

### L5. Gold drop-rule threshold 0.604 — CANNOT CHECK
The threshold was fitted on 50 hand-reviewed placements in data/gold/review2_docling.csv (configs/gold_drop_rule.json).
scripts/p1_review_sheet.py:21-24 samples from all of spans_docling.jsonl with no split filter, and the gold matcher of
that time wrote held-out rows too (p1_gold_match.py at 4abd8e8, line 116: a `split` column, no filter). Whether
held-out 1 rows were among the 50 could not be checked without opening that file (sealing rule). Effect: the threshold
is not used for held-out 1 (certain-only gold since 6192058) but is the primary gold rule of held-out 2 (amendment of
2026-11-23); held-out 2 documents were drawn on 2026-11-20, so they cannot be in the sample.

### L6. RQ2 — PASS
Tuning RQ2 defined after tuning scores, labelled descriptive (:1739-1743); the confirmatory rule was fixed before any
held-out 2 score, its per-parser reading clarified before scores (:1647-1651).

### L7. RQ3 — PASS
Tuning only; grid extension after seeing tuning results labelled (:115-118); Holm family narrowed before running (:789).

### L8. RQ4 (answer quality) — PASS (labelled)
Third use of held-out 1 disclosed (:271); primary measures switched to token F1 / contained after the judge failed
(:307-311), with a non-blind second pass, all disclosed; judge-check size change disclosed (:705-732). Haiku re-answer of
held-out 1 (note t) is a fourth use, labelled post hoc.

### L9. RQ5 — PASS
RQ5(b) specified after held-out scores existed (disclosed :251); the tuned size is chosen on tuning only. RQ5(a) stage 2
(the second held-out use) never ran (no winning variant).

### L10. Held-out set 2 gold rule — PASS (labelled)
Primary gold switched from certain-only to the drop rule after seeing per-parser gold counts, before any chunk, vector
or score (:1487-1515); certain-only kept as sensitivity and reported.

### L11. RQ6 — PASS (labelled post hoc)
Status "post hoc in status, though fixed before running" (:1827); setup 3 list fixed from the locked tuning ranking
before the run (:1834 d); notes (aa)-(ee) and (ff) were written after results were seen and say so.

### L12. Questions or gold used by a chunker or parser — PASS
`grep -i "question|gold|spans_|data/gold"` over src/chunk/*.py and src/parse/*.py: no match. Spec v1.1: "Chunkers see
only the parsed document, never questions." llm_regex sees a document sample only. Method 1 rules were designed on
tuning documents D4/D3/D1; A13 came after dev scores on tuning and is labelled.

---

## 4. Model knowledge

### K1. Answer-based vs retrieval-based results — PASS
- Retrieval-based (no LLM in the measure): RQ1, RQ2, RQ3, RQ5, held-out set 2, extension, robustness embedder, RQ6
  evidence-page hit, word-for-word, mixed gold contained. LLM enters only as the llm_regex chunker (a document sample,
  no questions) and the embedder.
- Answer-based: RQ4 (Gemini; Qwen3-8B judge secondary), agent test 4 runs 1-2 (Gemini; qwen2.5:3b reference only),
  RQ6 token F1 / answer contained / not found (Gemini, Haiku robustness), closed-book.

### K2. Closed-book check run as specified (ff 8, hh, ii) — PASS
Sample A-LOCAL-20261213-5 (100 of 561 questions, stratified, seed 42). First attempt A-LOCAL-20261213-7: 100 of 100 calls
failed (401), not used (hh, committed 2026-12-16 14:27 UTC, before the re-run at 14:31 UTC). Answers A-LOCAL-20261216-1
(100 of 100), analysis A-LOCAL-20261216-2, locked in v1.7 (verified, R16). Result (aggregate table
data/rq6/posthoc/A-LOCAL-20261216-2_closed_book.csv):

| Set (questions, docs) | Closed-book F1 / contained / not found | Tool F1 / not found | Baseline F1 / not found |
|---|---|---|---|
| MMLongBench answerable (46, 32) | 0.000 / 0.000 / 1.000 | 0.156 / 0.528 | 0.191 / 0.460 |
| MMLongBench unanswerable (29, 27) | not found 1.000 | 0.963 | 0.926 |
| Mixed CUAD (25, 23) | 0.005 / 0.000 / 1.000 | 0.240 / 0.413 | 0.117 / 0.739 |

With no context, Gemini answered "not found" to every question, so its RQ6 answer scores are not explained by
answering from memory without context.

### K3. What the closed-book check can show — CANNOT CHECK
The prompt tells the model to answer only from the context or reply "not found" (spec :280). An empty-context
"not found" therefore shows that the model follows the instruction. It does not show that the model knows nothing,
and it does not show that memory plays no part when a partial context is given. The check covers Gemini on RQ6 only.
It does not cover Haiku, RQ4 (whose Gemini call had other settings, R12) or agent test 4. CUAD and many of the PDFs are
public and may be in the models' training data.

### K4. Embedder training overlap with the benchmarks — CANNOT CHECK
Whether bge-m3 or nomic-embed was trained on CUAD, QASPER or the other public sources is not recorded in the repository.
This touches the retrieval-based results through the dense and hybrid rankers. BM25-only results (RESULTS 8.2) give the
same NO-GO, so RQ1 does not depend on the dense ranker.

---

## 5. Pre-registration deviations from spec v1 (and v1.1)

Dates are first-commit dates of the spec note (`git log -S`). "Disclosed" = a dated spec note exists.

| # | Planned (spec v1 / v1.1) | Done | When (commit) | Why (from the note) | Effect on results | Disclosed |
|---|---|---|---|---|---|---|
| 1 | Tie: overlapping separate intervals; cheaper wins | paired-difference tie; cost breaks no ties; split-half oracle | 2026-11-05 a89b9ff, a781ff7 | no power, near-equal costs | defines RQ1 | yes |
| 2 | Floor test by separate intervals | paired rule; both results reported | 2026-11-05 a89b9ff | same as 1 | scorer sanity only | yes |
| 3 | Grid of v1/v1.1 | size grid 256-1,024 added after the first tuning run | 2026-11-05 6032033 | size strongest factor | widens choice set | yes |
| 4 | Method 1 rules A1-A11 | A13 after dev scores; A9 cap fixed (v1.2) | 2026-11-04 f92ba8c; 2026-11-05 93d7e16 | pdfplumber had no tree; prefix leak | prefix settings re-made | yes |
| 5 | RQ1-RQ4 only | RQ5 added after P3 | 2026-11-05 e59c69c | new question | new results | yes |
| 6 | Semantic in held-out | left out | 2026-11-06 eb17e46 | CUDA OOM | narrower held-out grid | yes |
| 7 | Hindi/bilingual track | not evaluated | 2026-11-12 3b9ecd6 | no question source | no multilingual claim | yes |
| 8 | AQ judge = answering model, 20 cases, revise once | Qwen3-8B; 40 cases; second non-blind pass; F1/contained primary | 2026-11-12 a6278ca | daily cap, self-grading; judge failed 80% | judge secondary only | yes |
| 9 | Paragraph, dynamic, section+table, HybridChunker in grid | built after the main study, tuning only | 2026-11-18 b8e2810 | not built, no reason at the time | extension result, RQ1 unchanged | yes |
| 10 | Cross-references (method 1 v2) | built, not scored | 2026-11-18 b8e2810 | wrong targets in hand check | none | yes |
| 11 | Robustness embedder nomic | run 2026-11-19/20 | 9347166 | planned, not run earlier | holds (16/16) | yes |
| 12 | Held-out set 2 | CUAD/OHR → PeerQA → ViDoRe V3 | 2026-11-20 99bb88c | no PDFs / login | replication set | yes |
| 13 | H2 gold: drop rule → certain-only → drop rule primary | after gold counts, before scores | 2026-11-23 b54b92c | parser lean of certain-only | H2 primary numbers | yes |
| 14 | RQ1 at 750 and 2,000 (secondary) | first "not run", then run post hoc | 2026-11-25 33d42b7; 2026-12-13 0ae352e, 80262cb | after 1,250 results | new post hoc results | yes in spec; **paper row outdated** |
| 15 | Gap captured, cost ratio | not computed | 2026-11-25 33d42b7 | NO-GO, no chooser | none | yes |
| 16 | Page / langchain_default reference loss | not reported for RQ1 | 2026-11-25 33d42b7 | — | none | yes |
| 17 | LlamaParse comparison | extracted, never scored | 2026-11-25 33d42b7 | — | none | yes |
| 18 | Backup embedders Cohere, Qwen3-Emb | not run | 2026-11-25 33d42b7 | nomic used instead | none | yes |
| 19 | Hit@B, Full@B, Hit@5/10 | computed, not analysed | 2026-11-25 33d42b7 | — | none | yes |
| 20 | Sarvam answer fallback | not built | 2026-11-25 33d42b7 | — | tool only | yes |
| 21 | Patram-Bench backup | not used | 2026-11-25 33d42b7 | not public | none | yes |
| 22 | — | RQ6 (agent run 3) with Haiku second model | 2026-12-07 0c1c4b8, 91429a5 | post hoc study | new results | yes |
| 23 | RQ6 single notebook (q) | split run (w); (w) written after the run had started (x) | 2026-12-08 f941224 | failure paths | baseline crash fixed, 107 contexts re-run (y) | yes |
| 24 | — | RQ1 Monte Carlo seed check | 2026-12-08 3c30d25 | code review | disclosure only | yes |
| 25 | **LLM-using parts: 2-3 runs** (spec_v1.md:86) | 1 run for every answer LLM | — | — | no run-to-run spread for any answer result | **no** |
| 26 | **Questions per PDF: one universal rule, proportional to length** (spec_v1.md:96) | all certain questions kept; no such rule found | — | — | documents weigh by question count only through document means | **no note found** |
| 27 | **Gemini 256-token cap "as in RQ4"** (note u, :1853) | RQ4 sent no cap and no thinking setting (src/chunk/llm.py:31-32 at 3d5407e) | 2026-12-07 9ca7bc4 | — | RQ4 vs RQ6/AT4 Gemini settings differ | **no (note is wrong)** |
| 28 | Judge revision recorded (:304) | repository name only | — | — | judge not exactly reproducible | **no** |

### DV1. Deviations up to 2026-11-25 in the paper's table — PASS
paper_ieee/generated/deviations.tex has 55 rows up to 2026-11-25, matching the spec notes above (rows 1-21).

### DV2. Deviations after 2026-11-25 in the paper — FAIL
deviations.tex stops at 2026-11-25. Missing: rows 14 (now run), 22-24, notes (y), (z), (aa)-(jj), agent test 4 run 2
(10-day gap), duplicate RQ6 document (cc 1), fourth use of held-out 1 (note t). The paper has no RQ6, Haiku or
closed-book text yet (grep: no hits in paper_ieee/sections or paper_conf/sections).

### DV3. Undisclosed deviations — FAIL
Rows 25-28.

### DV4. Analyses planned and not run — PASS (all documented)
Gap captured and cost ratio; page / langchain_default reference loss; LlamaParse scoring; Cohere and Qwen3 backup
embedders; Hit@B, Full@B, Hit@5, Hit@10 analyses; Sarvam fallback; Patram-Bench; Hindi track and the Hindi OCR CER
check (drafted, not run, :412); RQ5(a) stage 2 (conditional, no winner) and the replace_broken_text variant (option
absent); AQ guide revision and re-check on new cases; GOLDEN_200 expansion and reason review; cross-reference
comparison against overlap (part c); X12 precision check (partial labels only); agent test 4 qwen2.5:3b re-run in run 2;
the check whether Docling's Auto OCR selects RapidOCR (:386).

---

## 6. Licences, distribution and secrets

### LI1. NOTICE.md vs committed files — FAIL
- All tracked files holding source text that this audit found are listed in NOTICE.md: data/results/aq/sample.csv,
  judge_check.csv, data/external/mpdocvqa/selected_questions.json, runs/tests/test_p3_hand_check_20_cases.txt,
  data/agent_test4/*questions.csv, runs/tests/agent/A-LOCAL-20261113-{102,169,236,315}.json (columns checked; every
  other tracked data file holds numbers, ids or labels only).
- Missing rows: MMLongBench-Doc (CC BY-NC 4.0) and the RQ6 mixed-CUAD set (CUAD row does not name RQ6). No text of
  either is tracked, but the RQ6 manifest names their files and hashes.
- Inconsistency: NOTICE.md keeps data/results/aq/answers.jsonl out of distribution because the answers were written
  from documents of unknown licence, yet judge_check.csv (tracked) holds 40 such model answers (OHR-Bench, Indian).
  NOTICE.md lists it, but gives no reason why the rule does not apply.

### LI2. Nothing restricted committed — PASS
UniDoc-Bench: no text tracked. MMLongBench, ViDoRe, PeerQA: no text tracked. FinanceBench (CC BY-NC): one question and
reference in sample.csv, with the NC terms stated in NOTICE.md:13. No PDF, extraction, gold file, context or answer
file is tracked (`git ls-files data` checked; `/data/**` ignored, only result files re-included).

### LI3. .gitignore vs what is tracked — PASS
`git ls-files -ci --exclude-standard` lists the force-added files: result CSVs, aq/*, golden_check/*, one pip freeze,
two agent summaries, selected_questions.json and paper_conf build files. All are either numbers/ids or are in NOTICE.md.
The .gitignore comment "the 27 checksummed result files" is out of date: more result files are now re-included or
force-added.

### LI4. RESULTS.md licence and dataset sections current — FAIL
RESULTS.md 8.4 still says "The repository has no licence of its own" (LICENSE exists since 2026-11-18, spec :793-796).
Its dataset table has no ViDoRe V3 or MMLongBench-Doc row. Its status table says RQ6 is "not run yet" (RESULTS.md:47),
but RQ6 ran on 2026-12-08/09 and its results are locked in checksums v1.5.

### LI5. Secret scan, whole git history — PASS
- All 282 commits (`git rev-list --all`, tags included) searched with `git grep` for Google (`AIza…`), Anthropic
  (`sk-ant-`), Groq (`gsk_`), OpenAI-style `sk-`, Hugging Face (`hf_`), LlamaCloud (`llx-`), GitHub tokens, AWS
  `AKIA`, Slack tokens and private-key headers, text and binary: **0 hits**.
- Generic assignments (`api_key|secret|token|password = "<24+ chars>"`, Kaggle `"key": "<32 hex>"`): one file,
  tests/agent/test_ask_mode.py:134 (153 commits), a 26-character fixture value written to a temp key file in a test of
  providers.answer. It matches no provider key format and reads as a fake test value. Not a key.
- No file named .env, kaggle.json, *api_key*, *secret* or *credential* in any commit. 2 unreachable blobs: no key
  pattern. No stash.

### LI6. Secret scan, working tree — PASS
Same patterns over the working tree outside .git, .venv and .venv-docling, plus data/rq6, data/haiku, data/agent_test4
and data/results: 0 files. Run records store key aliases (e.g. "GEMINI_KEY_1"), not keys.

---

## Must-fix list

1. Add a spec note and a paper deviations row correcting note (u): RQ4 Gemini calls sent temperature 0 only (no output
   cap, default thinking), unlike agent test 4, RQ6 and closed-book (256 tokens, thinking MINIMAL). (R12, row 27)
2. Add a deviation note for spec v1's "LLM-using parts: 2 to 3 runs": every answer-LLM result is one run; Haiku answers
   are not deterministic. (R3, row 25)
3. Add a note on spec v1's "Questions per PDF" rule (not applied, or where it was decided). (row 26)
4. Correct the judge record: the spec says the Qwen3-8B weights revision was recorded; judgements.jsonl holds the
   repository name only. (R14, row 28)
5. Extend paper_ieee/generated/deviations.tex past 2026-11-25; change the "RQ1 at 750 and 2,000 not run" row. (DV2)
6. NOTICE.md: add MMLongBench-Doc (CC BY-NC 4.0, research only, not redistributed; no text tracked) and the RQ6
   mixed-CUAD use; explain why judge_check.csv answers are distributed while answers.jsonl is not. (LI1)
7. RESULTS.md: remove "no licence of its own", add ViDoRe V3 and MMLongBench-Doc to 8.4, update the RQ6 status, extend
   8.5 compute past 2026-11-14. (LI4, R5)
8. Author check under your own permission: whether any of the 50 rows of data/gold/review2_docling.csv (drop-rule
   threshold fit) come from held-out-1 documents; write the answer as a spec note. (L5)
9. Add a personal-data statement for CUAD (names of companies and signatories; tracked "Parties" gold). (D1)
10. State how ViDoRe V3 and MMLongBench-Doc questions were made. (D8, D9)

## Disclose list (exact wording proposed)

- "All LLM answer results (RQ4, agent test 4, RQ6, closed-book) come from a single run; spec v1 planned 2-3 runs for
  LLM-using parts. Gemini was called at temperature 0; Claude Haiku 5.5 accepts no temperature and its answers are not
  deterministic. No run-to-run variance is reported for any answer measure."
- "RQ4 Gemini answers were generated with temperature 0 and the model's default thinking and output length; agent
  test 4, RQ6 and the closed-book check used thinking level MINIMAL and a 256-token cap. Hosted models were called by
  alias (gemini-3.5-flash-lite, claude-haiku-5-5); no dated snapshot was available, and RQ6 Gemini answers span
  8-9 December 2026."
- "The closed-book check (100 RQ6 questions, Gemini, empty context) returned 'not found' for every question. Because the
  prompt tells the model to answer only from the context, this shows instruction-following, not the absence of
  memorised knowledge; it was not run for Claude Haiku 5.5, RQ4 or agent test 4."
- "Docling model weights, CUDA and GPU driver versions were not recorded for runs before 9 December 2026; Kaggle runs
  used torch 2.11.0+cu130 and the laptop torch 2.15.0. The Qwen3-8B judge was loaded without a recorded revision."
- "GPU hours are wall-clock times of recorded stages up to 14 November 2026; later Kaggle runs (held-out set 2,
  extension, second embedder, agent test 4, RQ6) add [X] GPU hours, and the judge's GPU time is unknown."
- "The best single setup is selected and scored on the same held-out questions, while the oracle is cross-fitted;
  this biases the gap towards NO-GO."
- "The drop-rule threshold (0.604) used for held-out set 2 gold was fitted in P1 on a 50-row review of uncertain
  placements drawn without a split filter [and included / did not include held-out-1 rows]."
- "CUAD contracts are public SEC filings and contain names of companies and of individual signatories; question and
  gold-answer files tracked in the repository include such names."
- "MMLongBench-Doc (CC BY-NC 4.0) was used for research only; its PDFs, questions and answers are not redistributed."
- Optional: 691 tracked run records contain the local user name and host name in paths and `environment.host`.

## Counts

| Section | PASS | FAIL | CANNOT CHECK |
|---|---|---|---|
| 1 Reproducibility (R1-R16) | 10 | 6 | 0 |
| 2 Data documentation (D1-D10) | 7 | 3 | 0 |
| 3 Leakage (L1-L12) | 11 | 0 | 1 |
| 4 Model knowledge (K1-K4) | 2 | 0 | 2 |
| 5 Deviations (DV1-DV4) | 2 | 2 | 0 |
| 6 Licences and secrets (LI1-LI6) | 4 | 2 | 0 |
| **Total (52 items)** | **36** | **13** | **3** |
