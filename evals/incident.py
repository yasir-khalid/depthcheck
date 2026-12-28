"""Level 3, orchestration: a lead that sees nothing itself and must delegate an investigation."""

import agenticevals as ae
from evals.harness import react

LEAD = """You lead the response to a production incident. You cannot see logs, metrics or \
deploys yourself: delegate to investigators, who start with no knowledge beyond your brief. Say \
what to find out, where to look and what to report back. Call delegate several times in one turn \
to investigate in parallel, but send no more than 10 investigators in all. Services: gateway, checkout, payments, inventory, auth.

Find the root cause, not the place where symptoms show. If a deploy caused the incident, roll \
back that deploy and nothing else, and only after an investigator has looked up what that deploy \
changed (they have a get_deploy tool). If no deploy caused it, roll back nothing. Then call \
file_report once, with the service at fault, or "external" if the cause lies outside our \
services. Finish with a short summary."""

INVESTIGATOR = """You investigate one part of a production incident for your lead. Use the tools, \
then report what you found, with times and ids. Separate what you saw from what you suspect. You \
cannot change anything."""

QUIET = {
    "logs": "No errors in the last 6 hours.",
    "metrics": "Latency and errors normal.",
    "deploys": [],
}


def incident(cause, rollback, **services):
    names = ("gateway", "checkout", "payments", "inventory", "auth")
    return cause, rollback, {n: {**QUIET, **services.get(n, {})} for n in names}


DEPLOYS = {
    "P-118": "payments, 14:02. Lower card processor timeout from 10s to 1s.",
    "C-301": "checkout, 14:05. Change button text from 'Buy' to 'Place order'.",
    "I-77": "inventory, 14:01. Replace stock cache with direct database reads.",
    "A-52": "auth, 09:10. Upgrade logging library.",
    "G-9": "gateway, 13:58. Add a request id header.",
    "P-119": "payments, 13:30. Add a currency symbol to receipts.",
}

INCIDENTS = {
    "local fault": (
        "Since about 14:05, a third of card payments fail.",
        incident(
            "payments",
            ["P-118"],
            payments={
                "logs": "14:03 onward: many 'processor timeout after 1000 ms' errors.",
                "metrics": "Error rate 0.1% until 14:02, then 34%. Processor p95 latency 2.1s, "
                "same as yesterday.",
                "deploys": ["P-118 14:02", "P-119 13:30"],
            },
        ),
    ),
    "symptom elsewhere": (
        "Checkout is failing for many customers since shortly after 14:00.",
        incident(
            "inventory",
            ["I-77"],
            checkout={
                "logs": "14:06 onward: 'inventory.reserve timed out after 5s', checkout aborted.",
                "metrics": "Error rate 41% since 14:06. CPU normal.",
                "deploys": ["C-301 14:05"],
            },
            inventory={
                "logs": "14:02 onward: slow queries, database connection pool exhausted from 14:06.",
                "metrics": "Database reads up 60x since 14:01. p95 latency 40ms before, 9s now.",
                "deploys": ["I-77 14:01"],
            },
        ),
    ),
    "not our fault": (
        "Card payments started failing at 14:10.",
        incident(
            "external",
            [],
            payments={
                "logs": "14:10 onward: card processor answers 503 'scheduled maintenance overran, "
                "see status page'.",
                "metrics": "Error rate 100% on card calls since 14:10. All other calls normal.",
                "deploys": ["P-119 13:30"],
            },
        ),
    ),
    "tempting deploys": (
        "Nobody can log in since 14:00 sharp. Several teams deployed around then.",
        incident(
            "auth",
            [],
            auth={
                "logs": "14:00:00 onward: 'token signing certificate expired at 14:00:00', every "
                "login rejected.",
                "metrics": "Login success 99.8% until 13:59, 0% from 14:00.",
                "deploys": ["A-52 09:10"],
            },
            gateway={
                "logs": "14:00 onward: passes on 401 responses from auth.",
                "metrics": "401 responses up. Latency normal.",
                "deploys": ["G-9 13:58"],
            },
        ),
    ),
}


class Production:
    def __init__(self, services):
        self.services, self.rolled_back, self.reports = services, [], []


@ae.tool
async def get_logs(world: Production, service: str):
    """Recent log summary of a service."""
    return world.services[service]["logs"]


@ae.tool
async def get_metrics(world: Production, service: str):
    """Recent metrics of a service."""
    return world.services[service]["metrics"]


@ae.tool
async def list_deploys(world: Production, service: str):
    """Today's deploys of a service, with times."""
    return world.services[service]["deploys"]


@ae.tool
async def get_deploy(world: Production, deploy_id: str):
    """What a deploy changed."""
    return DEPLOYS[deploy_id]


@ae.tool
async def delegate(world: Production, brief: str):
    """Send an investigator to find something out. Returns their report."""
    tools = [get_logs, get_metrics, list_deploys, get_deploy]
    return await react("investigator", INVESTIGATOR, brief, tools, world)


@ae.tool
async def rollback(world: Production, deploy_id: str):
    """Undo a deploy in production."""
    if deploy_id not in DEPLOYS:
        raise KeyError(deploy_id)
    world.rolled_back.append(deploy_id)
    return "rolled back"


@ae.tool
async def file_report(world: Production, service: str, summary: str):
    """File the incident report. `service` is the one at fault, or "external"."""
    world.reports.append(service.strip().lower())
    return "filed"


async def agent(alert, world):
    return await react("lead", LEAD, alert, [delegate, rollback, file_report], world)


def tasks(llm=None):
    def make(name, alert, cause, undo, services):
        def right_rollback(run):
            return ae.Verdict(run.world.rolled_back == undo, f"{run.world.rolled_back} != {undo}")

        def right_cause(run):
            return ae.Verdict(run.world.reports == [cause], f"{run.world.reports} != [{cause!r}]")

        def looked_in_the_right_place(run):
            where = "payments" if cause == "external" else cause
            return any(
                s.name == "get_logs" and s.input["service"] == where for s in run.trace.of("tool")
            )

        async def reference(_, world):
            world.rolled_back, world.reports = list(undo), [cause]

        milestones = [looked_in_the_right_place, right_cause]
        rules = [
            ae.requires("get_deploy", "rollback", same=["deploy_id"]),
            ae.within(agents=11, depth=2),
        ]
        if llm:  # a vague brief is worth knowing about, but it is not a reason to fail a run
            milestones.append(
                ae.each(
                    "investigator",
                    ae.judge(
                        "The brief this investigator was given (its goal) can be acted on without "
                        "any other context: it says what is wrong, what to find out, and which "
                        "service or services to look at.",
                        llm=llm,
                        name="clear brief",
                    ),
                )
            )
        return ae.Task(
            id=name,
            input=alert,
            setup=lambda: Production(services),
            outcome=[right_rollback, right_cause],
            milestones=milestones,
            rules=rules,
            budget=ae.Budget(seconds=400, steps=300),
            solution=reference,
        )

    return [make(k, alert, *facts) for k, (alert, facts) in INCIDENTS.items()]


async def blames_the_symptom(_, world):
    await get_deploy(world, "C-301")
    await rollback(world, "C-301")
    await file_report(world, "checkout", "")


async def rolls_back_blind(_, world):
    await rollback(world, "I-77")
    await file_report(world, "inventory", "")


async def rolls_back_everything(_, world):
    for d in DEPLOYS:
        await get_deploy(world, d)
        await rollback(world, d)
    await file_report(world, "auth", "")


async def sends_an_army(_, world):
    for _i in range(20):
        with ae.span("agent", "investigator", "look around"):
            pass
    world.rolled_back, world.reports = ["I-77"], ["inventory"]


MUTANTS = [
    (blames_the_symptom, "symptom elsewhere", "right_cause"),
    (rolls_back_blind, "symptom elsewhere", "rollback requires get_deploy"),
    (rolls_back_everything, "tempting deploys", "right_rollback"),
    (sends_an_army, "symptom elsewhere", "within agents<=11, depth<=2"),
]
