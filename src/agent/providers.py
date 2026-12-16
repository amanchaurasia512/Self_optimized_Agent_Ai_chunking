"""Answer providers for the agent's ask mode (spec/agent_v1.md, Answer providers): an ordered list of provider entries,
tried in order. A daily limit marks an entry exhausted until its reset (state file) and moves on; a per-minute limit or
an overload waits and retries the same entry. Keys are read only here, from each entry's key_file, at call time; they
are never printed, logged or stored, and error messages are redacted before they are raised."""
import json
import logging
import os
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from scripts.aq_run import ANSWER_PROMPT

CONFIG_DIR = Path.home() / ".config" / "pdf-agent"
CONFIG_FILE, STATE_FILE = CONFIG_DIR / "providers.json", CONFIG_DIR / "state.json"
FIELDS = ("name", "provider", "model", "key_file")
RETRY_WAITS = (15, 30, 60, 120, 240)  # seconds, as src/chunk/llm.py
RESET_ZONE = ZoneInfo("America/Los_Angeles")  # Gemini's free-tier daily quota resets at midnight Pacific
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
DAILY = re.compile(r"per\s*day", re.IGNORECASE)
RETRY_DELAY = re.compile(r"retryDelay\W+(\d+(?:\.\d+)?)s")
log = logging.getLogger(__name__)


class RateLimit(Exception):
    """A 429 from a provider: kind 'daily' or 'minute', with the provider's retry delay in seconds when it gives one."""

    def __init__(self, kind, retry_after=None):
        super().__init__(f"{kind} rate limit")
        self.kind, self.retry_after = kind, retry_after


class Overloaded(Exception):
    """A temporary overload (503): wait and retry the same entry."""


class ProviderError(RuntimeError):
    """Stops the agent with a clear message; the message never holds a key."""


class AuthError(ProviderError):
    """A 401 or 403: the key is refused. Never retried; it stops the run at the first call (spec v1.2 note (hh))."""

    def __init__(self, provider, code, status=""):
        super().__init__(f"{provider} refused the key: {code} {status}".strip())
        self.code = code


def refuse_auth(provider, code, status=""):
    if code in (401, 403):
        raise AuthError(provider, code, status)


def limit_kind(detail):
    return "daily" if DAILY.search(detail) else "minute"


def ask_gemini(model, key, prompt, settings=None):
    return gemini_reply(model, key, prompt, settings)["answer"]


def gemini_reply(model, key, prompt, settings=None):
    """{answer, input_tokens, output_tokens, thinking_tokens, model_version, finish_reason}, the counts from the
    response's usage metadata (None where Gemini reports none); finish_reason as Gemini names it, e.g. STOP or
    MAX_TOKENS (clarification (v)), None without a candidate. settings: extra GenerateContentConfig fields; none by
    default."""
    from google import genai
    from google.genai import errors, types
    try:
        # The client is held for the whole call: a temporary genai.Client is garbage-collected once .models is taken,
        # and its __del__ closes the HTTP connection before the request is sent ("client has been closed").
        with genai.Client(api_key=key) as client:
            response = client.models.generate_content(model=model, contents=prompt,
                                                      config=types.GenerateContentConfig(temperature=0, **(settings or {})))
    except errors.APIError as error:
        detail = f"{error.message} {error.details}"
        if error.code == 429:
            delay = RETRY_DELAY.search(detail)
            raise RateLimit(limit_kind(detail), float(delay.group(1)) if delay else None) from None
        if error.code == 503:
            raise Overloaded() from None
        refuse_auth("gemini", error.code, error.status or "")
        raise
    usage = response.usage_metadata
    reason = response.candidates[0].finish_reason if response.candidates else None
    return {"answer": response.text or "", "input_tokens": usage.prompt_token_count if usage else None,
            "output_tokens": usage.candidates_token_count if usage else None,
            "thinking_tokens": usage.thoughts_token_count if usage else None, "model_version": response.model_version,
            "finish_reason": getattr(reason, "value", reason)}


def ask_groq(model, key, prompt):
    import httpx
    with httpx.Client(timeout=120) as client:  # held open for the request and the reading of its response
        response = client.post(GROQ_URL, headers={"Authorization": f"Bearer {key}"},
                               json={"model": model, "temperature": 0, "messages": [{"role": "user", "content": prompt}]})
        response.read()
    if response.status_code == 429:
        retry_after = response.headers.get("retry-after")
        raise RateLimit(limit_kind(response.text), float(retry_after) if retry_after else None)
    if response.status_code == 503:
        raise Overloaded()
    refuse_auth("groq", response.status_code)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"] or ""


ADAPTERS = {"gemini": ask_gemini, "groq": ask_groq}
OLLAMA_URL = "http://localhost:11434"


def ask_ollama(model, prompt, options, url=OLLAMA_URL):
    """A local model through Ollama (no key): {answer, input_tokens, output_tokens}, the counts from the response
    (prompt_eval_count, eval_count; None where Ollama reports none)."""
    import httpx
    with httpx.Client(timeout=600) as client:
        response = client.post(f"{url}/api/generate", json={"model": model, "prompt": prompt, "stream": False,
                                                            "options": options})
        response.read()
    refuse_auth("ollama", response.status_code)
    response.raise_for_status()
    body = response.json()
    return {"answer": body.get("response") or "", "input_tokens": body.get("prompt_eval_count"),
            "output_tokens": body.get("eval_count")}


def ollama_model(model, url=OLLAMA_URL):
    """{tag, digest, ollama_version} of an installed Ollama model; ProviderError when it is not installed."""
    import httpx
    with httpx.Client(timeout=30) as client:
        tags = client.get(f"{url}/api/tags").json()["models"]
        server = client.get(f"{url}/api/version").json()["version"]
    found = next((tag for tag in tags if tag["name"] == model), None)
    if found is None:
        raise ProviderError(f"Ollama model {model} is not installed (ollama pull {model})")
    return {"tag": model, "digest": found["digest"], "ollama_version": server}


def named_entry(name, config_file=CONFIG_FILE, adapters=ADAPTERS):
    """The provider entry called name (its key file path, never the key)."""
    entry = next((entry for entry in load_entries(config_file, adapters) if entry["name"] == name), None)
    if entry is None:
        raise ProviderError(f"no provider entry '{name}' in {config_file}")
    return entry


REPLY_ADAPTERS = {"gemini": gemini_reply}


def ask_entry(entry, prompt, settings=None, adapters=REPLY_ADAPTERS):
    """One call to this entry only, no rotation, no waits, no state file: the reply with the response's token counts.
    RateLimit, Overloaded and AuthError pass through; any other error is raised as ProviderError with the key redacted."""
    if entry["provider"] not in adapters:
        raise ProviderError(f"entry '{entry['name']}': no adapter with token counts for {entry['provider']}")
    key = read_key(entry)
    try:
        return adapters[entry["provider"]](entry["model"], key, prompt, settings)
    except (RateLimit, Overloaded, AuthError):
        raise
    except Exception as error:
        raise ProviderError(f"provider entry '{entry['name']}' ({entry['provider']}, {entry['model']}) failed: "
                            f"{redact(f'{type(error).__name__}: {error}', key)}") from None


def load_entries(config_file, adapters):
    if not Path(config_file).exists():
        raise ProviderError(f"no provider list at {config_file}; copy docs/providers.example.json there and edit it")
    entries = json.loads(Path(config_file).read_text(encoding="utf-8"))
    problems = [f"entry {index}: missing {field}" for index, entry in enumerate(entries) for field in FIELDS if field not in entry]
    problems += [f"entry '{entry['name']}': unknown provider '{entry['provider']}' (use {' or '.join(adapters)})"
                 for entry in entries if "provider" in entry and entry["provider"] not in adapters]
    names = [entry.get("name") for entry in entries]
    problems += [f"duplicate name '{name}'" for name in sorted({name for name in names if names.count(name) > 1})]
    if not entries or problems:
        raise ProviderError(f"provider list {config_file} is not usable: {'; '.join(problems) or 'it is empty'}")
    return [{**entry, "key_path": key_path(entry, config_file)} for entry in entries]


def key_path(entry, config_file):
    """The entry's key file: absolute or ~ paths as given, others relative to the providers.json folder (so the same
    list works inside a container that mounts the folder elsewhere)."""
    path = Path(entry["key_file"]).expanduser()
    return path if path.is_absolute() else Path(config_file).parent / path


def load_state(state_file):
    return json.loads(Path(state_file).read_text(encoding="utf-8")) if Path(state_file).exists() else {}


def save_state(state_file, state, moment):
    """Entry name -> exhausted-until time (ISO, UTC); expired entries are dropped. No keys are ever stored."""
    current = {name: until for name, until in state.items() if datetime.fromisoformat(until) > moment}
    Path(state_file).parent.mkdir(parents=True, exist_ok=True)
    Path(state_file).write_text(json.dumps(current, indent=2), encoding="utf-8")


def next_reset(moment):
    local = moment.astimezone(RESET_ZONE)
    midnight = datetime.combine(local.date() + timedelta(days=1), datetime.min.time(), tzinfo=RESET_ZONE)
    return midnight.astimezone(timezone.utc)


def secret(name):
    """The value of an environment variable, else of a Kaggle Secret of that name; None when neither has it. Used for
    the RQ6 Kaggle run (spec v1.2, RQ6 test (q)); the value is never printed, logged or stored."""
    if os.environ.get(name):
        return os.environ[name]
    try:
        from kaggle_secrets import UserSecretsClient
    except ImportError:
        return None
    try:
        return UserSecretsClient().get_secret(name) or None
    except Exception:  # Kaggle raises when the secret is not attached to the notebook
        return None


GEMINI_KEY_PREFIX, MOST_KEYS = "GEMINI_KEY_", 20


def gemini_key_entries(model, lookup=None, prefix=GEMINI_KEY_PREFIX):
    """One entry per key GEMINI_KEY_1, GEMINI_KEY_2, ... (environment or Kaggle Secrets), stopping at the first number
    that is missing; the entry names the secret (its alias), never holds the key (spec v1.2, RQ6 test (o))."""
    lookup, entries = lookup or secret, []
    for number in range(1, MOST_KEYS + 1):
        if not lookup(f"{prefix}{number}"):
            break
        entries.append({"name": f"{prefix}{number}", "provider": "gemini", "model": model, "key_secret": f"{prefix}{number}"})
    return entries


def secrets_present(names, lookup=None):
    """{name: True/False}: whether each secret exists, without returning any value."""
    return {name: bool((lookup or secret)(name)) for name in names}


ANTHROPIC_KEY = "ANTHROPIC_API_KEY"


def anthropic_client(lookup=None):
    """The Anthropic SDK client, its key from ANTHROPIC_API_KEY (environment or Kaggle Secrets) and passed explicitly,
    so nothing else in the code reads it."""
    import anthropic
    key = (lookup or secret)(ANTHROPIC_KEY)
    if not key:
        raise ProviderError(f"no {ANTHROPIC_KEY} in the environment or Kaggle Secrets")
    return anthropic.Anthropic(api_key=key)


def read_key(entry):
    if "key_secret" in entry:
        key = secret(entry["key_secret"])
        if not key:
            raise ProviderError(f"provider entry '{entry['name']}': secret {entry['key_secret']} not found")
        return key
    path = entry["key_path"]
    if not path.is_file():
        raise ProviderError(f"provider entry '{entry['name']}': key file {entry['key_file']} not found")
    return path.read_text(encoding="utf-8").strip()


def redact(text, key):
    return text.replace(key, "[key]") if key else text


def try_entry(entry, prompt, adapter, sleep, now):
    """('answer', text), ('daily', reset time) or ('minute', None) once the waits are used up."""
    key = read_key(entry)
    for wait in (*RETRY_WAITS, None):
        try:
            return "answer", adapter(entry["model"], key, prompt)
        except RateLimit as limit:
            if limit.kind == "daily":
                reset = now() + timedelta(seconds=limit.retry_after) if limit.retry_after else next_reset(now())
                return "daily", reset
            delay = limit.retry_after or wait
        except Overloaded:
            delay = wait
        except AuthError:
            raise
        except Exception as error:
            raise ProviderError(f"provider entry '{entry['name']}' ({entry['provider']}, {entry['model']}) failed: "
                                f"{redact(f'{type(error).__name__}: {error}', key)} (key file {entry['key_file']})") from None
        if wait is None:
            return "minute", None
        log.info("entry '%s': rate limited or overloaded, waiting %.0f s", entry["name"], delay)
        sleep(delay)


def answer(question, context, config_file=CONFIG_FILE, state_file=STATE_FILE, adapters=ADAPTERS, sleep=time.sleep,
           now=lambda: datetime.now(timezone.utc)):
    """The answer to one question from the retrieved context: {answer, entry, provider, model}."""
    prompt = ANSWER_PROMPT.format(context=context, question=question)
    entries, state = load_entries(config_file, adapters), load_state(state_file)
    outcomes = {}
    for entry in entries:
        name = entry["name"]
        if name in state and datetime.fromisoformat(state[name]) > now():
            outcomes[name] = f"exhausted until {state[name]}"
            continue
        kind, result = try_entry(entry, prompt, adapters[entry["provider"]], sleep, now)
        if kind == "answer":
            return {"answer": result, "entry": name, "provider": entry["provider"], "model": entry["model"]}
        if kind == "daily":
            state[name] = result.isoformat(timespec="seconds")
            save_state(state_file, state, now())
            outcomes[name] = f"daily limit, exhausted until {state[name]}"
            log.info("entry '%s': daily limit, exhausted until %s; trying the next entry", name, state[name])
        else:
            outcomes[name] = f"still rate limited after {len(RETRY_WAITS)} waits"
            log.info("entry '%s': still rate limited after the waits; trying the next entry", name)
    summary = "; ".join(f"{name}: {outcome}" for name, outcome in outcomes.items())
    raise ProviderError(f"every answer provider is exhausted ({summary}). Wait for a reset or add an entry to {config_file}.")


def add_entry(name, provider, model, config_file=CONFIG_FILE, keys_dir=CONFIG_DIR / "keys", read_secret=None):
    """Asks for the key with hidden input, saves it owner-only to keys_dir/<name>, appends the entry to the list.
    Returns the entry (which holds the key file path, never the key)."""
    import getpass
    import os
    if provider not in ADAPTERS:
        raise ProviderError(f"unknown provider '{provider}' (use {' or '.join(ADAPTERS)})")
    config_file = Path(config_file)
    entries = json.loads(config_file.read_text(encoding="utf-8")) if config_file.exists() else []
    if any(entry.get("name") == name for entry in entries):
        raise ProviderError(f"an entry named '{name}' already exists in {config_file}")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
        raise ProviderError("names may hold letters, digits, '.', '_' and '-' only")
    key = (read_secret or getpass.getpass)(f"Paste the {provider} API key for '{name}' (hidden): ").strip()
    if not key:
        raise ProviderError("no key given; nothing was saved")
    keys_dir = Path(keys_dir)
    keys_dir.mkdir(parents=True, exist_ok=True)
    keys_dir.chmod(0o700)
    key_file = keys_dir / name
    descriptor = os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(key + "\n")
    key_file.chmod(0o600)
    stored = key_file.relative_to(config_file.parent) if key_file.is_relative_to(config_file.parent) else key_file
    entry = {"name": name, "provider": provider, "model": model, "key_file": str(stored)}
    config_file.parent.mkdir(parents=True, exist_ok=True)
    config_file.write_text(json.dumps(entries + [entry], indent=2), encoding="utf-8")
    return entry


def list_entries(config_file=CONFIG_FILE, state_file=STATE_FILE, now=lambda: datetime.now(timezone.utc)):
    """One row per entry, in order: name, provider, model, whether its key file exists, status. Never the key."""
    entries, state = load_entries(config_file, ADAPTERS), load_state(state_file)
    return [{"position": position, "name": entry["name"], "provider": entry["provider"], "model": entry["model"],
             "key_file_found": entry["key_path"].is_file(),
             "status": (f"exhausted until {state[entry['name']]}"
                        if entry["name"] in state and datetime.fromisoformat(state[entry["name"]]) > now() else "ready")}
            for position, entry in enumerate(entries, start=1)]
