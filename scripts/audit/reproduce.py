"""Reproduction checks of spec v1.2 note (ff), run after the changed code and before any (ff) analysis. Reads two run
records (runs/<id>.json) and the output files they list; writes nothing; exits non-zero on any difference.
  bytes NEW LOCKED        every output of NEW is byte-identical to the LOCKED output of the same name (the name after
                          the run id), and both list the same names ((ff) 3: h2_analyse at 1,250 against P4-H2-20261124-4/-5/-6)
  rq6-analyse NEW LOCKED  rq6 analyse ((ff) 7): analysis_rows.csv and analysis_comparisons.csv byte-identical;
                          analysis.json identical once the added 'location_not_determined' page-type group is removed
From the repo root: .venv/bin/python -m scripts.audit.reproduce bytes P4-H2-20261213-1 P4-H2-20261124-4"""
import argparse
import json
import sys

from src.agent.rq6 import NOT_LOCATED
from src.common.manifest import PROJECT_ROOT, RUNS_DIR, file_sha256

PAGE_TYPES = "mixed_by_page_type_descriptive"


def outputs(run):
    """{name after the run id: path} of a run record's outputs."""
    record = json.loads((RUNS_DIR / f"{run}.json").read_text(encoding="utf-8"))
    return {path.rsplit(f"{run}_", 1)[-1]: PROJECT_ROOT / path for path in record["outputs"]}


def compare_bytes(new, locked, names=None):
    """{name: 'identical' | 'DIFFERENT' | 'missing in new/locked'} over the given names (default all of both)."""
    found, wanted = outputs(new), outputs(locked)
    return {name: ("missing in new" if name not in found else "missing in locked" if name not in wanted
                   else "identical" if file_sha256(found[name]) == file_sha256(wanted[name]) else "DIFFERENT")
            for name in sorted(names or found.keys() | wanted.keys())}


def without_added_group(analysis):
    """analysis.json with the (ff) 7 third page-type group removed: what the locked analyse wrote."""
    return {**analysis, PAGE_TYPES: {name: group for name, group in analysis[PAGE_TYPES].items() if name != NOT_LOCATED}}


def compare_rq6_analyse(new, locked):
    result = compare_bytes(new, locked, ["analysis_rows.csv", "analysis_comparisons.csv"])
    found, wanted = outputs(new)["analysis.json"], outputs(locked)["analysis.json"]
    added = json.loads(found.read_text(encoding="utf-8"))
    same = without_added_group(added) == json.loads(wanted.read_text(encoding="utf-8"))
    result["analysis.json without the added group"] = "identical" if same else "DIFFERENT"
    result[f"added group {NOT_LOCATED}: questions"] = added[PAGE_TYPES].get(NOT_LOCATED, {}).get("questions", "missing")
    return result


def main():
    arg_parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arg_parser.add_argument("check", choices=("bytes", "rq6-analyse"))
    arg_parser.add_argument("new")
    arg_parser.add_argument("locked")
    args = arg_parser.parse_args()
    result = (compare_bytes if args.check == "bytes" else compare_rq6_analyse)(args.new, args.locked)
    for name, verdict in result.items():
        print(f"{name}: {verdict}")
    bad = [name for name, verdict in result.items() if verdict in ("DIFFERENT", "missing in new", "missing in locked", "missing")]
    print(f"{args.new} vs {args.locked}: {'REPRODUCED' if not bad else 'NOT REPRODUCED'}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
