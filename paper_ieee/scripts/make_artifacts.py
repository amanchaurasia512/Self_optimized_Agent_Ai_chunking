"""Paper 1 artifacts for the IEEE paper (paper_ieee/): numbers.tex (one macro per number) and one IEEE float per table,
generated from locked result files only (data/results/, runs/, and the manual facts as tagged); nothing is re-run.
Based on the paper-v1.2 generator (paper/scripts/make_artifacts.py). Inputs frozen at paper-v1.2 are checked against
docs/paper_checksums.txt as tagged; inputs made after the tag (held-out 2, extension, second embedder) are checked
against docs/paper_checksums_v1.3.txt (paper-v1.3 lock), and those of RQ6, Phase 3 and the chunk-size shares against
docs/paper_checksums_v1.5.txt to v1.12.txt; an input that no list covers is refused. Outputs go to paper_ieee/generated/ only and are byte-identical
between runs. --no-tag-check skips the tag checks (tests on fake data only)."""
import argparse
import hashlib
import io
import json
import math
import re
import shutil
import subprocess
import tempfile
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

from scripts.aq_run import BUDGET, RECALL_RUNS, SHARE as AQ_SHARE, cohen_kappa
from scripts.golden_check import DOCS as GOLDEN_DOCS, wilson
from scripts.p3_fixedk import MEASURES, best_sizes
from scripts.p4_analyse import SPLITS, in_scope, question_matrix
from scripts.rq5_chunker_compare import FAMILIES as SIZE_CHOICES
from src.chunk.base import MAX_TOKENS, MIN_TOKENS
from src.chunk.chunkers import CHUNKERS
from src.eval.stats import LEVEL, RESAMPLES

PROJECT = Path(__file__).resolve().parents[2]
TAG, CHECKSUMS, OUTPUT = "paper-v1.2", "docs/paper_checksums.txt", "paper_ieee/generated"
CHECKSUMS_LOCK = "docs/paper_checksums_v1.3.txt"  # paper-v1.3 lock (spec v1.2, 2026-11-24): the inputs made after TAG
LATER_LISTS = [f"docs/paper_checksums_v1.{number}.txt" for number in range(5, 14)]  # RQ6, Phase 3, memory check, chunk-size shares, document counts and compute, RQ6 freeze, hardware, push times
KEYS = ["parser", "setting", "doc_id", "question_id"]
DIGITS = dict(zip("0123456789", ["Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"]))
MARKS = ["*", "square*", "triangle*", "diamond*", "o", "square", "triangle"]
INPUTS = {
    "p4_final": "runs/P4-FINAL-20261106-1.json",
    "p4_primary": "data/results/p4/P4-FINAL-20261106-1_primary_setups.csv",
    "p4_primary_documents": "data/results/p4/P4-FINAL-20261106-1_primary_documents.csv",
    "p4_full": "data/results/p4/P4-FINAL-20261106-1_full_setups.csv",
    "p4_tuning_full": "data/results/p4/P4-LOCAL-20261105-1_full_setups.csv",
    "tuning_p4": "data/results/p4/P4-NOINDIAN-20261114-1_p4.csv",
    "tuning_primary": "data/results/p4/P4-NOINDIAN-20261114-1_primary_setups.csv",  # its "all tuning" columns repeat P4-LOCAL-20261105-1
    "held_out_no_indian": "data/results/p4/P4-FINAL-NOINDIAN-20261114-1_p4.csv",
    "size_tuning": "data/results/p3/size_by_source_P3-LOCAL-20261105-4.csv",
    "size_tuning_summary": "data/results/p3/size_by_source_summary_P3-LOCAL-20261105-4.csv",
    "size_final_summary": "data/results/p3/size_by_source_summary_P3-FINAL-20261106-1.csv",
    "fixedk": "data/results/p3/fixedk_tuning.csv",
    "rq5_chunker": "data/results/rq5/P5-LOCAL-20261110-2_chunker.csv",
    "rq5_digital": "data/results/rq5/P5-LOCAL-20261110-1_digital.csv",
    "rq5_scanned": "data/results/rq5/P5-LOCAL-20261111-1_scanned.csv",
    "aq_held_out": "data/results/aq/analysis_held_out.csv",
    "aq_held_out_vs_best": "data/results/aq/analysis_held_out_vs_best.csv",
    "aq_tuning_vs_best": "data/results/aq/analysis_tuning_vs_best.csv",
    "aq_scanned": "data/results/aq/analysis_scanned.csv",
    "aq_scanned_vs_best": "data/results/aq/analysis_scanned_vs_best.csv",
    "aq_f1": "data/results/aq/answers_f1.csv",
    "aq_judgements": "data/results/aq/judgements.jsonl",
    "judge_check": "data/results/aq/judge_check.csv",
    "judge_check_keys": "data/results/aq/judge_check_keys.csv",
    "scores_tuning": f"data/results/p3/{RECALL_RUNS['tuning']}.csv.gz",
    "scores_held_out": f"data/results/p3/{RECALL_RUNS['held_out']}.csv.gz",
    "gold_drop_tuning": "data/results/p3/gold_drop_tuning.csv",
    "gold_drop_final": "data/results/p3/gold_drop_final.csv",
    "split": "pdfs/split.csv",
    "retrievers": "data/results/supplementary-20261114/retriever_summary.csv",
    "compute": "data/results/supplementary-20261114/compute_summary.csv",
    "golden_labels": "data/results/golden_check/labels.csv",
    "golden_sample": "data/results/golden_check/sample.csv",
    "manual": "paper/data/manual_facts.csv",  # removed from the tree on 2026-11-20: read as tagged (TAGGED_INPUTS)
    "p3_final_record": "runs/P3-FINAL-20261106-1.json",
    "p4_tuning_record": "runs/P4-LOCAL-20261105-1.json",
    "p3_tuning_record": "runs/P3-LOCAL-20261105-4.json",
    "fixedk_record": "runs/P3-FIXEDK-20261112-1.json",
    "docling_record": "runs/P1-RQ5-KN01-20261109-4.json",  # the default variant; same pinned install as P1-KN06 (not checksummed)
    "pdfplumber_record": "runs/P1-LOCAL-20261106-1.json",
    "sanity_log": "runs/tests/test_p3_sanity_floor_damage.txt",
    "github_page1": "data/results/supplementary-20261114/github_activity_page1.json",
    "github_page2": "data/results/supplementary-20261114/github_activity_page2.json",
    "chunking_final_record": "runs/P2-P4-KN01-20261105-1.json",
    "aq_sample": "data/results/aq/sample.csv",
    # made after the tag (spec v1.2 "Extension result", "Robustness embedder result", "Held-out set 2: step 4 results")
    "h2_drop": "runs/P4-H2-20261124-1.json",
    "h2_sensitivity": "runs/P4-H2-20261124-2.json",
    "h2_certain": "runs/P4-H2-20261124-3.json",
    "h2_drop_setups": "data/results/p4/P4-H2-20261124-1_primary_setups.csv",
    "h2_sensitivity_setups": "data/results/p4/P4-H2-20261124-2_primary_setups.csv",
    "h2_certain_setups": "data/results/p4/P4-H2-20261124-3_primary_setups.csv",
    "h2_pooled": "data/results/h2/P4-H2-20261124-6_pooled.csv",
    "h2_rq2": "data/results/h2/P4-H2-20261124-7_rq2.csv",
    "h2_exclusion": "data/results/h2/P4-H2-20261124-5_exclusion.csv",
    "h2_exclusion_record": "runs/P4-H2-20261124-5.json",
    "ext_rq1": "data/results/ext/P4-EXT-20261119-2_rq1.csv",
    "rob_rq1": "data/results/rob/P4-ROB-20261120-1_rq1.csv",
    # tracked, added to CHECKSUMS_LOCK on 2026-11-25 (spec v1.2 "paper-v1.3 lock, extended")
    "sweep_tests": "data/results/p3/budget_sweep_tuning_tests.csv",
    "sweep_crossover": "data/results/p3/budget_sweep_tuning_crossover.csv",
    "extension_versus": "data/results/ext/P4-EXT-20261119-2_versus_reference.csv",
    "extension_rules": "data/results/ext/diagnostics/rules_summary.csv",
    "robustness_rq3": "data/results/rob/P4-ROB-20261120-1_rq3.csv",
    "scores_h2": "data/results/p3/P3-H2-20261124-1.csv.gz",
    "aq_tuning": "data/results/aq/analysis_tuning.csv",
    "run_rq5b": "runs/P5-LOCAL-20261110-2.json",
    "run_sweep": "runs/P3-SWEEP-20261118-1.json",
    "run_h2_pdfplumber": "runs/P1-LOCAL-20261122-1.json",
    "run_h2_docling": "runs/P1-H2-KN01-20261122-1.json",
    "run_h2_gold": "runs/P1-H2-GOLD-20261123-1.json",
    "run_h2_droprule": "runs/P1-H2-DROPRULE-20261123-1.json",
    "run_h2_scores": "runs/P3-H2-20261124-1.json",
    "run_docling_headings": "runs/P1-RQ5-KN01-20261109-3.json",  # a variant that leaves the table mode at its default
}
LATER_INPUTS = {  # each must be listed in LATER_LISTS (spec v1.2 notes (bb), (ii), (kk) 5, (ll), (mm))
    "rq6_comparisons": "data/rq6/A-LOCAL-20261209-5_analysis_comparisons.csv",
    "rq6_analysis": "data/rq6/A-LOCAL-20261209-5_analysis.json",
    "rq6_measures": "data/rq6/A-LOCAL-20261209-4_measures.csv",
    "rq6_document_counts": "data/rq6/mmlb_document_counts.json",
    "rq6_manifest": "docs/rq6_manifest.json",  # the freeze: replaced pages and gold pages of the mixed PDFs
    "rq6_freeze": "runs/A-LOCAL-20261207-2.json",
    "compute_all": "data/results/compute/compute_20261222.csv",
    "hardware": "data/results/compute/hardware_20261222.csv",
    "github_later": "data/results/github/github_activity_20261223.json",
    "rq6_haiku": "data/haiku/A-LOCAL-20261209-6_haiku_summary.json",
    "rq6_type_comparisons": "data/rq6/posthoc/A-LOCAL-20261213-3_doc_types_comparisons.csv",
    "rq6_type_groups": "data/rq6/posthoc/A-LOCAL-20261213-3_doc_types_groups.csv",
    "rq6_oracle": "data/rq6/posthoc/A-LOCAL-20261213-2_oracle.csv",
    "closed_book": "data/rq6/posthoc/A-LOCAL-20261216-2_closed_book.csv",
    "memory": "data/rq6/posthoc/A-LOCAL-20261217-3_memory.csv",
    "memory_rows": "data/rq6/posthoc/A-LOCAL-20261217-3_memory_rows.csv",
    "mc_summary": "data/results/rq1_mc/P4-MC-20261213-1_summary.csv",
    "gain_bounds": "data/results/rq1_mc/P4-BOUND-20261213-1_gain_bounds.csv",
    "side_750": "data/results/h2/P4-H2-20261213-7_side.csv",
    "side_750_record": "runs/P4-H2-20261213-7.json",  # names the tuning winner at this budget
    "exclusion_750": "data/results/h2/P4-H2-20261213-8_exclusion.csv",
    "pooled_750": "data/results/h2/P4-H2-20261213-9_pooled.csv",
    "side_2000": "data/results/h2/P4-H2-20261213-13_side.csv",
    "side_2000_record": "runs/P4-H2-20261213-13.json",
    "exclusion_2000": "data/results/h2/P4-H2-20261213-14_exclusion.csv",
    "pooled_2000": "data/results/h2/P4-H2-20261213-15_pooled.csv",
    "chunk_shares": "data/results/chunk_shares/P2-SHARES-20261222-2.csv",
    "bound_record": "runs/P4-BOUND-20261213-1.json",  # the factor of the minimum detectable effect
    "gemini_tool_1": "runs/A-LOCAL-20261208-12.json",  # RQ6 Gemini answer sessions (spec note (bb))
    "gemini_tool_2": "runs/A-LOCAL-20261208-19.json",  # never closed (spec note (mm) 4)
    "gemini_tool_3": "runs/A-LOCAL-20261208-20.json",
    "gemini_baseline_1": "runs/A-LOCAL-20261208-13.json",
    "gemini_baseline_2": "runs/A-LOCAL-20261208-21.json",
    "haiku_first": "runs/A-LOCAL-20261208-15.json",  # Haiku batches: requests per part
    "haiku_first_results": "runs/A-LOCAL-20261208-16.json",
    "haiku_rerun": "runs/A-LOCAL-20261208-22.json",
    "haiku_rerun_results": "runs/A-LOCAL-20261208-23.json",
    "closed_sample": "runs/A-LOCAL-20261213-5.json",
    "gemini_closed": "runs/A-LOCAL-20261216-1.json",
    "gemini_memory": "runs/A-LOCAL-20261217-1.json",
    "run_rq6_kaggle": "runs/A-LOCAL-20261208-1.json",  # RQ6 index of the tool, on Kaggle
    "run_rq6_laptop": "runs/A-LOCAL-20261208-18.json",  # RQ6 baseline contexts, on the laptop
}
OPTIONAL_INPUTS = {  # not distributed (question text): checked only where the file is present, so a fresh clone builds without it
    "rq6_dataset": "data/external/mmlongbench_doc/data/train-00000-of-00001.parquet"}
INPUTS |= LATER_INPUTS | OPTIONAL_INPUTS
LOCK_EXTENDED = {"scores_h2", "sweep_tests", "sweep_crossover", "extension_versus", "extension_rules", "robustness_rq3", "run_sweep",
                 "run_h2_pdfplumber", "run_h2_docling", "run_h2_gold", "run_h2_droprule", "run_h2_scores", "run_docling_headings"}
TAGGED_INPUTS = {"manual", "split"}  # removed or extended (held-out 2 rows) since the tag: read with git show <TAG>:<path>, checked against the tagged checksum file
AFTER_TAG = LOCK_EXTENDED | {key for key in INPUTS if key.startswith(("h2_", "ext_", "rob_"))}  # checked against CHECKSUMS_LOCK
H2_SETS = {"h2_drop": "Drop rule", "h2_sensitivity": "Sensitivity", "h2_certain": "Certain-only"}  # gold variants, spec v1.2
# The tag freezes the result files (through the checksum file), the checksum file, the spec and the study code the
# generator imports constants from. After the tag, src/ gained new chunkers (extension, agent): additions are allowed,
# but no line of these files may be removed or changed since the tag. Paper code may change without a re-tag.
CODE_AT_TAG = ["src/chunk/base.py", "src/chunk/chunkers.py", "src/eval/stats.py", "scripts/p4_analyse.py", "scripts/aq_run.py",
               "scripts/golden_check.py", "scripts/p3_fixedk.py"]
SPEC = "spec/spec_v1.2.md"  # read as tagged (git show <TAG>:spec/spec_v1.2.md), so its content is fixed by the tag
# Deviations, corrections and disclosures recorded in the spec: each row is anchored to spec lines (a heading is matched as
# the whole line, other anchors as part of one line); the first anchor that carries a date dates the row. The selection
# and the one-line summaries are the paper's; the generator refuses a row whose anchors are not each on exactly one line.
DEVIATIONS = [
    ("deviation", ["Written on 2026-11-03, before any new document is opened.", "Deviation note: 12 of its 13 documents"],
     "Tree structure of most documents in the first part of held-out set 1 seen while designing the tree method (no questions, answers or scores)."),
    ("deviation", ["- A13 (2026-11-04, after the first dev scores"],
     "Line blocks for pdfplumber added to the tree method after the first development scores; the earlier version is kept."),
    ("deviation", ["- S14 floor, result and amendment (2026-11-05)"],
     "Floor test failed under the pre-written rule; rule amended to paired differences; both results reported."),
    ("deviation", ["- S10 amendment (2026-11-05, before any P4 result)"],
     "Tie rule changed to paired per-document differences, before any RQ1 result."),
    ("deviation", ["## Research question added 2026-11-05 (scope and method decided after P3 is complete)"],
     "RQ5 added after the tuning scores were complete."),
    ("deviation", ["## Grid extension after the first official run (2026-11-05)"],
     "Chunk-size grid extended after the tuning results were seen (tuning-only work)."),
    ("deviation", ["## Method 1 v1.2: A9 cap on the whole prefix (2026-11-05)"],
     "Prefix-cap fault in the tree method fixed; prefix settings re-made; the old outputs kept as superseded."),
    ("deviation", ["## P4 analysis rules, amended after the first dev run (2026-11-05)"],
     "RQ1 rules amended after the tuning development run: split-half oracle; cost no longer breaks ties."),
    ("correction", ["- Correction (2026-11-06): H1 = held_out (11) + held_out_hindi (2)."],
     "Count of the first part of held-out set 1 corrected: the Hindi pair is part of it."),
    ("deviation", ["- P4-KN01 (2026-11-06): 49 of 50 settings complete"],
     "Semantic chunker left out of the held-out evaluation (out of GPU memory)."),
    ("deviation", ["## Held-out gold (2026-11-06), made before any held-out scoring", "After scoring, p4_analyse got a --settings option"],
     "An option naming the pre-registered primary choice set added after held-out scoring; analysis functions unchanged."),
    ("deviation", ["- Correction before running (2026-11-08)"],
     "RQ5(a) table-mode variant redefined before running."),
    ("deviation", ["## RQ5(a) result (2026-11-10)", "- replace_broken_text not run"],
     "One planned RQ5(a) parser variant not run: the option does not exist for the default OCR engine."),
    ("deviation", ["## RQ5(b) design, written before the analysis (2026-11-10)", "Specified after the held-out scores existed (disclosed)"],
     "RQ5(b) specified after the RQ1 held-out scores existed: second use of the held-out set."),
    ("deviation", ["## Answer-quality check (AQ), design frozen before running (2026-11-10)", "Uses the held-out set a third time"],
     "Answer-quality check (RQ4) added: third use of the held-out set."),
    ("correction", ["## Correction to RQ5(a) scanned results (2026-11-11)"],
     "Scanned answer lists were stored as characters; the scanned RQ5(a) result withdrawn and recomputed."),
    ("deviation", ["- AQ judge amendment (2026-11-11)"], "Answer judge replaced by an open-weight model."),
    ("deviation", ["- AQ judge amendment (2026-11-11)", "same 40-case human check with the 80% pass mark and kappa."],
     "AQ human check extended from 20 to 40 cases, first in code that judged with the answering model; no note gives a "
     "reason (the 40 cases were drawn as one sample). The judge amendment was first committed with the check's result."),
    ("deviation", ["- AQ judge check (2026-11-12)"],
     "The judge failed its human check; a second, non-blind pass; the judge kept as a secondary measure only."),
    ("deviation", ["## RQ5(a) scanned variants: two variants are copies of the default (correction, 2026-11-12)"],
     "Two scanned OCR variants identical to the default; removed from the comparison family."),
    ("deviation", ["## Scope: Hindi (decision, 2026-11-12)"],
     "Hindi track not evaluated (no question source); no multilingual claim."),
    ("correction", ["## Errata (2026-11-12)"], "Errata: Holm p bounds, a wrong duplicate claim, superseded scanned numbers."),
    ("correction", ["## Errata (2026-11-14)"], "Erratum: the digital sample size in RQ5(a)."),
    ("correction", ["## Errata (2026-11-14, fixed-k)"], "Erratum: the fixed-k winners included superseded settings."),
    ("deviation", ["## Supplementary analyses for the paper (2026-11-14), read-only, descriptive",
                   "The 1,661 earlier answers come from the unpaced code"],
     "@AQUnrecordedAnswers@ of @AQAnswers@ answer-quality answers were made by an earlier code version and have no run record."),
    ("deviation", ["## GOLDEN_200 validity check stopped after batch 1 (2026-11-14), deviation"],
     "Validity check of the Indian questions stopped after its first batch; planned expansion and reason review not done."),
    ("disclosure", ["## AQ judge check: first-pass labels overwritten in place (reporting, added 2026-11-14)"],
     "First-pass judge-check labels were overwritten; the recorded first-pass agreement cannot be recomputed."),
]
LATER_DISCLOSURES = [  # recorded after the tag, or named only later: anchored to the working spec, same rules
    ("deviation", ["## AQ result (2026-11-12)", "- Primary measure token F1 (document means"],
     "Token F1 and containment, not in the frozen answer-quality design, used as primary measures; the judge was the design's only measure."),
    ("correction", ["## Errata (2026-11-15, distributed data)"],
     "Erratum: some tracked files hold dataset text, and the repository then had no license file."),
    ("correction", ["## Errata (2026-11-18)"], "Erratum: a duplicated selection rule; one answer-quality difference rounded wrongly."),
    ("deviation", ["- Amendment before running (2026-11-18): the Holm family"],
     "RQ3 control: the Holm family narrowed to the tested comparisons before running."),
    ("deviation", ["## Scope: planned chunkers not in the final grid (2026-11-18), reporting"],
     "Four chunkers planned in specification v1.1 were not in the main grid, with no written reason at the time."),
    ("deviation", ["## Extension: the five planned items, built after the main study (2026-11-18), design before any code"],
     "Planned items built after the main study, on tuning data only."),
    ("deviation", ["- Amendment before any code (2026-11-18):"],
     "Extension amended before any code: overlap compared at one size only; our own definition of the dynamic chunker."),
    ("deviation", ["- Amendment before any score (2026-11-18), paragraph_group"], "Extension: the paragraph chunker defined for Docling only."),
    ("deviation", ["- Decision before any recall (2026-11-18), method 1 v2 (cross-references)"],
     "Cross-references for the tree method built, then left out of the scored extension before any recall."),
    ("deviation", ["## Robustness embedder: nomic-embed-text-v1.5, design before any code (2026-11-19)",
                   "- Two corrections to the first draft, made before any code"],
     "Second embedder: the number of new setups and the RQ2 comparison set corrected before any code."),
    ("deviation", ["- Clarification before the Kaggle run (2026-11-19), robustness embedder"],
     "Second embedder loaded through a built-in class instead of remote code; checked to give the same vectors."),
    ("deviation", ["## Held-out set 2: correction and PDF sources (2026-11-20)"],
     "Held-out set 2: the CUAD and OHR-Bench design replaced by PeerQA before any document was drawn or opened."),
    ("deviation", ["## Held-out set 2: ViDoRe V3 (replaces PeerQA), design before any document is opened (2026-11-20)"],
     "Held-out set 2: PeerQA replaced by ViDoRe V3; no PeerQA PDF was downloaded or opened."),
    ("disclosure", ["## Held-out set 2: extraction (pdfplumber on the laptop, Docling as H2-KN01), design before running (2026-11-22)",
                    "- Disclosure: the pdfplumber extraction P1-LOCAL-20261122-1 ran before"],
     "Held-out set 2: the pdfplumber extraction ran before its access-gate edits were committed."),
    ("disclosure", ["## Held-out set 2: Docling H2-KN01 imported; Industrial pages without text (2026-11-23, found after the run)"],
     "Held-out set 2: pages without text found after the Docling run; nothing re-run."),
    ("deviation", ["## Held-out set 2: gold implementation (scripts/h2_gold_boxes.py), design before running (2026-11-23)"],
     "Held-out set 2: our later plan for the gold code fixed certain-only gold in place of the drop rule named earlier."),
    ("deviation", ["## Held-out set 2: gold rule amendment (2026-11-23, after gold counts, before any score)"],
     "Held-out set 2: the drop rule made primary and certain-only a sensitivity check, after gold counts, before any score."),
    ("deviation", ["- Clarification (2026-11-24, before any held-out 2 score): RQ2 uses"],
     "RQ2 on held-out set 2 read per parser instead of over all setups together, before any score."),
    ("disclosure", ["Fig. rq3 (2026-11-25): descriptive re-aggregation"],
     "The RQ3 figure leaves out two questions without fixed-k rows; display only."),
    ("disclosure", ["## RQ2 on tuning is descriptive (disclosure, 2026-11-25)"],
 "Tuning RQ2 is descriptive (per source, all in-scope settings, no test), as it was defined after the tuning scores; the "
     "confirmatory rule is tested on held-out set 2 only."),
    ("deviation", ["## Planned RQ1 at budgets 750 and 2,000: not run (2026-11-25)", "3. RQ1 at 750 and 2,000 tokens: spec v1 set the budgets"],
     "Planned secondary RQ1 analyses at budgets 750 and 2,000 not run with the main analysis; run on 13 December, after the 1,250-token results were known."),
    ("deviation", ['## "Gap captured" and "Cost ratio" of the agent: not computed (2026-11-25)'],
     "Planned measures of a per-document selection method (gap captured, cost ratio) not computed: none was built after NO-GO."),
    ("deviation", ["## Page and langchain_default as reference loss: not reported for RQ1 (2026-11-25)"],
     "Planned RQ1 reference loss of page and LangChain-default chunking not reported."),
    ("deviation", ["## LlamaParse comparison: dropped (2026-11-25)"], "Planned LlamaParse comparison dropped: extracted, never scored."),
    ("deviation", ["## Backup embedders (Cohere API, Qwen3-Embedding-0.6B): not run (2026-11-25)"], "Backup embedders not run."),
    ("deviation", ["## Hit@B, Full@B, Hit@5 and Hit@10: computed, not analysed (2026-11-25)"],
     "Planned Hit@B, Full@B, Hit@5 and Hit@10 computed but not analyzed."),
    ("correction", ["## Erratum (2026-11-25): best size of held-out CUAD"], "Erratum: a best chunk size of held-out CUAD given at the wrong budget."),
]
RQ6_NOTE, FF_NOTE, KK_NOTE = "RQ6 test, agent run 3 (specified 7 Dec 2026", "(ff) Analyses defined before they are run (13 Dec 2026)", "(kk) Errata and deviations (17 Dec 2026)"
DECEMBER_ROWS = [  # spec notes after 25 November, second part of the table: same rules
    ("disclosure", ["Note (26 Nov 2026): test4.py took the agent's default chunker"],
     "Agent test: the first run used the tree chunker, the tool's default until 24 November; repeated with the new default, both runs kept."),
    ("deviation", [RQ6_NOTE], "RQ6 added after pre-registration; its design was fixed before any code or run."),
    ("disclosure", ["Note (7 Dec 2026): AT4 run 2 is complete"],
     "Agent test, second run: answers stopped by a rate limit on 27 November and continued on 7 December; the hosted model may have changed in between."),
    ("deviation", ["Clarification before any run (7 Dec 2026), RQ6 test: (i) the first freeze attempt stopped"],
     "RQ6: the first freeze stopped on a drawn contract identical to a PDF already used; copies were then excluded by file hash and the contracts drawn from the smaller pool."),
    ("deviation", ["Amendment before any scoring run (7 Dec 2026), RQ6 test: answer models", "(p) Second answer model: Claude Haiku 5.5"],
     "RQ6: a second answer model (Claude Haiku 5.5) added as a check outside the Holm family, before any scoring run."),
    ("deviation", ["Clarification before any run (7 Dec 2026), RQ6 test: (t) the Haiku RQ4 re-answer"],
     "RQ4 questions, held-out set 1 included, answered again by Claude Haiku 5.5: fourth use of held-out set 1; no locked result changed."),
    ("deviation", ["Clarification before any scoring run (7 Dec 2026), RQ6 test: (u) The Haiku trial"],
     "Claude Haiku's output cap raised after a trial cut answers off; the shared not-found rule understates its refusals."),
    ("correction", ["## Correction (8 Dec 2026), RQ6 test"],
     "RQ6: an amendment splitting the run and closing its failure paths was written after the Kaggle run had started; it applies only to the later steps."),
    ("deviation", ["Clarification before any re-run (8 Dec 2026), RQ6 test: (y)"],
     "RQ6: the code crashed on baseline PDFs without a text layer; fixed, and their contexts and answers made again with an empty context, before any result was looked at."),
    ("disclosure", ["## Post hoc Monte Carlo sensitivity check (8 Dec 2026), RQ1", "The code review found that p4_analyse.py shares one random generator"],
     "The RQ1 oracle breaks ties by setup name, and one random generator is shared between analyses; checked post hoc with @RobSeedsPerScope@ seeds and random ties."),
    ("disclosure", ["## Clean re-runs of six records with uncommitted changes (8 Dec 2026), reporting only", "- All 14 comparisons are IDENTICAL; no result changes."],
     "Six run records behind paper numbers had uncommitted changes; clean re-runs gave identical outputs."),
    ("disclosure", ["(aa) Note (9 Dec 2026), RQ6 test"],
     "RQ6 laptop steps ran with an uncommitted notebook they do not use; the offline steps were re-run from a clean commit with identical outputs, the answers were not."),
    ("disclosure", ["(cc) Note (9 Dec 2026), RQ6 test, disclosures found while locking", "1. Duplicate document: SAO-StudentSupport_Guidebook-Content.pdf"],
     "RQ6: two MMLongBench-Doc files are the same document and count as two; they never enter the same comparison."),
    ("disclosure", ["(dd) Note (9 Dec 2026), RQ6 test", "2. The Docling model weights used on Kaggle were not recorded"],
     "RQ6: the Docling model weights used on Kaggle were not recorded; the parsed texts are locked."),
    ("disclosure", ["(ee) Note (13 Dec 2026), checks after the RQ6 lock", "2. The gold files (data/gold, not in git) gained rows"],
     "The gold version recorded for held-out set 1 scoring is no longer on disk; later copies have identical rows, and re-scoring reproduces the locked scores."),
    ("deviation", [FF_NOTE], "Post hoc analyses defined after the main results were known: RQ1 seeds, bounds, other budgets and RQ6 PDFs; RQ6 by document type; closed-book check."),
    ("deviation", ["(gg) Note (13 Dec 2026), note (ff) item 3", "1. At 750 a setup fits only if its largest chunk"],
     "RQ1 at 750 tokens: the tuning winner does not fit on held-out set 2, so its gaps there and pooled are not computable; decided after the 750-token outputs were seen."),
    ("disclosure", ["(hh) Note (13 Dec 2026), note (ff) item 8"], "Closed-book check: the first run failed on an invalid key and gave no answer; run once more, the failed run kept."),
    ("disclosure", [KK_NOTE, "1. Gold drop-rule threshold (F01)."],
     "The gold drop-rule threshold was fitted partly on placements from held-out set 1 and failed its check on pdfplumber; it defines the primary gold of held-out set 2 only."),
    ("deviation", [KK_NOTE, "2. Hand review after the split lock (F02)."],
     "Gold placements of some held-out set 1 questions reviewed by hand on 29 October, after the split was locked, without recorded permission and before any score."),
    ("correction", [KK_NOTE, "3. Correction to X10 (F03)."],
     "Erratum: a held-out Indian document called never used was chunked in development runs, and its text sent to Gemini, before the held-out guard; no score was computed."),
    ("disclosure", [KK_NOTE, '4. "Written before" (F04).'],
     "The designs of RQ5(b) and the fixed-k diagnostic and the extension clarifications were first committed with their results, so git cannot show that they came first."),
    ("correction", [KK_NOTE, "8. Note (u) corrected (F15)."],
     "Erratum: RQ4 Gemini answers used the default thinking and output length, not the output cap of the later answer runs."),
    ("deviation", [KK_NOTE, "9. Single runs (F16), deviation from spec v1"], "All answer-model results come from a single run; the specification planned two to three."),
    ("deviation", [KK_NOTE, "10. Questions per PDF (F17), spec v1"],
     "The planned rule of questions in proportion to document length not applied; questions are averaged within each document first."),
    ("correction", [KK_NOTE, "11. Judge revision (F18)."], "Erratum: the exact revision of the judge model was not recorded, although a note says it was; the judge run has no run record."),
    ("disclosure", [KK_NOTE, "12. Known code limitations, not changed (F32-F35)"], "Four known code limitations left unchanged; none affects a reported number."),
    ("deviation", [KK_NOTE, "13. Memory check (post hoc, descriptive)"], "Memory check added after the closed-book check, which tests only whether the model follows the instruction."),
    ("disclosure", ["(ll) Note (17 Dec 2026), memory check"], "Memory check: the answers ran with uncommitted audit documents (no code); the analysis was re-run from a clean commit with identical outputs."),
    ("disclosure", ["(mm) Note (20 Dec 2026), reporting only", "1. F06, clean re-runs of the five null-commit steps"], "Five steps whose records name no commit were re-run from a clean commit with identical outputs."),
    ("disclosure", ["(mm) Note (20 Dec 2026), reporting only", "4. Run record A-LOCAL-20261208-19"],
     "RQ6: the record of one Gemini answer session was never closed, so its answers are counted from the answers file only."),
    ("correction", ["(oo) Note (22 Dec 2026), reporting only", '3. Correction of the wording: read alone, "max 602" is wrong.'],
     "Erratum: the largest chunk of LangChain's splitter at 256 tokens has @ChunkSizeHeldOutTwoDoclingLargest@ tokens; an earlier note gave the next largest, @ChunkSizeHeldOutTwoDoclingNextLargest@."),
]
# The table is longer than a page: a second float with the same number.
DEVIATIONS_CONTINUED = "\n".join([r"\end{table*}", r"\begin{table*}[!tp]", r"\addtocounter{table}{-1}", r"\centering",
                                  r"\caption{Deviations, corrections and disclosures (continued): after 25 November 2026.}", r"\scriptsize", ""])
SIZE_FAMILIES = {"fixed_token": r"fixed_token_size(\d+)_overlap0_noprefix", "recursive": r"recursive_size(\d+)_overlap0_noprefix",
                 "langchain_recursive": r"langchain_recursive_size(\d+)_overlap0_noprefix", "method1_tree": r"method1_tree_T(\d+)_noprefix"}
IST = timezone(timedelta(hours=5, minutes=30))  # the timeline (Appendix A3) reports Indian Standard Time
SPEC_COMMITS = {"DateSpecVone": ("607d29c", "spec/spec_v1.md"), "DateSpecVoneOne": ("de4aff3", "spec/spec_v1.1.md"),
                "DateSpecVoneTwo": ("b1bd7d1", "spec/spec_v1.2.md")}  # the commit that first adds each spec file
LOCK_TAG = "paper-v1.3.1"  # freezes the files made after TAG
DROP_RULE = "configs/gold_drop_rule.json"
CHEAPEST_TIE_RUN = "runs/tests/dev_p4_v1_cheapest_tie_rule_P4-LOCAL-20261105-1.json"
RULE_COMMITS = {"HeldOutPlan": ("305da55", "p3_final_record"), "HTwoAnalysis": ("c36f7e5", "run_h2_scores"), "HTwoGoldRule": ("b54b92c", "run_h2_scores"),
                "HTwoClarification": ("38bac40", "run_h2_scores")}  # the commits that fixed the pre-registered rules, and the scoring run each must precede
SCORER_TAG, SCORER_COMMIT = "scorer_v1", "448173c"


class Inputs:
    """Read access to the verified inputs by key, relative to a project root."""

    def __init__(self, root):
        self.root = Path(root)

    def path(self, key):
        return self.root / INPUTS[key]

    def raw(self, key):
        """The input's bytes: from the paper tag for TAGGED_INPUTS, else from the working copy."""
        if key in TAGGED_INPUTS:
            return subprocess.run(["git", "-C", str(self.root), "show", f"{TAG}:{INPUTS[key]}"], capture_output=True, check=True).stdout
        return self.path(key).read_bytes()

    def csv(self, key, **options):
        return pd.read_csv(io.BytesIO(self.raw(key)) if key in TAGGED_INPUTS else self.path(key), **options)

    def text(self, key):
        return self.raw(key).decode("utf-8")

    def json(self, key):
        return json.loads(self.path(key).read_text(encoding="utf-8"))

    def jsonl(self, key):
        return pd.DataFrame([json.loads(line) for line in self.path(key).read_text(encoding="utf-8").splitlines()])

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True, check=True).stdout.strip()

    def commit_time(self, commit):
        """Commit time of a commit (its hash fixes its content, so git is its own checksum)."""
        return datetime.fromisoformat(self.git("show", "-s", "--format=%cI", commit))

    def added_in(self, path):
        """The commit that first added a file."""
        return self.git("log", "--diff-filter=A", "--format=%h", "--", path).splitlines()[-1]

    def tag_commit(self, tag):
        return self.git("rev-parse", "--short", f"{tag}^{{commit}}")

    def tagged_file(self, path):
        """A tracked file as it is at the paper tag."""
        return self.git("show", f"{TAG}:{path}")

    def changed_since_tag(self, paths):
        """Files whose diff against the paper tag removes or changes a line (pure additions are allowed), and paths
        that are missing."""
        diff = self.git("diff", "--unified=0", TAG, "--", *paths)
        edited = [re.search(r"a/(\S+)", part).group(1) for part in diff.split("diff --git ")[1:]
                  if any(line.startswith("-") and not line.startswith("---") for line in part.splitlines())]
        return edited + [f"{path} (missing)" for path in paths if not (self.root / path).exists()]


# --- checks -------------------------------------------------------------------------------------------------------

def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def listed_checksums(text):
    """path -> SHA-256 from a sha256sum file; comment and blank lines skipped."""
    entries = [line.split(maxsplit=1) for line in text.splitlines() if line.strip() and not line.startswith("#")]
    return {path.lstrip("*").strip(): digest for digest, path in entries}


def checksum_lists(root, key, tag_check=True):
    """{list: its entries} an input is checked against: CHECKSUMS as tagged (frozen at TAG), CHECKSUMS_LOCK (AFTER_TAG), or
    every list of LATER_LISTS that names it (LATER_INPUTS; {} if none does)."""
    def listing(path):
        text = Inputs(root).git("show", f"{TAG}:{path}") if tag_check and path == CHECKSUMS else (Path(root) / path).read_text(encoding="utf-8")
        return listed_checksums(text)
    paths = LATER_LISTS if key in LATER_INPUTS | OPTIONAL_INPUTS else [CHECKSUMS_LOCK if key in AFTER_TAG else CHECKSUMS]
    return {path: listed for path in paths if INPUTS[key] in (listed := listing(path))}


def verify(root, keys, tag_check=True):
    """Exit with every problem listed if an input is in no checksum list it may be checked against, is missing, or
    differs from a list that names it."""
    read, problems = Inputs(root), []
    for key in sorted(keys):
        relative, lists = INPUTS[key], checksum_lists(root, key, tag_check)
        if not lists:
            problems.append(f"not covered by any checksum list: {relative}")
        elif not (key in TAGGED_INPUTS or read.path(key).exists()):
            problems.append(f"missing: {relative}")
        else:
            actual = hashlib.sha256(read.raw(key)).hexdigest()
            problems += [f"checksum mismatch: {relative}\n  listed {listed[relative]} ({path})\n  actual {actual}"
                         for path, listed in lists.items() if listed[relative] != actual]
    if problems:
        raise SystemExit("inputs failed verification; nothing written:\n" + "\n".join(problems))


def check_tag(root):
    """The paper tag (TAG) must exist with its checksum file; every entry listed there must still be listed unchanged
    in the working copy, except files removed from the tree, which are read as tagged (TAGGED_INPUTS)."""
    try:
        tagged = subprocess.run(["git", "-C", str(root), "show", f"{TAG}:{CHECKSUMS}"], capture_output=True, check=True, text=True).stdout
    except subprocess.CalledProcessError:
        raise SystemExit(f"tag {TAG} (with {CHECKSUMS}) not found: results are not frozen yet; nothing run")
    current = listed_checksums((Path(root) / CHECKSUMS).read_text(encoding="utf-8"))
    tagged_only = {INPUTS[key] for key in TAGGED_INPUTS}
    changed = [path for path, digest in listed_checksums(tagged).items() if path not in tagged_only and current.get(path) != digest]
    if changed:
        raise SystemExit(f"{CHECKSUMS} changed since {TAG} for: {changed}; nothing run")


# --- formatting ---------------------------------------------------------------------------------------------------

def fixed(value, places=3):
    text = f"{value:.{places}f}"
    return f"$-${text[1:]}" if text.startswith("-") else text


def signed(value, places=3):
    """A difference or gap with its sign always shown: '+0.001', '$-$0.007'."""
    text = fixed(value, places)
    return text if text.startswith("$-$") else f"+{text}"


def interval(low, high, places=3):
    return f"[{fixed(low, places)}, {fixed(high, places)}]"


def holm_text(holm_p, comparisons):
    """A Holm p of 0 means no resample crossed zero: report the bound 2 / RESAMPLES x comparisons, rounded up."""
    if holm_p > 0:
        return fixed(holm_p)
    return f"$<$~{math.ceil(2 / RESAMPLES * comparisons * 100) / 100:.2f}"


def escape(text):
    return str(text).replace("\\", r"\textbackslash{}").replace("_", r"\_").replace("%", r"\%").replace("&", r"\&")


FAMILIES = [("langchain_recursive", "LC"), ("langchain_default", "LC-def"), ("method1_tree", "M1"), ("fixed_token", "FT"),
            ("recursive", "Rec"), ("sentence", "Sent"), ("semantic", "Sem"), ("llm_regex", "LLM"),
            ("page", "Page")]  # longer names first: langchain_recursive before recursive
PARSERS = {"docling": "D", "docling_ocr_tesseract": "D-Tess", "pdfplumber": "P"}
DISPLAY = {"held_out": "Held-out set 1", "tuning": "Tuning", "bm25": "BM25", "dense": "Dense", "hybrid": "Hybrid",
           "primary": "Primary", "full": "Full", "original": "Original", "study": "Study runs", "tests": "Test runs",
           "docling": "Docling", "pdfplumber": "pdfplumber"}


def display(code):
    """The label a table shows for a code name (split, retriever, choice set, parser, run group)."""
    return DISPLAY.get(code, escape(code))
KEY = {}  # short code -> (kind, full name); filled while building, written as the appendix key table
KINDS = {"parser": "Parsers", "family": "Chunker families", "setting": "Chunker settings", "docling setting": "Docling settings",
         "pdfplumber setting": "pdfplumber settings", "document": "Documents"}  # key groups, in this order


def register(name, kind, full):
    if KEY.get(name, (kind, full)) != (kind, full):
        raise ValueError(f"short name {name} would stand for both {KEY[name][1]} and {full}")
    KEY[name] = (kind, full)
    return escape(name)


def short(setup):
    """The one short-name scheme of every table and figure: parser letter / setting code, the code being the family
    code and size, '+p' for the heading prefix, 'o<n>' for an overlap: 'pdfplumber/method1_tree_T384_noprefix' ->
    'P/M1-384'. The key lists the parser letters and the setting codes once each."""
    parser, setting = setup.split("/", 1) if "/" in setup else ("", setup)
    family, code = next((family, code) for family, code in FAMILIES if setting.startswith(family))
    rest = setting[len(family):]
    size, overlap, run = (re.search(pattern, rest) for pattern in (r"(?:_size|_T|_sentences)(\d+)", r"_overlap(\d+)", r"_run(\d+)"))
    text = (code + (f"-{size.group(1)}" if size else "") + (f"o{overlap.group(1)}" if overlap and overlap.group(1) != "0" else "")
            + (f"-r{run.group(1)}" if run else "") + ("+p" if rest.endswith("_prefix") else ""))
    code = register(text, "setting", setting)
    return f"{PARSERS[parser]}/{code}" if parser else code


def erratum_name(setting):
    """A fixed-k setting by its short name; a superseded one ('_v11') marked with its version."""
    version = re.search(r"_v(\d)(\d)$", setting)
    name = short(setting[:version.start()] if version else setting)
    return f"{name} (v{version[1]}.{version[2]})" if version else name


def target_size(setup):
    """The target chunk size in tokens that a setup's name holds; an error for setups without one (sentence, page)."""
    return int(re.search(r"_(?:size|T)(\d+)_", setup)[1])


def short_family(family, parser):
    """A chunker family on one parser (RQ5 rows): 'langchain_recursive', 'docling' -> 'D/LC'."""
    return f"{PARSERS[parser]}/{register(dict(FAMILIES)[family], 'family', family)}"


def short_variant(variant):
    """A parser setting (RQ5 rows): 'docling_ocr_off' -> 'D/ocr off'."""
    parser, rest = variant.split("_", 1)
    return f"{PARSERS[parser]}/{register(rest.replace('_', ' '), f'{parser} setting', rest)}"


def short_document(doc):
    """A GOLDEN_200 document by the study's label: 'indian_d3_fundamental_rules' -> 'D3' (scripts.golden_check.DOCS)."""
    return register(GOLDEN_DOCS[doc].split("_")[0], "document", doc)


PLACEHOLDERS = ["n", "m"]


def setting_pattern(code, full):
    """A chunker setting's code and full name with their shared numbers replaced by placeholders, e.g. ('Rec-256o64',
    'recursive_size256_overlap64_noprefix') -> ('Rec-{n}o{m}', 'recursive_size{n}_overlap{m}_noprefix'). Numbers inside the
    family code or name (M1, method1) are not placeholders; the numbers must match in order, or the pattern is refused."""
    family, family_code = next((family, family_code) for family, family_code in FAMILIES if full.startswith(family))
    code_rest, full_rest = code[len(family_code):], full[len(family):]
    values = re.findall(r"\d+", code_rest)
    for placeholder, value in zip(PLACEHOLDERS, values):
        code_rest, found = re.subn(rf"(?<!\d){value}(?!\d)", "{" + placeholder + "}", code_rest, count=1)
        full_rest, matched = re.subn(rf"(?<!\d){value}(?!\d)", "{" + placeholder + "}", full_rest, count=1)
        if not (found and matched):
            raise ValueError(f"short code {code} and full name {full} do not share their numbers")
    return family_code + code_rest, family + full_rest


def with_placeholders(text, code):
    """LaTeX for a pattern: placeholders in math italics, the rest as plain (code=False) or typewriter (code=True) text."""
    pieces = re.split(r"\{([nm])\}", text)
    return "".join(f"${piece}$" if index % 2 else ((r"\texttt{" + escape(piece) + "}") if code and piece else escape(piece))
                   for index, piece in enumerate(pieces))


def key_table():
    """Appendix key: every short name used in a table or figure, grouped by kind, with what it stands for. Chunker
    settings are listed once per naming pattern (n, m: the numbers in the name), since the full grid lists every setting."""
    patterns = sorted({setting_pattern(name, full) for name, (kind, full) in KEY.items() if kind == "setting"})
    named = [(name, (kind, full)) for name, (kind, full) in sorted(KEY.items()) if kind != "setting"]
    rows = {"setting": [[with_placeholders(code, False), with_placeholders(full, True)] for code, full in patterns]}
    entries = [(letter, ("parser", parser)) for parser, letter in PARSERS.items()] + named
    groups = {label: rows.get(each) or [[escape(name), "\\texttt{" + escape(full) + "}"] for name, (kind, full) in entries if kind == each]
              for each, label in KINDS.items()}
    unknown = {kind for name, (kind, full) in entries} - set(KINDS)
    if unknown:
        raise ValueError(f"short-name kinds without a key group: {sorted(unknown)}")
    return grouped_tabular("ll", ["Short", "Full name"], {label: rows for label, rows in groups.items() if rows})


def letters(text):
    """A LaTeX-safe macro part: digits spelled out, other characters dropped, words capitalised."""
    words = re.split(r"[^A-Za-z0-9]+", "".join(f" {DIGITS[char]} " if char.isdigit() else char for char in str(text)))
    return "".join(word[:1].upper() + word[1:] for word in words if word)


def macro(name, value, source=""):
    if not re.fullmatch(r"[A-Za-z]+", name):
        raise ValueError(f"macro name must be letters only: {name}")
    value = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "{,}", str(value))  # 1{,}250: no space after the comma in math mode
    return f"\\newcommand{{\\{name}}}{{{value}}}" + (f"  % {source}" if source else "")


COUNT_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]


def word_forms(numbers):
    """\\<Name>Word for every whole-number macro: zero to ten as a word, larger values as they are (writing rule 6.8)."""
    whole = {name: (str(value), source) for name, (value, source) in numbers.items() if re.fullmatch(r"\d+|\d{1,3}(?:,\d{3})+", str(value))}
    return {f"{name}Word": (COUNT_WORDS[int(value)] if len(value) < 3 and int(value) <= 10 else value, source) for name, (value, source) in whole.items()}


def tabular(columns, header, rows):
    lines = [f"\\begin{{tabular}}{{{columns}}}", r"\toprule", " & ".join(header) + r" \\", r"\midrule"]
    lines += [" & ".join(str(cell) for cell in row) + r" \\" for row in rows]
    return "\n".join(lines + [r"\bottomrule", r"\end{tabular}", ""])


def grouped_tabular(columns, header, groups):
    """A table whose rows sit under group subheadings (an italic row across all columns) instead of a group column."""
    width = len(header)
    lines = [f"\\begin{{tabular}}{{{columns}}}", r"\toprule", " & ".join(header) + r" \\"]
    for group, rows in groups.items():
        lines += [r"\midrule", f"\\multicolumn{{{width}}}{{l}}{{\\emph{{{group}}}}}" + r" \\"]
        lines += [" & ".join(str(cell) for cell in row) + r" \\" for row in rows]
    return "\n".join(lines + [r"\bottomrule", r"\end{tabular}", ""])


def coordinates(points, x_places=1, y_places=3):
    return " ".join(f"({x:.{x_places}f},{y:.{y_places}f})" if not isinstance(x, str) else f"({x},{y:.{y_places}f})"
                    for x, y in points)


# --- builders: each returns ({generated path: text}, {macro name: (value, source)}) --------------------------------

def primary_choice_set(setups):
    """RQ1's primary choice set from its setup names (parser/setting): the number of settings, which must be the same
    on every parser, the sizes of the size-based settings, and the sentence-window length."""
    by_parser = pd.Series(list(setups)).str.split("/", expand=True).groupby(0)[1].apply(frozenset)
    if by_parser.nunique() != 1:
        raise ValueError("the primary choice set differs between parsers")
    settings = sorted(by_parser.iloc[0])
    sizes = sorted({int(size) for name in settings for size in re.findall(r"(?:size|_T)(\d+)", name)})
    windows = sorted({int(window) for name in settings for window in re.findall(r"sentences(\d+)", name)})
    if len(windows) != 1:
        raise ValueError("the primary choice set should hold exactly one sentence-window length")
    source = INPUTS["p4_primary"]
    return {"RQonePrimarySettings": (len(settings), source),
            "RQonePrimarySizes": (", ".join(map(str, sizes[:-1])) + f" and {sizes[-1]}", source),
            "RQonePrimarySentenceWindow": (windows[0], source)}


def rq1(read):
    record = read.json("p4_final")["stack"]["summary"]
    setups = read.csv("p4_primary", index_col=0)
    tuning = read.csv("tuning_p4")
    winner = tuning[(tuning["variant"] == "all tuning") & (tuning["scope"] == "primary")]["best_single"].iloc[0]
    rank = setups["recall"].rank(ascending=False, method="min")
    rows, numbers = [], primary_choice_set(setups.index)
    if record["primary"]["setups"] != len(setups):
        raise ValueError("P4 record and primary setup table disagree on the number of setups")
    for scope in ("primary", "full", "original"):
        summary = record[scope]
        low, high = summary["gap_interval"]
        if (summary["documents"], summary["questions"]) != (record["primary"]["documents"], record["primary"]["questions"]):
            raise ValueError("RQ1 table assumes the same documents and questions in every choice set (shown in the caption)")
        rows.append([display(scope), summary["setups"], short(summary["best_single"]),
                     fixed(summary["best_single_recall"]), summary["tied_with_best"], fixed(summary["oracle"]),
                     f"{signed(summary['gap'])} {interval(low, high)}", "GO" if low > 0 else "NO-GO"])
        name = letters(scope)
        numbers |= {f"RQone{name}Gap": (signed(summary["gap"]), INPUTS["p4_final"]),
                    f"RQone{name}GapCI": (interval(low, high), INPUTS["p4_final"])}
    primary = record["primary"]
    numbers |= {name: (value, INPUTS["p4_final"]) for name, value in {
        "RQoneSetups": primary["setups"], "RQoneDocuments": primary["documents"], "RQoneQuestions": primary["questions"],
        "RQoneBest": short(primary["best_single"]), "RQoneBestSize": target_size(primary["best_single"]), "RQoneBestRecall": fixed(primary["best_single_recall"]),
        "RQoneTied": primary["tied_with_best"], "RQoneOracle": fixed(primary["oracle"]), "RQoneRawGap": signed(primary["raw_gap"]),
        "RQoneDecision": "GO" if primary["gap_interval"][0] > 0 else "NO-GO"}.items()}
    numbers |= {"RQoneTuningWinner": (short(winner), INPUTS["tuning_p4"]),
                "RQoneTuningWinnerRecall": (fixed(setups.loc[winner, "recall"]), INPUTS["p4_primary"]),
                "RQoneTuningWinnerRank": (int(rank[winner]), INPUTS["p4_primary"]),
                "RQoneTuningWinnerMinusBest": (signed(setups.loc[winner, "recall"] - setups["recall"].max()), INPUTS["p4_primary"]),
                "RQoneTuningWinnerTied": ("tied" if setups.loc[winner, "tied_with_best"] else "not tied", INPUTS["p4_primary"])}
    h2_rows, h2_numbers = rq1_held_out_2(read, winner)
    header = ["Choice set", "Setups", "Best single", "Recall", "Tied", "Oracle", r"Gap [95\%]", "Rule"]
    groups = {f"Held-out set~1: {primary['documents']} documents, {primary['questions']} questions": rows} | h2_rows
    return {"tables/rq1.tex": grouped_tabular("lrlrrrll", header, groups)}, numbers | h2_numbers


def rq1_held_out_2(read, winner):
    """Held-out 2 rows of the RQ1 table (primary choice set, one row per gold variant, from the p4_analyse records)
    and the pooled secondary row (oracle minus the tuning winner, h2_analyse), with their macros."""
    rows, numbers = [], {}
    for key, label in H2_SETS.items():
        summary, source = read.json(key)["stack"]["summary"]["primary"], INPUTS[key]
        setups = read.csv(f"{key}_setups", index_col=0)
        if summary["setups"] != len(setups):
            raise ValueError(f"{key}: record and primary setup table disagree on the number of setups")
        low, high = summary["gap_interval"]
        rows.append([f"{label}, {summary['documents']} / {summary['questions']}", summary["setups"], short(summary["best_single"]),
                     fixed(summary["best_single_recall"]), summary["tied_with_best"], fixed(summary["oracle"]),
                     f"{signed(summary['gap'])} {interval(low, high)}", "GO" if low > 0 else "NO-GO"])
        rank = setups["recall"].rank(ascending=False, method="min")
        name = f"RQoneHTwo{letters(label)}"
        numbers |= {f"{name}{part}": (value, source) for part, value in {
            "Documents": summary["documents"], "Questions": summary["questions"], "Best": short(summary["best_single"]),
            "BestSize": target_size(summary["best_single"]), "BestRecall": fixed(summary["best_single_recall"]), "Tied": summary["tied_with_best"],
            "Oracle": fixed(summary["oracle"]), "Gap": signed(summary["gap"]), "GapCI": interval(low, high),
            "Decision": "GO" if low > 0 else "NO-GO"}.items()}
        numbers |= {f"{name}TuningWinnerRecall": (fixed(setups.loc[winner, "recall"]), INPUTS[f"{key}_setups"]),
                    f"{name}TuningWinnerRank": (int(rank[winner]), INPUTS[f"{key}_setups"]),
                    f"{name}TuningWinnerTied": ("tied" if setups.loc[winner, "tied_with_best"] else "not tied", INPUTS[f"{key}_setups"])}
    pooled, source = read.csv("h2_pooled").iloc[0], INPUTS["h2_pooled"]
    decision = "GO" if pooled["gap_low"] > 0 else "NO-GO"
    if decision != pooled["decision_secondary"]:
        raise ValueError("pooled decision disagrees with its interval")
    pooled_row = [f"Pooled$^\\dagger$, {pooled['documents']} / {pooled['questions']}", len(read.csv("h2_drop_setups")),
                  f"{short(winner)} (fixed)", fixed(pooled["tuning_winner"]), "--", fixed(pooled["oracle"]),
                  f"{signed(pooled['gap_oracle_minus_tuning_winner'])} {interval(pooled['gap_low'], pooled['gap_high'])}",
                  f"{decision}$^\\dagger$"]
    numbers |= {f"RQonePooled{part}": (value, source) for part, value in {
        "Documents": pooled["documents"], "Questions": pooled["questions"], "TuningWinnerRecall": fixed(pooled["tuning_winner"]),
        "Oracle": fixed(pooled["oracle"]), "Gap": signed(pooled["gap_oracle_minus_tuning_winner"]),
        "GapCI": interval(pooled["gap_low"], pooled["gap_high"]), "Decision": decision}.items()}
    return {"Held-out set~2 (ViDoRe V3), primary choice set": rows, "Pooled, secondary": [pooled_row]}, numbers


def benchmark(read):
    """The primary setups by hybrid Recall@BUDGET on each set, in tuning order: recall, rank, and a star on the setups tied
    with the best of that set (the tie rule of p4_analyse)."""
    tuning = read.csv("tuning_primary", index_col="setup").rename(columns={"all tuning": "recall", "tied_all": "tied_with_best"})
    sets = {"Tuning": (tuning, ("TuningMainDocuments", "TuningMainQuestions")),
            "Held-out set~1": (read.csv("p4_primary", index_col=0), ("RQoneDocuments", "RQoneQuestions")),
            "Held-out set~2": (read.csv("h2_drop_setups", index_col=0), ("RQoneHTwoDropRuleDocuments", "RQoneHTwoDropRuleQuestions"))}
    full = read.csv("p4_tuning_full", index_col=0)["recall"]
    order = tuning["recall"].sort_values(ascending=False, kind="stable").index
    if any(set(table.index) != set(order) for table, sizes_of in sets.values()) or (tuning["recall"] - full[order]).abs().max() > 1e-9:
        raise ValueError("benchmark: the sets hold different setups, or the tuning recalls are not those of the full tuning run")
    ranks = {name: table["recall"].rank(ascending=False, method="min").astype(int) for name, (table, sizes_of) in sets.items()}
    rows = [[short(setup), *(cell for name, (table, sizes_of) in sets.items()
                             for cell in (fixed(table.loc[setup, "recall"]) + (r"$^{*}$" if table.loc[setup, "tied_with_best"] else ""), ranks[name][setup]))]
            for setup in order]
    head = [r" & ".join(["", *(rf"\multicolumn{{2}}{{c}}{{{name}}}" for name in sets)]) + r" \\",
            r" & ".join(["", *(rf"\multicolumn{{2}}{{c}}{{\{documents}{{}} / \{questions}{{}}}}" for table, (documents, questions) in sets.values())]) + r" \\"]
    body = tabular("l" + "lr" * len(sets), ["Setup", *["Recall", "Rank"] * len(sets)], rows)
    return {"tables/benchmark.tex": body.replace("\\toprule\n", "\\toprule\n" + "\n".join(head) + "\n", 1)}, {
        "BenchmarkTuningTied": (int(tuning["tied_with_best"].sum()), INPUTS["tuning_primary"])}


def hr_check(read):
    """Held-out 2 HR-page check (drop-rule primary gold, the step's own bootstrap): the gap with all questions and
    without the common-set questions on the HR pages whose image and PDF page shapes differ (h2_analyse exclusion)."""
    stack, frame = read.json("h2_exclusion_record")["stack"], read.csv("h2_exclusion").set_index("questions_set")
    if stack["scores_run"] != read.json("h2_drop")["stack"]["scores_run"] or len(frame) != 2:
        raise ValueError("HR check is not the two-row check on the drop-rule primary scores")
    source, record = INPUTS["h2_exclusion"], INPUTS["h2_exclusion_record"]
    numbers = {"RQoneHRCheckPages": (stack["pages_over_limit"], record),
               "RQoneHRCheckExcludedQuestions": (stack["common_set_questions_excluded"], record)}
    for label, row in zip(("With", "Without"), (frame.loc["all"], frame.drop("all").iloc[0])):
        numbers |= {f"RQoneHRCheck{label}{part}": (value, source) for part, value in {
            "Questions": row["questions"], "Gap": signed(row["gap"]), "GapCI": interval(row["gap_low"], row["gap_high"]),
            "Decision": row["decision"]}.items()}
    if numbers["RQoneHRCheckWithQuestions"][0] - numbers["RQoneHRCheckWithoutQuestions"][0] != stack["common_set_questions_excluded"]:
        raise ValueError("HR check: excluded question count disagrees with the two rows")
    return {}, numbers


def rq2_held_out_2(read):
    """RQ2 on held-out 2: Spearman of measured size against recall per gold variant, parser and budget (all corpora
    together), with the document-bootstrap interval; the gold variant of each scores run comes from its P4 record."""
    frame = read.csv("h2_rq2")
    frame = frame[frame["corpus"] == "all"]
    variants = {read.json(key)["stack"]["scores_run"]: label for key, label in H2_SETS.items()}
    if set(frame["scores_run"]) != set(variants):
        raise ValueError("RQ2 held-out 2 scores runs differ from the P4 records")
    budgets = sorted(frame["budget"].unique())
    cell = {(row.scores_run, row.parser, row.budget): row for row in frame.itertuples(index=False)}
    rows, numbers, source = [], {}, INPUTS["h2_rq2"]
    for run, label in variants.items():
        for index, parser in enumerate(sorted(frame["parser"].unique())):
            values = [cell[(run, parser, budget)] for budget in budgets]
            documents = {value.documents for value in values}
            if len(documents) != 1:
                raise ValueError("RQ2: document count differs between budgets")
            rows.append([label if index == 0 else "", PARSERS[parser], documents.pop()]
                        + [f"{fixed(value.spearman)} {interval(value.low, value.high)}" for value in values])
            numbers |= {f"RQtwoHTwo{letters(label)}{letters(parser)}{letters(budget)}": (fixed(value.spearman), source) for budget, value in zip(budgets, values)}
    largest = frame[frame["budget"] == budgets[-1]]
    numbers |= {"RQtwoHTwoNegative": (int((frame["spearman"] < 0).sum()), source), "RQtwoHTwoValues": (len(frame), source),
                "RQtwoHTwoLargestBudgetIncludeZero": (int(((largest["low"] <= 0) & (largest["high"] >= 0)).sum()), source),
                "RQtwoHTwoLargestBudgetValues": (len(largest), source), "RQtwoHTwoSetupsPerParser": (int(frame["setups"].iloc[0]), source)}
    header = ["Gold", "Parser", "Docs"] + [f"{budget:,}" for budget in budgets]
    primary = next(run for run, label in variants.items() if label == "Drop rule")
    compact = {r"RQ2, held-out set~2: $\rho$ of size and recall [\CILevel\%]": [
                   [f"Recall@{budget:,}", *(f"{fixed(value.spearman)} {interval(value.low, value.high)}" for value in (cell[(primary, parser, budget)] for parser in ("docling", "pdfplumber")))]
                   for budget in budgets],
               r"RQ3, tuning: size \RQthreeSweepSmallSize{} minus \RQthreeSweepLargeSize{}, both parsers": [
                   [measure, f"\\multicolumn{{2}}{{l}}{{\\RQthreeSweep{name}{{}}}}"] for measure, name in ((f"Recall@{BUDGET:,}", "Budget"), ("Recall@5", "Recall"), ("Lift@5", "Lift"))]}
    return {"tables/rq2_h2.tex": tabular("llr" + "l" * len(budgets), header, rows),
            "tables/rq23_compact.tex": grouped_tabular("@{}lll@{}", ["Measure", "Docling", "pdfplumber"], compact)}, numbers


def robustness(read):
    """RQ1 robustness rows: held-out 1 with one retriever only and without the Indian documents, and the tuning-only
    extension (32 setups) and second-embedder (nomic) checks; each row's gap is oracle minus best single."""
    held_out = read.csv("retrievers").query("split == 'held_out'")
    retrievers = held_out[held_out["scope"] == "primary"].set_index("retriever")
    dense_original = held_out.query("scope == 'original' and retriever == 'dense'").iloc[0]
    no_indian = read.csv("held_out_no_indian").query("variant == 'without Indian' and scope == 'primary'").iloc[0]
    extension = read.csv("ext_rq1").query("variant == 'all' and scope == 'primary + new'").iloc[0]
    new = read.csv("extension_versus").query("budget == 1250 and variant == 'all'")["setup"]
    new_setups, new_chunkers = len(new), new.str.split("/").str[1].nunique()
    nomic = read.csv("rob_rq1").query("embedder == 'nomic'").set_index(["variant", "retriever"])
    cases = [(f"{display(name)} only", "held-out 1", retrievers.loc[name], "retrievers") for name in ("bm25", "dense")]
    cases += [("Without Indian", "held-out 1", no_indian, "held_out_no_indian"),
              (f"Primary + {new_chunkers} chunkers, {new_setups} setups ({extension['setups']})", "tuning", extension, "ext_rq1")]
    cases += [(f"nomic, {retriever}" + (", w/o Indian" if variant == "without Indian" else ""), "tuning",
               nomic.loc[(variant, retriever)], "rob_rq1")
              for variant, retriever in (("all tuning", "hybrid"), ("all tuning", "dense"), ("without Indian", "hybrid"))]
    rows, numbers = [], {}
    for label, split, row, key in cases:
        rows.append([label, split.replace("held-out 1", "held-out set 1"), f"{signed(row['gap'])} {interval(row['gap_low'], row['gap_high'])}",
                     "GO" if row["gap_low"] > 0 else "NO-GO"])
        name = f"Rob{'Extension' if key == 'ext_rq1' else letters(label)}{letters(split)}"
        numbers |= {f"{name}Gap": (signed(row["gap"]), INPUTS[key]), f"{name}GapCI": (interval(row["gap_low"], row["gap_high"]), INPUTS[key]),
                    f"{name}Upper": (fixed(row["gap_high"]), INPUTS[key])}
    numbers |= {"RobDenseOnlyOriginalGridHeldOutOneGap": (signed(dense_original["gap"]), INPUTS["retrievers"]),
                "RobDenseOnlyOriginalGridHeldOutOneGapCI": (interval(dense_original["gap_low"], dense_original["gap_high"]), INPUTS["retrievers"]),
                "RobDenseOnlyOriginalGridHeldOutOneUpper": (fixed(dense_original["gap_high"]), INPUTS["retrievers"])}
    return {"tables/ext_rob.tex": tabular("llll", ["Check", "Split", r"Gap [95\%]", "Rule"], rows)}, numbers


def rq2(read):
    size = read.csv("size_tuning")
    size = size[size["budget"] == 1250]
    plots = []
    for parser in ("docling", "pdfplumber"):
        part = size[size["parser"] == parser]
        plots.append(f"\\nextgroupplot[title={{{parser.capitalize()} ({PARSERS[parser]})}}]")
        for index, (source, group) in enumerate(part.groupby("source")):
            points = group.sort_values(["chunk_size", "setting"])[["chunk_size", "recall"]].itertuples(index=False)
            plots.append(f"\\addplot[black, only marks, mark={("*", "square", "triangle")[index % 3]}, mark size=1.6pt] coordinates {{{coordinates(points)}}};")
            if parser == "pdfplumber":  # the legend sits under the lower panel
                plots.append(f"\\addlegendentry{{{escape(source)}}}")
    figure = "\n".join([r"\begin{tikzpicture}",
                        r"\begin{groupplot}[group style={group size=1 by 2, vertical sep=2.2cm}, scale only axis,"
                        r" width=\columnwidth-2.6cm, height=4cm, xlabel={Mean chunk size (tokens)}, ylabel={Recall@1,250},"
                        r" legend style={at={(0.5,-0.42)}, anchor=north, legend columns=-1,"
                        r" /tikz/every even column/.append style={column sep=0.3cm}}]", *plots, r"\end{groupplot}", r"\end{tikzpicture}", ""])
    tuning, final = read.csv("size_tuning_summary"), read.csv("size_final_summary")
    ohr, indian = (final[final["source"] == source] for source in ("OHR-Bench", "Indian"))
    numbers = {"RQtwoRhoRange": (f"{fixed(tuning['spearman_size_recall'].max(), 2)} to {fixed(tuning['spearman_size_recall'].min(), 2)}", INPUTS["size_tuning_summary"]),
               "RQtwoBestSizes": (f"{tuning['best_size'].min()}--{tuning['best_size'].max()}", INPUTS["size_tuning_summary"]),
               "RQtwoHeldOutOHRRhoRange": (f"{fixed(ohr['spearman_size_recall'].max(), 2)} to {fixed(ohr['spearman_size_recall'].min(), 2)}", INPUTS["size_final_summary"]),
               "RQtwoHeldOutIndianRhoRange": (f"{fixed(indian['spearman_size_recall'].max(), 2)} to {fixed(indian['spearman_size_recall'].min(), 2)}", INPUTS["size_final_summary"]),
               "RQtwoHeldOutIndianDocuments": (one_value(indian["documents"]), INPUTS["size_final_summary"]),
               "RQtwoHeldOutOHRBestSizes": (f"{ohr['best_size'].min()}--{ohr['best_size'].max()}", INPUTS["size_final_summary"])}
    return {"figures/rq2.tex": figure}, numbers


def fixedk_tables(frame):
    """Per parser: settings x (chunk tokens, measures), document means then setting means, as p3_fixedk prints."""
    return {parser: part.groupby(["setting", "doc_id"])[["chunk_tokens"] + MEASURES].mean().astype(float).groupby("setting").mean()
            for parser, part in frame.groupby("parser")}


def rq3(read):
    frame = read.csv("fixedk", usecols=["parser", "setting", "doc_id", "chunk_tokens"] + MEASURES)
    kept = in_scope(frame["setting"].unique())  # spec Errata 2026-11-14 (fixed-k): superseded *_vNN and sanity left out
    superseded = [setting for setting in frame["setting"].unique() if re.search(r"_v\d\d$", setting)]
    labels = {"recall5": "R@5", "recall10": "R@10", "hit1": "Hit@1", "mrr": "MRR", MEASURES[-1]: f"R@{int(MEASURES[-1][6:]):,}"}
    numbers = {"RQthreeSettingsKept": (len(kept), INPUTS["fixedk"]),
               "RQthreeSupersededSettings": (len(superseded), INPUTS["fixedk"]),
               "RQthreeSanitySettings": (frame["setting"].nunique() - len(kept) - len(superseded), INPUTS["fixedk"])}
    for parser, table in fixedk_tables(frame[frame["setting"].isin(kept)]).items():
        details = best_sizes(table)[1]
        details = details.rename(columns={"best setting": "best", "chunk tokens": "tokens"})
        for row in details[details["scope"] == "all settings"].itertuples(index=False):
            name = f"RQthree{letters(parser)}{letters(row.measure)}"
            numbers |= {f"{name}Best": (short(row.best), INPUTS["fixedk"]), f"{name}Score": (fixed(row.score), INPUTS["fixedk"]),
                        f"{name}Size": (row.tokens, INPUTS["fixedk"])}
    figure, gap = rq3_figure(read, kept)
    numbers["RQthreeFigureGap"] = (fixed(gap), f"{INPUTS['fixedk']}, {INPUTS['scores_tuning']}, {INPUTS['p4_tuning_full']}")
    erratum = fixedk_erratum(frame, kept, labels)
    numbers["RQthreeErratumWinners"] = (len(erratum), INPUTS["fixedk"])
    header = ["Parser", "Measure", "First reported (all settings)", "Corrected (in scope)"]
    return {"figures/rq3.tex": figure, "tables/rq3_erratum.tex": tabular("llll", header, erratum)}, numbers


def trend(sizes, scores):
    """End points of the least-squares line over the measured size range."""
    slope = sizes.cov(scores) / sizes.var()
    return [(size, scores.mean() + slope * (size - sizes.mean())) for size in (sizes.min(), sizes.max())]


def rq3_figure(read, kept):
    """Settings on the same questions: Recall@10 and hybrid Recall@1,250 against mean chunk size, one panel per parser."""
    frame = read.csv("fixedk", usecols=KEYS + ["chunk_tokens", "recall10"], dtype={"question_id": str})
    scores = read.csv("scores_tuning", usecols=KEYS + ["retriever", "budget", "recall"], dtype={"question_id": str})
    scores = scores[(scores["retriever"] == "hybrid") & (scores["budget"] == 1250)]
    frame = frame[frame["setting"].isin(kept)].merge(scores[KEYS + ["recall"]], on=KEYS, how="left", validate="one_to_one")
    if frame["recall"].isna().any():
        raise ValueError("rq3: fixed-k rows without a Recall@1,250 score")
    series = {"recall10": ("*", "solid", "Recall@10 (fixed number of chunks)"), "recall": ("o", "dashed", "Recall@1,250 (fixed token budget)")}
    values, plots = ["chunk_tokens", *series], []
    per_setting = frame.groupby(["parser", "setting", "doc_id"])["recall"].mean().groupby(["parser", "setting"]).mean()
    per_setting.index = [f"{parser}/{setting}" for parser, setting in per_setting.index]
    gap = (per_setting - read.csv("p4_tuning_full", index_col=0)["recall"]).abs().max()  # P4: questions kept by every setup
    for parser, part in frame.groupby("parser"):
        table = part.groupby(["setting", "doc_id"])[values].mean().groupby("setting").mean()  # question, then document means
        plots.append(f"\\nextgroupplot[title={{{display(parser)}}}]")
        for column, (mark, line, name) in series.items():
            plots.append(f"\\addplot[black, only marks, mark={mark}, mark size=1.3pt] coordinates {{{coordinates(table[['chunk_tokens', column]].itertuples(index=False))}}};")
            if parser == "pdfplumber":  # one legend, centred under both panels
                plots.append(f"\\addlegendentry{{{name}}}")
            plots.append(f"\\addplot[black, thick, {line}, forget plot] coordinates {{{coordinates(trend(table['chunk_tokens'], table[column]))}}};")
    return "\n".join([r"\begin{tikzpicture}",
                      r"\begin{groupplot}[group style={group size=2 by 1, horizontal sep=0.4cm, ylabels at=edge left, yticklabels at=edge left},"
                      r" scale only axis, width=0.5\columnwidth-0.9cm, height=4cm, xmin=0, ymin=0, ymax=1, label style={font=\footnotesize},"
                      r" tick label style={font=\footnotesize}, title style={font=\footnotesize}, xlabel={Mean chunk size (tokens)}, ylabel={Recall},"
                      r" /pgf/number format/1000 sep={,}, legend cell align=left, legend style={at={(-0.06,-0.32)}, anchor=north, font=\footnotesize}]",
                      *plots, r"\end{groupplot}", r"\end{tikzpicture}", ""]), gap


def fixedk_erratum(frame, kept, labels):
    """Table rows: best setting per parser and measure with the superseded and sanity settings left out (as reported) and with
    them (as first reported); only the measures where the two differ (spec Errata 2026-11-14, fixed-k)."""
    def best(part):
        return {parser: best_sizes(table)[1].query("scope == 'all settings'").set_index("measure")
                for parser, table in fixedk_tables(part).items()}
    corrected, first = best(frame[frame["setting"].isin(kept)]), best(frame)
    return [[display(parser), labels[measure], f"{erratum_name(first[parser].loc[measure, 'best setting'])} ({fixed(first[parser].loc[measure, 'score'])})",
             f"{erratum_name(corrected[parser].loc[measure, 'best setting'])} ({fixed(corrected[parser].loc[measure, 'score'])})"]
            for parser in sorted(corrected) for measure in MEASURES
            if first[parser].loc[measure, "best setting"] != corrected[parser].loc[measure, "best setting"]]


def tick_step(rows, most=4):
    """The smallest of a few round steps that gives at most `most` x ticks over the rows' intervals."""
    span = max(high for *rest, high, passes in rows) - min(low for *rest, low, high, passes in rows)
    return next(step for step in (0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5) if span / step <= most)


def interval_plot(rows, title, xlabel, row_height=0.55):
    """One axis of differences with asymmetric 95% intervals, one row per comparison, labels on one line; filled
    black circles pass Holm, open circles do not."""
    # pgfplots cannot parse ( ) or , inside a symbolic coordinate: letters-only keys, readable names as tick labels
    keys = {name: letters(name) for name, *rest in rows}
    lines = [f"\\nextgroupplot[title={{{title}}}, xlabel={{{xlabel}}}, height={len(rows) * row_height:.2f}cm, symbolic y coords={{{','.join(keys.values())}}},"
             f" ytick={{{','.join(keys.values())}}}, yticklabels={{{','.join(f'{{{name}}}' for name in keys)}}},"
             f" xtick distance={tick_step(rows)},"
             r" extra x ticks={0}, extra x tick labels={}, extra x tick style={grid=major, major grid style={dashed}}]"]
    for passed in (True, False):
        chosen = [(keys[name], difference, low, high) for name, difference, low, high, passes in rows if passes == passed]
        if chosen:
            points = " ".join(f"({difference:.3f},{name}) -= ({difference - low:.3f},0) += ({high - difference:.3f},0)"
                              for name, difference, low, high in chosen)
            lines.append(f"\\addplot+[black, only marks, mark={'*' if passed else 'o'}, mark options={{black}}, error bars/.cd, x dir=both, x explicit]"
                         f" coordinates {{{points}}};")
    return lines


def rq5(read):
    chunker, digital, scanned = read.csv("rq5_chunker"), read.csv("rq5_digital"), read.csv("rq5_scanned")
    chunker_rows = [(short_family(row.family, row.parser), row.difference, row.low, row.high, bool(row.beats_default))
                    for row in chunker.sort_values(["family", "parser"]).itertuples(index=False)]
    digital_rows = [(short_variant(row.variant), row.difference, row.low, row.high, bool(row.beats_default))
                    for row in digital.sort_values("variant").itertuples(index=False)]
    figure = "\n".join([r"\begin{tikzpicture}",
                        r"\begin{groupplot}[group style={group size=1 by 2, vertical sep=2.2cm}, scale only axis,"
                        r" width=\columnwidth-3.8cm, scaled x ticks=false,"
                        r" x tick label style={/pgf/number format/fixed}]",
                        *interval_plot(digital_rows, "(a) Parser settings, digital", r"Recall difference (variant $-$ default)"),
                        *interval_plot(chunker_rows, "(b) Chunk size", r"Recall difference (tuned $-$ default)"),
                        r"\end{groupplot}", r"\end{tikzpicture}", ""])
    numbers = {}
    for row in chunker.itertuples(index=False):
        name = f"RQfiveB{letters(row.family)}{letters(row.parser)}"
        numbers |= {f"{name}Default": (fixed(row.default_recall), INPUTS["rq5_chunker"]), f"{name}Tuned": (fixed(row.tuned_recall), INPUTS["rq5_chunker"]),
                    f"{name}Diff": (signed(row.difference), INPUTS["rq5_chunker"]), f"{name}CI": (interval(row.low, row.high), INPUTS["rq5_chunker"]),
                    f"{name}Holm": (holm_text(row.holm_p, len(chunker)), INPUTS["rq5_chunker"])}
        if row.family == "langchain_recursive":
            numbers[f"{name}TunedSetup"] = (short(f"{row.parser}/{row.tuned}"), INPUTS["rq5_chunker"])
    start, = {int(re.search(r"(?:size|_T)(\d+)", default)[1]) for default in chunker.loc[chunker["family"] != "langchain_recursive", "default"]}
    numbers["RQfiveBStartSize"] = (start, INPUTS["rq5_chunker"])
    scan = scanned.iloc[0]
    numbers |= {"RQfiveBComparisons": (len(chunker), INPUTS["rq5_chunker"]),
                "RQfiveADigitalMaxAbsDiff": (fixed(digital["difference"].abs().max()), INPUTS["rq5_digital"]),
                "RQfiveADigitalMinHolm": (fixed(digital["holm_p"].min(), 2), INPUTS["rq5_digital"]),
                "RQfiveADigitalQuestions": (f"{digital['questions'].min()}--{digital['questions'].max()}", INPUTS["rq5_digital"]),
                "RQfiveAScannedDiff": (signed(scan["difference"], 2), INPUTS["rq5_scanned"]),
                "RQfiveAScannedCI": (interval(scan["low"], scan["high"], 2), INPUTS["rq5_scanned"]),
                "RQfiveAScannedHolm": (fixed(scan["holm_p"], 2), INPUTS["rq5_scanned"]),
                "RQfiveAScannedDocuments": (int(scan["documents"]), INPUTS["rq5_scanned"]),
                "RQfiveAScannedQuestions": (int(scan["questions"]), INPUTS["rq5_scanned"])}
    for parser, recall in digital.groupby("default")["default_recall"]:  # one default, several shared-question samples
        low, high = fixed(recall.min()), fixed(recall.max())
        numbers[f"RQfiveADigital{letters(parser)}Recall"] = (low if low == high else f"{low}--{high}", INPUTS["rq5_digital"])
    return {"figures/rq5.tex": figure}, numbers


def rq5_size_choice(read):
    """F27: tuning Recall@BUDGET of LangChain-recursive 256 and 512 on Docling, on the questions RQ5(b) keeps (scored by
    every size of this chunker on Docling, as scripts/rq5_chunker_compare.py) and on those RQ1 keeps (every setup)."""
    parser, family, sizes = "docling", "langchain_recursive", {"TwoFiveSix": 256, "FiveTwelve": 512}
    names = {word: f"{family}_size{size}_overlap0_noprefix" for word, size in sizes.items()}
    scores = read.csv("scores_tuning", usecols=KEYS + ["source", "retriever", "budget", "recall"], dtype={"question_id": str})
    scores = scores[(scores["retriever"] == "hybrid") & (scores["budget"] == BUDGET) & (scores["source"].str.lower() != "qasper")]
    full = read.csv("p4_tuning_full", index_col=0)["recall"]
    settings = [setting for setting in scores["setting"].unique() if SIZE_CHOICES[family][0].fullmatch(setting)]
    matrices = {"RQfiveBChoice": question_matrix(scores[scores["parser"] == parser], settings)[0],
                "RQfiveBChoiceRQone": question_matrix(scores, sorted({setup.split("/")[1] for setup in full.index}))[0]}
    recalls = {name: matrix.groupby(level="doc_id").mean().mean().rename(lambda setup: setup.split("/")[1] if name == "RQfiveBChoice" else setup)
               for name, matrix in matrices.items()}
    chosen = recalls["RQfiveBChoice"].idxmax()
    tuned = read.csv("rq5_chunker").set_index(["family", "parser"]).loc[(family, parser), "tuned"]
    if chosen != tuned or (recalls["RQfiveBChoiceRQone"] - full).abs().max() > 1e-9:
        raise ValueError(f"rq5_size_choice: does not repeat the locked choice {tuned} or the locked RQ1 recalls")
    recalls["RQfiveBChoiceRQone"] = recalls["RQfiveBChoiceRQone"].filter(like=f"{parser}/").rename(lambda setup: setup.split("/")[1])
    source = f"{INPUTS['scores_tuning']} (hybrid, Recall@{BUDGET}, {parser})"
    numbers = {f"{name}Questions": (len(matrix), source) for name, matrix in matrices.items()}
    numbers |= {f"{name}{word}": (fixed(recalls[name][setting]), source) for name in matrices for word, setting in names.items()}
    gaps = {name: recalls[name][names["FiveTwelve"]] - recalls[name][names["TwoFiveSix"]] for name in matrices}
    return {}, numbers | {f"{name}Diff": (signed(gap), source) for name, gap in gaps.items()}


def aq_spearman(read, name, scores_key):
    """Spearman with Recall@BUDGET across setups on the answers that have a Recall score, as aq_run --stage analyse
    computes it (scripts/aq_run.py, analyse; no function returns it, so the same steps are repeated here)."""
    answers = read.csv("aq_f1", dtype={"question_id": str})
    judged = read.jsonl("aq_judgements").rename(columns={"score": "judge_secondary"})
    answers = answers.merge(judged[KEYS + ["judge_secondary"]], on=KEYS, how="left")
    recall = read.csv(scores_key, usecols=KEYS + ["retriever", "budget", "recall"], dtype={"question_id": str})
    recall = recall[(recall["retriever"] == "hybrid") & (recall["budget"] == BUDGET)]
    scored = answers[answers["set"] == name].merge(recall[KEYS + ["recall"]], on=KEYS, how="left").dropna(subset=["recall"])
    setups = scored.groupby(["parser", "setting", "doc_id"])[["f1", "judge_secondary", "recall"]].mean().groupby(["parser", "setting"]).mean()
    return setups.corr(method="spearman").loc["recall"]


def judge_second_pass(read):
    """Agreement and Cohen's kappa of the judge against the human labels, as aq_run --stage judge-check-score."""
    cases = read.csv("judge_check", index_col="case").join(read.csv("judge_check_keys", index_col="case"))
    compared = cases.reset_index().merge(read.jsonl("aq_judgements"), on=KEYS)
    human, judge = compared["human"].astype(float).tolist(), compared["score"].astype(float).tolist()
    return sum(one == two for one, two in zip(human, judge)) / len(human), cohen_kappa(human, judge), len(human)


def setting_part(parser, setting):
    """A macro part for parser and setting, without the parts every setting shares (no overlap, no prefix)."""
    return letters(parser) + letters(re.sub(r"_overlap0|_noprefix", "", setting))


def comparison_macros(prefix, versus, source):
    """Difference, interval and Holm p of every comparison against the best setup, one macro set per setup."""
    numbers = {}
    for row in versus.itertuples(index=False):
        name = prefix + setting_part(row.parser, row.setting)
        numbers |= {f"{name}Setup": (short(f"{row.parser}/{row.setting}"), source),
                    f"{name}Diff": (signed(row.difference), source), f"{name}CI": (interval(row.low, row.high), source),
                    f"{name}Holm": (holm_text(row.holm_p, len(versus)), source)}
    return numbers


def aq_scanned(read):
    """Scanned answer quality: the best setup, how many comparisons it wins per parser, how many are significant after
    Holm (p < 0.05), and the largest difference."""
    setups, versus, source = read.csv("aq_scanned"), read.csv("aq_scanned_vs_best"), INPUTS["aq_scanned_vs_best"]
    best, top = setups.loc[setups["f1"].idxmax()], versus.loc[versus["difference"].idxmax()]
    numbers = {"RQfourScannedBest": (short(f"{best.parser}/{best.setting}"), INPUTS["aq_scanned"]),
               "RQfourScannedBestFOne": (fixed(best.f1), INPUTS["aq_scanned"]),
               "RQfourScannedComparisons": (len(versus), source),
               "RQfourScannedSignificant": (int((versus["holm_p"] < 0.05).sum()), source),
               "RQfourScannedTopSetup": (short(f"{top.parser}/{top.setting}"), source),
               "RQfourScannedTopDiff": (signed(top.difference), source), "RQfourScannedTopCI": (interval(top.low, top.high), source),
               "RQfourScannedTopHolm": (holm_text(top.holm_p, len(versus)), source)}
    for parser, group in versus.groupby("parser"):
        numbers |= {f"RQfourScannedAbove{letters(parser)}": (int((group["difference"] > 0).sum()), source),
                    f"RQfourScannedCount{letters(parser)}": (len(group), source)}
    return numbers


def rq4(read):
    setups, versus = read.csv("aq_held_out"), read.csv("aq_held_out_vs_best")
    best = setups.loc[setups["f1"].idxmax()]
    recall = setups.set_index(["parser", "setting"])["recall"]
    rows = [[short(f"{row.parser}/{row.setting}"), fixed(recall[row.parser, row.setting]), signed(row.difference), interval(row.low, row.high), holm_text(row.holm_p, len(versus))]
            for row in versus.sort_values("difference", ascending=False).itertuples(index=False)]
    rows.append([short(f"{best.parser}/{best.setting}"), fixed(best.recall), "--", "--", "--"])
    tuning = read.csv("aq_tuning_vs_best")
    numbers = {"RQfourBest": (short(f"{best.parser}/{best.setting}"), INPUTS["aq_held_out"]),
               "RQfourBestFOne": (fixed(best.f1), INPUTS["aq_held_out"]),
               "RQfourComparisons": (len(versus), INPUTS["aq_held_out_vs_best"]),
               "RQfourTuningMinHolm": (fixed(tuning["holm_p"].min(), 2), INPUTS["aq_tuning_vs_best"])}
    numbers |= comparison_macros("RQfour", versus, INPUTS["aq_held_out_vs_best"])
    numbers |= aq_scanned(read)
    for split, key in (("tuning", "scores_tuning"), ("held_out", "scores_held_out")):
        spearman = aq_spearman(read, split, key)
        numbers |= {f"RQfourSpearman{letters(split)}FOne": (fixed(spearman["f1"], 2), f"{INPUTS['aq_f1']}, {INPUTS[key]}"),
                    f"RQfourSpearman{letters(split)}Judge": (fixed(spearman["judge_secondary"], 2), f"{INPUTS['aq_judgements']}, {INPUTS[key]}")}
    for split, key in (("tuning", "aq_tuning"), ("held_out", "aq_held_out")):  # every sampled answer has a recall score, so the locked setup means suffice
        numbers[f"RQfourSpearman{letters(split)}AnswerContained"] = (fixed(read.csv(key)[["contained", "recall"]].corr(method="spearman").loc["contained", "recall"], 2), INPUTS[key])
    agreement, kappa, cases = judge_second_pass(read)
    numbers |= {"JudgeSecondAgreement": (f"{agreement * 100:.0f}", f"{INPUTS['judge_check']} (percent)"),
                "JudgeSecondKappa": (fixed(kappa, 2), INPUTS["judge_check"]), "JudgeCases": (cases, INPUTS["judge_check"])}
    header = ["Setup", "Recall", "F1 difference", r"95\% interval", "Holm $p$"]
    correlations = [[measure, *(f"\\RQfour{part.format(split)}{{}}" for split in ("Tuning", "HeldOut"))] for measure, part in (  # the macros of rq4 and haiku_results
        ("Token F1, Gemini", "Spearman{}FOne"), ("Answer contained, Gemini", "Spearman{}AnswerContained"), ("Judge score, Gemini (secondary)", "Spearman{}Judge"),
        ("Token F1, Claude Haiku", "Haiku{}SpearmanFOne"), ("Answer contained, Claude Haiku", "Haiku{}SpearmanAnswerContained"))]
    return {"tables/rq4.tex": tabular("lrrrr", header, rows),
            "tables/rq4_correlation.tex": tabular("lrr", ["Answer measure", "Tuning", "Held-out set~1"], correlations)}, numbers


def coverage(read):
    """Questions lost from the gold (not placed or not certain) over main questions (QASPER, UniDoc and page-level
    gold excluded), and the held-out document accounting from the split file and the P4 documents."""
    numbers = {}
    for name, key, splits in (("Tuning", "gold_drop_tuning", {"tuning"}), ("HeldOut", "gold_drop_final", {"held_out", "held_out_c", "held_out_ood"})):
        drop = read.csv(key)
        main = drop[drop["split"].isin(splits) & ~drop["source"].isin(["QASPER", "UniDoc"]) & drop["gold_file"].isin(["docling", "pdfplumber"])]
        for parser, group in main.groupby("gold_file"):
            lost, total = int(group["placed_not_certain"].sum() + group["not_placed"].sum()), int(group["total"].sum() - group["page_level"].sum())
            numbers |= {f"Coverage{name}{letters(parser)}Lost": (lost, INPUTS[key]), f"Coverage{name}{letters(parser)}Total": (total, INPUTS[key]),
                        f"Coverage{name}{letters(parser)}Share": (f"{lost / total:.1%}".replace("%", r"\%"), INPUTS[key])}
        if name == "HeldOut":  # where the held-out loss comes from: each split and source, per parser
            for (part, source, parser), group in main.groupby(["split", "source", "gold_file"]):
                lost, total = int(group["placed_not_certain"].sum() + group["not_placed"].sum()), int(group["total"].sum() - group["page_level"].sum())
                if total:
                    numbers[f"CoverageBySource{letters(part)}{letters(source)}{letters(parser)}"] = (f"{lost / total:.0%}".replace("%", r"\%"), INPUTS[key])
    split = read.csv("split")
    held = split[split["split"].str.startswith("held_out")]
    kept = set(read.csv("p4_primary_documents")["doc_id"])
    removed = held[~held["doc_id"].isin(kept)].groupby("source_dataset").size()
    numbers |= {"AccountingHeldOut": (len(held), INPUTS["split"]), "AccountingMain": (len(kept), INPUTS["p4_primary_documents"])}
    numbers |= {f"AccountingRemoved{letters(source)}": (int(count), INPUTS["split"]) for source, count in removed.items()}
    return {}, numbers


def a1_index_cost(read):
    chosen = ["method1_tree_T384_noprefix", "recursive_size384_overlap0_noprefix", "langchain_recursive_size384_overlap0_noprefix"]
    rows = []
    for split, key in (("Tuning", "p4_tuning_full"), ("Held-out set 1", "p4_full")):
        setups = read.csv(key, index_col=0)
        for parser in ("docling", "pdfplumber"):
            for setting in chosen:
                row = setups.loc[f"{parser}/{setting}"]
                rows.append([split, short(f"{parser}/{setting}"), fixed(row["chunks"], 1), f"{row['index_tokens']:,.0f}",
                             f"{row['index_tokens'] / row['chunks']:.0f}", fixed(row["recall"])])
    header = ["Split", "Setup", "Chunks", "Index tokens", "Tokens / chunk", "Recall"]
    return {"tables/a1_index_cost.tex": tabular("llrrrr", header, rows)}, {}


def a2_retrievers(read):
    summary = read.csv("retrievers")
    primary = summary[summary["scope"] == "primary"].sort_values(["split", "retriever"], ascending=[False, True])
    rows = [[display(row.split), display(row.retriever), short(row.best_single), fixed(row.best_recall), row.tied,
             f"{signed(row.gap)} {interval(row.gap_low, row.gap_high)}", "GO" if row.go else "NO-GO"] for row in primary.itertuples(index=False)]
    header = ["Split", "Retriever", "Best single", "Recall", "Tied", r"Gap [95\%]", "Rule"]
    return {"tables/a2_retrievers.tex": tabular("lllrrll", header, rows)}, {}


def a5_compute(read):
    """Hours of the recorded stages per study stage and machine, and the hosted-model calls, of every run record
    (scripts/compute_summary.py). The answer-quality counts of the paper-v1.2 file must repeat."""
    table, source = read.csv("compute_all"), INPUTS["compute_all"]
    answers, recorded = len(read.csv("aq_f1")), int(read.csv("compute")["aq_answer_calls"].sum())
    table["hours"], table["agent"] = table["gpu_hours"] + table["cpu_hours"], table["gemini_answers"] + table["gemini_unclosed_answers"]
    study, tests = (table[table["group"] == group] for group in ("study", "tests"))
    if int(study["gemini_quality_answers"].sum()) != recorded or table[table["machine"] == "kaggle gpu"]["cpu_hours"].any():
        raise ValueError("a5_compute: the answer-quality calls differ from the locked summary, or CPU hours on a GPU machine")
    machines = {"kaggle gpu": "KaggleGPU", "kaggle cpu": "KaggleCPU", "laptop": "Laptop"}
    stages = ["extraction", "chunking", "embedding and scoring", "answer quality", "agent and RQ6", "analysis"]
    hours = study.pivot_table(index="stage", columns="machine", values="hours", aggfunc="sum").reindex(index=stages, columns=list(machines))
    if set(study["stage"]) != set(stages):
        raise ValueError(f"a5_compute: stages {sorted(set(study['stage']))}")
    totals = {"All study runs": study.groupby("machine")["hours"].sum(), "Test runs": tests.groupby("machine")["hours"].sum()}

    def cells(row):
        return ["--" if pd.isna(row.get(name)) else fixed(row[name], 1) for name in machines]
    calls = {"Gemini, LLM chunkers": ("GeminiChunkerCalls", "gemini_chunker_calls"), "Gemini, answer quality": ("GeminiQualityAnswers", "gemini_quality_answers"),
             "Gemini, agent and RQ6": ("GeminiAgentAnswers", "agent"), "Gemini, failed": ("GeminiFailedCalls", "gemini_failed"),
             "Claude Haiku, batch requests": ("HaikuRequests", "haiku_requests")}
    numbers = {f"Compute{letters(stage.replace(' ', '_'))}{name}Hours": (fixed(hours.loc[stage, key], 1), source)
               for stage in stages for key, name in machines.items() if pd.notna(hours.loc[stage, key])}
    numbers |= {f"Compute{name}Hours": (fixed(totals["All study runs"][key], 1), source) for key, name in machines.items()}
    numbers |= {f"ComputeTest{name}Hours": (fixed(totals["Test runs"][key], 1), source) for key, name in machines.items() if key in totals["Test runs"]}
    numbers |= {f"Compute{name}": (f"{study[column].sum():,}", source) for name, column in calls.values()}
    numbers |= {"ComputeGeminiUnclosedAnswers": (int(study["gemini_unclosed_answers"].sum()), source),
                "ComputeStudyRecords": (int(study["records"].sum()), source), "ComputeTestRecords": (int(tests["records"].sum()), source),
                "AQAnswers": (f"{answers:,}", INPUTS["aq_f1"]), "AQRecordedAnswers": (recorded, INPUTS["compute"]),
                "AQUnrecordedAnswers": (f"{answers - recorded:,}", f"{INPUTS['aq_f1']}, {INPUTS['compute']}")}
    body = tabular("lrrr", ["Wall-clock hours", "Kaggle GPU", "Kaggle CPU", "Laptop"],
                   [[stage[0].upper() + stage[1:], *cells(hours.loc[stage])] for stage in stages] + [[label, *cells(row)] for label, row in totals.items()])
    counted = tabular("lrr", ["Calls", "Study runs", "Test runs"], [[label, *(f"{part[column].sum():,}" for part in (study, tests))] for label, (name, column) in calls.items()])
    return {"tables/a5_compute.tex": f"{body}\n\\vspace{{6pt}}\n\n{counted}"}, numbers


def a6_no_indian(read):
    groups = {}
    for split, key in (("Tuning", "tuning_p4"), ("Held-out set 1", "held_out_no_indian")):
        table = read.csv(key).assign(documents_set=lambda frame: frame["variant"].map(lambda variant: "all" if variant.startswith("all") else "no Indian"))
        counts = table.drop_duplicates("documents_set")  # documents and questions are the same in every choice set of a group
        if len(table.drop_duplicates(["documents_set", "documents", "questions"])) != len(counts):
            raise ValueError(f"{key}: documents or questions differ between choice sets")
        label = f"{split}: " + ", ".join(f"{row.documents_set} {row.documents} / {row.questions}" for row in counts.itertuples(index=False)) + " (documents / questions)"
        rows = groups.setdefault(label, [])
        for row in table.itertuples(index=False):
            rows.append([row.documents_set, display(row.scope), short(row.best_single),
                         fixed(row.best_recall), row.tied, f"{signed(row.gap)} {interval(row.gap_low, row.gap_high)}", "GO" if row.go else "NO-GO"])
    header = ["Documents", "Choice set", "Best single", "Recall", "Tied", r"Gap [95\%]", "Rule"]
    return {"tables/a6_no_indian.tex": grouped_tabular("lllrrll", header, groups)}, {}


def a7_golden(read):
    labels = read.csv("golden_labels", dtype=str, keep_default_na=False).merge(read.csv("golden_sample", dtype={"question_id": str}), on=["doc_id", "question_id"])
    rows, numbers = [], {}
    for doc, group in [*sorted(labels.groupby("doc_id")), ("Overall", labels)]:
        total, invalid, unsure = len(group), int((group["label"] == "invalid").sum()), int((group["label"] == "unsure").sum())
        rows.append([short_document(doc) if doc != "Overall" else doc, total, invalid, f"{fixed(invalid / total)} {interval(*wilson(invalid, total))}", unsure,
                     f"{fixed((invalid + unsure) / total)} {interval(*wilson(invalid + unsure, total))}"])
        name = f"Golden{letters(doc)}"
        numbers |= {f"{name}Invalid": (invalid, INPUTS["golden_labels"]), f"{name}Labelled": (total, INPUTS["golden_labels"]),
                    f"{name}Rate": (fixed(invalid / total), INPUTS["golden_labels"]), f"{name}RateCI": (interval(*wilson(invalid, total)), INPUTS["golden_labels"]),
                    f"{name}Unsure": (unsure, INPUTS["golden_labels"])}
    header = ["Document", "Labeled", "Invalid", r"Rate [95\%]", "Unsure", r"Invalid or unsure [95\%]"]
    return {"tables/a7_golden.tex": tabular("lrrlrl", header, rows)}, numbers


FLOOR = re.compile(r"^\s+(PASS|FAIL) (\w+)\s+(\w+)\s+random ([\d.]+) \[[^]]*\] vs best (\S+) ([\d.]+)", re.M)
DAMAGE_HEADER = re.compile(r"table questions on Docling: (\d+) \(documents: (\d+)\)")
DAMAGE = re.compile(r"^\s+(PASS|FAIL) (\w+)\s+table questions: split ([\d.]+) vs method 1 ([\d.]+) \| other questions: split ([\d.]+) vs method 1 ([\d.]+)", re.M)


def sanity(read):
    """Scorer sanity tests from their log: the floor test (random cuts against the best setting, under the rule
    written before the run) and the damage test (every table split, table questions against the others)."""
    log = read.text("sanity_log")
    floor, damage, header = FLOOR.findall(log), DAMAGE.findall(log), DAMAGE_HEADER.search(log)
    if not floor or not damage or not header:
        raise ValueError("sanity log: floor, damage or the damage header not found")
    lower = [float(best) - float(random) for verdict, parser, retriever, random, setting, best in floor]
    drops = [float(intact) - float(split) for verdict, retriever, split, intact, other_split, other_intact in damage]
    others = [abs(float(other_intact) - float(other_split)) for *rest, other_split, other_intact in damage]
    source = INPUTS["sanity_log"]
    return {}, {"SanityFloorCases": (len(floor), source),
                "SanityFloorFailedOriginal": (sum(verdict == "FAIL" for verdict, *rest in floor), source),
                "SanityFloorLower": (f"{fixed(min(lower), 2)}--{fixed(max(lower), 2)}", source),
                "SanityDamageQuestions": (int(header.group(1)), source), "SanityDamageDocuments": (int(header.group(2)), source),
                "SanityDamageCases": (len(damage), source), "SanityDamagePassed": (sum(verdict == "PASS" for verdict, *rest in damage), source),
                "SanityDamageDrop": (f"{fixed(min(drops), 2)}--{fixed(max(drops), 2)}", source),
                "SanityDamageOtherMax": (fixed(max(others), 2), source)}


# Appendix A3: the events of RESULTS.md 8.3 whose evidence is checksummed or content-addressed (commits, the tag)
TIMELINE = [("Specification v1", "commit", "607d29c"), ("Specification v1.1: chunker pool, oracle, gap", "commit", "de4aff3"),
            ("Method 1 defined before any retrieval result", "commit", "a4c30f7"), ("Specification v1.2: first version, held-out sets", "commit", "b1bd7d1"), ("Specification v1.2: Method 1 rules", "commit", "4584c8f"),
            ("Method 1 rules added", "commit", "5503874"), ("Method 1 amendment: line blocks", "commit", "f92ba8c"),
            ("Amendment: floor test and tie rule", "commit", "a89b9ff"), ("RQ5 added (after the tuning scores)", "commit", "e59c69c"),
            (r"scorer\_v1 frozen", "commit", "448173c"), ("Grid extension after the first official run", "commit", "6032033"),
            ("Method 1 v1.2 (prefix cap)", "commit", "93d7e16"), ("P4 v2 on the tuning set", "commit", "a781ff7"),
            ("Held-out set 1: plan frozen", "commit", "305da55"), ("Held-out set 1: extraction (pdfplumber)", "run", "pdfplumber_record"),
            ("Held-out set 1: chunking", "run", "chunking_final_record"), ("Held-out set 1: gold", "commit", "a2c87c6"),
            ("Held-out set 1: scoring", "run", "p3_final_record"), ("Held-out set 1: analysis", "run", "p4_final"),
            ("Held-out set 1: result", "commit", "0d42cd0"), ("RQ5(a) design frozen", "commit", "8116310"),
            ("RQ5(b) design (after the held-out result)", "commit", "2bb6197"), ("RQ5(b) analysis", "run", "run_rq5b"),
            ("Answer-quality design frozen", "commit", "479a55c"), ("Answer-quality code", "commit", "e5a924a"),
            ("Correction (MP-DocVQA answers); judge-check code", "commit", "3d5407e"), ("Answer-quality result", "commit", "a6278ca"),
            ("Fixed-k analysis (RQ3)", "run", "fixedk_record"),
            ("Reports: gold drop, size by source (RQ2 descriptive), fixed-k design", "commit", "5a6b52d"), ("Errata", "commit", "3b9ecd6"),
            ("Errata", "commit", "56bd9ae"), ("Result files tracked (paper tag)", "tag", TAG),
            ("RQ3 control design", "commit", "86ac27a"), ("RQ3 control run", "run", "run_sweep"), ("RQ3 control result", "commit", "824a412"),
            ("Extension design", "commit", "b8e2810"), ("Second-embedder design", "commit", "9347166"),
            ("Held-out set 2: first design (CUAD, OHR-Bench)", "commit", "923f596"), ("Held-out set 2: PeerQA design", "commit", "4f1401e"),
            ("Held-out set 2: ViDoRe V3 design", "commit", "99bb88c"), ("Held-out set 2: documents registered", "commit", "639eb33"),
            ("Held-out set 2: extraction (pdfplumber)", "run", "run_h2_pdfplumber"), ("Held-out set 2: extraction (Docling)", "run", "run_h2_docling"),
            ("Held-out set 2: gold code and analysis note", "commit", "c36f7e5"), ("Held-out set 2: gold run", "run", "run_h2_gold"),
            ("Held-out set 2: gold-rule amendment", "commit", "b54b92c"), ("Held-out set 2: drop-rule gold run", "run", "run_h2_droprule"),
            ("Held-out set 2: analysis code, RQ2 clarification", "commit", "38bac40"), ("Held-out set 2: scoring", "run", "run_h2_scores"),
            ("Held-out set 2: RQ1 analysis", "run", "h2_drop"), ("Held-out set 2: result", "commit", "dea2882"),
            ("RQ2 on tuning declared descriptive", "commit", "00593e6")]
ZERO = "0" * 40


def first_pushes(read):
    """Full commit hash -> time of the first push to main that brought it, from GitHub's activity pages."""
    events = sorted((event for key in ("github_page1", "github_page2", "github_later") for event in read.json(key)), key=lambda event: event["timestamp"])
    pushed = {}
    for event in events:
        span = event["after"] if event["before"] == ZERO else f"{event['before']}..{event['after']}"
        moment = datetime.fromisoformat(event["timestamp"].replace("Z", "+00:00"))
        for commit in read.git("rev-list", span).split():
            pushed.setdefault(commit, moment)
    return pushed


def timeline(read):
    """Commit times from git (content-addressed), first push times from the activity pages, run times from the run
    records' created_at, the paper tag's commit time from git; Indian Standard Time."""
    pushed, rows = first_pushes(read), []
    shown = lambda moment: f"{moment.astimezone(IST):%m-%d %H:%M:%S}"
    for label, kind, ref in TIMELINE:
        if kind == "run":
            rows.append([label, f"\\texttt{{{escape(read.json(ref)['run_id'])}}}", shown(datetime.fromisoformat(read.json(ref)["created_at"])), "--"])
            continue
        commit = read.git("rev-parse", f"{ref}^{{commit}}")
        made, first = read.commit_time(commit), pushed.get(commit)
        if first and first < made:
            raise ValueError(f"{ref}: pushed before it was committed")
        rows.append([label, f"\\texttt{{{escape(ref) if kind == 'tag' else commit[:7]}}}", shown(made), shown(first) if first else "--"])
    return {"tables/a3_timeline.tex": tabular(r"p{4.2cm}lll", ["Event", "Commit / run / tag", "Made (IST)", "First pushed (IST)"], rows)}, {}


def long_date(moment):
    return f"{moment.astimezone(IST).day} {moment.astimezone(IST):%B %Y}"


def clock(moment):
    return f"{moment.astimezone(IST):%H:%M}"


def design(read):
    """Method facts: specification and freeze dates from git (the commit that first adds each spec file, the
    scorer_v1 tag) and the held-out scoring time from its run record; document and question counts of the tuning set
    from the split file, the P3 tuning scores and the P4 tuning record."""
    numbers = {}
    for name, (commit, path) in SPEC_COMMITS.items():
        if not read.added_in(path).startswith(commit):
            raise ValueError(f"{path} was first added in {read.added_in(path)}, not {commit}")
        numbers[name] = (long_date(read.commit_time(commit)), f"git {commit}, first adds {path}")
    pushes = first_pushes(read)
    for name, (commit, run) in RULE_COMMITS.items():
        made, pushed = read.commit_time(commit), pushes[read.git("rev-parse", commit)]
        if not made <= pushed < datetime.fromisoformat(read.json(run)["created_at"]) or long_date(made) != long_date(pushed):
            raise ValueError(f"{commit} was not committed and pushed on one day, before {INPUTS[run]}")
        numbers |= {f"Commit{name}": (commit, f"git {commit}"), f"DateCommit{name}": (long_date(made), f"git {commit}"),
                    f"TimePush{name}": (clock(pushed), f"{INPUTS['github_later']}, first push with {commit}")}
    for name, run in (("HeldOut", "p3_final_record"), ("HTwo", "run_h2_scores")):
        numbers[f"Time{name}Scored"] = (clock(datetime.fromisoformat(read.json(run)["created_at"])), f"{INPUTS[run]} created_at")
    if not read.tag_commit(SCORER_TAG).startswith(SCORER_COMMIT):
        raise ValueError(f"tag {SCORER_TAG} points to {read.tag_commit(SCORER_TAG)}, not {SCORER_COMMIT}")
    numbers["DateScorerFrozen"] = (long_date(read.commit_time(SCORER_COMMIT)), f"git {SCORER_COMMIT}, tag {SCORER_TAG}")
    numbers["DateHeldOutScored"] = (long_date(datetime.fromisoformat(read.json("p3_final_record")["created_at"])),
                                    f"{INPUTS['p3_final_record']} created_at")
    split = read.csv("split")
    tuning = set(split[split["split"] == "tuning"]["doc_id"])
    scores = read.csv("scores_tuning", usecols=["doc_id", "retriever", "budget"])
    scored = tuning & set(scores[(scores["retriever"] == "hybrid") & (scores["budget"] == BUDGET)]["doc_id"])
    main = read.json("p4_tuning_record")["stack"]["summary"]["full"]
    numbers |= {"TuningDocuments": (len(tuning), INPUTS["split"]),
                "TuningScoredDocuments": (len(scored), f"{INPUTS['scores_tuning']} (hybrid, Recall@{BUDGET})"),
                "TuningMainDocuments": (main["documents"], INPUTS["p4_tuning_record"]),
                "TuningMainQuestions": (main["questions"], INPUTS["p4_tuning_record"])}
    return {}, numbers


def method_facts(read):
    """Method numbers: the held-out 2 documents from the split file and the gold drop threshold, the first (cheapest-tie)
    tuning run and the answer temperature as tagged; the top tuning setup and the scanned questions from locked inputs."""
    corpora = pd.read_csv(io.StringIO(read.git("show", f"{LOCK_TAG}:{INPUTS['split']}")))
    corpora = corpora[corpora["split"] == "held_out_2"]["doc_id"].str.split("_").str[1].value_counts()
    threshold, first = (json.loads(read.tagged_file(path)) for path in (DROP_RULE, CHEAPEST_TIE_RUN))
    temperature = re.search(r"temperature=(\d+)", read.tagged_file("src/chunk/llm.py")).group(1)
    drop = read.csv("gold_drop_final")
    scanned = drop[(drop["split"] == "scanned_rq5") & (drop["gold_file"] == "docling")]
    split = f"{INPUTS['split']} at {LOCK_TAG}"
    numbers = {f"HTwoSelected{letters(corpus)}": (int(count), split) for corpus, count in corpora.items()}
    return {}, numbers | {"HTwoSelectedDocuments": (int(corpora.sum()), split),
                          "GoldDropThreshold": (threshold["threshold"], f"{DROP_RULE} at {TAG}"),
                          "CheapestTieBestRecall": (fixed(first["stack"]["summary"]["full"]["best_single_recall"]), f"{CHEAPEST_TIE_RUN} at {TAG}"),
                          "TuningTopRecall": (fixed(read.json("p4_tuning_record")["stack"]["summary"]["full"]["best_single_recall"]), INPUTS["p4_tuning_record"]),
                          "ScannedQuestions": (int(scanned["total"].sum()), INPUTS["gold_drop_final"]),
                          "AnswerTemperature": (temperature, f"src/chunk/llm.py at {TAG}")}


def setups_scoring(read):
    """Method facts on parsers, chunkers, retrieval and scoring: versions and scorer settings from the run records,
    the size grid from the tuning setup table, setup counts from the P4 records, and the shared post-processing and
    prefix cap from the code, which must be unchanged since the paper tag."""
    changed = read.changed_since_tag(CODE_AT_TAG)
    if changed:
        raise ValueError(f"code changed since {TAG}, constants would not be the frozen ones: {changed}")
    docling = read.json("docling_record")["stack"]["parser"]
    if docling["settings"].get("variant") or not docling["settings"]["do_ocr"] or docling["settings"]["ocr_engine"] != "OcrAutoOptions":
        raise ValueError("the Docling record is not the default automatic-OCR setup")
    variant = read.json("run_docling_headings")["stack"]["parser"]["settings"]
    scoring, fixedk = read.json("p3_tuning_record")["stack"], read.json("fixedk_record")["stack"]
    budgets = sorted(scoring["budgets"])
    settings = read.csv("p4_tuning_full", index_col=0).index.str.split("/").str[1].unique()
    sizes = {family: {int(match.group(1)) for setting in settings if (match := re.fullmatch(pattern, setting))}
             for family, pattern in SIZE_FAMILIES.items()}
    shared = sorted(set.intersection(*sizes.values()))
    steps = {later - earlier for earlier, later in zip(shared, shared[1:])}
    if len(steps) != 1:
        raise ValueError(f"the shared size grid is not evenly spaced: {shared}")
    extra = {family: sorted(found - set(shared)) for family, found in sizes.items() if found - set(shared)}
    full = lambda key: read.json(key)["stack"]["summary"]["full"]["setups"]
    record, code = INPUTS["p3_tuning_record"], f"{' and '.join(CODE_AT_TAG)} at {TAG}"
    rows = [[r"\texttt{" + escape(name) + "}", r"\texttt{" + escape(json.dumps(value).strip('"')) + "}"]
            for name, value in (docling["settings"] | {"table_mode": variant["table_mode"].split(".")[-1]}).items()]
    settings_table = tabular("ll", ["Setting", "Value"], rows)
    return {"tables/docling_settings.tex": settings_table}, {"DoclingVersion": (docling["version"], INPUTS["docling_record"]),
                "PdfplumberVersion": (read.json("pdfplumber_record")["stack"]["parser"]["version"], INPUTS["pdfplumber_record"]),
                "BMKone": (scoring["scorer"]["bm25"]["k1"], record), "BMb": (scoring["scorer"]["bm25"]["b"], record),
                "RRFk": (scoring["scorer"]["hybrid"]["k"], record), "EmbedDim": (f"{scoring['embedder']['dimension']:,}", record),
                "BudgetLow": (f"{budgets[0]:,}", record), "BudgetMain": (f"{budgets[1]:,}", record), "BudgetHigh": (f"{budgets[2]:,}", record),
                "TopKSmall": (min(fixedk["ks"]), INPUTS["fixedk_record"]), "TopKLarge": (max(fixedk["ks"]), INPUTS["fixedk_record"]),
                "FixedKBudget": (f"{fixedk['budget']:,}", INPUTS["fixedk_record"]),
                "TuningSetups": (full("p4_tuning_record"), INPUTS["p4_tuning_record"]), "HeldOutSetups": (full("p4_final"), INPUTS["p4_final"]),
                "SizeMin": (f"{shared[0]:,}", f"{INPUTS['p4_tuning_full']}; sizes shared by {', '.join(SIZE_FAMILIES)}; also {extra or 'none'}"),
                "SizeMax": (f"{shared[-1]:,}", INPUTS["p4_tuning_full"]), "SizeStep": (steps.pop(), INPUTS["p4_tuning_full"]),
                "ChunkMin": (MIN_TOKENS, code), "ChunkMax": (f"{MAX_TOKENS:,}", code),
                "PrefixCap": (f"{CHUNKERS['method1_tree']['prefix_share']:.0%}".replace("%", r"\%"), code)}


def first_pass_reconstruction(read):
    """Cohen's kappa of every first-pass table consistent with the spec note: the judge scores are fixed; the 28
    first-pass agreements are unchanged; 11 of the 12 disagreements are human 0.5 against judge 1; the 12th is the
    judge-0.5 case, whose first-pass human label was 0 or 1 (it is 1 now, and a disagreement cannot be 0.5).
    Returns the lowest and highest kappa and the number of disagreements the reconstruction rests on."""
    facts = read.csv("manual", dtype=str, keep_default_na=False).set_index("key")["value"]
    disagreements, long_correct = int(facts["judge_first_pass_disagreements"]), int(facts["judge_first_pass_long_correct"])
    cases = read.csv("judge_check", index_col="case").join(read.csv("judge_check_keys", index_col="case"))
    judge = cases.reset_index().merge(read.jsonl("aq_judgements"), on=KEYS)["score"].astype(float).tolist()
    zeros, halves, ones = (judge.count(value) for value in (0.0, 0.5, 1.0))
    if halves != disagreements - long_correct or zeros + halves + ones != len(judge):
        raise ValueError("the judge scores do not fit the reconstruction's assumptions")
    judged = [0.0] * zeros + [1.0] * ones + [0.5] * halves
    kappas = [cohen_kappa([0.0] * zeros + [1.0] * (ones - long_correct) + [0.5] * long_correct + [twelfth] * halves, judged)
              for twelfth in (0.0, 1.0)]
    return min(kappas), max(kappas), disagreements


def statistics_aq(read):
    """Statistics settings from the P4 records (checked against the tagged code), the answer-quality sample from
    its file and share, the judge first-pass reconstruction, and the size of the GOLDEN_200 check."""
    changed = read.changed_since_tag(CODE_AT_TAG)
    if changed:
        raise ValueError(f"code changed since {TAG}, constants would not be the frozen ones: {changed}")
    stack = read.json("p4_final")["stack"]
    if (stack["resamples"], stack["level"], stack["splits"]) != (RESAMPLES, LEVEL, SPLITS):
        raise ValueError("P4 record and tagged code disagree on resamples, level or splits")
    sample = read.csv("aq_sample").groupby("set")["question_id"].nunique()
    low, high, disagreements = first_pass_reconstruction(read)
    recon = "reconstruction from judge_check.csv, judgements.jsonl, manual_facts.csv"
    labels = read.csv("golden_labels", dtype=str, keep_default_na=False)
    record, aq = INPUTS["p4_final"], INPUTS["aq_sample"]
    return {}, {"CILevel": (f"{stack['level'] * 100:.0f}", record), "Resamples": (f"{stack['resamples']:,}", record),
                "SplitHalfReps": (stack["splits"], record), "AQSampleShare": (f"{AQ_SHARE:.0%}".replace("%", r"\%"), f"scripts/aq_run.py at {TAG}"),
                "AQTuningQuestions": (int(sample["tuning"]), aq), "AQHeldOutQuestions": (int(sample["held_out"]), aq),
                "AQScannedQuestions": (int(sample["scanned"]), aq),
                "JudgeReconKappaLow": (fixed(low, 2), recon), "JudgeReconKappaHigh": (fixed(high, 2), recon),
                "JudgeDisagreements": (disagreements, recon),
                "GoldenSampled": (len(labels), INPUTS["golden_labels"]),
                "GoldenInvalid": (int((labels["label"] == "invalid").sum()), INPUTS["golden_labels"]),
                "GoldenUnsure": (int((labels["label"] == "unsure").sum()), INPUTS["golden_labels"])}


def grid(read):
    """The full chunker grid of the tuning setup table, one row per family, primary choice set in bold."""
    settings = sorted(read.csv("p4_tuning_full", index_col=0).index.str.split("/").str[1].unique())
    primary = set(read.csv("p4_primary", index_col=0).index.str.split("/").str[1])
    order = lambda setting: [int(number) for number in re.findall(r"\d+", setting)] + [setting.endswith("_prefix")]
    rows = []
    for family, code in FAMILIES:
        members = sorted((setting for setting in settings if next(f for f, c in FAMILIES if setting.startswith(f)) == family), key=order)
        if members:
            names = [(r"\textbf{" + short(setting) + "}") if setting in primary else short(setting) for setting in members]
            rows.append([r"\texttt{" + escape(family) + "}", ", ".join(names)])
    unplaced = set(settings) - {setting for setting in settings if any(setting.startswith(family) for family, code in FAMILIES)}
    if unplaced:
        raise ValueError(f"settings without a family: {sorted(unplaced)}")
    return {"tables/grid.tex": tabular(r"lp{10.5cm}", ["Chunker", "Settings (bold: primary choice set of RQ1)"], rows)}, {}


def anchor_lines(text, anchor):
    lines = text.splitlines()
    return [line for line in lines if (line == anchor if anchor.startswith("#") else anchor in line)]


def note_date(line):
    """The first date of a spec line as YYYY-MM-DD, written so or as '7 Dec 2026'; None without one."""
    found = re.search(r"\d{4}-\d{2}-\d{2}|\d{1,2} [A-Z][a-z]{2} \d{4}", line)
    if not found:
        return None
    return found[0] if "-" in found[0] else f"{datetime.strptime(found[0], '%d %b %Y'):%Y-%m-%d}"


def deviations(read):
    """The deviations table (two parts, see DEVIATIONS_CONTINUED) and its counts: DEVIATIONS from the spec as tagged, the
    rows added after the tag (LATER_DISCLOSURES, DECEMBER_ROWS) from the working spec; every row anchored to its lines."""
    tagged, working = read.tagged_file(SPEC), (read.root / SPEC).read_text(encoding="utf-8")
    def table_rows(text, entries):
        rows = []
        for kind, anchors, summary in entries:
            found = [anchor_lines(text, anchor) for anchor in anchors]
            if any(len(lines) != 1 for lines in found):
                raise ValueError(f"spec anchor not on exactly one line: {[anchor for anchor, lines in zip(anchors, found) if len(lines) != 1]}")
            date = next(date for lines in found if (date := note_date(lines[0])))
            rows.append([date, kind, re.sub("@([A-Za-z]+)@", lambda match: f"\\{match[1]}{{}}", escape(summary))])
        return rows
    parts = [table_rows(tagged, DEVIATIONS) + table_rows(working, LATER_DISCLOSURES), table_rows(working, DECEMBER_ROWS)]
    bodies = [tabular(r"llp{11cm}", ["Date", "Kind", "What"], sorted(rows, key=lambda row: row[0])) for rows in parts]
    source = f"{SPEC}, rows of kind {{}} in deviations.tex"
    return ({"tables/deviations.tex": bodies[0].rstrip("\n") + "\n" + DEVIATIONS_CONTINUED + bodies[1]},
            {f"{kind.capitalize()}Count": (sum(row[1] == kind for rows in parts for row in rows), source.format(kind))
             for kind in ("deviation", "correction", "disclosure")})


MANUAL_SHOWN_ELSEWHERE = {"judge_first_pass_disagreements": "JudgeDisagreements"}  # one macro per number


def manual(read):
    """Typed numbers that cannot be recomputed (spec/paper_build_spec.md, section 6), each with its source. A fact that
    another builder already publishes under its own macro (MANUAL_SHOWN_ELSEWHERE) gets no Manual macro."""
    facts = read.csv("manual", dtype=str, keep_default_na=False)
    facts = facts[~facts["key"].isin(MANUAL_SHOWN_ELSEWHERE)]
    def shown(row):  # a proportion is written as a percent number (the text adds the percent sign)
        return f"{float(row.value) * 100:.0f}" if row.unit.startswith("proportion") else escape(row.value)
    return {}, {f"Manual{letters(row.key)}": (shown(row), f"{row.source_file} @ {row.source_commit}"
                                              + (" (percent)" if row.unit.startswith("proportion") else "")) for row in facts.itertuples(index=False)}


# --- facts behind the claims and disclosures ------------------------------------------------------------------------

def spread(values, sign=signed):
    return f"{sign(values.min())} to {sign(values.max())}"


def gap_width(record):
    low, high = record["gap_interval"]
    return fixed(high - low)


def question_counts(read):
    """Documents with few questions (RQ1), interval widths, and held-out 2 questions kept per parser."""
    final, drop = read.json("p4_final")["stack"]["summary"], read.json("h2_drop")["stack"]["summary"]["primary"]
    scores = read.csv("scores_h2")
    scores = scores[(scores["retriever"] == "hybrid") & (scores["budget"] == 1250)]
    common = question_matrix(scores, scores["setting"].unique())[0].groupby(level="doc_id").size()
    if (len(common), int(common.sum())) != (drop["documents"], drop["questions"]):
        raise ValueError("held-out 2 common set differs from the P4 record")
    setups = read.csv("p4_primary", index_col=0)
    held_out_1 = read.csv("p4_primary_documents")["questions"]
    numbers = {"RQonePrimaryGapWidth": (gap_width(final["primary"]), INPUTS["p4_final"]),
               "RQoneHTwoDropRuleGapWidth": (gap_width(drop), INPUTS["h2_drop"]),
               "RQoneOriginalSetups": (final["original"]["setups"], INPUTS["p4_final"]),
               "RQoneOneQuestionDocuments": (int((held_out_1 == 1).sum()), INPUTS["p4_primary_documents"]),
               "RQoneHTwoOneQuestionDocuments": (int((common == 1).sum()), INPUTS["scores_h2"]),
               "RQoneHTwoTwoQuestionDocuments": (int((common == 2).sum()), INPUTS["scores_h2"]),
               "RQoneHTwoMedianQuestions": (f"{common.median():g}", INPUTS["scores_h2"])}
    numbers["RQoneTiedLowestRecall"] = (fixed(setups.loc[setups["tied_with_best"], "recall"].min()), INPUTS["p4_primary"])
    numbers |= {f"RQonePareto{part}": (", ".join(short(setup) for setup in setups.index[setups[column]]), INPUTS["p4_primary"])
                for part, column in (("Tokens", "pareto_tokens"), ("Chunks", "pareto_chunks"))}
    kept = scores.groupby("parser")[["doc_id", "question_id"]].apply(lambda part: len(part.drop_duplicates()))
    numbers |= {f"HTwoKept{letters(parser)}": (int(count), INPUTS["scores_h2"]) for parser, count in kept.items()}
    return {}, numbers


def rq2_caveats(read):
    """RQ2 per corpus on held-out 2 (drop-rule gold), intervals including zero per budget, held-out 1 CUAD and FinanceBench."""
    frame, source = read.csv("h2_rq2"), INPUTS["h2_rq2"]
    run = read.json("h2_drop")["stack"]["scores_run"]
    every = frame[frame["corpus"] == "all"]
    zero = every[(every["low"] <= 0) & (every["high"] >= 0)].groupby("budget").size()
    numbers = {f"RQtwoHTwoIncludeZero{letters(budget)}": (int(zero.get(budget, 0)), source) for budget in (750, 1250)}
    primary = every[every["scores_run"] == run]
    clear = primary[(primary["low"] > 0) | (primary["high"] < 0)].groupby("budget").size()
    numbers |= {f"RQtwoHTwoPrimaryExcludeZero{letters(budget)}": (int(clear.get(budget, 0)), source) for budget in (750, 1250, 2000)}
    numbers["RQtwoHTwoParsers"] = (primary["parser"].nunique(), source)
    if not (primary["spearman"] < 0).all():
        raise ValueError("RQ2 held-out 2: the sign rule does not hold under the primary gold")
    numbers["RQtwoHTwoPrimaryNegative"] = (len(primary), source)
    numbers |= {f"RQtwoHTwo{letters(row.corpus)}{letters(row.parser)}{letters(row.budget)}": (signed(row.spearman), source)
                for row in frame[(frame["scores_run"] == run) & frame["corpus"].isin(["hr", "industrial", "pharmaceuticals"])].itertuples(index=False)}
    numbers |= {f"RQtwoHTwoDropRule{letters(row.parser)}{letters(row.budget)}CI": (interval(row.low, row.high), source)
                for row in primary[primary["budget"] == 2000].itertuples(index=False)}
    final, source = read.csv("size_final_summary"), INPUTS["size_final_summary"]
    cuad = final[final["source"] == "CUAD"].sort_values("budget")
    for parser, part in cuad.groupby("parser"):
        numbers |= {f"RQtwoHeldOutCUAD{letters(parser)}Rhos": (", ".join(fixed(rho, 2) for rho in part["spearman_size_recall"]), source),
                    f"RQtwoHeldOutCUAD{letters(parser)}LargestBestSize": (part["best_size"].iloc[-1], source)}
    numbers["RQtwoHeldOutCUADDocuments"] = (cuad["documents"].iloc[0], source)
    drop = read.csv("gold_drop_final").query("source == 'FinanceBench' and gold_file == 'docling'").iloc[0]
    numbers |= {"FinanceBenchQuestions": (drop["total"], INPUTS["gold_drop_final"]), "FinanceBenchKept": (drop["kept"], INPUTS["gold_drop_final"])}
    return {}, numbers


def rq3_controls(read):
    """RQ3 budget sweep and random floor (tuning): size 256 minus size 1,024, the 24 tested comparisons."""
    tests, source = read.csv("sweep_tests").query("tested"), INPUTS["sweep_tests"]
    if read.csv("sweep_crossover")["crossover_budget"].notna().any():
        raise ValueError("a crossover exists: the text says none")
    numbers = {"RQthreeSweepTests": (len(tests), source), "RQthreeSweepSignificant": (int((tests["holm_p"] < 0.05).sum()), source),
               "RQthreeSweepMaxHolm": (fixed(tests["holm_p"].max()), source), "RQthreeSweepDocuments": (tests["documents"].iloc[0], source)}
    sizes = [int(re.search(r"(?:size|_T)(\d+)", setting)[1]) for setting in read.json("run_sweep")["stack"]["settings"]]
    numbers |= {"RQthreeSweepSmallSize": (min(sizes), INPUTS["run_sweep"]), "RQthreeSweepLargeSize": (f"{max(sizes):,}".replace(",", "{,}"), INPUTS["run_sweep"])}
    for name, cut, kind in (("Budget", "budget", "recall"), ("Recall", "k", "recall"), ("Lift", "k", "lift")):
        numbers[f"RQthreeSweep{name}"] = (spread(tests[(tests["measure"] == cut) & (tests["value"] == kind)]["difference"]), source)
    return {}, numbers


def disclosures(read):
    """Containment (RQ4), RQ5 sample sizes, extension results, the nomic tests and the Indian share of the questions."""
    numbers = {"RQfourSetups": (len(read.csv("aq_held_out")), INPUTS["aq_held_out"]),
               "RQfiveADigitalDocuments": (read.csv("rq5_digital")["documents"].iloc[0], INPUTS["rq5_digital"]),
               "RQfiveBDocuments": (read.csv("rq5_chunker")["documents"].iloc[0], INPUTS["rq5_chunker"])}
    for name, key in (("HeldOut", "aq_held_out"), ("Tuning", "aq_tuning"), ("Scanned", "aq_scanned")):
        table = read.csv(key).sort_values("contained")
        numbers |= {f"RQfourContained{name}{part}": (value, INPUTS[key]) for part, value in {
            "Best": short(f"{table['parser'].iloc[-1]}/{table['setting'].iloc[-1]}"), "BestValue": fixed(table["contained"].iloc[-1]),
            "Lowest": short(f"{table['parser'].iloc[0]}/{table['setting'].iloc[0]}"), "LowestValue": fixed(table["contained"].iloc[0])}.items()}
    versus, source = read.csv("extension_versus").query("budget == 1250 and variant == 'all'").set_index("setup"), INPUTS["extension_versus"]
    numbers |= {"ExtSetups": (len(versus), source), "ExtLower": (int(((versus["difference"] < 0) & (versus["holm_p"] < 0.05)).sum()), source)}
    for name, setup in (("Hybrid", "docling/docling_hybrid_noprefix"), ("SectionDocling", "docling/section_table_prefix"),
                        ("SectionPdfplumber", "pdfplumber/section_table_prefix")):
        numbers |= {f"Ext{name}Diff": (signed(versus.loc[setup, "difference"]), source),
                    f"Ext{name}CI": (interval(versus.loc[setup, "low"], versus.loc[setup, "high"]), source)}
    rules = read.csv("extension_rules").query("setting == 'docling_hybrid_noprefix'").iloc[0]
    numbers |= {"ExtHybridChunks": (f"{int(rules['hybrid_chunks']):,}", INPUTS["extension_rules"]),
                "ExtHybridUnlocated": (f"{int(rules['unlocated']):,}", INPUTS["extension_rules"])}
    nomic = read.csv("robustness_rq3").query("embedder == 'nomic' and variant == 'without Indian'")
    numbers |= {"RobNomicTests": (len(nomic), INPUTS["robustness_rq3"]), "RobNomicAboveHolm": (int((nomic["holm_p"] > 0.05).sum()), INPUTS["robustness_rq3"])}
    for name, key in (("Tuning", "tuning_p4"), ("HeldOut", "held_out_no_indian")):
        questions = read.csv(key).query("scope == 'primary'")["questions"]
        numbers[f"Indian{name}Questions"] = (questions.max() - questions.min(), INPUTS[key])
    return {}, numbers


SPEC_FACTS = {  # numbers the text takes from a spec note: read from the spec as tagged (LOCK_TAG)
    "HTwoQueries": r"Result: 53 documents, (\d+) queries", "TieCostDifference": r"differences of ([\d.]+) token per document",
    "TieUnresolvedSetups": r"\((\d+) of 100 setups tied at 4 questions\)", "CheapestOracleBelowDocuments": r"oracle was below the best single on\s+(\d+) documents",
    "RandomOrders": r"averaged over (\d+) random permutations", "JudgePassMark": r"agreement is at least (\d+)%",
    "HTwoMaxPages": r"at least 2 eligible queries and at most (\d+) pages"}


def spec_facts(read):
    text, numbers = read.git("show", f"{LOCK_TAG}:{SPEC}"), {}
    for name, pattern in SPEC_FACTS.items():
        found = set(re.findall(pattern, text))
        if len(found) != 1:
            raise ValueError(f"{name}: {len(found)} values in the spec")
        numbers[name] = (found.pop(), f"{SPEC} at {LOCK_TAG}")
    return {}, numbers


# --- RQ6, Phase 3, closed-book and memory checks, chunk-size shares (post hoc; spec v1.2 notes (u) to (mm)) ----------

KIND_NAMES = {"mmlb": "MMLongBench", "mixed": "Mixed"}
MEASURE_NAMES = {"evidence_page_hit": "evidence page hit", "word_for_word": "word for word", "gold_contained": "gold contained",
                 "f1": "token F1", "answer_contained": "answer contained", "not_found": "not found",
                 "unanswerable_not_found": "unanswerable, not found"}
RETRIEVAL_MEASURES = ("evidence_page_hit", "word_for_word", "gold_contained")
RQ6_SETUPS = {"tool": "Tool (LC-256)", "baseline": "Baseline (LC-def)", "top_method1_tree": "M1-256", "top_recursive": "Rec-256o64",
              "top_fixed_token": "FT-256"}  # settings: src/agent/rq6.py SETUPS
TYPE_NAMES = {"no_text_layer": "No text layer (Docling)", "docling_some_text": "Some pages without text (Docling)",
              "pdfplumber": "Text layer on every page (pdfplumber)"}
HAIKU = "claude-haiku-5-5"
SET_NAMES = {"mmlb_answerable": "MMLongBench, answerable", "mmlb_unanswerable": "MMLongBench, unanswerable", "mixed": "Mixed"}
BUDGET_KEYS = {750: "750", 2000: "2000"}
SHARE_SETS = {"tuning": "Tuning", "held-out 1": "HeldOutOne", "held-out 2": "HeldOutTwo", "RQ6 mmlb": "RQsixMMLongBench", "RQ6 mixed": "RQsixMixed"}


def half_up(row):
    """An RQ6 comparison with its values, locked at 4 decimals, rounded half up to 3 as in RESULTS.md (0.0595 -> 0.060;
    binary rounding gives 0.059); -0.0 becomes 0."""
    return {**row, **{key: float(Decimal(str(row[key])).quantize(Decimal("0.001"), ROUND_HALF_UP)) + 0.0 for key in ("difference", "low", "high")}}


def difference(row, low="low", high="high", value="difference"):
    return f"{signed(row[value])} {interval(row[low], row[high])}"


def comparison_numbers(name, row, source):
    """Difference, interval, documents and questions of one tool-minus-baseline comparison."""
    return {f"{name}Diff": (signed(row["difference"]), source), f"{name}CI": (interval(row["low"], row["high"]), source),
            f"{name}Documents": (int(row["documents"]), source), f"{name}Questions": (int(row["questions"]), source)}


def sizes(row, other=None):
    """'95 / 286', with the other model's questions in parentheses where they differ."""
    note = f" ({int(other['questions'])})" if other is not None and other["questions"] != row["questions"] else ""
    return f"{int(row['documents'])} / {int(row['questions'])}{note}"


def rq6(read):
    """RQ6 main result: the Holm family of ten, the same answer measures with Claude Haiku (outside the family), and the
    document means of every setup."""
    family, haiku = read.csv("rq6_comparisons"), read.json("rq6_haiku")["rq6"]
    claude = {(row["kind"], row["measure"]): half_up(row) for row in haiku["tool_minus_baseline_outside_holm"]}
    source, haiku_source, means_source = INPUTS["rq6_comparisons"], INPUTS["rq6_haiku"], INPUTS["rq6_analysis"]
    numbers, groups = {"RQsixComparisons": (len(family), source)}, {"Retrieval": [], "Answers": []}
    for row in map(half_up, family.to_dict("records")):
        kind, measure = KIND_NAMES[row["kind"]], row["measure"]
        name, other, holm_p = f"{kind}{letters(measure)}", claude.get((row["kind"], measure)), holm_text(row["holm_p"], len(family))
        numbers |= comparison_numbers(f"RQsix{name}", row, source) | {f"RQsix{name}Holm": (holm_p, source)}
        if other:
            numbers |= comparison_numbers(f"RQsixHaiku{name}", other, haiku_source) | {f"RQsixHaiku{name}P": (holm_text(other["p"], 1), haiku_source)}
        groups["Retrieval" if measure in RETRIEVAL_MEASURES else "Answers"].append(
            [f"{kind}, {MEASURE_NAMES[measure]}", sizes(row, other), difference(row), holm_p,
             *((difference(other), holm_text(other["p"], 1)) if other else ("--", "--"))])
    if len(family) != 10 or len(claude) != len(groups["Answers"]):
        raise ValueError("RQ6: the Holm family is not the ten comparisons, or Haiku's differ from the answer measures")
    means = read.json("rq6_analysis")["retrieval_document_means_all_setups"]
    numbers |= {f"RQsix{letters(setup)}{KIND_NAMES[kind]}{letters(measure)}Mean":
                (f"{value:,.0f}" if measure == "tokens_read" else fixed(value), means_source)
                for setup in RQ6_SETUPS for kind, values in means[setup].items() for measure, value in values.items()}
    numbers |= {f"RQsixHaiku{letters(setup)}{KIND_NAMES[kind]}{letters(measure)}Mean": (fixed(value), haiku_source)
                for setup in ("tool", "baseline") for kind, values in haiku["document_means"][setup].items() for measure, value in values.items()}
    main = grouped_tabular("lrllll", ["Tool minus baseline", "Docs / questions", r"Gemini [95\%]", "Holm $p$", r"Haiku [95\%]", "$p$"], groups)
    columns = [("mmlb", "evidence_page_hit"), ("mmlb", "word_for_word"), ("mixed", "gold_contained")]
    setups = tabular("lrrr", ["Document means", *(f"{KIND_NAMES[kind]}, {MEASURE_NAMES[measure]}" for kind, measure in columns)],
                     [[label, *(fixed(means[setup][kind][measure]) for kind, measure in columns)] for setup, label in RQ6_SETUPS.items()])
    return {"tables/rq6.tex": f"{main}\n\\vspace{{6pt}}\n\n{setups}", "tables/rq6_compact.tex": main}, numbers


def rq6_tokens(read):
    """Tokens read without the PDFs whose baseline context is empty (pdfplumber finds no text: 0 tokens on every question).
    Both setups are averaged over the same remaining PDFs; the tool has no empty context."""
    frame, source = read.csv("rq6_measures"), INPUTS["rq6_measures"]
    frame, numbers = frame[frame["setup"].isin(["tool", "baseline"])], {}
    for kind, part in frame.groupby("kind"):
        tokens = part.pivot_table(index="pdf", columns="setup", values="tokens_read", aggfunc=["mean", "max"])
        empty = tokens["max"]["baseline"] == 0
        questions = part[(part["setup"] == "baseline") & (part["tokens_read"] == 0)]
        if (part[part["setup"] == "tool"]["tokens_read"] == 0).any() or set(questions["pdf"]) != set(tokens.index[empty]):
            raise ValueError("rq6_tokens: an empty tool context, or a PDF with only some empty baseline contexts")
        name = KIND_NAMES[kind]
        numbers |= {f"RQsix{name}EmptyContextFiles": (int(empty.sum()), source), f"RQsix{name}EmptyContextQuestions": (len(questions), source)}
        numbers |= {f"RQsix{letters(setup)}{name}TokensReadNonEmptyMean": (f"{tokens['mean'][setup][~empty].mean():,.0f}", source) for setup in ("tool", "baseline")}
    return {}, numbers


def rq6_documents(read):
    """MMLongBench-Doc from the dataset to the scored documents, from the committed counts (scripts/rq6_document_counts.py).
    Where the dataset itself is present, its checksum is verified and the counts are made again and compared."""
    saved, source = read.json("rq6_document_counts"), INPUTS["rq6_document_counts"]
    if read.path("rq6_dataset").exists():
        from scripts.rq6_document_counts import document_counts  # here: the import loads the agent's model code
        verify(read.root, {"rq6_dataset"})
        if document_counts(read.path("rq6_dataset"), read.csv("rq6_measures")) != saved["documents"]:
            raise ValueError(f"{source} differs from the counts of the dataset")
    return {}, {f"RQsixMMLongBenchDocs{name}": (count, source) for name, count in saved["documents"].items()}


def rq6_page_types(read):
    """Mixed PDFs by the page that holds the gold (spec notes (k), (l)): tool minus baseline for questions whose gold lies on
    a replaced page or only on pages with text; the pages replaced and the questions without a located gold, from the freeze."""
    freeze, source, record = read.json("rq6_manifest")["mixed"], INPUTS["rq6_manifest"], read.json("rq6_freeze")
    if record["output_sha256"][source] != hashlib.sha256(read.raw("rq6_manifest")).hexdigest():
        raise ValueError("rq6_page_types: the manifest is not the one of the freeze record")
    located, documents = freeze["gold_located"], freeze["documents"]
    questions = {"replaced_page": sum(row["on_replaced_page"] for row in located),
                 "image_free_page": sum(bool(row["gold_pages"]) and not row["on_replaced_page"] for row in located)}
    numbers = {"RQsixMixedPageShare": (f"{freeze['image_percent']}\\%", source),
               "RQsixMixedPagesReplaced": (sum(len(document["replaced_pages"]) for document in documents), source),
               "RQsixMixedPages": (sum(document["pages"] for document in documents), source),
               "RQsixMixedGoldNotLocated": (len(located) - sum(questions.values()), source)}
    for name, group in read.json("rq6_analysis")["mixed_by_page_type_descriptive"].items():
        if group["questions"] != questions[name]:
            raise ValueError(f"rq6_page_types: {name} has other questions in the analysis than in the freeze")
        for measure, row in group["tool_minus_baseline_outside_holm"].items():
            numbers |= comparison_numbers(f"RQsixMixed{letters(name)}{letters(measure)}", half_up(row), INPUTS["rq6_analysis"])
    return {}, numbers


NOTES_COMMIT = "4f11f76"  # the spec as committed on 22 December 2026: its commit fixes the text of the notes read below
NOTE_DATES = {  # macro -> the start of the spec line whose first date it gives
    "DateRQfiveAdded": "## Research question added 2026-11-05", "DateRQfiveA": "## RQ5(a) parser settings test, design frozen",
    "DateRQfiveB": "## RQ5(b) design, written before the analysis", "DateRQfourDesign": "## Answer-quality check (AQ), design frozen",
    "DateJudgeAmendment": "- AQ judge amendment (2026-11-11): the judge", "DateRQfourResult": "## AQ result (",
    "DateTieRules": "## P4 analysis rules, amended after the first dev run", "DateDropAndSizeReports": "## Size curve by source (reporting",
    "DateFixedK": "## P3 fixed-k re-scoring (diagnostic)", "DateRQthreeControl": "## RQ3 controls: budget sweep and random floor, design",
    "DateReproduction": "## Reproduction check (", "DateHTwoSelection": "## Held-out set 2: ViDoRe V3 (replaces PeerQA)",
    "DateHTwoGoldRule": "## Held-out set 2: gold rule amendment", "DateHTwoAnalysis": "## Held-out set 2: step 4 analysis",
    "DateRQsixDesign": "RQ6 test, agent run 3 (specified", "DateHaikuReanswer": "Clarification before any run (7 Dec 2026), RQ6 test: (t)",
    "DatePostHocAnalyses": "(ff) Analyses defined before they are run", "DateGoldReview": "2. Hand review after the split lock (F02). On "}
NOTE_FACTS = {  # macro -> the number in a spec note, one value in the whole text
    "GoldRuleFitted": r"was fitted on (\d+) hand-reviewed Docling placements", "GoldRuleFittedHeldOut": r"placements, (\d+) of them from held-out set 1",
    "GoldRuleChecked": r"second sheet of (\d+) pdfplumber placements", "GoldRuleMisclassified": r"it misclassified (\d+)\.",
    "MDELevel": r"\((\d+)% two-sided, 80% power\)", "MDEPower": r"\(5% two-sided, (\d+)% power\)", "HRCheckShapeLimit": r"differ by more than (\d+)% \(",
    "GoldReviewHeldOut": r"reviewed by hand \((\d+) of \d+ sheet rows", "GoldReviewRows": r"reviewed by hand \(\d+ of (\d+) sheet rows",
    "GoldReviewLabelled": r"sheet rows, (\d+) labelled\)", "IndianDevelopmentRuns": r"it was chunked in (\d+) development runs",
    "IndianGeminiRuns": r"its text was sent to Gemini in (\w+) of them"}  # a number word becomes a number


def method_notes(read):
    """Dates and numbers that Method takes from spec notes, read at NOTES_COMMIT, and the day held-out set 2 was scored."""
    text, source, numbers = read.git("show", f"{NOTES_COMMIT}:{SPEC}"), f"{SPEC} at {NOTES_COMMIT}", {}
    for name, start in NOTE_DATES.items():
        lines = [line for line in text.splitlines() if line.startswith(start)]
        if len(lines) != 1:
            raise ValueError(f"{name}: {len(lines)} spec lines start with {start!r}")
        numbers[name] = (long_date(datetime.fromisoformat(f"{note_date(lines[0])}T12:00:00+05:30")), source)
    for name, pattern in NOTE_FACTS.items():
        found = set(re.findall(pattern, text))
        if len(found) != 1:
            raise ValueError(f"{name}: {len(found)} values in the spec")
        value = found.pop()
        numbers[name] = ((str(COUNT_WORDS.index(value)) if value in COUNT_WORDS else value) + (r"\%" if name.startswith(("MDE", "HRCheck")) else ""), source)
    numbers["DateHTwoScored"] = (long_date(datetime.fromisoformat(read.json("run_h2_scores")["created_at"])), INPUTS["run_h2_scores"])
    return {}, numbers


def method_settings(read):
    """Settings that Method names: seed, the factor of the minimum detectable effect, the setups of RQ4, RQ5 and RQ6, LangChain's defaults."""
    listed = lambda key: ", ".join(dict.fromkeys(short(f"docling/{setting}").split("/")[1] for setting in sorted(
        read.csv(key)["setting"].unique(), key=lambda name: ([family for family, code in FAMILIES if name.startswith(family)][0], int((re.findall(r"\d+", name) or [0])[0])))))
    size, overlap = re.search(r"\(([\d,]+) characters, (\d+)-character overlap", read.tagged_file("src/chunk/chunkers.py")).groups()
    setups = read.json("rq6_analysis")["retrieval_document_means_all_setups"]
    return {}, {"Seed": (read.json("p4_final")["stack"]["seed"], INPUTS["p4_final"]),
                "MDEFactor": (read.json("bound_record")["stack"]["mde_factor"], INPUTS["bound_record"]),
                "LangChainDefaultSize": (size, f"src/chunk/chunkers.py at {TAG}"), "LangChainDefaultOverlap": (overlap, f"src/chunk/chunkers.py at {TAG}"),
                "RQfourSettingList": (listed("aq_held_out"), INPUTS["aq_held_out"]), "RQfiveASettingList": (listed("aq_scanned"), INPUTS["aq_scanned"]),
                "RQfiveASettings": (read.csv("aq_scanned")["setting"].nunique(), INPUTS["aq_scanned"]),
                "RQfiveBFamilies": (read.csv("rq5_chunker")["family"].nunique(), INPUTS["rq5_chunker"]),
                "RQsixTopSetups": (", ".join(RQ6_SETUPS[name] for name in setups if name.startswith("top_")), INPUTS["rq6_analysis"])}


def haiku_results(read):
    """Every Claude Haiku result, descriptive and outside the Holm family (spec notes (p) and (t)): the RQ4 questions answered again
    per set and setup, the document means of the five RQ6 setups, and both runs of agent test 4."""
    summary, source = read.json("rq6_haiku"), INPUTS["rq6_haiku"]
    columns, numbers, again = ["f1", "answer_contained", "not_found"], {}, {}
    for split in ("tuning", "held_out"):
        result, name = summary["rq4"][split], f"RQfourHaiku{letters(split)}"
        again[split] = pd.DataFrame(result["setups"]).T
        numbers |= {f"{name}{setting_part('docling', setting)}{letters(column)}": (fixed(row[column]), source)
                    for setting, row in again[split].iterrows() for column in columns}
        numbers |= {f"{name}Spearman{letters(column)}": (fixed(result["spearman_with_recall"][column], 2), source) for column in columns[:2]}
        ranked = again[split]["f1"].sort_values()
        numbers |= {f"{name}{place}{part}": (value, source) for place, index in (("Lowest", 0), ("NextLowest", 1), ("Best", -1))
                    for part, value in (("", short(f"docling/{ranked.index[index]}")), ("Value", fixed(ranked.iloc[index])))}
    sample, questions = read.csv("aq_sample"), {split: int(table["questions"].iloc[0]) for split, table in again.items()}
    if list(questions.values()) != [int((sample["set"] == split).sum()) for split in questions]:
        raise ValueError(f"haiku_results: {questions} questions are not those of RQ4")
    names = ["F1", "Contained", "Not found"]
    rq4_rows = [[short(f"docling/{setting}"), *(fixed(table.loc[setting, column]) for table in again.values() for column in columns)] for setting in again["tuning"].index]
    rq4_rows.append([r"Spearman's $\rho$ with recall", *(cell for split in again for cell in (*(numbers[f"RQfourHaiku{letters(split)}Spearman{part}"][0] for part in ("FOne", "AnswerContained")), "--"))])
    means = summary["rq6"]["document_means"]
    numbers |= {f"RQsixHaiku{letters(setup)}{KIND_NAMES[kind]}{letters(measure)}Mean": (fixed(value), source) for setup in RQ6_SETUPS
                if setup not in ("tool", "baseline") for kind, values in means[setup].items() for measure, value in values.items()}  # rq6 names those two
    rq6_rows = [[label, *(fixed(means[setup]["mixed"][column]) for column in columns), *(fixed(means[setup]["mmlb"][column]) for column in [*columns, "unanswerable_not_found"])]
                for setup, label in RQ6_SETUPS.items()]
    runs = {"run1": ("One", "Run 1 (M1-384)"), "run2": ("Two", "Run 2 (LC-256)")}
    numbers |= {f"AgentTestHaikuRun{number}{letters(kind)}{letters(column)}": (fixed(row[column]), source)
                for run, (number, label) in runs.items() for kind, row in summary["at4"][run].items() for column in columns}
    asked = {row["questions"] for run in summary["at4"].values() for row in run.values()}
    if len(asked) != 1:
        raise ValueError(f"haiku_results: agent test 4 has {asked} questions per kind")
    numbers["AgentTestQuestionsPerKind"] = (asked.pop(), source)
    at4_rows = [[label, *(fixed(summary["at4"][run][kind][column]) for kind in ("digital", "scanned") for column in columns)] for run, (number, label) in runs.items()]

    def block(first, groups, rows):
        return tabular("l" + "r" * (len(rows[0]) - 1), [first, *(f"{group}: {names[0]}" if index == 0 else names[index] for group in groups for index in range(3)),
                                                       *(["Unansw.: not found"] if len(rows[0]) == 8 else [])], rows)
    body = [block("RQ4, digital PDFs", ("Tuning", "Held-out set~1"), rq4_rows), block("RQ6", ("Mixed", "MMLongBench"), rq6_rows), block("Agent test", ("Digital", "Scanned"), at4_rows)]
    return {"tables/haiku_results.tex": "\n\\vspace{6pt}\n\n".join(body)}, numbers


HARDWARE = {"docling": "Docling", "pdfplumber": "pdfplumber", "page": "Page", "langchain_default": "LangChain default", "langchain_recursive": "LangChain, our sizes",
            "fixed_token": "Fixed-token", "recursive": "Recursive", "method1_tree": "M1", "sentence": "Sentence groups", "llm_regex": "LLM-regex", "semantic": "Semantic"}
MACHINES = {"kaggle gpu": ("KaggleGPU", "Kaggle GPU"), "kaggle cpu": ("KaggleCPU", "Kaggle CPU"), "laptop": ("Laptop", "laptop")}


def hardware(read):
    """Measured seconds per document and peak memory of the study's parsers (default settings, the pinned Docling) and grid chunkers
    (on Kaggle) from the run records (scripts/hardware_summary.py). The CSV also holds the laptop chunking and the extension chunkers."""
    table, source = read.csv("hardware"), INPUTS["hardware"]
    pinned = read.json("docling_record")["stack"]["parser"]["version"]
    rows = table[table["name"].isin(HARDWARE) & ((table["kind"] == "chunker") & (table["machine"] == "kaggle gpu")
                                                 | (table["kind"] == "parser") & ((table["name"] != "docling") | (table["version"] == pinned)))]
    if len(rows) != len(HARDWARE) + 1 or rows["failed"].any():  # Docling was run on both Kaggle machines
        raise ValueError("hardware: a parser or chunker is missing or named twice, or a document failed")
    order = list(HARDWARE)
    rows, numbers, groups = rows.sort_values(["name", "machine"], key=lambda column: column.map(order.index) if column.name == "name" else column.map(list(MACHINES).index)), {}, {"Parsers": [], "Chunkers": []}
    for row in rows.itertuples(index=False):
        part, label = MACHINES[row.machine]
        cells = {"Timed": f"{row.timed:,}", "MedianSeconds": f"{row.median_seconds:,.1f}", "MaxSeconds": f"{row.max_seconds:,.0f}",
                 "PeakRAM": fixed(row.peak_ram_mb / 1024, 1), "PeakGPU": fixed(row.gpu_peak_mb / 1024, 1) if row.gpu_peak_mb else "--"}
        numbers |= {f"Hardware{letters(row.name)}{part if row.kind == 'parser' else ''}{name}": (value, source) for name, value in cells.items() if value != "--"}
        groups["Parsers" if row.kind == "parser" else "Chunkers"].append([HARDWARE[row.name] + (f", {label}" if row.kind == "parser" else ""), *cells.values()])
    light = rows[(rows["kind"] == "chunker") & (rows["name"] != "semantic")]
    numbers["HardwareLightChunkersPeakRAM"] = (fixed(light["peak_ram_mb"].max() / 1024, 1), source)
    return {"tables/hardware.tex": grouped_tabular("lrrrrr", ["", "Timed", "Median s", "Max.\\ s", "RAM", "GPU"], groups)}, numbers


def answer_settings(read):
    """Hosted-model settings, answer days, capped and failed answers, and the Claude Haiku requests per part, from the run records.
    Every Gemini session must have the same settings, and the parts of the Haiku batches must add up to the compute table."""
    sessions = {key: read.json(key)["stack"] for key in INPUTS if key.startswith("gemini_")}
    settings = {(llm["model"], llm["temperature"], llm["max_output_tokens"], llm["thinking_sent"]["thinking_level"])
                for stack in sessions.values() if (llm := stack.get("llm"))}
    if len(settings) != 1 or (only := settings.pop())[1:2] + only[3:] != (0, "MINIMAL"):
        raise ValueError(f"answer_settings: Gemini sessions differ: {settings}")
    analysis, haiku = read.json("rq6_analysis"), read.json("rq6_haiku")
    capped = analysis["answers_stopped_at_max_tokens"]
    if capped["max_output_tokens"] != only[2]:
        raise ValueError("answer_settings: the analysis names another output cap")

    def day(name, moments):
        days = {long_date(datetime.fromisoformat(moment)) for moment in moments}
        if len(days) != 1:
            raise ValueError(f"{name}: {sorted(days)}")
        return days.pop()
    rq6 = [stack[end] for key, stack in sessions.items() if key.startswith(("gemini_tool", "gemini_baseline")) for end in ("started_at", "ended_at") if stack.get(end)]
    batches = [read.json(key)["stack"] for key in ("haiku_first", "haiku_rerun")]
    parts = [(name.split("/")[0], count) for stack in batches for name, count in stack["requests_per_part"].items()]
    requests = {part: sum(count for name, count in parts if name == part) for part in ("rq6", "rq4", "at4")}
    compute = read.csv("compute_all")
    if sum(requests.values()) != compute[compute["group"] == "study"]["haiku_requests"].sum() or sum(count for name, count in parts) != sum(requests.values()):
        raise ValueError(f"answer_settings: the Haiku requests per part {requests} do not add up to the compute table")
    sample, source = read.json("closed_sample")["stack"], INPUTS["rq6_analysis"]
    reported = [count["max_tokens"] for path, count in haiku["stopped_at_max_tokens"]["files"].items() if "/trial" not in path]
    return {}, {"GeminiOutputCap": (only[2], INPUTS["gemini_tool_3"]), "HaikuOutputCap": (f"{haiku['params']['max_tokens']:,}", INPUTS["rq6_haiku"]),
                "HaikuAnswersAtCap": (sum(reported), INPUTS["rq6_haiku"]),
                "RQsixToolAnswersAtCap": (capped["setups"]["tool"]["max_tokens"], source), "RQsixBaselineAnswersAtCap": (capped["setups"]["baseline"]["max_tokens"], source),
                "RQsixGeminiFailures": (sum(setup.get("answers", 0) for setup in analysis["failures"].values()), source),
                "DateRQsixGemini": (day("DateRQsixGemini", rq6), INPUTS["gemini_tool_1"]),
                "DateRQsixHaiku": (day("DateRQsixHaiku", [read.json(key)["created_at"] for key in INPUTS if key.startswith("haiku_")]), INPUTS["haiku_first"]),
                "DateClosedBook": (day("DateClosedBook", [sessions["gemini_closed"][end] for end in ("started_at", "ended_at")]), INPUTS["gemini_closed"]),
                "DateMemory": (day("DateMemory", [sessions["gemini_memory"][end] for end in ("started_at", "ended_at")]), INPUTS["gemini_memory"]),
                "ClosedBookSample": (sum(sample["sample_per_set"].values()), INPUTS["closed_sample"]), "ClosedBookPool": (sample["pool"], INPUTS["closed_sample"]),
                "HaikuFirstBatch": (f"{batches[0]['requests']:,}", INPUTS["haiku_first"]), "HaikuRerunBatch": (batches[1]["requests"], INPUTS["haiku_rerun"]),
                **{f"HaikuRequests{name}": (f"{requests[part]:,}", INPUTS["haiku_first"]) for part, name in (("rq6", "RQsix"), ("rq4", "RQfour"), ("at4", "AgentTest"))}}


# Source -> (how the questions were made: RESULTS.md 8.4; licence of questions and annotations, which must stand in its row of NOTICE.md)
SOURCES = {"CUAD": ("Contract clauses labeled by hand", "CC BY 4.0", "CUAD v1 |"), "QASPER": ("Written by people", "CC BY 4.0", "QASPER"),
           "OHR-Bench": ("LLM-generated, then filtered", "CC BY 4.0", "OHR-Bench v2"),
           "Indian": ("LLM-generated, partly spot-checked", "Apache-2.0", "Indian regulatory documents"),
           "UniDoc": ("LLM-generated, checked by people", "CC BY-NC 4.0", "UniDoc-Bench"), "FinanceBench": ("By people, some from templates", "CC BY-NC 4.0", "FinanceBench"),
           "ViDoRe V3": ("People or synthetic; pages verified by people", "CC BY 4.0", "ViDoRe V3"),
           "MP-DocVQA": ("Reused from SP-DocVQA", "MIT", "MP-DocVQA"),
           "MMLongBench-Doc": ("People, or taken from other datasets", "CC BY-NC 4.0", "MMLongBench-Doc"),
           "CUAD, pages replaced": ("As CUAD", "CC BY 4.0", "CUAD v1, RQ6 mixed set")}
SOURCE_LABELS = {"UniDoc": "UniDoc-Bench", "Indian": "Indian regulations"}
SOURCE_CITES = {"CUAD": "hendrycks2021cuad", "QASPER": "dasigi2021qasper", "OHR-Bench": "zhang2024ocr", "Indian": "singh2026parser", "UniDoc": "peng2025unidoc",
                "FinanceBench": "islam2023financebench", "ViDoRe V3": "loison2026vidore", "MP-DocVQA": "tito2023mpdocvqa", "MMLongBench-Doc": "mmlongbenchdoc"}


def data_sets(read):
    """Every document set by source: documents (split file, freeze), questions before any is dropped, their origin and licence."""
    split = read.csv("split", keep_default_na=False)
    split["source"] = split["source_dataset"].str.extract(r"^(CUAD|QASPER|OHR-Bench|Indian|UniDoc|FinanceBench)", expand=False)
    drops = pd.concat([read.csv(key) for key in ("gold_drop_tuning", "gold_drop_final")]).drop_duplicates(["gold_file", "split", "source"])
    drops = drops[drops["gold_file"] == "docling"]
    freeze, measures = read.json("rq6_manifest"), read.csv("rq6_measures").query("setup == 'tool'")
    mmlb = measures[measures["kind"] == "mmlb"]
    listed = {kind: len(freeze["question_lists"][f"data/rq6/{kind}_questions.csv"]["qids"]) for kind in ("mmlb", "mixed")}
    if listed != measures["kind"].value_counts().to_dict():
        raise ValueError(f"data_sets: the measures hold other questions than the freeze {listed}")
    facts = {"docs": method_facts(read)[1], "queries": spec_facts(read)[1]}
    notices = [line for line in read.git("show", f"{NOTES_COMMIT}:NOTICE.md").splitlines() if line.startswith("|")]

    def row(source, documents, questions):
        origin, licence, start = SOURCES[source]
        if not any(line.startswith(f"| {start}") and re.search(rf"(?<!-){re.escape(licence)}", line) for line in notices):
            raise ValueError(f"data_sets: NOTICE.md does not give {licence} for {source}")
        cite = f"~\\cite{{{SOURCE_CITES[source]}}}" if source in SOURCE_CITES else ""
        return [SOURCE_LABELS.get(source, source) + cite, documents, questions, origin, licence]

    def rows(splits):
        documents, questions = (frame[frame["split"].isin(splits)] for frame in (split, drops))
        questions = questions.groupby("source")["total"].sum()
        return [row(source, count, questions[source]) for source, count in documents["source"].value_counts(sort=False).sort_index().items()]
    held_out = rows(["held_out", "held_out_c", "held_out_ood"]) + [["Hindi pair (own)", int((split["split"] == "held_out_hindi").sum()), "--", "No questions; not scored", "--"]]
    main = r"main analysis {} / {}"
    groups = {f"Tuning ({main.format(r'\TuningMainDocuments{}', r'\TuningMainQuestions{}')})": rows(["tuning"]),
              f"Held-out set~1 ({main.format(r'\RQoneDocuments{}', r'\RQoneQuestions{}')})": held_out,
              f"Held-out set~2 ({main.format(r'\RQoneHTwoDropRuleDocuments{}', r'\RQoneHTwoDropRuleQuestions{}')}, primary gold)":
                  [row("ViDoRe V3", facts["docs"]["HTwoSelectedDocuments"][0], facts["queries"]["HTwoQueries"][0])],
              r"RQ5(a), scanned": [row("MP-DocVQA", int((split["split"] == "scanned_rq5").sum()), facts["docs"]["ScannedQuestions"][0])],
              "RQ6, MMLongBench-Doc": [row("MMLongBench-Doc", mmlb["doc_id"].nunique(), listed["mmlb"])],
              "RQ6, mixed PDFs": [row("CUAD, pages replaced", len(freeze["mixed"]["documents"]), listed["mixed"])]}
    if sum(line[1] for line in held_out) != split["split"].str.startswith("held_out").sum():
        raise ValueError("data_sets: a held-out set 1 document is in no row")
    unanswerable, source = int((mmlb["answerable"].astype(str) == "False").sum()), INPUTS["rq6_measures"]
    return ({"tables/data_sets.tex": grouped_tabular("lrrll", ["Source", "Documents", "Questions", "Origin of the questions", "License"], groups)},
            {"RQsixMMLongBenchQuestions": (listed["mmlb"], INPUTS["rq6_manifest"]), "RQsixMixedQuestions": (listed["mixed"], INPUTS["rq6_manifest"]),
             "RQsixMMLongBenchUnanswerable": (unanswerable, source), "RQsixMMLongBenchAnswerable": (listed["mmlb"] - unanswerable, source)})


def rq6_types(read):
    """RQ6 by document type: tool minus baseline per type; comparisons without a paired question are left out."""
    frame, counts = read.csv("rq6_type_comparisons"), read.csv("rq6_type_groups").set_index(["group", "kind"])["documents"]
    frame, source = frame[frame["difference"].notna()], INPUTS["rq6_type_comparisons"]
    numbers = {f"RQsixType{letters(group)}{KIND_NAMES[kind]}Files": (int(count), INPUTS["rq6_type_groups"]) for (group, kind), count in counts.items()}
    numbers |= {f"RQsix{KIND_NAMES[kind]}Files": (int(count), INPUTS["rq6_type_groups"]) for kind, count in counts.groupby(level="kind").sum().items()}
    groups = {}
    for group, label in TYPE_NAMES.items():
        part = frame[frame["group"] == group]
        claude = {(row["kind"], row["measure"]): half_up(row) for row in part[part["llm"] == HAIKU].to_dict("records")}
        rows = groups.setdefault(f"{label}: " + ", ".join(f"{count} {KIND_NAMES[kind]}" for kind, count in counts[group].sort_index(ascending=False).items()) + " files", [])
        for row in map(half_up, part[part["llm"] != HAIKU].to_dict("records")):
            name, other = f"{letters(group)}{KIND_NAMES[row['kind']]}{letters(row['measure'])}", claude.get((row["kind"], row["measure"]))
            numbers |= comparison_numbers(f"RQsixType{name}", row, source) | (comparison_numbers(f"RQsixHaikuType{name}", other, source) if other else {})
            rows.append([f"{KIND_NAMES[row['kind']]}, {MEASURE_NAMES[row['measure']]}", sizes(row, other), difference(row),
                         difference(other) if other else "--"])
    return {"tables/rq6_types.tex": grouped_tabular("lrll", ["Tool minus baseline", "Docs / questions", r"Gemini [95\%]", r"Haiku [95\%]"], groups)}, numbers


def scope_name(analysis):
    """'held-out 2, drop rule / primary' -> 'HeldOutTwoDropRulePrimary'; a closing remark in brackets is dropped."""
    return letters(re.sub(r"\s\((?:added|secondary).*$", "", analysis))


def seeds_and_bounds(read):
    """RQ1 per scope: the lower ends over the seeds and the seeds with GO (Monte Carlo), the upper end and the minimum
    detectable effect of the locked analysis (gain bounds)."""
    seeds, bounds = read.csv("mc_summary"), read.csv("gain_bounds")
    source, bound_source = INPUTS["mc_summary"], INPUTS["gain_bounds"]
    locked = seeds[seeds["locked_gap"].notna()]
    moved = locked["gap_median"] - locked["locked_gap"]  # from ties by setup name (locked) to random ties (seeds)
    outside = ~locked["locked_gap"].between(locked["gap_min"], locked["gap_max"])
    tuning = locked.set_index("analysis").loc["tuning, all tuning / primary"]
    numbers = {"RobSeedsLockedScopes": (len(locked), source), "RobSeedsShiftRange": (spread(moved), source), "RobSeedsLockedOutside": (int(outside.sum()), source),
               "RobSeedsTuningLockedGap": (signed(tuning["locked_gap"]), source),
               "RobSeedsTuningGapRange": (f"{signed(tuning['gap_min'])} to {signed(tuning['gap_max'])}", source)}
    numbers |= {"RobSeedsScopes": (len(seeds), source), "RobSeedsPerScope": (one_value(seeds["seeds"]), source),
               "RobSeedsReproduced": (int(seeds["reproduced"].eq(True).sum()), source), "RobSeedsGoTotal": (int(seeds["go_seeds"].sum()), source),
               "RobSeedsGapRange": (f"{signed(seeds['gap_min'].min())} to {signed(seeds['gap_max'].max())}", source)}
    winner = seeds.set_index("analysis").loc["held-out 1 / oracle minus tuning winner (added, (ff) 1)"]  # its upper end is far above the bound of the locked gaps
    numbers |= {"RobSeedsUpperMax": (fixed(locked["high_max"].max()), source),
                "RobSeedsHeldOutOneOracleMinusTuningWinnerGapRange": (f"{signed(winner['gap_min'])} to {signed(winner['gap_max'])}", source),
                "RobSeedsHeldOutOneOracleMinusTuningWinnerHighRange": (f"{fixed(winner['high_min'])} to {fixed(winner['high_max'])}", source)}
    for row in seeds.to_dict("records"):
        numbers |= {f"RobSeeds{scope_name(row['analysis'])}LowRange": (low_range(row), source),
                    f"RobSeeds{scope_name(row['analysis'])}Go": (int(row["go_seeds"]), source)}
    for row in bounds.to_dict("records"):
        numbers |= {f"RobBound{scope_name(row['analysis'])}Upper": (fixed(row["high"]), bound_source),
                    f"RobBound{scope_name(row['analysis'])}MDE": (fixed(row["mde"]), bound_source)}
    smallest, largest = bounds["mde"].min(), bounds["mde"].max()
    return {}, numbers | {"RobBoundScopes": (len(bounds), bound_source), "RobBoundRepeats": (int(bounds.duplicated(["gap", "low", "high"]).sum()), bound_source), "RobBoundUpperMax": (fixed(bounds["high"].max()), bound_source), "RobBoundMDEMin": (fixed(smallest), bound_source), "RobBoundMDEMax": (fixed(largest), bound_source),
                          "RobBoundMDERange": (f"{fixed(smallest, 2)} to {fixed(largest, 2)}", bound_source)}  # two decimals: for the text


def torch_versions(read):
    """The torch version of the RQ6 runs, as recorded on each machine."""
    return {}, {f"Torch{place}": (one_value(re.findall(r'"torch": "([^"]+)"', json.dumps(read.json(key)))), INPUTS[key])
                for place, key in (("Kaggle", "run_rq6_kaggle"), ("Laptop", "run_rq6_laptop"))}


def one_value(series):
    values = set(series)
    if len(values) != 1:
        raise ValueError(f"expected one value, found {sorted(values)}")
    return values.pop()


def low_range(row):
    return f"{fixed(row['low_min'])} to {fixed(row['low_max'])}"


def budget_sets(read, side):
    """Side-table rows with their set: held-out set 1, or the gold variant of the row's scores run (H2_SETS records)."""
    variants = {read.json(key)["stack"]["scores_run"]: label for key, label in H2_SETS.items()}
    return [(variants.get(row["scores_run"]), row) for row in side.to_dict("records")]


def winner_recall(row, column="tuning_winner_recall"):
    """The tuning winner's recall, or the note why it has none ('does not fit at 750')."""
    note = row.get("tuning_winner_note")
    if pd.isna(row[column]) != isinstance(note, str):
        raise ValueError("a tuning winner needs either a recall or a note")
    return note if isinstance(note, str) else fixed(row[column])


def rq1_budgets(read):
    """RQ1 at 750 and 2,000 tokens: held-out sets, the HR-page check and the pooled secondary gap."""
    numbers = {}
    for budget, key in BUDGET_KEYS.items():
        name, stack = f"RobBudget{letters(budget)}", read.json(f"side_{key}_record")["stack"]
        if stack["budget"] != budget:
            raise ValueError(f"side_{key} was not run at {budget}")
        numbers[f"{name}TuningWinner"] = (short(stack["tuning_winner"]), INPUTS[f"side_{key}_record"])
        for variant, row in budget_sets(read, read.csv(f"side_{key}")):
            place = f"{name}{'HTwo' + letters(variant) if variant else 'HeldOutOne'}"
            numbers |= {f"{place}{part}": (value, INPUTS[f"side_{key}"]) for part, value in {
                "Setups": row["setups"], "Documents": row["documents"], "Questions": row["questions"], "Best": short(row["best_single"]),
                "BestRecall": fixed(row["best_single_recall"]), "Tied": row["tied_with_best"], "Oracle": fixed(row["oracle"]),
                "Gap": signed(row["gap"]), "GapCI": interval(row["gap_low"], row["gap_high"]), "Decision": row["decision"],
                "TuningWinnerRecall": winner_recall(row)}.items()}
        checks = read.csv(f"exclusion_{key}").set_index("questions_set")
        for label, row in zip(("With", "Without"), (checks.loc["all"], checks.drop("all").iloc[0])):
            numbers |= {f"{name}HRCheck{label}{part}": (value, INPUTS[f"exclusion_{key}"]) for part, value in {
                "Questions": row["questions"], "Gap": signed(row["gap"]), "GapCI": interval(row["gap_low"], row["gap_high"]),
                "Decision": row["decision"]}.items()}
        pooled = read.csv(f"pooled_{key}").iloc[0]
        parts = {"Documents": pooled["documents"], "Questions": pooled["questions"], "TuningWinnerRecall": winner_recall(pooled, "tuning_winner"),
                 "Decision": pooled["decision_secondary"]}
        if pd.notna(pooled["gap_low"]):
            parts |= {"Oracle": fixed(pooled["oracle"]), "Gap": signed(pooled["gap_oracle_minus_tuning_winner"]),
                      "GapCI": interval(pooled["gap_low"], pooled["gap_high"])}
        numbers |= {f"{name}Pooled{part}": (value, INPUTS[f"pooled_{key}"]) for part, value in parts.items()}
        decisions = [*read.csv(f"side_{key}")["decision"], *checks["decision"], pooled["decision_secondary"]]
        source = ", ".join(INPUTS[f"{part}_{key}"] for part in ("side", "exclusion", "pooled"))
        numbers |= {f"{name}Computable": (len(decisions) - decisions.count("not computable"), source), f"{name}NoGo": (decisions.count("NO-GO"), source)}
    return {}, numbers


def rq6_oracle(read):
    """RQ1's one-direction split-half oracle (choose on one half, score on the other) over the four RQ6 setups with the same parsed text."""
    numbers, source = {}, INPUTS["rq6_oracle"]
    for row in read.csv("rq6_oracle").to_dict("records"):
        name = f"RobRQsix{letters(row['measure'])}{letters(row['gap'])}"
        numbers |= {f"{name}{part}": (value, source) for part, value in {
            "Baseline": RQ6_SETUPS[row["baseline"]], "Documents": row["documents"], "Questions": row["questions"], "Gap": signed(row["gap_mean"]),
            "GapCI": interval(row["low"], row["high"]), "GapRange": f"{signed(row['gap_min'])} to {signed(row['gap_max'])}",
            "LowRange": low_range(row), "SeedsDetected": row["seeds_gain_detected"], "Seeds": row["seeds"]}.items()}
    return {}, numbers


def rq1_robust(read):
    """RQ1 robustness table: seeds, bounds and MDE at 1,250 tokens, the other budgets, the second embedder, the RQ6 PDFs."""
    seeds, bounds = (read.csv(key).set_index("analysis") for key in ("mc_summary", "gain_bounds"))
    rule = lambda low: "GO" if low > 0 else "NO-GO"
    main = {"Held-out set~1": "held-out 1 / primary", **{f"Held-out set~2, {label.lower()}": f"held-out 2, {label.lower()} / primary" for label in H2_SETS.values()},
            r"Pooled$^\dagger$": "pooled held-out 1 + 2 (secondary)", "Tuning": "tuning, all tuning / primary"}
    groups = {"1,250 tokens, primary choice set": [
        [label, difference(bounds.loc[scope], value="gap"), rule(bounds.loc[scope, "low"]), low_range(seeds.loc[scope]),
         f"{seeds.loc[scope, 'go_seeds']} / {seeds.loc[scope, 'seeds']}", fixed(bounds.loc[scope, "mde"])]
        for label, scope in main.items()]}
    for budget, key in BUDGET_KEYS.items():
        rows = groups.setdefault(f"{budget:,} tokens, primary choice set", [])
        for variant, row in budget_sets(read, read.csv(f"side_{key}")):
            rows.append([f"Held-out set~2, {variant.lower()}" if variant else "Held-out set~1", difference(row, "gap_low", "gap_high", "gap"),
                         row["decision"], "--", "--", "--"])
        pooled = read.csv(f"pooled_{key}").iloc[0]
        found = pd.notna(pooled["gap_low"])
        rows.append([r"Pooled$^\dagger$", difference(pooled, "gap_low", "gap_high", "gap_oracle_minus_tuning_winner") if found else pooled["decision_secondary"],
                     pooled["decision_secondary"] if found else "--", "--", "--", "--"])
    nomic = read.csv("rob_rq1").query("embedder == 'nomic'")
    groups["Second embedder (nomic), tuning, 1,250 tokens"] = [
        [display(row["retriever"]) + (", without Indian" if row["variant"] == "without Indian" else ""), difference(row, "gap_low", "gap_high", "gap"),
         rule(row["gap_low"]), "--", "--", "--"] for row in nomic.to_dict("records")]
    groups["RQ6 PDFs, four setups with the same parsed text, 1,250 tokens"] = [
        [f"{MEASURE_NAMES[row['measure']].capitalize()}, oracle minus " + ("tool" if row["gap"] == "oracle_minus_tool" else f"best single, {RQ6_SETUPS[row['baseline']]}"),
         difference(row, value="gap_mean"), rule(row["low"]), low_range(row), f"{row['seeds_gain_detected']} / {row['seeds']}", "--"]
        for row in read.csv("rq6_oracle").to_dict("records")]
    header = ["Check", r"Gap [95\%]", "Rule", "Lower end over seeds", "Seeds GO", "MDE"]
    return {"tables/rq1_robust.tex": grouped_tabular("lllllr", header, groups)}, {}


ANSWER_COLUMNS = ("f1", "answer_contained", "not_found", "unanswerable_not_found")


def closed_memory(read):
    """Closed-book and memory checks on the same sampled questions, per question set and document-name group."""
    closed, memory = read.csv("closed_book"), read.csv("memory")
    everything = memory[(memory["name_group"] == "all") & (memory["setup"] != "memory")].drop(columns="name_group")
    if not everything.sort_values(["set", "setup"]).reset_index(drop=True).equals(closed.sort_values(["set", "setup"]).reset_index(drop=True)):
        raise ValueError("the memory table repeats the closed-book table with other values")
    prefixes = {"closed_book": ("ClosedBook", ""), "memory": ("Memory", ""), "tool": ("ClosedBook", "Tool"), "baseline": ("ClosedBook", "Baseline")}
    numbers = {}
    for row in memory.to_dict("records"):
        prefix, setup = prefixes[row["setup"]]
        source = INPUTS["memory" if row["setup"] == "memory" or row["name_group"] != "all" else "closed_book"]
        place = ("" if row["name_group"] == "all" else letters(row["name_group"])) + letters(SET_NAMES[row["set"]])
        measures = {"NotFound" if column == "unanswerable_not_found" else letters(column): (fixed(row[column]), source)
                    for column in ANSWER_COLUMNS if pd.notna(row[column])}
        numbers |= {f"{prefix}{place}{setup}{part}": value for part, value in measures.items()}
        numbers |= {f"{prefix}{place}{part}": (row[part.lower()], source) for part in ("Documents", "Questions") if not setup}
    answered = read.csv("memory_rows").query("setup == 'memory' and set == 'mmlb_unanswerable'")["unanswerable_not_found"]
    numbers["MemoryMMLongBenchUnanswerableAnswered"] = (int((answered == 0).sum()), INPUTS["memory_rows"])
    labels = [("closed_book", "all", "Empty context"), ("memory", "all", "Own knowledge allowed"),
              ("memory", "descriptive_name", "\\quad descriptive file names"), ("memory", "hex_name", "\\quad hexadecimal file names"),
              ("tool", "all", "Tool's context"), ("baseline", "all", "Baseline's context")]
    cell, groups = memory.set_index(["set", "setup", "name_group"]), {}
    for name, label in SET_NAMES.items():
        present = [(text, cell.loc[(name, setup, group)]) for setup, group, text in labels if (name, setup, group) in cell.index]
        if (name, "memory", "hex_name") not in cell.index:  # every name is descriptive: that row would repeat the one above
            present = [(text, row) for text, row in present if "descriptive" not in text]
        groups[label] = [[text, sizes(row), *("--" if pd.isna(row[column]) else fixed(row[column]) for column in ("f1", "answer_contained")),
                          fixed(row["not_found"] if pd.notna(row["not_found"]) else row["unanswerable_not_found"])] for text, row in present]
    return {"tables/closed_memory.tex": grouped_tabular("lrrrr", ["Gemini answers with", "Docs / questions", "Token F1", "Answer contained", "Not found"], groups)}, numbers


def chunk_shares(read):
    """Share of langchain_recursive 256 chunks above their 256-token target per set and parser, and the largest chunk of
    the other size-256 primary chunkers (superseded *_v11 prefix outputs left out)."""
    frame, source = read.csv("chunk_shares"), INPUTS["chunk_shares"]
    langchain = frame["setting"] == "langchain_recursive_size256_overlap0_noprefix"
    percent = lambda share: f"{100 * share:.1f}\\%"
    numbers = {}
    for row in frame[langchain].to_dict("records"):
        numbers |= {f"ChunkSize{SHARE_SETS[row['set']]}{letters(row['parser'])}{part}": (value, source) for part, value in {
            "Documents": row["documents"], "Chunks": f"{row['chunks']:,}", "Above": f"{row['above_256']:,}", "Share": percent(row["share_above_256"]),
            "Largest": row["largest_chunk"], "NextLargest": int(row["next_largest_chunk"])}.items()}
    scored = frame[langchain & ~frame["set"].str.startswith("RQ6")]["share_above_256"]
    every = frame[langchain]["share_above_256"]
    others = frame[~langchain & ~frame["setting"].str.contains(r"_v\d+$")]
    plain = others[others["setting"].str.endswith("_noprefix")]
    return {}, numbers | {"ChunkSizeShareRange": (f"{percent(scored.min())} to {percent(scored.max())}", source),
                          "ChunkSizeShareRangeWithRQsix": (f"{percent(every.min())} to {percent(every.max())}", source),
                          "ChunkSizeOthersLargest": (int(plain["largest_chunk"].max()), source),
                          "ChunkSizeOthersLargestWithPrefix": (int(others["largest_with_prefix"].max()), source)}


BUILDERS = {
    spec_facts: set(),
    rq1: {"p4_final", "p4_primary", "tuning_p4", "h2_pooled"} | {key + part for key in H2_SETS for part in ("", "_setups")},
    benchmark: {"tuning_primary", "p4_tuning_full", "p4_primary", "h2_drop_setups"},
    rq2_held_out_2: {"h2_rq2"} | set(H2_SETS),
    hr_check: {"h2_exclusion", "h2_exclusion_record", "h2_drop"},
    robustness: {"retrievers", "held_out_no_indian", "ext_rq1", "rob_rq1", "extension_versus"},
    rq2: {"size_tuning", "size_tuning_summary", "size_final_summary"},
    rq3: {"fixedk", "scores_tuning", "p4_tuning_full"},
    rq4: {"aq_held_out", "aq_tuning", "aq_held_out_vs_best", "aq_tuning_vs_best", "aq_scanned", "aq_scanned_vs_best", "aq_f1", "aq_judgements", "scores_tuning", "scores_held_out",
          "judge_check", "judge_check_keys"},
    rq5: {"rq5_chunker", "rq5_digital", "rq5_scanned"},
    rq5_size_choice: {"scores_tuning", "p4_tuning_full", "rq5_chunker"},
    coverage: {"gold_drop_tuning", "gold_drop_final", "split", "p4_primary_documents"},
    a1_index_cost: {"p4_tuning_full", "p4_full"},
    a2_retrievers: {"retrievers"},
    a5_compute: {"compute_all", "compute", "aq_f1"},
    a6_no_indian: {"tuning_p4", "held_out_no_indian"},
    a7_golden: {"golden_labels", "golden_sample"},
    manual: {"manual"},
    design: {"github_page1", "github_page2", "github_later", "split", "scores_tuning", "p3_final_record", "run_h2_scores", "p4_tuning_record"},
    method_facts: {"gold_drop_final", "p4_tuning_record"},
    setups_scoring: {"docling_record", "run_docling_headings", "pdfplumber_record", "p3_tuning_record", "fixedk_record", "p4_tuning_full", "p4_tuning_record", "p4_final"},
    statistics_aq: {"p4_final", "aq_sample", "manual", "judge_check", "judge_check_keys", "aq_judgements", "golden_labels"},
    grid: {"p4_tuning_full", "p4_primary"},
    deviations: set(),
    sanity: {"sanity_log"},
    question_counts: {"p4_final", "p4_primary", "h2_drop", "scores_h2", "p4_primary_documents"},
    rq2_caveats: {"h2_rq2", "h2_drop", "size_final_summary", "gold_drop_final"},
    rq3_controls: {"sweep_tests", "sweep_crossover", "run_sweep"},
    disclosures: {"aq_held_out", "aq_tuning", "aq_scanned", "rq5_digital", "rq5_chunker", "extension_versus", "extension_rules",
                  "robustness_rq3", "tuning_p4", "held_out_no_indian"},
    rq6: {"rq6_comparisons", "rq6_analysis", "rq6_haiku"},
    haiku_results: {"rq6_haiku", "aq_sample"},
    hardware: {"hardware", "docling_record"},
    rq6_tokens: {"rq6_measures"},
    rq6_documents: {"rq6_document_counts", "rq6_measures"},
    rq6_page_types: {"rq6_analysis", "rq6_manifest", "rq6_freeze"},
    method_notes: {"run_h2_scores"},
    method_settings: {"p4_final", "bound_record", "aq_held_out", "aq_scanned", "rq5_chunker", "rq6_analysis"},
    answer_settings: {key for key in LATER_INPUTS if key.startswith(("gemini_", "haiku_"))} | {"closed_sample", "rq6_analysis", "rq6_haiku", "compute_all"},
    data_sets: {"split", "gold_drop_tuning", "gold_drop_final", "p4_tuning_record", "rq6_manifest", "rq6_measures"},
    rq6_types: {"rq6_type_comparisons", "rq6_type_groups"},
    seeds_and_bounds: {"mc_summary", "gain_bounds"},
    rq1_budgets: {f"{part}_{key}{end}" for key in BUDGET_KEYS.values() for part, end in (("side", ""), ("side", "_record"), ("exclusion", ""), ("pooled", ""))} | set(H2_SETS),
    rq6_oracle: {"rq6_oracle"},
    rq1_robust: {"mc_summary", "gain_bounds", "rob_rq1", "rq6_oracle"} | {f"{part}_{key}" for key in BUDGET_KEYS.values() for part in ("side", "pooled")} | set(H2_SETS),
    closed_memory: {"closed_book", "memory", "memory_rows"},
    chunk_shares: {"chunk_shares"},
    torch_versions: {"run_rq6_kaggle", "run_rq6_laptop"},
    timeline: {"github_page1", "github_page2", "github_later", "pdfplumber_record", "chunking_final_record", "p3_final_record", "p4_final", "run_rq5b", "fixedk_record", "run_sweep", "run_h2_pdfplumber", "run_h2_docling", "run_h2_gold", "run_h2_droprule", "run_h2_scores", "h2_drop"},
}


# --- IEEE floats: caption above the table, booktabs, table* for wide tables -------------------------------------------

FLOATS = {  # table body -> (label, caption, wide)
    "data_sets": ("tab:data", r"Document sets by source. Questions are counted before any is dropped; the main analysis (documents / questions) keeps those that every "
                  r"setup can be scored on. Licenses are those of the questions and annotations; the documents keep their publishers' terms.", True),
    "rq1": ("tab:rq1", r"RQ1: hybrid Recall@1,250, primary choice set unless named. Held-out set~2 rows give documents / "
            r"questions. $^\dagger$Secondary: oracle minus the tuning winner, not the per-set gap; bootstrap stratified by set. Tied counts include the best setup.", True),
    "benchmark": ("tab:benchmark", r"Benchmark (descriptive): the \RQoneSetups{} setups of the primary choice set by hybrid Recall@1,250, in tuning order. Second line: "
                  r"documents / questions; held-out set~2 with its primary gold (drop rule). $^{*}$Statistically tied with the best setup of that set, the best included.", True),
    "rq2_h2": ("tab:rq2h2", r"RQ2 on held-out set~2: Spearman's $\rho$ of chunk size against Recall@$B$ per parser, with 95\% "
               r"document bootstrap intervals.", True),
    "rq23_compact": ("tab:rq23", r"RQ2 (pre-registered; primary gold): Spearman's $\rho$ of chunk size against hybrid recall, with document bootstrap intervals. "
                     r"RQ3 (post hoc): range of the differences over \RQfiveBFamiliesWord{} chunker families.", False),  # for paper_conf
    "ext_rob": ("tab:robust", r"Robustness of RQ1 (hybrid Recall@1,250 unless named; \RQoneSetups{} setups unless named). All rows are descriptive or "
                r"post-hoc; the Rule column applies the pre-registered threshold for reference only.", True),
    "rq4": ("tab:rq4", r"RQ4 on held-out set~1 (Gemini): token F1 of the best setup minus each setup. Recall: hybrid Recall@1,250 on the sampled questions. Last row: the best setup.", False),
    "rq4_correlation": ("tab:rq4corr", r"RQ4: Spearman's $\rho$ between hybrid Recall@1,250 and each answer measure across the \RQfourSetups{} digital setups (post hoc; no test).", False),
    "rq3_erratum": ("tab:rq3err", "RQ3 erratum: superseded and sanity settings removed.", True),
    "a1_index_cost": ("tab:cost", "Index cost at 384 tokens (mean per document).", True),
    "a2_retrievers": ("tab:retrievers", "RQ1 by retriever (primary choice set). Descriptive, run after the held-out result except the hybrid rows of held-out set~1. Tied counts include the best.", True),
    "a3_timeline": ("tab:timeline", "Pre-registration timeline (IST). First pushed: from GitHub's activity log. --: runs, which are not pushed.", True),
    "a5_compute": ("tab:compute", r"Compute in all run records up to 22 December 2026 (\ComputeStudyRecords{} study and \ComputeTestRecords{} test records). Kaggle GPUs are T4. The judge "
                   r"(Qwen3-8B, on Kaggle) is in no run record, so its GPU time is unknown and not included. Only \AQRecordedAnswers{} of \AQAnswers{} answer-quality answers "
                   r"are in run records. The agent row includes \ComputeGeminiUnclosedAnswers{} answers of a session whose record was never closed.", False),
    "a6_no_indian": ("tab:noindian", "RQ1 with and without the Indian documents. Descriptive; the rows without them were run after the held-out result. Tied counts include the best.", True),
    "a7_golden": ("tab:golden", "Indian-question validity check (first batch).", True),
    "docling_settings": ("tab:docling", r"Docling settings; \texttt{table\_mode} as recorded in a variant run that leaves it at its default.", False),
    "grid": ("tab:chunkers", "Chunker grid (bold: primary choice set of RQ1).", True),
    "deviations": ("tab:deviations", "Deviations, corrections and disclosures recorded in the specification.", True),
    "rq6": ("tab:rq6", r"RQ6, post hoc: the tool minus library defaults (baseline) on unseen PDFs (Mixed: contracts with part of their pages turned into images), hybrid retrieval at 1,250 tokens, with 95\% document "
            r"bootstrap intervals. Holm's correction covers the \RQsixComparisons{} comparisons in the Gemini columns (retrieval uses no model); Haiku is a check "
            r"outside it, its questions in parentheses where they differ. Below: document means of every setup.", True),
    "rq6_compact": ("tab:rq6", r"RQ6, post hoc: the tool minus library defaults (baseline) on unseen PDFs (Mixed: contracts with part of their pages turned into images), hybrid retrieval at 1,250 tokens, with 95\% document "
                    r"bootstrap intervals. Holm's correction covers the \RQsixComparisons{} comparisons in the Gemini columns (retrieval uses no model); Haiku is a check "
                    r"outside it, its questions in parentheses where they differ.", True),  # for paper_conf (D-16): without the document means
    "rq6_types": ("tab:rq6types", r"RQ6 by document type (post hoc, descriptive, no correction): tool minus baseline with 95\% document bootstrap intervals. "
                  r"Comparisons without a shared question are left out; Haiku's questions in parentheses where they differ.", True),
    "rq1_robust": ("tab:rq1robust", r"RQ1 under other seeds, budgets, embedder and documents. All rows but the locked 1,250-token gaps are descriptive or post hoc. Lower end: range over "
                   r"\RobSeedsPerScope{} further seeds with the oracle's ties broken at random (the locked gaps break them by setup name). Rule and Seeds GO apply the pre-registered threshold, for reference only outside "
                   r"the 1,250-token held-out rows. The upper end of an interval bounds the gain the data support; MDE: minimum detectable effect. $^\dagger$Secondary: oracle minus the tuning winner.", True),
    "closed_memory": ("tab:closedmemory", r"Closed-book and memory checks (post hoc, descriptive): document means of Gemini's answers to the same sampled "
                      r"questions. Own knowledge allowed: no context, only the document's file name. No row measures the tool's gain, which Table~\ref{tab:rq6} gives: all rows but the last two in each set "
                      r"have no retrieved context, and the sample leaves out questions for which the baseline had no text, where the tool gains most.", True),
    "haiku_results": ("tab:haiku", r"All answers of Claude Haiku~5.5 (post hoc, descriptive, outside every Holm family; single run): document means at 1,250 tokens. RQ4: \AQTuningQuestions{} tuning and "
                      r"\AQHeldOutQuestions{} held-out questions. Agent test: an earlier test of the tool, not a research claim, on unseen scanned documents (MP-DocVQA) and "
                      r"contracts (CUAD), \AgentTestQuestionsPerKind{} questions each, every PDF parsed with Docling. Not found counts only answers that start with those words.", True),
    "hardware": ("tab:hardware", r"Measured time per document and peak memory (GiB) in the run records; chunkers on Kaggle. Timed: documents times settings. RAM is that of the whole process, with loaded "
                 r"libraries; GPU is what PyTorch allocated. Rows cover different documents, so times are not a paired comparison. LLM-regex times include waiting for the hosted model.", False),
    "key": ("tab:key", "Short names used in the tables.", True),
}


FIGURES = {  # figure body -> (label, caption, wide); the caption sits below the figure (IEEE)
    "rq2": ("fig:rq2", "RQ2 on tuning: Recall@1,250 against mean chunk size, per source.", False),
    "rq3": ("fig:rq3", "RQ3 on tuning: the same settings scored with a fixed number of chunks and with a fixed token budget. "
            "Both series use the questions of the fixed-k run (QASPER excluded; each parser's own gold), so Recall@1,250 here differs (up to "
            r"\RQthreeFigureGap{}) from the tuning means on the questions kept for every setup; trend lines are least-squares "
            "fits for display only. "
            r"Recall@4,000, a measure named in the diagnostic's design and outside the main budgets, also favors small chunks: best setups "
            r"\RQthreeDoclingRecallFourZeroZeroZeroBest{} (\RQthreeDoclingRecallFourZeroZeroZeroSize{} tokens) on Docling and "
            r"\RQthreePdfplumberRecallFourZeroZeroZeroBest{} (\RQthreePdfplumberRecallFourZeroZeroZeroSize{} tokens) on pdfplumber.", False),
    "rq5": ("fig:rq5", r"RQ5: (a) parser variants minus default, \RQfiveADigitalDocuments{} digital tuning PDFs; (b) tuned size minus default, held-out set~1. "
            r"Bars: 95\% document bootstrap intervals. Filled marks are significant after Holm correction.", False),
}
FIGURE_ROOT = "generated/figures"  # the bodies' folder as main.tex (in paper_ieee/) inputs them


def figure_float(name):
    """An IEEE figure environment that inputs the generated body, caption below."""
    label, caption, wide = FIGURES[name]
    environment = "figure*" if wide else "figure"
    return "\n".join(["% Generated by paper_ieee/scripts/make_artifacts.py; do not edit.", f"\\begin{{{environment}}}[!t]",
                      r"\centering", f"\\input{{{FIGURE_ROOT}/{name}.tex}}", f"\\caption{{{caption}}}", f"\\label{{{label}}}",
                      f"\\end{{{environment}}}", ""])


def ieee_float(name, body):
    """A table body as an IEEE float; an unknown table name is an error, so every table has a label and caption."""
    label, caption, wide = FLOATS[name]
    environment = "table*" if wide else "table"
    placement = "!tp" if name == "deviations" else "!t"  # nearly a page long: may take a page of its own
    return "\n".join([f"% Generated by paper_ieee/scripts/make_artifacts.py; do not edit.", f"\\begin{{{environment}}}[{placement}]",
                      r"\centering", f"\\caption{{{caption}}}", f"\\label{{{label}}}", r"\scriptsize" if name in ("key", "deviations", "a3_timeline") else r"\footnotesize",
                      body.rstrip("\n"), f"\\end{{{environment}}}", ""])


def layout(files):
    """paper_ieee/generated layout: one file per table (tables/<name>.tex -> <name>.tex, wrapped as a float), figures
    kept under figures/, numbers.tex at the top."""
    tables = {path: text for path, text in files.items() if path.startswith("tables/")}
    figures = {Path(path).stem for path in files if path.startswith("figures/")}
    if figures != set(FIGURES):
        raise ValueError(f"figures and FIGURES differ: {sorted(figures ^ set(FIGURES))}")
    unknown = {Path(path).stem for path in tables} - set(FLOATS) - {"numbers"}
    if unknown:
        raise ValueError(f"tables without a label and caption in FLOATS: {sorted(unknown)}")
    return {path: text for path, text in files.items() if path not in tables} | {
        f"figures/{name}_fig.tex": figure_float(name) for name in FIGURES} | {
        Path(path).name: text if Path(path).stem == "numbers" else ieee_float(Path(path).stem, text) for path, text in tables.items()}


# --- macro sheet for writing the Results section --------------------------------------------------------------------

def winner_rank(name):
    return "TuningWinner" in name and not name.startswith("RQonePooled")


LATER_ROBUSTNESS = ("RobSeeds", "RobBound", "RobBudget", "RobRQsix")
SHEET = [  # (heading, macro filter); a heading without a filter has no generated input yet
    ("RQ1: held-out 1", lambda name: name.startswith("RQone") and not name.startswith(("RQoneHTwo", "RQonePooled", "RQoneHRCheck"))
     and not winner_rank(name)),
    ("RQ1: held-out 2 variants", lambda name: name.startswith("RQoneHTwo") and not winner_rank(name)),
    ("RQ1: pooled (secondary)", lambda name: name.startswith("RQonePooled")),
    ("RQ1: HR-pages check (drop-rule primary gold, its own bootstrap)", lambda name: name.startswith("RQoneHRCheck")),
    ("RQ1: tuning-winner rank", lambda name: name.startswith("RQone") and winner_rank(name)),
    ("RQ2", lambda name: name.startswith("RQtwo")),
    ("RQ3", lambda name: name.startswith("RQthree")),
    ("RQ4 (answer quality)", lambda name: name.startswith(("RQfour", "Judge", "AQ"))),
    ("RQ5", lambda name: name.startswith("RQfive")),
    ("Extension / robustness", lambda name: name.startswith("Rob") and not name.startswith(LATER_ROBUSTNESS)),
    ("RQ1: seeds (Monte Carlo)", lambda name: name.startswith("RobSeeds")),
    ("RQ1: gain bounds and minimum detectable effect", lambda name: name.startswith("RobBound")),
    ("RQ1 at 750 and 2,000 tokens", lambda name: name.startswith("RobBudget")),
    ("RQ1 on the RQ6 PDFs", lambda name: name.startswith("RobRQsix")),
    ("RQ6: tool minus baseline (Gemini, Holm) and setup means", lambda name: name.startswith("RQsix") and not name.startswith(("RQsixHaiku", "RQsixType"))),
    ("RQ6: Haiku check (outside the Holm family)", lambda name: name.startswith("RQsixHaiku") and not name.startswith("RQsixHaikuType")),
    ("RQ6: document types", lambda name: name.startswith(("RQsixType", "RQsixHaikuType"))),
    ("Agent test 4 (Haiku answers)", lambda name: name.startswith("AgentTest")),
    ("Closed-book check", lambda name: name.startswith("ClosedBook")),
    ("Memory check", lambda name: name.startswith("Memory")),
    ("Chunk-size shares (LangChain recursive 256 unless named)", lambda name: name.startswith("ChunkSize")),
    ("Compute", lambda name: name.startswith("Compute")),
    ("Hardware (measured time and peak memory)", lambda name: name.startswith("Hardware")),
    ("Released tool", None),
]


def macro_sheet(numbers):
    """MACROS_RESULTS.md: the macros the Results section uses, grouped by question, then the tables."""
    lines = ["# Macros for the Results section", "",
             "Generated by paper_ieee/scripts/make_artifacts.py from numbers.tex and the table files. Values as typeset.",
             "Every whole-number macro also has a form \\<Name>Word for running text: zero to ten as words, larger values unchanged.", ""]
    for heading, keep in SHEET:
        names = [name for name in sorted(numbers) if keep and keep(name)]
        lines += [f"## {heading}"] + ([f"\\{name} = {numbers[name][0]}" for name in names] or ["(no macro yet: not in the generated inputs)"]) + [""]
    lines += ["## Tables", ""] + [f"{label} | {name}.tex | {caption}" for name, (label, caption, wide) in FLOATS.items()]
    return "\n".join(lines) + "\n"


# --- build --------------------------------------------------------------------------------------------------------

def build(root, out, builders=BUILDERS, tag_check=True):
    """Verify every input of the chosen builders, build in a temporary folder, then replace out in one step."""
    root, out = Path(root), Path(out)
    keys = set().union(*builders.values())
    verify(root, keys, tag_check)
    read, files, numbers = Inputs(root), {}, {}
    KEY.clear()
    for builder in builders:
        built, named = builder(read)
        clashes = (set(files) & set(built)) | (set(numbers) & set(named))
        if clashes:
            raise ValueError(f"{builder.__name__}: duplicate outputs {sorted(clashes)}")
        files, numbers = files | built, numbers | named
    words = word_forms(numbers)
    if clashes := set(numbers) & set(words):
        raise ValueError(f"word forms: duplicate macros {sorted(clashes)}")
    files["tables/key.tex"] = key_table()
    files["tables/numbers.tex"] = "\n".join(["% Generated by paper_ieee/scripts/make_artifacts.py; do not edit."]
                                            + [macro(name, value, source) for name, (value, source) in sorted((numbers | words).items())]) + "\n"
    files = layout(files)
    files["MACROS_RESULTS.md"] = macro_sheet({name: (re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "{,}", str(value)), source)
                                              for name, (value, source) in numbers.items()})
    manifest = [f"{hashlib.sha256(text.encode('utf-8')).hexdigest()}  {path}" for path, text in sorted(files.items())]
    manifest += ["", "inputs:"] + [f"{hashlib.sha256(read.raw(key)).hexdigest()}  {INPUTS[key]}" + (f" (as tagged {TAG})" if key in TAGGED_INPUTS else "")
                                    + (f" ({', '.join(checksum_lists(root, key))})" if key in AFTER_TAG | set(LATER_INPUTS) else "") for key in sorted(keys)]
    files["MANIFEST.txt"] = "\n".join(manifest) + "\n"
    out.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".generated-", dir=out.parent))
    try:
        for path, text in files.items():
            (staging / path).parent.mkdir(parents=True, exist_ok=True)
            (staging / path).write_text(text, encoding="utf-8", newline="\n")
        if out.exists():
            shutil.rmtree(out)
        staging.rename(out)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return sorted(files)


def main():
    arg_parser = argparse.ArgumentParser(description=__doc__)
    arg_parser.add_argument("--root", type=Path, default=PROJECT, help="project root holding the inputs and the checksum file")
    arg_parser.add_argument("--out", type=Path, help=f"output folder (default: <root>/{OUTPUT})")
    arg_parser.add_argument("--no-tag-check", action="store_true", help=f"skip the {TAG} check (tests on fake data only)")
    args = arg_parser.parse_args()
    if not args.no_tag_check:
        check_tag(args.root)
    written = build(args.root, args.out or args.root / OUTPUT, tag_check=not args.no_tag_check)
    print(f"{len(written)} files written to {args.out or args.root / OUTPUT}")


if __name__ == "__main__":
    main()
