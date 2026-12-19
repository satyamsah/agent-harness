# A guided tour of a real harness — `strands-agents/harness-sdk`

This is a **reading tour** of a production harness (the Strands harness, by the
Strands team at AWS, Apache-2.0), kept here so the audience can walk a real
codebase after building the six layers by hand. Run order: do the hands-on
layers first, then this.

> **What's here.** Only the harness itself, in all three languages it ships in —
> `harness-py/` (Python), `harness-rs/` (Rust), `harness-ts/` (TypeScript) — plus
> the project's own docs (`README.md`, `AGENTS.md`, `CLAUDE.md`) and `LICENSE`.
> The underlying Strands *SDK*, the docs website, and git history are **not**
> copied (they're the 120 MB this tour doesn't need). Full repo:
> <https://github.com/strands-agents/harness-sdk>.
>
> **Reading, not running.** These files import the Strands SDK (not included), so
> they won't execute here. The tour is *read the code and map it to your layers*.
> Comment/uncomment is fine for making a point on screen, but don't expect it to
> run — these are interconnected modules, not standalone toys.
>
> **Heads-up for coding-agent users.** This folder keeps Strands' own
> `AGENTS.md` / `CLAUDE.md` files (they're part of what you tour — how a real
> project instructs AI agents). A coding agent opened in this repo may auto-load
> them as context. They describe *Strands'* contributor process, not this
> workshop — ignore them for workshop work, or rename them to `*.md.txt` if they
> get in the way.

---

## Tour stop 0 — the shape: "build an agent harness, control it end-to-end"

**Open:** `README.md` (the "Why Strands" section) and `harness-py/src/strands_harness/agent.py`.

The whole SDK's tagline is literally *"Build an agent harness. Control it
end-to-end."* `create_harness()` (Python) / `createHarness()` (TS) /
`create_harness()` (Rust) returns one preassembled agent — a model loop wrapped
in tools, memory, interventions, sessions, and hooks.

**The point for the room:** this is Module 0 made real. The agent loop is small;
the harness is everything composed around it. There's no single `execute()` — the
guards live in separate seams (tools, interventions, memory policy, sandbox).

**Show this:** the *same files appear in all three languages.* Run:
```bash
ls strands-harness-tour/harness-py/src/strands_harness/
ls strands-harness-tour/harness-rs/strands-harness/src/
ls strands-harness-tour/harness-ts/src/
```
You'll see `agent`, `interventions`, `memory`, `sandbox`, `prompt`, `models`,
`telemetry` in **all three**. The harness's *concerns* are language-independent —
that list is essentially this workshop's syllabus, discovered in the wild.

---

## Tour stops by layer

For each layer: the file to open, what to read, and the line that lands it.

### Layer 1 — Execution boundary → `tools/file_tools.py`
**Open:** `harness-py/src/strands_harness/tools/file_tools.py`
The `read`/`write`/`edit` tools route every file access through
`tool_context.agent.sandbox` — a seam, so the same tool works on the host or in a
locked-down container. **The boundary is an injected object, not an if-statement.**

### Layer 2 — Sandboxing → `_validate_path()` in the same file
**Read:** `_validate_path()`. It rejects non-absolute paths and:
```python
if ".." in re.split(r"[/\\]", path):
    raise ValueError("Invalid path: path traversal is not allowed.")
```
**This is your Layer 2, verbatim, in shipping code.** Note it's paired with the
OS-level sandbox seam above — the `..` check is the courtesy; the container is the
real boundary.

### Layer 3 — Memory → `memory.py`
**Open:** `harness-py/src/strands_harness/memory.py`
Facts distilled every few turns into markdown under `./.agent/memory`, injected
before each turn, persisting across sessions. **Read `_ReadOnlyStore`** — a
subagent gets a memory view it can *search* but not *write*. That's Layer 3
composed with capability-restriction: a delegate reads what's known without
polluting the store. Also: the `add_memory` write tool is **off by default**.

### Layer 4 — Verification / least privilege → `memory.py` + `interventions.py`
The recurring pattern: **remove the capability, don't ask nicely.** `_ReadOnlyStore`
*omits* write methods and `get_tools` entirely, because "a store-native tool is an
unbounded surface we can't guarantee is read-only." Capability beats permission —
your Layer 4 lesson, applied for real.

### Layer 5 — Human approval → `interventions.py`
**Open:** `harness-py/src/strands_harness/interventions.py`
The `off`/`ask`/`smart` preset block is your allow/deny/**ask** gate:
- `ask` → escalate every call to a human (`HumanInTheLoop`)
- `smart` → an LLM risk classifier decides *which* calls to escalate
- a `.cedar` path → formal policy-as-code authorization
**Your three-way gate, plus a classifier and policy-as-code.**

### Layer 6 — Context / cost → `tools/subagent.py`
**Open:** `harness-py/src/strands_harness/tools/subagent.py`
Its description *is* Layer 6: *"Delegate a self-contained task to a subagent that
runs in its own context and returns a final report ... Do not poll."* In
`agent.py`, `_ALWAYS_BACKGROUND_TOOL_NAMES = {"subagent"}` keeps the subtask's work
out of the parent's turn. **Plus a `max_depth` guard** — subagents can't recurse
forever (a real failure mode the toy skips).

---

## Five things this real harness does that the toys don't

Good closing discussion — the honest "teaching vs production" gaps:

1. **Enforcement is spread across seams, not one `execute()`** — tools, sandbox,
   memory policy, interventions each own a slice.
2. **The sandbox is an injected object (host/container), not a path check.**
3. **Capability removal over permission checks** — read-only stores drop write
   methods entirely.
4. **Termination guards** — `max_depth` on subagents, background execution,
   explicit shutdown flush for memory.
5. **Policy-as-code approvals** — Cedar + an LLM classifier, not just a hand rule.

---

## A 10-minute live path (suggested order)

1. `ls` the three `harness-*` src dirs side by side → "same concerns, three languages."
2. `file_tools.py` `_validate_path()` → "the `..` check you wrote."
3. `interventions.py` `off`/`ask`/`smart` → "your allow/deny/ask, plus a classifier."
4. `subagent.py` description + `max_depth` → "your context distillation, plus a recursion guard."
5. Close on the five gaps above: **the harness is a set of seams, each answering
   one of the questions you now know to ask.**

(A written findings version is in `docs/reading-a-real-harness.md`.)

---

## License / attribution

`strands-agents/harness-sdk` is Apache-2.0; see `LICENSE.APACHE` and `NOTICE` in
this folder. Only the harness source + project docs are reproduced here, unmodified
except for omitting the SDK, website, and build artifacts.
