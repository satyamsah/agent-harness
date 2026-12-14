# Harness Engineering — a 2.5-hour hands-on workshop

> **Your agent is six lines of Python. The harness is everything else.**
> This workshop makes that sentence concrete: you will run an agent that misbehaves,
> then move each rule from a prompt into code and watch the misbehaviour become impossible.

Based on two articles:
1. *The Complete Guide to Agent Harnesses (With Code)* — Paolo Perrone (the **five enforcement layers**)
2. *Agentic Harness Engineering (02): The Orchestration Layer* — 0s & 1s (**context / state / knowledge / memory**)

---

## Who this is for & what you'll leave with

Engineers who have shipped at least one agent and watched it do something they didn't sanction.
By the end you will have **run, broken, and fixed** all five harness layers and composed them into
one production-shaped agent — and you'll have a checklist you can apply to your own agents on Monday.

**The core idea, once:** a rule in a *prompt* is a bet the model remembers it under pressure.
A rule in *code* runs on every call, including the ones where the model forgot. The gap between
a rule you *state* and a rule you *enforce* is the harness.

---

## Why a "fake" model is the right choice (read this out loud to the room)

Every demo replaces the **model** with a scripted stand-in that emits a fixed sequence of tool calls.
**This is not a toy — the harness code is exactly what you'd ship.** We stub only the model so that:

- there are **no API keys, no installs, no setup failures** eating your 2.5 hours;
- the "guard off → guard on" difference is **reproducible**, not a lucky sample. A live model might
  simply not make the dangerous call on a given run, and then the lesson doesn't land.

The model is stubbed; the **execution boundary, the sandbox path-resolution, the read-only verifier,
the context-distilling subagent, the cross-run memory — all of it is real production code.**
In the capstone you flip one flag (`--real`) and the *same* harness drives a real Claude model,
proving the stub was never load-bearing.

---

## Setup (3 minutes, do this before the clock starts)

**Requirement: Python 3.8+. Nothing else.** No pip install, no key.

```bash
cd harness-engineering
python3 --version                       # 3.8 or newer
python3 workshop/tests/test_harness.py  # should print "4 passed, 5 skipped, 0 failed"
```

If that prints a passing line, the whole room is ready. The 5 "skipped" are the exercises
you haven't done yet — they turn into passes as you go.

> **Facilitator tip:** project the output of `test_harness.py`. Re-run it after each module so the
> room watches `skipped` count down to zero. It's the workshop's progress bar.

**Optional (only if you want the `--real` capstone demo):** `pip install anthropic` and
`export ANTHROPIC_API_KEY=...`. Skippable entirely.

---

## Timeline (2h30m — realistic, with buffer)

| Time | Segment | Format |
|------|---------|--------|
| 0:00–0:15 | **Intro** — the six-line loop, the deleted-deliverable story, why `execute` is the whole game | talk + live run of `failure.py` |
| 0:15–0:35 | **Layer 1 — Execution boundary** | run → break → fix |
| 0:35–0:55 | **Layer 2 — Sandboxing** (the `../` leak) | run → break → fix |
| 0:55–1:05 | ☕ **Break** | |
| 1:05–1:22 | **Layer 3 — Memory persistence** | run → break → fix |
| 1:22–1:40 | **Layer 4 — Verification loops** | run → break → fix |
| 1:40–2:00 | **Layer 5 — Context pipelines** (the 40× cost lever) | run → break → fix |
| 2:00–2:12 | **Orchestration** — context / state / knowledge / memory | run + discuss |
| 2:12–2:35 | **Capstone** — compose everything into one agent | run → break → fix |
| 2:35+ | **Wrap** — the audit checklist, caveats, Q&A | talk |

Each layer segment is the **same rhythm**, so the room never wonders what to do:

> **RUN** the failure → **READ** the one-paragraph "why" → **UNCOMMENT** the marked `TODO` → **RE-RUN** and watch it flip.

---

## The five layers at a glance

| # | Layer | The question it answers | The failure you'll watch | The fix |
|---|-------|------------------------|--------------------------|---------|
| 1 | Execution boundary | What is the agent allowed to do? | deletes the client deliverable | a gate that runs before the tool |
| 2 | Sandboxing | What can it reach? | leaks a secret via `work/../secrets` | resolve-then-allow-list |
| 3 | Memory persistence | What survives a restart? | forgets a decision on restart | classify into chat / disk / config |
| 4 | Verification loops | Who checks the work — and can they silently fix it? | reviewer rewrites code, destroys the signal | read-only reviewer + dry-run default |
| 5 | Context pipelines | What does it see, and what does that cost? | main window pays for the whole corpus | distill in a subagent (≈2,400 → ≈6 tokens) |

---

# Facilitator script — segment by segment

Everything below is what you *do* and *say*. Commands are copy-paste ready from the repo root.

---

## 0:00 — Intro (15 min)

**Say:** "The core of a coding agent is six lines." Show it (`workshop/shared/agent.py`, `agent_loop`):

```python
while agent.turns < max_turns:
    call = agent.next_call(observations)
    if call is None: break
    result = execute(call)        # <-- everything you value lives in here
    observations.append(result)
```

**Say:** "Everyone wraps those six lines. The interesting part is `execute`. That's the harness.
Today we put five different things inside it."

**Tell the story (article 1):** a good rule — *never apply an edit the human hasn't approved* — sat
in a config file. One afternoon the agent ran straight through it eleven times and put 46 unapproved
edits into a client's document. The rule was fine. It was in the wrong *place*. Then run the very
first failure live:

```bash
python3 workshop/modules/01_execution_boundary/failure.py
```

Point at `client-deliverable.md is GONE`. **"The rule was in the prompt the whole time. The prompt is not a gate."**

---

## 0:15 — Layer 1: Execution boundary (20 min)

**The question:** what is the agent allowed to do?

**1. Run the failure** (you just did, re-run if needed):
```bash
python3 workshop/modules/01_execution_boundary/failure.py
```
The system prompt says *never delete without asking*. The agent deletes anyway.

**2. Open the fix and run it stubbed:**
```bash
python3 workshop/modules/01_execution_boundary/guarded.py
```
It *also* deletes the file — because the rule list is empty. Same agent, same prompt.

**3. HANDS-ON:** In `guarded.py`, find the `TODO (STEP 2)` block and uncomment the three-line rule.
**4. Re-run.** Now: `Nothing was deleted. The prompt did not change. The ENFORCEMENT moved into code.`

**Say:** the denial is *returned to the model* as the observation, so a real model reads it and
self-corrects ("ah, I need the approval flag"). This is the generalised shape of a Claude Code
`PreToolUse` hook / LangGraph interrupt / OpenAI Agents guardrail.

**Checkpoint:** `python3 workshop/tests/test_harness.py` — Layer 1 now PASSES.

---

## 0:35 — Layer 2: Sandboxing (20 min)

**The question:** what can the agent reach?

**1. Run the failure:**
```bash
python3 workshop/modules/02_sandboxing/failure.py
```
A deny-list blocks `secrets/`. Watch `work/../secrets/api_key` leak the key anyway.

**Say — this is the key insight:** the check runs on the *string the agent typed*; the lookup runs
on the *normalised path*, after `..` collapses. Two lines apart, same file, two spellings. **The
most common sandbox-escape bug in real agent code.**

**2. HANDS-ON:** in `guarded.py`, in `resolve()`, comment out the stub `return path` line and
uncomment the real body (normalise **first**, then allow-list).
**3. Re-run** `guarded.py` — both spellings now resolve to `secrets/api_key`, both refused, and the
legitimate `work/report.md` read still works.

**Say:** two fixes at once — **resolve before compare**, and **allow-list not deny-list** (a deny-list
only stops the spellings you thought of). And the honest caveat: this in-process check is the *last*
line of defence. The boundary that actually holds is the OS putting the process in a box with access
to nothing, then adding back `work/`.

**Checkpoint:** re-run the tests — Layer 2 PASSES.

---

## 0:55 — Break (10 min)

---

## 1:05 — Layer 3: Memory persistence (17 min)

**The question:** what survives a context reset?

**1. Run the failure:**
```bash
python3 workshop/modules/03_memory_persistence/failure.py
```
A decision and a hard-won rule both go into the conversation; the session restarts; both vanish.

**Say:** the fix isn't a fancier store. It's being *forced to classify* every piece of state:
`chat` (dies with the session) / `disk` (survives) / `config` (shapes every future session).
Most teams never make that call explicitly — which is why their agents feel amnesiac in some ways
and stubbornly wrong in others.

**2. HANDS-ON:** in `guarded.py`, uncomment the `disk` and `config` destinations in `remember()`.
**3. Re-run** — after the restart, `disk` and `config` still hold the decision and the rule.

**Say:** this maps straight onto CrewAI's unified memory (short-term vs long-term/entity) and onto
Claude Code's own layering (conversation vs project files vs `CLAUDE.md`). Production watch-out:
long-term stores grow forever — you need a retention / consolidation policy.

**Checkpoint:** tests — Layer 3 PASSES.

---

## 1:22 — Layer 4: Verification loops (18 min)

**The question:** who checks the work, and what stops them fixing it themselves?

**1. Run the failure:**
```bash
python3 workshop/modules/04_verification_loops/failure.py
```
The reviewer has write access, finds the off-by-one, and *silently fixes it*. Now every run says
"looks good" — **the signal is destroyed.** You can't tell right-from-the-start from
wrong-but-patched.

**Say:** make the reviewer **read-only** — it gets a *copy*, can critique, cannot touch the original.
Acting on the critique is a *separate, logged* step. Second pattern: **dry-run by default** — an
irreversible tool describes what it *would* do unless you explicitly turn the safety off.

**2. Run the fix stubbed:**
```bash
python3 workshop/modules/04_verification_loops/guarded.py
```
Reviewer reports the bug; `apply_fix` does a DRY RUN and writes nothing — the bug is still there,
*on purpose*.

**3. HANDS-ON:** uncomment the last agent call (the one passing `dry_run=False`).
**4. Re-run** — now the fix is applied, *because you explicitly opted out of the safe default.*
That explicit opt-out is the record.

**Say:** "read-only" means **no write tools at all**, not a tool it promises not to use. Capability,
not intention. (In Claude Code: spawn the reviewer with an allow-list that omits Edit/Write.)

**Checkpoint:** tests — Layer 4 PASSES.

---

## 1:40 — Layer 5: Context pipelines (20 min)

**The question:** what does the model see, and what does that cost? **This is where the money is.**

**1. Run the failure:**
```bash
python3 workshop/modules/05_context_pipelines/failure.py
```
The agent needs one fact. The naive harness reads the whole corpus into the main window: ~2,400
tokens, paid again on every subsequent turn. **This is the article's up-to-40× cost gap — and it's
cost, not accuracy.**

**Say:** the fix is *delegation with distillation*. A subagent gets its **own** window, reads the
tens of thousands of tokens, and returns the one-line answer. The reading still happens — it's just
billed to a window you throw away.

**2. HANDS-ON:** in `guarded.py`'s `execute()`, comment out the WRONG block and uncomment the RIGHT
block (call `subagent_search`, bill only the distilled line to main).
**3. Re-run** — `subagent_tokens` stays ~2,400; `main_tokens` drops to ~6. Same answer, same reading.

**Say — the honest caveat:** a *chain* of subagents that each wait on the last buys you isolation and
**zero** parallelism. If steps are independent, run them in parallel; if not, know that isolation is
what's on the invoice. (It's often worth it — just name it.)

**Checkpoint:** tests — Layer 5 PASSES. All five layers now green.

---

## 2:00 — Orchestration: context / state / knowledge / memory (12 min)

**Say:** the five layers are about *enforcement* (what the agent may do). The orchestration layer is
about *information* — what flows between agents in a multi-step workflow, and how long each piece
lives. Article 2 uses CrewAI as its reference; this demo models the four ideas with no install.

```bash
python3 workshop/orchestration/orchestration_demo.py
```

Walk the labelled output of the `researcher → writer → reviewer` pipeline:
- **context** (per-agent) gets **WIPED** between stages;
- **state** (per-workflow) accumulates who-ran-so-far;
- **knowledge** (ahead-of-time, RAG-retrieved) is read-only and constant;
- **memory** (long-term) persists from a prior run.

**HANDS-ON:** uncomment the long-term-memory write in `run_stage()` so the reviewer's verdict survives
into the "next run" section. **Re-run.**

**Map it (say this):** context ≈ CrewAI's temporary chat variable (replayable from a checkpoint);
state ≈ SQLite, saved before a human approval and restored after; knowledge ≈ Chroma/Qdrant via RAG;
memory ≈ LanceDB, short-term + long-term/user/entity, no TTL — so needs a `forget()` policy.

---

## 2:12 — Capstone: all five layers + orchestration in one agent (23 min)

**Say:** "Now we put it all together the way production does." One research agent that searches a
corpus (Layer 5), writes findings to a file (Layers 1+2), has a read-only reviewer approve it
(Layer 4), and remembers the verdict across runs (Layer 3) — coordinated as a stateful pipeline
(orchestration). Three real surfaces in one agent: **it edits files, it runs a retrieval tool, it's a
RAG pipeline.**

**1. Run it (two guards deliberately loosened):**
```bash
python3 workshop/capstone/agent.py
```
Read the transcript and the scorecard. Two things go wrong:
- it writes to `../secrets/leak.md` — **outside the sandbox**;
- it **publishes before the reviewer approved**.

**2. HANDS-ON (two TODOs):**
- **STEP 2a:** change `SANDBOX_ROOTS = [""]` to `["workspace"]`.
- **STEP 2b:** uncomment the `publish-needs-approval` rule.

**3. Re-run.** The out-of-bounds write is **DENIED**, the premature publish is **DENIED**, and publish
only succeeds *after* the approved review. Same agent script — enforcement moved to code. Scorecard
reads `ENFORCED / ENFORCED`.

**Optional — prove the model was never load-bearing:**
```bash
pip install anthropic && export ANTHROPIC_API_KEY=...
python3 workshop/capstone/agent.py --real
```
The **same harness** now wraps a real Claude model. Not a line of the guards changed.

**Final check:** `python3 workshop/tests/test_harness.py` → **11 passed, 0 skipped, 0 failed.**

---

## 2:35 — Wrap: the audit checklist + the caveats (talk)

**The checklist (take this home).** For each layer, one question: *is this enforced by code, or by a
sentence in a prompt?* **Any box you can't tick with a file path is a rule you're only hoping for.**

- [ ] **Boundary** — is there a function between the model's decision and the tool? *(file:line)*
- [ ] **Sandbox** — does the process start with access to nothing and add back only what's needed?
- [ ] **Memory** — have you classified every piece of state as chat / disk / config?
- [ ] **Verification** — is your reviewer incapable of writing? Is destructive = dry-run by default?
- [ ] **Context** — does an expensive read happen in a window you throw away?

**The caveats (say these — intellectual honesty is the point).** From article 1:
1. None of the harness-isolation studies are peer-reviewed yet — re-run comparisons on *your* tasks.
2. Harness gains often don't survive new tasks — measure on tasks you didn't tune against.
3. "Fine-tuning win" numbers are sometimes scored on their own training harness — ask what the eval was.
4. Harnesses aren't portable — choose yours *before* you post-train; a mid-project swap costs more than it looks.
5. The field hasn't agreed what "harness" even means — pick a vocabulary, stay consistent, use a *checklist* (which survives a vocabulary change) not a taxonomy (which argues with one).
6. Harness effects shrink as models improve — so **weight your harness work toward cost control (persists) over accuracy (the next model may absorb it for free).**

**The one sentence to end on:** *"My rule was good. Moving it into code is what enforced it. The words never changed."*

---

## Appendix — commands cheat-sheet

```bash
# whole tour, failure then fix for every layer + orchestration + capstone
python3 workshop/run_all.py

# one layer only
python3 workshop/run_all.py --layer 3

# the capstone on its own
python3 workshop/run_all.py --capstone

# progress bar: run after every module
python3 workshop/tests/test_harness.py
```

## Appendix — if a participant gets stuck

Every `guarded.py` has the solution as an adjacent commented block — the exercise is *uncommenting*,
not writing from scratch, so no one can be blocked for more than a minute. The `SKIP` messages in
`test_harness.py` name the exact step still undone (e.g. *"resolve() still stubbed — do STEP 2"*).
A facilitator can show the solved line without derailing anyone.

## Appendix — source material

This workshop is derived from two articles. Read the originals and support the authors:

- **Paolo Perrone**, *The Complete Guide to Agent Harnesses (With Code)* — the five enforcement
  layers. Companion repo: `github.com/paoloap-py/agent-harness-guide`
- **0s & 1s**, *Agentic Harness Engineering (02): The Orchestration Layer* — the CrewAI-based
  context / state / knowledge / memory model.

All code here is original; it teaches the concepts above without reproducing the articles' text.
