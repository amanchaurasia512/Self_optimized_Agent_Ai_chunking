# L1 language pass, batch (b): Results (paper_ieee/sections/results_*.tex)

Rules: as in docs/language_a.md. Apply each item exactly; keep every macro, \cite, \ref, label and % line;
never change a number, status label or claim. If a "Find" is not found, or an item would change a claim,
STOP that item and report it with the reason and a corrected wording. No other edits.

## B. results_benchmark.tex
B1. Find: "and \BenchmarkTuningTied{}, \RQoneTied{} and \RQoneHTwoDropRuleTied{} setups, the best included, are statistically tied at the top."
    Replace: ". On these sets, \BenchmarkTuningTied{}, \RQoneTied{} and \RQoneHTwoDropRuleTied{} setups, respectively, are statistically tied at the top, the best included."
    (The preceding text "(\RQoneHTwoDropRuleBestRecall{})," must then end with ")" followed by this new sentence; remove the comma before "and".)
B2. Find: "The order shifts between the sets: \RQoneTuningWinner{}, LangChain's recursive splitter at our setting and not its default, is first on tuning,"
    Replace: "The order shifts between sets. \RQoneTuningWinner{} (LangChain's recursive splitter at our setting, not its default) is first on tuning,"
B3. Find: "it may also differ from document to document, which is the question of RQ1."
    Replace: "it may also differ from document to document; this is the question of RQ1."

## Q1. results_rq1.tex
Q1a. Subsection title: "RQ1: one fixed setup versus a choice per document" -> "RQ1: one fixed setup versus per-document selection".
Q1b. Find: "the lower end of the interval is below zero, hence \RQoneDecision{}."
     Replace: "because the lower end of the interval is below zero, the decision is \RQoneDecision{}."
Q1c. Find: "chosen after the gold counts but before any score, Section~\ref{sec:gold})"
     Replace: "chosen after the gold counts were known but before any score existed; Section~\ref{sec:gold})"
Q1d. Find: "in the check's own run, which draws its own splits."
     Replace: "in the check's own run, which draws its own random splits."
Q1e. Find: "The setup chosen on tuning data holds up without any further choice. Applied unchanged at \BudgetMain{} tokens, \RQoneTuningWinner{} is"
     Replace: "The setup chosen on tuning data holds up when applied unchanged. At \BudgetMain{} tokens, \RQoneTuningWinner{} is"
Q1f. Find: "the oracle reaches \RQonePooledOracle{} and did not beat this setup, which reaches \RQonePooledTuningWinnerRecall{}: the gap is"
     Replace: "the oracle reaches \RQonePooledOracle{} and does not beat this setup, which reaches \RQonePooledTuningWinnerRecall{}; the gap is"
Q1g. Find: "its rate of evidence pages found differs from the tool's by"
     Replace: "its evidence-page hit rate differs from the tool's by"
Q1h. Find: "Choosing per document may therefore slightly beat the tool's fixed chunker"
     Replace: "Per-document selection may therefore slightly beat the tool's fixed chunker"
Q1i. Find: "we find no detectable gain from choosing a setup per document over one small-chunk setup."
     Replace: "we find no detectable gain from per-document selection over one small-chunk setup."
Q1j. Find: "and is no bound on every possible selection method"
     Replace: "and is not an upper bound for every possible selection method"

## Q2. results_rq2.tex
Q2a. Find: "when every setup may show the reader the same number of tokens."
     Replace: "when every setup reads up to the same number of tokens."
Q2b. Find: "the best setups have chunks of \RQtwoBestSizes{} tokens on average (descriptive)."
     Replace: "the best setups have a mean chunk size of \RQtwoBestSizes{} tokens (descriptive)."
Q2c. Find: "smaller chunks go with higher recall everywhere we looked"
     Replace: "smaller chunks go with higher recall in every case"
Q2d. Find: "where the best size at \BudgetHigh{} tokens is \RQtwoHeldOutCUADPdfplumberLargestBestSize{}."
     Replace: "where the best size at \BudgetHigh{} tokens is \RQtwoHeldOutCUADPdfplumberLargestBestSize{} tokens."
Q2e. Find: "usable question and cannot be interpreted."
     Replace: "usable question, so its result cannot be interpreted."
Q2f. Find: "On held-out set~2 the pre-registered sign rule holds, but pooled over corpora, with the primary gold, the effect fades as the budget grows."
     Replace: "On held-out set~2 the pre-registered sign rule holds, but with the primary gold and pooled over corpora, the effect fades as the budget grows."

## Q3. results_rq3.tex
Q3a. Find: "This covers the \RQthreeSettingsKept{} settings left after removing \RQthreeSupersededSettings{} superseded and \RQthreeSanitySettingsWord{} sanity settings, a correction that changed"
     Replace: "These results cover the \RQthreeSettingsKept{} settings left after we removed \RQthreeSupersededSettings{} superseded and \RQthreeSanitySettingsWord{} sanity settings; this correction changed"
Q3b. Find: "A comparison of chunk sizes has to say which of the two it uses."
     Replace: "Any comparison of chunk sizes should therefore state which of the two it uses."

## Q4. results_rq4.tex
Q4a. Bold answer. Find: "Only in part, and the evidence is weak, without a test of the link."
     Replace: "Only in part, and the evidence is weak: the link itself was not tested."
Q4b. Find: "and gives the recall of each, and Table~\ref{tab:rq4corr} the correlations with recall for both models."
     Replace: "and gives the recall of each; Table~\ref{tab:rq4corr} gives the correlations with recall for both models."

## Q5. results_rq5.tex
Q5a. Find: "for pdfplumber, a range because each variant is compared on its own shared questions."
     Replace: "for pdfplumber; the pdfplumber value is a range because each variant is compared on its own shared questions."
Q5b. Find: "Scanned pages have to be detected in the first place (fact, not a test):"
     Replace: "Scanned pages must first be detected (a fact, not a test result):"
Q5c. Find: "For LangChain, tuning the library default adds"
     Replace: "For LangChain, replacing the library default with the tuned size adds"
Q5d. Find: "RQ5(b) tunes LangChain to another size than RQ1 does, because the two keep different questions (fact; tuning data)."
     Replace: "RQ5(b) tunes LangChain to a different size than RQ1, because the two analyses keep different question sets (fact; tuning data)."

## Q6. results_rq6.tex
Q6a. Bold answer. Find: "retrieval improved but answer F1 did not detectably."
     Replace: "retrieval improved but answer F1 showed no detectable gain."
Q6b. Find: "where evidence-page hits do not rise ("
     Replace: "although evidence-page hits do not rise there ("
Q6c. Find: "We found no sign that Gemini answers from memory, but the sample is small"
     Replace: "We found no sign that Gemini answered from memory, but the sample is small"
Q6d. Find: "which gives the document's file name and allows own knowledge."
     Replace: "which gives the document's file name and allows the model to use its own knowledge."

## Q7. results_robust.tex
Q7a. Bold answer. Find: "It does not in these checks:"  Replace: "In these checks it does not:"
