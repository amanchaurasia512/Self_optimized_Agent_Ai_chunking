# Status of the paper work

Read before paper work; updated at the end of every task. Reports: docs/reports/. Rules: docs/writing_rules.md.

## Current task
None. T-19 and T-20 are finished and wait for review and commit.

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
| D-11 | 2026-12-22 | Ledger D2: the sign rule holds on held-out set 2; under the primary gold the intervals exclude zero at 750 tokens for both parsers, at 1,250 for Docling only, at 2,000 for neither. |

## Open questions
1. Method must define the minimum detectable effect that RQ1 uses: 2.8 bootstrap standard errors of the mean gap (two-sided
   5% level, 80% power), with macros. The factor is in the locked record runs/P4-BOUND-20261213-1.json (T-12, T-13).
2. Method must define when a setup fits a budget: its largest chunk in that scoring run, prefix included, has at most as many
   tokens as the budget (scripts/p3_score.py; spec note (gg) item 1). RQ1 at 750 tokens uses it (T-13).
3. Abstract and conclusion must get the D-11 wording (ledger D2) when they are rewritten; they are not edited yet (T-14).
4. Method does not describe RQ6 yet: the tool's two modes, the baseline, both question sets, the measures, the Holm family, the
   Haiku settings, and the closed-book and memory checks (T-18).
5. Limitations still has the old C6 wording ("every computable gap", "does not fit on held-out set 2") (T-13).
6. Method must say that 4 Gemini answers per setup (tool and baseline) stopped at the 256-token output cap
   (answers_stopped_at_max_tokens in data/rq6/A-LOCAL-20261209-5_analysis.json) (T-19).
7. Method must give the licence of MMLongBench-Doc: CC BY-NC 4.0, research use only, not redistributed (T-19).
8. Ledger C7 covers only the NO-GO of the four checks. The text under it also compares the extension chunkers with the best
   single setup and gives the RQ2 and RQ3 readings with nomic (T-20).

Closed on 2026-12-22:
1. Missing ledger: docs/ledger.csv exists and passes the strict check's format (T-11).
2. Length of paper_conf: D-9.
3. Rebuild from a fresh clone: works without the dataset (T-11).
4. Place of the benchmark table: D-10.
5. Compute hours (F14): locked and in the compute table, to 22 December 2026 (T-11).
6. Ledger row for the scanned answers of RQ4: F5 (T-17).
7. Place of the RQ1 robustness table: in the robustness section (T-20).

## Done tasks
| ID | What | Commit |
|---|---|---|
| T-06 | References, F23/F26 macros, F27 check, deviations table | f1e1f38 |
| T-07 | RQ1 at 750 and 2,000 tokens in Limitations | f1e1f38 |
| T-08 | 17 paper inputs published, F27 macros, answers 1-7 | d059496 |
| T-09 | Status file, rule 2.7, strict mode of check_paper | d99e904 |
| T-10 | RQ6 token and document macros, benchmark table, audit rows | d99e904 |
| T-11 | Ledger check, fresh-clone rebuild, allowed names, compute table | c5891d9, 9a54cc6 |
| T-12 | Results split into files; Benchmark and RQ1 written in strict mode | 722b648 |
| T-13 | RQ1 corrections (C4, C5, C6, C9, closing) | 1aecde5 |
| T-14 | RQ2 and RQ3 written in strict mode; D-11 | 1aecde5 |
| T-15 | Ledger row D4; erratum count as a macro | e8d89d9 |
| T-16 | RQ4 and RQ5 written in strict mode | e8d89d9 |
| T-17 | Scanned paragraph of RQ4; ledger row F5 | 3f5bcb1 |
| T-18 | RQ6 written in strict mode, before robustness | 3f5bcb1 |
| T-19 | Mixed PDFs by page type: macros, RQ6 paragraph, ledger row H10 | not committed yet |
| T-20 | Robustness section in strict mode, with the RQ1 robustness table | not committed yet |
