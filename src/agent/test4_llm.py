"""Agent test 4, LLM comparison (spec v1.2 note "Agent test 4: LLM comparison, design before running", 2026-11-23).
Step A saves each question's retrieved context (thorough mode, budget 1,250, the AT4-KN01 index, no LLM call); step B
answers from the saved contexts only, with gemini-3.5-flash-lite (entry gemini-a only, paced) or qwen2.5:3b (Ollama,
local). --chunker picks the index (spec v1.2 "Agent test 4, run 2", 2026-11-26): method1_tree_T384_noprefix (run 1,
the default) or langchain_recursive_size256_overlap0_noprefix (run 2: chunked from run 1's saved Docling extractions,
outputs in data/agent_test4/run2_<setting>/). Both steps append one JSON line per qid and skip qids already saved, so a restart goes on where it stopped.
One run record per session, naming the previous session's record in continues. A test of the tool, not a research
claim: no study document is used (sealed study PDFs are refused), so no --final gate. Steps, from the repo root:
    .venv-docling/bin/python -m src.agent.test4_llm contexts [--chunker langchain_recursive_size256_overlap0_noprefix]
    .venv/bin/python -m src.agent.test4_llm answers --model gemini
    .venv/bin/python -m src.agent.test4_llm answers --model qwen
    .venv/bin/python -m src.agent.test4_llm summary      measures and token counts -> llm_summary.json, llm_pairs.csv
Each answer line holds the token counts from the model's own response (Gemini usage metadata: input, output, thinking;
Ollama prompt_eval_count and eval_count), never estimates.
Prints ids and counts only."""
import argparse
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.aq_run import ANSWER_PROMPT, INTERVAL, contained, token_f1
from scripts.p4_analyse import resampled_means
from scripts.rq5_parser_compare import holm
from src.agent import providers
from src.agent.pipeline import SETUPS, SPEC
from src.common import manifest
from src.common.manifest import RUNS_DIR, project_path
from src.common.paths import DATA
from src.eval.stats import LEVEL, RESAMPLES, SEED

BUDGET = 1250
OUTPUT = DATA / "agent_test4"
QUESTIONS, CACHE = OUTPUT / "questions.csv", OUTPUT / "cache"
CONTEXTS = "contexts.jsonl"
RUN1_SETTING = "method1_tree_T384_noprefix"  # the AT4-KN01 index (src/agent/ask.SETTING until 2026-11-24)
MAX_OUTPUT_TOKENS, TRIES, ERROR_WAIT = 256, 3, 30
RUN_ID_ROOTS = (DATA, Path("/kaggle/input"))  # outputs and copied run records, besides the records folder (#5)
MINUTE_WAIT = 60  # seconds before asking again after a per-minute limit (when the caller allows waits)
MODELS = {
    "gemini": {"model": "gemini-3.5-flash-lite", "entry": "gemini-a", "file": "answers_gemini-3.5-flash-lite.jsonl",
               "paced_seconds": round(INTERVAL, 3),
               # thinking off; if the model refuses it, its lowest thinking level (the setting sent is recorded)
               "thinking": ({"thinking_budget": 0}, {"thinking_level": "MINIMAL"})},
    "qwen": {"model": "qwen2.5:3b", "file": "answers_qwen2.5-3b.jsonl", "paced_seconds": None,
             # num_ctx set so the ~1,250-token context is never cut by Ollama's default window; prompt tokens recorded
             "options": {"temperature": 0, "num_predict": MAX_OUTPUT_TOKENS, "num_ctx": 8192}},
}


def qid(pdf, question):
    return hashlib.sha256(f"{pdf}|{question}".encode("utf-8")).hexdigest()[:12]


def read_questions(questions_file):
    rows = pd.read_csv(questions_file, dtype=str, keep_default_na=False).to_dict("records")
    return [{"qid": qid(row["pdf"], row["question"]), **row} for row in rows]


def read_lines(path):
    path = Path(path)
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []


def append_line(handle, line):
    handle.write(json.dumps(line, ensure_ascii=False) + "\n")
    handle.flush()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------- session run records ----------

def machine_source(machine):
    """KAGGLE for a Kaggle machine name (kaggle-...), LOCAL otherwise (spec v1.2, RQ6 test (w)): run ids carry the
    machine, so laptop and Kaggle records never clash."""
    return "KAGGLE" if str(machine).lower().startswith("kaggle") else "LOCAL"


def session_id(records_dir, machine="laptop"):
    """A-{LOCAL|KAGGLE}-{date}-{n} in runs/ (as pipeline.agent_run_id); A-TEST-{date}-{n} (laptop) or
    A-KAGGLETEST-{date}-{n} (Kaggle) for test records elsewhere."""
    source = machine_source(machine)
    if Path(records_dir).resolve() != RUNS_DIR.resolve():
        source = "TEST" if source == "LOCAL" else "KAGGLETEST"
    prefix = f"A-{source}-{datetime.now():%Y%m%d}"
    return f"{prefix}-{max(used_numbers(prefix, records_dir, RUNS_DIR, *RUN_ID_ROOTS), default=0) + 1}"


def used_numbers(prefix, *roots):
    """Every n already used as {prefix}-n in a file or folder name under these folders: run records (also those copied
    back from Kaggle, or attached as a Kaggle input) and outputs named by their run id, so a same-day re-run on a
    fresh clone never repeats an id that exists anywhere it can see."""
    pattern = re.compile(rf"{re.escape(prefix)}-(\d+)(?!\d)")
    return {int(match.group(1)) for root in dict.fromkeys(map(Path, roots)) if root.is_dir()
            for path in root.rglob(f"*{prefix}-*") if (match := pattern.search(path.name))}


def refuse_existing(paths, step):
    """Stops before writing when any output already exists: outputs are never overwritten."""
    found = [project_path(path) for path in paths if Path(path).exists()]
    if found:
        raise SystemExit(f"{step} refused, outputs already exist (nothing written): {', '.join(found)}")


def previous_session(records_dir, mode, output):
    """The run id of the newest session record of this step writing to this output file, or None."""
    records = [json.loads(path.read_text(encoding="utf-8")) for path in Path(records_dir).glob("*A-*.json")]
    found = sorted((record for record in records if record["stack"].get("agent_mode") == mode
                    and record["stack"].get("output") == project_path(output)), key=lambda record: record["created_at"])
    return found[-1]["run_id"] if found else None


def write_session(records_dir, run_id, stack, inputs, output, costs, machine, test_prefix="test_at4llm_"):
    """runs/<id>.json, or runs/tests/<test_prefix><id>.json for test sessions; never rewritten."""
    record = manifest.build_manifest(run_id, SPEC, stack, inputs, [output], costs, machine)
    records_dir = Path(records_dir)
    if records_dir.resolve() == RUNS_DIR.resolve():
        return manifest.write_manifest(record)
    path = records_dir / f"{test_prefix}{run_id}.json"
    if path.exists():
        raise FileExistsError(f"run record already exists: {path}")
    records_dir.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return path


def record_path(records_dir, run_id, test_prefix):
    """runs/<id>.json, or <records_dir>/<test_prefix><id>.json for test sessions."""
    records_dir = Path(records_dir)
    return RUNS_DIR / f"{run_id}.json" if records_dir.resolve() == RUNS_DIR.resolve() else records_dir / f"{test_prefix}{run_id}.json"


def start_session(records_dir, run_id, spec, stack, inputs, outputs, machine, test_prefix):
    """The session's run record written at its start with status running (spec v1.2, RQ6 test (w)), so a session killed
    halfway still has a record; never over an existing record."""
    path = record_path(records_dir, run_id, test_prefix)
    if path.exists():
        raise FileExistsError(f"run record already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    record = manifest.build_manifest(run_id, spec, {**stack, "status": "running"}, inputs, outputs, {}, machine)
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return path


def end_session(path, run_id, spec, stack, inputs, outputs, costs, machine, status):
    """Completes the session's own record (status finished or stopped, output hashes, costs). Only a record of this run
    id that still says running is rewritten; every other record is never touched."""
    started = json.loads(Path(path).read_text(encoding="utf-8"))
    if started["run_id"] != run_id or started["stack"].get("status") != "running":
        raise FileExistsError(f"{path} is not this session's running record; not rewritten")
    record = manifest.build_manifest(run_id, spec, {**stack, "status": status}, inputs, outputs, costs, machine)
    record |= {"created_at": started["created_at"], "completed_at": now()}
    Path(path).write_text(json.dumps(record, indent=2), encoding="utf-8")
    return path


def drop_partial_line(path):
    """A last line without its newline (a session killed while writing it) is cut off the file and kept in
    <file>.dropped; returns {bytes, sha256, kept_in} for the run record, or None when the file ends cleanly (spec v1.2,
    RQ6 test (w)). Never silent: the caller records and prints it."""
    path = Path(path)
    data = path.read_bytes() if path.exists() else b""
    if not data or data.endswith(b"\n"):
        return None
    cut = data.rfind(b"\n") + 1
    partial, kept = data[cut:], path.with_name(path.name + ".dropped")
    with kept.open("ab") as handle:
        handle.write(partial + b"\n")
    with path.open("r+b") as handle:
        handle.truncate(cut)
    return {"bytes": len(partial), "sha256": hashlib.sha256(partial).hexdigest(), "kept_in": project_path(kept)}


def run_dir(setting):
    """data/agent_test4 for run 1; data/agent_test4/run2_<setting> for run 2, so run 1's files are never touched."""
    return OUTPUT if setting == RUN1_SETTING else OUTPUT / f"run2_{setting}"


def saved_extraction(pdf, setting):
    """Run 2 chunks run 1's saved thorough-mode Docling extraction (no new parsing); run 1 parses (None)."""
    return None if setting == RUN1_SETTING else CACHE / manifest.file_sha256(pdf) / f"docling_{RUN1_SETTING}" / "extraction.json"


# ---------- step A: contexts ----------

def cached_folder(pdf, cache_root, setting=RUN1_SETTING):
    """This PDF's index folder of the setting when it is complete and current; None otherwise (never rebuilt here)."""
    from src.agent import index
    from src.agent.pipeline import chunker_info
    planned = {"parser": "docling", "pdf_sha": manifest.file_sha256(pdf), "from_extraction": saved_extraction(pdf, setting)}
    folder = index.index_folder(planned, setting, cache_root)
    return folder if index.cached_index(folder, "docling", chunker_info(setting)) else None


def contexts(questions_file, output_dir, cache_root, records_dir, machine, limit=None, setting=RUN1_SETTING):
    from src.agent import index
    from src.agent.ask import ask_index, load_embedder, open_index
    from src.agent.batch import sealed_pdfs
    from src.common.cost_logger import CostLogger
    from src.eval.embed import EMBEDDER
    questions = read_questions(questions_file)
    pdfs = list(dict.fromkeys(row["pdf"] for row in questions))
    sealed = sealed_pdfs(pdfs)
    if sealed:
        raise SystemExit(f"refused, not tuning documents in pdfs/split.csv: {', '.join(sorted(sealed.values()))}")
    output = Path(output_dir) / CONTEXTS
    saved = {line["qid"] for line in read_lines(output)}
    todo = [row for row in questions if row["qid"] not in saved][:limit]
    run_id, started = session_id(records_dir, machine), now()
    continues = previous_session(records_dir, "test4_contexts", output)
    logger, done, failures, current = CostLogger(), [], [], (None, None)
    if todo:
        load_embedder(index.embed, logger)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("a", encoding="utf-8") as handle:
        for row in todo:
            base = {key: row[key] for key in ("qid", "pdf", "kind", "question", "gold")}
            try:
                if current[0] != row["pdf"]:  # one open index at a time; questions come grouped by PDF
                    if not cached_folder(row["pdf"], cache_root, setting):
                        raise LookupError(f"no complete {setting} index in {project_path(cache_root)}")
                    current = (row["pdf"], open_index(row["pdf"], logger, run_id, False, saved_extraction(row["pdf"], setting),
                                                      cache_root, index.embed, setting))
                result = ask_index(current[1], row["question"], logger, BUDGET, context_only=True)
                line = {**base, "context": result["context"], "tokens_read": result["tokens_read"],
                        "chunk_ids": [source["chunk_id"] for source in result["sources"]],
                        "read_spans": result["read_spans"]}
                done.append(row["qid"])
            except Exception as error:  # a test of the tool: record the step-A failure and go on
                line = {**base, "failure": f"{type(error).__name__}: {error}"}
                failures.append({"qid": row["qid"], "reason": line["failure"]})
            append_line(handle, line)
    stack = {"agent_mode": "test4_contexts", "parser_mode": "thorough", "setting": setting, "budget": BUDGET,
             "embedder": EMBEDDER, "cache_root": project_path(cache_root), "questions": project_path(questions_file),
             "output": project_path(output), "continues": continues, "started_at": started, "ended_at": now(),
             "skipped_already_saved": len(questions) - len([row for row in questions if row["qid"] not in saved]),
             "qids_done": done, "failures": failures}
    record = write_session(records_dir, run_id, stack, [Path(questions_file)], output, logger.summary(), machine)
    total = len(saved) + len(done) + len(failures)
    print(f"contexts: {len(done)} new, {len(failures)} failed, {stack['skipped_already_saved']} skipped as saved | "
          f"{total} of {len(questions)} saved -> {project_path(output)}\nrun record: {project_path(record)}")


# ---------- step B: answers ----------

class GeminiCaller:
    """gemini-a only (default), or the given entries in turn (spec v1.2, RQ6 test (o)): a daily limit moves to the next
    entry, and the last one's daily limit stops the session as before. A per-minute limit stops too, unless
    minute_waits > 0 (RQ6, clarification (y)): then it waits MINUTE_WAIT seconds and asks again on the same entry, up to
    minute_waits times in a row; each wait is recorded. Paced one start every INTERVAL seconds; thinking off, or the
    lowest level if off is refused. Each reply names the entry that gave it (an alias, never the key)."""

    def __init__(self, spec, sleep, clock, entries=None, minute_waits=0):
        self.entries = list(entries) if entries else [providers.named_entry(spec["entry"])]
        for entry in self.entries:
            if entry["model"] != spec["model"] or entry["provider"] != "gemini":
                raise SystemExit(f"entry {entry['name']} is {entry['provider']}/{entry['model']}, not gemini/{spec['model']}")
        self.position, self.switches = 0, []
        self.choices, self.sleep, self.clock, self.last_start = list(spec["thinking"]), sleep, clock, None
        self.fallback_reason, self.accepted = None, False
        self.minute_waits, self.waits, self.waits_in_row = minute_waits, [], 0

    @property
    def entry(self):
        return self.entries[self.position]

    def settings(self):
        return {"max_output_tokens": MAX_OUTPUT_TOKENS, "thinking_config": self.choices[0]}

    def info(self):
        return {"entry": self.entry["name"], "entries": [entry["name"] for entry in self.entries],
                "switches": self.switches, "provider": "gemini", "model": self.entry["model"], "temperature": 0,
                "max_output_tokens": MAX_OUTPUT_TOKENS, "thinking_sent": self.choices[0],
                "thinking_fallback_reason": self.fallback_reason, "paced_seconds": round(INTERVAL, 3),
                "minute_waits_allowed_in_row": self.minute_waits, "minute_wait_seconds": MINUTE_WAIT,
                "minute_waits": self.waits}

    def __call__(self, prompt):
        if self.last_start is not None:
            self.sleep(max(0.0, self.last_start + INTERVAL - self.clock()))
        self.last_start = self.clock()
        try:
            reply = providers.ask_entry(self.entry, prompt, self.settings())
        except providers.RateLimit as limit:
            if limit.kind == "minute" and self.waits_in_row < self.minute_waits:
                self.waits_in_row += 1
                self.waits.append({"entry": self.entry["name"], "at": now(), "seconds": MINUTE_WAIT})
                self.sleep(MINUTE_WAIT)
                return self(prompt)
            if limit.kind != "daily" or self.position + 1 == len(self.entries):
                raise
            self.switches.append({"from": self.entry["name"], "to": self.entries[self.position + 1]["name"], "at": now()})
            self.position += 1
            return self(prompt)
        except providers.ProviderError as error:
            # Gemini's 400 does not name the field; before any call is accepted it is taken as the thinking setting
            # being refused (the other fields are those aq_run and providers already send), and the next one is tried.
            if self.accepted or "INVALID_ARGUMENT" not in str(error) or len(self.choices) == 1:
                raise
            self.fallback_reason = f"{self.choices.pop(0)} refused: {str(error)[-160:]}"
            return self(prompt)
        self.accepted, self.waits_in_row = True, 0
        return {**reply, "entry": self.entry["name"]}


class QwenCaller:
    """qwen2.5:3b through the Ollama adapter, local, not paced."""

    def __init__(self, spec):
        self.options, self.model = spec["options"], providers.ollama_model(spec["model"])

    def info(self):
        return {"provider": "ollama", **self.model, "options": self.options}

    def settings(self):
        return self.options

    def __call__(self, prompt):
        return providers.ask_ollama(self.model["tag"], prompt, self.options)


def answer_with_retries(caller, prompt, sleep):
    """(reply, tries, seconds of the answering call) or (None, tries, reason). RateLimit and AuthError pass through
    (both stop the session; an AuthError is never retried)."""
    reason = None
    for attempt in range(1, TRIES + 1):
        start = time.monotonic()
        try:
            return caller(prompt), attempt, round(time.monotonic() - start, 3)
        except (providers.RateLimit, providers.AuthError):
            raise
        except Exception as error:
            reason = f"{type(error).__name__}: {error}" if str(error) else type(error).__name__
            if attempt < TRIES:
                sleep(ERROR_WAIT)
    return None, TRIES, reason


def answers(model_key, questions_file, output_dir, records_dir, machine, limit=None, sleep=time.sleep,
            clock=time.monotonic, mode=None, test_prefix="test_at4llm_", gemini_entries=None, minute_waits=0,
            prompt_template=ANSWER_PROMPT):
    """mode names the step in the run records (default test4_answers_<model>; src.agent.rq6 passes its own);
    gemini_entries: the Gemini keys to use in turn (default: entry gemini-a only); minute_waits: per-minute limits
    waited out in a row before the session stops (default 0: stop at once, as agent test 4 ran); prompt_template:
    filled with the context line's context, question and document_name (default ANSWER_PROMPT, as every earlier run)."""
    spec, mode = MODELS[model_key], mode or f"test4_answers_{model_key}"
    questions = read_questions(questions_file)
    context_lines = {line["qid"]: line for line in read_lines(Path(output_dir) / CONTEXTS)}
    missing = [row["qid"] for row in questions if row["qid"] not in context_lines]
    if missing:
        raise SystemExit(f"step A is not finished: {len(missing)} qids have no context or step-A failure; run contexts first")
    output = Path(output_dir) / spec["file"]
    dropped = drop_partial_line(output)
    if dropped:
        print(f"dropped a half-written last line of {project_path(output)} ({dropped['bytes']} bytes, kept in "
              f"{dropped['kept_in']}); its qid is answered again")
    saved = {line["qid"] for line in read_lines(output)}
    answerable = [context_lines[row["qid"]] for row in questions if "context" in context_lines[row["qid"]]]
    todo = [line for line in answerable if line["qid"] not in saved][:limit]
    run_id, started = session_id(records_dir, machine), now()
    continues = previous_session(records_dir, mode, output)
    caller = GeminiCaller(spec, sleep, clock, gemini_entries, minute_waits) if model_key == "gemini" else QwenCaller(spec)
    inputs = [Path(questions_file), Path(output_dir) / CONTEXTS]
    opening = {"agent_mode": mode, "output": project_path(output), "continues": continues, "started_at": started,
               "dropped_partial_line": dropped}
    record = start_session(records_dir, run_id, SPEC, opening, inputs, [output], machine, test_prefix)
    done, failures, stopped = [], [], None
    with output.open("a", encoding="utf-8") as handle:
        for line in todo:
            prompt = prompt_template.format(context=line["context"], question=line["question"],  # never the gold
                                            document_name=line.get("document_name", ""))
            try:
                reply, tries, detail = answer_with_retries(caller, prompt, sleep)
            except providers.RateLimit as limit:  # quota or rate limit: nothing saved for this qid; stop the session
                stopped = f"{limit.kind} rate limit at qid {line['qid']}"
                break
            except providers.AuthError as error:  # key refused (note (hh)): nothing saved, no retry; stop the session
                stopped = f"{error} at qid {line['qid']}"
                break
            base = {"qid": line["qid"], "pdf": line["pdf"], "kind": line["kind"], "model": spec["model"],
                    "settings": caller.settings(), "tries": tries}
            if reply is None:
                failures.append({"qid": line["qid"], "reason": detail})
                append_line(handle, {**base, "failure": detail})
            else:
                done.append(line["qid"])
                append_line(handle, {**base, **reply, "answer_seconds": detail})
    stack = {**opening, "llm": caller.info(), "answer_prompt": prompt_template,
             "contexts": project_path(Path(output_dir) / CONTEXTS), "questions": project_path(questions_file),
             "ended_at": now(),
             "skipped_already_saved": len(answerable) - len([line for line in answerable if line["qid"] not in saved]),
             "skipped_step_a_failures": len(questions) - len(answerable), "qids_done": done, "failures": failures,
             "stopped": stopped, "bge_m3_loaded": "sentence_transformers" in sys.modules}
    end_session(record, run_id, SPEC, stack, inputs, [output], {}, machine, "stopped" if stopped else "finished")
    print(f"answers {spec['model']}: {len(done)} new, {len(failures)} failed, {stack['skipped_already_saved']} skipped "
          f"as saved{f' | stopped: {stopped}' if stopped else ''} | {len(saved) + len(done) + len(failures)} of "
          f"{len(answerable)} saved -> {project_path(output)}\nrun record: {project_path(record)}")
    if stopped:  # spec v1.2, RQ6 test (w): a stopped session exits non-zero, so nothing after it runs on partial answers
        raise SystemExit(f"answers stopped ({stopped}); run the same step again to continue")


# ---------- summary ----------

TOKEN_FIELDS = {"gemini": ("input_tokens", "output_tokens", "thinking_tokens"), "qwen": ("input_tokens", "output_tokens")}


def token_summary(lines, fields):
    """Totals and median per answer of each count the model's responses reported (answered qids only; a count the
    response did not give is left out and counted as missing, never estimated)."""
    answered = [line for line in lines if "answer" in line]
    summary = {"answers": len(answered)}
    for field in fields:
        counts = pd.Series([line.get(field) for line in answered], dtype="float")
        summary[field] = {"total": int(counts.sum()), "median_per_answer": counts.median() if counts.notna().any() else None,
                          "answers_with_count": int(counts.notna().sum())}
    return summary


KINDS = ("digital", "scanned")


def answered_models(output_dir):
    """The models with an answer file in output_dir (run 2 has no qwen2.5:3b answers)."""
    return {key: spec for key, spec in MODELS.items() if (Path(output_dir) / spec["file"]).exists()}


def pairs_table(output_dir):
    """One row per qid with a context: context-contained, and per model F1, answer-contained, not found, seconds
    (empty where the model has no answer)."""
    rows = {line["qid"]: {"qid": line["qid"], "pdf": line["pdf"], "kind": line["kind"],
                          "context_contained": contained(line["context"], line["gold"]), "gold": line["gold"]}
            for line in read_lines(Path(output_dir) / CONTEXTS) if "context" in line}
    for key, spec in answered_models(output_dir).items():
        for line in read_lines(Path(output_dir) / spec["file"]):
            if "answer" in line:
                gold = rows[line["qid"]]["gold"]
                rows[line["qid"]].update({f"f1_{key}": token_f1(line["answer"], gold),
                                          f"contained_{key}": contained(line["answer"], gold),
                                          f"not_found_{key}": line["answer"].strip().lower().startswith("not found"),
                                          f"answer_seconds_{key}": line["answer_seconds"]})
    return pd.DataFrame(rows.values()).drop(columns="gold")


def document_mean(frame, column):
    """Question values averaged per document first, then over documents."""
    return round(float(frame.dropna(subset=[column]).groupby("pdf")[column].mean().mean()), 3)


def paired_difference(frame):
    """Paired document bootstrap of F1 Gemini minus qwen2.5:3b over qids both answered: mean, 95% CI, two-sided p."""
    both = frame.dropna(subset=["f1_gemini", "f1_qwen"])
    difference = both.assign(difference=both["f1_gemini"] - both["f1_qwen"]).groupby("pdf")["difference"].mean()
    means = resampled_means(difference.to_numpy()[:, None], np.random.default_rng(SEED))[:, 0]
    low, high = np.quantile(means, [(1 - LEVEL) / 2, (1 + LEVEL) / 2])
    return {"documents": len(difference), "questions": len(both), "difference": round(float(difference.mean()), 3),
            "low": round(float(low), 3), "high": round(float(high), 3),
            "p": float(min(1.0, 2 * min((means <= 0).mean(), (means >= 0).mean())))}


def failures(lines):
    return {"count": sum("failure" in line for line in lines),
            "reasons": [{"qid": line["qid"], "reason": line["failure"]} for line in lines if "failure" in line]}


def summary(output_dir):
    """llm_summary.json (spec note "Agent test 4: LLM comparison", measures and token counts) and llm_pairs.csv."""
    output_dir = Path(output_dir)
    pairs = pairs_table(output_dir)
    pairs.to_csv(output_dir / "llm_pairs.csv", index=False)
    kinds = {kind: pairs[pairs["kind"] == kind] for kind in KINDS}
    models = answered_models(output_dir)
    comparison = None
    if len(models) == len(MODELS):
        comparison = {kind: paired_difference(frame) for kind, frame in kinds.items()}
        for kind, holm_p in zip(KINDS, holm(np.array([comparison[kind]["p"] for kind in KINDS]))):
            comparison[kind]["holm_p"] = float(holm_p)
    answer_lines = {key: read_lines(output_dir / spec["file"]) for key, spec in models.items()}
    result = {
        "context_contained": {kind: document_mean(frame, "context_contained") for kind, frame in kinds.items()},
        "models": {spec["model"]: {
            **{kind: {"questions": int(frame[f"f1_{key}"].notna().sum()), "f1": document_mean(frame, f"f1_{key}"),
                      "answer_contained": document_mean(frame, f"contained_{key}"),
                      "not_found": document_mean(frame, f"not_found_{key}")} for kind, frame in kinds.items()},
            "step_b_failures": failures(answer_lines[key]),
            "answer_seconds": {"median": float(pairs[f"answer_seconds_{key}"].median()),
                               "iqr": [float(pairs[f"answer_seconds_{key}"].quantile(quantile)) for quantile in (0.25, 0.75)]}}
            for key, spec in models.items()},
        "f1_gemini_minus_qwen": comparison and {"resamples": RESAMPLES, "seed": SEED, "level": LEVEL, **comparison},
        "step_a_failures": failures(read_lines(output_dir / CONTEXTS)),
        "tokens": {spec["model"]: token_summary(answer_lines[key], TOKEN_FIELDS[key]) for key, spec in models.items()}}
    (output_dir / "llm_summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items() if key != "tokens"}),
          f"\n-> {project_path(output_dir / 'llm_summary.json')}, {project_path(output_dir / 'llm_pairs.csv')}")


def main():
    arg_parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arg_parser.add_argument("step", choices=("contexts", "answers", "summary"))
    arg_parser.add_argument("--model", choices=tuple(MODELS), help="answers step: which model")
    arg_parser.add_argument("--questions", default=str(QUESTIONS))
    arg_parser.add_argument("--chunker", default=RUN1_SETTING, choices=tuple(SETUPS),
                            help="index setting: run 1 (default) or run 2; sets the default output dir")
    arg_parser.add_argument("--output-dir", help="default data/agent_test4 (run 1) or data/agent_test4/run2_<setting>")
    arg_parser.add_argument("--cache-root", default=str(CACHE), help="contexts step: the index cache")
    arg_parser.add_argument("--records-dir", default=str(RUNS_DIR), help="runs/ (default) or runs/tests/ for tests")
    arg_parser.add_argument("--limit", type=int, help="at most this many new qids this session (tests)")
    arg_parser.add_argument("--machine", default="laptop")
    args = arg_parser.parse_args()
    output_dir = Path(args.output_dir or run_dir(args.chunker))
    if args.step == "contexts":
        contexts(Path(args.questions), output_dir, Path(args.cache_root), Path(args.records_dir), args.machine, args.limit,
                 args.chunker)
    elif args.step == "summary":
        summary(output_dir)
    elif args.model is None:
        arg_parser.error("answers needs --model")
    else:
        answers(args.model, Path(args.questions), output_dir, Path(args.records_dir), args.machine, args.limit)


if __name__ == "__main__":
    main()
