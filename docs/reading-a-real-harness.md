# Reading a real harness — findings from `strands-agents/harness-sdk`

A guided read of a **shipping, production harness** (the Strands Harness SDK, by
the Strands team at AWS, Apache-2.0) against the six layers this workshop builds
by hand. The point: every slot you built as a toy exists in real code — and the
real version adds production concerns the toy leaves out.

> **Where to read along.** The harness source is in this repo under
> `strands-harness-tour/` (Python, Rust, and TypeScript ports). Paths below are
> under `strands-harness-tour/harness-py/src/strands_harness/`. For a stop-by-stop
> presenting order, see `strands-harness-tour/TOUR.md`; this doc is the written
> findings behind it.
>
> This is a **reading** exercise, not a run. The code imports the Strands SDK
> (not included) and needs a key/AWS wiring; the goal is to read how it's
> structured, not to execute it.

---

## The shape: one `create_harness()` composes everything

`agent.py` — `create_harness()` returns a plain `strands.Agent` wired with a
model loop, tools, memory, interventions, sessions, and plugins. This is the
real version of Module 0's point: the agent loop is small; **the harness is
everything you compose around it**, and every default is overridable.

> *"It composes the SDK's building blocks (a model loop, tools, just-in-time
> context assembly, sessions, hooks, and more) into one agent with sensible,
> tested defaults."* — the SDK README

Notice there is no monolithic `execute()` like our toy — the enforcement is
spread across **tools, interventions, memory policy, and the sandbox seam**.
That's the real lesson: the harness isn't one function, it's a set of seams.

---

## Layer-by-layer findings

### Layer 1 — Execution boundary → tools routed through a `sandbox` seam
`tools/file_tools.py`. The `read`/`write`/`edit` tools don't touch the host
directly; they route through `tool_context.agent.sandbox` — the same seam the
SDK's own editor uses, so behaviour is identical on host or container.

**What the toy teaches:** a guard function runs before the tool.
**What the real code adds:** the boundary is a *seam* (the sandbox object), so
the same tool code works whether the backend is the local FS or a locked-down
container. You swap the sandbox, not the tool.

### Layer 2 — Sandboxing → `_validate_path()`, your lesson verbatim
`tools/file_tools.py`, `_validate_path()`:
```python
if ".." in re.split(r"[/\\]", path):
    raise ValueError("Invalid path: path traversal is not allowed.")
```
This is **exactly** the workshop's Layer 2 — reject `..` traversal — in shipping
code. It also requires absolute paths and handles both POSIX and Windows
separators.

**What the real code adds:** it's paired with the OS-level `sandbox` seam
(above). The in-code `..` check is the *first* line; the container the sandbox
runs in is the one that actually holds — exactly the "permission rules are not a
security boundary" caveat from the workshop.

### Layer 3 — Memory → file-backed, distilled, and **read-only for subagents**
`memory.py`. Facts are distilled every few turns into markdown under
`./.agent/memory`, injected before each user turn, and persist across sessions —
the real version of the workshop's `disk` slot (and it even *distills*, like a
mix of Layer 3 and Layer 6).

**What the real code adds (the striking part):** a subagent gets a **read-only
view** of memory (`_ReadOnlyStore`) — it can *search* shared memory but cannot
*write* to it, "so the delegate's manager can neither extract nor write." That's
Layer 3 (memory) composed with Layer 4's capability-restriction idea: a delegate
reads what's known without promoting its throwaway subtask into the store.

Also note: the write tool `add_memory` is **off by default** — the agent recalls
automatically but doesn't get a self-write tool. Capability, not trust.

### Layer 4 — Verification / least privilege → capability removal, not promises
Seen across `memory.py` and `subagent.py`: the pattern isn't "ask the component
to behave," it's "don't give it the capability." The read-only memory store
*omits* `get_tools` entirely because "a store-native tool is an unbounded
surface we can't guarantee is read-only." That's the strongest form of the
workshop's Layer 4 lesson (capability beats permission), applied for real.

### Layer 5 — Human approval → `interventions.py`, three-way + policies
`interventions.py` maps a preset keyword to an approval handler:
- `off` → no gate
- `ask` → `HumanInTheLoop(ask=...)` — **escalate every call to a human**
- `smart` → `HumanInTheLoop(classifier=True, ...)` — an **LLM risk classifier**
  decides which calls to escalate
- a `.cedar` path → a **Cedar policy** (formal allow/deny authorization)
- any other string → a natural-language risk policy used as the classifier's prompt

**What the toy teaches:** allow / deny / **ask** (escalate to a human).
**What the real code adds:** the same three-way idea, plus (a) an LLM classifier
that decides *when* to ask, and (b) formal policy-as-code (Cedar). The "ask"
callback is pluggable (stdio, a Slack callback, interrupt/resume) — the
workshop's `interactive` vs `batch` is the simplest case of this.

### Layer 6 — Context / cost → the subagent tool, with a depth guard
`tools/subagent.py`. Its description is the workshop's Layer 6 in one line:
> *"Delegate a self-contained task to a subagent that runs in its own context
> and returns a final report ... Do not poll for progress or redo its work."*

And in `agent.py`: `_ALWAYS_BACKGROUND_TOOL_NAMES = {"subagent"}` — the
subagent always runs in the background so its intermediate work stays out of the
parent's turn. **That is the whole cost lever from Layer 6.**

**What the real code adds:** a `max_depth` budget so subagents can't recurse
forever (a real failure mode the toy doesn't cover), and context modes
(`none`/`all`/`no_tools`) controlling how much the child inherits — isolation is
a dial, not a default.

---

## Five things the real harness does that the workshop's toys don't

These are the honest "production vs teaching" gaps — each with the file:line to
point at, and *why* it's done that way. (Paths under
`strands-harness-tour/harness-py/src/strands_harness/`.)

**1. Enforcement is spread across seams, not one `execute()`.**
*Where:* `agent.py:538` — the `Agent(...)` call passes `tools`, `memory_manager`,
`interventions`, `session_manager`, `background_tasks` as **separate arguments**;
each is built by its own `resolve_*` function.
*Why:* the toy puts every guard in one `execute()`. Real concerns have different
owners and lifecycles, so each is an independent seam you can swap or disable
without touching the others. There is no single chokepoint — there are five.

**2. The sandbox is an injected object (host or container), not a path check.**
*Where:* `tools/file_tools.py:112` — `await tool_context.agent.sandbox.read_file(path)`;
the tool never calls `open()` on the host. `agent.py:206` even drops the sandbox's
own vended tools so everything routes through the one seam.
*Why:* a path check only stops strings you inspect. An injected sandbox can be the
local FS *or* a locked-down container, and the same tool code works against either
— you change the sandbox, not the tool. The `..` check is the courtesy; the
container is the wall.

**3. Capability removal over permission checks.**
*Where:* `memory.py:109` `class _ReadOnlyStore` — it *omits* the write methods and
`get_tools` entirely (comment: "a store-native tool is an unbounded surface we
can't guarantee is read-only"); `memory.py:83` swaps a writable store for the
read-only view when a subagent borrows it.
*Why:* a permission check is one bug away from a leak. Removing the method means
there is nothing to bypass — a subagent *cannot* write to shared memory because
the capability doesn't exist on its store. "Not able to," not "not allowed to."

**4. Recursion / termination guards.**
*Where:* `defaults.py:34` `DEFAULT_SUBAGENT_MAX_DEPTH = 2` (used at
`tools/subagent.py:92`); `agent.py:72` `_ALWAYS_BACKGROUND_TOOL_NAMES = {"subagent"}`;
`agent.py:382` / `memory.py:9` explicit `shutdown()` to flush pending memory.
*Why:* a single-shot toy never hits these. Subagents can spawn subagents forever
→ `max_depth` caps it. A subagent's chatter would flood the parent's turn → it
runs in the background. Memory extraction is async → a flush on shutdown so a
mid-write exit doesn't lose it.

**5. Policy-as-code for approvals.**
*Where:* `interventions.py` — a `.cedar` path loads `CedarAuthorization` (line 34);
a natural-language string becomes an `LLMClassifierConfig` prompt (line 13); the
`off`/`ask`/`smart` presets map to `HumanInTheLoop` (line 25).
*Why:* the toy's rule is hand-written (`if amount > 1000`). "When to ask a human"
doesn't scale as buried code — real systems make it a policy you version and
evolve: a formal Cedar authorization file (auditable, IAM-like), or an LLM
classifier judging each call against a rubric.

---

## How to use this in the workshop (optional "read real code" segment, ~10 min)

After the six hands-on layers, open these three files and read them against the
slots the room just built. One file, one "oh, that's my layer" moment:

1. `tools/file_tools.py` → `_validate_path()` — "the `..` check you wrote, shipped."
2. `interventions.py` → the `off`/`ask`/`smart` block — "your allow/deny/ask, plus a classifier."
3. `tools/subagent.py` → the description + `max_depth` — "your context distillation, plus a recursion guard."

Then land the closing point: **the harness is not one clever function — it's a
set of seams, each answering one of the questions you now know to ask.** The
workshop taught the questions; this is what the answers look like at scale.

---

## Provenance

`strands-agents/harness-sdk` is Apache-2.0. The harness source (all three
language ports) is in `strands-harness-tour/` with its LICENSE/NOTICE kept; the
underlying SDK, docs site, and git history are not copied. Full repo:
<https://github.com/strands-agents/harness-sdk>.
