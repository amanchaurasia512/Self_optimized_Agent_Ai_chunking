"""RQ1, size of gain ruled out (spec v1.2 note (ff) 2), post hoc and descriptive. For every reported RQ1 scope, from
its per-document gaps re-computed exactly as locked (scripts/rq1_mc_sensitivity.locked_entries: seed 42, the locked
generator order; the run stops, writing nothing, unless every locked gap and interval is reproduced within 1e-9):
(a) the upper end of the 95% interval, 'gains above X are not supported by the data'; (b) for 0.02, 0.03 and 0.05
Recall@B, whether each lies above that end (no threshold is chosen); (c) minimum detectable effect = 2.80 x the
bootstrap standard error of the mean gap (standard deviation of the same 2,000 resampled means, ddof 1; 5% two-sided,
80% power). Writes data/results/rq1_mc/<run id>_gain_bounds.csv and a run record (P4-BOUND-<date>-n); never
overwrites. From the repo root:
    .venv/bin/python -m scripts.rq1_gain_bounds --final"""
import argparse

import pandas as pd

from scripts import rq1_mc_sensitivity as mc
from scripts.h2_analyse import P4_BUDGET, tuning_winner
from src.common.cost_logger import CostLogger
from src.common.manifest import build_manifest, new_run_id, project_path, write_manifest

GAINS = (0.02, 0.03, 0.05)
MDE_FACTOR = 2.80  # z(0.975) + z(0.80) = 1.96 + 0.84


def bound_row(item):
    """One scope: its locked gap and interval, the gains above the upper end, and the minimum detectable effect."""
    locked, se = item["locked"], item["reproduced"]["se"]
    return {"analysis": item["analysis"], "source": item["source"], "gap": locked["gap"], "low": locked["low"],
            "high": locked["high"], "statement": f"gains above {locked['high']:.3f} are not supported by the data",
            **{f"gain_{gain:.2f}_above_upper": bool(gain > locked["high"]) for gain in GAINS},
            "bootstrap_se": se, "mde": MDE_FACTOR * se}


def main():
    arg_parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arg_parser.add_argument("--final", action="store_true", help="allow the held-out score files (locked results only)")
    arg_parser.add_argument("--machine", default="laptop")
    args = arg_parser.parse_args()

    run_id, logger = new_run_id(4, "BOUND"), CostLogger()
    output = mc.OUTPUT / f"{run_id}_gain_bounds.csv"
    if output.exists():
        raise FileExistsError(f"output already exists, never overwritten: {output}")
    with logger.stage("rq1_gain_bounds"):
        winner = tuning_winner(P4_BUDGET)
        entries = mc.locked_entries(args.final, winner)
        failed = mc.not_reproduced(entries)
        if failed:
            raise SystemExit(f"seed 42 does not reproduce the locked values of: {'; '.join(failed)}; stopped, nothing written")
        table = pd.DataFrame([bound_row(item) for item in entries])
    mc.OUTPUT.mkdir(parents=True, exist_ok=True)
    table.to_csv(output, index=False)
    stack = {"analysis": "rq1_gain_bounds", "spec": "spec_v1.2.md note (ff) 2", "disclosure_only": True,
             "gains": list(GAINS), "mde_factor": MDE_FACTOR, "se": "standard deviation (ddof 1) of the locked 2,000 resampled means",
             "seed": mc.SEED, "tuning_winner": winner, "scopes": table["analysis"].tolist(), "final": args.final}
    path = write_manifest(build_manifest(run_id, "v1.2", stack, mc.input_files(), [output], logger.summary(), args.machine))
    pd.set_option("display.width", 240)
    print(f"{table.drop(columns=['statement']).round(4).to_string(index=False)}\n\n-> {project_path(output)}\n"
          f"run {run_id} | record: {project_path(path)}")


if __name__ == "__main__":
    main()
