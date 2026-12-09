"""Audit re-score wrapper: p3_score gets the gold file, gold rows and budgets of the locked run record, or its
defaults when the record has none. Tiny in-memory tables; no score, gold or run file is read."""
import pandas as pd

from scripts import p3_score
from scripts.audit.rescore import p3_argv

FRAME = pd.DataFrame({"parser": ["docling", "pdfplumber", "docling"], "setting": ["b", "a", "a"], "doc_id": ["d2", "d1", "d1"]})
PAIRS = FRAME[["parser", "setting"]].drop_duplicates()


def value(argv, flag):
    """The values after a flag, up to the next flag."""
    rest = argv[argv.index(flag) + 1:]
    return rest[:next((i for i, item in enumerate(rest) if item.startswith("--")), len(rest))]


def test_gold_and_budgets_come_from_the_record():
    stack = {"gold_pattern": "h2_spans_droprule_{parser}.jsonl", "gold_rows": "sensitivity", "budgets": [1250]}
    argv = p3_argv(stack, PAIRS, FRAME, held_out=False)
    assert value(argv, "--gold-pattern") == ["h2_spans_droprule_{parser}.jsonl"]
    assert value(argv, "--gold-rows") == ["sensitivity"]
    assert value(argv, "--budgets") == ["1250"]
    assert value(argv, "--parsers") == ["docling", "pdfplumber"] and value(argv, "--settings") == ["a", "b"]
    assert "--final" not in argv and "--docs" not in argv


def test_a_record_without_gold_keeps_the_defaults():
    argv = p3_argv({}, PAIRS, FRAME, held_out=False)
    assert value(argv, "--gold-pattern") == [p3_score.GOLD_PATTERN]
    assert value(argv, "--gold-rows") == ["certain"]
    assert value(argv, "--budgets") == ["750", "1250", "2000"]


def test_held_out_adds_final_and_the_locked_documents():
    argv = p3_argv({}, PAIRS, FRAME, held_out=True)
    assert "--final" in argv and value(argv, "--docs") == ["d1", "d2"]
