"""Checks of the built IEEE papers: hand-typed numbers, log warnings, labels, macros, terms, caption places. Run after a
build: python -m paper_ieee.scripts.check_paper [paper_ieee] [paper_conf] (default: both; exit code 1 if any check fails).
Reads only; changes nothing. Both papers use the macros and references of paper_ieee. A paper with an anonymous mode
(\\newif\\ifanonymous) must be built in both modes, and its anonymous text may not name the author.
Section files whose first line is "% rules: strict" also get the strict checks (S1 to S5); so does the abstract if
main.tex starts with that line. Without the marker nothing changes."""
import csv
import re
import sys
from pathlib import Path

PAPER = Path(__file__).resolve().parents[1]
PAPERS = {"paper_ieee": PAPER, "paper_conf": PAPER.parent / "paper_conf"}
IDENTITY = r"(?i)chaurasia|\baman\b|@gmail|github\.com|New Delhi|Independent Researcher"  # editable: what the anonymous mode must hide

TERMS = {  # editable: pattern -> what is wrong
    r"(?i)\bheld-out[ ~-]\d": "held-out N without 'set'",
    r"\bFig(?:ure)?s?\b(?!\.~\\ref)": r"Fig without .~\ref",
    r"\bTables?\b(?!~\\ref)": r"Table without ~\ref",
}
NAMES = [  # editable: digits that belong to a name, not a typed result
    r"@[\d,]*\d",  # Recall@1,250
    r"\bset[~ ]\d",  # held-out set~1
    r"held-out-\d",
    r"\b4-bit\b",
    r"[A-Za-z][\w-]*\d\w*(?:[.-]\w+)*",  # RQ2, F1, BM25, Qwen3-8B, v1.2
]
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
ALLOWED = [  # editable: design constants, dates and versions that may be typed
    rf"\b\d{{1,2}}[~ ](?:{MONTHS})(?:[~ ]\d{{4}})?",  # dates
    r"\b(?:Docling|pdfplumber|Gemini|Claude Haiku)~\d+(?:\.\d+)+",  # versions
    r"(?<![\d.,])(?:750|1,250|2,000)(?![\d%]|[.,]\d)",  # budgets; 2,000 resamples
    r"(?<![\d.,])(?:256|384|512|1,024)(?![\d%]|[.,]\d)",  # chunk sizes; post-processing maximum; embedding dimensions
    r"\b100 tokens",  # post-processing minimum
    r"\bseed\s+42\b", r"\b200 random splits", r"\b(?:95|10|5)\\%",  # statistics; shares
    r"\bCC~BY(?:-NC)?~4\.0|\bApache-2\.0",  # licence names
    r"(?<![\d.])(?:k=60|k_?1=1\.5|b=0\.75)(?![\d.])",  # retrieval (outside math)
]
LATEX_CAPITALS = {"Alpha", "Beta", "Gamma", "Delta", "Theta", "Lambda", "Pi", "Sigma", "Phi", "Psi", "Omega", "LaTeX", "TeX"}


def blank(pattern, text, flags=0):
    """Remove matches but keep their line breaks, so line numbers stay right."""
    return re.sub(pattern, lambda match: " " + "\n" * match[0].count("\n"), text, flags=flags)


def load(path):
    return blank(r"(?<!\\)%[^\n]*", path.read_text(encoding="utf-8"))


def included(path, paper):
    """The file and every file it inputs, as LaTeX sees them (paths are relative to the paper's folder)."""
    found = {path: load(path)}
    for name in re.findall(r"\\input\{([^}]+)\}", found[path]):
        child = paper / (name if name.endswith(".tex") else f"{name}.tex")
        if child.exists():
            found |= included(child, paper)
    return found


def shown(path):
    return f"{path.parent.name}/{path.name}"


def hits(files, pattern, note=None):
    return [f"{shown(path)}:{text.count(chr(10), 0, match.start()) + 1}  {note or ''}{' ' if note else ''}"
            f"[{text.splitlines()[text.count(chr(10), 0, match.start())].strip()[:90] if note else match[0]}]"
            for path, text in files.items() for match in re.finditer(pattern, text)]


def without_sourced(path, text):
    """Blank the lines whose raw line ends with '% src: <file>:<line>' (or :<first>-<last>), if that place exists."""
    lines = text.split("\n")
    for index, raw in enumerate(path.read_text(encoding="utf-8").split("\n")):
        match = re.search(r"(?<!\\)% src: (\S+):(\d+)(?:-(\d+))?\s*$", raw)
        if match and (source := PAPER.parent / match[1]).is_file():
            if int(match[3] or match[2]) <= len(source.read_text(encoding="utf-8").splitlines()):
                lines[index] = ""
    return "\n".join(lines)


def captions_only(text):
    """Only the captions of a generated file (line breaks kept)."""
    kept, position = "", 0
    for match in re.finditer(r"\\caption\{((?:[^{}]|\{[^{}]*\})*)\}", text):
        kept += "\n" * text.count("\n", position, match.start()) + match[1]
        position = match.end()
    return kept


def typed_numbers(sections):
    """Math holding a letter ($k=60$, $B$) is left out; purely numeric math is still reported."""
    bare = {}
    for path, text in sections.items():
        text = blank(r"\\(?:ref|label|cite|input|eqref)\{[^}]*\}", text)
        text = blank(r"\$[^$]*[A-Za-z][^$]*\$", text)
        for allowed in ALLOWED:
            text = blank(allowed, text)
        text = blank(r"\\[A-Za-z]+(?:\[[^\]]*\])?", text)
        for name in NAMES:
            text = blank(name, text)
        bare[path] = text
    return hits({path: without_sourced(path, text) for path, text in bare.items()}, r"\d(?:[\d.,]|\{,\})*")


def log_problems(log):
    if not log.exists():
        return [f"{log.name} missing: build first"]
    text = re.sub(r"(?m)^(.{79})\n", r"\1", log.read_text(encoding="utf-8", errors="replace"))  # TeX wraps log lines at 79
    found = re.findall(r"(?m)^(?:!.*|LaTeX Warning: (?:Reference|Citation) .*undefined.*|Overfull \\[hv]box.*)", text)
    return list(dict.fromkeys(line.replace("LaTeX Warning: ", "") for line in found))


def label_problems(files):
    text = "\n".join(files.values())
    labels = re.findall(r"\\label\{([^}]+)\}", text)
    refs = {name for group in re.findall(r"\\(?:eq|auto|page|c|C)?ref\{([^}]+)\}", text) for name in group.split(",")}
    return ([f"never referenced: {name}" for name in labels if name.startswith(("tab:", "fig:")) and name not in refs]
            + [f"no label for: {name}" for name in sorted(refs - set(labels))]
            + [f"label defined twice: {name}" for name in sorted({name for name in labels if labels.count(name) > 1})])


def missing_macros(sections):
    """Study macros start with a capital letter; other unknown commands are LaTeX errors ('!' in the log check)."""
    defined = set(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}", load(PAPER / "generated/numbers.tex"))) | LATEX_CAPITALS
    return [line for line in hits(sections, r"\\[A-Z][A-Za-z]+") if re.search(r"\[\\(\w+)\]", line)[1] not in defined]


def caption_problems(files):
    body = {"table": r"\\begin\{(?:tabular|tabularx)", "figure": r"\\(?:input|includegraphics)\b|\\begin\{tikzpicture"}
    problems = []
    for path, text in files.items():
        for kind, content in re.findall(r"\\begin\{(table|figure)\*?\}(.*?)\\end\{\1\*?\}", text, flags=re.S):
            caption, start = content.find(r"\caption"), re.search(body[kind], content)
            if caption < 0 or not start or (caption < start.start()) != (kind == "table"):
                problems.append(f"{shown(path)}  {kind} caption must be {'above' if kind == 'table' else 'below'}")
    return problems


def anonymous_mode(text):
    """The text that stays when \\ifanonymous is true."""
    return re.sub(r"(?<!\\newif)\\ifanonymous\b(.*?)(?:\\else\b(.*?))?\\fi\b", lambda match: match[1], text, flags=re.S)


# --- strict mode ----------------------------------------------------------------------------------------------------

STRICT = "% rules: strict"
LEDGERED = r"(?:abstract|results(?:_\w+)?|conclusion|main)\.tex"  # every paragraph needs ledger IDs; main.tex: its abstract
PLACEHOLDERS = r"\bTODO\b|\bXXX+\b|\bNEW\d+\b|<\.\.\.>|<[A-Za-z][^<>$\n]*>"
REFERENCES = r"\\(?:[A-Za-z]*ref|label|input|[A-Za-z]*cite[a-z]*)\*?(?:\[[^\]]*\])*\{[^}]*\}"
COMMENT = r"(?<!\\)%[^\n]*"


def strict_files(paper):
    """{path: raw text} of the marked section files; of a marked main.tex only the abstract (line numbers kept)."""
    raw = {path: path.read_text(encoding="utf-8") for path in [paper / "main.tex", *sorted((paper / "sections").glob("*.tex"))] if path.exists()}
    marked = {path: text for path, text in raw.items() if text.split("\n", 1)[0].strip() == STRICT}
    for path, text in marked.items():
        if path.name == "main.tex":
            abstract = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", text, flags=re.S)
            marked[path] = "\n" * text.count("\n", 0, abstract.start(1)) + abstract[1] if abstract else ""
    return marked


def banned_phrases(rules):
    """The phrases of the ```banned block of docs/writing_rules.md, one per line; a final * matches any word ending."""
    block = re.search(r"```banned\n(.*?)```", rules, flags=re.S)
    if not block:
        raise SystemExit("docs/writing_rules.md has no ```banned block: the strict check cannot run")
    return [line.strip() for line in block[1].splitlines() if line.strip()]


def allowed_names(rules):
    """A pattern for the names of the ```names block of docs/writing_rules.md, whose digits may be typed. A name must stand
    alone: neither RQ1 in RQ10 nor Recall@5 in Recall@50 or Recall@5,000 passes. A space, ~ and a line break are the same."""
    block = re.search(r"```names\n(.*?)```", rules, flags=re.S)
    if not block:
        raise SystemExit("docs/writing_rules.md has no ```names block: the strict check cannot run")
    names = sorted((line.strip() for line in block[1].splitlines() if line.strip()), key=len, reverse=True)
    spelled = "|".join(r"[\s~]+".join(re.escape(word) for word in re.split(r"[\s~]+", name)) for name in names)
    return rf"(?i)(?<![\w.])(?:{spelled})(?![\w]|[.,]\d)"


def phrase_pattern(phrase):
    words = [re.escape(word.rstrip("*")) + (r"\w*" if word.endswith("*") else "") for word in phrase.split()]
    return r"(?i)(?<![\w-])" + r"[\s~]+".join(words) + r"(?!\w)"


def ledger_ids(path):
    """The IDs of docs/ledger.csv (column id, any case), or None if the file is not there."""
    if not path.exists():
        return None
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.reader(file))
    header = [name.strip().lower() for name in rows[0]] if rows else []
    if "id" not in header:
        raise SystemExit(f"{path.name} has no id column: the strict check cannot run")
    return {row[header.index("id")].strip() for row in rows[1:] if row}


def paragraphs(text):
    """(line number, raw text) of each paragraph with prose. A blank line or a sectioning command starts a new one; floats,
    headings, inputs and comments are not prose."""
    text = blank(r"\\begin\{(table|figure)(\*?)\}.*?\\end\{\1\2\}", text, re.S)
    starts = [0, *(match.end() for match in re.finditer(r"\n[ \t]*(?=\n)", text)),
              *(match.start() for match in re.finditer(r"(?m)^[ \t]*\\(?:sub)*(?:section|paragraph)\b", text))]
    starts = sorted(set(starts))
    for start, end in zip(starts, [*starts[1:], len(text)]):
        prose = re.sub(COMMENT, "", text[start:end])
        prose = re.sub(r"\\(?:sub)*section\*?\{(?:[^{}]|\{[^{}]*\})*\}", "", prose)
        prose = re.sub(r"\\(?:begin|end)\{[^}]*\}", "", re.sub(REFERENCES, "", prose))
        if re.search(r"[A-Za-z]", prose):
            first = start + len(text[start:end]) - len(text[start:end].lstrip())
            yield text.count("\n", 0, first) + 1, text[start:end]


def ledger_problems(files, ids):
    problems = []
    for path, text in files.items():
        for line, paragraph in paragraphs(text) if re.fullmatch(LEDGERED, path.name) else ():
            named = {name for group in re.findall(r"(?m)%[ \t]*ledger:[ \t]*([^\n]*)", paragraph) for name in re.split(r"[,\s]+", group) if name}
            if not named:
                problems.append(f"{path.name}:{line}  paragraph without '% ledger: <IDs>'")
            elif ids is None:
                problems.append(f"{path.name}:{line}  docs/ledger.csv is missing: cannot check {', '.join(sorted(named))}")
            elif named - ids:
                problems.append(f"{path.name}:{line}  not in docs/ledger.csv: {', '.join(sorted(named - ids))}")
    return problems


def strict_checks(files, docs, references):
    """The strict checks on {path: raw text}; docs holds writing_rules.md and ledger.csv, references is the .bib text."""
    def found(texts, pattern, note=""):
        return [f"{path.name}:{text.count(chr(10), 0, match.start()) + 1}  {note}[{' '.join(match[0].split())}]"
                for path, text in texts.items() for match in re.finditer(pattern, text)]
    counted = {path: "\n".join("" if re.search(r"(?<!\\)%\s*num-ok\s*$", line) else line for line in text.split("\n")) for path, text in files.items()}
    rules = (docs / "writing_rules.md").read_text(encoding="utf-8")
    counted = {path: blank(allowed_names(rules), blank(REFERENCES, blank(COMMENT, text))) for path, text in counted.items()}
    prose = {path: blank(REFERENCES, blank(COMMENT, text)) for path, text in files.items()}
    keys = set(re.findall(r"(?m)^\s*@\w+\{\s*([^,\s]+)\s*,", references))
    cited = [(path, key.strip()) for path, text in files.items() for group in re.findall(r"\\[A-Za-z]*cite[a-z]*\*?(?:\[[^\]]*\])*\{([^}]*)\}", blank(COMMENT, text))
             for key in group.split(",")]
    return {"S1 strict: digits": found(counted, r"\d(?:[\d.,]*\d)?"),
            "S2 strict: banned phrases": [line for phrase in banned_phrases(rules)
                                          for line in found(prose, phrase_pattern(phrase))],
            "S3 strict: placeholders": found(files, PLACEHOLDERS),
            "S4 strict: cite keys": [f"{path.name}  not in references.bib: {key}" for path, key in dict.fromkeys(cited) if key not in keys],
            "S5 strict: ledger IDs": ledger_problems(files, ledger_ids(docs / "ledger.csv"))}


def check(paper):
    """{check: problems} of one built paper."""
    files = included(paper / "main.tex", paper)
    sections = {path: load(path) for path in sorted((paper / "sections").glob("*.tex"))}
    prose = {path: text for path, text in files.items() if path.name != "numbers.tex"}
    captions = {path: captions_only(text) for path, text in files.items() if path not in sections}
    switch = r"\newif\ifanonymous" in files[paper / "main.tex"]
    logs = [paper / "main.log"] + [paper / "main-anonymous.log"] * switch
    checks = {"1 hand-typed numbers": typed_numbers(sections) + typed_numbers(captions), "2 log": [line for log in logs for line in log_problems(log)], "3 labels and refs": label_problems(files),
              "4 macros": missing_macros(sections), "5 terms": [line for pattern, note in TERMS.items() for line in hits(prose | sections, pattern, note)],
              "6 captions": caption_problems(files)}
    if switch:
        checks["7 anonymous mode"] = [f"{shown(path)}  names the author: [{match[0]}]" for path, text in ({paper / "main.tex": files[paper / "main.tex"]} | sections).items()
                                      for match in re.finditer(IDENTITY, anonymous_mode(text))]
    if strict := strict_files(paper):
        checks |= strict_checks(strict, PAPER.parent / "docs", (PAPER / "references.bib").read_text(encoding="utf-8"))
    return checks


def main(names):
    if unknown := set(names) - set(PAPERS):
        sys.exit(f"unknown paper: {', '.join(sorted(unknown))}")
    failed = False
    for name in names or PAPERS:
        print(name)
        for title, problems in check(PAPERS[name]).items():
            print(f"{'FAIL' if problems else 'PASS'}  {title}" + (f" ({len(problems)})" if problems else ""))
            for problem in problems:
                print(f"      {problem}")
            failed |= bool(problems)
    sys.exit(failed)


if __name__ == "__main__":
    main(sys.argv[1:])
