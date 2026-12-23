"""Strict mode of paper_ieee/scripts/check_paper.py: only marked files, and each of the five checks on small texts."""
import pytest

from paper_ieee.scripts import check_paper

RULES = "```names\nRQ1\nF1\nRecall@5\nheld-out set~1\nQwen3-8B\n```\n```banned\ndelve*\nno gain\nrobust\ncross-fit*\n```\n"
BIB = "@inproceedings{docling,\n title={x}}\n@misc{gemini,\n}\n"


@pytest.fixture
def paper(tmp_path):
    """A paper folder with a rules file and a two-row ledger beside it."""
    (tmp_path / "paper/sections").mkdir(parents=True)
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/writing_rules.md").write_text(RULES, encoding="utf-8")
    (tmp_path / "docs/ledger.csv").write_text("ID,claim\nC1,a\nC6,b\n", encoding="utf-8")
    return tmp_path / "paper"


def problems(paper, body, name="results.tex", marker="% rules: strict\n"):
    """{check letter: problems} of one section file."""
    (paper / "sections" / name).write_text(marker + body, encoding="utf-8")
    checks = check_paper.strict_checks(check_paper.strict_files(paper), paper.parent / "docs", BIB)
    return {check[:2]: found for check, found in checks.items() if found}


def test_clean_text_passes(paper):
    body = "\\section{Results}\\label{sec:rq1}\n\\input{generated/a7_golden}\n\nThe gap is \\RQoneGap{}~\\cite[p.~4]{docling, gemini}, see Table~\\ref{tab:rq1}.\n% ledger: C1, C6 \n"
    assert problems(paper, body) == {}


def test_files_without_the_marker_on_line_one_are_left_alone(paper):
    body = "TODO 12 robust \\cite{none}\n"
    assert check_paper.strict_files(paper) == {}
    problems(paper, body, marker="")
    assert check_paper.strict_files(paper) == {}
    problems(paper, body, marker="\n% rules: strict\n")
    assert check_paper.strict_files(paper) == {}


@pytest.mark.parametrize("line, found", [
    ("Recall was 0.80 here.", ["0.80"]), ("RQ1 on held-out\n set~1, F1-based, Qwen3-8B. Held-out set 1", []), ("RQ10, Recall@50 and Recall@5,000 on held-out set~2.", ["10", "50", "5,000", "2"]),
    ("RQ1 gives 0.8 and M1-256.", ["0.8", "1", "256"]), ("A $k=60$ value of 1,250.", ["60", "1,250"]),
    ("Recall was 0.80 here. % num-ok", []), ("Text % 0.80 in a comment", []), ("Text 95\\% of it", ["95"]), ("5 of them % num-ok, as agreed", ["5"])])
def test_digits(paper, line, found):
    result = problems(paper, line + "\n", name="method.tex")
    assert [problem.split("[")[1].rstrip("]") for problem in result.get("S1", [])] == found
    assert set(result) <= {"S1"}


def test_line_numbers_count_from_the_top_of_the_file(paper):
    assert problems(paper, "One.\n\nTwo 7.\n", name="method.tex")["S1"] == ["method.tex:4  [7]"]


@pytest.mark.parametrize("text, count", [("We Delved into it", 1), ("no\ngain at all", 1), ("no~gain", 1), ("no detectable gain", 0), ("a robustness check", 0),
                                         ("a robust result", 1), ("cross-fitted oracle", 1), ("\\ref{robust}", 0), ("% robust", 0)])
def test_banned_phrases(paper, text, count):
    assert len(problems(paper, text + "\n", name="method.tex").get("S2", [])) == count


@pytest.mark.parametrize("text, count", [("TODO", 1), ("% TODO later", 1), ("XXX", 1), ("NEW1", 1), ("<...>", 1), ("<IDs>", 1), ("$a < b$ and $c > d$", 0), ("NEWS", 0)])
def test_placeholders(paper, text, count):
    assert len(problems(paper, text + "\n", name="method.tex").get("S3", [])) == count


def test_missing_cite_keys(paper):
    result = problems(paper, "One~\\cite{docling,nokey}. % \\cite{hidden}\n", name="method.tex")
    assert result == {"S4": ["method.tex  not in references.bib: nokey"]}


def test_ledger_ids_per_paragraph(paper):
    body = "First.\n% ledger: C1\n\nSecond.\n\n\\subsection{Heading only}\nThird.\n% ledger: C1, C9\n\\subsection{Next}\nFourth.\n"
    assert problems(paper, body)["S5"] == ["results.tex:5  paragraph without '% ledger: <IDs>'", "results.tex:7  not in docs/ledger.csv: C9",
                                           "results.tex:10  paragraph without '% ledger: <IDs>'"]
    assert [line[:17] for line in problems(paper, body, name="results_rq1.tex")["S5"] if "rq1" in line] == ["results_rq1.tex:5", "results_rq1.tex:7", "results_rq1.tex:1"]
    assert not [line for line in problems(paper, body, name="method.tex")["S5"] if line.startswith("method.tex")]


def test_a_float_or_heading_is_not_a_paragraph(paper):
    body = "\\section{Results}\n\n\\begin{table*}\nwords\n\nmore\n\\end{table*}\n\n\\input{generated/rq}\n"
    assert "S5" not in problems(paper, body)


def test_a_missing_ledger_is_reported(paper):
    (paper.parent / "docs/ledger.csv").unlink()
    assert "missing" in problems(paper, "Text.\n% ledger: C1\n")["S5"][0]


def test_only_the_abstract_of_a_marked_main_file(paper):
    (paper / "main.tex").write_text("% rules: strict\n\\documentclass[10pt]{x}\n\\begin{abstract}\nWe saw 3.\n\\end{abstract}\nTODO\n", encoding="utf-8")
    checks = check_paper.strict_checks(check_paper.strict_files(paper), paper.parent / "docs", BIB)
    assert {check[:2]: found for check, found in checks.items() if found} == {"S1": ["main.tex:4  [3]"], "S5": ["main.tex:4  paragraph without '% ledger: <IDs>'"]}


def test_the_rules_file_of_the_repository_has_its_banned_list():
    phrases = check_paper.banned_phrases((check_paper.PAPER.parent / "docs/writing_rules.md").read_text(encoding="utf-8"))
    assert {"delve*", "cross-fit*", "is worse"} <= set(phrases)


def test_the_allowed_names_of_the_repository():
    names = check_paper.allowed_names((check_paper.PAPER.parent / "docs/writing_rules.md").read_text(encoding="utf-8"))
    text = "RQ6, Hit@1, Lift@5, Recall@10, bge-m3, ViDoRe~V3 and held-out set~2; Recall@1,250, 256 tokens"
    assert check_paper.re.findall(r"\d(?:[\d,]*\d)?", check_paper.re.sub(names, "", text)) == ["1,250", "256"]


def test_anonymous_mode_keeps_only_the_true_branch():
    text = "\\newif\\ifanonymous\nA \\ifanonymous hidden\\else Aman Chaurasia\\fi, \\ifanonymous\\else github.com\\fi end."
    assert check_paper.anonymous_mode(text) == "\\newif\\ifanonymous\nA  hidden,  end."


def test_the_conference_paper_hides_the_author_and_is_strict():
    paper = check_paper.PAPERS["paper_conf"]
    texts = [path.read_text(encoding="utf-8") for path in [paper / "main.tex", *(paper / "sections").glob("*.tex")]]
    assert all(text.startswith(check_paper.STRICT + "\n") for text in texts)
    named = [bool(check_paper.re.search(check_paper.IDENTITY, check_paper.load(paper / "main.tex"))), any(check_paper.re.search(check_paper.IDENTITY, check_paper.anonymous_mode(text)) for text in texts)]
    assert named == [True, False]
