"""RQ1 post hoc Monte Carlo sensitivity check (spec v1.2, 8 Dec 2026): random oracle ties, the gap against the best
single and the tuning winner, and the spread over seeds. Expected values are worked out by hand, not by the code.
Tiny in-memory tables; no score file is read."""
import numpy as np
import pandas as pd
import pytest

from scripts import rq1_mc_sensitivity as mc
from scripts.p4_analyse import split_half_oracle


def matrix(rows):
    """Questions x setups of recall from {(doc, question): {setup: recall}}."""
    frame = pd.DataFrame.from_dict(rows, orient="index")
    frame.index = pd.MultiIndex.from_tuples(frame.index, names=["doc_id", "question_id"])
    return frame


def test_oracle_ties_are_broken_at_random_not_by_name():
    """Two questions. Choosing on q1 ties a and b (both 1): by name a is picked and scores 0 on q2, at random 0.5 on
    average. Choosing on q2 picks b (1 > 0), which scores 1 on q1. Expected oracle: by name 0.5, at random 0.75."""
    doc = matrix({("d", "q1"): {"a": 1.0, "b": 1.0}, ("d", "q2"): {"a": 0.0, "b": 1.0}})
    by_name = split_half_oracle(doc, np.random.default_rng(7))[0]
    at_random = np.mean([mc.split_half_random(doc, np.random.default_rng(seed)) for seed in range(20)])
    assert by_name == pytest.approx(0.5, abs=0.08)
    assert at_random == pytest.approx(0.75, abs=0.03)


def test_a_document_specific_best_gives_a_positive_gap_and_go():
    """Half the documents favour setup a (1 vs 0 on every question), half favour b: the best single (a, ties broken
    by name in idxmax) scores 1 on a-documents and 0 on b-documents; the oracle always finds the right setup, so the
    gap is 0 on a-documents and 1 on b-documents: mean 0.5, and every resample is above 0 (GO)."""
    rows = {(f"doc{number}", f"q{question}"): ({"a": 1.0, "b": 0.0} if number % 2 == 0 else {"a": 0.0, "b": 1.0})
            for number in range(10) for question in range(4)}
    result = mc.best_single_result(matrix(rows), np.random.default_rng(1))
    assert result["gap"] == pytest.approx(0.5) and result["low"] > 0 and mc.verdict(result) == "GO"
    assert result["tied"] == 2  # a and b have the same mean: tied


def test_identical_setups_give_gap_zero_and_no_go():
    """Every question of a document has one value, the same for both setups: oracle = best single, gap 0 everywhere."""
    rows = {(f"doc{number}", f"q{question}"): {"a": number / 8, "b": number / 8}  # exact in binary: means stay exact
            for number in range(6) for question in range(3)}
    result = mc.best_single_result(matrix(rows), np.random.default_rng(3))
    assert (result["gap"], result["low"], result["high"]) == (0.0, 0.0, 0.0) and mc.verdict(result) == "NO-GO"


def test_pooled_gap_is_against_the_tuning_winner(monkeypatch):
    """The winner w scores 0.5 on every question and setup x 1: the oracle picks x, so every gap is 0.5."""
    monkeypatch.setattr(mc, "TUNING_WINNER", "w")
    sets = [matrix({(f"{name}{number}", f"q{question}"): {"w": 0.5, "x": 1.0} for number in range(3) for question in range(2)})
            for name in ("h1_", "h2_")]
    result = mc.pooled_result(sets, np.random.default_rng(5))
    assert result == {"gap": 0.5, "low": 0.5, "high": 0.5, "tied": None}


def test_summary_spread_and_reproduction_flag():
    locked = {"gap": -0.04, "low": -0.09, "high": 0.006, "tied": 19}
    entries = [{"analysis": "s", "source": "P4-X", "locked": locked, "reproduced": dict(locked)},
               {"analysis": "t", "source": "P4-Y", "locked": locked, "reproduced": locked | {"gap": -0.05}}]
    seeds = pd.DataFrame([{"analysis": name, "seed": seed, "gap": gap, "low": low, "high": high, "tied": tied,
                           "upper_below_0": high < 0, "verdict": "GO" if low > 0 else "NO-GO"}
                          for name in ("s", "t")
                          for seed, (gap, low, high, tied) in enumerate([(-0.05, -0.10, -0.001, 16), (-0.04, -0.09, 0.002, 19),
                                                                         (-0.03, 0.01, 0.004, 18), (-0.045, -0.095, -0.002, 17)], 1)])
    summary = mc.summary_rows(entries, seeds).set_index("analysis")
    row = summary.loc["s"]
    assert (row["gap_min"], row["gap_max"]) == (-0.05, -0.03) and row["gap_median"] == pytest.approx(-0.0425)
    assert (row["high_min"], row["high_max"], row["tied_median"]) == (-0.002, 0.004, 17.5)
    assert row["upper_below_0_share"] == 0.5 and row["go_share"] == 0.25 and row["verdict_differs_from_locked"] == 1
    assert bool(row["reproduced"]) and not bool(summary.loc["t", "reproduced"])
