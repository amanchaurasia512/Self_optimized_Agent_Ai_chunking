"""Second answer model, Claude Haiku 5.5 (spec v1.2, RQ6 test, amendment (p)): one Message Batch of every saved context
of the 5 RQ6 setups, the RQ4 tuning and held-out set 1 questions (contexts rebuilt and locked first; a post hoc
robustness re-answer, clarification (t)) and agent test 4 runs 1 and 2, with
the agent test 4 answer prompt. A robustness check only: never replaces a Gemini answer.
Steps, from the repo root:
    .venv/bin/python -m src.agent.haiku rq4-contexts     RQ4 contexts (tuning, held-out set 1) rebuilt as aq_run retrieves them, locked
    .venv/bin/python -m src.agent.haiku submit           one batch of all requests; batch ID in the run record
    .venv/bin/python -m src.agent.haiku wait             poll every few minutes, then save the answers
    .venv/bin/python -m src.agent.haiku retry            errored requests once more, in a second batch (listed)
    .venv/bin/python -m src.agent.haiku summary          RQ6 tool minus baseline (outside Holm), RQ4 and test 4 descriptive
--limit N: a trial on the first N contexts of each part and setup, written to data/haiku/trial2/ and runs/tests/ only
(data/haiku/trial/ is the first trial at the 256-token cap, kept as written; clarification (u)).
The key is read only through src/agent/providers.py. Prints ids and counts only."""
import argparse
import hashlib
import json
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.aq_run import ANSWER_PROMPT, contained, token_f1
from src.agent import providers, rq6
from src.agent.test4_llm import (CONTEXTS, OUTPUT as AT4_OUTPUT, RUN1_SETTING, document_mean, now,
                                 qid, read_lines, run_dir, session_id)
from src.common import manifest
from src.common.manifest import PROJECT_ROOT, file_sha256, project_path
from src.common.paths import DATA

SPEC = "spec_v1.2-rq6-amendment-p-u"
MODEL = "claude-haiku-5-5"
# Clarification (u): 1,024 output tokens for Haiku (Gemini keeps 256); the answer prompt is unchanged.
MAX_OUTPUT_TOKENS = 1024
# No temperature: Haiku 5.5 accepts only the default sampling settings. Thinking off is accepted at effort low to high.
PARAMS = {"model": MODEL, "max_tokens": MAX_OUTPUT_TOKENS, "thinking": {"type": "disabled"},
          "output_config": {"effort": "low"}}
ANSWER_FILE = f"answers_{MODEL}.jsonl"
OUTPUT = DATA / "haiku"
TRIAL = OUTPUT / "trial2"
RQ4_CONTEXTS = OUTPUT / "rq4_contexts.jsonl"
RUN2_SETTING = "langchain_recursive_size256_overlap0_noprefix"
CUSTOM_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")  # the Batches API's custom_id rule: no "/", so parts are joined by "-"
POLL_SECONDS = 180
# Batch prices, USD per million tokens: half of Haiku 5.5's $0.10 input / $0.50 output (prompts up to 100K tokens).
PRICE_PER_MILLION = {"input": 0.05, "output": 0.25}
RQ4_SETS = {"tuning": (179, 7), "held_out": (114, 7)}  # questions, setups (amendment (p), clarification (t))


def custom_id(part, setup, question):
    """part-setup-qid; refuses anything the Batches API would reject."""
    value = f"{part}-{setup.removesuffix('_noprefix')}-{question}"
    if not CUSTOM_ID.fullmatch(value):
        raise ValueError(f"custom_id not allowed (letters, digits, _ and -, at most 64): {value}")
    return value


def sources(limit=None):
    """(part, setup, contexts file, answers folder) of every part, in batch order."""
    rq6_root = rq6.place(limit, manifest.RUNS_DIR)[0]
    root = TRIAL if limit else OUTPUT
    found = [("rq6", name, rq6_root / name / CONTEXTS, root / "rq6" / name) for name in rq6.SETUPS]
    found += [("rq4", setting, RQ4_CONTEXTS, root / "rq4" / setting) for setting in rq4_settings()]
    found += [("at4", "run1", run_dir(RUN1_SETTING) / CONTEXTS, root / "at4" / "run1"),
              ("at4", "run2", run_dir(RUN2_SETTING) / CONTEXTS, root / "at4" / "run2")]
    return found


def rq4_settings():
    from scripts.aq_run import DIGITAL
    return [setting for parser, setting in DIGITAL]


def build_requests(found, limit=None):
    """One request per saved context (a step-A failure has none), the answer prompt exactly as agent test 4 and
    RQ6 send it; for RQ4 only the lines of that setting. Refuses a missing contexts file or a repeated custom_id."""
    requests = []
    for part, setup, contexts_file, folder in found:
        if not Path(contexts_file).is_file():
            raise SystemExit(f"no contexts file for {part} {setup}: {project_path(contexts_file)}")
        lines = [line for line in read_lines(contexts_file)
                 if "context" in line and line.get("setting", setup) == setup][:limit]
        for line in lines:
            prompt = ANSWER_PROMPT.format(context=line["context"], question=line["question"])  # never the gold
            requests.append({"custom_id": custom_id(part, setup, line["qid"]), "part": part, "setup": setup,
                             "qid": line["qid"], "pdf": line["pdf"], "kind": line["kind"],
                             "contexts": project_path(contexts_file), "answers": project_path(Path(folder) / ANSWER_FILE),
                             "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                             "params": {**PARAMS, "messages": [{"role": "user", "content": prompt}]}})
    ids = [request["custom_id"] for request in requests]
    if len(set(ids)) != len(ids):
        raise SystemExit("repeated custom_id: two contexts share part, setup and qid")
    return requests


# ---------- the batch ----------

def root_of(limit):
    return (TRIAL, manifest.RUNS_DIR / "tests") if limit else (OUTPUT, manifest.RUNS_DIR)


def state_file(root):
    return Path(root) / "batches.json"


def load_state(root):
    path = state_file(root)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save_state(root, state):
    Path(root).mkdir(parents=True, exist_ok=True)
    state_file(root).write_text(json.dumps(state, indent=2), encoding="utf-8")


def record(run_id, stack, inputs, outputs, costs, machine, records_dir):
    return rq6.write_record(manifest.build_manifest(run_id, SPEC, stack, inputs, outputs, costs, machine), records_dir,
                            test_prefix="test_haiku_")


def send(client, requests):
    return client.messages.batches.create(requests=[{"custom_id": request["custom_id"], "params": request["params"]}
                                                    for request in requests])


def submit(machine, limit=None, client=None):
    root, records_dir = root_of(limit)
    state = load_state(root)
    if "first" in state:
        raise SystemExit(f"batch {state['first']['id']} already submitted; run wait")
    found = sources(limit)
    requests = build_requests(found, limit)
    requests_file = Path(root) / "requests_first.jsonl"
    requests_file.parent.mkdir(parents=True, exist_ok=True)
    requests_file.write_text("".join(json.dumps(request, ensure_ascii=False) + "\n" for request in requests), encoding="utf-8")
    batch = send(client or providers.anthropic_client(), requests)
    counts = pd.DataFrame(requests).groupby(["part", "setup"]).size()
    state["first"] = {"id": batch.id, "requests": project_path(requests_file), "submitted_at": now(), "count": len(requests)}
    save_state(root, state)
    stack = {"agent_mode": "haiku_submit", "batch": "first", "batch_id": batch.id, "params": PARAMS,
             "answer_prompt": ANSWER_PROMPT, "requests": len(requests),
             "requests_per_part": {f"{part}/{setup}": int(count) for (part, setup), count in counts.items()},
             "contexts_sha256": {project_path(contexts): file_sha256(contexts) for part, setup, contexts, folder in found}}
    path = record(session_id(records_dir), stack, [contexts for part, setup, contexts, folder in found],
                  [requests_file, state_file(root)], {}, machine, records_dir)
    print(f"batch {batch.id}: {len(requests)} requests submitted\nrun record: {project_path(path)}")


def reply_line(request, result, batch_id, tries):
    """The answer line in the agent test 4 format (token counts from the response's usage), or a failure line."""
    base = {"qid": request["qid"], "pdf": request["pdf"], "kind": request["kind"], "model": MODEL,
            "settings": {key: value for key, value in PARAMS.items() if key != "model"}, "tries": tries,
            "custom_id": request["custom_id"], "batch_id": batch_id}
    if result["type"] != "succeeded":
        return {**base, "failure": f"{result['type']}: {result.get('error')}"}
    message = result["message"]
    return {**base, "answer": "".join(block["text"] for block in message["content"] if block["type"] == "text"),
            "input_tokens": message["usage"]["input_tokens"], "output_tokens": message["usage"]["output_tokens"],
            "stop_reason": message["stop_reason"], "model_version": message["model"]}


def results(client, batch_id):
    """{custom_id: {type, message | error}} as plain dicts."""
    found = {}
    for entry in client.messages.batches.results(batch_id):
        outcome = entry.result
        found[entry.custom_id] = ({"type": "succeeded", "message": outcome.message.to_dict()} if outcome.type == "succeeded"
                                  else {"type": outcome.type, "error": str(getattr(outcome, "error", None))})
    return found


def cost(lines):
    totals = {field: sum(line.get(f"{field}_tokens") or 0 for line in lines) for field in ("input", "output")}
    return {"input_tokens": totals["input"], "output_tokens": totals["output"],
            "usd": round(sum(totals[field] * PRICE_PER_MILLION[field] for field in totals) / 1e6, 4),
            "prices_per_million_usd": PRICE_PER_MILLION}


def wait(machine, limit=None, client=None, sleep=time.sleep, poll_seconds=POLL_SECONDS):
    """Polls the open batch (the retry batch once it exists) until it has ended, then saves every result. Errored
    requests are listed in the run record; after the first batch they wait for retry, after the retry batch they are
    saved as failure lines."""
    root, records_dir = root_of(limit)
    state = load_state(root)
    name = "retry" if "retry" in state else "first"
    if name not in state:
        raise SystemExit("no batch submitted; run submit")
    if state[name].get("saved_at"):
        raise SystemExit(f"batch {state[name]['id']} already saved")
    client = client or providers.anthropic_client()
    batch = client.messages.batches.retrieve(state[name]["id"])
    while batch.processing_status != "ended":
        print(f"{now()} batch {batch.id}: {batch.processing_status}, {batch.request_counts.processing} processing", flush=True)
        sleep(poll_seconds)
        batch = client.messages.batches.retrieve(batch.id)
    requests = {request["custom_id"]: request for request in read_lines(PROJECT_ROOT / state[name]["requests"])}
    found = results(client, batch.id)
    lines, errored = [], sorted(set(requests) - {key for key, value in found.items() if value["type"] == "succeeded"})
    by_file = {}
    for key, request in requests.items():
        result = found.get(key, {"type": "missing", "error": "no result returned"})
        if result["type"] == "succeeded" or name == "retry":
            line = reply_line(request, result, batch.id, 1 if name == "first" else 2)
            by_file.setdefault(request["answers"], []).append(line)
            lines.append(line)
    for answers_path, file_lines in by_file.items():
        (PROJECT_ROOT / answers_path).parent.mkdir(parents=True, exist_ok=True)
        with (PROJECT_ROOT / answers_path).open("a", encoding="utf-8") as handle:
            handle.writelines(json.dumps(line, ensure_ascii=False) + "\n" for line in file_lines)
    state[name] |= {"saved_at": now(), "errored": errored}
    save_state(root, state)
    counts = batch.request_counts
    stack = {"agent_mode": "haiku_results", "batch": name, "batch_id": batch.id,
             "request_counts": {field: getattr(counts, field) for field in ("succeeded", "errored", "canceled", "expired")},
             "errored_custom_ids": errored, "errored_reasons": {key: found.get(key, {}).get("error") for key in errored},
             "saved_lines": len(lines), "next": "retry" if errored and name == "first" else None}
    path = record(session_id(records_dir), stack, [PROJECT_ROOT / state[name]["requests"]],
                  [PROJECT_ROOT / answers_path for answers_path in by_file] + [state_file(root)], cost(lines), machine,
                  records_dir)
    print(f"batch {batch.id} ({name}): {len(lines)} lines saved, {len(errored)} errored"
          f"{' -> run retry' if errored and name == 'first' else ''}\nrun record: {project_path(path)}")


def retry(machine, limit=None, client=None):
    """The first batch's errored requests, unchanged, in one second batch; at most once."""
    root, records_dir = root_of(limit)
    state = load_state(root)
    if not state.get("first", {}).get("saved_at"):
        raise SystemExit("the first batch is not saved yet; run wait")
    if "retry" in state:
        raise SystemExit(f"a retry batch was already sent ({state['retry']['id']}); errored requests are re-sent once only")
    errored = set(state["first"]["errored"])
    if not errored:
        raise SystemExit("no errored requests: nothing to retry")
    requests = [request for request in read_lines(PROJECT_ROOT / state["first"]["requests"]) if request["custom_id"] in errored]
    requests_file = Path(root) / "requests_retry.jsonl"
    requests_file.write_text("".join(json.dumps(request, ensure_ascii=False) + "\n" for request in requests), encoding="utf-8")
    batch = send(client or providers.anthropic_client(), requests)
    state["retry"] = {"id": batch.id, "requests": project_path(requests_file), "submitted_at": now(), "count": len(requests)}
    save_state(root, state)
    stack = {"agent_mode": "haiku_submit", "batch": "retry", "batch_id": batch.id, "first_batch_id": state["first"]["id"],
             "requests": len(requests), "custom_ids": sorted(errored)}
    path = record(session_id(records_dir), stack, [PROJECT_ROOT / state["first"]["requests"]], [requests_file, state_file(root)],
                  {}, machine, records_dir)
    print(f"retry batch {batch.id}: {len(requests)} requests\nrun record: {project_path(path)}")


# ---------- RQ4 contexts (rebuilt once, locked) ----------

def needed_vectors(keys, folder):
    """The embedding-cache rows for these text keys only: every part's key list (hashes, no text) is read, and only the
    parts holding a needed key are loaded."""
    from src.eval.embed import check_embedder
    folder = Path(folder)
    check_embedder(folder)
    cached, rows = {}, []
    for keys_path in sorted(folder.glob("*.keys.json")):
        part_keys = json.loads(keys_path.read_text(encoding="utf-8"))
        wanted = [(row, key) for row, key in enumerate(part_keys) if key in keys and key not in cached]
        if wanted:
            vectors = np.load(keys_path.with_name(keys_path.name.replace(".keys.json", ".npy")), mmap_mode="r")
            for row, key in wanted:
                cached[key] = len(rows)
                rows.append(np.asarray(vectors[row]))
    return cached, np.vstack(rows) if rows else np.zeros((0, 1024), dtype=np.float32)


CHECKSUMS = PROJECT_ROOT / "docs" / "paper_checksums.txt"


def refuse_unlocked(paths, checksums=CHECKSUMS):
    """Stops unless each file's SHA-256 is the one docs/paper_checksums.txt locked for it."""
    locked = dict(reversed(line.split()) for line in Path(checksums).read_text(encoding="utf-8").splitlines()
                  if line.strip() and not line.startswith("#"))
    problems = [project_path(path) for path in paths if locked.get(project_path(path)) != file_sha256(path)]
    if problems:
        raise SystemExit(f"refused, not as locked in {project_path(checksums)}: {', '.join(problems)}")


def rq4_contexts(machine):
    """RQ4's contexts for its tuning set and held-out set 1 (7 setups each; amendment (p), clarification (t)), rebuilt
    exactly as scripts/aq_run.py retrieves them (RQ4 saved no contexts, only each answer's context token count),
    written once to data/haiku/rq4_contexts.jsonl and locked by SHA-256 in the run record. Read: RQ4's sample and
    answers, and the extractions, chunks and embedding rows of the 7 setups for the documents of these two sets only.
    Before anything is written, RQ4's sample and answers files must match their SHA-256 in docs/paper_checksums.txt,
    each set's documents must be in their split, and every rebuilt context must have exactly one RQ4 answer with the
    same token count; any difference stops it. No RQ4 result is changed or recomputed."""
    from scripts.aq_run import ANSWERS_FILE, DIGITAL, HELD_OUT, SAMPLE_FILE, contexts
    from scripts.p3_score import CHUNKS, load_chunks
    from src.common.split import SPLIT_FILE
    from src.eval.embed import text_key
    if RQ4_CONTEXTS.exists():
        raise SystemExit(f"{project_path(RQ4_CONTEXTS)} exists; locked contexts are never rebuilt")
    refuse_unlocked([SAMPLE_FILE, ANSWERS_FILE])
    sample = pd.read_csv(SAMPLE_FILE, dtype=str)
    split = pd.read_csv(SPLIT_FILE).set_index("doc_id")["split"]
    splits = {"tuning": {"tuning"}, "held_out": HELD_OUT}
    chosen = sample[sample["set"].isin(list(RQ4_SETS))]
    outside = sorted(doc for doc, name in zip(chosen["doc_id"], chosen["set"]) if split.get(doc) not in splits[name])
    counts = {name: (int((chosen["set"] == name).sum()), len(DIGITAL)) for name in RQ4_SETS}
    if outside or counts != RQ4_SETS:
        raise SystemExit(f"refused: documents outside their split {outside} or counts {counts} != {RQ4_SETS}")
    keys = {text_key(question) for question in chosen["question"]}
    keys |= {text_key(chunk["index_text"]) for parser, setting in DIGITAL for doc in chosen["doc_id"].unique()
             for chunk in load_chunks(CHUNKS / parser / setting / f"{doc}.json")}
    cached, vectors = needed_vectors(keys, PROJECT_ROOT / "data" / "embeddings" / "bge-m3")
    found = contexts(chosen, DIGITAL, cached, vectors)
    saved = {}
    for line in read_lines(ANSWERS_FILE):
        if line["set"] in RQ4_SETS:
            saved.setdefault((line["parser"], line["setting"], line["doc_id"], str(line["question_id"])), []).append(
                line["context_tokens"])
    questions = chosen.set_index(["doc_id", "question_id"])
    lines = []
    for (parser, setting, doc, question_id), (context, used) in sorted(found.items()):
        row = questions.loc[(doc, question_id)]
        lines.append({"qid": qid(doc, question_id), "pdf": doc, "kind": f"rq4_{row['set']}", "set": row["set"],
                      "doc_id": doc, "question_id": question_id, "parser": parser, "setting": setting,
                      "question": row["question"], "gold": row["reference"], "context": context, "tokens_read": int(used),
                      "rq4_tokens_read": saved.get((parser, setting, doc, question_id), [])})
    not_one = [line["qid"] for line in lines if len(line["rq4_tokens_read"]) != 1]
    differ = [line["qid"] for line in lines if line["rq4_tokens_read"] != [line["tokens_read"]]]
    if not_one or differ or len(lines) != len(saved):
        raise SystemExit(f"refused, rebuilt contexts differ from RQ4: {len(not_one)} without exactly one RQ4 answer, "
                         f"{len(differ)} token counts differ, {len(lines)} contexts for {len(saved)} RQ4 answers; "
                         f"nothing written")
    lines = [line | {"rq4_tokens_read": line["rq4_tokens_read"][0]} for line in lines]
    RQ4_CONTEXTS.parent.mkdir(parents=True, exist_ok=True)
    RQ4_CONTEXTS.write_text("".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines), encoding="utf-8")
    per_set = {name: sum(line["set"] == name for line in lines) for name in RQ4_SETS}
    stack = {"agent_mode": "haiku_rq4_contexts", "setups": DIGITAL, "sets": RQ4_SETS, "contexts_per_set": per_set,
             "contexts": len(lines), "same_tokens_as_rq4": len(lines),
             "note": "post hoc robustness re-answer (clarification (t)); no RQ4 or held-out result is changed",
             "rq4_files_sha256": {project_path(path): file_sha256(path) for path in (SAMPLE_FILE, ANSWERS_FILE)},
             "locked_sha256": file_sha256(RQ4_CONTEXTS)}
    path = record(session_id(manifest.RUNS_DIR), stack, [SAMPLE_FILE, ANSWERS_FILE], [RQ4_CONTEXTS], {}, machine,
                  manifest.RUNS_DIR)
    print(f"RQ4 contexts: {per_set}, every token count as in RQ4 -> {project_path(RQ4_CONTEXTS)}\n"
          f"run record: {project_path(path)}")


# ---------- summary ----------

def scored(lines, gold):
    """F1, answer contained and not found per answered line (gold by qid)."""
    return pd.DataFrame([{"qid": line["qid"], "pdf": line["pdf"], "kind": line["kind"],
                          "f1": token_f1(line["answer"], gold[line["qid"]]),
                          "answer_contained": float(contained(line["answer"], gold[line["qid"]])),
                          "not_found": float(line["answer"].strip().lower().startswith("not found"))}
                         for line in lines if "answer" in line], columns=["qid", "pdf", "kind", "f1", "answer_contained",
                                                                         "not_found"])


def means(frame, columns=("f1", "answer_contained", "not_found")):
    return {"questions": len(frame), **{column: document_mean(frame, column) for column in columns if len(frame)}}


def rq6_summary(root, limit):
    """Tool minus baseline on the answer measures of (h), paired document bootstrap, outside the Holm family; document
    means of every setup."""
    questions = {row["qid"]: row for row in rq6.read_questions(rq6.questions_file(limit))}
    frame = rq6.answer_rows(root / "rq6", questions, ANSWER_FILE, list(rq6.SETUPS))
    frame = frame.assign(pdf=frame["qid"].map(lambda key: questions[key]["pdf"]),
                         kind=frame["qid"].map(lambda key: questions[key]["kind"]))
    answer_measures = ("f1", "answer_contained", "not_found", "unanswerable_not_found")
    comparisons = [{"kind": kind, "measure": column, **(rq6.paired_bootstrap(frame[frame["kind"] == kind], column) or {})}
                   for kind, column in rq6.COMPARISONS if column in answer_measures]
    setups = {name: {kind: {column: document_mean(group, column) for column in answer_measures if group[column].notna().any()}
                     for kind, group in by_setup.groupby("kind")} for name, by_setup in frame.groupby("setup")}
    return {"tool_minus_baseline_outside_holm": comparisons, "document_means": setups}


def rq4_summary(root):
    """Per set and setup: F1, answer contained, not found (document means), and the Spearman correlation across setups
    of F1 and answer contained with RQ4's Recall@1,250 (read, not recomputed), on the answers that have a Recall score,
    as aq_run.analyse_answers."""
    from scripts.aq_run import BUDGET, RECALL_RUNS, RESULTS
    lines = read_lines(RQ4_CONTEXTS)
    by_key = {(line["setting"], line["qid"]): line for line in lines}
    frames = []
    for setting in rq4_settings():
        answers = read_lines(root / "rq4" / setting / ANSWER_FILE)
        frame = scored(answers, {line["qid"]: by_key[(setting, line["qid"])]["gold"] for line in answers if "answer" in line})
        frames.append(frame.assign(parser="docling", setting=setting,
                                   set=frame["qid"].map(lambda key: by_key[(setting, key)]["set"]),
                                   doc_id=frame["qid"].map(lambda key: by_key[(setting, key)]["doc_id"]),
                                   question_id=frame["qid"].map(lambda key: by_key[(setting, key)]["question_id"])))
    answered = pd.concat(frames)
    keys = ["parser", "setting", "doc_id", "question_id"]
    found = {}
    for name, part in answered.groupby("set"):
        recall = pd.read_csv(RESULTS / "p3" / f"{RECALL_RUNS[name]}.csv.gz", usecols=keys + ["retriever", "budget", "recall"],
                             dtype={"question_id": str})
        recall = recall[(recall["retriever"] == "hybrid") & (recall["budget"] == BUDGET)]
        with_recall = part.merge(recall[keys + ["recall"]], on=keys, how="left").dropna(subset=["recall"])
        setups = (with_recall.groupby(["setting", "doc_id"])[["f1", "answer_contained", "recall"]].mean()
                  .groupby("setting").mean())
        spearman = setups.corr(method="spearman").loc["recall"]
        found[name] = {"setups": {setting: means(group) for setting, group in part.groupby("setting")},
                       "spearman_with_recall": {"f1": round(float(spearman["f1"]), 2),
                                                "answer_contained": round(float(spearman["answer_contained"]), 2),
                                                "answers_with_recall": len(with_recall)}}
    return found


def at4_summary(root):
    found = {}
    for run, setting in (("run1", RUN1_SETTING), ("run2", RUN2_SETTING)):
        gold = {line["qid"]: line["gold"] for line in read_lines(run_dir(setting) / CONTEXTS)}
        frame = scored(read_lines(root / "at4" / run / ANSWER_FILE), gold)
        found[run] = {kind: means(group) for kind, group in frame.groupby("kind")}
    return found


def stopped_at_cap(root):
    """Per answers file: answered lines, and those whose stop_reason is max_tokens (cut at the output cap)."""
    counts = {}
    for path in sorted(Path(root).rglob(ANSWER_FILE)):
        answered = [line for line in read_lines(path) if "answer" in line]
        counts[project_path(path)] = {"answered": len(answered),
                                      "max_tokens": sum(line.get("stop_reason") == "max_tokens" for line in answered)}
    return {"max_tokens": MAX_OUTPUT_TOKENS, "total": sum(count["max_tokens"] for count in counts.values()),
            "files": counts}


def summary(limit=None):
    root = root_of(limit)[0]
    result = {"model": MODEL, "params": PARAMS, "note": "robustness check (amendment (p)): outside the Holm family",
              "stopped_at_max_tokens": stopped_at_cap(root), "rq6": rq6_summary(root, limit), "at4": at4_summary(root)}
    if RQ4_CONTEXTS.exists():
        result["rq4"] = rq4_summary(root)
    (root / "haiku_summary.json").write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    print(f"-> {project_path(root / 'haiku_summary.json')}")


def main():
    arg_parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arg_parser.add_argument("step", choices=("rq4-contexts", "submit", "wait", "retry", "summary"))
    arg_parser.add_argument("--limit", type=int, help="trial: first N contexts per part and setup; runs/tests only")
    arg_parser.add_argument("--machine", default="laptop")
    args = arg_parser.parse_args()
    if args.step == "rq4-contexts":
        if args.limit:
            arg_parser.error("rq4-contexts has no trial")
        rq4_contexts(args.machine)
    elif args.step == "summary":
        summary(args.limit)
    else:
        {"submit": submit, "wait": wait, "retry": retry}[args.step](args.machine, args.limit)


if __name__ == "__main__":
    main()
