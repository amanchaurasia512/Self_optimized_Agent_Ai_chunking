"""MMLongBench-Doc from the dataset to the scored documents: counts only, with the keep rule of the RQ6 freeze
(src/agent/rq6.py), checked against the documents that were scored. Reads the dataset's parquet file (not distributed) and the
RQ6 measures; writes data/rq6/mmlb_document_counts.json, never overwritten:
    .venv/bin/python -m scripts.rq6_document_counts"""
import json

import pandas as pd

from src.agent.rq6 import FAILED_DOWNLOADS, MMLB_PARQUET, MMLB_REPO, MMLB_REVISION, OVERLAP, keep_mmlb, mmlb_table
from src.common.manifest import PROJECT_ROOT, file_sha256, project_path

MEASURES = PROJECT_ROOT / "data" / "rq6" / "A-LOCAL-20261209-4_measures.csv"
OUTPUT = PROJECT_ROOT / "data" / "rq6" / "mmlb_document_counts.json"


def document_counts(parquet, measures):
    frame = mmlb_table(parquet)
    kept, dropped = keep_mmlb(frame), set(OVERLAP) | set(FAILED_DOWNLOADS)
    every, frozen, answerable, page = (set(part["doc_id"]) for part in (frame, kept, kept[kept["answerable"]], kept[kept["page_hit"]]))
    scored = measures[(measures["kind"] == "mmlb") & (measures["setup"] == "tool")]
    if not dropped <= every or frozen != set(scored["doc_id"]) or page != set(scored[scored["evidence_page_hit"].notna()]["doc_id"]):
        raise ValueError("the keep rule does not repeat the scored RQ6 documents")
    return {"Dataset": len(every), "Dropped": len(dropped), "Overlap": len(OVERLAP), "FailedDownload": len(FAILED_DOWNLOADS),
            "NoKeepableQuestion": len(every - dropped - frozen), "Frozen": len(frozen), "UnanswerableOnly": len(frozen - answerable),
            "Answerable": len(answerable), "NoEvidencePage": len(answerable - page), "EvidencePage": len(page)}


def main():
    if OUTPUT.exists():
        raise SystemExit(f"stopped: {project_path(OUTPUT)} exists")
    counts = document_counts(MMLB_PARQUET, pd.read_csv(MEASURES))
    OUTPUT.write_text(json.dumps({"dataset": MMLB_REPO, "revision": MMLB_REVISION, "parquet_sha256": file_sha256(MMLB_PARQUET),
                                  "measures_sha256": file_sha256(MEASURES), "documents": counts}, indent=2) + "\n", encoding="utf-8")
    print(OUTPUT.read_text(encoding="utf-8"), f"-> {project_path(OUTPUT)}")


if __name__ == "__main__":
    main()
