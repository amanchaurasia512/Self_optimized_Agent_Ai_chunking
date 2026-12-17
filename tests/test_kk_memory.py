"""Spec v1.2 note (kk) item 13: the memory check, on tiny temporary files. No question, answer or run file of the study
is read or written; Gemini is replaced by a fake."""
import json

import pandas as pd
import pytest

from src.agent import providers, rq6, test4_llm
from src.agent import rq6_posthoc as posthoc

HEX = "e79deb02a0c0e87511080836c5d4347b"
PDFS = {"named": "data/external/mmlongbench_doc/documents/05-03-18-political-release.pdf",
        "hex": f"data/external/mmlongbench_doc/documents/{HEX}.pdf",
        "mixed": "data/rq6/mixed/cuad_acme_corp_01_02_2003_ex_10_1_supply_agreement.pdf"}


def test_memory_prompt_is_word_for_word_the_note():
    assert posthoc.MEMORY_PROMPT.format(document_name="report_2020", question="Who signed it?") == (
        'The question is about the document named "report_2020". Answer from your own knowledge. Give only the answer, '
        "as short as possible. If you do not know, reply exactly: not found. Question: Who signed it?")


@pytest.mark.parametrize("pdf, name, group", [
    (PDFS["named"], "05-03-18-political-release", posthoc.DESCRIPTIVE),
    (PDFS["hex"], HEX, posthoc.HEX),
    (PDFS["mixed"], "cuad_acme_corp_01_02_2003_ex_10_1_supply_agreement", posthoc.DESCRIPTIVE),
    ("a.b.pdf", "a.b", posthoc.DESCRIPTIVE),
    (f"{HEX[:-1]}.pdf", HEX[:-1], posthoc.DESCRIPTIVE),  # 31 characters: not a hex name
    (f"{HEX.upper()}.pdf", HEX.upper(), posthoc.DESCRIPTIVE)])
def test_document_name_is_the_file_name_without_folder_and_extension(pdf, name, group):
    assert posthoc.document_name(pdf) == name and posthoc.name_group(pdf) == group


def closed_sample(root):
    """A closed-book sample folder S-1 with three questions: one per document of PDFS."""
    rows = [{"pdf": PDFS["named"], "question": "Q named?", "gold": "alpha", "kind": "mmlb", "answerable": "True"},
            {"pdf": PDFS["hex"], "question": "Q hex?", "gold": "Not answerable", "kind": "mmlb", "answerable": "False"},
            {"pdf": PDFS["mixed"], "question": "Q mixed?", "gold": "beta", "kind": "mixed", "answerable": ""}]
    folder = root / "closed" / "S-1"
    folder.mkdir(parents=True)
    pd.DataFrame(rows).to_csv(folder / "questions.csv", index=False)
    questions = {row["qid"]: row for row in test4_llm.read_questions(folder / "questions.csv")}
    pd.DataFrame([{"qid": key, "set": posthoc.question_set(row)} for key, row in questions.items()]).to_csv(
        folder / "sample.csv", index=False)
    return questions


def test_prepare_writes_once_and_never_rewrites(tmp_path):
    closed_sample(tmp_path)
    target = posthoc.prepare_memory("S-1", tmp_path / "memory", tmp_path / "closed")
    lines = test4_llm.read_lines(target / rq6.CONTEXTS)
    assert [line["document_name"] for line in lines] == ["05-03-18-political-release", HEX,
                                                         "cuad_acme_corp_01_02_2003_ex_10_1_supply_agreement"]
    assert all(line["context"] == "" for line in lines)
    before = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in target.iterdir()}
    posthoc.prepare_memory("S-1", tmp_path / "memory", tmp_path / "closed")  # resume: same files, untouched
    assert {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in target.iterdir()} == before
    (target / rq6.CONTEXTS).write_text("changed\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="differ"):
        posthoc.prepare_memory("S-1", tmp_path / "memory", tmp_path / "closed")
    assert (target / rq6.CONTEXTS).read_text(encoding="utf-8") == "changed\n"
    with pytest.raises(SystemExit, match="no closed-book sample"):
        posthoc.prepare_memory("S-2", tmp_path / "memory", tmp_path / "closed")


def test_memory_answers_send_the_memory_prompt_into_their_own_file(tmp_path, monkeypatch):
    questions = closed_sample(tmp_path)
    entry = {"name": "GEMINI_KEY_1", "provider": "gemini", "model": test4_llm.MODELS["gemini"]["model"], "key_secret": "GEMINI_KEY_1"}
    sent, original = [], test4_llm.answers
    monkeypatch.setattr(providers, "gemini_key_entries", lambda model: [entry])
    monkeypatch.setattr(test4_llm, "answers", lambda *args, **kwargs: original(*args, sleep=lambda seconds: None,
                                                                               clock=lambda: 0.0, **kwargs))

    def ask_entry(entry, prompt, settings):
        sent.append(prompt)
        return {"answer": "not found", "input_tokens": 1, "output_tokens": 1, "thinking_tokens": None,
                "model_version": "x", "finish_reason": "STOP"}

    monkeypatch.setattr(providers, "ask_entry", ask_entry)
    posthoc.memory_answers("S-1", tmp_path / "runs", "laptop", tmp_path / "memory", tmp_path / "closed")
    assert sent == [posthoc.MEMORY_PROMPT.format(document_name=posthoc.document_name(row["pdf"]), question=row["question"])
                    for row in questions.values()]
    assert len(test4_llm.read_lines(tmp_path / "memory" / "S-1" / posthoc.GEMINI_FILE)) == 3
    assert not (tmp_path / "closed" / "S-1" / posthoc.GEMINI_FILE).exists()  # the closed-book file is not touched
    posthoc.memory_answers("S-1", tmp_path / "runs", "laptop", tmp_path / "memory", tmp_path / "closed")
    assert len(sent) == 3  # resume: nothing asked again
    record = json.loads(next((tmp_path / "runs").glob("test_rq6_*.json")).read_text())
    assert record["stack"]["agent_mode"] == "rq6_kk_memory_gemini" and record["stack"]["answer_prompt"] == posthoc.MEMORY_PROMPT


def test_memory_answers_stop_at_a_refused_key(tmp_path, monkeypatch):
    closed_sample(tmp_path)
    entry = {"name": "GEMINI_KEY_1", "provider": "gemini", "model": test4_llm.MODELS["gemini"]["model"], "key_secret": "GEMINI_KEY_1"}
    calls, original = [], test4_llm.answers
    monkeypatch.setattr(providers, "gemini_key_entries", lambda model: [entry])
    monkeypatch.setattr(test4_llm, "answers", lambda *args, **kwargs: original(*args, sleep=lambda seconds: None,
                                                                               clock=lambda: 0.0, **kwargs))

    def refuse(*args):
        calls.append(1)
        raise providers.AuthError("gemini", 401, "UNAUTHENTICATED")

    monkeypatch.setattr(providers, "ask_entry", refuse)
    with pytest.raises(SystemExit, match="401"):
        posthoc.memory_answers("S-1", tmp_path / "runs", "laptop", tmp_path / "memory", tmp_path / "closed")
    assert calls == [1] and test4_llm.read_lines(tmp_path / "memory" / "S-1" / posthoc.GEMINI_FILE) == []


def test_set_means_split_into_all_descriptive_and_hex_names():
    frame = pd.DataFrame([
        {"qid": "a", "setup": "memory", "pdf": "x.pdf", "set": "mmlb_answerable", "name_group": posthoc.DESCRIPTIVE,
         "f1": 1.0, "answer_contained": 1.0, "not_found": 0.0, "unanswerable_not_found": None},
        {"qid": "b", "setup": "memory", "pdf": f"{HEX}.pdf", "set": "mmlb_answerable", "name_group": posthoc.HEX,
         "f1": 0.0, "answer_contained": 0.0, "not_found": 1.0, "unanswerable_not_found": None}])
    means = posthoc.set_means(frame).set_index("name_group")
    assert list(means.index) == [posthoc.ALL, posthoc.DESCRIPTIVE, posthoc.HEX]
    assert means.loc[posthoc.ALL, "questions"] == 2 and means.loc[posthoc.ALL, "not_found"] == 0.5
    assert means.loc[posthoc.HEX, "not_found"] == 1.0 and means.loc[posthoc.DESCRIPTIVE, "f1"] == 1.0


def answers_file(path, questions, answer):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps({"qid": key, "answer": answer}) + "\n" for key in questions), encoding="utf-8")


def test_memory_analyse_scores_next_to_the_other_setups_and_never_overwrites(tmp_path, monkeypatch):
    questions = closed_sample(tmp_path)
    monkeypatch.setattr(posthoc, "frozen_questions", lambda: questions)
    paths = dict(folder=tmp_path / "memory", closed=tmp_path / "closed", root=tmp_path / "rq6", out=tmp_path / "posthoc")
    with pytest.raises(SystemExit, match="3 sampled questions have no answer line"):
        posthoc.memory_analyse("S-1", tmp_path / "runs", "laptop", **paths)
    answers_file(tmp_path / "memory" / "S-1" / posthoc.GEMINI_FILE, questions, "alpha")
    answers_file(tmp_path / "closed" / "S-1" / posthoc.GEMINI_FILE, questions, "not found")
    for name in rq6.ANSWER_SETUPS:
        answers_file(tmp_path / "rq6" / name / posthoc.GEMINI_FILE, questions, "beta")
    posthoc.memory_analyse("S-1", tmp_path / "runs", "laptop", **paths)
    means = pd.read_csv(next((tmp_path / "posthoc").glob("*_memory.csv")))
    assert set(means["setup"]) == {"memory", "closed_book", "tool", "baseline"}
    hex_rows = means[means["name_group"] == posthoc.HEX]
    assert set(hex_rows["set"]) == {"mmlb_unanswerable"} and (hex_rows["documents"] == 1).all()
    named = means[(means["name_group"] == posthoc.ALL) & (means["set"] == "mmlb_answerable")].set_index("setup")
    assert named.loc["memory", "answer_contained"] == 1.0 and named.loc["closed_book", "not_found"] == 1.0
    first = sorted(path.name for path in (tmp_path / "posthoc").iterdir())
    posthoc.memory_analyse("S-1", tmp_path / "runs", "laptop", **paths)  # a second run gets a new run id
    second = sorted(path.name for path in (tmp_path / "posthoc").iterdir())
    assert len(second) == 2 * len(first) and set(first) <= set(second)
    with open(tmp_path / "memory" / "S-1" / posthoc.GEMINI_FILE, "a", encoding="utf-8") as handle:
        handle.write(json.dumps({"qid": next(iter(questions)), "answer": "again"}) + "\n")
    with pytest.raises(SystemExit, match="1 have more than one"):
        posthoc.memory_analyse("S-1", tmp_path / "runs", "laptop", **paths)


def test_write_refuses_existing_outputs_and_leaves_them_unchanged(tmp_path):
    table = pd.DataFrame([{"a": 1}])
    posthoc.write("A-TEST-1", "memory", {"memory": table}, [], {}, tmp_path / "runs", "laptop", folder=tmp_path)
    before = (tmp_path / "A-TEST-1_memory.csv").read_bytes()
    with pytest.raises(SystemExit, match="refused"):
        posthoc.write("A-TEST-1", "memory", {"memory": pd.DataFrame([{"a": 2}])}, [], {}, tmp_path / "runs", "laptop",
                      folder=tmp_path)
    assert (tmp_path / "A-TEST-1_memory.csv").read_bytes() == before
