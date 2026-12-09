"""Audit, read-only: for each locked P3 score file, the rows p3_score drops and why, rebuilt from
today's gold and extracted text and checked against the questions in the score file. Counts only; no gold or document
text is printed; nothing is written. The gold file pattern and row filter come from the run record (p3_score's
defaults when absent). A score file with documents whose split is not tuning is refused unless --sealed is given,
which needs the author's explicit permission in the session (given 2026-12-09 for FINAL, H2-1/-2/-3 and RQ5S).
Drops counted: gold rows outside the row filter, page-level gold (p3_score counts these in its record), span
questions whose gold has no non-whitespace character (gold.total == 0, dropped without a count).
    python -m scripts.audit.p3_skips [run ...] [--sealed]"""
import argparse
import json
from collections import Counter

import numpy as np
import pandas as pd

from scripts.p3_score import EXTRACTED, GOLD, GOLD_PATTERN, GOLD_ROWS
from src.common.manifest import PROJECT_ROOT, RUNS_DIR
from src.common.split import tuning_ids
from src.eval.score import Gold

LOCKED_TUNING = ["P3-LOCAL-20261105-2", "P3-LOCAL-20261105-4", "P3-ROB-KN01-20261119-2", "P3-EXT-KN01-20261118-2",
                 "P3-RQ5D-20261110-1"]


def nonspace(text):
    return np.concatenate([[0], np.cumsum([not char.isspace() for char in text])])


def parser_skips(part, parser, docs, pattern=GOLD_PATTERN, rows="certain"):
    """Counts for one parser of one score file."""
    reasons, pieces, doc_of, keep = Counter(), {}, {}, GOLD_ROWS[rows]
    for record in map(json.loads, (GOLD / pattern.format(parser=parser)).read_text(encoding="utf-8").splitlines()):
        if record["doc_id"] not in docs:
            continue
        if not keep(record):
            reasons[f"not_{rows}"] += 1
        elif record["kind"] != "span" or record["method"] == "page":
            reasons["page_level"] += 1
        else:
            pieces.setdefault(record["question_id"], []).append((int(record["start"]), int(record["end"])))
            doc_of[record["question_id"]] = record["doc_id"]
    texts = {doc: json.loads((EXTRACTED / parser / f"{doc}.json").read_text(encoding="utf-8"))["text"]
             for doc in set(doc_of.values())}
    empty = {question for question, spans in pieces.items() if not Gold(spans, nonspace(texts[doc_of[question]])).total}
    expected = {(doc_of[question], question) for question in pieces if question not in empty}
    scored = set(zip(part["doc_id"], part["question_id"]))
    per_setting = part.drop_duplicates(["setting", "doc_id", "question_id"]).groupby("setting").size()
    return {"parser": parser, "span_questions": len(pieces), "silent_empty_gold": len(empty), **reasons,
            "scored": len(scored), "matches_score_file": expected == scored, "extra": len(scored - expected),
            "missing": len(expected - scored), "same_count_every_setting": per_setting.nunique() == 1}


def main():
    arg_parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arg_parser.add_argument("runs", nargs="*", default=LOCKED_TUNING, help="P3 score runs (default: the 5 locked tuning files)")
    arg_parser.add_argument("--sealed", action="store_true", help="allow documents whose split is not tuning (permission needed)")
    args = arg_parser.parse_args()
    tuning, rows = tuning_ids(), []
    for run in args.runs:
        frame = pd.read_csv(PROJECT_ROOT / "data" / "results" / "p3" / f"{run}.csv.gz",
                            usecols=["parser", "setting", "doc_id", "question_id"])
        docs = set(frame["doc_id"])
        if docs - tuning and not args.sealed:
            raise SystemExit(f"{run}: {len(docs - tuning)} documents are not tuning; not read (see --sealed)")
        stack = json.loads((RUNS_DIR / f"{run}.json").read_text(encoding="utf-8"))["stack"]
        gold = {"pattern": stack.get("gold_pattern") or GOLD_PATTERN, "rows": stack.get("gold_rows") or "certain"}
        rows += [{"run": run, **parser_skips(part, parser, docs, **gold)} for parser, part in frame.groupby("parser")]
    pd.set_option("display.width", 240, "display.max_columns", 20)
    print(pd.DataFrame(rows).fillna(0).to_string(index=False))


if __name__ == "__main__":
    main()
