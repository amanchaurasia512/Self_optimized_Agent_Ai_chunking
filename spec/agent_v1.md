# Agent spec v1 (2026-11-13)

## Purpose
A tool that takes any PDF and either (1) returns a chunk.json ready for a RAG index, or (2) answers questions about
the PDF. Its defaults come from the study (spec/spec_v1.2.md, RESULTS.md). It does not tune itself per document:
the study found per-document choice gives no gain on held-out (P4-FINAL-20261106-1: NO-GO).

## What "self-optimised" means here
The agent adapts where the study showed it matters, and fixes what the study showed does not:
- Adapts: scan detection per page. Pages without a text layer go through OCR; pages with one do not
  (RQ5: scan detection is the decisive parser choice; pdfplumber reads nothing from scans).
- Adapts: the reading budget. Retrieval reads ranked chunks until a token budget is filled; the budget can be set
  per question.
- Fixed: parser settings (RQ5a: no variant beats the default) and chunk size (256-384 tokens best at a fixed
  budget, within every source with enough documents).

## Defaults
- Parser: Docling default (Auto OCR on bitmap pages), version as in docs/environment.md. Same recall as pdfplumber
  on shared questions, but it keeps far more answer text (held-out loss 16.3% vs 27.6%) and reads scans.
- Chunker: method1_tree T384, no prefix. Thorough (default): docling/method1_tree_T384_noprefix (0.752, statistically
  tied with the best on held-out, P4-FINAL-20261106-1). Fast: pdfplumber/method1_tree_T384_noprefix, the study's best
  single setup (0.772).
- Tokenizer and embedder: bge-m3, same revision as the study (src/chunk/base.py).
- Retrieval: hybrid BM25 + bge-m3, reciprocal rank fusion k = 60 (scorer_v1), reading by token budget
  (read_ranking). Default budget 1,250 tokens; allowed 750 / 1,250 / 2,000.
- Answering (ask mode only): the AQ answer prompt (answers only from the retrieved text, "not found" when absent),
  default model gemini-3.5-flash-lite. Providers, models and keys come from the answer-provider list (see Answer
  providers); keys are read only through src/agent/providers.py. src/chunk/llm.py stays the study's client.
  Deployment key handling belongs to the app spec.

## Answer providers (added 2026-11-13, Part B prerequisite)
- List: ~/.config/pdf-agent/providers.json, an ordered list of entries {name, provider (gemini or groq), model,
  key_file}. Example with placeholder paths: docs/providers.example.json. Keys are read only from key_file, at call
  time, and are never printed, logged or stored; error messages are checked for the key text and redacted.
- Prompt: the AQ answer prompt (scripts/aq_run.ANSWER_PROMPT), imported unchanged. Temperature 0.
- Order: entries are tried in list order; an entry marked exhausted is skipped until its reset.
- Daily limit (a 429 whose quota or message says "per day", as in aq_run's paced()): the entry is marked exhausted
  in ~/.config/pdf-agent/state.json until its reset (now + the provider's retry delay when given, else the next
  midnight US Pacific), and the next entry is tried. state.json holds entry names and reset times only.
- Per-minute limit (any other 429) or overload (503): wait and retry the same entry, using the provider's retry
  delay when given, else 15 / 30 / 60 / 120 / 240 s (as src/chunk/llm.py); after the last wait, try the next entry
  without marking this one exhausted.
- Any other error (e.g. a rejected key): stop with a message naming the entry and its key_file path, not the key.
- All entries exhausted or rate-limited: stop with a message listing each entry and its reset time.
- Result: the answer plus the entry name, provider and model, recorded in the ask run record.
- Transport: Gemini through google-genai; Groq through its OpenAI-compatible HTTP API (httpx), no extra SDK.

## Parser choice
Scan detection is automatic per page. The parser for digital pages is a user setting: thorough (default) uses the
Docling setup above, docling/method1_tree_T384_noprefix; fast (--fast) uses the pdfplumber setup above,
pdfplumber/method1_tree_T384_noprefix, which loses more answer text (held-out 27.6% vs 16.3% of questions). The
agent does not pick the parser per document: P4 found per-document choice no better than one fixed setup.

Scan rule (added 2026-11-13): a page has no text layer when pdfplumber finds no characters on it. In fast mode, if
any page has no text layer, the whole document goes to Docling (pdfplumber reads nothing from scans), and the reason
is recorded. Every run record stores the parser used, the reason, the page count and the numbers of the pages
without a text layer. --from-extraction starts from an existing extraction file instead of parsing (tests and
reproduction): the parser and doc_id come from that file, and the source fields come from pdfs/catalog.csv when the
document is catalogued (as in the study), otherwise from the PDF's file name and SHA-256.

## Modes
- chunk: `python -m src.agent chunk <pdf> -o <chunks.json> [--fast]`
- ask: `python -m src.agent ask <pdf> "<question>" [--budget 750|1250|2000] [--fast] [--from-extraction <file>]
  [--context-only] [--record-text]`
  The index is built once per file and cached by SHA-256; later questions reuse it.
- chat and batch: see Chat and batch modes.
- providers: `python -m src.agent providers add --name <name> --provider gemini|groq --model <model>` asks for the
  key with hidden input, saves it to ~/.config/pdf-agent/keys/<name> (owner-only) and appends the entry to
  providers.json; `providers list` shows names, models and status, never keys.

## Ask mode (Part B, added 2026-11-13)
- Index cache: data/agent_cache/<PDF SHA-256>/<parser>_method1_tree_T384_noprefix/ (a from-extraction index gets
  its own folder, suffixed with the extraction file's hash): extraction.json (the document text the chunk offsets
  point into), chunks.json (the chunk.json), the bge-m3 vectors saved with src/eval/embed.save_part (its
  embedder.json check refuses another embedder), and index.json (parser and version, chunker, tokenizer, embedder).
  In fast mode the scan check runs first, so the cache is keyed by the parser actually used; its result is
  cached per PDF (<SHA-256>/scan.json), so later questions skip it. A cache whose
  index.json does not match the current chunker, tokenizer, embedder or installed parser version is rebuilt.
- Embedding: as scripts/p3_embed.py (bge-m3 pinned revision, float32, normalised, max length 8,192, batch 16;
  CUDA when available, else CPU). On a cache hit only the question is embedded.
- Retrieval: exactly as scripts/aq_run.contexts: scripts/p3_score.load_chunks, BM25 on prefix + text, dense cosine,
  hybrid_ranking (RRF k = 60), read_ranking within the budget; the context is the read parts joined by blank lines.
  Budgets: 750, 1,250 (default) or 2,000 only.
- Answer: src/agent/providers.answer (see Answer providers); --context-only stops before any API call.
- Output: the answer, the chunks read (ids and pages) and the provider entry and model.
- Run record (one per ask): mode, parser and reason, pages and pages without text, cache hit, budget, tokens read,
  chunks read (ids and pages), provider entry and model, time and peak memory per step (scan_check, load_index or
  parse / chunk / embed, retrieve, answer), package versions. The question and answer are stored as SHA-256 and
  length only; their text only with --record-text (run records are committed; PDFs may be private).

## Chat and batch modes (added 2026-11-13)
- chat: `python -m src.agent chat <pdf> [--budget] [--fast] [--record-text]` opens the index (built or cached) and
  loads bge-m3 once, then answers questions typed one per line until an empty line. One run record per question,
  as ask; the first one also holds the opening steps (load_embedder, scan_check, load_index or parse / chunk /
  embed, load_vectors).
- batch: `python -m src.agent batch <questions.csv> -o <answers.csv> [--budget] [--fast] [--cache-root <folder>]`.
  Columns pdf, question, gold (other columns are kept). It loads bge-m3 once, builds or loads every document's index
  first, then answers every question. The output CSV holds per question: the answer, the provider entry and model,
  tokens read, the document's index time, retrieve, pace and answer time, token F1 and contained against gold
  (scripts/aq_run.token_f1 and contained). One run record for the whole batch; each step is tagged with its document
  or question number. Answer calls start at least 60/14 s apart (scripts/aq_run.INTERVAL, the free-tier rate); that
  wait is the step "pace" and is not answer time. A PDF whose SHA-256 is a study document with a split other than
  tuning (pdfs/catalog.csv, pdfs/split.csv) is refused before anything runs.
- Steps: retrieve is the question embedding plus hybrid ranking and reading; load_vectors reads the cached chunk
  vectors. In ask, bge-m3 loads inside the first embedding call (embed or retrieve), as before.

## Baseline before the app (added 2026-11-13)
Measured before any app work, so later speed changes have a reference.
- Questions: 60 drawn from data/results/aq/sample.csv with seed 42 (pandas sample), from documents whose split in
  pdfs/split.csv is tuning only; every question's split is checked again before the run. Gold = the sample's
  reference. The draw gives 42 Indian, 12 OHR-Bench and 6 CUAD questions from 13 documents.
- Run: batch mode, fast mode, budget 1,250, one process, laptop CPU, the provider list in its configured order.
  One document (1 of 18 pages without text) falls back to Docling in fast mode, so the run uses the Docling
  environment (.venv-docling). A fresh cache folder, so every index is really built.
- Timing, reported as median, 95th percentile and max: bge-m3 load (once); index building per document (scan_check,
  parse, chunk, embed, load_vectors), timed separately from answering; per question retrieve, answer and pace.
- Quality: mean token F1 and contained over the 60 questions. AQ comparison: AQ has no pdfplumber answers, so the
  nearest AQ setup is shown next to it: docling/method1_tree_T384_noprefix on the same 60 questions (same chunker,
  budget, prompt and answer model; the parser differs). Questions from the document that falls back to Docling are
  an exact setup match and are also reported on their own. Answers from another provider entry's model are counted.
- Also reported: how many questions each provider entry answered.
- Code: src/agent/baseline.py; output data/results/agent/ (questions, answers CSV, summary JSON) and the batch run
  record.

## Unseen scanned test (MP-DocVQA) (added 2026-11-13)
A smoke test of thorough mode on scanned PDFs the study never used; not a research claim.
- Documents: MP-DocVQA val (lmms-lab/MP-DocVQA), with the RQ5(a) rules of scripts/rq5_scanned_select.py (one page
  list across a document's questions, 10-20 pages), at least 3 questions, and not among the study's documents
  (pdfs/scanned_picks.csv, pdfs/split.csv). 5 documents drawn with seed 42 (pandas sample, from the eligible list
  sorted by doc_id); in each, 3 questions drawn with seed 42 from its questions sorted by questionId. Drawn: fmkp0227,
  xgcb0228, hgwd0227, fgvc0225, kggn0020 (66 pages, from 74 eligible).
- These documents are in no split; they are used at the user's explicit request (2026-11-13) and never enter
  pdfs/split.csv, pdfs/catalog.csv or the study's picks. Their list is pdfs/agent_test_picks.csv.
- PDFs: built as scripts/rq5_scanned_build.py does (page images in page-list order, lossless img2pdf; page_list and
  answer_list for list or text-form columns; class labels through the parquet names), reusing its functions, into
  data/agent_test/mpdocvqa/ with the questions and their answer lists (questions.json). The val parquet files are
  read from data/external/mpdocvqa/data/, where the missing ones are downloaded.
- Run: batch mode, thorough, budget 1,250, laptop CPU, the provider list in order. Select, download and build run in
  the study environment (img2pdf); the batch runs in the Docling environment.
- Scoring: scripts/aq_run.token_f1 and contained against each answer in the list, keeping the best (the list is
  passed as the " | " alternatives those functions take; the build stops if an answer itself holds " | ").
- Reported: time per page for scan check, parse (OCR), chunk and embed (median and max over the 5 documents),
  answer time per question, peak memory, mean F1, contained, the number of "not found" answers, and the questions
  answered by each provider entry.
- Code: src/agent/unseen_scanned.py (select, build, run).

## App v1 (added 2026-11-13)
A local Streamlit app over the same pipeline: app/streamlit_app.py, run in the Docling environment
(`streamlit run app/streamlit_app.py`) or the Docker image. It calls src/agent/ask.open_index and ask_index; it has
no pipeline code of its own.
- Screens (one page): a sidebar with the settings (thorough or fast; budget 750 / 1,250 / 2,000; "record text";
  the provider entries with their status, never keys); upload and index (a progress line per step: scan check,
  parse, chunk, embed, with embedding progress by chunks); ask (the answer, provider entry and model, time per step,
  and the sources: chunk id, pages and the first 300 characters of each chunk read); a download button for the
  PDF's chunk.json.
- Loading: bge-m3 and the Docling converter load once per server process (st.cache_resource; the converter is also
  cached per process in src/agent/pipeline.docling_converter, so batch and chat reuse it). The index is cached by
  PDF SHA-256 as in ask mode; the cache folder is AGENT_CACHE_DIR when set, else data/agent_cache.
- Embedding progress: chunks are embedded in slices of 64 (a multiple of the batch size 16) to report progress.
  Quality guard (Performance): on the 3 test documents the sliced vectors must give the same top-ranked chunks as
  one-shot embedding; otherwise progress is per step only. Checked 2026-11-13 (laptop CPU, pdfplumber chunks, slices
  of 64, 16 for the 11-chunk CUAD document): the same chunks are read for every gold question (CUAD 10/10, OHR 20/20,
  Indian 198/198); max abs difference 4.2e-07, min cosine 0.9999999. Kept.
- Limits: one PDF at a time per browser session; at most 50 MB (Streamlit server.maxUploadSize and a check in the
  app, shown next to the upload); PDFs only. One server process.
- Uploads: kept at <cache folder>/uploads/<SHA-256>/<file name> (git-ignored), so the index and chunk.json can name
  their source.
- Keys: only from the provider list in ~/.config/pdf-agent/ (in Docker, mounted at run time, never in the image),
  read only through src/agent/providers.py. A key_file may be relative to the providers.json folder; `providers add`
  writes it that way, so the same list works inside a container.
- Logged: one run record when an index is opened (agent_mode app_index: parser and reason, pages, cache hit, step
  times), and one per question (app_ask: as ask mode). Question and answer text only when "record text" is ticked.
  Nothing else is stored; the app shows errors but never key text (providers redacts it).
- Docker: python:3.14-slim, installs the docling and app extras with docs/constraints-app.txt (the Docling
  environment's versions, CPU torch), downloads bge-m3 (pinned revision) and Docling's models at build time, runs as
  a non-root user. Run records written in the container have code.commit null (no .git in the image).

## App v1.1: indexing animation and chunking strategy (added 2026-11-13)
**Animation.** While a PDF is indexed, the app shows one looping animation (app/animation.py: hand-made SVG and CSS,
no animation files or new libraries; about 4 s): a page appears, a blade slashes it diagonally twice leaving short
green cut lines, the page shakes and breaks into 8 jagged pieces (each with grey text lines) that fly outward with
rotation and fade, then it starts again. The pieces share their seams, so together they tile the page. Under it, one
progress line from the existing callback, real values only: the step (scan check, cache lookup, parse, or OCR when
pages have no text layer, chunk, embed, load vectors), "N pages, M without text" once known, and "embedded X / N
chunks" while embedding. The loop is rendered once and the line separately, so line updates never restart it. When
indexing finishes the loop is replaced by a static "✓ N chunks ready". Under prefers-reduced-motion the loop is hidden
and the line shows a plain progress bar. Colours derive from currentColor (the Streamlit theme's text colour) plus
Streamlit's green, so they work in light and dark themes.
- To give the line real numbers, ProgressLogger's on_step now receives the step's run-record entry instead of its
  seconds, and two steps record counts: scan_check `pages` and `pages_without_text`, chunk `chunks` (embed already
  had `chunks`). Run records written from now on carry these fields; older run records are unchanged. Nothing about
  parsing, chunking, retrieval or answers changes.

**Chunking strategy shown.** After indexing, a line under the file name names the chunker, its size, prefix and the
parser, read from the app_index run record's stack (app/explain.py; "structure-tree" is a display label for
method1_tree). A "Why these settings?" expander in the sidebar gives the reasons, every number taken from RESULTS.md,
plus a link to the README's research questions. The sidebar settings are mode and budget only; chunk size is not a
user setting. "Record text" moved under its own Privacy heading.
- RESULTS.md §1 gained one row, "Same chunker on Docling: 0.752, statistically tied", checked against the ✅ file
  that section already cites (P4-FINAL-20261106-1_primary_setups.csv: 0.7525, tied_with_best True).
- The reasons include RESULTS.md §5's caveat that T384 answers were 0.065 token-F1 below T256 on held-out
  (reported, not claimed).
- app/ is now a package (app/__init__.py, listed in pyproject) so the app and tests import app.animation and
  app.explain.
- Tests: tests/agent/test_animation.py (running and done parse as valid SVG/HTML; the 8 pieces tile the page; the
  line shows only the values passed in; reduced motion falls back to the bar; every step open_index logs has a name;
  the counts are on the records), tests/agent/test_explain.py (the chunker line is read from the run record; every
  number in the reasons is in RESULTS.md; the link targets an existing README section), and tests/agent/test_app.py
  (indexing ends on "✓ N chunks ready" with no loop left, the chunker line shows pdfplumber in fast mode).

## chunk.json
chunk.json follows spec/chunk.schema.json unchanged, the same format as the study's chunk files (every chunk has
pages). Agent-only facts (pages OCR'd, step timings, parser mode) go in the run record, not in chunk.json.

## Performance (measure first, change only what keeps output the same)
- Every run records time per step (parse, chunk, embed, index, retrieve, answer), peak memory and GPU use.
- Parsing: OCR only on pages without a text layer; among parser settings RQ5(a) found equal in quality, use the
  fastest; layout models on GPU when available.
- Embedding: fp16 on GPU, max length near the chunk size, chunks sorted by length, large batches, dense vectors only.
- Cache: chunks and vectors stored per PDF SHA-256; later questions embed only the question.
- CPU server: int8 bge-m3 (ONNX Runtime) and all cores for parsing.
- Quality guard: a speed change is kept only if, on 3 tuning documents, the top-ranked chunks (or extracted text)
  match the float32 / default output; otherwise it is dropped and recorded.

## Code rules
- New code lives in src/agent/ only. It imports the study's parser, chunker and scorer functions and never modifies
  src/parse, src/chunk or src/eval (scorer_v1 stays frozen).
- No hand-written rules for particular documents or questions.
- Every agent run writes a run record (A-LOCAL-... or A-KAGGLE-...) with package versions and step timings.
- For retrieval, chunk fields are converted to read_ranking's keys the same way as scripts/p3_score.load_chunks.

## Tests
1. Unit (laptop): chunk.json validates against the schema; caching works; the budget is never exceeded.
2. Reproduction (laptop): starting from the study's extraction of 3 tuning documents, agent chunks equal the study's
   docling/method1_tree_T384_noprefix chunk files exactly (and pdfplumber's for --fast).
3. Smoke (laptop, CPU): one short digital PDF end to end, chunk and ask; needs the docling extra:
   pip install -e ".[docling]".
4. Unseen PDFs (Kaggle GPU): 10 new PDFs in no split (digital and scanned, short and long). Record time per page,
   peak memory, pages OCR'd and failures. Before running, write 3 questions per PDF with their answers, then report
   how many the agent finds. A smoke test, not a research claim.
5. Server: repeat test 4's timing on the deployment machine before choosing it.
   - Note (2026-11-25): test 5 is dropped from paper 1, see "Agent test 5 dropped from paper 1 (2026-11-24)" below.

## Out of scope (v1)
Hindi and other languages; per-document tuning; tables as structured data; user accounts. The app and deployment
(Streamlit, Docker, hosting) get their own spec entry after these tests pass.

## Clarifications (2026-11-18)
- Scan detection is per page, but the parser switch is per document: in fast mode, choose_parser sends the whole PDF
  to Docling if any one page has no text layer.
- The reading budget is a user setting (750 / 1,250 / 2,000 tokens, default 1,250); the agent does not choose it.
- The app (App v1, v1.1 and the Docker image) was built on 2026-11-13, before tests 4 and 5, which are still not
  done. This departs from "Out of scope (v1)", which said the app and deployment come after these tests pass.
  - Note (2026-11-25): since then, test 4 was run and test 5 was dropped from paper 1, see "Agent test 5 dropped from
    paper 1 (2026-11-24)" below.

## Default chunker (2026-11-24)
- The agent's default chunker is the fixed tuning winner, docling/langchain_recursive_size256_overlap0_noprefix,
  chosen from tuning only (P4-LOCAL-20261105-1). No per-document chunker selection (held-out 1 and 2: NO-GO).
- Unchanged: the parser switch per document (fast mode) and the reading budget as a user setting.
- Current code differs: pipeline.py and ask.py use method1_tree T384 (no prefix), the held-out-1 best single, as in
  Defaults above. No per-document chunker choice is switched on: the chunker is a constant, and the app offers mode
  and budget only. The code is not changed yet. The change will also touch Defaults, test 2 (reproduction against
  method1_tree_T384 files), the app's chunker line and "Why these settings?" text, and existing index caches.
- Code changed (2026-11-24): pipeline.py (CHUNKER_NAME langchain_recursive, size 256, overlap 0, no prefix; SETTING
  derived as p2_chunk names it) and ask.py use the tuning winner; test 2 reproduces the study's
  langchain_recursive_size256_overlap0_noprefix files; the app's chunker line and "Why these settings?" follow.
  The parser switch is unchanged. New indexes get a new cache folder; old method1_tree caches are left as they are.
  test4.py, test4_llm.py and baseline.py keep their recorded method1_tree T384 setups (AT4-KN01 and earlier runs).

## Agent test 5 dropped from paper 1 (2026-11-24)
- Test 5 (repeat test 4's timing on the deployment machine) is dropped from paper 1: server timing is not needed
  for the paper's claims. It may come back in later work.
- Test 4 was run on 2026-11-23 (A-LOCAL-20261123-1 to -3); its LLM comparison is reference only, not in paper 1
  (spec_v1.2.md, 2026-11-24 notes). This updates "tests 4 and 5 ... still not done" in the 2026-11-18 clarification.

## Correction to "What self-optimised means here" and pointers to the default (2026-12-08)
- Lines 9-10 overstate the scan switch. OCR is not chosen per page. In fast mode, if any page has no text layer,
  the whole PDF goes to Docling, so pages with a text layer go through Docling too (see Clarifications, 2026-11-18).
  Thorough mode always uses Docling, so it has no switch.
- Lines 17-21 (Defaults, chunker) and 49-51 (Parser choice) still name method1_tree T384. That was the default
  until 2026-11-24. The current default is in "Default chunker (2026-11-24)":
  the tuning winner docling/langchain_recursive_size256_overlap0_noprefix. Both modes use this chunker; fast mode
  parses with pdfplumber unless the switch above sends the PDF to Docling. The old lines stay as written.
