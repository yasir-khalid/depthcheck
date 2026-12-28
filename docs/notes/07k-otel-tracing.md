# 07k — OTel and agent tracing conventions

## Repos studied

- **open-telemetry/semantic-conventions** (GenAI part), commit `56cac97`, Apache-2.0, Markdown/YAML (~14 MB: `docs/gen-ai/`, `model/gen-ai/`). Vendor-neutral GenAI telemetry.
- **phoenix** (Arize), commit `f404bfab`, Elastic License 2.0, Python/TypeScript (~160 MB). Tracing/eval platform on OpenInference spans (`packages/phoenix-evals`); `packages/phoenix-client/.../helpers/atif/` converts Agent Trajectory Interchange Format into span trees.
- **langfuse**, commit `43c522f8`, MIT (parts of `ee/` commercial), TypeScript (~135 MB). Tracing/eval platform; OTel ingestion in `packages/shared/src/server/otel/`.
- **langsmith-sdk**, commit `290f06a6`, MIT, Python/JS (~28 MB). Client SDK: run trees and evaluation experiments.
- **pydantic-ai**, commit `659d2d62`, MIT, Python (~642 MB). Agent framework emitting OTel GenAI spans (`.../models/instrumented.py`, `.../capabilities/instrumentation.py`).
- **mlflow**, commit `1f18cfbb`, Apache-2.0, Python (~664 MB; read `mlflow/entities/` only). OTel spans and assessments.

## Architecture

- **semconv**: attribute registry per signal. Agent spans: `gen_ai.operation.name` (`invoke_agent`, `invoke_workflow`, `execute_tool`, `chat`, ...), `gen_ai.agent.name`, `gen_ai.conversation.id`, `gen_ai.tool.name`, `gen_ai.tool.call.id/arguments/result`, `gen_ai.usage.*`. The only eval concept is the `gen_ai.evaluation.result` event (name, score, label, explanation).
- **pydantic-ai**: no evaluators. A run is `invoke_agent {agent}` → `chat {model}` → `execute_tool {tool}` spans (formats v2–v6); run usage is renamed `gen_ai.aggregated_usage.*` by default "to prevent double-counting in observability backends that aggregate span attributes across parent and child spans".
- **phoenix**: OpenInference spans (`openinference.span.kind`, `tool.name`, `input.value`, `output.value`, `llm.token_count.*`, `llm.cost.total`); datasets and experiments apply evaluators returning score/label/explanation; ATIF import builds AGENT → (AGENT per turn) → CHAIN → LLM/TOOL trees.
- **langfuse**: observations typed SPAN, EVENT, GENERATION, AGENT, TOOL, CHAIN, RETRIEVER, EVALUATOR, EMBEDDING, GUARDRAIL (`.../domain/observations.ts`). Evaluators (LLM or code) map fields to variables and run online; scores are numeric, categorical or boolean with reasoning (`.../evals/outputDefinition.ts`). OTel ingestion classifies spans by priority-ordered mappers.
- **langsmith-sdk**: run trees (`run_type` llm/chain/tool/..., inputs/outputs, events, `dotted_order` sort key). Evaluation = examples + experiments; `RunEvaluator` returns `EvaluationResult(key, score, comment, correction, source_run_id, target_run_id)` (`python/langsmith/evaluation/evaluator.py`); stats are server-side.
- **mlflow**: OTel spans with `SpanType` (LLM, CHAIN, AGENT, TOOL, WORKFLOW, TASK, GUARDRAIL...); assessments split `Feedback` (judge) from `Expectation` (truth) in `mlflow/entities/assessment.py`.

## Best ideas to take

1. **Classify spans by ordered fallbacks, not one attribute** (`langfuse/.../otel/ObservationTypeMapper.ts`): own key, `openinference.span.kind`, `gen_ai.operation.name`, then tool attributes — "unfortunately, Pydantic does not set the gen_ai.operation.name attribute on tool calls". We read only `gen_ai.operation.name`, so OpenInference spans and operation-less tool spans become `step` and vanish from `requires`/`never`.
2. **Count usage only on inference spans** (`docs/README.md:345-358`: sum `gen_ai.usage.*` where "gen_ai.operation.name in (chat, generate_content, text_completion, realtime_inference)"; `langfuse/.../OtelIngestionProcessor.ts:3165-3174`: skip usage on `invoke_agent`). Our "zero any span with a token-bearing descendant" rule also erases an outer `chat` span's own tokens and ignores cache/reasoning detail.
3. **Unwrap canonical tool results and keep the call id** (`docs/gen-ai/registry/spans/gen_ai.execute_tool.md`: result is "an object with the result recorded in `value`, as message parts in `parts`, or both"; `gen_ai.tool.call.id` joins a tool span to the model's `tool_call` part). We store the `value` wrapper as `output` and drop the call id, so result checks fail on semconv-native emitters and announced-but-never-executed calls are invisible.
4. **Errors come from `error.type` and events, not status alone** (`gen_ai.execute_tool.md`: `error.type` when a result object indicates error, e.g. MCP `isError`; `pydantic-ai/.../instrumented.py`: deferrals "are control flow, not errors", span left UNSET). `_otel_row` ignores `error.type` and drops all events: exceptions, `gen_ai.client.inference.operation.details`, `gen_ai.evaluation.result`.
5. **Turns and conversations as first-class structure** (`phoenix/.../atif/_convert.py`: "an AGENT root, an AGENT span per turn in multi-turn conversations, and a CHAIN span per fresh operational step"; "IDs are deterministic, so converting the same trajectory twice yields the same trace"). Our `Span` has nowhere to put `gen_ai.conversation.id`, so imported multi-turn runs lose turn grouping.

## What we should refuse

- **Platform lock-in**: no Postgres/ClickHouse/worker/UI; reject hosted experiment runners and Phoenix's ELv2 server. JSONL reports stay the store.
- **Metric catalogues and reference-tool grading** (`phoenix-evals/.../metrics/`: sentiment, toxicity, PII, refusal, tool selection/invocation): prebuilt judges duplicate `judge(question, show=...)`; grading tool choices against an expected set is reference-trajectory thinking.
- **Per-framework mapper sprawl**: Langfuse's Genkit, Vercel AI SDK and Claude Platform mappings are baggage; take only OTel GenAI, OpenInference and the `gen_ai.tool.*` fallback.
- **Scores that cannot abstain**: Langfuse/LangSmith scores are numbers, labels or booleans; keep `Verdict(passed: bool | None)`.

## Head-to-head with agenticevals

- **vs semconv + Pydantic AI**: they specify emission better than we consume it (call ids, events, conversation ids, `error.type`, deferral ≠ error); we grade and they do not. Simple agent: one decorated call yields a standards-correct trace; agenticevals yields a verdict but has no `to_otel` exporter.
- **vs Phoenix**: better at stored traces, datasets, ready evaluators, multimodal content, trajectory import, replay ids, UI. We are better at world-state outcomes, rules on any path, judge investigation with abstention/calibration, swarm metrics (`critical_steps`, `cross_agent_duplicates`) and zero-dependency CI use. Complex agent: Phoenix shows and scores spans; we grade each worker, the orchestration and the swarm. Simple agent: Phoenix needs a server; ours is a pytest assertion.
- **vs Langfuse**: better at multi-convention ingestion, online evals, score management. Better for us: offline suite correctness, `Report.save`, calibration, intervals, paired `compare`; they have no "undecided", no `validate`/`audit`.
- **vs LangSmith**: better run ordering and provenance (`correction`, `source_run_id`); we are better offline, self-contained, statistical.
- **vs MLflow**: `Feedback` vs `Expectation` beats our single `Verdict`; otherwise a platform against a grader.
- **What we have right**: the `Span` model (agent/llm/tool/message, owner by ancestry, critical path from nesting and time) is smaller than every schema above yet sufficient for `each`, `requires`, `never`, `within`; the gap is the OTel boundary.

## One enhancement proposal

**Replace `Trace.from_otel` with a normalizing importer and matching `Trace.to_otel` exporter, adding optional `Span` fields `call_id: str = ""` and `meta: dict[str, Any] = field(default_factory=dict)`** (defaults keep `Run.from_dict`'s `Span(**s)` working). Mapping, reversed for export:

| Span field | OTel GenAI (primary) | Fallback / normalization |
|---|---|---|
| `kind` | `gen_ai.operation.name`: `invoke_agent`/`invoke_workflow`→agent; `execute_tool`/`retrieval`→tool; `chat`/`generate_content`/`text_completion`/`realtime_inference`→llm; other `invoke_*`, `plan`→step | `openinference.span.kind`; `gen_ai.tool.name`/`gen_ai.tool.call.id` without operation→tool |
| `name` | agent `gen_ai.agent.name`; tool `gen_ai.tool.name`; llm `gen_ai.request.model` | strip `"{op} "`; `tool.name`; `llm.model_name` |
| `input` | tool `gen_ai.tool.call.arguments`; else `gen_ai.input.messages` | `input.value`; `langfuse.observation.input` |
| `output` | tool `gen_ai.tool.call.result`, unwrap `value` or join `parts`; else `gen_ai.output.messages` | `output.value`; `langfuse.observation.output` |
| `call_id` | `gen_ai.tool.call.id` | none |
| `error` | status ERROR message, `error.type`, exception event | `langfuse.observation.level`=ERROR |
| `tokens_in/out` | `gen_ai.usage.*` on inference spans only; other totals only if no inference descendant exists; cache/reasoning subsets in `meta`, never added | `llm.token_count.prompt/completion`; `langfuse.observation.usage_details` |
| `cost` | none (no semconv attribute) | `llm.cost.total`; `langfuse.observation.cost_details` |
| `meta` | `gen_ai.conversation.id`, `gen_ai.agent.name` (tool spans, for owner), `gen_ai.request.model`, `gen_ai.response.model`, `gen_ai.provider.name` | `session.id`, `metadata.agent_name` |

**Offline test**: OTLP-JSON dict fixtures in `tests/test_trace.py` like `test_from_otlp_json` (no `opentelemetry` import, no network): semconv-native (wrapped result, call id, `error.type`, event-only exception), Pydantic AI (JSON-string args, `gen_ai.aggregated_usage.*`), OpenInference/Phoenix (`openinference.span.kind`, `input.value`, `llm.cost.total`), Langfuse (`langfuse.observation.type`). Assert kinds, names, owners, unwrapped output, call-id join, single-counted tokens, conversation id in `meta`, and that `Trace.from_otel(json.loads(json.dumps(trace.to_otel())))` preserves ids, kinds, parents, inputs, outputs, tokens; existing OTel tests remain as regressions.

**4-line summary of the best find**

1. OTel GenAI defines `gen_ai.tool.call.id` and a wrapped `{"value": ...}` tool result; our importer reads neither correctly.
2. The spec and Langfuse/Pydantic AI all count usage from inference spans only — our "zero any ancestor with usage" rule is the wrong shape.
3. Phoenix's ATIF converter is the best model of a modern agent tree: AGENT root, AGENT per turn, CHAIN per step, LLM/TOOL children, deterministic ids.
4. Cheapest high-value change: normalizing `from_otel` + `to_otel` with `Span.call_id`/`Span.meta`, testable offline on OTLP-JSON fixtures.
