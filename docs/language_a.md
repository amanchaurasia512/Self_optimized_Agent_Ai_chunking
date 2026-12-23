# L1 language pass, batch (a): abstract, introduction, related work, method (paper_ieee)

Rules for applying this file:
- Apply each item exactly. "Find" gives the start (or all) of a sentence in the source; line breaks in the
  .tex may fall anywhere inside it. Replace the whole sentence (or the quoted part) with "Replace".
- Keep every macro, \cite, \ref, label and % comment line as it is. Do not touch numbers.
- If a "Find" text is not found, or a replacement would change a number, status label or claim, STOP that
  item and list it in the report. Do not improvise other edits.
- G1 applies to all of paper_ieee/sections/*.tex, main.tex and the caption strings in
  paper_ieee/scripts/make_artifacts.py. Not to macro names, citation titles, file names or quoted names.

## G. Global
G1. American spelling (IEEE style): analysed->analyzed, analyse->analyze, labelled->labeled,
    labelling->labeling, neighbour->neighbor, neighbouring->neighboring, favour->favor, licence->license,
    licences->licenses, quantised->quantized, behaviour->behavior, colour->color, modelled->modeled,
    organised->organized, recognised->recognized, summarised->summarized, centre->center, -isation->-ization.
    Report every word changed (count per word).

## A. Abstract (main.tex)
A1. Find: "We test whether selecting parser and chunker per document pays off against one fixed setup when every setup reads up to the same number of tokens."
    Replace: "We test whether selecting the parser and chunker per document improves retrieval over one fixed setup when every setup reads the same number of tokens."
A2. Find: "We compare \RQoneSetups{} setups on them, with \RQoneDocuments{} and \RQoneHTwoDropRuleDocuments{} scorable PDFs, at \BudgetMain{} tokens."
    Replace: "We compare \RQoneSetups{} setups on these two sets (\RQoneDocuments{} and \RQoneHTwoDropRuleDocuments{} scorable PDFs) at a budget of \BudgetMain{} tokens."
A3. Find: "Smaller chunks tended to retrieve more, on tuning data (descriptive) and on the second held-out set (pre-registered), but the effect fades as the budget grows and is no longer clear at \BudgetHigh{} tokens."
    Replace: "Smaller chunks tended to retrieve more, both on tuning data (descriptive) and on the second held-out set (pre-registered), but the effect faded as the budget grew and was no longer clear at \BudgetHigh{} tokens."
A4. Find: "Post hoc, fixing the number of chunks reverses the ranking on tuning data, and LangChain's default chunk size lost recall against a tuned size."
    Replace: "In post hoc analyses, fixing the number of chunks instead of the budget reversed this ranking on tuning data, and LangChain's default chunk size lost recall against a tuned size."
A5. Find: "Our released tool, tested post hoc, reads the text layer directly but switches to a parser with optical character recognition if any page has none."
    Replace: "Our released tool, also tested post hoc, reads a PDF's text layer directly but switches to a parser with optical character recognition (OCR) if any page has no text layer."
    Check: abstract stays 150-250 words and has no symbols beyond plain words and numbers.

## I. Introduction (intro.tex)
I1. Find: "Whoever builds such a system has to pick a parser, a chunker and a chunk size."
    Replace: "Anyone who builds such a pipeline must choose a parser, a chunker and a chunk size."
I2. Find: "As documents differ, a natural idea is per-document selection, that is, choosing the setup for each document separately."
    Replace: "Because documents differ in layout and structure, a natural idea is per-document selection: choosing the setup for each document separately."
I3. Find: "Two papers are the starting point of this study."  Replace: "This study starts from two papers."
I4. Find: "Before building a selection method, we ask what there is to gain over one fixed setup."
    Replace: "Before building a selection method, we measure how much it could gain over one fixed setup."
I5. Find: "kept two held-out sets sealed, which means that no score for a set existed before its planned scoring."
    Replace: "kept two held-out sets sealed: no score for either set existed before its planned scoring."
I6. Find: "mostly from sources known from tuning, and had three earlier exposures (Section~\ref{sec:prereg})."
    Replace: "mostly from sources also used for tuning, and was exposed three times before it was scored (Section~\ref{sec:prereg})."
I7. Find: "Held-out set~2 has \RQoneHTwoDropRuleDocuments{}, from a source the study had never used."
    Replace: "Held-out set~2 has \RQoneHTwoDropRuleDocuments{} scorable documents from a source the study had not used before."
I8. Replace the whole paragraph that starts "In place of a real selection method, we test an oracle." (keep its % ledger line) with:
    "In place of a real selection method, we test an oracle. For each document, it picks the setup that scores best on one half of the document's questions and is scored on the other half. This gives it an advantage that a real selection method lacks: it sees the document's own questions. It is still not an upper bound, because it learns from only a few questions per document, so its pick can be poor, and a method with better signals might gain more (Section~\ref{sec:stats})."
I9. Find: "By default it parses every PDF with Docling. In its fast mode, the only one we tested on unseen PDFs, it uses the parser pdfplumber, but sends the whole PDF to Docling, with OCR, if any page has no text layer."
    Replace: "In its default mode it parses every PDF with Docling. In its fast mode, the only mode we tested on unseen PDFs, it parses with pdfplumber but sends the whole PDF to Docling with OCR if any page has no text layer."
I10. Find: "Their rules were written into dated specifications before the scores they apply to; the other parts are descriptive or post hoc, and we label them so."
    Replace: "Their rules were written into dated specifications before the scores they apply to existed. The other parts are descriptive or post hoc, and we label them as such."
I11. Find: "Small chunks tend to retrieve more, on tuning data (descriptive) and on held-out set~2 (pre-registered)."
    Replace: "Small chunks tend to retrieve more, both on tuning data (descriptive) and on held-out set~2 (pre-registered)."
I12. Find: "reverses the ranking (post hoc) (Sections~\ref{sec:rq2} and~\ref{sec:rq3})."
    Replace: "reverses the ranking (post hoc; Sections~\ref{sec:rq2} and~\ref{sec:rq3})."
I13. Find: "A record that can be checked."  Replace: "A verifiable record."

## R. Related work (related.tex)
R1. Find: "This study builds on two papers, and Table~\ref{tab:gap} shows where our questions start."
    Replace: "This study builds on two papers; Table~\ref{tab:gap} shows how our research questions follow from them."
R2. Find: "Singh~\cite{singh2026parser} crosses three parsers, three chunking strategies and five dense embedders, with BM25 as a sparse baseline, on four Indian regulatory documents."
    Replace: "Singh~\cite{singh2026parser} combines three parsers, three chunking strategies and five dense embedders in a factorial design, with BM25 as a sparse baseline, on four Indian regulatory documents."
R3. Table gap, first row: "Does a choice per document beat the best fixed setup" -> "Does per-document selection beat the best fixed setup".
R4. Table gap, second row: "Do such differences make a choice of parser and chunker per document pay off on other PDFs?" -> "Do such differences make per-document selection of parser and chunker worthwhile on other PDFs?"
R5. Find: "Qu et al.~\cite{qu2025semantic} reach a sober view of one popular idea: over three retrieval tasks, the gains from semantic chunking were not steady enough to pay for its computation."
    Replace: "Qu et al.~\cite{qu2025semantic} question one popular idea: over three retrieval tasks, the gains from semantic chunking were not consistent enough to justify its computational cost."
R6. Find: "Other work proposes new cutters."  Replace: "Other work proposes new chunking methods."
R7. Find: "see the largest differences between embedders, and suggest"  Replace: "find the largest differences between embedders and suggest"
R8. Find: "Whether this explains the differences between those studies is not something we test."
    Replace: "We do not test whether this explains the differences between those studies."
R9. Find: "We use its questions on text and tables and its unanswerable ones in RQ6."
    Replace: "In RQ6 we use its questions whose evidence is text or tables, and its unanswerable questions."
R10. Find: "evaluate a choice per document on two sealed held-out sets"  Replace: "evaluate per-document selection on two sealed held-out sets"
R11. Find: "We find no evidence of a gain from that choice in this design."  Replace: "We find no evidence of a gain from it in this design."

## M. Method (method.tex)
M1. Find: "This holds for RQ1 on both held-out sets and for the sign rule of RQ2 on held-out set~2."
    Replace: "This holds for RQ1 on both held-out sets and for the rule of RQ2 on held-out set~2 that every correlation between chunk size and recall is negative."
M2. Find: "This review had no recorded permission."
    Replace: "Our rules required a recorded permission for any access to held-out data, and none was recorded for this review."
M3. Find: "Later parts reuse the held-out sets, so only the first use of each is confirmatory (dates are those of the designs or reports)."
    Replace: "Later parts reuse the held-out sets, so only the first use of each set is confirmatory; the dates below are those of the designs or reports."
M4. Find: "The locked scores of both sets were analysed again from \DatePostHocAnalyses{} for other seeds, gain bounds and the two other budgets, and their chunk sizes were counted."
    Replace: "From \DatePostHocAnalyses{}, the locked scores of both sets were analyzed again, with other random seeds, for gain bounds and at the two other budgets, and their chunk sizes were counted."
M5. Terms, held-out item. Find: "sealed documents, from sources mostly known from tuning and from a source new to the study."
    Replace: "sealed documents, the first mostly from sources also used for tuning, the second from a source new to the study."
M6. Find: "The check stopped after its first batch, against its own rule for expanding it."
    Replace: "The check stopped after its first batch, contrary to its own rule for extending it."
M7. Find: "keeps a page when at least a share of \GoldDropThreshold{} of the words of every uncertain piece of box text is found, and a query when all its evidence pages are kept."
    Replace: "keeps a page when, for every uncertain piece of box text, at least a share of \GoldDropThreshold{} of its words is found, and it keeps a query when all its evidence pages are kept."
M8. Find: "It defines gold on held-out set~2 only, no document of that set was in either sheet, and the certain-only gold, which does not use it, gives the same RQ1 decision"
    Replace: "It defines gold on held-out set~2 only; no document of that set was in either sheet; and the certain-only gold, which does not use the threshold, gives the same RQ1 decision"
M9. Find: "Every setup thus shows the reader the same amount of text, and setups are compared on what they retrieve, not on how much."
    Replace: "Every setup thus reads up to the same number of tokens, and setups are compared on what they retrieve, not on how much. (In RQ6, a PDF without a text layer gives the baseline an empty context; Section~\ref{sec:rq6method}.)"
M10. Find: "Cost is therefore reported apart, as index tokens and chunk count"  Replace: "Cost is therefore reported separately, as index tokens and chunk count"
M11. Find: "GO would mean that a method for per-document selection is worth building; after NO-GO, the fixed setup is the recommendation."
    Replace: "GO would mean that a per-document selection method is worth building; after NO-GO, the rule recommends the fixed setup."
M12. Find: "It says how small a true gain the design would be likely to detect."
    Replace: "It indicates the smallest true gain that the design would be likely to detect."
M13. Find: "the starting size of our first specification, \RQfiveBStartSize{} tokens, stands in."
    Replace: "the starting size of our first specification, \RQfiveBStartSize{} tokens, serves as the default."
M14. Find: "We called Gemini~3.5 Flash-Lite as gemini-3.5-flash-lite and Claude Haiku~5.5~\cite{haiku} as claude-haiku-5-5."
    Replace: "We called Gemini~3.5 Flash-Lite under the name gemini-3.5-flash-lite and Claude Haiku~5.5~\cite{haiku} under claude-haiku-5-5."
M15. Find: "Three further setups use the tool's parser with the best size of the next chunker families on tuning (\RQsixTopSetups{}); they are descriptive."
    Replace: "Three further setups pair the tool's parser with the best tuning size of three other chunker families (\RQsixTopSetups{}); they are descriptive."
    Check: confirm in the RQ6 design note that these are three other families; if not, STOP this item.
M16. Find: "with $k$ of \TopKSmall{} or \TopKLarge{}"  Replace: "with $k \in \{\TopKSmall{}, \TopKLarge{}\}$"
