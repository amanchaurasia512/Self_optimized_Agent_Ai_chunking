# Status of the paper work

Read before paper work; updated at the end of every task. Reports: docs/reports/. Rules: docs/writing_rules.md.

## Current task
None. T-12 is finished and waits for review and commit.

## Decisions
| D-n | Date | Decision |
|---|---|---|
| D-1 | 2026-12-22 | docs/writing_rules.md holds the writing rules; MDE is "about 0.04 to 0.08" in text; abstract results in words only. |
| D-2 | 2026-12-22 | The oracle is called "one-direction split-half oracle", never "cross-fitted". |
| D-3 | 2026-12-22 | RQ1 at 750 and 2,000 tokens: one or two sentences in Limitations, same wording in paper_ieee and paper_conf; the numbers belong in Results later (T-07). |
| D-4 | 2026-12-22 | Reports go to docs/reports/, one per task, and are committed with their change. |
| D-5 | 2026-12-22 | Paper inputs are published file by file, and only if they hold numbers and IDs only; NOTICE.md lists them (T-08). |
| D-6 | 2026-12-22 | The tool has two modes (default: Docling for every PDF; fast: parser choice); RQ6 tested fast mode only (rule 2.7, T-09). |
| D-7 | 2026-12-22 | check_paper has a strict mode for section files that start with "% rules: strict" (T-09). |
| D-8 | 2026-12-22 | The benchmark table ranks the 26 primary setups on all three sets; it is not in a section yet (T-10). |
| D-9 | 2026-12-22 | The length of paper_conf is settled when the conference version is cut from the final full version. |
| D-10 | 2026-12-22 | The benchmark table opens Results. |

## Open questions
1. Place of the RQ1 robustness table (generated/rq1_robust.tex): it is in no section. In RQ1 it makes 18 pages and two
   overfull appendix pages (T-12).
2. Method does not define the minimum detectable effect (test level and power) that RQ1 now uses (T-12).

Closed on 2026-12-22:
1. Missing ledger: docs/ledger.csv exists and passes the strict check's format (T-11).
2. Length of paper_conf: D-9.
3. Rebuild from a fresh clone: works without the dataset (T-11).
4. Place of the benchmark table: D-10.
5. Compute hours (F14): locked and in the compute table, to 22 December 2026 (T-11).

## Done tasks
| ID | What | Commit |
|---|---|---|
| T-06 | References, F23/F26 macros, F27 check, deviations table | f1e1f38 |
| T-07 | RQ1 at 750 and 2,000 tokens in Limitations | f1e1f38 |
| T-08 | 17 paper inputs published, F27 macros, answers 1-7 | d059496 |
| T-09 | Status file, rule 2.7, strict mode of check_paper | d99e904 |
| T-10 | RQ6 token and document macros, benchmark table, audit rows | d99e904 |
| T-11 | Ledger check, fresh-clone rebuild, allowed names, compute table | c5891d9, 9a54cc6 |
| T-12 | Results split into files; Benchmark and RQ1 written in strict mode | not committed yet |
