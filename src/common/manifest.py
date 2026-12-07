"""Run manifest: one JSON per run in runs/, recording code version, stack, environment, inputs, outputs and costs."""
import hashlib
import json
import os
import platform
import subprocess
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RUNS_DIR = PROJECT_ROOT / "runs"
PACKAGES = ["docling", "pdfplumber", "torch", "sentence-transformers", "transformers", "langchain-text-splitters",
            "pandas", "numpy"]


def git_output(*args):
    """Reads git state only; never commits."""
    result = subprocess.run(["git", *args], cwd=PROJECT_ROOT, capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None

def code_version():
    """Commit, plus whether the code differs from it. Files in runs/ don't count: every run writes a manifest there,
    which must not mark the next run in the same session as uncommitted."""
    status = git_output("status", "--porcelain", "--", ".", ":(exclude)runs")
    return {"commit": git_output("rev-parse", "HEAD"), "uncommitted_changes": None if status is None else bool(status)}


def package_versions():
    """Installed version of each tracked package; None when it is not installed in this environment."""
    def installed(name):
        try:
            return version(name)
        except PackageNotFoundError:
            return None
    return {name: installed(name) for name in PACKAGES}


def pip_freeze():
    """{"pip_freeze": [lines]} from the file PIP_FREEZE_FILE names (set by the RQ6 Kaggle notebook, spec v1.2 RQ6 test
    (q)); {} when it is not set, so other records keep their shape."""
    path = os.environ.get("PIP_FREEZE_FILE")
    return {"pip_freeze": Path(path).read_text(encoding="utf-8").splitlines()} if path and Path(path).is_file() else {}


def file_sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for block in iter(lambda: file.read(2**20), b""):
            digest.update(block)
    return digest.hexdigest()


def project_path(path):
    """Path relative to the project root when inside it (portable across machines), else absolute."""
    resolved = Path(path).resolve()
    return str(resolved.relative_to(PROJECT_ROOT)) if resolved.is_relative_to(PROJECT_ROOT) else str(resolved)


def new_run_id(phase, source):
    """Run id format from the naming scheme: P{phase}-{source}-{date}-{n}. n = highest existing n + 1,
    so a deleted manifest never leads to a reused id."""
    prefix = f"P{phase}-{source}-{datetime.now():%Y%m%d}"
    numbers = [int(path.stem.rsplit("-", 1)[1]) for path in RUNS_DIR.glob(f"{prefix}-*.json")]
    return f"{prefix}-{max(numbers, default=0) + 1}"


def new_test_run_id(phase, source):
    """new_run_id, also skipping numbers already used by test records in runs/tests/."""
    prefix, number = new_run_id(phase, source).rsplit("-", 1)
    used = [int(path.stem.rsplit("-", 1)[1]) for path in (RUNS_DIR / "tests").glob(f"*{prefix}-*.json")]
    return f"{prefix}-{max([int(number) - 1, *used]) + 1}"


def build_manifest(run_id, spec_version, stack, inputs, outputs, costs, machine, config_path=None):
    return {
        "run_id": run_id,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "code": code_version(),
        "spec_version": spec_version,
        "config": {"path": project_path(config_path), "sha256": file_sha256(config_path)} if config_path else None,
        "stack": stack,
        "environment": {"machine": machine, "host": platform.node(), "python": platform.python_version(), "os": platform.platform(),
                        "packages": package_versions(), **pip_freeze()},
        "inputs": [{"path": project_path(path), "sha256": file_sha256(path)} for path in inputs],
        "outputs": [project_path(path) for path in outputs],
        "output_sha256": output_hashes(outputs),
        "costs": costs,
    }


def output_hashes(outputs):
    """{path: SHA-256} of each output file when the record is written; None for an output not on disk (spec v1.2, RQ6
    test, Records)."""
    return {project_path(path): file_sha256(path) if Path(path).is_file() else None for path in outputs}


def write_manifest(manifest):
    RUNS_DIR.mkdir(exist_ok=True)
    path = RUNS_DIR / f"{manifest['run_id']}.json"
    if path.exists():
        raise FileExistsError(f"Manifest already exists, run ids must be unique: {path}")
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return path