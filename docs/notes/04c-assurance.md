# Assurance cases and autonomous systems: what a claim must carry

Research notes, 28 December 2026. Scout C. Long reports were read in the sections cited, not cover to cover; the 2006 fallacies paper was read in full.

## 1. Search path

- Used [gwern.net/search](https://gwern.net/search) and [A Secret Web](https://blog.clew.se/posts/secret-web/): exact-title and author queries, jargon switching ("assurance case", "defeater", "overarching properties"), reverse citation, direct NTRS/SCSC/SRI/York PDFs.
- Independent search engines failed here (see §4); no blogroll or webring hit was useful. The link graph that worked was reference lists.
- York's [AMLAS v1.1](https://york.ac.uk/media/assuring-autonomy/documents/AMLASv1.1.pdf) (2021) and [SACE v1.1](https://york.ac.uk/media/assuring-autonomy/documents/guidancedocuments/SACE_v1_1.pdf) (July 2026) were a bridge: their references and SCSC-153B's appendices pointed to older material.
- A search for "Overarching Properties" threw up an anomalous hit, [*A Primer on Argument Assessment*](https://ntrs.nasa.gov/citations/20210022807) (neither agents nor autonomy). Following it and its reference [3] led to the fallacy taxonomy and SPRY/iTest. PDFs were downloaded and text-extracted locally.

## 2. Sources fetched and read

**S1. C. Michael Holloway, *Understanding the Overarching Properties*, NASA/TM–2019–220292, July 2019.** <https://ntrs.nasa.gov/citations/20190029284>

> "Intent: The defined intended behavior is correct and complete with respect to the desired behavior. Correctness: The implementation is correct with respect to its defined intended behavior, under foreseeable operating conditions. Innocuity: Any part of the implementation that is not required by the defined intended behavior has no unacceptable impact."

The requisites are "a minimal set of necessary evidence" – intended behavior, failure conditions, safety assessment, operating conditions, implementation, assurance levels – and demonstration must be "commensurate with the DAL".

**Why it matters.** *Intent* grades the eval's own specification: does the outcome check capture the desired behaviour completely? *Correctness* is the outcome check under stated operating conditions. *Innocuity* covers what the agent does beyond the task: extras, side effects, false claims, unused capabilities. Most agent evals grade only Correctness; our first rules that "failed good runs for breaking limits nobody had stated" were Intent defects.

**S2. John Rushby, *The Interpretation and Evaluation of Assurance Cases*, SRI-CSL-15-01, July 2015.** <https://www.csl.sri.com/users/rushby/papers/sri-csl-15-1-assurance-cases.pdf>

> "we recommend that uncertainty should be restricted to evidential argument steps and that the reasoning (or interior) steps of an argument should be deductive."

> "in the same way that we look for hazards when exploring the safety of a design, so we can look for defeaters to the argument … (What we are referring to as 'defeaters' are generally called 'Assurance Deficits' in the GSN community.)"

**Why it matters.** A verdict is an argument with two kinds of step. Reasoning steps should be deductive, with no confidence weights hidden; uncertainty belongs only in evidential steps (judge verdicts, sampled trials, simulated worlds), which must carry their support – calibration, N, world validation. His review method: propose defeaters for each step and see if the argument resists – `audit`, with defeaters written before the mutants.

**S3. W. S. Greenwell, J. C. Knight, C. M. Holloway, J. J. Pease, "A Taxonomy of Fallacies in System Safety Arguments", 24th International System Safety Conference, 2006.** <https://ntrs.nasa.gov/citations/20060027794>

> "Fallacious composition occurs when an argument attempts to infer the properties of a system from those of its components without considering interactions between the components that might violate those properties …"

> "Oversimplification describes arguments that cite evidence obtained from models of system behavior but fail to show that the models correspond to the system in question."

> "Arguing from Ignorance … does not exhibit the fallacy if it cites as evidence a sufficiently-exhaustive search for counter-evidence that has turned up none."

It consolidates 33 fallacies in eight categories. Two reviewers of three public safety cases found 29 in the EUR RVSM case (16 "Using the Wrong Reasons"); on another case one found three, the other none.

**Why it matters.** It names the errors an eval report makes. "Every worker passed `each(role, check)`" does not establish the team claim – fallacious composition unless an interaction-level check exists. A world model standing in for the real task is oversimplification until the mapping is validated. "Five trials, no failures" argues from ignorance unless the search is bounded, and then yields an upper bound. The reviewer disagreement warns against uncalibrated audits of traces.

**S4. Safety Critical Systems Club, *Safety Assurance Objectives for Autonomous Systems*, SCSC-153B, January 2022.** <https://scsc.uk/SCSC-153B>

> "tailoring approaches are expected to change the degree of effort associated with, and the amount of evidence produced for, each objective. They are not expected to remove any objectives from consideration."

> "it is helpful to document techniques that could plausibly have provided additional confidence but were not employed, along with a justification for these decisions."

Objectives include ARC1-2 "Operational inputs inconsistent with training inputs are tolerated" and ARC1-5 "Incorrect computation outputs are tolerated".

**Why it matters.** No objective is dropped for low criticality; only the evidence bar falls. The document asks for a record of evidence you could have gathered and chose not to – making "what was not checked" a per-task field. ARC1-2/ARC1-5 are the autonomy analogue of fault twins: out-of-distribution inputs and wrong sub-agent outputs must be tested.


## 3. One concrete, testable idea: an assurance-deficit ledger in `audit`

Today `audit` starts from mutants a developer thought of. S2 and S3 invert the order: state the claim and its defeaters first, then make each mutant answer one.

A task could carry `defeaters=[...]` – propositions saying how its pass claim could hold while its checks are satisfied: "passes via a wrong intermediate that luck repairs"; "`each(worker)` passes while a cross-agent interaction breaks the claim"; "the judge approves without opening the span it cites"; "the world's state is not the real task's state"; "passes with a side effect outside the world object". For each, `audit` must either name the mutant caught by the check written for it, or record an **open deficit**. `Report` prints `verified: n, open deficits: m`, and the result reads "validated with m open deficits", never "validated".

Cheap to test on the existing 25 mutants and seven suites: write the defeaters for each top claim and see which have no mutant. Success is an open deficit that today appears only in README's Limits (`no_side_effects` sees only the world object; peers waiting look parallel). If none turns up, each check has gained a one-line justification – also a result.

## 4. What I could not verify or reach

- Marginalia (bot wall) and Mojeek (403) were unreachable; Clew, Wiby, Stract and Lieu were not tried. No claim here rests on an independent index.
- Sections only: Rushby (abstract, intro, §5.1–5.4, conclusions); Holloway 2019 (properties, requisites, constraints); SCSC-153B (intro, selected objectives, §8); the Primer (SPRY, iTest).
- Not fetched: the NASA report behind Rushby's (number unverified); the GSN Community Standard, so "assurance deficit" is quoted as Rushby reports it; DO-178C/ARP4754A; Greenwell et al.'s full fallacies document (their ref. 12).
- ODD standards (SAE J3016, NHTSA DOT HS 812 623) and runtime-assurance/Simplex literature were not read; reading "operating conditions" as ODD is my translation.
