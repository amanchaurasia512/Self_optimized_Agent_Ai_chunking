"""Measured time and peak memory per parser and per chunker: one row per name, version and machine, from the stages of the
extraction (P1) and chunking (P2) run records created up to a date. Reads run records only; writes one CSV, never overwritten:
    .venv/bin/python -m scripts.hardware_summary --until 2026-12-22
Seconds are per document. Peak RAM is that of the whole process, sampled every 0.05 s (src/common/cost_logger.py), so it includes
loaded libraries and earlier documents of the same run; GPU memory is what PyTorch allocated. Left out: parser settings other
than the default (RQ5(a)) and the scorer's sanity chunkers."""
import argparse
import json

import pandas as pd

from scripts.compute_summary import OUTPUT, machine
from src.common.manifest import PROJECT_ROOT, project_path

STAGES = {"parse": "parser", "chunk": "chunker"}  # first part of the stage name; other stages are not summed here
GROUP = ["kind", "name", "version", "machine"]


def record_rows(record):
    """One row per parsed or chunked document of a record: stages 'parse:<document>' and 'chunk:<parser>:<document>'."""
    rows = []
    for stage in (record["costs"] or {}).get("stages", []):
        step, *place = stage["stage"].split(":")
        part = record["stack"].get(STAGES.get(step, "")) if place else None
        if not part or "variant" in (part.get("settings") or {}) or part["name"].startswith("sanity"):
            continue
        rows.append({"kind": STAGES[step], "name": part["name"], "version": part.get("version", "") if step == "parse" else "", "machine": machine(record["environment"]["machine"]),
                     "record": record["run_id"], "document": place[-1], "ok": stage["status"] == "ok",
                     "seconds": stage["wall_seconds"], "ram": stage["peak_ram_mb"], "gpu": stage["gpu_peak_mb"]})
    return rows


def summary(records):
    frame = pd.DataFrame([row for record in records for row in record_rows(record)])
    failed = frame[~frame["ok"]].groupby(GROUP).size()
    table = frame[frame["ok"]].groupby(GROUP).agg(
        records=("record", "nunique"), documents=("document", "nunique"), timed=("seconds", "size"), median_seconds=("seconds", "median"),
        max_seconds=("seconds", "max"), peak_ram_mb=("ram", "max"), gpu_peak_mb=("gpu", "max"))
    return table.assign(failed=failed.reindex(table.index, fill_value=0)).round(3).reset_index()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--until", required=True, help="last day of created_at (UTC), YYYY-MM-DD")
    until = parser.parse_args().until
    path = OUTPUT / f"hardware_{until.replace('-', '')}.csv"
    if path.exists():
        raise SystemExit(f"stopped: {project_path(path)} exists")
    records = [json.loads(file.read_text(encoding="utf-8")) for file in sorted((PROJECT_ROOT / "runs").glob("P[12]-*.json"))]
    table = summary([record for record in records if record["created_at"][:10] <= until])
    table.to_csv(path, index=False)
    print(table.to_string(), f"\nwritten: {project_path(path)}")


if __name__ == "__main__":
    main()
