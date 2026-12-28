# 04a — Notes from the small web: independent testers on oracles, sequences and undo

Scouted 28 Dec 2026. Brief: use the IndieWeb / "secret web" neighbourhood to find rare sources on evaluating agents. The productive vein was not AI blogs but the independent software-testing community, whose pre-LLM practice speaks directly to long-running agents.

## 1. Search path

Read Gwern's [Internet Search Tips](https://gwern.net/search) and Benjamin Hollon's [A Secret Web](https://blog.clew.se/posts/secret-web/) (2025-05-04), then:

- **Rings and blogrolls.** Fetched [blogroll.org](https://blogroll.org/) (1,309 blogs), [Hollon's blogroll](https://benjaminhollon.com/blogroll/), the [IndieWeb Webring directory](https://xn--sr8hvo.ws/directory) (~400 sites), [Fediring](https://fediring.net/) and [ooh.directory](https://ooh.directory/). Descriptions sampled were personal/life blogs; I did not crawl all ~400 ring sites.
- **Independent engines.** Clew was behind an Anubis proof-of-work wall; Mojeek returned HTTP 403; Stract 404; Lieu timed out; Mwmbl a JavaScript shell; searchmysite 403; Wiby worked but returned classic-web hardware pages; greppr redirected to AxioSearch. **Marginalia** was the only engine yielding non-mainstream relevant results. Its new UI is JavaScript-only; `old-search.marginalia.nu` served a "Wait For A Moment" interstitial, after which a cookie plus its signed link worked.
- **What paid off.** Modern queries ("LLM evals", "AI agents in production") returned 2025–26 vendor posts and the usual names. Older testing vocabulary did the work: "oracle problem software testing" surfaced `kaner.com` and `blog.regehr.org`; "metamorphic testing" surfaced `hillelwayne.com`; "test oracle automation" surfaced `kaner.com` again. Kaner's links to two PDFs now 404; both were readable from the Internet Archive. Shadow-mode searches surfaced practitioners such as [Neal Lathia (2020)](https://nlathia.github.io/2020/07/Shadow-mode-deployments.html), not needed below.

## 2. Sources read

**1. Cem Kaner, "An Overview of High Volume Automated Testing" (2013-01-14).** https://kaner.com/?p=278 — testing professor's blog, via Marginalia. His *long-sequence regression testing*: "start by running the regression tests against the current build. From that set, pick only tests that the program passes. Run these in random order until the program fails… The bugs we found came from running the tests in a long series." Examples: a test passing alone failing on its 30th repetition; a memory leak that corrupted state only after a long random command sequence. Between-test diagnostics "changed the state of the system… running too many diagnostics would change the state too much". He adds that most such work happened in industry and never entered the academic literature.
*Why it matters:* agent evals build "a fresh world for every trial" (README). That hides failures that exist only across a session: context accumulation, stale caches, leaked side effects, budget or permission drift.

**2. Elaine J. Weyuker, "On Testing Nontestable Programs" (NYU CS Technical Report 025, October 1980)** — [archive PDF](https://web.archive.org/web/2020id_/http://www.testingeducation.org/BBST/foundations/Weyuker_ontestingnontestable.pdf); and **Douglas Hoffman, "A Taxonomy for Test Oracles" (Quality Week, 1998)** — [archive PDF](https://web.archive.org/web/2019id_/http://www.softwarequalitymethods.com/Papers/OracleTax.pdf). Both reached from [Kaner's 2012 oracle post](https://kaner.com/?p=190); original links are dead. Weyuker: "it is unusual for such an oracle to be pragmatically attainable or even to exist"; testing proceeds with *partial oracles* — "the tester is able to state with assurance that a result is incorrect without actually knowing the correct answer." Her fallback: "write another program based on an independent algorithm and compare the results." Hoffman classifies oracles as True, Stochastic, Heuristic, Sampling and Consistent, and notes "the less the SUT has in common with the Oracle, the more confidence", since shared components "may inject errors that effect both the SUT and Oracle the same way."
*Why it matters:* every check is a partial oracle. Name its class (a previous run is only a *Consistent* oracle; a same-family judge only a *Heuristic* one) and measure judge independence: a panel of same-family judges shares blind spots. (The report cover OCR reads "OCTOBER 198"; the year 1980 is Kaner's citation.)

**3. John Regehr, "Software Testing Using Function/Inverse Pairs" (2012-05-17).** https://blog.regehr.org/archives/708 — personal blog of a Utah CS professor, surfaced in the Marginalia oracle search. When a system has f and f⁻¹, check f⁻¹(f(x)) = x. But a round trip may hold only on *canonical* forms: "The question is whether or not f or f⁻¹ is prepared to accept inputs in non-canonical forms. This problem can usually be solved by running a second cycle through the system… If the second and third versions of the program differ, a bug has been found." Pairs listed include checkpoint/restore, encode/decode, encrypt/decrypt, compress/decompress, save/load.
*Why it matters:* synthesis §4 makes mistakes cheap to correct (editable verdicts, undo). Regehr supplies the test for the undo: apply action, apply inverse, compare with the pre-action snapshot *modulo declared canonicalisation*; then do a second cycle and require a fixpoint. Residual rows, counters, audit entries or notifications are side effects outcome checks miss.

**4. Hillel Wayne, "Cross-Branch Testing" (2021-06-28; newsletter Dec 2020).** https://www.hillelwayne.com/post/cross-branch-testing/ — independent consultant, via Marginalia. For "rho problems" — output "isn't obviously inferable from the input", lacks invertibility or commutativity, and a bug "affects only a small subset of possible inputs" — he proposes generative differential testing: assert the old branch and the refactor agree on generated inputs. He links David R. MacIver's reply, ["Reducing Weird Tests" (2020-12-28)](https://drmaciver.com/notebook/2020/12/reducing-weird-tests/), showing that for hash-like failure conditions "90% of interesting test cases are locally minimal", so shrinkers stall; enumerating small inputs did as well in his simulation.
*Why it matters:* when changing a prompt, harness or model, generated differential runs against the previous version are an oracle when no absolute one exists. But report the disagreement *rate* and smallest enumerated case; do not sell a shrunk trace as a root cause.

## 3. One concrete, testable idea: sequence ("soak") trials

Add an opt-in `ae.soak(tasks, length=10, trials=5, seed=0)` that breaks the fresh-world assumption in one controlled place:

1. Prefilter to tasks the agent passes alone (existing checks; no new metrics).
2. Each trial builds **one** world and one agent instance, then runs `length` tasks in a seeded random order inside one session, recording the normal span tree with task boundaries. Snapshot the world before each task; grade each task against its snapshot, never the live mutated world.
3. Report `sequence_failure_rate` (share of standalone-passing tasks that now fail), the distribution of first-failure index, and a paired fresh-vs-sequenced comparison per task.
4. Attribution: re-run the failing task on its recorded pre-task snapshot versus a fresh world. Failing on the snapshot but passing fresh = accumulated state; passing on the snapshot = order or interference effect.
5. `length=1` reduces to today's single-task trial, so the simple case stays simple.

Testable without model calls: add a deliberately leaky mutant (e.g. caches a memo verdict across tasks) and require `soak` to catch it while fresh-world runs pass. No mainstream agent-eval paper or framework in the synthesis names this; my guess is most suites never exercise it.

## 4. What I could not verify or reach

- Clew, Mojeek, Stract, Lieu, searchmysite and Mwmbl could not be queried (above); sampled rings/blogrolls and Wiby gave no relevant evaluation material.
- Marginalia is current-biased; the yield required old vocabulary. I saved result pages but did not test ranking reproducibility.
- Kaner's HVAT post is practitioner testimony (1990s telecom firmware), not a controlled study; I did not read the linked Mentsville paper.
- Weyuker and Hoffman were read from Internet Archive scans (abstract and cited passages for Weyuker), not the original hosts.
- A 2025 practitioner post ([svana.name](https://svana.name/2025/01/the-art-of-testing-llm-powered-apps/)) was fetched but mostly restates the synthesis.
