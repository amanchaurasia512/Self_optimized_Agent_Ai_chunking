"""Chunk-size shares on the basis of spec v1.2 note (kk) item 5, reporting only: per document set, parser and size-256
setting, the chunks, those above 256 tokens, their share and the largest chunk. Scored sets: the documents in the locked
score file for each parser and setting; settings: the primary size-256 chunkers and method1_tree T256 with heading
prefix. RQ6: langchain_recursive 256 (the tool) of every PDF, on the parser it was routed to; PDFs with the same SHA-256
count once. Only token counts are kept from a chunk file; no text is kept or printed. Every input except pdfs/split.csv
must match docs/paper_checksums*.txt, else nothing is written. Writes data/results/chunk_shares/<run id>.csv and a run
record (P2-SHARES-<date>-n); never overwrites. From the repo root:
    .venv/bin/python -m scripts.chunk_size_shares --final            (reads held-out chunk files: token counts only)
    .venv/bin/python -m scripts.chunk_size_shares --compare <run id>  (that CSV against note (kk) item 5; writes nothing)"""
import argparse
import json
import re

import pandas as pd

from scripts.h2_embed_bundle import PRIMARY_SETUPS, primary_settings
from src.common.cost_logger import CostLogger
from src.common.manifest import PROJECT_ROOT, build_manifest, code_version, file_sha256, new_run_id, project_path, write_manifest
from src.common.split import SPLIT_FILE

DATA = PROJECT_ROOT / "data"
OUTPUT = DATA / "results" / "chunk_shares"
SCORES = {"tuning": "P3-LOCAL-20261105-4", "held-out 1": "P3-FINAL-20261106-1", "held-out 2": "P3-H2-20261124-1"}
TARGET, PARSERS = 256, ("docling", "pdfplumber")
LANGCHAIN = "langchain_recursive_size256_overlap0_noprefix"
PREFIX, SUPERSEDED = "method1_tree_T256_prefix", "method1_tree_T256_prefix_v11"  # _v11: old outputs, kept when the prefix settings were re-made
PREFIXED = (PREFIX, SUPERSEDED)
QUESTIONS = DATA / "rq6" / "questions.csv"
CACHE = DATA / "rq6" / "cache"

# Note (kk) item 5, langchain_recursive 256: (set, parser) -> documents, above 256, chunks, share in %, largest chunk.
NOTE = {("tuning", "docling"): (20, 440, 3189, 13.8, 512), ("held-out 1", "docling"): (20, 673, 5331, 12.6, 464),
        ("held-out 2", "docling"): (52, 693, 6535, 10.6, 943), ("tuning", "pdfplumber"): (20, 437, 2707, 16.1, 463),
        ("held-out 1", "pdfplumber"): (20, 686, 4482, 15.3, 461), ("held-out 2", "pdfplumber"): (53, 758, 5837, 13.0, 518),
        ("RQ6 mmlb", "docling"): (39, 229, 2712, 8.4, 458), ("RQ6 mixed", "docling"): (50, 370, 2511, 14.7, 490),
        ("RQ6 mmlb", "pdfplumber"): (86, 1571, 9586, 16.4, 514)}


# ---------- inputs ----------

def locked_hashes(folder=PROJECT_ROOT / "docs"):
    """path -> every SHA-256 listed for it in docs/paper_checksums*.txt."""
    found = {}
    for file in sorted(folder.glob("paper_checksums*.txt")):
        for digest, path in re.findall(r"(?m)^([0-9a-f]{64})  (.+)$", file.read_text(encoding="utf-8")):
            found.setdefault(path, set()).add(digest)
    return found


def check_locked(paths, locked):
    problems = [project_path(path) for path in paths if file_sha256(path) not in locked.get(project_path(path), ())]
    if problems:
        raise SystemExit(f"{len(problems)} inputs not locked or changed, nothing written, e.g. {problems[:3]}")


def scored_files(scores, settings, chunks=DATA / "chunks"):
    """(parser, setting) -> {doc_id: chunk file} for the documents of a score file."""
    pairs = scores.loc[scores["setting"].isin(settings), ["parser", "setting", "doc_id"]].drop_duplicates()
    return {key: {doc: chunks / key[0] / key[1] / f"{doc}.json" for doc in sorted(part["doc_id"])}
            for key, part in pairs.groupby(["parser", "setting"])}


def rq6_files(questions, cache=CACHE, root=PROJECT_ROOT):
    """(kind, parser) -> {pdf name: chunk file}: one entry per PDF SHA-256, on the parser the tool routed it to."""
    files, seen = {}, set()
    for pdf, kind in questions[["pdf", "kind"]].drop_duplicates().itertuples(index=False):
        sha = file_sha256(root / pdf)
        if sha in seen:
            continue
        seen.add(sha)
        routed = [parser for parser in PARSERS if (cache / sha / f"{parser}_{LANGCHAIN}").is_dir()]
        if len(routed) != 1:
            raise SystemExit(f"expected one routed parser in {cache / sha}, found {routed}")
        files.setdefault((kind, routed[0]), {})[pdf.rsplit("/", 1)[-1]] = cache / sha / f"{routed[0]}_{LANGCHAIN}" / "chunks.json"
    return files


# ---------- counts ----------

def token_counts(path):
    """(text tokens, heading-prefix tokens) per chunk; nothing else of the file is kept."""
    return [(chunk["token_count"], chunk["prefix_token_count"])
            for chunk in json.loads(path.read_text(encoding="utf-8"))["chunks"]]


def size_row(files):
    """Counts over all chunks of {document: chunk file}; next_largest is the largest chunk of any other document."""
    counts = pd.DataFrame([(doc, tokens, tokens + prefix) for doc, path in files.items() for tokens, prefix in token_counts(path)],
                          columns=["document", "tokens", "with_prefix"])
    largest = counts.groupby("document")["tokens"].max().sort_values(ascending=False, kind="stable")
    above, above_with_prefix = (int((counts[column] > TARGET).sum()) for column in ("tokens", "with_prefix"))
    return {"documents": len(files), "chunks": len(counts), "above_256": above, "share_above_256": above / len(counts),
            "largest_chunk": int(largest.iloc[0]), "largest_document": largest.index[0],
            "next_largest_chunk": int(largest.iloc[1]) if len(largest) > 1 else None,
            "next_largest_document": largest.index[1] if len(largest) > 1 else None,
            "above_256_with_prefix": above_with_prefix, "share_above_256_with_prefix": above_with_prefix / len(counts),
            "largest_with_prefix": int(counts["with_prefix"].max())}


def split_columns(docs, split):
    """Split labels of the scored documents, and how many documents with these labels are not scored."""
    labels = split.loc[split["doc_id"].isin(docs), "split"].value_counts().sort_index()
    return {"split_labels": "; ".join(f"{label} {count}" for label, count in labels.items()),
            "documents_not_scored": int(split["split"].isin(labels.index).sum() - labels.sum())}


def summary(scored, rq6, split):
    """One row per set, parser and setting. scored: set -> scored_files(...); rq6: rq6_files(...)."""
    return pd.DataFrame(
        [{"set": name, "parser": parser, "setting": setting, **size_row(files), **split_columns(set(files), split)}
         for name, groups in scored.items() for (parser, setting), files in groups.items()]
        + [{"set": f"RQ6 {kind}", "parser": parser, "setting": LANGCHAIN, **size_row(files)}
           for (kind, parser), files in sorted(rq6.items())])


# ---------- comparison with the note ----------

def note_checks(table):
    """(what, value in note (kk) item 5, value in the table) for every result number of the item."""
    langchain = table[table["setting"] == LANGCHAIN].set_index(["set", "parser"])
    checks = []
    for key, expected in NOTE.items():
        row = langchain.loc[key]
        actual = (row["documents"], row["above_256"], row["chunks"], round(100 * row["share_above_256"], 1), row["largest_chunk"])
        checks += [(f"{' / '.join(key)}: {what}", *pair) for what, *pair in
                   zip(("documents", "above 256", "chunks", "share %", "largest chunk"), expected, actual)]
    row = langchain.loc[("held-out 2", "docling")]
    checks += [("held-out 2 / docling: document of the largest chunk", "vidore_hr_posting_of_workers_ke0224850enn", row["largest_document"]),
               ("held-out 2 / docling: next largest chunk", 602, row["next_largest_chunk"]),
               ("held-out 2 / docling: its document", "vidore_industrial_to_00_5_15", row["next_largest_document"]),
               ("held-out 2 / docling: it fits a 750 budget", True, bool(row["next_largest_chunk"] <= 750)),
               ("held-out 1: split labels", "held_out 10; held_out_c 7; held_out_ood 3", langchain.loc[("held-out 1", "docling"), "split_labels"]),
               ("tuning: documents not scored", 5, langchain.loc[("tuning", "docling"), "documents_not_scored"])]
    rq6 = langchain.index.get_level_values("set").str.startswith("RQ6")
    scored, every = (100 * rows["share_above_256"] for rows in (langchain[~rq6], langchain))
    checks += [("RQ6: documents", 175, langchain.loc[rq6, "documents"].sum()),
               ("three sets: smallest share %", 10.6, round(scored.min(), 1)), ("three sets: largest share %", 16.1, round(scored.max(), 1)),
               ("three sets: smallest share, whole %", 11, round(scored.min())), ("three sets: largest share, whole %", 16, round(scored.max())),
               ("with RQ6: smallest share %", 8.4, round(every.min(), 1)), ("with RQ6: largest share %", 16.4, round(every.max(), 1))]
    others = table[table["setting"] != LANGCHAIN]
    plain = others[~others["setting"].isin(PREFIXED)]
    top = plain.loc[plain["largest_chunk"].idxmax()]
    return checks + [("other primary chunkers: largest chunk (not 465)", 458, top["largest_chunk"]),
                     ("other primary chunkers: where", "tuning / docling / method1_tree_T256_noprefix", f"{top['set']} / {top['parser']} / {top['setting']}"),
                     (f"other chunkers, {SUPERSEDED} left out: largest with heading prefix counted", 478,
                      others.loc[others["setting"] != SUPERSEDED, "largest_with_prefix"].max())]


def compare(run_id):
    table = pd.read_csv(OUTPUT / f"{run_id}.csv")
    checks = note_checks(table)
    differ = [what for what, expected, actual in checks if expected != actual]
    print("\n".join(f"{'OK  ' if expected == actual else 'DIFF'}  {what}: note {expected} | file {actual}" for what, expected, actual in checks))
    print("\n".join(f"INFO  {setting}: largest with heading prefix counted {rows['largest_with_prefix'].max()} (not compared if superseded)"
                    for setting, rows in table[table["setting"].isin(PREFIXED)].groupby("setting")))
    print(f"\n{len(checks) - len(differ)} of {len(checks)} values equal note (kk) item 5")
    raise SystemExit(bool(differ))


# ---------- run ----------

def write(table, inputs, logger, machine):
    run_id, code = new_run_id(2, "SHARES"), code_version()  # git state before the CSV exists: it would count as a change
    output = OUTPUT / f"{run_id}.csv"
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="") as file:  # "x": fails if the file exists
        table.to_csv(file, index=False)
    stack = {"analysis": "chunk_size_shares", "spec": "spec_v1.2.md note (kk) 5", "reporting_only": True, "target": TARGET,
             "scores_runs": SCORES, "settings": sorted(table["setting"].unique()), "read_from_chunk_files": "token counts only"}
    record = {**build_manifest(run_id, "v1.2", stack, inputs, [output], logger.summary(), machine), "code": code}
    return run_id, output, write_manifest(record)


def main():
    arg_parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arg_parser.add_argument("--final", action="store_true", help="allow the held-out chunk files (token counts only)")
    arg_parser.add_argument("--compare", metavar="RUN_ID", help="compare this run's CSV with note (kk) item 5, then exit")
    arg_parser.add_argument("--machine", default="laptop")
    args = arg_parser.parse_args()
    if args.compare:
        compare(args.compare)
    if not args.final:
        raise SystemExit("reads the token counts of held-out chunk files: rerun with --final")

    logger, score_files = CostLogger(), {name: DATA / "results" / "p3" / f"{run}.csv.gz" for name, run in SCORES.items()}
    with logger.stage("chunk_size_shares"):
        settings = [setting for setting in primary_settings() if re.search(r"_(?:size|T)256_", setting)] + list(PREFIXED)
        scored = {name: scored_files(pd.read_csv(path, usecols=["parser", "setting", "doc_id"]), settings)
                  for name, path in score_files.items()}
        rq6 = rq6_files(pd.read_csv(QUESTIONS, usecols=["pdf", "kind"]))
        chunk_files = [path for groups in (*scored.values(), rq6) for files in groups.values() for path in files.values()]
        inputs = [PROJECT_ROOT / PRIMARY_SETUPS, *score_files.values(), QUESTIONS, *chunk_files]
        check_locked(inputs, locked_hashes())
        table = summary(scored, rq6, pd.read_csv(SPLIT_FILE))
    run_id, output, record = write(table, [*inputs, SPLIT_FILE], logger, args.machine)
    print(f"{table.drop(columns=['largest_document', 'next_largest_document']).round(4).to_string(index=False)}\n\n"
          f"-> {project_path(output)}\nrun {run_id} | record: {project_path(record)}")


if __name__ == "__main__":
    main()
