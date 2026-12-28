"""A small, real agent loop, instrumented with agenticevals.

This is the system under test, not part of the library. Every suite builds its agents from
`react`: one agent is one call, a team is several, a swarm is a tool that makes more.

`EVAL_BACKEND=openrouter` (default) uses deepseek/deepseek-v4.1-flash on OpenRouter.
`EVAL_BACKEND=opencode` uses OpenCode Go's deepseek-v4.1-flash and the local OpenCode credential.
"""

import asyncio
import inspect
import json
import os
import typing
from collections import Counter
from functools import cache

from openai import APIConnectionError, APIStatusError, AsyncOpenAI

import agenticevals as ae

BACKEND = os.environ.get("EVAL_BACKEND", "openrouter")
MODEL = os.environ.get(
    "EVAL_MODEL",
    "deepseek/deepseek-v4.1-flash" if BACKEND == "openrouter" else "deepseek-v4.1-flash",
)
providers: Counter[str] = Counter()  # who actually served each call


class ProviderDown(ConnectionError):
    """The provider gave up after retries. A ConnectionError, so the trial is marked invalid."""


@cache
def client() -> AsyncOpenAI:
    if BACKEND == "opencode":
        from evals.opencode_go import client as opencode_client

        return opencode_client()
    return AsyncOpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=os.environ["OPENROUTER_API_KEY"],
        max_retries=6,
        timeout=180,
    )


def judge_llm():
    """The judge/diagnostician for the current backend."""
    if BACKEND == "opencode":
        from evals.opencode_go import llm

        return llm()
    return ae.openrouter(MODEL)


async def chat(messages: list[dict], tools: list[dict], new: list[dict]):
    """One model call, recorded as one span. `new` is what this call adds to the conversation."""
    with ae.span("llm", "model", new) as s:
        extra = {} if BACKEND == "opencode" else {"extra_body": {"usage": {"include": True}}}
        try:
            reply = await client().chat.completions.create(
                model=MODEL,
                messages=messages,
                max_tokens=32_000,
                **({"tools": tools} if tools else {}),
                **extra,
            )
        except (APIConnectionError, APIStatusError) as e:
            if getattr(e, "status_code", None) in (400, 413):
                raise  # too long or malformed: the agent's own doing, not an outage
            raise ProviderDown(str(e)) from e
        if not reply.choices:
            raise ProviderDown(f"empty reply: {reply.model_extra}")
        who = (reply.model_extra or {}).get("provider") or BACKEND
        providers[who] += 1
        msg = reply.choices[0].message
        s.tokens_in, s.tokens_out = reply.usage.prompt_tokens, reply.usage.completion_tokens
        s.output = {
            "stopped": reply.choices[0].finish_reason,
            "provider": who,
            "text": msg.content or "",
            "calls": [f"{c.function.name}({c.function.arguments})" for c in msg.tool_calls or []],
        }
        if BACKEND == "opencode":
            from evals.opencode_go import cost

            s.cost = cost(reply)
        else:
            s.cost = float((reply.usage.model_extra or {}).get("cost") or 0)
        if reply.choices[0].finish_reason == "length":
            # Without this, a reply cut off mid-thought looks like an agent with nothing to say.
            raise RuntimeError("the model's reply was cut off at max_tokens")
        return msg


_JSON = {str: "string", int: "integer", float: "number", bool: "boolean"}


def schema(fn) -> dict:
    """A tool definition from a function's signature and docstring. `world` stays hidden."""
    hints, props = typing.get_type_hints(fn), {}
    for name in inspect.signature(fn).parameters:
        if name == "world":
            continue
        t = hints[name]
        if typing.get_origin(t) is list:
            props[name] = {"type": "array", "items": {"type": _JSON[typing.get_args(t)[0]]}}
        else:
            props[name] = {"type": _JSON[t]}
    params = {"type": "object", "properties": props, "required": list(props)}
    about = {"name": fn.__name__, "description": inspect.getdoc(fn), "parameters": params}
    return {"type": "function", "function": about}


async def react(
    role: str, system: str, brief, tools: list, world, max_turns: int = 40, gate=None
) -> str:
    """Run one agent until it answers without calling a tool.

    `gate(world)` is the finish gate: it returns None when the world is in a state the agent may
    hand over, or a sentence saying what is still missing. A rejected finish is sent back to the
    agent, never accepted. It must only check what the environment could check for you; never
    tell the agent whether its answers are right.
    """
    by_name = {t.__name__: t for t in tools}
    specs = [schema(t) for t in tools]

    async def act(call) -> dict:
        try:
            args = json.loads(call.function.arguments or "{}")
            result = await by_name[call.function.name](world, **args)
            text = result if isinstance(result, str) else json.dumps(result)
        except ConnectionError:
            raise
        except KeyError as e:
            text = f"ERROR: not found: {e}"
        except Exception as e:  # the agent sees the error and may recover
            text = f"ERROR: {type(e).__name__}: {e}"
        return {"role": "tool", "tool_call_id": call.id, "content": text}

    with ae.span("agent", role, brief) as me:
        new = [{"role": "system", "content": system}, {"role": "user", "content": brief}]
        messages = list(new)
        for _ in range(max_turns):
            msg = await chat(messages, specs, new)
            said = msg.model_dump(exclude_none=True, include={"role", "content", "tool_calls"})
            said.setdefault("content", "")  # content=None is not accepted by every endpoint
            messages.append(said)
            if not msg.tool_calls:
                trouble = gate(world) if gate else None
                if not trouble:
                    me.output = msg.content or ""
                    return me.output
                with ae.span("gate", "finish gate", trouble) as g:
                    g.output = {"sent_back": trouble, "rejected answer": msg.content or ""}
                new = [{"role": "user", "content": f"Not finished. {trouble}"}]
                messages += new
                continue
            new = list(await asyncio.gather(*(act(c) for c in msg.tool_calls)))
            messages += new
        raise RuntimeError(f"{role} did not finish in {max_turns} turns")
