"""Re-score a locked P3 file into a scratch folder with today's code and gold. Chunk folders are read through a
scratch tree of links: every setting of the locked file links to data/chunks/<parser>/<setting>, or to
<setting><suffix> for the settings named in --old (e.g. _v11). The gold file, gold rows and budgets come from the
locked run record (runs/<run>.json); records without them keep p3_score's defaults. Outputs and record only in the
scratch folder."""
import argparse, json, sys
from pathlib import Path
import pandas as pd
from scripts import p3_score


def p3_argv(stack, pairs, frame, held_out):
    """p3_score's arguments: the locked file's parsers and settings, its record's gold and budgets; held out adds
    --final and the locked file's documents."""
    argv = ["p3_score", "--test", "--parsers", *sorted(pairs.parser.unique()), "--settings", *sorted(pairs.setting.unique()),
            "--gold-pattern", stack.get("gold_pattern", p3_score.GOLD_PATTERN), "--gold-rows", stack.get("gold_rows", "certain"),
            "--budgets", *map(str, stack.get("budgets", [750, 1250, 2000]))]
    return argv + (["--final", "--docs", *sorted(frame.doc_id.unique())] if held_out else [])


def point_p3_at(scratch):
    """Send p3_score's chunks, outputs and records into the scratch folder; p3_score writes its test record to
    <scratch>/runs/tests without creating it, so the folder is made here."""
    p3_score.CHUNKS, p3_score.OUTPUT, p3_score.RUNS_DIR = scratch / "chunks", scratch / "p3", scratch / "runs"
    (p3_score.RUNS_DIR / "tests").mkdir(parents=True, exist_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scratch"); parser.add_argument("run")
    parser.add_argument("--old", nargs="*", default=[]); parser.add_argument("--suffix", default="_v11")
    parser.add_argument("--only-old", action="store_true"); parser.add_argument("--held-out", action="store_true")
    args = parser.parse_args()
    scratch = Path(args.scratch)
    stack = json.loads(Path(f"runs/{args.run}.json").read_text(encoding="utf-8"))["stack"]
    frame = pd.read_csv(f"data/results/p3/{args.run}.csv.gz", usecols=["parser", "setting", "doc_id"]).drop_duplicates()
    pairs = frame[["parser", "setting"]].drop_duplicates()
    if args.only_old:
        pairs = pairs[pairs.setting.isin(args.old)]
    for parser_name, setting in pairs.itertuples(index=False):
        link = scratch / "chunks" / parser_name / setting
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to((p3_score.CHUNKS / parser_name / (setting + args.suffix if setting in args.old else setting)).resolve())
    point_p3_at(scratch)
    sys.argv = p3_argv(stack, pairs, frame, args.held_out)
    p3_score.main()


if __name__ == "__main__":
    main()
