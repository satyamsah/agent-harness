# third_party/ — real harness code, for reference

A **small, curated** set of source files from a production-grade framework, kept
so you can see how this workshop's layers look in real code. These are
**excerpts for reading, not runnable** — they're lifted out of the package, so
their imports won't resolve standalone. To run the framework, use the bonus
(`workshop/bonus/real_framework.py`) or clone upstream.

The project's LICENSE is included. It is permissive (MIT), which allows
redistribution with attribution.

## pydantic/pydantic-ai  (MIT)

[github.com/pydantic/pydantic-ai](https://github.com/pydantic/pydantic-ai)
— a production agent framework. These are the **right modules** for each
concept, but they're large framework internals, not tidy snippets — skim them
for the shape, don't expect a clean teaching example:

| File | Maps to |
|------|---------|
| `src/tool_manager.py` | **Layer 1** — the execution boundary around tool calls |
| `src/result.py` | **Layer 4** — output validation / verification |
| `src/usage.py`, `src/settings.py` | **Layer 6** — token/cost accounting and limits |

> Want to *see* pydantic-ai actually run these layers, not just read them?
> `workshop/bonus/real_framework.py` drives the live framework on a real task.

## Related, referenced by link only

- **[strands-agents/harness-sdk](https://github.com/strands-agents/harness-sdk)**
  (Apache-2.0) — an agent-harness SDK whose files read remarkably close to this
  workshop's layers: `interventions.py` (human approval / `HumanInTheLoop`),
  `memory.py` (file-based memory), `subagent.py` (context distillation). Worth a
  read if you want a second real example; not vendored here.
- **[NirDiamant/agents-towards-production](https://github.com/NirDiamant/agents-towards-production)**
  — good tutorials, but a **non-commercial** custom license, so link only.

## Attribution

The workshop's own code (`workshop/`) is original. Files in `third_party/` belong
to their respective authors under the license above; the only change made during
vendoring was selecting individual files out of the package.