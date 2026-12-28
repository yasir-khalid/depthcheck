## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/), then primary papers left as PDFs and text in `/tmp/opencode/daie/`. Quotes were checked against PDFs and live URLs. The field's vocabulary — connection problem, functionally accurate, task-sharing, dynamism, internode communication — reached what "agent evaluation" misses.

## Sources

**1. Reid G. Smith, "The Contract Net Protocol: High-Level Communication and Control in a Distributed Problem Solver", *IEEE Transactions on Computers* C-29(12), 1980.** https://doi.org/10.1109/TC.1980.1675516
> "Individual nodes are not designated a priori as managers or contractors; these are only roles."

Defines the connection problem: matching tasks to capable, idle nodes. Negotiation lets a new node join "by listening ... and submitting bids", but adds overhead. CNET is illustrated on a simulated sensing system, not benchmarked.

**2. Victor R. Lesser and Daniel D. Corkill, "The Distributed Vehicle Monitoring Testbed: A Tool for Investigating Distributed Problem Solving Networks", *AI Magazine* 4(3), 1983, pp. 15–33.** https://ojs.aaai.org/aimagazine/index.php/aimagazine/article/view/401
> "The aspects of behavior studied included the accuracy of the interpretation, the time required, the amount of internode communication, and network robustness in the face of communication errors."

A three-node pilot "degraded gracefully with as much as 50% of the messages lost"; earlier runs showed duplicated effort and misallocated work. Knobs: network size/topology, uncertainty, knowledge quality, task interdependence.

**3. Martha E. Pollack and Marc Ringuette, "Introducing the Tileworld: Experimentally Evaluating Agent Architectures", AAAI-90, pp. 183–188.** https://www.aaai.org/Papers/AAAI/1990/AAAI90-028.pdf
> "Agents can be compared by running them on the same set of pseudo-random worlds."

Knobs: dynamism, hostility, value/difficulty variance, deadlines, act/think rate. Conclusions depended on pace; noise came "largely from our decision to use actual CPU-time measurements to determine reasoning time."

**4. James Parker, Julio Godoy, William Groves and Maria Gini, "Issues with Methods for Scoring Competitors in RoboCup Rescue", ARMS workshop at AAMAS 2014.** https://www-users.cse.umn.edu/~gini/publications/papers/Parker2014arms.pdf
> "... the value generated at that single run can be substantially different than the algorithm's average performance."

On Paris4, ten trials averaged 30.0 (SD 15.3); the single competition run scored 9.6. First place was "primarily due to a low number of games and an outlier simulation". At 23 games, rank-sum Friedman p = 0.91; confident ordering was projected to need 1,500–90,000 simulations, by scoring method.

## What it changes for agenticevals

**(a) Simple agents.** Almost nothing. Contract Net collapses to local scheduling; negotiation, topology and message metrics do not belong here. Two carryovers: "functionally accurate" solving supports grading final world state, not intermediate consistency (a corrected bad read is not a rule break unless the task forbids it); and if robustness to time pressure is claimed, twin the task at half budget, since Tileworld's conclusions changed with pace. `no_side_effects` covers the only coordination failure left.

**(b) Complex agents.** Four gaps:
- **Static roles hide dynamic allocation.** `each("researcher", ...)` assumes a fixed role per agent. Contract Net makes manager and contractor per-task, simultaneous and nested, and admits newcomers mid-run. Add `tasks_with_owner`, `orphan_work` (side-effecting steps lacking a prior brief or delegation), `idle_while_work_open`, `load_imbalance`, `overbid_rate`. Make assignment chains a rule only when the task requires an audit trail.
- **Coordination cost is missing.** `ae.send` traffic, payload, negotiation rounds and waiting ticks are unmeasured; Contract Net's test is net speedup after overhead. Report `messages`, `wait_steps`, `coordination_overhead = coordination_steps / useful_steps`.
- **One environment stands in for the environment.** DVMT and Tileworld varied message loss, network size, uncertainty, pace and deadlines. A reliable 30 s run says nothing about robustness or scale. Run swarm tasks on a small seeded grid — N workers × fault rate (0, 0.3) × pace (1×, 0.5×) — and report a curve; use logical ticks, not CPU time.
- **Scalability and openness are absent.** A swarm is a fixed tree. Add `openness` (new worker at half-time gets work and improves throughput), `survivability` (kill a worker after award; outcome must hold without duplicate effects), and `scaling` (N = 1, 3, 8; marginal cost per solved task).

**Ranking claims outrun n.** At 23 games, p = 0.91. Keep `compare()`'s paired interval; when it spans zero, report "no demonstrated difference". Four-to-eight-task suites are regression evidence, not a leaderboard.

## One testable idea

**`ae.mas_bed`: a deterministic scaling, loss and openness bed.** Use 12 claims in a dict world, each `read → transform → write` through traced tools; add recorded `announce(task)` and `bid(task, capacity)` messages and simulated ticks. Run stub workers (no API calls) on a seeded grid: N ∈ {1, 4, 8} × message loss ∈ {0, 0.3} × newcomer at half-time {no, yes} × 10 seeds. Report pass rate, `quality = completed/12`, messages and rounds per completed claim, critical steps, idle worker-ticks, load imbalance, `orphan_writes`, duplicate effects.

Outcome: 12 correct claims. Rule, only if the task states auditable assignment: every non-root write has a prior announcement and award. Milestones: newcomer completes one claim; throughput recovers after a worker leaves. Test with four stubs: `auctioneer` passes and improves with N; `static-roles` fails only openness; `overbidder` fails only at N = 8 or loss; `silent-worker` has the right world but fails `orphan_writes`. Assert N = 1, loss = 0 reproduces today's `evaluate`.

## Not verified

- Smith is a protocol paper; DVMT's 50%-loss result is one three-node pilot.
- Tileworld's findings are preliminary, with Lisp/CPU timing noise; no transfer to LLMs is shown.
- Parker et al. analyse one 2013 contest; their projections depend on the scoring and were not replicated.
- Quotes were checked against extracted text and live URLs; experiments were not rerun. Metric names are proposals.
