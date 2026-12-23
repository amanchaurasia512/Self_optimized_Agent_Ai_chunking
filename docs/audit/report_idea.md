# Reading test: what is the paper's main idea?

Paper: paper_ieee at commit 7865553, built in a scratch copy (26 pages, no warnings). Date: 23 Dec 2026.

**How far to trust this:** I am not a true first-time reader. I edited this paper in this session and wrote the intended message into docs/STATUS.md
myself, so I knew it before I started. I kept to the allowed text (title, abstract, Introduction, first sentence of each paragraph in
Sections III to VI, Conclusion) and wrote part 1 before opening docs/STATUS.md for this task. Still, part 1 (a) is probably closer to the intended message than a
stranger's reading would be. Part 1 (d) is the more useful part, because each point there can be checked in the text.

## 1. Written before opening STATUS (15:39)

### (a) Main message
When every setup may read the same number of tokens, choosing the parser and chunker separately for each PDF showed no gain over one fixed setup on two sealed
held-out sets, although the test could have missed a small gain. Smaller chunks usually retrieve more at a fixed token budget, but the effect fades by
2,000 tokens and reverses when the number of chunks is fixed instead. For better answers, the clearest gain came from noticing pages without a text layer and
sending those PDFs to a parser with OCR.

### (b) Contributions as understood
1. A pre-registered test of per-document selection with an oracle, on two held-out sets. The answer is "no evidence of a gain".
2. A comparison of chunk sizes at a fixed token budget, and a demonstration that the choice of measure can reverse the ranking.
3. A comparison of defaults with tuned settings: LangChain's default chunk size loses recall; parser settings make no detectable difference.
4. A released tool that decides only the parser, tested in one of its two modes.
5. A record in which numbers, deviations and reuse of data can be checked.

### (c) What a practitioner should do
1. Use one setup for all PDFs instead of building a per-document selector.
2. Look for pages without a text layer first, and send those PDFs to a parser with OCR.
3. Not trust a library's default chunk size; compare it with the token budget in use, and prefer smaller chunks when the budget is small.
4. Compare chunk sizes at the same number of tokens, not the same number of chunks.
5. Not expect better retrieval to give better answers automatically.

### (d) Unclear or seemingly contradictory
1. **Title and opening do not match.** The title promises "what matters: size, budget, and parser". The abstract and Introduction ask another question first:
   whether per-document selection helps. No sentence in the abstract or Conclusion joins the two, such as "selection does not matter much, these three do".
2. **Which fixed setup?** The abstract advises "one fixed setup" but does not name it or say that it uses small chunks. "One small-chunk setup" appears
   only in the last paragraph of RQ1, and the name D/LC-256 only in Results.
3. **"Fixed setup" has two meanings.** The oracle is compared with the best single setup of the scored set, which is known only afterwards. The setup a reader could really
   use is the one chosen on tuning data. The abstract and Conclusion do not separate them.
4. **"Parser" matters, yet parser settings do not.** The title names the parser; contribution 3 says parser settings show no detectable gain. What matters is
   whether the parser can read the page at all, but no opening sentence says so directly.
5. **The tested tool is not the default tool.** The abstract describes "our released tool" by its fast mode. The Introduction says that the default mode is another one
   and that only the fast mode was tested. A user who installs the tool gets the untested mode unless they change it.
6. **"Up to the same number of tokens" and "the baseline reads fewer tokens".** The first is the rule of the whole paper, the second opens a paragraph in RQ6. The reason
   (empty contexts) follows at once, but a skimming reader stops there.
7. **Chunk size helps retrieval, but perhaps not answers.** The Discussion says that F1 did not follow on PDFs with text on every page. The abstract does not
   say this, so its advice on chunk size sounds as if it improved answers.
8. **"In every case" and "not the same in every corpus".** Both open paragraphs in RQ2. They concern different sets (tuning; held-out set 2), which is easy to miss.
9. **Sealed, but exposed.** The Introduction says in two neighboring sentences that the sets were sealed and that set 1 was "exposed in three ways". The definition (no score
   existed) resolves it, but it reads like a contradiction.
10. **17 or 31 documents.** Held-out set 1 has 17 scorable documents in the Introduction and 31 sealed ones in Method. The skeleton does not explain the difference.
11. **Terms used before they are explained.** "Primary gold" in the contributions; "NO-GO" and "sign rule" in the Conclusion for a reader who skipped Method.
12. **The Conclusion lists six results but has no overall message** and no practical advice. The abstract ends with advice, the Conclusion with the release.

## 2. Written after opening STATUS (15:39)

**Which decision:** D-12 in docs/STATUS.md is the rule that counts up to ten are words. The intended main message is **D-14**, because D-12 was already in use when it was
recorded (T-36). The comparison is with D-14:

> "Under an equal token budget, choosing the parser and chunker per document did not beat one fixed small-chunk setup on two sealed held-out sets; what matters is chunk size
> relative to the token budget, and detecting pages without a text layer, which is where the released tool gains most."

### What matches
- Equal token budget as the condition of the comparison.
- No gain from per-document selection, on two sealed held-out sets.
- Pages without a text layer as the place where the tool gains most.

### What is missing or weaker in my reading
| D-14 says | My (a) says | Sentences that caused it |
|---|---|---|
| "one fixed **small-chunk** setup" | "one fixed setup" | main.tex:32 "recommends the fixed setup" and main.tex:39-40 "we suggest one fixed setup"; conclusion.tex:4-7 "the best single setup". Only results_rq1.tex:136 says "small-chunk setup". |
| "**what matters is** ..." as the second half of one message | three findings side by side | No sentence in the abstract, Introduction or Conclusion makes this link. The title does, but the text does not repeat it. conclusion.tex:4 asks what is lost with one fixed setup and then lists six results. |
| chunk size "**relative to the token budget**" | "smaller chunks usually retrieve more", fading by 2,000 tokens | main.tex:32-34 and conclusion.tex:14-17 give a direction and budgets, not a relation. Only main.tex:40, "a chunk size checked against the token budget", comes close. |

### What my reading added
| Addition | Sentences that caused it |
|---|---|
| The test could have missed a small gain | Discussion, first sentence of "How large a missed gain could be"; Introduction, "It is still not an upper bound" |
| The size effect fades by 2,000 tokens | main.tex:33-34; intro.tex:71 |
| The ranking reverses with a fixed number of chunks | main.tex:34-35; first sentences of RQ3; Conclusion, RQ3 |
| The gain from pages without text is a gain in *answers* | main.tex:38-39, "higher answer F1 ... the F1 gains came mainly from PDFs with such pages" |

The first two are limits, not new messages. D-14 does not state them, so D-14 is stronger than the paper in two places:
- It says that "choosing the parser and chunker per document" did not win. The paper tested an oracle, not a real selection method.
- It says that chunk size "matters" without a limit. The paper reports no clear effect at 2,000 tokens, and no detectable F1 gain on PDFs with text on every page.

### Conclusion of the test
The message mostly comes through: all three parts of D-14 can be found. What a skimming reader misses is the **link** between them and the word **small-chunk**.

Suggestions, for the author to decide (nothing was changed):
1. Say "one fixed small-chunk setup" in the abstract and the Conclusion. In the abstract this adds one word, and it is already at 250.
2. Open or close the Conclusion with one sentence that joins the parts, for example: "Under an equal token budget, a per-document oracle did not beat one fixed setup; what made a
   difference in our tests was chunk size, at the smaller budgets, and the detection of pages without a text layer."
3. Say in the abstract that only the tool's fast mode was tested, not its default.

For an unbiased result, repeat this test in a new session, or with a person who has not seen the paper.
