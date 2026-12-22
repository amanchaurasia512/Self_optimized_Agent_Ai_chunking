# Third-party data and text in this repository

Licences as checked on each dataset's official page on 2026-11-14 (RESULTS.md section 8.4). "Text" means questions,
reference answers, gold spans, document excerpts, or answers a model wrote from document context. A licence marked
**unknown** was not stated where we looked.

| Source | Licence | Link | Tracked files that contain its text |
|---|---|---|---|
| CUAD v1 | CC BY 4.0 | https://huggingface.co/datasets/theatticusproject/cuad | data/results/aq/sample.csv (questions, references); data/results/aq/judge_check.csv (questions, references, model answers); runs/tests/test_p3_hand_check_20_cases.txt (questions, gold spans, document excerpts); runs/tests/agent/A-LOCAL-20261113-{102,169,236,315}.json (one question each); data/agent_test4/questions.csv, data/agent_test4/batch_questions.csv and run2_langchain_recursive_size256_overlap0_noprefix/batch_questions.csv (questions, gold answers) |
| QASPER | CC BY 4.0 | https://huggingface.co/datasets/allenai/qasper | none |
| OHR-Bench v2 | CC BY 4.0 (questions and answers); PDFs: their own licences, not recorded per PDF: **unknown** | https://huggingface.co/datasets/opendatalab/OHR-Bench | data/results/aq/sample.csv (questions, references); data/results/aq/judge_check.csv (questions, references, model answers); runs/tests/test_p3_hand_check_20_cases.txt (questions, gold spans, document excerpts: PDF text, licence unknown) |
| UniDoc-Bench | CC BY-NC 4.0 | https://huggingface.co/datasets/Salesforce/UniDoc-Bench | none |
| FinanceBench | CC BY-NC 4.0 (annotations); PDFs are public SEC filings | https://huggingface.co/datasets/PatronusAI/financebench | data/results/aq/sample.csv (1 question and its reference; the attribution and non-commercial terms apply to it) |
| MP-DocVQA | MIT at the source (rubentito/mp-docvqa); the copy we read (lmms-lab/MP-DocVQA) states none; document images: **unknown** | https://huggingface.co/datasets/rubentito/mp-docvqa | data/external/mpdocvqa/selected_questions.json (questions, answer lists); data/results/aq/sample.csv (questions, references); data/agent_test4/questions.csv, data/agent_test4/batch_questions.csv and run2_langchain_recursive_size256_overlap0_noprefix/batch_questions.csv (questions, gold answers) |
| Indian regulatory documents (GOLDEN_200) | Apache-2.0 (repository, commit 654c512); PDFs: Government of India documents, licence **unknown** | https://github.com/shubham-61291/pre_generation_rag_retrieval_benchmark | data/results/aq/sample.csv (questions, references); data/results/aq/judge_check.csv (questions, references, model answers); runs/tests/test_p3_hand_check_20_cases.txt (questions, gold spans, document excerpts: PDF text, licence unknown) |
| ViDoRe V3 (HR, Industrial, Pharmaceuticals; Loison et al., ACL 2026) | CC BY 4.0 (annotations, query-document relevance judgments, related metadata; dataset cards, checked 2026-11-25); source documents and parsed text: their publishers' licences, given per document in `documents_metadata["license"]`; not redistributed | https://huggingface.co/datasets/vidore/vidore_v3_hr, https://huggingface.co/datasets/vidore/vidore_v3_industrial, https://huggingface.co/datasets/vidore/vidore_v3_pharmaceuticals | none (the held-out set 2 result files hold document ids, query ids, scores and statistics only) |
| MMLongBench-Doc (RQ6) | **CC BY-NC 4.0** (data; GitHub README badge, checked 2026-12-17; the dataset card states none); code Apache-2.0 by badge, but the README notice says "The data and code are intended and licensed for research use only" | https://github.com/mayubo2333/MMLongBench-Doc, https://huggingface.co/datasets/yubo2333/MMLongBench-Doc | none: used for research only; its PDFs, questions and answers are not redistributed (docs/rq6_manifest.json holds dataset ids and revisions only; data/rq6/A-LOCAL-20261209-4_measures.csv and data/rq6/posthoc/A-LOCAL-20261217-3_memory_rows.csv hold PDF file names and question ids, the first also the dataset's document types) |
| CUAD v1, RQ6 mixed set (50 contracts with 30% of pages turned into images) | CC BY 4.0 (as CUAD v1) | https://huggingface.co/datasets/theatticusproject/cuad | none: questions, contexts and answers stay in git-ignored data/rq6/ |
| PeerQA (Baumgärtner, Briscoe, Gurevych, NAACL 2025) | CC BY-NC-SA 4.0 (QA data, README of peerqa-data-v1.0); papers: their venues' licences, PDFs not redistributed | https://huggingface.co/datasets/UKPLab/PeerQA | none: not used (replaced by ViDoRe V3, see spec v1.2, "Held-out set 2: ViDoRe V3") |
| Adaptive Chunking code (ekimetrics/adaptive-chunking, commit ea87ce8) | MIT (src/chunk/vendor/LICENSE_adaptive_chunking) | https://github.com/ekimetrics/adaptive-chunking | src/chunk/vendor/ (code); src/chunk/few_shot_examples/hccr_report_md_adi.json (a document excerpt shipped in that repository; licence of the underlying document **unknown**) |

The specifications (spec/*.md) and RESULTS.md quote short passages from some documents and questions as examples,
for instance the CCS Conduct Rules sub-rule quoted in spec/spec_v1.1.md.

Not distributed: data/results/aq/answers.jsonl (model answers written from document context for CUAD, OHR-Bench,
Indian, MP-DocVQA and FinanceBench documents). It is listed with its SHA-256 in docs/paper_checksums.txt, so a copy
can be checked; scripts/redraw_judge_check.py needs it.

data/results/aq/judge_check.csv is distributed although it holds 40 model answers, some written from documents whose
licence is unknown (OHR-Bench PDFs, Indian, MP-DocVQA): it holds the hand labels of the AQ judge check (spec v1.2, "AQ
judge check") and cannot be redrawn without answers.jsonl, so it is the only way to recompute that check.

Agent test 4 (runs 1 and 2, folder data/agent_test4/ and its subfolder
run2_langchain_recursive_size256_overlap0_noprefix/). Distributed: questions.csv and batch_questions.csv (questions
and gold answers from CUAD and MP-DocVQA; see their rows above), llm_summary.json (aggregate measures and counts) and
llm_pairs.csv (question ids, PDF file names, document kind, booleans, F1 values and times; no question, answer or
document text). Not distributed, by the same rule as data/results/aq/answers.jsonl: answers_*.jsonl (model answers
written from document context) and contexts.jsonl (the retrieved document text given to the models). They come in
part from MP-DocVQA document images, which have no stated licence (see the MP-DocVQA row above). They are listed with
their SHA-256 in docs/paper_checksums_v1.4.txt, so a copy can be checked. The PDFs and index caches are not
distributed either.

The same holds for every part of the study: the PDFs, extracted text, chunks, embeddings and retrieved contexts are not
distributed, because they contain or derive from documents whose licences are unknown to us or belong to others.

Paper inputs of RQ6, Phase 3 and the memory check (un-ignored on 2026-12-22, file by file). Distributed, because they
hold only numbers, counts, dates, run ids, setup names, decision labels, file names and question ids, and no document text,
question text or model answer:

- data/haiku/A-LOCAL-20261209-6_haiku_summary.json
- data/results/h2/P4-H2-20261213-13_side.csv
- data/results/h2/P4-H2-20261213-14_exclusion.csv
- data/results/h2/P4-H2-20261213-15_pooled.csv
- data/results/h2/P4-H2-20261213-7_side.csv
- data/results/h2/P4-H2-20261213-8_exclusion.csv
- data/results/h2/P4-H2-20261213-9_pooled.csv
- data/results/rq1_mc/P4-BOUND-20261213-1_gain_bounds.csv
- data/results/rq1_mc/P4-MC-20261213-1_summary.csv
- data/rq6/A-LOCAL-20261209-4_measures.csv
- data/rq6/A-LOCAL-20261209-5_analysis.json
- data/rq6/A-LOCAL-20261209-5_analysis_comparisons.csv
- data/rq6/posthoc/A-LOCAL-20261213-2_oracle.csv
- data/rq6/posthoc/A-LOCAL-20261213-3_doc_types_comparisons.csv
- data/rq6/posthoc/A-LOCAL-20261213-3_doc_types_groups.csv
- data/rq6/posthoc/A-LOCAL-20261216-2_closed_book.csv
- data/rq6/posthoc/A-LOCAL-20261217-3_memory.csv
- data/rq6/posthoc/A-LOCAL-20261217-3_memory_rows.csv
- data/rq6/mmlb_document_counts.json (document counts, dataset revision and two SHA-256 values)
- data/results/compute/compute_20261222.csv (hours and call counts of all run records)
- data/results/compute/hardware_20261222.csv (time and peak memory per parser and chunker)

The memory rows and the measures file have one row per question and setup: question id, PDF file name, set, and scores;
the measures file also has the parser, tokens read, and the document type as MMLongBench-Doc names it. The haiku summary names
the answer files (paths) with counts, not their content.

Excluded:

- paper/data/manual_facts.csv: not text (ten numbers with their sources and the author's notes), but it was removed from
  the tree on 2026-11-20; the generator reads it from the tag paper-v1.2, so there is no file to un-ignore. Its SHA-256
  is in docs/paper_checksums.txt.
- data/external/mmlongbench_doc/data/train-00000-of-00001.parquet: the questions and answers of MMLongBench-Doc. The paper
  uses only document counts from it (data/rq6/mmlb_document_counts.json); the generator checks them against the dataset
  where it is present. It can be downloaded at the revision named in that file.
- Everything else in data/haiku/, data/rq6/, data/rq6/posthoc/ and data/results/rq1_mc/, and the other files of
  data/results/h2/ made on 2026-12-13: not inputs of the paper. Among them, questions*.csv, contexts*.jsonl,
  answers_*.jsonl, requests_*.jsonl and the index caches hold questions, document text or model answers and must not be
  distributed.

Model-written text: the answers in data/results/aq/judge_check.csv were written by gemini-3.5-flash-lite from
retrieved document text. data/results/aq/judgements.jsonl holds only the judge's scores (replies of at most three
characters), and data/results/golden_check/ holds labels, identifiers, counts and one note by the author; neither
contains source text.

Personal data: CUAD contracts are public SEC filings and contain names of companies and of individual signatories;
question and gold-answer files tracked in the repository include such names. 694 tracked run records (2026-12-20; 691 in audit S4) contain the
author's local user name and host name (in paths and `environment.host`); run records are never edited.

The project's own code is under the MIT License (LICENSE, added 2026-11-18). It does not cover the files listed
above, which keep their sources' terms.

## How the files were found (2026-11-15)

- Scope: all 876 files tracked in git on 2026-11-15 (`git ls-files`), plus the 27 result files un-ignored for
  paper-v1.2, which hold numbers, identifiers and setup names only (checked by their columns).
- (A) Exact match: every tracked file was searched for the 540 questions and references of at least 30 characters
  in data/results/aq/sample.csv and data/external/mpdocvqa/selected_questions.json.
- (B) Prose: every string value (JSON, notebooks) or line (other files) with 15 or more consecutive words, in all
  tracked files except .md, .tex, .bib, .sty and .bst, was reviewed by hand; apart from the files above, every hit
  was our own code comments, docstrings, prompts or notebook boilerplate.
- Not covered: document excerpts shorter than 15 words that match no listed question or reference, and text in the
  .md, .tex and .bib files (our own writing, apart from the quotations noted above).
