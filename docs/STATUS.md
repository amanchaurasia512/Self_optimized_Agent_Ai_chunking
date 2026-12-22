# Status of the paper work

Read before paper work; updated at the end of every task. Reports: docs/reports/. Rules: docs/writing_rules.md.

## Current task
None. T-09 and T-10 are finished and wait for review and commit.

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

## Open questions
1. docs/ledger.csv is not in the repository. Strict check S5 fails for every results, conclusion or abstract paragraph
   until it is added (one column named id).
2. paper_conf has 7 pages since T-07; is the limit 6, and if so, what is cut?
3. Two inputs added in T-10 are not in git: data/rq6/A-LOCAL-20261209-4_measures.csv (scores, ids, file names; no text)
   and the MMLongBench parquet (question text, must stay out). Until this is settled a fresh clone cannot rebuild the
   generated files.
4. Which section uses the benchmark table?
5. F14: may the compute hours to 17 December be locked, so that the paper can state them?

## Done tasks
| ID | What | Commit |
|---|---|---|
| T-06 | References, F23/F26 macros, F27 check, deviations table | f1e1f38 |
| T-07 | RQ1 at 750 and 2,000 tokens in Limitations | f1e1f38 |
| T-08 | 17 paper inputs published, F27 macros, answers 1-7 | d059496 |
| T-09 | Status file, rule 2.7, strict mode of check_paper | not committed yet |
| T-10 | RQ6 token and document macros, benchmark table, audit rows | not committed yet |
