"""scripts/chunk_size_shares.py on tiny temporary files, expected values worked out by hand. No chunk, score or run file
of the study is read or written; only the text of spec note (kk) item 5 is read, to check the values copied from it."""
import hashlib
import json
import re

import pandas as pd
import pytest

from scripts import chunk_size_shares as shares
from src.common import manifest


def chunk_file(path, counts):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"chunks": [{"text": "SECRET", "token_count": tokens, "prefix_token_count": prefix}
                                           for tokens, prefix in counts]}), encoding="utf-8")
    return path


def note_table():
    """A table that agrees with every number of the note."""
    rows = [{"set": name, "parser": parser, "setting": shares.LANGCHAIN, "documents": documents, "chunks": chunks,
             "above_256": above, "share_above_256": above / chunks, "largest_chunk": largest, "largest_with_prefix": largest}
            for (name, parser), (documents, above, chunks, share, largest) in shares.NOTE.items()]
    table = pd.DataFrame(rows + [
        {"set": "tuning", "parser": "docling", "setting": "method1_tree_T256_noprefix", "largest_chunk": 458, "largest_with_prefix": 458},
        {"set": "tuning", "parser": "docling", "setting": shares.PREFIX, "largest_chunk": 458, "largest_with_prefix": 478},
        {"set": "tuning", "parser": "docling", "setting": shares.SUPERSEDED, "largest_chunk": 458, "largest_with_prefix": 1345}])
    second = (table["set"] == "held-out 2") & (table["parser"] == "docling")
    table.loc[second, "largest_document"] = "vidore_hr_posting_of_workers_ke0224850enn"
    table.loc[second, "next_largest_chunk"] = 602
    table.loc[second, "next_largest_document"] = "vidore_industrial_to_00_5_15"
    table.loc[table["set"] == "held-out 1", "split_labels"] = "held_out 10; held_out_c 7; held_out_ood 3"
    table.loc[table["set"] == "tuning", "documents_not_scored"] = 5
    return table


def test_size_row_counts_strictly_above_256_and_keeps_no_text(tmp_path):
    row = shares.size_row({"a": chunk_file(tmp_path / "a.json", [(256, 0), (257, 0), (400, 0)]),
                           "b": chunk_file(tmp_path / "b.json", [(250, 10), (300, 5)])})
    assert (row["documents"], row["chunks"], row["above_256"], row["share_above_256"]) == (2, 5, 3, 0.6)
    assert (row["largest_chunk"], row["largest_document"], row["next_largest_chunk"], row["next_largest_document"]) == (400, "a", 300, "b")
    assert (row["above_256_with_prefix"], row["share_above_256_with_prefix"], row["largest_with_prefix"]) == (4, 0.8, 400)
    assert "SECRET" not in str(row)


def test_scored_files_take_the_documents_of_each_parser_and_setting(tmp_path):
    scores = pd.DataFrame([("docling", "s256", "d1"), ("docling", "s256", "d1"), ("pdfplumber", "s256", "d1"),
                           ("pdfplumber", "s256", "d2"), ("docling", "other", "d3")], columns=["parser", "setting", "doc_id"])
    files = shares.scored_files(scores, ["s256"], tmp_path)
    assert {key: list(docs) for key, docs in files.items()} == {("docling", "s256"): ["d1"], ("pdfplumber", "s256"): ["d1", "d2"]}
    assert files[("docling", "s256")]["d1"] == tmp_path / "docling" / "s256" / "d1.json"


def test_rq6_files_use_the_routed_parser_and_count_identical_pdfs_once(tmp_path):
    for name, content, parser in (("a", b"1", "docling"), ("copy", b"1", "docling"), ("m", b"2", "pdfplumber")):
        (tmp_path / f"{name}.pdf").write_bytes(content)
        (tmp_path / "cache" / hashlib.sha256(content).hexdigest() / f"{parser}_{shares.LANGCHAIN}").mkdir(parents=True, exist_ok=True)
    questions = pd.DataFrame({"pdf": ["a.pdf", "a.pdf", "copy.pdf", "m.pdf"], "kind": ["mmlb", "mmlb", "mmlb", "mixed"]})
    files = shares.rq6_files(questions, tmp_path / "cache", tmp_path)
    assert {key: list(docs) for key, docs in files.items()} == {("mmlb", "docling"): ["a.pdf"], ("mixed", "pdfplumber"): ["m.pdf"]}
    (tmp_path / "x.pdf").write_bytes(b"3")
    with pytest.raises(SystemExit, match="one routed parser"):
        shares.rq6_files(pd.DataFrame({"pdf": ["x.pdf"], "kind": ["mmlb"]}), tmp_path / "cache", tmp_path)


def test_split_columns_and_summary(tmp_path):
    split = pd.DataFrame({"doc_id": ["a", "b", "c", "z"], "split": ["held_out", "held_out", "held_out_c", "tuning"]})
    assert shares.split_columns({"a", "c"}, split) == {"split_labels": "held_out 1; held_out_c 1", "documents_not_scored": 1}
    path = chunk_file(tmp_path / "a.json", [(300, 0)])
    table = shares.summary({"tuning": {("docling", "s"): {"z": path}}}, {("mixed", "docling"): {"m.pdf": path}}, split)
    assert table[["set", "setting", "chunks"]].values.tolist() == [["tuning", "s", 1], ["RQ6 mixed", shares.LANGCHAIN, 1]]


def test_an_unlocked_or_changed_input_stops_the_run(tmp_path):
    path = chunk_file(tmp_path / "a.json", [(1, 0)])
    (tmp_path / "paper_checksums_v9.txt").write_text(f"# note\n{manifest.file_sha256(path)}  {path}\n", encoding="utf-8")
    locked = shares.locked_hashes(tmp_path)
    shares.check_locked([path], locked)
    chunk_file(path, [(2, 0)])
    with pytest.raises(SystemExit, match="nothing written"):
        shares.check_locked([path], locked)


def test_write_never_overwrites(tmp_path, monkeypatch):
    monkeypatch.setattr(manifest, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(shares, "OUTPUT", tmp_path / "out")
    logger, table = shares.CostLogger(), pd.DataFrame({"setting": ["s"]})
    first, output, record = shares.write(table, [], logger, "test")
    second = shares.write(table, [], logger, "test")[0]
    assert first != second and output.exists()
    assert json.loads(record.read_text(encoding="utf-8"))["output_sha256"][str(output)] == manifest.file_sha256(output)
    monkeypatch.setattr(shares, "new_run_id", lambda phase, source: first)
    before = output.read_bytes()
    with pytest.raises(FileExistsError):
        shares.write(table, [], logger, "test")
    assert output.read_bytes() == before


def test_the_git_state_is_read_before_the_csv_is_written(tmp_path, monkeypatch):
    """The new CSV is a tracked path, so reading git after writing it would mark every run as uncommitted."""
    monkeypatch.setattr(manifest, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(shares, "OUTPUT", tmp_path / "out")
    monkeypatch.setattr(shares, "code_version", lambda: {"commit": "c", "uncommitted_changes": any(tmp_path.rglob("*.csv"))})
    record = shares.write(pd.DataFrame({"setting": ["s"]}), [], shares.CostLogger(), "test")[2]
    assert json.loads(record.read_text(encoding="utf-8"))["code"] == {"commit": "c", "uncommitted_changes": False}


def test_held_out_files_need_final(monkeypatch):
    monkeypatch.setattr("sys.argv", ["chunk_size_shares"])
    with pytest.raises(SystemExit, match="--final"):
        shares.main()


def test_compare_passes_on_the_note_values_and_reports_a_difference(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(shares, "OUTPUT", tmp_path)
    table = note_table()
    table.to_csv(tmp_path / "same.csv", index=False)
    with pytest.raises(SystemExit) as stop:
        shares.compare("same")
    printed = capsys.readouterr().out
    assert not stop.value.code and "DIFF" not in printed and "prefix_v11: largest with heading prefix counted 1345" in printed
    table.loc[0, "chunks"] += 1
    table.to_csv(tmp_path / "changed.csv", index=False)
    with pytest.raises(SystemExit) as stop:
        shares.compare("changed")
    assert stop.value.code and "DIFF  tuning / docling: chunks: note 3189 | file 3190" in capsys.readouterr().out


def test_every_result_number_of_the_note_is_compared():
    spec = (manifest.PROJECT_ROOT / "spec" / "spec_v1.2.md").read_text(encoding="utf-8")
    item = re.search(r"(?m)^5\. (Note \(gg\) item 2 corrected.*)$", spec)[1]
    item = re.sub(r"\b[PA]\d?-[\w-]+|\(gg\)(?:'s)?(?: item \d)?|held-out \d|vidore_\w+|RQ\d|\(F\d+\)|T256", " ", item)
    numbers = {float(number.replace(",", "")) for number in re.findall(r"(?<![\w.])\d[\d,]*(?:\.\d+)?", re.sub(r",(?!\d{3})", " ", item))}
    compared = {float(number) for what, expected, actual in shares.note_checks(note_table())
                if not re.search("vidore|method1", str(expected)) for number in re.findall(r"\d+(?:\.\d+)?", str(expected))}
    assert numbers - compared == {256, 750, 465}  # the target, the budget (checked as 'fits'), the withdrawn value
    assert all(f"{value:,}" in item for values in shares.NOTE.values() for value in values)
