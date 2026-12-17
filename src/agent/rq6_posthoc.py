"""RQ6 analyses of spec v1.2 note (ff), post hoc and descriptive, outside every Holm family. Each step writes files named
by its run id into data/rq6/posthoc/ (never overwritten) and a run record (A-LOCAL-<date>-n). From the repo root:
    .venv/bin/python -m src.agent.rq6_posthoc oracle                 (ff) 4: RQ1's oracle on the RQ6 PDFs (no API)
    .venv/bin/python -m src.agent.rq6_posthoc doc-types              (ff) 5: tool minus baseline per document type (no API)
    .venv/bin/python -m src.agent.rq6_posthoc closed-book-sample     (ff) 8: the 100-question stratified sample (no API)
    .venv/bin/python -m src.agent.rq6_posthoc closed-book-answers --sample <run id>   Gemini, empty context (API; resumes)
    .venv/bin/python -m src.agent.rq6_posthoc closed-book-analyse --sample <run id>   scores, next to tool and baseline
    .venv/bin/python -m src.agent.rq6_posthoc key-check                (kk) 13: one Gemini call; prints OK or the error code
    .venv/bin/python -m src.agent.rq6_posthoc memory-answers --sample <run id>   (kk) 13: Gemini, own knowledge (API; resumes)
    .venv/bin/python -m src.agent.rq6_posthoc memory-analyse --sample <run id>   scores, next to tool, baseline, closed-book
Inputs are the locked RQ6 files (measures A-LOCAL-20261209-4, analysis rows A-LOCAL-20261209-5, the contexts, Gemini
and Haiku answers, the scan checks in data/rq6/cache); no document content is printed."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.p4_analyse import resampled_means
from scripts.rq1_mc_sensitivity import SEEDS, split_half_random
from src.agent import haiku, rq6
from src.agent.test4_llm import CONTEXTS, MODELS, document_mean, read_lines, read_questions, refuse_existing, session_id
from src.common import manifest
from src.common.manifest import PROJECT_ROOT, file_sha256, project_path
from src.eval.stats import LEVEL, SEED

SPEC = "spec_v1.2-ff"
POSTHOC = rq6.OUTPUT / "posthoc"
CLOSED_BOOK = rq6.OUTPUT / "closed_book"
MEASURES = rq6.OUTPUT / "A-LOCAL-20261209-4_measures.csv"
ANALYSIS_ROWS = rq6.OUTPUT / "A-LOCAL-20261209-5_analysis_rows.csv"
CACHE = rq6.OUTPUT / "cache"
GEMINI_FILE = MODELS["gemini"]["file"]
QUANTILES = [(1 - LEVEL) / 2, (1 + LEVEL) / 2]

# (ff) 4: the four setups with identical parsed text (the baseline uses another parser); measure -> question kind.
ORACLE_SETUPS = ("tool", "top_method1_tree", "top_recursive", "top_fixed_token")
ORACLE_MEASURES = {"evidence_page_hit": "mmlb", "gold_contained": "mixed"}
# (ff) 5: document types by file, from the tool's scan check.
NO_TEXT, DOCLING_SOME_TEXT, PDFPLUMBER = "no_text_layer", "docling_some_text", "pdfplumber"
RETRIEVAL = ("evidence_page_hit", "word_for_word", "gold_contained", "tokens_read")
ANSWER_MEASURES = ("f1", "answer_contained", "not_found", "unanswerable_not_found")
# (ff) 8: sets in sampling order, and the sample size.
SETS = ("mmlb_answerable", "mmlb_unanswerable", "mixed")
SAMPLE_SIZE = 100
CLOSED_SETUP = "closed_book"


def question_set(question):
    if question["kind"] == "mixed":
        return "mixed"
    return "mmlb_answerable" if question["answerable"] == "True" else "mmlb_unanswerable"


def frozen_questions():
    return {row["qid"]: row for row in read_questions(rq6.questions_file())}


def write(run_id, step, tables, inputs, stack, records_dir, machine, folder=POSTHOC, spec=SPEC, mode=None):
    """Every table to <folder>/<run id>_<name>.csv (refused if one exists), then the run record."""
    outputs = {name: Path(folder) / f"{run_id}_{name}.csv" for name in tables}
    refuse_existing(outputs.values(), step)
    Path(folder).mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(outputs[name], index=False)
    record = rq6.write_record(manifest.build_manifest(run_id, spec, {"agent_mode": mode or f"rq6_ff_{step}", **stack},
                                                      inputs, list(outputs.values()), {}, machine), records_dir)
    print("\n".join(f"-> {project_path(path)}" for path in outputs.values()) + f"\nrun record: {project_path(record)}")


# ---------- (ff) 4: RQ1's oracle on the RQ6 PDFs ----------

def oracle_matrix(measures, column):
    """Questions (doc_id, qid) x the four setups of one 0/1 measure, questions measured in all four only."""
    rows = measures[(measures["kind"] == ORACLE_MEASURES[column]) & measures["setup"].isin(ORACLE_SETUPS)]
    return (rows.dropna(subset=[column]).pivot(index=["doc_id", "qid"], columns="setup", values=column)
            .reindex(columns=list(ORACLE_SETUPS)).dropna())


def oracle_result(questions, rng):
    """RQ1's cross-fitted split-half oracle (200 splits, random tie-break) per document, minus the tool and minus the
    best single (top document mean; ties to the earlier setup in ORACLE_SETUPS); a one-question document gives 0. One
    document bootstrap (2,000 resamples) of both gaps; 'gain detected' only if the lower end is above 0."""
    docs = questions.groupby(level="doc_id").mean()
    best = docs.mean().idxmax()
    gaps = []
    for doc, part in questions.groupby(level="doc_id"):
        oracle = split_half_random(part, rng) if len(part) > 1 else None
        gaps.append([0.0 if oracle is None else oracle - part[name].mean() for name in ("tool", best)])
    gaps = np.array(gaps)
    low, high = np.quantile(resampled_means(gaps, rng), QUANTILES, axis=0)
    sizes = questions.groupby(level="doc_id").size()
    return [{"gap": gap, "baseline": name, "baseline_mean": float(docs[name].mean()), "documents": len(docs),
             "questions": len(questions), "one_question_documents": int((sizes == 1).sum()),
             "gap_mean": float(gaps[:, column].mean()), "low": float(low[column]), "high": float(high[column]),
             "gain_detected": bool(low[column] > 0)}
            for column, (gap, name) in enumerate((("oracle_minus_tool", "tool"), ("oracle_minus_best_single", best)))]


def oracle_rows(measures, seeds):
    return pd.DataFrame([{"measure": column, "seed": seed, **row} for column in ORACLE_MEASURES for seed in seeds
                         for row in oracle_result(oracle_matrix(measures, column), np.random.default_rng(seed))])


def oracle_summary(rows):
    """Per measure and gap: the seed-42 result and the spread over the 20 seeds."""
    main, spread = rows[rows["seed"] == SEED], rows[rows["seed"] != SEED]
    table = []
    for (column, gap), part in spread.groupby(["measure", "gap"], sort=False):
        first = main[(main["measure"] == column) & (main["gap"] == gap)].iloc[0]
        table.append({**first.drop("seed").to_dict(), "seeds": len(part), "gap_min": part["gap_mean"].min(),
                      "gap_max": part["gap_mean"].max(), "low_min": part["low"].min(), "low_max": part["low"].max(),
                      "seeds_gain_detected": int(part["gain_detected"].sum())})
    return pd.DataFrame(table)


def oracle(records_dir, machine, measures_file=MEASURES):
    run_id = session_id(records_dir, machine)
    rows = oracle_rows(pd.read_csv(measures_file), [SEED, *range(1, SEEDS + 1)])
    summary = oracle_summary(rows)
    stack = {"setups": list(ORACLE_SETUPS), "measures": ORACLE_MEASURES, "splits": "200 (p4_analyse.SPLITS)",
             "tie_break": "random among tied setups", "seed": SEED, "seeds": list(range(1, SEEDS + 1))}
    write(run_id, "oracle", {"oracle_seeds": rows, "oracle": summary}, [measures_file], stack, records_dir, machine)
    print(summary.round(4).to_string(index=False))


# ---------- (ff) 5: tool minus baseline per document type ----------

def document_type(scan, tool_parser):
    """(i) no text layer on any page; (ii) routed to Docling with some text; (iii) kept on pdfplumber."""
    if scan["pages"] and len(scan["pages_without_text"]) == scan["pages"]:
        return NO_TEXT
    return DOCLING_SOME_TEXT if tool_parser == "docling" else PDFPLUMBER


def document_types(rows, cache=CACHE):
    """pdf -> type, from the tool's parser and the cached scan check (data/rq6/cache/<sha>/scan.json) of every PDF."""
    tool = rows[rows["setup"] == "tool"].drop_duplicates("pdf").set_index("pdf")["parser"]
    scans = {pdf: Path(cache) / file_sha256(PROJECT_ROOT / pdf) / "scan.json" for pdf in tool.index}
    return ({pdf: document_type(json.loads(path.read_text(encoding="utf-8")), tool[pdf]) for pdf, path in scans.items()},
            sorted(set(scans.values())))


def haiku_rows(questions, setups=tuple(rq6.SETUPS)):
    frame = rq6.answer_rows(haiku.OUTPUT / "rq6", questions, haiku.ANSWER_FILE, list(setups))
    return frame.assign(pdf=frame["qid"].map(lambda key: questions[key]["pdf"]),
                        kind=frame["qid"].map(lambda key: questions[key]["kind"]))


def type_comparisons(frame, llm, measures=None):
    """Tool minus baseline (rq6.paired_bootstrap: document means, 2,000 resamples, seed 42) per kind and measure of the
    comparisons of (h) (or those among measures); empty where the group has no paired question."""
    return [{"llm": llm, "kind": kind, "measure": column, **(rq6.paired_bootstrap(frame[frame["kind"] == kind], column) or {})}
            for kind, column in rq6.COMPARISONS if measures is None or column in measures]


def type_means(frame, source, columns):
    return [{"source": source, "setup": setup, "kind": kind, "measure": column, "documents": int(part.dropna(subset=[column])["pdf"].nunique()),
             "mean": document_mean(part, column)}
            for (setup, kind), part in frame.groupby(["setup", "kind"]) for column in columns
            if column in part and part[column].notna().any()]


def doc_types(records_dir, machine, rows_file=ANALYSIS_ROWS, cache=CACHE):
    questions = frozen_questions()
    rows = pd.read_csv(rows_file)
    answered = haiku_rows(questions)
    types, scans = document_types(rows, cache)
    comparisons, means = [], []
    for group in (NO_TEXT, DOCLING_SOME_TEXT, PDFPLUMBER):
        gemini, claude = rows[rows["pdf"].map(types) == group], answered[answered["pdf"].map(types) == group]
        comparisons += [{"group": group, **row} for row in type_comparisons(gemini, MODELS["gemini"]["model"])
                        + type_comparisons(claude, haiku.MODEL, ANSWER_MEASURES)]
        means += [{"group": group, **row} for row in type_means(gemini, "retrieval", RETRIEVAL)
                  + type_means(gemini, "gemini", ANSWER_MEASURES) + type_means(claude, "haiku", ANSWER_MEASURES)]
    groups = (pd.DataFrame([{"pdf": pdf, "kind": kind, "group": types[pdf]} for pdf, kind in
                            rows.drop_duplicates("pdf")[["pdf", "kind"]].itertuples(index=False)])
              .groupby(["kind", "group"]).size().rename("documents").reset_index())
    inputs = [rq6.questions_file(), rows_file, *sorted((haiku.OUTPUT / "rq6").rglob(haiku.ANSWER_FILE)), *scans]
    run_id = session_id(records_dir, machine)
    stack = {"groups": [NO_TEXT, DOCLING_SOME_TEXT, PDFPLUMBER], "bootstrap": "rq6.paired_bootstrap, 2,000, seed 42",
             "documents_per_group": groups.to_dict("records")}
    write(run_id, "doc_types", {"doc_types_groups": groups, "doc_types_comparisons": pd.DataFrame(comparisons),
                                "doc_types_means": pd.DataFrame(means)}, inputs, stack, records_dir, machine)
    print(groups.to_string(index=False))


# ---------- (ff) 8: closed-book check ----------

def context_lines(name, root=rq6.OUTPUT):
    return {line["qid"]: line for line in rq6.current_lines(read_lines(Path(root) / name / CONTEXTS))}


def eligible(questions, root=rq6.OUTPUT):
    """qid -> set, for the questions with a non-empty context in both tool and baseline."""
    tool, baseline = context_lines("tool", root), context_lines("baseline", root)
    return {key: question_set(question) for key, question in questions.items()
            if tool.get(key, {}).get("context", "").strip() and baseline.get(key, {}).get("context", "").strip()}


def allocation(counts, size=SAMPLE_SIZE):
    """Proportional allocation by largest remainder (ties to the earlier set)."""
    total = sum(counts.values())
    shares = {name: count * size / total for name, count in counts.items()}
    sizes = {name: int(share) for name, share in shares.items()}
    for name in sorted(shares, key=lambda name: (-(shares[name] - sizes[name]), SETS.index(name)))[:size - sum(sizes.values())]:
        sizes[name] += 1
    return sizes


def draw(pool, seed=SEED, size=SAMPLE_SIZE):
    """qid -> set: per set in SETS order, its allocation drawn without replacement from its sorted qids, one generator."""
    rng = np.random.default_rng(seed)
    by_set = {name: sorted(key for key, found in pool.items() if found == name) for name in SETS}
    sizes = allocation({name: len(keys) for name, keys in by_set.items()}, size)
    return {str(key): name for name in SETS for key in rng.choice(by_set[name], sizes[name], replace=False)}


def closed_book_sample(records_dir, machine, root=rq6.OUTPUT, folder=CLOSED_BOOK):
    """The sample's questions (frozen rows, frozen order) and an empty context per question, in
    data/rq6/closed_book/<run id>/, the folder the answers step reads and resumes in."""
    questions = frozen_questions()
    pool = eligible(questions, root)
    sample = draw(pool)
    run_id = session_id(records_dir, machine)
    target = Path(folder) / run_id
    files = [target / "questions.csv", target / CONTEXTS, target / "sample.csv"]
    refuse_existing(files, "closed-book-sample")
    target.mkdir(parents=True)
    frozen = pd.read_csv(rq6.questions_file(), dtype=str, keep_default_na=False)
    keys = [row["qid"] for row in read_questions(rq6.questions_file())]
    frozen.loc[[key in sample for key in keys]].to_csv(files[0], index=False)
    chosen = [questions[key] for key in keys if key in sample]
    files[1].write_text("".join(json.dumps({"qid": row["qid"], "pdf": row["pdf"], "kind": row["kind"], "question": row["question"],
                                            "context": "", "tokens_read": 0, "closed_book": True}, ensure_ascii=False) + "\n"
                                for row in chosen), encoding="utf-8")
    pd.DataFrame([{"qid": row["qid"], "set": sample[row["qid"]]} for row in chosen]).to_csv(files[2], index=False)
    pool_sizes = {name: sum(found == name for found in pool.values()) for name in SETS}
    stack = {"pool": len(pool), "pool_per_set": pool_sizes, "sample_per_set": allocation(pool_sizes), "seed": SEED,
             "rule": "non-empty context in both tool and baseline; proportional allocation, largest remainder"}
    inputs = [rq6.questions_file(), Path(root) / "tool" / CONTEXTS, Path(root) / "baseline" / CONTEXTS]
    record = rq6.write_record(manifest.build_manifest(run_id, SPEC, {"agent_mode": "rq6_ff_closed_book_sample", **stack},
                                                      inputs, files, {}, machine), records_dir)
    print(f"{json.dumps(stack)}\n-> {project_path(target)}\nrun record: {project_path(record)}")


def closed_book_answers(sample, records_dir, machine, folder=CLOSED_BOOK):
    """Gemini with the RQ6 model, settings, pacing and ANSWER_PROMPT on the empty contexts, through test4_llm.answers
    exactly as rq6.answers (keys GEMINI_KEY_1..n in turn, else gemini-a; per-minute waits): a saved answer or failure
    is never asked again, so the same command continues a stopped session."""
    from src.agent import providers, test4_llm
    target = Path(folder) / sample
    if not (target / CONTEXTS).exists():
        raise SystemExit(f"no closed-book sample {sample}: run closed-book-sample first")
    keys = providers.gemini_key_entries(test4_llm.MODELS["gemini"]["model"])
    test4_llm.answers("gemini", target / "questions.csv", target, records_dir, machine, mode="rq6_ff_closed_book_gemini",
                      test_prefix="test_rq6_", gemini_entries=keys or None, minute_waits=rq6.MINUTE_WAITS)


def empty_context_answers(questions, root=rq6.OUTPUT):
    """(ff) 8, also reported: the existing answers given with an empty baseline context, per LLM and set."""
    empty = {key for key, line in context_lines("baseline", root).items() if "context" in line and not line["context"].strip()}
    files = {MODELS["gemini"]["model"]: Path(root) / "baseline" / GEMINI_FILE,
             haiku.MODEL: haiku.OUTPUT / "rq6" / "baseline" / haiku.ANSWER_FILE}
    rows = []
    for llm, path in files.items():
        answered = [line for line in rq6.current_lines(read_lines(path)) if line["qid"] in empty and "answer" in line]
        for name in SETS:
            part = [line for line in answered if question_set(questions[line["qid"]]) == name]
            found = sum(line["answer"].strip().lower().startswith("not found") for line in part)
            rows.append({"llm": llm, "set": name, "empty_contexts": sum(question_set(questions[key]) == name for key in empty),
                         "answers": len(part), "not_found": found, "other_answer": len(part) - found})
    return pd.DataFrame(rows), list(files.values())


def closed_book_analyse(sample, records_dir, machine, folder=CLOSED_BOOK, root=rq6.OUTPUT):
    """The closed-book answers scored with the RQ6 answer measures (rq6.answer_rows), next to the same questions'
    Gemini tool and baseline answers: per set and setup, document means and question counts; per question rows."""
    target = Path(folder) / sample
    questions = frozen_questions()
    chosen = set(pd.read_csv(target / "sample.csv")["qid"])
    answers = {line["qid"]: line for line in read_lines(target / GEMINI_FILE)}
    missing = sorted(chosen - set(answers))
    if missing:
        raise SystemExit(f"closed-book-analyse refused: {len(missing)} sampled questions have no answer line yet")
    closed = rq6.answer_rows(target.parent, questions, GEMINI_FILE, [sample]).replace({"setup": {sample: CLOSED_SETUP}})
    opened = rq6.answer_rows(root, questions, GEMINI_FILE, list(rq6.ANSWER_SETUPS))
    frame = pd.concat([closed, opened[opened["qid"].isin(chosen)]])
    frame = frame.assign(pdf=frame["qid"].map(lambda key: questions[key]["pdf"]),
                         set=frame["qid"].map(lambda key: question_set(questions[key])))
    means = pd.DataFrame([{"set": name, "setup": setup, "questions": int(part["qid"].nunique()),
                           "documents": int(part["pdf"].nunique()), **{column: document_mean(part, column)
                                                                        for column in ANSWER_MEASURES if part[column].notna().any()}}
                          for (name, setup), part in frame.groupby(["set", "setup"])])
    empty, empty_files = empty_context_answers(questions, root)
    failures = sum("failure" in answers[key] for key in chosen)
    run_id = session_id(records_dir, machine)
    stack = {"sample": sample, "failures": failures, "llm": MODELS["gemini"]["model"]}
    inputs = [target / "sample.csv", target / GEMINI_FILE, *(Path(root) / name / GEMINI_FILE for name in rq6.ANSWER_SETUPS),
              *empty_files]
    write(run_id, "closed_book", {"closed_book_rows": frame, "closed_book": means, "empty_context_answers": empty},
          inputs, stack, records_dir, machine)
    print(means.to_string(index=False), "\n", empty.to_string(index=False))


# ---------- (kk) 13: memory check ----------

SPEC_KK = "spec_v1.2-kk"
MEMORY = rq6.OUTPUT / "memory"
MEMORY_SETUP = "memory"
# Word for word from note (kk) 13; {document_name} stands for the note's {document name}.
MEMORY_PROMPT = ('The question is about the document named "{document_name}". Answer from your own knowledge. '
                 "Give only the answer, as short as possible. If you do not know, reply exactly: not found. "
                 "Question: {question}")
HEX_NAME = re.compile(r"[0-9a-f]{32}")
ALL, DESCRIPTIVE, HEX = "all", "descriptive_name", "hex_name"


def document_name(pdf):
    """(kk) 13: the file name in the pdf column, without folder and without the ".pdf" extension (both sets alike)."""
    return Path(pdf).name.removesuffix(".pdf")


def name_group(pdf):
    """hex_name when the document name is a 32-character hex string (no hint to the model), else descriptive_name."""
    return HEX if HEX_NAME.fullmatch(document_name(pdf)) else DESCRIPTIVE


def memory_lines(questions_file):
    """One line per sampled question for test4_llm.answers: empty context, the document name for the prompt."""
    return [{"qid": row["qid"], "pdf": row["pdf"], "kind": row["kind"], "question": row["question"],
             "document_name": document_name(row["pdf"]), "context": "", "tokens_read": 0, "memory": True}
            for row in read_questions(questions_file)]


def prepare_memory(sample, folder=MEMORY, closed=CLOSED_BOOK):
    """data/rq6/memory/<sample>/: the sample's questions.csv and the memory context lines, written once. On a resume the
    existing files must be byte-identical to what would be written; they are never rewritten."""
    source, target = Path(closed) / sample, Path(folder) / sample
    if not (source / "questions.csv").exists():
        raise SystemExit(f"no closed-book sample {sample} in {project_path(closed)}")
    files = {target / "questions.csv": (source / "questions.csv").read_bytes(),
             target / CONTEXTS: "".join(json.dumps(line, ensure_ascii=False) + "\n"
                                        for line in memory_lines(source / "questions.csv")).encode("utf-8")}
    present = [path for path in files if path.exists()]
    if present:
        differ = [project_path(path) for path, content in files.items() if not path.exists() or path.read_bytes() != content]
        if differ:
            raise SystemExit(f"memory-answers refused, existing files differ from the sample (nothing written): {', '.join(differ)}")
        return target
    target.mkdir(parents=True, exist_ok=True)
    for path, content in files.items():
        path.write_bytes(content)
    return target


def memory_answers(sample, records_dir, machine, folder=MEMORY, closed=CLOSED_BOOK):
    """Gemini with the closed-book settings (model, settings, pacing, keys GEMINI_KEY_1..n, per-minute waits) and
    MEMORY_PROMPT, through test4_llm.answers: its own answers file in data/rq6/memory/<sample>/; a saved answer or failure
    is never asked again, so the same command continues a stopped session; a 401/403 stops at the first call."""
    from src.agent import providers, test4_llm
    target = prepare_memory(sample, folder, closed)
    keys = providers.gemini_key_entries(test4_llm.MODELS["gemini"]["model"])
    test4_llm.answers("gemini", target / "questions.csv", target, records_dir, machine, mode="rq6_kk_memory_gemini",
                      test_prefix="test_rq6_", gemini_entries=keys or None, minute_waits=rq6.MINUTE_WAITS,
                      prompt_template=MEMORY_PROMPT)


def set_means(frame):
    """Per name group (all, descriptive_name, hex_name), set and setup: questions, documents and document means."""
    groups = [(ALL, frame)] + [(group, frame[frame["name_group"] == group]) for group in (DESCRIPTIVE, HEX)]
    return pd.DataFrame([{"name_group": group, "set": name, "setup": setup, "questions": int(part["qid"].nunique()),
                          "documents": int(part["pdf"].nunique()),
                          **{column: document_mean(part, column) for column in ANSWER_MEASURES if part[column].notna().any()}}
                         for group, subset in groups for (name, setup), part in subset.groupby(["set", "setup"])])


def memory_analyse(sample, records_dir, machine, folder=MEMORY, closed=CLOSED_BOOK, root=rq6.OUTPUT, out=POSTHOC):
    """The memory answers scored with the RQ6 answer measures and the existing not-found rule (rq6.answer_rows), next to
    the same questions' closed-book, Gemini tool and baseline answers; per set, for all questions and split by name group."""
    questions = frozen_questions()
    chosen = set(pd.read_csv(Path(closed) / sample / "sample.csv")["qid"])
    lines = read_lines(Path(folder) / sample / GEMINI_FILE)
    counts = Counter(line["qid"] for line in lines)
    missing, twice = sorted(chosen - set(counts)), sorted(key for key, count in counts.items() if count > 1)
    if missing or twice:
        raise SystemExit(f"memory-analyse refused: {len(missing)} sampled questions have no answer line, "
                         f"{len(twice)} have more than one")
    rows = [rq6.answer_rows(Path(folder), questions, GEMINI_FILE, [sample]).replace({"setup": {sample: MEMORY_SETUP}}),
            rq6.answer_rows(Path(closed), questions, GEMINI_FILE, [sample]).replace({"setup": {sample: CLOSED_SETUP}}),
            rq6.answer_rows(root, questions, GEMINI_FILE, list(rq6.ANSWER_SETUPS))]
    frame = pd.concat([part[part["qid"].isin(chosen)] for part in rows])
    frame = frame.assign(pdf=frame["qid"].map(lambda key: questions[key]["pdf"]),
                         set=frame["qid"].map(lambda key: question_set(questions[key])),
                         name_group=frame["qid"].map(lambda key: name_group(questions[key]["pdf"])))
    means = set_means(frame)
    hex_part = frame[(frame["name_group"] == HEX) & (frame["setup"] == MEMORY_SETUP)]
    run_id = session_id(records_dir, machine)
    stack = {"sample": sample, "failures": sum("failure" in line for line in lines), "llm": MODELS["gemini"]["model"],
             "prompt": MEMORY_PROMPT, "document_name": "file name of the pdf column, no folder, no .pdf",
             "hex_name": HEX_NAME.pattern, "hex_documents": int(hex_part["pdf"].nunique()),
             "hex_questions": int(hex_part["qid"].nunique())}
    inputs = [Path(closed) / sample / "sample.csv", Path(folder) / sample / GEMINI_FILE, Path(closed) / sample / GEMINI_FILE,
              *(Path(root) / name / GEMINI_FILE for name in rq6.ANSWER_SETUPS)]
    write(run_id, "memory", {"memory_rows": frame, "memory": means}, inputs, stack, records_dir, machine, folder=out,
          spec=SPEC_KK, mode="rq6_kk_memory_analyse")
    print(means.to_string(index=False))


def key_check():
    """One short Gemini call with the first key GEMINI_KEY_1 and the closed-book settings; prints only OK or the error
    code (never the key or the reply). Not a study step: no answer is saved and no run record is written."""
    from src.agent import providers, test4_llm
    keys = providers.gemini_key_entries(test4_llm.MODELS["gemini"]["model"])
    if not keys:
        raise SystemExit("no GEMINI_KEY_1")
    settings = {"max_output_tokens": test4_llm.MAX_OUTPUT_TOKENS, "thinking_config": test4_llm.MODELS["gemini"]["thinking"][1]}
    try:
        providers.ask_entry(keys[0], "Reply with the word OK.", settings)
    except providers.AuthError as error:
        raise SystemExit(str(error.code)) from None
    except providers.RateLimit:
        raise SystemExit("429") from None
    except providers.Overloaded:
        raise SystemExit("503") from None
    except providers.ProviderError as error:
        code = re.search(r"\b[45]\d\d\b", str(error))
        raise SystemExit(code.group(0) if code else "error") from None
    print("OK")


def main():
    arg_parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arg_parser.add_argument("step", choices=("oracle", "doc-types", "closed-book-sample", "closed-book-answers",
                                             "closed-book-analyse", "key-check", "memory-answers", "memory-analyse"))
    arg_parser.add_argument("--sample", help="closed-book-answers/-analyse, memory-answers/-analyse: the sample's run id")
    arg_parser.add_argument("--records-dir", default=str(manifest.RUNS_DIR))
    arg_parser.add_argument("--machine", default="laptop")
    args = arg_parser.parse_args()
    if args.step in ("closed-book-answers", "closed-book-analyse", "memory-answers", "memory-analyse") and not args.sample:
        arg_parser.error(f"{args.step} needs --sample")
    if args.step == "oracle":
        oracle(args.records_dir, args.machine)
    elif args.step == "doc-types":
        doc_types(args.records_dir, args.machine)
    elif args.step == "closed-book-sample":
        closed_book_sample(args.records_dir, args.machine)
    elif args.step == "closed-book-answers":
        closed_book_answers(args.sample, args.records_dir, args.machine)
    elif args.step == "closed-book-analyse":
        closed_book_analyse(args.sample, args.records_dir, args.machine)
    elif args.step == "key-check":
        key_check()
    elif args.step == "memory-answers":
        memory_answers(args.sample, args.records_dir, args.machine)
    else:
        memory_analyse(args.sample, args.records_dir, args.machine)


if __name__ == "__main__":
    main()
