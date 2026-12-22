"""Compute totals of every run record (runs/, runs/tests/) created up to a date: wall-clock hours of the recorded stages per
study stage and machine, and the Gemini and Claude Haiku calls. Reads run records only; writes one CSV, never overwritten:
    .venv/bin/python -m scripts.compute_summary --until 2026-12-22
Hour rules as in data/results/supplementary-20261114/tools/tables.py: a stage counts as GPU time if it recorded a GPU."""
import argparse
import json

import pandas as pd

from src.common.manifest import PROJECT_ROOT, project_path

OUTPUT = PROJECT_ROOT / "data" / "results" / "compute"
STAGES = {"P0": "analysis", "P1": "extraction", "P2": "chunking", "P3": "embedding and scoring", "P4": "analysis", "P5": "analysis",
          "P6": "answer quality", "A": "agent and RQ6"}  # by the run id's prefix


def machine(name):
    return "laptop" if name == "laptop" else "kaggle cpu" if name == "kaggle-cpu" else "kaggle gpu"


def agent_calls(stack):
    """Gemini answers and failed calls, and Haiku batch requests, of one agent record."""
    mode, provider = stack.get("agent_mode") or "", stack.get("answer_provider") or {}
    if mode.endswith("_gemini"):
        return {"gemini_answers": len(stack.get("qids_done") or []), "gemini_failed": len(stack.get("failures") or [])}
    if mode == "haiku_submit":
        return {"haiku_requests": stack["requests"]}
    if mode == "batch":
        return {"gemini_answers": sum(count for entry, count in (stack.get("answers_by_entry") or {}).items() if entry.startswith("gemini"))}
    return {"gemini_answers": int(provider.get("provider") == "gemini")}


def unclosed_answers(records):
    """{run id: answers} of Gemini sessions that never closed: what the next session found saved, minus what the closed
    sessions before the unclosed one list."""
    stacks = {record["run_id"]: record["stack"] for record in records}
    found = {}
    for run_id, stack in stacks.items():
        previous = stack.get("continues")
        if previous in stacks and stacks[previous].get("status") == "running":
            earlier, done = stacks[previous].get("continues"), 0
            while earlier in stacks:
                done, earlier = done + len(stacks[earlier].get("qids_done") or []), stacks[earlier].get("continues")
            found[previous] = stack["skipped_already_saved"] - done
    return found


def record_row(record, group, unclosed):
    prefix, stages = record["run_id"].split("-")[0], (record["costs"] or {}).get("stages", [])
    hours = {device: sum(stage["wall_seconds"] for stage in stages if (stage["gpu_name"] == "none") == (device == "cpu")) / 3600 for device in ("gpu", "cpu")}
    row = {"group": group, "stage": STAGES.get(prefix, "other"), "machine": machine(record["environment"]["machine"]), "records": 1,
           "gpu_hours": hours["gpu"], "cpu_hours": hours["cpu"], "gemini_chunker_calls": sum(stage.get("llm_calls", 0) for stage in stages),
           "gemini_quality_answers": sum(stage.get("calls", 0) for stage in stages), "gemini_answers": 0, "gemini_failed": 0,
           "gemini_unclosed_answers": unclosed.get(record["run_id"], 0), "haiku_requests": 0}
    return row | (agent_calls(record["stack"]) if prefix == "A" else {})


def summary(root, until):
    rows = []
    for group, pattern in (("study", "*.json"), ("tests", "tests/**/*.json")):
        records = [json.loads(path.read_text(encoding="utf-8")) for path in sorted((root / "runs").glob(pattern))]
        records = [record for record in records if record["created_at"][:10] <= until]
        unclosed = unclosed_answers(records)
        rows += [record_row(record, group, unclosed) for record in records]
    return pd.DataFrame(rows).groupby(["group", "stage", "machine"]).sum().round(4).reset_index()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--until", required=True, help="last day of created_at (UTC), YYYY-MM-DD")
    until = parser.parse_args().until
    path = OUTPUT / f"compute_{until.replace('-', '')}.csv"
    if path.exists():
        raise SystemExit(f"stopped: {project_path(path)} exists")
    table = summary(PROJECT_ROOT, until)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=False)
    print(table.to_string(), "\n", table.groupby("group").sum(numeric_only=True).to_string(), f"\n-> {project_path(path)}")


if __name__ == "__main__":
    main()
