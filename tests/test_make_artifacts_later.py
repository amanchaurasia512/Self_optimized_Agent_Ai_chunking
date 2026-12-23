"""paper_ieee/scripts/make_artifacts.py, step 2b: checksum lists v1.5 to v1.12 (temporary files) and the RQ6, Phase 3,
closed-book, memory and chunk-share builders on the locked result files (numbers only), against the values recorded in
spec note (mm) and RESULTS.md 14 and 15."""
import hashlib

import pytest

from paper_ieee.scripts import make_artifacts as artifacts

KEY = "chunk_shares"


@pytest.fixture
def root(tmp_path):
    """One later input and the later lists, all empty."""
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
            artifacts.closed_memory, artifacts.chunk_shares, artifacts.torch_versions, artifacts.rq6_tokens, artifacts.rq6_documents,
            artifacts.a5_compute)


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
    "RQsixMMLongBenchEvidencePageHitHolm": "$<$~0.01", "RQsixMMLongBenchAnswerContainedHolm": "0.108", "RQsixMixedFOneCI": "[0.108, 0.190]",
    "RQsixTopRecursiveMMLongBenchEvidencePageHitMean": "0.881", "RQsixBaselineMixedGoldContainedMean": "0.233",
    "RQsixHaikuMMLongBenchFOneDiff": "+0.060", "RQsixHaikuMMLongBenchNotFoundDiff": "$-$0.180",
    "RQsixTypeNoTextLayerMMLongBenchEvidencePageHitDiff": "+0.917", "RQsixTypePdfplumberMMLongBenchFOneCI": "[$-$0.023, 0.034]",
    "RobSeedsScopes": "29", "RobSeedsLockedScopes": "27", "RobSeedsLockedOutside": "23", "RobSeedsShiftRange": "$-$0.021 to +0.026",
    "RobSeedsTuningLockedGap": "$-$0.001", "RobSeedsTuningGapRange": "+0.003 to +0.011", "TorchKaggle": "2.11.0+cu130", "TorchLaptop": "2.15.0", "RobSeedsReproduced": "27", "RobSeedsGoTotal": "0", "RobSeedsGapRange": "$-$0.057 to +0.040",
    "RobBoundHeldOutOnePrimaryUpper": "0.023", "RobBoundHeldOutOnePrimaryMDE": "0.049", "RobBoundHeldOutTwoDropRulePrimaryMDE": "0.070", "RobBoundTuningAllTuningPrimaryMDE": "0.045",
    "RobBoundScopes": "27", "RobBoundMDEMin": "0.042", "RobBoundMDEMax": "0.076", "RobBoundMDERange": "0.04 to 0.08",
    "RobBudgetSevenFiveZeroHeldOutOneGapCI": "[$-$0.106, 0.028]", "RobBudgetSevenFiveZeroHTwoDropRuleTuningWinnerRecall": "does not fit at 750",
    "RobBudgetSevenFiveZeroPooledDecision": "not computable", "RobBudgetTwoZeroZeroZeroPooledGap": "$-$0.008",
    "RobBudgetTwoZeroZeroZeroHTwoCertainOnlyGap": "$-$0.022", "RobBudgetSevenFiveZeroHRCheckWithoutGap": "$-$0.001",
    "RobRQsixEvidencePageHitOracleMinusToolGapCI": "[$-$0.001, 0.028]", "RobRQsixEvidencePageHitOracleMinusToolSeedsDetected": "9",
    "RQsixMMLongBenchEmptyContextFiles": "26", "RQsixMMLongBenchEmptyContextQuestions": "98", "RQsixMixedEmptyContextFiles": "3", "RQsixMixedEmptyContextQuestions": "9",
    "RQsixBaselineMMLongBenchTokensReadNonEmptyMean": "1,206", "RQsixToolMMLongBenchTokensReadNonEmptyMean": "1,236",
    "RQsixBaselineMixedTokensReadNonEmptyMean": "1,140", "RQsixToolMixedTokensReadNonEmptyMean": "1,213",
    "RQsixMMLongBenchDocsDataset": "135", "RQsixMMLongBenchDocsDropped": "6", "RQsixMMLongBenchDocsNoKeepableQuestion": "3", "RQsixMMLongBenchDocsFrozen": "126",
    "RQsixMMLongBenchDocsUnanswerableOnly": "31", "RQsixMMLongBenchDocsAnswerable": "95", "RQsixMMLongBenchDocsNoEvidencePage": "1", "RQsixMMLongBenchDocsEvidencePage": "94",
    "ComputeKaggleGPUHours": "28.5", "ComputeLaptopHours": "10.9", "ComputeKaggleCPUHours": "5.3", "ComputeEmbeddingAndScoringKaggleGPUHours": "17.1",
    "ComputeGeminiChunkerCalls": "360", "ComputeGeminiQualityAnswers": "640", "ComputeGeminiAgentAnswers": "2,221", "ComputeGeminiFailedCalls": "101",
    "ComputeGeminiUnclosedAnswers": "342", "ComputeHaikuRequests": "5,991", "ComputeStudyRecords": "413", "AQRecordedAnswers": "640", "AQUnrecordedAnswers": "1,661",
    "ClosedBookMixedFOne": "0.005", "ClosedBookMixedToolFOne": "0.240", "MemoryMixedFOne": "0.080", "MemoryMMLongBenchUnanswerableAnswered": "3",
    "MemoryHexNameMMLongBenchAnswerableNotFound": "0.875", "ChunkSizeTuningDoclingShare": r"13.8\%", "ChunkSizeHeldOutTwoDoclingLargest": "943",
    "ChunkSizeShareRangeWithRQsix": r"8.4\% to 16.4\%", "ChunkSizeOthersLargest": "458", "ChunkSizeOthersLargestWithPrefix": "478"}.items())
def test_macros_equal_the_recorded_values(built, name, value):
    assert built[name] == value


def test_note_dates_in_both_forms():
    assert artifacts.note_date("## Erratum (2026-11-25): best size") == "2026-11-25"
    assert artifacts.note_date("Note (7 Dec 2026): run 2, stopped on 27 Nov") == "2026-12-07"
    assert artifacts.note_date("1. Gold drop-rule threshold (F01).") is None


def test_deviations_table_counts_dates_and_the_corrected_budget_row():
    tables, numbers = artifacts.deviations(artifacts.Inputs(artifacts.PROJECT))
    first, later = tables["tables/deviations.tex"].split(artifacts.DEVIATIONS_CONTINUED)
    dates = [[line[:10] for line in part.splitlines() if line.startswith("2026-")] for part in (first, later)]
    assert all(part == sorted(part) for part in dates) and max(dates[0]) == "2026-11-25" < min(dates[1])
    assert sum(value for value, source in numbers.values()) == len(dates[0]) + len(dates[1])
    assert "at budgets 750 and 2,000 not run with the main analysis; run on 13 December" in first


def test_a_deviation_row_needs_its_spec_line(monkeypatch):
    monkeypatch.setattr(artifacts, "DECEMBER_ROWS", [("deviation", ["no such note (1 Dec 2026)"], "x")])
    with pytest.raises(ValueError, match="not on exactly one line"):
        artifacts.deviations(artifacts.Inputs(artifacts.PROJECT))


def test_rq5_size_choice_repeats_the_two_question_sets_of_f27():
    keys = {"scores_tuning", "p4_tuning_full", "rq5_chunker"}
    artifacts.verify(artifacts.PROJECT, keys)
    read = artifacts.Inputs(artifacts.PROJECT)
    numbers = {name: value for name, (value, source) in artifacts.rq5_size_choice(read)[1].items()}
    own, rq1 = "RQfiveBChoice", "RQfiveBChoiceRQone"
    assert (numbers[f"{own}Questions"], numbers[f"{rq1}Questions"]) == (886, 860)
    assert [numbers[f"{own}{size}"] for size in ("TwoFiveSix", "FiveTwelve")] == ["0.800", "0.803"]
    assert [numbers[f"{rq1}{size}"] for size in ("TwoFiveSix", "FiveTwelve")] == ["0.802", "0.801"]


def test_counts_and_sizes_named_in_the_text():
    read = artifacts.Inputs(artifacts.PROJECT)
    numbers = {name: value for builder in (artifacts.rq1_budgets, artifacts.rq3_controls) for name, (value, source) in builder(read)[1].items()}
    assert [numbers[f"RobBudget{budget}{part}"] for budget in ("SevenFiveZero", "TwoZeroZeroZero") for part in ("NoGo", "Computable")] == [6, 6, 7, 7]
    assert (numbers["RQthreeSweepSmallSize"], numbers["RQthreeSweepLargeSize"]) == (256, "1{,}024")


def test_primary_gold_intervals_that_exclude_zero_on_held_out_2():
    read = artifacts.Inputs(artifacts.PROJECT)
    numbers = {name: value for name, (value, source) in artifacts.rq2_caveats(read)[1].items()}
    assert [numbers[f"RQtwoHTwoPrimaryExcludeZero{budget}"] for budget in ("SevenFiveZero", "OneTwoFiveZero", "TwoZeroZeroZero")] == [2, 1, 0]
    assert numbers["RQtwoHTwoParsers"] == 2
    frame = read.csv("h2_rq2").query("corpus == 'all' and budget == 1250 and high < 0")
    assert set(frame["parser"]) == {"docling"}  # the text names Docling


def test_erratum_count_and_rq5_sizes_named_in_the_text():
    read = artifacts.Inputs(artifacts.PROJECT)
    tables, numbers = artifacts.rq3(read)
    rows = [line for line in tables["tables/rq3_erratum.tex"].splitlines() if line.startswith(("Docling &", "Pdfplumber &"))]
    assert numbers["RQthreeErratumWinners"][0] == len(rows) == 3
    assert all(row.startswith("Docling &") for row in rows)  # the text says all on Docling
    sizes = artifacts.rq5(read)[1]
    assert [sizes[f"RQfiveB{part}"][0] for part in ("LangchainRecursiveDoclingTunedSetup", "LangchainRecursivePdfplumberTunedSetup", "StartSize")] == ["D/LC-512", "P/LC-256", 512]


def test_mixed_pdfs_by_the_page_of_the_gold():
    artifacts.verify(artifacts.PROJECT, artifacts.BUILDERS[artifacts.rq6_page_types])
    numbers = {name.removeprefix("RQsixMixed"): value for name, (value, source) in artifacts.rq6_page_types(artifacts.Inputs(artifacts.PROJECT))[1].items()}
    assert [numbers[name] for name in ("PageShare", "PagesReplaced", "Pages", "GoldNotLocated")] == ["30\\%", 269, 822, 35]  # spec note (k)
    assert [numbers[f"{page}GoldContained{part}"] for page in ("ReplacedPage", "ImageFreePage") for part in ("Questions", "Documents", "Diff")] == [70, 35, "+0.310", 45, 27, "+0.105"]
    assert numbers["ImageFreePageFOneCI"].startswith("[$-$") and numbers["ReplacedPageFOneCI"].startswith("[0.")


def test_method_dates_facts_and_answer_settings():
    read = artifacts.Inputs(artifacts.PROJECT)
    numbers = {name: str(value) for builder in (artifacts.method_notes, artifacts.method_settings, artifacts.answer_settings)
               for name, (value, source) in builder(read)[1].items()}
    assert numbers.items() >= {
        "DateHTwoGoldRule": "23 November 2026", "DateHTwoScored": "24 November 2026", "DateRQsixGemini": "8 December 2026", "DateMemory": "17 December 2026",
        "DateGoldReview": "29 October 2026", "GoldReviewHeldOut": "51", "GoldReviewRows": "150", "GoldReviewLabelled": "45",
        "IndianDevelopmentRuns": "35", "IndianGeminiRuns": "3",  # spec note (kk) items 2 and 3
        "GoldRuleFitted": "50", "GoldRuleFittedHeldOut": "16", "GoldRuleMisclassified": "13", "MDEFactor": "2.8", "MDELevel": r"5\%", "MDEPower": r"80\%",
        "LangChainDefaultSize": "4,000", "GeminiOutputCap": "256", "HaikuOutputCap": "1,024", "RQsixToolAnswersAtCap": "4", "RQsixBaselineAnswersAtCap": "4",
        "RQsixGeminiFailures": "1", "ClosedBookPool": "561", "HaikuRequestsRQsix": "3,340", "HaikuRequestsRQfour": "2,051", "HaikuRequestsAgentTest": "600"}.items()
    requests = [int(numbers[f"HaikuRequests{part}"].replace(",", "")) for part in ("RQsix", "RQfour", "AgentTest")]
    assert sum(requests) == int(numbers["HaikuFirstBatch"].replace(",", "")) + int(numbers["HaikuRerunBatch"]) == 5991  # compute table


def test_word_forms_of_whole_numbers_only():
    numbers = {"None": (0, "a"), "Some": ("7", "a"), "Ten": (10, "a"), "Many": (11, "a"), "Thousands": ("1,250", "a"), "Share": (r"5\%", "a"), "Gap": ("$-$0.007", "a"), "Recall": ("0.8", "a")}
    assert artifacts.word_forms(numbers) == {"NoneWord": ("zero", "a"), "SomeWord": ("seven", "a"), "TenWord": ("ten", "a"), "ManyWord": ("11", "a"), "ThousandsWord": ("1,250", "a")}


def test_haiku_results_and_hardware_repeat_the_locked_values():
    read = artifacts.Inputs(artifacts.PROJECT)
    (haiku, answers), (hardware, measured) = artifacts.haiku_results(read), artifacts.hardware(read)
    numbers = {name: str(value) for name, (value, source) in (answers | measured).items()}
    assert numbers.items() >= {
        "RQfourHaikuHeldOutDoclingFixedTokenSizeOneZeroTwoFourFOne": "0.257", "RQfourHaikuTuningDoclingLangchainDefaultNotFound": "0.107",
        "RQfourHaikuTuningSpearmanFOne": "0.82", "RQfourHaikuHeldOutSpearmanFOne": "0.68", "RQfourHaikuTuningSpearmanAnswerContained": "0.00",
        "RQfourHaikuHeldOutLowest": "D/FT-1024", "RQfourHaikuTuningLowest": "D/LC-def", "RQfourHaikuTuningNextLowest": "D/FT-1024",
        "RQsixHaikuTopFixedTokenMMLongBenchUnanswerableNotFoundMean": "0.821", "AgentTestHaikuRunTwoScannedAnswerContained": "0.513",
        "AgentTestQuestionsPerKind": "150", "HardwareDoclingKaggleGPUPeakRAM": "8.2", "HardwarePdfplumberLaptopMedianSeconds": "1.2",
        "HardwareSemanticPeakGPU": "6.5", "HardwareLightChunkersPeakRAM": "1.5"}.items()
    assert not any(name.startswith(("RQsixHaikuTool", "RQsixHaikuBaseline")) for name in numbers)  # made by rq6
    assert haiku["tables/haiku_results.tex"].count(r"\toprule") == 3 and hardware["tables/hardware.tex"].count("Docling, Kaggle") == 2


def test_data_table_counts_every_set_and_its_licences(monkeypatch):
    read = artifacts.Inputs(artifacts.PROJECT)
    tables, numbers = artifacts.data_sets(read)
    assert {name: value for name, (value, source) in numbers.items()} == {
        "RQsixMMLongBenchQuestions": 518, "RQsixMixedQuestions": 150, "RQsixMMLongBenchUnanswerable": 231, "RQsixMMLongBenchAnswerable": 287}
    rows = [line.split(" & ") for line in tables["tables/data_sets.tex"].splitlines() if line.count(" & ") == 4][1:]
    assert sum(int(row[1]) for row in rows) == 25 + 31 + 53 + 10 + 126 + 50
    monkeypatch.setitem(artifacts.SOURCES, "MMLongBench-Doc", ("x", "CC BY 4.0", "MMLongBench-Doc"))
    with pytest.raises(ValueError, match="does not give CC BY 4.0 for MMLongBench-Doc"):
        artifacts.data_sets(read)


def test_upper_ends_of_the_rq1_gaps():
    numbers = {name: value for name, (value, source) in artifacts.seeds_and_bounds(artifacts.Inputs(artifacts.PROJECT))[1].items()}
    assert (numbers["RobBoundUpperMax"], numbers["RobSeedsUpperMax"]) == ("0.030", "0.040")
    assert numbers["RobSeedsHeldOutOneOracleMinusTuningWinnerHighRange"] == "0.107 to 0.115"


def test_benchmark_ranks_the_primary_setups_as_the_locked_records_do():
    read = artifacts.Inputs(artifacts.PROJECT)
    artifacts.verify(artifacts.PROJECT, artifacts.BUILDERS[artifacts.benchmark])
    tables, numbers = artifacts.benchmark(read)
    rows = [line.removesuffix(r" \\").split(" & ") for line in tables["tables/benchmark.tex"].splitlines() if line.startswith(("D/", "P/"))]
    assert len(rows) == 26
    tied = [sum("*" in row[column] for row in rows) for column in (1, 3, 5)]
    assert tied == [20, 15, 16]  # tuning: P4-NOINDIAN-20261114-1_p4.csv; held-out sets: the RQ1 table
    assert {name: value for name, (value, source) in numbers.items()} == {"BenchmarkTuningTied": tied[0]}
    best = [next(row[0] for row in rows if row[column] == "1") for column in (2, 4, 6)]
    assert best == ["D/LC-256", "P/M1-384", "D/M1-256"] and rows[0][:5] == ["D/LC-256", "0.802$^{*}$", "1", "0.715$^{*}$", "20"]


def test_document_counts_are_read_without_the_dataset_and_checked_where_it_is_present(tmp_path, monkeypatch):
    path = tmp_path / artifacts.INPUTS["rq6_document_counts"]
    path.parent.mkdir(parents=True)
    path.write_text('{"documents": {"Dataset": 135}}', encoding="utf-8")
    assert artifacts.rq6_documents(artifacts.Inputs(tmp_path))[1]["RQsixMMLongBenchDocsDataset"][0] == 135
    dataset = tmp_path / artifacts.INPUTS["rq6_dataset"]
    dataset.parent.mkdir(parents=True)
    dataset.write_text("another file", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    for name in artifacts.LATER_LISTS:
        (tmp_path / name).write_text(f"{'0' * 64}  {artifacts.INPUTS['rq6_dataset']}\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="checksum mismatch"):
        artifacts.rq6_documents(artifacts.Inputs(tmp_path))


def test_dense_only_bound_with_the_original_grid():
    numbers = {name: value for name, (value, source) in artifacts.robustness(artifacts.Inputs(artifacts.PROJECT))[1].items()}
    assert numbers["RobDenseOnlyHeldOutOneUpper"] == "0.055" and numbers["RobDenseOnlyOriginalGridHeldOutOneUpper"] == "0.100"  # spec: held-out dense original +0.026 [-0.036, 0.100]
    assert (numbers["RobDenseOnlyOriginalGridHeldOutOneGap"], numbers["RobDenseOnlyOriginalGridHeldOutOneGapCI"]) == ("+0.026", "[$-$0.036, 0.100]")


def test_rq4_table_shows_the_recall_of_every_setup():
    table = artifacts.rq4(artifacts.Inputs(artifacts.PROJECT))[0]["tables/rq4.tex"]
    recall = {cells[0].strip(): float(cells[1]) for cells in (line.split("&") for line in table.splitlines()) if cells[0].startswith("D/")}
    assert len(recall) == 7 and min(recall, key=recall.get) == "D/FT-1024" and recall["D/FT-1024"] == 0.551


def test_rq4_containment_correlation_of_gemini():
    tables, numbers = artifacts.rq4(artifacts.Inputs(artifacts.PROJECT))
    assert [numbers[f"RQfourSpearman{split}AnswerContained"][0] for split in ("Tuning", "HeldOut")] == ["0.50", "0.43"]
    assert "Answer contained, Gemini" in tables["tables/rq4_correlation.tex"]


def test_the_compact_table_repeats_the_primary_rows_of_the_full_rq2_table():
    tables = artifacts.rq2_held_out_2(artifacts.Inputs(artifacts.PROJECT))[0]
    full = [line.removesuffix(r" \\").split(" & ") for line in tables["tables/rq2_h2.tex"].splitlines()]
    start = next(index for index, cells in enumerate(full) if cells[0] == "Drop rule")
    compact = [line.removesuffix(r" \\").split(" & ")[1:] for line in tables["tables/rq23_compact.tex"].splitlines() if line.startswith("Recall@") and "multicolumn" not in line]
    assert compact == [list(pair) for pair in zip(full[start][3:], full[start + 1][3:])] and len(compact) == 3
