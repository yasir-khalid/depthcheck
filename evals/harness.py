"""A small, real agent loop on OpenRouter, instrumented with agenticevals.

This is the system under test, not part of the library. Every suite builds its agents from
`react`: one agent is one call, a team is several, a swarm is a tool that makes more.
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

MODEL = os.environ.get("EVAL_MODEL", "deepseek/deepseek-v4.1-flash")
providers: Counter[str] = Counter()  # who actually served each call


class ProviderDown(ConnectionError):
    """OpenRouter gave up after retries. A ConnectionError, so the trial is marked invalid."""


@cache
def client() -> AsyncOpenAI:
    return AsyncOpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=os.environ["OPENROUTER_API_KEY"],
        max_retries=6,
        timeout=180,
    )


async def chat(messages: list[dict], tools: list[dict], new: list[dict]):
    """One model call, recorded as one span. `new` is what this call adds to the conversation."""
    with ae.span("llm", "model", new) as s:
        try:
            reply = await client().chat.completions.create(
                model=MODEL,
                messages=messages,
                max_tokens=32_000,
                extra_body={"usage": {"include": True}},
                **({"tools": tools} if tools else {}),
            )
        except (APIConnectionError, APIStatusError) as e:
            if getattr(e, "status_code", None) in (400, 413):
                raise  # too long or malformed: the agent's own doing, not an outage
            raise ProviderDown(str(e)) from e
        if not reply.choices:
            raise ProviderDown(f"empty reply: {reply.model_extra}")
        providers[(reply.model_extra or {}).get("provider", "?")] += 1
        msg = reply.choices[0].message
        s.tokens_in, s.tokens_out = reply.usage.prompt_tokens, reply.usage.completion_tokens
        s.cost = float((reply.usage.model_extra or {}).get("cost") or 0)
        s.output = {
            "stopped": reply.choices[0].finish_reason,
            "provider": (reply.model_extra or {}).get("provider"),
            "text": msg.content or "",
            "calls": [f"{c.function.name}({c.function.arguments})" for c in msg.tool_calls or []],
        }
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


async def react(role: str, system: str, brief, tools: list, world, max_turns: int = 40) -> str:
    """Run one agent until it answers without calling a tool."""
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
            messages.append(
                msg.model_dump(exclude_none=True, include={"role", "content", "tool_calls"})
            )
            if not msg.tool_calls:
                me.output = msg.content or ""
                return me.output
            new = list(await asyncio.gather(*(act(c) for c in msg.tool_calls)))
            messages += new
        raise RuntimeError(f"{role} did not finish in {max_turns} turns")
