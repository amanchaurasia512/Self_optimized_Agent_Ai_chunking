# Final re-check after the audit fixes (report only)

- Date: 2026-12-20. Checker: Claude Code, independent of the fixes. HEAD 541d6f7 (`541d6f76562f79f355420d727344c906f54c8fbb`).
- Checked against files, git and run records; no summary was taken on trust. No tracked file was changed; this file is
  the only file written in the repository. The recomputation script lives outside it: /tmp/recheck_recompute.py
  (sha256 `297ef760f829bc9b11e2f49f5a05083cc7d946940207e07937a73d5f4d2ca0f5`).
- Sealed held-out files were read for recomputation only (permitted by Aman for this check). No document, question,
  gold text or document name was printed, and no API key was read.

## 1. Fix list (docs/audit/fix_list.md, 38 rows)

Rule used: a row is FIXED when its primary fix type (fix_list.md column "proposed fix", bold) is done in a commit.
Where the row also asks for a later paper disclosure, that part is marked "paper part due" and is not yet in the paper:
paper_ieee/ was last changed in c8b00ce, before the audit (`git log -3 -- paper_ieee`).

| id | status | evidence |
|---|---|---|
| F01 | FIXED (paper part due) | 30bbeac, spec/spec_v1.2.md:2033 (note kk 1); wording equals the fix-list disclosure |
| F02 | FIXED (paper part due) | 30bbeac, spec/spec_v1.2.md:2034 (kk 2) |
| F03 | FIXED (paper part due) | 30bbeac, spec/spec_v1.2.md:2035 (kk 3, correction to X10) |
| F04 | FIXED (paper part due) | 30bbeac, spec/spec_v1.2.md:2036 (kk 4) |
| F05 | KEPT FOR PAPER | paper disclosure only; not in paper_ieee/ |
| F06 | FIXED | 541d6f7: runs/P5-LOCAL-20261220-1/-2, P3-FIXEDK/-GOLDDROP/-SIZESRC-20261220-1 (all commit 62db1d6, uncommitted_changes false); spec/spec_v1.2.md:2054 (mm 1); docs/paper_checksums_v1.8.txt:14008. Checked: all 7 `output_sha256` values in the new records equal the hashes in docs/paper_checksums.txt (7/7 MATCH) |
| F07 | KEPT FOR PAPER | paper disclosure only |
| F08 | FIXED | 541d6f7, docs/paper_checksums_v1.8.txt:4 (A1 embeddings), :36 (A2 extractions, raw, external), :6375 (A3 chunk folders; the 14 `*_prefix_v11` folders excluded there are superseded, spec:135, and already hashed in docs/paper_checksums_v1.6.txt, 352 lines), :13987 (A4 data/heldout2: 3 of its 4 files; the 4th is a log), :13991 (A5 P4-LOCAL-20261105-1 tables). `sha256sum -c` passes (section 3) |
| F09 | FIXED (paper part due) | 30bbeac, spec/spec_v1.2.md:2037 (kk 5: 518 to 602, 465 to 458/478). The paper does not quote 518 or 465 (`git grep -nE '\b(518\|465)\b' -- paper_ieee` hits only plot coordinates in generated/figures). The chunk-size values in kk 5 were not recomputed in this check |
| F10 | FIXED | 30bbeac, spec/spec_v1.2.md:2038 (kk 6) |
| F11 | FIXED | 30bbeac, spec/spec_v1.2.md:2039 (kk 7) |
| F12 | FIXED | 62db1d6 RESULTS.md:47-48 (RQ6 rows now "post hoc"; "not run yet" no longer in RESULTS.md), RESULTS.md:630 (section 14 RQ6), :670 (section 15 Phase 3); 541d6f7 spec/spec_v1.2.md:2055-2056 (mm 2, 3: RQ6 and Phase 3 result notes). The mm 3 values checked in section 6 agree with the locked files |
| F13 | FIXED | 62db1d6, RESULTS.md:308, :319-321 (ViDoRe V3, MMLongBench-Doc, RQ6 CUAD rows with "how the questions were made"), :327-329 (licence sentence corrected) |
| F14 | FIXED (paper part due) | 62db1d6, RESULTS.md:356-378 (compute from all run records to 17 Dec). Paper caption and a5_compute in paper_ieee/scripts/make_artifacts.py not changed |
| F15 | FIXED (paper part due) | 30bbeac, spec/spec_v1.2.md:2040 (kk 8) |
| F16 | FIXED (paper part due) | 30bbeac, spec/spec_v1.2.md:2041 (kk 9) |
| F17 | FIXED | 30bbeac, spec/spec_v1.2.md:2042 (kk 10). The deviations-table entry is part of F19 |
| F18 | FIXED (paper part due) | 30bbeac, spec/spec_v1.2.md:2043 (kk 11) |
| F19 | KEPT FOR PAPER | paper_ieee/generated/deviations.tex still ends at 2026-11-25 |
| F20 | FIXED | 62db1d6, NOTICE.md:17 (MMLongBench-Doc), :18 (RQ6 mixed CUAD), :29-31 (reason judge_check.csv is tracked) |
| F21 | KEPT FOR PAPER | the NOTICE line is done (62db1d6, NOTICE.md:48-49); the paper disclosure is not yet in the paper |
| F22 | KEPT FOR PAPER | paper disclosure only |
| F23 | KEPT FOR PAPER | paper disclosure only |
| F24 | FIXED | 23457e5, requirements-docling.txt:1 (pip freeze of .venv-docling, 186 pins) |
| F25 | KEPT FOR PAPER | the existing sentence at paper_ieee/sections/discussion.tex:5-7 covers the selection on the same questions; the optional bias direction is not added |
| F26 | KEPT FOR PAPER | paper disclosure only |
| F27 | KEPT FOR PAPER | paper disclosure; its precondition ("confirm the reason first") is not recorded in any tracked file yet |
| F28 | KEPT FOR PAPER | already covered: paper_ieee/generated/deviations.tex:38 (2026-11-14, "First-pass judge-check labels were overwritten …"); nothing left to do |
| F29 | FIXED | 23457e5, tests/test_scorer_rq1.py:66-72 (gold (6,10), expects recall 1.0) |
| F30 | FIXED | 23457e5, tests/test_go_rule.py:25 (h2 side), :39 (exclusion), :48 (pooled), :96 (make_artifacts rq1, held-out 1, each held-out 2 gold variant, pooled), :108 (rq6_posthoc gain_detected) |
| F31 | FIXED | 23457e5, tests/test_scorer_rq1.py:111-121 (2.5% quantile < 0 < 5% quantile, must be tied) |
| F32 | OPEN | proposed fix (method="min", tied-rank test, new script version) not done. Instead, recorded as a known limitation that is not fixed: spec/spec_v1.2.md:2045 (kk 12a), RESULTS.md:703 |
| F33 | OPEN | proposed fix (refuse duplicate rows, plus a test) not done; recorded at spec/spec_v1.2.md:2046 (kk 12b) |
| F34 | OPEN | proposed fix (current_lines, plus a test) not done; recorded at spec/spec_v1.2.md:2047 (kk 12c) |
| F35 | OPEN | proposed fix (guard, plus a test, in frozen scorer_v1, so a new scorer version) not done; recorded at spec/spec_v1.2.md:2048 (kk 12d) |
| F36 | FIXED | 23457e5, pyproject.toml:49 (`testpaths = ["tests"]`) |
| F37 | FIXED | 62db1d6, README.md:59-62 |
| F38 | FIXED | 62db1d6, NOTICE.md:49-50 (694 records, updated from 691), README.md:132 |

Counts: FIXED 24 (9 of them with a paper part still due: F01-F04, F09, F14-F16, F18), KEPT FOR PAPER 10, OPEN 4 (F32-F35).
F32-F35 are OPEN by an explicit decision recorded in note (kk) 12 ("Known code limitations, not changed … no reported
number is affected"). They become closed if Aman accepts kk 12 as their resolution.

**Result: PASS** (every row has a status and evidence; four rows OPEN by a recorded decision).

## 2. Tests

- Command: `.venv/bin/python -m pytest -q -p no:cacheprovider` (repo root, HEAD 541d6f7).
- Output: `220 passed, 2 skipped, 3 warnings in 176.86s`, exit 0. The 2 skips: `tests/agent/test_app.py:9:
  could not import 'streamlit'` (`pytest.importorskip`; streamlit is not installed in .venv). The warnings are torch CUDA
  initialisation warnings.
- `pytest --co -q` reports `220 tests collected`, which matches README.md:59.

**Result: PASS** (the 2 streamlit tests were skipped because streamlit is not installed; they were not run).

## 3. Locks

Command: for each file, `grep -vE '^\s*(#|$)' <file> | sha256sum -c --quiet`.

| file | entries | result |
|---|---|---|
| docs/paper_checksums.txt | 90 | 1 FAILED: `pdfs/split.csv` (the known failure, documented at spec/spec_v1.2.md:1814: the hash is of version 9c453c8, and 53 held-out 2 rows were appended on 20 Nov in 639eb33). Not new. |
| docs/paper_checksums_v1.3.txt | 25 | OK |
| docs/paper_checksums_v1.4.txt | 28 | OK |
| docs/paper_checksums_v1.5.txt | 92 | OK |
| docs/paper_checksums_v1.6.txt | 6,079 | OK |
| docs/paper_checksums_v1.7.txt | 148 | OK |
| docs/paper_checksums_v1.8.txt | 14,154 | OK |

**Result: PASS** (no new failure).

## 4. Spec notes (kk), (ll), (mm)

- Present: spec/spec_v1.2.md:2032 (kk, items 1-13), :2051 (ll), :2053 (mm, items 1-4).
- Every run ID cited in the three notes has a record in runs/: 40 IDs, including those written as suffixes ("-5 and -6",
  "-24 to -26", "-9 and -15", "-12", "-20"). None is missing. (The only regex miss was "LOCAL-20261105-4", a fragment of
  P3-LOCAL-20261105-4, which exists.)
- Records the notes name as clean, with their `code.uncommitted_changes`:

| note | record | commit | uncommitted_changes |
|---|---|---|---|
| ll ("re-run at the clean commit 23457e5") | A-LOCAL-20261217-3 | 23457e5 | false |
| mm 1 ("all five records give commit 62db1d6 and uncommitted_changes false") | P5-LOCAL-20261220-1, P5-LOCAL-20261220-2, P3-FIXEDK-20261220-1, P3-GOLDDROP-20261220-1, P3-SIZESRC-20261220-1 | 62db1d6 | false (all five) |
| mm 2 (reported RQ6 runs, commit eef352a) | A-LOCAL-20261209-4, -5, -6 | eef352a | false (all three) |

- Records cited with uncommitted_changes true, as the notes themselves state (not named clean): A-LOCAL-20261217-1 and -2
  (ll), the originals P5-LOCAL-20261110-1/-2, P3-FIXEDK-20261112-1, P3-GOLDDROP-20261112-1, P3-SIZESRC-20261112-1 (mm 1),
  A-LOCAL-20261208-19, -20, -24, -25, -26 (mm 2, 4). A-LOCAL-20261208-19 has status "running", as mm 4 states.
- The mm 1 claim "all 7 outputs are byte-identical" was checked separately: 7/7 hashes match (row F06).

**Result: PASS**

## 5. Git

- `git status --porcelain`: empty at the start, after the tests, and after the recomputation. No untracked files, not
  even under runs/.
- `git rev-parse HEAD` = `git rev-parse @{u}` = 541d6f7; `git ls-remote origin refs/heads/main` returns
  `541d6f76562f79f355420d727344c906f54c8fbb`. HEAD is pushed.
- This report (docs/audit/recheck.md) is now the only untracked file.

**Result: PASS**

## 6. Independent recomputation

Script: /tmp/recheck_recompute.py, run as `.venv/bin/python -I -W ignore /tmp/recheck_recompute.py` from the repo root.
It imports only numpy and pandas, with no project module. Before reading each input it checks the file's SHA-256 against
docs/paper_checksums*.txt and stops if the file is not locked. Inputs, each with its lock:
data/rq6/A-LOCAL-20261209-4_measures.csv (v1.5), data/results/p4/P4-H2-20261124-1_primary_documents.csv (v1.5),
data/results/p3/P3-FINAL-20261106-1.csv.gz (v1.2 file). For comparison only, it also reads
data/results/p4/P4-FINAL-20261213-2_primary_documents.csv (v1.7).
Methods were taken from the spec: amended RQ1 rules (:145-150), S10 tie rule (:95-97), held-out plan (:155-168), main
questions with QASPER excluded (:841), note (ff) items 2 and 4. Document bootstrap with 2,000 resamples, seed 42,
multinomial weights (the scheme of the reported analyses, audit S2 S-5).

| quantity | locked | recomputed | difference |
|---|---|---|---|
| **[1] RQ6 oracle minus tool, evidence_page_hit** (A-LOCAL-20261213-2_oracle.csv) | | | |
| documents / questions / one-question documents | 94 / 282 / 29 | 94 / 282 / 29 | none |
| tool mean | 0.826445 | 0.826445 | none |
| gap | +0.012594 | +0.012692 | +0.0001 (same to 3 d.p., 0.013) |
| 95% interval | [-0.001424, +0.027904] | [-0.001660, +0.026980] | low -0.0002, high -0.0009: **above rounding** (-0.002 vs -0.001, 0.027 vs 0.028) |
| gain detected | False | False | none |
| **[2] held-out 2, drop rule / primary** (P4-BOUND-20261213-1_gain_bounds.csv) | | | |
| gap (mean of 52 locked per-document gaps) | -0.044634 | -0.044634 | none |
| upper end of 95% interval | 0.002190 | 0.003572 | +0.0014: **above rounding** (0.002 vs 0.004) |
| lower end | -0.096138 | -0.097904 | -0.0018: **above rounding** |
| bootstrap SE (ddof 1) / MDE = 2.80 x SE | 0.024981 / 0.069946 | 0.025778 / 0.072179 | +0.0008 / +0.0022: **above rounding** (0.070 vs 0.072) |
| 0.02 / 0.03 / 0.05 above upper end | True / True / True | True / True / True | none |
| **[3] held-out 1, primary, hybrid Recall@2,000** (P4-FINAL-20261213-2) | | | |
| setups / documents / questions / left out | 26 / 17 / 530 / 98 | 26 / 17 / 530 / 98 | none |
| best single, recall | pdfplumber/method1_tree_T256_noprefix 0.867114 | same, 0.867114 (per document: max difference 0) | none |
| tied with best (including itself) | 16 | 17 | +1: **above rounding**. A borderline setup: its lower end is -0.0008. Over bootstrap seeds 1-200 the count is 15 (39 seeds), 16 (82), 17 (72), 18 (7) |
| oracle | 0.874421 | 0.874159 | -0.0003 (per document: max 0.0099) |
| gap | +0.007307 | +0.007045 | -0.0003 (same to 3 d.p., 0.007) |
| 95% interval | [-0.027505, +0.037751] | [-0.027326, +0.039371] | high +0.0016: **above rounding** (0.039 vs 0.038) |
| decision | NO-GO | NO-GO | none |

Why they differ, as tested:
- All differences come from the random-number stream, not from the data or the rules. (a) [2]: the locked low, high, SE
  and MDE all lie inside the range from bootstrap seeds 1-200 (low -0.1001 to -0.0912, high -0.0014 to +0.0057, SE
  0.0236 to 0.0259, MDE 0.066 to 0.073). The locked values reuse the interval of the original run P4-H2-20261124-1,
  which drew from that run's shared generator (scripts/rq1_gain_bounds.py:1-3, "the locked generator order"); a fresh
  seed-42 generator cannot reproduce it. (b) [3]: my bootstrap applied to the locked per-document gaps gives
  [-0.027274, +0.040592], so the interval difference is bootstrap noise. Over split seeds 1-200 the gap runs from
  +0.0022 to +0.0090, and 8.5% of seeds reach the locked +0.007307 or more. (c) [1]: over 20 seeds (splits and
  bootstrap) the gap runs from +0.0113 to +0.0159, the low end from -0.0024 to +0.0022 and the high end from +0.0254 to
  +0.0319; the locked values lie inside these ranges.
- Spec wording, a new finding not on the fix list: spec:148 calls the oracle "split-half cross-fitting", but the locked
  code (scripts/p4_analyse.py:72-84, read only, not imported, to explain the difference) uses one direction per split:
  the smaller half (`units // 2`) chooses and the larger half measures, with ties going to the first setup by column
  order. Read as both directions, my [3] gap is +0.0056, and 0 of 200 split seeds reach the locked +0.0073. Read as one
  direction, it is +0.0070, and the locked value is ordinary. The text at :148, "choose … on half …, measure it on the
  other half", fits the code. "Cross-fitting" in the paper should be worded to match: one direction, the smaller half
  chooses. No reported number or decision changes.
- With the integer-index bootstrap (np.random integers) instead of multinomial weights, [2] gives [-0.0972, +0.0006] and
  SE 0.0246. Same distribution, different stream (S2 S-5).
- "Option A" is not defined in the spec, the code or RESULTS.md. The only hit, spec/paper_build_spec.md:177, is about the
  RQ3 figure. I read it as note (ff) 4's "main gap" (oracle minus the tool's setup).

**Result: PASS.** Every count, mean, best single and decision is reproduced exactly. Interval ends, the SE/MDE and one
tie count differ above rounding, all within the Monte Carlo spread of a different random stream. Exact seed-42 values can
be reproduced only by copying each script's generator order.

## Summary

- Counts: FIXED 24 (9 with a paper part still due) / KEPT FOR PAPER 10 / OPEN 4.
- OPEN rows: F32, F33, F34, F35. Their code fixes and tests are not done; note (kk) 12 records them as known
  limitations that are not changed and affect no reported number.
- FAIL: none. The only `sha256sum -c` failure is the known pdfs/split.csv entry in docs/paper_checksums.txt
  (spec:1814).
- Notes for the paper (not failures): word the oracle as one-direction split-half to match the code; reported
  intervals can be reproduced only with each script's generator order; F27's reason still needs confirming.
- Verdict: **READY TO TAG**, provided Aman accepts note (kk) 12 as the resolution of F32-F35.
