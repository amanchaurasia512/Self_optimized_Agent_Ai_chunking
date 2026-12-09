"""Re-score a locked P3 file into a scratch folder with today's code and gold. Chunk folders are read through a
scratch tree of links: every setting of the locked file links to data/chunks/<parser>/<setting>, or to
<setting><suffix> for the settings named in --old (e.g. _v11). Outputs and record only in the scratch folder."""
import argparse, sys
from pathlib import Path
import pandas as pd
from scripts import p3_score

parser = argparse.ArgumentParser()
parser.add_argument("scratch"); parser.add_argument("run")
parser.add_argument("--old", nargs="*", default=[]); parser.add_argument("--suffix", default="_v11")
parser.add_argument("--only-old", action="store_true"); parser.add_argument("--held-out", action="store_true")
args = parser.parse_args()
scratch = Path(args.scratch)
frame = pd.read_csv(f"data/results/p3/{args.run}.csv.gz", usecols=["parser", "setting", "doc_id"]).drop_duplicates()
pairs = frame[["parser", "setting"]].drop_duplicates()
if args.only_old:
    pairs = pairs[pairs.setting.isin(args.old)]
for parser_name, setting in pairs.itertuples(index=False):
    link = scratch / "chunks" / parser_name / setting
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to((p3_score.CHUNKS / parser_name / (setting + args.suffix if setting in args.old else setting)).resolve())
p3_score.CHUNKS, p3_score.OUTPUT, p3_score.RUNS_DIR = scratch / "chunks", scratch / "p3", scratch / "runs"
argv = ["p3_score", "--test", "--parsers", *sorted(pairs.parser.unique()), "--settings", *sorted(pairs.setting.unique())]
if args.held_out:
    argv += ["--final", "--docs", *sorted(frame.doc_id.unique())]
sys.argv = argv
p3_score.main()
