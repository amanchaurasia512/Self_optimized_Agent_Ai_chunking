# Spec v1.2: held-out sets (amends v1.1)

Written on 2026-11-03, before any new document is opened. Everything in v1.1 stays in force.

## H1. P1 held-out (split P1-R02 and Set B)
- Unchanged; `pdfs/split.csv` stays locked.
- Deviation note: 12 of its 13 documents (all except indian_d2_ccs_conduct_rules) were viewed in the
  structure-only survey (runs/tests/test_tree_survey_v3_docling.txt, v4) while designing own method 1 (rules R17-R22).
  Only their tree structure was seen; no questions, answers or scores.
- Results on H1 are reported with this note.

## H2. Set C: unseen documents of known types (9)
- One per document type: CUAD; QASPER; OHR academic, administration, finance, law, manual; UniDoc finance, healthcare.
- Rule, per type:
  1. the same eligibility filter P1 used for that source;
  2. drop every document already in the catalog;
  3. take the largest by a length measure in the dataset metadata (CUAD: contract text length; QASPER: paper
     text length; OHR: page count; UniDoc: number of page images);
  4. a tie goes to the first in dataset order.
- No PDF is opened before it is picked.
- A document is picked at most once, by its source id across all domains (UniDoc lists some documents under more
  than one domain); if a type's largest is already taken, the next largest is picked.
- A document is picked at most once, by its source id across all domains (UniDoc lists some documents under more
  than one domain); if a type's largest is already taken, the next largest is picked.

## H3. Out-of-domain: kinds and sources never seen (9)
- UniDoc's six unused domains (commerce_manufacturing, construction, crm, education, energy, legal): one each,
  by the H2 rule (UniDoc measure).
- OHR's two unused domains (news, textbook): one each, by the H2 rule (OHR measure).
- FinanceBench (never used in this project): candidates = documents in the top 10% by number of questions;
  only the candidates are downloaded; the largest by page count, read from the PDF file only (no content viewed);
  a tie goes to the first in dataset order.
-Candidates that cannot be downloaded are skipped and listed: johnson_johnson_2022_10k and
  johnson_johnson_2023_8k_dated_2023_08_30 (host not found), pepsico_2022_10k (HTTP 403), run of 2026-11-03.

## H4. Rules for all held-out sets
- Extraction: the pinned Docling setup on GPU (as P1-KN06); gold: the P1 certain-only rules.
- Sealed until the final evaluation; every method runs on them once.
- All scripts skip held-out documents by reading `pdfs/split.csv`, never a hand-typed list.
- Set C and H3 rows are added to `pdfs/split.csv` once, as `held_out_c` and `held_out_ood`, and never redrawn.



- A document is picked at most once, by its source id across all domains (UniDoc lists some documents under more
  than one domain); if a type's largest is already taken, the next largest is picked.

## Backup dataset (not part of any held-out set)
- Patram-Bench (patrambench.github.io; CC BY-SA 4.0): Indian document images, 23 languages, VQA annotations.
  Checked 2026-11-03: paper "coming soon", HuggingFace and GitHub pages not reachable.
- Possible uses once public: an Indian-language parser test (P1 question), or an extra Indian held-out test if it
  contains multi-page documents with answers locatable in the text. Any use needs its own spec entry first.


## Own method 1: the structure-tree cutter (A1-A11), written 2026-11-04 before any method-1 result
- A1 Input: the tree (src/chunk/tree.py v4, rules R1-R22), the parser blocks, a budget T in {512, 1024}.
- A2 Output: spans of the original text, passed through the shared base (post_process, Layer 1, chunk.json, run
  record) like every baseline. No LLM; cost = index tokens (span + prefix).
- A3 A node whose subtree fits T is one piece.
- A4 A node that does not fit is opened into its own text (before its first child) and its children, in order.
- A5 Consecutive pieces under the same parent are packed in order while the total fits T. Pieces of different
  parents are never packed together; an opened (too large) child is never packed with its neighbours.
- A6 A region without children that does not fit is packed from whole parser blocks in order (as R22).
- A7 A single block larger than T: text is cut between sentences, a sentence still larger by token count (the base's
  split_long); a table is cut between rows, with its header row repeated in each piece's prefix.
- A8 Two variants: noprefix (text only, as the baselines) and prefix (text plus its path).
- A9 Prefix = labels and short titles of the ancestors; the farthest are dropped first if it exceeds 10% of T
  (a fixed design setting). Stored in the chunk prefix field; prefix tokens count in the index cost.
- A10 A tree with no usable nodes (only the root) reduces to paragraph packing (A6); no threshold decides this.
- A11 Cross-references (spec v1.1 step 6) are not in this version; they are a later, separate variant.
- Settings: method1_tree_T512_noprefix, method1_tree_T512_prefix, method1_tree_T1024_noprefix, method1_tree_T1024_prefix.
- A5b (2026-11-04, from the D4 test run, before any result) A piece under the shared minimum (100 tokens) that comes
  right before an opened child is joined to that child's first piece when the result fits T: a heading or opening line
  goes with what follows it, not with the previous chunk.
- A12 (2026-11-04, from the D4 test run, before any result) The prefix leaves out ancestors spanning more than half of
  the document text: they are shared by most chunks and do not tell chunks apart (cover titles, dates).

- S5b (2026-11-04) bge-m3 dense vectors in float32 (the rule used for the semantic baseline), normalised; texts are
  unique chunk texts (prefix + text) and certain span-level questions, keyed by SHA-256. Before the full embedding, a
  2% code check runs on the first, middle and last thirds of the texts into a separate test cache.

- A13 (2026-11-04, after the first dev scores; reason written before the change) When a parser gives no blocks
  (pdfplumber), the text's non-empty lines are the blocks (label "text"). Reason: the scorer sanity checks showed that
  method 1 never built a tree on pdfplumber (0 blocks, 0 nodes, no prefixes), so it fell back to sentence packing and
  its pdfplumber rows did not test the method at all; the change is not made because of its score. Method 1 version
  1.0 is kept and reported next to version 1.1 under the setting names method1_tree_*_v10. Parsers that give blocks
  (Docling) produce identical chunks under 1.0 and 1.1.

- S14 floor, result and amendment (2026-11-05): by the rule written before the run (non-overlapping separate 95%
  intervals) the floor test FAILED in all 6 parser x retriever cases (run P3-LOCAL-20261105-1), although random cut was
  lower by 0.14-0.17 everywhere. Reason: separate intervals over 19 documents mainly measure how much documents differ,
  not how much setups differ, and ignore that both setups are scored on the same documents. Amended rule: the paired
  per-document difference (random cut - best setting) has a 95% clustered-bootstrap interval entirely below 0. Result
  under the amended rule: PASS in all 6 cases (upper ends -0.079 to -0.111; random lower in 16-18 of 19 documents).
  Both results are reported.
- S10 amendment (2026-11-05, before any P4 result): for the same reason, ties are judged on paired differences: two
  setups tie on a set of documents when the 95% clustered-bootstrap interval of their per-document difference contains
  0 (same resamples for every setup). oracle(d) and the tie rule (a tie goes to the cheaper setup) otherwise unchanged.
- S14 damage (2026-11-05): PASS. On 112 table questions (11 Docling documents) splitting every table lowered
  Recall@1,250 by 0.08-0.10 for every retriever; other questions changed by at most 0.01.

## Research question added 2026-11-05 (scope and method decided after P3 is complete)
- RQ5. Does tuning improve retrieval: (a) tuning the parser's settings, and (b) tuning the chunker's settings,
  compared with their defaults?
  Notes for the later discussion: (b) can reuse the existing chunker variants (size, overlap, T, prefix) chosen on the
  tuning documents and tested once on the held-out documents; (a) needs new Docling extractions with other settings
  (e.g. OCR off, forced full-page OCR, table modes). RQ5 compares one global tuned setting with the default; the main
  question compares choosing per document (oracle, agent).

## scorer_v1 frozen (2026-11-05)
- All checks passed: gold alignment; 20 hand-checked cases (S13); 15 checks against code mistakes; sanity tests
  floor (paired rule, see S14 amendment), damage, ceiling, stability (identical chunks and scores across Kaggle and
  laptop) and budget. From here the scorer is not changed; any change means a new scorer version and a full re-run,
  reported openly. Runs before this point (scorer_v1-dev) are development runs, not results.

## Grid extension after the first official run (2026-11-05)
- Reason: run P3-LOCAL-20261105-2 showed size as the strongest factor, but the curve between 512 and 1,024 and below
  512 was measured for only one method (fixed 256). Decided after seeing tuning results; this is allowed tuning-set
  work (RQ5b) and is reported as such.
- Size grid 256, 384, 512, 640, 768, 896, 1,024 (overlap 0) for recursive, langchain_recursive, fixed_token and
  method1_tree (no prefix); method1_tree with prefix at the same new sizes; sentence chunking at 3 and 8 sentences;
  recursive overlap 64 at 256 and 1,024. 28 new settings per parser, both parsers.
- Same frozen scorer_v1. Sizes 768 and 896 are left out at budget 750 by Option C, like 1,024.
- P4 reports the original 22 settings and the full grid side by side, since more settings can only raise the oracle.


## Method 1 v1.2: A9 cap on the whole prefix (2026-11-05)
- Found by: method1_tree_T256_prefix (Docling) left out at budget 750 (Option C) although T = 256. A read-only check
  showed the 10%-of-T cap leaked twice in make_prefix: the table header was added outside the cap (D1's table of
  contents is one table whose first row is 1,062 tokens), and the nearest heading was always kept even when longer
  than the cap. Over-cap prefixes: e.g. 782 of 3,486 chunks (Docling, T256); all 14 prefix settings affected.
- Not affected: every no-prefix setting (0 over-cap prefixes) and every other chunker (no prefix). Chunk cuts are
  unchanged; only the prefix text changes.
- Fix (A9 as written): the whole prefix, path and table header together, must fit within 10% of T; drop farthest
  ancestors first, then the table header, then the nearest heading.
- Old prefix outputs kept as *_prefix_v11; the 14 prefix settings are re-made on Kaggle and re-scored with the same
  frozen scorer_v1. P4 leaves out superseded *_vNN folders.

## P4 analysis rules, amended after the first dev run (2026-11-05)
- Dev run P4-LOCAL-20261105-1 (kept in runs/tests/) showed two flaws in "tie goes to the cheaper setup":
  (a) index tokens are nearly equal for all no-overlap settings (same text), so the cheapest tied setup was chosen by
  differences of 0.1 token per document (best single became pdfplumber sentence-8, 0.748, while the top was 0.802);
  (b) per-document tie tests have no power on documents with few questions (98 of 100 setups tied at 4 questions),
  so the "cheapest tied" oracle was below the best single on 8 documents.
- Amended rules:
  1. Best single: setups clearly worse than the top (paired document bootstrap, S10) are ejected; among the survivors
     the top by mean recall is the best single; the survivors are reported as statistically tied. Cost does not
     break quality ties.
  2. Oracle per document: split-half cross-fitting, 200 random splits: choose the best setup on half the document's
     questions, measure it on the other half. Gap = mean over documents of (oracle - best single), with a 95%
     document bootstrap interval. The raw maximum is reported for reference only (inflated by selection).
  3. Cost on two Pareto fronts: index tokens, and chunk count (vectors stored and searched). LLM tokens of LLM
     chunkers are to be added; until then their cost is a lower bound.
  4. Questions and documents left out (not scored by every setup) are listed with the parser that lacks them.
  
## Held-out evaluation plan, frozen before opening (2026-11-05)
- Sets: H1 (13), H2 / Set C (9), H3 / OOD (9): 31 documents, read only with --final. Scored once with the frozen
  scorer_v1 and analysed with P4 v2 (scripts/p4_analyse.py as committed today). No change to chunkers, scorer or
  analysis after opening; any change means a new version, reported openly, with the earlier held-out results kept.
- Gold for H2 and H3 is built with the P1 rules before scoring; questions that cannot be located are left out and
  counted, as on tuning.
- Run: every benchmark setting of the tuning grid (method 1 v1.2) on both parsers; all three retrievers and budgets.
- Primary analysis (the headline): hybrid, Recall@1,250. Choice set: recursive, langchain_recursive, fixed_token and
  method1_tree (no prefix) at 256, 384 and 512 (overlap 0), and sentence 5: 13 settings x 2 parsers = 26 setups.
  Reported: (a) the setup chosen on tuning, applied unchanged: docling/langchain_recursive_size256_overlap0_noprefix
  (top by mean on tuning); (b) the best single on held-out with its tied set; (c) the split-half oracle and the gap,
  with a 95% document bootstrap interval.
- Go / no-go (decided now): go for a per-document chooser over the primary choice set if the lower end of the 95%
  interval of the primary gap is above 0; otherwise no-go, and the fixed setup is the recommendation.
- Secondary: the full grid (all benchmark setups), and budgets 750 and 2,000. Reference only: langchain_default and
  page on both parsers (what an out-of-the-box setup loses).
- Reasons for the primary choice set (from tuning): sizes above 512 were worse for every method; the prefix gave no
  measurable gain after the A9 fix; overlap gave no gain at 512; semantic and llm_regex ranked lowest.

- Correction (2026-11-06): H1 = held_out (11) + held_out_hindi (2). The Hindi pair has no gold yet; it is chunked and
  embedded with the rest, and scored only once gold exists (its own spec entry). pdfplumber extractions for H2 and H3
  were made on 2026-11-06 with the unchanged P1 script (P1-R03).
- P4-KN01 (2026-11-06): 49 of 50 settings complete on all 31 held-out documents, both parsers. semantic failed with
  CUDA out of memory on the largest held-out documents (Docling 21 of 31, pdfplumber 0). Decision: semantic is left
  out of the held-out evaluation (not in the primary choice set; secondary grid without it). The incomplete folder is
  kept and is not scored (the scorer only scores complete settings).
- The P3-KD01 gold on Kaggle held tuning questions only, so the 292 H1 questions (and 21 chunk texts) were embedded on
  the laptop CPU (P3-LOCAL-20261106-1) with the same model, revision and fp32.

## Held-out gold (2026-11-06), made before any held-out scoring
- Same P1 code and rules (P1-R06, src/gold/matching.py, the frozen drop rule): CUAD answers kept only if they occur
  once in the contract (p1_cuad_select.gold_spans, occurrences == 1); OHR-Bench text and table evidence only
  (p1_ohr_select.USABLE_SOURCES); QASPER union of annotators, text evidence; UniDoc page-level (not scored, D3).
- FinanceBench (new source, OOD): evidence_text of each evidence item as the gold; searched in the whole document
  (no page guide, like CUAD and QASPER, so no assumption about its page numbering); certain by the same P1 rule.
- Tuning gold must be byte-identical after the re-run (checked); held-out rows are appended after the tuning rows.
- Left out of held-out scoring: the Hindi pair (rti_act_en duplicates tuning D4; rti_act_hi has no question source)
  and, by D3, the 8 UniDoc documents (page-level gold only). Kept for later tests.

- Held-out scored once: P3-FINAL-20261106-1 (scorer_v1, --final; H1, Set C and OOD; Hindi pair left out).
  After scoring, p4_analyse got a --settings option that only names the pre-registered primary choice set (scope
  "primary"); the analysis functions (ties, best single, split-half oracle, gap, Pareto) are unchanged.
## Held-out result (2026-11-06), P4-FINAL-20261106-1 on P3-FINAL-20261106-1
- Primary (26 setups, 17 documents, 530 questions; hybrid, Recall@1,250): best single pdfplumber/method1_tree_T384
  0.772 (15 of 26 tied); split-half oracle 0.765; gap -0.007 [-0.045, 0.023]; raw gap 0.058.
- Decision by the frozen rule: NO-GO for a per-document chooser over the primary choice set (lower end of the
  interval below 0). Recommendation: one fixed setup.
- Tuning winner applied unchanged (docling/langchain_recursive_size256): 0.715, rank 20 of 26, tied with the best.
- Secondary: full grid (98 setups) gap -0.056 [-0.108, -0.010]; original grid -0.042 [-0.084, 0.002]. More choices
  make per-document choice worse (selection on few questions per document).
- Limits: 17 scorable documents, some with very few questions; Hindi (no gold), UniDoc (page-level) and semantic
  (out of memory) not covered.

## RQ5(a) scanned sample, rule frozen before selection (2026-11-07)
- Source: MP-DocVQA (Tito et al., original licence MIT), validation split, read from the Hugging Face copy
  lmms-lab/MP-DocVQA (the official repo holds only a card). Test split not used (answers not public).
- Rule: documents whose page list is identical across all their questions; at least 10 pages; the 10 with the most
  questions; ties by doc_id. One PDF per document, built losslessly from its page images in page-list order.
- Role: a separate scanned set for screening parser settings (RQ5a); not part of the sealed held-out set.
  pdfplumber is expected to read nothing (no text layer); the test is Docling's OCR settings.
## RQ5(a) parser settings test, design frozen before running (2026-11-08)
- Question: does tuning a parser's settings beat its defaults? Each parser variant is its own "parser" (own
  extraction folder, gold file and scores); the default variant must reproduce the frozen extraction exactly (checked
  on one tuning PDF before any variant is run).
- Samples: digital = per source, the tuning PDF with the most certain span questions on both parsers (CUAD, Indian,
  OHR finance, OHR administration or manual, OHR academic; QASPER and UniDoc left out), 5 PDFs; scanned = the 10
  MP-DocVQA val documents (scanned_rq5).
- Variants, digital: Docling default, OCR off, table mode ACCURATE, heading hierarchy on, replace broken text layer;
  pdfplumber default, layout=True, wider tolerance (x_tolerance 3 -> 5). Scanned: Docling default, OCR engine
  Tesseract, OCR engine RapidOCR, higher image resolution (scale 2x the default); pdfplumber default only.
- Chunkers: method1_tree T256 and T384 (no prefix), recursive 256, langchain_recursive 256, fixed_token 256.
- Scanned gold: of the accepted answers, the longest; searched on its answer page with the P1 matching and certain
  rules (short answers found more than once are uncertain and dropped).
- Scoring and decision: scorer_v1, hybrid, Recall@1,250. A variant beats its default if the paired document
  bootstrap interval of (variant - default), averaged over the 5 chunkers, lies above 0; Holm correction over the
  variants of each parser and sample.
- Stage 2, only for a winning variant: run it on all tuning PDFs, then compare with the default once on the held-out
  set (a pre-registered second use of the held-out set, reported as such).

- Correction before running (2026-11-08): the table-mode variant switches Docling's default table mode to the other
  mode (FAST if the default is ACCURATE, and the reverse), because the default may already be ACCURATE; the mode used
  is recorded in each variant extraction.

## RQ5(a) result (2026-11-10)
- Docling default reproduced the frozen extraction exactly on Kaggle (text, pages, elements, parser info).
- replace_broken_text not run: OcrAutoOptions (the default OCR engine) has no replace_broken_text_layer option in
  Docling 2.143.0; stopped by the option check, left out.
- Digital sample (5 PDFs, 307-308 questions; P3-RQ5D-20261110-1, P5-LOCAL-20261110-1): no variant beats its default
  (all differences below 0.01; every interval reaches 0; Holm p >= 0.29). No stage 2. Parser choice still matters
  (Docling 0.827 vs pdfplumber 0.798 on this sample).
- Scanned sample (10 MP-DocVQA PDFs): ocr_rapidocr and ocr_scale_double gave text identical to the default (the Auto
  engine apparently uses RapidOCR; scale has no effect with it), so they are not distinct variants. Tesseract: 65
  exact and 18 certain answer placements vs 26 and 0 for the default; pdfplumber reads no text. The planned recall
  comparison cannot be computed (no certain gold with the default OCR), because gold is placed in each parser's own
  text; a parser-independent gold (e.g. MP-DocVQA word boxes) is future work. Reported descriptively.
## RQ5(b) design, written before the analysis (2026-11-10)
- Question: does tuning a chunker's size beat its default? Specified after the held-out scores existed (disclosed);
  the rule is mechanical so that no choice depends on held-out results.
- Tuned: per chunker family (langchain_recursive, recursive, fixed_token, method1_tree; overlap 0, no prefix) and
  parser, the size with the highest mean document recall on the tuning run P3-LOCAL-20261105-4 (hybrid,
  Recall@1,250, main questions).
- Default: LangChain = its library default (langchain_default); the other families have no outside default, so the
  spec v1 starting size 512 is used.
- Test on the held-out run P3-FINAL-20261106-1: paired document bootstrap of (tuned - default) on the questions both
  have; Holm over all 8 comparisons. Tuned beats default if the interval lies above 0 and Holm p < 0.05.
## RQ5(b) result (2026-11-10), P5-LOCAL-20261110-2
- LangChain library default vs tuned size (chosen on tuning), held-out: Docling 0.610 -> 0.733 (+0.123 [0.057,
  0.196]); pdfplumber 0.648 -> 0.748 (+0.100 [0.038, 0.186]); both significant after Holm (p < 0.001, bootstrap
  resolution 1/2000).
- Own chunkers, spec v1 start 512 vs tuned (256 or 384): differences -0.015 to +0.047; none significant after Holm
  (closest: method1_tree pdfplumber +0.047 [-0.000, 0.104]; fixed_token pdfplumber +0.035 [-0.001, 0.070]).
- RQ5 answer: tuning gains much where the default is far off (LangChain default chunks); little beyond a sensible
  size; parser settings give no gain on digital PDFs (RQ5a).

## Answer-quality check (AQ), design frozen before running (2026-11-10)
- Question: does answer quality from the retrieved chunks rank setups the way Recall@1,250 does? (Recall measures
  whether the gold text is read, not whether an LLM can answer from it.) Uses the held-out set a third time, for this
  new question only; disclosed.
- Sample: 20% of each PDF's questions (rounded up, at least 1), seed 42; tuning and held-out: the main certain span
  questions shared by both parsers; scanned: all 112 MP-DocVQA questions (no located gold needed).
- Setups, digital (Docling): method1_tree T256 and T384, langchain_recursive 256 and 512, recursive 512,
  fixed_token 1024, langchain_default (no prefix, overlap 0). Scanned: the 5 RQ5 settings on docling (default OCR)
  and docling_ocr_tesseract.
- Context: hybrid retrieval, chunks read in rank order up to 1,250 tokens, exactly as the scorer reads them.
- Answer: gemini-3.5-flash-lite (src/chunk/llm.py), temperature 0, one fixed prompt: answer only from the context,
  or reply "not found".
- Reference: each source's own answer (CUAD gold span text, QASPER answers, OHR-Bench answers, Indian answers,
  FinanceBench answer, MP-DocVQA accepted answers).
- Judge: the same model, temperature 0, a fixed guide: correct (all key facts of the reference) = 1, partly = 0.5,
  wrong or not found = 0. Checked first on 20 cases labelled by hand without seeing the judge's label; used only if
  agreement is at least 80%; otherwise the guide is revised once and re-checked on 20 new cases.
- Analysis: mean answer score per setup (document means first), paired document bootstrap against the best setup,
  and the rank correlation (Spearman) between setups' answer scores and their Recall@1,250.

## Correction to RQ5(a) scanned results (2026-11-11)
- Bug: rq5_scanned_build stored each MP-DocVQA answer list as its text form split into characters, so the scanned
  gold (longest accepted answer) was a single character. Found through the answer-quality check (F1 near 0 while
  the answers were visibly right). Fixed (answer_list), selected_questions.json rebuilt (110 questions, not 112 as
  written earlier), gold re-matched; all non-scanned gold rows byte-identical.
- Withdrawn: "Docling default 0 of 112 located exactly, Tesseract 65 / 18 certain".
- Corrected: Docling default (Auto OCR) 49 exact / 47 certain; Tesseract 41 / 43; pdfplumber 0. Answer F1 on the 25
  sampled scanned questions: Docling default 0.45-0.55, Tesseract 0.30-0.41. Docling's default OCR is kept for scans.
- The planned recall comparison (variant vs default) is now computable on the scanned sample; result recorded below.
- Scanned recall comparison (P3-RQ5S-20261111-1, P5-LOCAL-20261111-1): Tesseract vs Docling default on 8 PDFs / 34
  shared questions: 0.786 vs 0.765, +0.02 [-0.05, 0.08], Holm p 0.50, no difference. RQ5(a) conclusion for scans:
  defaults fine; the decisive parser choice is scan detection (pdfplumber reads nothing), not OCR settings.

- AQ judge amendment (2026-11-11): the judge is an open-weight model run on Kaggle (Qwen3-8B, 4-bit, greedy, thinking
  off; exact weights revision recorded in the run output), not gemini-3.5-flash-lite. Reasons: the free-tier daily cap
  (500 calls) would take 5 days, and a judge different from the answering model avoids self-grading. Same judge prompt,
  same 40-case human check with the 80% pass mark and kappa.

- AQ judge check (2026-11-12): Qwen3-8B judge vs human on 40 cases. First pass 70% agreement, kappa 0.48 (FAIL);
  11 of 12 disagreements were long-but-correct answers the human scored 0.5 and the judge 1, as the guide prescribes.
  The human re-read those 12 against the guide (not blind: the first confusion table had been seen) and the second
  pass gave 95%, kappa 0.86. Because the frozen rule asked for 40 new cases, the judge is used as a SECONDARY measure
  only; the primary answer-quality measures are token F1 and 'gold contained'.

## AQ result (2026-11-12)
- Primary measure token F1 (document means; paired document bootstrap of the best setup against every other setup,
  Holm-corrected per set). Held-out (114 q, 17 docs): method1_tree T256 best (F1 0.393); vs fixed_token 1024 +0.123
  [0.050, 0.210], Holm p < 0.001; vs method1_tree T384 +0.065 [0.010, 0.137], Holm p 0.025 (opposite to the recall tie;
  reported, not claimed); vs langchain_default +0.047 [0.001, 0.099], Holm p 0.176 (not significant; recall showed
  +0.10 to +0.12, significant); all other small-chunk setups Holm p 1.0. Tuning: no significant differences.
- Spearman (F1 vs Recall@1,250 across setups): tuning 0.75, held-out 0.43; judge (secondary) 0.75 / 0.64. Answers
  confirm the large-chunk penalty; they do not separate the small-chunk setups.
- Scanned (25 q, 10 docs): Docling default OCR beats Tesseract in all 5 pairings, significant after Holm in one
  (+0.243, Holm p 0.036). Consistent with the corrected RQ5(a): Docling default kept for scans.
- p = 0.000 means no bootstrap resample crossed zero (p < 1/2000).

## P3 fixed-k re-scoring (diagnostic), design written before running (2026-11-12)
- Question: does the best chunk size depend on the measure? Recall@1,250 fixes the tokens read; fixed-k measures fix
  the number of chunks read, which favours large chunks by construction. Diagnostic only; no decision is changed.
- Data: the tuning run's settings (P3-LOCAL-20261105-4), Docling and pdfplumber, tuning documents only, certain
  span-level main questions (QASPER excluded), same gold, chunks and bge-m3 cache. scorer_v1 unchanged.
- Ranking: hybrid only (scorer_v1 BM25 + dense, reciprocal rank fusion).
- Measures: Recall@k, k = 5 and 10 (gold characters inside the top-k chunks over all gold characters, no token budget,
  overlapping text counted once via read_ranking); Hit@1 (top chunk holds gold); MRR; Recall@4,000 tokens (read_ranking).
- Analysis: document means then setting means; one table per parser sorted by measured chunk size (mean tokens per
  chunk, prefix included); the best setting under each measure overall and within each size-swept family.
- Script: scripts/p3_fixedk.py; output data/results/p3/fixedk_tuning.csv.

## Gold drop rate (reporting, added 2026-11-12)

For every gold file (each parser and RQ5 variant), each question is classed as: kept (scored by
p3_score.gold_questions), page_level (page gold, left out by design), placed_not_certain (placed but not
certain), or not_placed (gold text not found). Drop rate = (placed_not_certain + not_placed) / (total - page_level),
reported per gold file, split and source, plus documents left with no kept question. Comparisons already use only
questions kept by every compared parser (P4 question_matrix, RQ5 paired dropna), so this table reports coverage;
it does not change any result. By default, documents in any split starting with held_out (held_out, held_out_c,
held_out_ood, held_out_hindi) are excluded; --final adds them (counts only, after the final evaluation).
Limitation: a question with no placement row at all is not in the gold file and is not counted.

Result (main questions, QASPER and UniDoc excluded): tuning, Docling 84/970 lost (8.7%), pdfplumber 92/970 (9.5%);
held-out, Docling 121/742 (16.3%), pdfplumber 205/742 (27.6%), the gap mostly from Indian (2% vs 14%) and
OHR-Bench held_out_c (22% vs 37%). Recall comparisons on shared questions therefore do not show Docling's coverage
advantage on held-out. FinanceBench keeps 1 of 7 questions on either parser; held_out_hindi has no gold rows.
Scanned (scanned_rq5): pdfplumber loses 110/110, Docling default 64/110 (58%), Tesseract 67/110 (61%).
Tuning has 25 documents, 20 with a kept question (19 without QASPER), matching the P3 tuning and fixed-k runs.
Files: data/results/p3/gold_drop_{tuning,final}.csv and gold_drop_empty_docs_{tuning,final}.csv.

## Size curve by source (reporting, added 2026-11-12)

Checks whether the pooled result (smaller chunks best at a token budget) holds within each source. Scores from an
existing P3 run: hybrid retriever, main questions (QASPER excluded), in-scope settings (p4_analyse.in_scope),
questions scored by every setting of a parser (p4_analyse.question_matrix), per parser and budget. Recall is the
mean over a source's documents of each document's question mean. Chunk size is measured: mean over documents of
index tokens / chunk count (prefix included; p4_analyse.index_cost). Reported per source: best setting, its size,
and the Spearman correlation between size and recall across settings, with the number of documents. Descriptive
only, no tests (few documents per source). A run holding held-out documents needs --final.

Result: tuning (P3-LOCAL-20261105-4), every source and parser has a negative size-recall correlation at every budget
(rho -0.61 to -0.97; CUAD 6, Indian 3, OHR-Bench 10 documents), best sizes 209-439 tokens. Held-out
(P3-FINAL-20261106-1): OHR-Bench (12 documents) rho -0.84 to -0.93, best sizes 216-318; CUAD (3 documents) weakens
with budget (Docling -0.74/-0.65/-0.52, pdfplumber -0.59/-0.51/-0.26, best sizes up to 699 at 2,000 on pdfplumber);
Indian has 1 document; FinanceBench (1 document, 1 question) is not interpretable (recall 0 for every setting at 750
and 1,250, so rho is undefined and the best setting arbitrary). Files: data/results/p3/size_by_source_{run}.csv and
size_by_source_summary_{run}.csv

## RQ5(a) scanned variants: two variants are copies of the default (correction, 2026-11-12)
- Check: on all 10 scanned_rq5 documents, the extracted text of ocr_rapidocr and ocr_scale_double is byte-identical
  to the Docling default (character difference 0). The extractions record different settings (default OcrAutoOptions;
  RapidOcrOptions, scale 3.0; OcrAutoOptions, scale 6.0) but the settings changed nothing. Install: Docling 2.143.0,
  run on Kaggle (Python 3.13.16; recorded in the P1-RQ5-KN01 run records and each extraction file); Docling is not
  installed in the local venv.
- Consequence: they are not separate settings and are removed from the scanned comparison family. The family frozen
  on 2026-11-08 (Tesseract, RapidOCR, scale 2x) shrinks to Tesseract alone.
- Result unchanged: the scored run P3-RQ5S-20261111-1 already held only docling and docling_ocr_tesseract, so the
  earlier comparison (P5-LOCAL-20261111-1) was already Holm over one variant. Rerun without them
  (P5-LOCAL-20261112-1): identical, Tesseract vs default +0.02 [-0.05, 0.08], p 0.504, Holm p 0.504, 8 documents,
  34 questions.
- Not checked: whether Docling's Auto OCR already selects RapidOCR on that install (which would explain the identity).

## Held-out document accounting (reporting, added 2026-11-12)

31 held-out documents (held_out 11, held_out_c 9, held_out_ood 9, held_out_hindi 2) -> 17 in the main evaluation:
no gold source -2 (rti_act_en, rti_act_hi; held_out_hindi); page-level gold only -9 (UniDoc: held_out 1,
held_out_c 2, held_out_ood 6); QASPER only -3 (held_out 2, held_out_c 1; scored separately, outside main questions).
No document lost its last kept question on either parser, and none is missing from the scores for another reason.
Left: held_out 8, held_out_c 6, held_out_ood 3 (FinanceBench 1 with 1 kept question, OHR-Bench 2), matching
P3-FINAL-20261106-1 main questions and P4-FINAL-20261106-1 (documents_left_out: []). rti_act_en differs from tuning
indian_d4_rti_act (SHA-256 and page count: 25 vs 78 pages); it may share text with it as an amended version of the
same Act, but it was never scored.
## RQ5 Hindi OCR check (parser-only, added 2026-11-12, after the final evaluation)

Character error rate (CER) of OCR settings on the 51 page images in data/external/sarvam_ocr/hindi_small
(IndicOCR-Bench test sample labelled Hindi; some pages may be other languages in Devanagari script). No chunking or
retrieval, no question gold; not part of the held-out evaluation. Settings: Docling default (Auto OCR), Docling +
Tesseract (lang hin, full-page OCR), Docling + EasyOCR (lang hi, full-page OCR), and plain Tesseract (hin) as a
reference outside Docling. CER = Levenshtein distance / ground-truth length, both NFC-normalised with whitespace
collapsed (can exceed 1). Docling 2.143.0 on Kaggle, as in RQ5(a). Reported: mean and median CER per setting, with a
page-clustered bootstrap interval computed locally afterwards.

## Scope: Hindi (decision, 2026-11-12)

The held_out_hindi track has no question source and is not evaluated; no Hindi or multilingual claim is made in this
study. Hindi PDFs need a recognised question set with answer spans, which we did not find; a multilingual evaluation is
left to a separate study designed from the start. The Hindi OCR check (hindi_small) was drafted but not run.


Result (P3-FIXEDK-20261112-1, tuning, main questions, no intervals): the best size depends on the measure. Recall@5:
fixed_token 1024 best on both parsers (0.904); Recall@10: fixed_token 896 (Docling 0.964, pdfplumber 0.968). Hit@1 and
MRR barely separate sizes (Docling Hit@1 range about 0.53-0.62; best Hit@1 Docling method1_tree T512 0.624, pdfplumber
recursive 1024 0.632; best MRR Docling method1_tree T1024 0.743, pdfplumber recursive 1024 0.748). Recall@4,000 tokens:
small chunks best (Docling method1_tree T384 0.932, pdfplumber sentence 5 0.928; best sizes about 220-380 tokens).
Under a fixed number of chunks, larger chunks read more text (5 x 1024 vs 5 x 256 tokens), so fixed-k favours them;
at an equal token budget the ranking reverses. This matches the disagreement on chunk size in related work. Descriptive
only: no intervals or tests.

## Errata (2026-11-12)

Corrections to earlier notes; the earlier notes are left as written.
- RQ5(b) result (2026-11-10): "both significant after Holm (p < 0.001, bootstrap resolution 1/2000)" should read
  "Holm p < 0.01". With 2,000 resamples a two-sided bootstrap p of 0 only means p < 2/2000 = 0.001, and Holm over
  the 8 comparisons multiplies that bound by 8 (< 0.008).
- AQ result (2026-11-12): "Holm p < 0.001" (held-out, method1_tree T256 vs fixed_token 1024) should read
  "Holm p < 0.01" (2,000 resamples, Holm over 6 comparisons: < 0.006). Its closing line "p = 0.000 means ... (p <
  1/2000)" should read p < 2/2000 = 0.001 for a two-sided p, before Holm.
- Held-out gold (2026-11-06): "rti_act_en duplicates tuning D4" is wrong. rti_act_en and indian_d4_rti_act are
  different files (SHA-256 8956eaba... vs 7eed541c..., 25 vs 78 pages); rti_act_en may share text as an amended
  version of the same Act. It was never scored (see "Held-out document accounting", 2026-11-12).
- RQ5(a) result (2026-11-10), scanned sample: the placement counts and "the planned recall comparison cannot be
  computed" are superseded by "Correction to RQ5(a) scanned results" (2026-11-11): Docling default 49 exact / 47
  certain, Tesseract 41 / 43; recall comparison computed (+0.02 [-0.05, 0.08], Holm p 0.50).

## Errata (2026-11-14)

Found by the reproduction check (2026-11-14); the earlier note is left as written.
- RQ5(a) result (2026-11-10), digital sample: "307-308 questions" should read "306-308 questions". The output
  P5-LOCAL-20261110-1_digital.csv gives docling_table_mode_switched 306 shared questions (docling_headings and
  docling_ocr_off 307, pdfplumber_layout 307, pdfplumber_tolerance_wide 308). A transcription error in the note
  only; the analysis and its conclusion are unchanged (the reproduced output is byte-identical to the original).

## Errata (2026-11-14, fixed-k)

Found while planning the paper; the earlier note is left as written.
- Fixed-k result (P3-FIXEDK-20261112-1, 2026-11-12): the run scored all 63 settings of P3-LOCAL-20261105-4,
  including 11 superseded method1_tree folders (*_v10 x 4: T512 and T1024, with and without prefix; *_prefix_v11
  x 7: T256-T1024), which P4 leaves out ("Method 1 v1.2", 2026-11-05), and the 2 sanity chunkers. Three Docling
  winners in the note are superseded settings. With P4's rule (in_scope: 50 of 63 settings, without the 11
  superseded and the 2 sanity settings) they read: best Hit@1 method1_tree T384 0.622 (not T512 prefix_v11
  0.624); best MRR method1_tree T1024 0.742 (not T1024 prefix_v11 0.743); best Recall@4,000 tokens method1_tree
  T384 prefix 0.925 (not T384 prefix_v11 0.932).
- Unchanged: every pdfplumber winner; Docling Recall@5 and Recall@10; the Docling Hit@1 range (about 0.53-0.62);
  the best sizes at 4,000 tokens (about 220-380 tokens); the conclusion (fixed k favours large chunks, an equal
  token budget reverses the ranking).
- data/results/p3/fixedk_tuning.csv is left as written; the paper applies the filter in
  paper/scripts/make_artifacts.py (removed 2026-11-20; see tag paper-v1.2).
## Agent spec (2026-11-13)
The agent design is in spec/agent_v1.md.

## Question numbering (2026-11-13)

For the README and the paper, existing work is labelled RQ1-RQ4; RQ5 keeps its spec number. RQ1 = the main question
(P4); RQ2 = chunk size and chunker at a fixed budget, overall and per source (P3, size-by-source report); RQ3 = effect
of the metric on the best size (fixed-k diagnostic); RQ4 = answer quality (AQ). These are labels for work already
designed and run, not new questions; no analysis changes.
## Reproduction check (2026-11-14)

Before the paper, every analysis whose numbers appear in RESULTS.md was re-run from the saved inputs, with no change
to code, spec or existing files: no `--final` run by Claude, no LLM call, no re-extraction on Kaggle.
- **How:** the committed code (ae7f506) was exported with `git archive` into an isolated copy outside the repo. In the
  copy, the result inputs were copied in and the large inputs (chunks, embeddings, extracted text, gold, pdfs) were
  linked read-only. Output folders started empty, so every output is new and no original could be overwritten.
  `p3_score` and `p4_analyse` ran with `--run-source REPRO`. The run records are in `runs/tests/repro-20261114/`; the
  outputs, logs, the comparison tables and the comparison scripts are in `data/results/repro-20261114/`. The run
  records give `commit: null` (the copy has no `.git`) and output paths relative to the copy; the code is ae7f506
  (`comparison/commit.txt`) and the files sit under `data/results/repro-20261114/`.
- **Re-run, with their originals:**

| Re-run | Original | Result |
|---|---|---|
| p3_score, tuning (the 59 + 62 settings of the original) P3-REPRO-20261114-1 | P3-LOCAL-20261105-4 | identical (962,568 rows, decompressed CSV) |
| p4_analyse, tuning P4-REPRO-20261114-1 | P4-LOCAL-20261105-1 | 6 files byte-identical |
| p4_analyse on P3-FINAL (26 primary setups) P4-REPRO-20261114-2 | P4-FINAL-20261106-1 | 9 files byte-identical; run-record summary identical |
| rq5_parser_compare digital P5-LOCAL-20261114-1 | P5-LOCAL-20261110-1 | byte-identical |
| rq5_parser_compare scanned P5-LOCAL-20261114-2 | P5-LOCAL-20261111-1 and -20261112-1 | byte-identical to both |
| rq5_chunker_compare P5-LOCAL-20261114-3 | P5-LOCAL-20261110-2 | byte-identical |
| aq_run --stage analyse (no run record) | data/results/aq/analysis_*.csv | 6 files byte-identical; Spearman lines as recorded |
| aq_run --stage judge-check-score (no run record) | AQ judge check, second pass | 95% agreement, kappa 0.86 |
| p3_fixedk P3-FIXEDK-20261114-1 | P3-FIXEDK-20261112-1 | byte-identical |
| p3_gold_drop, tuning P3-GOLDDROP-20261114-1 | P3-GOLDDROP-20261112-1 | 2 files byte-identical |
| p3_size_by_source, tuning P3-SIZESRC-20261114-1 | P3-SIZESRC-20261112-1 | 2 files byte-identical |
| p3_gold_drop --final P3-GOLDDROP-20261114-2 (run by the author) | gold_drop_*_final.csv (no run record) | 2 files byte-identical |
| p3_size_by_source --run P3-FINAL-20261106-1 --final P3-SIZESRC-20261114-2 (run by the author) | size_by_source_*_P3-FINAL-20261106-1.csv (no run record) | 2 files byte-identical |

- **Numbers:** 71 numbers in RESULTS.md compared with the new outputs, each formatted as RESULTS.md shows it; all 71
  match after one correction: the RQ5(a) digital sample size, "307-308 questions" for 306-308 (a transcription error in
  the 2026-11-10 note; see Errata 2026-11-14). The table is `data/results/repro-20261114/comparison/results_table.csv`.
- **Held-out reads:** p4_analyse on P3-FINAL reads the held-out chunk files, for the index token and chunk counts
  only, exactly as the original P4-FINAL did; the held-out score file was read as an input. The two `--final` runs
  were run by the author, in the isolated copy.
- **Side effect on a shared input:** loading the embedding cache (src/eval/embed.check_embedder, used by p3_score and
  p3_fixedk) rewrites `data/embeddings/bge-m3/embedder.json` after checking it names the same embedder. Its content is
  unchanged (SHA-256 dd0cb044..., identical to the untouched Kaggle copies); only its timestamp moved. Every other
  input file kept its path, size and timestamp.
- **Not re-run, and why:**
  - AQ judge check, first pass (70% agreement, kappa 0.48): `judge_check.csv` now holds only the second-pass labels,
    so the first pass cannot be recomputed.
  - RQ5(a) scanned gold placement (49 exact / 47 certain, Tesseract 41 / 43): `p1_gold_match` rewrites the gold
    files, so it was not run.
  - RQ5(a) OCR variants byte-identical to the default, and the held-out document accounting (31 -> 17): no script.
  - Scorer sanity (P3-LOCAL-20261105-1, floor and damage tests): left out by decision; it predates the frozen scorer
    and the damage test has no run id.
  - Extraction, embedding and answering runs (Kaggle, Gemini) and the Qwen3-8B judge: not repeated by design. Their
    saved outputs are the inputs above.
- **Checksums:** `docs/paper_checksums.txt` holds the SHA-256 of the 64 original result files and run records the
  paper uses (check with `sha256sum -c docs/paper_checksums.txt`).


## Supplementary analyses for the paper (2026-11-14), read-only, descriptive
- Purpose: five reporting tables for the paper. No decision, rule or frozen part changes; nothing here alters RQ1-RQ5.
  No `--final` run, no LLM call, no chunk file read. Outputs, scripts and the GitHub activity pages are in
  `data/results/supplementary-20261114/` (`tools/retrievers.py`, `tools/tables.py`). These analyses write no run
  record. The design was set by the author's request on 2026-11-14. Item (2) was computed before this note was
  written; it is descriptive and has no decision attached.
- **(1) Index cost at 384 tokens** (from the saved P4 setup tables: tuning P4-LOCAL-20261105-1, 19 documents;
  held-out P4-FINAL-20261106-1, 17 documents; means per document; per-document values were never saved and would need
  the chunk files):
  - Index tokens are equal within 0.03% for method1_tree T384, recursive 384 and langchain_recursive 384 on each
    parser and split (no overlap, no prefix: every chunker indexes the whole text once).
  - **method1_tree does not reduce chunk count.** It makes 6-11% more chunks than the own recursive chunker (tuning
    Docling 121.2 vs 109.2, pdfplumber 100.5 vs 93.8; held-out Docling 214.7 vs 194.1, pdfplumber 173.1 vs 162.9),
    and about as many as langchain_recursive (+3% to +5% Docling, -1% to -4% pdfplumber). Its chunks are shorter on average
    (295-325 vs 327-345 tokens), because it cuts at structure nodes. Its advantage is recall, not storage.
- **(2) BM25-only and dense-only** (Recall@1,250, main questions, scores P3-LOCAL-20261105-4 and P3-FINAL-20261106-1,
  original grid from P3-LOCAL-20261105-2): p4_analyse's own functions (question_matrix, analyse, resampled_means;
  seed 42, the same scope order full, original, primary), with the retriever filter changed. Index cost is not used
  by ties, best single, oracle or gap, so zero tables stand in. Check: the hybrid rows reproduce every value of the
  P4-LOCAL-20261105-1 and P4-FINAL-20261106-1 summaries exactly. The tuning primary scope is new (P4-LOCAL had none).
  - Held-out primary: hybrid best pdfplumber/method1_tree_T384 0.772, gap -0.007 [-0.045, 0.023]; BM25 best
    pdfplumber/langchain_recursive_256 0.779 (method1_tree_T384 0.756, tied), gap -0.029 [-0.079, 0.013]; dense best
    pdfplumber/method1_tree_T384 0.775, gap -0.003 [-0.074, 0.055].
  - Tuning primary: hybrid best docling/langchain_recursive_256 0.802, gap -0.001 [-0.032, 0.030]; BM25 same best
    0.804, gap -0.005 [-0.037, 0.033]; dense best pdfplumber/langchain_recursive_256 0.783, gap -0.015 [-0.048, 0.016].
  - The frozen go/no-go rule gives NO-GO for every retriever on both splits, so the RQ1 conclusion does not depend on
    the retriever. The best single changes only under BM25, and the hybrid winner stays in the tied set for every
    retriever. On the full and original grids no interval is above 0 (closest: held-out dense original +0.026
    [-0.036, 0.100]). Docling method1_tree T384 falls to 0.679 with dense alone on held-out (still in the tied set).
- **(3) Pre-registration timeline:** git commits, with the first push of each commit read from GitHub's activity API
  (read-only; 132 events from repository creation on 2026-10-26; only `push` and `branch_creation` on main, no
  force push or branch deletion, so the published history was never rewritten). Every spec freeze and amendment
  reached GitHub 2-25 s after it was committed (most within 4 s). The held-out plan (305da55) was pushed 2026-11-05 23:44:15 IST.
  Held-out extraction (P1-LOCAL-20261106-1, 00:30 IST), chunking (P2-P4-KN01-*, from 00:44 IST) and the `--final`
  scoring (P3-FINAL-20261106-1, 2026-11-06 14:27 IST) all came after that push. The table is in RESULTS.md section 8.
- **(4) Datasets and licences** (licences checked on each dataset's official page on 2026-11-14; table in RESULTS.md
  section 8):
  - **Non-commercial licences:** UniDoc-Bench and the FinanceBench annotations are CC BY-NC 4.0. Research use is
    covered. Any shared file derived from them (questions, gold spans, answers) must keep attribution and the
    non-commercial term; the repository's own licence does not cover them. They are not in the repository (data/
    is git-ignored). The agent and app ship no benchmark data.
  - MP-DocVQA is MIT at its source (rubentito/mp-docvqa); the lmms-lab copy we read states no licence of its own.
  - **Indian GOLDEN_200 provenance gaps** (read: the benchmark's README and LICENSE, its single commit 654c512 of
    2026-10-15, the GitHub page and the arXiv abstract 2609.31660; only the tuning question files D1, D3 and D4 were
    opened): the repository is Apache-2.0 and the questions were LLM-generated against verbatim evidence, with a 10%
    manual spot-check, deduplication and no inter-annotator agreement. Not found anywhere: (a) which LLM, the prompt
    and the generation date; (b) who did the spot-check, which questions were checked and what was found or removed
    (the JSON has no field for it); (c) the corpus manifest with source URLs, retrieval dates and PDF hashes that the
    README describes (absent, like requirements.txt and master_results.csv); (d) any licence for the four PDFs
    (Government of India documents); (e) a release tag or DOI. The Indian questions should be treated as
    LLM-generated, lightly checked gold.
- **(5) Compute** (650 run records; hours are wall-clock time of recorded stages, not core-hours or measured GPU use):
  study runs 19.5 GPU hours on Kaggle T4 (P3 embedding 13.4, P1 extraction 3.1, P2 chunking 3.1) and 10.8 CPU hours
  (Kaggle CPU 5.3, laptop 5.5); test runs 0.35 GPU and 0.64 CPU hours. LLM calls in run records: 360 Gemini calls by
  LLM chunkers (4.0 M input tokens), 640 AQ answer calls, 86 agent answer calls; LlamaParse 1,711 credits
  (P1-LOCAL-20261028-*). Not in any run record: the Qwen3-8B judge (2,301 judgements on Kaggle, GPU time unknown)
  and the 1,661 AQ answers below.
- **AQ answers without a run record:**
  - `data/results/aq/answers.jsonl` holds 2,301 unique answers; the run records P6-LOCAL-20261110-1…3 account for
    269 + 72 + 299 = 640 of them (the last 640 lines). The file is append-only, so lines 1-1,661 were written before
    P6-1 started (about 16:31 IST on 2026-11-10). The file has no per-line timestamps. No crash log survives (the
    session ran in a claude.ai web session, whose output is not stored locally).
  - The 1,661 earlier answers come from the unpaced code at e5a924a (4 concurrent requests, no pacing, record written
    only after every job finished). Its runs stopped on rate-limit errors before writing a record: the most likely
    cause, since no log survives. Every answer was flushed to the file as it arrived, so the answers were kept.
  - The P6 runs record `uncommitted_changes: true`: pacing was added (one request every 60/14 s, committed later in
    3d5407e together with a clean stop at the daily limit).
  - Same answer setup across both code versions (e5a924a against 3d5407e and the P6 run records): identical answer
    prompt, model gemini-3.5-flash-lite, temperature 0 (src/chunk/llm.py unchanged), budget 1,250, hybrid retrieval,
    the same setups and the same context building (`contexts`, `question_vector`, `encoder` and job building are
    unchanged). Same sample file (SHA-256 3abd903…, kept as data/backup_test/aq_sample_before.csv; the 2026-11-11
    rebuild changed only the 25 scanned references). The only differences are pacing (4 concurrent vs one start every
    4.29 s), the daily-limit stop, and the run-record field `concurrency` vs `seconds_between_requests`. The exact
    uncommitted P6 code is not kept; this comparison rests on 3d5407e and the P6 records.
  - Daily cap: the free-tier limit of 500 calls a day applies per API key. On 2026-11-10, after keys hit the daily
    limit, the author switched to further free-tier keys (author's statement; key identities are not recorded). All
    answers came from gemini-3.5-flash-lite. The 2026-11-11 judge amendment's "would take 5 days" assumed one key.
  - No retroactive run record was made.

## GOLDEN_200 validity check (tuning only), design written before any label (2026-11-14)
- Question: how many of the Indian benchmark's LLM-generated questions are invalid? The benchmark reports only a 10%
  manual spot-check with no results (see "Supplementary analyses", item 4). Descriptive; no study result or frozen part
  changes.
- Documents: tuning only, indian_d1, indian_d3_fundamental_rules and indian_d4_rti_act. indian_d2_ccs_conduct_rules is
  held-out and is never read (the script refuses any document that is not tuning in pdfs/split.csv).
- Sample: for each document, the 200 question ids from its GOLDEN_200 file in a random order (numpy
  default_rng(42).permutation, one generator per document); the first 20 are batch 1. All 200 questions are eligible,
  not only those the study's gold rules kept; the study's `certain` flag (Docling gold) is stored for a breakdown.
- Labels, by the author in a terminal labeller (scripts/golden_check.py --stage label): valid (y) / invalid (n) /
  unsure (s), with an optional note. **Valid** means the question is clear and the gold evidence really answers it.
  The labeller shows the question, the gold answer and evidence strings, and about 600 characters of the Docling
  extraction around the evidence as the study placed it (data/gold/spans_docling.jsonl; evidence marked >>> <<<). If
  the study could not place the evidence, the cited page's text is shown and this is said on screen. Saved after
  every label to data/results/golden_check/labels.csv; batches of 20; resumable.
- Report (--stage report): invalid rate per document and overall = invalid / labelled, with Wilson 95% intervals
  (z = 1.96). Unsure labels are counted in the denominator and reported separately; a sensitivity line counts unsure
  as invalid. Breakdown by the study's `certain` flag. The overall rate pools the labelled questions (equal sample per
  document).
- Expansion rule, fixed now: a document gets one more batch of 20 (the next 20 ids of the same permutation) if its
  batch-1 invalid count is 3 or more of 20 (Wilson lower bound above 5%). At most one expansion per document; the
  rule is checked by --stage expand, which refuses otherwise. Unsure labels do not trigger it.
- No LLM call, no run record (reporting step, like the AQ judge check). Interpretation is left to the result note.

## GOLDEN_200 reason review, added after batch 1 (2026-11-14)
- Added after seeing all 60 batch-1 labels (20 invalid, 8 unsure); not part of the design written before labelling,
  and reported as a later addition. Reason: the only note ("the retrieve chunk is not enough", D1-Q153) suggests that
  some invalid or unsure labels reflect the length of the shown context (about 600 characters) rather than a defect
  of the question.
- The original labels (labels.csv) are kept unchanged and the original invalid rate is still reported. The review
  adds a reason to each question labelled invalid or unsure; questions labelled valid are not re-checked, so the
  review can only lower the rate (disclosed).
- Review (scripts/golden_check.py --stage review): the same screen again plus about 2,000 characters of the Docling
  extraction around the same placement; the author gives one reason: 1 question unclear, 2 evidence does not answer
  the question, 3 gold answer wrong, 4 shown context too short (not a defect), 5 other (a note is required). Saved
  after every reason to data/results/golden_check/reasons.csv; resumable.
- Defect rate = questions with reason 1, 2 or 3 / labelled, per document and overall, with Wilson 95% intervals,
  reported next to the original invalid rate. Reason 4 is not a defect. Reason 5 is listed with its notes and is not
  counted; a sensitivity line counts it as a defect. While questions are still unreviewed, their number is shown.
- Expansion: the rule fixed before labelling is followed on the original labels. All three documents have 3 or more
  invalid in batch 1 (D1 3, D3 9, D4 8), so each gets batch 2 (the next 20 ids of the same permutation); the review
  does not change this. In the label stage a key m shows about 2,000 characters of context before the label is given
  (the label keys are unchanged); batch-2 labels can use it, batch-1 labels could not, so the report also shows the
  rates by batch. Batch-2 questions labelled invalid or unsure also go to the review.
- No LLM call, no run record.

## Robustness: tuning results without the Indian documents (2026-11-14), read-only, descriptive
- Question: do the tuning RQ1 and RQ2 results depend on the three Indian documents? They are 3 of 19 tuning
  documents but 570 of 860 main questions (results average documents first, so they weigh 3/19).
- scripts/robust_no_indian.py, on the tuning scores P3-LOCAL-20261105-4 only (hybrid, main questions, QASPER
  excluded), each analysis with all documents and without source Indian, using the study's own functions: P4
  (p4_analyse: full, original and primary scopes in that order, seed 42; the primary settings are the names in
  P4-FINAL-20261106-1_primary_setups.csv; zero cost tables, since cost does not enter ties, best single, oracle or
  gap); pooled size curve per parser and budget (Spearman of measured size and recall across settings); the RQ5(b)
  tuned size per family (rq5_chunker_compare.tuned_setting). The per-source size rows for CUAD and OHR-Bench cannot
  change. Writes a run record. No held-out document file is read, no frozen part or decision changes.
- Result (P4-NOINDIAN-20261114-1): NO-GO in every scope with and without the Indian documents. Primary: best single
  docling/langchain_recursive_size256 0.802, gap -0.001 [-0.032, 0.030] (19 documents) vs
  docling/langchain_recursive_size512 0.791, gap -0.014 [-0.044, 0.014] (16 documents, 290 questions; size 256 ranks
  3rd and stays tied). Without them the full-grid gap is below 0 (-0.034 [-0.066, -0.003]). Pooled size-recall rho
  -0.92 to -0.97 vs -0.87 to -0.95; best sizes 215-404 vs 216-402 tokens; the RQ5(b) tuned size is the same in all 8
  family-parser pairs, so RQ5(b) is unaffected.

## GOLDEN_200 validity check stopped after batch 1 (2026-11-14), deviation
- The author stopped the check after batch 1 by their own decision: on reading, they judged the questions poor. The
  expansion rule (fixed before labelling; due for all three documents) and the reason review (added after batch 1)
  were not carried out. This is a deviation from the design notes above and is reported as such.
- Result, batch 1 only, labels unchanged (data/results/golden_check/labels.csv; report output in report.txt there):
  20 of 60 invalid, 0.333 [0.227, 0.459] (Wilson 95%), and 8 of 60 unsure, 0.133 [0.069, 0.242]; invalid or unsure
  28 of 60, 0.467 [0.346, 0.591]. Per document invalid: indian_d1 3 of 20, 0.150 [0.052, 0.360] (8 unsure);
  indian_d3_fundamental_rules 9 of 20, 0.450 [0.258, 0.658]; indian_d4_rti_act 8 of 20, 0.400 [0.219, 0.613].
- Limits: one rater, no second rater; about 600 characters of context per question (the only note says the context
  was not enough for one question); the rate is not separated into question defects and context length. Held-out
  indian_d2 was not checked.

## Robustness without the Indian documents, held-out (2026-11-14)
- The author asked for the same P4 analysis on the held-out scores P3-FINAL-20261106-1 without
  indian_d2_ccs_conduct_rules (the only held-out Indian document), reading existing scores only, as P4-FINAL did:
  scripts/robust_no_indian.py --split held_out --final. Same rule as on tuning (source Indian left out), same scopes,
  rng order, primary settings and original run (P3-LOCAL-20261105-2). Only the P4 part runs: the size curve needs
  chunk files and the RQ5(b) tuned size is a tuning-only choice. The rows with all documents must reproduce
  P4-FINAL-20261106-1. New run record; no decision changes.
- Result (P4-FINAL-NOINDIAN-20261114-1): the rows with all documents reproduce P4-FINAL-20261106-1 exactly. Without
  indian_d2 (16 documents, 359 of 530 questions): primary best single pdfplumber/method1_tree_T384 0.758 (unchanged
  winner), 17 of 26 tied, gap -0.007 [-0.047, 0.028]; full grid -0.070 [-0.127, -0.022]; original -0.050 [-0.094,
  -0.006]. NO-GO in every scope; the tuning winner docling/langchain_recursive_size256 stays rank 20 and tied.

## AQ judge check: first-pass labels overwritten in place (reporting, added 2026-11-14)
- The first-pass human labels of the 40-case judge check were overwritten in place by the second pass in
  data/results/aq/judge_check.csv (a LibreOffice lock file dated 2026-11-13 remains next to it). Git holds one
  version of the file (a6278ca), identical to the working copy, with second-pass labels only (human 1.0 x 31,
  0.0 x 8, 0.5 x 1); no other copy exists in data/.
- The second pass (95%, kappa 0.86) is recomputable and was reproduced (data/results/repro-20261114/comparison/
  aq_judge_check.log). The first pass (70%, kappa 0.48; 12 disagreements, 11 of them human 0.5 / judge 1) rests on
  the note "AQ judge check (2026-11-12)" only.
- A deduction from the second-pass file, assuming the 28 agreeing cases and the judge scores were unchanged, gives
  70% and kappa 0.451 or 0.465 (depending on the first-pass label of the one judge-0.5 case), not the recorded 0.48.
  The files cannot show the cause. The recorded values are kept as written and flagged; the paper takes them from
  paper/data/manual_facts.csv (removed 2026-11-20; see tag paper-v1.2) with this note as source. No conclusion changes: the judge was a secondary measure
  because the first pass failed the 80% mark, which holds for every reconstruction.

## AQ judge check: size changed from 20 to 40 cases; judge amendment committed with the result (reporting, added 2026-11-15)
- The AQ design frozen at 479a55c (2026-11-10 12:11 IST) fixed the judge check as: 20 cases labelled by hand without
  seeing the judge's label; the judge is used only if agreement is at least 80%; otherwise the guide is revised once
  and re-checked on 20 new cases. The judge was the answering model (gemini-3.5-flash-lite).
- 3d5407e (2026-11-11 23:11 IST) added the judge-check stages to scripts/aq_run.py: CHECK_CASES = 40, one draw of
  40 tuning cases (seed 42) for blind labelling, and the fail message "revise the guide once (spec) and re-check on
  40 new cases". The code names no judge model; it judges through src/chunk/llm.py, which is gemini-3.5-flash-lite.
  No spec note in this commit records the change from 20 to 40 or gives a reason.
- Re-draw (2026-11-15, read-only, no LLM call): the 3d5407e logic (answered(), then the tuning rows, then
  .sample(40, random_state=42)) on the checksummed sample.csv and answers.jsonl reproduces judge_check_keys.csv and
  the question, reference and answer columns of judge_check.csv exactly, in the same order (pandas 3.1.0, the
  study's .venv). The 40 cases are one draw, not 20 + 20. Script: scripts/redraw_judge_check.py (reuses
  aq_run.answered and the seed and size constants, unchanged since 3d5407e); output:
  data/results/repro-20261115/redraw_judge_check.log. The script needs data/results/aq/answers.jsonl, which is
  checksummed (docs/paper_checksums.txt) but not distributed, so it can be re-run only where that file exists.
- The "AQ judge amendment (2026-11-11)" (Qwen3-8B on Kaggle; "the same 40-case human check") was first committed in
  a6278ca (2026-11-12 15:57 IST), together with the check's result (the note "AQ judge check (2026-11-12)"),
  judge_check.csv, judge_check_keys.csv and judgements.jsonl. No earlier commit holds the case files or a Qwen3-8B
  judge.
- What git can't show: when the 40 cases were drawn, labelled and judged (the check has no run record), and
  therefore whether the Qwen3-8B choice, dated 2026-11-11 in its heading, came before the check. What git does show:
  the 40-case size was in committed code before the result was committed.
- The result note's "the frozen rule asked for 40 new cases" follows the code at 3d5407e, not the frozen design,
  which says 20 new cases. Neither the revision nor a re-check was done. Instead, the 12 disagreements among the same
  40 cases got a second, non-blind pass (95%, kappa 0.86).
- Nothing is changed. The judge stays a secondary measure, because the first pass on the 40 cases failed the 80%
  mark (recorded 70%; every reconstruction in the note of 2026-11-14 is also below it). The paper states this in
  Method (Answer quality) and in the deviations table.

## Errata (2026-11-15, distributed data)
- "Supplementary analyses for the paper (2026-11-14)", (4), says that files derived from the CC BY-NC sources "are
  not in the repository (data/ is git-ignored)" and that "the repository's own licence does not cover them". Both
  are wrong:
  - data/results/aq/sample.csv (tracked since 3d5407e, 2026-11-11) holds one FinanceBench question and its reference
    (CC BY-NC 4.0). No UniDoc-Bench text is tracked.
  - data/ has been git-ignored since 5f4e103 (2026-10-26), but 35 files under it were force-added, among them
    sample.csv, judge_check.csv and data/external/mpdocvqa/selected_questions.json, which hold question, reference
    and answer text (NOTICE.md lists them by source).
  - The repository has no licence file of its own.
- Also tracked with source text: runs/tests/test_p3_hand_check_20_cases.txt (6a823b7, 2026-11-04): questions, gold
  spans and document excerpts from CUAD, OHR-Bench and Indian documents.
- Also tracked: runs/tests/agent/A-LOCAL-20261113-{102,169,236,315}.json, each holding one CUAD question
  (stack.question.text).
- Correction: NOTICE.md (2026-11-15) states, per source, the licence and the tracked files that contain its text, and
  marks unknown licences. For paper-v1.2, 27 result files are un-ignored (numbers, identifiers and setup names only),
  and data/results/aq/answers.jsonl (model answers) stays checksummed but not distributed. No result changes.

## Errata (2026-11-18)
- Duplicated line: "A document is picked at most once, by its source id across all domains (UniDoc lists some
  documents under more than one domain); if a type's largest is already taken, the next largest is picked." appears
  first in H2 and is repeated twice after it (once directly below, once after H4). It is one rule, stated once; the
  old lines stay as written.
- AQ rounding: the held-out AQ comparison against langchain_default is reported above as +0.047 [0.001, 0.099].
  data/results/aq/analysis_held_out_vs_best.csv holds difference 0.0475, interval [0.0015, 0.099]; rounded to 3
  decimals (half up) that is +0.048 [0.002, 0.099], as in the paper table. RESULTS.md now matches the CSV. Holm p
  0.176 and the conclusion (not significant) are unchanged; no result changes.

## RQ3 controls: budget sweep and random floor, design written before running (2026-11-18)
- Question: why does the best chunk size depend on the measure (RQ3)? Test whether large chunks win under fixed k
  only because they read more text. Diagnostic; no earlier result or decision changes.
- Data: tuning documents only (scripts read pdfs/split.csv; no --final), certain span-level main questions (QASPER
  excluded), Docling and pdfplumber, the existing chunks, gold and bge-m3 cache of P3-LOCAL-20261105-4. scorer_v1
  unchanged; hybrid retrieval only (BM25 + bge-m3, RRF k = 60). The embedder is not changed (one factor at a time).
- Settings: the four size-swept families with overlap 0 and no prefix (fixed_token, recursive, langchain_recursive,
  method1_tree) at 256, 384, 512, 640, 768, 896 and 1,024: 28 settings per parser. Superseded *_vNN and sanity
  settings are left out (p4_analyse.in_scope).
- Measures per question:
  1. Recall@B for B in {250, 500, 750, 1,250, 2,000, 4,000} (read_ranking; the last chunk is cut at B). All settings
     are scored at every B; rows where the setting's mean chunk size exceeds B are flagged, not dropped.
  2. Recall@k for k in {1, 3, 5, 10} (top-k chunks, no budget, overlap counted once), as in p3_fixedk, plus the tokens
     read by those k chunks.
  3. Random floor: the same two measures for a random chunk order, averaged over 20 random permutations per question
     (numpy default_rng(42), one generator, settings and documents processed in sorted order).
  4. Lift = measure - its random floor.
- Analysis: document means, then setting means, per parser.
  - Curves: recall against tokens read, one line per size within each family.
  - Test (fixed now): per family and parser, the paired document bootstrap (2,000 resamples, seed 42) of
    (size 256 - size 1,024) at each B and each k, for both recall and lift; Holm over all these comparisons. Reported:
    the difference, its 95% interval and the Holm p.
  - Reported, not tested: per family and parser, the smallest B at which size 1,024 is no longer below size 256
    (the crossover), if any.
- Expected (written before running, not a decision rule): at equal B, 256 is above 1,024 for every B up to 2,000; at
  fixed k, 1,024 is above 256 in recall, and the gap shrinks or reverses in lift.
- Script: scripts/p3_budget_sweep.py; output data/results/p3/budget_sweep_tuning.csv; run record P3-SWEEP-<date>-<n>.
- Amendment before running (2026-11-18): the Holm family is narrowed to the comparisons that test the question:
  per family and parser, (size 256 - size 1,024) in Recall@1,250, Recall@5 and Lift@5 (24 comparisons). All other
  budgets, k values and lifts are reported with their 95% intervals as descriptive, without Holm.

## Licence (2026-11-18)
- An MIT licence was added for the project's own code (LICENSE). It does not cover dataset-derived files, which keep
  their sources' licences (NOTICE.md). This updates "Errata (2026-11-15, distributed data)": "The repository has no
  licence file of its own" is no longer true.

## AQ caveat (2026-11-18), reporting
- The Spearman correlations between answer F1 and Recall@1,250 (tuning 0.75, held-out 0.43; judge 0.75 / 0.64) are
  computed over 7 digital setups only; with 7 points they are weak evidence and are reported without a test.
- method1_tree T256 answers 0.065 token-F1 above T384 on held-out (Holm p 0.025), opposite to the recall tie. The
  question of which of the two is better for answers stays open; the agent's T384 default rests on recall only.

## Scope: planned chunkers not in the final grid (2026-11-18), reporting
- Paragraph group (spec v1.1, 2 paragraphs, 1 overlapping) → not built, never run → not built; no written reason.
  Method 1's A6/A10 fallback packs whole parser blocks but is not this chunker.
- Dynamic token size (spec v1.1, 128 to 512) → not built, never run → not built; no written reason.
- Section + table-aware (spec v1.1, one section per chunk, table-row chunks, no overlap) → not built as a chunker,
  never run; parts of the idea are in method 1 (sections from the tree; tables cut between rows with the header
  repeated, A7) → not built; no written reason.
- Docling HybridChunker (spec v1.1, max 512 bge-m3 tokens, Docling only) → not built, never run → not built; no
  written reason.
- Method 1 cross-references (spec v1.1 "Cross-references") → not built → deferred in rule A11 (this spec, "Own
  method 1", 2026-11-04, before any method-1 result: "not in this version; they are a later, separate variant").
  Cross-references are left to a later method 1 v2, to be tested on tuning documents only against overlap
  (recursive, overlap 0/8/32/64, per extra index token), as spec v1.1 designed. Paper 1 reports one own method.
- The boundary-similarity rule (spec v1.1, "P2-R08") was never applied, as none of these chunkers was built; the id
  P2-R08 was later reused for a locate fix (86ef639).
- Consequence for RQ1: the choice set is narrower than spec v1.1 planned. The NO-GO result holds for the setups
  tested; it says nothing about these four.
- No result or decision changes.

## Extension: the five planned items, built after the main study (2026-11-18), design before any code
- Why: spec v1.1 planned them; they were never built (see the scope note above). Built now as an extension,
  labelled "added after the main study". The frozen RQ1-RQ5 results are not changed or replaced.
- Items, with the settings spec v1.1 planned (kept as written, not re-tuned):
  1. paragraph_group: 2 paragraphs per chunk, 1 overlapping; paragraphs = parser blocks (Docling) or non-empty-line
     groups (pdfplumber, as method 1 rule A13).
  2. dynamic_token: sizes 128 to 512. Its definition is written in a dated note before coding, from the source spec
     v1.1 refers to; if no source is found, our own definition is stated as such.
  3. section_table: one section per chunk from the frozen tree (src/chunk/tree.py v4, top-level sections), table
     rows as their own chunks with the header repeated, no overlap.
  4. docling_hybrid: Docling HybridChunker, max 512 bge-m3 tokens, Docling only (pinned Docling 2.143.0).
  5. method1_tree cross-references (method 1 v2): as spec v1.1 "Cross-references" (labels found in the document's
     own tree, no word lists; the referenced node's label and title attached; counted like the prefix), at T = 384
     and T = 512.
  All share the frozen post-processing (merge under 100 tokens, re-split over 1,024), the bge-m3 tokenizer, no
  heading prefix except where stated.
- Data: tuning documents only (pdfs/split.csv; no --final). Same frozen extractions, gold, scorer_v1, bge-m3
  (new chunk texts embedded with the same model and revision; GPU runs on Kaggle as before).
- Scoring: hybrid Recall@B at 750 / 1,250 / 2,000 (main 1,250), main questions, QASPER excluded.
- Analysis (fixed now):
  (a) each new setup against the tuning best single of P4 (primary scope), paired document bootstrap, S10 tie rule;
  (b) RQ1 extension: p4_analyse on the primary choice set plus the new setups (tuning only), gap and go/no-go
      reported next to the original, not replacing it;
  (c) cross-references: method1_tree v2 against v1 at the same T, and against recursive overlap 8/32/64, as recall
      gain per extra index token (spec v1.1).
  Holm over the comparisons in (a) and (c).
- Held-out: not used. A held-out check is allowed only if a new setup is clearly better on tuning, and only after
  its own design note, as a disclosed further use of the held-out set.
- Amendment before any code (2026-11-18):
  (1) The overlap comparison in (c) is made at T = 512 only, against recursive_size512_overlap8/32/64 (the only
      matching sizes). At T = 384, method 1 v2 is compared with v1 only.
  (2) Method 1 v2 builds on method1_tree_T*_noprefix: chunk text plus the cross-reference text only, no heading
      prefix. Cross-reference tokens count in index cost and budgets like a prefix.
  (3) dynamic_token has no published source (spec v1 gives none). Its definition is our own; it is written in its
      own dated note before coding and stated as our own in the paper.

## RQ3 controls result (2026-11-18), P3-SWEEP-20261118-1
- Design: "RQ3 controls: budget sweep and random floor" with its amendment (Holm over 24 comparisons). Tuning only,
  19 documents with main questions, hybrid retrieval, 28 settings per parser. Diagnostic; no earlier result or
  decision changes. Output data/results/p3/budget_sweep_tuning*.csv.
- Tested, size 256 - size 1,024, per family and parser (8 pairs each), paired document bootstrap:
  - Recall@1,250: +0.113 to +0.203 (256 better in all 8);
  - Recall@5: -0.088 to -0.137 (1,024 better in all 8);
  - Lift@5 (Recall@5 minus its random floor): +0.106 to +0.150 (256 better in all 8).
  All 24 are significant after Holm (largest Holm p 0.036; p shown as 0.000 means below 2/2000 before Holm).
- Reported, not tested: no crossover up to 4,000 tokens in any of the 8 family-parser pairs (size 1,024 stays below
  256 at every budget). The 256 - 1,024 recall difference shrinks with the budget: +0.31 to +0.40 (mean +0.345) at
  250 tokens, +0.11 to +0.20 at 1,250, +0.02 to +0.05 at 4,000.
- Reading: under fixed k, large chunks win in recall because they read more text (3.5 to 4.0 times the tokens at
  k = 5); once the random floor is subtracted the ranking reverses and small chunks are better. This matches the
  expectation written before running.


- Amendment before any score (2026-11-18), paragraph_group: defined for Docling only. pdfplumber gives no paragraph
  units: its extractions have no elements, and every blank line in the pdfplumber tuning texts is a page boundary
  (984 of 984). Under rule A13 (each non-empty line a block), a test on one tuning document
  (cuad_bizzingoinc_20120322_8_k_ex_10_17_7504499_ex_10_17_endorsement_agreement) turned 252 two-line windows into
  6 chunks of about 1,000 tokens, all merged, which is not a paragraph grouping. Decided from structure counts only,
  before any recall was computed. Docling test on the same document: 45 chunks, 106-470 tokens, overlap kept at all
  44 boundaries, 12 chunks changed by the shared merge step.

## dynamic_token: definition before any code (2026-11-18), extension item 2
Our own definition; spec v1 gives the range 128-512 and no source. Fixed before any code or result.
- D1 Units: the parser's blocks (Docling elements; pdfplumber non-empty lines, as method 1 rule A13), split at
  sentence ends (the base's sentence rule). Token counts with the bge-m3 tokenizer, as everywhere.
- D2 Window: from the current start, a cut may fall where the chunk is 128 to 512 tokens.
- D3 Break strength, strongest first: (1) page break or blank line; (2) table start or end, or block end (Docling);
  (3) sentence end; (4) line end. Cut at the strongest kind of break in the window; among breaks of that kind, the
  latest (the largest chunk).
- D4 Unbreakable units: a Docling table, or a block with no sentence end inside, is never cut while it fits in
  1,024 tokens. If the window would cut it, the chunk grows to hold the whole unit (up to 1,024).
- D5 Over 1,024: a table is cut between rows only, the header row repeated in each piece (as method 1 rule A7);
  any other unit at line ends, else by tokens (the base's split_long).
- D6 No break in the window and no unbreakable unit: cut at 512 tokens.
- D7 The last chunk of a document may be shorter than 128. No overlap, no prefix. The shared post-processing
  (merge under 100, re-split over 1,024) applies unchanged.
- D8 Parsers: both. pdfplumber gives no table labels, so D4 applies there only to blocks with no sentence end; this
  is reported, not patched with a table-detection rule of our own.
- D9 Reported with the result: chunk count; mean, median and maximum tokens; how many chunks grew past 512 under D4
  and how many were cut under D5.
- Analysis addition (extension, fixed now): besides the comparisons already planned, dynamic_token, section_table and
  method 1 (v1 and v2) are compared on table questions only (OHR-Bench table evidence, Docling), descriptive with
  95% intervals, no Holm.

- Clarifications before any score (2026-11-18), dynamic_token, from the smoke test (structure only, no recall):
  (1) D3: Docling separates every block with a blank line, so ranks 1 and 2 fall at the same places; on Docling,
      D3 in practice cuts at the latest block end in the window.
  (2) D1: sentence ends follow method 1's rule (method1.SENTENCE_END), the project's existing rule; it also counts
      list labels such as "b." as sentence ends.
  (3) D5: chunks are spans of the original text and dynamic_token has no prefix (D7), so a table header row is not
      repeated in later pieces (as in method1_tree_*_noprefix); pieces are still cut between rows only.
  (4) Cut points use token counts from the whole-text encoding; a chunk re-counted on its own may be 1-2 tokens over
      512 (or 1,024 before the shared re-split). The number of such chunks is reported with D9.
  Test runs reuse run ids inside runs/tests/ (new_run_id does not look there); their file names differ.
- Clarification before any code (2026-11-18), section_table: sections are the top-level nodes of the frozen tree
  (src/chunk/tree.py v4; pdfplumber through rule A13). Each table row is its own chunk; the table's header row goes in
  the chunk's prefix field (as method 1 rule A7), counted in budgets and index cost; no other prefix. Sections over
  1,024 and pieces under 100 tokens go through the shared post-processing unchanged. Both parsers; pdfplumber has no
  table labels, so on pdfplumber section_table is sections only (reported).
- Amendment before any code (2026-11-18), section_table: table-row chunks skip merge-under-100. A row chunk is never
  joined with a neighbour, in either direction; re-split over 1,024 still applies, and every other piece goes through
  the shared post-processing unchanged. Reason: in ohr_finance_jpmorgan_2023q2_10q (tuning, Docling) 97% of the 3,281
  table rows are under 100 tokens (median 35), so the shared merge would turn rows back into blocks of about 1,000
  tokens. Row chunks under 100 tokens are kept and counted (C3 flag), not hidden.

  (4) Span mapping: chunk texts are located in the frozen text in order, whitespace ignored, after removing the
      chunking serializer's list bullet ("- " at a line start). Spans are contiguous: each located chunk runs from
      the end of the previous chunk's span (the document start for the first) to its last matched non-space
      character; the last chunk runs to the document end. Text HybridChunker keeps out of chunk.text (section
      headings) therefore joins the following chunk. This is our mapping choice; coverage is 100%, as for every
      other chunker. On the CUAD tuning document 18 of 18 chunks are located.
  (5) A chunk that cannot be located (e.g. a table serialized as cell triplets) is not repaired: its text falls in the
      gap and joins the next located chunk's span. The number of unlocated chunks and their characters are counted
      per document and reported. No table-specific rule.

## method 1 v2 (cross-references): clarification before any code (2026-11-18), extension item 5
Builds on the Extension design note (item 5) and its amendment (2): method1_tree_T*_noprefix plus cross-reference
text only, no heading prefix; cross-reference tokens count in index cost and budgets like a prefix. Every rule
below uses only the document's own tree (src/chunk/tree.py v4) and text; no word lists, no document-specific rules.

- X1 Cuts: identical to method1_tree v1 noprefix at the same T (rules A1-A13 unchanged; only the prefix field is
  filled). Checked per document: chunk (start, end) lists of v2 and v1 must be equal; any difference stops the run.
- X2 Labels from the tree: each node's label is split into its style (tree.py) and its value with suffix
  ("(3)" -> paren digit 3; "13-A" -> 13-A; "6." -> dotted 6; "FR 9" -> word FR, 9; "CHAPTER II" -> word CHAPTER, II).
  A text match is a candidate reference when its style and value equal those of at least one node other than the
  root, and it is not the node's own label at that node's start.
- X3 Reference forms, all taken from the tree's styles:
  (a) bracketed labels as written: "(3)", "(b)", "(iv)";
  (b) word labels with the tree's own word, any case: "Chapter II", "FR 9";
  (c) compound labels written together are a path, outermost first: "9(6)(b)", "6(1)";
  (d) bare-number labels ("6." dotted, or the number of a word label whose word the text does not use): a number
      counts as a reference only after the document's referring word for that style. The referring word is learned
      from the text: the word that most often stands directly before numbers equal to that style's label values;
      kept only if it stands before at least 2 distinct label values (minimum evidence, not tuned on results); any
      case. Learned per document and parser, and reported (expected on D4: "section"; on D3: "Rule").
  Plural forms and list continuations ("sections 6 and 7", "Rules 6, 9(6)(b), 44") are not followed: only the
  number right after the referring word counts. Stated as a limitation, not patched.
- X4 Chains: two candidate references separated by at most one word, where the later one is of a higher tree level
  ("sub-section (1) of section 4"), are one path, resolved outer first, then inner among the outer node's
  descendants. No connecting word is named.
- X5 Resolution, nearest scope first: start at the deepest node containing the reference; look at that node's
  children, then (one step up) its siblings, then the parent's siblings, and so on to the root. The first level with
  any match decides: exactly one match -> resolved; more than one -> ambiguous, skipped and counted. No match at
  any level -> unresolved, counted. A path (X3c, X4) is resolved outer label first by this rule, inner labels inside
  it.
- X6 Exclusions, counted separately: (a) same chunk: the target node starts inside the referring chunk's span;
  (b) self: the target is the chunk's owner node or one of its ancestors (the chunk is already inside it).
- X7 Text attached: "[refers to: <label> - <title>]", with the node's label as in the tree (end "." dropped) and its
  tree title (at most 80 characters, as tree.py stores it); never the node's text. Several references in order of
  first appearance in the chunk; a target attached once per chunk. Joined with a single space.
- X8 Place and cap: stored in the chunk's prefix field, counted in budgets and index cost (amendment (2)). Cap as
  rule A9: 10% of T (38 tokens at T = 384, 51 at T = 512), bge-m3 tokens; whole references are dropped from the
  last until the prefix fits, and counted. Never cut inside a reference.
- X9 Parsers and settings: Docling and pdfplumber (pdfplumber through rule A13); T = 384 and 512. Names:
  method1_xref_T384_noprefix, method1_xref_T512_noprefix ("noprefix" = no heading path, as in v1; the prefix field
  holds references only). Version 2.0+tree-v4.
- X10 Design documents: rules X2-X8 are checked on D4 (indian_d4_rti_act, tuning) first, then D3
  (indian_d3_fundamental_rules, tuning, different numbering), then D1 (indian_d1, tuning) as the final check, as
  spec v1.1 planned. D2 (indian_d2_ccs_conduct_rules) is held-out and never used. Any rule change after D4 is
  written here, dated, before the D3 run; no change after any recall is computed. The scored run then covers all
  tuning documents, per the Extension design note.
- X11 Reported per document, parser and T: candidate references found; resolved; ambiguous (skipped); unresolved;
  same chunk (excluded); self (excluded); attached; dropped by the cap; learned referring words (X3d); chunks with
  any reference; extra index tokens against v1 (total and per chunk); the cut check of X1.
- X12 Precision check (no score): on D4, Docling, T = 512, 30 attached references drawn at random (seed fixed in
  the run record) are checked by hand against the text: correct target / wrong target / reference to another
  document (e.g. "section 4 of the Official Secrets Act"). The correct-target rate is reported with a Wilson 95%
  interval. References to other documents are a known false-positive source with no word-free rule to exclude
  them; reported, not patched.
- Amendment after the D4 smoke test, before D3 and before any recall (2026-11-18), method 1 v2 (allowed by X10):
  (X5') Resolution: at each ancestor of the referring position, nearest first, search all its descendants (not only
        children) for the label; the first ancestor with any match decides; among its matches the shallowest wins;
        a tie at that depth is ambiguous (skipped, counted). Reason: D4 holds the Act twice and an annex numbered
        again; children-only search left 255-262 of 349-385 references unresolved.
  (X2') A label at the start of a parser block or of a line is never a reference (list labels the tree did not
        adopt as nodes, e.g. D4 "(viii)"-"(xvii)").
  (X4') Chains allow up to two words between the two references ("clause (a) of sub-section (1)").
  The D4 smoke-test records before this amendment are kept in runs/tests/. The X12 hand check is done on the D4
  output after this amendment.


- Decision after the amended D4 smoke test (2026-11-18), method 1 v2: no further rule changes. Known limitations,
  reported not patched: on pdfplumber, repeated sections at the same depth (D4 holds the Act more than once) make many
  references ambiguous (101 of 385); on Docling, dotted references can resolve to schedule entries with the same
  number (at least 30 of 69 checked). Precision is measured by the X12 hand check.

- Decision before any recall (2026-11-18), method 1 v2 (cross-references): not included in the scored extension run.
  Reasons: (1) the notes add the referenced part's title to the referring chunk; for retrieval of gold spans this
  draws questions about the referenced part towards the referring chunk instead, so the method mainly serves answer
  understanding, which Recall@B does not measure; (2) in the X12 hand check the first labelled references were
  mostly wrong targets (schedule entries with the same number); the partial labels are kept as they are (n labelled
  of 30, reported). Code and all test records stay in the repository. A cross-reference variant aimed at answer
  quality, with a better resolver, is left to future work.

- Analysis addition before any score (2026-11-18), extension: every comparison is reported with and without the
  Indian documents (their questions are LLM-generated, 20 of 60 invalid in the GOLDEN_200 check), as in RESULTS.md
  8.6. Part (c) of the analysis (cross-references against overlap) is dropped with method 1 v2.

- Extension run imported (2026-11-19), EXT-KN01 at commit e26e916: 4 chunkers, 6 setups, 25 tuning documents, scores
  P3-EXT-KN01-20261118-2 (frozen scorer_v1). Docling re-conversion: 14 of 25 documents identical to the frozen text,
  11 differ (325 of 4.07M characters, at most 1.15% of one document); docling_hybrid spans are mapped onto the frozen
  extraction, so gold and scorer are unaffected. Known limitation, accepted with no new version: section_table on
  Docling, 1 of 25 files fails Layer 1 (coverage 0.999987; two zero-token chunks from a \x9f control character, three
  such characters uncovered).

- Clarification before any analysis (2026-11-19), extension analysis (scripts/ext_analyse.py): tuning scores
  P3-LOCAL-20261105-4 plus P3-EXT-KN01-20261118-2; hybrid, main questions, QASPER excluded; seed 42, 2,000 resamples.
  Primary choice set: the 26 setups in P4-FINAL-20261106-1_primary_setups.csv. Every part with all documents and
  without source Indian (Holm separately in each).
  (a) Reference: docling/langchain_recursive_size256_overlap0_noprefix (tuning primary best single), also without the
      Indian documents. Per new setup: per-document means on the questions both setups scored; the paired document
      bootstrap of (new - reference) gives the 95% interval and the two-sided bootstrap p (as rq5_parser_compare);
      tie by S10 (tied_with_best on the same resamples). Holm over the 6 setups at Recall@1,250. Recall@750 and @2,000
      descriptive (no Holm); at 750 only setups with fits_750 are reported. One seed-42 generator per variant and
      budget, setups in name order.
  (b) First full, original and primary are replayed on P3-LOCAL-20261105-4 in p4_analyse's order with one seed-42
      generator; the primary result must equal 0.802, gap -0.001 [-0.032, 0.030] (without Indian: P4-NOINDIAN-
      20261114-1, 0.791, gap -0.014 [-0.044, 0.014]). The extension scope (26 + 6 = 32 setups) is the next scope on the
      same generator. Zero cost tables, as robust_no_indian (cost does not enter ties, best single, oracle or gap).
      Go / no-go by the frozen rule (lower end of the gap interval above 0).
  (d) Table questions: p3_sanity.table_questions (Docling questions with at least half of their gold characters
      inside a Docling table element; the rule of the S14 damage test, 112 questions on tuning), restricted to source
      OHR-Bench (107). Docling dynamic_token_noprefix, section_table_prefix, method1_tree_T384_noprefix and
      method1_tree_T512_noprefix on the questions all four scored; Recall@1,250, mean of document means with a 95%
      document bootstrap interval, and the paired differences of each pair; descriptive, no Holm. The OHR-Bench filter
      already leaves out the Indian documents, so (d) is the same in both variants.

- Diagnostics before reading any diagnostic result (2026-11-19), extension, read-only (scripts/ext_diagnostics.py; no
  chunker, rule or score changes; tables in data/results/ext/diagnostics/, no run record, as the supplementary
  analyses). Tuning only; scores P3-EXT-KN01-20261118-2 and P3-LOCAL-20261105-4, hybrid, Recall@1,250, main questions,
  QASPER excluded. Definitions fixed now:
  (1) Rules: each setup's spans are rebuilt from the frozen extraction with the frozen chunker code (no drift in src/
      since e26e916) and must equal the saved chunks (spans, prefixes, token counts); then the rule checks per chunker
      (paragraph_group windows and overlap; dynamic_token D1-D9; section_table sections, row chunks and header
      prefix; docling_hybrid located/unlocated chunks and gap characters, i.e. non-space characters inside a span
      that are not part of its located HybridChunker text).
  (2) Size: tokens per chunk with prefix (mean, median); measured size as RQ2 (p3_size_by_source.measured_sizes).
      Curve per parser over the in-scope settings of P3-LOCAL-20261105-4 plus the new setup, on the questions all of
      them scored: least-squares line of recall on log(measured size) over the existing settings. The new setup is
      "on the curve" when its residual lies within 2 standard deviations of the existing settings' residuals and its
      size inside their size range; the 3 existing settings nearest in size are reported as a model-free check.
  (3) Prefix cost (section_table): prefix tokens per chunk, and per question the prefix tokens read within 1,250 and
      their share of the budget (scorer_v1 reading order).
  (4) Failures (Docling, docling_hybrid and section_table): questions where the setup's recall is at least 0.5 below
      docling/langchain_recursive_size256_overlap0_noprefix; 10 drawn with numpy default_rng(42) from the sorted
      question ids. Per question: the gold chunks (chunks holding gold characters), whether the gold is whole in one
      chunk, the size and hybrid rank of the chunk holding most gold, the same for the reference; recomputed recall
      must equal the stored score.
  (5) Suspicious: empty or zero-token chunks, duplicate spans or texts, chunks over 1,024 tokens (text, and text plus
      prefix), offsets outside the text or text not equal to its span, overlaps (allowed only for paragraph_group),
      and prefixes that are not the header row of the chunk's own table.

## Extension result (2026-11-19), P4-EXT-20261119-2 on P3-EXT-KN01-20261118-2 (tuning)

Analysis by the clarification of 2026-11-19 (scripts/ext_analyse.py, outputs data/results/ext/P4-EXT-20261119-2_*.csv;
the first run P4-EXT-20261119-1 is kept as a test, its CSVs in data/results/ext/tests/). Hybrid, Recall@1,250, main
questions, QASPER excluded; seed 42, 2,000 resamples. Holm p reported as < 0.01 where the bootstrap p is 0.

- (a) None of the 6 new setups beats the tuning best single, docling/langchain_recursive_size256_overlap0_noprefix
  (0.802 in the RQ1 scope; 0.800 on the 886 questions shared with each Docling setup, 0.802 on the 860 shared with
  each pdfplumber setup). Differences new - reference, 95% interval, Holm over the 6:
  | Setup | All documents | Holm p | Without Indian | Holm p |
  |---|---|---|---|---|
  | docling/paragraph_group | 0.791, -0.010 [-0.059, 0.044], tied | 0.710 | 0.772, -0.003 [-0.061, 0.056], tied | 0.940 |
  | docling/dynamic_token | 0.745, -0.055 [-0.108, -0.003] | 0.082 | 0.730, -0.044 [-0.106, 0.015], tied | 0.268 |
  | pdfplumber/dynamic_token | 0.717, -0.086 [-0.170, -0.011] | 0.075 | 0.690, -0.087 [-0.180, 0.004], tied | 0.174 |
  | docling/docling_hybrid | 0.719, -0.081 [-0.122, -0.039] | < 0.01 | 0.699, -0.075 [-0.124, -0.028] | 0.008 |
  | docling/section_table | 0.653, -0.148 [-0.208, -0.078] | < 0.01 | 0.648, -0.127 [-0.197, -0.051] | < 0.01 |
  | pdfplumber/section_table | 0.618, -0.184 [-0.253, -0.119] | < 0.01 | 0.618, -0.158 [-0.228, -0.092] | < 0.01 |
  paragraph_group is tied with the best. docling_hybrid and both section_table setups are significantly lower after
  Holm, with and without the Indian documents. dynamic_token is lower (with all documents its interval excludes 0,
  so it is not tied by S10) but not significant after Holm; without the Indian documents it is tied. Without
  Indian the reference stays the same setup (decided 2026-11-19); the reference recall there is 0.775 (Docling
  questions) and 0.777 (pdfplumber questions). Recall@750 and @2,000 are descriptive, in the same CSV.
- (b) RQ1 extension. The original primary result was reproduced exactly first (26 setups: 0.802, gap -0.001 [-0.032,
  0.030]; without Indian 0.791, gap -0.014 [-0.044, 0.014]). With the 6 new setups (32 setups, 19 documents, 860
  questions) the best single stays docling/langchain_recursive_size256 (0.802, 22 tied) and the gap is +0.001
  [-0.039, 0.042], NO-GO. Without Indian (16 documents, 290 questions): best docling/langchain_recursive_size512
  (0.791, 16 tied), gap -0.016 [-0.048, 0.014], NO-GO.
- (d) Table questions (107, OHR-Bench, Docling, 9 documents), descriptive: method1_tree T512 0.860, T384 0.810,
  dynamic_token 0.779, section_table 0.716. Of the 6 pairwise differences only section_table - T512 excludes 0
  (-0.145 [-0.280, -0.008]).
- Diagnostics (scripts/ext_diagnostics.py, data/results/ext/diagnostics/): no bugs. All 6 setups were rebuilt
  exactly from the frozen code; recomputed recall and tokens read equal the stored scores.
  - paragraph_group, dynamic_token (both parsers) and pdfplumber section_table sit on the RQ2 size-recall curve
    (residuals +0.008, +0.017, -0.014, -0.036; residual SD 0.028 Docling, 0.022 pdfplumber), so their results follow
    from their chunk size. docling_hybrid is also on the curve by the pre-written rule (-0.020).
  - Docling section_table sits below the curve: -0.095 at its measured size (383 tokens) and -0.086 at its
    token-weighted size (413, post-hoc). It has 5,363 one-row chunks (5,171 under 100 tokens) next to 1,270 section
    chunks (all 6,633 chunks: median 100 tokens, max 1,304). On its 211 questions far below the reference, the
    chunk holding most gold has median 1,000 tokens and rank 3 (reference: 234 tokens, rank 1); row chunks are 1,329
    of the 2,538 chunks ranked above it, and 66% of these questions have at least 1,250 tokens ranked above it
    (post-hoc).
  - docling_hybrid caveat: "What was scored is HybridChunker plus our span mapping: 1,383 of 3,400 HybridChunker
    chunks could not be located in the frozen extraction (1,246 of them tables serialised differently) and their
    text was joined to neighbouring chunks, so the result reflects the mapping as much as the chunker; it is not a
    test of HybridChunker as used directly." The other 137 differ by inserted list numbers (70), added markup (33),
    table-of-contents serialisation (20) and other (14); none is found earlier in the text (post-hoc). 844,816 of
    2,452,841 non-space characters (34%) lie in gaps; token-weighted size 610 with 30% of tokens in chunks of 900+
    (post-hoc).
  - Pre-written: rules, sizes, size curve, prefix cost, failures, suspicious checks. Post-hoc (added after the first
    results, tables posthoc_*): token-weighted sizes, causes of unlocated HybridChunker chunks, what ranks above the
    gold chunk.
- Known edge cases, reported not fixed: dynamic_token (Docling) has 1 D5 cut by tokens (a table over 1,024 tokens
  with no row end in the window) and 1 chunk under 128 tokens that is not last (before a table); section_table has
  no prefix cap, so one indian_d1 row carries a 1,056-token header prefix (1,304 tokens with its text, 84% of one
  question's budget; the largest prefix share of any question is 88%, on jpmorgan, 1,102 prefix tokens over 6 row chunks read; mean
  44.8 prefix tokens, 3.6% of the budget); the \x9f limitation (2 zero-token chunks, 3 uncovered characters).
- No frozen result or decision changes; the extension does not use the held-out set.

## LLM chunker cost (2026-11-19), reporting

Gemini tokens of the llm_regex chunking runs that produced the scored tuning chunks: P2-P2-KN03-20261103-13 (run1),
-14 (run2) and -15 (run3), 25 tuning documents x 2 parsers each, one call per document, all stages ok, paid credits
0. The chunk files of all 25 tuning documents name these runs. Not used: the earlier local runs P2-LOCAL-20261102-11,
-12, -13 (Indian documents only, superseded by the KN03 chunks) and the held-out runs P2-P4-KN01-20261105-47, -48, -49
(sealed). Per-document means are over the 19 scored documents (QASPER excluded), next to index tokens and hybrid
Recall@1,250 from P4-LOCAL-20261105-1 (full grid).

| Setting | Parser | Documents | Input tokens | Output tokens | LLM tokens / doc (19) | Index tokens / doc | LLM / index | Recall |
|---|---|---|---|---|---|---|---|---|
| llm_regex_run1 | Docling | 25 | 271,032 | 964 | 10,744 | 35,788 | 0.30 | 0.607 |
| llm_regex_run2 | Docling | 25 | 271,032 | 826 | 10,740 | 35,788 | 0.30 | 0.629 |
| llm_regex_run3 | Docling | 25 | 271,032 | 835 | 10,740 | 35,788 | 0.30 | 0.621 |
| llm_regex_run1 | pdfplumber | 25 | 274,997 | 1,104 | 10,891 | 31,855 | 0.34 | 0.656 |
| llm_regex_run2 | pdfplumber | 25 | 274,997 | 1,136 | 10,893 | 31,855 | 0.34 | 0.651 |
| llm_regex_run3 | pdfplumber | 25 | 274,997 | 1,043 | 10,893 | 31,855 | 0.34 | 0.648 |
| Total | Docling | 75 calls | 813,096 | 2,625 | | | | |
| Total | pdfplumber | 75 calls | 824,991 | 3,283 | | | | |

- Index tokens are equal across the no-overlap chunkers (same text; RESULTS 8.1): over the 37 no-overlap, no-prefix
  setups per parser in P4-LOCAL-20261105-1 (langchain_default left out: it uses LangChain's default overlap, 36,305
  and 32,089) they range 35,788-35,803 per document on Docling and 31,855 on pdfplumber. So the LLM tokens are the only cost difference: by the spec v1.1 cost formula (index
  tokens + LLM input and output tokens) llm_regex costs about 30% more per document on Docling (46,528-46,532) and
  34% more on pdfplumber (42,746-42,748), while its recall is among the lowest (0.607-0.656 against the tuning best
  0.802; the six runs are among the 22 lowest of the 100 full-grid setups).
- Input tokens are the same for all three runs (same prompt and document text); only the output differs.
- This completes the "at what cost" part of the main question for the setups tested: every other tested setup has
  no LLM tokens, so its cost is its index tokens. No result or decision changes.

## Robustness embedder: nomic-embed-text-v1.5, design before any code (2026-11-19)
- Why: spec v1 names nomic-embed-text-v1.5 as the robustness embedder; it was never run (every result rests on
  bge-m3). Question: do RQ1, RQ2 and RQ3 hold with a different dense embedder? Tuning documents only; no held-out use.
- Embedder: nomic-ai/nomic-embed-text-v1.5, revision pinned in the run record, float32, full 768 dimensions,
  normalised, trust_remote_code as the model card requires. Task prefixes as spec v1: "search_document: " before
  every chunk text (prefix + text, as indexed now), "search_query: " before every question. The task prefixes are
  for the embedder only and do not count in token budgets.
- Unchanged: the bge-m3 tokenizer stays the ruler for chunk sizes and budgets (spec v1: the tokenizer never
  switches); chunks, gold, BM25 and scorer_v1 are unchanged. Only the dense ranking changes; hybrid = BM25 + nomic,
  RRF k = 60.
- Setups: (1) the 26 primary setups (RQ1); (2) for RQ3, the four size-swept families (overlap 0, no prefix) at sizes
  256 and 1,024, both parsers: 16 setups, of which the 8 at size 256 are in (1) and the 8 at size 1,024 are new. In
  all 34 setups are embedded. Embeddings on Kaggle GPU (notebook rob-kn01).
- Analyses, fixed now, each repeated as for bge-m3:
  - RQ1: p4_analyse on the 26 primary setups, tuning, hybrid Recall@1,250: best single, tied, split-half oracle,
    gap, go/no-go; also dense-only.
  - RQ2: pooled Spearman of measured size against recall per parser and budget (750 / 1,250 / 2,000), over the 34
    embedded setups (17 per parser, sizes 256-1,024). The bge-m3 RQ2 used every in-scope setting (about 50 per
    parser); for a like-for-like comparison the bge-m3 Spearman is recomputed on the same 34 setups from
    P3-LOCAL-20261105-4 and reported next to it.
  - RQ3: per family and parser, (256 - 1,024) in Recall@1,250, Recall@5 and Lift@5 with the random floor, as the
    budget-sweep note; Holm over these 24.
- "Holds" means, fixed now: RQ1 gives NO-GO; RQ2 size-recall correlations are negative at every budget; RQ3 shows the
  same signs as with bge-m3 (Recall@1,250 > 0, Recall@5 < 0, Lift@5 > 0). Any result that does not hold is reported
  as such, next to the bge-m3 result; nothing replaces it.
- Reported with and without the Indian documents, as in RESULTS 8.6.
- Two corrections to the first draft, made before any code: group (2) adds 8 new setups (the draft said most were
  already in (1)); RQ2 runs on the 34 embedded setups with bge-m3 recomputed on the same set (the draft said the 26
  primary setups, which span sizes 256-512 only, and "exactly as for bge-m3", which used the full grid).
- Clarification before the Kaggle run (2026-11-19), robustness embedder: trust_remote_code is off; the model loads
  through transformers' built-in nomic_bert class, because Nomic's remote code fails on transformers 5.22.1.
  Parity checked on 50 tuning texts against the remote code (transformers 4.x, separate environment): minimum
  cosine 1.0 (50 of 50 vectors bit-identical), identical rankings for 5 questions. No other change to the design.

## ACL paper draft removed (2026-11-20)
The ACL paper draft (paper/) was removed from the repository on 2026-11-20; it is kept at the tags paper-v1.1
and paper-v1.2. The paper will be written in IEEE format, outside the repository, from the study files.

## Robustness embedder result (2026-11-20), P4-ROB-20261120-1 on P3-ROB-KN01-20261119-2
Analysis by the design note "Robustness embedder: nomic-embed-text-v1.5, design before any code (2026-11-19)"
(scripts/rob_analyse.py at 073ef99, outputs data/results/rob/P4-ROB-20261120-1_*.csv). Scores P3-ROB-KN01-20261119-2
(Kaggle, commit ce4f459; vectors P3-ROB-KN01-20261119-1, nomic revision e9b6763); bge-m3 from P3-LOCAL-20261105-4 on
the same setups, its RQ3 from budget_sweep_tuning.csv. Tuning only, main questions (QASPER excluded), seed 42.
- Verdicts: all 16 hold (RQ1 NO-GO hybrid and dense, RQ2 Spearman < 0 at every budget, RQ3 24 of 24 signs as
  expected; for nomic and bge-m3, with and without the Indian documents).
- RQ1 nomic (26 primary setups, Recall@1,250; 19 documents / 860 questions, without Indian 16 / 290):
  - hybrid: best docling/langchain_recursive_size384 0.809 (17 tied), oracle 0.808, gap -0.000 [-0.036, 0.034];
    without Indian 0.809 (10 tied), oracle 0.788, gap -0.020 [-0.056, 0.017]. NO-GO.
  - dense: best docling/recursive_size256 0.758 (11 tied), oracle 0.747, gap -0.012 [-0.056, 0.036]; without Indian
    0.745 (12 tied), oracle 0.723, gap -0.022 [-0.074, 0.035]. NO-GO.
  - bge-m3, recomputed: hybrid docling/langchain_recursive_size256 0.802 (21 tied), gap +0.002 [-0.030, 0.035];
    without Indian docling/langchain_recursive_size512 0.791 (15 tied), gap -0.016 [-0.048, 0.013]; dense
    pdfplumber/langchain_recursive_size256 0.783, gap -0.015 [-0.046, 0.015]; without Indian 0.763, gap -0.026
    [-0.063, 0.008]. All NO-GO.
- RQ2 (pooled Spearman, 34 embedded setups, budgets 750 / 1,250 / 2,000): nomic -0.951 to -0.804, without Indian
  -0.941 to -0.752; bge-m3 on the same 34 setups -0.946 to -0.738, without Indian -0.890 to -0.642. 6 of 6 negative
  in each case. Best sizes: nomic 215-305 tokens (216-304 without Indian), bge-m3 215-404 (216-402).
- RQ3 (256 - 1,024, four families x two parsers, Holm over the 24): nomic Recall@1,250 +0.101 to +0.268, Recall@5
  -0.099 to -0.062, Lift@5 +0.101 to +0.165; without Indian +0.092 to +0.258, -0.114 to -0.071, +0.111 to +0.179.
  bge-m3 +0.113 to +0.203, -0.137 to -0.088, +0.106 to +0.150; without Indian +0.095 to +0.186, -0.156 to -0.104,
  +0.117 to +0.159.
- The bge-m3 RQ1 row is recomputed in a fresh random stream (the primary scope run alone), so its oracle and gap
  differ slightly from P4-NOINDIAN-20261114-1 (same best single, same decision); the bge-m3 RQ3 tests reproduce the
  stored results exactly. (P4-NOINDIAN-20261114-1, primary: oracle 0.801, gap -0.001 [-0.032, 0.030], 20 tied;
  without Indian oracle 0.777, gap -0.014 [-0.044, 0.014], 15 tied.)
- Without the Indian documents some comparisons have Holm p above 0.05: bge-m3 5 of 8 Lift@5 comparisons
  (0.055-0.069); nomic 3 Docling comparisons (langchain_recursive Recall@5, method1_tree Recall@1,250 and Lift@5,
  0.066 each). All their 95% intervals exclude 0. The "holds" rule is about signs, as fixed in the design, so no
  verdict changes.
- Conclusion: RQ1, RQ2 and RQ3 hold with nomic as the dense embedder. Nothing replaces the bge-m3 results; no frozen
  result or decision changes.


## Agent test 4 (scaled): unseen documents with gold answers, design before running (2026-11-20)
- Purpose: test the released tool (spec/agent_v1.md) on documents the study never used. A test of the tool, not a
  research claim; the study's sealed held-out set is not used.
- Scanned: MP-DocVQA validation split, documents eligible by the rules of scripts/rq5_scanned_select.py (one page list
  across a document's questions, 10-20 pages, at least 3 questions), excluding every document in pdfs/split.csv,
  pdfs/scanned_picks.csv and pdfs/agent_test_picks.csv. 50 documents drawn with seed 42; 3 questions each (seed 42).
  PDFs built as rq5_scanned_build.py does.
- Digital: CUAD contracts not in pdfs/catalog.csv, 50 drawn with seed 42; 3 questions each from those with a gold span
  that occurs once (the P1 CUAD rule), seed 42.
- Run: batch mode, thorough (Docling), budget 1,250, the provider list in its order; laptop CPU, or Kaggle if the
  OCR time is too long.
- Reported: token F1 and "contained" against the gold answers (scripts/aq_run functions), "not found" count; time per
  page for scan check, parse/OCR, chunk and embed; answer time; peak memory; failures (documents that could not be
  processed, with the error). Digital and scanned reported separately.
- The drawn document lists are saved to pdfs/agent_test4_picks.csv and never enter split.csv or catalog.csv.

## Held-out set 2 (replication), design before any document is opened (2026-11-20)
- Purpose: replicate RQ1 and RQ2 on new documents, to narrow the RQ1 interval (limitation G4) and give per-source
  results where held-out 1 had 1-3 documents (G5). Held-out 1 (P4-FINAL-20261106-1) is kept and reported as is;
  held-out 2 is reported next to it, never replacing it.
- Sources (span-level gold only):
  - CUAD: 30 contracts, by the P1 eligibility filter and gold rule (answers kept only if they occur once), at least
    5 such questions per contract.
  - OHR-Bench: 20 documents from the domains used on tuning (academic, administration, finance, law, manual), text
    and table evidence only (p1_ohr_select.USABLE_SOURCES), at least 5 questions per document.
  - Excluded: every document in pdfs/split.csv, pdfs/catalog.csv, pdfs/scanned_picks.csv, pdfs/agent_test_picks.csv
    and pdfs/agent_test4_picks.csv (by source id and SHA-256).
  - Drawn from the eligible lists with seed 42 using dataset metadata only; no PDF is opened before it is picked.
- Split: rows added once to pdfs/split.csv as held_out_2; sealed. Scripts refuse it without --final; every step runs
  on it once.
- Pipeline, unchanged and frozen: pdfplumber extraction (P1 script) and Docling extraction (pinned 2.143.0, Kaggle
  GPU, as P1-KN06); gold by the P1 certain rules and the frozen drop rule; the 26 primary setups (spec v1.2 held-out
  plan); bge-m3 embedding; scorer_v1; p4_analyse as committed.
- Primary analysis, fixed now: RQ1 on held-out 2 alone, hybrid Recall@1,250, primary choice set: best single, tied
  set, split-half oracle (200 splits), gap with 95% document bootstrap interval; go/no-go by the frozen rule (GO only
  if the lower end of the gap interval is above 0). Also reported: the setup chosen on tuning
  (docling/langchain_recursive_256) and the held-out-1 best single (pdfplumber/method1_tree_T384), applied
  unchanged.
- Secondary, fixed now: (a) RQ1 pooled over held-out 1 and 2 (67 documents if all are scorable); (b) RQ2
  size-recall curve per source (CUAD, OHR-Bench) on held-out 2; (c) with and without nothing else (no Indian
  documents in held-out 2).
- Reported: documents and questions kept and dropped (gold-drop rate per parser), as for held-out 1.

## Held-out set 2: PeerQA (replication), design before any PDF is downloaded or opened (2026-11-20)
- Purpose: replicate RQ1 and RQ2 on a dataset the project never used, to narrow the RQ1 interval (limitation G4).
  Held-out 1 (P4-FINAL-20261106-1) is kept and reported as is; held-out 2 is reported next to it.
- Source: PeerQA (Baumgartner, Briscoe, Gurevych, NAACL 2025; UKPLab/PeerQA), questions from peer reviews, answers
  and evidence highlighted by the papers' authors. Licence: <from the dataset files>; research use with attribution.
- Eligible: all papers with at least 2 answerable questions whose evidence is present in answer_evidence_mapped
  (counted from metadata only, 2026-11-20): 93 papers. All 93 are used (no sampling).
- PDFs: downloaded once from each paper's venue (OpenReview, ACL Anthology, EGU, F1000) by the dataset's own
  identifiers; SHA-256 recorded in a new picks file. Papers whose PDF cannot be downloaded are listed and left out
  before any extraction. After download, titles are checked against pdfs/catalog.csv (none matched for the 90 papers
  checked from metadata).
- Split: rows added once to pdfs/split.csv as held_out_2; sealed; every step runs once with --final.
- Gold: each question's author-highlighted evidence (raw_answer_evidence) placed in each parser's text by the P1
  matching and certain rules and the frozen drop rule; drop rates reported per parser. A paper is scored if at least
  one question is kept (as held-out 1).
- Pipeline, frozen: pdfplumber (P1 script) and Docling 2.143.0 (Kaggle GPU) extraction; the 26 primary setups; bge-m3;
  scorer_v1; p4_analyse as committed.
- Primary analysis, fixed now: RQ1 on held-out 2, hybrid Recall@1,250, primary choice set: best single, tied set,
  split-half oracle (200 splits), gap with 95% document bootstrap interval; GO only if the interval's lower end is
  above 0. Also reported: the tuning winner (docling/langchain_recursive_256) and the held-out-1 best single
  (pdfplumber/method1_tree_T384), applied unchanged.
- Secondary, fixed now: RQ1 pooled over held-out 1 and 2; RQ2 size-recall Spearman on held-out 2 at each budget;
  results by venue group (OpenReview vs others), descriptive.
- Limitation stated in advance: one domain (scientific papers); the downloaded PDF may differ from the annotated
  version, which shows up as dropped questions.

  - Licences: PeerQA QA data CC BY-NC-SA 4.0 (README): research use, attribution, non-commercial; shared files
  derived from it keep that licence and are listed in NOTICE.md. Papers keep their venues' licences; PDFs are not
  redistributed (git-ignored data/, private Kaggle dataset).

## Held-out set 2: correction and PDF sources (2026-11-20)
- The note "Held-out set 2 (replication)" (CUAD and OHR-Bench) is replaced by "Held-out set 2: PeerQA", before any
  document of either was drawn or opened; the split name held_out_2 refers to PeerQA only.
- The PeerQA licence: QA data CC BY-NC-SA 4.0 (README); research use, attribution, non-commercial; derived shared files
  keep that licence. Papers keep their venues' licences; PDFs are not redistributed.
- PDF sources: OpenReview PDFs are downloaded with the author's own OpenReview login (openreview-py, credentials from
  environment variables, not stored); NLPeer PDFs from the NLPeer dataset (TUdatalib), downloaded in the browser; EGU
  from the journal sites; F1000 version 1, the version the reviews refer to. A paper whose PDF cannot be obtained is
  listed and left out before extraction.

## Held-out set 2: ViDoRe V3 (replaces PeerQA), design before any document is opened (2026-11-20)
- Why replaced: PeerQA ships no PDFs, and 64 of its 93 eligible papers can only be downloaded from OpenReview with a
  login the author does not have. No PeerQA PDF was downloaded or opened. held_out_2 now refers to ViDoRe V3 only.
- Source: ViDoRe V3 (Loison et al., ACL 2026), public English corpora HR, Industrial, Pharmaceuticals, Finance-EN,
  Computer Science; downloaded from Hugging Face without login. Annotations CC BY 4.0; documents under their
  per-document publisher licences (public domain, CC BY 4.0, or Distribution Statement A); not redistributed.
- Eligible queries (from metadata only, 2026-11-20): English; evidence = the query's pages scored 2 (score-1 pages
  ignored); at least one score-2 page; all score-2 pages in one document and labelled only Text and/or Table.
  Eligible documents: at least 2 eligible queries and at most 200 pages (metadata page count), fixed before any
  document was opened, to keep compute near held-out 1. Result: 53 documents, 286 queries, 2,822 pages (HR 13,
  Industrial 11, Pharmaceuticals 29). All are used; no sampling. Overlap with pdfs/catalog.csv: none (SHA-256 and
  names; 3 small files checked by hash after download).
- Gold, a new rule fixed now: for each eligible query, the words inside each human box on its score-2 pages, read
  with pdfplumber from the provided PDF (box pixel coordinates scaled to the PDF page size), joined in reading order,
  are that query's evidence text. The evidence is placed in each parser's text by the P1 matching and certain rules
  and the frozen drop rule. Boxes with no words (no text layer, figures) give no evidence; a query with no placed
  evidence is dropped. Drop rates are reported per parser and corpus. Reference answers are not used.
- Split: rows added once to pdfs/split.csv as held_out_2 (sealed; every step runs once with --final).
- Pipeline, frozen: pdfplumber and Docling 2.143.0 (Kaggle GPU) extraction; the 26 primary setups; bge-m3;
  scorer_v1; p4_analyse as committed.
- Primary analysis, fixed now: RQ1 on held-out 2, hybrid Recall@1,250, primary choice set: best single, tied set,
  split-half oracle (200 splits), gap with 95% document bootstrap interval; GO only if the lower end is above 0. Also
  the tuning winner and the held-out-1 best single applied unchanged.
- Secondary, fixed now: RQ1 pooled over held-out 1 and 2; RQ2 size-recall Spearman per corpus and budget;
  descriptive per corpus.
- Limitations stated in advance: questions about charts and images are excluded; scanned pages without a text
  layer lose their evidence under the box rule (counted); documents over 200 pages are excluded.
## Held-out set 2: extraction (pdfplumber on the laptop, Docling as H2-KN01), design before running (2026-11-22)
- Scope: the 53 held_out_2 documents only (pdfs/split.csv). No other held-out set is read; no tuning document is
  re-extracted (existing outputs are skipped, as always).
- Access gate, no change to any parser: scripts/p1_extract_pdfplumber.py gains `--split` (catalogue rows of one split
  only) and `--final`; scripts/p1_extract_docling.py gains `--final`. Both now refuse any non-tuning document without
  `--final`. Parser settings, output format and run records are unchanged (frozen P1 pdfplumber and Docling 2.143.0
  defaults).
- pdfplumber: `python -m scripts.p1_extract_pdfplumber --split held_out_2 --final` on the laptop (run P1-LOCAL-...).
  Reported per corpus: documents, pages, characters, and pages with no extracted text (no text layer, or image-only),
  because box evidence on such pages gives no gold under the box rule.
- Docling: notebook notebooks/kaggle/h2-kn01.ipynb (GPU T4), modelled on P1-KN06 with the ext-kn01 install cell and a
  fail-fast cell (imports, Docling version, GPU, one page converted). Input: private Kaggle dataset H2-KD01 built by
  scripts/h2_kaggle_bundle.py --final: the 53 PDFs only, each saved as <doc_id>.pdf (so Docling's output name is the
  doc id), SHA-256 checked against pdfs/catalog.csv; the script and the notebook refuse any other document. Run source
  H2-KN01 (run P1-H2-KN01-...), output data/extracted/docling/<doc_id>.json.
- Time estimate (from P1-KN06: 1,034 s for 1,493 pages on a T4, 0.69 s per page): 2,822 pages, about 33 minutes of
  conversion (39 minutes at the OHR-Bench rate of 0.81 s per page), plus install and model download.
- Disclosure: the pdfplumber extraction P1-LOCAL-20261122-1 ran before the --final gate edits were committed
  (uncommitted_changes: true). The edits only add the gate (--split/--final); parser code and settings are unchanged,
  as the commit after this note shows. The run is kept and not repeated.
## Held-out set 2: Docling H2-KN01 imported; Industrial pages without text (2026-11-23, found after the run)
- Import: run P1-H2-KN01-20261122-1 (commit 1588e9a, uncommitted_changes: false; Kaggle T4, 2,238 s) imported as
  is: exactly the 53 held_out_2 documents, input SHA-256 equal to pdfs/catalog.csv, page counts equal to the
  catalogue, all 53 stages ok. Outputs in data/extracted/docling/, pip freeze in data/external/kaggle_out/H2-KN01/.
  Per corpus (pages; Docling vs pdfplumber P1-LOCAL-20261122-1 characters; pages with no text): HR 908 pages,
  4,104,700 vs 2,924,105, 28 vs 19; Industrial 833, 2,416,889 vs 1,423,284, 70 vs 66; Pharmaceuticals 1,081,
  509,575 vs 435,919, 29 vs 19.
- Pipeline unchanged: the frozen Docling 2.143.0 defaults (as P1-KN06): do_ocr: true, do_table_structure: true,
  force_full_page_ocr: false, OcrAutoOptions. The OCR packages were installed (easyocr 1.7.2, rapidocr 3.10.0),
  and the log shows no OCR errors.
- Found after the run: Docling recovered 0 of the 66 Industrial pages that pdfplumber found without text. Four
  more Industrial pages are empty in Docling only (to_00_25_172 pages 58 and 114; to_35_1_18 pages 50 and 86).
- Docling also has more pages without text than pdfplumber in HR (28 vs 19) and Pharmaceuticals (29 vs 19). These
  were not examined further; their gold losses are counted the same way.
- Diagnostic from the Docling JSONs only (no PDF opened, no text read): all 70 pages have zero saved elements.
  This follows from the saved format, which keeps only elements with text (src/parse/docling_parser.py), so
  picture-only pages cannot be told apart from blank ones without the PDFs. The cause is not established.
- Consequence: under the box rule, the 66 pages empty in both parsers give no gold for either parser; the 4 pages
  empty only in Docling give no gold for Docling only. Such losses are counted and reported per parser and corpus,
  as stated in advance. Nothing was re-run and no setting was changed; the run stands as the frozen pipeline's
  result.

## Held-out set 2: gold implementation (scripts/h2_gold_boxes.py), design before running (2026-11-23)
- Applies the committed gold rule of "Held-out set 2: ViDoRe V3" unchanged; this note fixes only how it is carried
  out. Run once with --final for both parsers on the frozen extractions pdfplumber P1-LOCAL-20261122-1 and Docling
  P1-H2-KN01-20261122-1 (run P1-H2-GOLD-...). The script refuses held_out_2 without --final, before any network,
  PDF or extraction access, and never overwrites an output.
- Scaling, page by page: each box is scaled from image pixels to PDF points by PDF width / image width and PDF
  height / image height of that page. The ViDoRe metadata holds no image size (corpus, documents_metadata and qrels
  columns checked), so the width and height are read from the image header of the 422 score-2 page images only
  (PIL opens lazily; no pixel is decoded and no image is saved). How much the image and PDF page shapes differ
  (|aspect ratio difference|) is reported; no correction is made.
- Several annotators: the words of all annotators' boxes are joined as a union, each word once. Score-2 pages
  with several annotators: 131 of 422 (2 annotators 110, 3 annotators 21), reported again by the run.
- Word in box: a pdfplumber word (extract_words, default settings, the same tolerances as the frozen pdfplumber
  extract_text) counts if its centre is inside a scaled box; the words are joined in pdfplumber's reading order.
- Evidence source: the box words are read once from the PDF text layer (pdfplumber words), the same for both
  parsers, then placed into each parser's extracted text. A box on a page without a text layer has no words ("no
  words in box") and gives no gold for either parser, even when Docling's OCR has text there. The gold therefore
  favours text-layer pages; the run reports how often this happens per corpus. Earlier held-out 2 notes say 'the
  frozen drop rule'; it is replaced by certain-only gold as for held-out 1 (commit 6192058), so both sets use the
  same gold standard.
- Pages: page_number_in_doc starts at 0; PDF page = n + 1. Checked before any work: min 0, and no value at or
  above the document's page count in pdfs/catalog.csv; the script stops otherwise.
- Placement: each score-2 page is placed separately (one evidence per page, page-guided at n + 1) by the P1 place
  function and P1-R06 certain rule. As for held-out 1, the gold is certain-only as in commit 6192058: "P1-R06:
  certain-only gold (exact/normalised at one place, or piecewise with every piece exact); drop rule no longer
  applied". No drop-rule threshold is used.
- Page outcome, with one reason when not placed: no words in box; parser page empty; not placed (a piece not
  found); not certain.
- Primary: a query keeps gold only if all its score-2 pages are placed (54 of 286 queries have 2 to 12 such
  pages). Sensitivity: kept if at least one page is placed. Both are reported per parser and corpus (questions in,
  with gold, dropped, drop rate, drop reasons). Span rows carry keep_primary and keep_sensitivity; the primary
  analysis uses keep_primary.
- The Industrial pages without text (66 in both parsers, 4 only in Docling) are listed separately with the number
  of score-2 pages on them. A metadata check (2026-11-23, no PDF opened) found none, because eligibility required
  Text/Table pages; the run confirms this.
- Outputs (git-ignored): data/heldout2/page_sizes.csv, data/heldout2/box_evidence.jsonl,
  data/gold/h2_spans_<parser>.jsonl. Existing span files of tuning and held-out 1 are not touched. Nothing is printed
  but counts.

## Held-out set 2: step 4 analysis (2026-11-23, before any held-out 2 score)
- Side by side, for each held-out set separately: the tuning winner applied (docling/langchain_recursive_256), the
  held-out-1 best single applied (pdfplumber/method1_tree_T384), the oracle (split-half, as in held-out 1), the gap
  with a 95% document bootstrap interval, and the GO verdict. Held-out 2 is reported next to held-out 1 and never
  replaces it. The held-out-1 verdict stands as recorded.
- Pooled (secondary):
  - Unit: document means over both sets, every document weighted equally.
  - Interval: bootstrap stratified by set, resampling documents within each set (2,000 resamples, seed 42).
  - Choice set and setups: the same primary choice set. The single setup is the tuning winner, applied unchanged;
    nothing is re-chosen on held-out data. The oracle is defined as in held-out 1.
  - Reporting: the gap and interval are reported, and the GO rule is applied but labelled secondary.
  - Gold: the two sets use different gold sources (P1 spans vs box text). This is accepted, stated as a
    limitation, and the per-set results are always shown.
  - Tooling: a new script reads both score runs. p4_analyse.py is not changed.
- RQ2 per corpus:
  - Method: hybrid retrieval at 750 / 1,250 / 2,000. Spearman of measured size (the same measure as tuning RQ2,
    p3_size_by_source.measured_sizes) against mean recall over the 26 setups.
  - Scope: per corpus and for all of held-out 2, each with 95% document bootstrap intervals.
  - Verdict: one check only, the same as tuning, on all of held-out 2: "negative at every budget". Per-corpus
    results are descriptive only, because the corpora are small (HR 13, Industrial 11 documents).

## Held-out set 2: run steps (2026-11-23)
- Step 0, extraction: done. pdfplumber P1-LOCAL-20261122-1 and Docling P1-H2-KN01-20261122-1; results and the
  pages without text are in the note "Held-out set 2: Docling H2-KN01 imported".
- Step 1, gold: scripts/h2_gold_boxes.py, run once with --final, as in the note "Held-out set 2: gold
  implementation".
- Step 2, chunk: the 26 primary setups (P4-FINAL-20261106-1_primary_setups.csv), unchanged from held-out 1.
- Step 3, embed: on Kaggle, the same embedder and settings as held-out 1 (bge-m3).
- Step 4, score and analyse: scorer_v1 and p4_analyse as in held-out 1, plus held-out 2 next to held-out 1, the
  pooled result and RQ2 per corpus, as fixed in the note "Held-out set 2: step 4 analysis" before step 4 runs.
- Each step runs once on the sealed data. Nothing is re-run after results are seen; any problem gets a new dated
  note.

## Held-out set 2: gold run P1-H2-GOLD-20261123-1, results and findings (2026-11-23, facts only, after the run)
- Run: scripts/h2_gold_boxes.py --final, once (commit c36f7e5, uncommitted_changes: false; 127 s). Page numbers
  0-146, none at or above a document's page count. No rule was changed and nothing was re-run.
- Pages: 422 score-2 pages; 131 with several annotators (2: 110, 3: 21). Image vs PDF |aspect ratio difference|:
  median 0.0, 95th percentile 0.0003; 11 pages over 5% (0.107-1.515), all HR, 7 documents, none a 90-degree
  rotation. "No words in box": HR 1, Industrial 2, Pharmaceuticals 1 pages. Industrial pages without text
  (pdfplumber 66, Docling 70): no score-2 page falls on them.
- Questions with gold, certain-only (as run), primary / sensitivity, of HR 109, Industrial 81, Pharmaceuticals 96:
  pdfplumber 55/66, 52/61, 77/77; Docling 51/67, 45/56, 15/18. Primary drop rates: pdfplumber 0.495, 0.358, 0.198;
  Docling 0.532, 0.444, 0.844. Drop reasons (primary): almost all "not certain" (pdfplumber 98, Docling 170
  questions); "no words in box" 4 per parser; "not placed" Docling 2.
- Finding 1, high drops: 20-84% of questions lose gold under certain-only. The "not certain" pages are fuzzy
  placements (whole evidence fuzzy, or some pieces fuzzy); 3-4 per parser have exact pieces placed only nearest.
- Finding 2, parser lean: in Pharmaceuticals, 77 questions keep gold for pdfplumber and 15 for Docling. Docling's
  85 not-certain Pharmaceuticals pages have median alignment score 96.9 and median word coverage 1.00; they fail
  the certain rule on method (fuzzy), not on content. The box words are read from the PDF text layer, the source
  pdfplumber also extracts from.
- Finding 3, 11 HR pages: image and PDF page shapes differ by 10.7-151.5% (no correction, as fixed). They belong to
  11 questions; under certain-only 1 (pdfplumber) and 0 (Docling) keep gold (primary), 0 in both parsers.
- For reference, computed from the stored placements without re-running: the frozen drop rule named in the ViDoRe
  note (threshold 0.604, configs/gold_drop_rule.json, judge()) would keep, primary, pdfplumber 89/68/91 and
  Docling 90/62/85 questions; questions with gold in both parsers: certain-only HR 40, Industrial 40,
  Pharmaceuticals 15 (95); drop rule HR 85, Industrial 61, Pharmaceuticals 83 (229).
- Held-out 1, for comparison: gold per parser (p3_score.gold_questions), RQ1 on the questions scored by every
  setup (p4_analyse.question_matrix): 530 questions, 98 left out (91 lacking on pdfplumber, 7 on Docling).
- No fix is chosen in this note.

## Held-out set 2: gold rule amendment (2026-11-23, after gold counts, before any score)
- Primary gold: the frozen drop rule named in the committed ViDoRe note (threshold 0.604,
  configs/gold_drop_rule.json, P1 judge()), applied to the stored placements of P1-H2-GOLD-20261123-1 by
  scripts/h2_gold_droprule.py (--final, once; output data/gold/h2_spans_droprule_<parser>.jsonl). No new
  threshold, no re-placement. A page is placed if judge() keeps every piece; pages without placements (no words in
  box, parser page empty) are not placed; primary and sensitivity query rules as in the gold implementation note.
- Field use: gold rows are the pieces of placed pages only. Drop-rule primary: data/gold/h2_spans_droprule_<parser>.jsonl,
  rows with keep_primary true (the "certain" field equals keep_primary, so the P3 filter certain == True selects
  them). Drop-rule sensitivity: the same file, rows with keep_sensitivity and page_keep true. Certain-only primary:
  data/gold/h2_spans_<parser>.jsonl, rows with keep_primary true (its "certain" field is per page, not per query,
  and is not used alone). Every placed certain-only page is also placed under the drop rule, so the drop-rule
  sensitivity set holds every question of the three checks.
- Reason: certain-only was fixed for short answer-string gold (held-out 1). On box evidence it drops pages on
  method, not content (Docling Pharmaceuticals: 85 not-certain pages, median word coverage 1.00), and it leans
  towards pdfplumber (Pharmaceuticals primary: pdfplumber 77, Docling 15 questions).
- Certain-only stays as a pre-stated sensitivity check (data/gold/h2_spans_<parser>.jsonl) and is always reported
  next to the primary result.
- RQ1 uses the common set (p4_analyse.question_matrix: questions scored by every setup), as held-out 1 did:
  229 questions primary (HR 85, Industrial 61, Pharmaceuticals 83); 95 under certain-only (40, 40, 15).
- Extra check: the primary result without the 7 common-set questions on the 11 HR pages whose image and PDF shapes
  differ by more than 5% (data/heldout2/page_sizes.csv).
- Timing: the choice was made after seeing gold counts (note "gold run P1-H2-GOLD-20261123-1") but before any
  chunking, embedding or retrieval score on held-out 2.
- Pooled: the two sets now differ in gold source (P1 spans vs box text) and in gold rule (held-out 1 certain-only,
  held-out 2 drop rule). This is stated as a limitation, and per-set results are always shown.
- Amends the note "Held-out set 2: step 4 analysis": every held-out 2 result there (side by side, pooled, RQ2 per
  corpus) uses this primary gold, with certain-only reported as a sensitivity check and the 11-page exclusion as an
  extra check on the RQ1 primary result. The "Evidence source" bullet of the gold implementation note ("replaced
  by certain-only gold as for held-out 1, so both sets use the same gold standard") is superseded by this note.

## Held-out set 2: step 3 embedding on Kaggle (H2-KN02), design before running (2026-11-23)
- Embedder unchanged from held-out 1 (P3-P4-KN01-20261105-1): bge-m3, revision 5617a9f, float32, normalised,
  max length 8,192, batch 16, Kaggle T4; scripts/p3_embed.py as committed plus the option below.
- Texts: every unique chunk text (prefix + text) of the 26 primary setups (13 settings x 2 parsers,
  P4-FINAL-20261106-1_primary_setups.csv) on the 53 held_out_2 documents (step 2 runs P2-LOCAL-20261123-1 to -13),
  and every held_out_2 query (286). All queries are embedded, whatever their gold, so the vectors do not depend on
  the gold rule; the scorer later uses only the questions of each check (primary, sensitivity, certain-only).
- Code change, no change to any vector: p3_embed.py gains --questions <jsonl> (doc_id + question rows) to embed
  those questions instead of the gold-derived ones (src/eval/embed.question_texts reads spans_*.jsonl with
  certain == True only). Same text key and token count as question_texts; without the option the script is
  unchanged (checked 2026-11-23 in memory on tuning data, nothing written: the committed and the edited main() give
  identical question keys, texts and token counts, 849 questions, and identical chunk texts).
- Bundle H2-KD02 (scripts/h2_embed_bundle.py --final): the 1,378 chunk files, data/heldout2/questions.jsonl (doc id
  and question only; no gold, boxes or rule fields), and the vectors of those texts already in the local bge-m3 cache
  (part H2-KD02-cached), so only new texts are embedded and no key is held twice. Every file is checked by SHA-256 in
  the notebook against BUNDLE.json and this commit's split; any other document stops the notebook.
- Notebook notebooks/kaggle/h2-kn02.ipynb: the install cell is copied unchanged from the held-out 1 embedding
  notebook (p4-kn01.ipynb), plus the extra-pins cell copied from rob-kn01.ipynb and a fail-fast import cell. Run
  source H2-KN02, run record P3-H2-KN02-..., new part data/embeddings/bge-m3/H2-KN02-heldout2.*. It checks that every
  needed text has a vector and that no key is held twice, then zips the part, the run record and the pip freeze.
- Estimate: 92,923 unique chunk texts, 28.7 M tokens, about 2.4 h at the held-out-1 speed (3,337 tokens/s).
- Step 4, where it runs: scoring and analysis run on the laptop, as for held-out 1 (P3-FINAL-20261106-1 and
  P4-FINAL-20261106-1, machine laptop), with the imported vectors. scorer_v1 (src/eval/score.py) is unchanged; how
  the runner selects each check's gold (file and fields) is fixed in a step 4 note before any score.
- Runs once with --final; nothing is re-run after vectors are seen; a problem gets a new dated note.

## Paper draft tracking, clarification (2026-11-23)
- `paper/` is untracked (removed in 1030777) and ignored (`.gitignore`, `paper/`).
- The earlier ACL drafts are kept at tag paper-v1.2 (a636e0d) and paper-v1.1; the last tracked state is 76c5802.
- The IEEE draft is kept outside git (`Self_optimized_paper_draft/`, ignored).
- No study result, decision or frozen part changes.
- Commit 1030777 also appended a pointer to two earlier dated notes in place (spec_v1.2.md lines 462 and 702: the
  fixed-k erratum and the AQ judge-check note); only the pointer was added, no wording or decision changed. They are
  left as they are and disclosed here.

## Agent test 4: LLM comparison, design before running (2026-11-23)
Replaces the answer part of "Agent test 4 (scaled)" (2026-11-20); documents, questions, index (AT4-KN01) and budget
1,250 unchanged. A test of the tool, not a research claim; no study document is used. Both models run on the laptop.
- Models: Gemini gemini-3.5-flash-lite (paced as scripts/aq_run, 4.3 s; thinking off, or the model's lowest thinking
  level if off is not accepted; the setting sent is recorded) and qwen2.5:3b via Ollama (local, not paced; tag and
  digest recorded). Groq is left out: its free-tier daily token limit does not cover 300 contexts of about 1,250 tokens.
- Question id: qid = first 12 hex characters of SHA-256 of "pdf|question" from data/agent_test4/questions.csv.
- Step A (contexts): thorough mode, budget 1,250, retrieval only, no LLM call. Each question's retrieved context, the
  exact text placed in ANSWER_PROMPT, is appended as one JSON line to data/agent_test4/contexts.jsonl (qid, pdf, kind,
  question, gold, context, tokens read, chunk ids). A question that cannot get a context (its document failed to index,
  or retrieval fails) is appended as a step-A failure with the reason. On restart, qids already saved are skipped.
- Step B (answers): from contexts.jsonl only; starts only when every qid has a context or a recorded step-A failure.
  Same prompt (aq_run.ANSWER_PROMPT) built from the context and question only; the gold is never in the prompt.
  Temperature 0, max output tokens 256 for both models. Each result is appended as one complete JSON line to
  data/agent_test4/answers_<model>.jsonl, keyed by qid; on restart, qids already present are skipped, so a question
  with a valid answer is never asked again. Qwen runs only after step A has finished, in a process that does not load
  bge-m3 (memory).
- Errors in step B: quota and rate-limit errors stop the session without saving anything for that qid, so a restart
  asks it again. Any other error gets 3 tries with a fixed 30 s wait between them; the qid is then saved as a failure
  with the reason.
- Run records: one per session (each start or restart), with a continues field naming the previous session's record;
  no record is rewritten. Each holds start, end, machine, qids done and failures.
- Measures: token F1 per model (aq_run.token_f1), digital and scanned separately, document means first.
  Context-contained (gold inside the saved context) reported once, as it is the same for both models; answer-contained
  and "not found" per model. Paired document bootstrap of the F1 difference Gemini minus qwen2.5:3b (2,000 resamples,
  seed 42, 95% CI, two-sided p), per kind, Holm over the 2 kinds. Step-A failures, step-B failures (count and
  reasons) and time per answer (median, IQR) per model.
- Expectation, fixed before running: Gemini is expected to be best; the question is the size of the gap.
- Outputs: contexts.jsonl, answers_gemini-3.5-flash-lite.jsonl, answers_qwen2.5-3b.jsonl, llm_summary.json,
  llm_pairs.csv; the session run records of steps A and B.

## Agent test 4: LLM comparison, amendment before running (2026-11-23)
Adds to "Agent test 4: LLM comparison, design before running" (2026-11-23), before any full run; nothing else changes.
- Token counts: each answer line in answers_<model>.jsonl holds the counts from the model's own response, never
  estimates: Gemini input, output and thinking tokens from the usage metadata; Ollama prompt_eval_count (input) and
  eval_count (output). A count the response does not give is stored as null. llm_summary.json reports per model the
  total and the median per answer of each count, over answered qids, with the number of answers that carried it.
- Settings found in the 2-question test (runs/tests/test_at4llm_A-TEST-20261123-*): gemini-3.5-flash-lite refuses
  thinking off (thinking_budget 0, 400 INVALID_ARGUMENT), so its lowest level, thinking_level MINIMAL, is sent, as the
  design allows. Ollama is sent num_ctx 8,192 so its default window never cuts the context; input tokens are recorded.

## Held-out set 2: H2-KN02 imported (2026-11-23)
- Import: run P3-H2-KN02-20261123-1 (commit d92630f, uncommitted_changes: false; Kaggle T4, 7,899 s), unpacked to
  staging and copied without overwriting: part data/embeddings/bge-m3/H2-KN02-heldout2.*, the run record, and the
  pip freeze in data/external/kaggle_out/H2-KN02/.
- Embedder as held-out 1 (P3-P4-KN01-20261105-1): bge-m3 5617a9f, float32, normalised, max length 8,192, batch 16,
  cuda, share 1.0. The record lists exactly the 53 held_out_2 documents and the 13 settings x 2 parsers.
- Vectors: 93,209 keys, all unique, finite, norm 1.000: 92,923 chunk texts + 286 queries. Missing: 0. No key is
  shared with an existing part; no file was overwritten.
- Source field: the record has none; source H2-KN02 shows only in the run id, as in earlier records.
- Older parts, found at import: 23,950 keys are held in 2-5 of 7 parts (EXT-KN01-new, P3-KN01-full, P3-KN02-new,
  P3-KN03-grid, P3-KN04-prefix, P4-KN01-heldout, RQ5-KN01). 12,193 are identical; the rest differ by at most
  8.4e-5 (max absolute). load_cache keeps the copy in the last part by name. The held-out 2 vectors are not
  affected; nothing is changed or re-run.

## Held-out set 2: step 4 code, design before running (2026-11-23)
Implements the notes "Held-out set 2: step 4 analysis" and "gold rule amendment"; no analysis rule changes. scorer_v1
(src/eval/score.py) and scripts/p4_analyse.py are not changed.
- Tuning winner: docling/langchain_recursive_size256_overlap0_noprefix, fixed by P4-LOCAL-20261105-1 (scores
  P3-LOCAL-20261105-4, scope full, best single 0.802). P3-LOCAL-20261105-2 is only the original-grid run that
  p4_analyse's --original-run takes, as in held-out 1 (P4-FINAL-20261106-1); it is passed unchanged.
- scripts/p3_score.py (runner only) gains, with defaults that leave its output unchanged:
  --split <name> (every document of that split; refused without --final unless tuning), --gold-pattern (file name in
  data/gold with {parser}, default spans_{parser}.jsonl) and --gold-rows: certain (default, certain == True),
  keep_primary (keep_primary true) or sensitivity (keep_sensitivity and page_keep true). The run record lists the
  gold files actually read and, when not default, the pattern and rows. Inputs for held-out 2, run source H2:
  drop-rule primary h2_spans_droprule_{parser}.jsonl + certain; drop-rule sensitivity the same file + sensitivity;
  certain-only h2_spans_{parser}.jsonl + keep_primary. Settings: the 13 primary settings.
- p4_analyse.py runs on each of the three score runs as in held-out 1 (--original-run P3-LOCAL-20261105-2,
  --settings the 13 primary settings, --run-source H2).
- New scripts/h2_analyse.py, four steps; every step refuses held-out data without --final; --test writes to
  data/results/tests/ and runs/tests/. Run id P4-H2-<date>-n, one record per step.
  - side: reads the recorded primary scope of P4-FINAL-20261106-1 and of the held-out 2 P4 runs (run record summary
    and <run>_primary_setups.csv); nothing is recomputed. Per set: setups, documents, questions, the tuning winner
    and the held-out-1 best single (pdfplumber/method1_tree_T384_noprefix) with recall, rank and tied, the best single,
    oracle, gap [95% interval] and GO (lower end above 0).
  - exclusion: on the primary score run, the common set (question_matrix, 13 primary settings, hybrid, 1,250) with and
    without the questions that have an evidence page with |image/PDF aspect ratio - 1| > 0.05 in
    data/heldout2/page_sizes.csv (the gold-run formula); p4_analyse.analyse on each, each with a fresh seed-42 rng.
    The primary RQ1 interval is p4_analyse's (its primary scope); the exclusion step's own bootstrap serves only the
    with/without comparison.
  - pooled: per set the common set (held-out 1 P3-FINAL-20261106-1, held-out 2 primary); per document the split-half
    oracle (p4_analyse.split_half_oracle; one-question documents take the winner's value, as analyse does) minus the
    tuning winner; mean over all documents, equal weight; interval from 2,000 resamples, seed 42, resampling documents
    within each set; GO labelled secondary. This pooled gap (split-half oracle minus the tuning winner) is not the
    same quantity as the per-set RQ1 gap of p4_analyse (oracle minus the best single on that set); the two are
    reported separately and never compared as one number.
  - rq2: per parser and budget 750 / 1,250 / 2,000, as clarified below; measured size
    p3_size_by_source.measured_sizes; Spearman of size against mean recall (question means per document, then
    document means); for all held-out 2 and per corpus (from data/heldout2/queries.jsonl), 95% interval from 2,000
    document resamples, seed 42; resamples where Spearman is undefined (equal recall for every setup) are counted
    and left out of the interval. Run on the primary run; certain-only reported as the sensitivity check.
- Tests on tuning documents only (runs/tests/, data/results/tests/): p3_score without the new options gives the same
  scores as the committed script; tuning gold with the three --gold-rows (fields copied from certain) gives the
  same scores; every h2_analyse step runs on tuning test runs.
- Clarification (2026-11-24, before any held-out 2 score): RQ2 uses the tuning RQ2 unit
  (robust_no_indian.size_rows): per parser and budget, Spearman over that parser's 13 primary setups, on the common
  set of that parser's setups at each budget, sizes measured on the 1,250 common set, no fits_750 filter. Verdict on
  all held-out 2 only: negative for every parser and budget (6 Spearmans < 0). Per corpus is also per parser and
  descriptive only. This replaces the reading "one Spearman over the 26 setups" of the analysis note.

## Held-out set 2: step 4 results (2026-11-24, facts only, after the run)
- Runs, once each, commit 38bac40: scores P3-H2-20261124-1 (drop-rule primary), -2 (drop-rule sensitivity), -3
  (certain-only); p4_analyse P4-H2-20261124-1 to -3; h2_analyse side -4, exclusion -5, pooled -6, rq2 -7. Nothing
  was re-run.
- RQ1, primary scope (hybrid, Recall@1,250; best single / split-half oracle / gap [95% interval]):
  held-out 1 (17 docs, 530 q): pdfplumber/method1_tree_T384 0.772 / 0.765 / -0.007 [-0.045, 0.023], NO-GO;
  H2 primary (52, 229): docling/method1_tree_T256 0.836 / 0.792 / -0.045 [-0.096, 0.002], NO-GO;
  H2 sensitivity (52, 240): docling/method1_tree_T256 0.838 / 0.789 / -0.049 [-0.101, -0.001], NO-GO;
  H2 certain-only (29, 95): docling/langchain_recursive_256 0.916 / 0.895 / -0.021 [-0.058, 0.018], NO-GO.
  In every set the oracle is below the best single. The sensitivity interval lies entirely below 0.
- Tuning winner (docling/langchain_recursive_256), applied unchanged: held-out 1 0.715, rank 20 of 26; held-out 2
  0.828 rank 2 (primary), 0.826 rank 3 (sensitivity), 0.916 rank 1 (certain-only); tied with the best in all.
- Exclusion (primary, the step's own bootstrap, for the with/without comparison only): all 229 q -0.042
  [-0.093, 0.006]; without the 7 questions on the 11 HR pages (222 q) -0.053 [-0.105, -0.005]; NO-GO in both.
- Pooled (secondary; split-half oracle minus the tuning winner, not the per-set p4_analyse gap): 69 documents
  (17 + 52), 759 questions, -0.014 [-0.059, 0.030], NO-GO. Interval width 0.089, wider than held-out 1 alone
  (0.068): pooling did not narrow the RQ1 interval.
- RQ2 (per parser and budget, 13 setups; Spearman [95% interval]), primary: docling 750 -0.885 [-0.929, -0.313],
  1,250 -0.830 [-0.901, -0.412], 2,000 -0.148 [-0.648, 0.495]; pdfplumber -0.714 [-0.863, -0.121], -0.599
  [-0.841, 0.033], -0.231 [-0.731, 0.533]. Sensitivity: docling -0.885, -0.764, -0.352; pdfplumber -0.665,
  -0.516, -0.225. Certain-only: docling -0.813, -0.582, -0.632; pdfplumber -0.681, -0.484, -0.055. Verdict:
  negative at every parser and budget in all three runs (holds). The correlation fades at 2,000: 5 of the 6
  intervals there include 0.
- Per corpus (descriptive only): at 2,000, HR and Industrial turn positive on both parsers (primary);
  Pharmaceuticals is negative at every budget on both parsers.
- Dropped documents (no question in the common set): primary and sensitivity 1 (Pharmaceuticals); certain-only
  23 (HR 2, Industrial 4, Pharmaceuticals 17). Primary common set leaves out 27 questions (lacking on Docling 19,
  pdfplumber 8).

## Agent test 4: 200 qwen2.5:3b answers without a session record (2026-11-24, facts only, found after the run)
- Lines 1-200 of data/agent_test4/answers_qwen2.5-3b.jsonl (150 scanned, 50 digital; 67 PDFs) have no session
  record. Lines 201-300 are A-LOCAL-20261123-3 (skipped_already_saved 200, continues null). Nothing was re-run.
- Cause: answers() writes its record only after the loop and catches only RateLimit; the first qwen session was
  stopped at 19:28:12 IST (in-flight request cancelled, Ollama log), so its lines stayed and no record was written.
  What stopped it is not known (shell history has no timestamps).
- Time span (Ollama journal, IST): 200 successful /api/generate calls 17:54:40-19:27:47, between the Gemini session
  A-LOCAL-20261123-2 (ended 17:50:41) and A-LOCAL-20261123-3 (started 19:29:25).
- At 19:05:52 the kernel OOM killer killed Ollama's llama-server; the call returned 500, Ollama restarted, and the
  retry succeeded (line 156, tries 2).
- Evidence for the lines: per-call durations in the Ollama log match answer_seconds in file order (median
  difference 0.014 s; 197 of 200 within 1 s); the only weights loaded were blob sha256:5ee4f07c..., which the
  qwen2.5:3b manifest (config digest 357c53fb..., as recorded in A-LOCAL-20261123-3) names; every line has model
  qwen2.5:3b and settings temperature 0, num_predict 256, num_ctx 8192. Code: HEAD daa5c5d throughout;
  A-LOCAL-20261123-2 and -3 both record daa5c5d with uncommitted_changes false; the answering code is unchanged
  up to 1d82b1e (summary only).
- Missing: session start/end, qids_done and failures from the code; per-line timestamps, session ids and model
  digests; proof of a clean working tree during the span. Lines 50 and 51 differ from the log by 23.3 s and 8.9 s
  (the log shows 1m0s and 2m0s); unexplained.
- The answers are kept, with this disclosure. The code is not changed. The LLM comparison of agent test 4 is
  reference only and not reported in paper 1 (decision 2026-11-24).

## Agent test 4: Gemini answer times include the pacing wait (2026-11-24, facts only, found after the run)
- answer_with_retries (src/agent/test4_llm.py) starts its timer before caller(prompt); GeminiCaller.__call__ first
  sleeps until 4.286 s after the previous call's start (the aq_run pacing), so each Gemini answer_seconds holds that
  wait as well as the model call. Qwen is not paced; its times are call times only.
- Gemini, A-LOCAL-20261123-2: 300 answers in 1,607 s of session time (11:53:54-12:20:41 UTC); answer_seconds sum
  1,534.5 s, median 4.617 [IQR 3.793, 6.455]. The wait cannot be separated from the call afterwards.
- So the Gemini times in llm_summary.json are time per paced answer, not model latency, and are not comparable with
  the qwen2.5:3b times (median 27.952). F1, contained, not found and token counts are not affected.
- The code is not changed and nothing is re-run; the LLM comparison is reference only, not in paper 1.

## paper-v1.3 lock (2026-11-24)

Reporting only: no result, decision or frozen part (scorer_v1, chunker versions, spec decisions) changes; nothing is
re-run. The IEEE paper's generator (paper_ieee/scripts/make_artifacts.py, based on the paper-v1.2 generator) reads
inputs made after the tag paper-v1.2, so they get their own checksum file.
- New inputs, checksum file `docs/paper_checksums_v1.3.txt` (SHA-256, 12 files): held-out 2
  (runs/P4-H2-20261124-1, -2, -3, -5 records; data/results/p4/P4-H2-20261124-1, -2, -3 `_primary_setups.csv`;
  data/results/h2/P4-H2-20261124-5_exclusion.csv, P4-H2-20261124-6_pooled.csv, P4-H2-20261124-7_rq2.csv; the two
  -5 files added the same day for the HR-page check macros), extension
  (data/results/ext/P4-EXT-20261119-2_rq1.csv) and second embedder (data/results/rob/P4-ROB-20261120-1_rq1.csv).
  `docs/paper_checksums.txt` is unchanged. The generator fails on any input missing from, or differing from, its
  checksum file: paper-v1.2 inputs against `docs/paper_checksums.txt` as tagged, the new inputs against the v1.3 file.
- Two inputs are read from the tag with `git show paper-v1.2:<path>` and checked against the tagged checksums:
  `paper/data/manual_facts.csv` (removed from the tree on 2026-11-20) and `pdfs/split.csv` (53 held-out 2 rows added
  since the tag; the paper-v1.2 numbers use the tagged rows).
- Code check narrowed: the paper-v1.2 generator required all of `src/`, `scripts/p4_analyse.py` and
  `scripts/aq_run.py` to equal the tag. It now checks the 7 files whose constants it imports (src/chunk/base.py,
  src/chunk/chunkers.py, src/eval/stats.py, scripts/p4_analyse.py, scripts/aq_run.py, scripts/golden_check.py,
  scripts/p3_fixedk.py) and allows additions only: no line may be removed or changed since the tag. Reason: after the
  tag, `src/` gained new chunkers (extension, agent) and new modules; these additions do not change any frozen
  constant (chunk limits, prefix cap, resamples, level, splits, budgets), but the whole-`src/` check refused them.

Fig. rq3 (2026-11-25): descriptive re-aggregation of locked per-question scores over the fixed-k question set (88,200 rows;
2 qasper_2001_09899 questions without fixed-k rows dropped); no test, display only.

## RQ2 on tuning is descriptive (disclosure, 2026-11-25)

RQ2 on tuning was defined after the tuning scores (2026-11-12) and is descriptive (per source, all in-scope settings, no
test); the confirmatory RQ2 rule (13 primary setups, intervals, every rho negative) was fixed before held-out set 2 and is
tested only there.


## Planned RQ1 at budgets 750 and 2,000: not run (2026-11-25)
- "Held-out evaluation plan" (2026-11-05) lists RQ1 at budgets 750 and 2,000 as secondary. It was not run: every P4
  run record that names a budget names 1,250. The scores at 750 and 2,000 exist (RQ2 uses them). No RQ1 claim is made
  at these budgets. Reporting only; nothing is run now.

## "Gap captured" and "Cost ratio" of the agent: not computed (2026-11-25)
- Spec v1.1 ("Main numbers") plans gap captured = (agent - best single) / (oracle - best single) and cost ratio. Both
  need an agent that chooses per document. RQ1 is NO-GO and no such agent was built, so neither is computed.

## Page and langchain_default as reference loss: not reported for RQ1 (2026-11-25)
- The plan (2026-11-05) names langchain_default and page on both parsers as reference only. Their held-out recalls are
  in P4-FINAL-20261106-1_full_setups.csv, but no reference loss was reported for RQ1. RQ5(b) compares
  langchain_default with the tuned LangChain size; page is in no reported comparison.

## LlamaParse comparison: dropped (2026-11-25)
- Spec v1 plans LlamaParse as a paid comparison parser. Extractions were made (P1-LOCAL-20261028-*, 1,711 credits), but
  it was never chunked or scored. It is not a backup parser of the study or the tool; no claim is made about it.

## Backup embedders (Cohere API, Qwen3-Embedding-0.6B): not run (2026-11-25)
- Spec v1 names them as backup embedders. Neither was used for retrieval. Qwen3-Embedding-0.6B is used only inside
  the semantic chunker. The second embedder is nomic-embed-text-v1.5 (2026-11-19).

## Hit@B, Full@B, Hit@5 and Hit@10: computed, not analysed (2026-11-25)
- Spec v1 plans them. scorer_v1 writes them to the score files (hit, full, hit5, hit10), but no analysis or claim uses
  them. RQ3 uses Recall@5, Recall@10, Hit@1, MRR and Recall@4,000.

## Sarvam as an answer-provider fallback: not built (2026-11-25)
- Spec v1 names Gemini Flash-Lite, then Sarvam, then Groq. src/agent/providers.py has Gemini and Groq adapters (and
  Ollama for agent test 4); there is no Sarvam adapter.

## Patram-Bench backup dataset: not used (2026-11-25)
- The backup named in "Backup dataset" (2026-11-03) was never used; no spec entry for its use was written.

## Erratum (2026-11-25): best size of held-out CUAD
- "Size curve by source" (2026-11-12) says "best sizes up to 699 at 2,000 on pdfplumber". The CSV
  (size_by_source_summary_P3-FINAL-20261106-1.csv) gives 699 at 750, 543 at 1,250 and 685 at 2,000. A transcription
  error in the note; the correlations and the conclusion are unchanged. The earlier line stays as written.

## paper-v1.3 lock, extended (2026-11-25)
Adds to "paper-v1.3 lock" (2026-11-24); reporting only, no result or decision changes, nothing is re-run.
- Five more result inputs, tracked since before tag paper-v1.3.1 and unchanged since, are added to
  `docs/paper_checksums_v1.3.txt`: data/results/p3/budget_sweep_tuning_tests.csv, budget_sweep_tuning_crossover.csv,
  data/results/ext/P4-EXT-20261119-2_versus_reference.csv, data/results/ext/diagnostics/rules_summary.csv and
  data/results/rob/P4-ROB-20261120-1_rq3.csv.
- Also added, for the timeline table only: the run records P1-LOCAL-20261122-1, P1-H2-KN01-20261122-1,
  P1-H2-GOLD-20261123-1, P1-H2-DROPRULE-20261123-1, P3-H2-20261124-1 and P3-SWEEP-20261118-1.
- The held-out 2 score file data/results/p3/P3-H2-20261124-1.csv.gz is git-ignored. The generator accepts it only if
  its SHA-256 equals the input hash recorded in runs/P4-H2-20261124-1.json, which is in the checksum file. It is used
  only to count questions per document and per parser.

## Held-out set 2 result files tracked (2026-11-25)
- The held-out 2 score files (data/results/p3/P3-H2-20261124-1, -2, -3) and result tables (data/results/p4/P4-H2-20261124-*,
  data/results/h2/) are no longer git-ignored. Their columns hold document ids, query ids, setup names, scores and
  statistics only; no document text, page image, question or answer. No file is changed.
- P3-H2-20261124-1.csv.gz is added to `docs/paper_checksums_v1.3.txt`. The check against the hash in
  runs/P4-H2-20261124-1.json ("paper-v1.3 lock, extended") stays. The statement there that it is git-ignored no longer holds.

## Second held-out run without the Indian documents (disclosure, 2026-11-25)
- "Robustness without the Indian documents, held-out" (2026-11-14) names P4-FINAL-NOINDIAN-20261114-1. A second run,
  P4-FINAL-NOINDIAN-20261114-2, was made about two minutes later (12:54 UTC, uncommitted_changes true, as -1); no note
  named it. Its _p4.csv is byte-identical to that of -1. It is kept; no result changes.
- The 2026-11-14 reproduction check also repeated the held-out gold-drop and size-by-source reports with --final.

## paper-v1.3 lock: one more input (2026-11-25)
- runs/P1-RQ5-KN01-20261109-3.json (RQ5(a) headings variant) is added to `docs/paper_checksums_v1.3.txt`: it records the
  Docling default table mode (ACCURATE), which the default variant's record does not list. No result changes.

## Note (26 Nov 2026)
pdfs/split.csv: the hash in docs/paper_checksums.txt:86 (added 14 Nov, c62c7a9) is of version 9c453c8. On 20 Nov (639eb33) 53 rows for held-out set 2 (ViDoRe V3) were appended; the 66 earlier rows are byte-identical and no document changed split. The new hash goes in docs/paper_checksums_v1.4.txt.

## Agent test 4, run 2 (specified 26 Nov, before running)
The tool's default chunker is LangChain recursive 256 (src/agent/pipeline.py:18-21), but test 4 (20-23 Nov) indexed with method1_tree_T384. Run 2 repeats test 4 with the default chunker: same 100 documents, the saved thorough-mode Docling extractions (no new parsing), same 300 questions, hybrid retrieval at 1,250 tokens, same Gemini model and 4.3 s pacing, same measures (gold contained, token F1, answer contained, not found, time and peak memory per step). qwen2.5:3b is not re-run. Both runs are reported; neither replaces the other. Test 4 ran in thorough mode only, so the fast-mode parser switch is not evaluated.

Note (26 Nov 2026): test4.py took the agent's default chunker, which changed from method1_tree_T384 to LangChain recursive 256 on 24 Nov; run 1 (20-23 Nov) used method1_tree_T384, and the new --chunker default pins it there.

Note (27 Nov 2026): the second full attempt of AT4 run 2 (into data/agent_test4/run2_cache) failed in the same way, because the import fix had not been applied; it has no run record and made no Gemini calls. Run 2 is re-run into a fresh cache root, data/agent_test4/run2_cache_c. The indexes of both failed attempts are not used.

Note (7 Dec 2026): AT4 run 2 is complete (records A-LOCAL-20261127-1 to -3 and A-LOCAL-20261207-1). The answer step stopped at 180 of 300 on 27 Nov on Gemini's per-minute limit and was continued on 7 Dec with the same model name and settings; the 10-day gap is disclosed because a hosted model can change behind the same name. Runs 1 and 2 are compared descriptively; no test was specified.

Note (7 Dec 2026): run 1's output files were not hashed when written (run records list output paths only). contexts.jsonl and batch_questions.csv match hashes recorded in later run records; the two answer files could be checked only by file dates (no change after 23 Nov). All are locked in docs/paper_checksums_v1.4.txt from 7 Dec.

RQ6 test, agent run 3 (specified 7 Dec 2026, before any code or run). Added after pre-registration, so post hoc in status, though fixed before running. Question: does the tool built from the RQ1-RQ5 findings retrieve and answer better than a library-defaults setup on unseen PDFs of different kinds? Its results never change the agent's default setup (LangChain recursive 256, fixed by the tuning rule).
Data (unseen documents only). (A) MMLongBench-Doc (data licence CC BY-NC 4.0, research use only; PDFs referred to by dataset ID and not redistributed). Drop the 5 documents that overlap our sets (2021-Apple-Catalog.pdf, AMAZON_2017_10K.pdf, e79deb02a0c0e87511080836c5d4347b.pdf, mi_phone.pdf, nova_y70.pdf) and their questions. Retry the 2 failed downloads once; if they still fail, drop them and report it. Keep questions whose evidence sources are only text and/or table, plus all "Not answerable" questions. (B) Mixed PDFs: 50 contracts drawn with seed 42 from the CUAD contracts never used in this project; in each, 30% of pages (rounded up, at least one), chosen with seed 42, are replaced by images with no text layer; 3 questions per contract by the agent test 4 sampling rule. Both question lists are frozen and hashed before any run.
Setups. (1) The tool in fast mode: pdfplumber, the whole document to Docling with OCR if any page has no text layer; LangChain recursive 256, overlap 0; hybrid BM25 + bge-m3 (RRF k=60); 1,250 bge-m3 tokens of context. (2) Defaults baseline: pdfplumber only, no scan check; LangChain's default recursive splitter settings; everything else as (1), including the same 1,250-token budget. (3) Top-ranked chunkers: the best size of each of the top 3 chunker families on the locked tuning ranking (pdfplumber, hybrid Recall@1,250), LangChain recursive excluded; the list is added to this note before the run; everything else as (1).
Measures. Retrieval, all setups, no API calls: main = evidence-page hit (the 1,250-token context contains text from at least one annotated evidence page; answerable questions only); check = answer found word for word (after case and whitespace normalisation) in the context, on questions whose answer appears in the document's extraction; mixed PDFs = gold contained in the context; tokens read. Answers, setups 1 and 2 only, Gemini with the agent test 4 model, prompt, settings and pacing: token F1, answer contained, "not found" rate; on unanswerable questions, the share answered "not found". Switch: share of documents sent to Docling, per kind. Time and peak RAM per step.
Analysis. Tool minus baseline, per kind and measure: document bootstrap with 2,000 resamples, seed 42, two-sided, Holm across these comparisons. Top-ranked chunkers are reported descriptively only.
Records. Every run record stores a SHA-256 for each output file. Failures are reported and never re-run silently. Answer sessions stopped by rate limits are continued and linked by "continues".

Clarification before any code (7 Dec 2026), RQ6 test: (a) 'Text' means the plain-text evidence source only; 'Generalized-text (Layout)' is excluded (52 questions), because the tool reads extracted text only. (b) evidence_pages are 1-based; the 2 kept questions listed as page [0] are left out of the evidence-page hit only and kept for the other measures. (c) The CUAD draw excludes the catalog, pdfs/split.csv and pdfs/agent_test4_picks.csv (434 eligible), because otherwise seed 42 redraws the agent test 4 contracts. (d) Setup 3 list (pdfplumber, hybrid Recall@1,250, best setting per family, LangChain recursive excluded): method1_tree_T256_noprefix (0.7947), recursive_size256_overlap64_noprefix (0.7871), fixed_token_size256_overlap0_noprefix (0.7783). (e) The 2 MMLongBench documents that failed download twice on size are dropped (mi_phone, dr-vorapptchapter1…_95), as are the 5 overlapping documents: 126 documents and 518 questions (287 text/table, 231 Not answerable), with the layout exclusion in (a) already applied; 518 is the final count. (f) The pages of the read context are stored with each context so the evidence-page hit counts a partly read last chunk.

Clarification before any run (7 Dec 2026), RQ6 test: (g) word-for-word eligibility is fixed at freeze time from the pdfplumber extraction of each original MMLongBench PDF, the same list for every setup, stored in the frozen manifest; mixed-CUAD gold is located in the original contract before rasterising, and questions whose answer lies on a replaced page are kept, since they test the scan check. (h) Holm is applied over these 10 tool-minus-baseline comparisons: MMLongBench evidence-page hit; MMLongBench word-for-word; MMLongBench token F1; MMLongBench answer contained; MMLongBench "not found" rate (answerable questions); MMLongBench share answered "not found" (Not answerable questions); mixed CUAD gold contained; mixed CUAD token F1; mixed CUAD answer contained; mixed CUAD "not found" rate.

Clarification before any run (7 Dec 2026), RQ6 test: (i) the first freeze attempt stopped before writing the question lists, the manifest or a run record (the 50 mixed PDFs it had already built in data/rq6/mixed/ are set aside, not used), because one drawn CUAD contract (cuad_energyxxiltd_05_08_2015_ex_10_13_transportation_agreement) is byte-identical to a PDF already used (ohr_law_energyxxiltd_05_08_2015_ex_10_13_transportation_agreement, OHR-Bench, held-out split); OHR-Bench reuses CUAD contracts, and CUAD holds duplicate files under different names. The CUAD pool therefore also excludes contracts identical by SHA-256 to any used PDF (429 eligible, not 434; the 5 left out match 4 OHR-Bench catalog documents and 1 agent test 4 pick), and the 50 contracts are drawn with seed 42 from that pool.

Clarification before any run (7 Dec 2026), RQ6 test: (j) The evidence-page hit is computed on 282 answerable MMLongBench questions, not 285: besides the 2 questions listed as page [0] (note b), 3 questions have no evidence pages at all (2305.14160v4.pdf, 52b3137455e7ca4df65021a200aef724.pdf, a5879805d70c854ea4361e43a84e3bb2.pdf) and cannot be scored on this measure; all 5 stay in the other measures. (k) Freeze counts (run record A-LOCAL-20261207-2): MMLongBench 126 documents, 518 questions, 112 word-for-word eligible; mixed CUAD 50 contracts, 150 questions, 269 of 822 pages replaced (per contract minimum 1, median 3, maximum 22; one contract already had pages without a text layer before replacement); gold located in the original on a replaced page for 70 questions, only on image-free pages for 45, and not located for 35 (scored, but not attributable to a page type). (l) Descriptive only, outside the Holm family: mixed-CUAD results are also reported separately for the 70 replaced-page and the 45 image-free-page questions.

Clarification before any run (7 Dec 2026), RQ6 test: (m) bootstrap p-values are computed exactly as in RQ1-RQ5: two-sided, p = min(1, 2 min(P(d <= 0), P(d >= 0))) over the B = 2,000 document resamples; a p of 0 means below the resolution of the bootstrap and is reported with the paper's display rule (below 2/B times the number of comparisons for Holm-adjusted values); Holm is applied to the unrounded values. (n) The --limit trial picks questions so that every measure is exercised; trial outputs go to data/rq6/trial2/ and runs/tests/ only.

Amendment before any scoring run (7 Dec 2026), RQ6 test: answer models and the Kaggle run.
(o) Main answers stay as specified: Gemini (the agent test 4 model, prompt, settings and 4.3 s pacing) for setups 1 and 2; these feed the 10 Holm comparisons in (h). Several Gemini API keys may be used in turn when one reaches its daily limit; each answer records the key entry used (an alias, never the key).
(p) Second answer model: Claude Haiku 5.5 (claude-haiku-5-5) through the Message Batches API; no temperature is sent (the API accepts only the default sampling settings for this model, so Haiku answers are not deterministic); at most 256 output tokens; thinking off ({type: disabled}, the lowest setting the API allows, which it accepts only at effort low to high; sent at effort low; both recorded); the same answer prompt. Haiku answers: all 5 RQ6 setups (668 questions each); the RQ4 tuning questions (179 questions in 7 setups, 1,253 answers) on their RQ4 contexts, which RQ4 did not save: they are rebuilt from the RQ4 chunks and embedding cache exactly as scripts/aq_run.py retrieves them, locked by SHA-256 in a run record before any Haiku call (the held-out and scanned RQ4 questions are not answered, as their documents are sealed); agent test 4 runs 1 and 2 (600 questions) on their locked contexts. All Haiku requests go in one batch, whose batch ID is stored in the run record; errored requests are listed and re-sent once in a second batch, never silently. Haiku results are a robustness check: the same tool-minus-baseline comparisons with bootstrap intervals, outside the Holm family; the setup 3 chunkers, RQ4 and test 4 are reported descriptively. Haiku results never replace a Gemini result or change the agent's default.
(q) Stages index, contexts, measures, answers and analyse run in one Kaggle notebook (A-RQ6-KN01, GPU T4x2, internet on), each stage resumable from saved outputs. The code is the commit named in the run records; every input PDF is checked against the frozen manifest hashes before use; MMLongBench PDFs are kept in a private Kaggle dataset; API keys are read from Kaggle Secrets.

Clarification before any run (7 Dec 2026), RQ6 test: (r) the next --limit trial writes to data/rq6/trial3/ (fresh), so the Gemini answers with key aliases run live once; data/rq6/trial/ and trial2/ are kept as written. (s) RQ4 saved no contexts, only each answer's context token count: the Haiku RQ4 contexts are rebuilt as scripts/aq_run.py retrieves them, only after RQ4's sample and answers files match their SHA-256 in docs/paper_checksums.txt, and are written only if every rebuilt context has an RQ4 answer with the same token count; any difference stops the build.

Clarification before any run (7 Dec 2026), RQ6 test: (t) the Haiku RQ4 re-answer in (p) also covers RQ4's held-out set 1 (114 questions in the same 7 setups, 798 answers; with the 179 tuning questions, 2,051 RQ4 answers), replacing the tuning-only rule in (p). The pre-registered RQ1 analysis on held-out set 1 was completed on 6 Nov 2026 (P3-FINAL-20261106-1), and RQ4 answered its sample then; this is a post hoc robustness re-answer that changes no locked result: no held-out set 1 result is changed or recomputed (RQ4's Recall@1,250 for the Spearman correlation is read from its locked results). Only the held-out set 1 files RQ4 used are read: the extractions, chunks and embedding rows of the 7 RQ4 setups for those documents (of the embedding cache, every part's key list of text hashes is read to find the rows; only parts holding needed rows are loaded). The checks of (s) apply to both sets: RQ4's sample and answers files must match their SHA-256 in docs/paper_checksums.txt, each set's documents must be in their split, and every rebuilt context must have exactly one RQ4 answer with the same token count; any difference stops the build and nothing is written. Haiku RQ4 results are reported per set, descriptively, outside the Holm family.

Clarification before any scoring run (7 Dec 2026), RQ6 test: (u) The Haiku trial (batch msgbatch_017aqNKZbJxgrCbr9Q3rvoaT) showed 12 of 14 RQ4 answers stopped at the 256-token cap, mid-sentence. Haiku's cap is raised to 1,024 output tokens; the answer prompt is unchanged and identical for both models; Gemini keeps 256 as in agent test 4 and RQ4. Not found is detected for both models by the same rule (the answer starts with 'not found'); no other wording is counted. Haiku often declines in other words, so its not-found rate under this rule understates its refusals; this is reported, not corrected.

Clarification before any scoring run (7 Dec 2026), RQ6 test: (v) Gemini answers now also store the model's finish reason, so answers stopped at the 256-token cap can be counted exactly; this changes no answer, prompt or setting. Agent test 4 did not store finish reasons; by token count, none of its 600 Gemini answers reached 256 tokens (longest 252).

Amendment before any scoring run (8 Dec 2026), RQ6 test: (w) the run is split, and its failure paths are closed; no setup, measure, prompt, model setting or comparison changes. Replaces the single notebook of (q).
- Split. The Kaggle notebook A-RQ6-KN01 runs only index and contexts, then zips the contexts files and their run records (never data/rq6/cache). The laptop runs measures, the Gemini answers, the Haiku steps and analyse, in tmux. If a Kaggle session stops, index and contexts are run again from the start in a new session; a stopped session's zip is kept as downloaded, not unpacked into runs/.
- Failures stop. index and contexts exit with an error on any document or question failure, after writing their run record; nothing after them runs. A Gemini answer session stopped by a rate limit or by the daily quota of every key exits with an error, after its record (status stopped); the next session continues it, linked by continues.
- Completeness. measures, analyse and haiku submit refuse to start, writing nothing, unless every frozen qid has exactly one context line (a context or a recorded failure) in each of the 5 setups, and analyse also unless every qid with a context has exactly one answer line (an answer or a recorded failure) in setups 1 and 2. Holm runs over exactly the 10 comparisons of (h); if any has no paired questions, analyse refuses.
- Haiku batch. haiku submit saves a "submitting" state before sending and never sends when a submitted or submitting batch exists; after a stop while sending, the account's batches created since are searched, and the batch is taken only when exactly one holds the same number of requests (otherwise it stops for a person to check). The retry batch follows the same rule. haiku wait never saves a custom_id that already has a line.
- Records. Run ids carry the machine: A-KAGGLE-<date>-n on Kaggle, A-LOCAL-<date>-n on the laptop (test records A-KAGGLETEST and A-TEST). contexts and answer sessions write their run record at the start (status running) and complete it at the end (status finished or stopped), so a killed session still has one; only that session's own running record is rewritten. On resume, a half-written last line (no newline) is cut off, kept in <file>.dropped and named in the new session's record, never dropped silently. The index record also lists the Docling model weights found on the machine (Hugging Face snapshot revisions, the OCR model files), each file with its SHA-256; the Kaggle check also compares langchain-text-splitters (1.1.3) and pdfminer.six (20260107) with the laptop.
- Results are never overwritten: measures, analyse and haiku summary write files named by their run id (e.g. <run id>_analysis.json), and haiku summary writes a run record.
- Reported in addition: note (l) is computed in analyse (mixed CUAD per page type, replaced-page and image-free-page questions: document means of every setup and tool minus baseline with bootstrap intervals, descriptive, outside Holm); recorded context and answer failures per setup are counted in analysis.json, and Haiku answer failures per answers file in the Haiku summary.

## Clarification: RQ1 budget and uncited run records (2026-12-08, reporting only)
- RQ1 was analysed at 1,250 tokens only. This sharpens "Planned RQ1 at budgets 750 and 2,000: not run" (2026-11-25):
  P4-EXT-20261119-3 lists all three budgets in its record (budgets [1250, 750, 2000]), but its RQ1 table
  (data/results/ext/P4-EXT-20261119-3_rq1.csv) is at 1,250 only. The other budgets feed its descriptive
  versus-reference rows. No RQ1 claim is made at 750 or 2,000.
- Run records used but not cited by ID so far; nothing is re-run and no result changes:
  - P4-EXT-20261119-3: re-run of the extension analysis at commit 4f186b6 with no uncommitted changes. Its five
    output CSVs are byte-identical to those of P4-EXT-20261119-2, which ran with uncommitted changes and is the one
    reported.
  - P4-H2-20261124-6: h2_analyse, pooled held-out 1 + held-out 2 gap (data/results/h2/P4-H2-20261124-6_pooled*.csv),
    the "Pooled (secondary)" result.
  - P4-H2-20261124-7: h2_analyse, RQ2 on held-out 2 per parser and budget (data/results/h2/P4-H2-20261124-7_rq2.csv).
  - A-LOCAL-20261207-3: the Haiku RQ4 contexts rebuilt by notes (s) and (t) of the RQ6 test, at commit 68f8639 with
    no uncommitted changes. The first build ran before the commit and has the same ID. It is kept as
    runs/tests/test_haiku_rq4contexts_uncommitted_A-LOCAL-20261207-3.json, and its output is identical.

## Post hoc Monte Carlo sensitivity check (8 Dec 2026), RQ1
The code review found that p4_analyse.py shares one random generator across scopes and breaks oracle ties
alphabetically. This check re-computes, from the locked score files only, the RQ1 gap, its 95% interval, the number of
tied setups and the GO/NO-GO verdict for every reported RQ1 scope (held-out sets 1 and 2, tuning, sensitivity and
exclusion analyses), with (a) a separate generator per scope, (b) 20 seeds per scope, (c) oracle ties broken at random
instead of alphabetically. It reports the spread over seeds (minimum, median, maximum of the gap and both interval
ends, and how often the upper end is below 0). It is a disclosure; the locked results stay the reported results.

## Clean re-runs of six records with uncommitted changes (8 Dec 2026), reporting only
- Why: six run records behind numbers in the paper record uncommitted_changes: true and had no clean reproduction.
  Each is re-run once at commit 4d6a81b, in a git worktree outside the repo, with new run IDs and new output paths;
  no original is changed. All six new records say uncommitted_changes: false. Chunks, extractions and gold are read
  from the main tree. Each re-run loads only the embedding-cache parts that existed when its original ran (23,950
  keys occur in more than one part; the part loaded last wins). The two --final runs (RQ5S, held-out without
  Indian) only re-read their locked inputs and were run at the author's explicit request.
- Floor test: its 2026-11-05 settings method1_tree_T{512,1024}_prefix are now *_prefix_v11 (method 1 v1.2); the
  re-run scores those folders and is compared after mapping the names back and sorting rows. scorer_v1-dev and
  scorer_v1 differ only in the version string (836c02c..448173c).
- Budget sweep: p3_budget_sweep writes fixed file names and refuses to overwrite. Three of its outputs
  (budget_sweep_tuning_means.csv, _tests.csv, _crossover.csv) are tracked in git, so the worktree held them and the
  first attempt stopped with FileExistsError before writing anything. The re-run used a sparse checkout that left out
  only those three files (everything else checked out at 4d6a81b). It ran on CPU (5,786 s).

| Original | Clean re-run | Compared | Result |
|---|---|---|---|
| P3-LOCAL-20261105-1 (floor scores) | P3-FLOOR-20261208-1 | values, names mapped | IDENTICAL |
| runs/tests/test_p3_sanity_floor_damage.txt | p3_sanity on P3-FLOOR-20261208-1 | bytes | IDENTICAL |
| P3-RQ5D-20261110-1 | P3-RQ5D-20261208-1 | decompressed bytes | IDENTICAL |
| P3-RQ5S-20261111-1 | P3-RQ5S-20261208-1 | decompressed bytes | IDENTICAL |
| P4-NOINDIAN-20261114-1 (4 files) | P4-NOINDIAN-20261208-1 | bytes | IDENTICAL (4 of 4) |
| P4-FINAL-NOINDIAN-20261114-1 (2 files) | P4-FINAL-NOINDIAN-20261208-1 | bytes | IDENTICAL (2 of 2) |
| P3-SWEEP-20261118-1 (4 files) | P3-SWEEP-20261208-1 | bytes | IDENTICAL (4 of 4) |

- All 14 comparisons are IDENTICAL; no result changes. The sanity log of the re-run is kept as
  runs/tests/test_p3_sanity_floor_damage_clean-20261208.txt.
- The sweep's outputs have fixed names; the re-run's are in data/results/clean-20261208/p3/ (its run record names
  data/results/p3/…, relative to the worktree; the hashes in it match the copies).

## Correction (8 Dec 2026), RQ6 test
(x) Amendment (w) was written after the RQ6 Kaggle run had already started under (q): notebook A-RQ6-KN01 at commit
4fba9c8, LIMIT None, started on 8 Dec at [start time from the Kaggle version log]. (w) does not describe that run; the
run follows (q). The failure-path fixes of (w) apply only to the processing of its outputs on the laptop (measures,
analyse, haiku summary, re-run with new run IDs from the downloaded outputs) and to any future run. Before any result
is used, the downloaded outputs are checked for completeness: every frozen qid has a context and an answer or a
recorded failure in each required setup; no index failures; exactly one Haiku batch plus at most one retry; no
duplicate custom_ids; the Gemini sessions did not stop early. The notebook in the repo at
notebooks/kaggle/a-rq6-kn01.ipynb is the one rewritten for (w) and did not run; the notebook that actually ran is the
Kaggle version, to be downloaded and committed as notebooks/kaggle/a-rq6-kn01_as_run.ipynb.

Clarification before any re-run (8 Dec 2026), RQ6 test: (y) In the Kaggle run (records A-LOCAL-20261208-1 to -16,
commit 4fba9c8), 29 documents (3 mixed CUAD, 26 MMLongBench) have no text layer; the baseline (pdfplumber only, no scan
check) therefore made 0 chunks, as its definition implies, but the code crashed on the empty index and recorded 107
questions as context failures. This was a bug: by the baseline's definition, an empty index gives an empty context. The
crash is fixed; the baseline contexts of these 29 documents are re-run on the laptop (new run IDs), and their 107
questions are answered with the empty context by Gemini and by a second Haiku batch (these 107 only; one batch plus at
most one retry). Gemini stopped on a per-minute rate limit after 27 (tool) and 171 (baseline) answers; the remaining
answers are continued on the laptop with the saved answers kept and linked by 'continues', waiting on per-minute limits
instead of stopping. The Kaggle analyse output (7 comparisons instead of 10) is not used; measures, analyse and haiku
summary are re-run on the laptop after all answers are complete. The RQ6 results were not looked at before this note.

(z) Clarification before any re-run (8 Dec 2026), RQ6 test: in each comparison, a question with a recorded answer
failure in either setup is left out of that comparison in both setups (paired); the number left out is reported per
comparison, per setup and per LLM. An answer beginning 'not found', including answers given with an empty context, is
an answer, not a failure, and is scored under the existing rules. Addition to (x): the Kaggle run started at
2026-12-08T08:31:08+00:00 (source: runs/A-LOCAL-20261208-1.json, field stack.started_at, the first stage, index of
setup tool). The RQ6 results were not looked at before this note.

(aa) Note (9 Dec 2026), RQ6 test: laptop records A-LOCAL-20261208-17 to -26 are marked uncommitted_changes: true. They
ran at commit e40da89 (HEAD at the time); git diff --stat showed one changed tracked file,
notebooks/kaggle/a-rq6-kn01.ipynb, whose safety-net edits had been left out of commit 23bf9e4 by mistake (committed
afterwards as b017805, whose message names e40da89 in error). No file under src/ or spec/ was changed. The laptop runs
do not use this notebook. The diff is kept in data/kaggle_download/notebook_uncommitted_20261209.diff. A first offline
re-run (A-LOCAL-20261209-1 to -3) gave byte-identical CSV outputs but was itself marked uncommitted because this note
was not yet committed; it is kept as a test re-run. The offline steps (measures, analyse, haiku summary) are re-run on a
clean commit and compared with records -24, -25 and -26. The RQ6 results had been looked at before this note.

(bb) Note (9 Dec 2026), RQ6 test, run records and roles. Kaggle (A-RQ6-KN01, commit 4fba9c8, machine kaggle-gpu-t4x2):
A-LOCAL-20261208-1 to -5 index (tool, baseline, top_method1_tree, top_recursive, top_fixed_token); -6 to -10 contexts
(same order); -11 measures and -14 analyse (not used, (y)); -12 and -13 Gemini answers for tool and baseline (stopped by
rate limit); -15 Haiku submit, -16 Haiku results. Laptop (commit e40da89, uncommitted_changes true, see (aa)): -17
places the Kaggle outputs; -18 re-runs the baseline contexts (y); -19 and -20 continue the tool Gemini answers
(continues -12, then -19); -21 continues the baseline answers (continues -13); -22 Haiku re-submit and -23 its results
(107 baseline questions); -24 measures, -25 analyse, -26 Haiku summary. Test re-run (commit e325a37, uncommitted):
A-LOCAL-20261209-1 to -3, kept, not reported. Clean re-run (commit eef352a, uncommitted_changes false): -4 measures, -5
analyse, -6 Haiku summary, the reported outputs; -7 to -9 repeat them. The outputs of -4 to -9 are byte-identical to
those of -24 to -26. All inputs, outputs and these records are locked in docs/paper_checksums_v1.5.txt (65 files). The
Kaggle outputs zip is also locked in v1.5. The RQ6 results had been looked at before this note.

(cc) Note (9 Dec 2026), RQ6 test, disclosures found while locking (results already looked at):
1. Duplicate document: SAO-StudentSupport_Guidebook-Content.pdf (3 questions) and StudentSupport_Guidebook.pdf (1 question, unanswerable) in the MMLongBench set have the same SHA-256 (7515cd26…); the 4 questions are distinct. The spec does not define the bootstrap unit as file or hash; the analysis grouped by file (src/agent/rq6.py:900), so they are 2 units. The reported results are kept as run; a post hoc check with the two merged into one unit is defined in a later note.
2. No RQ6 document hash matches any document of the tuning, held-out 1, held-out 2 or agent test 4 sets.
3. Note (l): gold pages were located with case-and-whitespace normalisation (rq6.py:286-291), while gold_contained also removes punctuation and articles (scripts/aq_run.py:194-216), applied identically to every setup and parser. 35 of the 150 mixed questions (22 contracts) could not be located: 34 because of punctuation or spacing differences, 1 because the gold contains a typo ('thewritten', qid 78c255be633e). Note (l) is reported as specified for the 70 replaced-page and 45 image-free-page questions, and the 35 are reported as a third group, 'location not determined'. No question is re-located.
4. Locked in docs/paper_checksums_v1.5.txt (92 files): the RQ6 inputs, outputs and records named in (bb), the Kaggle outputs zip (git-ignored; hash only), and the 27 P4-H2-20261124-1/-2/-3 output files (committed in c97984f, previously locked only through their primary_setups files).

(dd) Note (9 Dec 2026), RQ6 test: code changes after the lock, and a verification, defined before it is run.
0. (bb)'s '65 files' was the count when written; the final count of v1.5 is 92, see (cc).
1. Code changes, for future runs only: run-ID numbering also counts IDs found in output and record names; measures,
analyse and haiku summary refuse to overwrite an existing output; every timed step records whether it read a cache (RQ6
step timings are not reported); Docling refuses to run unless the model weights match a recorded reference. git diff
4fba9c8..HEAD shows no change to what is computed: extraction, chunking and retrieval are unchanged except the
empty-index case (see (y)); the prompt, model names, model settings, pacing and answer parsing including the 'not found'
rule are byte-identical. Answers made on Kaggle (commit 4fba9c8) and on the laptop therefore used the same prompt and
settings.
2. The Docling model weights used on Kaggle were not recorded (the index records at 4fba9c8 predate weight recording).
The parsed texts every setup actually read are the cached extraction files under data/rq6/cache; they are locked in
checksums v1.6.
3. Verification: the contexts of all 5 setups are recomputed on the laptop from the saved Kaggle indexes (index hashes
checked) into data/rq6_verify/ and compared line by line with the locked contexts: identical / same chunks in another
order / different chunks. Since the retrieval code is unchanged, any difference is attributed to GPU (Kaggle) versus CPU
(laptop) arithmetic in the question embeddings. Rule fixed before running: the locked contexts and results stay as
reported; the counts per setup are reported; if any line has different chunks, the retrieval measures are also computed
on the recomputed contexts and reported next to the locked ones as a descriptive check; no LLM answer is re-run.

(ee) Note (13 Dec 2026), checks after the RQ6 lock (Phase 2); all results had been looked at.
1. RQ6 contexts recomputed on the laptop at commit 9177c6c from the saved Kaggle indexes: 3,340 of 3,340 identical (record A-TEST-20261209-1); measures, analyse and haiku summary re-run at that commit (A-LOCAL-20261209-10 to -12) are byte-identical to -4 to -6.
2. The gold files (data/gold, not in git) gained rows for later, non-tuning documents after the tuning and held-out 1 runs; the rows of earlier documents are unchanged (same rows, same order). The gold version recorded by P3-FINAL-20261106-1 is no longer on disk; its held-out 1 rows are identical in the 11 Nov copy and today's file.
3. Re-scores with today's code and gold into scratch folders reproduce the locked score files exactly, every row and column: P3-LOCAL-20261105-4 (962,568 rows), P3-FINAL-20261106-1 (514,206), P3-H2-20261124-1/-2/-3 (56,745 / 58,968 / 34,515), and P3-LOCAL-20261105-2, whose 4 method1_tree T512/T1024 prefix settings were scored on the v1.1 prefix chunks (before the A9 fix) and reproduce only with the *_prefix_v11 folders (31,824 rows). The RQ1 results use LOCAL-4, FINAL and H2-1/-2/-3; LOCAL-2 supplies only the original-grid settings list. The first re-scores ran with the scratch version of scripts/audit/rescore.py, committed unchanged in f80a955; the held-out 2 re-scores ran at 3b5e758 (9 Dec, 23:23-23:26), whose commit message is inaccurate (the change forwards the gold file, gold rows and budgets from the locked record). An accidental second start on 10 Dec was refused by its own checks and ran nothing. Results: docs/audit/rescore_20261209.md and docs/audit/rescore_h2_20261209.txt.
4. No locked P3 score file drops a question silently (scripts/audit/p3_skips.py), including the sealed sets, read under Aman's permission of 9 Dec 2026 for counts, hashes and re-scoring only.
5. Locked in docs/paper_checksums_v1.6.txt: the current gold files, the old gold copies that match run records, all 14 *_prefix_v11 folders, the RQ6 extraction cache (data/rq6/cache), and the two audit result files.

(ff) Analyses defined before they are run (13 Dec 2026). All are post hoc and descriptive, outside every Holm family. The main results (RQ1-RQ6) and the RQ6 per-setup document means had been looked at; none of the results below had been computed. Aman allows --final (sealed held-out files) for these analyses; no document content is printed.
1. RQ1 seed sensitivity: scripts/rq1_mc_sensitivity.py with 20 seeds, a separate generator per scope and a random tie-break, for every RQ1 scope; added: oracle minus tuning winner for held-out 1 and held-out 2 separately (until now only pooled; no locked per-set value exists, so none is reproduced). Seed 42 must reproduce every locked value within 1e-9, and the run stops if it does not. Reported per scope: the gap, its 95% document-bootstrap interval and GO/NO-GO for each seed; the range of lower bounds; the number of seeds with GO.
2. RQ1, size of gain ruled out: for every RQ1 scope, from the locked per-document gaps: (a) the upper end of the 95% interval, reported as 'gains above X are not supported by the data'; (b) for 0.02, 0.03 and 0.05 Recall@B, whether each lies above that end (no threshold is chosen); (c) minimum detectable effect = 2.80 x bootstrap standard error of the mean gap (5% two-sided, 80% power), from the same 2,000 resamples, seed 42.
3. RQ1 at 750 and 2,000 tokens: spec v1 set the budgets 750, 1,250 (main) and 2,000 (upper bound); RQ1 was run only at 1,250. RQ1 is now run at 750 and 2,000 with the same rules from the locked score files: the tuning winner is re-chosen on tuning at each budget (at 750 only setups whose chunks fit, as in spec v1); h2_analyse takes the budget as a parameter and derives the tuning winner instead of using a fixed name. Labelled: budgets planned in spec v1, analysis run after the 1,250 results were known. At 1,250 the changed code must reproduce the locked outputs byte for byte.
4. RQ1 on the RQ6 PDFs: candidates are the 4 setups with identical parsed text (tool = langchain_recursive 256/0, top_method1_tree T256, top_recursive 256/64, top_fixed_token 256/0); the baseline is excluded (other parser). Measures: evidence_page_hit (MMLongBench answerable: 94 documents, 282 questions, 29 documents with one question) and gold_contained (mixed: 50 documents, 150 questions). RQ1's cross-fitted split-half oracle, 200 splits, with a random tie-break among tied setups (the measures are 0/1, so ties are frequent), seed 42; a document with one question gives a gap of 0. Main gap: oracle minus the tool's setup (fixed before RQ6); second gap: oracle minus the best single setup on the same data. Document bootstrap, 2,000 resamples, seed 42; 'gain detected' only if the lower end of the 95% interval is above 0. Repeated with 20 seeds as in 1. The measures differ from RQ1's Recall@B.
5. RQ6 split by document type: tool minus baseline for every measure of the 10 Gemini comparisons and the 7 Haiku ones, and the document means of all 5 setups, in three groups by file: (i) no text layer on any page (MMLongBench 26, mixed 3); (ii) routed to Docling with some text (13, 47); (iii) kept on pdfplumber (87, 0). Document bootstrap, 2,000 resamples, seed 42, 95% intervals; document counts reported. In group (iii) tool and baseline use the same parser, so their difference reflects chunking and library defaults only.
6. Duplicate document: the two guidebook files never contribute to the same comparison (3 answerable questions vs 1 unanswerable), so grouping by hash gives the same results; nothing is recomputed.
7. Note (l): reported as specified for the 70 replaced-page and 45 image-free-page questions, plus the 35 'location not determined' questions as a third group (the code is changed to keep them); the locked note (l) values must be reproduced exactly.
8. Closed-book check: a random sample of 100 of the 561 questions that had a non-empty context in both setups, stratified by set in proportion (MMLongBench answerable 46, unanswerable 29, mixed 25), seed 42, answered by Gemini with the same model, settings and ANSWER_PROMPT and an empty context; scored with the RQ6 measures and reported next to the same questions' tool and baseline answers. Also reported: the 107 existing empty-context answers (Gemini: all 'not found'; Haiku: 101 'not found' and 6 declining in other words, which the existing rule scores as not_found = 0; the rule is kept).
Order: this note is committed first; code changes follow with tests, and the reproduction checks in 1, 3 and 7 pass before any analysis runs; each run gets its own record; outputs are locked in checksums v1.7.

(gg) Note (13 Dec 2026), note (ff) item 3; decided after the 750 p4_analyse outputs (P4-LOCAL-20261213-1, P4-FINAL-20261213-1, P4-H2-20261213-4/-5/-6) had been seen.
1. At 750 a setup fits only if its largest chunk in that scoring run is at most 750 tokens (p3_score.py:96-98, :117). The 750 tuning winner, docling/langchain_recursive_size256, does not fit in held-out 2 (H2-1/-2/-3): one 943-token chunk in vidore_hr_posting_of_workers_ke0224850enn. Rule: where the tuning winner does not fit, it is reported as 'does not fit at 750' with no value; gaps against the tuning winner for that set and for the pooled set are reported as not computable; oracle minus best single is reported as usual. The fit rule is unchanged.
2. Chunk sizes are targets (spec v1:33, :78). LangChain's spans never exceed the target; the shared post-processing (chunks under 100 tokens merged into the previous chunk, up to 1,024) makes 11-16% of langchain_recursive 256 chunks exceed 256 tokens in each set (max 518, plus the one 943-token chunk). Other size-256 chunkers: max 465. No locked result changes; the paper states this.
3. P4-LOCAL-20261213-2 duplicates -1 (the first restart was interrupted); both kept, -1 used.
4. Item 3 continues at the h2_analyse steps at 750; finished runs are not repeated.

(hh) Note (13 Dec 2026), note (ff) item 8: the first closed-book answers run (A-LOCAL-20261213-7) produced no answer: all 100 calls failed with 401 UNAUTHENTICATED because an invalid API key was entered. Its answers file is kept, renamed, and the analysis A-LOCAL-20261213-8 is not used for the closed-book result (its tables of the 107 existing empty-context answers stand). The answers are run once more with a valid key, after the key is checked with one call. Code change: an authentication error (401/403) now stops the run at the first call instead of being retried.

(ii) Note (16 Dec 2026), Phase 3 runs of notes (ff), (gg) and (hh). All 32 run records have uncommitted_changes false. H2-n = P4-H2-20261213-n, A-n = A-LOCAL-20261213-n.
1. Gates: H2-1/-2/-3 (item 3, budget 1,250) are byte-identical to P4-H2-20261124-4/-5/-6; A-1 (item 7) reproduces A-LOCAL-20261209-5 apart from the added third group. Both ran at commit f05cd41. The seed-42 check of item 1 is inside P4-MC-20261213-1 (27 of 27 locked analyses reproduced). Commit af92439 then changed h2_analyse (note (gg) 1); the 1,250 gate was not re-run after it.
2. Reported results: item 1 P4-MC-20261213-1; item 2 P4-BOUND-20261213-1; item 3 at 750 P4-LOCAL-20261213-1, P4-FINAL-20261213-1 and H2-4 to H2-9; item 3 at 2,000 P4-LOCAL-20261213-3, P4-FINAL-20261213-2 and H2-10 to H2-15; item 4 A-2; item 5 A-3; item 7 A-4 (outputs identical to A-1); item 8 A-5 (sample), A-LOCAL-20261216-1 (answers, 100 of 100) and A-LOCAL-20261216-2 (analysis). Item 6 needed no run.
3. Not reported: P4-LOCAL-20261213-2 (duplicate of -1, identical outputs); A-6 (closed-book attempt that did not finish) and A-7 (all 100 calls failed, note (hh)); A-8 (analysis of A-7). The empty-context table of A-8 is identical to that of A-LOCAL-20261216-2, which is the one reported.
4. The 116 reported output files and all 32 run records are locked in docs/paper_checksums_v1.7.txt. The outputs of the gates, the duplicate and the failed attempt are not locked there; their records are.

(jj) Note (16 Dec 2026), note (ii) item 1: the gates were re-run after commit af92439, at commit bc92314 (uncommitted_changes false; scripts/h2_analyse.py is the same at both commits). Result: REPRODUCED, all four, checked with scripts/audit/reproduce.py.
1. Item 3, budget 1,250: P4-H2-20261216-1 (side), -2 (exclusion) and -3 (pooled) are byte-identical to P4-H2-20261124-4, -5 and -6.
2. Item 7: A-LOCAL-20261216-3 reproduces A-LOCAL-20261209-5 apart from the added third group (35 questions).
These are gate records, not reported results; the reported runs of note (ii) are unchanged. They are not in docs/paper_checksums_v1.7.txt.

(kk) Errata and deviations (17 Dec 2026), from audits S1, S2 and S4 (docs/audit/fix_list.md). Items 1-12 are reporting only; no locked output, run record or frozen code changes. Item 13 is a new post hoc analysis, defined here before it runs.
1. Gold drop-rule threshold (F01). The threshold 0.604 was fitted on 50 hand-reviewed Docling placements, 16 of them from held-out set 1 documents. On a second sheet of 50 pdfplumber placements it misclassified 13. The rule defines the primary gold of held-out set 2 only; no held-out set 2 document was in either sheet, and the certain-only gold gives the same decision.
2. Hand review after the split lock (F02). On 29 Oct 2026, after the split was locked, gold placements of some held-out set 1 questions were reviewed by hand (51 of 150 sheet rows, 45 labelled). No retrieval score existed then. The review had no recorded permission.
3. Correction to X10 (F03). "D2 (indian_d2_ccs_conduct_rules) is held-out and never used" is wrong: before the held-out guard was added (3 Nov 2026), it was chunked in 35 development runs, and its text was sent to Gemini in three of them. No retrieval score was computed in these runs.
4. "Written before" (F04). The designs of RQ5(b) and of the fixed-k diagnostic, and the clarifications of the extension analysis, were first committed together with their results; git therefore cannot show that they were written before the runs.
5. Note (gg) item 2 corrected (F09). Basis: the documents in the locked score files for each parser and setting (tuning P3-LOCAL-20261105-4, 20 documents, QASPER included; held-out 1 P3-FINAL-20261106-1, 20 documents: held_out 10, held_out_c 7, held_out_ood 3; held-out 2 P3-H2-20261124-1, Docling 52 and pdfplumber 53 documents), read from their chunk files in data/chunks (chunk runs P2-P3-KN03-20261105-34, P2-P4-KN01-20261105-21 and P2-LOCAL-20261123-2). Split labels in pdfs/split.csv are not the basis: tuning has 5 unscored documents, and held-out 1 spans three labels. Largest langchain_recursive 256 chunk: Docling tuning 512, held-out 1 464, held-out 2 943 (the chunk of note (gg) item 1) and then 602 (vidore_industrial_to_00_5_15); pdfplumber tuning 463, held-out 1 461, held-out 2 518. "max 518" is corrected to "max 602". Other size-256 primary chunkers: max 458 (method1_tree T256, Docling tuning), 478 with the heading prefix counted; not 465. Share of langchain_recursive 256 chunks above 256 tokens (chunks above 256 / all chunks): Docling tuning 440/3,189 = 13.8%, held-out 1 673/5,331 = 12.6%, held-out 2 693/6,535 = 10.6%; pdfplumber tuning 437/2,707 = 16.1%, held-out 1 686/4,482 = 15.3%, held-out 2 758/5,837 = 13.0%. Range over these three sets (those of note (gg)): 10.6% to 16.1%, so note (gg)'s "11-16%" stands, rounded. RQ6 tool (all 175 RQ6 documents, each chunked on the parser it was routed to, chunks in data/rq6/cache; not in note (gg)): Docling MMLongBench 229/2,712 = 8.4% (39 documents), Docling mixed 370/2,511 = 14.7% (50), pdfplumber MMLongBench 1,571/9,586 = 16.4% (86); largest chunk 458, 490 and 514. With RQ6 included the range is 8.4% to 16.4%. The 602-token chunk fits a 750 budget, so no result changes. "The paper states this" was not true when written; the paper is to state the corrected values.
6. Placeholders filled (F10). "Licence: <from the dataset files>" sits in the design text written for PeerQA ("Held-out set 2: PeerQA (replication)", 2026-11-20), which the note "Held-out set 2: ViDoRe V3 (replaces PeerQA)" (2026-11-20) replaced before any PeerQA PDF was downloaded; held-out set 2 is ViDoRe V3. PeerQA (not used): QA data CC BY-NC-SA 4.0 (data/external/peerqa/README.md line 5; https://huggingface.co/datasets/UKPLab/PeerQA, licence cc-by-nc-sa-4.0). ViDoRe V3 (HR, Industrial, Pharmaceuticals; held-out set 2): annotations CC BY 4.0 (dataset cards https://huggingface.co/datasets/vidore/vidore_v3_hr, vidore_v3_industrial and vidore_v3_pharmaceuticals, licence cc-by-4.0 on each, checked 2026-12-17); source documents under their publishers' licences, given per document in documents_metadata["license"], not redistributed. Note (x): "[start time from the Kaggle version log]" is 2026-12-08T08:31:08+00:00, as given in note (z) (runs/A-LOCAL-20261208-1.json, stack.started_at).
7. docling_hybrid clarification (F11). The clarification starts at item (4); items (1)-(3) were never in the file (commit 83bbf6c). No rule that was applied is missing.
8. Note (u) corrected (F15). "Gemini keeps 256 as in agent test 4 and RQ4" holds for agent test 4 only. RQ4 Gemini answers used temperature 0 with the model's default thinking and output length (src/chunk/llm.py). Agent test 4, RQ6 and the closed-book check called Gemini at temperature 0 with a 256-token cap and thinking level MINIMAL (run records). Claude Haiku 5.5 (RQ6) used a 1,024-token cap, thinking disabled, effort low and no temperature (src/agent/haiku.py). Hosted models were called by alias (gemini-3.5-flash-lite, claude-haiku-5-5); no dated snapshot was available.
9. Single runs (F16), deviation from spec v1 ("LLM-using parts: 2 to 3 runs"). All LLM answer results (RQ4, agent test 4, RQ6, closed-book) come from a single run. Gemini was called at temperature 0; Claude Haiku 5.5 accepts no temperature and its answers are not deterministic. No run-to-run variance is reported for any answer measure.
10. Questions per PDF (F17), spec v1 "one universal rule, proportional to length". The rule was not applied. Questions come from each dataset under the selection rules written per source. These analyses average questions within each document first and then over documents, so a document's weight does not depend on its number of questions (checked in the code): RQ1 and RQ2 (scripts/p4_analyse.py:93; h2_analyse, rob_analyse, ext_analyse and rq1_mc_sensitivity reuse it or do the same), RQ5 (rq5_chunker_compare.py:33, rq5_parser_compare.py:26), RQ4 (aq_run.py:224, :247-251), agent test 4 (src/agent/test4_llm.py document_mean) and RQ6 (src/agent/rq6.py document_mean, src/agent/rq6_posthoc.py:82). Other analyses were not checked; the judge check is per case by design.
11. Judge revision (F18). The AQ judge amendment says the exact Qwen3-8B weights revision is recorded. It is not: the judge_revision field of data/results/aq/judgements.jsonl holds the repository name (2,301 of 2,301 rows), and the judge run has no run record.
12. Known code limitations, not changed (F32-F35); no reported number is affected:
  a. h2_analyse side table: int() truncates tied ranks (3.5 becomes 3). Only the *_rank columns of the P4-H2 side CSVs can be affected; the paper's ranks come from make_artifacts with method="min".
  b. p4_analyse question_matrix: pivot_table would average duplicate score rows. The locked score files have no duplicate rows (audit S2).
  c. rq6 answer_rows reads all answer lines, not the lines in force; a re-answered question would give two rows and stop the analysis with an error. Every locked analysis finished.
  d. score.py (scorer_v1, frozen) whole-chunk branch: a mismatch between the stored and the re-encoded token count would raise IndexError. It never occurred; every scoring run finished.
13. Memory check (post hoc, descriptive): the same 100 questions as the closed-book sample (A-LOCAL-20261213-5), Gemini 3.5 Flash-Lite with the closed-book settings, prompt exactly: 'The question is about the document named "{document name}". Answer from your own knowledge. Give only the answer, as short as possible. If you do not know, reply exactly: not found. Question: {question}'. {document name} is the file name in the question's pdf column of data/rq6/questions.csv, without folder and without the ".pdf" extension; the same rule for MMLongBench and mixed documents. For MMLongBench this is the dataset's own file name (22 of its documents have a 32-character hex name that names nothing); for mixed documents it is the CUAD-derived name (cuad_<company>_<date>_<exhibit>_<type>), which equals the doc_id. Scored with the RQ6 measures and the existing not-found rule; reported per set next to the tool, baseline and closed-book answers of the same questions. Reported for all 100 questions per set, and also split into documents with a descriptive file name and the MMLongBench documents whose file name is a hex string (11 documents, 19 questions in this sample) (which gives the model no hint). It tests whether the model can answer without retrieval when allowed to; the closed-book check only tests instruction-following.

(ll) Note (17 Dec 2026), memory check of note (kk) item 13. Gemini answers A-LOCAL-20261217-1 and analysis A-LOCAL-20261217-2 ran at commit fa34ef7 (the memory-check code) but are marked uncommitted_changes true: the only files outside runs/ not in git were the four audit documents docs/audit/fix_list.md, report_S1.md, report_S2.md and report_S4.md (no code); git diff fa34ef7 23457e5 is empty for src/, scripts/ and paper_ieee/scripts/. The analysis was re-run at the clean commit 23457e5 (A-LOCAL-20261217-3); its outputs are byte-identical to A-LOCAL-20261217-2's. The answers cannot be re-run identically and are kept. Result (descriptive, post hoc): with its own knowledge allowed and the document's file name given, Gemini gave no answer containing the gold answer on 46 answerable MMLongBench and 25 mixed questions (F1 0.000 and 0.080; with the tool's context 0.156 and 0.240), and on 29 unanswerable questions (27 documents) answered 3 instead of 'not found' (document mean 11.1%). F1 values are document means. The three records were committed in 8b97da8.

(mm) Note (20 Dec 2026), reporting only (fix list F06, F12; a record gap found while checking the compute table for F14). No locked output, earlier run record or frozen code changes.
1. F06, clean re-runs of the five null-commit steps (audit S1 1.4). Re-run in a git worktree at the clean commit 62db1d6, so that the steps writing fixed output paths could not overwrite the locked files: P5-LOCAL-20261220-1 (rq5_parser_compare, digital; original P5-LOCAL-20261110-1), P5-LOCAL-20261220-2 (rq5_chunker_compare; original P5-LOCAL-20261110-2), P3-FIXEDK-20261220-1 (original P3-FIXEDK-20261112-1), P3-GOLDDROP-20261220-1 (original P3-GOLDDROP-20261112-1) and P3-SIZESRC-20261220-1 (original P3-SIZESRC-20261112-1). All five records give commit 62db1d6 and uncommitted_changes false. All 7 outputs are byte-identical to the locked ones (SHA-256 as in docs/paper_checksums.txt): P5-LOCAL-20261220-1_digital.csv, P5-LOCAL-20261220-2_chunker.csv, fixedk_tuning.csv, gold_drop_tuning.csv, gold_drop_empty_docs_tuning.csv, size_by_source_P3-LOCAL-20261105-4.csv and size_by_source_summary_P3-LOCAL-20261105-4.csv. rq5b read the held-out 1 score file P3-FINAL-20261106-1; fixed-k and gold-drop opened gold span and embedding files that also hold held-out rows (filtered out by the scripts). Aman permitted this on 20 Dec 2026; no content was printed and --final was not used. The new records and the two new rq5 outputs are locked in docs/paper_checksums_v1.8.txt.
2. F12, RQ6 result (post hoc; notes (u) to (ee)). Reported runs A-LOCAL-20261209-4 (measures), -5 (analyse) and -6 (Haiku summary), commit eef352a, byte-identical to A-LOCAL-20261208-24 to -26 (note (bb)); locked in docs/paper_checksums_v1.5.txt. Source: data/rq6/A-LOCAL-20261209-5_analysis_comparisons.csv. Tool minus baseline, document bootstrap 2,000 resamples, seed 42, Holm over 10: MMLongBench evidence-page hit +0.237 [0.155, 0.333] (94 documents, 282 questions), Holm p < 0.01; word for word -0.001 [-0.084, 0.073] (56, 112), 1.000; mixed gold contained +0.320 [0.240, 0.407] (50, 150), < 0.01. Gemini answers: MMLongBench F1 +0.064 [0.022, 0.111], < 0.01; answer contained +0.065 [0.003, 0.131], 0.108; not found -0.096 [-0.175, -0.019], 0.060; unanswerable not found -0.003 [-0.036, 0.031], 1.000; mixed F1 +0.148 [0.108, 0.190], answer contained +0.120 [0.067, 0.173], not found -0.333 [-0.407, -0.260], all < 0.01. Claude Haiku 5.5, outside the Holm family (data/haiku/A-LOCAL-20261209-6_haiku_summary.json): MMLongBench F1 +0.060 [0.021, 0.104], mixed F1 +0.057 [0.035, 0.079]. Setup document means (data/rq6/A-LOCAL-20261209-5_analysis.json): evidence-page hit tool 0.826, baseline 0.589, top_recursive 0.881; gold contained tool 0.553, baseline 0.233.
3. F12, Phase 3 result (notes (ff) to (jj); reported runs in note (ii) 2; locked in docs/paper_checksums_v1.7.txt). (a) data/results/rq1_mc/P4-MC-20261213-1_summary.csv: seed 42 reproduces 27 of 27 locked analyses; no seed gives GO in any of 29 scopes; gaps -0.057 to +0.040. (b) data/results/rq1_mc/P4-BOUND-20261213-1_gain_bounds.csv, primary choice set, upper end of the 95% interval / minimum detectable effect: held-out 1 0.023 / 0.049; held-out 2 drop rule 0.002 / 0.070; tuning 0.030 / 0.045. (c) data/results/h2/P4-H2-20261213-7 and -13 (side tables), -9 and -15 (pooled): NO-GO in all eight set-budget rows at 750 and 2,000; held-out 1 gap -0.032 [-0.106, 0.028] at 750 and +0.007 [-0.028, 0.038] at 2,000; pooled not computable at 750 (note (gg) 1), -0.008 [-0.035, 0.015] at 2,000. (d) data/rq6/posthoc/A-LOCAL-20261213-2_oracle.csv: on the RQ6 PDFs the oracle minus the tool is +0.013 [-0.001, 0.028] (evidence-page hit; gain detected in 9 of 20 seeds) and -0.029 [-0.051, -0.006] (gold contained, 0 of 20). (e) data/rq6/posthoc/A-LOCAL-20261213-3_doc_types_comparisons.csv: evidence-page hit +0.917 [0.771, 1.000] for documents with no text layer (16 documents), +0.116 [0.049, 0.186] on pdfplumber (68); Gemini F1 on pdfplumber +0.004 [-0.023, 0.034]. (f) data/rq6/A-LOCAL-20261213-4_analysis.json: third group of note (l), gold contained +0.394 [0.212, 0.568] (22 documents, 35 questions). (g) data/rq6/posthoc/A-LOCAL-20261216-2_closed_book.csv: all 100 closed-book answers "not found". (h) Memory check, note (ll), data/rq6/posthoc/A-LOCAL-20261217-3_memory.csv: F1 0.000 (MMLongBench answerable) and 0.080 (mixed); 3 of 29 unanswerable questions answered (document mean 11.1%); locked in docs/paper_checksums_v1.8.txt. All of (a) to (h) are post hoc and descriptive, outside every Holm family. RESULTS.md sections 14 and 15 give the full tables.
4. Run record A-LOCAL-20261208-19 (RQ6 tool Gemini answers, continues -12, started 2026-12-08T14:55:18+00:00) was never closed: status "running", no ended_at, no qids_done. Run -20 continues it. The locked answers file data/rq6/tool/answers_gemini-3.5-flash-lite.jsonl (v1.5) has 668 lines; -12 lists 27 and -20 lists 299, so 342 answers were written under -19 and no record counts them. The answers and the reported results are unaffected. The record is kept as written. The compute table in RESULTS.md 8.5 counts these 342 apart from the 1,894 calls in run records.

(nn) Note (22 Dec 2026), reporting only: the chunk-size summary of note (kk) item 5 (scripts/chunk_size_shares.py). No locked output, earlier run record or frozen code changes.
1. Runs. The script reads token counts only, also from held-out chunk files (--final; Aman permitted this on 22 Dec 2026); no document text was kept or printed. P2-SHARES-20261222-1 ran at commit c0538e3 but is marked uncommitted_changes true, because the script wrote its CSV before it read the git state; it is superseded, kept as written and not locked. After that was fixed, the clean run P2-SHARES-20261222-2 ran at commit 0590224 (uncommitted_changes false). Its CSV is byte-identical to that of -1. The CSV (data/results/chunk_shares/P2-SHARES-20261222-2.csv) and run record of -2 are locked in docs/paper_checksums_v1.9.txt; the paper's chunk-size values are read from this CSV.
2. Check against note (kk) item 5: 61 of 61 compared values are equal. In the first comparison 60 of 61 were: the check for 478 took the largest value over both prefixed versions of method1_tree T256. The check was then limited to the current version; the CSV did not change.
3. Clarification of note (kk) item 5: "478 with the heading prefix counted" is the current prefix version (method1_tree_T256_prefix; Docling, tuning). It excludes the superseded outputs method1_tree_T256_prefix_v11, whose largest chunk with the heading prefix counted is 1,345 tokens (Docling, tuning). Without the prefix, the largest chunk is 458 in both.
4. Commit 3d46039 names this note in its message but does not contain it; the note was added afterwards.

(oo) Note (22 Dec 2026), reporting only: the largest langchain_recursive 256 chunk, wording of note (kk) item 5. No locked output, run record, frozen code or number changes.
1. Checked against the locked files. The largest langchain_recursive 256 chunk of the scored sets has 943 tokens: chunk c00250 (a table chunk, page 45, no heading prefix) of vidore_hr_posting_of_workers_ke0224850enn on Docling, chunk run P2-LOCAL-20261123-2, chunk file locked in docs/paper_checksums_v1.8.txt. The document is scored for this setup in all three held-out set 2 score files: P3-H2-20261124-1 (6 questions; locked in v1.3), -2 (8) and -3 (3) (locked in v1.4). fits_750 is False for the setup in all three.
2. Basis of 602. Note (kk) item 5 gives both values: held-out 2 "943 (the chunk of note (gg) item 1) and then 602". Its sentence '"max 518" is corrected to "max 602"' refers to note (gg) item 2, "max 518, plus the one 943-token chunk", so 602 is the maximum with the 943-token chunk set apart (chunk c00561 of vidore_industrial_to_00_5_15, Docling), on the same basis of scored documents.
3. Correction of the wording: read alone, "max 602" is wrong. The maximum over the scored sets is 943 tokens; the next largest chunk has 602. The paper is to give both. "The 602-token chunk fits a 750 budget" stands; the 943-token chunk does not fit, which is why the setup does not fit at 750 in held-out 2 (note (gg) item 1).
