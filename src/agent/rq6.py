"""RQ6 test, agent run 3 (spec v1.2 notes "RQ6 test, agent run 3" and "Clarification before any code", 7 Dec 2026).
The tool (fast mode, LangChain recursive 256) against a library-defaults baseline (pdfplumber only, LangChain's default
splitter) and the three top-ranked tuning chunkers, on unseen PDFs: (A) MMLongBench-Doc, plain-text/table and
"Not answerable" questions; (B) 50 unused CUAD contracts with 30% of pages replaced by images without a text layer.
Steps, from the repo root:
    .venv/bin/python -m src.agent.rq6 freeze                          question lists, mixed PDFs, docs/rq6_manifest.json
    .venv/bin/python -m src.agent.rq6 check                           every frozen input against the manifest hashes
    .venv-docling/bin/python -m src.agent.rq6 index [--setup ...]     index per setup (default: all five)
    .venv-docling/bin/python -m src.agent.rq6 contexts [--setup ...]  context per question and setup, no API calls
    .venv/bin/python -m src.agent.rq6 measures                        retrieval measures, switch rate, time, peak RAM
    .venv/bin/python -m src.agent.rq6 answers --setup tool|baseline   Gemini answers (test4_llm; continues)
    .venv/bin/python -m src.agent.rq6 analyse                         tool minus baseline, bootstrap, Holm
    .venv/bin/python -m src.agent.rq6 place-kaggle                    Kaggle records and outputs into runs/, data/ (checked)
contexts --rerun-failures: only the qids whose saved line is a recorded failure, appended (clarification (y)).
--limit N (every step but freeze): a trial on at least N questions of each kind, chosen so that every measure has a
question (TRIAL_COVERAGE), written to data/rq6/trial3/ with run records in runs/tests/ only. Prints ids and counts only.
Amendment (w): index and contexts run on Kaggle (A-RQ6-KN01, --machine kaggle-...; run ids A-KAGGLE-...), the other
steps on the laptop. index and contexts stop with an error on any failure; measures and analyse refuse incomplete
inputs and write files named by their run id."""
import argparse
import ast
import io
import json
import math
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.aq_run import contained, token_f1
from scripts.p4_analyse import resampled_means
from scripts.rq5_parser_compare import holm
from src.agent.batch import sealed_pdfs, tag
from src.agent.pipeline import (CHUNKER_NAME, CHUNKER_SETTINGS, HEADING_PREFIX, choose_parser, parse, scan,
                                setting_name)
from src.agent.test4 import PICKS as AT4_PICKS, digital_questions, known_hashes
from src.agent.test4_llm import (CONTEXTS, MAX_OUTPUT_TOKENS, MODELS, append_line, document_mean, drop_partial_line,
                                 end_session, now, previous_session, read_lines, read_questions, refuse_existing,
                                 session_id, start_session)
from src.agent.unseen_scanned import MIN_QUESTIONS, SEED
from src.common import manifest
from src.common.manifest import PROJECT_ROOT, file_sha256, project_path
from src.common.paths import DATA
from src.eval.stats import LEVEL, RESAMPLES

SPEC = "spec_v1.2-rq6"
BUDGET = 1250
OUTPUT = DATA / "rq6"
TRIAL = OUTPUT / "trial3"  # fresh (clarification (r)); data/rq6/trial/ and trial2/ hold earlier trials, kept as written
MANIFEST = PROJECT_ROOT / "docs" / "rq6_manifest.json"
QUESTION_FILES = {"mmlb": "mmlb_questions.csv", "mixed": "mixed_questions.csv"}
ALL_QUESTIONS = "questions.csv"

# (A) MMLongBench-Doc, as downloaded on 27 Nov (revision pinned); PDFs referred to by dataset ID, not redistributed.
MMLB_REPO, MMLB_REVISION = "yubo2333/MMLongBench-Doc", "2ff6aa9237fc777b6627dc57a486e9225ac5fb86"
MMLB_DIR = DATA / "external" / "mmlongbench_doc"
MMLB_PARQUET = MMLB_DIR / "data" / "train-00000-of-00001.parquet"
OVERLAP = ("2021-Apple-Catalog.pdf", "AMAZON_2017_10K.pdf", "e79deb02a0c0e87511080836c5d4347b.pdf", "mi_phone.pdf",
           "nova_y70.pdf")
FAILED_DOWNLOADS = ("mi_phone.pdf", "dr-vorapptchapter1emissionsources-121120210508-phpapp02_95.pdf")
TEXT_SOURCES = {"Pure-text (Plain-text)", "Table"}  # clarification (a): layout excluded
NOT_ANSWERABLE = "Not answerable"
EXPECTED_MMLB = (126, 518)  # documents, questions (clarification (e))

# (B) mixed PDFs from unused CUAD contracts (clarification (c)).
# Clarification (i): 434 unused by name; 429 once contracts identical by SHA-256 to a used PDF are also left out.
EXPECTED_CUAD_BY_NAME, EXPECTED_CUAD_ELIGIBLE, MIXED_DOCUMENTS = 434, 429, 50
# mi_phone.pdf failed to download; its SHA-256 as the MMLongBench repo lists it (LFS) stands in for the file.
OVERLAP_LISTED_SHA256 = {"mi_phone.pdf": "c5feec13dc1033920affd4fb6dff558d265f917fd19aaa21fe39ce15b31a1712"}
IMAGE_PERCENT, IMAGE_DPI = 30, 200

# Setups (RQ6 note, Setups; setup 3 list from clarification (d)). scan: the fast-mode scan check and parser switch.
SETUPS = {
    "tool": {"chunker": CHUNKER_NAME, "settings": CHUNKER_SETTINGS, "prefix": HEADING_PREFIX, "scan": True},
    "baseline": {"chunker": "langchain_default", "settings": {}, "prefix": False, "scan": False},
    "top_method1_tree": {"chunker": "method1_tree", "settings": {"T": 256}, "prefix": False, "scan": True},
    "top_recursive": {"chunker": "recursive", "settings": {"size": 256, "overlap": 64}, "prefix": False, "scan": True},
    "top_fixed_token": {"chunker": "fixed_token", "settings": {"size": 256, "overlap": 0}, "prefix": False, "scan": True},
}
ANSWER_SETUPS = ("tool", "baseline")
# Trial only: one question for each of these per kind, so a --limit trial reaches every measure.
TRIAL_COVERAGE = {
    "mmlb": {"evidence_pages": lambda row: row["page_hit_eligible"] == "True",
             "word_for_word": lambda row: row["word_for_word_eligible"] == "True",
             "not_answerable": lambda row: row["answerable"] == "False"},
    "mixed": {"replaced_page": lambda row: row["on_replaced_page"] == "True",
              "image_free_page": lambda row: row["on_replaced_page"] == "False" and row["gold_pages"] not in ("", "[]")},
}
COMPARISONS = (("mmlb", "evidence_page_hit"), ("mmlb", "word_for_word"), ("mixed", "gold_contained"),
               ("mmlb", "f1"), ("mmlb", "answer_contained"), ("mmlb", "not_found"), ("mmlb", "unanswerable_not_found"),
               ("mixed", "f1"), ("mixed", "answer_contained"), ("mixed", "not_found"))
HOLM_FAMILY = 10  # clarification (h): Holm over exactly these comparisons, or analyse refuses (amendment (w))
assert len(COMPARISONS) == HOLM_FAMILY
EXPECTED_QUESTIONS = EXPECTED_MMLB[1] + 3 * MIXED_DOCUMENTS  # 668: analyse runs on all of them or not at all (y)
MINUTE_WAITS = 30  # clarification (y): per-minute Gemini limits waited out in a row (60 s each) before stopping
KAGGLE_DOWNLOAD = DATA / "kaggle_download" / "A-RQ6-KN01"
KAGGLE_INDEX_RECORDS = tuple(f"A-LOCAL-20261208-{number}" for number in range(1, 6))  # the Kaggle index run, note (bb)
CONTEXT_FIELDS = ("parser", "context", "tokens_read", "chunk_ids", "read_spans")
KAGGLE_ZIP = "a-rq6-kn01_outputs.zip"
PLACED = ("runs", "data/rq6", "data/haiku", "data/external/kaggle_out")


def setting_of(name):
    setup = SETUPS[name]
    return setting_name(setup["chunker"], setup["settings"], setup["prefix"])


def chunker_info(name):
    from src.chunk.chunkers import CHUNKERS
    setup = SETUPS[name]
    return {"name": setup["chunker"], "version": CHUNKERS[setup["chunker"]]["version"],
            "settings": {**setup["settings"], "heading_prefix": setup["prefix"]}}


def write_record(record, records_dir, test_prefix="test_rq6_"):
    """runs/<id>.json, or <records_dir>/<test_prefix><id>.json for trials; never rewritten."""
    records_dir = Path(records_dir)
    if records_dir.resolve() == manifest.RUNS_DIR.resolve():
        return manifest.write_manifest(record)
    path = records_dir / f"{test_prefix}{record['run_id']}.json"
    if path.exists():
        raise FileExistsError(f"run record already exists: {path}")
    records_dir.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return path


# ---------- freeze: (A) MMLongBench-Doc ----------

def mmlb_table(parquet=MMLB_PARQUET):
    frame = pd.read_parquet(parquet)
    return frame.assign(domain=frame["doc_type"].str.split(" / ").str[0],
                        sources=frame["evidence_sources"].map(ast.literal_eval),
                        pages=frame["evidence_pages"].map(ast.literal_eval))


def keep_mmlb(frame):
    """Drops the overlapping and failed documents; keeps questions whose evidence sources are only plain text and/or
    table, and every "Not answerable" question. page_hit: answerable, with evidence pages, none listed as 0 (b)."""
    kept = frame[~frame["doc_id"].isin(set(OVERLAP) | set(FAILED_DOWNLOADS))]
    answerable = kept["answer"] != NOT_ANSWERABLE
    text_only = kept["sources"].map(lambda sources: bool(sources) and set(sources) <= TEXT_SOURCES)
    kept = kept[text_only | ~answerable]
    return kept.assign(answerable=kept["answer"] != NOT_ANSWERABLE,
                       page_hit=(kept["answer"] != NOT_ANSWERABLE) & kept["pages"].map(lambda pages: bool(pages) and 0 not in pages))


def mmlb_questions():
    kept = keep_mmlb(mmlb_table())
    counts = (kept["doc_id"].nunique(), len(kept))
    if counts != EXPECTED_MMLB:
        raise SystemExit(f"stopped: MMLongBench gives {counts} (documents, questions), the spec says {EXPECTED_MMLB}")
    missing = [doc_id for doc_id in kept["doc_id"].unique() if not (MMLB_DIR / "documents" / doc_id).is_file()]
    if missing:
        raise SystemExit(f"stopped: MMLongBench PDFs missing: {', '.join(missing)}")
    # clarification (g): word-for-word eligibility fixed here, from the pdfplumber extraction of the original PDF
    texts = {doc_id: parse(MMLB_DIR / "documents" / doc_id, "pdfplumber", Path(doc_id).stem)["text"]
             for doc_id in kept["doc_id"].unique()}
    rows = [{"pdf": project_path(MMLB_DIR / "documents" / row.doc_id), "question": row.question, "gold": row.answer,
             "kind": "mmlb", "doc_id": row.doc_id, "domain": row.domain, "answer_format": row.answer_format,
             "evidence_pages": json.dumps(list(row.pages)), "evidence_sources": json.dumps(list(row.sources)),
             "answerable": bool(row.answerable), "page_hit_eligible": bool(row.page_hit),
             "word_for_word_eligible": bool(row.answerable) and word_for_word(row.answer, texts[row.doc_id])}
            for row in kept.sort_values("doc_id", kind="stable").itertuples()]
    documents = [{"doc_id": doc_id, "sha256": file_sha256(MMLB_DIR / "documents" / doc_id),
                  "questions": int((kept["doc_id"] == doc_id).sum())} for doc_id in sorted(kept["doc_id"].unique())]
    return rows, documents


# ---------- freeze: (B) mixed CUAD PDFs ----------

def cuad_eligible(usable, study_titles, study_ids, excluded_ids, path_counts):
    """The agent test 4 CUAD rule (test4.digital_draw) with excluded_ids also left out: contracts that are not study
    documents (title or doc id), not excluded, with at least MIN_QUESTIONS usable categories and exactly one PDF."""
    from scripts.p1_cuad_download import doc_id_for
    contracts = usable.groupby("contract")["category"].nunique().rename("questions").reset_index()
    ids = contracts["contract"].map(doc_id_for)
    keep = (~contracts["contract"].isin(study_titles) & ~ids.isin(study_ids) & ~ids.isin(excluded_ids)
            & (contracts["questions"] >= MIN_QUESTIONS) & contracts["contract"].map(lambda title: path_counts.get(title, 0) == 1))
    return contracts[keep]


def without_used_hashes(eligible, hash_of, used):
    """Contracts whose PDF is not byte-identical (SHA-256) to a used PDF: CUAD and OHR-Bench hold the same contract
    under different names (clarification (i))."""
    return eligible[~eligible["contract"].map(hash_of).isin(used)]


def used_hashes():
    """SHA-256 of every PDF already used: the study catalog, the first agent test, the agent test 4 picks and the
    MMLongBench overlap documents (from the catalog and pick lists; no sealed file is read)."""
    overlap = {file_sha256(path) for path in (MMLB_DIR / "documents" / doc_id for doc_id in OVERLAP) if path.is_file()}
    return (known_hashes() | set(pd.read_csv(AT4_PICKS, dtype=str)["sha256"]) | overlap
            | set(OVERLAP_LISTED_SHA256.values()))


def cuad_pdf(source_path):
    """The contract's PDF from the CUAD repo (downloaded once into data/external/cuad)."""
    from huggingface_hub import hf_hub_download
    from scripts.p1_cuad_download import CUAD_DIR, REPO_ID
    return Path(hf_hub_download(REPO_ID, source_path, repo_type="dataset", local_dir=CUAD_DIR))


def draw_contracts(eligible, count=MIXED_DOCUMENTS):
    return eligible.sort_values("contract").sample(count, random_state=SEED)


def cuad_draw():
    from scripts.p1_cuad_download import pdf_paths_by_title
    from scripts.p1_cuad_select import CUAD_JSON, gold_spans
    from src.common.pdf_catalog import PDF_MANIFEST
    from src.common.split import SPLIT_FILE
    spans = gold_spans(json.loads(CUAD_JSON.read_text(encoding="utf-8"))["data"])
    usable = spans[spans["occurrences"] == 1]
    catalog = pd.read_csv(PDF_MANIFEST, dtype=str)
    study_ids = set(catalog["doc_id"]) | set(pd.read_csv(SPLIT_FILE)["doc_id"])
    study_titles = set(catalog.loc[catalog["source_dataset"] == "CUAD v1", "source_title"])
    paths = pdf_paths_by_title()
    excluded = set(pd.read_csv(AT4_PICKS, dtype=str)["doc_id"])
    by_name = cuad_eligible(usable, study_titles, study_ids, excluded, {title: len(found) for title, found in paths.items()})
    if len(by_name) != EXPECTED_CUAD_BY_NAME:
        raise SystemExit(f"stopped: {len(by_name)} CUAD contracts unused by name, the spec says {EXPECTED_CUAD_BY_NAME}")
    hash_of = {title: file_sha256(cuad_pdf(paths[title][0])) for title in by_name["contract"]}
    eligible = without_used_hashes(by_name, hash_of, used_hashes())
    if len(eligible) != EXPECTED_CUAD_ELIGIBLE:
        raise SystemExit(f"stopped: {len(eligible)} eligible CUAD contracts, the spec says {EXPECTED_CUAD_ELIGIBLE}")
    return draw_contracts(eligible), usable, paths


def pages_to_replace(page_count, seed=SEED):
    """30% of the pages, rounded up (integer arithmetic), at least one, drawn with the seed; numbered from 1."""
    count = max(1, -(-page_count * IMAGE_PERCENT // 100))
    return sorted(int(page) + 1 for page in np.random.default_rng(seed).choice(page_count, count, replace=False))


def replace_with_images(source, target, pages, dpi=IMAGE_DPI):
    """A copy of source in which the given pages (from 1) are grey-scale images of themselves, with no text layer."""
    import img2pdf
    import pypdfium2
    from pypdf import PdfReader, PdfWriter
    reader, rendered, writer = PdfReader(source), pypdfium2.PdfDocument(source), PdfWriter()
    layout = img2pdf.get_fixed_dpi_layout_fun((dpi, dpi))
    for number, page in enumerate(reader.pages, start=1):
        if number in pages:
            image = io.BytesIO()
            rendered[number - 1].render(scale=dpi / 72).to_pil().convert("L").save(image, "PNG")
            writer.append(PdfReader(io.BytesIO(img2pdf.convert(image.getvalue(), layout_fun=layout))))
        else:
            writer.add_page(page)
    rendered.close()
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    with open(target, "wb") as handle:
        writer.write(handle)


def characters_per_page(pdf_path):
    import pdfplumber
    with pdfplumber.open(pdf_path) as pdf:
        return [len(page.chars) for page in pdf.pages]


def mixed_questions(drawn, usable, paths, mixed_dir):
    """Each drawn contract's PDF from the CUAD repo, its mixed copy and 3 questions by the agent test 4 rule."""
    from scripts.p1_cuad_download import doc_id_for
    rows, documents = [], []
    for title in sorted(drawn["contract"]):
        doc_id = doc_id_for(title)
        original = cuad_pdf(paths[title][0])
        located = parse(original, "pdfplumber", doc_id)  # gold located in the original, before rasterising (g)
        characters = characters_per_page(original)
        replaced = pages_to_replace(len(characters))
        target = Path(mixed_dir) / f"{doc_id}.pdf"
        replace_with_images(original, target, replaced)
        after = characters_per_page(target)
        if len(after) != len(characters) or any(after[page - 1] for page in replaced):
            raise SystemExit(f"stopped: {doc_id}: replaced pages keep characters or the page count changed")
        documents.append({"doc_id": doc_id, "source_path": paths[title][0], "original_sha256": file_sha256(original),
                          "pdf": project_path(target), "sha256": file_sha256(target), "pages": len(characters),
                          "replaced_pages": replaced,
                          "pages_without_text_before": [page for page, count in enumerate(characters, start=1) if not count]})
        for row in digital_questions(usable[usable["contract"] == title], project_path(target), title, "mixed"):
            pages = answer_pages(row["gold"], located)  # every question is kept, also on a replaced page
            rows.append({**row, "doc_id": doc_id, "gold_pages": json.dumps(pages),
                         "on_replaced_page": bool(set(pages) & set(replaced))})
    return rows, documents


def answer_pages(answer, document):
    """Pages (from 1) of an extraction whose normalised text holds any ' | ' alternative of the answer; [] if none."""
    alternatives = [normalised(alternative) for alternative in str(answer).split(" | ") if alternative.strip()]
    return [page["page"] for page in document["pages"]
            if any(alternative in normalised(document["text"][page["start_char"]:page["end_char"]])
                   for alternative in alternatives)]


def freeze(machine):
    """The frozen question lists, the mixed PDFs and the committed manifest; refuses to run twice."""
    from src.agent.pipeline import agent_run_id
    from src.agent.test4_llm import qid
    outputs = [OUTPUT / name for name in (*QUESTION_FILES.values(), ALL_QUESTIONS)]
    if MANIFEST.exists() or any(path.exists() for path in outputs):
        raise SystemExit(f"stopped: already frozen ({project_path(MANIFEST)} or data/rq6 question lists exist)")
    if (OUTPUT / "mixed").is_dir() and any((OUTPUT / "mixed").iterdir()):
        raise SystemExit(f"stopped: {project_path(OUTPUT / 'mixed')} holds files from an earlier attempt; move them away first")
    mmlb_rows, mmlb_documents = mmlb_questions()
    mixed_rows, mixed_documents = mixed_questions(*cuad_draw(), OUTPUT / "mixed")
    known = used_hashes()
    reused = [entry["doc_id"] for entry in mmlb_documents if entry["sha256"] in known]
    reused += [entry["doc_id"] for entry in mixed_documents if entry["original_sha256"] in known]
    if reused:
        raise SystemExit(f"stopped: PDFs with the SHA-256 of a study or agent-test PDF: {', '.join(reused)}")
    frames = {kind: pd.DataFrame(rows) for kind, rows in (("mmlb", mmlb_rows), ("mixed", mixed_rows))}
    for frame in frames.values():
        frame.insert(0, "qid", [qid(pdf, question) for pdf, question in zip(frame["pdf"], frame["question"])])
    every = pd.concat(frames.values(), ignore_index=True)
    duplicated = every.loc[every["qid"].duplicated(), "qid"].tolist()
    if duplicated:
        raise SystemExit(f"stopped: duplicate (pdf, question) pairs, qids {', '.join(duplicated)}")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    mmlb, mixed = frames["mmlb"], frames["mixed"]
    word_for_word_eligible = mmlb.loc[mmlb["word_for_word_eligible"], "qid"].tolist()
    gold_located = mixed[["qid", "gold_pages", "on_replaced_page"]].assign(
        gold_pages=mixed["gold_pages"].map(json.loads)).to_dict("records")
    for kind, frame in frames.items():
        frame.to_csv(OUTPUT / QUESTION_FILES[kind], index=False)
    every.to_csv(OUTPUT / ALL_QUESTIONS, index=False)
    lists = {project_path(path): {"sha256": file_sha256(path),
                                  "qids": pd.read_csv(path, dtype=str)["qid"].tolist()} for path in outputs}
    MANIFEST.write_text(json.dumps({
        "spec": "spec/spec_v1.2.md: RQ6 test, agent run 3; Clarification before any code (7 Dec 2026)",
        "created_at": now(),
        "mmlongbench": {"repo": MMLB_REPO, "revision": MMLB_REVISION, "dropped_overlap": list(OVERLAP),
                        "dropped_failed_download": list(FAILED_DOWNLOADS), "documents": mmlb_documents,
                        "word_for_word_eligible": word_for_word_eligible},
        "mixed": {"seed": SEED, "image_percent": IMAGE_PERCENT, "dpi": IMAGE_DPI, "documents": mixed_documents,
                  "gold_located": gold_located},
        "question_lists": lists}, indent=2), encoding="utf-8")
    pdfs = [PROJECT_ROOT / entry["pdf"] for entry in mixed_documents]
    stack = {"agent_mode": "rq6_freeze", "mmlb": {"documents": len(mmlb_documents), "questions": len(mmlb_rows)},
             "mixed": {"documents": len(mixed_documents), "questions": len(mixed_rows)}}
    from scripts.p1_cuad_select import CUAD_JSON
    record = manifest.build_manifest(agent_run_id(), SPEC, stack, [MMLB_PARQUET, CUAD_JSON, AT4_PICKS],
                                     [*outputs, MANIFEST, *pdfs], {}, machine)
    path = manifest.write_manifest(record)
    print(f"frozen: mmlb {len(mmlb_documents)} documents, {len(mmlb_rows)} questions | mixed {len(mixed_documents)} "
          f"documents, {len(mixed_rows)} questions -> {project_path(OUTPUT)}, {project_path(MANIFEST)}\nrun record: "
          f"{project_path(path)}")


# ---------- trial selection ----------

def questions_file(limit=None):
    """data/rq6/questions.csv, or for a trial a copy holding the trial questions (trial_questions) in data/rq6/trial3/."""
    full = OUTPUT / ALL_QUESTIONS
    if not full.exists():
        raise SystemExit("no frozen question lists: run freeze first")
    if not limit:
        return full
    frame = pd.read_csv(full, dtype=str, keep_default_na=False)
    trial = trial_questions(frame, limit)
    path = TRIAL / f"questions_limit{limit}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    trial.to_csv(path, index=False)
    return path


def trial_questions(frame, limit):
    """Per kind, in frozen order: for each TRIAL_COVERAGE case not yet covered, the first question meeting it (from a
    document already picked when one has it), then further questions from the picked documents up to `limit`."""
    picked = []
    for kind, group in frame.groupby("kind", sort=False):
        rows, chosen = group.to_dict("records"), []
        for case in TRIAL_COVERAGE.get(kind, {}).values():
            if any(case(row) for row in chosen):
                continue
            documents = {row["pdf"] for row in chosen}
            meeting = [row for row in rows if case(row) and row not in chosen]
            chosen += sorted(meeting, key=lambda row: row["pdf"] not in documents)[:1]
        documents = {row["pdf"] for row in chosen} or {rows[0]["pdf"]}
        chosen += [row for row in rows if row["pdf"] in documents and row not in chosen][:max(0, limit - len(chosen))]
        picked += sorted(chosen, key=rows.index)
    return pd.DataFrame(picked, columns=frame.columns)


def place(limit, records_dir):
    """(data root, records dir): a trial writes to data/rq6/trial and runs/tests only."""
    return (TRIAL, manifest.RUNS_DIR / "tests") if limit else (OUTPUT, Path(records_dir))


# ---------- index and contexts ----------

def extraction(pdf, pdf_sha, parser, reason, cache_root, logger):
    """The parser's extraction of the PDF, parsed once and shared by every setup that uses this parser."""
    path = Path(cache_root) / pdf_sha / f"extraction_{parser}.json"
    with logger.stage("parse") as stage:
        stage.update(parser=parser, cached=path.exists())
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        if parser == "docling":
            refuse_changed_weights()
        document = parse(pdf, parser, pdf.stem, reason)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    return document


def chunk(document, name, run_id, source):
    """As pipeline.build chunks: the study's chunker function and chunk_document, layer-1 report."""
    from src.chunk.base import chunk_document
    from src.chunk.chunkers import CHUNKERS
    from src.common.validate import layer1_report, load_validator
    setup = SETUPS[name]
    entry = CHUNKERS[setup["chunker"]]
    nodes = entry["nodes"](document) if "nodes" in entry else None
    prefix_budget = int(entry["prefix_share"] * setup["settings"]["T"]) if "prefix_share" in entry else None
    spans = entry["function"](document, **setup["settings"])
    chunk_doc = chunk_document(document, spans, chunker_info(name), run_id, source, setup["prefix"], nodes, prefix_budget)
    chunk_doc["quality"]["layer1"] = layer1_report(chunk_doc, document["text"], load_validator())
    return chunk_doc


def open_setup(pdf, name, cache_root, logger, run_id, embed, build=False):
    """Parser choice (fast-mode scan check, or pdfplumber for the baseline), then the cached index of this setup or,
    with build, a new one (parse once per parser, chunk, embed); then its chunks and vectors."""
    from src.agent import index
    setup, pdf = SETUPS[name], Path(pdf)
    pdf_sha = file_sha256(pdf)
    empty_pages, page_count = [], None
    if setup["scan"]:
        with logger.stage("scan_check") as stage:
            stage["cached"] = (Path(cache_root) / pdf_sha / "scan.json").exists()
            empty_pages, page_count = scan(pdf, pdf_sha, cache_root)
            stage.update(pages=page_count, pages_without_text=len(empty_pages))
        parser, reason = choose_parser(True, empty_pages, page_count)
    else:
        parser, reason = "pdfplumber", "baseline: pdfplumber only, no scan check"
    folder = Path(cache_root) / pdf_sha / f"{parser}_{setting_of(name)}"
    with logger.stage("load_index") as stage:
        found = index.cached_index(folder, parser, chunker_info(name))
        stage["cached"] = bool(found)
    if found:
        document, chunk_doc, info = found
    elif not build:
        raise LookupError(f"no complete {name} index in {project_path(cache_root)}: run index first")
    else:
        document = extraction(pdf, pdf_sha, parser, reason, cache_root, logger)
        with logger.stage("chunk") as stage:
            chunk_doc = chunk(document, name, run_id, {"sha256": pdf_sha, "file": pdf.name})
            stage.update(chunks=len(chunk_doc["chunks"]), cached=False)
        with logger.stage("embed") as stage:
            index.save_index(folder, document, chunk_doc, index.index_info(document["parser"], chunker_info(name)), embed)
            stage.update(chunks=len(chunk_doc["chunks"]), cached=False)
    with logger.stage("load_vectors") as stage:
        stage["cached"] = True  # read from the saved index
        chunks = index.load_chunks(folder / "chunks.json")
        vectors = index.chunk_vectors(folder, chunks)
    return {"pdf_sha": pdf_sha, "parser": parser, "reason": reason, "pages": page_count, "empty_pages": empty_pages,
            "folder": folder, "document": document, "chunk_doc": chunk_doc, "chunks": chunks, "vectors": vectors,
            "cache_hit": bool(found)}


def frozen_hashes(manifest_file=MANIFEST):
    """{project path: SHA-256} of every frozen input (amendment (q)): the 126 MMLongBench PDFs, the 50 mixed PDFs and the
    three question lists, as docs/rq6_manifest.json holds them."""
    frozen = json.loads(Path(manifest_file).read_text(encoding="utf-8"))
    found = {project_path(MMLB_DIR / "documents" / document["doc_id"]): document["sha256"]
             for document in frozen["mmlongbench"]["documents"]}
    found |= {document["pdf"]: document["sha256"] for document in frozen["mixed"]["documents"]}
    return found | {path: entry["sha256"] for path, entry in frozen["question_lists"].items()}


def changed_inputs(expected, root=PROJECT_ROOT):
    """{path: problem} for each input that is missing or whose SHA-256 is not the frozen one."""
    problems = {}
    for path, digest in expected.items():
        if not (root / path).is_file():
            problems[path] = "missing"
        elif file_sha256(root / path) != digest:
            problems[path] = "SHA-256 differs from docs/rq6_manifest.json"
    return problems


def refuse_changed(pdfs):
    """Stops before any use when a PDF or the full question list is missing, changed, or not in the frozen manifest."""
    expected = frozen_hashes()
    unknown = {pdf: "not in docs/rq6_manifest.json" for pdf in pdfs if pdf not in expected}
    problems = unknown | changed_inputs({path: expected[path] for path in [*pdfs, project_path(OUTPUT / ALL_QUESTIONS)]
                                         if path in expected})
    if problems:
        raise SystemExit("refused, inputs differ from the frozen manifest: "
                         + "; ".join(f"{path}: {problem}" for path, problem in sorted(problems.items())))


def check(machine):
    """Every frozen input against docs/rq6_manifest.json; exits non-zero on any problem (the Kaggle notebook runs it
    before any stage)."""
    expected = frozen_hashes()
    problems = changed_inputs(expected)
    for path, problem in sorted(problems.items()):
        print(f"{path}: {problem}")
    print(f"checked {len(expected)} frozen inputs on {machine}: {len(expected) - len(problems)} OK, {len(problems)} not")
    if problems:
        raise SystemExit(1)


def refuse_sealed(pdfs):
    sealed = sealed_pdfs(pdfs)
    if sealed:
        raise SystemExit(f"refused, not tuning documents in pdfs/split.csv: {', '.join(sorted(sealed.values()))}")


def index_documents(names, records_dir, machine, limit=None, embed=None):
    from src.agent import index
    from src.agent.ask import load_embedder
    from src.common.cost_logger import CostLogger
    from src.eval.embed import EMBEDDER
    embed = embed or index.embed
    root, records_dir = place(limit, records_dir)
    questions_path = questions_file(limit)
    questions = pd.read_csv(questions_path, dtype=str, keep_default_na=False)
    kinds = dict(zip(questions["pdf"], questions["kind"]))
    pdfs = list(kinds)
    refuse_sealed(pdfs)
    refuse_changed(pdfs)
    for name in names:
        logger, run_id, started = CostLogger(), session_id(records_dir, machine), now()
        load_embedder(embed, logger)
        documents, failures = [], []
        for pdf in pdfs:
            start = len(logger.stages)
            try:
                session = open_setup(pdf, name, root / "cache", logger, run_id, embed, build=True)
                documents.append({"pdf": pdf, "kind": kinds[pdf], "pdf_sha256": session["pdf_sha"],
                                  "parser": session["parser"], "parser_reason": session["reason"],
                                  "pages": session["pages"], "pages_without_text": session["empty_pages"],
                                  "cache_hit": session["cache_hit"], "chunks": len(session["chunks"]),
                                  "folder": project_path(session["folder"])})
            except Exception as error:  # a failure is recorded, never re-run silently
                failures.append({"pdf": pdf, "reason": f"{type(error).__name__}: {error}"})
            tag(logger, start, pdf=pdf, kind=kinds[pdf])
        stack = {"agent_mode": "rq6_index", "setup": name, "chunker": chunker_info(name), "setting": setting_of(name),
                 "scan_check": SETUPS[name]["scan"], "embedder": EMBEDDER, "root": project_path(root),
                 "cache_root": project_path(root / "cache"), "started_at": started, "ended_at": now(),
                 "documents": documents, "failures": failures, "model_weights": model_weights()}
        folders = [PROJECT_ROOT / entry["folder"] for entry in documents]  # the index, plus the shared scan and extraction
        outputs = sorted({path for folder in folders for path in [*folder.iterdir(), *folder.parent.iterdir()]
                          if path.is_file()})
        record = write_record(manifest.build_manifest(run_id, SPEC, stack, [questions_path], outputs, logger.summary(),
                                                      machine), records_dir)
        print(f"index {name}: {len(documents)} documents ({sum(not entry['cache_hit'] for entry in documents)} built), "
              f"{len(failures)} failed\nrun record: {project_path(record)}")
        if failures:  # amendment (w): stop at the first setup with a failure; the next step never runs on it
            raise SystemExit(f"index {name}: {len(failures)} documents failed (listed in the run record); stopped")


def context_fields(question, session, embed):
    """The saved fields of one context: retrieval from the open index as contexts writes them."""
    from src.agent import index
    context, used, read, spans = index.retrieve(question, embed([question])[0], session["chunks"], session["vectors"],
                                                session["document"]["text"], BUDGET, session["document"]["pages"])
    return {"parser": session["parser"], "context": context, "tokens_read": int(used),
            "chunk_ids": [session["chunk_doc"]["chunks"][position]["chunk_id"] for position in read], "read_spans": spans}


def kaggle_index_records(records=KAGGLE_INDEX_RECORDS):
    return [json.loads((manifest.RUNS_DIR / f"{run_id}.json").read_text(encoding="utf-8")) for run_id in records]


@cache
def refuse_changed_weights():
    """Before Docling runs: the model weights on this machine must equal those in the Kaggle index records; refuses
    when they differ or when those records carry none (once per process)."""
    recorded = [record["stack"].get("model_weights") for record in kaggle_index_records()]
    if not all(recorded):
        raise SystemExit(f"Docling refused: the Kaggle index records {', '.join(KAGGLE_INDEX_RECORDS)} carry no model "
                         "weights to compare with")
    current = model_weights()
    differing = sorted({name for weights in recorded for name in weights.keys() | current.keys()
                        if weights.get(name) != current.get(name)})
    if differing:
        raise SystemExit(f"Docling refused: model weights differ from the Kaggle index records: {', '.join(differing)}")


def model_weights():
    """The model weights Docling can use on this machine (amendment (w)): each Hugging Face snapshot of a docling-project
    repo, named by its revision, the Docling and EasyOCR model folders and RapidOCR's packaged models, every file with
    its SHA-256. Folders that do not exist are left out."""
    from importlib.util import find_spec
    from huggingface_hub.constants import HF_HUB_CACHE
    folders = {f"huggingface:{repo.name.removeprefix('models--').replace('--', '/')}@{snapshot.name}": snapshot
               for repo in Path(HF_HUB_CACHE).glob("models--docling-project--*") for snapshot in (repo / "snapshots").glob("*")}
    folders |= {"docling_cache": Path.home() / ".cache" / "docling" / "models",
                "easyocr": Path.home() / ".EasyOCR" / "model"}
    rapidocr = find_spec("rapidocr")
    if rapidocr and rapidocr.origin:
        folders["rapidocr"] = Path(rapidocr.origin).parent / "models"
    return {name: {str(path.relative_to(folder)): file_sha256(path) for path in sorted(folder.rglob("*")) if path.is_file()}
            for name, folder in sorted(folders.items()) if folder.is_dir()}


def contexts(names, records_dir, machine, limit=None, embed=None, rerun_failures=False):
    """A context per question and setup, appended; qids already saved are skipped. rerun_failures: only the qids whose
    line in force is a recorded failure, each new line marked replaces_failure; the failure lines stay in the file
    (clarification (y))."""
    from src.agent import index
    from src.agent.ask import load_embedder
    from src.common.cost_logger import CostLogger
    from src.eval.embed import EMBEDDER
    embed = embed or index.embed
    root, records_dir = place(limit, records_dir)
    questions_path = questions_file(limit)
    questions = read_questions(questions_path)
    refuse_sealed(list(dict.fromkeys(row["pdf"] for row in questions)))
    refuse_changed(list(dict.fromkeys(row["pdf"] for row in questions)))
    for name in names:
        output = root / name / CONTEXTS
        dropped = drop_partial_line(output)
        if dropped:
            print(f"dropped a half-written last line of {project_path(output)} ({dropped['bytes']} bytes, kept in "
                  f"{dropped['kept_in']}); its qid is retrieved again")
        saved = {line["qid"]: line for line in read_lines(output)}
        if rerun_failures:
            todo = [row for row in questions if "failure" in saved.get(row["qid"], {})]
            if not todo:
                raise SystemExit(f"contexts {name}: no recorded failure to re-run in {project_path(output)}")
        else:
            todo = [row for row in questions if row["qid"] not in saved]
        run_id, started = session_id(records_dir, machine), now()
        continues = previous_session(records_dir, "rq6_contexts", output)
        opening = {"agent_mode": "rq6_contexts", "setup": name, "root": project_path(root), "output": project_path(output),
                   "continues": continues, "started_at": started, "dropped_partial_line": dropped,
                   "rerun_failures": rerun_failures}
        record = start_session(records_dir, run_id, SPEC, opening, [questions_path], [output], machine, "test_rq6_")
        logger, done, failures, current = CostLogger(), [], [], (None, None)
        if todo:
            load_embedder(embed, logger)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("a", encoding="utf-8") as handle:
            for row in todo:
                base = ({key: row[key] for key in ("qid", "pdf", "kind", "question", "gold")} | {"setup": name}
                        | ({"replaces_failure": True} if rerun_failures else {}))
                start = len(logger.stages)
                try:
                    if current[0] != row["pdf"]:  # one open index at a time; questions come grouped by PDF
                        current = (row["pdf"], open_setup(row["pdf"], name, root / "cache", logger, run_id, embed))
                    session = current[1]
                    with logger.stage("retrieve") as stage:
                        stage["cached"] = False
                        line = {**base, **context_fields(row["question"], session, embed)}
                    done.append(row["qid"])
                except Exception as error:  # recorded and reported, never re-run silently
                    line = {**base, "failure": f"{type(error).__name__}: {error}"}
                    failures.append({"qid": row["qid"], "reason": line["failure"]})
                tag(logger, start, qid=row["qid"], kind=row["kind"])
                append_line(handle, line)
        stack = {**opening, "setting": setting_of(name), "budget": BUDGET, "embedder": EMBEDDER,
                 "questions": project_path(questions_path), "ended_at": now(),
                 "skipped_already_saved": len(questions) - len(todo), "qids_done": done, "failures": failures}
        end_session(record, run_id, SPEC, stack, [questions_path], [output], logger.summary(), machine, "finished")
        print(f"contexts {name}: {len(done)} new, {len(failures)} failed, {stack['skipped_already_saved']} skipped as "
              f"saved -> {project_path(output)}\nrun record: {project_path(record)}")
        if failures:  # amendment (w): stop at the first setup with a failure
            raise SystemExit(f"contexts {name}: {len(failures)} questions failed (listed in the run record); stopped")


# ---------- Kaggle outputs into place (clarification (y)) ----------

def zip_hashes(archive):
    """{member path: SHA-256} of every file in the archive."""
    import hashlib
    import zipfile
    with zipfile.ZipFile(archive) as opened:
        return {name: hashlib.sha256(opened.read(name)).hexdigest() for name in opened.namelist() if not name.endswith("/")}


def recorded_hashes(records):
    """{path: SHA-256} of every output the records name; the newest record naming a path gives its hash."""
    found = {}
    for record in sorted(records, key=lambda record: record["created_at"]):
        found |= record.get("output_sha256", {})
    return found


def placement(source, target):
    """(files to copy {relative path: source file}, already in place [paths], problems {path: problem}). Each file under
    PLACED must equal its member of the outputs zip and, when a Kaggle record names it as output, the newest such
    record's hash; a file already in the target must have the same SHA-256 (it is then left as it is)."""
    source, target = Path(source), Path(target)
    files = {path.relative_to(source).as_posix(): path for folder in PLACED for path in sorted((source / folder).rglob("*"))
             if path.is_file()}
    zipped = {name: digest for name, digest in zip_hashes(source / KAGGLE_ZIP).items() if name.startswith(PLACED)}
    recorded = {name: digest for name, digest in recorded_hashes(
        [json.loads(path.read_text(encoding="utf-8")) for path in sorted((source / "runs").glob("*.json"))]).items()
        if name.startswith(PLACED)}
    digests = {name: file_sha256(path) for name, path in files.items()}
    problems = {name: "in the zip, not extracted" for name in zipped if name not in files}
    problems |= {name: "differs from the zip" if name in zipped else "not in the zip"
                 for name, digest in digests.items() if zipped.get(name) != digest}
    problems |= {name: "differs from its Kaggle run record" for name, digest in digests.items()
                 if name in recorded and recorded[name] != digest}
    problems |= {name: "in the Kaggle run records, not in the download" for name in recorded if name not in files}
    present = {name for name in files if (target / name).exists()}
    problems |= {name: "already in place with other content; never overwritten" for name in present
                 if file_sha256(target / name) != digests[name]}
    return {name: path for name, path in files.items() if name not in present}, sorted(present), problems


def refuse_changed_index(names):
    """Every saved index file of these setups must still have the SHA-256 its Kaggle index record lists."""
    changed = sorted(path for record in kaggle_index_records() if record["stack"]["setup"] in names
                     for path, digest in record["output_sha256"].items()
                     if not (PROJECT_ROOT / path).is_file() or file_sha256(PROJECT_ROOT / path) != digest)
    if changed:
        raise SystemExit(f"verify refused: {len(changed)} saved index files differ from the Kaggle index records, "
                         f"first {changed[0]}")


def compare_contexts(locked, recomputed):
    """identical, order_only (same chunks read, other order) or chunk_set (other chunks read)."""
    if all(locked.get(field) == recomputed.get(field) for field in CONTEXT_FIELDS):
        return "identical"
    return "order_only" if set(locked["chunk_ids"]) == set(recomputed["chunk_ids"]) else "chunk_set"


def verify_contexts(names, scratch, machine, embed=None):
    """Scratch check: each setup's contexts recomputed from its saved indexes (checked against the Kaggle index records,
    never rebuilt) into <scratch>/<setup>/contexts.jsonl, compared line by line with the locked data/rq6/<setup>/
    contexts.jsonl (lines in force with a context). Writes nothing under data/rq6; record in runs/tests."""
    from src.agent import index
    from src.agent.ask import load_embedder
    from src.common.cost_logger import CostLogger
    embed = embed or index.embed
    scratch = Path(scratch).resolve()
    if scratch.is_relative_to(OUTPUT.resolve()):
        raise SystemExit(f"verify refused: {scratch} is inside {project_path(OUTPUT)}; give a scratch folder outside it")
    questions_path = questions_file()
    questions = {row["qid"]: row for row in read_questions(questions_path)}
    pdfs = list(dict.fromkeys(row["pdf"] for row in questions.values()))
    refuse_sealed(pdfs)
    refuse_changed(pdfs)
    refuse_changed_index(names)
    outputs = [scratch / name / CONTEXTS for name in names] + [scratch / "verify_summary.json"]
    refuse_existing(outputs, "verify")
    logger, records_dir = CostLogger(), manifest.RUNS_DIR / "tests"
    run_id = session_id(records_dir, machine)
    load_embedder(embed, logger)
    summary = {}
    for name, output in zip(names, outputs):
        locked = {line["qid"]: line for line in current_lines(read_lines(OUTPUT / name / CONTEXTS)) if "context" in line}
        rows = sorted((questions[qid] for qid in locked), key=lambda row: row["pdf"])
        output.parent.mkdir(parents=True, exist_ok=True)
        verdicts, current = {}, (None, None)
        with output.open("x", encoding="utf-8") as handle:
            for row in rows:
                if current[0] != row["pdf"]:
                    current = (row["pdf"], open_setup(row["pdf"], name, OUTPUT / "cache", logger, run_id, embed))
                line = {"qid": row["qid"], **context_fields(row["question"], current[1], embed)}
                verdicts[row["qid"]] = compare_contexts(locked[row["qid"]], line)
                append_line(handle, line | {"verdict": verdicts[row["qid"]]})
        counts = pd.Series(verdicts, dtype=str).value_counts()
        summary[name] = {"compared": len(verdicts), **{verdict: int(counts.get(verdict, 0))
                                                       for verdict in ("identical", "order_only", "chunk_set")},
                         "differing_qids": sorted(qid for qid, verdict in verdicts.items() if verdict != "identical")}
        print(f"verify {name}: " + ", ".join(f"{key} {value}" for key, value in summary[name].items()
                                             if key != "differing_qids"))
    outputs[-1].write_text(json.dumps(summary, indent=2), encoding="utf-8")
    inputs = [questions_path, *(OUTPUT / name / CONTEXTS for name in names)]
    stack = {"agent_mode": "rq6_verify_contexts", "setups": list(names), "scratch": str(scratch),
             "index_records": list(KAGGLE_INDEX_RECORDS)}
    record = write_record(manifest.build_manifest(run_id, SPEC, stack, inputs, outputs, logger.summary(), machine),
                          records_dir, "test_rq6_verify_")
    print(f"-> {outputs[-1]}\nrun record: {project_path(record)}")


def place_kaggle(machine, source=KAGGLE_DOWNLOAD, target=PROJECT_ROOT):
    """The Kaggle run records and outputs (A-RQ6-KN01) into runs/ and data/ at the paths the records name, after the
    checks of placement; any problem stops it with nothing copied. Never overwrites; writes its own run record."""
    import shutil
    copy, present, problems = placement(source, target)
    if problems:
        raise SystemExit(f"place-kaggle refused, nothing copied ({len(problems)} problems): "
                         + "; ".join(f"{name}: {problem}" for name, problem in sorted(problems.items())[:20]))
    for name, path in copy.items():
        (Path(target) / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, Path(target) / name)
    run_id = session_id(manifest.RUNS_DIR, machine)
    stack = {"agent_mode": "rq6_place_kaggle", "source": project_path(source), "copied": len(copy),
             "already_in_place_same_sha256": len(present),
             "note": "clarification (y): Kaggle outputs placed unchanged; the Kaggle analyse output is not used"}
    record = write_record(manifest.build_manifest(run_id, SPEC, stack, [Path(source) / KAGGLE_ZIP],
                                                  [Path(target) / name for name in copy], {}, machine), manifest.RUNS_DIR)
    print(f"placed {len(copy)} files, {len(present)} already in place with the same SHA-256\nrun record: "
          f"{project_path(record)}")


# ---------- measures ----------

def normalised(text):
    return " ".join(str(text).lower().split())


def word_for_word(answer, text):
    """The answer inside the text after case and whitespace normalisation."""
    return normalised(answer) in normalised(text)


def evidence_page_hit(read_spans, evidence_pages):
    """True if any read part has text from an annotated evidence page (pages from 1)."""
    return bool({page for span in read_spans for page in span["pages"]} & set(evidence_pages))


def flag(value):
    return np.nan if value is None else float(value)


def measure_rows(root, questions):
    """One row per question and setup with a context: the retrieval measures of its kind (NaN where not eligible).
    Eligibility comes from the frozen lists, the same for every setup (clarification (g))."""
    rows = []
    for name in SETUPS:
        for line in current_lines(read_lines(root / name / CONTEXTS)):
            if "context" not in line:
                continue
            question = questions[line["qid"]]
            row = {"qid": line["qid"], "pdf": line["pdf"], "kind": line["kind"], "doc_id": question["doc_id"],
                   "domain": question.get("domain", ""), "setup": name, "parser": line["parser"],
                   "tokens_read": line["tokens_read"]}
            if line["kind"] == "mmlb":
                row |= {"answerable": question["answerable"] == "True",
                        "evidence_page_hit": flag(evidence_page_hit(line["read_spans"], json.loads(question["evidence_pages"]))
                                                  if question["page_hit_eligible"] == "True" else None),
                        "word_for_word": flag(word_for_word(question["gold"], line["context"])
                                              if question["word_for_word_eligible"] == "True" else None)}
            else:
                row |= {"on_replaced_page": question["on_replaced_page"] == "True",
                        "gold_contained": flag(contained(line["context"], line["gold"]))}
            rows.append(row)
    return pd.DataFrame(rows)


def stage_rows(records_dir, root):
    """Every index and contexts step of this data root's records: setup, kind, step, seconds, peak RAM, cached."""
    rows = []
    for path in Path(records_dir).glob("*A-*.json"):
        record = json.loads(path.read_text(encoding="utf-8"))
        stack = record["stack"]
        if stack.get("agent_mode") in ("rq6_index", "rq6_contexts") and stack.get("root") == project_path(root):
            rows += [{"setup": stack["setup"], "mode": stack["agent_mode"], "kind": stage.get("kind"),
                      "step": stage["stage"], "seconds": stage["wall_seconds"], "peak_ram_mb": stage.get("peak_ram_mb"),
                      "cached": bool(stage.get("cached"))} for stage in record["costs"].get("stages", [])]
    return pd.DataFrame(rows, columns=["setup", "mode", "kind", "step", "seconds", "peak_ram_mb", "cached"])


def step_summary(stages):
    """Per setup, kind and step (steps that read a cache left out): count, median, 95th percentile, max seconds, peak RAM."""
    ran = stages[~stages["cached"] & stages["kind"].notna()]
    return (ran.groupby(["setup", "kind", "step"])
            .agg(steps=("seconds", "size"), median_seconds=("seconds", "median"),
                 p95_seconds=("seconds", lambda values: values.quantile(0.95)), max_seconds=("seconds", "max"),
                 peak_ram_mb=("peak_ram_mb", "max")).round(3).reset_index())


def current_lines(lines):
    """The line in force per qid: its last one. Only a re-run of recorded failures appends a second line for a qid
    (clarification (y)); the failure lines stay in the file and in their run record."""
    return list({line["qid"]: line for line in lines}.values())


def coverage(lines, qids):
    """'' when the lines hold each qid once, else 'n missing' and/or 'm saved twice'. A qid's earlier recorded failures
    followed by one context or answer (a re-run, clarification (y)) count as once."""
    grouped = {}
    for line in lines:
        grouped.setdefault(line["qid"], []).append(line)
    missing = sum(qid not in grouped for qid in qids)
    twice = sum(len(group) > 1 and ("failure" in group[-1] or any("failure" not in line for line in group[:-1]))
                for group in grouped.values())
    return ", ".join(part for part in (f"{missing} missing" * bool(missing), f"{twice} saved twice" * bool(twice)) if part)


def incomplete(root, qids, setups=tuple(SETUPS), answer_file=None, answer_setups=()):
    """{"<setup> contexts" or "<setup> answers": problem} (amendment (w)): every qid needs one context line (a context or
    a recorded failure) in each setup, and every qid with a context one answer line (an answer or a recorded failure)
    in each answer setup; a qid saved twice is a problem too. {} when complete."""
    problems = {}
    for name in setups:
        lines = read_lines(Path(root) / name / CONTEXTS)
        problems[f"{name} contexts"] = coverage(lines, qids)
        if name in answer_setups:
            answered = read_lines(Path(root) / name / answer_file)
            problems[f"{name} answers"] = coverage(answered, [line["qid"] for line in current_lines(lines)
                                                              if "context" in line])
    return {key: problem for key, problem in problems.items() if problem}


def refuse_incomplete(problems, step):
    if problems:
        raise SystemExit(f"{step} refused, inputs incomplete (nothing written): "
                         + "; ".join(f"{key}: {problem}" for key, problem in problems.items()))


def measures(records_dir, machine, limit=None):
    """Retrieval measures, switch rate, time and peak RAM, into files named by the run id (never overwritten)."""
    root, records_dir = place(limit, records_dir)
    questions_path = questions_file(limit)
    questions = {row["qid"]: row for row in read_questions(questions_path)}
    refuse_incomplete(incomplete(root, questions), "measures")
    run_id = session_id(records_dir, machine)
    outputs = [root / f"{run_id}_{name}" for name in ("measures.csv", "steps.csv", "measures_summary.json")]
    refuse_existing(outputs, "measures")
    frame = measure_rows(root, questions)
    frame.to_csv(outputs[0], index=False)
    steps = step_summary(stage_rows(records_dir, root))
    steps.to_csv(outputs[1], index=False)
    columns = ("evidence_page_hit", "word_for_word", "gold_contained", "tokens_read")
    per_document = frame.drop_duplicates(["setup", "pdf"])
    failed = failure_counts(root, answer_setups=())
    summary = {
        "document_means": {name: {kind: {column: document_mean(group, column) for column in columns
                                         if column in group and group[column].notna().any()}
                                  for kind, group in by_setup.groupby("kind")}
                           for name, by_setup in frame.groupby("setup")},
        "questions": {name: {kind: int(len(group)) for kind, group in by_setup.groupby("kind")}
                      for name, by_setup in frame.groupby("setup")},
        "switch_to_docling": {name: {kind: round(float((group["parser"] == "docling").mean()), 3)
                                     for kind, group in by_setup.groupby("kind")}
                              for name, by_setup in per_document.groupby("setup")},
        "context_failures": {name: counts["contexts"] for name, counts in failed.items()},
        "context_failures_replaced_by_rerun": {name: counts["contexts_replaced_by_rerun"] for name, counts in failed.items()}}
    outputs[2].write_text(json.dumps(summary, indent=2), encoding="utf-8")
    inputs = [questions_path, *(root / name / CONTEXTS for name in SETUPS)]
    record = write_record(manifest.build_manifest(run_id, SPEC, {"agent_mode": "rq6_measures", "root": project_path(root)},
                                                  inputs, outputs, {}, machine), records_dir)
    print(json.dumps({key: summary[key] for key in ("document_means", "switch_to_docling", "context_failures")}),
          f"\n-> {', '.join(project_path(path) for path in outputs)}\nrun record: {project_path(record)}")


# ---------- answers ----------

def answers(name, records_dir, machine, limit=None):
    """Gemini answers from the saved contexts of setup 1 or 2, by test4_llm.answers (model, prompt, settings, pacing,
    continues as in agent test 4); keys GEMINI_KEY_1..n in turn when set (amendment (o)). A per-minute limit is waited
    out (60 s, up to MINUTE_WAITS in a row), a daily limit moves to the next key, and the session stops non-zero only
    when the last key's daily limit is reached or the waits run out (clarification (y))."""
    from src.agent import providers, test4_llm
    if name not in ANSWER_SETUPS:
        raise SystemExit(f"answers only for {', '.join(ANSWER_SETUPS)}")
    root, records_dir = place(limit, records_dir)
    keys = providers.gemini_key_entries(test4_llm.MODELS["gemini"]["model"])  # GEMINI_KEY_1..n, else gemini-a
    test4_llm.answers("gemini", questions_file(limit), root / name, records_dir, machine, mode="rq6_answers_gemini",
                      test_prefix="test_rq6_", gemini_entries=keys or None, minute_waits=MINUTE_WAITS)


# ---------- analyse ----------

def answer_rows(root, questions, file=MODELS["gemini"]["file"], setups=ANSWER_SETUPS):
    """One row per answered question of setups 1 and 2 (or the given setups and answer file): F1, answer contained and
    not found on answerable questions; on "Not answerable" questions, whether the answer is "not found"."""
    rows = []
    for name in setups:
        for line in read_lines(root / name / file):
            if "answer" not in line:
                continue
            question = questions[line["qid"]]
            not_found = line["answer"].strip().lower().startswith("not found")
            answerable = question["kind"] == "mixed" or question["answerable"] == "True"
            row = {"qid": line["qid"], "setup": name}
            if answerable:
                row |= {"f1": token_f1(line["answer"], question["gold"]),
                        "answer_contained": float(contained(line["answer"], question["gold"])), "not_found": float(not_found)}
            else:
                row["unanswerable_not_found"] = float(not_found)
            rows.append(row)
    return pd.DataFrame(rows, columns=["qid", "setup", "f1", "answer_contained", "not_found", "unanswerable_not_found"])


def stopped_at_cap(root, file=MODELS["gemini"]["file"], setups=ANSWER_SETUPS):
    """Per setup: answered lines, those Gemini stopped at the output cap (finish reason MAX_TOKENS) and those saved
    without a finish reason (clarification (v))."""
    counts = {}
    for name in setups:
        answered = [line for line in read_lines(root / name / file) if "answer" in line]
        counts[name] = {"answered": len(answered),
                        "max_tokens": sum(line.get("finish_reason") == "MAX_TOKENS" for line in answered),
                        "no_finish_reason": sum(line.get("finish_reason") is None for line in answered)}
    return counts


def paired_bootstrap(frame, column):
    """Tool minus baseline over the frozen eligible questions that have a context (and answer) in both setups, so a
    recorded failure is left out of the pair: document means of the difference, 2,000 document resamples (seed 42),
    95% interval, two-sided p (bootstrap_p). None without paired questions."""
    if column not in frame:
        return None
    wide = frame.dropna(subset=[column]).pivot(index=["pdf", "qid"], columns="setup", values=column)
    wide = wide.reindex(columns=list(ANSWER_SETUPS)).dropna()
    if wide.empty:
        return None
    difference = (wide["tool"] - wide["baseline"]).groupby(level="pdf").mean()
    means = resampled_means(difference.to_numpy()[:, None], np.random.default_rng(SEED))[:, 0]
    low, high = np.quantile(means, [(1 - LEVEL) / 2, (1 + LEVEL) / 2])
    return {"documents": len(difference), "questions": len(wide), "difference": round(float(difference.mean()), 4),
            "low": round(float(low), 4), "high": round(float(high), 4),
            "p": bootstrap_p(means)}


def bootstrap_p(means):
    """Two-sided bootstrap p exactly as in RQ1-RQ5 (scripts/rq5_chunker_compare.py; clarification (m)); 0 when no
    resample crosses zero."""
    return float(min(1.0, 2 * min((means <= 0).mean(), (means >= 0).mean())))


def p_text(p, comparisons=1, resamples=RESAMPLES):
    """The paper's display rule (paper_ieee/scripts/make_artifacts.py, holm_text): a p of 0 is shown as below
    2 / resamples x comparisons, rounded up to two places."""
    return f"{p:.4f}" if p > 0 else f"< {math.ceil(2 / resamples * comparisons * 100) / 100:.2f}"


def holm_adjust(results):
    """Holm over the comparisons that have a p (unrounded), adding holm_p and the shown values."""
    tested = [result for result in results if "p" in result]
    for result, holm_p in zip(tested, holm(np.array([result["p"] for result in tested])) if tested else []):
        result |= {"holm_p": float(holm_p), "p_shown": p_text(result["p"]),
                   "holm_p_shown": p_text(float(holm_p), len(tested))}
    return tested


NOT_LOCATED = "location_not_determined"


def page_type(question):
    """Clarifications (k) and (l): replaced_page (gold located in the original on a replaced page), image_free_page
    (located only on pages that keep their text layer) or, not located, the third group of note (ff) 7."""
    if question["on_replaced_page"] == "True":
        return "replaced_page"
    return "image_free_page" if question["gold_pages"] not in ("", "[]") else NOT_LOCATED


PAGE_TYPE_MEASURES = ("gold_contained", "f1", "answer_contained", "not_found")
ANSWER_MEASURES = ("f1", "answer_contained", "not_found", "unanswerable_not_found")
ELIGIBLE = {"evidence_page_hit": lambda question: question["page_hit_eligible"] == "True",
            "word_for_word": lambda question: question["word_for_word_eligible"] == "True",
            "gold_contained": lambda question: question["kind"] == "mixed",
            "unanswerable_not_found": lambda question: question["kind"] == "mmlb" and question["answerable"] == "False"}
ANSWERABLE = lambda question: question["kind"] == "mixed" or question["answerable"] == "True"


def failed_qids(path):
    """qids whose line in force is a recorded failure."""
    return {line["qid"] for line in current_lines(read_lines(path)) if "failure" in line}


def left_out(root, questions, kind, column, answer_file, setups=ANSWER_SETUPS, answers_root=None):
    """Clarification (z): the eligible questions of this comparison left out of it in both setups because of a recorded
    failure in either setup (a context failure, or for answer measures also an answer failure); per setup and in all.
    An answer, also 'not found' from an empty context, is never a failure. answers_root: where the answer files are
    (default root, which holds the contexts)."""
    eligible = ELIGIBLE.get(column, ANSWERABLE)
    per_setup = {}
    for name in setups:
        failed = failed_qids(Path(root) / name / CONTEXTS)
        if column in ANSWER_MEASURES:
            failed |= failed_qids(Path(answers_root or root) / name / answer_file)
        per_setup[name] = {qid for qid in failed if questions[qid]["kind"] == kind and eligible(questions[qid])}
    return {"left_out": len(set().union(*per_setup.values())),
            "left_out_per_setup": {name: len(found) for name, found in per_setup.items()}}


def page_type_results(frame, questions):
    """Clarification (l), descriptive only, outside the Holm family: the mixed-CUAD measures per page type, as document
    means of every setup and as tool minus baseline with its bootstrap interval; note (ff) 7: the questions whose gold
    was not located are kept as a third group (each group has its own seed-42 bootstrap, so the other two are as locked)."""
    mixed = frame[frame["kind"] == "mixed"]
    mixed = mixed.assign(page_type=mixed["qid"].map(lambda key: page_type(questions[key])))
    return {name: {"questions": int(group["qid"].nunique()),
                   "document_means": {setup: {column: document_mean(by_setup, column) for column in PAGE_TYPE_MEASURES
                                              if column in by_setup and by_setup[column].notna().any()}
                                      for setup, by_setup in group.groupby("setup")},
                   "tool_minus_baseline_outside_holm": {column: paired_bootstrap(group, column)
                                                        for column in PAGE_TYPE_MEASURES}}
            for name, group in mixed.groupby("page_type")}


def failure_counts(root, answer_file=MODELS["gemini"]["file"], answer_setups=ANSWER_SETUPS):
    """Recorded failures per setup (amendment (w)): context failures in force in every setup and those a re-run
    replaced (clarification (y)), answer failures in the answer setups."""
    found = {}
    for name in SETUPS:
        lines = read_lines(Path(root) / name / CONTEXTS)
        in_force = sum("failure" in line for line in current_lines(lines))
        found[name] = {"contexts": in_force, "contexts_replaced_by_rerun": sum("failure" in line for line in lines) - in_force,
                       **({"answers": sum("failure" in line for line in read_lines(Path(root) / name / answer_file))}
                          if name in answer_setups else {})}
    return found



def analyse(records_dir, machine, limit=None):
    """Tool minus baseline with Holm over exactly the 10 comparisons of (h), plus the descriptive results, into files
    named by the run id. Refuses, writing nothing, unless every context and answer is saved (amendment (w))."""
    root, records_dir = place(limit, records_dir)
    questions_path = questions_file(limit)
    questions = {row["qid"]: row for row in read_questions(questions_path)}
    answer_file = MODELS["gemini"]["file"]
    if not limit and len(questions) != EXPECTED_QUESTIONS:
        raise SystemExit(f"analyse refused: {len(questions)} questions, the frozen lists hold {EXPECTED_QUESTIONS}")
    refuse_incomplete(incomplete(root, questions, answer_file=answer_file, answer_setups=ANSWER_SETUPS), "analyse")
    retrieval = measure_rows(root, questions)
    frame = retrieval.merge(answer_rows(root, questions), on=["qid", "setup"], how="left")
    llm = MODELS["gemini"]["model"]
    results = [{"kind": kind, "measure": column, **(paired_bootstrap(frame[frame["kind"] == kind], column) or {}),
                **left_out(root, questions, kind, column, answer_file),
                "llm": llm if column in ANSWER_MEASURES else None}
               for kind, column in COMPARISONS]
    tested = holm_adjust(results)
    if len(tested) != HOLM_FAMILY:
        lacking = [f"{result['kind']} {result['measure']}" for result in results if "p" not in result]
        raise SystemExit(f"analyse refused: Holm needs all {HOLM_FAMILY} comparisons of clarification (h); without "
                         f"paired questions: {', '.join(lacking)}; nothing written")
    run_id = session_id(records_dir, machine)
    outputs = [root / f"{run_id}_{name}" for name in ("analysis_rows.csv", "analysis_comparisons.csv", "analysis.json")]
    refuse_existing(outputs, "analyse")
    frame.to_csv(outputs[0], index=False)
    comparisons = pd.DataFrame(results)
    comparisons.to_csv(outputs[1], index=False)
    columns = ("evidence_page_hit", "word_for_word", "gold_contained", "tokens_read")
    descriptive = {name: {kind: {column: document_mean(group, column) for column in columns
                                 if column in group and group[column].notna().any()}
                          for kind, group in by_setup.groupby("kind")}
                   for name, by_setup in retrieval.groupby("setup")}
    result = {"tool_minus_baseline": {"resamples": RESAMPLES, "seed": SEED, "level": LEVEL, "holm_over": len(tested),
                                      "comparisons": results},
              "retrieval_document_means_all_setups": descriptive,
              "mixed_by_page_type_descriptive": page_type_results(frame, questions),
              "failures": failure_counts(root, answer_file),
              "answers_stopped_at_max_tokens": {"max_output_tokens": MAX_OUTPUT_TOKENS,
                                                "setups": stopped_at_cap(root)}}
    outputs[2].write_text(json.dumps(result, indent=2), encoding="utf-8")
    inputs = [questions_path, *(root / name / CONTEXTS for name in SETUPS),
              *(root / name / answer_file for name in ANSWER_SETUPS)]
    record = write_record(manifest.build_manifest(run_id, SPEC,
                                                  {"agent_mode": "rq6_analyse", "root": project_path(root)},
                                                  inputs, outputs, {}, machine), records_dir)
    print(comparisons.to_string(index=False), f"\n-> {', '.join(project_path(path) for path in outputs)}\n"
          f"run record: {project_path(record)}")


def main():
    arg_parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arg_parser.add_argument("step", choices=("freeze", "check", "index", "contexts", "measures", "answers", "analyse",
                                             "place-kaggle"))
    arg_parser.add_argument("--setup", nargs="+", choices=tuple(SETUPS), help="index, contexts: default all; answers: one")
    arg_parser.add_argument("--records-dir", default=str(manifest.RUNS_DIR))
    arg_parser.add_argument("--limit", type=int, help="trial: first N documents and questions per kind; runs/tests only")
    arg_parser.add_argument("--machine", default="laptop")
    arg_parser.add_argument("--rerun-failures", action="store_true",
                            help="contexts: only qids whose saved line is a recorded failure (clarification (y))")
    arg_parser.add_argument("--verify-dir", help="contexts: recompute from the saved indexes into this scratch folder "
                                                 "(outside data/rq6) and compare with the locked contexts; writes "
                                                 "nothing under data/rq6")
    args = arg_parser.parse_args()
    names = args.setup or list(SETUPS)
    if args.step == "freeze":
        if args.limit:
            arg_parser.error("freeze has no trial")
        freeze(args.machine)
    elif args.step == "check":
        check(args.machine)
    elif args.step == "place-kaggle":
        place_kaggle(args.machine)
    elif args.step == "index":
        index_documents(names, args.records_dir, args.machine, args.limit)
    elif args.step == "contexts" and args.verify_dir:
        if args.limit or args.rerun_failures:
            arg_parser.error("--verify-dir takes neither --limit nor --rerun-failures")
        verify_contexts(names, args.verify_dir, args.machine)
    elif args.step == "contexts":
        contexts(names, args.records_dir, args.machine, args.limit, rerun_failures=args.rerun_failures)
    elif args.step == "measures":
        measures(args.records_dir, args.machine, args.limit)
    elif args.step == "analyse":
        analyse(args.records_dir, args.machine, args.limit)
    elif not args.setup or len(args.setup) != 1:
        arg_parser.error("answers needs one --setup: tool or baseline")
    else:
        answers(args.setup[0], args.records_dir, args.machine, args.limit)


if __name__ == "__main__":
    main()
