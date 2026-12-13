"""End-to-end tests of the locked RQ1 code: p4_analyse.main and h2_analyse.main (side, exclusion, pooled) run on a
tiny hand-made P3 score file in a temporary folder, so the inline rules (tie rule, oracle gap, GO verdict) are tested
as they ran. Only file locations, run ids and the record builder are redirected; no project file is read or written.

The hand-made data (hybrid, Recall@1,250, three setups on Docling):
  L = langchain_recursive 256 (the tuning winner), R = recursive 256, F = fixed_token 256.
  10 "even" documents, 2 questions each: L 1, R 0, F 0.     10 "odd" documents, 2 questions each: L 0, R 1, F 0.
  1 "solo" document, 1 question: L 0, R 0, F 1.
Worked out by hand:
  - Document means: L 10/21, R 10/21, F 1/21. L and R tie on the mean; idxmax keeps the first column in order
    (docling/langchain... < docling/recursive...), so the best single is L, though R is given the lower index cost.
  - Tie rule: best - R is +1 on even, -1 on odd, 0 on solo: the interval reaches 0, R tied. best - F is +1 on 10
    documents, 0 on 10 and -1 on 1: mean 9/21, standard error about 0.13, lower bound well above 0: F not tied.
    Tied with best: 2 (L and R).
  - Oracle: with 2 questions every split chooses on one and measures on the other; the document's winner is the
    same on both, so the oracle is 1 on every even and odd document. solo has one question: oracle = best single's
    value = 0, gap 0 (raw max 1, raw gap 1). Oracle mean 20/21.
  - Gap (oracle - L): even 0, odd 1, solo 0 -> 10/21. Ten of 21 gaps are 1: the 2.5% quantile of the resampled mean
    is far above 0 -> GO.
  - Exclusion (questions of the odd documents have a page shape > 5% off): left are even + solo; L is 1 on even,
    the oracle is 1 on even and 0 on solo, so every gap is 0: interval [0, 0], lower bound not above 0 -> NO-GO."""
import json
import sys

import pandas as pd
import pytest

from scripts import h2_analyse, p4_analyse

L, R, F = (f"docling/{setting}" for setting in ("langchain_recursive_size256_overlap0_noprefix",
                                                 "recursive_size256_overlap0_noprefix", "fixed_token_size256_overlap0_noprefix"))
SCORES_RUN, P4_RUN = "P3-HAND-1", "P4-HAND-1"


def documents():
    """doc -> [(question_id, {setup: recall})], as in the module docstring."""
    docs = {f"even{number}": [(f"even{number}_q{question}", {L: 1.0, R: 0.0, F: 0.0}) for question in (1, 2)]
            for number in range(10)}
    docs |= {f"odd{number}": [(f"odd{number}_q{question}", {L: 0.0, R: 1.0, F: 0.0}) for question in (1, 2)]
             for number in range(10)}
    return docs | {"solo": [("solo_q1", {L: 0.0, R: 0.0, F: 1.0})]}


@pytest.fixture
def study(tmp_path, monkeypatch):
    """The score file, chunk files (R cheapest, L dearest) and a page-size table in tmp_path; module paths redirected."""
    results, chunks, runs = tmp_path / "results", tmp_path / "chunks", tmp_path / "runs"
    (results / "p3").mkdir(parents=True)
    (runs / "tests").mkdir(parents=True)
    rows = [{"parser": setup.split("/")[0], "setting": setup.split("/")[1], "doc_id": doc, "question_id": question,
             "source": "cuad", "retriever": retriever, "budget": 1250, "fits_750": True,
             "recall": recall if retriever == "hybrid" else 0.5}
            for doc, items in documents().items() for question, values in items for setup, recall in values.items()
            for retriever in ("hybrid", "bm25")]
    pd.DataFrame(rows).to_csv(results / "p3" / f"{SCORES_RUN}.csv.gz", index=False)
    for setup, tokens in ((L, 900), (R, 100), (F, 500)):
        folder = chunks / setup
        folder.mkdir(parents=True)
        for doc in documents():
            (folder / f"{doc}.json").write_text(json.dumps({"chunks": [{"token_count": tokens, "prefix_token_count": 0}]}))
    pages = pd.DataFrame([{"question_id": question, "image_width": 100, "image_height": 100,
                           "pdf_width": 100 if doc.startswith("even") or doc == "solo" else 120, "pdf_height": 100}
                          for doc, items in documents().items() for question, values in items])
    pages.to_csv(tmp_path / "page_sizes.csv", index=False)

    def write_manifest(record):
        path = runs / f"{record['run_id']}.json"
        path.write_text(json.dumps(record, default=str))
        return path

    def build_manifest(run_id, spec_version, stack, inputs, outputs, costs, machine):
        return {"run_id": run_id, "stack": stack}

    monkeypatch.setattr(p4_analyse, "RESULTS", results)
    monkeypatch.setattr(p4_analyse, "CHUNKS", chunks)
    monkeypatch.setattr(p4_analyse, "new_run_id", lambda phase, source: P4_RUN)
    monkeypatch.setattr(p4_analyse, "build_manifest", build_manifest)
    monkeypatch.setattr(p4_analyse, "write_manifest", write_manifest)
    monkeypatch.setattr(h2_analyse, "RESULTS", results)
    monkeypatch.setattr(h2_analyse, "RUNS_DIR", runs)
    monkeypatch.setattr(h2_analyse, "TUNING_SCORES", SCORES_RUN)  # the tuning winner is derived from it: L
    monkeypatch.setattr(h2_analyse, "tuning_ids", lambda: set(documents()))
    monkeypatch.setattr(h2_analyse, "primary_settings", lambda: sorted(setup.split("/")[1] for setup in (L, R, F)))
    monkeypatch.setattr(h2_analyse, "new_test_run_id", lambda phase, source: "P4-H2TEST-1")
    monkeypatch.setattr(h2_analyse, "build_manifest", build_manifest)
    return tmp_path


def run_p4(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["p4_analyse", "--run", SCORES_RUN, "--original-run", SCORES_RUN,
                                      "--settings", *sorted(setup.split("/")[1] for setup in (L, R, F))])
    p4_analyse.main()
    return json.loads((p4_analyse.RESULTS.parent / "runs" / f"{P4_RUN}.json").read_text())["stack"]["summary"]


def run_h2(monkeypatch, step, *extra):
    monkeypatch.setattr(sys, "argv", ["h2_analyse", step, "--test", *extra])
    h2_analyse.main()
    folder = h2_analyse.RESULTS / "tests"
    return pd.read_csv(folder / f"test_P4-H2TEST-1_{step}.csv")


def test_p4_analyse_end_to_end_tie_rule_oracle_and_gap(study, monkeypatch):
    summary = run_p4(monkeypatch)
    for scope in ("full", "original", "primary"):
        result = summary[scope]
        assert (result["setups"], result["documents"], result["questions"]) == (3, 21, 41)
        assert result["best_single"] == L and result["best_single_recall"] == pytest.approx(10 / 21)
        assert result["tied_with_best"] == 2
        assert result["oracle"] == pytest.approx(20 / 21) and result["gap"] == pytest.approx(10 / 21)
        assert result["raw_gap"] == pytest.approx(11 / 21)  # odd documents 1 each, solo 1 (F), even 0
        assert result["gap_interval"][0] > 0
    setups = pd.read_csv(study / "results" / "p4" / f"{P4_RUN}_primary_setups.csv", index_col=0)
    assert setups["tied_with_best"].to_dict() == {L: True, R: True, F: False}
    assert setups.loc[R, "index_tokens"] < setups.loc[L, "index_tokens"]  # cheaper, still not the best single
    per_doc = pd.read_csv(study / "results" / "p4" / f"{P4_RUN}_primary_documents.csv", index_col=0)
    assert per_doc.loc["solo", "gap"] == 0.0 and per_doc.loc["solo", "raw_gap"] == 1.0
    assert per_doc.loc["odd0", "gap"] == 1.0 and per_doc.loc["even0", "gap"] == 0.0


def test_h2_side_reads_the_p4_record_and_says_go(study, monkeypatch):
    run_p4(monkeypatch)
    table = run_h2(monkeypatch, "side", "--held-out-1", P4_RUN, "--runs", P4_RUN)
    assert table["decision"].tolist() == ["GO", "GO"]
    assert table["gap"].tolist() == pytest.approx([10 / 21] * 2) and (table["best_single"] == L).all()
    assert table["tuning_winner_tied"].all() and table["tied_with_best"].tolist() == [2, 2]


def test_h2_exclusion_go_on_all_and_no_go_at_a_zero_lower_bound(study, monkeypatch):
    table = run_h2(monkeypatch, "exclusion", "--runs", SCORES_RUN, "--page-sizes", str(study / "page_sizes.csv"))
    everything, kept = table.iloc[0], table.iloc[1]
    assert (everything["documents"], everything["questions"], everything["tied_with_best"]) == (21, 41, 2)
    assert everything["gap"] == pytest.approx(10 / 21) and everything["decision"] == "GO"
    assert (kept["documents"], kept["questions"]) == (11, 21)
    assert kept["gap"] == 0.0 and kept["gap_low"] == 0.0 and kept["decision"] == "NO-GO"


def test_h2_pooled_gap_against_the_tuning_winner(study, monkeypatch):
    table = run_h2(monkeypatch, "pooled", "--held-out-1", SCORES_RUN, "--runs", SCORES_RUN)
    row = table.iloc[0]
    assert row["documents"] == 42 and row["questions"] == 82
    assert row["gap_oracle_minus_tuning_winner"] == pytest.approx(10 / 21) and row["decision_secondary"] == "GO"


def test_h2_side_derives_the_tuning_winner_and_records_the_budget(study, monkeypatch):
    """Note (ff) 3: no fixed name; the winner is chosen on the tuning scores at the budget (L, see the docstring), and
    held-out 1's best single comes from its P4 record (L)."""
    run_p4(monkeypatch)
    table = run_h2(monkeypatch, "side", "--held-out-1", P4_RUN, "--runs", P4_RUN)
    stack = json.loads((study / "runs" / "tests" / "test_h2_analyse_P4-H2TEST-1.json").read_text())["stack"]
    assert (stack["tuning_winner"], stack["budget"]) == (L, 1250)
    assert table["tuning_winner_recall"].tolist() == table["held_out_1_best_recall"].tolist() == pytest.approx([10 / 21] * 2)
