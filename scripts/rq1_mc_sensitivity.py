"""RQ1 post hoc Monte Carlo sensitivity check (spec v1.2, "Post hoc Monte Carlo sensitivity check (8 Dec 2026), RQ1").
For every reported RQ1 scope (held-out sets 1 and 2 with their gold variants, tuning, without-Indian, the HR-page
exclusion and the pooled secondary), from the locked score files only: the gap (split-half oracle minus the best
single; pooled: minus the tuning winner), its 95% document bootstrap interval, the tied setups and the GO/NO-GO verdict,
re-computed with (a) a separate generator per scope, (b) 20 seeds per scope, (c) oracle ties broken at random instead
of alphabetically. First each locked analysis is re-run exactly as it ran (shared generator, alphabetical ties, seed 42)
and compared with its locked numbers; any difference above 1e-9 stops the run with a non-zero exit before anything is
written (spec note (ff) 1). Added by (ff) 1: oracle minus the tuning winner for held-out 1 and held-out 2 separately
(no locked value, none reproduced). A disclosure: the locked results stay the reported results. p4_analyse.py, h2_analyse.py and robust_no_indian.py are reused, not changed; no chunk or
document file is read (cost tables are zeros, as in h2_analyse). Held-out score files need --final.
Writes data/results/rq1_mc/<run id>_seeds.csv and <run id>_summary.csv and a run record (P4-MC-<date>-n); never
overwrites. From the repo root:
    .venv/bin/python -m scripts.rq1_mc_sensitivity --final"""
import argparse
import json
from functools import lru_cache, partial

import numpy as np
import pandas as pd

from scripts.h2_analyse import P4_BUDGET, shape_questions, stratified_means, tuning_winner, winner_gaps
from scripts.h2_embed_bundle import primary_settings
from scripts.p4_analyse import analyse, in_scope, question_matrix, resampled_means, tied_with_best, SPLITS
from scripts.robust_no_indian import EXCLUDED_SOURCE, ORIGINAL_RUN, PRIMARY_FILE
from src.common.cost_logger import CostLogger
from src.common.manifest import PROJECT_ROOT, RUNS_DIR, build_manifest, new_run_id, project_path, write_manifest
from src.common.split import tuning_ids
from src.eval.stats import LEVEL, SEED

RESULTS = PROJECT_ROOT / "data" / "results"
OUTPUT = RESULTS / "rq1_mc"
SEEDS = 20
QUANTILES = [(1 - LEVEL) / 2, (1 + LEVEL) / 2]
TOLERANCE = 1e-9
P4_RUNS = {"held-out 1": "P4-FINAL-20261106-1", "held-out 2, drop rule": "P4-H2-20261124-1",
           "held-out 2, sensitivity": "P4-H2-20261124-2", "held-out 2, certain-only": "P4-H2-20261124-3"}
NOINDIAN_RUNS = {"tuning": "P4-NOINDIAN-20261114-1", "held-out 1": "P4-FINAL-NOINDIAN-20261114-1"}
EXCLUSION_RUN, POOLED_RUN = "P4-H2-20261124-5", "P4-H2-20261124-6"


# ---------- inputs (locked files only) ----------

def record(run):
    return json.loads((RUNS_DIR / f"{run}.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def score_file(run):
    return pd.read_csv(RESULTS / "p3" / f"{run}.csv.gz")


def hybrid_rows(run, final, budget=1250, retriever="hybrid"):
    """The rows p4_analyse and h2_analyse analyse: one retriever and budget, QASPER out, fits_750 at 750."""
    frame = score_file(run)
    if set(frame["doc_id"]) - tuning_ids() and not final:
        raise SystemExit(f"{run} holds held-out documents: rerun with --final")
    return frame[(frame["retriever"] == retriever) & (frame["budget"] == budget)
                 & (frame["source"].str.lower() != "qasper") & ((budget != 750) | frame["fits_750"])]


# ---------- the analysis as it ran, and with random oracle ties ----------

def locked_way(questions, rng):
    """The locked analysis exactly as p4_analyse ran it (alphabetical oracle ties; the caller's generator, shared in
    scope order): gap, interval, tied setups and the bootstrap standard error of the mean gap (same resamples)."""
    zeros = pd.DataFrame(0.0, index=questions.index.get_level_values("doc_id").unique(), columns=questions.columns)
    single, per_doc, setups = analyse(questions, zeros, zeros, rng)
    means = resampled_means(per_doc[["gap"]].to_numpy(), rng)[:, 0]
    low, high = np.quantile(means, QUANTILES)
    return {"gap": per_doc["gap"].mean(), "low": low, "high": high, "tied": int(setups["tied_with_best"].sum()),
            "se": float(means.std(ddof=1))}


def split_half_random(doc_questions, rng, splits=SPLITS):
    """p4_analyse's split-half oracle with ties on the choosing half broken at random (spec (c)), not by setup name."""
    values, units = doc_questions.to_numpy(), len(doc_questions)
    scores = []
    for order in rng.permuted(np.tile(np.arange(units), (splits, 1)), axis=1):
        means = values[order[:units // 2]].mean(axis=0)
        pick = rng.choice(np.flatnonzero(means >= means.max() - TOLERANCE))
        scores.append(values[order[units // 2:], pick].mean())
    return float(np.mean(scores))


def oracle_gaps(questions, baseline, rng):
    """Per document, the random-ties split-half oracle minus the baseline setup's document mean; a one-question
    document has gap 0, as in p4_analyse and h2_analyse."""
    gaps = []
    for doc, doc_questions in questions.groupby(level="doc_id"):
        base = doc_questions[baseline].mean()
        gaps.append((split_half_random(doc_questions, rng) if len(doc_questions) > 1 else base) - base)
    return np.array(gaps)


def best_single_result(questions, rng):
    """Oracle minus the best single (top by mean), the tied setups (S10) and the 95% document bootstrap interval."""
    docs = questions.groupby(level="doc_id").mean()
    tied = int(tied_with_best(docs, rng).sum())
    gaps = oracle_gaps(questions, docs.mean().idxmax(), rng)
    low, high = np.quantile(resampled_means(gaps[:, None], rng)[:, 0], QUANTILES)
    return {"gap": float(gaps.mean()), "low": float(low), "high": float(high), "tied": tied}


def winner_result(questions, rng, winner):
    """Oracle minus the tuning winner on one set (note (ff) 1) and the 95% document bootstrap interval; no tied count."""
    gaps = oracle_gaps(questions, winner, rng)
    low, high = np.quantile(resampled_means(gaps[:, None], rng)[:, 0], QUANTILES)
    return {"gap": float(gaps.mean()), "low": float(low), "high": float(high), "tied": None}


def pooled_result(sets, rng, winner):
    """Pooled secondary (h2_analyse pooled): oracle minus the tuning winner on every set's documents, the bootstrap
    stratified by set; no tied count."""
    gaps = [oracle_gaps(questions, winner, rng) for questions in sets]
    total = sum(len(part) for part in gaps)
    resampled = sum(resampled_means(part[:, None], rng)[:, 0] * len(part) / total for part in gaps)
    low, high = np.quantile(resampled, QUANTILES)
    return {"gap": float(np.concatenate(gaps).mean()), "low": float(low), "high": float(high), "tied": None}


# ---------- the reported scopes ----------

def entry(label, source, data, method, locked, reproduced):
    return {"analysis": label, "source": source, "data": data, "method": method, "locked": locked, "reproduced": reproduced}


def p4_entries(name, run, final):
    """The three scopes of a p4_analyse record, each re-run in its recorded order with one generator (seed 42)."""
    stack = record(run)["stack"]
    frame, rng, entries = hybrid_rows(stack["scores_run"], final, stack["budget"], stack["retriever"]), np.random.default_rng(SEED), []
    for scope, summary in stack["summary"].items():
        setups = pd.read_csv(RESULTS / "p4" / f"{run}_{scope}_setups.csv", index_col=0).index
        questions = question_matrix(frame, sorted({setup.split("/")[1] for setup in setups}))[0]
        if set(questions.columns) != set(setups):
            raise SystemExit(f"{run} {scope}: setups differ from {run}_{scope}_setups.csv")
        low, high = summary["gap_interval"]
        locked = {"gap": summary["gap"], "low": low, "high": high, "tied": summary["tied_with_best"]}
        entries.append(entry(f"{name} / {scope}", run, questions, best_single_result, locked, locked_way(questions, rng)))
    return entries


def noindian_entries(name, run, final):
    """robust_no_indian: per variant (all documents, without the Indian source) one generator (seed 42) over the
    full, original and primary scopes, as its p4_rows built them."""
    stack, table = record(run)["stack"], pd.read_csv(RESULTS / "p4" / f"{run}_p4.csv")
    scores = hybrid_rows(stack["scores_run"], final)
    primary = sorted({setup.split("/")[1] for setup in pd.read_csv(PRIMARY_FILE, index_col=0).index})
    original = set(in_scope(pd.read_csv(RESULTS / "p3" / f"{ORIGINAL_RUN}.csv.gz", usecols=["setting"])["setting"].unique()))
    everything = "all tuning" if name == "tuning" else "all held-out"
    entries = []
    for variant, frame in ((everything, scores), ("without Indian", scores[scores["source"] != EXCLUDED_SOURCE])):
        rng, full = np.random.default_rng(SEED), in_scope(frame["setting"].unique())
        scopes = {"full": full, "original": [setting for setting in full if setting in original],
                  "primary": [setting for setting in full if setting in set(primary)]}
        for scope, settings in scopes.items():
            questions = question_matrix(frame, settings)[0]
            row = table[(table["variant"] == variant) & (table["scope"] == scope)].iloc[0]
            locked = {"gap": row["gap"], "low": row["gap_low"], "high": row["gap_high"], "tied": int(row["tied"])}
            entries.append(entry(f"{name}, {variant} / {scope}", run, questions, best_single_result, locked,
                                 locked_way(questions, rng)))
    return entries


def exclusion_entries(final):
    """h2_analyse exclusion: the held-out 2 primary common set with and without the HR-shape questions, each with a
    fresh generator (seed 42), as it ran (h2_analyse.common_set_result: analyse, then the gap bootstrap)."""
    stack, table = record(EXCLUSION_RUN)["stack"], pd.read_csv(RESULTS / "h2" / f"{EXCLUSION_RUN}_exclusion.csv")
    questions = question_matrix(hybrid_rows(stack["scores_run"], final), primary_settings())[0]
    excluded = shape_questions(PROJECT_ROOT / stack["page_sizes"])[0]
    kept = questions[~questions.index.get_level_values("question_id").isin(excluded)]
    entries = []
    for (label, matrix), row in zip((("all questions", questions), ("without the HR-shape questions", kept)),
                                    table.itertuples(index=False)):
        reproduced = locked_way(matrix, np.random.default_rng(SEED))
        locked = {"gap": row.gap, "low": row.gap_low, "high": row.gap_high, "tied": int(row.tied_with_best)}
        entries.append(entry(f"held-out 2 exclusion / {label}", EXCLUSION_RUN, matrix, best_single_result, locked, reproduced))
    return entries


def pooled_runs():
    stack = record(POOLED_RUN)["stack"]
    return {"held-out 1": stack["held_out_1_scores"], "held-out 2": stack["held_out_2_scores"]}


def pooled_entry(final, winner):
    """h2_analyse pooled (secondary): held-out 1 + held-out 2, oracle minus the tuning winner, re-run with its own
    functions (winner_gaps, stratified_means)."""
    runs = pooled_runs()
    row = pd.read_csv(RESULTS / "h2" / f"{POOLED_RUN}_pooled.csv").iloc[0]
    gaps = {name: winner_gaps(run, final, P4_BUDGET, winner) for name, run in runs.items()}
    means = stratified_means(gaps)
    low, high = np.quantile(means, QUANTILES)
    reproduced = {"gap": pd.concat(gaps.values())["gap"].mean(), "low": low, "high": high, "tied": None,
                  "se": float(means.std(ddof=1))}
    sets = [question_matrix(hybrid_rows(run, final), primary_settings())[0] for run in runs.values()]
    locked = {"gap": row["gap_oracle_minus_tuning_winner"], "low": row["gap_low"], "high": row["gap_high"], "tied": None}
    return entry("pooled held-out 1 + 2 (secondary)", POOLED_RUN, sets, partial(pooled_result, winner=winner), locked, reproduced)


def winner_entries(final, winner):
    """Note (ff) 1, added: oracle minus the tuning winner on held-out 1 and on held-out 2 separately (the pooled
    run's score files); no locked value exists, so nothing is reproduced."""
    return [entry(f"{name} / oracle minus tuning winner (added, (ff) 1)", run,
                  question_matrix(hybrid_rows(run, final), primary_settings())[0], partial(winner_result, winner=winner),
                  None, None)
            for name, run in pooled_runs().items()]


def locked_entries(final, winner):
    """Every reported RQ1 scope with its locked numbers and their seed-42 re-computation."""
    entries = [item for name, run in P4_RUNS.items() for item in p4_entries(name, run, final)]
    entries += [item for name, run in NOINDIAN_RUNS.items() for item in noindian_entries(name, run, final)]
    return entries + exclusion_entries(final) + [pooled_entry(final, winner)]


def not_reproduced(entries):
    return [item["analysis"] for item in entries if item["locked"] is not None and not same(item["locked"], item["reproduced"])]


# ---------- spread over seeds ----------

def verdict(result):
    return "GO" if result["low"] > 0 else "NO-GO"


def same(first, second):
    return all((first[key] is None and second[key] is None) or abs(first[key] - second[key]) <= TOLERANCE
               for key in ("gap", "low", "high", "tied"))


def seed_rows(entries, seeds):
    """One row per scope and seed; each scope starts its own generator from the seed (spec (a), (b))."""
    return pd.DataFrame([{"analysis": item["analysis"], "seed": seed, **result, "upper_below_0": result["high"] < 0,
                          "verdict": verdict(result)}
                         for item in entries for seed in seeds
                         for result in [item["method"](item["data"], np.random.default_rng(seed))]])


def summary_rows(entries, seeds_frame):
    """Per scope: the locked numbers, whether the as-run re-computation reproduced them (None for an added scope
    without locked numbers), and the spread over seeds."""
    rows = []
    for item in entries:
        part, locked = seeds_frame[seeds_frame["analysis"] == item["analysis"]], item["locked"]
        row = {"analysis": item["analysis"], "source": item["source"], "seeds": len(part),
               **{f"locked_{key}": (locked or {}).get(key) for key in ("gap", "low", "high", "tied")},
               "locked_verdict": verdict(locked) if locked else None,
               "reproduced": same(locked, item["reproduced"]) if locked else None}
        for key in ("gap", "low", "high", "tied"):
            values = part[key].dropna()
            row |= {f"{key}_{name}": (function(values) if len(values) else None)
                    for name, function in (("min", np.min), ("median", np.median), ("max", np.max))}
        row |= {"upper_below_0_share": float(part["upper_below_0"].mean()), "go_share": float((part["verdict"] == "GO").mean()),
                "go_seeds": int((part["verdict"] == "GO").sum()),
                "verdict_differs_from_locked": int((part["verdict"] != row["locked_verdict"]).sum()) if locked else None}
        rows.append(row)
    return pd.DataFrame(rows)


def input_files():
    """Every locked file read, hashed in the run record: the analysis records, their tables and the score files."""
    analyses = [*P4_RUNS.values(), *NOINDIAN_RUNS.values(), EXCLUSION_RUN, POOLED_RUN]
    stacks = [record(run)["stack"] for run in analyses]
    scores = {stack[key] for stack in stacks for key in ("scores_run", "held_out_1_scores", "held_out_2_scores") if key in stack}
    tables = [RESULTS / "p4" / f"{run}_{scope}_setups.csv" for run in P4_RUNS.values() for scope in ("full", "original", "primary")]
    tables += [RESULTS / "p4" / f"{run}_p4.csv" for run in NOINDIAN_RUNS.values()]
    tables += [RESULTS / "h2" / f"{EXCLUSION_RUN}_exclusion.csv", RESULTS / "h2" / f"{POOLED_RUN}_pooled.csv", PRIMARY_FILE,
               PROJECT_ROOT / record(EXCLUSION_RUN)["stack"]["page_sizes"]]
    return ([RUNS_DIR / f"{run}.json" for run in analyses] + tables
            + [RESULTS / "p3" / f"{run}.csv.gz" for run in sorted(scores | {ORIGINAL_RUN})])


def main():
    arg_parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arg_parser.add_argument("--final", action="store_true", help="allow the held-out score files (locked results only)")
    arg_parser.add_argument("--seeds", type=int, default=SEEDS, help="seeds per scope (spec: 20)")
    arg_parser.add_argument("--machine", default="laptop")
    args = arg_parser.parse_args()

    run_id, logger = new_run_id(4, "MC"), CostLogger()
    outputs = [OUTPUT / f"{run_id}_{name}.csv" for name in ("seeds", "summary")]
    if any(path.exists() for path in outputs):
        raise FileExistsError(f"outputs already exist, never overwritten: {outputs}")
    with logger.stage("rq1_mc_sensitivity"):
        winner = tuning_winner(P4_BUDGET)
        entries = locked_entries(args.final, winner)
        failed = not_reproduced(entries)
        if failed:
            raise SystemExit(f"seed 42 does not reproduce the locked values (tolerance {TOLERANCE}) of: {'; '.join(failed)}; "
                             "stopped, nothing written")
        entries += winner_entries(args.final, winner)
        seeds = list(range(1, args.seeds + 1))
        seeds_frame = seed_rows(entries, seeds)
        summary = summary_rows(entries, seeds_frame)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    seeds_frame.to_csv(outputs[0], index=False)
    summary.to_csv(outputs[1], index=False)
    sources = sorted({item["source"] for item in entries})
    stack = {"analysis": "rq1_mc_sensitivity", "spec": "spec_v1.2.md, Post hoc Monte Carlo sensitivity check (8 Dec 2026), RQ1",
             "disclosure_only": True, "seeds": seeds, "generator": "numpy default_rng(seed), one per scope and seed",
             "oracle_ties": "random among the setups tied on the choosing half", "splits": SPLITS, "level": LEVEL,
             "locked_way_seed": SEED, "scopes": [item["analysis"] for item in entries], "sources": sources,
             "tuning_winner": winner, "not_reproduced": [], "final": args.final}
    path = write_manifest(build_manifest(run_id, "v1.2", stack, input_files(), outputs, logger.summary(), args.machine))
    pd.set_option("display.width", 240)
    columns = ["analysis", "locked_gap", "locked_low", "locked_high", "locked_verdict", "reproduced", "gap_min", "gap_max",
               "low_min", "low_max", "high_min", "high_max", "upper_below_0_share", "go_seeds", "verdict_differs_from_locked"]
    print(f"{summary[columns].round(4).to_string(index=False)}\n\n-> {', '.join(project_path(output) for output in outputs)}\n"
          f"run {run_id} | record: {project_path(path)}")


if __name__ == "__main__":
    main()
