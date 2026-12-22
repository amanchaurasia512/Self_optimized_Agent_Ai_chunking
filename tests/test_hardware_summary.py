"""scripts/hardware_summary.py: which stages count, and the median and the peaks per group."""
from scripts.hardware_summary import record_rows, summary


def record(stack, *stages, run_id="P1-1"):
    named = [{"stage": name, "status": status, "wall_seconds": seconds, "peak_ram_mb": ram, "gpu_peak_mb": 0.0} for name, status, seconds, ram in stages]
    return {"run_id": run_id, "stack": stack, "environment": {"machine": "kaggle"}, "costs": {"stages": named}}


def test_variants_sanity_chunkers_and_other_stages_are_left_out():
    parse, chunk = ("parse:a", "ok", 1.0, 10.0), ("chunk:docling:a", "ok", 1.0, 10.0)
    assert record_rows(record({"parser": {"name": "docling", "version": "2", "settings": {"variant": "ocr_off"}}}, parse)) == []
    assert record_rows(record({"chunker": {"name": "sanity_random_cut", "version": "1"}}, chunk)) == []
    assert record_rows(record({"parser": {"name": "docling", "version": "2"}}, ("drop_rule", "ok", 1.0, 10.0), chunk)) == []
    assert [row["document"] for row in record_rows(record({"chunker": {"name": "page", "version": "1"}}, chunk))] == ["a"]


def test_median_peak_and_failed_documents():
    parser = {"parser": {"name": "docling", "version": "2"}}
    table = summary([record(parser, ("parse:a", "ok", 1.0, 10.0), ("parse:b", "ok", 9.0, 30.0)),
                     record(parser, ("parse:a", "ok", 2.0, 20.0), ("parse:c", "failed", 99.0, 99.0), run_id="P1-2")])
    row = table.iloc[0]
    assert (len(table), row["records"], row["documents"], row["timed"], row["failed"]) == (1, 2, 2, 3, 1)
    assert (row["median_seconds"], row["max_seconds"], row["peak_ram_mb"]) == (2.0, 9.0, 30.0)
