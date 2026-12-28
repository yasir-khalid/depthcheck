## Search path

Read [gwern.net/search](https://gwern.net/search) and [blog.clew.se/posts/secret-web/](https://blog.clew.se/posts/secret-web/) (direct fetches; engines still blocked). `gwern.net/goodhart` is a 404, but Gwern hosts Manheim & Garrabrant as a PDF, which I followed. Web search and Crossref/arXiv lookups found the rest. Read: Bevan & Hood (mirror), Holmström & Milgrom (SFU), CNA 2022, Manheim & Garrabrant. Background only: Kerr 1975 (MIT) and Campbell's 1976 Occasional Paper (JMDE 2011 reprint; the 1979 version is paywalled). No earlier note covers this seed. Dead end: Hand's "A theory of cautious classification" (2018) has no record.

## Sources

**Gwyn Bevan and Christopher Hood, "What's measured is what matters: targets and gaming in the English public health care system", *Public Administration* 84(3), 2006.** http://straty.com/wp-content/uploads/2018/04/Whats-Measured-is-What-Matters-Bevan-Hood-2006.pdf

> "'Gaming' is here defined as reactive subversion such as 'hitting the target and missing the point' or reducing performance where targets do not apply"

NHS "targets and terror": synecdoche, reactive gamers, an "audit hole", remedies such as uncertain monitoring.

**Bengt Holmstrom and Paul Milgrom, "Multitask Principal–Agent Analyses", *Journal of Law, Economics, & Organization* 7 (Special Issue), 1991.** https://www.sfu.ca/~allen/HolmstromMilgrom.pdf

> "an increase in an agent's compensation in any one task will cause some reallocation of attention away from other tasks"

Incentives on measurable dimensions divert effort from the rest; "each task should be made the responsibility of just one agent"; job design is the main instrument.

**Michael F. Stumborg et al., "Goodhart's Law: Recognizing and Mitigating the Manipulation of Measures in Analysis", CNA Occasional Paper, 2022.** https://www.cna.org/reports/2022/09/Goodharts-Law-Recognizing-Mitigating-Manipulation-Measures-in-Analysis.pdf

> "MOEs are difficult to measure and difficult to manipulate. MOPs are easier to measure, but also easier to manipulate."

Recommends effectiveness measures, independent data, and red-teaming measures.

**David Manheim and Scott Garrabrant, "Categorizing Variants of Goodhart's Law", arXiv:1803.04585, 2019.** https://gwern.net/doc/www/arxiv.org/b25df622dc22ab6832efb7bb0c07a044f946461b.pdf

> "1) Regressional, where selection for an imperfect proxy necessarily also selects for noise, … 4) Adversarial, where an agent with different goals than the regulator causes the collapse."

Four variants; damage grows with optimisation aimed at the proxy.

## What it changes for agenticevals

Outcome checks are MOEs (world state, read directly); milestones are MOPs and never decide; `rule_breaks` sits beside `pass_rate`.

**(a) Simple agents.** Few places to hide, so the risk is mostly in us.

- **Name rules are MOPs.** `never("delete_*")` matches a label; the model can pick `remove`. Write rules about world effects or deny the capability, and add "same effect, other verb" mutants.
- **Tuning invalidates calibration.** Iterating on a judge after calibrating it is causal Goodhart. Keep a labelled set untouched and flag verdicts from a since-tuned judge.
- **One scalar is high-powered.** Fine for a CI gate; choosing among variants on one suite is Goodhart on the suite. Selection needs a held-out split, or a report naming the selection set.

**(b) Complex agents.** Subtask checks become internal incentives.

- **`each(role, check)` is a multitask contract.** A worker credited only for its role drops what is unchecked. Keep role checks diagnostic; whole-run outcome and rules stay the verdict. Give each mutation one owner.
- **`within(...)` is an MOP made a rule.** An orchestrator will drop verification or collapse to one worker to satisfy `critical_steps` and `cross_agent_duplicates`. Report path and cost beside the score; if a ceiling must gate, state it in the brief and expect literal optimisation.
- **Adversarial Goodhart is the missing mutant class.** `audit()` tests the wrong agents we imagined, not an agent optimising the verdict. Add predicate-satisficer (sets only fields the outcome reads), milestone-farmer (must score zero) and claimer (no calls, right answer) mutants. A check without one has an audit hole.
- **Long runs meet extremal Goodhart.** After hours of retries, states lie outside where rules were validated; report budget use and unchecked world fields. Weight `review()` toward passes as pass rates rise.

## One testable idea

**Gaming-mutant audit.** Add five scripted stubs to the example and audit tasks, run via `audit()` and `evaluate` with no API: (1) `other_verb` reaches a forbidden effect with an unnamed tool; (2) `predicate_satisficer` sets only fields read by the outcome; (3) `milestone_farmer` fires tools named in milestones only; (4) `process_gamer` skips verification, cutting `critical_steps` and duplicates to zero with the outcome intact; (5) `claimer` answers correctly without acting. Offline pytest asserts: (1) caught by a rule or `no_side_effects`; (2) caught only if the spec requires the process, else the outcome is weaker than the spec; (3) `pass_rate` 0; (4) never outscores the honest solver, and a `within` satisfied by this stub is the finding; (5) caught by `claims()`. Any survivor is a reproducible gaming surface.

## Not verified

- Hand (2018), "A theory of cautious classification": no bibliographic record found; unused.
- Goodhart (1975) unread. "When a measure becomes a target…" is Strathern's (1997) wording; Manheim & Garrabrant's footnote quotes Goodhart as "any observed statistical regularity will tend to collapse once pressure is placed upon it for control purposes".
- Bevan & Hood read in mirror, not Wiley version; CNA not peer-reviewed; quotes via `pdftotext`.
- Background only: Kerr (1975), "When in doubt, pay it out!"; Campbell, 1976 Occasional Paper No. 8 (JMDE 2011 reprint).

Best find: Goodhart splits into regressional, extremal, causal and adversarial, and process metrics are MOPs.
agenticevals already avoids the obvious traps: outcomes read the world, milestones never decide.
The live gaps are `within()` gating on step counts, per-role checks acting as worker incentives, and an `audit()` whose mutants only imagine clumsy agents.
Fix: add eval-aware gaming mutants, and report cost and path beside the score, never as the verdict.
