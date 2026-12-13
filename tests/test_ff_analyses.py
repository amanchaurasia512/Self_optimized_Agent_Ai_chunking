"""Spec v1.2 note (ff): the added analyses on tiny in-memory tables or temporary files. Expected values are worked
out by hand; no score, gold, answer or run file of the study is read or written."""
import json
import sys

import numpy as np
import pandas as pd
import pytest

from scripts import h2_analyse, rq1_gain_bounds
from scripts import rq1_mc_sensitivity as mc
from scripts.audit import reproduce
from src.agent import rq6, rq6_posthoc as posthoc


def matrix(rows, names=("doc_id", "question_id")):
    frame = pd.DataFrame.from_dict(rows, orient="index")
    frame.index = pd.MultiIndex.from_tuples(frame.index, names=list(names))
    return frame


# ---------- (ff) 3: h2_analyse at a budget, tuning winner derived ----------

A, B = "langchain_recursive_size256_overlap0_noprefix", "sentence_sentences5_noprefix"


@pytest.fixture
def tuning_scores(tmp_path, monkeypatch):
    """Two tuning documents, one parser, settings A and B: B has the higher recall but its chunks do not fit 750."""
    rows = [{"parser": "docling", "setting": setting, "doc_id": doc, "question_id": f"{doc}q{number}", "retriever": "hybrid",
             "budget": budget, "source": "x", "fits_750": setting == A, "recall": 0.5 if setting == A else 0.9}
            for setting in (A, B) for doc in ("d1", "d2") for number in range(2) for budget in (750, 1250, 2000)]
    path = tmp_path / "scores.csv.gz"
    pd.DataFrame(rows).to_csv(path, index=False)
    monkeypatch.setattr(h2_analyse, "scores_path", lambda run: path)
    monkeypatch.setattr(h2_analyse, "tuning_ids", lambda: {"d1", "d2"})


def test_tuning_winner_is_derived_and_at_750_only_fitting_setups_compete(tuning_scores):
    assert h2_analyse.tuning_winner(1250) == f"docling/{B}"
    assert h2_analyse.tuning_winner(2000) == f"docling/{B}"
    assert h2_analyse.tuning_winner(750) == f"docling/{A}"  # B does not fit: left out at 750, as p4_analyse


def test_winner_gaps_use_the_given_winner(tuning_scores, monkeypatch):
    """The oracle picks B (0.9) on every document; against winner A every gap is 0.4."""
    monkeypatch.setattr(h2_analyse, "primary_settings", lambda: [A, B])
    gaps = h2_analyse.winner_gaps("tuning", False, 1250, f"docling/{A}")
    assert gaps["gap"].tolist() == pytest.approx([0.4, 0.4])



# ---------- (gg) 1: a tuning winner that does not fit at 750 ----------

def test_a_winner_that_does_not_fit_gives_no_winner_value_and_no_gap(tuning_scores, monkeypatch):
    """At 750 B does not fit, so it is not in the matrix: winner, gap (and one-question oracles) empty."""
    monkeypatch.setattr(h2_analyse, "primary_settings", lambda: [A, B])
    gaps = h2_analyse.winner_gaps("tuning", False, 750, f"docling/{B}")
    assert gaps["tuning_winner"].isna().all() and gaps["gap"].isna().all()
    assert gaps["oracle"].tolist() == pytest.approx([0.5, 0.5])  # oracle among the fitting setups is still computed


def test_common_set_result_notes_a_missing_winner_and_adds_nothing_when_it_fits():
    questions = matrix({(f"d{number}", f"q{question}"): {"w": 0.5, "x": 1.0} for number in range(2) for question in range(2)})
    fits = h2_analyse.common_set_result(questions, "w", 750)
    missing = h2_analyse.common_set_result(questions, "gone", 750)
    assert "tuning_winner_note" not in fits and fits["tuning_winner_recall"] == pytest.approx(0.5)
    assert missing["tuning_winner_recall"] is None and missing["tuning_winner_note"] == "does not fit at 750"
    assert {key: value for key, value in missing.items() if not key.startswith("tuning_winner")} == \
        {key: value for key, value in fits.items() if not key.startswith("tuning_winner")}


def test_pooled_gap_is_not_computable_when_the_winner_does_not_fit_in_a_set(monkeypatch):
    def gaps(run, final, budget, winner):
        base = np.nan if run == "h2" else 0.5
        return pd.DataFrame([{"doc_id": f"{run}d{n}", "questions": 2, "tuning_winner": base, "oracle": 0.9, "gap": 0.9 - base}
                             for n in range(2)])
    monkeypatch.setattr(h2_analyse, "winner_gaps", gaps)
    row = h2_analyse.pooled("h1", "h2", True, 750, "w")[0].iloc[0]
    assert row["decision_secondary"] == "not computable" and row["tuning_winner_note"] == "does not fit at 750 in held-out 2"
    assert row[["tuning_winner", "oracle", "gap_oracle_minus_tuning_winner", "gap_low", "gap_high"]].isna().all()
    assert (row["documents"], row["questions"]) == (4, 8)
    fits = h2_analyse.pooled("h1", "h1", True, 750, "w")[0]
    assert "tuning_winner_note" not in fits and fits.iloc[0]["gap_oracle_minus_tuning_winner"] == pytest.approx(0.4)


def test_side_reports_a_winner_that_does_not_fit_without_values(tmp_path, monkeypatch):
    setups = {"fits": pd.DataFrame({"recall": [0.6, 0.4], "tied_with_best": [True, False]}, index=["w", "b"]),
              "misses": pd.DataFrame({"recall": [0.7, 0.3], "tied_with_best": [True, False]}, index=["b", "x"])}
    summary = {"setups": 2, "documents": 1, "questions": 2, "best_single": "b", "best_single_recall": 0.7,
               "tied_with_best": 1, "oracle": 0.7, "gap": 0.0, "gap_interval": [-0.1, 0.1]}
    record = lambda run: {"stack": {"scores_run": "s", "budget": 750, "summary": {"primary": summary | {"best_single": "b"}}}}
    monkeypatch.setattr(h2_analyse, "p4_primary", lambda run: (record(run), setups[run]))
    pd.DataFrame({"doc_id": ["d1"]}).to_csv(tmp_path / "s.csv", index=False)
    monkeypatch.setattr(h2_analyse, "scores_path", lambda run: tmp_path / "s.csv")
    monkeypatch.setattr(h2_analyse, "tuning_ids", lambda: {"d1"})
    table = h2_analyse.side("fits", ["misses"], False, 750, "w")[0].set_index("p4_run")
    assert table.loc["fits", "tuning_winner_recall"] == pytest.approx(0.6) and pd.isna(table.loc["fits", "tuning_winner_note"])
    assert table.loc["misses", "tuning_winner_note"] == "does not fit at 750"
    assert table.loc["misses", ["tuning_winner_recall", "tuning_winner_rank", "tuning_winner_tied"]].isna().all()
    assert table.loc["misses", "held_out_1_best_recall"] == pytest.approx(0.7)  # held-out 1's best still fits
    assert "held_out_1_best_note" not in table

# ---------- (ff) 1: Monte Carlo ----------

def test_per_set_gap_is_against_the_tuning_winner():
    """The winner w scores 0.5 on every question and setup x 1: the oracle picks x, so every gap is 0.5."""
    questions = matrix({(f"d{number}", f"q{question}"): {"w": 0.5, "x": 1.0} for number in range(3) for question in range(2)})
    assert mc.winner_result(questions, np.random.default_rng(5), "w") == {"gap": 0.5, "low": 0.5, "high": 0.5, "tied": None}


def test_pooled_gap_is_against_the_given_winner():
    sets = [matrix({(f"{name}{number}", f"q{question}"): {"w": 0.5, "x": 1.0} for number in range(3) for question in range(2)})
            for name in ("h1_", "h2_")]
    assert mc.pooled_result(sets, np.random.default_rng(5), "w") == {"gap": 0.5, "low": 0.5, "high": 0.5, "tied": None}


def test_added_scopes_without_locked_values_are_never_counted_as_not_reproduced():
    locked = {"gap": -0.04, "low": -0.09, "high": 0.006, "tied": 19}
    entries = [{"analysis": "s", "locked": locked, "reproduced": dict(locked)},
               {"analysis": "t", "locked": locked, "reproduced": locked | {"low": -0.09 + 1e-6}},
               {"analysis": "added", "locked": None, "reproduced": None}]
    assert mc.not_reproduced(entries) == ["t"]


def test_a_seed_42_mismatch_stops_the_run_non_zero_and_writes_nothing(tmp_path, monkeypatch):
    locked = {"gap": -0.04, "low": -0.09, "high": 0.006, "tied": 19}
    monkeypatch.setattr(mc, "OUTPUT", tmp_path)
    monkeypatch.setattr(mc, "tuning_winner", lambda budget: "w")
    monkeypatch.setattr(mc, "locked_entries", lambda final, winner: [
        {"analysis": "s", "source": "P4-X", "locked": locked, "reproduced": locked | {"gap": -0.05}}])
    monkeypatch.setattr(sys, "argv", ["rq1_mc_sensitivity", "--final"])
    with pytest.raises(SystemExit) as stopped:
        mc.main()
    assert stopped.value.code not in (0, None) and "does not reproduce" in str(stopped.value.code)
    assert not list(tmp_path.iterdir())


def test_summary_of_an_added_scope_counts_go_seeds_and_has_no_locked_verdict():
    seeds = pd.DataFrame([{"analysis": "added", "seed": seed, "gap": 0.01, "low": low, "high": 0.02, "tied": None,
                           "upper_below_0": False, "verdict": "GO" if low > 0 else "NO-GO"}
                          for seed, low in enumerate([-0.01, 0.001, 0.002], 1)])
    row = mc.summary_rows([{"analysis": "added", "source": "P3-X", "locked": None, "reproduced": None}], seeds).iloc[0]
    assert row["go_seeds"] == 2 and row["locked_verdict"] is None and row["reproduced"] is None
    assert (row["low_min"], row["low_max"]) == (-0.01, 0.002)


def test_locked_way_gives_the_bootstrap_standard_error():
    """Identical setups: every gap 0, so every resampled mean is 0 and the standard error is 0."""
    questions = matrix({(f"d{number}", f"q{question}"): {"a": number / 8, "b": number / 8}
                        for number in range(4) for question in range(2)})
    result = mc.locked_way(questions, np.random.default_rng(42))
    assert (result["gap"], result["se"]) == (0.0, 0.0)


# ---------- (ff) 2: gain bounds ----------

def test_gain_bounds_compare_each_gain_with_the_upper_end_and_give_the_mde():
    item = {"analysis": "s", "source": "P4-X", "locked": {"gap": -0.01, "low": -0.04, "high": 0.025, "tied": 3},
            "reproduced": {"se": 0.01}}
    row = rq1_gain_bounds.bound_row(item)
    assert row["statement"] == "gains above 0.025 are not supported by the data"
    assert (row["gain_0.02_above_upper"], row["gain_0.03_above_upper"], row["gain_0.05_above_upper"]) == (False, True, True)
    assert row["mde"] == pytest.approx(0.028)


# ---------- (ff) 3 and 7: reproduction checks ----------

@pytest.fixture
def records(tmp_path, monkeypatch):
    monkeypatch.setattr(reproduce, "RUNS_DIR", tmp_path)
    monkeypatch.setattr(reproduce, "PROJECT_ROOT", tmp_path)

    def make(run, files):
        for name, text in files.items():
            (tmp_path / f"{run}_{name}").write_text(text, encoding="utf-8")
        (tmp_path / f"{run}.json").write_text(json.dumps({"outputs": [f"{run}_{name}" for name in files]}), encoding="utf-8")
    return make


def test_byte_comparison_matches_outputs_by_name_after_the_run_id(records):
    records("P4-OLD-1", {"side.csv": "a,b\n1,2\n"})
    records("P4-NEW-1", {"side.csv": "a,b\n1,2\n"})
    records("P4-NEW-2", {"side.csv": "a,b\n1,3\n"})
    assert reproduce.compare_bytes("P4-NEW-1", "P4-OLD-1") == {"side.csv": "identical"}
    assert reproduce.compare_bytes("P4-NEW-2", "P4-OLD-1") == {"side.csv": "DIFFERENT"}


def test_rq6_analyse_check_removes_only_the_added_group(records):
    groups = {"image_free_page": {"questions": 45}, "replaced_page": {"questions": 70}}
    locked = {"tool_minus_baseline": {"x": 1}, reproduce.PAGE_TYPES: groups}
    added = {"tool_minus_baseline": {"x": 1}, reproduce.PAGE_TYPES: {**groups, rq6.NOT_LOCATED: {"questions": 35}}}
    same = {"analysis_rows.csv": "r\n", "analysis_comparisons.csv": "c\n"}
    records("A-OLD-1", {**same, "analysis.json": json.dumps(locked)})
    records("A-NEW-1", {**same, "analysis.json": json.dumps(added)})
    result = reproduce.compare_rq6_analyse("A-NEW-1", "A-OLD-1")
    assert result["analysis.json without the added group"] == "identical"
    assert result[f"added group {rq6.NOT_LOCATED}: questions"] == 35
    records("A-NEW-2", {**same, "analysis.json": json.dumps({**added, "tool_minus_baseline": {"x": 2}})})
    assert reproduce.compare_rq6_analyse("A-NEW-2", "A-OLD-1")["analysis.json without the added group"] == "DIFFERENT"


# ---------- (ff) 7: note (l) third group ----------

def test_questions_not_located_form_a_third_page_type_group():
    question = {"on_replaced_page": "False", "gold_pages": "[]"}
    assert rq6.page_type(question) == rq6.NOT_LOCATED
    assert rq6.page_type({**question, "gold_pages": "[3]"}) == "image_free_page"
    assert rq6.page_type({**question, "on_replaced_page": "True"}) == "replaced_page"
    questions = {"a": {"on_replaced_page": "True", "gold_pages": "[1]"}, "b": {"on_replaced_page": "False", "gold_pages": "[2]"},
                 "c": {"on_replaced_page": "False", "gold_pages": ""}}
    frame = pd.DataFrame([{"qid": key, "pdf": f"p{key}", "kind": "mixed", "setup": setup, "gold_contained": 1.0}
                          for key in questions for setup in rq6.ANSWER_SETUPS])
    found = rq6.page_type_results(frame, questions)
    assert sorted(found) == sorted(["replaced_page", "image_free_page", rq6.NOT_LOCATED])
    assert found[rq6.NOT_LOCATED]["questions"] == 1


# ---------- (ff) 4: RQ1's oracle on the RQ6 PDFs ----------

def oracle_frame(values):
    """{(doc, qid): (tool, top_method1_tree, top_recursive, top_fixed_token)} -> questions x setups."""
    return matrix({key: dict(zip(posthoc.ORACLE_SETUPS, row)) for key, row in values.items()}, ("doc_id", "qid"))


def test_oracle_gap_against_the_tool_and_the_best_single():
    """Documents d0-d3: on even documents only the tool scores 1, on odd ones only top_recursive. Each setup has mean
    0.5, so the best single is the tool (first). The oracle always finds the right setup (both questions agree): gap
    against the tool 0 on even and 1 on odd documents, mean 0.5, every resample above 0. One-question document d4
    (tool 1): gap 0. Mean over 5 documents: 0.4."""
    values = {(f"d{number}", f"d{number}q{question}"): ((1, 0, 0, 0) if number % 2 == 0 else (0, 0, 1, 0))
              for number in range(4) for question in range(2)}
    values[("d4", "d4q0")] = (1, 0, 0, 0)
    tool, best = posthoc.oracle_result(oracle_frame(values), np.random.default_rng(42))
    assert tool["gap"] == "oracle_minus_tool" and best["baseline"] == "tool"
    assert tool["gap_mean"] == pytest.approx(0.4) and tool["one_question_documents"] == 1
    assert tool["documents"] == 5 and tool["questions"] == 9 and tool["low"] >= 0


def test_identical_setups_give_no_gain():
    """Every question of a document has one value, the same in all four setups: oracle = tool = best single."""
    values = {(f"d{number}", f"d{number}q{question}"): (number % 2,) * 4 for number in range(3) for question in range(2)}
    for row in posthoc.oracle_result(oracle_frame(values), np.random.default_rng(1)):
        assert (row["gap_mean"], row["low"], row["high"], row["gain_detected"]) == (0.0, 0.0, 0.0, False)


def test_oracle_matrix_keeps_the_four_setups_of_one_kind():
    rows = pd.DataFrame([{"qid": "q", "doc_id": "d", "kind": "mmlb", "setup": setup, "evidence_page_hit": 1.0}
                         for setup in rq6.SETUPS] + [{"qid": "m", "doc_id": "e", "kind": "mixed", "setup": "tool",
                                                      "evidence_page_hit": np.nan}])
    found = posthoc.oracle_matrix(rows, "evidence_page_hit")
    assert list(found.columns) == list(posthoc.ORACLE_SETUPS) and len(found) == 1


# ---------- (ff) 5: document types ----------

def test_document_type_from_the_scan_check_and_the_tool_parser():
    assert posthoc.document_type({"pages": 4, "pages_without_text": [1, 2, 3, 4]}, "docling") == posthoc.NO_TEXT
    assert posthoc.document_type({"pages": 4, "pages_without_text": [2]}, "docling") == posthoc.DOCLING_SOME_TEXT
    assert posthoc.document_type({"pages": 4, "pages_without_text": []}, "pdfplumber") == posthoc.PDFPLUMBER


def test_type_comparison_is_empty_where_a_group_has_no_paired_question():
    frame = pd.DataFrame([{"qid": "q", "pdf": "p", "kind": "mmlb", "setup": "tool", "f1": 1.0}])
    rows = posthoc.type_comparisons(frame, "llm", ["f1"])
    assert [(row["kind"], row["measure"]) for row in rows] == [("mmlb", "f1"), ("mixed", "f1")]
    assert all("difference" not in row for row in rows)


# ---------- (ff) 8: closed-book sample and answers ----------

def test_allocation_is_proportional_by_largest_remainder():
    assert posthoc.allocation({"mmlb_answerable": 257, "mmlb_unanswerable": 163, "mixed": 141}) == {
        "mmlb_answerable": 46, "mmlb_unanswerable": 29, "mixed": 25}


def test_draw_is_stratified_reproducible_and_without_repeats():
    pool = {f"{name}{number}": name for name, count in zip(posthoc.SETS, (257, 163, 141)) for number in range(count)}
    first, again = posthoc.draw(pool), posthoc.draw(pool)
    assert first == again and len(first) == 100
    assert {name: sum(found == name for found in first.values()) for name in posthoc.SETS} == {
        "mmlb_answerable": 46, "mmlb_unanswerable": 29, "mixed": 25}
    assert all(pool[key] == name for key, name in first.items())


def test_eligible_needs_a_non_empty_context_in_tool_and_baseline(tmp_path):
    contexts = {"tool": {"a": "text", "b": "text", "c": "text"}, "baseline": {"a": "text", "b": " ", "c": "text"}}
    for name, found in contexts.items():
        (tmp_path / name).mkdir()
        lines = [{"qid": key, "context": text} for key, text in found.items()] + [{"qid": "d", "failure": "x"}]
        (tmp_path / name / rq6.CONTEXTS).write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    questions = {"a": {"kind": "mixed"}, "b": {"kind": "mixed"}, "c": {"kind": "mmlb", "answerable": "False"},
                 "d": {"kind": "mixed"}}
    assert posthoc.eligible(questions, tmp_path) == {"a": "mixed", "c": "mmlb_unanswerable"}


def test_closed_book_answers_use_the_rq6_gemini_path(tmp_path, monkeypatch):
    from src.agent import providers, test4_llm
    (tmp_path / "S-1").mkdir()
    (tmp_path / "S-1" / rq6.CONTEXTS).write_text("", encoding="utf-8")
    calls = []
    monkeypatch.setattr(providers, "gemini_key_entries", lambda model: ["k1", "k2"])
    monkeypatch.setattr(test4_llm, "answers", lambda *args, **kwargs: calls.append((args, kwargs)))
    posthoc.closed_book_answers("S-1", tmp_path / "runs", "laptop", folder=tmp_path)
    (model, questions, folder, records, machine), options = calls[0]
    assert (model, questions, folder) == ("gemini", tmp_path / "S-1" / "questions.csv", tmp_path / "S-1")
    assert options["gemini_entries"] == ["k1", "k2"] and options["minute_waits"] == rq6.MINUTE_WAITS
    with pytest.raises(SystemExit):
        posthoc.closed_book_answers("S-2", tmp_path / "runs", "laptop", folder=tmp_path)
