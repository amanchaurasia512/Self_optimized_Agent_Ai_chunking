# Final audit S2: code, statistics and independent recomputation

Auditor: Claude Code (Opus 5.5), independent; report only. HEAD = 2d3805b. Date: 2026-12-17.
Scratch work: /tmp/s2_audit (worktree, clone, recomputation script; the script is reproduced in Appendix A
because /tmp does not survive a reboot; attempts 1 and 2 of this audit were lost to power outages).
Status: COMPLETE. Scratch clone ~/s2_audit_clone deleted after use; worktree /tmp/s2_audit/worktree removed.

## 1. Code review

Skill: project-code-review, at HEAD 2d3805b. Files read in full: src/eval/score.py, src/eval/stats.py,
scripts/p4_analyse.py, scripts/h2_analyse.py, scripts/rq1_mc_sensitivity.py, scripts/rq1_gain_bounds.py,
scripts/rq5_chunker_compare.py, src/agent/rq6_posthoc.py (oracle, doc-types). Read in part: scripts/rq5_parser_compare.py
(compare, holm), scripts/aq_run.py (analyse_answers), scripts/p3_budget_sweep.py (compare), scripts/rob_analyse.py
(main, tested), src/agent/rq6.py (measures, answer_rows, paired_bootstrap, bootstrap_p, holm_adjust, analyse),
paper_ieee/scripts/make_artifacts.py (formatting, rq1, rq1_held_out_2). Not reviewed: chunkers, extraction, embedding,
agent CLI/app code (outside "analysis and RQ6").

Checked and correct (PASS): Holm step-down (rq5_parser_compare.py:36-42: adjusted p(i) = max over j<=i of
(m-j+1)p(j), capped at 1); bootstrap p = min(1, 2*min(P(d<=0), P(d>=0))) in every place it is computed
(rq5_parser_compare.py:30, rq5_chunker_compare.py:62, aq_run.py:268, p3_budget_sweep.py compare, rq6.py:1008-1011);
GO = lower 95% bound > 0 everywhere (h2_analyse.py:112,131,185; rq1_mc_sensitivity.py:223; make_artifacts.py:548,556,579,
590; rq6_posthoc.py gain_detected); bootstrap unit = document everywhere (RQ6: pdf file, as disclosed in note (cc) 1);
budgeted reading (score.py:90-113): prefix counted per chunk read, text already read skipped, last part cut at the
budget with the exact tokenizer offsets.

### Could change a number
None found that changes a reported number. (Every candidate below was checked against the data in section 3.)

### Should fix
- S-1 scripts/h2_analyse.py:101,104 — the side table's `*_rank` uses `rank(ascending=False)` (default "average") and
  then `int()`, which truncates a tied rank (e.g. 3.5 -> 3). make_artifacts.py:536,577 uses `method="min"`, so the paper
  is not affected; only the `tuning_winner_rank` / `held_out_1_best_rank` columns of the P4-H2 side CSVs can be off by
  one where recalls tie. Fix: `rank(ascending=False, method="min")`. (Section 3 checks whether any tie occurs.)
- S-2 scripts/p4_analyse.py:187 — `pivot_table` averages duplicate (parser, setting, doc, question) rows silently
  (default aggfunc mean). A duplicated score row would be hidden rather than refused. Section 3 checks that the locked
  score files have no duplicates; fix: `pivot(...)` (raises on duplicates) or an explicit duplicate check.
- S-3 src/agent/rq6.py:957-975 — `answer_rows` reads every line (`read_lines`), not the lines in force
  (`current_lines`, used for contexts at :821). A re-answered question would give two rows; today `pivot` in
  paired_bootstrap (:997) would then raise, so it fails loudly rather than miscounting. Fine for the locked run; fragile.
- S-4 src/eval/score.py:106-108 — the whole-chunk branch uses the stored `chunk["tokens"]` while the cut re-encodes
  `text[start:end]`; if the two counts ever differ the offset index can fall out of range (IndexError). Fails loudly;
  no silent effect.
- S-5 Two resampling schemes coexist: stats.bootstrap_interval (integers, used only by p3_sanity.py:41) and
  p4_analyse.resampled_means (multinomial weights, used by every reported analysis). Equivalent in distribution, but a
  re-implementation must copy the multinomial draw to match seed 42 exactly (it does in section 3).
- S-6 Bare `pytest` from the repo root collects 18 stray test files under data/external, data/kaggle_download and
  Self_optimized_paper_draft and stops with collection errors. Add `[tool.pytest.ini_options] testpaths = ["tests"]` to
  pyproject.toml.

### Fine (noted, no action)
- Oracle ties go to the first setup in column (alphabetical) order (p4_analyse.py:233), as the 8 Dec MC note states;
  the random-tie sensitivity is in rq1_mc_sensitivity.py:74-82.
- One-question documents give gap 0 (p4_analyse.py:252-253; h2_analyse.py:155; rq1_mc_sensitivity.py:91;
  rq6_posthoc.py oracle_result), consistently.
- Different analyses consume one generator in a fixed order (p4_analyse.py:287, aq_run.py:240, rq5_chunker_compare.py:50),
  so a result depends on its position in the run. Deterministic and reproduced; a re-implementation must keep the order.
- rq5_chunker_compare.py:55: when the tuned setting equals the default, the difference is 0 and p = 1 (correct).
- make_artifacts.holm_text / rq6.p_text show p = 0 as "< 2/2000 x comparisons", rounded up: conservative.

## 2. Tests and mutation check

Full suite (study env): `.venv/bin/python -m pytest tests -q -p no:cacheprovider` -> **199 passed, 2 skipped** in
178 s (PASS). The 2 skips are tests/agent/test_app.py (streamlit is not in .venv); in the Docling env
`.venv-docling/bin/python -m pytest tests/agent/test_app.py` -> **3 passed** (PASS). Bare `pytest` from the repo root
stops with 18 collection errors from stray copies (see S-6).

Mutation check: scratch worktree /tmp/s2_audit/worktree at 2d3805b; git-ignored data reached through symlinks
data -> repo data, pdfs -> repo pdfs (tests write only to pytest tmp folders; checked afterwards, see below). Baseline
in the worktree: 198 passed, 1 failed (tests/agent/test_haiku.py::test_frozen_hashes_cover_every_frozen_input, an
artifact of the symlink: it compares relative paths and the link resolves to the repo's absolute path). A mutation is
caught if it adds a failure. Harness: /tmp/s2_audit/mutate.py (exact text replacement that must match once, full
suite, `git checkout -- src scripts paper_ieee`).

| Mutation (file) | Result | New failures |
|---|---|---|
| M1 budget cut removed, last part read whole (score.py:107-109) | CAUGHT (PASS) | test_scorer_rq1: reading_stops_at_the_budget, partly_read_last_chunk; test_rq6: read_spans_carry_pages_and_a_partly_read_last_chunk |
| M2 prefix tokens not counted (score.py:102) | CAUGHT (PASS) | test_scorer_rq1::test_prefix_tokens_count_against_the_budget |
| M3 overlap counted twice, `parts = [(start, end)]` instead of unread() (score.py:98) | **NOT CAUGHT (FAIL)** | none |
| M4 no partial credit for the last chunk (cut replaced by stop) (score.py:107-109) | CAUGHT (PASS) | same 3 as M1 |

Why M3 survives: tests/test_scorer_rq1.py:66-71 (chunks [0,6) and [4,10), all 10 characters gold, budget 10). With
overlap counted twice the second chunk is cut to [4,8) at the budget, and gold.inside counts [0,6) + [4,8) = 6 + 4 =
10 characters (the overlap [4,6) twice), so recall is again 1.0, full, 10 tokens: the test cannot tell the two rules
apart. Its docstring ("Counted twice, it would need 12") describes the token cost, which the assertions do not test.
Fix (test only, scorer unchanged): same chunks and budget, gold only on [6,10): correct reading gives recall 1.0
(4 of 4); overlap counted twice reads [4,8) of the second chunk and gives 0.5.

| Mutation (file) | Result | New failures |
|---|---|---|
| M5a S10 tie boundary `lower <= 0` -> `< 0` (p4_analyse.py:222) | CAUGHT (PASS) | 6, e.g. test_scorer_rq1::test_tie_rule_drops_clearly_worse_setups_and_keeps_the_rest |
| M5b S10 tie interval at 90% instead of 95% (p4_analyse.py:221) | **NOT CAUGHT (FAIL)** | none |
| M5c oracle ties to the last setup instead of the first (p4_analyse.py:233) | CAUGHT (PASS) | test_rq1_mc_sensitivity::test_oracle_ties_are_broken_at_random_not_by_name |
| M6a GO uses the upper bound, all 3 sites (h2_analyse.py:112,131,185) | **NOT CAUGHT (FAIL)** | none |
| M6b GO boundary `low > 0` -> `low >= 0` (h2_analyse.py, 3 sites) | CAUGHT (PASS) | test_rq1_end_to_end::test_h2_exclusion_go_on_all_and_no_go_at_a_zero_lower_bound |
| M6c GO uses the upper bound (rq1_mc_sensitivity.py:223) | CAUGHT (PASS) | test_scorer_rq1::test_go_only_when_the_lower_bound_is_above_zero, test_rq1_mc_sensitivity::test_summary_spread_and_reproduction_flag |
| M6d GO uses the upper bound (make_artifacts.py:546,578,585) | **NOT CAUGHT (FAIL)** | none |
| M6e gain_detected uses the upper bound (rq6_posthoc.py oracle_result) | **NOT CAUGHT (FAIL)** | none |

Why M5b and M6a/d/e survive: every test case of the tie rule has differences far from the boundary, so 90% and 95%
intervals give the same tie set; every GO test of h2_analyse, make_artifacts and rq6_posthoc has either both bounds
above 0 (GO) or both at 0 (NO-GO), never an interval that straddles 0, the one case where lower and upper bound
disagree. Only rq1_mc_sensitivity.verdict is tested with a straddling interval.

Writes to the repo during the mutation runs: `find data pdfs runs -newer /tmp/s2_audit/stamp_before_mutation -type f`
-> 0 files; `git status --short` -> only the two untracked audit reports (PASS).

## 3. Independent recomputation

Script: /tmp/s2_audit/recompute.py (copy in Appendix A). Imports numpy, pandas, scipy only; no project module.
Reads the locked raw files (P3 score files, data/results/p3/budget_sweep_tuning.csv, data/results/aq/answers_f1.csv,
data/rq6 questions / analysis rows / Gemini answers / scan checks, data/haiku/rq6 answers, chunk token counts) and
compares with the locked outputs. Tolerance: 1e-9 for unrounded outputs; half a unit of the last stored place for
outputs stored rounded (AQ and RQ6 files: 4 places, 5e-5; size summaries: 2 places). Command:
`.venv/bin/python -I /tmp/s2_audit/recompute.py <section>`; every comparison is one line in
/tmp/s2_audit/recompute_results.jsonl.

| Area | What | Checks | Result |
|---|---|---|---|
| RQ3 | 160 rows of budget_sweep_tuning_tests.csv (size 256 - 1,024 per parser, family, measure, cut, value): difference, interval, documents; p and Holm p for the 24 tested | 690 | PASS, 0 differences |
| RQ5(b) | 8 rows of P5-LOCAL-20261110-2_chunker.csv: tuned setting, difference, interval, p, Holm p, documents | 56 | PASS, 0 differences |
| RQ4 | F1 best-minus-each for tuning, held-out, scanned (analysis_*_vs_best.csv; shared generator in set order) | 150 | PASS, 0 differences |
| RQ6 | the 10 Holm comparisons of A-LOCAL-20261209-5 (documents, questions, difference, interval, p, Holm p) | 70 | PASS, 0 differences |
| RQ6 | answer measures (F1, contained, not found, unanswerable not found) re-derived from the raw Gemini answer files with an own F1, compared row by row with the analysis rows | 4 (+2 duplicate checks) | PASS, 0 rows differ, no duplicate lines |
| RQ6 | document-type split (note (ff) 5): types re-derived from the scan checks; group sizes; 10 Gemini + 7 Haiku comparisons per group | 228 | PASS, 0 differences |
| RQ6 | Haiku tool minus baseline (outside Holm), A-LOCAL-20261209-6 | 21 | PASS, 0 differences |

RQ6 values recomputed (tool minus baseline, 95% interval, raw p, Holm p over 10):
mmlb evidence_page_hit +0.2373 [0.1554, 0.3330] p 0 / 0; mmlb word_for_word -0.0006 [-0.0839, 0.0732] 0.991 / 1;
mixed gold_contained +0.3200 [0.2400, 0.4067] 0 / 0; mmlb f1 +0.0636 [0.0217, 0.1109] 0 / 0; mmlb answer_contained
+0.0651 [0.0029, 0.1310] 0.036 / 0.108; mmlb not_found -0.0955 [-0.1748, -0.0189] 0.015 / 0.060; mmlb
unanswerable_not_found -0.0031 [-0.0359, 0.0312] 0.925 / 1; mixed f1 +0.1481 [0.1077, 0.1895] 0 / 0; mixed
answer_contained +0.1200 [0.0667, 0.1733] 0 / 0; mixed not_found -0.3333 [-0.4067, -0.2600] 0 / 0.

**RQ1 and benchmark rows (seed 42): PASS, 0 differences in 669 RQ1 checks and 308 benchmark checks.** Re-implemented:
common question set, document means, best single (top mean, first in name order), S10 tie count (paired multinomial
bootstrap, 2.5% quantile of best - setup <= 0), split-half oracle (200 splits, alphabetical ties), gap, 95% interval,
raw gap, GO/NO-GO; generator use in the locked order. Scopes (all match to 1e-9):
- p4_analyse runs (full, original, primary): P4-LOCAL-20261105-1 (tuning), P4-FINAL-20261106-1, P4-H2-20261124-1/-2/-3
  (budget 1,250); P4-LOCAL-20261213-1/-3, P4-FINAL-20261213-1/-2, P4-H2-20261213-4/-5/-6 (750) and -10/-11/-12 (2,000).
  Per scope: setups, documents, questions, best single and its recall, tied count, oracle, gap, low, high, raw gap,
  decision, and every setup's recall (benchmark: max |difference| 0, top-3 and weakest-3 setups identical).
- Without Indian: P4-NOINDIAN-20261114-1 and P4-FINAL-NOINDIAN-20261114-1, both variants, three scopes.
- HR-shape exclusion: P4-H2-20261124-5, P4-H2-20261213-8 (750), -14 (2,000), gate P4-H2-20261216-2.
- Pooled secondary: P4-H2-20261124-6, P4-H2-20261213-9 (750: "not computable", reproduced), -15 (2,000), gate
  P4-H2-20261216-3; tuning winner re-derived at each budget.
Headline (held-out 1, primary, 1,250): gap -0.0069 [-0.0452, 0.0232], NO-GO. Benchmark: tuning top
docling/langchain_recursive_size256 0.802, weakest pdfplumber/fixed_token_size1024 0.577; held-out 1 full top
pdfplumber/method1_tree_T256_prefix 0.773, weakest docling/fixed_token_size768 0.556.
Side finding S-1 checked: no locked side table has a tied rank at a reported setup, so S-1 changes no number. S-2
checked: no duplicate score rows in any analysed run (the script asserts this).

**RQ2: PASS, 0 differences in 372 checks.** Sizes re-derived from the chunk files (mean over documents of index tokens
per chunk; token counts only read). (a) held-out 2 table P4-H2-20261124-7_rq2.csv, all 72 rows (3 gold variants x 2
parsers x 3 budgets x all/per corpus): Spearman, interval (2,000 document resamples, seed 42, undefined resamples
dropped), documents. (b) size-by-source summaries of P3-LOCAL-20261105-4 (tuning) and P3-FINAL-20261106-1 (held-out 1):
Spearman (stored to 2 places) and best setting per parser, budget and source.

**Monte Carlo agreement: PASS (with one note).** My own oracle (random tie-break, own seed 20261217, own generator per
scope) against the 20-seed spread in data/results/rq1_mc/P4-MC-20261213-1_summary.csv, 27 scopes x (gap, low, high)
plus verdict: 106 of 107 inside the seed range. The exception: pooled secondary gap -0.0130 vs seed range
[-0.0121, -0.0071] (seed mean -0.0095, SD 0.0018; mine is 1.93 SD below the mean, which a 21st draw does about 1 time
in 20); its interval and NO-GO verdict are inside the range. Not a logic difference.
Observation for disclosure: the locked (alphabetical-tie) gap lies outside the random-tie seed range in 23 of 27
scopes; locked minus random-tie median ranges from -0.026 to +0.021. No verdict changes (0 GO among all seeds and
scopes; summary column verdict_differs_from_locked = 0 everywhere). In tuning / primary the sign flips (locked
-0.0011; random ties +0.0027 to +0.0109), still NO-GO.

Total (deduplicated by area, item, field): 2,677 comparisons, 2,676 equal within tolerance, 1 MC note above.

## 4. Statistics vs spec

| Rule (spec) | Code | Status |
|---|---|---|
| Bootstrap unit = document | p4_analyse.py:209-213, 299 (rows of document values); h2_analyse.py:127,165,220; rq5_chunker_compare.py:57; rq5_parser_compare.py:28; aq_run.py:265; p3_budget_sweep.py compare; rq6.py:1000 (grouped by PDF file; note (cc) 1); rq6_posthoc.py oracle_result | PASS |
| 2,000 resamples | src/eval/stats.py:5 `RESAMPLES = 2000`, imported everywhere; `grep -rnE 'RESAMPLES *='` finds no other value | PASS |
| Seed 42 | stats.py:5 `SEED = 42`; rq6.py:41 takes SEED from src/agent/unseen_scanned.py:22 (also 42; a second definition, same value); seeds 1-20 only in the post hoc MC/oracle spreads | PASS |
| 95% percentile interval | `np.quantile(..., [0.025, 0.975])` in every analysis (LEVEL = 0.95) | PASS |
| p = min(1, 2*min(P(d<=0), P(d>=0))) | rq5_parser_compare.py:30, rq5_chunker_compare.py:62, aq_run.py:268, p3_budget_sweep.py compare, rq6.py:1008-1011; recomputed identically (section 3) | PASS |
| Holm, RQ5(a): variants of each parser and sample (spec :229) | rq5_parser_compare.py:60, grouped by default parser, per run | PASS |
| Holm, RQ5(b): all 8 (spec :259); beats default iff low > 0 and Holm p < 0.05 | rq5_chunker_compare.py:64-65 | PASS (recomputed) |
| Holm, AQ/RQ4: per set (spec :315) | aq_run.py:270 | PASS (recomputed) |
| Holm, RQ3: the 24 tested comparisons (amendment, spec :789-791) | p3_budget_sweep.py compare, TESTED; locked file: 24 tested, largest Holm p 0.036 | PASS (recomputed) |
| Holm, extension: the 6 new setups at 1,250 per variant (spec :1035) | ext_analyse.py:73 | PASS (code read; not recomputed) |
| Holm, RQ6: exactly the 10 comparisons of (h), on unrounded p (spec :1836, :1842, :1860) | rq6.py:90-94, 1020-1026, 1116-1120 (refuses otherwise) | PASS (recomputed) |
| Outside Holm: Haiku, page types, all (ff) analyses | haiku.py:453-466; rq6.py:1070-1082; rq6_posthoc.py | PASS |
| GO only if the lower 95% bound > 0 (spec :155-183) | h2_analyse.py:112,131,185; rq1_mc_sensitivity.py:223; make_artifacts.py:548,556,579,590; rq6_posthoc.py gain_detected | PASS |
| Tie (S10, amended :138-153): setup tied with the best iff the paired interval of (best - setup) reaches 0 | p4_analyse.py:216-222 | PASS (recomputed, tied counts match) |
| Oracle: split-half cross-fitting, 200 splits; one-question documents gap 0 | p4_analyse.py:225-236, 252-253 | PASS (recomputed) |
| p = 0 display: below 2/B x comparisons (spec :1842; errata :427-432) | make_artifacts.py:365-369; rq6.py:1014-1017 | PASS |

## 5. Fresh clone

Deviation, approved by Aman during the audit: the pinned study env (torch 2.15.0 and about 20 NVIDIA CUDA wheels) does
not fit in /tmp (tmpfs, 7.5 GB; pip stopped with "[Errno 122] Disk quota exceeded" at 2.7 GB), so the clone and its env
were built in ~/s2_audit_clone (outside the repo) and deleted afterwards.

Commands: `git clone <repo> ~/s2_audit_clone` (HEAD 2d3805b, tags paper-v1.3.2, paper-v1.4, scorer_v1 present);
`/usr/bin/python3.14 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/pip install -e . --no-deps
&& .venv/bin/pip install pytest==9.1.1 jsonschema==4.26.0` (the test extra pins of pyproject.toml).

| Check | Output | Status |
|---|---|---|
| Study env from requirements.txt only | Python 3.14.4; `pip check` -> "No broken requirements found." | PASS |
| Docling env (.venv-docling) from pin files | no pin file exists; docs/environment.md:97-131 describes it in prose (constraints file not committed) | CANNOT CHECK |
| Tests, clone as checked out | 170 passed, 2 skipped, 14 failed, 15 errors; all 29 are tests/agent tests needing git-ignored data, e.g. `FileNotFoundError: .../data/raw/cuad/cuad_cooltechnologies_...pdf` | CANNOT CHECK (data not in git, by design) |
| Tests, fresh env + git-ignored data linked in | 198 passed, 2 skipped, 1 failed (the known symlink artifact, section 2) | PASS |
| make_artifacts in the clone (tracked files only) | `.venv/bin/python -m paper_ieee.scripts.make_artifacts` -> "24 files written", exit 0 | PASS |
| numbers.tex byte-identical to the committed one | `cmp` equal; sha256 682275aff8ad944441dd6ba1a01b1498bcab4ae7406e3c5423e7b8aef7982e77 for both; `git status` clean, so all 24 generated files are identical | PASS |

## Must-fix list
Test gaps only; no reported number is wrong (section 3). Each fix is a new test, no code change:
1. tests/test_scorer_rq1.py:66-71: the overlap test cannot fail when overlap is counted twice (M3). Replace the gold
   (0,10) by (6,10): expected recall 1.0 (counted once) vs 0.5 (counted twice).
2. GO rule, interval straddling 0, for h2_analyse side/exclusion/pooled (M6a), make_artifacts rq1/rq1_held_out_2
   (M6d) and rq6_posthoc oracle_result gain_detected (M6e): add a case with low < 0 < high that must give NO-GO /
   gain_detected False.
3. S10 tie level (M5b): add a case whose (best - setup) has its 2.5% quantile <= 0 but its 5% quantile > 0; it must be
   tied.
Should fix (section 1): S-1 rank method="min" in h2_analyse side (no locked value affected); S-2 refuse duplicate score
rows in question_matrix (none exist); S-3 answer_rows on current_lines; S-4 token-count mismatch guard; S-6 pytest
testpaths. S-5 is a note.

## Disclose list
Exact wording proposed for the paper or RESULTS.md:
1. Oracle ties: "The split-half oracle breaks ties on the choosing half by setup name. With ties broken at random
   (20 seeds per scope, post hoc), the RQ1 gaps move by -0.026 to +0.021 Recall@1,250 across the 27 reported scopes,
   and the reported gap lies outside the 20-seed range in 23 of them; no GO/NO-GO decision changes (no seed gives GO in
   any scope). On the tuning documents with the primary choice set the sign of the gap changes (reported -0.001; with
   random ties +0.003 to +0.011), still NO-GO."
2. Fresh clone: "29 of the 201 tests (the agent's chunk, ask, chat and CLI tests) need git-ignored data (PDFs,
   extractions, chunks, embeddings) and fail on a fresh clone without it; with the data present all pass."
3. Docling environment: "The agent's Docling environment has no machine-readable pin file; its package versions are
   listed in docs/environment.md."
4. Only if the must-fix tests are not added before submission: "The unit tests do not detect counting overlapping text
   twice in the scorer, nor a GO rule based on the upper instead of the lower interval bound in three of the four
   places it is applied; all reported numbers were re-computed independently (audit S2) and are unaffected."

## Counts
- Section 1 (code review, rules checked): PASS 5 (Holm, p formula, GO rule, document unit, budgeted reading), no
  finding that changes a number; 6 should-fix notes.
- Section 2: PASS 9 (suite in study env, app tests in Docling env, M1, M2, M4, M5a, M5c, M6b, M6c) + no-write check
  PASS 1; FAIL 5 (M3, M5b, M6a, M6d, M6e).
- Section 3: PASS 11 (benchmark, RQ1, Monte Carlo, RQ2, RQ3, RQ5(b), RQ4, RQ6 comparisons, RQ6 answer measures,
  RQ6 document types, RQ6 Haiku).
- Section 4: PASS 16.
- Section 5: PASS 4, CANNOT CHECK 2.

**Totals: PASS 46 · FAIL 5 · CANNOT CHECK 2.** All 5 FAILs are missing tests; none changes a reported number.

## Must-fix list
_pending_

## Disclose list
_pending_

## Counts
_pending_

## Appendix A. Audit scripts (copied from /tmp/s2_audit, which does not survive a reboot)

### A.1 recompute.py

```python
"""Audit S2, independent recomputation. Reads only locked raw files (P3 score files, sweep rows, AQ answer scores,
RQ6 analysis rows / answer files / questions / scan checks, chunk token counts) and the locked outputs to compare with.
Imports no project code. Prints counts and numbers only, never document or gold text.
Run: /path/.venv/bin/python -I /tmp/s2_audit/recompute.py [section ...]"""
import json, re, string, sys, hashlib
from collections import Counter
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import rankdata

ROOT = Path("/home/chaurasia008/Project_files/Self_optimized_Agent_Ai_chunking")
RES, RUNS = ROOT / "data" / "results", ROOT / "runs"
B, SPLITS, SEED, Q = 2000, 200, 42, [0.025, 0.975]
OUT = Path("/tmp/s2_audit/recompute_results.jsonl")
SANITY = ("sanity_random_cut", "sanity_table_split")
PRIMARY = sorted([f"{f}_size{s}_overlap0_noprefix" for f in ("recursive", "langchain_recursive", "fixed_token") for s in (256, 384, 512)]
                 + [f"method1_tree_T{s}_noprefix" for s in (256, 384, 512)] + ["sentence_sentences5_noprefix"])


def log(area, item, field, locked, mine, tol=1e-9):
    """One comparison: status MATCH if |locked - mine| <= tol (numbers) or equal (other values)."""
    if isinstance(locked, (int, float, np.floating, np.integer)) and not isinstance(locked, bool) and mine is not None \
            and not (isinstance(locked, float) and np.isnan(locked)):
        diff = abs(float(locked) - float(mine))
        ok = diff <= tol
    else:
        diff, ok = None, (str(locked) == str(mine)) or (pd.isna(locked) and (mine is None or pd.isna(mine)))
    row = {"area": area, "item": item, "field": field, "locked": None if locked is None else (locked if isinstance(locked, str) else float(locked) if not isinstance(locked, bool) else locked),
           "mine": None if mine is None else (mine if isinstance(mine, (str, bool)) else float(mine)), "diff": diff, "ok": bool(ok)}
    with OUT.open("a") as handle:
        handle.write(json.dumps(row, default=str) + "\n")
    if not ok:
        print("DIFF", area, item, field, locked, mine, diff, flush=True)
    return ok


# ---------- shared: score files, matrices, the bootstrap ----------
_cache = {}
def score_file(run):
    if run not in _cache:
        _cache[run] = pd.read_csv(RES / "p3" / f"{run}.csv.gz")
    return _cache[run]


def rows(run, budget, fits=True, retriever="hybrid"):
    frame = score_file(run)
    frame = frame[(frame["retriever"] == retriever) & (frame["budget"] == budget) & (frame["source"].str.lower() != "qasper")]
    return frame[frame["fits_750"].astype(bool)] if (budget == 750 and fits) else frame


def benchmark(settings):
    return sorted(s for s in settings if not s.startswith(SANITY) and not re.search(r"_v\d+$", s))


def matrix(frame, settings):
    frame = frame[frame["setting"].isin(settings)]
    keys = ["parser", "setting", "doc_id", "question_id"]
    dup = int(frame.duplicated(keys).sum())
    assert dup == 0, f"{dup} duplicate score rows"
    wide = frame.assign(setup=frame["parser"] + "/" + frame["setting"]).set_index(["doc_id", "question_id", "setup"])["recall"].unstack("setup")
    return wide.dropna().sort_index()


def boot(values, rng):
    """Means of B document resamples (multinomial counts, the same draw scheme as the locked runs)."""
    values = np.asarray(values, dtype=float)
    n = len(values)
    return rng.multinomial(n, np.full(n, 1 / n), size=B) @ values / n


def pval(means):
    return min(1.0, 2 * min((means <= 0).mean(), (means >= 0).mean()))


def holm(p):
    p = np.asarray(p, dtype=float); m = len(p); out = np.empty(m); run = 0.0
    for rank, i in enumerate(np.argsort(p, kind="stable")):
        run = max(run, (m - rank) * p[i]); out[i] = min(1.0, run)
    return out


def split_half(values, rng, random_ties=False):
    n = len(values); scores = []
    for order in rng.permuted(np.tile(np.arange(n), (SPLITS, 1)), axis=1):
        m = values[order[:n // 2]].mean(axis=0)
        pick = rng.choice(np.flatnonzero(m >= m.max() - 1e-9)) if random_ties else int(np.argmax(m))
        scores.append(values[order[n // 2:], pick].mean())
    return float(np.mean(scores))


def rq1_scope(wide, rng, random_ties=False):
    """Best single, tied count (paired bootstrap of best - setup reaching 0), split-half oracle, gap and interval."""
    docs = wide.groupby(level=0).mean()
    means = docs.mean().to_numpy(); best_i = int(np.argmax(means)); best = docs.columns[best_i]
    resampled = boot(docs.to_numpy(), rng)
    tied = int((np.quantile(resampled[:, [best_i]] - resampled, 0.025, axis=0) <= 0).sum())
    per = []
    for doc, part in wide.groupby(level=0):
        oracle = split_half(part.to_numpy(), rng, random_ties) if len(part) > 1 else docs.loc[doc, best]
        per.append((oracle, docs.loc[doc, best], docs.loc[doc].max()))
    per = np.array(per); gaps = per[:, 0] - per[:, 1]
    low, high = np.quantile(boot(gaps[:, None], rng)[:, 0], Q)
    return {"setups": wide.shape[1], "documents": len(docs), "questions": len(wide), "best_single": best,
            "best_single_recall": means[best_i], "tied_with_best": tied, "oracle": per[:, 0].mean(), "gap": gaps.mean(),
            "low": low, "high": high, "raw_gap": (per[:, 2] - per[:, 1]).mean(), "recall": docs.mean()}


def record(run):
    return json.loads((RUNS / f"{run}.json").read_text())


ORIGINAL = None
def original_settings():
    global ORIGINAL
    if ORIGINAL is None:
        ORIGINAL = set(benchmark(score_file("P3-LOCAL-20261105-2")["setting"].unique()))
    return ORIGINAL


# ---------- benchmark rows and RQ1 (p4 runs) ----------
P4_RUNS = ["P4-LOCAL-20261105-1", "P4-FINAL-20261106-1", "P4-H2-20261124-1", "P4-H2-20261124-2", "P4-H2-20261124-3",
           "P4-LOCAL-20261213-1", "P4-LOCAL-20261213-3", "P4-FINAL-20261213-1", "P4-FINAL-20261213-2",
           *[f"P4-H2-20261213-{n}" for n in (4, 5, 6, 10, 11, 12)]]


def p4_run(run):
    stack = record(run)["stack"]
    frame = rows(stack["scores_run"], stack["budget"])
    full = benchmark(frame["setting"].unique())
    scopes = {"full": full, "original": [s for s in full if s in original_settings()], "primary": [s for s in full if s in PRIMARY]}
    rng = np.random.default_rng(SEED)
    for scope, summary in stack["summary"].items():
        mine = rq1_scope(matrix(frame, scopes[scope]), rng)
        item = f"{run} {scope}"
        for field in ("setups", "documents", "questions", "best_single", "tied_with_best"):
            log("RQ1", item, field, summary[field], mine[field])
        for field in ("best_single_recall", "oracle", "gap", "raw_gap"):
            log("RQ1", item, field, summary[field], mine[field])
        log("RQ1", item, "low", summary["gap_interval"][0], mine["low"]); log("RQ1", item, "high", summary["gap_interval"][1], mine["high"])
        log("RQ1", item, "decision", "GO" if summary["gap_interval"][0] > 0 else "NO-GO", "GO" if mine["low"] > 0 else "NO-GO")
        locked = pd.read_csv(RES / "p4" / f"{run}_{scope}_setups.csv", index_col=0)["recall"]
        diff = (locked - mine["recall"].reindex(locked.index)).abs().max()
        log("BENCH", item, "max |recall diff| over all setups", 0.0, diff)
        order_l, order_m = locked.sort_values(ascending=False), mine["recall"].sort_values(ascending=False)
        for k in range(3):
            log("BENCH", item, f"top{k+1}", order_l.index[k], order_m.index[k])
            log("BENCH", item, f"weakest{k+1}", order_l.index[-1 - k], order_m.index[-1 - k])
        print(f"{item}: gap {mine['gap']:.4f} [{mine['low']:.4f}, {mine['high']:.4f}] top {order_m.index[0]} {order_m.iloc[0]:.3f} "
              f"weakest {order_m.index[-1]} {order_m.iloc[-1]:.3f}", flush=True)


def tuning_winner(budget):
    frame = rows("P3-LOCAL-20261105-4", budget)
    wide = matrix(frame, benchmark(frame["setting"].unique()))
    return wide.groupby(level=0).mean().mean().idxmax()


def noindian(run):
    stack = record(run)["stack"]; table = pd.read_csv(RES / "p4" / f"{run}_p4.csv")
    scores = rows(stack["scores_run"], 1250)
    everything = table["variant"].iloc[0]
    for variant, frame in ((everything, scores), ("without Indian", scores[scores["source"] != "Indian"])):
        rng, full = np.random.default_rng(SEED), benchmark(frame["setting"].unique())
        for scope, settings in (("full", full), ("original", [s for s in full if s in original_settings()]), ("primary", [s for s in full if s in PRIMARY])):
            mine = rq1_scope(matrix(frame, settings), rng)
            row = table[(table["variant"] == variant) & (table["scope"] == scope)].iloc[0]
            for field, key in (("gap", "gap"), ("gap_low", "low"), ("gap_high", "high"), ("tied", "tied_with_best")):
                log("RQ1", f"{run} {variant} {scope}", field, row[field], mine[key])


def shape_excluded():
    pages = pd.read_csv(ROOT / "data" / "heldout2" / "page_sizes.csv")
    diff = ((pages["image_width"] / pages["image_height"]) / (pages["pdf_width"] / pages["pdf_height"]) - 1).abs()
    return set(pages.loc[diff > 0.05, "question_id"])


def exclusion(run):
    stack = record(run)["stack"]; table = pd.read_csv(RES / "h2" / f"{run}_exclusion.csv")
    budget = stack.get("budget", 1250); winner = tuning_winner(budget)
    wide = matrix(rows(stack["scores_run"], budget), PRIMARY)
    kept = wide[~wide.index.get_level_values(1).isin(shape_excluded())]
    for (label, part), row in zip((("all", wide), ("without shape", kept)), table.itertuples(index=False)):
        mine = rq1_scope(part, np.random.default_rng(SEED))
        for field, key in (("gap", "gap"), ("gap_low", "low"), ("gap_high", "high"), ("tied_with_best", "tied_with_best"),
                           ("oracle", "oracle"), ("best_single", "best_single"), ("questions", "questions")):
            log("RQ1", f"{run} exclusion {label}", field, getattr(row, field), mine[key])
        log("RQ1", f"{run} exclusion {label}", "tuning_winner_recall", getattr(row, "tuning_winner_recall"),
            mine["recall"].get(winner, np.nan))


def winner_gaps(wide, winner, rng, random_ties=False):
    gaps = []
    for doc, part in wide.groupby(level=0):
        base = part[winner].mean() if winner in part else np.nan
        oracle = split_half(part.to_numpy(), rng, random_ties) if len(part) > 1 else base
        gaps.append((base, oracle, oracle - base, len(part)))
    return np.array(gaps)


def pooled(run):
    stack = record(run)["stack"]; row = pd.read_csv(RES / "h2" / f"{run}_pooled.csv").iloc[0]
    budget = stack.get("budget", 1250); winner = tuning_winner(budget)
    log("RQ1", run, "tuning_winner", stack["tuning_winner"], winner)
    sets = [winner_gaps(matrix(rows(r, budget), PRIMARY), winner, np.random.default_rng(SEED))
            for r in (stack["held_out_1_scores"], stack["held_out_2_scores"])]
    allgaps = np.concatenate(sets)
    if np.isnan(allgaps[:, 0]).any():
        log("RQ1", f"{run} pooled", "decision_secondary", row["decision_secondary"], "not computable"); return
    rng, total = np.random.default_rng(SEED), sum(len(s) for s in sets)
    means = sum(boot(s[:, 2:3], rng)[:, 0] * len(s) / total for s in sets)
    low, high = np.quantile(means, Q)
    for field, value in (("tuning_winner", allgaps[:, 0].mean()), ("oracle", allgaps[:, 1].mean()),
                         ("gap_oracle_minus_tuning_winner", allgaps[:, 2].mean()), ("gap_low", low), ("gap_high", high),
                         ("documents", total), ("questions", allgaps[:, 3].sum())):
        log("RQ1", f"{run} pooled", field, row[field], value)
    log("RQ1", f"{run} pooled", "decision_secondary", row["decision_secondary"], "GO" if low > 0 else "NO-GO")


def section_rq1():
    for run in P4_RUNS:
        p4_run(run)
    section_rq1x()


def section_rq1x():
    for run in ("P4-NOINDIAN-20261114-1", "P4-FINAL-NOINDIAN-20261114-1"):
        noindian(run)
    for run in ("P4-H2-20261124-5", "P4-H2-20261213-8", "P4-H2-20261213-14", "P4-H2-20261216-2"):
        exclusion(run)
    for run in ("P4-H2-20261124-6", "P4-H2-20261213-9", "P4-H2-20261213-15", "P4-H2-20261216-3"):
        pooled(run)


# ---------- own oracle (random ties, own seed) against the MC spread ----------
def section_mc(seed=20261217):
    summary = pd.read_csv(RES / "rq1_mc" / "P4-MC-20261213-1_summary.csv").set_index("analysis")
    names = {"P4-FINAL-20261106-1": "held-out 1", "P4-H2-20261124-1": "held-out 2, drop rule",
             "P4-H2-20261124-2": "held-out 2, sensitivity", "P4-H2-20261124-3": "held-out 2, certain-only"}
    scopes = {}
    for run, name in names.items():
        stack = record(run)["stack"]; frame = rows(stack["scores_run"], 1250); full = benchmark(frame["setting"].unique())
        for scope, settings in (("full", full), ("original", [s for s in full if s in original_settings()]), ("primary", [s for s in full if s in PRIMARY])):
            scopes[f"{name} / {scope}"] = matrix(frame, settings)
    for run, name in (("P4-NOINDIAN-20261114-1", "tuning"), ("P4-FINAL-NOINDIAN-20261114-1", "held-out 1")):
        scores = rows(record(run)["stack"]["scores_run"], 1250)
        everything = "all tuning" if name == "tuning" else "all held-out"
        for variant, frame in ((everything, scores), ("without Indian", scores[scores["source"] != "Indian"])):
            full = benchmark(frame["setting"].unique())
            for scope, settings in (("full", full), ("original", [s for s in full if s in original_settings()]), ("primary", [s for s in full if s in PRIMARY])):
                scopes[f"{name}, {variant} / {scope}"] = matrix(frame, settings)
    wide = matrix(rows("P3-H2-20261124-1", 1250), PRIMARY)
    scopes["held-out 2 exclusion / all questions"] = wide
    scopes["held-out 2 exclusion / without the HR-shape questions"] = wide[~wide.index.get_level_values(1).isin(shape_excluded())]
    for label, part in scopes.items():
        mine = rq1_scope(part, np.random.default_rng(seed), random_ties=True)
        ref = summary.loc[label]
        for key in ("gap", "low", "high"):
            lo, hi = ref[f"{key}_min"], ref[f"{key}_max"]
            log("MC", label, f"{key} in seed range [{lo:.4f}, {hi:.4f}]", "in range", "in range" if lo - 1e-12 <= mine[key] <= hi + 1e-12 else f"{mine[key]:.4f}")
        log("MC", label, "verdict agrees with locked", ref["locked_verdict"], "GO" if mine["low"] > 0 else "NO-GO")
    winner = tuning_winner(1250)
    sets = [winner_gaps(matrix(rows(r, 1250), PRIMARY), winner, np.random.default_rng(seed), True) for r in ("P3-FINAL-20261106-1", "P3-H2-20261124-1")]
    rng, total = np.random.default_rng(seed), sum(len(s) for s in sets)
    means = sum(boot(s[:, 2:3], rng)[:, 0] * len(s) / total for s in sets)
    mine = {"gap": np.concatenate(sets)[:, 2].mean(), "low": np.quantile(means, Q)[0], "high": np.quantile(means, Q)[1]}
    ref = summary.loc["pooled held-out 1 + 2 (secondary)"]
    for key in ("gap", "low", "high"):
        lo, hi = ref[f"{key}_min"], ref[f"{key}_max"]
        log("MC", "pooled", f"{key} in seed range [{lo:.4f}, {hi:.4f}]", "in range", "in range" if lo - 1e-12 <= mine[key] <= hi + 1e-12 else f"{mine[key]:.4f}")
    # seed-42 rows of the seeds file are not written (seeds 1-20); check the summary's locked values equal the locked P4 records
    for label in summary.index:
        print(f"MC {label}: locked gap {summary.loc[label, 'locked_gap']}, seeds gap [{summary.loc[label, 'gap_min']:.4f}, {summary.loc[label, 'gap_max']:.4f}] go_seeds {summary.loc[label, 'go_seeds']}")


# ---------- RQ2: size vs recall Spearman ----------
def spearman(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if np.all(x == x[0]) or np.all(y == y[0]):
        return np.nan
    return float(np.corrcoef(rankdata(x), rankdata(y))[0, 1])


_sizes = {}
def chunk_size(parser, setting, doc):
    key = (parser, setting, doc)
    if key not in _sizes:
        chunks = json.loads((ROOT / "data" / "chunks" / parser / setting / f"{doc}.json").read_text())["chunks"]
        _sizes[key] = sum(c["token_count"] + c["prefix_token_count"] for c in chunks) / len(chunks)
    return _sizes[key]


def sizes_for(wide):
    docs = sorted(wide.index.get_level_values(0).unique())
    return pd.Series({setup: np.mean([chunk_size(*setup.split("/"), doc) for doc in docs]) for setup in wide.columns})


def section_rq2():
    # held-out 2 table (P4-H2-20261124-7)
    locked = pd.read_csv(RES / "h2" / "P4-H2-20261124-7_rq2.csv")
    corpora = {}
    for line in (ROOT / "data" / "heldout2" / "queries.jsonl").read_text().splitlines():
        q = json.loads(line); corpora[q["doc_id"]] = q["corpus"]
    for run in locked["scores_run"].unique():
        for parser in ("docling", "pdfplumber"):
            mats = {b: matrix(rows(run, b, fits=False).query("parser == @parser"), PRIMARY) for b in (750, 1250, 2000)}
            sizes = sizes_for(mats[1250])
            for budget, wide in mats.items():
                docs = wide.groupby(level=0).mean()
                src = score_file(run).drop_duplicates("doc_id").set_index("doc_id")["source"]
                groups = pd.Series({d: corpora.get(d, src[d]) for d in docs.index})
                for corpus, part in [("all", docs), *docs.groupby(groups)]:
                    rho = spearman(part.mean().to_numpy(), sizes[part.columns].to_numpy())
                    picks = np.random.default_rng(SEED).integers(0, len(part), size=(B, len(part)))
                    values = part.to_numpy(); sz = sizes[part.columns].to_numpy()
                    resampled = np.array([spearman(values[p].mean(axis=0), sz) for p in picks])
                    ok = resampled[~np.isnan(resampled)]
                    low, high = np.quantile(ok, Q) if len(ok) else (np.nan, np.nan)
                    row = locked[(locked["scores_run"] == run) & (locked["parser"] == parser) & (locked["budget"] == budget) & (locked["corpus"] == corpus)].iloc[0]
                    item = f"{run} {parser} {budget} {corpus}"
                    log("RQ2", item, "spearman", row["spearman"], rho); log("RQ2", item, "low", row["low"], low)
                    log("RQ2", item, "high", row["high"], high); log("RQ2", item, "documents", row["documents"], len(part))
    # tuning and held-out 1 size-by-source summaries (spearman rounded to 2 places, best setting)
    for run in ("P3-LOCAL-20261105-4", "P3-FINAL-20261106-1"):
        locked = pd.read_csv(RES / "p3" / f"size_by_source_summary_{run}.csv")
        frame = score_file(run); frame = frame[(frame["retriever"] == "hybrid") & (frame["source"] != "QASPER")]
        for parser in sorted(frame["parser"].unique()):
            sub = frame[frame["parser"] == parser]
            settings = benchmark(sub["setting"].unique())
            mats = {b: matrix(sub[sub["budget"] == b], settings) for b in sorted(sub["budget"].unique())}
            sizes = sizes_for(next(iter(mats.values())))
            src = sub.drop_duplicates("doc_id").set_index("doc_id")["source"]
            for budget, wide in mats.items():
                docs = wide.groupby(level=0).mean()
                for source, recalls in docs.groupby(src.reindex(docs.index)).mean().iterrows():
                    row = locked[(locked["parser"] == parser) & (locked["budget"] == budget) & (locked["source"] == source)].iloc[0]
                    item = f"{run} {parser} {budget} {source}"
                    log("RQ2", item, "spearman_size_recall (2 dp)", row["spearman_size_recall"],
                        round(spearman(recalls.to_numpy(), sizes[recalls.index].to_numpy()), 2), tol=0.005 + 1e-9)
                    log("RQ2", item, "best_setting", row["best_setting"], recalls.idxmax().split("/", 1)[1])


# ---------- RQ3: size 256 - 1,024 contrasts (budget sweep, tuning) ----------
def section_rq3():
    locked = pd.read_csv(RES / "p3" / "budget_sweep_tuning_tests.csv")
    frame = pd.read_csv(RES / "p3" / "budget_sweep_tuning.csv")
    frame = frame[frame["size"].isin([256, 1024])]
    tested = {("budget", 1250, "recall"), ("k", 5, "recall"), ("k", 5, "lift")}
    out = []
    for (parser, family, measure, cut), group in frame.groupby(["parser", "family", "measure", "cut"]):
        for value in ("recall", "lift"):
            docs = group.groupby(["doc_id", "size"])[value].mean().unstack("size").dropna().sort_index()
            d = (docs[256] - docs[1024]).to_numpy()
            means = boot(d[:, None], np.random.default_rng(SEED))[:, 0]
            low, high = np.quantile(means, Q)
            t = (measure, cut, value) in tested
            out.append({"parser": parser, "family": family, "measure": measure, "cut": cut, "value": value, "difference": d.mean(),
                        "low": low, "high": high, "documents": len(docs), "tested": t, "p": pval(means) if t else np.nan})
    mine = pd.DataFrame(out)
    mine.loc[mine["tested"], "holm_p"] = holm(mine.loc[mine["tested"], "p"].to_numpy())
    merged = locked.merge(mine, on=["parser", "family", "measure", "cut", "value"], suffixes=("_l", "_m"))
    log("RQ3", "rows", "count locked = count mine = merged", len(locked), len(merged)); log("RQ3", "rows", "mine", len(mine), len(merged))
    for row in merged.itertuples(index=False):
        item = f"{row.parser} {row.family} {row.measure} {row.cut} {row.value}"
        for f in ("difference", "low", "high", "documents"):
            log("RQ3", item, f, getattr(row, f + "_l"), getattr(row, f + "_m"))
        if row.tested_l:
            log("RQ3", item, "p", row.p_l, row.p_m); log("RQ3", item, "holm_p", row.holm_p_l, row.holm_p_m)


# ---------- RQ5(b): tuned size vs default ----------
def section_rq5():
    locked = pd.read_csv(RES / "rq5" / "P5-LOCAL-20261110-2_chunker.csv")
    families = {"langchain_recursive": (r"langchain_recursive_size(\d+)_overlap0_noprefix", "langchain_default_noprefix"),
                "recursive": (r"recursive_size(\d+)_overlap0_noprefix", "recursive_size512_overlap0_noprefix"),
                "fixed_token": (r"fixed_token_size(\d+)_overlap0_noprefix", "fixed_token_size512_overlap0_noprefix"),
                "method1_tree": (r"method1_tree_T(\d+)_noprefix", "method1_tree_T512_noprefix")}
    tuning, held = rows("P3-LOCAL-20261105-4", 1250, fits=False), rows("P3-FINAL-20261106-1", 1250, fits=False)
    def docs(frame, parser, settings):
        part = frame[(frame["parser"] == parser) & frame["setting"].isin(settings)]
        wide = part.set_index(["doc_id", "question_id", "setting"])["recall"].unstack("setting").dropna()
        return wide.groupby(level=0).mean()
    rng, out = np.random.default_rng(SEED), []
    for family, (pattern, default) in families.items():
        for parser in ("docling", "pdfplumber"):
            settings = [s for s in tuning["setting"].unique() if re.fullmatch(pattern, s)]
            tuned = docs(tuning, parser, settings).mean().idxmax()
            d = docs(held, parser, list(dict.fromkeys([default, tuned])))
            diff = d[tuned] - d[default]
            means = boot(diff.to_numpy()[:, None], rng)[:, 0]
            low, high = np.quantile(means, Q)
            out.append({"tuned": tuned, "difference": diff.mean(), "low": low, "high": high, "p": pval(means), "documents": len(d)})
    mine = pd.DataFrame(out); mine["holm_p"] = holm(mine["p"].to_numpy())
    for (index, l), m in zip(locked.iterrows(), mine.itertuples(index=False)):
        item = f"{l['family']} {l['parser']}"
        for f in ("tuned", "difference", "low", "high", "p", "holm_p", "documents"):
            log("RQ5b", item, f, l[f], getattr(m, f))


# ---------- RQ4: F1, best setup minus each other ----------
def section_rq4():
    answers = pd.read_csv(RES / "aq" / "answers_f1.csv", dtype={"question_id": str})
    rng = np.random.default_rng(SEED)
    for name in ("tuning", "held_out", "scanned"):
        part = answers[answers["set"] == name]
        docs = part.groupby(["parser", "setting", "doc_id"])["f1"].mean()
        setups = docs.groupby(["parser", "setting"]).mean()
        best = setups.idxmax(); by_doc = docs.unstack(["parser", "setting"]); out = []
        for rival in [s for s in setups.index if s != best]:
            pair = by_doc[[best, rival]].dropna(); d = pair[best] - pair[rival]
            means = boot(d.to_numpy()[:, None], rng)[:, 0]; low, high = np.quantile(means, Q)
            out.append({"parser": rival[0], "setting": rival[1], "documents": len(pair), "difference": d.mean(), "low": low, "high": high, "p": pval(means)})
        mine = pd.DataFrame(out); mine["holm_p"] = holm(mine["p"].to_numpy())
        locked = pd.read_csv(RES / "aq" / f"analysis_{name}_vs_best.csv")
        log("RQ4", name, "rows", len(locked), len(mine))
        for l, m in zip(locked.itertuples(index=False), mine.itertuples(index=False)):
            item = f"{name} {m.parser}/{m.setting}"
            log("RQ4", item, "setup", f"{l.parser}/{l.setting}", f"{m.parser}/{m.setting}")
            for f in ("documents", "difference", "low", "high", "p", "holm_p"):
                log("RQ4", item, f, getattr(l, f), getattr(m, f), tol=5e-5 + 1e-12)


# ---------- RQ6: tool minus baseline, and the document-type split ----------
COMPARISONS = [("mmlb", "evidence_page_hit"), ("mmlb", "word_for_word"), ("mixed", "gold_contained"), ("mmlb", "f1"),
               ("mmlb", "answer_contained"), ("mmlb", "not_found"), ("mmlb", "unanswerable_not_found"), ("mixed", "f1"),
               ("mixed", "answer_contained"), ("mixed", "not_found")]
ANSWER = ("f1", "answer_contained", "not_found", "unanswerable_not_found")
ARTICLES = {"a", "an", "the"}


def tokens(text):
    return [t for t in str(text).lower().translate(str.maketrans("", "", string.punctuation)).split() if t not in ARTICLES]


def f1(answer, reference):
    best = 0.0
    for alt in str(reference).split(" | "):
        p, e = tokens(answer), tokens(alt); common = sum((Counter(p) & Counter(e)).values())
        if common:
            pr, rc = common / len(p), common / len(e); best = max(best, 2 * pr * rc / (pr + rc))
    return best


def inside(answer, reference):
    p = tokens(answer)
    return any(e and any(p[i:i + len(e)] == e for i in range(len(p) - len(e) + 1)) for e in map(tokens, str(reference).split(" | ")))


def paired(frame, column):
    if column not in frame or frame[column].isna().all():
        return None
    wide = frame.dropna(subset=[column]).pivot(index=["pdf", "qid"], columns="setup", values=column)
    if not {"tool", "baseline"} <= set(wide.columns):
        return None
    wide = wide[["tool", "baseline"]].dropna()
    if wide.empty:
        return None
    d = (wide["tool"] - wide["baseline"]).groupby(level="pdf").mean()
    means = boot(d.to_numpy()[:, None], np.random.default_rng(SEED))[:, 0]; low, high = np.quantile(means, Q)
    return {"documents": len(d), "questions": len(wide), "difference": d.mean(), "low": low, "high": high, "p": pval(means)}


def answer_frame(folder, file, questions, setups=("tool", "baseline")):
    out = []
    for setup in setups:
        for line in (folder / setup / file).read_text().splitlines():
            line = json.loads(line)
            if "answer" not in line:
                continue
            q = questions[line["qid"]]; nf = float(line["answer"].strip().lower().startswith("not found"))
            row = {"qid": line["qid"], "setup": setup, "pdf": q["pdf"], "kind": q["kind"]}
            if q["kind"] == "mixed" or q["answerable"] == "True":
                row |= {"f1": f1(line["answer"], q["gold"]), "answer_contained": float(inside(line["answer"], q["gold"])), "not_found": nf}
            else:
                row["unanswerable_not_found"] = nf
            out.append(row)
    return pd.DataFrame(out, columns=["qid", "setup", "pdf", "kind", *ANSWER])


def section_rq6():
    rq6 = ROOT / "data" / "rq6"
    questions = {r["qid"]: r for r in pd.read_csv(rq6 / "questions.csv", dtype=str, keep_default_na=False).to_dict("records")}
    rows6 = pd.read_csv(rq6 / "A-LOCAL-20261209-5_analysis_rows.csv")
    # answer measures re-derived from the Gemini answer files with an own F1 / contained / not-found
    gem = answer_frame(rq6, "answers_gemini-3.5-flash-lite.jsonl", questions)
    log("RQ6", "gemini answers", "duplicate (qid, setup) lines", 0, int(gem.duplicated(["qid", "setup"]).sum()))
    check = rows6[rows6["setup"].isin(["tool", "baseline"])].merge(gem, on=["qid", "setup"], how="left", suffixes=("", "_mine"))
    for col in ANSWER:
        a, b = check[col], check[col + "_mine"]
        bad = int(((a.isna() != b.isna()) | ((a - b).abs() > 1e-9)).sum())
        log("RQ6", "answer measures re-derived from answer files", f"{col}: rows that differ", 0, bad)
    locked = pd.read_csv(rq6 / "A-LOCAL-20261209-5_analysis_comparisons.csv")
    mine = [paired(rows6[rows6["kind"] == kind], column) for kind, column in COMPARISONS]
    adjusted = holm([m["p"] for m in mine])
    for (kind, column), m, h, l in zip(COMPARISONS, mine, adjusted, locked.itertuples(index=False)):
        item = f"{kind} {column}"
        log("RQ6", item, "documents", l.documents, m["documents"]); log("RQ6", item, "questions", l.questions, m["questions"])
        for f in ("difference", "low", "high"):
            log("RQ6", item, f, getattr(l, f), m[f], tol=5e-5 + 1e-12)
        log("RQ6", item, "p", l.p, m["p"], tol=5e-5 + 1e-12); log("RQ6", item, "holm_p", l.holm_p, h, tol=1e-9)
        print(f"RQ6 {item}: {m['difference']:+.4f} [{m['low']:.4f}, {m['high']:.4f}] p {m['p']:.4f} holm {h:.4f}", flush=True)
    # document types (note (ff) 5)
    tool_parser = rows6[rows6["setup"] == "tool"].drop_duplicates("pdf").set_index("pdf")["parser"]
    types = {}
    for pdf, parser in tool_parser.items():
        scan = json.loads((rq6 / "cache" / hashlib.sha256((ROOT / pdf).read_bytes()).hexdigest() / "scan.json").read_text())
        types[pdf] = "no_text_layer" if scan["pages"] and len(scan["pages_without_text"]) == scan["pages"] else \
            ("docling_some_text" if parser == "docling" else "pdfplumber")
    groups = pd.read_csv(rq6 / "posthoc" / "A-LOCAL-20261213-3_doc_types_groups.csv")
    kinds = rows6.drop_duplicates("pdf").set_index("pdf")["kind"]
    counts = pd.Series(types).groupby([kinds.reindex(list(types)).values, list(types.values())]).size()
    for row in groups.itertuples(index=False):
        log("RQ6-types", f"{row.kind} {row.group}", "documents", row.documents, int(counts.get((row.kind, row.group), 0)))
    haiku = answer_frame(ROOT / "data" / "haiku" / "rq6", "answers_claude-haiku-5-5.jsonl", questions)
    log("RQ6", "haiku answers", "duplicate (qid, setup) lines", 0, int(haiku.duplicated(["qid", "setup"]).sum()))
    locked = pd.read_csv(rq6 / "posthoc" / "A-LOCAL-20261213-3_doc_types_comparisons.csv")
    for group in ("no_text_layer", "docling_some_text", "pdfplumber"):
        for llm, frame, measures in (("gemini-3.5-flash-lite", rows6, None), ("claude-haiku-5-5", haiku, ANSWER)):
            part = frame[frame["pdf"].map(types) == group]
            for kind, column in COMPARISONS:
                if measures is not None and column not in measures:
                    continue
                m = paired(part[part["kind"] == kind], column)
                l = locked[(locked["group"] == group) & (locked["llm"] == llm) & (locked["kind"] == kind) & (locked["measure"] == column)].iloc[0]
                item = f"{group} {llm} {kind} {column}"
                if m is None:
                    log("RQ6-types", item, "empty", "empty" if pd.isna(l["difference"]) else l["difference"], "empty"); continue
                log("RQ6-types", item, "documents", l["documents"], m["documents"])
                for f in ("difference", "low", "high", "p"):
                    log("RQ6-types", item, f, l[f], m[f], tol=5e-5 + 1e-12)
    # Haiku tool - baseline (outside Holm) from the locked summary
    summary = json.loads((ROOT / "data" / "haiku" / "A-LOCAL-20261209-6_haiku_summary.json").read_text())
    def find(node):
        if isinstance(node, dict):
            if "tool_minus_baseline_outside_holm" in node and isinstance(node["tool_minus_baseline_outside_holm"], (list, dict)):
                return node["tool_minus_baseline_outside_holm"]
            for v in node.values():
                hit = find(v)
                if hit is not None:
                    return hit
        return None
    comps = find(summary)
    comps = comps if isinstance(comps, list) else list(comps.values())
    for c in comps:
        if not isinstance(c, dict) or "measure" not in c:
            continue
        m = paired(haiku[haiku["kind"] == c["kind"]], c["measure"])
        for f in ("difference", "low", "high"):
            if f in c and m is not None:
                log("RQ6-haiku", f"{c['kind']} {c['measure']}", f, c[f], m[f], tol=5e-5 + 1e-12)


SECTIONS = {"rq1": section_rq1, "rq1x": section_rq1x, "mc": section_mc, "rq2": section_rq2, "rq3": section_rq3, "rq5": section_rq5,
            "rq4": section_rq4, "rq6": section_rq6}
if __name__ == "__main__":
    for name in sys.argv[1:] or SECTIONS:
        print(f"===== {name}", flush=True)
        SECTIONS[name]()
```

### A.2 mutate.py

```python
"""Mutation check for audit S2: apply one mutation at a time in the scratch worktree, run the full test suite,
restore with git checkout. Writes /tmp/s2_audit/mutation_results.json incrementally."""
import json, re, subprocess, sys, pathlib

WT = pathlib.Path("/tmp/s2_audit/worktree")
PY = "/home/chaurasia008/Project_files/Self_optimized_Agent_Ai_chunking/.venv/bin/python"
OUT = pathlib.Path("/tmp/s2_audit/mutation_results.json")
BASELINE_FAIL = {"tests/agent/test_haiku.py::test_frozen_hashes_cover_every_frozen_input"}

CUT_OLD = ('            if used + tokens > budget:\n'
           '                end = start + tokenizer().encode(text[start:end], add_special_tokens=False).offsets[budget - used - 1][1]\n'
           '                tokens = budget - used\n')
M = {
 "M1 budget cut removed (last part read whole)": [("src/eval/score.py", CUT_OLD, '            if False:\n                pass\n')],
 "M2 prefix tokens not counted": [("src/eval/score.py", '        used += chunk["prefix_tokens"]\n', '        pass\n')],
 "M3 overlap counted twice (no unread())": [("src/eval/score.py", '        parts = unread((chunk["start"], chunk["end"]), read)\n',
                                              '        parts = [(chunk["start"], chunk["end"])]\n')],
 "M4 no partial credit for the last chunk": [("src/eval/score.py", CUT_OLD,
                                              '            if used + tokens > budget:\n                used = budget\n                break\n')],
 "M5a S10 tie boundary (<= 0 -> < 0)": [("scripts/p4_analyse.py", "    return pd.Series(lower <= 0, index=frame.columns)",
                                          "    return pd.Series(lower < 0, index=frame.columns)")],
 "M5b S10 tie at 90% (one tail 5%)": [("scripts/p4_analyse.py", "means, (1 - LEVEL) / 2, axis=0)", "means, (1 - LEVEL), axis=0)")],
 "M5c oracle tie to the last setup": [("scripts/p4_analyse.py", "        pick = int(values[choose].mean(axis=0).argmax())",
                                       "        pick = int(values.shape[1] - 1 - values[choose].mean(axis=0)[::-1].argmax())")],
 "M6a GO rule h2_analyse uses high > 0": [("scripts/h2_analyse.py", '"GO" if low > 0', '"GO" if high > 0', 3)],
 "M6b GO rule h2_analyse boundary (low >= 0)": [("scripts/h2_analyse.py", '"GO" if low > 0', '"GO" if low >= 0', 3)],
 "M6c GO rule rq1_mc_sensitivity verdict high > 0": [("scripts/rq1_mc_sensitivity.py", 'return "GO" if result["low"] > 0', 'return "GO" if result["high"] > 0')],
 "M6d GO rule make_artifacts high > 0": [("paper_ieee/scripts/make_artifacts.py", '"GO" if low > 0', '"GO" if high > 0', 3)],
 "M6e GO rule rq6_posthoc gain_detected high > 0": [("src/agent/rq6_posthoc.py", '"gain_detected": bool(low[column] > 0)', '"gain_detected": bool(high[column] > 0)')],
}

def apply(file, old, new, count=1):
    path = WT / file
    text = path.read_text()
    found = text.count(old)
    if found != count:
        raise SystemExit(f"{file}: expected {count} match(es), found {found}: {old[:60]!r}")
    path.write_text(text.replace(old, new))

results = json.loads(OUT.read_text()) if OUT.exists() else {}
only = sys.argv[1:]
for name, edits in M.items():
    if name in results or (only and not any(name.startswith(o) for o in only)):
        continue
    try:
        for edit in edits:
            apply(*edit)
        diff = subprocess.run(["git", "diff", "--stat"], cwd=WT, capture_output=True, text=True).stdout.strip()
        run = subprocess.run([PY, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider", "-rf"], cwd=WT,
                             capture_output=True, text=True, timeout=1500)
        failed = sorted({line.split(" ")[1] for line in run.stdout.splitlines() if line.startswith(("FAILED ", "ERROR "))})
        new = [test for test in failed if test not in BASELINE_FAIL]
        results[name] = {"diff": diff, "summary": run.stdout.strip().splitlines()[-1], "new_failures": new,
                         "caught": bool(new)}
    finally:
        subprocess.run(["git", "checkout", "--", "src", "scripts", "paper_ieee"], cwd=WT, check=True)
    OUT.write_text(json.dumps(results, indent=1))
    print(name, "->", "CAUGHT" if results[name]["caught"] else "NOT CAUGHT", results[name]["summary"], flush=True)
```
