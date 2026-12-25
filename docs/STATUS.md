# Status of the paper work

Read before paper work; updated at the end of every task. Reports: docs/reports/. Rules: docs/writing_rules.md.

## Current task
None. T-44 is finished and waits for review and commit. Next: the steps before submission (open questions 3, 4, 5 and 10).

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
| D-12 | 2026-12-22 | Counts from zero to ten are words in running text, through the \<Name>Word macros (rule 6.8, T-31). |
| D-13 | 2026-12-22 | NO-GO in the abstract: "the rule we set in advance recommends the fixed setup" (T-31). |
| D-14 | 2026-12-23 | Superseded by D-15. The paper's main message is "Under an equal token budget, choosing the parser and chunker per document did not beat one fixed small-chunk setup on two sealed held-out sets; what matters is chunk size relative to the token budget, and detecting pages without a text layer, which is where the released tool gains most." (T-36; the brief called it D-12, which was already in use.) |
| D-15 | 2026-12-23 | Supersedes D-14. The paper's main message is "Under an equal token budget, a per-document oracle did not beat one fixed small-chunk setup on two sealed held-out sets. What made a difference was chunk size at the smaller budgets, and detecting pages without a text layer, which is where the released tool's answer gains came from." (T-37a) Wording changed by D-18: "two held-out sets", and the chunk sizes are named. |
| D-16 | 2026-12-23 | The 6-page version drops the lower part of the RQ6 table (document means per setup) and shortens RQ4 and RQ5 (bold answer, key numbers, "details in the extended version"). paper_ieee keeps everything. (T-40) |
| D-17 | 2026-12-23 | The critique that the test leans toward no gain is answered in words only: the papers name the bias and say that the oracle did not beat the setup chosen on tuning data either (pooled, secondary). No new run on held-out data. (T-40) |
| D-18 | 2026-12-23 | "Sealed": held-out set 2 was sealed; held-out set 1 was not fully sealed (three earlier exposures). Both papers say "two held-out sets". (T-40) |
| D-19 | 2026-12-23 | "Pre-registered" keeps its label and is defined in Method: written down and committed to the project's git repository before scoring, no external registry. Commits: 305da55 (5 Nov) for held-out set 1; c36f7e5 and b54b92c (23 Nov) and 38bac40 (24 Nov) for held-out set 2. Limitations: the author sets git dates, so readers cannot verify them independently. (T-40) Extended in T-41: GitHub's activity log records the push of all four commits before the scoring of their set; both papers say so, and that the scoring times are our own. |
| D-20 | 2026-12-25 | Budget-matched comparison is credited to earlier work (Chen et al., HiChunk) wherever the paper defines Recall@B or advises reporting the token budget. Contribution 2 stays, because our comparison of chunk sizes and the reversal are our own results. (T-43) |

## Open questions
1. Fix list F15 says the RQ6 Gemini answers span 8-9 December 2026. The five run records place all of them on 8 December
   (17:03 to 23:37 IST). Method uses the records (T-22).
2. Ledger I1 calls the ViDoRe V3 questions "human-written or verified". RESULTS.md 8.4 says some are synthetic and people
   verified the relevant pages. The data table follows RESULTS.md (T-21).
3. Before submission: the author creates tag paper-v2.0, which the availability statement names (T-29).
4. Before submission: the Acknowledgment says the author checked every number, sentence and reference. This must be true when the
   paper is submitted (T-29; writing rules, section 8).
5. Before submission of paper_conf: the extended version and tag paper-v2.0 must be in the repository it points to (T-35).

6. LaTeX Workshop in VS Code probably rebuilds on save and can damage a build that runs at the same time; build the final PDF with it off (T-36).
9. Points 4, 6, 8 and 10 of docs/audit/report_idea.md are open; ledger C8 now lists every section that uses it (T-37a, T-40).
10. C1 findings still open: S11 (no link to the extended version in anonymous mode), N1, N2, N9 and N11 (T-38).
11. paper_conf is 6 pages in both modes, with about 4 spare reference lines on the last page of the normal mode (T-38, T-40, T-43).
12. Closed (T-41): the author checked the publisher's citation of BM25; it matches references.bib.
13. Closed (T-41): the push times of all four rule commits are in both papers (D-19).
14. Closed (T-41): both papers give the oracle's gap to the tuning winner on held-out set 1 alone.
15. Closed (T-44): the author confirmed that the idea of the shared merge/split step came from Adaptive Chunking; Method says "adapted from".

Closed on 2026-12-22:
1. Missing ledger: docs/ledger.csv exists and passes the strict check's format (T-11).
2. Length of paper_conf: D-9.
3. Rebuild from a fresh clone: works without the dataset (T-11).
4. Place of the benchmark table: D-10.
5. Compute hours (F14): locked and in the compute table, to 22 December 2026 (T-11).
6. Ledger row for the scanned answers of RQ4: F5 (T-17).
7. Place of the RQ1 robustness table: in the robustness section (T-20).
8. Method defines the minimum detectable effect (T-21, Statistics).
9. Method defines when a setup fits a budget (T-21, Terms).
10. Method describes RQ6: modes, baseline, question sets, measures, Holm family, Haiku settings, both checks (T-22).
11. Method gives the answers stopped at the 256-token cap (T-22, Answer models).
12. Method gives the licence of MMLongBench-Doc and its research-only use (T-21, data table and text).
13. Limitations has the ledger C6 wording and points to the RQ1 section (T-24).
14. The Claude Haiku answers to RQ4 and to agent test 4 are reported, in an appendix table (T-23).
15. Abstract and conclusion have the D-11 wording (T-28).
16. The Acknowledgment covers October to December 2026 (T-29).
17. Writing rule 2.13: future work goes in Discussion, never in the Conclusion (T-27).
18. Ledger rows for the text that C7, C1 and F1 did not cover: C11, C12, C13 and F7 (T-31).
19. RQ4 correlation for containment with Gemini: reported in the table (T-34, closed on 2026-12-23).
20. paper_conf is rebuilt from the full version; the old exposure sentence is gone (T-35, closed on 2026-12-23; D-9, R11).
21. Open points of L1a: A1, M1, M2, abstract length, R5, I4, I6 and American spelling in tables (L1a-2, closed on 2026-12-23).
22. Q1c and Q2b of L1b, with the corrected wording (L1c, closed on 2026-12-23).
23. paper_conf cut again: new abstract, "per-document selection", Acknowledgment (old points 7 and 8; T-38, closed on 2026-12-23).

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
| T-19 | Mixed PDFs by page type: macros, RQ6 paragraph, ledger row H10 | cddadf4 |
| T-20 | Robustness section in strict mode, with the RQ1 robustness table | cddadf4 |
| T-21 | Method, first half in strict mode: design, terms, data table, gold, setups, scoring, statistics | 165535f |
| T-22 | Method, second half in strict mode: RQ5, RQ4, answer models, tool and RQ6, compute | 165535f |
| T-23 | All Claude Haiku results: macros, RQ4 paragraph, appendix table, ledger row F6 | 1f1c1e5 |
| T-24 | Limitations in strict mode; measured time and memory per parser and chunker (table, lock v1.12) | 1f1c1e5, b7cfb18 |
| T-25 | Discussion in strict mode, with ledger comments | a452950 |
| T-26 | Introduction and Related Work in strict mode; gap table; every cited abstract checked | a452950 |
| T-27 | Discussion: C9 paragraph, wording of the control; writing rule 2.13 | 7b7f810 |
| T-28 | Abstract and Conclusion in strict mode; Index Terms | 7b7f810 |
| T-29 | Acknowledgment and availability statement | 7b7f810 |
| T-30 | Abstract (RQ1 and RQ2 wording), RQ4 in the Conclusion, NOTICE.md reason, report-name rule | 1b5d2dd |
| S3 | Independent audit of the paper text (docs/audit/report_S3.md) | b769399 |
| T-31 | Fixes from audit S3: exposures, bound, RQ4 answer, labels, ledger rows, word macros, references | 3b1fe96 |
| S3 recheck | Recheck of audit S3 (docs/audit/recheck_S3.md); R1 to R10 fixed in T-32 and T-33; R11 fixed in T-35 | 08dccb8 |
| T-32 | Upper end 0.100 (dense only, original grid) in Results and Discussion; ledger C4 | 1c1496d |
| T-33 | Recheck fixes R1 to R10: bound examples, "sealed" defined, recall in the RQ4 table, RQ2 answer, appendix layout (25 pages) | 1c1496d |
| T-34 | Gemini containment row in the RQ4 correlation table; ledger F3 | 610251a |
| T-35 | paper_conf rebuilt: 6 pages, strict mode, anonymous switch; check_paper covers both papers | f2ca749 |
| C1 | Review of paper_conf (docs/audit/report_C1.md): fixed in T-38 except S11, N1, N2, N9 and N11 | b477230 |
| T-36 | Term "per-document selection", new abstract and introduction in paper_ieee, D-14 | 22359c0 |
| L1a | Language pass, batch (a), on paper_ieee: 42 of 45 items and American spelling | 89087f2 |
| L1a-2 | Open points of L1a settled; abstract 250 words; American spelling in table text | 9b2164d |
| L1b | Language pass, batch (b), on the Results of paper_ieee: 31 of 32 items | 0938ec3 |
| L1c | Language pass, batch (c), on Discussion, Limitations, Conclusion and Acknowledgment of paper_ieee: 22 of 22 items | 7865553 |
| Idea | Reading test of the full paper (docs/audit/report_idea.md) | 665f646 |
| T-37a | Main message D-15 in the Conclusion, abstract and Introduction of paper_ieee; abstract 250 words | 880ada6 |
| T-38 | paper_conf cut again from the final paper_ieee: 6 pages in both modes; C1 findings M1, M2, S1 to S10 and six notes covered | 2dce779 |
| T-39 | Two outside reviews of paper_conf, IEEE rules and citation check (reports 20261223-1630 and 20261223-1644) | 82f1d78, 7843cad |
| T-40 | Fixes from both T-39 reviews in paper_ieee and paper_conf (D-16 to D-19), IEEE venue abbreviations | 0495c7d |
| T-41 | Push times from GitHub's activity log, tuning winner on held-out set 1 in paper_conf, no commit hashes in the anonymous build | b2fa3a9 |
| T-42 | Full-text similarity check of both papers against the cited sources (report only) | 1184d2a |
| T-43 | Fixes for the T-42 findings in both papers: credit for token budgets (D-20), 18 passages reworded from the full texts | f74665d |
| T-44 | Two wording fixes in paper_ieee: top ten chunks in Adaptive Chunking's test, origin of the merge/split step | not committed yet |
