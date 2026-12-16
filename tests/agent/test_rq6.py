"""RQ6 test (spec v1.2, "RQ6 test, agent run 3" and its 7 Dec clarification): read spans with pages, the image-only
page builder, the CUAD draw without the agent test 4 picks, output hashes in run records and the evidence-page hit.
No model, no network: fake vectors (conftest), a hand-written PDF, tiny tables."""
import hashlib
import json

import numpy as np
import pandas as pd
import pdfplumber
import pytest

from scripts.aq_run import contained
from scripts.p1_cuad_download import doc_id_for
from src.agent import haiku, index, providers, rq6, test4_llm
from src.common import manifest


# ---------- read spans from retrieve ----------

def three_pages(words=600):
    """Text of three pages (one word repeated per page), its page list and one chunk per page."""
    texts = [" ".join([word] * words) for word in ("alpha", "beta", "gamma")]
    starts = [sum(len(text) + 1 for text in texts[:number]) for number in range(len(texts))]
    pages = [{"page": number, "start_char": start, "end_char": start + len(text)}
             for number, (start, text) in enumerate(zip(starts, texts), start=1)]
    chunks = [{"start": page["start_char"], "end": page["end_char"], "tokens": words, "prefix_tokens": 0,
               "index_text": text} for page, text in zip(pages, texts)]
    return "\n".join(texts), pages, chunks


def test_read_spans_carry_pages_and_a_partly_read_last_chunk(fake_embedding):
    text, pages, chunks = three_pages()
    vectors = fake_embedding([chunk["index_text"] for chunk in chunks])
    context, used, read, spans = index.retrieve("alpha", fake_embedding(["alpha"])[0], chunks, vectors, text, 750, pages)
    assert used == 750 and len(spans) == 2 and len(read) == 2
    first, last = (chunks[position] for position in read)
    assert (spans[0]["start"], spans[0]["end"]) == (first["start"], first["end"])
    assert spans[1]["start"] == last["start"] and spans[1]["end"] < last["end"]  # the last chunk is cut at the budget
    for span, position in zip(spans, read):
        assert span["pages"] == [position + 1]
    assert context == "\n\n".join(text[span["start"]:span["end"]] for span in spans)


def test_retrieve_without_pages_keeps_its_first_three_values(fake_embedding):
    text, pages, chunks = three_pages()
    vectors, question = fake_embedding([chunk["index_text"] for chunk in chunks]), fake_embedding(["beta"])[0]
    with_pages = index.retrieve("beta", question, chunks, vectors, text, 750, pages)
    without = index.retrieve("beta", question, chunks, vectors, text, 750)
    assert with_pages[:3] == without[:3]
    assert all(span["pages"] == [] for span in without[3])


def test_empty_index_gives_an_empty_context_and_saves_zero_rows(tmp_path, fake_embedding):
    """Clarification (y): a PDF without a text layer read by pdfplumber only has no chunks; its index saves vectors of
    shape (0, dimension) and retrieval gives an empty context instead of crashing. An index saved with shape (0,)
    before the fix (the Kaggle run) loads the same way."""
    def no_texts(texts):
        raise AssertionError("the embedder is never called without texts")
    folder = tmp_path / "index"
    index.save_index(folder, {"text": "", "pages": []}, {"chunks": []}, {"parser": "pdfplumber"}, no_texts)
    dimension = index.EMBEDDER["dimension"]
    assert np.load(folder / "chunks.npy").shape == (0, dimension)
    vectors = index.chunk_vectors(folder, [])
    assert vectors.shape == (0, dimension)
    assert index.retrieve("What term?", fake_embedding(["What term?"])[0], [], vectors, "", 1250, []) == ("", 0, [], [])
    np.save(folder / "chunks.npy", np.zeros(0, dtype=np.float32))  # as the Kaggle run saved it
    assert index.chunk_vectors(folder, []).shape == (0, dimension)
    assert not contained("", "five years")  # by its definition: gold not contained in an empty context


# ---------- image-only pages ----------

def text_pdf(path, texts):
    """A minimal PDF with one line of Helvetica text per page."""
    objects, kids = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"], []
    for text in texts:
        stream = f"BT /F1 24 Tf 72 700 Td ({text}) Tj ET"
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> "
                       f"/Contents {len(objects)} 0 R >>")
        kids.append(f"{len(objects)} 0 R")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(texts)} >>"
    body, offsets = b"%PDF-1.4\n", []
    for number, content in enumerate(objects, start=1):
        offsets.append(len(body))
        body += f"{number} 0 obj\n{content}\nendobj\n".encode()
    table = "".join(f"{offset:010d} 00000 n \n" for offset in offsets)
    body += (f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n{table}trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
             f"startxref\n{len(body)}\n%%EOF\n").encode()
    path.write_bytes(body)
    return path


@pytest.mark.parametrize("page_count, replaced", [(1, 1), (3, 1), (4, 2), (10, 3), (11, 4)])
def test_pages_to_replace_rounds_up_and_keeps_at_least_one(page_count, replaced):
    pages = rq6.pages_to_replace(page_count)
    assert len(pages) == replaced and pages == sorted(set(pages)) and 1 <= pages[0] and pages[-1] <= page_count


@pytest.mark.parametrize("page_count, frozen", [(24, [2, 9, 10, 13, 14, 17, 19, 23]), (6, [1, 5]),
                                                (14, [1, 6, 7, 8, 9])])
def test_pages_to_replace_gives_the_frozen_pages(page_count, frozen):
    """Literal replaced pages of three mixed contracts as docs/rq6_manifest.json froze them (alamogordo 24 pages,
    arconic 6, banuestra 14): a changed seed or draw fails here."""
    assert rq6.pages_to_replace(page_count) == frozen


def test_replaced_pages_have_no_characters(tmp_path):
    source = text_pdf(tmp_path / "source.pdf", [f"Clause {number} of the agreement" for number in range(1, 5)])
    assert all(rq6.characters_per_page(source))
    replaced = rq6.pages_to_replace(4)
    rq6.replace_with_images(source, tmp_path / "mixed.pdf", replaced, dpi=50)
    characters = rq6.characters_per_page(tmp_path / "mixed.pdf")
    assert len(characters) == 4
    assert [number for number, count in enumerate(characters, start=1) if not count] == replaced
    with pdfplumber.open(tmp_path / "mixed.pdf") as pdf:
        kept = next(number for number in range(1, 5) if number not in replaced)
        assert f"Clause {kept}" in pdf.pages[kept - 1].extract_text()


# ---------- CUAD draw ----------

def test_cuad_draw_leaves_out_the_agent_test_4_picks():
    categories = {"A": 3, "B": 3, "C": 3, "D": 3, "E": 2, "F": 3}
    usable = pd.DataFrame([{"contract": title, "category": f"category{number}"}
                           for title, count in categories.items() for number in range(count)])
    path_counts = {title: 1 for title in categories} | {"F": 2}
    arguments = (usable, {"A"}, {doc_id_for("B")})
    assert list(rq6.cuad_eligible(*arguments, set(), path_counts)["contract"]) == ["C", "D"]
    assert list(rq6.cuad_eligible(*arguments, {doc_id_for("C")}, path_counts)["contract"]) == ["D"]


def test_cuad_pool_leaves_out_byte_identical_contracts():
    eligible = pd.DataFrame({"contract": ["C", "D", "E"], "questions": [3, 3, 3]})
    hash_of = {"C": "hash-c", "D": "hash-used", "E": "hash-e"}
    assert list(rq6.without_used_hashes(eligible, hash_of, {"hash-used", "other"})["contract"]) == ["C", "E"]
    assert list(rq6.without_used_hashes(eligible, hash_of, set())["contract"]) == ["C", "D", "E"]


def test_draw_contracts_gives_the_seeded_draw():
    """Literal: seed 42 draws c8, c1, c5 from ten contracts in name order; a changed seed or draw fails here."""
    pool = pd.DataFrame({"contract": [f"c{number}" for number in reversed(range(10))], "questions": 3})
    assert list(rq6.draw_contracts(pool, 3)["contract"]) == ["c8", "c1", "c5"]


# ---------- run records ----------

def test_records_hash_every_output(tmp_path):
    output, missing = tmp_path / "contexts.jsonl", tmp_path / "never_written.csv"
    output.write_text("abc", encoding="utf-8")
    record = manifest.build_manifest("A-TEST-20261207-1", rq6.SPEC, {"agent_mode": "rq6_contexts"}, [], [output, missing],
                                     {}, "laptop")
    # the SHA-256 of "abc" (FIPS 180-2 test vector), not recomputed by the code under test
    assert record["output_sha256"] == {
        manifest.project_path(output): "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        manifest.project_path(missing): None}
    assert record["outputs"] == [manifest.project_path(output), manifest.project_path(missing)]


def test_trial_records_go_to_the_tests_dir(test_runs_dir, tmp_path):
    record = {"run_id": "A-TEST-20261207-1"}
    path = rq6.write_record(record, tmp_path / "tests")
    assert path == tmp_path / "tests" / "test_rq6_A-TEST-20261207-1.json" and not list(test_runs_dir.iterdir())
    assert rq6.write_record(record, test_runs_dir) == test_runs_dir / "A-TEST-20261207-1.json"
    assert rq6.place(2, "anything") == (rq6.TRIAL, test_runs_dir / "tests")
    assert rq6.TRIAL.name == "trial3"


def question(qid, pdf, kind, answerable="", page_hit="", word="", replaced="", gold_pages=""):
    return {"qid": qid, "pdf": pdf, "kind": kind, "answerable": answerable, "page_hit_eligible": page_hit,
            "word_for_word_eligible": word, "on_replaced_page": replaced, "gold_pages": gold_pages}


def test_trial_covers_every_measure():
    frame = pd.DataFrame([
        question("m1", "a.pdf", "mmlb", "True", "True", "False"),
        question("m2", "a.pdf", "mmlb", "True", "False", "False"),
        question("m3", "b.pdf", "mmlb", "True", "True", "True"),
        question("m4", "c.pdf", "mmlb", "False", "False", "False"),
        question("m5", "b.pdf", "mmlb", "False", "False", "False"),
        question("x1", "d.pdf", "mixed", replaced="False", gold_pages="[]"),
        question("x2", "d.pdf", "mixed", replaced="True", gold_pages="[2]"),
        question("x3", "e.pdf", "mixed", replaced="False", gold_pages="[1]"),
        question("x4", "e.pdf", "mixed", replaced="False", gold_pages="[3]")])
    trial = rq6.trial_questions(frame, 2)
    assert list(trial["qid"]) == ["m1", "m3", "m5", "x2", "x3"]  # m5 from a picked document rather than c.pdf
    for kind, cases in rq6.TRIAL_COVERAGE.items():
        rows = trial[trial["kind"] == kind].to_dict("records")
        assert all(any(case(row) for row in rows) for case in cases.values())
    assert list(rq6.trial_questions(frame, 4)["qid"]) == ["m1", "m2", "m3", "m5", "x1", "x2", "x3", "x4"]
    assert rq6.trial_questions(frame, 2).equals(trial)  # deterministic


def test_bootstrap_p_matches_the_main_study_and_its_display_rule():
    resamples = rq6.RESAMPLES
    all_positive = np.full(resamples, 0.2)
    assert rq6.bootstrap_p(all_positive) == 0.0
    assert rq6.p_text(0.0) == "< 0.01" and rq6.p_text(0.0, comparisons=10) == "< 0.01"
    assert rq6.p_text(0.0, comparisons=10, resamples=200) == "< 0.10"
    mixed = np.r_[np.full(10, -0.1), np.full(resamples - 10, 0.1)]
    assert rq6.bootstrap_p(mixed) == pytest.approx(2 * 10 / resamples)
    assert rq6.p_text(rq6.bootstrap_p(mixed)) == "0.0100"
    assert rq6.bootstrap_p(np.zeros(resamples)) == 1.0


def test_holm_uses_the_unrounded_p():
    frame = pd.DataFrame([{"pdf": pdf, "qid": f"{pdf}{number}", "setup": setup, "hit": value}
                          for pdf in "abcdef" for number in range(2) for setup, value in zip(rq6.ANSWER_SETUPS, (1, 0))])
    results = [{"measure": "hit", **rq6.paired_bootstrap(frame, "hit")}, {"measure": "absent"},
               {"measure": "other", "p": 0.2}]
    tested = rq6.holm_adjust(results)
    assert [result["measure"] for result in tested] == ["hit", "other"]
    assert tested[0]["p"] == 0.0 and tested[0]["holm_p"] == 0.0  # no resample crosses zero
    assert tested[0]["p_shown"] == "< 0.01" and tested[0]["holm_p_shown"] == "< 0.01"
    assert tested[1]["holm_p"] == pytest.approx(0.2) and "holm_p" not in results[1]


# ---------- MMLongBench filter and measures ----------

def test_mmlongbench_filter():
    frame = pd.DataFrame([
        {"doc_id": "kept.pdf", "answer": "42", "sources": ["Pure-text (Plain-text)"], "pages": [3]},
        {"doc_id": "kept.pdf", "answer": "x", "sources": ["Table", "Pure-text (Plain-text)"], "pages": [0]},
        {"doc_id": "kept.pdf", "answer": "y", "sources": ["Generalized-text (Layout)"], "pages": [2]},
        {"doc_id": "kept.pdf", "answer": "z", "sources": ["Chart"], "pages": [2]},
        {"doc_id": "kept.pdf", "answer": "w", "sources": [], "pages": []},
        {"doc_id": "kept.pdf", "answer": "Not answerable", "sources": [], "pages": []},
        {"doc_id": "nova_y70.pdf", "answer": "1", "sources": ["Table"], "pages": [1]},
        {"doc_id": rq6.FAILED_DOWNLOADS[1], "answer": "1", "sources": ["Table"], "pages": [1]}])
    kept = rq6.keep_mmlb(frame)
    assert list(kept["answer"]) == ["42", "x", "Not answerable"]
    assert list(kept["answerable"]) == [True, True, False]
    assert list(kept["page_hit"]) == [True, False, False]  # page [0] left out of the evidence-page hit only


def test_evidence_page_hit():
    spans = [{"start": 0, "end": 10, "pages": [2]}, {"start": 50, "end": 60, "pages": [3, 4]}]
    assert rq6.evidence_page_hit(spans, [4])
    assert rq6.evidence_page_hit(spans, [1, 2])
    assert not rq6.evidence_page_hit(spans, [1, 5])
    assert not rq6.evidence_page_hit([], [1])


def test_word_for_word_normalises_case_and_whitespace():
    assert rq6.word_for_word("Las  Vegas,\nNevada", "held in las vegas, nevada in 2019")
    assert not rq6.word_for_word("Las Vegas Nevada", "held in las vegas, nevada")


def test_answer_pages_locates_gold_in_the_original():
    texts = ["Term: five  years", "Governing law: New York", "Notices in WRITING"]
    starts = [sum(len(text) + 1 for text in texts[:number]) for number in range(3)]
    document = {"text": "\n".join(texts), "pages": [{"page": number, "start_char": start, "end_char": start + len(text)}
                                                    for number, (start, text) in enumerate(zip(starts, texts), start=1)]}
    assert rq6.answer_pages("five years", document) == [1]
    assert rq6.answer_pages("Arbitration | notices in writing", document) == [3]
    assert rq6.answer_pages("Delaware", document) == []


def test_paired_bootstrap_on_a_tiny_table():
    frame = pd.DataFrame([{"pdf": pdf, "qid": f"{pdf}{number}", "setup": setup, "hit": value}
                          for pdf, values in (("a", (1, 0)), ("b", (1, 1)), ("c", (0, 0)))
                          for number in range(2) for setup, value in zip(rq6.ANSWER_SETUPS, values)])
    result = rq6.paired_bootstrap(frame, "hit")
    assert result["documents"] == 3 and result["questions"] == 6
    assert result["difference"] == pytest.approx(1 / 3, abs=1e-4)
    assert rq6.paired_bootstrap(frame, "absent") is None
    assert json.dumps(result)


def test_stopped_at_cap_counts_gemini_max_tokens(tmp_path):
    file = rq6.MODELS["gemini"]["file"]
    (tmp_path / "tool").mkdir()
    (tmp_path / "tool" / file).write_text("".join(json.dumps(line) + "\n" for line in [
        {"qid": "q1", "answer": "cut", "finish_reason": "MAX_TOKENS"}, {"qid": "q2", "answer": "five", "finish_reason": "STOP"},
        {"qid": "q3", "answer": "old line"}, {"qid": "q4", "failure": "rate limit"}]), encoding="utf-8")
    assert rq6.stopped_at_cap(tmp_path) == {"tool": {"answered": 3, "max_tokens": 1, "no_finish_reason": 1},
                                            "baseline": {"answered": 0, "max_tokens": 0, "no_finish_reason": 0}}


# ---------- amendment (w): completeness, Holm family, run ids, half-written lines, resume and stop ----------

def write_jsonl(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    return path


def mmlb_question(number):
    return {"pdf": f"doc{number % 2}.pdf", "question": f"Question {number}?", "gold": "five years", "kind": "mmlb",
            "doc_id": f"doc{number % 2}.pdf", "domain": "Report", "answerable": "True", "page_hit_eligible": "True",
            "word_for_word_eligible": "True", "evidence_pages": "[1]", "on_replaced_page": "", "gold_pages": ""}


def rq6_inputs(tmp_path, monkeypatch, questions, skip_context=None):
    """A data root with a context per question in every setup (except skip_context = (setup, qid)) and a Gemini
    answer per context in setups 1 and 2; place and questions_file point at it."""
    root, records = tmp_path / "rq6", tmp_path / "records"
    path = tmp_path / "questions.csv"
    pd.DataFrame(questions).to_csv(path, index=False)
    rows = rq6.read_questions(path)
    for name in rq6.SETUPS:
        lines = [{"qid": row["qid"], "pdf": row["pdf"], "kind": row["kind"], "question": row["question"],
                  "gold": row["gold"], "setup": name, "parser": "pdfplumber", "context": "term of five years",
                  "tokens_read": 10, "read_spans": [{"start": 0, "end": 10, "pages": [1]}]}
                 for row in rows if (name, row["qid"]) != skip_context]
        write_jsonl(root / name / rq6.CONTEXTS, lines)
        if name in rq6.ANSWER_SETUPS:
            write_jsonl(root / name / rq6.MODELS["gemini"]["file"],
                        [{"qid": line["qid"], "answer": "five years" if name == "tool" else "Not found"} for line in lines])
    monkeypatch.setattr(rq6, "place", lambda limit, records_dir: (root, records))
    monkeypatch.setattr(rq6, "questions_file", lambda limit=None: path)
    monkeypatch.setattr(rq6, "EXPECTED_QUESTIONS", len(rows))
    return root, records, rows


def test_incomplete_names_missing_and_twice_saved_lines(tmp_path):
    write_jsonl(tmp_path / "tool" / rq6.CONTEXTS, [{"qid": "a", "context": "x"}, {"qid": "b", "failure": "error"},
                                                  {"qid": "b", "failure": "error"}])
    write_jsonl(tmp_path / "tool" / "answers.jsonl", [])
    problems = rq6.incomplete(tmp_path, ["a", "b", "c"], ("tool",), "answers.jsonl", ("tool",))
    assert problems == {"tool contexts": "1 missing, 1 saved twice", "tool answers": "1 missing"}
    write_jsonl(tmp_path / "tool" / rq6.CONTEXTS, [{"qid": "a", "context": "x"}, {"qid": "b", "failure": "error"}])
    write_jsonl(tmp_path / "tool" / "answers.jsonl", [{"qid": "a", "failure": "rate limit"}])
    assert rq6.incomplete(tmp_path, ["a", "b"], ("tool",), "answers.jsonl", ("tool",)) == {}  # failures count as saved


def test_analyse_refuses_incomplete_input_and_writes_nothing(tmp_path, monkeypatch):
    questions = [mmlb_question(number) for number in range(4)]
    skipped = test4_llm.qid(questions[0]["pdf"], questions[0]["question"])
    root, records, rows = rq6_inputs(tmp_path, monkeypatch, questions, skip_context=("top_fixed_token", skipped))
    with pytest.raises(SystemExit, match="analyse refused, inputs incomplete .*top_fixed_token contexts: 1 missing"):
        rq6.analyse(records, "laptop")
    with pytest.raises(SystemExit, match="measures refused"):
        rq6.measures(records, "laptop")
    assert not list(root.glob("*analysis*")) and not list(root.glob("*measures*")) and not records.exists()


def test_analyse_refuses_a_holm_family_short_of_ten(tmp_path, monkeypatch):
    root, records, rows = rq6_inputs(tmp_path, monkeypatch, [mmlb_question(number) for number in range(4)])
    with pytest.raises(SystemExit, match="Holm needs all 10 comparisons.*mixed gold_contained"):
        rq6.analyse(records, "laptop")  # no mixed-CUAD question: 3 of the 10 have no pairs
    assert not list(root.glob("*analysis*"))


def test_run_ids_carry_the_machine(tmp_path, monkeypatch):
    monkeypatch.setattr(test4_llm, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(test4_llm, "RUN_ID_ROOTS", ())
    (tmp_path / "runs").mkdir(exist_ok=True)
    assert test4_llm.session_id(tmp_path / "runs", "kaggle-gpu-t4x2").startswith("A-KAGGLE-")
    assert test4_llm.session_id(tmp_path / "runs", "laptop").startswith("A-LOCAL-")
    assert test4_llm.session_id(tmp_path / "tests", "kaggle-gpu-t4x2").startswith("A-KAGGLETEST-")
    assert test4_llm.session_id(tmp_path / "tests", "laptop").startswith("A-TEST-")
    day = test4_llm.session_id(tmp_path / "runs", "laptop").rsplit("-", 1)[0].removeprefix("A-LOCAL-")
    (tmp_path / "runs" / f"A-KAGGLE-{day}-1.json").write_text("{}", encoding="utf-8")
    assert test4_llm.session_id(tmp_path / "runs", "laptop") == f"A-LOCAL-{day}-1"  # numbered per machine
    assert test4_llm.session_id(tmp_path / "runs", "kaggle-gpu-t4x2") == f"A-KAGGLE-{day}-2"


def test_a_half_written_last_line_is_cut_kept_and_reported(tmp_path):
    path = tmp_path / "answers.jsonl"
    path.write_bytes(b'{"qid": "a"}\n{"qid": "b"}\n{"qid": "c", "ans')
    dropped = test4_llm.drop_partial_line(path)
    assert path.read_bytes() == b'{"qid": "a"}\n{"qid": "b"}\n'
    assert (tmp_path / "answers.jsonl.dropped").read_bytes() == b'{"qid": "c", "ans\n'
    assert dropped["bytes"] == 17 and len(dropped["sha256"]) == 64
    assert test4_llm.drop_partial_line(path) is None and test4_llm.drop_partial_line(tmp_path / "absent.jsonl") is None


def gemini_session(tmp_path, monkeypatch, outcomes, records):
    """test4_llm.answers over four questions with one key entry whose calls give the listed outcomes in order; during
    each call the session's run record must already exist with status running."""
    spec = test4_llm.MODELS["gemini"]
    entry = {"name": "GEMINI_KEY_1", "provider": "gemini", "model": spec["model"], "key_secret": "GEMINI_KEY_1"}
    asked = []

    def ask_entry(entry, prompt, settings):
        newest = max(records.glob("test_at4llm_*.json"), key=lambda path: path.stat().st_mtime)
        assert json.loads(newest.read_text())["stack"]["status"] == "running"
        asked.append(prompt.split("Question: ")[-1].split("\n")[0])
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return {"answer": outcome, "input_tokens": 5, "output_tokens": 1, "thinking_tokens": None, "model_version": "x",
                "finish_reason": "STOP"}

    monkeypatch.setattr(test4_llm.providers, "ask_entry", ask_entry)
    test4_llm.answers("gemini", tmp_path / "questions.csv", tmp_path / "tool", records, "laptop",
                      sleep=lambda seconds: None, clock=lambda: 0.0, gemini_entries=[entry])
    return asked


def test_answers_resume_skips_saved_and_failed_qids_and_a_stop_exits_non_zero(tmp_path, monkeypatch):
    questions = [{"pdf": "a.pdf", "question": f"Q{number}?", "gold": "g", "kind": "mixed"} for number in range(4)]
    pd.DataFrame(questions).to_csv(tmp_path / "questions.csv", index=False)
    qids = [row["qid"] for row in rq6.read_questions(tmp_path / "questions.csv")]
    write_jsonl(tmp_path / "tool" / rq6.CONTEXTS, [{"qid": key, "pdf": "a.pdf", "kind": "mixed", "question": f"Q{number}",
                                                   "context": "c"} for number, key in enumerate(qids)])
    answers = tmp_path / "tool" / rq6.MODELS["gemini"]["file"]
    answers.write_bytes((json.dumps({"qid": qids[0], "answer": "zero"}) + "\n" + json.dumps({"qid": qids[1], "failure": "x"})
                         + "\n" + '{"qid": "' + qids[2]).encode())  # q0 answered, q1 failed, q2 half-written
    records = tmp_path / "records"
    with pytest.raises(SystemExit) as stop:
        gemini_session(tmp_path, monkeypatch, ["two", providers.RateLimit("daily")], records)
    assert stop.value.code != 0 and "stopped" in str(stop.value.code)
    first = json.loads(next(records.glob("test_at4llm_*.json")).read_text())
    assert first["stack"]["status"] == "stopped" and first["stack"]["qids_done"] == [qids[2]]
    assert first["stack"]["dropped_partial_line"]["bytes"] == len('{"qid": "') + 12
    assert first["output_sha256"][manifest.project_path(answers)] == manifest.file_sha256(answers)
    asked = gemini_session(tmp_path, monkeypatch, ["three"], records)  # resume: only q3 is asked
    assert asked == ["Q3"]
    second = max(records.glob("test_at4llm_*.json"), key=lambda path: path.stat().st_mtime)
    second = json.loads(second.read_text())
    assert second["stack"]["status"] == "finished" and second["stack"]["continues"] == first["run_id"]
    lines = test4_llm.read_lines(answers)
    assert [line["qid"] for line in lines] == [qids[0], qids[1], qids[2], qids[3]]  # each qid once



def test_a_refused_key_stops_at_the_first_call_with_no_retry_and_no_saved_line(tmp_path, monkeypatch):
    """Note (hh): 401/403 stops the session at once (non-zero exit, record stopped); nothing is written for the qid."""
    questions = [{"pdf": "a.pdf", "question": f"Q{number}?", "gold": "g", "kind": "mixed"} for number in range(3)]
    pd.DataFrame(questions).to_csv(tmp_path / "questions.csv", index=False)
    qids = [row["qid"] for row in rq6.read_questions(tmp_path / "questions.csv")]
    write_jsonl(tmp_path / "tool" / rq6.CONTEXTS, [{"qid": key, "pdf": "a.pdf", "kind": "mixed", "question": f"Q{number}",
                                                   "context": "c"} for number, key in enumerate(qids)])
    records = tmp_path / "records"
    outcomes = [providers.AuthError("gemini", 401, "UNAUTHENTICATED"), "never asked", "never asked"]
    with pytest.raises(SystemExit) as stop:
        gemini_session(tmp_path, monkeypatch, outcomes, records)
    assert stop.value.code != 0 and "refused the key: 401" in str(stop.value.code)
    assert len(outcomes) == 2  # one call only: no retry, no next question
    answers = tmp_path / "tool" / rq6.MODELS["gemini"]["file"]
    assert not answers.exists() or answers.read_text() == ""
    record = json.loads(next(records.glob("test_at4llm_*.json")).read_text())
    assert record["stack"]["status"] == "stopped" and record["stack"]["failures"] == []

def mixed_question(number, replaced, gold_pages):
    return {"pdf": f"contract{number % 2}.pdf", "question": f"Clause {number}?", "gold": "five years", "kind": "mixed",
            "doc_id": f"contract{number % 2}", "domain": "", "answerable": "", "page_hit_eligible": "",
            "word_for_word_eligible": "", "evidence_pages": "", "on_replaced_page": replaced, "gold_pages": gold_pages}


def test_page_type_results_and_failure_counts(tmp_path, monkeypatch):
    questions = [mixed_question(0, "True", "[2]"), mixed_question(1, "True", "[3]"), mixed_question(2, "False", "[1]"),
                 mixed_question(3, "False", "[]")]
    root, records, rows = rq6_inputs(tmp_path, monkeypatch, questions)
    by_qid = {row["qid"]: row for row in rows}
    frame = rq6.measure_rows(root, by_qid).merge(rq6.answer_rows(root, by_qid), on=["qid", "setup"], how="left")
    found = rq6.page_type_results(frame, by_qid)
    assert set(found) == {"replaced_page", "image_free_page", rq6.NOT_LOCATED}  # (ff) 7: not located, third group
    assert found["replaced_page"]["questions"] == 2 and found["image_free_page"]["questions"] == 1
    assert found[rq6.NOT_LOCATED]["questions"] == 1
    assert found["replaced_page"]["document_means"]["tool"]["answer_contained"] == 1.0
    assert found["replaced_page"]["document_means"]["baseline"]["not_found"] == 1.0
    assert found["replaced_page"]["tool_minus_baseline_outside_holm"]["answer_contained"]["difference"] == 1.0
    write_jsonl(root / "baseline" / rq6.MODELS["gemini"]["file"], [{"qid": rows[0]["qid"], "failure": "x"}])
    counts = rq6.failure_counts(root)
    assert counts["baseline"] == {"contexts": 0, "contexts_replaced_by_rerun": 0, "answers": 1}
    assert counts["top_recursive"] == {"contexts": 0, "contexts_replaced_by_rerun": 0}


# ---------- clarification (y): failures re-run, strict analyse, waits on per-minute limits, Kaggle placement ----------

def test_a_rerun_context_replaces_its_failure_and_counts_once(tmp_path):
    write_jsonl(tmp_path / "baseline" / rq6.CONTEXTS, [{"qid": "a", "context": "x"}, {"qid": "b", "failure": "matmul"},
                                                      {"qid": "b", "context": "", "replaces_failure": True}])
    write_jsonl(tmp_path / "baseline" / "answers.jsonl", [{"qid": "a", "answer": "x"}])
    assert rq6.incomplete(tmp_path, ["a", "b"], ("baseline",), "answers.jsonl", ("baseline",)) == {
        "baseline answers": "1 missing"}  # b now has a context, so it needs an answer
    assert [line["qid"] for line in rq6.current_lines(rq6.read_lines(tmp_path / "baseline" / rq6.CONTEXTS))] == ["a", "b"]
    write_jsonl(tmp_path / "baseline" / rq6.CONTEXTS, [{"qid": "a", "context": "x"}, {"qid": "a", "context": "y"}])
    assert rq6.incomplete(tmp_path, ["a"], ("baseline",)) == {"baseline contexts": "1 saved twice"}


def test_contexts_rerun_only_failures_with_an_empty_index(tmp_path, monkeypatch, fake_embedding):
    """The 107 questions of clarification (y): a recorded failure is retrieved again from an empty index, appended with
    replaces_failure, and gives an empty context; saved contexts are not touched."""
    questions = [mmlb_question(number) for number in range(2)]
    root, records, rows = rq6_inputs(tmp_path, monkeypatch, questions)
    output = root / "baseline" / rq6.CONTEXTS
    lines = rq6.read_lines(output)
    write_jsonl(output, [lines[0], {key: lines[1][key] for key in ("qid", "pdf", "kind", "question", "gold")}
                         | {"setup": "baseline", "failure": "ValueError: matmul"}])
    monkeypatch.setattr(rq6, "refuse_sealed", lambda pdfs: None)
    monkeypatch.setattr(rq6, "refuse_changed", lambda pdfs: None)
    monkeypatch.setattr("src.agent.ask.load_embedder", lambda embed, logger: None)
    empty = {"pdf_sha": "0", "parser": "pdfplumber", "chunk_doc": {"chunks": []}, "chunks": [],
             "vectors": np.zeros((0, 64), dtype=np.float32), "document": {"text": "", "pages": []}}
    monkeypatch.setattr(rq6, "open_setup", lambda *args, **kwargs: empty)
    rq6.contexts(["baseline"], records, "laptop", embed=fake_embedding, rerun_failures=True)
    after = rq6.read_lines(output)
    assert after[:2] == [lines[0], after[1]] and len(after) == 3
    assert after[2] == {**{key: lines[1][key] for key in ("qid", "pdf", "kind", "question", "gold")},
                        "setup": "baseline", "replaces_failure": True, "parser": "pdfplumber", "context": "",
                        "tokens_read": 0, "chunk_ids": [], "read_spans": []}
    record = json.loads(next(records.glob("test_rq6_*.json")).read_text())
    assert record["stack"]["rerun_failures"] and record["stack"]["qids_done"] == [lines[1]["qid"]]
    assert rq6.failure_counts(root)["baseline"]["contexts_replaced_by_rerun"] == 1
    with pytest.raises(SystemExit, match="no recorded failure to re-run"):
        rq6.contexts(["baseline"], records, "laptop", embed=fake_embedding, rerun_failures=True)


def test_analyse_scores_not_found_from_an_empty_context_and_leaves_out_answer_failures_in_both_setups(tmp_path,
                                                                                                    monkeypatch):
    """Clarification (z): an answer failure is not scored; its question is left out of each comparison in both setups
    and counted per comparison, setup and LLM. An empty-context answer 'not found' is an answer: scored, never dropped."""
    unanswerable = [{**mmlb_question(number), "gold": "Not answerable", "answerable": "False",
                     "page_hit_eligible": "False", "word_for_word_eligible": "False"} for number in (4, 5)]
    questions = ([mmlb_question(number) for number in range(4)] + unanswerable
                 + [mixed_question(number, "False", "[1]") for number in range(4)])
    root, records, rows = rq6_inputs(tmp_path, monkeypatch, questions)
    failed, empty = rows[0]["qid"], rows[6]["qid"]  # an answerable MMLongBench and a mixed-CUAD question
    answers = root / "baseline" / rq6.MODELS["gemini"]["file"]
    write_jsonl(answers, [{"qid": line["qid"], "failure": "500 after 3 tries"} if line["qid"] == failed
                          else {"qid": line["qid"], "answer": "not found"} for line in rq6.read_lines(answers)])
    contexts = root / "baseline" / rq6.CONTEXTS
    write_jsonl(contexts, [line | {"context": "", "tokens_read": 0, "read_spans": []} if line["qid"] == empty else line
                           for line in rq6.read_lines(contexts)])
    by_qid = {row["qid"]: row for row in rows}
    scored = rq6.answer_rows(root, by_qid).set_index(["qid", "setup"])
    assert scored.loc[(empty, "baseline"), "not_found"] == 1.0 and scored.loc[(empty, "baseline"), "f1"] == 0.0
    assert (failed, "baseline") not in scored.index  # a failure is never scored
    rq6.analyse(records, "laptop")
    result = json.loads(next(root.glob("*_analysis.json")).read_text())["tool_minus_baseline"]
    assert result["holm_over"] == 10
    found = {(entry["kind"], entry["measure"]): entry for entry in result["comparisons"]}
    for measure in ("f1", "answer_contained", "not_found"):
        assert found[("mmlb", measure)]["questions"] == 3 and found[("mmlb", measure)]["left_out"] == 1
        assert found[("mmlb", measure)]["left_out_per_setup"] == {"tool": 0, "baseline": 1}
        assert found[("mmlb", measure)]["llm"] == rq6.MODELS["gemini"]["model"]
        assert found[("mixed", measure)]["questions"] == 4 and found[("mixed", measure)]["left_out"] == 0
    assert found[("mmlb", "unanswerable_not_found")]["left_out"] == 0
    assert found[("mmlb", "evidence_page_hit")]["left_out"] == 0 and found[("mmlb", "evidence_page_hit")]["llm"] is None
    assert found[("mixed", "gold_contained")]["questions"] == 4  # the empty context is scored: gold not contained


def test_analyse_refuses_without_the_full_question_count(tmp_path, monkeypatch):
    root, records, rows = rq6_inputs(tmp_path, monkeypatch, [mmlb_question(number) for number in range(4)])
    monkeypatch.setattr(rq6, "EXPECTED_QUESTIONS", 668)
    with pytest.raises(SystemExit, match="4 questions, the frozen lists hold 668"):
        rq6.analyse(records, "laptop")
    assert not list(root.glob("*analysis*"))


def test_gemini_waits_on_minute_limits_and_records_the_waits(monkeypatch):
    spec = test4_llm.MODELS["gemini"]
    entries = [{"name": f"GEMINI_KEY_{number}", "provider": "gemini", "model": spec["model"]} for number in (1, 2)]
    outcomes = {"GEMINI_KEY_1": [providers.RateLimit("minute"), providers.RateLimit("minute"), "one",
                                 providers.RateLimit("daily")],
                "GEMINI_KEY_2": ["two", *[providers.RateLimit("minute")] * 3]}
    calls, slept = [], []

    def ask_entry(entry, prompt, settings):
        calls.append(entry["name"])
        outcome = outcomes[entry["name"]].pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return {"answer": outcome}

    monkeypatch.setattr(providers, "ask_entry", ask_entry)
    caller = test4_llm.GeminiCaller(spec, slept.append, lambda: 1e9, entries, minute_waits=2)
    assert caller("p")["answer"] == "one"  # two per-minute limits waited out on the same key
    assert caller("p") == {"answer": "two", "entry": "GEMINI_KEY_2"}  # a daily limit moves to the next key
    with pytest.raises(providers.RateLimit):  # the waits in a row run out: the session stops
        caller("p")
    assert calls == ["GEMINI_KEY_1"] * 4 + ["GEMINI_KEY_2"] * 4
    assert slept.count(test4_llm.MINUTE_WAIT) == 4  # the other sleeps are the pacing interval
    info = caller.info()
    assert [wait["entry"] for wait in info["minute_waits"]] == ["GEMINI_KEY_1"] * 2 + ["GEMINI_KEY_2"] * 2
    assert info["minute_wait_seconds"] == 60 and info["switches"][0]["to"] == "GEMINI_KEY_2"


def test_answers_session_waits_instead_of_stopping_and_stops_when_every_key_is_spent(tmp_path, monkeypatch):
    questions = [{"pdf": "a.pdf", "question": f"Q{number}?", "gold": "g", "kind": "mixed"} for number in range(2)]
    pd.DataFrame(questions).to_csv(tmp_path / "questions.csv", index=False)
    qids = [row["qid"] for row in rq6.read_questions(tmp_path / "questions.csv")]
    write_jsonl(tmp_path / "tool" / rq6.CONTEXTS, [{"qid": key, "pdf": "a.pdf", "kind": "mixed", "question": f"Q{number}",
                                                   "context": "c"} for number, key in enumerate(qids)])
    spec = test4_llm.MODELS["gemini"]
    entry = {"name": "GEMINI_KEY_1", "provider": "gemini", "model": spec["model"]}
    outcomes = [providers.RateLimit("minute"), "zero", providers.RateLimit("daily")]

    def ask_entry(entry, prompt, settings):
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return {"answer": outcome, "finish_reason": "STOP"}

    monkeypatch.setattr(test4_llm.providers, "ask_entry", ask_entry)
    records = tmp_path / "records"
    with pytest.raises(SystemExit) as stop:
        test4_llm.answers("gemini", tmp_path / "questions.csv", tmp_path / "tool", records, "laptop",
                          sleep=lambda seconds: None, clock=lambda: 0.0, gemini_entries=[entry], minute_waits=5)
    assert stop.value.code != 0 and "daily rate limit" in str(stop.value.code)
    record = json.loads(next(records.glob("test_at4llm_*.json")).read_text())
    assert record["stack"]["qids_done"] == [qids[0]] and len(record["stack"]["llm"]["minute_waits"]) == 1


def test_place_kaggle_checks_hashes_and_never_overwrites(tmp_path, monkeypatch):
    import zipfile
    source, target = tmp_path / "download", tmp_path / "repo"
    files = {"runs/A-LOCAL-1.json": None, "data/rq6/tool/contexts.jsonl": b'{"qid": "a"}\n',
             "data/haiku/batches.json": b"{}"}
    contexts_sha = hashlib.sha256(files["data/rq6/tool/contexts.jsonl"]).hexdigest()
    files["runs/A-LOCAL-1.json"] = json.dumps({"created_at": "2026-12-08T11:00:00+00:00",
                                               "output_sha256": {"data/rq6/tool/contexts.jsonl": contexts_sha}}).encode()
    source.mkdir()
    with zipfile.ZipFile(source / rq6.KAGGLE_ZIP, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
            (source / name).parent.mkdir(parents=True, exist_ok=True)
            (source / name).write_bytes(data)
    (target / "data/haiku").mkdir(parents=True)
    (target / "data/haiku/batches.json").write_bytes(b"{}")  # already in place, same bytes: left as it is
    copy, present, problems = rq6.placement(source, target)
    assert problems == {} and present == ["data/haiku/batches.json"]
    assert sorted(copy) == ["data/rq6/tool/contexts.jsonl", "runs/A-LOCAL-1.json"]
    (target / "data/haiku/batches.json").write_bytes(b'{"other": 1}')
    (source / "data/rq6/tool/contexts.jsonl").write_bytes(b'{"qid": "changed"}\n')
    problems = rq6.placement(source, target)[2]
    assert problems["data/haiku/batches.json"].startswith("already in place with other content")
    assert problems["data/rq6/tool/contexts.jsonl"] == "differs from its Kaggle run record"
    monkeypatch.setattr(manifest, "RUNS_DIR", target / "runs")
    with pytest.raises(SystemExit, match="place-kaggle refused, nothing copied"):
        rq6.place_kaggle("laptop", source, target)
    assert not (target / "runs").exists() and not (target / "data/rq6").exists()


# ---------- weak points #5, #8, #11, #14 and the contexts scratch check ----------

def test_run_ids_never_repeat_an_id_in_outputs_or_copied_records(tmp_path, monkeypatch):
    """#5: a fresh clone's runs/ is empty, but a same-day id seen in an output name or a copied record is never reused."""
    data, attached = tmp_path / "data", tmp_path / "kaggle_input"
    monkeypatch.setattr(test4_llm, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(test4_llm, "RUN_ID_ROOTS", (data, attached))
    day = f"{test4_llm.datetime.now():%Y%m%d}"
    assert test4_llm.session_id(tmp_path / "runs", "kaggle-gpu-t4x2") == f"A-KAGGLE-{day}-1"
    (data / "rq6").mkdir(parents=True)
    (data / "rq6" / f"A-KAGGLE-{day}-3_measures.csv").write_text("", encoding="utf-8")
    assert test4_llm.session_id(tmp_path / "runs", "kaggle-gpu-t4x2") == f"A-KAGGLE-{day}-4"
    (attached / "runs").mkdir(parents=True)
    (attached / "runs" / f"A-KAGGLE-{day}-12.json").write_text("{}", encoding="utf-8")
    (attached / "runs" / f"A-KAGGLE-{day}1-99.json").write_text("{}", encoding="utf-8")  # another day's prefix
    assert test4_llm.session_id(tmp_path / "runs", "kaggle-gpu-t4x2") == f"A-KAGGLE-{day}-13"
    assert test4_llm.session_id(tmp_path / "runs", "laptop") == f"A-LOCAL-{day}-1"  # numbered per machine


@pytest.mark.parametrize("step", ["measures", "analyse"])
def test_measures_and_analyse_never_overwrite_an_output(tmp_path, monkeypatch, step):
    """#8: an existing output under the run id stops the step before anything is written."""
    unanswerable = [{**mmlb_question(number), "gold": "Not answerable", "answerable": "False",
                     "page_hit_eligible": "False", "word_for_word_eligible": "False"} for number in (4, 5)]
    questions = ([mmlb_question(number) for number in range(4)] + unanswerable
                 + [mixed_question(number, "False", "[1]") for number in range(4)])
    root, records, rows = rq6_inputs(tmp_path, monkeypatch, questions)
    monkeypatch.setattr(rq6, "session_id", lambda records_dir, machine: "A-TEST-20261209-1")
    name = "measures_summary.json" if step == "measures" else "analysis.json"
    existing = root / f"A-TEST-20261209-1_{name}"
    existing.write_text("old", encoding="utf-8")
    with pytest.raises(SystemExit, match=f"{step} refused, outputs already exist"):
        getattr(rq6, step)(records, "laptop")
    assert existing.read_text(encoding="utf-8") == "old"
    assert sorted(path.name for path in root.glob("A-TEST-*")) == [existing.name] and not records.exists()


def test_haiku_summary_never_overwrites_its_output(tmp_path, monkeypatch):
    root, records = tmp_path / "haiku", tmp_path / "records"
    root.mkdir()
    monkeypatch.setattr(haiku, "root_of", lambda limit: (root, records))
    monkeypatch.setattr(haiku, "session_id", lambda records_dir, machine: "A-TEST-20261209-1")
    existing = root / "A-TEST-20261209-1_haiku_summary.json"
    existing.write_text("old", encoding="utf-8")
    with pytest.raises(SystemExit, match="haiku summary refused, outputs already exist"):
        haiku.summary("laptop")
    assert existing.read_text(encoding="utf-8") == "old" and not records.exists()


def test_every_timed_step_says_whether_it_read_a_cache(tmp_path, fake_embedding):
    """#11: build, then open again: each step carries cached, true only where a saved result was read."""
    from src.agent.ask import load_embedder
    from src.common.cost_logger import CostLogger
    pdf = text_pdf(tmp_path / "doc.pdf", [f"Clause {number} of the agreement on terms and payment" for number in range(3)])
    built, opened = CostLogger(), CostLogger()
    load_embedder(fake_embedding, built)
    rq6.open_setup(pdf, "baseline", tmp_path / "cache", built, "A-TEST-20261209-1", fake_embedding, build=True)
    session = rq6.open_setup(pdf, "baseline", tmp_path / "cache", opened, "A-TEST-20261209-1", fake_embedding)
    with opened.stage("retrieve") as stage:  # as contexts times it
        stage["cached"] = False
        rq6.context_fields("Which clause?", session, fake_embedding)
    flags = lambda logger: {stage["stage"]: stage.get("cached") for stage in logger.stages}
    assert flags(built) == {"load_embedder": False, "load_index": False, "parse": False, "chunk": False, "embed": False,
                            "load_vectors": True}
    assert flags(opened) == {"load_index": True, "load_vectors": True, "retrieve": False}


def test_docling_refuses_unless_the_weights_match_the_kaggle_index_records(tmp_path, monkeypatch):
    """#14: compared once before Docling parses; no recorded weights, or other weights, stop it."""
    from src.common.cost_logger import CostLogger
    weights = {"huggingface:docling-project/docling-layout-heron@abc": {"model.safetensors": "1" * 64}}
    stored = {"value": None}
    monkeypatch.setattr(rq6, "kaggle_index_records",
                        lambda: [{"stack": {"model_weights": stored["value"]}} for run_id in rq6.KAGGLE_INDEX_RECORDS])
    monkeypatch.setattr(rq6, "model_weights", lambda: weights)
    checks = [None, {"other": {}}, weights]
    outcomes = []
    for recorded in checks:
        stored["value"] = recorded
        rq6.refuse_changed_weights.cache_clear()
        try:
            rq6.refuse_changed_weights()
            outcomes.append("ran")
        except SystemExit as stop:
            outcomes.append(str(stop))
    assert "carry no model weights" in outcomes[0] and "differ from the Kaggle index records" in outcomes[1]
    assert outcomes[2] == "ran"
    def no_parse(*args):
        raise AssertionError("Docling never runs before the weights are checked")
    monkeypatch.setattr(rq6, "parse", no_parse)
    stored["value"] = None
    rq6.refuse_changed_weights.cache_clear()
    with pytest.raises(SystemExit, match="Docling refused"):
        rq6.extraction(tmp_path / "doc.pdf", "0" * 64, "docling", "scan", tmp_path / "cache", CostLogger())
    rq6.refuse_changed_weights.cache_clear()


def test_compare_contexts_names_identical_order_only_and_chunk_set():
    line = {"parser": "pdfplumber", "context": "a\n\nb", "tokens_read": 4, "chunk_ids": ["c1", "c2"],
            "read_spans": [{"start": 0, "end": 1, "pages": [1]}]}
    assert rq6.compare_contexts(line, dict(line)) == "identical"
    assert rq6.compare_contexts(line, line | {"chunk_ids": ["c2", "c1"], "context": "b\n\na"}) == "order_only"
    assert rq6.compare_contexts(line, line | {"chunk_ids": ["c1", "c3"]}) == "chunk_set"


def test_verify_dir_recomputes_into_scratch_and_never_writes_under_data_rq6(tmp_path, monkeypatch, fake_embedding):
    text, pages, chunks = three_pages()
    session = {"parser": "pdfplumber", "chunks": chunks, "vectors": fake_embedding([chunk["index_text"] for chunk in chunks]),
               "document": {"text": text, "pages": pages},
               "chunk_doc": {"chunks": [{"chunk_id": f"c{number}"} for number in range(3)]}}
    questions = [mmlb_question(number) | {"question": word} for number, word in enumerate(("alpha", "beta", "gamma"))]
    output, path = tmp_path / "rq6", tmp_path / "questions.csv"
    pd.DataFrame(questions).to_csv(path, index=False)
    rows = rq6.read_questions(path)
    locked = [{"qid": row["qid"], **rq6.context_fields(row["question"], session, fake_embedding)} for row in rows]
    locked[1] |= {"chunk_ids": locked[1]["chunk_ids"][::-1]}  # same chunks, other order
    locked[2] |= {"chunk_ids": ["c9"]}  # other chunks
    write_jsonl(output / "tool" / rq6.CONTEXTS, locked + [{"qid": "failed", "failure": "x"}])
    before = {item: item.read_bytes() for item in output.rglob("*") if item.is_file()}
    monkeypatch.setattr(rq6, "OUTPUT", output)
    monkeypatch.setattr(rq6, "questions_file", lambda limit=None: path)
    for check in ("refuse_sealed", "refuse_changed", "refuse_changed_index"):
        monkeypatch.setattr(rq6, check, lambda arguments: None)
    monkeypatch.setattr(rq6, "open_setup", lambda *args, **kwargs: session)
    monkeypatch.setattr("src.agent.ask.load_embedder", lambda embed, logger: None)
    with pytest.raises(SystemExit, match="inside"):
        rq6.verify_contexts(["tool"], output / "scratch", "laptop", embed=fake_embedding)
    scratch = tmp_path / "scratch"
    rq6.verify_contexts(["tool"], scratch, "laptop", embed=fake_embedding)
    summary = json.loads((scratch / "verify_summary.json").read_text())["tool"]
    assert {key: summary[key] for key in ("compared", "identical", "order_only", "chunk_set")} == {
        "compared": 3, "identical": 1, "order_only": 1, "chunk_set": 1}
    assert summary["differing_qids"] == sorted([rows[1]["qid"], rows[2]["qid"]])
    assert len(rq6.read_lines(scratch / "tool" / rq6.CONTEXTS)) == 3
    assert {item: item.read_bytes() for item in output.rglob("*") if item.is_file()} == before
    assert next((manifest.RUNS_DIR / "tests").glob("test_rq6_verify_A-TEST-*.json"))
    with pytest.raises(SystemExit, match="verify refused, outputs already exist"):
        rq6.verify_contexts(["tool"], scratch, "laptop", embed=fake_embedding)
