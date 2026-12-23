# L1 language pass, batch (c): Discussion, Limitations, Conclusion, Acknowledgment (+ two carry-overs)

Rules: as in docs/language_a.md. Apply each item exactly; keep every macro, \cite, \ref, label and % line;
never change a number, status label or claim. If a "Find" is not found, or an item would change a claim,
STOP that item and report it with the reason and a corrected wording. No other edits.

## K. Carry-overs from L1b
K1. results_rq1.tex (Q1c): use your corrected wording: "chosen after the gold counts were known but before any score on this set existed; Section~\ref{sec:gold})".
K2. results_rq2.tex (Q2b): "a mean chunk size of \RQtwoBestSizes{} tokens" -> "mean chunk sizes of \RQtwoBestSizes{} tokens".

## D. discussion.tex
D1. Find: "The gap is therefore no bound on every selection method."
    Replace: "The gap is therefore not an upper bound for every selection method."
D2. Find: "More room can be left outside the primary choice set, bge-m3 or hybrid retrieval (descriptive)."
    Replace: "Outside the primary choice set, bge-m3 or hybrid retrieval, the upper ends can be higher (descriptive)."
D3. Paragraph heading: "Fixed chunker or choice per document." -> "Fixed chunker or per-document selection."
D4. Find: "rather than to per-document choice, as the place for improvement"
    Replace: "rather than to per-document selection, as the place for improvement"
D5. Find: "the effect fades with the budget:"  Replace: "the effect fades as the budget grows:"
D6. Find: "Pharmaceuticals on pdfplumber is an exception, where the effect does not fade."
    Replace: "Pharmaceuticals on pdfplumber is an exception: there the effect does not fade."
D7. Find: "pdfplumber placed the gold of \ManualScannedPlacementPdfplumberWord{} scanned questions in RQ5."
    Replace: "In RQ5, pdfplumber placed the gold of \ManualScannedPlacementPdfplumberWord{} scanned questions."
D8. Find: "For scans, the check of the parser is thus what matters."
    Replace: "For scanned pages, what matters is therefore the check that decides the parser."
D9. Find: "In RQ5, tuning LangChain's default size raised recall on both parsers on held-out set~1;"
    Replace: "In RQ5, replacing LangChain's default size with a tuned one raised recall on both parsers on held-out set~1;"
D10. Find: "and send such documents to one with OCR."  Replace: "and send such documents to a parser with OCR."
D11. Find: "F1 and containment were also chosen after the Gemini answers existed."
     Replace: "Moreover, F1 and containment were chosen as measures only after the Gemini answers existed."

## L. limitations.tex
L1. Find: "The findings hold for English PDFs, two parsers and, in the main results, one embedder."
    Replace: "The findings are limited to English PDFs, two parsers and, in the main results, one embedder."
L2. Find: "The rule of held-out set~2 was changed after gold counts, though before any score,"
    Replace: "The rule of held-out set~2 was changed after the gold counts were known, though before any score on that set existed,"
L3. Find: "and its judge failed the check, which one person labeled."
    Replace: "and its judge failed its agreement check, for which one person labeled the cases."
L4. Find: "we replaced pages of digital contracts by rendered images"
    Replace: "we replaced pages of digital contracts with rendered images"
L5. Find: "Some defects in our code are known and left as they are, because they affect no reported number"
    Replace: "Some known defects in our code were left unfixed, because they affect no reported number"
L6. Find: "Without one, a median of \HardwareDoclingKaggleCPUMedianSeconds{} seconds and \HardwareDoclingKaggleCPUPeakRAM{}~GiB of RAM were measured on a smaller set of documents."
    Replace: "Without a GPU, we measured a median of \HardwareDoclingKaggleCPUMedianSeconds{} seconds and at most \HardwareDoclingKaggleCPUPeakRAM{}~GiB of RAM, on a smaller set of documents."
    Check: the macro is a peak (PeakRAM); if not, STOP.
L7. Find: "pdfplumber took \HardwarePdfplumberLaptopMedianSeconds{} seconds on a laptop, with at most"
    Replace: "On a laptop, pdfplumber took a median of \HardwarePdfplumberLaptopMedianSeconds{} seconds per document, with at most"
    Check: the macro is a median per document; if not, STOP.

## C. conclusion.tex
C1. Find: "We tested a per-document choice of setup with a one-direction split-half oracle"
    Replace: "We tested per-document selection of the setup with a one-direction split-half oracle"

## AK. Acknowledgment (main.tex)
AK1. Find: "Claude drafted this text from my study design, my specifications and the locked results."
     Replace: "Claude drafted this text from my study design, my specifications and the locked results, and later edited its language."
     (The language pass itself was done with Claude, so the disclosure must say so.)
