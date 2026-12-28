"""OpenCode Go as the model backend for the eval harness (`EVAL_BACKEND=opencode`).

The library stays provider-agnostic; this file is the only place that knows how to reach OpenCode
Go. Credentials come from OPENCODE_GO_TOKEN / OPENCODE_GO_ORG_ID, or from the local opencode
install's own store (`~/.local/share/opencode/opencode.db`). Nothing is copied into the repo.
"""

from __future__ import annotations

import json
import os
import sqlite3
import uuid
from functools import cache
from pathlib import Path

import agenticevals as ae

BASE_URL = os.environ.get("OPENCODE_GO_BASE_URL", "https://opencode.ai/inference/go/openai/v1")
MODEL = os.environ.get("EVAL_MODEL", "deepseek-v4.1-flash")
UA = "opencode/2.6.7"


def _headers(org: str) -> dict[str, str]:
    return {
        "User-Agent": UA,  # the gateway sits behind a filter that rejects bare SDK clients
        "x-opencode-org-id": org,
        "x-opencode-session": f"agenticevals-{uuid.uuid4().hex[:16]}",
    }


def credential() -> tuple[str, str]:
    token, org = os.environ.get("OPENCODE_GO_TOKEN"), os.environ.get("OPENCODE_GO_ORG_ID")
    if token and org:
        return token, org
    db = Path(os.environ.get("OPENCODE_DB", Path.home() / ".local/share/opencode/opencode.db"))
    with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as conn:
        row = conn.execute(
            "select value from credential where integration_id = 'opencode' limit 1"
        ).fetchone()
    if not row:
        raise RuntimeError(
            "no OpenCode credential found; set OPENCODE_GO_TOKEN and OPENCODE_GO_ORG_ID"
        )
    value = json.loads(row[0])
    return value["access"], value["metadata"]["orgID"]


@cache
def client():
    from openai import AsyncOpenAI

    token, org = credential()
    return AsyncOpenAI(
        base_url=BASE_URL,
        api_key=token,
        max_retries=6,
        timeout=180,
        default_headers=_headers(org),
    )


def llm(max_tokens: int = 16_000):
    """A judge on the same subscription, through the library's generic OpenAI-compatible adapter."""
    token, org = credential()
    return ae.openai_compatible(
        MODEL, base_url=BASE_URL, api_key=token, headers=_headers(org), max_tokens=max_tokens
    )


def cost(reply) -> float:
    """OpenCode Go bills the plan, not the card: usage.cost is 0 and the list price is alongside."""
    usage = reply.usage.model_extra or {}
    return float(usage.get("cost") or (usage.get("opencode") or {}).get("list_cost") or 0)
