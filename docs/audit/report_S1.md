# Final audit S1: data and provenance

Auditor: Claude (Opus 5.5), 2026-12-16. Repo at HEAD 2d3805b, working tree clean before and after (this file is the only change). Times are IST. Sealed files were read for counts, hashes and recomputation only, as allowed for this session. Recomputations ran in a scratch copy made with `git archive HEAD`.

`spec` = spec/spec_v1.2.md. `cs` = docs/paper_checksums.txt, `cs_v1.x` = docs/paper_checksums_v1.x.txt.

## Summary

| Check | Result | Short reason |
|---|---|---|
| 1.1 Reported values equal their source files | **FAIL** | 1 wrong number (spec:2015); 1,704 of 2,637 numbers confirmed, 932 cannot be bound by script |
| 1.2 Headline analyses recompute from the locked score files | PASS | 75 of 75 recomputed files byte-identical to the locked ones (list in 1.2) |
| 1.3 Full chain for every source file | **FAIL** | 44 of 119 source files have a broken link (list in 1.3) |
| 1.4 Uncommitted runs covered by a clean re-run or a note | **FAIL** | 5 records rest on null-commit re-runs; P1-LOCAL-20261106-1 and A-LOCAL-20261207-2 have neither |
| 1.5 RESULTS.md is current | **FAIL** | says RQ6 is "not run yet" (RESULTS.md:47); no RQ6 or Phase 3 numbers |
| 1.6 Pre-registration timeline (RESULTS.md 8.3) | PASS | 51 of 51 commit, push and run times match git, GitHub activity and records |
| 2.1 `sha256sum -c` on every checksum file | **FAIL** | 6,461 of 6,462 OK; the one failure is documented |
| 2.2 Every file the results depend on is covered | **FAIL** | embeddings, extractions, held-out 2 queries and others are in no checksum file |
| 3.1 Notes committed before the runs that depend on them | **FAIL** | 8 runs or groups came first without a full disclosure of the order |
| 4.1 No document shared between the sets | PASS | 0 shared by SHA-256, 0 by name, 35 set pairs |
| 4.2 Document and question counts match the spec | PASS | table in 4.2 |
| 4.3 split.csv never changed an existing assignment | PASS | 0 changes over 5 versions |
| 4.4 Sealed reads all have a recorded permission | **FAIL** | early indian_d2 runs and the gold review have none |
| 4.5 Held-out data not used for any frozen choice | **FAIL** | the drop rule was fitted on 16 held-out rows |
| 5.1 Every cited run ID has a record | PASS | 140 of 140 |
| 5.2 Every step has a record | **FAIL** | list in 5.3 |
| 5.3 First-pass judge check (70%, kappa 0.48) | CANNOT CHECK | labels overwritten (disclosed spec:691) |
| 5.4 Whether `--final` was passed in each sealed run | CANNOT CHECK | most records do not store the flag |

**Checks: 6 PASS, 10 FAIL, 2 CANNOT CHECK.** Numbers: 1,704 PASS, 1 FAIL, 932 CANNOT CHECK.

I found no FAIL that changes a headline result: every analysis recomputed in 1.2 equals its locked output. What was not recomputed is listed there.

## 1. Provenance

### 1.1 Values

Method: a script took every numeric token in the result sections of RESULTS.md (lines 49-615, without 8.3 and 8.4) and in the spec result notes, and looked for it in the files that section names, at the printed precision. Run IDs, dates, line references and setting names were removed first. The full table is in Appendix B.

| Verdict | RESULTS.md | spec | Meaning |
|---|---|---|---|
| PASS (row) | 547 | 567 | found in a source row that also holds other numbers from the same line |
| PASS (recomputed) | 129 | 227 | total, range or count recomputed by the auditor from raw rows |
| PASS (value only) | 104 | 130 | the value is in the section's files, but no second number confirms the row |
| FAIL | 0 | 1 | spec:2015 |
| CANNOT CHECK | 238 | 694 | mostly small whole numbers, constants and design values; a few withdrawn or overwritten results |

Limits: "PASS (row)" is an automatic match and can, rarely, pick a wrong row. "CANNOT CHECK" means the script could not prove it, not that the number is wrong. Spec notes that hold only design or licences were not scanned, nor were spec_v1.md, spec_v1.1.md and agent_v1.md.

**FAIL, spec:2015** (note (gg) item 2): "max 518, plus the one 943-token chunk".
Command: maximum `token_count` per file in data/chunks/<parser>/langchain_recursive_size256_overlap0_noprefix/.
Output: Docling 943 (vidore_hr_posting_of_workers_ke0224850enn), **602 (vidore_industrial_to_00_5_15, a scored document)**, 462; pdfplumber 518, 493, 473. The same note says "Other size-256 chunkers: max 465"; I get 458, or 478 with the prefix counted. The 11-16% range is right (10.6% to 15.9%). The 602-token chunk fits a 750 budget, so no result changes.

Smaller points:
- RESULTS.md:589 gives the upper quartile as 6.454, spec:1709 as 6.455 (value 6.4545).
- RESULTS.md:72-75 and spec:260-268 do not say that the tuned LangChain size is **512 on Docling** (`tuned` column, data/results/rq5/P5-LOCAL-20261110-2_chunker.csv), while the RQ1 tuning winner is size 256.
- spec:1676 says HR and Industrial turn positive at 2,000. Industrial on pdfplumber is already positive at 1,250 (+0.066).

### 1.2 Recomputation

Command: the study's own scripts, run in the scratch copy on the locked P3 score files, then `cmp` with the locked outputs.

| Script | Locked run | Files | Output |
|---|---|---|---|
| p4_analyse | P4-LOCAL-20261105-1, P4-FINAL-20261106-1, P4-H2-20261124-1/-2/-3 | 42 | IDENTICAL |
| rq5_parser_compare, rq5_chunker_compare | P5-LOCAL-20261110-1, P5-LOCAL-20261111-1, P5-LOCAL-20261110-2 | 3 | IDENTICAL |
| p3_fixedk, p3_gold_drop, p3_size_by_source | tuning and `--final` | 9 | IDENTICAL |
| aq_run --stage analyse | data/results/aq/analysis_* | 6 | IDENTICAL |
| robust_no_indian | P4-NOINDIAN-20261114-1, P4-FINAL-NOINDIAN-20261114-1 | 6 | IDENTICAL |
| ext_analyse | P4-EXT-20261119-2 | 5 | IDENTICAL |
| h2_analyse side, exclusion, pooled | P4-H2-20261124-4/-5/-6 | 4 | IDENTICAL |

Not recomputed: the P3 scoring itself (docs/audit/rescore_20261209.md reports it as exact; I did not repeat it), embeddings, extractions, LLM answers, P4-ROB, the RQ3 sweep, h2_analyse rq2, and the RQ6 and Phase 3 analyses. Their stored outputs were compared where a second copy exists: RQ6 measures and analysis have 4 equal copies; the clean sweep, RQ5D and RQ5S re-runs equal the originals.

### 1.3 Broken links by source file

Appendix A gives the chain of every source. "Complete" = checksummed or tracked in git, with a run record that is clean or covered. Broken:

- **No run record:** all AQ analysis and judge files; gold_drop_final and size_by_source P3-FINAL (repro records exist, commit null); supplementary-20261114 tables; ext/diagnostics; GOLDEN_200 labels and report; both llm_summary.json; spans_* gold; data/heldout2/queries.jsonl. RESULTS.md marks most of these.
- **No checksum and not in git:** P3-LOCAL-20261105-1.csv.gz; P4-LOCAL-20261105-1_full_documents.csv; data/heldout2/queries.jsonl; repro-20261114/comparison logs.
- **Uncommitted run without a clean re-run:** P6-LOCAL-20261110-1/-2/-3 (disclosed spec:590); P1-LOCAL-20261122-1 (disclosed spec:1363).

### 1.4 Uncommitted runs

75 of 403 top-level records have `uncommitted_changes: true`.

| Records | Cover | Verdict |
|---|---|---|
| P3-LOCAL-20261105-1, P3-RQ5D-20261110-1, P3-RQ5S-20261111-1, P4-NOINDIAN-20261114-1, P4-FINAL-NOINDIAN-20261114-1, P3-SWEEP-20261118-1 | clean re-runs of 2026-12-08, equality checked here | PASS |
| P4-EXT-20261119-2; P5-LOCAL-20261111-1 | clean P4-EXT-20261119-3; P5-LOCAL-20261112-1 | PASS |
| P4-LOCAL-20261105-1, P4-FINAL-20261106-1 | clean P4-MC-20261213-1 (seed 42) | PASS |
| P5-LOCAL-20261110-1, P5-LOCAL-20261110-2, P3-FIXEDK-20261112-1, P3-GOLDDROP-20261112-1, P3-SIZESRC-20261112-1 | only runs/tests/repro-20261114 records, whose commit is null (spec:481); this audit's recomputation at 2d3805b is identical | FAIL (no clean record in runs/) |
| P6-LOCAL-20261110-1/-2/-3 | disclosed spec:590-598, not re-run | PASS (disclosed) |
| P1-LOCAL-20261122-1 | disclosed spec:1363 | PASS (disclosed) |
| A-LOCAL-20261208-17 to -26, 20261209-1 to -3 | disclosed (aa), (bb); clean 20261209-4 to -6 | PASS |
| **P1-LOCAL-20261106-1** (held-out 1 pdfplumber extraction) | none; spec:558 cites it without saying so | FAIL |
| **A-LOCAL-20261207-2** (RQ6 freeze, commit a8a3a24) | none; spec:1840 cites it without saying so | FAIL |
| P1-LOCAL-20261109-1 to -3, P3-LOCAL-20261111-1 | none, not cited in the spec | FAIL |
| early P0, P1 and P2 records, A-LOCAL-20261113-*, P4-EXT-20261119-1, P4-FINAL-NOINDIAN-20261114-2 | development, superseded or duplicate runs | no result depends on them alone |

### 1.5 RESULTS.md is stale: FAIL

RESULTS.md:47: "RQ6 (agent run 3) | post hoc; not run yet". RQ6 ran on 8-9 December and is locked in cs_v1.5. RESULTS.md also has nothing from Phase 3 (budgets 750 and 2,000, seeds, gain bounds, document types, closed-book). The spec has no RQ6 or Phase 3 result note with numbers either; notes (bb) and (ii) only list runs. spec:1870 still says "No RQ1 claim is made at 750 or 2,000".

### 1.6 Timeline: PASS

Commit times against `git log`, first-push times against the saved GitHub activity pages, run times against `created_at`: 51 OK, 0 wrong.

## 2. Checksums

### 2.1 `sha256sum -c docs/<file>`

| File | Entries | OK | Verdict |
|---|---|---|---|
| paper_checksums.txt | 90 | 89 | **FAIL**: `pdfs/split.csv: FAILED` |
| paper_checksums_v1.3.txt | 25 | 25 | PASS |
| paper_checksums_v1.4.txt | 28 | 28 | PASS |
| paper_checksums_v1.5.txt | 92 | 92 | PASS |
| paper_checksums_v1.6.txt | 6,079 | 6,079 | PASS |
| paper_checksums_v1.7.txt | 148 | 148 | PASS |

The failure is expected: 53 held-out 2 rows were added later. It is documented at spec:1814 and in the file's closing note, and cs_v1.4 holds the current hash.

### 2.2 Files the results depend on that no checksum file covers: FAIL

Not in git either, so nothing would show a change:
- data/embeddings/** (31 files: all bge-m3 and nomic vectors)
- data/extracted/**, data/raw/**, data/external/** (PDF hashes are in pdfs/catalog.csv, extraction hashes are not here)
- data/chunks/** except the 14 `*_prefix_v11` folders (350 entries)
- data/heldout2/queries.jsonl, box_evidence.jsonl, page_sizes.csv
- data/results/p3/P3-LOCAL-20261105-1.csv.gz (floor test) and the clean re-runs P3-FLOOR, P3-RQ5D and P3-RQ5S-20261208-1
- data/results/p3/budget_sweep_tuning.csv
- data/results/p4/P4-LOCAL-20261105-1_{full_documents,full_left_out,original_documents,original_left_out,original_setups}.csv
- the P4-NOINDIAN and P4-FINAL-NOINDIAN 20261208-1 outputs, and data/results/clean-20261208/**
- data/results/repro-20261114/** and repro-20261114-2/** (69 of 70 files)
- data/haiku/** (51 of 58 files)

In git but in no checksum file: budget_sweep_tuning_means.csv; 28 of 31 files in data/results/ext; P4-ROB-20261120-1_rq3_rows.csv; P4-H2-20261124-6_pooled_documents.csv; configs/gold_drop_rule.json; pdfs/catalog.csv and the six picks files; src/, scripts/, spec/; 287 of 403 run records. Git history protects these.

The gate outputs of notes (ii) and (jj) are also uncovered, which both notes say.

## 3. Order of decisions

Start time = `stack.started_at`, or `created_at` minus recorded wall time. Note time = `git log` or `git blame` of the note's lines.

### 3.1 Runs that came first

| Run | Run start | Note committed | Disclosed? |
|---|---|---|---|
| **P5-LOCAL-20261110-2** (RQ5(b), reads held-out) | 11-10 11:16:27 | 2bb6197, 11:18:10, with the result | **No.** spec:250 says "written before the analysis" |
| **P3-FIXEDK-20261112-1** | 11-12 16:12:18 | 5a6b52d, 18:02:31, with the result | **No.** spec:325 says "written before running" |
| **Held-out gold-drop and size-by-source** (`--final`) | 11-12, before 18:02 | 5a6b52d, with the result | **No** on order; labelled "reporting" |
| **P4-LOCAL-20261105-1** (P4 rules v2) | 11-05 23:16:32 | a781ff7, 23:19:35 | **Partly.** The dev run is named, the order is not |
| **P4-EXT-20261119-1, -2** | 11-19 11:07, 12:31 | d5d4e99, 16:12:31, with the result | **No.** spec:1028, 1050 say "before any analysis", "before reading" |
| **P4-NOINDIAN-20261114-1** | 11-14 18:14:59 | ed6e1c0, 18:17:25 | **No** |
| **P4-FINAL-NOINDIAN-20261114-1, -2** (sealed) | 11-14 18:22, 18:24 | b2f22ed, 18:25:48 | **No** on order; run -2 disclosed spec:1803 |
| **P3-RQ5S-20261111-1, P3-LOCAL-20261111-1, P5-LOCAL-20261111-1** | 11-11 23:08 | 3d5407e, 23:11:20 | **No** on order; it is a bug correction |
| P3-LOCAL-20261105-1 (floor) | 11-05 10:39 | a89b9ff, 11:03:12 | Yes: spec:88, RESULTS.md section 4 |
| P1-LOCAL-20261122-1 | 11-22 12:21:05 | 1588e9a, 12:36:16 | Yes: spec:1363 |
| RQ6 Kaggle run, against amendment (w) | 12-08 14:01 | 3c30d25, 17:11:31 | Yes: (x) |
| Judge amendment and 20 to 40 cases | unknown | a6278ca, with the result | Yes: spec:705 |
| Supplementary item (2) | 11-14 | later the same day | Yes: spec:529 |
| Haiku RQ4 contexts, first build | 12-07 | 68f8639 | Yes: spec:1878 |
| RQ1 at 750 (P4-LOCAL-20261213-1, P4-FINAL-20261213-1, P4-H2-20261213-4/-5/-6), against (gg) | 12-13, before 16:13 | 80262cb, 16:40:15 | Yes: (gg) |
| Phase 2 re-scores of 12-09, against (ee) | 12-09 | 672e23f, 12-13 10:17 | Yes: (ee) is a report after the fact |
| Clean re-runs of 12-08 | 12:55 to 16:09 | 3c30d25, 17:11 | Reporting only |
| P1-LOCAL-20261106-1; P3-LOCAL-20261106-1 | 11-06 00:30; 12:15 | 03c2436, 00:32; eb17e46, 12:45 | Reporting notes; the held-out plan (305da55, 11-05 23:44) came first |
| P2-LOCAL-20261101-1 to -6 | 11-01 15:16 to 18:05 | de4aff3 (spec v1.1), 18:49:27 | Development chunking, no scores |

### 3.2 Runs confirmed after their notes: PASS

P3-LOCAL-20261105-2 after the scorer freeze 448173c. P3-LOCAL-20261105-4 after 6032033. P3-FINAL-20261106-1 and P4-FINAL-20261106-1 after 305da55 and a2c87c6. RQ5(a) digital after 8116310. P6 after 479a55c. P3-SWEEP after 86ac27a. P3-EXT-KN01 after e26e916. P4-ROB after ce4f459. P1-H2-KN01 after 1588e9a. P1-H2-GOLD (11:42:14) after c36f7e5 (11:41:44). P1-H2-DROPRULE (12:06:38) after b54b92c (12:06:06). P3-H2 after 38bac40. Agent test 4 after d4d7028, daa5c5d and cb062ac. The RQ6 laptop runs after f941224 and 23bf9e4. A-TEST-20261209-1 (14:50:50) after note (dd) 9177c6c (14:41:39). Phase 3 (from 11:20) after 0ae352e (10:47:37). A-LOCAL-20261216-1 after 6d12c9c.

P1, P2 and agent development runs not named in either list have no note that fixes a result rule.

## 4. Data integrity

### 4.1 Overlap between the sets: PASS

Command: SHA-256 of each PDF on disk, compared with pdfs/catalog.csv, pdfs/agent_test4_picks.csv and docs/rq6_manifest.json (0 wrong, 0 missing), then all 35 pairs of different sets. The mixed-scan RQ6 PDFs were compared by both original and modified hash. The scanned RQ5 set and the 5 agent test 3 scans were included too. Names were compared without source prefixes and punctuation.
Output: 0 shared hashes, 0 shared names.

One duplicate **inside** RQ6 MMLongBench: SAO-StudentSupport_Guidebook-Content.pdf and StudentSupport_Guidebook.pdf (7515cd26...). Disclosed at spec:1971.

### 4.2 Counts: PASS

| Set | Documents | Questions | Agrees with |
|---|---|---|---|
| Tuning | 25 (20 scored, 19 in P4) | 970 main questions, 886 and 878 kept; 860 in P4 | spec:348, 353 |
| Held-out 1 | 31 (20 scored, 17 in P4) | 742 main questions; 530 in P4 | spec:349, 388, 1483 |
| Scanned RQ5 | 10 | 110 | spec:352 |
| Held-out 2 | 53 (HR, Industrial, Pharmaceuticals) | 286 (109, 81, 96) | spec:1328, 1467 |
| Agent test 4 | 100 (50 digital, 50 scanned) | 300 (150, 150) | spec:1241, 1817 |
| RQ6 MMLongBench | 126 (125 different files) | 518 (287 answerable, 231 not; 282 for the page hit) | spec:1840, 1971 |
| RQ6 mixed | 50 | 150 (70 on replaced pages) | spec:2010 |

The three RQ6 question files match the hashes in docs/rq6_manifest.json.

### 4.3 Split history: PASS

split.csv versions c408dca, fcbab10, b8a0212, 9c453c8, 639eb33 have 23, 38, 56, 66 and 119 rows. No document's split ever changed.

### 4.4 Sealed-data reads

| Runs | Date | What was read | Permission on record |
|---|---|---|---|
| P1 extractions (laptop, KN02 to KN09) | 10-27 to 10-30 | held-out PDFs, parsing only | none recorded; needed before scoring |
| **Gold review sheets** review_docling, review2_docling, review2_pdfplumber | 10-29 | 9, 16 and 26 held-out rows in sheets reviewed by hand (45 of the 51 labelled) | **none** |
| **P2-LOCAL-20261101-\*, P2-KN01-20261102-\*, P2-LOCAL-20261102-\*** (35 records) | 11-01 to 11-02 | indian_d2 chunked during development | **partly**: spec_v1.1:87-88 ("process checks") |
| **P2-LOCAL-20261102-11/-12/-13** | 11-02 | indian_d2 sent to Gemini, 2 calls per run | **none**; spec:1138 says only "Indian documents" |
| Structure survey | before 11-04 | structure of 12 held-out documents | disclosed spec:7 |
| P1-LOCAL-20261106-1, P2-P4-KN01-\*, P3-P4-KN01-20261105-1, P3-LOCAL-20261106-1, P3-FINAL-20261106-1, P4-FINAL-20261106-1 | 11-06 | held-out 1 evaluation | plan 305da55 |
| P5-LOCAL-20261110-2; P6-LOCAL-20261110-1/-2/-3 | 11-10 | held-out 1 scores; contexts | spec:251, 269 |
| Gold-drop and size-by-source originals | 11-12 | held-out 1 counts and scores | spec:337, 356 ("needs --final"); no record |
| P3-SIZESRC, P3-GOLDDROP, P4-REPRO-20261114-2, P5-LOCAL-20261114-3 | 11-14 | reproduction | run by the author, RESULTS.md:301 |
| P4-FINAL-NOINDIAN-20261114-1, -2, 20261208-1 | 11-14, 12-08 | held-out 1 scores | author's request, spec:679, 1896 |
| P1-LOCAL-20261122-1, P1-H2-\*, P2-LOCAL-20261123-\*, P3-H2-\*, P4-H2-20261124-\* | 11-22 to 11-24 | held-out 2 evaluation | design notes spec:1319-1652 |
| A-LOCAL-20261207-3 and its first build, A-LOCAL-20261208-15/-16 | 12-07 to 12-08 | held-out 1 contexts for Haiku | note (t) |
| Phase 2 re-scores | 12-09 | all sealed scores | 9 December permission, spec:1999 |
| P4-H2-20261213-\*, P4-MC, P4-BOUND, P4-FINAL-20261213-\*, P4-H2-20261216-\* | 12-13 to 12-16 | sealed scores | note (ff), spec:2002 |
| This audit | 12-16 | counts, hashes, recomputation | this session |

### 4.5 The drop rule was fitted partly on held-out rows: FAIL

- configs/gold_drop_rule.json: threshold 0.604, fitted on data/gold/review2_docling.csv, 50 rows.
- Command: join `question_id` to data/gold/spans_docling.jsonl and pdfs/split.csv. Output: **34 tuning, 16 held_out**.
- The split was locked on 2026-10-27 (c408dca). The sheet is dated 2026-10-29.
- The rule's check on pdfplumber failed, 13 of 50 misclassified. This is only in commit message 9296bf9. `grep -i misclassif` finds nothing in the spec, RESULTS.md or README.md.
- Effect: the rule defines the **primary gold of held-out 2** (spec:1488). Held-out 2 documents were not in the sheets. Tuning and held-out 1 use certain-only gold, so they are not affected. The held-out 2 certain-only check gives the same NO-GO.

### 4.6 A spec statement that is not true

spec:981: "D2 (indian_d2_ccs_conduct_rules) is held-out and never used." 35 records of 1 and 2 November contain it.

## 5. Records

### 5.1 Cited IDs: PASS

140 run IDs are cited in spec/*.md and RESULTS.md, with ranges expanded: 128 have a record in runs/, 12 in runs/tests/. None is missing.

One ID is used twice: P4-LOCAL-20261105-1 is both runs/P4-LOCAL-20261105-1.json (analysis p4_v2, 23:16) and runs/tests/dev_p4_v1_cheapest_tie_rule_P4-LOCAL-20261105-1.json (p4_v1, 22:59). The second run overwrote the output files of the first.

### 5.2 Records not cited (275 of 403)

Most are parts of groups the spec names with a wildcard or a short form (P2-P4-KN01-\*, "H2-n", "A-n"), so they are traceable. By group:

- A-AT4-KN01-20261120: -1
- A-LOCAL-20261113: -1 to -19
- A-LOCAL-20261209: -4, -6 to -9
- A-LOCAL-20261213: -1 to -6
- P0-LOCAL-20261027: -1
- P1-KN02-20261027: -1
- P1-KN04-20261028: -1
- P1-KN06-20261029: -1
- P1-KN07-20261030: -1
- P1-KN08-20261030: -1
- P1-KN09-20261030: -1
- P1-LOCAL-20261027: -1
- P1-LOCAL-20261028: -1 to -7
- P1-LOCAL-20261109: -1 to -3
- P1-P2-KN02-20261103: -1
- P1-RQ5-KN01-20261109: -1 to -2, -4 to -7
- P2-EXT-KN01-20261118: -1 to -5
- P2-KN01-20261102: -1 to -2
- P2-LOCAL-20261101: -1, -3 to -21
- P2-LOCAL-20261102: -1 to -10, -12 to -13
- P2-P2-KN03-20261103: -1 to -12, -14 to -15
- P2-P2-KN03-20261104: -1 to -3
- P2-P2-KN04-20261104: -1 to -4
- P2-P3-KN02-20261104: -1 to -6
- P2-P3-KN03-20261105: -29 to -56
- P2-P3-KN04-20261105: -1 to -7
- P2-P4-KN01-20261105: -1 to -46
- P2-RQ5-KN01-20261109: -1 to -45
- P3-EXT-KN01-20261118: -1
- P3-KN01-20261104: -1
- P3-KN02-20261104: -1
- P3-KN03-20261105: -1
- P3-KN04-20261105: -1
- P3-LOCAL-20261104: -1
- P3-LOCAL-20261105: -3
- P3-LOCAL-20261106: -2
- P3-LOCAL-20261110: -1
- P3-LOCAL-20261111: -1
- P3-RQ5-KN01-20261109: -1
- P4-H2-20261213: -1 to -3, -7 to -15
- P4-H2-20261216: -2 to -3
- P6-LOCAL-20261110: -2 to -3

### 5.3 Steps without a record

Gold placement (p1_gold_match); scorer sanity and paired floor analysis; original held-out gold-drop and size-by-source; AQ analysis; Qwen3-8B judge; 1,661 of 2,301 AQ answers; 200 of 300 qwen2.5:3b answers; supplementary tables 8.1 to 8.5; extension diagnostics; GOLDEN_200; both llm_summary.json; Phase 2 re-scores (audit files only). RESULTS.md or the spec says so for each.

## Must fix

1. **spec:2015**: correct "max 518" with a dated erratum (602-token chunk), and recheck "max 465". The note says the paper states this, so check the paper too.
2. **Drop rule**: add a spec note that the threshold was fitted on 16 held-out rows of 50 and failed its pdfplumber check.
3. **RESULTS.md:47** and the missing RQ6 and Phase 3 results: update RESULTS.md, and write a spec result note with the numbers.
4. **spec:250, 325, 1028, 1050**: add an erratum. Git does not support "written before".
5. **spec:981**: correct "never used" for indian_d2.
6. **Checksums**: lock the embeddings, extractions, scored chunk folders, data/heldout2 and the P4-LOCAL-20261105-1 document tables. They are in neither git nor a checksum file.
7. **Clean records**: re-run P5-LOCAL-20261110-1, P5-LOCAL-20261110-2, P3-FIXEDK, P3-GOLDDROP and P3-SIZESRC-20261112-1 from a clean commit, into new IDs.
8. **Unfilled placeholders**: spec:1922 "[start time from the Kaggle version log]" and spec:1283 "Licence: <from the dataset files>".
9. **spec:922-936**: the docling_hybrid clarification starts at item (4). Commit 83bbf6c added it that way, so items (1) to (3) were never in the file.

## Disclose (exact wording)

1. "The threshold of the gold drop rule (0.604) was fitted on 50 hand-reviewed Docling placements, 16 of which came from held-out set 1 documents. On a second sheet of 50 pdfplumber placements it misclassified 13. The rule defines the primary gold of held-out set 2 only; no held-out set 2 document was in either sheet, and the certain-only gold gives the same decision."
2. "On 29 October 2026, after the split was locked, gold placements of some held-out set 1 questions were reviewed by hand (51 of 150 sheet rows, 45 of them labelled). No retrieval score existed at that time."
3. "Before the held-out guard was added on 3 November 2026, the held-out document indian_d2_ccs_conduct_rules was chunked in 35 development runs, and its text was sent to Gemini in three of them. No retrieval score was computed in these runs."
4. "The designs of RQ5(b) and of the fixed-k diagnostic, and the clarifications of the extension analysis, were first committed together with their results. Git therefore cannot show that they were written before the runs."
5. "The amended P4 rules, the two analyses without the Indian documents and the corrected scanned RQ5(a) runs were run from uncommitted code 1 to 4 minutes before their notes were committed."
6. "The held-out set 1 pdfplumber extraction (P1-LOCAL-20261106-1) and the RQ6 document freeze (A-LOCAL-20261207-2) ran with uncommitted changes and were not repeated from a clean commit."
7. "In RQ5(b), the tuned size of LangChain's recursive splitter is 512 tokens on Docling, not the 256 tokens of the RQ1 tuning winner, because each parser's size was chosen on its own question set."
8. "The first-pass judge check (70% agreement, kappa 0.48) cannot be recomputed, because the labels were overwritten by the second pass."

For item 7, the size is checked; the reason is my reading of scripts/rq5_chunker_compare.py and should be confirmed before use.

## Counts

| | PASS | FAIL | CANNOT CHECK |
|---|---|---|---|
| Checks (summary table) | 6 | 10 | 2 |
| Numbers (Appendix B) | 1,704 | 1 | 932 |


## Appendix A: chain of every source file

| ID | Source file | Checksum file | Run record | Commit | Uncommitted | Covered by | Chain |
|---|---|---|---|---|---|---|---|
| S001 | `runs/P4-FINAL-20261106-1.json` | cs | P4-FINAL-20261106-1 | a2c87c6 | true | P4-MC-20261213-1 (clean) + repro + audit recomputation, bytes same | complete |
| S002 | `data/results/p4/P4-FINAL-20261106-1_full_setups.csv` | cs | P4-FINAL-20261106-1 | a2c87c6 | true | P4-MC-20261213-1 (clean) + repro + audit recomputation, bytes same | complete |
| S003 | `data/results/p4/P4-FINAL-20261106-1_primary_setups.csv (rank of the tuning winner)` | cs | P4-FINAL-20261106-1 | a2c87c6 | true | P4-MC-20261213-1 (clean) + repro + audit recomputation, bytes same | complete |
| S004 | `data/results/rq5/P5-LOCAL-20261110-2_chunker.csv` | cs | P5-LOCAL-20261110-2 | 7733597 | true | repro-20261114 only (its record has commit null; spec:481) + audit recomputation at 2d3805b, bytes same | complete |
| S005 | `data/results/rq5/P5-LOCAL-20261111-1_scanned.csv` | cs | P5-LOCAL-20261111-1 | e5a924a | true | clean P5-LOCAL-20261112-1, bytes same | complete |
| S006 | `runs/P5-LOCAL-20261111-1.json` | cs | P5-LOCAL-20261111-1 | e5a924a | true | clean P5-LOCAL-20261112-1, bytes same | complete |
| S007 | `runs/P5-LOCAL-20261110-1.json` | cs | P5-LOCAL-20261110-1 | ddeecd2 | true | repro-20261114 only (its record has commit null; spec:481) + audit recomputation at 2d3805b, bytes same | complete |
| S008 | `data/results/p3/size_by_source_summary_P3-LOCAL-20261105-4.csv` | cs | P3-SIZESRC-20261112-1 | 263e9f1 | true | repro-20261114 only (its record has commit null; spec:481) + audit recomputation at 2d3805b, bytes same | complete |
| S009 | `data/results/p3/size_by_source_summary_P3-FINAL-20261106-1.csv` | cs | none for the original; repro record P3-SIZESRC-20261114-2 (commit null) | - | - | - | BROKEN: no run record |
| S010 | `data/results/rq5/P5-LOCAL-20261110-1_digital.csv` | cs | P5-LOCAL-20261110-1 | ddeecd2 | true | repro-20261114 only (its record has commit null; spec:481) + audit recomputation at 2d3805b, bytes same | complete |
| S011 | `data/gold/spans_docling*.jsonl (scanned rows)` | wildcard, see 2.2 | none (p1_gold_match); P1-H2-GOLD / P1-H2-DROPRULE for h2_spans | - | - | - | BROKEN: no run record |
| S012 | `data/results/p3/P3-LOCAL-20261105-1.csv.gz (paired floor test)` | NONE | P3-LOCAL-20261105-1 | 836c02c | true | clean re-run P3-FLOOR-20261208-1, values IDENTICAL (checked here) | BROKEN: no checksum entry |
| S013 | `runs/tests/test_p3_sanity_floor_damage.txt` | cs | P3-LOCAL-20261105-1 | 836c02c | true | clean re-run P3-FLOOR-20261208-1, values IDENTICAL (checked here) | complete |
| S014 | `data/results/aq/judge_check.csv` | cs | none (aq_run analyse and judge write no record) | - | - | - | BROKEN: no run record |
| S015 | `data/results/aq/analysis_tuning.csv` | cs | none (aq_run analyse and judge write no record) | - | - | - | BROKEN: no run record |
| S016 | `data/results/aq/analysis_held_out_vs_best.csv` | cs | none (aq_run analyse and judge write no record) | - | - | - | BROKEN: no run record |
| S017 | `data/results/aq/analysis_tuning_vs_best.csv` | cs | none (aq_run analyse and judge write no record) | - | - | - | BROKEN: no run record |
| S018 | `data/results/aq/analysis_scanned.csv` | cs | none (aq_run analyse and judge write no record) | - | - | - | BROKEN: no run record |
| S019 | `data/results/aq/analysis_scanned_vs_best.csv` | cs | none (aq_run analyse and judge write no record) | - | - | - | BROKEN: no run record |
| S020 | `data/results/p3/gold_drop_final.csv` | cs | none for the original; repro record P3-GOLDDROP-20261114-2 (commit null) | - | - | - | BROKEN: no run record |
| S021 | `data/results/p3/fixedk_tuning.csv` | cs | P3-FIXEDK-20261112-1 | 85a88a3 | true | repro-20261114 only (its record has commit null; spec:481) + audit recomputation at 2d3805b, bytes same | complete |
| S022 | `data/results/p3/budget_sweep_tuning_tests.csv` | cs_v1.3 | P3-SWEEP-20261118-1 | 86ac27a | true | clean P3-SWEEP-20261208-1, bytes same | complete |
| S023 | `data/results/p3/budget_sweep_tuning_means.csv` | git only | P3-SWEEP-20261118-1 | 86ac27a | true | clean P3-SWEEP-20261208-1, bytes same | complete |
| S024 | `runs/P3-SWEEP-20261118-1.json` | cs_v1.3 | P3-SWEEP-20261118-1 | 86ac27a | true | clean P3-SWEEP-20261208-1, bytes same | complete |
| S025 | `runs/P4-LOCAL-20261105-1.json` | cs | P4-LOCAL-20261105-1 | d38e072 | true | P4-MC-20261213-1 (clean) + repro + audit recomputation, bytes same | complete |
| S026 | `runs/P2-P2-KN03-20261103-13.json` | git only | P2-P2-KN03-20261103-13 | 974648b | false | - | complete |
| S027 | `data/results/supplementary-20261114/index_cost_T384.csv` | cs | none (read-only tables) | - | - | - | BROKEN: no run record |
| S028 | `runs/P2-P2-KN03-20261103-14.json` | git only | P2-P2-KN03-20261103-14 | 974648b | false | - | complete |
| S029 | `runs/P2-P2-KN03-20261103-13.json (to -15, cost stages)` | git only | P2-P2-KN03-20261103-13 | 974648b | false | - | complete |
| S030 | `data/results/p4/P4-LOCAL-20261105-1_full_setups.csv` | cs | P4-LOCAL-20261105-1 | d38e072 | true | P4-MC-20261213-1 (clean) + repro + audit recomputation, bytes same | complete |
| S031 | `data/results/supplementary-20261114/retriever_summary.csv` | cs | none (read-only tables) | - | - | - | BROKEN: no run record |
| S032 | `data/results/supplementary-20261114/compute_summary.csv` | cs | none (read-only tables) | - | - | - | BROKEN: no run record |
| S033 | `runs/P6-LOCAL-20261110-1.json` | cs | P6-LOCAL-20261110-1 | e5a924a | true | NOT covered; disclosed spec:590-598 | BROKEN: uncommitted run |
| S034 | `data/results/p4/P4-NOINDIAN-20261114-1_pooled_size.csv` | cs | P4-NOINDIAN-20261114-1 | b1cceb9 | true | clean P4-NOINDIAN-20261208-1, bytes same | complete |
| S035 | `data/results/p4/P4-LOCAL-20261105-1_full_documents.csv` | NONE | P4-LOCAL-20261105-1 | d38e072 | true | P4-MC-20261213-1 (clean) + repro + audit recomputation, bytes same | BROKEN: no checksum entry |
| S036 | `data/results/p4/P4-FINAL-20261106-1_primary_documents.csv` | cs | P4-FINAL-20261106-1 | a2c87c6 | true | P4-MC-20261213-1 (clean) + repro + audit recomputation, bytes same | complete |
| S037 | `data/results/p4/P4-NOINDIAN-20261114-1_p4.csv` | cs | P4-NOINDIAN-20261114-1 | b1cceb9 | true | clean P4-NOINDIAN-20261208-1, bytes same | complete |
| S038 | `data/results/p4/P4-FINAL-NOINDIAN-20261114-1_p4.csv` | cs | P4-FINAL-NOINDIAN-20261114-1 | ed6e1c0 | true | clean P4-FINAL-NOINDIAN-20261208-1, bytes same | complete |
| S039 | `runs/P4-NOINDIAN-20261114-1.json` | cs | P4-NOINDIAN-20261114-1 | b1cceb9 | true | clean P4-NOINDIAN-20261208-1, bytes same | complete |
| S040 | `runs/P4-FINAL-NOINDIAN-20261114-1.json` | cs | P4-FINAL-NOINDIAN-20261114-1 | ed6e1c0 | true | clean P4-FINAL-NOINDIAN-20261208-1, bytes same | complete |
| S041 | `data/results/p4/P4-NOINDIAN-20261114-1_primary_setups.csv` | cs | P4-NOINDIAN-20261114-1 | b1cceb9 | true | clean P4-NOINDIAN-20261208-1, bytes same | complete |
| S042 | `data/results/golden_check/report.txt` | cs | none (reporting step) | - | - | - | BROKEN: no run record |
| S043 | `data/results/golden_check/labels.csv` | cs | none (reporting step) | - | - | - | BROKEN: no run record |
| S044 | `runs/P4-EXT-20261119-2.json` | git only | P4-EXT-20261119-2 | 278a1a7 | true | clean P4-EXT-20261119-3, bytes same | complete |
| S045 | `data/results/ext/diagnostics/failures_all.csv` | git only | none (spec:1050) | - | - | - | BROKEN: no run record |
| S046 | `data/results/ext/P4-EXT-20261119-2_versus_reference.csv` | cs_v1.3 | P4-EXT-20261119-2 | 278a1a7 | true | clean P4-EXT-20261119-3, bytes same | complete |
| S047 | `data/results/ext/P4-EXT-20261119-2_table_questions.csv` | git only | P4-EXT-20261119-2 | 278a1a7 | true | clean P4-EXT-20261119-3, bytes same | complete |
| S048 | `data/results/ext/diagnostics/size_curve.csv` | git only | none (spec:1050) | - | - | - | BROKEN: no run record |
| S049 | `data/results/ext/P4-EXT-20261119-2_table_pairs.csv` | git only | P4-EXT-20261119-2 | 278a1a7 | true | clean P4-EXT-20261119-3, bytes same | complete |
| S050 | `data/results/ext/diagnostics/rules_summary.csv` | cs_v1.3 | none (spec:1050) | - | - | - | BROKEN: no run record |
| S051 | `data/results/ext/diagnostics/chunk_sizes.csv` | git only | none (spec:1050) | - | - | - | BROKEN: no run record |
| S052 | `data/results/ext/diagnostics/posthoc_above_gold_summary.csv` | git only | none (spec:1050) | - | - | - | BROKEN: no run record |
| S053 | `data/results/ext/diagnostics/posthoc_unlocated_chunks.csv` | git only | none (spec:1050) | - | - | - | BROKEN: no run record |
| S054 | `data/results/ext/diagnostics/prefix_cost_questions.csv` | git only | none (spec:1050) | - | - | - | BROKEN: no run record |
| S055 | `data/results/rob/P4-ROB-20261120-1_rq3.csv` | cs_v1.3 | P4-ROB-20261120-1 | 073ef99 | false | - | complete |
| S056 | `data/results/rob/P4-ROB-20261120-1_rq1.csv` | cs_v1.3 | P4-ROB-20261120-1 | 073ef99 | false | - | complete |
| S057 | `runs/P4-ROB-20261120-1.json` | git only | P4-ROB-20261120-1 | 073ef99 | false | - | complete |
| S058 | `data/results/p4/P4-NOINDIAN-20261114-1_tuned_size.csv` | cs | P4-NOINDIAN-20261114-1 | b1cceb9 | true | clean P4-NOINDIAN-20261208-1, bytes same | complete |
| S059 | `data/results/rob/P4-ROB-20261120-1_rq2.csv` | cs_v1.4 | P4-ROB-20261120-1 | 073ef99 | false | - | complete |
| S060 | `data/results/rob/P4-ROB-20261120-1_rq3_rows.csv` | git only | P4-ROB-20261120-1 | 073ef99 | false | - | complete |
| S061 | `data/results/h2/P4-H2-20261124-7_rq2.csv` | cs_v1.3 | P4-H2-20261124-7 | 38bac40 | false | - | complete |
| S062 | `data/results/h2/P4-H2-20261124-4_side.csv` | cs_v1.4 | P4-H2-20261124-4 | 38bac40 | false | - | complete |
| S063 | `data/heldout2/queries.jsonl` | wildcard, see 2.2 | record NONE, no checksum entry | - | false | - | BROKEN: record NONE, no checksum entry |
| S064 | `runs/P4-H2-20261124-1.json` | cs_v1.3 | P4-H2-20261124-1 | 38bac40 | false | - | complete |
| S065 | `runs/P4-H2-20261124-2.json` | cs_v1.3 | P4-H2-20261124-2 | 38bac40 | false | - | complete |
| S066 | `runs/P4-H2-20261124-3.json` | cs_v1.3 | P4-H2-20261124-3 | 38bac40 | false | - | complete |
| S067 | `data/results/h2/P4-H2-20261124-6_pooled.csv` | cs_v1.3 | P4-H2-20261124-6 | 38bac40 | false | - | complete |
| S068 | `runs/P4-H2-20261124-5.json` | cs_v1.3 | P4-H2-20261124-5 | 38bac40 | false | - | complete |
| S069 | `data/results/h2/P4-H2-20261124-5_exclusion.csv` | cs_v1.3 | P4-H2-20261124-5 | 38bac40 | false | - | complete |
| S070 | `data/results/h2/P4-H2-20261124-6_pooled_documents.csv` | git only | P4-H2-20261124-6 | 38bac40 | false | - | complete |
| S071 | `runs/P4-H2-20261124-7.json` | git only | P4-H2-20261124-7 | 38bac40 | false | - | complete |
| S072 | `data/agent_test4/llm_summary.json` | cs_v1.4 | none (report step) | - | - | - | BROKEN: no run record |
| S073 | `data/agent_test4/run2_langchain_recursive_size256_overlap0_noprefix/llm_summary.json` | cs_v1.4 | none (report step) | - | - | - | BROKEN: no run record |
| S074 | `data/agent_test4/answers_gemini-3.5-flash-lite.jsonl` | cs_v1.4 | A-LOCAL-20261123-2, -3 (daa5c5d); 200 qwen answers without a record, disclosed spec:1682 | - | false | - | complete |
| S075 | `runs/tests/dev_p4_v1_cheapest_tie_rule_P4-LOCAL-20261105-1.json` | git only | dev_p4 record | - | - | - | BROKEN: no run record |
| S076 | `data/results/p3/size_by_source_P3-FINAL-20261106-1.csv` | cs | none for the original; repro record P3-SIZESRC-20261114-2 (commit null) | - | - | - | BROKEN: no run record |
| S077 | `data/results/repro-20261114/comparison/p3_fixedk.log` | NONE | runs/tests/repro-20261114/ (commit null) | - | - | - | BROKEN: no run record, no checksum entry |
| S078 | `data/results/repro-20261114/comparison/p4_final.log` | NONE | runs/tests/repro-20261114/ (commit null) | - | - | - | BROKEN: no run record, no checksum entry |
| S079 | `data/results/repro-20261114/comparison/p3_score_tuning.log` | NONE | runs/tests/repro-20261114/ (commit null) | - | - | - | BROKEN: no run record, no checksum entry |
| S080 | `data/results/repro-20261114/comparison/p4_tuning.log` | NONE | runs/tests/repro-20261114/ (commit null) | - | - | - | BROKEN: no run record, no checksum entry |
| S081 | `data/results/repro-20261114/comparison/commit.txt` | NONE | runs/tests/repro-20261114/ (commit null) | - | - | - | BROKEN: no run record, no checksum entry |
| S082 | `data/results/repro-20261114/comparison/rq5_digital.log` | NONE | runs/tests/repro-20261114/ (commit null) | - | - | - | BROKEN: no run record, no checksum entry |
| S083 | `data/results/repro-20261114/comparison/results_table.txt` | NONE | runs/tests/repro-20261114/ (commit null) | - | - | - | BROKEN: no run record, no checksum entry |
| S084 | `runs/P6-LOCAL-20261110-2.json` | cs | P6-LOCAL-20261110-2 | e5a924a | true | NOT covered; disclosed spec:590-598 | BROKEN: uncommitted run |
| S085 | `runs/P6-LOCAL-20261110-3.json` | cs | P6-LOCAL-20261110-3 | e5a924a | true | NOT covered; disclosed spec:590-598 | BROKEN: uncommitted run |
| S086 | `data/results/ext/diagnostics/posthoc_above_gold.csv` | git only | none (spec:1050) | - | - | - | BROKEN: no run record |
| S087 | `data/results/ext/diagnostics/posthoc_weighted_sizes.csv` | git only | none (spec:1050) | - | - | - | BROKEN: no run record |
| S088 | `data/results/ext/diagnostics/failures_overview.csv` | git only | none (spec:1050) | - | - | - | BROKEN: no run record |
| S089 | `data/results/ext/diagnostics/rules_per_document.csv` | git only | none (spec:1050) | - | - | - | BROKEN: no run record |
| S090 | `data/results/ext/diagnostics/prefix_cost_summary.csv` | git only | none (spec:1050) | - | - | - | BROKEN: no run record |
| S091 | `runs/P1-H2-KN01-20261122-1.json` | cs_v1.3 | P1-H2-KN01-20261122-1 | 1588e9a | false | - | complete |
| S092 | `data/extracted/{docling,pdfplumber}/*.json (held_out_2)` | wildcard, see 2.2 | P1-H2-KN01-20261122-1 (1588e9a), P1-LOCAL-20261122-1 (dirty, disclosed spec:1363) | - | false | - | complete |
| S093 | `runs/P1-LOCAL-20261122-1.json` | cs_v1.3 | P1-LOCAL-20261122-1 | 639eb33 | true | NOT covered by a re-run; disclosed spec:1363 | BROKEN: uncommitted run |
| S094 | `runs/P1-H2-GOLD-20261123-1.json` | cs_v1.3 | P1-H2-GOLD-20261123-1 | c36f7e5 | false | - | complete |
| S095 | `data/gold/h2_spans_docling.jsonl (and the other three h2_spans files)` | cs_v1.6 | P1-H2-GOLD-20261123-1 (c36f7e5), P1-H2-DROPRULE-20261123-1 (b54b92c) | - | false | - | complete |
| S096 | `runs/P1-H2-DROPRULE-20261123-1.json` | cs_v1.3 | P1-H2-DROPRULE-20261123-1 | b54b92c | false | - | complete |
| S097 | `runs/P3-H2-KN02-20261123-1.json` | git only | P3-H2-KN02-20261123-1 | d92630f | false | - | complete |
| S098 | `data/embeddings/bge-m3/*.keys.json` | wildcard, see 2.2 | P3-*KN0* records; no checksum entry | - | false | - | complete |
| S099 | `runs/P4-H2-20261124-6.json` | git only | P4-H2-20261124-6 | 38bac40 | false | - | complete |
| S100 | `data/agent_test4/answers_*.jsonl` | wildcard, see 2.2 | A-LOCAL-20261123-2, -3 (daa5c5d); 200 qwen answers without a record, disclosed spec:1682 | - | false | - | complete |
| S101 | `runs/P4-MC-20261213-1.json` | cs_v1.7 | P4-MC-20261213-1 | f05cd41 | false | - | complete |
| S102 | `runs/P4-H2-20261213-11.json` | cs_v1.7 | P4-H2-20261213-11 | af92439 | false | - | complete |
| S103 | `data/results/rq1_mc/P4-MC-20261213-1_summary.csv` | cs_v1.7 | P4-MC-20261213-1 | f05cd41 | false | - | complete |
| S104 | `runs/P4-H2-20261213-4.json` | cs_v1.7 | P4-H2-20261213-4 | f05cd41 | false | - | complete |
| S105 | `data/rq6/A-LOCAL-20261209-5_analysis_comparisons.csv` | cs_v1.5 | A-LOCAL-20261209-5 | eef352a | false | - | complete |
| S106 | `runs/A-LOCAL-20261213-7.json` | cs_v1.7 | A-LOCAL-20261213-7 | af92439 | false | - | complete |
| S107 | `runs/P4-LOCAL-20261213-3.json` | cs_v1.7 | P4-LOCAL-20261213-3 | af92439 | false | - | complete |
| S108 | `data/rq6/posthoc/A-LOCAL-20261213-3_doc_types_comparisons.csv` | cs_v1.7 | A-LOCAL-20261213-3 | af92439 | false | - | complete |
| S109 | `runs/P4-FINAL-20261213-2.json` | cs_v1.7 | P4-FINAL-20261213-2 | af92439 | false | - | complete |
| S110 | `runs/P4-FINAL-20261213-1.json` | cs_v1.7 | P4-FINAL-20261213-1 | f05cd41 | false | - | complete |
| S111 | `runs/P4-H2-20261213-1.json` | cs_v1.7 | P4-H2-20261213-1 | f05cd41 | false | - | complete |
| S112 | `data/results/p3/P3-*.csv.gz (row counts)` | wildcard, see 2.2 | P3-LOCAL-20261105-2/-4, P3-FINAL-20261106-1, P3-H2-20261124-1/-2/-3 | - | false | - | complete |
| S113 | `runs/P4-BOUND-20261213-1.json` | cs_v1.7 | P4-BOUND-20261213-1 | f05cd41 | false | - | complete |
| S114 | `data/rq6/posthoc/A-LOCAL-20261213-2_oracle.csv` | cs_v1.7 | A-LOCAL-20261213-2 | af92439 | false | - | complete |
| S115 | `runs/A-LOCAL-20261213-3.json` | cs_v1.7 | A-LOCAL-20261213-3 | af92439 | false | - | complete |
| S116 | `runs/A-LOCAL-20261213-8.json` | cs_v1.7 | A-LOCAL-20261213-8 | af92439 | false | - | complete |
| S117 | `runs/A-LOCAL-20261213-5.json` | cs_v1.7 | A-LOCAL-20261213-5 | af92439 | false | - | complete |
| S118 | `data/chunks/docling/langchain_recursive_size256_overlap0_noprefix/*.json` | wildcard, see 2.2 | P2-*KN* records | - | false | - | complete |
| S119 | `data/rq6/posthoc/A-LOCAL-20261216-2_closed_book.csv` | cs_v1.7 | A-LOCAL-20261216-2 | 8ccfa6e | false | - | complete |

## Appendix B: one row per number

R = RESULTS.md, S = spec/spec_v1.2.md, then the line. The source ID points to Appendix A.

| Line | Number | Source | Column and row | Verdict |
|---|---|---|---|---|
| R:56 | 26 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:56 | 17 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:56 | 530 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:57 | 0.772 | S001 | best_single_recall, row stack.summary.primary | PASS (value only) |
| R:57 | 15 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:57 | 26 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:58 | 0.752 | S002 | recall, row 8 | PASS (value only) |
| R:59 | 0.765 | S001 | oracle, row stack.summary.primary | PASS (value only) |
| R:60 | −0.007 | S001 | gap, row stack.summary.primary | PASS (row) |
| R:60 | −0.045 | S001 | gap_interval[0], row stack.summary.primary | PASS (row) |
| R:60 | 0.023 | S001 | gap_interval[1], row stack.summary.primary | PASS (row) |
| R:60 | 0.058 | S001 | raw_gap, row stack.summary.primary | PASS (row) |
| R:62 | 0.715 | S003 | aggregate | PASS (recomputed) |
| R:62 | 20 | S003 | aggregate | PASS (recomputed) |
| R:62 | 26 | S003 | aggregate | PASS (recomputed) |
| R:63 | 98 | S001 | setups, row stack.summary.full | PASS (row) |
| R:63 | −0.056 | S001 | gap, row stack.summary.full | PASS (row) |
| R:63 | −0.108 | S001 | gap_interval[0], row stack.summary.full | PASS (row) |
| R:63 | −0.010 | S001 | gap_interval[1], row stack.summary.full | PASS (row) |
| R:64 | −0.042 | S001 | gap, row stack.summary.original | PASS (row) |
| R:64 | −0.084 | S001 | gap_interval[0], row stack.summary.original | PASS (row) |
| R:64 | 0.002 | S001 | gap_interval[1], row stack.summary.original | PASS (row) |
| R:67 | 17 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:74 | 0.610 | S004 | default_recall, row 2 langchain_recursive/docling/langchain_defaul | PASS (row) |
| R:74 | 0.733 | S004 | tuned_recall, row 2 langchain_recursive/docling/langchain_defaul | PASS (row) |
| R:74 | +0.123 | S004 | difference, row 2 langchain_recursive/docling/langchain_defaul | PASS (row) |
| R:74 | 0.057 | S004 | low, row 2 langchain_recursive/docling/langchain_defaul | PASS (row) |
| R:74 | 0.196 | S004 | high, row 2 langchain_recursive/docling/langchain_defaul | PASS (row) |
| R:75 | 0.648 | S004 | default_recall, row 3 langchain_recursive/pdfplumber/langchain_def | PASS (row) |
| R:75 | 0.748 | S004 | tuned_recall, row 3 langchain_recursive/pdfplumber/langchain_def | PASS (row) |
| R:75 | +0.100 | S004 | difference, row 3 langchain_recursive/pdfplumber/langchain_def | PASS (row) |
| R:75 | 0.038 | S004 | low, row 3 langchain_recursive/pdfplumber/langchain_def | PASS (row) |
| R:75 | 0.186 | S004 | high, row 3 langchain_recursive/pdfplumber/langchain_def | PASS (row) |
| R:76 | 8 | S005 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:76 | 0.01 | S006 | wall_seconds, row costs.stages[0] | PASS (value only) |
| R:76 | 2,000 | S007 | resamples, row stack | PASS (value only) |
| R:78 | 512 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:78 | 256 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:78 | 384 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:78 | −0.015 | S004 | difference, row 4 | PASS (value only) |
| R:78 | +0.047 | S004 | difference, row 9 | PASS (value only) |
| R:79 | +0.047 | S004 | difference, row 9 method1_tree/pdfplumber/method1_tree_T512_no | PASS (row) |
| R:79 | −0.000 | S004 | low, row 9 method1_tree/pdfplumber/method1_tree_T512_no | PASS (row) |
| R:79 | 0.104 | S004 | high, row 9 method1_tree/pdfplumber/method1_tree_T512_no | PASS (row) |
| R:80 | +0.035 | S004 | difference, row 7 fixed_token/pdfplumber/fixed_token_size512_o | PASS (row) |
| R:80 | −0.001 | S004 | low, row 7 fixed_token/pdfplumber/fixed_token_size512_o | PASS (row) |
| R:80 | 0.070 | S004 | high, row 7 fixed_token/pdfplumber/fixed_token_size512_o | PASS (row) |
| R:83 | −0.61 | S008 | spearman_size_recall, row 10 | PASS (value only) |
| R:83 | −0.97 | S008 | spearman_size_recall, row 3 | PASS (value only) |
| R:84 | 6 | S008 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:84 | 3 | S008 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:84 | 10 | S008 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:84 | 209 | S008 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:84 | 439 | S008 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:85 | 12 | S009 | documents, row 5 docling/OHR-Bench | PASS (row) |
| R:85 | −0.84 | S009 | spearman_size_recall, row 13 | PASS (value only) |
| R:85 | −0.93 | S009 | spearman_size_recall, row 5 docling/OHR-Bench | PASS (row) |
| R:85 | 216 | S009 | best_size, row 5 docling/OHR-Bench | PASS (row) |
| R:85 | 318 | S009 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:86 | 3 | S009 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:87 | 1 | S010 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:92 | 5 | S010 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:92 | 306 | S010 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:92 | 308 | S010 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:93 | 0.01 | S006 | wall_seconds, row costs.stages[0] | PASS (value only) |
| R:93 | 0 | S006 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:93 | 0.29 | S010 | holm_p, row 6 | PASS (value only) |
| R:94 | 0.827 | S010 | default_recall, row 2 | PASS (value only) |
| R:94 | 0.798 | S010 | default_recall, row 5 | PASS (value only) |
| R:95 | 10 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:96 | 8 | S005 | documents, row 2 docling_ocr_tesseract/docling | PASS (row) |
| R:96 | 34 | S005 | questions, row 2 docling_ocr_tesseract/docling | PASS (row) |
| R:96 | 0.786 | S005 | variant_recall, row 2 docling_ocr_tesseract/docling | PASS (row) |
| R:96 | 0.765 | S005 | default_recall, row 2 docling_ocr_tesseract/docling | PASS (row) |
| R:96 | +0.02 | S005 | difference, row 2 docling_ocr_tesseract/docling | PASS (row) |
| R:97 | −0.05 | S005 | low, row 2 docling_ocr_tesseract/docling | PASS (row) |
| R:97 | 0.08 | S005 | high, row 2 docling_ocr_tesseract/docling | PASS (row) |
| R:97 | 0.50 | S005 | p, row 2 docling_ocr_tesseract/docling | PASS (row) |
| R:99 | 49 | S011 | aggregate | PASS (recomputed) |
| R:99 | 47 | S011 | aggregate | PASS (recomputed) |
| R:99 | 41 | S011 | aggregate | PASS (recomputed) |
| R:99 | 43 | S011 | aggregate | PASS (recomputed) |
| R:100 | 0 | S007 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:101 | 10 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:105 | 0 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| R:105 | 112 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| R:105 | 65 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| R:105 | 18 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| R:110 | 0.14 | S012 | aggregate | PASS (recomputed) |
| R:110 | 0.17 | S012 | aggregate | PASS (recomputed) |
| R:111 | 6 | S012 | aggregate | PASS (recomputed) |
| R:112 | 6 | S012 | aggregate | PASS (recomputed) |
| R:112 | −0.079 | S012 | aggregate | PASS (recomputed) |
| R:112 | −0.111 | S012 | aggregate | PASS (recomputed) |
| R:112 | 16 | S012 | aggregate | PASS (recomputed) |
| R:112 | 18 | S012 | aggregate | PASS (recomputed) |
| R:112 | 19 | S012 | aggregate | PASS (recomputed) |
| R:116 | 0.08 | S013 | aggregate | PASS (recomputed) |
| R:116 | 0.10 | S013 | aggregate | PASS (recomputed) |
| R:116 | 112 | S013 | aggregate | PASS (recomputed) |
| R:117 | 11 | S013 | aggregate | PASS (recomputed) |
| R:117 | 0.01 | S013 | aggregate | PASS (recomputed) |
| R:121 | 3.5 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:125 | 114 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:125 | 17 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:126 | 0.393 | S015 | contained, row 8 | PASS (value only) |
| R:127 | +0.123 | S016 | difference, row 2 docling/fixed_token_size1024_overlap0_nopref | PASS (row) |
| R:127 | 0.050 | S016 | low, row 2 docling/fixed_token_size1024_overlap0_nopref | PASS (row) |
| R:127 | 0.210 | S016 | high, row 2 docling/fixed_token_size1024_overlap0_nopref | PASS (row) |
| R:127 | 0.01 | S017 | difference, row 5 | PASS (value only) |
| R:127 | 2,000 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:127 | 6 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:129 | +0.065 | S016 | difference, row 6 docling/method1_tree_T384_noprefix | PASS (row) |
| R:129 | 0.010 | S016 | low, row 6 docling/method1_tree_T384_noprefix | PASS (row) |
| R:129 | 0.137 | S016 | high, row 6 docling/method1_tree_T384_noprefix | PASS (row) |
| R:129 | 0.025 | S016 | holm_p, row 6 docling/method1_tree_T384_noprefix | PASS (row) |
| R:131 | +0.048 | S016 | difference, row 3 docling/langchain_default_noprefix | PASS (row) |
| R:131 | 0.002 | S016 | low, row 3 docling/langchain_default_noprefix | PASS (row) |
| R:131 | 0.099 | S016 | high, row 3 docling/langchain_default_noprefix | PASS (row) |
| R:131 | 0.176 | S016 | holm_p, row 3 docling/langchain_default_noprefix | PASS (row) |
| R:131 | +0.10 | S016 | high, row 3 docling/langchain_default_noprefix | PASS (row) |
| R:132 | +0.12 | S016 | difference, row 2 | PASS (value only) |
| R:134 | 0.75 | S018 | recall, row 3 | PASS (value only) |
| R:134 | 0.43 | S015 | f1, row 3 | PASS (value only) |
| R:135 | 0.75 | S018 | recall, row 3 | PASS (value only) |
| R:135 | 0.64 | S018 | recall, row 7 | PASS (value only) |
| R:136 | 25 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:136 | 10 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:137 | +0.243 | S019 | difference, row 6 docling_ocr_tesseract/fixed_token_size256_ov | PASS (row) |
| R:137 | 0.036 | S019 | holm_p, row 6 docling_ocr_tesseract/fixed_token_size256_ov | PASS (row) |
| R:137 | 25 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:138 | 40 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| R:138 | 70% | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| R:138 | 0.48 | S015 | f1, row 6 | PASS (value only) |
| R:139 | 12 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:139 | 0.86 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:140 | 0.000 | S014 | case, row 2 | PASS (value only) |
| R:140 | 2 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:140 | 0.001 | S017 | difference, row 4 | PASS (value only) |
| R:152 | 84 | S020 | aggregate | PASS (recomputed) |
| R:152 | 970 | S020 | aggregate | PASS (recomputed) |
| R:152 | 8.7% | S020 | aggregate | PASS (recomputed) |
| R:152 | 92 | S020 | aggregate | PASS (recomputed) |
| R:152 | 970 | S020 | aggregate | PASS (recomputed) |
| R:152 | 9.5% | S020 | aggregate | PASS (recomputed) |
| R:153 | 121 | S020 | aggregate | PASS (recomputed) |
| R:153 | 742 | S020 | aggregate | PASS (recomputed) |
| R:153 | 16.3% | S020 | aggregate | PASS (recomputed) |
| R:153 | 205 | S020 | aggregate | PASS (recomputed) |
| R:153 | 742 | S020 | aggregate | PASS (recomputed) |
| R:153 | 27.6% | S020 | aggregate | PASS (recomputed) |
| R:155 | 2% | S020 | aggregate | PASS (recomputed) |
| R:155 | 14% | S020 | aggregate | PASS (recomputed) |
| R:155 | 22% | S020 | aggregate | PASS (recomputed) |
| R:155 | 37% | S020 | aggregate | PASS (recomputed) |
| R:157 | 110 | S020 | total, row 14 docling/scanned_rq5/MP-DocVQA | PASS (row) |
| R:157 | 110 | S020 | total, row 14 docling/scanned_rq5/MP-DocVQA | PASS (row) |
| R:157 | 64 | S020 | aggregate | PASS (recomputed) |
| R:157 | 110 | S020 | total, row 14 docling/scanned_rq5/MP-DocVQA | PASS (row) |
| R:157 | 58% | S020 | drop_rate, row 14 docling/scanned_rq5/MP-DocVQA | PASS (row) |
| R:157 | 67 | S020 | aggregate | PASS (recomputed) |
| R:157 | 110 | S020 | total, row 14 docling/scanned_rq5/MP-DocVQA | PASS (row) |
| R:157 | 61% | S020 | drop_rate, row 28 docling_ocr_tesseract/scanned_rq5/MP-DocVQA | PASS (row) |
| R:158 | 31 | S020 | aggregate | PASS (recomputed) |
| R:158 | 17 | S020 | aggregate | PASS (recomputed) |
| R:158 | 2 | S020 | aggregate | PASS (recomputed) |
| R:158 | 9 | S020 | aggregate | PASS (recomputed) |
| R:159 | 3 | S020 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:172 | 0.904 | S021 | aggregate | PASS (recomputed) |
| R:173 | 0.964 | S021 | aggregate | PASS (recomputed) |
| R:173 | 0.968 | S021 | aggregate | PASS (recomputed) |
| R:174 | 0.53 | S021 | recall10, row 905 | PASS (row) |
| R:174 | 0.62 | S021 | recall4000, row 905 | PASS (row) |
| R:175 | 0.622 | S021 | aggregate | PASS (recomputed) |
| R:175 | 0.632 | S021 | aggregate | PASS (recomputed) |
| R:175 | 0.742 | S021 | aggregate | PASS (recomputed) |
| R:176 | 1024 | S021 | aggregate | PASS (recomputed) |
| R:176 | 0.748 | S021 | aggregate | PASS (recomputed) |
| R:177 | 0.925 | S021 | aggregate | PASS (recomputed) |
| R:177 | 0.928 | S021 | aggregate | PASS (recomputed) |
| R:178 | 220 | S021 | aggregate | PASS (recomputed) |
| R:178 | 380 | S021 | aggregate | PASS (recomputed) |
| R:182 | 0.624 | S021 | aggregate | PASS (recomputed) |
| R:182 | 0.743 | S021 | aggregate | PASS (recomputed) |
| R:182 | 0.932 | S021 | aggregate | PASS (recomputed) |
| R:186 | 19 | S022 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:186 | 28 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:187 | 24 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:190 | 256 | S023 | aggregate | PASS (recomputed) |
| R:190 | 1,024 | S023 | aggregate | PASS (recomputed) |
| R:190 | 4 | S023 | aggregate | PASS (recomputed) |
| R:190 | 2 | S023 | aggregate | PASS (recomputed) |
| R:192 | +0.113 | S023 | aggregate | PASS (recomputed) |
| R:192 | +0.203 | S023 | aggregate | PASS (recomputed) |
| R:192 | 8 | S023 | aggregate | PASS (recomputed) |
| R:193 | −0.088 | S023 | aggregate | PASS (recomputed) |
| R:193 | −0.137 | S023 | aggregate | PASS (recomputed) |
| R:193 | 8 | S023 | aggregate | PASS (recomputed) |
| R:194 | +0.106 | S023 | aggregate | PASS (recomputed) |
| R:194 | +0.150 | S023 | aggregate | PASS (recomputed) |
| R:194 | 8 | S023 | aggregate | PASS (recomputed) |
| R:196 | 24 | S023 | aggregate | PASS (recomputed) |
| R:196 | 0.036 | S023 | aggregate | PASS (recomputed) |
| R:196 | 0.000 | S023 | aggregate | PASS (recomputed) |
| R:196 | 2 | S023 | aggregate | PASS (recomputed) |
| R:198 | 4,000 | S023 | aggregate | PASS (recomputed) |
| R:198 | 8 | S023 | aggregate | PASS (recomputed) |
| R:199 | +0.31 | S023 | lift, row 172 docling/method1_tree/method1_tree_T640_nopre | PASS (row) |
| R:199 | +0.40 | S022 | difference, row 22 docling/langchain_recursive/budget | PASS (row) |
| R:199 | +0.345 | S022 | difference, row 3 docling/fixed_token/budget | PASS (row) |
| R:199 | 250 | S023 | cut, row 172 docling/method1_tree/method1_tree_T640_nopre | PASS (row) |
| R:199 | +0.02 | S023 | random_recall, row 172 docling/method1_tree/method1_tree_T640_nopre | PASS (row) |
| R:199 | +0.05 | S023 | random_recall, row 413 pdfplumber/langchain_recursive/langchain_rec | PASS (row) |
| R:199 | 4,000 | S024 | budgets[5], row stack | PASS (row) |
| R:200 | 1,024 | S023 | aggregate | PASS (recomputed) |
| R:200 | 3.5 | S023 | aggregate | PASS (recomputed) |
| R:200 | 4.0 | S023 | aggregate | PASS (recomputed) |
| R:200 | 256 | S023 | aggregate | PASS (recomputed) |
| R:211 | 19 | S025 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:211 | 17 | S026 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:216 | 121.2 | S027 | chunks, row 2 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:216 | 35,789 | S027 | index_tokens, row 2 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:216 | 295 | S027 | tokens_per_chunk, row 2 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:216 | 0.789 | S027 | recall, row 2 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:217 | 109.2 | S027 | chunks, row 3 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:217 | 35,794 | S027 | index_tokens, row 3 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:217 | 328 | S027 | tokens_per_chunk, row 3 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:217 | 0.768 | S027 | recall, row 3 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:218 | 117.1 | S027 | chunks, row 4 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:218 | 35,792 | S027 | index_tokens, row 4 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:218 | 306 | S027 | tokens_per_chunk, row 4 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:218 | 0.797 | S027 | recall, row 4 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:219 | 100.5 | S027 | chunks, row 5 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:219 | 31,855 | S027 | index_tokens, row 5 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:219 | 317 | S027 | tokens_per_chunk, row 5 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:219 | 0.783 | S027 | recall, row 5 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:220 | 93.8 | S027 | chunks, row 6 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:220 | 31,855 | S027 | index_tokens, row 6 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:220 | 339 | S027 | tokens_per_chunk, row 6 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:220 | 0.785 | S027 | recall, row 6 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:221 | 101.5 | S027 | chunks, row 7 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:221 | 31,855 | S027 | index_tokens, row 7 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:221 | 314 | S027 | tokens_per_chunk, row 7 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:221 | 0.767 | S027 | recall, row 7 tuning/data/results/p4/P4-LOCAL-20261105-1_f | PASS (row) |
| R:222 | 214.7 | S027 | chunks, row 8 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:222 | 63,545 | S027 | index_tokens, row 8 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:222 | 296 | S027 | tokens_per_chunk, row 8 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:222 | 0.752 | S027 | recall, row 8 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:223 | 194.1 | S027 | chunks, row 9 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:223 | 63,552 | S027 | index_tokens, row 9 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:223 | 327 | S027 | tokens_per_chunk, row 9 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:223 | 0.701 | S027 | recall, row 9 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:224 | 204.8 | S027 | chunks, row 10 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:224 | 63,549 | S027 | index_tokens, row 10 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:224 | 310 | S027 | tokens_per_chunk, row 10 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:224 | 0.710 | S027 | recall, row 10 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:225 | 173.1 | S027 | chunks, row 11 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:225 | 56,179 | S027 | index_tokens, row 11 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:225 | 325 | S027 | tokens_per_chunk, row 11 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:225 | 0.772 | S027 | recall, row 11 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:226 | 162.9 | S027 | chunks, row 12 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:226 | 56,179 | S027 | index_tokens, row 12 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:226 | 345 | S027 | tokens_per_chunk, row 12 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:226 | 0.736 | S027 | recall, row 12 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:227 | 180.6 | S027 | chunks, row 13 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:227 | 56,179 | S027 | index_tokens, row 13 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:227 | 311 | S027 | tokens_per_chunk, row 13 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:227 | 0.749 | S027 | recall, row 13 held_out/data/results/p4/P4-FINAL-20261106-1 | PASS (row) |
| R:230 | 6 | S026 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:230 | 11% | S026 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:234 | -14 | S026 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:234 | -15 | S026 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:234 | 25 | S028 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:235 | 25 | S028 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:236 | 19 | S026 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:236 | 0 | S026 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:240 | 271,032 | S029 | aggregate | PASS (recomputed) |
| R:240 | 964 | S029 | aggregate | PASS (recomputed) |
| R:240 | 10,744 | S029 | aggregate | PASS (recomputed) |
| R:240 | 35,788 | S030 | index_tokens, row 98 docling/llm_regex_run1_noprefix | PASS (row) |
| R:240 | 0.607 | S030 | recall, row 98 docling/llm_regex_run1_noprefix | PASS (row) |
| R:241 | 271,032 | S029 | aggregate | PASS (recomputed) |
| R:241 | 826 | S029 | aggregate | PASS (recomputed) |
| R:241 | 10,740 | S029 | aggregate | PASS (recomputed) |
| R:241 | 35,788 | S030 | index_tokens, row 93 docling/llm_regex_run2_noprefix | PASS (row) |
| R:241 | 0.629 | S030 | recall, row 93 docling/llm_regex_run2_noprefix | PASS (row) |
| R:242 | 271,032 | S029 | aggregate | PASS (recomputed) |
| R:242 | 835 | S029 | aggregate | PASS (recomputed) |
| R:242 | 10,740 | S029 | aggregate | PASS (recomputed) |
| R:242 | 35,788 | S030 | index_tokens, row 97 docling/llm_regex_run3_noprefix | PASS (row) |
| R:242 | 0.621 | S030 | recall, row 97 docling/llm_regex_run3_noprefix | PASS (row) |
| R:243 | 274,997 | S029 | aggregate | PASS (recomputed) |
| R:243 | 1,104 | S029 | aggregate | PASS (recomputed) |
| R:243 | 10,891 | S029 | aggregate | PASS (recomputed) |
| R:243 | 31,855 | S030 | index_tokens, row 80 pdfplumber/llm_regex_run1_noprefix | PASS (row) |
| R:243 | 0.656 | S030 | recall, row 80 pdfplumber/llm_regex_run1_noprefix | PASS (row) |
| R:244 | 274,997 | S029 | aggregate | PASS (recomputed) |
| R:244 | 1,136 | S029 | aggregate | PASS (recomputed) |
| R:244 | 10,893 | S029 | aggregate | PASS (recomputed) |
| R:244 | 31,855 | S030 | index_tokens, row 83 pdfplumber/llm_regex_run2_noprefix | PASS (row) |
| R:244 | 0.651 | S030 | recall, row 83 pdfplumber/llm_regex_run2_noprefix | PASS (row) |
| R:245 | 274,997 | S029 | aggregate | PASS (recomputed) |
| R:245 | 1,043 | S029 | aggregate | PASS (recomputed) |
| R:245 | 10,893 | S029 | aggregate | PASS (recomputed) |
| R:245 | 31,855 | S030 | index_tokens, row 85 pdfplumber/llm_regex_run3_noprefix | PASS (row) |
| R:245 | 0.648 | S030 | recall, row 85 pdfplumber/llm_regex_run3_noprefix | PASS (row) |
| R:248 | 30% | S026 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:248 | 34% | S026 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:249 | 22 | S026 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:249 | 100 | S025 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:259 | 0.772 | S031 | best_recall, row 13 held_out/P3-FINAL-20261106-1/hybrid/primary | PASS (row) |
| R:259 | 15 | S031 | tied, row 13 held_out/P3-FINAL-20261106-1/hybrid/primary | PASS (row) |
| R:259 | −0.007 | S031 | gap, row 13 held_out/P3-FINAL-20261106-1/hybrid/primary | PASS (row) |
| R:259 | −0.045 | S031 | gap_low, row 13 held_out/P3-FINAL-20261106-1/hybrid/primary | PASS (row) |
| R:259 | 0.023 | S031 | gap_high, row 13 held_out/P3-FINAL-20261106-1/hybrid/primary | PASS (row) |
| R:260 | 0.779 | S031 | best_recall, row 16 held_out/P3-FINAL-20261106-1/bm25/primary | PASS (row) |
| R:260 | 15 | S031 | tied, row 16 held_out/P3-FINAL-20261106-1/bm25/primary | PASS (row) |
| R:260 | 0.756 | S031 | m1_T384_pdfplumber, row 16 held_out/P3-FINAL-20261106-1/bm25/primary | PASS (row) |
| R:260 | −0.029 | S031 | gap, row 16 held_out/P3-FINAL-20261106-1/bm25/primary | PASS (row) |
| R:260 | −0.079 | S031 | gap_low, row 16 held_out/P3-FINAL-20261106-1/bm25/primary | PASS (row) |
| R:260 | 0.013 | S031 | gap_high, row 16 held_out/P3-FINAL-20261106-1/bm25/primary | PASS (row) |
| R:261 | 0.775 | S031 | best_recall, row 19 held_out/P3-FINAL-20261106-1/dense/primary | PASS (row) |
| R:261 | 14 | S031 | tied, row 19 held_out/P3-FINAL-20261106-1/dense/primary | PASS (row) |
| R:261 | −0.003 | S031 | gap, row 19 held_out/P3-FINAL-20261106-1/dense/primary | PASS (row) |
| R:261 | −0.074 | S031 | gap_low, row 19 held_out/P3-FINAL-20261106-1/dense/primary | PASS (row) |
| R:261 | 0.055 | S031 | gap_high, row 19 held_out/P3-FINAL-20261106-1/dense/primary | PASS (row) |
| R:262 | 0.802 | S031 | best_recall, row 4 tuning/P3-LOCAL-20261105-4/hybrid/primary | PASS (row) |
| R:262 | 20 | S031 | tied, row 4 tuning/P3-LOCAL-20261105-4/hybrid/primary | PASS (row) |
| R:262 | 0.783 | S031 | m1_T384_pdfplumber, row 4 tuning/P3-LOCAL-20261105-4/hybrid/primary | PASS (row) |
| R:262 | −0.001 | S031 | gap, row 4 tuning/P3-LOCAL-20261105-4/hybrid/primary | PASS (row) |
| R:262 | −0.032 | S031 | gap_low, row 4 tuning/P3-LOCAL-20261105-4/hybrid/primary | PASS (row) |
| R:262 | 0.030 | S031 | gap_high, row 4 tuning/P3-LOCAL-20261105-4/hybrid/primary | PASS (row) |
| R:263 | 0.804 | S031 | best_recall, row 7 tuning/P3-LOCAL-20261105-4/bm25/primary | PASS (row) |
| R:263 | 15 | S031 | tied, row 7 tuning/P3-LOCAL-20261105-4/bm25/primary | PASS (row) |
| R:263 | 0.756 | S031 | m1_T384_pdfplumber, row 7 tuning/P3-LOCAL-20261105-4/bm25/primary | PASS (row) |
| R:263 | −0.005 | S031 | gap, row 7 tuning/P3-LOCAL-20261105-4/bm25/primary | PASS (row) |
| R:263 | −0.037 | S031 | gap_low, row 7 tuning/P3-LOCAL-20261105-4/bm25/primary | PASS (row) |
| R:263 | 0.033 | S031 | gap_high, row 7 tuning/P3-LOCAL-20261105-4/bm25/primary | PASS (row) |
| R:264 | 0.783 | S031 | best_recall, row 10 tuning/P3-LOCAL-20261105-4/dense/primary | PASS (row) |
| R:264 | 9 | S031 | tied, row 10 tuning/P3-LOCAL-20261105-4/dense/primary | PASS (row) |
| R:264 | 0.775 | S031 | m1_T384_pdfplumber, row 10 tuning/P3-LOCAL-20261105-4/dense/primary | PASS (row) |
| R:264 | −0.015 | S031 | gap, row 10 tuning/P3-LOCAL-20261105-4/dense/primary | PASS (row) |
| R:264 | −0.048 | S031 | gap_low, row 10 tuning/P3-LOCAL-20261105-4/dense/primary | PASS (row) |
| R:264 | 0.016 | S031 | gap_high, row 10 tuning/P3-LOCAL-20261105-4/dense/primary | PASS (row) |
| R:267 | 0 | S032 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:329 | 650 | S032 | aggregate | PASS (recomputed) |
| R:333 | 19.5 | S032 | aggregate | PASS (recomputed) |
| R:333 | 13.4 | S032 | aggregate | PASS (recomputed) |
| R:333 | 3.1 | S032 | aggregate | PASS (recomputed) |
| R:333 | 3.1 | S032 | aggregate | PASS (recomputed) |
| R:333 | 0.35 | S032 | aggregate | PASS (recomputed) |
| R:334 | 10.8 | S032 | aggregate | PASS (recomputed) |
| R:334 | 5.3 | S032 | aggregate | PASS (recomputed) |
| R:334 | 5.5 | S032 | aggregate | PASS (recomputed) |
| R:334 | 0.64 | S032 | aggregate | PASS (recomputed) |
| R:335 | 360 | S032 | aggregate | PASS (recomputed) |
| R:335 | 4.0 | S032 | aggregate | PASS (recomputed) |
| R:335 | 0 | S032 | aggregate | PASS (recomputed) |
| R:336 | 640 | S032 | aggregate | PASS (recomputed) |
| R:336 | 2,301 | S032 | aggregate | PASS (recomputed) |
| R:336 | 0 | S032 | aggregate | PASS (recomputed) |
| R:337 | 86 | S032 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:337 | 0 | S032 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:338 | 1,711 | S032 | paid_credits, row 7 | PASS (value only) |
| R:338 | 0 | S032 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:341 | 2,301 | S032 | aggregate | PASS (recomputed) |
| R:342 | 1,661 | S032 | aggregate | PASS (recomputed) |
| R:342 | -1 | S032 | aggregate | PASS (recomputed) |
| R:344 | 3.5 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:344 | 0 | S033 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:346 | 500 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:353 | 3 | S034 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:353 | 19 | S034 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:354 | 570 | S035 | aggregate | PASS (recomputed) |
| R:354 | 860 | S035 | aggregate | PASS (recomputed) |
| R:354 | 8.2 | S035 | aggregate | PASS (recomputed) |
| R:356 | 171 | S036 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:356 | 530 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:361 | 26 | S037 | setups, row 4 all tuning/primary | PASS (row) |
| R:361 | 0.802 | S037 | best_recall, row 4 all tuning/primary | PASS (row) |
| R:361 | 20 | S037 | tied, row 4 all tuning/primary | PASS (row) |
| R:361 | −0.001 | S037 | gap, row 4 all tuning/primary | PASS (row) |
| R:361 | −0.032 | S037 | gap_low, row 4 all tuning/primary | PASS (row) |
| R:361 | 0.030 | S037 | gap_high, row 4 all tuning/primary | PASS (row) |
| R:361 | 0.791 | S037 | best_recall, row 7 without Indian/primary | PASS (row) |
| R:361 | 15 | S037 | tied, row 7 without Indian/primary | PASS (row) |
| R:361 | −0.014 | S037 | gap, row 7 without Indian/primary | PASS (row) |
| R:361 | −0.044 | S037 | gap_low, row 7 without Indian/primary | PASS (row) |
| R:361 | 0.014 | S037 | gap_high, row 7 without Indian/primary | PASS (row) |
| R:362 | 100 | S037 | setups, row 2 all tuning/full | PASS (row) |
| R:362 | 0.802 | S037 | best_recall, row 2 all tuning/full | PASS (row) |
| R:362 | 32 | S037 | tied, row 2 all tuning/full | PASS (row) |
| R:362 | −0.015 | S037 | gap, row 2 all tuning/full | PASS (row) |
| R:362 | −0.046 | S037 | gap_low, row 2 all tuning/full | PASS (row) |
| R:362 | 0.016 | S037 | gap_high, row 2 all tuning/full | PASS (row) |
| R:362 | 0.791 | S037 | best_recall, row 5 without Indian/full | PASS (row) |
| R:362 | 24 | S037 | tied, row 5 without Indian/full | PASS (row) |
| R:362 | −0.034 | S037 | gap, row 5 without Indian/full | PASS (row) |
| R:362 | −0.066 | S037 | gap_low, row 5 without Indian/full | PASS (row) |
| R:362 | −0.003 | S037 | gap_high, row 5 without Indian/full | PASS (row) |
| R:363 | 44 | S037 | setups, row 3 all tuning/original | PASS (row) |
| R:363 | 0.801 | S037 | best_recall, row 3 all tuning/original | PASS (row) |
| R:363 | 7 | S037 | tied, row 3 all tuning/original | PASS (row) |
| R:363 | −0.034 | S037 | gap, row 3 all tuning/original | PASS (row) |
| R:363 | −0.066 | S037 | gap_low, row 3 all tuning/original | PASS (row) |
| R:363 | −0.003 | S037 | gap_high, row 3 all tuning/original | PASS (row) |
| R:363 | 0.791 | S037 | best_recall, row 6 without Indian/original | PASS (row) |
| R:363 | 5 | S037 | tied, row 6 without Indian/original | PASS (row) |
| R:363 | −0.055 | S037 | gap, row 6 without Indian/original | PASS (row) |
| R:363 | −0.086 | S037 | gap_low, row 6 without Indian/original | PASS (row) |
| R:363 | −0.025 | S037 | gap_high, row 6 without Indian/original | PASS (row) |
| R:364 | 26 | S001 | setups, row stack.summary.primary | PASS (row) |
| R:364 | 0.772 | S001 | best_single_recall, row stack.summary.primary | PASS (row) |
| R:364 | 15 | S001 | tied_with_best, row stack.summary.primary | PASS (row) |
| R:364 | −0.007 | S001 | gap, row stack.summary.primary | PASS (row) |
| R:364 | −0.045 | S001 | gap_interval[0], row stack.summary.primary | PASS (row) |
| R:364 | 0.023 | S001 | gap_interval[1], row stack.summary.primary | PASS (row) |
| R:364 | 0.758 | S038 | best_recall, row 7 without Indian/primary | PASS (row) |
| R:364 | 17 | S001 | documents, row stack.summary.primary | PASS (row) |
| R:364 | −0.007 | S001 | gap, row stack.summary.primary | PASS (row) |
| R:364 | −0.047 | S038 | gap_low, row 7 without Indian/primary | PASS (row) |
| R:364 | 0.028 | S038 | gap_high, row 7 without Indian/primary | PASS (row) |
| R:365 | 98 | S001 | setups, row stack.summary.full | PASS (row) |
| R:365 | 0.773 | S001 | best_single_recall, row stack.summary.full | PASS (row) |
| R:365 | 23 | S001 | tied_with_best, row stack.summary.full | PASS (row) |
| R:365 | −0.056 | S001 | gap, row stack.summary.full | PASS (row) |
| R:365 | −0.108 | S001 | gap_interval[0], row stack.summary.full | PASS (row) |
| R:365 | −0.010 | S001 | gap_interval[1], row stack.summary.full | PASS (row) |
| R:365 | 0.761 | S038 | best_recall, row 5 without Indian/full | PASS (row) |
| R:365 | 26 | S038 | tied, row 5 without Indian/full | PASS (row) |
| R:365 | −0.070 | S038 | gap, row 5 without Indian/full | PASS (row) |
| R:365 | −0.127 | S038 | gap_low, row 5 without Indian/full | PASS (row) |
| R:365 | −0.022 | S038 | gap_high, row 5 without Indian/full | PASS (row) |
| R:366 | 42 | S001 | setups, row stack.summary.original | PASS (row) |
| R:366 | 0.756 | S001 | best_single_recall, row stack.summary.original | PASS (row) |
| R:366 | 17 | S001 | documents, row stack.summary.original | PASS (row) |
| R:366 | −0.042 | S001 | gap, row stack.summary.original | PASS (row) |
| R:366 | −0.084 | S001 | gap_interval[0], row stack.summary.original | PASS (row) |
| R:366 | 0.002 | S001 | gap_interval[1], row stack.summary.original | PASS (row) |
| R:366 | 0.749 | S038 | best_recall, row 6 without Indian/original | PASS (row) |
| R:366 | 12 | S038 | tied, row 6 without Indian/original | PASS (row) |
| R:366 | −0.050 | S038 | gap, row 6 without Indian/original | PASS (row) |
| R:366 | −0.094 | S038 | gap_low, row 6 without Indian/original | PASS (row) |
| R:366 | −0.006 | S038 | gap_high, row 6 without Indian/original | PASS (row) |
| R:368 | 19 | S039 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:368 | 860 | S039 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:368 | 16 | S040 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:368 | 290 | S039 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:368 | 17 | S040 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:368 | 530 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:368 | 16 | S040 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:368 | 359 | S040 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:372 | −0.007 | S001 | gap, row stack.summary.primary | PASS (value only) |
| R:372 | 20 | S039 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:375 | −0.92 | S034 | spearman, row 4 | PASS (value only) |
| R:375 | −0.97 | S034 | spearman, row 2 | PASS (value only) |
| R:376 | −0.87 | S034 | spearman, row 10 without Indian/docling | PASS (row) |
| R:376 | −0.95 | S034 | spearman, row 3 all tuning/docling | PASS (row) |
| R:376 | 215 | S002 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:376 | 404 | S034 | best_size, row 3 all tuning/docling | PASS (row) |
| R:376 | 216 | S034 | best_size, row 8 without Indian/docling | PASS (row) |
| R:376 | 402 | S034 | best_size, row 10 without Indian/docling | PASS (row) |
| R:376 | 8 | S041 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:381 | 1 | S042 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:384 | 20 | S042 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:384 | 600 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:388 | 20 | S042 | text, row 5 | PASS (row) |
| R:388 | 3 | S042 | text, row 5 | PASS (row) |
| R:388 | 0.150 | S042 | text, row 5 | PASS (row) |
| R:388 | 0.052 | S042 | text, row 5 | PASS (row) |
| R:388 | 0.360 | S042 | text, row 5 | PASS (row) |
| R:388 | 8 | S042 | text, row 5 | PASS (row) |
| R:388 | 0.550 | S042 | text, row 5 | PASS (row) |
| R:388 | 0.342 | S042 | text, row 5 | PASS (row) |
| R:388 | 0.742 | S042 | text, row 5 | PASS (row) |
| R:389 | 20 | S042 | text, row 6 | PASS (row) |
| R:389 | 9 | S042 | text, row 6 | PASS (row) |
| R:389 | 0.450 | S042 | text, row 6 | PASS (row) |
| R:389 | 0.258 | S042 | text, row 6 | PASS (row) |
| R:389 | 0.658 | S042 | text, row 6 | PASS (row) |
| R:389 | 0 | S042 | text, row 6 | PASS (row) |
| R:389 | 0.450 | S042 | text, row 6 | PASS (row) |
| R:389 | 0.258 | S042 | text, row 6 | PASS (row) |
| R:389 | 0.658 | S042 | text, row 6 | PASS (row) |
| R:390 | 20 | S042 | text, row 7 | PASS (row) |
| R:390 | 8 | S042 | text, row 7 | PASS (row) |
| R:390 | 0.400 | S042 | text, row 7 | PASS (row) |
| R:390 | 0.219 | S042 | text, row 7 | PASS (row) |
| R:390 | 0.613 | S042 | text, row 7 | PASS (row) |
| R:390 | 0 | S042 | text, row 7 | PASS (row) |
| R:390 | 0.400 | S042 | text, row 7 | PASS (row) |
| R:390 | 0.219 | S042 | text, row 7 | PASS (row) |
| R:390 | 0.613 | S042 | text, row 7 | PASS (row) |
| R:391 | 60 | S042 | text, row 8 | PASS (row) |
| R:391 | 20 | S042 | text, row 8 | PASS (row) |
| R:391 | 0.333 | S042 | text, row 8 | PASS (row) |
| R:391 | 0.227 | S042 | text, row 8 | PASS (row) |
| R:391 | 0.459 | S042 | text, row 8 | PASS (row) |
| R:391 | 8 | S042 | text, row 8 | PASS (row) |
| R:391 | 0.133 | S043 | aggregate | PASS (recomputed) |
| R:391 | 0.069 | S043 | aggregate | PASS (recomputed) |
| R:391 | 0.242 | S043 | aggregate | PASS (recomputed) |
| R:391 | 0.467 | S042 | text, row 8 | PASS (row) |
| R:391 | 0.346 | S042 | text, row 8 | PASS (row) |
| R:391 | 0.591 | S042 | text, row 8 | PASS (row) |
| R:393 | 1 | S042 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:394 | 3 | S042 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:394 | 20 | S042 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:395 | 1 | S042 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:404 | 2,000 | S044 | budgets[2], row stack | PASS (value only) |
| R:406 | 6 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:411 | 0.791 | S046 | recall, row 4 docling/paragraph_group_noprefix | PASS (row) |
| R:411 | −0.010 | S046 | difference, row 4 docling/paragraph_group_noprefix | PASS (row) |
| R:411 | −0.059 | S046 | low, row 4 docling/paragraph_group_noprefix | PASS (row) |
| R:411 | 0.044 | S046 | high, row 4 docling/paragraph_group_noprefix | PASS (row) |
| R:411 | 0.710 | S046 | p, row 4 docling/paragraph_group_noprefix | PASS (row) |
| R:411 | −0.003 | S046 | difference, row 22 docling/paragraph_group_noprefix | PASS (row) |
| R:411 | −0.061 | S046 | low, row 22 docling/paragraph_group_noprefix | PASS (row) |
| R:411 | 0.056 | S046 | high, row 22 docling/paragraph_group_noprefix | PASS (row) |
| R:411 | 0.940 | S046 | p, row 22 docling/paragraph_group_noprefix | PASS (row) |
| R:412 | 0.745 | S046 | recall, row 3 docling/dynamic_token_noprefix | PASS (row) |
| R:412 | −0.055 | S046 | difference, row 3 docling/dynamic_token_noprefix | PASS (row) |
| R:412 | −0.108 | S046 | low, row 3 docling/dynamic_token_noprefix | PASS (row) |
| R:412 | −0.003 | S046 | high, row 3 docling/dynamic_token_noprefix | PASS (row) |
| R:412 | 0.082 | S046 | holm_p, row 3 docling/dynamic_token_noprefix | PASS (row) |
| R:412 | −0.044 | S046 | difference, row 21 docling/dynamic_token_noprefix | PASS (row) |
| R:412 | −0.106 | S046 | low, row 21 docling/dynamic_token_noprefix | PASS (row) |
| R:412 | 0.015 | S046 | high, row 21 docling/dynamic_token_noprefix | PASS (row) |
| R:412 | 0.268 | S046 | holm_p, row 21 docling/dynamic_token_noprefix | PASS (row) |
| R:413 | 0.717 | S046 | recall, row 6 pdfplumber/dynamic_token_noprefix | PASS (row) |
| R:413 | −0.086 | S046 | difference, row 6 pdfplumber/dynamic_token_noprefix | PASS (row) |
| R:413 | −0.170 | S046 | low, row 6 pdfplumber/dynamic_token_noprefix | PASS (row) |
| R:413 | −0.011 | S046 | high, row 6 pdfplumber/dynamic_token_noprefix | PASS (row) |
| R:413 | 0.075 | S046 | holm_p, row 6 pdfplumber/dynamic_token_noprefix | PASS (row) |
| R:413 | −0.087 | S046 | difference, row 24 pdfplumber/dynamic_token_noprefix | PASS (row) |
| R:413 | −0.180 | S046 | low, row 24 pdfplumber/dynamic_token_noprefix | PASS (row) |
| R:413 | 0.004 | S046 | high, row 24 pdfplumber/dynamic_token_noprefix | PASS (row) |
| R:413 | 0.174 | S046 | holm_p, row 24 pdfplumber/dynamic_token_noprefix | PASS (row) |
| R:414 | 0.719 | S046 | recall, row 2 docling/docling_hybrid_noprefix | PASS (row) |
| R:414 | −0.081 | S046 | difference, row 2 docling/docling_hybrid_noprefix | PASS (row) |
| R:414 | −0.122 | S046 | low, row 2 docling/docling_hybrid_noprefix | PASS (row) |
| R:414 | −0.039 | S046 | high, row 2 docling/docling_hybrid_noprefix | PASS (row) |
| R:414 | 0.01 | S046 | holm_p, row 20 docling/docling_hybrid_noprefix | PASS (row) |
| R:414 | −0.075 | S046 | difference, row 20 docling/docling_hybrid_noprefix | PASS (row) |
| R:414 | −0.124 | S046 | low, row 20 docling/docling_hybrid_noprefix | PASS (row) |
| R:414 | −0.028 | S046 | high, row 20 docling/docling_hybrid_noprefix | PASS (row) |
| R:414 | 0.008 | S046 | holm_p, row 20 docling/docling_hybrid_noprefix | PASS (row) |
| R:415 | 0.653 | S046 | recall, row 5 docling/section_table_prefix | PASS (row) |
| R:415 | −0.148 | S046 | difference, row 5 docling/section_table_prefix | PASS (row) |
| R:415 | −0.208 | S046 | low, row 5 docling/section_table_prefix | PASS (row) |
| R:415 | −0.078 | S046 | high, row 5 docling/section_table_prefix | PASS (row) |
| R:415 | 0.01 | S044 | without Indian[4], row stack.expected_primary | PASS (row) |
| R:415 | −0.127 | S046 | difference, row 23 docling/section_table_prefix | PASS (row) |
| R:415 | −0.197 | S046 | low, row 23 docling/section_table_prefix | PASS (row) |
| R:415 | −0.051 | S046 | high, row 23 docling/section_table_prefix | PASS (row) |
| R:415 | 0.01 | S044 | without Indian[4], row stack.expected_primary | PASS (row) |
| R:416 | 0.618 | S046 | recall, row 7 pdfplumber/section_table_prefix | PASS (row) |
| R:416 | −0.184 | S046 | difference, row 7 pdfplumber/section_table_prefix | PASS (row) |
| R:416 | −0.253 | S046 | low, row 7 pdfplumber/section_table_prefix | PASS (row) |
| R:416 | −0.119 | S046 | high, row 7 pdfplumber/section_table_prefix | PASS (row) |
| R:416 | 0.01 | S046 | p, row 17 docling/section_table_prefix | PASS (row) |
| R:416 | −0.158 | S046 | difference, row 25 pdfplumber/section_table_prefix | PASS (row) |
| R:416 | −0.228 | S046 | low, row 25 pdfplumber/section_table_prefix | PASS (row) |
| R:416 | −0.092 | S046 | high, row 25 pdfplumber/section_table_prefix | PASS (row) |
| R:416 | 0.01 | S046 | p, row 17 docling/section_table_prefix | PASS (row) |
| R:420 | 32 | S044 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:421 | 26 | S044 | setups, row stack.summary.all / primary | PASS (row) |
| R:421 | 0.802 | S044 | best_recall, row stack.summary.all / primary | PASS (row) |
| R:421 | −0.001 | S044 | gap, row stack.summary.all / primary | PASS (row) |
| R:421 | −0.032 | S044 | gap_low, row stack.summary.all / primary | PASS (row) |
| R:421 | 0.030 | S044 | gap_high, row stack.summary.all / primary | PASS (row) |
| R:425 | 32 | S044 | setups, row stack.summary.all / primary + new | PASS (row) |
| R:425 | 19 | S044 | documents, row stack.summary.all / primary + new | PASS (row) |
| R:425 | 860 | S044 | questions, row stack.summary.all / primary + new | PASS (row) |
| R:425 | 0.802 | S044 | best_recall, row stack.summary.all / primary + new | PASS (row) |
| R:425 | 22 | S044 | tied, row stack.summary.all / primary + new | PASS (row) |
| R:425 | +0.001 | S044 | gap, row stack.summary.all / primary + new | PASS (row) |
| R:425 | −0.039 | S044 | gap_low, row stack.summary.all / primary + new | PASS (row) |
| R:425 | 0.042 | S044 | gap_high, row stack.summary.all / primary + new | PASS (row) |
| R:426 | 32 | S044 | setups, row stack.summary.without Indian / primary + new | PASS (row) |
| R:426 | 16 | S044 | documents, row stack.summary.without Indian / primary + new | PASS (row) |
| R:426 | 290 | S044 | questions, row stack.summary.without Indian / primary + new | PASS (row) |
| R:426 | 0.791 | S044 | best_recall, row stack.summary.without Indian / primary + new | PASS (row) |
| R:426 | 16 | S044 | documents, row stack.summary.without Indian / primary + new | PASS (row) |
| R:426 | −0.016 | S044 | gap, row stack.summary.without Indian / primary + new | PASS (row) |
| R:426 | −0.048 | S044 | gap_low, row stack.summary.without Indian / primary + new | PASS (row) |
| R:426 | 0.014 | S044 | gap_high, row stack.summary.without Indian / primary + new | PASS (row) |
| R:428 | 107 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:428 | 9 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:429 | 0.860 | S045 | stored_reference_recall, row 110 | PASS (value only) |
| R:429 | 0.810 | S047 | recall, row 4 | PASS (value only) |
| R:430 | 0.779 | S048 | nearest_mean_recall, row 5 | PASS (value only) |
| R:430 | 0.716 | S047 | recall, row 3 | PASS (value only) |
| R:430 | 0 | S044 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:430 | −0.145 | S049 | difference, row 6 | PASS (row) |
| R:430 | −0.280 | S049 | low, row 6 | PASS (row) |
| R:430 | −0.008 | S049 | high, row 6 | PASS (row) |
| R:436 | −0.095 | S048 | residual, row 4 | PASS (value only) |
| R:436 | −0.086 | S046 | difference, row 6 | PASS (value only) |
| R:437 | 5,363 | S050 | row_chunks, row 5 | PASS (row) |
| R:437 | 5,171 | S050 | row_chunks_under_100, row 5 | PASS (row) |
| R:437 | 100 | S051 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:437 | 1,329 | S052 | table_chunks_above, row 3 | PASS (row) |
| R:437 | 2,538 | S052 | chunks_above, row 3 | PASS (row) |
| R:438 | 211 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:439 | 1,383 | S050 | unlocated, row 2 | PASS (row) |
| R:439 | 3,400 | S050 | hybrid_chunks, row 2 | PASS (row) |
| R:440 | 1,246 | S053 | characters, row 298 | PASS (value only) |
| R:446 | 1 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:446 | 1 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:446 | 128 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:447 | 1,056 | S054 | prefix_tokens_read, row 213 | PASS (value only) |
| R:447 | 84% | S054 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:448 | 88% | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:461 | 16 | S055 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:461 | 0 | S055 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:466 | +0.002 | S056 | gap, row 2 bge-m3/all tuning/hybrid | PASS (row) |
| R:466 | −0.030 | S056 | gap_low, row 2 bge-m3/all tuning/hybrid | PASS (row) |
| R:466 | 0.035 | S056 | gap_high, row 2 bge-m3/all tuning/hybrid | PASS (row) |
| R:467 | −0.015 | S056 | gap, row 3 bge-m3/all tuning/dense | PASS (row) |
| R:467 | −0.046 | S056 | gap_low, row 3 bge-m3/all tuning/dense | PASS (row) |
| R:467 | 0.015 | S056 | gap_high, row 3 bge-m3/all tuning/dense | PASS (row) |
| R:468 | 0 | S057 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:468 | 6 | S058 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:468 | 6 | S058 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:469 | 0 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:469 | 0 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:469 | 0 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:469 | 24 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:469 | 24 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:470 | −0.000 | S056 | gap, row 6 nomic/all tuning/hybrid | PASS (row) |
| R:470 | −0.036 | S056 | gap_low, row 6 nomic/all tuning/hybrid | PASS (row) |
| R:470 | 0.034 | S056 | gap_high, row 6 nomic/all tuning/hybrid | PASS (row) |
| R:471 | −0.012 | S056 | gap, row 7 nomic/all tuning/dense | PASS (row) |
| R:471 | −0.056 | S056 | gap_low, row 7 nomic/all tuning/dense | PASS (row) |
| R:471 | 0.036 | S056 | gap_high, row 7 nomic/all tuning/dense | PASS (row) |
| R:472 | 0 | S057 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:472 | 6 | S058 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:472 | 6 | S058 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:473 | 0 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:473 | 0 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:473 | 0 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:473 | 24 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:473 | 24 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:474 | −0.016 | S056 | gap, row 4 bge-m3/without Indian/hybrid | PASS (row) |
| R:474 | −0.048 | S056 | gap_low, row 4 bge-m3/without Indian/hybrid | PASS (row) |
| R:474 | 0.013 | S056 | gap_high, row 4 bge-m3/without Indian/hybrid | PASS (row) |
| R:475 | −0.026 | S056 | gap, row 5 bge-m3/without Indian/dense | PASS (row) |
| R:475 | −0.063 | S056 | gap_low, row 5 bge-m3/without Indian/dense | PASS (row) |
| R:475 | 0.008 | S056 | gap_high, row 5 bge-m3/without Indian/dense | PASS (row) |
| R:476 | 0 | S057 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:476 | 6 | S058 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:476 | 6 | S058 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:477 | 0 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:477 | 0 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:477 | 0 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:477 | 24 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:477 | 24 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:478 | −0.020 | S056 | gap, row 8 nomic/without Indian/hybrid | PASS (row) |
| R:478 | −0.056 | S056 | gap_low, row 8 nomic/without Indian/hybrid | PASS (row) |
| R:478 | 0.017 | S056 | gap_high, row 8 nomic/without Indian/hybrid | PASS (row) |
| R:479 | −0.022 | S056 | gap, row 9 nomic/without Indian/dense | PASS (row) |
| R:479 | −0.074 | S056 | gap_low, row 9 nomic/without Indian/dense | PASS (row) |
| R:479 | 0.035 | S056 | gap_high, row 9 nomic/without Indian/dense | PASS (row) |
| R:480 | 0 | S057 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:480 | 6 | S058 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:480 | 6 | S058 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:481 | 0 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:481 | 0 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:481 | 0 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:481 | 24 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:481 | 24 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:483 | 26 | S056 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:483 | 19 | S056 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:483 | 860 | S056 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:483 | 16 | S056 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:483 | 290 | S056 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:487 | 0.809 | S056 | best_recall, row 6 nomic/all tuning/hybrid | PASS (row) |
| R:487 | 17 | S056 | tied, row 6 nomic/all tuning/hybrid | PASS (row) |
| R:487 | 0.808 | S056 | oracle, row 6 nomic/all tuning/hybrid | PASS (row) |
| R:487 | −0.000 | S056 | gap, row 6 nomic/all tuning/hybrid | PASS (row) |
| R:487 | −0.036 | S056 | gap_low, row 6 nomic/all tuning/hybrid | PASS (row) |
| R:487 | 0.034 | S056 | gap_high, row 6 nomic/all tuning/hybrid | PASS (row) |
| R:488 | 0.758 | S056 | best_recall, row 7 nomic/all tuning/dense | PASS (row) |
| R:488 | 11 | S056 | tied, row 7 nomic/all tuning/dense | PASS (row) |
| R:488 | 0.747 | S056 | oracle, row 7 nomic/all tuning/dense | PASS (row) |
| R:488 | −0.012 | S056 | gap, row 7 nomic/all tuning/dense | PASS (row) |
| R:488 | −0.056 | S056 | gap_low, row 7 nomic/all tuning/dense | PASS (row) |
| R:488 | 0.036 | S056 | gap_high, row 7 nomic/all tuning/dense | PASS (row) |
| R:489 | 0.809 | S056 | best_recall, row 8 nomic/without Indian/hybrid | PASS (row) |
| R:489 | 10 | S056 | tied, row 8 nomic/without Indian/hybrid | PASS (row) |
| R:489 | 0.788 | S056 | oracle, row 8 nomic/without Indian/hybrid | PASS (row) |
| R:489 | −0.020 | S056 | gap, row 8 nomic/without Indian/hybrid | PASS (row) |
| R:489 | −0.056 | S056 | gap_low, row 8 nomic/without Indian/hybrid | PASS (row) |
| R:489 | 0.017 | S056 | gap_high, row 8 nomic/without Indian/hybrid | PASS (row) |
| R:490 | 0.745 | S056 | best_recall, row 9 nomic/without Indian/dense | PASS (row) |
| R:490 | 12 | S056 | tied, row 9 nomic/without Indian/dense | PASS (row) |
| R:490 | 0.723 | S056 | oracle, row 9 nomic/without Indian/dense | PASS (row) |
| R:490 | −0.022 | S056 | gap, row 9 nomic/without Indian/dense | PASS (row) |
| R:490 | −0.074 | S056 | gap_low, row 9 nomic/without Indian/dense | PASS (row) |
| R:490 | 0.035 | S056 | gap_high, row 9 nomic/without Indian/dense | PASS (row) |
| R:491 | 0.802 | S056 | best_recall, row 2 bge-m3/all tuning/hybrid | PASS (row) |
| R:491 | 21 | S056 | tied, row 2 bge-m3/all tuning/hybrid | PASS (row) |
| R:491 | 0.804 | S056 | oracle, row 2 bge-m3/all tuning/hybrid | PASS (row) |
| R:491 | +0.002 | S056 | gap, row 2 bge-m3/all tuning/hybrid | PASS (row) |
| R:491 | −0.030 | S056 | gap_low, row 2 bge-m3/all tuning/hybrid | PASS (row) |
| R:491 | 0.035 | S056 | gap_high, row 2 bge-m3/all tuning/hybrid | PASS (row) |
| R:492 | 0.783 | S056 | best_recall, row 3 bge-m3/all tuning/dense | PASS (row) |
| R:492 | 9 | S056 | tied, row 3 bge-m3/all tuning/dense | PASS (row) |
| R:492 | 0.768 | S056 | oracle, row 3 bge-m3/all tuning/dense | PASS (row) |
| R:492 | −0.015 | S056 | gap, row 3 bge-m3/all tuning/dense | PASS (row) |
| R:492 | −0.046 | S056 | gap_low, row 3 bge-m3/all tuning/dense | PASS (row) |
| R:492 | 0.015 | S056 | gap_high, row 3 bge-m3/all tuning/dense | PASS (row) |
| R:493 | 0.791 | S056 | best_recall, row 4 bge-m3/without Indian/hybrid | PASS (row) |
| R:493 | 15 | S056 | tied, row 4 bge-m3/without Indian/hybrid | PASS (row) |
| R:493 | 0.774 | S056 | oracle, row 4 bge-m3/without Indian/hybrid | PASS (row) |
| R:493 | −0.016 | S056 | gap, row 4 bge-m3/without Indian/hybrid | PASS (row) |
| R:493 | −0.048 | S056 | gap_low, row 4 bge-m3/without Indian/hybrid | PASS (row) |
| R:493 | 0.013 | S056 | gap_high, row 4 bge-m3/without Indian/hybrid | PASS (row) |
| R:494 | 0.763 | S056 | best_recall, row 5 bge-m3/without Indian/dense | PASS (row) |
| R:494 | 12 | S056 | tied, row 5 bge-m3/without Indian/dense | PASS (row) |
| R:494 | 0.737 | S056 | oracle, row 5 bge-m3/without Indian/dense | PASS (row) |
| R:494 | −0.026 | S056 | gap, row 5 bge-m3/without Indian/dense | PASS (row) |
| R:494 | −0.063 | S056 | gap_low, row 5 bge-m3/without Indian/dense | PASS (row) |
| R:494 | 0.008 | S056 | gap_high, row 5 bge-m3/without Indian/dense | PASS (row) |
| R:498 | 0.801 | S037 | oracle, row 4 all tuning/primary | PASS (row) |
| R:498 | −0.001 | S037 | gap, row 4 all tuning/primary | PASS (row) |
| R:499 | −0.032 | S039 | gap_interval[0], row stack.summary.all tuning / primary | PASS (row) |
| R:499 | 0.030 | S039 | gap_interval[1], row stack.summary.all tuning / primary | PASS (row) |
| R:499 | 20 | S039 | tied, row stack.summary.all tuning / primary | PASS (row) |
| R:499 | 0.777 | S037 | oracle, row 7 without Indian/primary | PASS (row) |
| R:499 | −0.014 | S037 | gap, row 7 without Indian/primary | PASS (row) |
| R:499 | −0.044 | S037 | gap_low, row 7 without Indian/primary | PASS (row) |
| R:499 | 0.014 | S037 | gap_high, row 7 without Indian/primary | PASS (row) |
| R:499 | 15 | S037 | tied, row 7 without Indian/primary | PASS (row) |
| R:499 | 8.2 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:499 | 8.6 | S057 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:500 | 8.2 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:502 | 750 | S059 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:502 | 1,250 | S039 | budget_p4, row stack | PASS (value only) |
| R:502 | 2,000 | S057 | resamples, row stack | PASS (value only) |
| R:503 | 34 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:503 | 17 | S040 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:503 | 34 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:504 | 8.6 | S057 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:506 | 6 | S058 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:508 | −0.951 | S059 | spearman, row 17 pdfplumber/langchain_recursive_size256_overl | PASS (row) |
| R:508 | −0.804 | S059 | spearman, row 15 docling/langchain_recursive_size384_overlap0 | PASS (row) |
| R:508 | −0.887 | S059 | spearman, row 14 docling/langchain_recursive_size256_overlap0 | PASS (row) |
| R:508 | −0.804 | S059 | spearman, row 15 docling/langchain_recursive_size384_overlap0 | PASS (row) |
| R:508 | −0.951 | S059 | spearman, row 17 pdfplumber/langchain_recursive_size256_overl | PASS (row) |
| R:508 | −0.934 | S059 | spearman, row 18 | PASS (value only) |
| R:508 | 215 | S059 | best_size, row 14 docling/langchain_recursive_size256_overlap0 | PASS (row) |
| R:508 | 305 | S059 | best_size, row 15 docling/langchain_recursive_size384_overlap0 | PASS (row) |
| R:509 | −0.941 | S059 | spearman, row 23 pdfplumber/langchain_recursive_size256_overl | PASS (row) |
| R:509 | −0.752 | S059 | spearman, row 21 docling/langchain_recursive_size384_overlap0 | PASS (row) |
| R:509 | −0.836 | S059 | spearman, row 20 docling/langchain_recursive_size384_overlap0 | PASS (row) |
| R:509 | −0.752 | S059 | spearman, row 21 docling/langchain_recursive_size384_overlap0 | PASS (row) |
| R:509 | −0.941 | S059 | spearman, row 23 pdfplumber/langchain_recursive_size256_overl | PASS (row) |
| R:509 | −0.904 | S059 | spearman, row 25 | PASS (value only) |
| R:509 | 216 | S059 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:509 | 304 | S059 | best_size, row 21 docling/langchain_recursive_size384_overlap0 | PASS (row) |
| R:510 | −0.946 | S059 | spearman, row 2 docling/langchain_recursive_size256_overlap0 | PASS (row) |
| R:510 | −0.738 | S059 | spearman, row 4 docling/sentence_sentences5_noprefix | PASS (row) |
| R:510 | −0.946 | S059 | spearman, row 2 docling/langchain_recursive_size256_overlap0 | PASS (row) |
| R:510 | −0.738 | S059 | spearman, row 4 docling/sentence_sentences5_noprefix | PASS (row) |
| R:510 | −0.924 | S059 | spearman, row 5 | PASS (value only) |
| R:510 | −0.863 | S059 | spearman, row 7 | PASS (value only) |
| R:510 | 215 | S059 | best_size, row 2 docling/langchain_recursive_size256_overlap0 | PASS (row) |
| R:510 | 404 | S059 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:511 | −0.890 | S059 | spearman, row 12 pdfplumber/langchain_recursive_size256_overl | PASS (row) |
| R:511 | −0.642 | S059 | spearman, row 10 docling/langchain_recursive_size512_overlap0 | PASS (row) |
| R:511 | −0.875 | S059 | spearman, row 8 docling/langchain_recursive_size256_overlap0 | PASS (row) |
| R:511 | −0.642 | S059 | spearman, row 10 docling/langchain_recursive_size512_overlap0 | PASS (row) |
| R:511 | −0.890 | S059 | spearman, row 12 pdfplumber/langchain_recursive_size256_overl | PASS (row) |
| R:511 | −0.784 | S059 | spearman, row 13 | PASS (value only) |
| R:511 | 216 | S059 | best_size, row 8 docling/langchain_recursive_size256_overlap0 | PASS (row) |
| R:511 | 402 | S059 | best_size, row 10 docling/langchain_recursive_size512_overlap0 | PASS (row) |
| R:513 | 256 | S060 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:513 | 1,024 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:513 | 2 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:513 | 24 | S039 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:514 | 19 | S039 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:514 | 16 | S039 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:514 | 8 | S041 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:516 | 0.05 | S055 | low, row 8 | PASS (value only) |
| R:518 | +0.101 | S055 | difference, row 58 docling/method1_tree/k | PASS (row) |
| R:518 | +0.268 | S055 | difference, row 62 | PASS (value only) |
| R:518 | −0.099 | S055 | difference, row 57 | PASS (value only) |
| R:518 | −0.062 | S055 | difference, row 54 docling/langchain_recursive/k | PASS (row) |
| R:518 | +0.101 | S055 | difference, row 58 docling/method1_tree/k | PASS (row) |
| R:518 | +0.165 | S055 | difference, row 52 | PASS (value only) |
| R:518 | 24 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:518 | 24 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:518 | 0 | S055 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:518 | 0.040 | S055 | holm_p, row 58 docling/method1_tree/k | PASS (row) |
| R:519 | +0.092 | S055 | difference, row 80 docling/method1_tree/budget | PASS (row) |
| R:519 | +0.258 | S055 | high, row 79 | PASS (value only) |
| R:519 | −0.114 | S055 | low, row 54 | PASS (value only) |
| R:519 | −0.071 | S055 | difference, row 78 docling/langchain_recursive/k | PASS (row) |
| R:519 | +0.111 | S055 | difference, row 82 docling/method1_tree/k | PASS (row) |
| R:519 | +0.179 | S055 | difference, row 88 | PASS (value only) |
| R:519 | 24 | S039 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:519 | 24 | S039 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:519 | 3 | S060 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:519 | 0.066 | S055 | holm_p, row 78 docling/langchain_recursive/k | PASS (row) |
| R:520 | +0.113 | S055 | difference, row 8 | PASS (value only) |
| R:520 | +0.203 | S055 | difference, row 14 | PASS (value only) |
| R:520 | −0.137 | S055 | difference, row 3 | PASS (value only) |
| R:520 | −0.088 | S055 | difference, row 18 | PASS (value only) |
| R:520 | +0.106 | S055 | difference, row 10 docling/method1_tree/k | PASS (row) |
| R:520 | +0.150 | S060 | random_recall, row 69 | PASS (value only) |
| R:520 | 24 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:520 | 24 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:520 | 0 | S055 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:520 | 0.036 | S055 | holm_p, row 10 docling/method1_tree/k | PASS (row) |
| R:521 | +0.095 | S060 | random_recall, row 2180 | PASS (value only) |
| R:521 | +0.186 | S055 | difference, row 38 | PASS (value only) |
| R:521 | −0.156 | S055 | difference, row 27 | PASS (value only) |
| R:521 | −0.104 | S055 | difference, row 12 | PASS (value only) |
| R:521 | +0.117 | S055 | difference, row 34 | PASS (value only) |
| R:521 | +0.159 | S055 | difference, row 40 | PASS (value only) |
| R:521 | 24 | S039 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:521 | 24 | S039 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:521 | 5 | S055 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:521 | 0.069 | S055 | holm_p, row 28 | PASS (value only) |
| R:523 | 0.05 | S055 | low, row 13 | PASS (value only) |
| R:523 | 5 | S055 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:523 | 8 | S041 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:524 | 0.055 | S055 | holm_p, row 34 | PASS (value only) |
| R:524 | 0.069 | S055 | holm_p, row 28 | PASS (value only) |
| R:524 | 3 | S060 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:525 | 0.066 | S060 | random_recall, row 303 | PASS (value only) |
| R:525 | 0 | S060 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:533 | 2 | S061 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:533 | -2 | S061 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:534 | -3 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:535 | 53 | S063 | aggregate | PASS (recomputed) |
| R:535 | 286 | S063 | aggregate | PASS (recomputed) |
| R:535 | 13 | S063 | aggregate | PASS (recomputed) |
| R:539 | 1 | S062 | held_out_1_best_rank, row 2 held-out 1/P4-FINAL-20261106-1/P3-FINAL-2026 | PASS (row) |
| R:539 | 17 | S062 | documents, row 2 held-out 1/P4-FINAL-20261106-1/P3-FINAL-2026 | PASS (row) |
| R:539 | 530 | S062 | questions, row 2 held-out 1/P4-FINAL-20261106-1/P3-FINAL-2026 | PASS (row) |
| R:539 | 0.772 | S062 | held_out_1_best_recall, row 2 held-out 1/P4-FINAL-20261106-1/P3-FINAL-2026 | PASS (row) |
| R:539 | 0.765 | S062 | oracle, row 2 held-out 1/P4-FINAL-20261106-1/P3-FINAL-2026 | PASS (row) |
| R:539 | −0.007 | S062 | gap, row 2 held-out 1/P4-FINAL-20261106-1/P3-FINAL-2026 | PASS (row) |
| R:539 | −0.045 | S062 | gap_low, row 2 held-out 1/P4-FINAL-20261106-1/P3-FINAL-2026 | PASS (row) |
| R:539 | 0.023 | S062 | gap_high, row 2 held-out 1/P4-FINAL-20261106-1/P3-FINAL-2026 | PASS (row) |
| R:540 | 52 | S064 | documents, row stack.summary.primary | PASS (row) |
| R:540 | 229 | S064 | questions, row stack.summary.primary | PASS (row) |
| R:540 | 0.836 | S064 | best_single_recall, row stack.summary.primary | PASS (row) |
| R:540 | 0.792 | S064 | oracle, row stack.summary.primary | PASS (row) |
| R:540 | −0.045 | S064 | gap, row stack.summary.primary | PASS (row) |
| R:540 | −0.096 | S064 | gap_interval[0], row stack.summary.primary | PASS (row) |
| R:540 | 0.002 | S064 | gap_interval[1], row stack.summary.primary | PASS (row) |
| R:541 | 52 | S065 | documents, row stack.summary.primary | PASS (row) |
| R:541 | 240 | S065 | questions, row stack.summary.primary | PASS (row) |
| R:541 | 0.838 | S065 | best_single_recall, row stack.summary.primary | PASS (row) |
| R:541 | 0.789 | S065 | oracle, row stack.summary.primary | PASS (row) |
| R:541 | −0.049 | S065 | gap, row stack.summary.primary | PASS (row) |
| R:541 | −0.101 | S065 | gap_interval[0], row stack.summary.primary | PASS (row) |
| R:541 | −0.001 | S065 | gap_interval[1], row stack.summary.primary | PASS (row) |
| R:542 | 29 | S066 | documents, row stack.summary.primary | PASS (row) |
| R:542 | 95 | S066 | questions, row stack.summary.primary | PASS (row) |
| R:542 | 0.916 | S066 | best_single_recall, row stack.summary.primary | PASS (row) |
| R:542 | 0.895 | S066 | oracle, row stack.summary.primary | PASS (row) |
| R:542 | −0.021 | S066 | gap, row stack.summary.primary | PASS (row) |
| R:542 | −0.058 | S066 | gap_interval[0], row stack.summary.primary | PASS (row) |
| R:542 | 0.018 | S066 | gap_interval[1], row stack.summary.primary | PASS (row) |
| R:543 | 69 | S067 | documents, row 2 pooled (secondary) | PASS (row) |
| R:543 | 759 | S067 | questions, row 2 pooled (secondary) | PASS (row) |
| R:543 | −0.014 | S067 | gap_oracle_minus_tuning_winner, row 2 pooled (secondary) | PASS (row) |
| R:543 | −0.059 | S067 | gap_low, row 2 pooled (secondary) | PASS (row) |
| R:543 | 0.030 | S067 | gap_high, row 2 pooled (secondary) | PASS (row) |
| R:546 | 2 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:546 | 3 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:546 | 1 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:546 | 2 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:546 | 0.828 | S062 | tuning_winner_recall, row 3 | PASS (value only) |
| R:546 | 0.826 | S062 | tuning_winner_recall, row 4 | PASS (value only) |
| R:546 | 0.916 | S062 | tuning_winner_recall, row 5 | PASS (value only) |
| R:547 | 20 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:547 | 1 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:548 | 7 | S068 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:548 | 11 | S068 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:548 | −0.042 | S064 | gap, row stack.summary.full | PASS (row) |
| R:548 | −0.093 | S064 | gap_interval[0], row stack.summary.full | PASS (row) |
| R:548 | 0.006 | S064 | gap_interval[1], row stack.summary.full | PASS (row) |
| R:548 | −0.053 | S069 | gap, row 3 without shape > 5%/docling/method1_tree_T256 | PASS (row) |
| R:548 | −0.105 | S069 | gap_low, row 3 without shape > 5%/docling/method1_tree_T256 | PASS (row) |
| R:548 | −0.005 | S069 | gap_high, row 3 without shape > 5%/docling/method1_tree_T256 | PASS (row) |
| R:549 | 18 | S070 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:549 | 2,000 | S061 | budget, row 10 | PASS (value only) |
| R:549 | 5 | S070 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:549 | 6 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:549 | 0 | S061 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:550 | −0.885 | S061 | spearman, row 2 P3-H2-20261124-1/docling/all | PASS (row) |
| R:550 | −0.830 | S061 | spearman, row 6 P3-H2-20261124-1/docling/all | PASS (row) |
| R:550 | −0.148 | S061 | spearman, row 10 P3-H2-20261124-1/docling/all | PASS (row) |
| R:550 | −0.714 | S061 | spearman, row 14 P3-H2-20261124-1/pdfplumber/all | PASS (row) |
| R:550 | −0.599 | S061 | spearman, row 18 P3-H2-20261124-1/pdfplumber/all | PASS (row) |
| R:550 | −0.231 | S061 | spearman, row 22 P3-H2-20261124-1/pdfplumber/all | PASS (row) |
| R:550 | 750 | S071 | budgets[0], row stack | PASS (row) |
| R:550 | 1,250 | S071 | budgets[1], row stack | PASS (row) |
| R:550 | 2,000 | S071 | budgets[2], row stack | PASS (row) |
| R:551 | 1 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:551 | 23 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:555 | 4 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:556 | 300 | S072 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:556 | 150 | S072 | questions, row models.gemini-3.5-flash-lite.digital | PASS (row) |
| R:556 | 150 | S072 | questions, row models.gemini-3.5-flash-lite.digital | PASS (row) |
| R:556 | 1,250 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:557 | 100 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:557 | 300 | S072 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:557 | 200 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:559 | 3.5 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:561 | 0.276 | S072 | f1, row models.gemini-3.5-flash-lite.digital | PASS (value only) |
| R:561 | 0.397 | S072 | f1, row models.gemini-3.5-flash-lite.scanned | PASS (value only) |
| R:561 | 0.158 | S072 | f1, row models.qwen2.5:3b.digital | PASS (value only) |
| R:561 | 0.224 | S072 | f1, row models.qwen2.5:3b.scanned | PASS (value only) |
| R:562 | 0.173 | S072 | answer_contained, row models.gemini-3.5-flash-lite.digital | PASS (value only) |
| R:562 | 0.473 | S072 | answer_contained, row models.gemini-3.5-flash-lite.scanned | PASS (value only) |
| R:562 | 0.080 | S072 | answer_contained, row models.qwen2.5:3b.digital | PASS (value only) |
| R:562 | 0.413 | S072 | answer_contained, row models.qwen2.5:3b.scanned | PASS (value only) |
| R:563 | 0.500 | S072 | not_found, row models.gemini-3.5-flash-lite.digital | PASS (value only) |
| R:563 | 0.420 | S072 | not_found, row models.gemini-3.5-flash-lite.scanned | PASS (value only) |
| R:563 | 0.667 | S072 | not_found, row models.qwen2.5:3b.digital | PASS (value only) |
| R:563 | 0.320 | S072 | not_found, row models.qwen2.5:3b.scanned | PASS (value only) |
| R:564 | 1,215.5 | S072 | median_per_answer, row tokens.gemini-3.5-flash-lite.input_tokens | PASS (value only) |
| R:564 | 3 | S072 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:564 | 1,248 | S072 | median_per_answer, row tokens.qwen2.5:3b.input_tokens | PASS (value only) |
| R:564 | 14 | S072 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:565 | 4.617 | S072 | median, row models.gemini-3.5-flash-lite.answer_seconds | PASS (value only) |
| R:565 | 27.952 | S072 | median, row models.qwen2.5:3b.answer_seconds | PASS (value only) |
| R:567 | 0.54 | S072 | digital, row context_contained | PASS (row) |
| R:567 | 0.64 | S072 | scanned, row context_contained | PASS (row) |
| R:567 | +0.117 | S072 | difference, row f1_gemini_minus_qwen.digital | PASS (row) |
| R:567 | 0.070 | S072 | low, row f1_gemini_minus_qwen.digital | PASS (row) |
| R:567 | 0.167 | S072 | high, row f1_gemini_minus_qwen.digital | PASS (row) |
| R:568 | +0.173 | S072 | difference, row f1_gemini_minus_qwen.scanned | PASS (row) |
| R:568 | 0.116 | S072 | low, row f1_gemini_minus_qwen.scanned | PASS (row) |
| R:568 | 0.235 | S072 | high, row f1_gemini_minus_qwen.scanned | PASS (row) |
| R:568 | 0.001 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:569 | 4.3 | S073 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:573 | 4 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:573 | 4 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:577 | 100 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:577 | 50 | S072 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:577 | 50 | S072 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:577 | 300 | S072 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:578 | 1,250 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:578 | 3.5 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:578 | 4.3 | S073 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:579 | 1 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:583 | -2 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:583 | -2 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:583 | -3 | S072 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:584 | 0.54 | S072 | digital, row context_contained | PASS (row) |
| R:584 | 0.64 | S072 | scanned, row context_contained | PASS (row) |
| R:584 | 0.58 | S073 | digital, row context_contained | PASS (row) |
| R:584 | 0.633 | S073 | scanned, row context_contained | PASS (row) |
| R:585 | 0.276 | S072 | f1, row models.gemini-3.5-flash-lite.digital | PASS (value only) |
| R:585 | 0.397 | S072 | f1, row models.gemini-3.5-flash-lite.scanned | PASS (value only) |
| R:585 | 0.294 | S073 | f1, row models.gemini-3.5-flash-lite.digital | PASS (value only) |
| R:585 | 0.394 | S073 | f1, row models.gemini-3.5-flash-lite.scanned | PASS (value only) |
| R:586 | 0.173 | S072 | answer_contained, row models.gemini-3.5-flash-lite.digital | PASS (value only) |
| R:586 | 0.473 | S072 | answer_contained, row models.gemini-3.5-flash-lite.scanned | PASS (value only) |
| R:586 | 0.200 | S073 | answer_contained, row models.gemini-3.5-flash-lite.digital | PASS (value only) |
| R:586 | 0.447 | S073 | answer_contained, row models.gemini-3.5-flash-lite.scanned | PASS (value only) |
| R:587 | 0.500 | S072 | not_found, row models.gemini-3.5-flash-lite.digital | PASS (value only) |
| R:587 | 0.420 | S072 | not_found, row models.gemini-3.5-flash-lite.scanned | PASS (value only) |
| R:587 | 0.440 | S073 | not_found, row models.gemini-3.5-flash-lite.digital | PASS (value only) |
| R:587 | 0.433 | S073 | not_found, row models.gemini-3.5-flash-lite.scanned | PASS (value only) |
| R:588 | 1,215.5 | S072 | median_per_answer, row tokens.gemini-3.5-flash-lite.input_tokens | PASS (value only) |
| R:588 | 3 | S072 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:588 | 1,214 | S073 | median_per_answer, row tokens.gemini-3.5-flash-lite.input_tokens | PASS (value only) |
| R:588 | 3 | S072 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:589 | 4.617 | S072 | median, row models.gemini-3.5-flash-lite.answer_seconds | PASS (row) |
| R:589 | 3.793 | S072 | iqr[0], row models.gemini-3.5-flash-lite.answer_seconds | PASS (row) |
| R:589 | 6.454 | S072 | iqr[1], row models.gemini-3.5-flash-lite.answer_seconds | PASS (row) |
| R:589 | 4.299 | S073 | median, row models.gemini-3.5-flash-lite.answer_seconds | PASS (row) |
| R:589 | 4.035 | S073 | iqr[0], row models.gemini-3.5-flash-lite.answer_seconds | PASS (row) |
| R:589 | 4.551 | S073 | iqr[1], row models.gemini-3.5-flash-lite.answer_seconds | PASS (row) |
| R:590 | 0 | S072 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:590 | 0 | S072 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:590 | 0 | S072 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:590 | 0 | S072 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:593 | 256 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:595 | 180 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:595 | 300 | S072 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:596 | 10 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:597 | 256 | S074 | aggregate | PASS (recomputed) |
| R:597 | 252 | S074 | aggregate | PASS (recomputed) |
| R:603 | 0.001 | S017 | difference, row 4 | PASS (value only) |
| R:603 | 0.01 | S017 | difference, row 5 | PASS (value only) |
| R:604 | 256 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:607 | 307 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:607 | 308 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:607 | 306 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:607 | 308 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:608 | 306 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:610 | +0.047 | S016 | difference, row 3 docling/langchain_default_noprefix | PASS (row) |
| R:610 | 0.001 | S016 | low, row 3 docling/langchain_default_noprefix | PASS (row) |
| R:610 | 0.099 | S016 | high, row 3 docling/langchain_default_noprefix | PASS (row) |
| R:611 | +0.048 | S016 | difference, row 3 docling/langchain_default_noprefix | PASS (row) |
| R:611 | 0.002 | S016 | low, row 3 docling/langchain_default_noprefix | PASS (row) |
| R:611 | 0.099 | S016 | high, row 3 docling/langchain_default_noprefix | PASS (row) |
| R:611 | 0.0475 | S016 | difference, row 3 docling/langchain_default_noprefix | PASS (row) |
| R:611 | 0.0015 | S016 | low, row 3 docling/langchain_default_noprefix | PASS (row) |
| R:611 | 0.099 | S016 | high, row 3 docling/langchain_default_noprefix | PASS (row) |
| R:612 | 3 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:612 | 0.176 | S016 | holm_p, row 3 | PASS (value only) |
| R:615 | 21 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:615 | 22 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:615 | 23 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:615 | 24 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| R:615 | 44 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| R:615 | 45 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:110 | 20 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:110 | 15 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:116 | 512 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:116 | 1,024 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:117 | 512 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:117 | 256 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:119 | 256 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:119 | 384 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:119 | 512 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:119 | 640 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:119 | 768 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:119 | 896 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:119 | 1,024 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:119 | 0 | S025 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:120 | 3 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:120 | 8 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:121 | 64 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:121 | 256 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:121 | 1,024 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:121 | 28 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:122 | 768 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:122 | 896 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:122 | 750 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:122 | 1,024 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:123 | 22 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:127 | 750 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:127 | 256 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:128 | 10% | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:129 | 1,062 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:130 | 782 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:130 | 3,486 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:130 | 14 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:131 | 0 | S025 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:133 | 10% | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:135 | 14 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:141 | 0.1 | S025 | raw_gap, row stack.summary.full | PASS (row) |
| S:141 | 8 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:141 | 0.748 | S075 | best_single_recall, row stack.summary.full | PASS (row) |
| S:141 | 0.802 | S025 | best_single_recall, row stack.summary.full | PASS (row) |
| S:142 | 98 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:142 | 100 | S025 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:142 | 4 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:143 | 8 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:145 | 1 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:148 | 2 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:148 | 200 | S025 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:151 | 3 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:153 | 4 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:186 | 1 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:192 | 8 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:198 | 26 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:198 | 17 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:198 | 530 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:199 | 0.772 | S001 | best_single_recall, row stack.summary.primary | PASS (row) |
| S:199 | 15 | S001 | tied_with_best, row stack.summary.primary | PASS (row) |
| S:199 | 26 | S001 | setups, row stack.summary.primary | PASS (row) |
| S:199 | 0.765 | S001 | oracle, row stack.summary.primary | PASS (row) |
| S:199 | -0.007 | S001 | gap, row stack.summary.primary | PASS (row) |
| S:199 | -0.045 | S001 | gap_interval[0], row stack.summary.primary | PASS (row) |
| S:199 | 0.023 | S001 | gap_interval[1], row stack.summary.primary | PASS (row) |
| S:199 | 0.058 | S001 | raw_gap, row stack.summary.primary | PASS (row) |
| S:201 | 0 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:202 | 0.715 | S002 | recall, row 34 | PASS (value only) |
| S:202 | 20 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:202 | 26 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:203 | 98 | S001 | setups, row stack.summary.full | PASS (row) |
| S:203 | -0.056 | S001 | gap, row stack.summary.full | PASS (row) |
| S:203 | -0.108 | S001 | gap_interval[0], row stack.summary.full | PASS (row) |
| S:203 | -0.010 | S001 | gap_interval[1], row stack.summary.full | PASS (row) |
| S:203 | -0.042 | S001 | gap, row stack.summary.original | PASS (row) |
| S:203 | -0.084 | S001 | gap_interval[0], row stack.summary.original | PASS (row) |
| S:203 | 0.002 | S001 | gap_interval[1], row stack.summary.original | PASS (row) |
| S:205 | 17 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:242 | 5 | S010 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:242 | 307 | S010 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:242 | 308 | S010 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:243 | 0.01 | S006 | wall_seconds, row costs.stages[0] | PASS (value only) |
| S:243 | 0 | S006 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:243 | 0.29 | S010 | holm_p, row 6 | PASS (value only) |
| S:243 | 2 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:244 | 0.827 | S010 | default_recall, row 2 | PASS (value only) |
| S:244 | 0.798 | S010 | default_recall, row 5 | PASS (value only) |
| S:245 | 10 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:246 | 65 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:247 | 18 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:247 | 26 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:247 | 0 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:261 | 0.610 | S004 | default_recall, row 2 langchain_recursive/docling/langchain_defaul | PASS (row) |
| S:261 | 0.733 | S004 | tuned_recall, row 2 langchain_recursive/docling/langchain_defaul | PASS (row) |
| S:261 | +0.123 | S004 | difference, row 2 langchain_recursive/docling/langchain_defaul | PASS (row) |
| S:261 | 0.057 | S004 | low, row 2 langchain_recursive/docling/langchain_defaul | PASS (row) |
| S:262 | 0.196 | S010 | p, row 5 | PASS (value only) |
| S:262 | 0.648 | S004 | default_recall, row 3 langchain_recursive/pdfplumber/langchain_def | PASS (row) |
| S:262 | 0.748 | S004 | tuned_recall, row 3 langchain_recursive/pdfplumber/langchain_def | PASS (row) |
| S:262 | +0.100 | S004 | difference, row 3 langchain_recursive/pdfplumber/langchain_def | PASS (row) |
| S:262 | 0.038 | S004 | low, row 3 langchain_recursive/pdfplumber/langchain_def | PASS (row) |
| S:262 | 0.186 | S004 | high, row 3 langchain_recursive/pdfplumber/langchain_def | PASS (row) |
| S:262 | 0.001 | S004 | low, row 7 | PASS (value only) |
| S:263 | 1 | S010 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:264 | 512 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:264 | 256 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:264 | 384 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:264 | -0.015 | S004 | difference, row 4 | PASS (value only) |
| S:264 | +0.047 | S004 | difference, row 9 | PASS (value only) |
| S:265 | +0.047 | S004 | difference, row 9 method1_tree/pdfplumber/method1_tree_T512_no | PASS (row) |
| S:265 | -0.000 | S004 | low, row 9 method1_tree/pdfplumber/method1_tree_T512_no | PASS (row) |
| S:265 | 0.104 | S004 | high, row 9 method1_tree/pdfplumber/method1_tree_T512_no | PASS (row) |
| S:265 | +0.035 | S004 | difference, row 7 fixed_token/pdfplumber/fixed_token_size512_o | PASS (row) |
| S:265 | -0.001 | S004 | low, row 7 fixed_token/pdfplumber/fixed_token_size512_o | PASS (row) |
| S:265 | 0.070 | S004 | high, row 7 fixed_token/pdfplumber/fixed_token_size512_o | PASS (row) |
| S:291 | 0 | S007 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:292 | 110 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:292 | 112 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:294 | 0 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:294 | 112 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:294 | 65 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:294 | 18 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:295 | 49 | S011 | aggregate | PASS (recomputed) |
| S:295 | 47 | S011 | aggregate | PASS (recomputed) |
| S:295 | 41 | S011 | aggregate | PASS (recomputed) |
| S:295 | 43 | S011 | aggregate | PASS (recomputed) |
| S:295 | 0 | S011 | aggregate | PASS (recomputed) |
| S:295 | 25 | S011 | aggregate | PASS (recomputed) |
| S:296 | 0.45 | S004 | p, row 4 | PASS (value only) |
| S:296 | 0.55 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:296 | 0.30 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:296 | 0.41 | S004 | p, row 8 | PASS (value only) |
| S:298 | 8 | S005 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:298 | 34 | S005 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:299 | 0.786 | S005 | variant_recall, row 2 docling_ocr_tesseract/docling | PASS (row) |
| S:299 | 0.765 | S005 | default_recall, row 2 docling_ocr_tesseract/docling | PASS (row) |
| S:299 | +0.02 | S005 | difference, row 2 docling_ocr_tesseract/docling | PASS (row) |
| S:299 | -0.05 | S005 | low, row 2 docling_ocr_tesseract/docling | PASS (row) |
| S:299 | 0.08 | S005 | high, row 2 docling_ocr_tesseract/docling | PASS (row) |
| S:299 | 0.50 | S005 | p, row 2 docling_ocr_tesseract/docling | PASS (row) |
| S:302 | 4 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:303 | 3.5 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:304 | 500 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:304 | 5 | S010 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:305 | 40 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:305 | 80% | S010 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:307 | 40 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:307 | 70% | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:307 | 0.48 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:308 | 11 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:308 | 12 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:308 | 0.5 | S004 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:308 | 1 | S010 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:309 | 12 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:310 | 0.86 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:310 | 40 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:315 | 114 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:315 | 17 | S016 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:315 | 0.393 | S015 | contained, row 8 | PASS (value only) |
| S:315 | +0.123 | S016 | difference, row 2 | PASS (value only) |
| S:316 | 0.050 | S016 | low, row 2 docling/fixed_token_size1024_overlap0_nopref | PASS (row) |
| S:316 | 0.210 | S016 | high, row 2 docling/fixed_token_size1024_overlap0_nopref | PASS (row) |
| S:316 | 0.001 | S017 | difference, row 4 | PASS (value only) |
| S:316 | +0.065 | S016 | difference, row 6 docling/method1_tree_T384_noprefix | PASS (row) |
| S:316 | 0.010 | S016 | low, row 6 docling/method1_tree_T384_noprefix | PASS (row) |
| S:316 | 0.137 | S016 | high, row 6 docling/method1_tree_T384_noprefix | PASS (row) |
| S:316 | 0.025 | S016 | holm_p, row 6 docling/method1_tree_T384_noprefix | PASS (row) |
| S:317 | +0.047 | S016 | difference, row 3 docling/langchain_default_noprefix | PASS (row) |
| S:317 | 0.001 | S016 | low, row 3 docling/langchain_default_noprefix | PASS (row) |
| S:317 | 0.099 | S016 | high, row 3 docling/langchain_default_noprefix | PASS (row) |
| S:317 | 0.176 | S016 | holm_p, row 3 docling/langchain_default_noprefix | PASS (row) |
| S:318 | +0.10 | S014 | reference, row 8 | PASS (row) |
| S:318 | +0.12 | S016 | high, row 4 docling/langchain_recursive_size256_overlap0 | PASS (row) |
| S:318 | 1.0 | S014 | human, row 8 | PASS (row) |
| S:319 | 0.75 | S018 | recall, row 3 docling/langchain_recursive_size256_overlap0 | PASS (row) |
| S:319 | 0.43 | S015 | f1, row 3 | PASS (value only) |
| S:319 | 0.75 | S018 | recall, row 3 docling/langchain_recursive_size256_overlap0 | PASS (row) |
| S:319 | 0.64 | S018 | recall, row 7 | PASS (value only) |
| S:321 | 25 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:321 | 10 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:321 | 5 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:322 | +0.243 | S019 | difference, row 6 docling_ocr_tesseract/fixed_token_size256_ov | PASS (row) |
| S:322 | 0.036 | S019 | holm_p, row 6 docling_ocr_tesseract/fixed_token_size256_ov | PASS (row) |
| S:323 | 0.000 | S014 | case, row 2 | PASS (value only) |
| S:323 | 1 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:348 | 84 | S020 | aggregate | PASS (recomputed) |
| S:348 | 970 | S020 | aggregate | PASS (recomputed) |
| S:348 | 8.7% | S020 | aggregate | PASS (recomputed) |
| S:348 | 92 | S020 | aggregate | PASS (recomputed) |
| S:348 | 970 | S020 | aggregate | PASS (recomputed) |
| S:348 | 9.5% | S020 | aggregate | PASS (recomputed) |
| S:349 | 121 | S020 | aggregate | PASS (recomputed) |
| S:349 | 742 | S020 | aggregate | PASS (recomputed) |
| S:349 | 16.3% | S020 | aggregate | PASS (recomputed) |
| S:349 | 205 | S020 | aggregate | PASS (recomputed) |
| S:349 | 742 | S020 | aggregate | PASS (recomputed) |
| S:349 | 27.6% | S020 | aggregate | PASS (recomputed) |
| S:349 | 2% | S020 | aggregate | PASS (recomputed) |
| S:349 | 14% | S020 | aggregate | PASS (recomputed) |
| S:350 | 22% | S020 | aggregate | PASS (recomputed) |
| S:350 | 37% | S020 | aggregate | PASS (recomputed) |
| S:351 | 1 | S020 | aggregate | PASS (recomputed) |
| S:351 | 7 | S020 | aggregate | PASS (recomputed) |
| S:352 | 110 | S020 | total, row 14 docling/scanned_rq5/MP-DocVQA | PASS (row) |
| S:352 | 110 | S020 | total, row 14 docling/scanned_rq5/MP-DocVQA | PASS (row) |
| S:352 | 64 | S020 | aggregate | PASS (recomputed) |
| S:352 | 110 | S020 | total, row 14 docling/scanned_rq5/MP-DocVQA | PASS (row) |
| S:352 | 58% | S020 | drop_rate, row 14 docling/scanned_rq5/MP-DocVQA | PASS (row) |
| S:352 | 67 | S020 | aggregate | PASS (recomputed) |
| S:352 | 110 | S020 | total, row 14 docling/scanned_rq5/MP-DocVQA | PASS (row) |
| S:352 | 61% | S020 | drop_rate, row 28 docling_ocr_tesseract/scanned_rq5/MP-DocVQA | PASS (row) |
| S:353 | 25 | S020 | aggregate | PASS (recomputed) |
| S:353 | 20 | S020 | aggregate | PASS (recomputed) |
| S:353 | 19 | S020 | aggregate | PASS (recomputed) |
| S:367 | -0.61 | S008 | spearman_size_recall, row 10 docling/OHR-Bench | PASS (row) |
| S:367 | -0.97 | S008 | spearman_size_recall, row 3 docling/Indian | PASS (row) |
| S:367 | 6 | S008 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:367 | 3 | S008 | documents, row 3 docling/Indian | PASS (row) |
| S:367 | 10 | S008 | documents, row 10 docling/OHR-Bench | PASS (row) |
| S:367 | 209 | S008 | best_size, row 3 docling/Indian | PASS (row) |
| S:367 | 439 | S008 | best_size, row 10 docling/OHR-Bench | PASS (row) |
| S:368 | 12 | S009 | documents, row 5 docling/OHR-Bench | PASS (row) |
| S:368 | -0.84 | S009 | spearman_size_recall, row 13 | PASS (value only) |
| S:368 | -0.93 | S009 | spearman_size_recall, row 5 docling/OHR-Bench | PASS (row) |
| S:368 | 216 | S009 | best_size, row 5 docling/OHR-Bench | PASS (row) |
| S:368 | 318 | S009 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:368 | 3 | S009 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:369 | -0.74 | S009 | spearman_size_recall, row 2 | PASS (value only) |
| S:369 | -0.65 | S009 | spearman_size_recall, row 6 | PASS (value only) |
| S:369 | -0.52 | S009 | spearman_size_recall, row 10 docling/CUAD | PASS (row) |
| S:369 | -0.59 | S009 | spearman_size_recall, row 14 pdfplumber/CUAD | PASS (row) |
| S:369 | -0.51 | S009 | spearman_size_recall, row 18 | PASS (value only) |
| S:369 | -0.26 | S009 | spearman_size_recall, row 22 pdfplumber/CUAD | PASS (row) |
| S:369 | 699 | S076 | chunk_size, row 998 pdfplumber/CUAD/llm_regex_run2_noprefix | PASS (row) |
| S:369 | 2,000 | S076 | budget, row 998 pdfplumber/CUAD/llm_regex_run2_noprefix | PASS (row) |
| S:370 | 1 | S009 | documents, row 3 docling/FinanceBench | PASS (row) |
| S:370 | 1 | S009 | documents, row 3 docling/FinanceBench | PASS (row) |
| S:370 | 1 | S009 | documents, row 3 docling/FinanceBench | PASS (row) |
| S:370 | 0 | S009 | best_recall, row 3 docling/FinanceBench | PASS (row) |
| S:370 | 750 | S009 | budget, row 3 docling/FinanceBench | PASS (row) |
| S:371 | 1,250 | S076 | budget, row 198 | PASS (value only) |
| S:375 | 10 | S020 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:376 | 0 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:377 | 3.0 | S020 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:377 | 6.0 | S020 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:384 | +0.02 | S005 | difference, row 2 docling_ocr_tesseract/docling | PASS (row) |
| S:384 | -0.05 | S005 | low, row 2 docling_ocr_tesseract/docling | PASS (row) |
| S:384 | 0.08 | S005 | high, row 2 docling_ocr_tesseract/docling | PASS (row) |
| S:384 | 0.504 | S005 | p, row 2 docling_ocr_tesseract/docling | PASS (row) |
| S:384 | 0.504 | S005 | p, row 2 docling_ocr_tesseract/docling | PASS (row) |
| S:384 | 8 | S005 | documents, row 2 docling_ocr_tesseract/docling | PASS (row) |
| S:385 | 34 | S005 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:390 | 31 | S020 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:390 | 11 | S020 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:390 | 9 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:390 | 9 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:390 | 2 | S020 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:390 | 17 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:391 | -2 | S036 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:391 | -9 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:391 | 1 | S036 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:392 | 2 | S036 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:392 | 6 | S020 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:392 | -3 | S020 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:392 | 2 | S036 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:392 | 1 | S036 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:394 | 8 | S020 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:394 | 6 | S020 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:394 | 3 | S020 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:394 | 1 | S020 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:394 | 1 | S020 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:394 | 2 | S036 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:396 | 256 | S020 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:396 | 25 | S020 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:396 | 78 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:427 | 0.001 | S017 | difference, row 4 | PASS (value only) |
| S:427 | 1 | S017 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:428 | 0.01 | S006 | wall_seconds, row costs.stages[0] | PASS (value only) |
| S:428 | 2,000 | S007 | resamples, row stack | PASS (value only) |
| S:428 | 0 | S006 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:428 | 2 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:428 | 0.001 | S021 | mrr, row 1564 | PASS (value only) |
| S:429 | 8 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:429 | 8 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:429 | 0.008 | S021 | mrr, row 1550 | PASS (value only) |
| S:430 | 0.001 | S021 | mrr, row 1564 | PASS (value only) |
| S:431 | 0.01 | S021 | mrr, row 1553 | PASS (row) |
| S:431 | 2,000 | S007 | resamples, row stack | PASS (value only) |
| S:431 | 6 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:431 | 0.006 | S021 | mrr, row 1553 | PASS (row) |
| S:431 | 0.000 | S021 | recall5, row 1553 | PASS (row) |
| S:432 | 1 | S017 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:432 | 2 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:432 | 0.001 | S017 | difference, row 4 | PASS (value only) |
| S:434 | 256 | S021 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:434 | 25 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:434 | 78 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:437 | 49 | S011 | aggregate | PASS (recomputed) |
| S:437 | 47 | S011 | aggregate | PASS (recomputed) |
| S:438 | 41 | S011 | aggregate | PASS (recomputed) |
| S:438 | 43 | S011 | aggregate | PASS (recomputed) |
| S:438 | +0.02 | S005 | difference, row 2 docling_ocr_tesseract/docling | PASS (row) |
| S:438 | -0.05 | S005 | low, row 2 docling_ocr_tesseract/docling | PASS (row) |
| S:438 | 0.08 | S005 | high, row 2 docling_ocr_tesseract/docling | PASS (row) |
| S:438 | 0.50 | S005 | p, row 2 docling_ocr_tesseract/docling | PASS (row) |
| S:443 | 307 | S010 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:443 | 308 | S010 | questions, row 6 pdfplumber_tolerance_wide/pdfplumber | PASS (row) |
| S:443 | 306 | S010 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:443 | 308 | S010 | questions, row 6 pdfplumber_tolerance_wide/pdfplumber | PASS (row) |
| S:444 | 306 | S010 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:445 | 307 | S010 | questions, row 2 docling_headings/docling | PASS (row) |
| S:445 | 307 | S010 | questions, row 2 docling_headings/docling | PASS (row) |
| S:445 | 308 | S010 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:451 | 63 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:452 | 11 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:452 | 4 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:453 | 7 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:453 | 1 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:453 | 2 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:454 | 50 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:454 | 63 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:454 | 11 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:455 | 2 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:455 | 0.622 | S021 | recall5, row 1514 | PASS (value only) |
| S:456 | 0.624 | S021 | aggregate | PASS (recomputed) |
| S:456 | 0.742 | S021 | aggregate | PASS (recomputed) |
| S:456 | 0.743 | S021 | aggregate | PASS (recomputed) |
| S:457 | 0.925 | S021 | recall10, row 4142 | PASS (value only) |
| S:457 | 0.932 | S021 | recall5, row 1339 | PASS (value only) |
| S:458 | 0.53 | S021 | recall10, row 905 | PASS (row) |
| S:458 | 0.62 | S021 | recall4000, row 905 | PASS (row) |
| S:459 | 4,000 | S021 | aggregate | PASS (recomputed) |
| S:459 | 220 | S021 | aggregate | PASS (recomputed) |
| S:459 | 380 | S021 | aggregate | PASS (recomputed) |
| S:487 | 59 | S077 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:487 | 62 | S078 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:487 | 962,568 | S079 | text, row 131 | PASS (value only) |
| S:488 | 6 | S078 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:489 | 26 | S080 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:489 | 9 | S080 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:491 | -1 | S081 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:493 | 6 | S078 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:494 | 0.86 | S078 | text, row 62 | PASS (value only) |
| S:496 | 2 | S078 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:497 | 2 | S078 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:498 | 2 | S078 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:499 | 1106 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:499 | 1 | S078 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:499 | 2 | S078 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:501 | 71 | S078 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:501 | 71 | S078 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:502 | 307 | S082 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:502 | 308 | S083 | text, row 30 | PASS (row) |
| S:502 | 306 | S083 | text, row 30 | PASS (row) |
| S:502 | 308 | S083 | text, row 30 | PASS (row) |
| S:509 | 256 | S078 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:512 | 70% | S083 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:512 | 0.48 | S083 | text, row 55 | PASS (value only) |
| S:514 | 49 | S083 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:514 | 47 | S083 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:514 | 41 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:514 | 43 | S078 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:516 | 31 | S083 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:516 | 17 | S083 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:521 | 256 | S078 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:521 | 64 | S078 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:529 | 2 | S032 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:531 | 1 | S032 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:531 | 384 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:531 | 19 | S025 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:532 | 17 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:534 | 0.03% | S031 | gap_high, row 4 | PASS (value only) |
| S:536 | 6 | S032 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:536 | 11% | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:537 | 121.2 | S030 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:537 | 109.2 | S030 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:537 | 100.5 | S030 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:537 | 93.8 | S030 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:537 | 214.7 | S002 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:537 | 194.1 | S002 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:537 | 173.1 | S002 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:537 | 162.9 | S002 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:538 | +3% | S031 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:538 | +5% | S031 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:538 | -1% | S031 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:538 | -4% | S031 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:539 | 295 | S027 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:539 | 325 | S027 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:539 | 327 | S027 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:539 | 345 | S027 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:540 | 2 | S032 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:545 | 0.772 | S001 | best_single_recall, row stack.summary.primary | PASS (row) |
| S:545 | -0.007 | S001 | gap, row stack.summary.primary | PASS (row) |
| S:545 | -0.045 | S001 | gap_interval[0], row stack.summary.primary | PASS (row) |
| S:545 | 0.023 | S001 | gap_interval[1], row stack.summary.primary | PASS (row) |
| S:546 | 0.779 | S031 | best_recall, row 16 held_out/P3-FINAL-20261106-1/bm25/primary | PASS (row) |
| S:546 | 0.756 | S031 | m1_T384_pdfplumber, row 16 held_out/P3-FINAL-20261106-1/bm25/primary | PASS (row) |
| S:546 | -0.029 | S031 | gap, row 16 held_out/P3-FINAL-20261106-1/bm25/primary | PASS (row) |
| S:546 | -0.079 | S031 | gap_low, row 16 held_out/P3-FINAL-20261106-1/bm25/primary | PASS (row) |
| S:546 | 0.013 | S031 | gap_high, row 16 held_out/P3-FINAL-20261106-1/bm25/primary | PASS (row) |
| S:547 | 0.775 | S031 | best_recall, row 19 held_out/P3-FINAL-20261106-1/dense/primary | PASS (row) |
| S:547 | -0.003 | S031 | gap, row 19 held_out/P3-FINAL-20261106-1/dense/primary | PASS (row) |
| S:547 | -0.074 | S031 | gap_low, row 19 held_out/P3-FINAL-20261106-1/dense/primary | PASS (row) |
| S:547 | 0.055 | S031 | gap_high, row 19 held_out/P3-FINAL-20261106-1/dense/primary | PASS (row) |
| S:548 | 0.802 | S031 | best_recall, row 4 tuning/P3-LOCAL-20261105-4/hybrid/primary | PASS (row) |
| S:548 | -0.001 | S031 | gap, row 4 tuning/P3-LOCAL-20261105-4/hybrid/primary | PASS (row) |
| S:548 | -0.032 | S031 | gap_low, row 4 tuning/P3-LOCAL-20261105-4/hybrid/primary | PASS (row) |
| S:548 | 0.030 | S031 | gap_high, row 4 tuning/P3-LOCAL-20261105-4/hybrid/primary | PASS (row) |
| S:549 | 0.804 | S031 | best_recall, row 7 tuning/P3-LOCAL-20261105-4/bm25/primary | PASS (row) |
| S:549 | -0.005 | S031 | gap, row 7 tuning/P3-LOCAL-20261105-4/bm25/primary | PASS (row) |
| S:549 | -0.037 | S031 | gap_low, row 7 tuning/P3-LOCAL-20261105-4/bm25/primary | PASS (row) |
| S:549 | 0.033 | S031 | gap_high, row 7 tuning/P3-LOCAL-20261105-4/bm25/primary | PASS (row) |
| S:549 | 0.783 | S031 | best_recall, row 10 tuning/P3-LOCAL-20261105-4/dense/primary | PASS (row) |
| S:549 | -0.015 | S031 | gap, row 10 tuning/P3-LOCAL-20261105-4/dense/primary | PASS (row) |
| S:549 | -0.048 | S031 | gap_low, row 10 tuning/P3-LOCAL-20261105-4/dense/primary | PASS (row) |
| S:549 | 0.016 | S031 | gap_high, row 10 tuning/P3-LOCAL-20261105-4/dense/primary | PASS (row) |
| S:552 | 0 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:552 | +0.026 | S031 | gap, row 18 | PASS (value only) |
| S:553 | -0.036 | S031 | gap_low, row 18 held_out/P3-FINAL-20261106-1/dense/original | PASS (row) |
| S:553 | 0.100 | S031 | gap_high, row 18 held_out/P3-FINAL-20261106-1/dense/original | PASS (row) |
| S:553 | 0.679 | S002 | recall, row 59 | PASS (value only) |
| S:554 | 3 | S032 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:555 | 132 | S002 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:557 | 2 | S032 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:557 | 25 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:557 | 4 | S032 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:560 | 4 | S032 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:562 | 4.0 | S032 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:568 | 2609.31660 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:569 | 2.0 | S032 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:569 | 10% | S036 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:576 | 5 | S032 | aggregate | PASS (recomputed) |
| S:576 | 650 | S032 | aggregate | PASS (recomputed) |
| S:577 | 19.5 | S032 | aggregate | PASS (recomputed) |
| S:577 | 13.4 | S032 | aggregate | PASS (recomputed) |
| S:577 | 3.1 | S032 | aggregate | PASS (recomputed) |
| S:577 | 3.1 | S032 | aggregate | PASS (recomputed) |
| S:577 | 10.8 | S032 | aggregate | PASS (recomputed) |
| S:578 | 5.3 | S032 | aggregate | PASS (recomputed) |
| S:578 | 5.5 | S032 | aggregate | PASS (recomputed) |
| S:578 | 0.35 | S032 | aggregate | PASS (recomputed) |
| S:578 | 0.64 | S032 | aggregate | PASS (recomputed) |
| S:578 | 360 | S032 | aggregate | PASS (recomputed) |
| S:579 | 4.0 | S032 | aggregate | PASS (recomputed) |
| S:579 | 640 | S032 | aggregate | PASS (recomputed) |
| S:579 | 86 | S032 | aggregate | PASS (recomputed) |
| S:579 | 1,711 | S032 | aggregate | PASS (recomputed) |
| S:580 | 2,301 | S032 | aggregate | PASS (recomputed) |
| S:581 | 1,661 | S032 | aggregate | PASS (recomputed) |
| S:583 | 2,301 | S032 | aggregate | PASS (recomputed) |
| S:584 | 269 | S033 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:584 | 72 | S084 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:584 | 299 | S085 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:584 | 640 | S032 | aq_answer_calls, row 15 study/P6/laptop | PASS (row) |
| S:584 | 640 | S032 | aq_answer_calls, row 15 study/P6/laptop | PASS (row) |
| S:584 | 661 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:585 | -1 | S032 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:587 | 1,661 | S032 | aggregate | PASS (recomputed) |
| S:587 | 4 | S032 | aggregate | PASS (recomputed) |
| S:590 | 60 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:590 | 14 | S031 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:593 | 3.5 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:593 | 0 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:593 | 1,250 | S001 | budget, row stack | PASS (value only) |
| S:595 | 256 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:596 | 25 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:596 | 4 | S032 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:597 | 4.29 | S033 | seconds_between_requests, row stack | PASS (value only) |
| S:599 | 500 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:601 | 3.5 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:601 | 5 | S036 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:651 | 3 | S034 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:651 | 19 | S034 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:652 | 570 | S035 | aggregate | PASS (recomputed) |
| S:652 | 860 | S035 | aggregate | PASS (recomputed) |
| S:652 | 3 | S035 | aggregate | PASS (recomputed) |
| S:652 | 19 | S035 | aggregate | PASS (recomputed) |
| S:661 | 0.802 | S039 | best_recall, row stack.summary.all tuning / primary | PASS (row) |
| S:661 | -0.001 | S039 | gap, row stack.summary.all tuning / primary | PASS (row) |
| S:661 | -0.032 | S039 | gap_interval[0], row stack.summary.all tuning / primary | PASS (row) |
| S:661 | 0.030 | S039 | gap_interval[1], row stack.summary.all tuning / primary | PASS (row) |
| S:661 | 19 | S039 | documents, row stack.summary.all tuning / primary | PASS (row) |
| S:662 | 0.791 | S039 | best_recall, row stack.summary.without Indian / primary | PASS (row) |
| S:662 | -0.014 | S039 | gap, row stack.summary.without Indian / primary | PASS (row) |
| S:662 | -0.044 | S039 | gap_interval[0], row stack.summary.without Indian / primary | PASS (row) |
| S:662 | 0.014 | S039 | gap_interval[1], row stack.summary.without Indian / primary | PASS (row) |
| S:662 | 16 | S039 | documents, row stack.summary.without Indian / primary | PASS (row) |
| S:662 | 290 | S039 | questions, row stack.summary.without Indian / primary | PASS (row) |
| S:662 | 256 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:663 | 0 | S037 | , row 5 without Indian/full | PASS (row) |
| S:663 | -0.034 | S037 | gap, row 5 without Indian/full | PASS (row) |
| S:663 | -0.066 | S037 | gap_low, row 5 without Indian/full | PASS (row) |
| S:663 | -0.003 | S037 | gap_high, row 5 without Indian/full | PASS (row) |
| S:664 | -0.92 | S034 | spearman, row 9 without Indian/docling | PASS (row) |
| S:664 | -0.97 | S034 | spearman, row 2 all tuning/docling | PASS (row) |
| S:664 | -0.87 | S034 | spearman, row 10 without Indian/docling | PASS (row) |
| S:664 | -0.95 | S034 | spearman, row 3 all tuning/docling | PASS (row) |
| S:664 | 215 | S034 | best_size, row 2 all tuning/docling | PASS (row) |
| S:664 | 404 | S034 | best_size, row 3 all tuning/docling | PASS (row) |
| S:664 | 216 | S034 | best_size, row 8 without Indian/docling | PASS (row) |
| S:664 | 402 | S034 | best_size, row 9 without Indian/docling | PASS (row) |
| S:664 | 8 | S041 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:687 | 16 | S040 | documents, row stack.summary.without Indian / primary | PASS (row) |
| S:687 | 359 | S040 | questions, row stack.summary.without Indian / primary | PASS (row) |
| S:687 | 530 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:687 | 0.758 | S040 | best_recall, row stack.summary.without Indian / primary | PASS (row) |
| S:688 | 17 | S038 | tied, row 7 without Indian/primary | PASS (row) |
| S:688 | 26 | S038 | setups, row 7 without Indian/primary | PASS (row) |
| S:688 | -0.007 | S038 | gap, row 7 without Indian/primary | PASS (row) |
| S:688 | -0.047 | S038 | gap_low, row 7 without Indian/primary | PASS (row) |
| S:688 | 0.028 | S038 | gap_high, row 7 without Indian/primary | PASS (row) |
| S:688 | -0.070 | S040 | gap, row stack.summary.without Indian / full | PASS (row) |
| S:688 | -0.127 | S040 | gap_interval[0], row stack.summary.without Indian / full | PASS (row) |
| S:688 | -0.022 | S040 | gap_interval[1], row stack.summary.without Indian / full | PASS (row) |
| S:688 | -0.050 | S040 | gap, row stack.summary.without Indian / original | PASS (row) |
| S:688 | -0.094 | S040 | gap_interval[0], row stack.summary.without Indian / original | PASS (row) |
| S:689 | -0.006 | S040 | gap_interval[1], row stack.summary.without Indian / original | PASS (value only) |
| S:689 | 20 | S039 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:668 | 1 | S042 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:669 | 1 | S042 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:671 | 1 | S042 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:672 | 20 | S042 | text, row 8 | PASS (row) |
| S:672 | 60 | S042 | text, row 8 | PASS (row) |
| S:672 | 0.333 | S042 | text, row 8 | PASS (row) |
| S:672 | 0.227 | S042 | text, row 8 | PASS (row) |
| S:672 | 0.459 | S042 | text, row 8 | PASS (row) |
| S:672 | 8 | S042 | text, row 8 | PASS (row) |
| S:672 | 60 | S042 | text, row 8 | PASS (row) |
| S:672 | 0.133 | S043 | aggregate | PASS (recomputed) |
| S:672 | 0.069 | S043 | aggregate | PASS (recomputed) |
| S:672 | 0.242 | S043 | aggregate | PASS (recomputed) |
| S:673 | 28 | S043 | aggregate | PASS (recomputed) |
| S:673 | 60 | S042 | text, row 8 | PASS (row) |
| S:673 | 0.467 | S042 | text, row 8 | PASS (row) |
| S:673 | 0.346 | S042 | text, row 8 | PASS (row) |
| S:673 | 0.591 | S042 | text, row 8 | PASS (row) |
| S:673 | 3 | S042 | text, row 5 | PASS (row) |
| S:673 | 20 | S042 | text, row 5 | PASS (row) |
| S:673 | 0.150 | S042 | text, row 5 | PASS (row) |
| S:673 | 0.052 | S042 | text, row 5 | PASS (row) |
| S:673 | 0.360 | S042 | text, row 5 | PASS (row) |
| S:673 | 8 | S042 | text, row 5 | PASS (row) |
| S:674 | 9 | S042 | text, row 6 | PASS (row) |
| S:674 | 20 | S042 | text, row 6 | PASS (row) |
| S:674 | 0.450 | S042 | text, row 6 | PASS (row) |
| S:674 | 0.258 | S042 | text, row 6 | PASS (row) |
| S:674 | 0.658 | S042 | text, row 6 | PASS (row) |
| S:674 | 8 | S042 | text, row 7 | PASS (row) |
| S:674 | 20 | S042 | text, row 6 | PASS (row) |
| S:674 | 0.400 | S042 | text, row 7 | PASS (row) |
| S:674 | 0.219 | S042 | text, row 7 | PASS (row) |
| S:674 | 0.613 | S042 | text, row 7 | PASS (row) |
| S:675 | 600 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:692 | 40 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:694 | 1.0 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:694 | 31 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:695 | 0.0 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:695 | 8 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:695 | 0.5 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:695 | 1 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:696 | 0.86 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:696 | 1114 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:697 | 70% | S017 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:697 | 0.48 | S015 | f1, row 6 docling/method1_tree_T256_noprefix | PASS (row) |
| S:697 | 12 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:697 | 11 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:697 | 0.5 | S015 | f1, row 6 docling/method1_tree_T256_noprefix | PASS (row) |
| S:697 | 1 | S017 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:699 | 28 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:700 | 70% | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:700 | 0.451 | S018 | f1, row 4 docling/method1_tree_T256_noprefix | PASS (row) |
| S:700 | 0.465 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:700 | 0.5 | S015 | f1, row 6 docling/method1_tree_T256_noprefix | PASS (row) |
| S:700 | 0.48 | S015 | f1, row 6 docling/method1_tree_T256_noprefix | PASS (row) |
| S:703 | 80% | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:706 | 20 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:707 | 80% | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:708 | 20 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:708 | 3.5 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:709 | 40 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:710 | 40 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:711 | 40 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:711 | 3.5 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:712 | 20 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:712 | 40 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:714 | 40 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:714 | 42 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:716 | 40 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:716 | 20 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:716 | 20 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:718 | 1115 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:720 | 40 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:724 | 40 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:726 | 40 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:727 | 40 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:728 | 20 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:728 | 12 | S014 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:729 | 40 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:729 | 0.86 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:730 | 40 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:730 | 80% | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:731 | 70% | S017 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:860 | 24 | S023 | aggregate | PASS (recomputed) |
| S:861 | 19 | S023 | aggregate | PASS (recomputed) |
| S:861 | 28 | S023 | aggregate | PASS (recomputed) |
| S:863 | 256 | S023 | aggregate | PASS (recomputed) |
| S:863 | 1,024 | S023 | aggregate | PASS (recomputed) |
| S:863 | 8 | S023 | aggregate | PASS (recomputed) |
| S:864 | +0.113 | S023 | aggregate | PASS (recomputed) |
| S:864 | +0.203 | S023 | aggregate | PASS (recomputed) |
| S:864 | 256 | S023 | aggregate | PASS (recomputed) |
| S:864 | 8 | S023 | aggregate | PASS (recomputed) |
| S:865 | -0.088 | S023 | aggregate | PASS (recomputed) |
| S:865 | -0.137 | S023 | aggregate | PASS (recomputed) |
| S:865 | 1,024 | S023 | aggregate | PASS (recomputed) |
| S:865 | 8 | S023 | aggregate | PASS (recomputed) |
| S:866 | +0.106 | S023 | random_recall, row 495 pdfplumber/recursive/recursive_size256_overl | PASS (row) |
| S:866 | +0.150 | S023 | aggregate | PASS (recomputed) |
| S:866 | 256 | S023 | size, row 495 pdfplumber/recursive/recursive_size256_overl | PASS (row) |
| S:866 | 8 | S023 | aggregate | PASS (recomputed) |
| S:867 | 24 | S023 | aggregate | PASS (recomputed) |
| S:867 | 0.036 | S023 | aggregate | PASS (recomputed) |
| S:867 | 0.000 | S023 | aggregate | PASS (recomputed) |
| S:867 | 2 | S023 | aggregate | PASS (recomputed) |
| S:868 | 4,000 | S023 | cut, row 67 docling/fixed_token/fixed_token_size1024_ove | PASS (row) |
| S:868 | 8 | S023 | aggregate | PASS (recomputed) |
| S:868 | 1,024 | S023 | size, row 67 docling/fixed_token/fixed_token_size1024_ove | PASS (row) |
| S:869 | 256 | S023 | size, row 287 pdfplumber/fixed_token/fixed_token_size256_o | PASS (row) |
| S:869 | 256 | S023 | size, row 287 pdfplumber/fixed_token/fixed_token_size256_o | PASS (row) |
| S:869 | 1,024 | S023 | size, row 137 docling/langchain_recursive/langchain_recurs | PASS (row) |
| S:869 | +0.31 | S023 | random_recall, row 287 pdfplumber/fixed_token/fixed_token_size256_o | PASS (row) |
| S:869 | +0.40 | S023 | recall, row 344 pdfplumber/fixed_token/fixed_token_size1024_ | PASS (row) |
| S:869 | +0.345 | S023 | aggregate | PASS (recomputed) |
| S:870 | 250 | S024 | budgets[0], row stack | PASS (row) |
| S:870 | +0.11 | S022 | difference, row 48 docling/method1_tree/budget | PASS (row) |
| S:870 | +0.20 | S023 | lift, row 32 docling/fixed_token/fixed_token_size640_over | PASS (row) |
| S:870 | 1,250 | S022 | cut, row 48 docling/method1_tree/budget | PASS (row) |
| S:870 | +0.02 | S022 | holm_p, row 48 docling/method1_tree/budget | PASS (row) |
| S:870 | +0.05 | S022 | low, row 48 docling/method1_tree/budget | PASS (row) |
| S:870 | 4,000 | S024 | budgets[5], row stack | PASS (row) |
| S:871 | 3.5 | S023 | aggregate | PASS (recomputed) |
| S:871 | 4.0 | S023 | aggregate | PASS (recomputed) |
| S:878 | 984 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:878 | 984 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:879 | 0322 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:879 | 252 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:880 | 6 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:880 | 1,000 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:881 | 45 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:881 | 106 | S024 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:881 | 470 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:882 | 44 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:882 | 12 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1079 | 2,000 | S046 | budget, row 16 docling/paragraph_group_noprefix | PASS (row) |
| S:1079 | 0.01 | S046 | difference, row 16 docling/paragraph_group_noprefix | PASS (row) |
| S:1079 | 0 | S086 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1081 | 6 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1082 | 0.802 | S044 | best_recall, row stack.summary.all / primary | PASS (row) |
| S:1082 | 0.800 | S046 | reference_recall, row 2 docling/docling_hybrid_noprefix | PASS (row) |
| S:1082 | 886 | S046 | questions, row 2 docling/docling_hybrid_noprefix | PASS (row) |
| S:1082 | 0.802 | S044 | best_recall, row stack.summary.all / primary | PASS (row) |
| S:1082 | 860 | S044 | questions, row stack.summary.all / primary | PASS (row) |
| S:1083 | 6 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1086 | 0.791 | S046 | recall, row 4 docling/paragraph_group_noprefix | PASS (row) |
| S:1086 | -0.010 | S046 | difference, row 4 docling/paragraph_group_noprefix | PASS (row) |
| S:1086 | -0.059 | S046 | low, row 4 docling/paragraph_group_noprefix | PASS (row) |
| S:1086 | 0.044 | S046 | high, row 4 docling/paragraph_group_noprefix | PASS (row) |
| S:1086 | 0.710 | S046 | p, row 4 docling/paragraph_group_noprefix | PASS (row) |
| S:1086 | 0.772 | S046 | recall, row 22 docling/paragraph_group_noprefix | PASS (row) |
| S:1086 | -0.003 | S046 | difference, row 22 docling/paragraph_group_noprefix | PASS (row) |
| S:1086 | -0.061 | S046 | low, row 22 docling/paragraph_group_noprefix | PASS (row) |
| S:1086 | 0.056 | S046 | high, row 22 docling/paragraph_group_noprefix | PASS (row) |
| S:1086 | 0.940 | S046 | p, row 22 docling/paragraph_group_noprefix | PASS (row) |
| S:1087 | 0.745 | S046 | recall, row 3 docling/dynamic_token_noprefix | PASS (row) |
| S:1087 | -0.055 | S046 | difference, row 3 docling/dynamic_token_noprefix | PASS (row) |
| S:1087 | -0.108 | S046 | low, row 3 docling/dynamic_token_noprefix | PASS (row) |
| S:1087 | -0.003 | S046 | high, row 3 docling/dynamic_token_noprefix | PASS (row) |
| S:1087 | 0.082 | S046 | holm_p, row 3 docling/dynamic_token_noprefix | PASS (row) |
| S:1087 | 0.730 | S046 | recall, row 21 docling/dynamic_token_noprefix | PASS (row) |
| S:1087 | -0.044 | S046 | difference, row 21 docling/dynamic_token_noprefix | PASS (row) |
| S:1087 | -0.106 | S046 | low, row 21 docling/dynamic_token_noprefix | PASS (row) |
| S:1087 | 0.015 | S046 | high, row 21 docling/dynamic_token_noprefix | PASS (row) |
| S:1087 | 0.268 | S046 | holm_p, row 21 docling/dynamic_token_noprefix | PASS (row) |
| S:1088 | 0.717 | S046 | recall, row 6 pdfplumber/dynamic_token_noprefix | PASS (row) |
| S:1088 | -0.086 | S046 | difference, row 6 pdfplumber/dynamic_token_noprefix | PASS (row) |
| S:1088 | -0.170 | S046 | low, row 6 pdfplumber/dynamic_token_noprefix | PASS (row) |
| S:1088 | -0.011 | S046 | high, row 6 pdfplumber/dynamic_token_noprefix | PASS (row) |
| S:1088 | 0.075 | S046 | holm_p, row 6 pdfplumber/dynamic_token_noprefix | PASS (row) |
| S:1088 | 0.690 | S046 | recall, row 24 pdfplumber/dynamic_token_noprefix | PASS (row) |
| S:1088 | -0.087 | S046 | difference, row 24 pdfplumber/dynamic_token_noprefix | PASS (row) |
| S:1088 | -0.180 | S046 | low, row 24 pdfplumber/dynamic_token_noprefix | PASS (row) |
| S:1088 | 0.004 | S046 | high, row 24 pdfplumber/dynamic_token_noprefix | PASS (row) |
| S:1088 | 0.174 | S046 | holm_p, row 24 pdfplumber/dynamic_token_noprefix | PASS (row) |
| S:1089 | 0.719 | S046 | recall, row 2 docling/docling_hybrid_noprefix | PASS (row) |
| S:1089 | -0.081 | S046 | difference, row 2 docling/docling_hybrid_noprefix | PASS (row) |
| S:1089 | -0.122 | S046 | low, row 2 docling/docling_hybrid_noprefix | PASS (row) |
| S:1089 | -0.039 | S046 | high, row 2 docling/docling_hybrid_noprefix | PASS (row) |
| S:1089 | 0.01 | S046 | holm_p, row 20 docling/docling_hybrid_noprefix | PASS (row) |
| S:1089 | 0.699 | S046 | recall, row 20 docling/docling_hybrid_noprefix | PASS (row) |
| S:1089 | -0.075 | S046 | difference, row 20 docling/docling_hybrid_noprefix | PASS (row) |
| S:1089 | -0.124 | S046 | low, row 20 docling/docling_hybrid_noprefix | PASS (row) |
| S:1089 | -0.028 | S046 | high, row 20 docling/docling_hybrid_noprefix | PASS (row) |
| S:1089 | 0.008 | S046 | holm_p, row 20 docling/docling_hybrid_noprefix | PASS (row) |
| S:1090 | 0.653 | S046 | recall, row 5 docling/section_table_prefix | PASS (row) |
| S:1090 | -0.148 | S046 | difference, row 5 docling/section_table_prefix | PASS (row) |
| S:1090 | -0.208 | S046 | low, row 5 docling/section_table_prefix | PASS (row) |
| S:1090 | -0.078 | S046 | high, row 5 docling/section_table_prefix | PASS (row) |
| S:1090 | 0.01 | S044 | without Indian[4], row stack.expected_primary | PASS (row) |
| S:1090 | 0.648 | S046 | recall, row 23 docling/section_table_prefix | PASS (row) |
| S:1090 | -0.127 | S046 | difference, row 23 docling/section_table_prefix | PASS (row) |
| S:1090 | -0.197 | S046 | low, row 23 docling/section_table_prefix | PASS (row) |
| S:1090 | -0.051 | S046 | high, row 23 docling/section_table_prefix | PASS (row) |
| S:1090 | 0.01 | S044 | without Indian[4], row stack.expected_primary | PASS (row) |
| S:1091 | 0.618 | S046 | recall, row 7 pdfplumber/section_table_prefix | PASS (row) |
| S:1091 | -0.184 | S046 | difference, row 7 pdfplumber/section_table_prefix | PASS (row) |
| S:1091 | -0.253 | S046 | low, row 7 pdfplumber/section_table_prefix | PASS (row) |
| S:1091 | -0.119 | S046 | high, row 7 pdfplumber/section_table_prefix | PASS (row) |
| S:1091 | 0.01 | S046 | p, row 17 docling/section_table_prefix | PASS (row) |
| S:1091 | 0.618 | S046 | recall, row 7 pdfplumber/section_table_prefix | PASS (row) |
| S:1091 | -0.158 | S046 | difference, row 25 pdfplumber/section_table_prefix | PASS (row) |
| S:1091 | -0.228 | S046 | low, row 25 pdfplumber/section_table_prefix | PASS (row) |
| S:1091 | -0.092 | S046 | high, row 25 pdfplumber/section_table_prefix | PASS (row) |
| S:1091 | 0.01 | S046 | p, row 17 docling/section_table_prefix | PASS (row) |
| S:1093 | 0 | S044 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1095 | 0.775 | S044 | oracle, row stack.summary.without Indian / primary + new | PASS (value only) |
| S:1096 | 0.777 | S044 | oracle, row stack.summary.without Indian / primary | PASS (value only) |
| S:1097 | 26 | S044 | setups, row stack.summary.all / primary | PASS (row) |
| S:1097 | 0.802 | S044 | best_recall, row stack.summary.all / primary | PASS (row) |
| S:1097 | -0.001 | S044 | gap, row stack.summary.all / primary | PASS (row) |
| S:1097 | -0.032 | S044 | gap_low, row stack.summary.all / primary | PASS (row) |
| S:1098 | 0.030 | S044 | all[4], row stack.expected_primary | PASS (row) |
| S:1098 | 0.791 | S044 | without Indian[1], row stack.expected_primary | PASS (row) |
| S:1098 | -0.014 | S044 | without Indian[2], row stack.expected_primary | PASS (row) |
| S:1098 | -0.044 | S044 | without Indian[3], row stack.expected_primary | PASS (row) |
| S:1098 | 0.014 | S044 | without Indian[4], row stack.expected_primary | PASS (row) |
| S:1098 | 6 | S054 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1098 | 32 | S044 | setups, row stack.summary.without Indian / primary + new | PASS (row) |
| S:1098 | 19 | S044 | documents, row stack.summary.all / primary | PASS (row) |
| S:1098 | 860 | S044 | questions, row stack.summary.all / primary | PASS (row) |
| S:1099 | 0.802 | S044 | best_recall, row stack.summary.all / primary + new | PASS (row) |
| S:1099 | 22 | S044 | tied, row stack.summary.all / primary + new | PASS (row) |
| S:1099 | +0.001 | S044 | gap, row stack.summary.all / primary + new | PASS (row) |
| S:1100 | -0.039 | S044 | gap_low, row stack.summary.all / primary + new | PASS (row) |
| S:1100 | 0.042 | S044 | gap_high, row stack.summary.all / primary + new | PASS (row) |
| S:1100 | 16 | S044 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1100 | 290 | S044 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1101 | 0.791 | S044 | best_recall, row stack.summary.without Indian / primary + new | PASS (row) |
| S:1101 | 16 | S044 | documents, row stack.summary.without Indian / primary + new | PASS (row) |
| S:1101 | -0.016 | S044 | gap, row stack.summary.without Indian / primary + new | PASS (row) |
| S:1101 | -0.048 | S044 | gap_low, row stack.summary.without Indian / primary + new | PASS (row) |
| S:1101 | 0.014 | S044 | gap_high, row stack.summary.without Indian / primary + new | PASS (row) |
| S:1102 | 107 | S047 | questions, row 4 | PASS (row) |
| S:1102 | 9 | S047 | documents, row 4 | PASS (row) |
| S:1102 | 0.860 | S047 | recall, row 5 | PASS (row) |
| S:1102 | 0.810 | S047 | recall, row 4 | PASS (row) |
| S:1103 | 0.779 | S048 | nearest_mean_recall, row 5 | PASS (value only) |
| S:1103 | 0.716 | S047 | recall, row 3 | PASS (value only) |
| S:1103 | 6 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1103 | 0 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1104 | -0.145 | S049 | difference, row 6 | PASS (row) |
| S:1104 | -0.280 | S049 | low, row 6 | PASS (row) |
| S:1104 | -0.008 | S049 | high, row 6 | PASS (row) |
| S:1105 | 6 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1108 | +0.008 | S048 | residual, row 2 | PASS (row) |
| S:1108 | +0.017 | S048 | residual, row 3 | PASS (row) |
| S:1108 | -0.014 | S048 | residual, row 6 | PASS (row) |
| S:1108 | -0.036 | S048 | residual, row 7 | PASS (row) |
| S:1108 | 0.028 | S048 | residual_sd, row 2 | PASS (row) |
| S:1108 | 0.022 | S048 | residual_sd, row 6 | PASS (row) |
| S:1109 | -0.020 | S048 | residual, row 5 | PASS (value only) |
| S:1110 | -0.095 | S048 | residual, row 4 | PASS (row) |
| S:1110 | 383 | S048 | measured_size, row 4 | PASS (row) |
| S:1110 | -0.086 | S046 | difference, row 6 | PASS (value only) |
| S:1111 | 413 | S087 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1111 | 5,363 | S050 | row_chunks, row 5 | PASS (row) |
| S:1111 | 5,171 | S050 | row_chunks_under_100, row 5 | PASS (row) |
| S:1111 | 100 | S051 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1111 | 1,270 | S050 | section_chunks, row 5 | PASS (row) |
| S:1112 | 6,633 | S051 | chunks, row 5 | PASS (row) |
| S:1112 | 100 | S051 | median_tokens, row 5 | PASS (row) |
| S:1112 | 1,304 | S051 | max_tokens, row 5 | PASS (row) |
| S:1112 | 211 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1113 | 1,000 | S088 | main_tokens_median, row 3 | PASS (row) |
| S:1113 | 3 | S088 | main_rank_median, row 3 | PASS (row) |
| S:1113 | 234 | S088 | reference_main_tokens_median, row 3 | PASS (row) |
| S:1113 | 1 | S088 | gold_chunks_median, row 3 | PASS (row) |
| S:1113 | 1,329 | S053 | characters, row 438 | PASS (value only) |
| S:1114 | 2,538 | S052 | chunks_above, row 3 | PASS (value only) |
| S:1114 | 66% | S054 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1114 | 1,250 | S054 | tokens_read, row 756 | PASS (value only) |
| S:1116 | 1,383 | S050 | unlocated, row 2 | PASS (row) |
| S:1116 | 3,400 | S050 | hybrid_chunks, row 2 | PASS (row) |
| S:1117 | 1,246 | S053 | characters, row 298 | PASS (value only) |
| S:1119 | 137 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1119 | 70 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1119 | 33 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1120 | 20 | S089 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1120 | 14 | S089 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1120 | 844,816 | S050 | gap_chars, row 2 | PASS (value only) |
| S:1121 | 2,452,841 | S050 | document_chars, row 2 | PASS (value only) |
| S:1121 | 34% | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1121 | 610 | S087 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1121 | 30% | S087 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1121 | 900 | S053 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1126 | 1 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1126 | 1,024 | S051 | max_tokens, row 2 | PASS (value only) |
| S:1127 | 1 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1127 | 128 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1128 | 1,056 | S054 | prefix_tokens_read, row 213 | PASS (value only) |
| S:1128 | 1,304 | S051 | max_tokens, row 5 | PASS (value only) |
| S:1128 | 84% | S054 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1129 | 88% | S054 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1129 | 1,102 | S054 | prefix_tokens_read, row 794 | PASS (value only) |
| S:1129 | 6 | S054 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1130 | 44.8 | S090 | prefix_tokens_read, row 2 | PASS (row) |
| S:1130 | 3.6% | S090 | prefix_share, row 2 | PASS (row) |
| S:1130 | 2 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1130 | 3 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1136 | -14 | S026 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1136 | -15 | S026 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1136 | 25 | S028 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1136 | 2 | S028 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1137 | 0 | S028 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1137 | 25 | S028 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1138 | -12 | S026 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1138 | -13 | S026 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1139 | 19 | S025 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1142 | 19 | S025 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1144 | 25 | S029 | aggregate | PASS (recomputed) |
| S:1144 | 271,032 | S029 | aggregate | PASS (recomputed) |
| S:1144 | 964 | S029 | aggregate | PASS (recomputed) |
| S:1144 | 10,744 | S029 | aggregate | PASS (recomputed) |
| S:1144 | 35,788 | S030 | index_tokens, row 98 docling/llm_regex_run1_noprefix | PASS (row) |
| S:1144 | 0.30 | S029 | aggregate | PASS (recomputed) |
| S:1144 | 0.607 | S030 | recall, row 98 docling/llm_regex_run1_noprefix | PASS (row) |
| S:1145 | 25 | S029 | aggregate | PASS (recomputed) |
| S:1145 | 271,032 | S029 | aggregate | PASS (recomputed) |
| S:1145 | 826 | S029 | aggregate | PASS (recomputed) |
| S:1145 | 10,740 | S029 | aggregate | PASS (recomputed) |
| S:1145 | 35,788 | S030 | index_tokens, row 93 docling/llm_regex_run2_noprefix | PASS (row) |
| S:1145 | 0.30 | S029 | aggregate | PASS (recomputed) |
| S:1145 | 0.629 | S030 | recall, row 93 docling/llm_regex_run2_noprefix | PASS (row) |
| S:1146 | 25 | S029 | aggregate | PASS (recomputed) |
| S:1146 | 271,032 | S029 | aggregate | PASS (recomputed) |
| S:1146 | 835 | S029 | aggregate | PASS (recomputed) |
| S:1146 | 10,740 | S029 | aggregate | PASS (recomputed) |
| S:1146 | 35,788 | S030 | index_tokens, row 97 docling/llm_regex_run3_noprefix | PASS (row) |
| S:1146 | 0.30 | S029 | aggregate | PASS (recomputed) |
| S:1146 | 0.621 | S030 | recall, row 97 docling/llm_regex_run3_noprefix | PASS (row) |
| S:1147 | 25 | S029 | aggregate | PASS (recomputed) |
| S:1147 | 274,997 | S029 | aggregate | PASS (recomputed) |
| S:1147 | 1,104 | S029 | aggregate | PASS (recomputed) |
| S:1147 | 10,891 | S029 | aggregate | PASS (recomputed) |
| S:1147 | 31,855 | S030 | index_tokens, row 80 pdfplumber/llm_regex_run1_noprefix | PASS (row) |
| S:1147 | 0.34 | S029 | aggregate | PASS (recomputed) |
| S:1147 | 0.656 | S030 | recall, row 80 pdfplumber/llm_regex_run1_noprefix | PASS (row) |
| S:1148 | 25 | S029 | aggregate | PASS (recomputed) |
| S:1148 | 274,997 | S029 | aggregate | PASS (recomputed) |
| S:1148 | 1,136 | S029 | aggregate | PASS (recomputed) |
| S:1148 | 10,893 | S029 | aggregate | PASS (recomputed) |
| S:1148 | 31,855 | S030 | index_tokens, row 83 pdfplumber/llm_regex_run2_noprefix | PASS (row) |
| S:1148 | 0.34 | S029 | aggregate | PASS (recomputed) |
| S:1148 | 0.651 | S030 | recall, row 83 pdfplumber/llm_regex_run2_noprefix | PASS (row) |
| S:1149 | 25 | S029 | aggregate | PASS (recomputed) |
| S:1149 | 274,997 | S029 | aggregate | PASS (recomputed) |
| S:1149 | 1,043 | S029 | aggregate | PASS (recomputed) |
| S:1149 | 10,893 | S029 | aggregate | PASS (recomputed) |
| S:1149 | 31,855 | S030 | index_tokens, row 85 pdfplumber/llm_regex_run3_noprefix | PASS (row) |
| S:1149 | 0.34 | S029 | aggregate | PASS (recomputed) |
| S:1149 | 0.648 | S030 | recall, row 85 pdfplumber/llm_regex_run3_noprefix | PASS (row) |
| S:1150 | 75 | S029 | aggregate | PASS (recomputed) |
| S:1150 | 813,096 | S029 | aggregate | PASS (recomputed) |
| S:1150 | 2,625 | S029 | aggregate | PASS (recomputed) |
| S:1151 | 75 | S029 | aggregate | PASS (recomputed) |
| S:1151 | 824,991 | S029 | aggregate | PASS (recomputed) |
| S:1151 | 3,283 | S029 | aggregate | PASS (recomputed) |
| S:1153 | 8.1 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1153 | 37 | S026 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1154 | 36,305 | S030 | index_tokens, row 73 | PASS (value only) |
| S:1155 | 32,089 | S030 | index_tokens, row 76 | PASS (value only) |
| S:1155 | 35,788 | S030 | index_tokens, row 13 | PASS (value only) |
| S:1155 | 35,803 | S030 | index_tokens, row 11 | PASS (value only) |
| S:1155 | 31,855 | S030 | index_tokens, row 8 | PASS (value only) |
| S:1156 | 30% | S029 | aggregate | PASS (recomputed) |
| S:1156 | 46,528 | S029 | aggregate | PASS (recomputed) |
| S:1156 | 46,532 | S029 | aggregate | PASS (recomputed) |
| S:1157 | 34% | S029 | aggregate | PASS (recomputed) |
| S:1157 | 42,746 | S029 | aggregate | PASS (recomputed) |
| S:1157 | 42,748 | S029 | aggregate | PASS (recomputed) |
| S:1157 | 0.607 | S029 | aggregate | PASS (recomputed) |
| S:1157 | 0.656 | S029 | aggregate | PASS (recomputed) |
| S:1158 | 0.802 | S025 | best_single_recall, row stack.summary.full | PASS (row) |
| S:1158 | 22 | S026 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1158 | 100 | S025 | setups, row stack.summary.full | PASS (row) |
| S:1206 | 16 | S055 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1206 | 0 | S055 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1206 | 24 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1206 | 24 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1208 | 26 | S056 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1208 | 19 | S056 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1208 | 860 | S056 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1208 | 16 | S056 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1208 | 290 | S056 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1209 | 0.809 | S056 | best_recall, row 6 nomic/all tuning/hybrid | PASS (row) |
| S:1209 | 17 | S056 | tied, row 6 nomic/all tuning/hybrid | PASS (row) |
| S:1209 | 0.808 | S056 | oracle, row 6 nomic/all tuning/hybrid | PASS (row) |
| S:1209 | -0.000 | S056 | gap, row 6 nomic/all tuning/hybrid | PASS (row) |
| S:1209 | -0.036 | S056 | gap_low, row 6 nomic/all tuning/hybrid | PASS (row) |
| S:1209 | 0.034 | S056 | gap_high, row 6 nomic/all tuning/hybrid | PASS (row) |
| S:1210 | 0.809 | S056 | best_recall, row 8 nomic/without Indian/hybrid | PASS (row) |
| S:1210 | 10 | S056 | tied, row 8 nomic/without Indian/hybrid | PASS (row) |
| S:1210 | 0.788 | S056 | oracle, row 8 nomic/without Indian/hybrid | PASS (row) |
| S:1210 | -0.020 | S056 | gap, row 8 nomic/without Indian/hybrid | PASS (row) |
| S:1210 | -0.056 | S056 | gap_low, row 8 nomic/without Indian/hybrid | PASS (row) |
| S:1210 | 0.017 | S056 | gap_high, row 8 nomic/without Indian/hybrid | PASS (row) |
| S:1211 | 0.758 | S056 | best_recall, row 7 nomic/all tuning/dense | PASS (row) |
| S:1211 | 11 | S056 | tied, row 7 nomic/all tuning/dense | PASS (row) |
| S:1211 | 0.747 | S056 | oracle, row 7 nomic/all tuning/dense | PASS (row) |
| S:1211 | -0.012 | S056 | gap, row 7 nomic/all tuning/dense | PASS (row) |
| S:1211 | -0.056 | S056 | gap_low, row 7 nomic/all tuning/dense | PASS (row) |
| S:1211 | 0.036 | S056 | gap_high, row 7 nomic/all tuning/dense | PASS (row) |
| S:1212 | 0.745 | S056 | best_recall, row 9 nomic/without Indian/dense | PASS (row) |
| S:1212 | 12 | S056 | tied, row 9 nomic/without Indian/dense | PASS (row) |
| S:1212 | 0.723 | S056 | oracle, row 9 nomic/without Indian/dense | PASS (row) |
| S:1212 | -0.022 | S056 | gap, row 9 nomic/without Indian/dense | PASS (row) |
| S:1212 | -0.074 | S056 | gap_low, row 9 nomic/without Indian/dense | PASS (row) |
| S:1212 | 0.035 | S056 | gap_high, row 9 nomic/without Indian/dense | PASS (row) |
| S:1213 | 0.802 | S056 | best_recall, row 2 bge-m3/all tuning/hybrid | PASS (row) |
| S:1213 | 21 | S056 | tied, row 2 bge-m3/all tuning/hybrid | PASS (row) |
| S:1213 | +0.002 | S056 | gap, row 2 bge-m3/all tuning/hybrid | PASS (row) |
| S:1213 | -0.030 | S056 | gap_low, row 2 bge-m3/all tuning/hybrid | PASS (row) |
| S:1213 | 0.035 | S056 | gap_high, row 2 bge-m3/all tuning/hybrid | PASS (row) |
| S:1214 | 0.791 | S056 | best_recall, row 4 bge-m3/without Indian/hybrid | PASS (row) |
| S:1214 | 15 | S056 | tied, row 4 bge-m3/without Indian/hybrid | PASS (row) |
| S:1214 | -0.016 | S056 | gap, row 4 bge-m3/without Indian/hybrid | PASS (row) |
| S:1214 | -0.048 | S056 | gap_low, row 4 bge-m3/without Indian/hybrid | PASS (row) |
| S:1214 | 0.013 | S056 | gap_high, row 4 bge-m3/without Indian/hybrid | PASS (row) |
| S:1215 | 0.783 | S056 | best_recall, row 3 bge-m3/all tuning/dense | PASS (row) |
| S:1215 | -0.015 | S056 | gap, row 3 bge-m3/all tuning/dense | PASS (row) |
| S:1215 | -0.046 | S056 | gap_low, row 3 bge-m3/all tuning/dense | PASS (row) |
| S:1215 | 0.015 | S056 | gap_high, row 3 bge-m3/all tuning/dense | PASS (row) |
| S:1215 | 0.763 | S056 | best_recall, row 5 bge-m3/without Indian/dense | PASS (row) |
| S:1215 | -0.026 | S056 | gap, row 5 bge-m3/without Indian/dense | PASS (row) |
| S:1216 | -0.063 | S056 | gap_low, row 5 bge-m3/without Indian/dense | PASS (row) |
| S:1216 | 0.008 | S056 | gap_high, row 5 bge-m3/without Indian/dense | PASS (row) |
| S:1217 | 34 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1217 | 750 | S059 | budget, row 17 pdfplumber/langchain_recursive_size256_overl | PASS (row) |
| S:1217 | 1,250 | S059 | budget, row 15 docling/langchain_recursive_size384_overlap0 | PASS (row) |
| S:1217 | 2,000 | S057 | resamples, row stack | PASS (value only) |
| S:1217 | -0.951 | S059 | spearman, row 17 pdfplumber/langchain_recursive_size256_overl | PASS (row) |
| S:1217 | -0.804 | S059 | spearman, row 15 docling/langchain_recursive_size384_overlap0 | PASS (row) |
| S:1218 | -0.941 | S059 | spearman, row 23 | PASS (value only) |
| S:1218 | -0.752 | S059 | spearman, row 21 | PASS (value only) |
| S:1218 | 34 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1218 | -0.946 | S059 | spearman, row 2 | PASS (value only) |
| S:1218 | -0.738 | S059 | spearman, row 4 | PASS (value only) |
| S:1218 | -0.890 | S059 | spearman, row 12 | PASS (value only) |
| S:1218 | -0.642 | S059 | spearman, row 10 | PASS (value only) |
| S:1218 | 6 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1218 | 6 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1219 | 215 | S059 | best_size, row 2 docling/langchain_recursive_size256_overlap0 | PASS (row) |
| S:1219 | 305 | S059 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1219 | 216 | S059 | best_size, row 8 docling/langchain_recursive_size256_overlap0 | PASS (row) |
| S:1219 | 304 | S059 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1219 | 215 | S059 | best_size, row 2 docling/langchain_recursive_size256_overlap0 | PASS (row) |
| S:1219 | 404 | S059 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1219 | 216 | S059 | best_size, row 8 docling/langchain_recursive_size256_overlap0 | PASS (row) |
| S:1219 | 402 | S059 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1220 | 256 | S060 | size, row 2627 | PASS (row) |
| S:1220 | 1,024 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1220 | 24 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1220 | +0.101 | S060 | random_recall, row 2627 | PASS (row) |
| S:1220 | +0.268 | S055 | difference, row 62 | PASS (value only) |
| S:1221 | -0.099 | S055 | difference, row 57 | PASS (value only) |
| S:1221 | -0.062 | S055 | difference, row 54 docling/langchain_recursive/k | PASS (row) |
| S:1221 | +0.101 | S055 | difference, row 56 | PASS (value only) |
| S:1221 | +0.165 | S055 | difference, row 52 | PASS (value only) |
| S:1221 | +0.092 | S055 | low, row 26 | PASS (value only) |
| S:1221 | +0.258 | S055 | high, row 79 | PASS (value only) |
| S:1221 | -0.114 | S055 | low, row 54 docling/langchain_recursive/k | PASS (row) |
| S:1221 | -0.071 | S055 | difference, row 78 | PASS (value only) |
| S:1221 | +0.111 | S055 | low, row 2 | PASS (value only) |
| S:1221 | +0.179 | S055 | difference, row 88 | PASS (value only) |
| S:1222 | +0.113 | S055 | difference, row 8 | PASS (value only) |
| S:1222 | +0.203 | S055 | difference, row 14 | PASS (value only) |
| S:1222 | -0.137 | S055 | difference, row 3 | PASS (value only) |
| S:1222 | -0.088 | S055 | difference, row 18 | PASS (value only) |
| S:1222 | +0.106 | S055 | difference, row 10 | PASS (value only) |
| S:1222 | +0.150 | S055 | difference, row 16 | PASS (value only) |
| S:1222 | +0.095 | S055 | difference, row 41 | PASS (value only) |
| S:1222 | +0.186 | S055 | difference, row 38 | PASS (value only) |
| S:1222 | -0.156 | S055 | difference, row 27 | PASS (value only) |
| S:1222 | -0.104 | S055 | difference, row 12 | PASS (value only) |
| S:1223 | +0.117 | S055 | difference, row 34 | PASS (value only) |
| S:1223 | +0.159 | S055 | difference, row 40 | PASS (value only) |
| S:1226 | 0.801 | S059 | best_recall, row 21 | PASS (value only) |
| S:1226 | -0.001 | S055 | p, row 30 | PASS (value only) |
| S:1226 | -0.032 | S055 | high, row 90 | PASS (value only) |
| S:1226 | 0.030 | S055 | holm_p, row 7 | PASS (value only) |
| S:1226 | 20 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1227 | 0.777 | S060 | lift, row 391 | PASS (value only) |
| S:1227 | -0.014 | S055 | p, row 22 pdfplumber/method1_tree/k | PASS (row) |
| S:1227 | -0.044 | S060 | lift, row 1182 | PASS (value only) |
| S:1227 | 0.014 | S055 | p, row 22 pdfplumber/method1_tree/k | PASS (row) |
| S:1227 | 15 | S056 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1228 | 0.05 | S055 | low, row 13 | PASS (value only) |
| S:1228 | 5 | S055 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1228 | 8 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1229 | 0.055 | S055 | holm_p, row 34 | PASS (value only) |
| S:1229 | 0.069 | S055 | holm_p, row 28 | PASS (value only) |
| S:1229 | 3 | S060 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1230 | 0.066 | S060 | random_recall, row 303 | PASS (value only) |
| S:1230 | 0 | S060 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1367 | 2,238 | S091 | wall_seconds, row costs.totals | PASS (value only) |
| S:1368 | 53 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1368 | 256 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1369 | 53 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1370 | 908 | S092 | aggregate | PASS (recomputed) |
| S:1371 | 4,104,700 | S092 | aggregate | PASS (recomputed) |
| S:1371 | 2,924,105 | S092 | aggregate | PASS (recomputed) |
| S:1371 | 28 | S092 | aggregate | PASS (recomputed) |
| S:1371 | 19 | S092 | aggregate | PASS (recomputed) |
| S:1371 | 833 | S092 | aggregate | PASS (recomputed) |
| S:1371 | 2,416,889 | S092 | aggregate | PASS (recomputed) |
| S:1371 | 1,423,284 | S092 | aggregate | PASS (recomputed) |
| S:1371 | 70 | S092 | aggregate | PASS (recomputed) |
| S:1371 | 66 | S092 | aggregate | PASS (recomputed) |
| S:1371 | 1,081 | S092 | aggregate | PASS (recomputed) |
| S:1372 | 509,575 | S092 | aggregate | PASS (recomputed) |
| S:1372 | 435,919 | S092 | aggregate | PASS (recomputed) |
| S:1372 | 29 | S092 | aggregate | PASS (recomputed) |
| S:1372 | 19 | S092 | aggregate | PASS (recomputed) |
| S:1376 | 0 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1376 | 66 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1377 | 58 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1377 | 114 | S091 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1377 | 50 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1377 | 86 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1378 | 28 | S092 | aggregate | PASS (recomputed) |
| S:1378 | 19 | S092 | aggregate | PASS (recomputed) |
| S:1378 | 29 | S092 | aggregate | PASS (recomputed) |
| S:1378 | 19 | S092 | aggregate | PASS (recomputed) |
| S:1380 | 70 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1383 | 66 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1383 | 4 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1461 | 127 | S094 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1462 | 0 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1462 | 146 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1463 | 422 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1463 | 2 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1463 | 131 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1463 | 2 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1463 | 110 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1463 | 3 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1463 | 21 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1464 | 0.0 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1464 | 0.0003 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1464 | 11 | S091 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1464 | 5% | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1464 | 0.107 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1464 | 1.515 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1464 | 7 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1464 | 90 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1465 | 1 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1465 | 2 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1465 | 1 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1466 | 66 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1466 | 70 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1466 | 2 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1467 | 109 | S095 | aggregate | PASS (recomputed) |
| S:1467 | 81 | S095 | aggregate | PASS (recomputed) |
| S:1467 | 96 | S095 | aggregate | PASS (recomputed) |
| S:1468 | 55 | S095 | aggregate | PASS (recomputed) |
| S:1468 | 66 | S095 | aggregate | PASS (recomputed) |
| S:1468 | 52 | S095 | aggregate | PASS (recomputed) |
| S:1468 | 61 | S095 | aggregate | PASS (recomputed) |
| S:1468 | 77 | S095 | aggregate | PASS (recomputed) |
| S:1468 | 77 | S095 | aggregate | PASS (recomputed) |
| S:1468 | 51 | S095 | aggregate | PASS (recomputed) |
| S:1468 | 67 | S095 | aggregate | PASS (recomputed) |
| S:1468 | 45 | S095 | aggregate | PASS (recomputed) |
| S:1468 | 56 | S095 | aggregate | PASS (recomputed) |
| S:1468 | 15 | S095 | aggregate | PASS (recomputed) |
| S:1468 | 18 | S095 | aggregate | PASS (recomputed) |
| S:1468 | 0.495 | S095 | aggregate | PASS (recomputed) |
| S:1468 | 0.358 | S095 | aggregate | PASS (recomputed) |
| S:1468 | 0.198 | S095 | aggregate | PASS (recomputed) |
| S:1469 | 0.532 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1469 | 0.444 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1469 | 0.844 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1469 | 98 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1469 | 170 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1470 | 4 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1470 | 2 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1471 | 1 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1471 | 20 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1471 | 84% | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1472 | 3 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1472 | 4 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1473 | 2 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1473 | 77 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1473 | 15 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1474 | 85 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1474 | 96.9 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1474 | 1.00 | S093 | empty_pages, row costs.stages[2] | PASS (value only) |
| S:1477 | 3 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1477 | 11 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1477 | 10.7 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1477 | 151.5% | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1478 | 11 | S091 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1478 | 1 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1478 | 0 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1478 | 0 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1480 | 0.604 | S095 | aggregate | PASS (recomputed) |
| S:1480 | 89 | S095 | aggregate | PASS (recomputed) |
| S:1480 | 68 | S095 | aggregate | PASS (recomputed) |
| S:1480 | 91 | S095 | aggregate | PASS (recomputed) |
| S:1481 | 90 | S095 | aggregate | PASS (recomputed) |
| S:1481 | 62 | S095 | aggregate | PASS (recomputed) |
| S:1481 | 85 | S095 | aggregate | PASS (recomputed) |
| S:1481 | 40 | S095 | aggregate | PASS (recomputed) |
| S:1481 | 40 | S095 | aggregate | PASS (recomputed) |
| S:1482 | 15 | S095 | aggregate | PASS (recomputed) |
| S:1482 | 95 | S095 | aggregate | PASS (recomputed) |
| S:1482 | 85 | S095 | aggregate | PASS (recomputed) |
| S:1482 | 61 | S095 | aggregate | PASS (recomputed) |
| S:1482 | 83 | S095 | aggregate | PASS (recomputed) |
| S:1482 | 229 | S095 | aggregate | PASS (recomputed) |
| S:1483 | 1 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1484 | 530 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1484 | 98 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1484 | 91 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1484 | 7 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1488 | 0.604 | S096 | threshold, row stack | PASS (value only) |
| S:1499 | 1 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1500 | 85 | S095 | aggregate | PASS (recomputed) |
| S:1500 | 1.00 | S095 | aggregate | PASS (recomputed) |
| S:1501 | 77 | S095 | aggregate | PASS (recomputed) |
| S:1501 | 15 | S095 | aggregate | PASS (recomputed) |
| S:1504 | 1 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1505 | 229 | S095 | aggregate | PASS (recomputed) |
| S:1505 | 85 | S095 | aggregate | PASS (recomputed) |
| S:1505 | 61 | S095 | aggregate | PASS (recomputed) |
| S:1505 | 83 | S095 | aggregate | PASS (recomputed) |
| S:1505 | 95 | S095 | aggregate | PASS (recomputed) |
| S:1505 | 40 | S095 | aggregate | PASS (recomputed) |
| S:1505 | 40 | S095 | aggregate | PASS (recomputed) |
| S:1505 | 15 | S095 | aggregate | PASS (recomputed) |
| S:1506 | 7 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1506 | 11 | S091 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1507 | 5% | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1509 | 2 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1510 | 1 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1511 | 2 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1512 | 2 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1512 | 2 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1513 | 11 | S091 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1515 | 1 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1594 | 7,899 | S097 | wall_seconds, row costs.stages[0] | PASS (value only) |
| S:1597 | 1 | S097 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1597 | 8,192 | S097 | max_length, row stack.embedder | PASS (value only) |
| S:1597 | 16 | S097 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1598 | 1.0 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1598 | 53 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1598 | 13 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1598 | 2 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1599 | 93,209 | S098 | aggregate | PASS (recomputed) |
| S:1599 | 1.000 | S098 | aggregate | PASS (recomputed) |
| S:1599 | 92,923 | S098 | aggregate | PASS (recomputed) |
| S:1599 | 286 | S098 | aggregate | PASS (recomputed) |
| S:1599 | 0 | S098 | aggregate | PASS (recomputed) |
| S:1602 | 23,950 | S098 | aggregate | PASS (recomputed) |
| S:1602 | 2 | S098 | aggregate | PASS (recomputed) |
| S:1602 | 5 | S098 | aggregate | PASS (recomputed) |
| S:1602 | 7 | S098 | aggregate | PASS (recomputed) |
| S:1603 | 12,193 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1604 | 5 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1604 | 2 | S093 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1654 | -2 | S061 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1654 | -3 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1655 | -4 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1655 | -5 | S066 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1655 | -6 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1655 | -7 | S066 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1658 | 1 | S062 | held_out_1_best_rank, row 2 held-out 1/P4-FINAL-20261106-1/P3-FINAL-2026 | PASS (row) |
| S:1658 | 17 | S062 | documents, row 2 held-out 1/P4-FINAL-20261106-1/P3-FINAL-2026 | PASS (row) |
| S:1658 | 530 | S062 | questions, row 2 held-out 1/P4-FINAL-20261106-1/P3-FINAL-2026 | PASS (row) |
| S:1658 | 0.772 | S062 | held_out_1_best_recall, row 2 held-out 1/P4-FINAL-20261106-1/P3-FINAL-2026 | PASS (row) |
| S:1658 | 0.765 | S062 | oracle, row 2 held-out 1/P4-FINAL-20261106-1/P3-FINAL-2026 | PASS (row) |
| S:1658 | -0.007 | S062 | gap, row 2 held-out 1/P4-FINAL-20261106-1/P3-FINAL-2026 | PASS (row) |
| S:1658 | -0.045 | S062 | gap_low, row 2 held-out 1/P4-FINAL-20261106-1/P3-FINAL-2026 | PASS (row) |
| S:1658 | 0.023 | S062 | gap_high, row 2 held-out 1/P4-FINAL-20261106-1/P3-FINAL-2026 | PASS (row) |
| S:1659 | 52 | S064 | documents, row stack.summary.primary | PASS (row) |
| S:1659 | 229 | S064 | questions, row stack.summary.primary | PASS (row) |
| S:1659 | 0.836 | S064 | best_single_recall, row stack.summary.primary | PASS (row) |
| S:1659 | 0.792 | S064 | oracle, row stack.summary.primary | PASS (row) |
| S:1659 | -0.045 | S064 | gap, row stack.summary.primary | PASS (row) |
| S:1659 | -0.096 | S064 | gap_interval[0], row stack.summary.primary | PASS (row) |
| S:1659 | 0.002 | S064 | gap_interval[1], row stack.summary.primary | PASS (row) |
| S:1660 | 52 | S065 | documents, row stack.summary.primary | PASS (row) |
| S:1660 | 240 | S065 | questions, row stack.summary.primary | PASS (row) |
| S:1660 | 0.838 | S065 | best_single_recall, row stack.summary.primary | PASS (row) |
| S:1660 | 0.789 | S065 | oracle, row stack.summary.primary | PASS (row) |
| S:1660 | -0.049 | S065 | gap, row stack.summary.primary | PASS (row) |
| S:1660 | -0.101 | S065 | gap_interval[0], row stack.summary.primary | PASS (row) |
| S:1660 | -0.001 | S065 | gap_interval[1], row stack.summary.primary | PASS (row) |
| S:1661 | 29 | S066 | documents, row stack.summary.primary | PASS (row) |
| S:1661 | 95 | S066 | questions, row stack.summary.primary | PASS (row) |
| S:1661 | 0.916 | S066 | best_single_recall, row stack.summary.primary | PASS (row) |
| S:1661 | 0.895 | S066 | oracle, row stack.summary.primary | PASS (row) |
| S:1661 | -0.021 | S066 | gap, row stack.summary.primary | PASS (row) |
| S:1661 | -0.058 | S066 | gap_interval[0], row stack.summary.primary | PASS (row) |
| S:1661 | 0.018 | S066 | gap_interval[1], row stack.summary.primary | PASS (row) |
| S:1662 | 0 | S064 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1663 | 1 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1663 | 0.715 | S062 | tuning_winner_recall, row 2 | PASS (value only) |
| S:1663 | 20 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1663 | 26 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1663 | 2 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1664 | 0.828 | S062 | tuning_winner_recall, row 3 | PASS (value only) |
| S:1664 | 2 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1664 | 0.826 | S062 | tuning_winner_recall, row 4 | PASS (value only) |
| S:1664 | 3 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1664 | 0.916 | S062 | tuning_winner_recall, row 5 | PASS (value only) |
| S:1664 | 1 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1665 | 229 | S064 | questions, row stack.summary.full | PASS (row) |
| S:1665 | -0.042 | S064 | gap, row stack.summary.full | PASS (row) |
| S:1666 | -0.093 | S064 | gap_interval[0], row stack.summary.full | PASS (row) |
| S:1666 | 0.006 | S064 | gap_interval[1], row stack.summary.full | PASS (row) |
| S:1666 | 7 | S068 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1666 | 11 | S068 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1666 | 222 | S069 | questions, row 3 without shape > 5%/docling/method1_tree_T256 | PASS (row) |
| S:1666 | -0.053 | S069 | gap, row 3 without shape > 5%/docling/method1_tree_T256 | PASS (row) |
| S:1666 | -0.105 | S069 | gap_low, row 3 without shape > 5%/docling/method1_tree_T256 | PASS (row) |
| S:1666 | -0.005 | S069 | gap_high, row 3 without shape > 5%/docling/method1_tree_T256 | PASS (row) |
| S:1667 | 69 | S067 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1668 | 17 | S099 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1668 | 52 | S099 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1668 | 759 | S067 | questions, row 2 pooled (secondary) | PASS (row) |
| S:1668 | -0.014 | S067 | gap_oracle_minus_tuning_winner, row 2 pooled (secondary) | PASS (row) |
| S:1668 | -0.059 | S067 | gap_low, row 2 pooled (secondary) | PASS (row) |
| S:1668 | 0.030 | S067 | gap_high, row 2 pooled (secondary) | PASS (row) |
| S:1668 | 0.089 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1668 | 1 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1669 | 0.068 | S070 | gap, row 25 | PASS (value only) |
| S:1670 | 13 | S061 | setups, row 2 P3-H2-20261124-1/docling/all | PASS (row) |
| S:1670 | 750 | S061 | budget, row 2 P3-H2-20261124-1/docling/all | PASS (row) |
| S:1670 | -0.885 | S061 | spearman, row 2 P3-H2-20261124-1/docling/all | PASS (row) |
| S:1670 | -0.929 | S061 | low, row 2 P3-H2-20261124-1/docling/all | PASS (row) |
| S:1670 | -0.313 | S061 | high, row 2 P3-H2-20261124-1/docling/all | PASS (row) |
| S:1671 | 1,250 | S061 | budget, row 6 P3-H2-20261124-1/docling/all | PASS (row) |
| S:1671 | -0.830 | S061 | spearman, row 6 P3-H2-20261124-1/docling/all | PASS (row) |
| S:1671 | -0.901 | S061 | low, row 6 P3-H2-20261124-1/docling/all | PASS (row) |
| S:1671 | -0.412 | S061 | high, row 6 P3-H2-20261124-1/docling/all | PASS (row) |
| S:1671 | 2,000 | S061 | budget, row 10 P3-H2-20261124-1/docling/all | PASS (row) |
| S:1671 | -0.148 | S061 | spearman, row 10 P3-H2-20261124-1/docling/all | PASS (row) |
| S:1671 | -0.648 | S061 | low, row 10 P3-H2-20261124-1/docling/all | PASS (row) |
| S:1671 | 0.495 | S061 | high, row 10 P3-H2-20261124-1/docling/all | PASS (row) |
| S:1671 | -0.714 | S061 | spearman, row 14 P3-H2-20261124-1/pdfplumber/all | PASS (row) |
| S:1671 | -0.863 | S061 | low, row 14 P3-H2-20261124-1/pdfplumber/all | PASS (row) |
| S:1671 | -0.121 | S061 | high, row 14 P3-H2-20261124-1/pdfplumber/all | PASS (row) |
| S:1671 | -0.599 | S061 | spearman, row 18 P3-H2-20261124-1/pdfplumber/all | PASS (row) |
| S:1672 | -0.841 | S061 | low, row 18 P3-H2-20261124-1/pdfplumber/all | PASS (row) |
| S:1672 | 0.033 | S061 | high, row 18 P3-H2-20261124-1/pdfplumber/all | PASS (row) |
| S:1672 | -0.231 | S061 | spearman, row 22 P3-H2-20261124-1/pdfplumber/all | PASS (row) |
| S:1672 | -0.731 | S061 | low, row 22 P3-H2-20261124-1/pdfplumber/all | PASS (row) |
| S:1672 | 0.533 | S061 | high, row 22 P3-H2-20261124-1/pdfplumber/all | PASS (row) |
| S:1672 | -0.885 | S061 | low, row 73 P3-H2-20261124-3/pdfplumber/pharmaceuticals | PASS (row) |
| S:1672 | -0.764 | S061 | spearman, row 30 | PASS (value only) |
| S:1672 | -0.352 | S061 | spearman, row 34 | PASS (value only) |
| S:1672 | -0.665 | S061 | spearman, row 38 | PASS (value only) |
| S:1673 | -0.516 | S061 | high, row 4 | PASS (value only) |
| S:1673 | -0.225 | S061 | spearman, row 46 | PASS (value only) |
| S:1673 | -0.813 | S061 | spearman, row 50 | PASS (value only) |
| S:1673 | -0.582 | S061 | high, row 52 | PASS (value only) |
| S:1673 | -0.632 | S061 | spearman, row 58 P3-H2-20261124-3/docling/all | PASS (row) |
| S:1673 | -0.681 | S061 | low, row 58 P3-H2-20261124-3/docling/all | PASS (row) |
| S:1673 | -0.484 | S061 | spearman, row 66 | PASS (value only) |
| S:1673 | -0.055 | S061 | spearman, row 70 | PASS (value only) |
| S:1674 | 2,000 | S064 | resamples, row stack | PASS (value only) |
| S:1674 | 5 | S066 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1674 | 6 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1675 | 0 | S064 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1676 | 2,000 | S064 | resamples, row stack | PASS (value only) |
| S:1678 | 1 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1679 | 23 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1679 | 2 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1679 | 4 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1679 | 17 | S001 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1679 | 27 | S064 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1679 | 19 | S064 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1680 | 8 | S062 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1683 | 1 | S100 | aggregate | PASS (recomputed) |
| S:1683 | 200 | S100 | aggregate | PASS (recomputed) |
| S:1683 | 150 | S100 | aggregate | PASS (recomputed) |
| S:1683 | 50 | S100 | aggregate | PASS (recomputed) |
| S:1683 | 67 | S100 | aggregate | PASS (recomputed) |
| S:1684 | 201 | S100 | aggregate | PASS (recomputed) |
| S:1684 | 300 | S100 | aggregate | PASS (recomputed) |
| S:1684 | 200 | S100 | aggregate | PASS (recomputed) |
| S:1688 | 200 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1690 | 500 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1691 | 2 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1693 | 0.014 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1693 | 197 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1693 | 200 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1693 | 1 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1695 | 0 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1695 | 256 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1695 | 8192 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1699 | 50 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1699 | 51 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1699 | 23.3 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1699 | 8.9 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1700 | 1 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1700 | 2 | - | - | CANNOT CHECK: source overwritten, withdrawn or log only |
| S:1701 | 4 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1702 | 1 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1706 | 4.286 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1708 | 300 | S072 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1708 | 1,607 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1709 | 1,534.5 | S100 | aggregate | PASS (recomputed) |
| S:1709 | 4.617 | S072 | median, row models.gemini-3.5-flash-lite.answer_seconds | PASS (row) |
| S:1709 | 3.793 | S072 | iqr[0], row models.gemini-3.5-flash-lite.answer_seconds | PASS (row) |
| S:1709 | 6.455 | S072 | iqr[1], row models.gemini-3.5-flash-lite.answer_seconds | PASS (row) |
| S:1711 | 27.952 | S072 | median, row models.qwen2.5:3b.answer_seconds | PASS (value only) |
| S:1712 | 1 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1742 | 13 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1742 | 2 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1780 | 699 | S076 | chunk_size, row 998 pdfplumber/CUAD/llm_regex_run2_noprefix | PASS (row) |
| S:1780 | 2,000 | S076 | budget, row 998 pdfplumber/CUAD/llm_regex_run2_noprefix | PASS (row) |
| S:1781 | 1106 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1781 | 1 | S076 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1781 | 699 | S076 | chunk_size, row 606 pdfplumber/CUAD/llm_regex_run2_noprefix | PASS (row) |
| S:1781 | 750 | S076 | budget, row 603 pdfplumber/CUAD/langchain_recursive_size768_ | PASS (row) |
| S:1781 | 543 | S076 | chunk_size, row 603 pdfplumber/CUAD/langchain_recursive_size768_ | PASS (row) |
| S:1781 | 1,250 | S076 | budget, row 799 pdfplumber/CUAD/langchain_recursive_size768_ | PASS (row) |
| S:1781 | 685 | S076 | chunk_size, row 620 pdfplumber/CUAD/method1_tree_T896_noprefix | PASS (row) |
| S:1781 | 2,000 | S076 | budget, row 995 pdfplumber/CUAD/langchain_recursive_size768_ | PASS (row) |
| S:1805 | -1 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1806 | -1 | S037 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1867 | 1,250 | S044 | budgets[0], row stack | PASS (row) |
| S:1867 | 750 | S044 | budgets[1], row stack | PASS (row) |
| S:1867 | 2,000 | S044 | budgets[2], row stack | PASS (row) |
| S:1868 | 1250 | S044 | budgets[0], row stack | PASS (row) |
| S:1868 | 750 | S044 | budgets[1], row stack | PASS (row) |
| S:1869 | 1,250 | S044 | budgets[0], row stack | PASS (value only) |
| S:1870 | 750 | S044 | budgets[1], row stack | PASS (row) |
| S:1870 | 2,000 | S044 | budgets[2], row stack | PASS (row) |
| S:1875 | 1 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1875 | 2 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1877 | 2 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1880 | 1207 | S023 | tokens_read, row 169 | PASS (value only) |
| S:1880 | 3 | S023 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1885 | 1 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1885 | 2 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1886 | 20 | S044 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1888 | 0 | S044 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1894 | 23,950 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1897 | 512 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1897 | 1024 | S023 | size, row 68 | PASS (value only) |
| S:1897 | 1 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1903 | 5,786 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1911 | 4 | S044 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1911 | 4 | S044 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1911 | 4 | S044 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1912 | 2 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1912 | 2 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1912 | 2 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1913 | 4 | S044 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1913 | 4 | S044 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1913 | 4 | S044 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1915 | 14 | S045 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1916 | 1208 | S053 | characters, row 1092 | PASS (value only) |
| S:1917 | 1208 | S053 | characters, row 1092 | PASS (value only) |
| S:1946 | -12 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1946 | 08 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1953 | 1209 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1956 | -24 | S102 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1956 | -25 | S103 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1956 | -26 | S102 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1959 | -6 | S104 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1959 | -10 | S104 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1960 | -11 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1960 | -14 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1960 | -12 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1960 | -13 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1961 | -15 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1961 | -16 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1961 | -17 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1962 | -18 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1962 | -19 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1962 | -20 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1963 | -12 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1963 | -19 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1963 | -21 | S103 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1963 | -13 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1963 | -22 | S103 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1963 | -23 | S103 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1964 | 107 | S105 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1964 | -24 | S102 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1964 | -25 | S103 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1964 | -26 | S102 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1965 | -4 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1965 | -5 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1966 | -6 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1966 | -7 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1966 | -9 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1966 | -4 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1966 | -9 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1967 | -24 | S102 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1967 | -26 | S102 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1967 | 65 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1971 | 1 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1971 | 3 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1971 | 1 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1971 | 256 | S106 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1971 | 4 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1971 | 2 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1972 | 2 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1972 | 1 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1972 | 2 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1972 | 4 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1973 | 3 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1973 | 35 | S107 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1973 | 150 | S108 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1973 | 22 | S103 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1973 | 34 | S109 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1973 | 1 | S108 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1973 | 70 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1973 | 45 | S110 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1973 | 35 | S107 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1974 | 4 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1974 | 92 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1974 | 27 | S104 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1977 | 0 | S111 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1977 | 65 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1977 | 92 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1978 | 1 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1985 | 2 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1988 | 3 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1988 | 5 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1995 | 2 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1996 | 1 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1996 | 3,340 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1996 | 3,340 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:1996 | -4 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1996 | -6 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1997 | 2 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1997 | 1 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1997 | 1 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:1998 | 3 | S101 | seeds[2], row stack | PASS (row) |
| S:1998 | 962,568 | S112 | aggregate | PASS (recomputed) |
| S:1998 | 514,206 | S112 | aggregate | PASS (recomputed) |
| S:1998 | 56,745 | S112 | aggregate | PASS (recomputed) |
| S:1998 | 58,968 | S112 | aggregate | PASS (recomputed) |
| S:1998 | 34,515 | S112 | aggregate | PASS (recomputed) |
| S:1998 | 4 | S101 | seeds[3], row stack | PASS (row) |
| S:1998 | 31,824 | S112 | aggregate | PASS (recomputed) |
| S:1998 | 4 | S101 | seeds[3], row stack | PASS (row) |
| S:1998 | -1 | S101 | seeds[0], row stack | PASS (row) |
| S:1998 | -2 | S101 | seeds[1], row stack | PASS (row) |
| S:1998 | -3 | S101 | seeds[2], row stack | PASS (row) |
| S:1998 | 2 | S101 | seeds[1], row stack | PASS (row) |
| S:1998 | 2 | S101 | seeds[1], row stack | PASS (row) |
| S:1998 | 1209 | S112 | aggregate | PASS (recomputed) |
| S:1998 | 1209 | S112 | aggregate | PASS (recomputed) |
| S:1999 | 4 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2000 | 5 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2000 | 14 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2003 | 1 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2003 | 20 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2003 | 1 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2003 | 2 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2003 | 42 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2003 | 9 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2004 | 2 | S061 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2004 | 0.02 | S113 | gains[0], row stack | PASS (row) |
| S:2004 | 0.03 | S113 | gains[1], row stack | PASS (row) |
| S:2004 | 0.05 | S113 | gains[2], row stack | PASS (row) |
| S:2004 | 2.80 | S113 | mde_factor, row stack | PASS (row) |
| S:2004 | 5% | S113 | gains[2], row stack | PASS (row) |
| S:2004 | 80% | S064 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2004 | 2,000 | S061 | budget, row 25 P3-H2-20261124-1/pdfplumber/pharmaceuticals | PASS (row) |
| S:2005 | 3 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2005 | 750 | S071 | budgets[0], row stack | PASS (row) |
| S:2005 | 2,000 | S071 | budgets[2], row stack | PASS (row) |
| S:2005 | 750 | S071 | budgets[0], row stack | PASS (row) |
| S:2005 | 1,250 | S071 | budgets[1], row stack | PASS (row) |
| S:2005 | 2,000 | S071 | budgets[2], row stack | PASS (row) |
| S:2005 | 1,250 | S071 | budgets[1], row stack | PASS (row) |
| S:2005 | 750 | S071 | budgets[0], row stack | PASS (row) |
| S:2005 | 2,000 | S071 | budgets[2], row stack | PASS (row) |
| S:2005 | 750 | S071 | budgets[0], row stack | PASS (row) |
| S:2005 | 1,250 | S071 | budgets[1], row stack | PASS (row) |
| S:2005 | 1,250 | S071 | budgets[1], row stack | PASS (row) |
| S:2006 | 4 | S103 | tied_min, row 18 tuning, without Indian / original/P4-NOINDIA | PASS (row) |
| S:2006 | 4 | S103 | tied_min, row 18 tuning, without Indian / original/P4-NOINDIA | PASS (row) |
| S:2006 | 0 | S114 | seeds_gain_detected, row 3 evidence_page_hit/oracle_minus_best_single/t | PASS (row) |
| S:2006 | 64 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:2006 | 0 | S114 | seeds_gain_detected, row 3 evidence_page_hit/oracle_minus_best_single/t | PASS (row) |
| S:2006 | 94 | S114 | documents, row 3 evidence_page_hit/oracle_minus_best_single/t | PASS (row) |
| S:2006 | 282 | S114 | questions, row 3 evidence_page_hit/oracle_minus_best_single/t | PASS (row) |
| S:2006 | 29 | S114 | one_question_documents, row 3 evidence_page_hit/oracle_minus_best_single/t | PASS (row) |
| S:2006 | 50 | S114 | documents, row 4 gold_contained/oracle_minus_tool/tool | PASS (row) |
| S:2006 | 150 | S108 | questions, row 42 pdfplumber/gemini-3.5-flash-lite/mmlb/unansw | PASS (row) |
| S:2006 | 200 | S101 | splits, row stack | PASS (row) |
| S:2006 | 0 | S114 | seeds_gain_detected, row 3 evidence_page_hit/oracle_minus_best_single/t | PASS (row) |
| S:2006 | 1 | S108 | p, row 42 pdfplumber/gemini-3.5-flash-lite/mmlb/unansw | PASS (row) |
| S:2006 | 0 | S114 | seeds_gain_detected, row 3 evidence_page_hit/oracle_minus_best_single/t | PASS (row) |
| S:2006 | 2,000 | S061 | budget, row 25 P3-H2-20261124-1/pdfplumber/pharmaceuticals | PASS (row) |
| S:2006 | 0 | S114 | seeds_gain_detected, row 3 evidence_page_hit/oracle_minus_best_single/t | PASS (row) |
| S:2006 | 20 | S114 | seeds, row 3 evidence_page_hit/oracle_minus_best_single/t | PASS (row) |
| S:2006 | 1 | S108 | p, row 42 pdfplumber/gemini-3.5-flash-lite/mmlb/unansw | PASS (row) |
| S:2007 | 5 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2007 | 10 | S061 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2007 | 7 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2007 | 5 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2007 | 26 | S066 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2007 | 3 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2007 | 13 | S061 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2007 | 47 | S108 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2007 | 87 | S115 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2007 | 0 | S061 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2007 | 2,000 | S061 | budget, row 72 | PASS (value only) |
| S:2008 | 6 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2008 | 3 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2008 | 1 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2009 | 7 | S066 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2009 | 70 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:2009 | 45 | S110 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2009 | 35 | S107 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2010 | 8 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2010 | 100 | S116 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2010 | 561 | S117 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2010 | 46 | S117 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2010 | 29 | S117 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2010 | 25 | S117 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2010 | 107 | S105 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2010 | 101 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:2010 | 6 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2010 | 0 | S105 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2011 | 1 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2011 | 3 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2011 | 7 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2013 | 750 | S071 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2014 | 1 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2014 | 750 | S071 | budgets[0], row stack | PASS (row) |
| S:2014 | 750 | S071 | budgets[0], row stack | PASS (row) |
| S:2014 | 750 | S071 | budgets[0], row stack | PASS (row) |
| S:2014 | 2 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2014 | -1 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2014 | -2 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2014 | -3 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2014 | 943 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:2014 | 750 | S071 | budgets[0], row stack | PASS (row) |
| S:2015 | 2 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2015 | 100 | S116 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2015 | 1,024 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:2015 | 11 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2015 | 16% | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2015 | 256 | S106 | max_output_tokens, row stack.llm | PASS (row) |
| S:2015 | 518 | S118 | max token_count | FAIL: 602 found |
| S:2015 | 943 | S118 | max token_count | PASS (recomputed) |
| S:2015 | 256 | S106 | max_output_tokens, row stack.llm | PASS (row) |
| S:2015 | 465 | S118 | max token_count | CANNOT CHECK: 458 found (478 with prefix) |
| S:2016 | 3 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2016 | -1 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2016 | -1 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2017 | 4 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2017 | 3 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2017 | 750 | S071 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2019 | 100 | S116 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2019 | 401 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:2019 | 107 | S105 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2019 | 401 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:2019 | 403 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:2021 | 3 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2021 | 32 | S103 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2022 | 1 | S101 | seeds[0], row stack | PASS (row) |
| S:2022 | -1 | S101 | seeds[0], row stack | PASS (row) |
| S:2022 | -2 | S101 | seeds[1], row stack | PASS (row) |
| S:2022 | -3 | S101 | seeds[2], row stack | PASS (row) |
| S:2022 | 1,250 | S064 | budget, row stack | PASS (row) |
| S:2022 | 1 | S101 | seeds[0], row stack | PASS (row) |
| S:2022 | 42 | S064 | seed, row stack | PASS (row) |
| S:2022 | 27 | S119 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2022 | 27 | S119 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2022 | 1 | S101 | seeds[0], row stack | PASS (row) |
| S:2022 | 1,250 | S064 | budget, row stack | PASS (row) |
| S:2023 | 2 | S101 | seeds[1], row stack | PASS (row) |
| S:2023 | 750 | S071 | budgets[0], row stack | PASS (row) |
| S:2023 | -4 | S101 | seeds[3], row stack | PASS (row) |
| S:2023 | -9 | S101 | seeds[8], row stack | PASS (row) |
| S:2023 | 2,000 | S071 | budgets[2], row stack | PASS (row) |
| S:2023 | -10 | S101 | seeds[9], row stack | PASS (row) |
| S:2023 | -15 | S101 | seeds[14], row stack | PASS (row) |
| S:2023 | 2 | S101 | seeds[1], row stack | PASS (row) |
| S:2023 | 3 | S101 | seeds[2], row stack | PASS (row) |
| S:2023 | 4 | S101 | seeds[3], row stack | PASS (row) |
| S:2023 | 1 | S101 | seeds[0], row stack | PASS (row) |
| S:2023 | 5 | S101 | seeds[4], row stack | PASS (row) |
| S:2023 | 100 | S116 | failures, row stack | PASS (row) |
| S:2023 | 100 | S116 | failures, row stack | PASS (row) |
| S:2023 | 6 | S101 | seeds[5], row stack | PASS (row) |
| S:2024 | 3 | S101 | seeds[2], row stack | PASS (row) |
| S:2024 | -1 | S101 | seeds[0], row stack | PASS (row) |
| S:2024 | 6 | S101 | seeds[5], row stack | PASS (row) |
| S:2024 | 7 | S101 | seeds[6], row stack | PASS (row) |
| S:2024 | 100 | S116 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2024 | 8 | S101 | seeds[7], row stack | PASS (row) |
| S:2024 | 7 | S101 | seeds[6], row stack | PASS (row) |
| S:2024 | 8 | S101 | seeds[7], row stack | PASS (row) |
| S:2025 | 4 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2025 | 116 | - | - | CANNOT CHECK: not bound (constant, design value, identifier or count in prose) |
| S:2025 | 32 | S103 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2028 | 1 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2028 | 3 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2028 | 1,250 | S064 | budget, row stack | PASS (value only) |
| S:2028 | -2 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2028 | -3 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2029 | 2 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2029 | 7 | S101 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
| S:2029 | 35 | S107 | - | CANNOT CHECK: small whole number, value occurs in source but may be chance |
