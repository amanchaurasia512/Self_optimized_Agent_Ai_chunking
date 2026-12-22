"""scripts/compute_summary.py: call counts per kind of record, and the answers of a session whose record never closed."""
from scripts.compute_summary import agent_calls, record_row, unclosed_answers


def record(run_id, **stack):
    return {"run_id": run_id, "stack": stack, "environment": {"machine": "kaggle-gpu-t4x2"},
            "costs": {"stages": [{"wall_seconds": 3600, "gpu_name": "Tesla T4"}, {"wall_seconds": 1800, "gpu_name": "none"}]}}


def test_calls_by_kind_of_record():
    assert agent_calls({"agent_mode": "rq6_answers_gemini", "qids_done": ["a", "b"], "failures": ["c"]}) == {"gemini_answers": 2, "gemini_failed": 1}
    assert agent_calls({"agent_mode": "haiku_submit", "requests": 28}) == {"haiku_requests": 28}
    assert agent_calls({"agent_mode": "batch", "answers_by_entry": {"gemini-a": 60, "local": 5}}) == {"gemini_answers": 60}
    assert agent_calls({"agent_mode": "ask", "answer_provider": {"provider": "gemini"}}) == {"gemini_answers": 1}
    assert agent_calls({"agent_mode": "haiku_results"}) == {"gemini_answers": 0}


def test_answers_of_an_unclosed_session_come_from_the_next_one():
    chain = [record("A-1", qids_done=["q"] * 27), record("A-2", continues="A-1", status="running"),
             record("A-3", continues="A-2", skipped_already_saved=369, qids_done=["q"] * 299)]
    assert unclosed_answers(chain) == {"A-2": 342}
    assert record_row(chain[1], "study", {"A-2": 342})["gemini_unclosed_answers"] == 342


def test_hours_are_split_by_the_recorded_gpu():
    row = record_row(record("P3-1"), "study", {})
    assert (row["stage"], row["machine"], row["gpu_hours"], row["cpu_hours"]) == ("embedding and scoring", "kaggle gpu", 1.0, 0.5)
