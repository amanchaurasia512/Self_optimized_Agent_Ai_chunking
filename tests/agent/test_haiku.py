"""Amendment (o)-(q) of the RQ6 test: the Haiku batch builder, Gemini key rotation and the frozen-input hash check.
No network, no key: fake clients and secrets, tiny files."""
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from src.agent import haiku, providers, rq6, test4_llm
from src.common import manifest


# ---------- batch builder ----------

def write_lines(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    return path


def context_line(question_id, **extra):
    return {"qid": question_id, "pdf": "a.pdf", "kind": "mixed", "question": f"Question {question_id}?",
            "gold": "SECRET GOLD", "context": f"Context of {question_id}.", **extra}


def test_custom_id_format_and_limit():
    assert haiku.custom_id("rq6", "top_method1_tree", "0123456789ab") == "rq6-top_method1_tree-0123456789ab"
    assert haiku.custom_id("rq4", "langchain_recursive_size256_overlap0_noprefix", "0123456789ab") == \
        "rq4-langchain_recursive_size256_overlap0-0123456789ab"
    longest = max((haiku.custom_id("rq4", setting, "f" * 12) for setting in haiku.rq4_settings()), key=len)
    assert len(longest) <= 64
    with pytest.raises(ValueError):
        haiku.custom_id("rq6", "tool/x", "0123456789ab")  # "/" is rejected by the Batches API
    with pytest.raises(ValueError):
        haiku.custom_id("rq6", "x" * 60, "0123456789ab")


def test_one_request_per_saved_context(tmp_path):
    rq6_file = write_lines(tmp_path / "tool.jsonl", [context_line("q1"), context_line("q2"),
                                                     {"qid": "q3", "pdf": "a.pdf", "kind": "mixed", "failure": "boom"}])
    rq4_file = write_lines(tmp_path / "rq4.jsonl", [context_line("r1", setting="method1_tree_T256_noprefix"),
                                                    context_line("r1", setting="fixed_token_size1024_overlap0_noprefix"),
                                                    context_line("r2", setting="method1_tree_T256_noprefix")])
    found = [("rq6", "tool", rq6_file, tmp_path / "out" / "tool"),
             ("rq4", "method1_tree_T256_noprefix", rq4_file, tmp_path / "out" / "m1")]
    requests = haiku.build_requests(found)
    assert [request["custom_id"] for request in requests] == ["rq6-tool-q1", "rq6-tool-q2", "rq4-method1_tree_T256-r1",
                                                              "rq4-method1_tree_T256-r2"]
    for request in requests:
        params = request["params"]
        assert {key: value for key, value in params.items() if key != "messages"} == haiku.PARAMS
        assert "temperature" not in params and params["thinking"] == {"type": "disabled"}
        assert params["max_tokens"] == 1024 and params["output_config"] == {"effort": "low"}
        prompt = params["messages"][0]["content"]
        assert "SECRET GOLD" not in prompt and prompt.startswith("Answer the question using only the context below")
    assert len(haiku.build_requests(found, limit=1)) == 2  # the trial: first context of each part and setup


def test_builder_refuses_missing_files_and_repeated_ids(tmp_path):
    with pytest.raises(SystemExit):
        haiku.build_requests([("rq6", "tool", tmp_path / "none.jsonl", tmp_path)])
    twice = write_lines(tmp_path / "twice.jsonl", [context_line("q1"), context_line("q1")])
    with pytest.raises(SystemExit):
        haiku.build_requests([("rq6", "tool", twice, tmp_path)])


def test_reply_line_keeps_the_test4_format():
    request = {"qid": "q1", "pdf": "a.pdf", "kind": "mixed", "custom_id": "rq6-tool-q1"}
    message = {"content": [{"type": "text", "text": "five years"}], "usage": {"input_tokens": 1300, "output_tokens": 3},
               "stop_reason": "end_turn", "model": haiku.MODEL}
    line = haiku.reply_line(request, {"type": "succeeded", "message": message}, "batch_1", 1)
    assert line["answer"] == "five years" and line["input_tokens"] == 1300 and line["tries"] == 1
    assert line["batch_id"] == "batch_1" and "temperature" not in line["settings"]
    assert line["settings"]["max_tokens"] == 1024 and line["stop_reason"] == "end_turn"
    failed = haiku.reply_line(request, {"type": "errored", "error": "overloaded"}, "batch_2", 2)
    assert failed["failure"] == "errored: overloaded" and "answer" not in failed
    assert haiku.cost([line])["usd"] == pytest.approx((1300 * 0.05 + 3 * 0.25) / 1e6, abs=1e-4)


def test_stopped_at_cap_counts_max_tokens_answers(tmp_path):
    write_lines(tmp_path / "rq6" / "tool" / haiku.ANSWER_FILE,
                [{"qid": "q1", "answer": "cut", "stop_reason": "max_tokens"},
                 {"qid": "q2", "answer": "five years", "stop_reason": "end_turn"}, {"qid": "q3", "failure": "errored"}])
    write_lines(tmp_path / "at4" / "run1" / haiku.ANSWER_FILE, [{"qid": "q4", "answer": "cut", "stop_reason": "max_tokens"}])
    counts = haiku.stopped_at_cap(tmp_path)
    assert counts["max_tokens"] == 1024 and counts["total"] == 2
    assert sorted((value["answered"], value["max_tokens"]) for value in counts["files"].values()) == [(1, 1), (2, 1)]


# ---------- Gemini key rotation ----------

def test_gemini_key_entries_from_secrets_name_the_alias_only():
    found = {"GEMINI_KEY_1": "k1", "GEMINI_KEY_2": "k2", "GEMINI_KEY_4": "k4"}
    entries = providers.gemini_key_entries("gemini-3.5-flash-lite", lookup=found.get)
    assert [entry["name"] for entry in entries] == ["GEMINI_KEY_1", "GEMINI_KEY_2"]  # stops at the first gap
    assert not any(value in json.dumps(entries) for value in found.values())
    assert providers.secrets_present(["GEMINI_KEY_1", "GEMINI_KEY_3"], lookup=found.get) == \
        {"GEMINI_KEY_1": True, "GEMINI_KEY_3": False}


def test_secret_entries_read_their_key_from_the_environment(monkeypatch):
    monkeypatch.setenv("GEMINI_KEY_1", "from-env")
    entry = providers.gemini_key_entries("model")[0]
    assert providers.read_key(entry) == "from-env"
    monkeypatch.delenv("GEMINI_KEY_1")
    with pytest.raises(providers.ProviderError, match="GEMINI_KEY_1 not found"):
        providers.read_key(entry)


def rotating_caller(monkeypatch, outcomes):
    """A GeminiCaller over two key entries whose calls give the listed outcomes per entry, in order."""
    spec = test4_llm.MODELS["gemini"]
    entries = [{"name": f"GEMINI_KEY_{number}", "provider": "gemini", "model": spec["model"],
                "key_secret": f"GEMINI_KEY_{number}"} for number in (1, 2)]
    calls = []

    def ask_entry(entry, prompt, settings):
        calls.append(entry["name"])
        outcome = outcomes[entry["name"]].pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return {"answer": outcome, "input_tokens": 10, "output_tokens": 1, "thinking_tokens": None, "model_version": "x"}

    monkeypatch.setattr(providers, "ask_entry", ask_entry)
    return test4_llm.GeminiCaller(spec, lambda seconds: None, lambda: 0.0, entries), calls


def test_daily_limit_moves_to_the_next_key_and_records_the_alias(monkeypatch):
    caller, calls = rotating_caller(monkeypatch, {"GEMINI_KEY_1": ["one", providers.RateLimit("daily")],
                                                  "GEMINI_KEY_2": ["two", "three"]})
    assert caller("p")["entry"] == "GEMINI_KEY_1"
    second = caller("p")
    assert (second["answer"], second["entry"]) == ("two", "GEMINI_KEY_2")
    assert caller("p")["entry"] == "GEMINI_KEY_2"
    assert calls == ["GEMINI_KEY_1", "GEMINI_KEY_1", "GEMINI_KEY_2", "GEMINI_KEY_2"]
    info = caller.info()
    assert info["entries"] == ["GEMINI_KEY_1", "GEMINI_KEY_2"] and info["switches"][0]["to"] == "GEMINI_KEY_2"


def test_minute_limit_and_the_last_daily_limit_still_stop(monkeypatch):
    caller, calls = rotating_caller(monkeypatch, {"GEMINI_KEY_1": [providers.RateLimit("minute")], "GEMINI_KEY_2": []})
    with pytest.raises(providers.RateLimit):
        caller("p")
    assert calls == ["GEMINI_KEY_1"]
    caller, calls = rotating_caller(monkeypatch, {"GEMINI_KEY_1": [providers.RateLimit("daily")],
                                                  "GEMINI_KEY_2": [providers.RateLimit("daily")]})
    with pytest.raises(providers.RateLimit):
        caller("p")
    assert calls == ["GEMINI_KEY_1", "GEMINI_KEY_2"]


def test_default_caller_is_entry_gemini_a_only(monkeypatch):
    spec = test4_llm.MODELS["gemini"]
    monkeypatch.setattr(providers, "named_entry", lambda name: {"name": name, "provider": "gemini", "model": spec["model"]})
    caller = test4_llm.GeminiCaller(spec, lambda seconds: None, lambda: 0.0)
    assert [entry["name"] for entry in caller.entries] == ["gemini-a"]


# ---------- frozen-input hash check ----------

def test_changed_inputs_finds_missing_and_altered_files(tmp_path):
    (tmp_path / "same.pdf").write_bytes(b"%PDF same")
    (tmp_path / "altered.pdf").write_bytes(b"%PDF altered")
    expected = {"same.pdf": manifest.file_sha256(tmp_path / "same.pdf"), "altered.pdf": "0" * 64, "gone.pdf": "1" * 64}
    assert rq6.changed_inputs(expected, root=tmp_path) == {"altered.pdf": "SHA-256 differs from docs/rq6_manifest.json",
                                                           "gone.pdf": "missing"}


def test_refuse_changed_stops_on_unknown_or_altered_pdfs(tmp_path, monkeypatch):
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF frozen")
    path = manifest.project_path(pdf)
    frozen = {path: manifest.file_sha256(pdf)}  # hashed once, as the manifest was at freeze time
    monkeypatch.setattr(rq6, "frozen_hashes", lambda: frozen)
    rq6.refuse_changed([path])
    with pytest.raises(SystemExit, match="not in docs/rq6_manifest.json"):
        rq6.refuse_changed([path, "data/other.pdf"])
    pdf.write_bytes(b"%PDF changed")
    with pytest.raises(SystemExit, match="SHA-256 differs"):
        rq6.refuse_changed([path])


def test_frozen_hashes_cover_every_frozen_input(tmp_path):
    frozen = {"mmlongbench": {"documents": [{"doc_id": "a.pdf", "sha256": "1" * 64}]},
              "mixed": {"documents": [{"pdf": "data/rq6/mixed/b.pdf", "sha256": "2" * 64}]},
              "question_lists": {"data/rq6/questions.csv": {"sha256": "3" * 64, "qids": []}}}
    (tmp_path / "manifest.json").write_text(json.dumps(frozen), encoding="utf-8")
    assert rq6.frozen_hashes(tmp_path / "manifest.json") == {
        "data/external/mmlongbench_doc/documents/a.pdf": "1" * 64, "data/rq6/mixed/b.pdf": "2" * 64,
        "data/rq6/questions.csv": "3" * 64}


# ---------- pip freeze in run records ----------

def test_records_carry_the_pip_freeze_only_when_set(tmp_path, monkeypatch):
    freeze = tmp_path / "freeze.txt"
    freeze.write_text("docling==2.143.0\ntorch==2.11.0\n", encoding="utf-8")
    plain = manifest.build_manifest("A-TEST-1", "spec", {}, [], [], {}, "laptop")
    assert "pip_freeze" not in plain["environment"]
    monkeypatch.setenv("PIP_FREEZE_FILE", str(freeze))
    record = manifest.build_manifest("A-TEST-2", "spec", {}, [], [], {}, "kaggle-gpu-t4x2")
    assert record["environment"]["pip_freeze"] == ["docling==2.143.0", "torch==2.11.0"]


# ---------- batch submit, results and retry with a fake client ----------

class FakeBatches:
    def __init__(self, outcomes, listed=()):
        self.outcomes, self.sent, self.listed = outcomes, [], list(listed)

    def create(self, requests):
        self.sent.append([request["custom_id"] for request in requests])
        batch = listed_batch(f"batch_{len(self.sent)}", len(requests))
        self.listed.insert(0, batch)
        return batch

    def list(self, limit):
        return iter(self.listed)

    def retrieve(self, batch_id):
        counts = SimpleNamespace(processing=0, succeeded=1, errored=1, canceled=0, expired=0)
        return SimpleNamespace(id=batch_id, processing_status="ended", request_counts=counts)

    def results(self, batch_id):
        for key in self.sent[int(batch_id.split("_")[1]) - 1]:
            outcome = self.outcomes[batch_id].get(key, "errored")
            if outcome == "errored":
                yield SimpleNamespace(custom_id=key, result=SimpleNamespace(type="errored", error="overloaded"))
            else:
                message = {"content": [{"type": "text", "text": outcome}], "usage": {"input_tokens": 9, "output_tokens": 2},
                           "stop_reason": "end_turn", "model": haiku.MODEL}
                yield SimpleNamespace(custom_id=key, result=SimpleNamespace(
                    type="succeeded", message=SimpleNamespace(to_dict=lambda message=message: message)))


def listed_batch(batch_id, count, created_at=None):
    """A batch as the API lists it: id, creation time and request counts (all still processing)."""
    counts = SimpleNamespace(processing=count, succeeded=0, errored=0, canceled=0, expired=0)
    return SimpleNamespace(id=batch_id, created_at=created_at or datetime.now(timezone.utc), request_counts=counts)


def trial_batch(tmp_path, monkeypatch, problems=None):
    """haiku in trial mode over two contexts of one RQ6 setup, the RQ6 completeness check answering problems."""
    contexts = write_lines(tmp_path / "contexts.jsonl", [context_line("q1"), context_line("q2")])
    monkeypatch.setattr(haiku, "TRIAL", tmp_path / "trial")
    monkeypatch.setattr(haiku, "sources", lambda limit: [("rq6", "tool", contexts, tmp_path / "trial" / "rq6" / "tool")])
    monkeypatch.setattr(haiku, "rq6_problems", lambda limit=None: problems or {})
    return tmp_path / "trial" / "rq6" / "tool" / haiku.ANSWER_FILE


def test_submit_refuses_incomplete_rq6_contexts(tmp_path, monkeypatch):
    trial_batch(tmp_path, monkeypatch, {"baseline contexts": "3 missing"})
    client = SimpleNamespace(messages=SimpleNamespace(batches=FakeBatches({})))
    with pytest.raises(SystemExit, match="haiku submit refused, inputs incomplete .*baseline contexts: 3 missing"):
        haiku.submit("laptop", limit=2, client=client)
    assert client.messages.batches.sent == [] and not (tmp_path / "trial" / "batches.json").exists()


def test_submit_never_sends_twice_after_a_stop_while_sending(tmp_path, monkeypatch):
    trial_batch(tmp_path, monkeypatch)
    started = datetime.now(timezone.utc).replace(microsecond=0)
    haiku.save_state(tmp_path / "trial", {"first": {"status": "submitting", "started_at": started.isoformat(),
                                                    "requests": str(tmp_path / "trial" / "requests_first.jsonl"),
                                                    "count": 2}})
    write_lines(tmp_path / "trial" / "requests_first.jsonl", [{"custom_id": "rq6-tool-q1", "part": "rq6", "setup": "tool"},
                                                              {"custom_id": "rq6-tool-q2", "part": "rq6", "setup": "tool"}])
    nothing = FakeBatches({}, [listed_batch("other_size", 5), listed_batch("too_old", 2, started - timedelta(hours=1))])
    with pytest.raises(SystemExit, match="0 batches of 2 requests were created since"):
        haiku.submit("laptop", limit=2, client=SimpleNamespace(messages=SimpleNamespace(batches=nothing)))
    assert nothing.sent == []
    found = FakeBatches({}, [listed_batch("batch_sent_before_the_stop", 2), listed_batch("too_old", 2, started - timedelta(hours=1))])
    haiku.submit("laptop", limit=2, client=SimpleNamespace(messages=SimpleNamespace(batches=found)))
    state = haiku.load_state(tmp_path / "trial")
    assert found.sent == [] and state["first"]["id"] == "batch_sent_before_the_stop" and state["first"]["found_in_api"]
    with pytest.raises(SystemExit, match="already submitted"):
        haiku.submit("laptop", limit=2, client=SimpleNamespace(messages=SimpleNamespace(batches=found)))
    assert found.sent == []


def test_wait_run_again_never_saves_a_custom_id_twice(tmp_path, monkeypatch):
    answers = trial_batch(tmp_path, monkeypatch)
    client = SimpleNamespace(messages=SimpleNamespace(batches=FakeBatches({"batch_1": {"rq6-tool-q1": "five years"}})))
    haiku.submit("laptop", limit=2, client=client)
    haiku.wait("laptop", limit=2, client=client, sleep=lambda seconds: None)
    state = haiku.load_state(tmp_path / "trial")
    del state["first"]["saved_at"]  # as if stopped after the answers were saved but before saved_at
    haiku.save_state(tmp_path / "trial", state)
    haiku.wait("laptop", limit=2, client=client, sleep=lambda seconds: None)
    assert [line["custom_id"] for line in test4_llm.read_lines(answers)] == ["rq6-tool-q1"]
    newest = max((manifest.RUNS_DIR / "tests").glob("test_haiku_*.json"), key=lambda path: path.stat().st_mtime)
    assert json.loads(newest.read_text())["stack"]["already_saved_not_appended"] == ["rq6-tool-q1"]


def test_submit_wait_retry_once(tmp_path, monkeypatch):
    trial_batch(tmp_path, monkeypatch)
    client = SimpleNamespace(messages=SimpleNamespace(batches=FakeBatches(
        {"batch_1": {"rq6-tool-q1": "five years"}, "batch_2": {}})))
    haiku.submit("laptop", limit=2, client=client)
    with pytest.raises(SystemExit):
        haiku.submit("laptop", limit=2, client=client)  # one batch only
    haiku.wait("laptop", limit=2, client=client, sleep=lambda seconds: None)
    answers = tmp_path / "trial" / "rq6" / "tool" / haiku.ANSWER_FILE
    assert [line["qid"] for line in test4_llm.read_lines(answers)] == ["q1"]
    haiku.retry("laptop", limit=2, client=client)
    assert client.messages.batches.sent == [["rq6-tool-q1", "rq6-tool-q2"], ["rq6-tool-q2"]]
    with pytest.raises(SystemExit):
        haiku.retry("laptop", limit=2, client=client)  # re-sent once only
    haiku.wait("laptop", limit=2, client=client, sleep=lambda seconds: None)
    lines = test4_llm.read_lines(answers)
    assert lines[-1]["qid"] == "q2" and lines[-1]["failure"].startswith("errored") and lines[-1]["tries"] == 2
    records = sorted((manifest.RUNS_DIR / "tests").glob("test_haiku_*.json"))
    assert len(records) == 4
    first = json.loads(records[1].read_text())
    assert first["stack"]["errored_custom_ids"] == ["rq6-tool-q2"] and first["stack"]["batch_id"] == "batch_1"


# ---------- kaggle_check keys: one minimal call per key ----------

class AuthenticationError(Exception):
    """Named as the anthropic SDK's class, so failure_kind sees the same type name."""


def test_keys_check_reports_each_alias_without_the_key(monkeypatch, capsys):
    from src.agent import kaggle_check
    secrets = {"ANTHROPIC_API_KEY": "sk-secret-anthropic", "GEMINI_KEY_1": "g-secret-one", "GEMINI_KEY_2": "g-secret-two"}
    monkeypatch.setattr(providers, "secret", secrets.get)
    sent = []

    def create(**params):
        sent.append(params)
        raise AuthenticationError("invalid x-api-key")

    monkeypatch.setattr(providers, "anthropic_client",
                        lambda: SimpleNamespace(messages=SimpleNamespace(create=create)))
    outcomes = {"GEMINI_KEY_1": {"answer": "Hello"}, "GEMINI_KEY_2": providers.RateLimit("daily")}

    def ask_entry(entry, prompt, settings):
        assert settings == {"max_output_tokens": 5} and entry["model"] == test4_llm.MODELS["gemini"]["model"]
        outcome = outcomes[entry["name"]]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(providers, "ask_entry", ask_entry)
    with pytest.raises(SystemExit) as stop:
        kaggle_check.keys()
    assert stop.value.code == 1
    printed = capsys.readouterr().out
    assert "ANTHROPIC_API_KEY: FAIL (invalid key)" in printed and "GEMINI_KEY_1: OK" in printed
    assert "GEMINI_KEY_2: FAIL (quota)" in printed and "3 keys checked, 2 failed" in printed
    assert not any(value in printed or value[:6] in printed for value in secrets.values())
    assert sent[0]["model"] == "claude-haiku-5-5" and sent[0]["max_tokens"] == 5
    assert not list(manifest.RUNS_DIR.rglob("*.json"))  # a check, not a run


def test_keys_check_passes_when_every_key_works(monkeypatch, capsys):
    from src.agent import kaggle_check
    monkeypatch.setattr(providers, "secret", {"GEMINI_KEY_1": "g"}.get)
    monkeypatch.setattr(providers, "ask_entry", lambda entry, prompt, settings: {"answer": "Hi"})
    kaggle_check.keys()
    assert "GEMINI_KEY_1: OK" in capsys.readouterr().out


def test_failure_kinds():
    from src.agent import kaggle_check
    named = lambda name, text="": type(name, (Exception,), {})(text)
    assert kaggle_check.failure_kind(providers.RateLimit("minute")) == "rate limit"
    assert kaggle_check.failure_kind(named("RateLimitError")) == "rate limit"
    assert kaggle_check.failure_kind(named("BadRequestError", "Your credit balance is too low")) == "quota"
    assert kaggle_check.failure_kind(named("APIConnectionError")) == "network"
    assert kaggle_check.failure_kind(providers.ProviderError("failed: ClientError: 400 API key not valid")) == "invalid key"
    assert kaggle_check.failure_kind(ValueError("x")) == "other (ValueError)"


# ---------- RQ4 contexts: only from files as locked ----------

def test_refuse_unlocked_stops_on_a_changed_file(tmp_path):
    locked_file = tmp_path / "answers.jsonl"
    locked_file.write_text('{"answer": "a"}\n', encoding="utf-8")
    checksums = tmp_path / "checksums.txt"
    checksums.write_text(f"# header\n{manifest.file_sha256(locked_file)}  {manifest.project_path(locked_file)}\n",
                         encoding="utf-8")
    haiku.refuse_unlocked([locked_file], checksums)
    locked_file.write_text('{"answer": "b"}\n', encoding="utf-8")
    with pytest.raises(SystemExit, match="not as locked"):
        haiku.refuse_unlocked([locked_file], checksums)


def test_rerun_batch_holds_only_contexts_that_replaced_a_failure(tmp_path):
    """Clarification (y): the second batch asks only for the baseline contexts appended by contexts --rerun-failures,
    and refuses when one of them already has a Haiku answer."""
    contexts = write_lines(tmp_path / "baseline" / "contexts.jsonl",
                           [context_line("q1"), {"qid": "q2", "failure": "matmul"},
                            context_line("q2", context="", replaces_failure=True)])
    folder = tmp_path / "answers"
    found = [("rq6", "tool", tmp_path / "tool.jsonl", tmp_path / "tool"), ("rq6", "baseline", contexts, folder)]
    requests = haiku.rerun_requests(found)
    assert [request["custom_id"] for request in requests] == ["rq6-baseline-q2"]
    assert "Context:\n\n" in requests[0]["params"]["messages"][0]["content"]  # the empty context, never the gold
    write_lines(folder / haiku.ANSWER_FILE, [{"qid": "q2", "answer": "not found"}])
    with pytest.raises(SystemExit, match="already have a Haiku answer"):
        haiku.rerun_requests(found)
