# 04b — Old test-adequacy and conformance literature: what "sufficient" meant before agents

Scouted 28 Dec 2026. Method: [Gwern, *Internet Search Tips*](https://gwern.net/search); [Hollon, *A Secret Web*](https://blog.clew.se/posts/secret-web/) (2025-05-04).

## 1. Search path

- **Jargon-switching worked.** "Test data adequacy criterion", "antidecomposition", "coupling effect" and "conformance testing inconclusive verdict" reached primary PDFs; modern phrasings reached only 2024–26 surveys.
- **Course pages were the compilation volumes.** Weyuker 1986 (UCI ICS-221), DeMillo et al. 1978 (Saarland), Knight & Leveson 1986 (Rutgers) and Bauer et al. 2011 (Waterloo CS-745) sat on university reading lists, so paywalled versions were never needed; Internet Archive also has a 1984 Courant printing of Weyuker ([`axiomatizingsoft00weyu`](https://archive.org/details/axiomatizingsoft00weyu)).
- **Engines and links.** Mojeek (403), Stract (404), Marginalia (only SWEBOK hits) and scholar.archive.org (verification wall) failed. An old-terms web search worked, then citations were followed sideways: Zhu, Hall & May's 1997 survey → Weyuker; her axioms 7–8 → Rosenblum 1997; "independently developed versions" → Knight & Leveson; "inconclusive verdict" → ITU-T X.290.
- **Reading.** Weyuker 1986 and DeMillo 1978 are image-only scans; OCR'd locally, key sentences checked against the same PDFs' search index.

## 2. Sources read

### 1. Weyuker (1986): adequacy does not compose

**Elaine J. Weyuker, "Axiomatizing Software Test Data Adequacy", *IEEE TSE* SE-12(12):1128–1138** — [PDF](https://www.ics.uci.edu/~redmiles/ics221-FQ03/papers/Wey86.pdf). A test data adequacy criterion is "a set of rules used to determine whether or not sufficient testing has been performed." She gives eight axioms, finding "only two ... satisfy all of the axioms":

> **Axiom 7 (Antidecomposition):** "...there exists a program P and component Q such that T is adequate for P ... and T' is not adequate for Q." (T' = values reaching Q)
> **Axiom 8 (Anticomposition):** "...there exist programs P and Q such that T is adequate for P and P(T) is adequate for Q, but T is not adequate for P;Q."

*Why it matters.* agenticevals' "a single agent is a swarm of one" assumes one criterion works at every level; Weyuker shows adequacy does not transfer across a component boundary in either direction. [Rosenblum (1997)](https://people.cs.gmu.edu/~dsr/Publications/uci-ics-97-34.pdf) calls the axioms existential and defines graded unit and integration criteria, C-adequate-for-Π and C-adequate-on-M, that do not imply each other. Whole-run checks and `each(role, check)` are different criteria; report where they disagree.

### 2. DeMillo, Lipton & Sayward (1978): mutation adequacy is a fault-model bet

**"Hints on Test Data Selection: Help for the Practicing Programmer", *IEEE Computer* 11(4):34–41** — [PDF](https://www.st.cs.uni-saarland.de/edu/recommendation-systems/papers/Hints_on_Test_Data_Selection-1.pdf). "The coupling effect: Test data that distinguishes all programs differing from a correct one by only simple errors is so sensitive that it also implicitly distinguishes more complex errors." But "there is ... no hope of 'proving' the coupling effect; it is an empirical principle." Offutt (1992, [PDF](http://selab.netlab.uky.edu/homepage/p5-offutt.pdf)) later found test sets killing all first-order mutants of three FORTRAN programs also killed nearly all second- and third-order mutants.

*Why it matters.* `audit(tasks, mutants)` is mutation testing of agent tasks; "all 25 caught" is adequacy relative to a single-slip fault model (skip a read, drop a verify, duplicate a call). Single-slip adequacy covered combinations for code; for agent runs, real team failures are two-step interactions (a flag made and retracted, a claim without the call, evidence accepted unread). Test coupling on agent mutants; do not inherit it.

### 3. Knight & Leveson (1986): independent versions, dependent failures

**John C. Knight and Nancy G. Leveson, "An Experimental Evaluation of the Assumption of Independence in Multiversion Programming", *IEEE TSE* SE-12(1):96–109** — [PDF](https://people.cs.rutgers.edu/~uli/cs673/papers/EvaluationMultiVersionProgramming86.pdf). 27 versions written independently from one specification at two universities, run on 1,000,000 tests: all reliable (over 99% success), yet 1,255 had more than one failure where independence predicts far fewer (z = 100.51), rejecting independence at 99% confidence. "All [common faults] were found to involve versions from both schools" and were conceptual — comparing cosines of angles instead of angles; omitting the 180° collinear case: "One version failed 231 times because of this fault and a second only 37 times. However, whenever the second of the two failed, the first did also."

*Why it matters.* `llm=[a, b]` is N-version voting. A panel reports only disagreement; the danger is *unanimous* error from a shared wrong belief. `calibrate` on a panel should report common-mode error — P(all judges pass | run wrong) vs the product of individual rates — and list runs every judge passes wrongly. Model families are no guarantee either: shared faults crossed two universities.

### 4. ITU-T X.290 (1995) and X.Sup5 (2008): a published verdict algebra

**ITU-T Rec. X.290 (04/95), "OSI conformance testing methodology and framework — General concepts"** ([PDF](https://www.itu.int/rec/dologin_pub.asp?id=T-REC-X.290-199504-I!!PDF-E&lang=e&type=items)); **X-series Supplement 5 (09/2008)** ([PDF](https://www.itu.int/rec/dologin_pub.asp?id=T-REC-X.Sup5-200809-I!!PDF-E&lang=e&type=items)). Verdicts are "pass", "fail" or "inconclusive" (3.3.124); inconclusive is when "neither a pass nor a fail verdict can be given" (6.5.1.3); each case serves a *test purpose*. X.Sup5 §6.6 gives the law for "an n-level hierarchy of testers": verdicts are ordered "none < pass < inconc < fail" and combined by least upper bound, v = lub{v0, …, vn} — fail dominates, inconclusive absorbs pass.

*Why it matters.* agenticevals' verdict set, thirty years earlier, plus two norms: verdicts are relative to a declared purpose, and nested verdicts compose by a defined algebra. `each()` across teams is verdict composition; the law (order-independent, fail-dominating, undecided-never-pass) can be unit-tested. [Bauer, Leucker & Schallhart (2011)](https://cs.uwaterloo.ca/~bbonakda/teaching/CS745/papers/RV.pdf) add the prefix view: on a finite trace a property is ⊤ only if every continuation satisfies it, ⊥ if none does, ? otherwise. `never` rules are bad-prefix properties: fail when the offending span arrives; no finite run can confirm them.

## 3. One concrete, testable idea: `ae.adequacy(tasks, mutants)`

Two model-free additions to `audit`:

1. **Kill matrix with level attribution.** For each mutant × task record which check killed it (per-role `each(...)`, whole-run rule, outcome / `no_side_effects`). Report mutants only a whole-run check kills while every per-role check passes (antidecomposition gap), tasks where whole-run checks pass but a per-role check fails (anticomposition gap), and checks that uniquely kill nothing.
2. **Second-order (coupled) mutants.** Compose pairs of existing mutants as wrapper operators, including across roles (skip a required read × duplicate a refund), from a seeded sample or all pairs; count pairs that cancel to the correct world as equivalent. Report the share of non-equivalent composed mutants the unchanged suite catches, beside the first-order score.

Prediction: if coupling transfers, the second-order score is near the first-order score (Offutt: "the 2-order mutation scores are surprisingly high"); if not, "all 25 caught" is conditional on one-slip faults. It runs on the existing 25 mutants with no model calls.

## 4. What I could not verify or reach

- Mojeek (403), Stract (404), Marginalia (no usable academic hits), scholar.archive.org (verification wall); CiteSeerX not tried.
- Publisher versions are paywalled; I read course-hosted copies. Weyuker and DeMillo quotes come from OCR of image-only scans; the DeMillo coupling sentence was cross-checked against the search index of the same file. Bauer's copy is a course PDF with placeholder page numbers.
- Knight & Leveson caution their conclusion is "conditional on the application that we used" (one radar-tracking problem); Offutt covers three FORTRAN programs.
- Rosenblum 1997 and Baresi & Young 2001 ([*Test Oracles*](http://ix.cs.uoregon.edu/~michal/pubs/oracles.pdf)) were skimmed, not fully read; the latter is unused above.
- I did not search modern agent-eval papers for prior citations of these sources, nor implement `ae.adequacy`; the design is my proposal.
