"""Fix list F30 (audit S2, M6a, M6d, M6e): the GO rule with an interval that straddles 0. Only the lower end counts: an
interval with low < 0 < high must give NO-GO (or gain_detected False) wherever the rule is applied. Tiny hand-made
inputs; no score, record or result file of the study is read or written."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from scripts import h2_analyse
from src.agent import rq6_posthoc

STRADDLE = [-0.1, 0.1]


def matrix(rows, names=("doc_id", "question_id")):
    frame = pd.DataFrame.from_dict(rows, orient="index")
    frame.index = pd.MultiIndex.from_tuples(frame.index, names=list(names))
    return frame


# ---------- h2_analyse: side, exclusion (common_set_result), pooled ----------

def test_h2_side_says_no_go_when_the_recorded_interval_straddles_zero(tmp_path, monkeypatch):
    setups = pd.DataFrame({"recall": [0.6, 0.4], "tied_with_best": [True, False]}, index=["w", "b"])
    summary = {"setups": 2, "documents": 1, "questions": 2, "best_single": "w", "best_single_recall": 0.6,
               "tied_with_best": 1, "oracle": 0.7, "gap": 0.05, "gap_interval": STRADDLE}
    monkeypatch.setattr(h2_analyse, "p4_primary", lambda run: (
        {"stack": {"scores_run": "s", "budget": 1250, "summary": {"primary": summary}}}, setups))
    pd.DataFrame({"doc_id": ["d1"]}).to_csv(tmp_path / "s.csv", index=False)
    monkeypatch.setattr(h2_analyse, "scores_path", lambda run: tmp_path / "s.csv")
    monkeypatch.setattr(h2_analyse, "tuning_ids", lambda: {"d1"})
    table = h2_analyse.side("h1", ["h2"], False, 1250, "w")[0]
    assert list(table["decision"]) == ["NO-GO", "NO-GO"]


@pytest.mark.parametrize("bounds, decision", [(STRADDLE, "NO-GO"), ([0.01, 0.1], "GO")])
def test_h2_exclusion_decision_uses_the_lower_end_only(monkeypatch, bounds, decision):
    """common_set_result is the row of each exclusion question set; the interval is fixed so only the rule is tested
    (the GO case shows the fixed interval is the one the rule reads)."""
    questions = matrix({(f"d{number}", f"q{question}"): {"w": 0.5, "x": 1.0} for number in range(2) for question in range(2)})
    monkeypatch.setattr(h2_analyse, "interval", lambda values: list(bounds))
    assert h2_analyse.common_set_result(questions, "w", 1250)["decision"] == decision


@pytest.mark.parametrize("bounds, decision", [(STRADDLE, "NO-GO"), ([0.01, 0.1], "GO")])
def test_h2_pooled_decision_uses_the_lower_end_only(monkeypatch, bounds, decision):
    def gaps(run, final, budget, winner):
        return pd.DataFrame([{"doc_id": f"{run}d{n}", "questions": 2, "tuning_winner": 0.5, "oracle": 0.55, "gap": 0.05}
                             for n in range(2)])
    monkeypatch.setattr(h2_analyse, "winner_gaps", gaps)
    monkeypatch.setattr(h2_analyse, "interval", lambda values: list(bounds))
    assert h2_analyse.pooled("h1", "h2", True, 1250, "w")[0].iloc[0]["decision_secondary"] == decision


# ---------- make_artifacts: rq1 and rq1_held_out_2 ----------

def make_artifacts():
    path = Path(__file__).resolve().parents[1] / "paper_ieee" / "scripts" / "make_artifacts.py"
    spec = importlib.util.spec_from_file_location("make_artifacts", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeRead:
    """The reader make_artifacts.rq1 uses, over in-memory records and tables."""

    def __init__(self, jsons, csvs):
        self.jsons, self.csvs = jsons, csvs

    def json(self, key):
        return self.jsons[key]

    def csv(self, key, **options):
        return self.csvs[key].copy()


def straddling_read(module):
    winner, other = "docling/langchain_recursive_size256_overlap0_noprefix", "docling/sentence_sentences5_noprefix"
    setups = pd.DataFrame({"recall": [0.6, 0.5], "tied_with_best": [True, True]}, index=[winner, other])
    summary = {"setups": 2, "documents": 3, "questions": 6, "best_single": winner, "best_single_recall": 0.6,
               "tied_with_best": 2, "oracle": 0.62, "gap": 0.02, "raw_gap": 0.03, "gap_interval": STRADDLE}
    jsons = {"p4_final": {"stack": {"summary": {scope: summary for scope in ("primary", "full", "original")}}},
             **{key: {"stack": {"summary": {"primary": summary}}} for key in module.H2_SETS}}
    pooled = pd.DataFrame([{"documents": 6, "questions": 12, "tuning_winner": 0.6, "oracle": 0.62,
                            "gap_oracle_minus_tuning_winner": 0.02, "gap_low": STRADDLE[0], "gap_high": STRADDLE[1],
                            "decision_secondary": "NO-GO"}])
    csvs = {"p4_primary": setups, "h2_drop_setups": setups, "h2_pooled": pooled,
            "tuning_p4": pd.DataFrame([{"variant": "all tuning", "scope": "primary", "best_single": winner}]),
            **{f"{key}_setups": setups for key in module.H2_SETS}}
    return FakeRead(jsons, csvs)


def test_make_artifacts_rq1_tables_and_macros_say_no_go_for_a_straddling_interval():
    module = make_artifacts()
    tables, numbers = module.rq1(straddling_read(module))
    decisions = {name: value for name, (value, source) in numbers.items() if name.endswith("Decision")}
    assert len(decisions) == 1 + len(module.H2_SETS) + 1  # held-out 1, each held-out 2 gold variant, pooled
    assert set(decisions.values()) == {"NO-GO"}
    rows = [line for line in tables["tables/rq1.tex"].splitlines() if line.count("&") == 7 and "Choice set" not in line]
    assert len(rows) == 3 + len(module.H2_SETS) + 1 and all("NO-GO" in row for row in rows)


# ---------- rq6_posthoc: oracle_result gain_detected ----------

def test_oracle_result_detects_no_gain_when_the_interval_straddles_zero():
    """Six documents of four 0/1 questions (tool, other); with seed 42 both gaps have an interval from about -0.11 to
    0.21. Only the lower end counts, so no gain is detected."""
    values = [[0, 1], [1, 1], [0, 0], [1, 1], [0, 0], [1, 0], [0, 1], [0, 0], [1, 1], [0, 0], [1, 1], [1, 1],
              [1, 0], [0, 1], [0, 0], [0, 0], [1, 0], [0, 0], [1, 0], [1, 0], [0, 1], [0, 0], [0, 0], [0, 1]]
    questions = matrix({(f"d{index // 4}", f"q{index % 4}"): {"tool": float(tool), "other": float(other)}
                        for index, (tool, other) in enumerate(values)}, names=("doc_id", "qid"))
    results = rq6_posthoc.oracle_result(questions, np.random.default_rng(42))
    assert all(result["low"] < 0 < result["high"] for result in results)
    assert [result["gain_detected"] for result in results] == [False, False]
