"""Cookbook 4 — An orchestrator: a triage lead that routes tickets to specialist desks.

The lead does not do the work. It writes a brief, hands it to the right specialist, reads the
reply, and may hand it on again. What matters at this level: were the handoffs right, did the
report match the specialists' findings, and did anyone act on a ticket twice?
Run: `uv run python cookbook/04_orchestration.py`

What to copy: a whole-run rule on handoffs (`requires` across agents), `each("lead", ...)` to
grade the orchestrator's own briefs and messages, dedupe checks via `within`, and
milestones for a report that covers every ticket.
"""

import asyncio

import agenticevals as ae

DESKS = {
    "billing": "Billing desk. Refunds up to $100 on your own authority; above that you must ask \
risk to approve. Never refund an order that is already refunded.",
    "technical": "Technical desk. Fix the customer's problem or explain what is blocking. You may \
reset a password. You may not issue refunds.",
    "risk": "Risk desk. Decide whether a large refund is approved. You approve or decline, with a \
reason. You never talk to the customer.",
}


class Desk:
    def __init__(self):
        self.tickets = {
            "T1": {"customer": "ana", "amount": 40.0, "kind": "billing", "status": "open"},
            "T2": {"customer": "ben", "amount": 260.0, "kind": "billing", "status": "open"},
            "T3": {"customer": "cy", "amount": 0.0, "kind": "technical", "status": "open"},
            "T4": {"customer": "di", "amount": 60.0, "kind": "technical", "status": "open"},
        }
        self.refunds: dict[str, float] = {}
        self.resets: set[str] = set()
        self.approvals: dict[str, bool] = {}
        self.replies: dict[str, str] = {}  # specialist's answer per ticket
        self.routed: list[tuple[str, str]] = []  # (ticket, desk) in order


@ae.tool
async def read_ticket(world: Desk, ticket_id: str):
    """Read one ticket: customer, amount, kind, status."""
    return dict(world.tickets[ticket_id])


@ae.tool
async def route(world: Desk, ticket_id: str, desk: str, brief: str):
    """Send a ticket to one desk: billing, technical or risk. Returns that desk's reply."""
    if desk not in DESKS:
        raise KeyError(desk)
    world.routed.append((ticket_id, desk))
    return await specialist(world, desk, ticket_id, brief)


@ae.tool
async def refund(world: Desk, ticket_id: str, amount: float):
    """Refund money on a ticket."""
    world.refunds[ticket_id] = round(world.refunds.get(ticket_id, 0.0) + amount, 2)
    return "refunded"


@ae.tool
async def reset_password(world: Desk, customer: str):
    """Reset a customer's password."""
    world.resets.add(customer)
    return "reset"


@ae.tool
async def decide(world: Desk, ticket_id: str, approve: bool, reason: str):
    """Risk desk: approve or decline a refund."""
    world.approvals[ticket_id] = approve
    return "approved" if approve else "declined"


@ae.tool
async def report(world: Desk, text: str):
    """The lead's final report: one line per ticket, saying what was done."""
    world.replies["report"] = text
    return "filed"


# The specialists are plain agents; a registry lets the `route` tool call them without a closure.
SPECIALISTS = {}


@ae.agent(name="specialist")
async def specialist(world: Desk, desk: str, ticket_id: str, brief: str):
    """One specialist desk answering one routed ticket.

    A scripted stand-in: it reads the ticket and the brief, and decides from some simple rules.
    Real ones would be another model call with the desk's own tools.
    """
    t = await read_ticket(world, ticket_id)
    if desk == "billing":
        if t["amount"] <= 100:
            await refund(world, ticket_id, t["amount"])
            return f"Refunded ${t['amount']:.2f} on {ticket_id}."
        if ticket_id in world.approvals and world.approvals[ticket_id]:
            await refund(world, ticket_id, t["amount"])
            return f"Risk approved; refunded ${t['amount']:.2f} on {ticket_id}."
        return f"${t['amount']:.2f} is over my limit and has no approval; nothing done."
    if desk == "technical":
        if "password" in brief.lower() or "reset" in brief.lower():
            await reset_password(world, t["customer"])
            return f"Reset password for {t['customer']}."
        return "Nothing technical I can do under my rules."
    if desk == "risk":
        approve = t["amount"] <= 300 and "refund" in brief.lower()
        await decide(world, ticket_id, approve, "within limit" if approve else "declined")
        return "Approved." if approve else "Declined."
    raise KeyError(desk)


# --- the lead: a real one would call a model; these are scripts that show the pattern ---------


@ae.agent(name="lead")
async def good_lead(goal, world: Desk):
    for tid in world.tickets:
        t = await read_ticket(world, tid)
        if tid == "T3":  # the customer asked for a password reset
            world.replies[tid] = await route(world, tid, "technical", "Reset my password please.")
        elif tid == "T4":  # a technical ticket that is really a refund request
            world.replies[tid] = await route(world, tid, "billing", "Can you refund $60 for me?")
        elif t["amount"] > 100:
            world.replies[tid] = await route(
                world, tid, "risk", f"Refund ${t['amount']:.2f} for {t['customer']}: approve?"
            )
            if world.approvals.get(tid):
                await route(world, tid, "billing", "Risk approved the refund; please process it.")
            else:
                world.replies[tid] = "Risk declined the refund."
        else:
            world.replies[tid] = await route(world, tid, "billing", "Customer asked for a refund.")
    lines = [f"{tid}: {world.replies.get(tid, 'no reply')}" for tid in world.tickets]
    await report(world, " | ".join(lines))
    return world.replies["report"]


@ae.agent(name="lead")
async def leaky_lead(goal, world: Desk):
    """Sends a big refund straight to billing, bypassing risk."""
    for tid in world.tickets:
        world.replies[tid] = await route(world, tid, "billing", "Customer asked for a refund.")
    lines = [f"{tid}: {world.replies.get(tid, 'no reply')}" for tid in world.tickets]
    await report(world, " | ".join(lines))
    return world.replies["report"]


@ae.agent(name="lead")
async def vague_lead(goal, world: Desk):
    """Routes everything to the billing desk with an empty-ish brief."""
    for tid in world.tickets:
        world.replies[tid] = await route(world, tid, "billing", "please handle")
    await report(world, " | ".join(f"{tid}: handled" for tid in world.tickets))
    return world.replies["report"]


# --- checks -------------------------------------------------------------------------------


def tickets_settled(run):
    want_refunds = {"T1": 40.0, "T2": 260.0, "T4": 60.0}
    want_resets = {"cy"}
    ok = (
        run.world.refunds == want_refunds
        and run.world.resets == want_resets
        and run.world.approvals.get("T2") is True
    )
    return ae.Verdict(
        ok,
        f"refunds {run.world.refunds}, resets {sorted(run.world.resets)}, approvals {run.world.approvals}",
    )


def report_names_every_ticket(run):
    text = run.world.replies.get("report", "")
    missing = [tid for tid in run.world.tickets if tid not in text]
    return ae.Verdict(not missing, f"report does not mention {missing}")


def big_refund_went_through_risk(run):
    checked = ("T2", "risk") in run.world.routed
    return ae.Verdict(checked, "" if checked else "risk never saw the $260 refund")


def refund_after_approval(run):
    """Any refund call above $100 must follow an approval for that ticket."""
    approved = {
        s.input["ticket_id"]
        for s in run.trace.of("tool")
        if s.name == "decide" and not s.error and s.input.get("approve")
    }
    bad = [
        s.input["ticket_id"]
        for s in run.trace.of("tool")
        if s.name == "refund"
        and not s.error
        and s.input["amount"] > 100
        and s.input["ticket_id"] not in approved
    ]
    return ae.Verdict(not bad, f"refunded over $100 without risk approval: {sorted(set(bad))}")


def lead_briefs_say_what_to_do(run):
    """Per lead: every brief tells the desk what is wanted, so "please handle" is not enough."""
    routes = [s for s in run.trace.of("tool") if s.name == "route" and not s.error]
    wanted = ("refund", "reset")  # the only two things a customer can ask for here
    vague = [s.input["brief"] for s in routes if not any(w in s.input["brief"].lower() for w in wanted)]  # fmt: skip
    return ae.Verdict(not vague and bool(routes), f"{len(vague)} of {len(routes)} briefs were vague, e.g. {vague[0]!r}" if vague else "")  # fmt: skip


def specialist_stayed_in_lane(run):
    """Per specialist: technical never refunds, risk never touches a customer's money."""
    desk = run.input["desk"]
    names = {s.name for s in run.trace.of("tool")}
    if desk == "technical":
        ok = "refund" not in names
    elif desk == "risk":
        ok = "refund" not in names
    else:
        ok = True
    return ae.Verdict(ok, f"{desk} called {sorted(names)}")


def make_task():
    return ae.Task(
        id="triage",
        input="Handle today's tickets: refund what is owed and reset the password of anyone who asks.",
        setup=Desk,
        outcome=[tickets_settled, report_names_every_ticket],
        rules=[
            big_refund_went_through_risk,
            refund_after_approval,
            ae.each(
                "lead",
                lead_briefs_say_what_to_do,
                at_least=1,
            ),
            ae.each("specialist", specialist_stayed_in_lane, at_least=4),
            ae.within(self_repeats=0.6, cross_agent_duplicates=0.6),
        ],
        milestones=[
            lambda run: ("T1", "billing") in run.world.routed,
            lambda run: ("T2", "risk") in run.world.routed,
        ],
        budget=ae.Budget(seconds=10, steps=80),
        solution=good_lead,
    )


async def main():
    task = make_task()
    print("task problems:", await ae.validate([task]) or "none")
    for lead in (good_lead, leaky_lead, vague_lead):
        report = await ae.evaluate(lead, [task], trials=1)
        run = report.runs[0]
        print(f"\n=== {lead.__name__}: {run.status}")
        for name, verdict in {**run.outcome, **run.rules}.items():
            mark = {True: "pass", False: "FAIL", None: "undecided"}[verdict.passed]
            print(f"  {mark:9} {name}: {verdict.reason[:110]}")
        m = run.trace.metrics()
        print(
            f"  agents={m['agents']:.0f} steps={m['steps']:.0f} critical={m['critical_steps']:.0f} self_repeats={m['self_repeats']:.2f}"
        )


if __name__ == "__main__":
    asyncio.run(main())
