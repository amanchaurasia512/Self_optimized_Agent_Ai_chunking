"""Fail-fast check of the RQ6 Kaggle run (spec v1.2, RQ6 test (q)), before any stage: package versions against the
expected ones, two GPUs, one page of one mixed PDF converted by Docling with OCR on, one sentence embedded by bge-m3,
one MMLongBench PDF opened by pdfplumber, and with --secrets the API key secrets present (never printed). Exits 1 on
any failure.
    python -m src.agent.kaggle_check [--anthropic <version>] [--secrets]
    python -m src.agent.kaggle_check keys     one minimal call per key with the run's own models; writes nothing"""
import argparse
import sys
from importlib.metadata import PackageNotFoundError, version

# The A-AT4-KN01 install (data/external/kaggle_out/AT4-KN01/at4-kn01_pip_freeze.txt), plus the two answer SDKs.
EXPECTED = {"docling": "2.143.0", "torch": "2.11.0+cu130", "torchvision": "0.26.0+cu130", "transformers": "5.22.1",
            "sentence-transformers": "6.2.0", "pdfplumber": "0.11.10", "google-genai": "2.34.0",
            # amendment (w): the chunkers' splitter, and the pdfplumber backend that located the gold at freeze time
            "langchain-text-splitters": "1.1.3", "pdfminer.six": "20260107"}
GPUS = 2


def installed(name):
    try:
        return version(name)
    except PackageNotFoundError:
        return None


def version_problems(expected):
    found = {name: installed(name) for name in expected}
    for name, wanted in expected.items():
        print(f"{name}: {found[name]} (expected {wanted})")
    return [f"{name} {found[name]} is not {wanted}" for name, wanted in expected.items() if found[name] != wanted]


def step(name, action, problems):
    """Runs one check; any exception becomes a problem line."""
    try:
        print(f"{name}: {action()}", flush=True)
    except Exception as error:
        problems.append(f"{name}: {type(error).__name__}: {error}")


def gpus():
    import torch
    count = torch.cuda.device_count()
    if count != GPUS:
        raise RuntimeError(f"{count} GPUs, not {GPUS} (choose GPU T4 x2)")
    return f"{count} x {torch.cuda.get_device_name(0)}"


def docling_page():
    from src.agent.rq6 import frozen_hashes
    from src.parse.docling_parser import make_converter
    pdf = next(path for path in frozen_hashes() if path.startswith("data/rq6/mixed/"))
    converter, parser_info = make_converter()
    if not parser_info["settings"].get("do_ocr", True):
        raise RuntimeError("OCR is off in the converter")
    result = converter.convert(pdf, page_range=(1, 1))
    if result.status.name != "SUCCESS" or len(result.document.pages) != 1:
        raise RuntimeError(f"conversion {result.status.name}")
    return f"{pdf} page 1: {len(result.document.export_to_text())} characters, OCR on"


def embed_sentence():
    from src.agent import index
    vector = index.embed(["One sentence to embed."])[0]
    if len(vector) != 1024:
        raise RuntimeError(f"vector of {len(vector)} dimensions")
    return "bge-m3: 1 sentence, 1,024 dimensions"


def open_mmlb():
    import pdfplumber
    from src.agent.rq6 import frozen_hashes
    pdf = next(path for path in frozen_hashes() if path.startswith("data/external/mmlongbench_doc/"))
    with pdfplumber.open(pdf) as document:
        return f"{pdf}: {len(document.pages)} pages, page 1 has {len(document.pages[0].chars)} characters"


def keys_present():
    from src.agent import providers
    present = providers.secrets_present([providers.ANTHROPIC_KEY])
    gemini = providers.gemini_key_entries("any")
    missing = [name for name, found in present.items() if not found] + ([] if gemini else ["GEMINI_KEY_1"])
    if missing:
        raise RuntimeError(f"missing secrets: {', '.join(missing)}")
    return f"{providers.ANTHROPIC_KEY} present, {len(gemini)} Gemini keys (GEMINI_KEY_1..{len(gemini)})"


# ---------- keys: one minimal call per key ----------

PROMPT, MAX_TOKENS = "Hi", 5


def failure_kind(error):
    """invalid key, quota, rate limit, network or other, from the error's type (and for quota its message); the message
    itself is never printed."""
    from src.agent import providers
    name, text = type(error).__name__, str(error)
    if isinstance(error, providers.RateLimit):
        return "quota" if error.kind == "daily" else "rate limit"
    if name in ("AuthenticationError", "PermissionDeniedError") or any(
            marker in text for marker in ("API_KEY_INVALID", "API key not valid", "UNAUTHENTICATED", "PERMISSION_DENIED")):
        return "invalid key"
    if "credit balance" in text or "quota" in text.lower():
        return "quota"
    if name == "RateLimitError":
        return "rate limit"
    if name in ("APIConnectionError", "APITimeoutError", "ConnectError", "ConnectTimeout") or any(
            marker in text for marker in ("ConnectError", "ConnectionError", "Timeout")):
        return "network"
    return f"other ({name})"


def claude_call():
    from src.agent import providers
    from src.agent.haiku import PARAMS
    client = providers.anthropic_client()
    client.messages.create(**(PARAMS | {"max_tokens": MAX_TOKENS}), messages=[{"role": "user", "content": PROMPT}])


def gemini_call(entry):
    from src.agent import providers
    providers.ask_entry(entry, PROMPT, {"max_output_tokens": MAX_TOKENS})


def key_calls():
    """(alias, call) for each key that exists: ANTHROPIC_API_KEY with claude-haiku-5-5, each GEMINI_KEY_n with the agent
    test 4 Gemini model."""
    from src.agent import providers
    from src.agent.test4_llm import MODELS
    calls = [(providers.ANTHROPIC_KEY, claude_call)] if providers.secret(providers.ANTHROPIC_KEY) else []
    return calls + [(entry["name"], lambda entry=entry: gemini_call(entry))
                    for entry in providers.gemini_key_entries(MODELS["gemini"]["model"])]


def keys():
    """Prints alias and OK, or FAIL with the error kind; exits 1 when a key fails or none exists. No run record."""
    calls, failed = key_calls(), []
    for alias, call in calls:
        try:
            call()
            print(f"{alias}: OK", flush=True)
        except Exception as error:
            failed.append(alias)
            print(f"{alias}: FAIL ({failure_kind(error)})", flush=True)
    print(f"{len(calls)} keys checked, {len(failed)} failed")
    if failed or not calls:
        sys.exit(1)


def main():
    if sys.argv[1:2] == ["keys"]:
        keys()
        return
    arg_parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arg_parser.add_argument("--anthropic", help="expected anthropic version (as in .venv); not checked when left out")
    arg_parser.add_argument("--secrets", action="store_true",
                            help="also check the API key secrets (the index and contexts run of amendment (w) needs none)")
    args = arg_parser.parse_args()
    problems = version_problems(EXPECTED | ({"anthropic": args.anthropic} if args.anthropic else {}))
    checks = [("GPU", gpus), ("Docling", docling_page), ("bge-m3", embed_sentence), ("pdfplumber", open_mmlb)]
    for name, action in checks + [("secrets", keys_present)] * args.secrets:
        step(name, action, problems)
    if problems:
        print("FAILED:\n" + "\n".join(problems))
        sys.exit(1)
    print("all checks passed")


if __name__ == "__main__":
    main()
