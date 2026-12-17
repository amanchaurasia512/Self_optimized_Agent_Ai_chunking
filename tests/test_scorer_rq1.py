"""Scorer v1 (Recall@B) and the RQ1 analysis rules on tiny hand-made inputs. Every expected value is worked out by hand
in the docstring, not by the code. The scorer runs with a one-token-per-character tokenizer so token counts can be
read off the text; no score file is read."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from scripts.p4_analyse import analyse, resampled_means, split_half_oracle, tied_with_best
from scripts.rq1_mc_sensitivity import verdict
from scripts.rq5_parser_compare import holm
from src.agent.rq6 import bootstrap_p, p_text
from src.eval import score
from src.eval.score import Gold, measure


class CharacterEncoding:
    def __init__(self, text):
        self.ids, self.offsets = list(range(len(text))), [(index, index + 1) for index in range(len(text))]


class CharacterTokenizer:
    def encode(self, text, add_special_tokens=False):
        return CharacterEncoding(text)


@pytest.fixture
def characters(monkeypatch):
    monkeypatch.setattr(score, "tokenizer", CharacterTokenizer)
    monkeypatch.setattr(score, "token_counts", lambda texts: [len(text) for text in texts])


def nonspace(text):
    return np.concatenate([[0], np.cumsum([not char.isspace() for char in text])])


def chunk(start, end, prefix=0):
    return {"start": start, "end": end, "tokens": end - start, "prefix_tokens": prefix}


def recall(chunks, text, pieces, budget, order=None):
    gold = Gold(pieces, nonspace(text))
    chunk_gold = [gold.inside(item["start"], item["end"]) for item in chunks]
    return measure(order or list(range(len(chunks))), chunks, text, gold, budget, chunk_gold)


# ---------- 1. scorer ----------

def test_reading_stops_at_the_budget(characters):
    """Text of 10 letters, all gold; chunks [0,4) [4,8) [8,10). Budget 6: the first chunk (4) and 2 tokens of the
    second, [4,6); the third is never read. Recall 6/10 = 0.6, tokens read 6, not full."""
    result = recall([chunk(0, 4), chunk(4, 8), chunk(8, 10)], "abcdefghij", [(0, 10)], 6)
    assert result["recall"] == pytest.approx(0.6) and result["tokens_read"] == 6
    assert result["hit"] and not result["full"]


def test_prefix_tokens_count_against_the_budget(characters):
    """As above, but the first chunk carries a 2-token prefix: 2 + 4 = 6 fills the budget, nothing else is read.
    Recall 4/10 = 0.4 (the prefix holds no gold), tokens read 6."""
    result = recall([chunk(0, 4, prefix=2), chunk(4, 8), chunk(8, 10)], "abcdefghij", [(0, 10)], 6)
    assert result["recall"] == pytest.approx(0.4) and result["tokens_read"] == 6


def test_overlapping_text_is_counted_once(characters):
    """Chunks [0,6) and [4,10) overlap on [4,6); gold is [6,10), 4 characters, only in the second chunk. Budget 10: the
    first chunk costs 6, the second only its unread part [6,10), 4 tokens; total 10, all 4 gold characters read:
    recall 1.0, full. Counted twice (fix list F29), the second chunk would cost 6 and be cut to [4,8) at the budget:
    gold [6,8), 2 of 4, recall 0.5."""
    result = recall([chunk(0, 6), chunk(4, 10)], "abcdefghij", [(6, 10)], 10)
    assert result["recall"] == pytest.approx(1.0) and result["full"] and result["tokens_read"] == 10


def test_a_partly_read_last_chunk_gets_partial_credit(characters):
    """Gold [5,8), 3 characters, all in the second chunk [4,8). Budget 6 reads [0,4) and then [4,6) of the second
    chunk: 1 gold character ([5,6)) of 3, recall 1/3."""
    result = recall([chunk(0, 4), chunk(4, 8), chunk(8, 10)], "abcdefghij", [(5, 8)], 6)
    assert result["recall"] == pytest.approx(1 / 3) and result["hit"] and not result["full"]


def test_gold_pieces_merge_and_count_non_whitespace_characters():
    """'ab cd ef gh': pieces (0,4) and (2,8) overlap -> (0,8) = 'ab cd ef', 6 non-space characters; (8,11) touches
    it (start 8 <= end 8) and merges too -> (0,11), 8 characters. A separate piece far away stays its own."""
    text = "ab cd ef gh  ij"
    gold = Gold([(2, 8), (0, 4)], nonspace(text))
    assert gold.pieces == [(0, 8)] and gold.total == 6
    gold = Gold([(0, 4), (2, 8), (8, 11), (13, 15)], nonspace(text))
    assert gold.pieces == [(0, 11), (13, 15)] and gold.total == 8 + 2
    assert gold.inside(1, 4) == 2  # 'b c': 'b' and 'c', the space not counted


# ---------- 2. RQ1 analysis (p4_analyse) ----------

def questions(rows):
    """Questions x setups of recall from {(doc, question): {setup: recall}}."""
    frame = pd.DataFrame.from_dict(rows, orient="index")
    frame.index = pd.MultiIndex.from_tuples(frame.index, names=["doc_id", "question_id"])
    return frame


def test_tie_rule_drops_clearly_worse_setups_and_keeps_the_rest():
    """20 documents. a: 0.8 everywhere; b: 0.3 everywhere (0.5 below a on every document: clearly worse, every
    resample of a - b is 0.5); c: 0.79 / 0.81 alternating (mean 0.80, tied with a; a - c is -0.01 or +0.01)."""
    docs = pd.DataFrame({"a": [0.8] * 20, "b": [0.3] * 20, "c": [0.79, 0.81] * 10},
                        index=pd.Index([f"d{number:02}" for number in range(20)], name="doc_id"))
    tied = tied_with_best(docs, np.random.default_rng(0))
    assert tied.to_dict() == {"a": True, "b": False, "c": True}


def test_tie_rule_uses_the_95_percent_interval_not_90():
    """Fix list F31 (S10 tie level). 10 documents, best minus x per document: -0.235, -0.135, -0.035, 0.065, 0.115,
    0.165, 0.215, 0.265, 0.315, 0.365 (mean 0.065). With seed 0 the 2.5% quantile of the resampled (best - x) is
    below 0 and the 5% quantile above 0: tied at the 95% level (S10), not tied at 90%. x must be tied."""
    differences = np.array([-0.235, -0.135, -0.035, 0.065, 0.115, 0.165, 0.215, 0.265, 0.315, 0.365])
    docs = pd.DataFrame({"best": 0.5 + differences / 2, "x": 0.5 - differences / 2},
                        index=pd.Index([f"d{number}" for number in range(10)], name="doc_id"))
    means = resampled_means(docs.to_numpy(), np.random.default_rng(0))  # the draws tied_with_best makes with seed 0
    lower_95, lower_90 = np.quantile(means[:, 0] - means[:, 1], [0.025, 0.05])
    assert lower_95 < 0 < lower_90
    assert tied_with_best(docs, np.random.default_rng(0)).to_dict() == {"best": True, "x": True}


def test_cost_never_breaks_a_tie():
    """a and b have the same recall on every question (mean 0.5), but b costs 1 token and a costs 1,000. The best
    single is the first highest mean (a, by column order), never the cheaper b."""
    rows = {(doc, question): {"a": 0.5, "b": 0.5} for doc in ("d1", "d2") for question in ("q1", "q2")}
    docs = pd.Index(["d1", "d2"], name="doc_id")
    cost = pd.DataFrame({"a": [1000, 1000], "b": [1, 1]}, index=docs)
    single, per_doc, setups = analyse(questions(rows), cost, cost, np.random.default_rng(0))
    assert single == "a" and setups["tied_with_best"].all()
    assert setups.loc["b", "pareto_tokens"] and not setups.loc["a", "pareto_tokens"]  # cost shows only on the front


def test_split_half_oracle_on_known_examples():
    """Two questions, so every split chooses on one and measures on the other.
    Crossed: q1 {a 1, b 0}, q2 {a 0, b 1}: choosing on q1 picks a, which scores 0 on q2; choosing on q2 picks b, 0 on
    q1. Oracle 0.0, though the raw per-question max is 1.0.
    Same winner: q1 {a 1, b 0}, q2 {a 1, b 0.5}: a is picked on either half and scores 1 on the other. Oracle 1.0, a."""
    crossed = questions({("d", "q1"): {"a": 1.0, "b": 0.0}, ("d", "q2"): {"a": 0.0, "b": 1.0}})
    assert split_half_oracle(crossed, np.random.default_rng(0))[0] == 0.0
    same = questions({("d", "q1"): {"a": 1.0, "b": 0.0}, ("d", "q2"): {"a": 1.0, "b": 0.5}})
    assert split_half_oracle(same, np.random.default_rng(0)) == (1.0, "a")


def test_a_document_with_one_question_has_gap_zero():
    """'solo' has one question where b beats the best single a (1 vs 0): no split is possible, so its oracle is the
    best single's value and the gap is 0, though the raw gap is 1."""
    rows = {("multi", "q1"): {"a": 1.0, "b": 0.0}, ("multi", "q2"): {"a": 1.0, "b": 0.0},
            ("solo", "q1"): {"a": 0.0, "b": 1.0}}
    zeros = pd.DataFrame(0.0, index=pd.Index(["multi", "solo"], name="doc_id"), columns=["a", "b"])
    single, per_doc, setups = analyse(questions(rows), zeros, zeros, np.random.default_rng(0))
    assert single == "a"
    assert per_doc.loc["solo", "gap"] == 0.0 and per_doc.loc["solo", "raw_gap"] == 1.0
    assert per_doc.loc["solo", "oracle"] == 0.0


def test_go_only_when_the_lower_bound_is_above_zero():
    assert verdict({"low": 0.001}) == "GO"
    assert verdict({"low": 0.0}) == "NO-GO" and verdict({"low": -0.2}) == "NO-GO"


def test_two_sided_bootstrap_p():
    """p = min(1, 2 x min(P(d <= 0), P(d >= 0))). [-1, 1, 2, 3]: P(<=0) 1/4, P(>=0) 3/4 -> 0.5.
    [-2, -1, 0, 1]: P(<=0) 3/4, P(>=0) 2/4 (0 counts on both sides) -> 1.0. [1, 2]: P(<=0) 0 -> 0.
    [0, 0]: both 1 -> min(1, 2) = 1. [-1] * 9 + [1]: P(>=0) 1/10 -> 0.2."""
    assert bootstrap_p(np.array([-1.0, 1, 2, 3])) == 0.5
    assert bootstrap_p(np.array([-2.0, -1, 0, 1])) == 1.0
    assert bootstrap_p(np.array([1.0, 2])) == 0.0
    assert bootstrap_p(np.array([0.0, 0])) == 1.0
    assert bootstrap_p(np.array([-1.0] * 9 + [1])) == pytest.approx(0.2)


def make_artifacts():
    path = Path(__file__).resolve().parents[1] / "paper_ieee" / "scripts" / "make_artifacts.py"
    spec = importlib.util.spec_from_file_location("make_artifacts", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_display_rule_for_a_p_of_zero():
    """A p of 0 is shown as below 2 / B x comparisons, rounded up to two places. B = 2,000: 1 comparison 0.001 ->
    0.01; 10 -> 0.01; 15 -> 0.015 -> 0.02; 45 -> 0.045 -> 0.05. B = 200, 10 comparisons: 0.1 -> 0.10.
    A p above 0 is shown as it is."""
    holm_text = make_artifacts().holm_text
    assert holm_text(0.0, 1) == "$<$0.01" and holm_text(0.0, 10) == "$<$0.01"
    assert holm_text(0.0, 15) == "$<$0.02" and holm_text(0.0, 45) == "$<$0.05"
    assert holm_text(0.0123, 10) == "0.012"
    assert p_text(0.0, 15) == "< 0.02" and p_text(0.0, 10, resamples=200) == "< 0.10"


def test_holm_on_a_known_example():
    """p = [0.01, 0.04, 0.03, 0.005], 4 tests. Sorted: 0.005 x 4 = 0.02; 0.01 x 3 = 0.03; 0.03 x 2 = 0.06;
    0.04 x 1 = 0.04, raised to the running max 0.06. Back in order: [0.03, 0.06, 0.06, 0.02].
    Capped at 1: [0.6, 0.7] -> 0.6 x 2 = 1.2 -> 1; 0.7 -> max(1.2, 0.7) -> 1."""
    assert holm(np.array([0.01, 0.04, 0.03, 0.005])) == pytest.approx([0.03, 0.06, 0.06, 0.02])
    assert holm(np.array([0.6, 0.7])) == pytest.approx([1.0, 1.0])
