"""RQ6 test (spec v1.2, "RQ6 test, agent run 3" and its 7 Dec clarification): read spans with pages, the image-only
page builder, the CUAD draw without the agent test 4 picks, output hashes in run records and the evidence-page hit.
No model, no network: fake vectors (conftest), a hand-written PDF, tiny tables."""
import json

import numpy as np
import pandas as pd
import pdfplumber
import pytest

from scripts.p1_cuad_download import doc_id_for
from src.agent import index, rq6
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
    assert pages == rq6.pages_to_replace(page_count)  # seeded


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
    pool = rq6.without_used_hashes(eligible, hash_of, {"hash-used"})
    assert list(rq6.draw_contracts(pool, 2)["contract"]) == list(rq6.draw_contracts(pool, 2)["contract"])  # seeded


# ---------- run records ----------

def test_records_hash_every_output(tmp_path):
    output, missing = tmp_path / "contexts.jsonl", tmp_path / "never_written.csv"
    output.write_text('{"qid": "a"}\n', encoding="utf-8")
    record = manifest.build_manifest("A-TEST-20261207-1", rq6.SPEC, {"agent_mode": "rq6_contexts"}, [], [output, missing],
                                     {}, "laptop")
    assert record["output_sha256"] == {manifest.project_path(output): manifest.file_sha256(output),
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
