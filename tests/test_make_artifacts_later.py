"""paper_ieee/scripts/make_artifacts.py, step 2b: checksum lists v1.5 to v1.9 (temporary files) and the RQ6, Phase 3,
closed-book, memory and chunk-share builders on the locked result files (numbers only), against the values recorded in
spec note (mm) and RESULTS.md 14 and 15."""
import hashlib

import pytest

from paper_ieee.scripts import make_artifacts as artifacts

KEY = "chunk_shares"


@pytest.fixture
def root(tmp_path):
    """One later input and the five later lists, all empty."""
    path = tmp_path / artifacts.INPUTS[KEY]
    path.parent.mkdir(parents=True)
    path.write_text("a\n1\n", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    for name in artifacts.LATER_LISTS:
        (tmp_path / name).write_text("# empty\n", encoding="utf-8")
    return tmp_path


def list_in(root, name, digest):
    (root / name).write_text(f"{digest}  {artifacts.INPUTS[KEY]}\n", encoding="utf-8")


def digest(root):
    return hashlib.sha256((root / artifacts.INPUTS[KEY]).read_bytes()).hexdigest()


def test_an_input_that_no_list_covers_is_refused(root):
    with pytest.raises(SystemExit, match="not covered by any checksum list"):
        artifacts.verify(root, {KEY})


@pytest.mark.parametrize("name", artifacts.LATER_LISTS)
def test_each_later_list_covers_an_input_and_a_changed_file_is_refused(root, name):
    list_in(root, name, digest(root))
    artifacts.verify(root, {KEY})
    (root / artifacts.INPUTS[KEY]).write_text("a\n2\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="checksum mismatch"):
        artifacts.verify(root, {KEY})


def test_an_input_must_match_every_list_that_names_it_and_exist(root):
    list_in(root, artifacts.LATER_LISTS[0], digest(root))
    list_in(root, artifacts.LATER_LISTS[1], "0" * 64)
    with pytest.raises(SystemExit, match="v1.6"):
        artifacts.verify(root, {KEY})
    (root / artifacts.INPUTS[KEY]).unlink()
    with pytest.raises(SystemExit, match="missing"):
        artifacts.verify(root, {KEY})


def test_every_input_of_every_builder_has_a_list():
    keys = set().union(*artifacts.BUILDERS.values())
    assert keys <= set(artifacts.INPUTS) and set(artifacts.LATER_INPUTS) <= keys
    assert not [key for key in artifacts.LATER_INPUTS if not artifacts.checksum_lists(artifacts.PROJECT, key)]


def test_rq6_values_locked_at_four_decimals_round_half_up():
    row = artifacts.half_up({"difference": 0.0595, "low": -0.1795, "high": -0.0})
    assert artifacts.difference(row) == "+0.060 [$-$0.180, 0.000]"


def test_scope_names_and_missing_winner():
    assert artifacts.scope_name("held-out 2, drop rule / primary") == "HeldOutTwoDropRulePrimary"
    assert artifacts.scope_name("held-out 1 / oracle minus tuning winner (added, (ff) 1)") == "HeldOutOneOracleMinusTuningWinner"
    assert artifacts.winner_recall({"tuning_winner_recall": float("nan"), "tuning_winner_note": "does not fit at 750"}) == "does not fit at 750"
    with pytest.raises(ValueError):
        artifacts.winner_recall({"tuning_winner_recall": float("nan"), "tuning_winner_note": float("nan")})


BUILDERS = (artifacts.rq6, artifacts.rq6_types, artifacts.seeds_and_bounds, artifacts.rq1_budgets, artifacts.rq6_oracle, artifacts.rq1_robust,
            artifacts.closed_memory, artifacts.chunk_shares)


@pytest.fixture(scope="module")
def built():
    artifacts.verify(artifacts.PROJECT, set().union(*(set(artifacts.BUILDERS[builder]) & set(artifacts.LATER_INPUTS) for builder in BUILDERS)))
    read = artifacts.Inputs(artifacts.PROJECT)
    results = [builder(read) for builder in BUILDERS]
    numbers = [name for tables, named in results for name in named]
    assert len(numbers) == len(set(numbers))
    return {name: str(value) for tables, named in results for name, (value, source) in named.items()}


@pytest.mark.parametrize("name, value", {
    "RQsixComparisons": "10", "RQsixMMLongBenchEvidencePageHitDiff": "+0.237", "RQsixMMLongBenchEvidencePageHitCI": "[0.155, 0.333]",
    "RQsixMMLongBenchEvidencePageHitHolm": "$<$0.01", "RQsixMMLongBenchAnswerContainedHolm": "0.108", "RQsixMixedFOneCI": "[0.108, 0.190]",
    "RQsixTopRecursiveMMLongBenchEvidencePageHitMean": "0.881", "RQsixBaselineMixedGoldContainedMean": "0.233",
    "RQsixHaikuMMLongBenchFOneDiff": "+0.060", "RQsixHaikuMMLongBenchNotFoundDiff": "$-$0.180",
    "RQsixTypeNoTextLayerMMLongBenchEvidencePageHitDiff": "+0.917", "RQsixTypePdfplumberMMLongBenchFOneCI": "[$-$0.023, 0.034]",
    "RobSeedsScopes": "29", "RobSeedsReproduced": "27", "RobSeedsGoTotal": "0", "RobSeedsGapRange": "$-$0.057 to +0.040",
    "RobBoundHeldOutOnePrimaryUpper": "0.023", "RobBoundHeldOutOnePrimaryMDE": "0.049", "RobBoundHeldOutTwoDropRulePrimaryMDE": "0.070", "RobBoundTuningAllTuningPrimaryMDE": "0.045",
    "RobBoundScopes": "27", "RobBoundMDEMin": "0.042", "RobBoundMDEMax": "0.076", "RobBoundMDERange": "0.04 to 0.08",
    "RobBudgetSevenFiveZeroHeldOutOneGapCI": "[$-$0.106, 0.028]", "RobBudgetSevenFiveZeroHTwoDropRuleTuningWinnerRecall": "does not fit at 750",
    "RobBudgetSevenFiveZeroPooledDecision": "not computable", "RobBudgetTwoZeroZeroZeroPooledGap": "$-$0.008",
    "RobBudgetTwoZeroZeroZeroHTwoCertainOnlyGap": "$-$0.022", "RobBudgetSevenFiveZeroHRCheckWithoutGap": "$-$0.001",
    "RobRQsixEvidencePageHitOracleMinusToolGapCI": "[$-$0.001, 0.028]", "RobRQsixEvidencePageHitOracleMinusToolSeedsDetected": "9",
    "ClosedBookMixedFOne": "0.005", "ClosedBookMixedToolFOne": "0.240", "MemoryMixedFOne": "0.080", "MemoryMMLongBenchUnanswerableAnswered": "3",
    "MemoryHexNameMMLongBenchAnswerableNotFound": "0.875", "ChunkSizeTuningDoclingShare": r"13.8\%", "ChunkSizeHeldOutTwoDoclingLargest": "943",
    "ChunkSizeShareRangeWithRQsix": r"8.4\% to 16.4\%", "ChunkSizeOthersLargest": "458", "ChunkSizeOthersLargestWithPrefix": "478"}.items())
def test_macros_equal_the_recorded_values(built, name, value):
    assert built[name] == value
