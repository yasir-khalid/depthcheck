"""One trace format for every architecture: a tree of spans.

A tool-calling agent is a tree with one agent in it. An orchestrator is a tree whose agents
contain agents. A swarm is a wide one, with messages. Nothing else in the library needs to know
which it is looking at.
"""

from __future__ import annotations

import asyncio
import dataclasses
import functools
import heapq
import inspect
import itertools
import json
import random
import threading
import time
import warnings
import weakref
from collections import defaultdict
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from typing import Any

STEPS = ("llm", "tool")  # the span kinds that count as doing work
METRICS = (
    "agents", "depth", "steps", "critical_steps", "parallelism", "tokens", "critical_tokens",
    "cost", "messages", "tool_errors", "cross_agent_duplicates", "self_repeats", "seconds",
)  # fmt: skip


@dataclass
class Span:
    kind: str  # "agent" | "llm" | "tool" | "message" | "step"
    name: str  # an agent's name is its role: 50 parallel workers are all "worker"
    input: Any = None
    output: Any = None
    error: str | None = None
    tokens_in: int = 0
    tokens_out: int = 0
    cost: float = 0.0  # in whatever currency you record
    id: str = ""
    parent: str | None = None
    start: float = 0.0
    end: float | None = None

    @property
    def tokens(self) -> int:
        return self.tokens_in + self.tokens_out


@dataclass(frozen=True)
class Budget:
    """Hard limits on a trial. Running out is a failure of the agent, not of the harness."""

    seconds: float | None = None
    steps: int | None = None
    tokens: int | None = None


class BudgetExceeded(BaseException):
    """Stops an agent that is out of budget.

    A BaseException so that an agent loop's own `except Exception` cannot swallow it.
    """


@dataclass(frozen=True)
class Faults:
    """Fault twins: deterministic tool failures injected on purpose into some trials.

    A reliability suite runs the same task with and without faults. Every matching tool call
    fails with probability `rate`, chosen by a hash of (seed, trial, call index, tool name) so
    reruns are identical. Effects: "timeout" raises TimeoutError, "error" raises RuntimeError,
    "truncate" returns half the result (a partial response, possibly invalid JSON). A fault is
    the agent's own problem to handle: a trial that dies from one fails, and is never `invalid`.
    Faults apply to `@tool` / `@agent`-decorated functions; raw `with span("tool", ...)` blocks
    are not touched. `validate` and `audit` ignore them.
    """

    rate: float = 0.25
    tools: tuple[str, ...] = ("*",)
    effects: tuple[str, ...] = ("timeout", "error", "truncate")
    seed: int = 0

    def __post_init__(self):
        if not 0 <= self.rate <= 1:
            raise ValueError("rate must be between 0 and 1")
        if not self.effects or any(e not in ("timeout", "error", "truncate") for e in self.effects):
            raise ValueError('effects are chosen from "timeout", "error", "truncate"')
        if not self.tools:
            raise ValueError("name at least one tool pattern")


def _truncate(x: Any) -> str:
    """Half a result: enough to look useful, not enough to be complete."""
    body = text(x)
    return body[: max(1, len(body) // 2)] + " …[truncated]"


# --- recording ------------------------------------------------------------------------------


_live: weakref.WeakSet[Recorder] = weakref.WeakSet()  # trials now running


class Recorder:
    def __init__(
        self,
        budget: Budget | None = None,
        world: Any = None,
        faults: Faults | None = None,
        trial: int = 0,
    ):
        self.budget = budget or Budget()
        self.world = world  # never recorded: it may hold the answers
        self.faults, self.trial = faults, trial
        _live.add(self)
        self.spans: list[Span] = []
        self.closed = False
        self._ids = itertools.count(1)
        self._lock = threading.Lock()
        self._steps = self._tokens = 0
        self._fault_calls: dict[str, int] = {}

    def tool_fault(self, name: str) -> str | None:
        """The effect to inject into this call of tool `name`, or None to let it work."""
        f = self.faults
        if f is None or not any(fnmatchcase(name, pattern) for pattern in f.tools):
            return None
        with self._lock:
            n = self._fault_calls.get(name, 0)
            self._fault_calls[name] = n + 1
        rng = random.Random(f"{f.seed}:{self.trial}:{name}:{n}")
        if rng.random() >= f.rate:
            return None
        return f.effects[rng.randrange(len(f.effects))]

    def exhausted(self) -> str | None:
        b = self.budget
        if b.steps is not None and self._steps > b.steps:
            return f"step budget of {b.steps} exceeded"
        if b.tokens is not None and self._tokens > b.tokens:
            return f"token budget of {b.tokens} exceeded"
        return None

    def open(self, s: Span, parent: Span | None) -> None:
        with self._lock:
            if self.closed:  # a leftover thread, still working after its trial ended
                raise BudgetExceeded("the trial is over")
            self._steps += s.kind in STEPS
            if why := self.exhausted():
                raise BudgetExceeded(why)
            s.id = f"s{next(self._ids)}"
            s.parent = parent.id if parent else None
            s.start = time.perf_counter()
            self.spans.append(s)

    def close(self, s: Span) -> None:
        s.output = plain(s.output)
        with self._lock:
            s.end = time.perf_counter()
            self._tokens += s.tokens

    def finish(self) -> Trace:
        """Freeze the recording. Anything still running is marked unfinished."""
        with self._lock:
            self.closed = True
            _live.discard(self)
            now, spans = time.perf_counter(), [dataclasses.replace(s) for s in self.spans]
        for s in spans:
            if s.end is None:
                s.end, s.error = now, s.error or "unfinished when the trial ended"
                s.output = plain(s.output)
        return Trace(spans)


recorder: ContextVar[Recorder | None] = ContextVar("agenticevals_recorder", default=None)
_current: ContextVar[Span | None] = ContextVar("agenticevals_span", default=None)


@contextmanager
def span(kind: str, name: str, input: Any = None) -> Iterator[Span]:
    """Record one step. Set `.output`, `.tokens_in`, `.tokens_out` and `.cost` inside.

    Outside an eval this does nothing, so instrumented code can ship to production as is.
    """
    s, rec = Span(kind, name), recorder.get()
    if rec is None:
        if _live and _detached():
            warnings.warn(
                f"{kind} {name} ran in a thread that is not attached to any trial, so it was not "
                "recorded. Start threads with contextvars.copy_context().run, or asyncio.to_thread",
                stacklevel=4,
            )
        yield s
        return
    s.input = plain(input)
    rec.open(s, _current.get())
    token = _current.set(s)
    try:
        yield s
    except BaseException as e:
        s.error = f"{type(e).__name__}: {e}"
        raise
    finally:
        _current.reset(token)
        rec.close(s)


def _detached() -> bool:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return threading.current_thread() is not threading.main_thread()
    return False


def send(to: str, content: Any) -> None:
    """Record a message to a peer agent (or a blackboard), from whichever agent is running."""
    with span("message", to, content):
        pass


def _traced(kind: str):
    def decorate(fn=None, *, name: str | None = None, hide: Iterable[str] = ("self", "world")):
        if fn is None:
            return functools.partial(decorate, name=name, hide=hide)
        if inspect.isgeneratorfunction(fn) or inspect.isasyncgenfunction(fn):
            raise TypeError(f"{fn.__name__} is a generator: use `with span(...)` inside it instead")
        label = name or getattr(fn, "__name__", type(fn).__name__)
        sig, hidden = inspect.signature(fn), set(hide)

        def arguments(a, kw):
            rec = recorder.get()
            if rec is None:
                return None

            def show(v):
                return "<world>" if v is not None and v is rec.world else v

            try:
                bound = sig.bind(*a, **kw)
            except TypeError:  # a bad call: record it, and let the call itself raise
                return {"args": [*map(show, a)], "kwargs": {k: show(v) for k, v in kw.items()}}
            bound.apply_defaults()
            return {
                k: v
                for k, v in bound.arguments.items()
                if k not in hidden and (v is None or v is not rec.world)
            }

        if inspect.iscoroutinefunction(fn) or inspect.iscoroutinefunction(
            getattr(fn, "__call__", None)  # noqa: B004
        ):

            @functools.wraps(fn)
            async def wrapper(*a, **kw):
                with span(kind, label, arguments(a, kw)) as s:
                    effect = _inject(kind, label)
                    s.output = await fn(*a, **kw)
                    s.output = _apply_effect(effect, s.output)
                    return s.output
        else:

            @functools.wraps(fn)
            def wrapper(*a, **kw):
                with span(kind, label, arguments(a, kw)) as s:
                    effect = _inject(kind, label)
                    s.output = fn(*a, **kw)
                    s.output = _apply_effect(effect, s.output)
                    return s.output

        return wrapper

    return decorate


def _inject(kind: str, label: str) -> str | None:
    """Ask the trial's recorder whether this tool call should fail (fault twins)."""
    rec = recorder.get()
    return rec.tool_fault(label) if rec is not None and kind == "tool" else None


def _apply_effect(effect: str | None, value: Any) -> Any:
    if effect == "timeout":
        raise TimeoutError("simulated tool timeout")
    if effect == "error":
        raise RuntimeError("simulated tool error")
    return _truncate(value) if effect == "truncate" else value


agent = _traced("agent")
tool = _traced("tool")
agent.__name__, agent.__qualname__, agent.__doc__ = (
    "agent",
    "agent",
    """Decorate an agent function so its work is recorded as an agent span.

    Works on async and sync functions, called as `@ae.agent` or `@ae.agent(name="researcher")`.
    The first two arguments (`world` and anything else you hide) are not recorded; everything
    else is saved as the agent's brief and its return value as its answer. The function may
    call tools and other agents, which nest under it. Outside an eval it simply calls the
    function. Inside `evaluate` it also receives the current budget and fault injection.

        @ae.agent(name="researcher")
        async def researcher(world, brief):
            return await read_doc(world, brief["doc"])
    """,
)
tool.__name__, tool.__qualname__, tool.__doc__ = (
    "tool",
    "tool",
    """Decorate a tool so every call is recorded as a tool span and checked against the rules.

    Use `@ae.tool` or `@ae.tool(name="flag")`. The first argument is the world and is never
    recorded; other arguments are shown in the trace and are what `requires`/`never` inspect.
    The return value is the tool result. A tool that raises is recorded with its error and the
    agent sees the exception. Inside an eval, `ae.Faults` can make a tool call fail on purpose.

        @ae.tool
        async def refund(world, order_id: int, amount: float):
            world.refunds[order_id] = amount
            return "refunded"
    """,
)


def plain(x: Any, _inside: tuple[int, ...] = ()) -> Any:
    """Copy a value into plain JSON data, so later mutation cannot rewrite the evidence."""
    if x is None or isinstance(x, (str, int, float, bool)):
        return x
    if id(x) in _inside or len(_inside) > 50:
        return "<nested too deep>"

    def copy(v):
        return plain(v, (*_inside, id(x)))

    try:
        if isinstance(x, dict):
            return {str(k): copy(v) for k, v in list(x.items())}
        if isinstance(x, (list, tuple)):
            return [copy(v) for v in list(x)]
        if isinstance(x, (set, frozenset)):
            return sorted((copy(v) for v in list(x)), key=repr)
        if dataclasses.is_dataclass(x) and not isinstance(x, type):
            return {f.name: copy(getattr(x, f.name)) for f in dataclasses.fields(x)}
        if hasattr(x, "model_dump"):  # pydantic
            return copy(x.model_dump())
        return repr(x)
    except Exception as e:  # a value that cannot be shown must not take the run down with it
        return f"<unreadable {type(x).__name__}: {type(e).__name__}>"


def state_of(x: Any, _inside: tuple[int, ...] = ()) -> Any:
    """A comparable copy of an object's data: dicts, lists, sets, dataclasses and attributes.

    Unlike `plain`, objects with attributes are opened instead of turned into a repr, so two
    states can be told apart. Anything else keeps its repr.
    """
    if x is None or isinstance(x, (str, int, float, bool)):
        return x
    if id(x) in _inside or len(_inside) > 50:
        return "<cycle>"
    nxt = (*_inside, id(x))
    try:
        if isinstance(x, dict):
            return {k: state_of(v, nxt) for k, v in x.items()}
        if isinstance(x, (list, tuple)):
            return [state_of(v, nxt) for v in x]
        if isinstance(x, (set, frozenset)):
            return sorted((state_of(v, nxt) for v in x), key=repr)
        if dataclasses.is_dataclass(x) and not isinstance(x, type):
            return {f.name: state_of(getattr(x, f.name), nxt) for f in dataclasses.fields(x)}
        data: dict[Any, Any] = {}
        if hasattr(x, "__dict__"):
            data = {k: state_of(v, nxt) for k, v in vars(x).items() if not k.startswith("__")}
        slots = [n for c in type(x).__mro__ for n in _slot_names(c)]
        for name in slots:
            if hasattr(x, name):
                data[name] = state_of(getattr(x, name), nxt)
        if data or hasattr(x, "__dict__") or slots:
            return data
        return repr(x)
    except Exception as e:
        return f"<unreadable {type(x).__name__}: {type(e).__name__}>"


def _slot_names(cls: type) -> list[str]:
    names = getattr(cls, "__slots__", ())
    return [names] if isinstance(names, str) else list(names)


def text(x: Any) -> str:
    return x if isinstance(x, str) else json.dumps(plain(x), ensure_ascii=False)


# --- reading --------------------------------------------------------------------------------


@dataclass
class Trace:
    """What happened. Read-only once built."""

    spans: list[Span] = field(default_factory=list)

    def __post_init__(self):
        self._by_id = {s.id: s for s in self.spans}
        if len(self._by_id) != len(self.spans):
            raise ValueError("span ids must be unique")
        self._children: dict[str | None, list[Span]] = defaultdict(list)
        self.spans.sort(key=lambda s: s.start)
        for s in self.spans:
            if s.parent not in self._by_id:
                s.parent = None
            self._children[s.parent].append(s)
        # Parents before children, whatever the clocks say.
        self._order: list[Span] = list(self._children[None])
        for s in self._order:  # grows as it is walked
            self._order.extend(self._children[s.id])
        if len(self._order) != len(self.spans):
            raise ValueError("span parents form a cycle")

    def __getitem__(self, span_id: str) -> Span:
        return self._by_id[span_id]

    def __contains__(self, span_id: str) -> bool:
        return span_id in self._by_id

    def children(self, s: Span | None) -> list[Span]:
        return self._children.get(s.id if s else None, [])

    def of(self, kind: str) -> list[Span]:
        return [s for s in self.spans if s.kind == kind]

    def owner(self, s: Span) -> Span | None:
        """The agent instance that did this. An agent is owned by whoever spawned it."""
        p = self._by_id.get(s.parent)
        while p and p.kind != "agent":
            p = self._by_id.get(p.parent)
        return p

    def before(self, s: Span) -> Span | None:
        """The last thing that went well before `s` in the same parent, else the parent."""
        done = [
            c for c in self._children[s.parent] if c is not s and not c.error and c.end <= s.start
        ]
        return max(done, key=lambda c: c.end) if done else self._by_id.get(s.parent)

    def label(self, s: Span | None) -> str:
        if s is None:
            return "start"
        owner = self.owner(s)
        return f"{owner.name}/{s.name}" if owner else s.name

    def subtree(self, root: Span) -> Trace:
        """One agent's part of the run, as a trace of its own. Span ids are kept."""
        found = [root]
        for s in found:
            found.extend(self._children.get(s.id, []))
        return Trace([dataclasses.replace(s) for s in found])

    def metrics(self) -> dict[str, float]:
        """Architecture-neutral numbers. These are for comparing systems, not for grading them.

        critical_* counts only the longest chain of dependent work: a wave of parallel subagents
        costs as much as its slowest branch. parallelism is steps / critical_steps, so a swarm
        whose agents wait for each other scores 1.0 however many there are. Dependence is read
        from nesting and time: peers that run side by side but wait for each other's messages look
        parallel, so for them critical_* is a lower bound.
        """
        tools, by_call = self.of("tool"), defaultdict(list)
        for s in tools:
            if s.input is None:  # arguments not recorded: cannot tell a repeat from a new call
                continue
            owner = self.owner(s)
            by_call[s.name, json.dumps(s.input, sort_keys=True)].append(owner.id if owner else None)
        depth: dict[str | None, int] = {None: 0}
        for s in self._order:
            depth[s.id] = depth[s.parent] + (s.kind == "agent")
        steps, critical = (
            sum(s.kind in STEPS for s in self.spans),
            self._critical(lambda s: s.kind in STEPS),
        )
        n = len(tools) or 1
        return {
            "agents": len(self.of("agent")),
            "depth": max(depth.values()),
            "steps": steps,
            "critical_steps": critical,
            "parallelism": steps / critical if critical else 1.0,
            "tokens": sum(s.tokens for s in self.spans),
            "critical_tokens": self._critical(lambda s: s.tokens),
            "cost": sum(s.cost for s in self.spans),
            "messages": len(self.of("message")),
            "tool_errors": sum(bool(s.error) for s in tools) / n,
            # Share of tool calls repeating one another agent, or the same agent, already made.
            "cross_agent_duplicates": sum(len(set(o)) - 1 for o in by_call.values()) / n,
            "self_repeats": sum(len(o) - len(set(o)) for o in by_call.values()) / n,
            "seconds": max((s.end for s in self.spans), default=0)
            - min((s.start for s in self.spans), default=0),
        }

    def _critical(self, cost) -> int:
        total: dict[str | None, int] = {}
        for s in [*reversed(self._order), None]:  # children first, then the whole run
            # Heaviest chain of children in which each starts after the previous one ended.
            running, done, best = [], 0, 0
            for c in self.children(s):  # by start time
                while running and running[0][0] <= c.start:
                    done = max(done, heapq.heappop(running)[1])
                chain = done + total[c.id]
                heapq.heappush(running, (c.end, chain))
                best = max(best, chain)
            total[s.id if s else None] = best + (int(cost(s)) if s else 0)
        return total[None]

    def outline(self, root: Span | None = None, max_chars: int = 40_000, preview: int = 160) -> str:
        """An indented view that fits in `max_chars`.

        Expands breadth-first and always says what it left out, so a reader (you, or a judge)
        gets the shape of a 5,000-span swarm first and can open the parts that matter.
        """

        def line(s: Span) -> str:
            def cut(x):
                t = text(x)
                return t if len(t) <= preview else f"{t[:preview]}…(+{len(t) - preview} chars)"

            parts = [f"[{s.id}] {s.kind} {s.name}"]
            parts += [f"in={cut(s.input)}"] * (s.input is not None)
            parts += [f"out={cut(s.output)}"] * (s.output is not None)
            parts += [f"ERROR={cut(s.error)}"] * bool(s.error)
            return " ".join(parts).replace("\n", "\\n")

        size: dict[str | None, int] = {}
        errors: dict[str | None, int] = {}
        for s in reversed(self._order):
            size[s.id] = 1 + sum(size[c.id] for c in self.children(s))
            errors[s.id] = bool(s.error) + sum(errors[c.id] for c in self.children(s))
        opened, used, queue = {}, 0, [root]
        for s in queue:
            lines = {c.id: line(c) for c in self.children(s)}
            cost = sum(map(len, lines.values()))
            if used + cost > max_chars and s is not root:
                continue
            # The root always opens, if only partly.
            kept = []
            for c in self.children(s):
                if used + len(lines[c.id]) > max_chars:
                    break
                used += len(lines[c.id])
                kept.append((c, lines[c.id]))
            opened[s.id if s else None] = kept
            queue.extend(c for c, _ in kept)

        out: list[str] = []
        stack: list[tuple[int, Any]] = [(0, root)]
        while stack:
            pad, item = stack.pop()
            if isinstance(item, str):
                out.append("  " * pad + item)
                continue
            kids = self.children(item)
            kept = opened.get(item.id if item else None, [])
            if len(kept) < len(kids):
                rest = kids[len(kept) :]
                note = f"…{sum(size[c.id] for c in rest)} more spans"
                if bad := sum(errors[c.id] for c in rest):
                    note += f", {bad} with errors"
                stack.append((pad, f"{note}, not shown: {rest[0].id} to {rest[-1].id}"))
            for c, shown in reversed(kept):
                stack += [(pad + 1, c), (pad, shown)]
        return "\n".join(out)

    def __str__(self) -> str:
        return self.outline()

    # --- OpenTelemetry --------------------------------------------------------------------

    @classmethod
    def from_otel(cls, spans: Any) -> Trace:
        """Build a trace from OpenTelemetry spans, so any instrumented framework works.

        Takes finished SDK spans (`InMemorySpanExporter().get_finished_spans()`) or decoded OTLP
        JSON. Understands the OpenTelemetry GenAI conventions (`invoke_agent`, `execute_tool`,
        `chat`), OpenInference/Phoenix attributes (`openinference.span.kind`) and Langfuse
        observation types. Tool results wrapped as `{"value": ...}` or `{"parts": [...]}` are
        unwrapped, and usage is counted on model-call spans only, so an agent span that repeats
        its children's totals is not counted twice. Spans of one run are expected; several runs
        mixed in one list are merged.
        """
        rows = [_otel_row(s) for s in _otel_flatten(spans)]
        rows.sort(key=lambda r: r["start"])
        ids = {r["id"]: f"s{i}" for i, r in enumerate(rows, 1)}
        out = []
        for r in rows:
            a = r["attrs"]
            kind, name = _otel_kind_and_name(a, r["name"])
            if kind == "tool":
                inp = a.get("gen_ai.tool.call.arguments")
                if inp is None:
                    inp = a.get("input.value", a.get("langfuse.observation.input"))
                out_val = a.get("gen_ai.tool.call.result")
                if out_val is None:
                    out_val = a.get("output.value", a.get("langfuse.observation.output"))
                out_val = _otel_tool_result(_maybe_json(out_val))
            else:
                inp = a.get("gen_ai.input.messages", a.get("input.value"))
                if inp is None:
                    inp = a.get("langfuse.observation.input")
                out_val = a.get("gen_ai.output.messages", a.get("output.value"))
                if out_val is None:
                    out_val = a.get("langfuse.observation.output")
            out.append(
                Span(
                    kind=kind,
                    name=name,
                    input=_maybe_json(inp),
                    output=_maybe_json(out_val),
                    error=r["error"],
                    tokens_in=_otel_int(
                        a,
                        "gen_ai.usage.input_tokens",
                        "gen_ai.usage.prompt_tokens",
                        "llm.token_count.prompt",
                    ),
                    tokens_out=_otel_int(
                        a,
                        "gen_ai.usage.output_tokens",
                        "gen_ai.usage.completion_tokens",
                        "llm.token_count.completion",
                    ),
                    id=ids[r["id"]],
                    parent=ids.get(r["parent"]),
                    start=r["start"] / 1e9,
                    end=r["end"] / 1e9,
                )
            )
        trace = cls(out)
        # Usage belongs to model-call spans. Agent or workflow spans often repeat the total of
        # the calls inside them (or the framework emits both); count it once, on the llm spans.
        inside: dict[str, int] = {}
        for s in reversed(trace._order):
            below = sum(inside[c.id] for c in trace.children(s))
            if below and s.kind != "llm":
                s.tokens_in = s.tokens_out = 0
            inside[s.id] = below + s.tokens
        return trace

    def to_otel(self) -> dict[str, Any]:
        """The trace as OTLP-JSON spans, readable by any OpenTelemetry viewer (Phoenix, Langfuse,
        Jaeger) and by `Trace.from_otel`. Uses the GenAI conventions for agent, tool and model
        spans (`invoke_agent`, `execute_tool`, `chat`) and keeps the input, output, tokens, error
        and timing. No dependency on the OpenTelemetry SDK is needed."""
        ids = {s.id: f"{i:016x}" for i, s in enumerate(self._order, 1)}
        rows = []
        for s in self._order:
            attrs: dict[str, Any] = {"agenticevals.kind": s.kind}
            op = {"agent": "invoke_agent", "tool": "execute_tool", "llm": "chat"}.get(s.kind)
            if op:
                attrs["gen_ai.operation.name"] = op
            if s.kind == "agent":
                attrs["gen_ai.agent.name"] = s.name
            elif s.kind == "tool":
                attrs["gen_ai.tool.name"] = s.name
                if s.input is not None:
                    attrs["gen_ai.tool.call.arguments"] = _otlp_json(s.input)
                if s.output is not None:
                    attrs["gen_ai.tool.call.result"] = _otlp_json(s.output)
            elif s.kind == "llm":
                attrs["gen_ai.request.model"] = s.name
            if s.kind != "tool":
                if s.input is not None:
                    attrs["gen_ai.input.messages"] = _otlp_json(s.input)
                if s.output is not None:
                    attrs["gen_ai.output.messages"] = _otlp_json(s.output)
            if s.tokens_in:
                attrs["gen_ai.usage.input_tokens"] = s.tokens_in
            if s.tokens_out:
                attrs["gen_ai.usage.output_tokens"] = s.tokens_out
            row = {
                "traceId": "0" * 31 + "1",
                "spanId": ids[s.id],
                "parentSpanId": ids.get(s.parent, "") if s.parent else "",
                "name": f"{op} {s.name}" if op else s.name,
                "startTimeUnixNano": str(int(round(s.start * 1e9))),
                "endTimeUnixNano": str(int(round((s.end if s.end is not None else s.start) * 1e9))),
                "attributes": [{"key": k, "value": _otlp_value(v)} for k, v in attrs.items()],
            }
            if s.error:
                row["status"] = {"code": 2, "message": s.error}
            rows.append(row)
        return {
            "resourceSpans": [
                {
                    "resource": {
                        "attributes": [
                            {"key": "service.name", "value": {"stringValue": "agenticevals"}}
                        ]
                    },
                    "scopeSpans": [{"scope": {"name": "agenticevals"}, "spans": rows}],
                }
            ]
        }


def _otel_kind_and_name(a: dict[str, Any], default: str) -> tuple[str, str]:
    """Span kind and name from GenAI conventions, with OpenInference and Langfuse fallbacks."""
    gen = a.get("gen_ai.operation.name")
    oi = str(a.get("openinference.span.kind") or "").upper()
    lf = str(a.get("langfuse.observation.type") or "").lower()
    own = a.get("agenticevals.kind")
    if own in ("agent", "tool", "llm", "message", "step"):
        kind = own
    elif gen in ("invoke_agent", "invoke_workflow") or oi == "AGENT" or lf == "agent":
        kind = "agent"
    elif (
        gen in ("execute_tool", "retrieval")
        or oi in ("TOOL", "RETRIEVER")
        or lf == "tool"
        or (a.get("gen_ai.tool.name") and not gen)
    ):
        kind = "tool"
    elif (
        gen in ("chat", "generate_content", "text_completion", "realtime_inference")
        or oi == "LLM"
        or lf == "generation"
    ):
        kind = "llm"
    else:
        kind = "step"
    if kind == "agent":
        name = a.get("gen_ai.agent.name") or a.get("agent.name") or _strip_op(default)
    elif kind == "tool":
        name = a.get("gen_ai.tool.name") or a.get("tool.name") or _strip_op(default)
    elif kind == "llm":
        name = a.get("gen_ai.request.model") or a.get("llm.model_name") or _strip_op(default)
    else:
        name = default
    return kind, name


def _strip_op(name: str) -> str:
    for op in ("invoke_agent", "invoke_workflow", "execute_tool", "chat", "generate_content"):
        if name.startswith(op + " "):
            return name[len(op) + 1 :]
    return name


def _otel_int(a: dict[str, Any], *keys: str) -> int:
    for key in keys:
        value = a.get(key)
        if value not in (None, ""):
            return int(float(value))
    return 0


def _otel_tool_result(value: Any) -> Any:
    """Unwrap a GenAI tool result: {"value": ...} or {"parts": [{"type", "content"}]}."""
    if not isinstance(value, dict):
        return value
    if "value" in value:
        return value["value"]
    parts = value.get("parts")
    if isinstance(parts, list):
        out = []
        for part in parts:
            if isinstance(part, dict):
                out.append(part.get("content", part.get("text", part)))
            else:
                out.append(part)
        return out[0] if len(out) == 1 else out
    return value


def _otlp_json(x: Any) -> str:
    return x if isinstance(x, str) else json.dumps(plain(x), ensure_ascii=False)


def _otlp_value(v: Any) -> dict[str, Any]:
    if isinstance(v, bool):
        return {"boolValue": v}
    if isinstance(v, int):
        return {"intValue": str(v)}
    if isinstance(v, float):
        return {"doubleValue": v}
    return {"stringValue": str(v)}


def _otel_flatten(x: Any) -> list[Any]:
    if isinstance(x, dict):
        for key in ("resourceSpans", "scopeSpans", "spans"):
            if key in x:
                return _otel_flatten(x[key])
        return [x]
    return [s for item in x for s in (_otel_flatten(item) if isinstance(item, dict) else [item])]


def _otel_row(s: Any) -> dict[str, Any]:
    if isinstance(s, dict):
        status = s.get("status") or {}
        failed = status.get("code") in (2, "STATUS_CODE_ERROR")
        attrs = {a["key"]: _otel_value(a["value"]) for a in s.get("attributes", [])}
        events = [
            {
                "name": e.get("name", ""),
                "attrs": {a["key"]: _otel_value(a["value"]) for a in e.get("attributes", [])},
            }
            for e in s.get("events", [])
        ]
        error = (status.get("message") or "error") if failed else None
        span_id, parent = s["spanId"], s.get("parentSpanId") or None
        name, start, end = s["name"], int(s["startTimeUnixNano"]), int(s["endTimeUnixNano"])
    else:
        failed = s.status.status_code.name == "ERROR"
        attrs = dict(s.attributes or {})
        events = [{"name": e.name, "attrs": dict(e.attributes or {})} for e in (s.events or [])]
        error = (s.status.description or "error") if failed else None
        span_id = s.context.span_id
        parent = s.parent.span_id if s.parent else None
        name, start, end = s.name, s.start_time, s.end_time
    if error is None:
        error = _otel_event_error(events) or (
            f"error.type={attrs['error.type']}" if attrs.get("error.type") else None
        )
    return {
        "id": span_id, "parent": parent, "name": name, "start": start, "end": end,
        "attrs": attrs, "error": error,
    }  # fmt: skip


def _otel_event_error(events: list[dict[str, Any]]) -> str | None:
    """An exception recorded as a span event counts as the span's error (GenAI tools do this)."""
    for e in events:
        if e["name"] == "exception" or e["name"].startswith("exception"):
            a = e["attrs"]
            kind, message = a.get("exception.type"), a.get("exception.message")
            if kind or message:
                return ": ".join(str(x) for x in (kind, message) if x)
    return None


def _otel_value(v: dict[str, Any]) -> Any:
    if "arrayValue" in v:
        return [_otel_value(i) for i in v["arrayValue"].get("values", [])]
    if "kvlistValue" in v:
        return {i["key"]: _otel_value(i["value"]) for i in v["kvlistValue"].get("values", [])}
    return next(iter(v.values()), None)


def _maybe_json(x: Any) -> Any:
    if isinstance(x, str) and x[:1] in "[{":
        try:
            return json.loads(x)
        except ValueError:
            pass
    return plain(x)
