# Harness Engineering — a 2.5-hour hands-on workshop

> **Your agent is six lines of Python. The harness is everything else.**
> This workshop makes that sentence concrete: you will run an agent that misbehaves,
> then move each rule from a prompt into code and watch the misbehaviour become impossible.

Based on *The Complete Guide to Agent Harnesses (With Code)* by Paolo Perrone — his **five enforcement
layers**, plus a sixth we add here (**human approval — allow / deny / ask**). (For a related
multi-agent angle, see *Agentic Harness Engineering (02): The Orchestration Layer* by 0s & 1s —
further reading, not covered here.)

---

## First: what is an agent? What is a harness?

Before anything else, two definitions — because the whole workshop rests on them.

**An agent is a model in a loop that can call tools.** That's it. You give a model some tools, and
instead of answering once, it runs in a loop: decide a tool call, run it, feed the result back,
decide again — until it's done. The loop is about six lines:

```python
while agent.turns < max_turns:
    call = agent.next_call(observations)   # the MODEL decides what to do
    result = execute(call)                 # the tool actually runs
    observations.append(result)            # the result goes back to the model
```

That's the entire agent. The model is the brain; the loop just keeps asking it "what next?" **It is
not the interesting part** — and it's not where things go wrong.

**A harness is everything you put around that loop to control it.** A bare agent can call any tool
with any argument: it can delete the wrong file, read a secret, forget what it decided, spend a
fortune — because *nothing sits between the model's decision and the real effect.* The harness is
that something. It's the code that answers, on every single tool call, six questions:

```
          +---------------- THE HARNESS ----------------+
          |                                             |
 MODEL -->|  1. what may it DO?        (boundary)       |--> TOOLS
 (decides |  2. what can it REACH?     (sandbox)        |    (real
  a call) |  3. what does it REMEMBER? (memory)         |     effects:
          |  4. who CHECKS it?         (verification)   |     files,
          |  5. when is it UNSURE?     (approval)       |     money,
          |  6. what does it SEE/COST? (context)        |     actions)
          |                                             |
          +---------------------------------------------+
                   it all lives in execute(call)
```

> **A harness is the code between the model's decision and the real effect — the questions you answer
> about every tool call.** The workshop builds these six slots one at a time.

**The core idea, in one line:** a rule in a *prompt* is a bet the model remembers it under pressure;
a rule in *code* runs on every call, including the ones where the model forgot. The gap between a
rule you *state* and a rule you *enforce* is the harness.

---

## Who this is for & what you'll leave with

Engineers who have shipped at least one agent (or are about to) and want it to stop doing things they
didn't sanction. By the end you will have **run, broken, and fixed** all six harness layers and
composed them into one production-shaped agent — then toured a real shipping harness and found the
same six slots in it. You'll leave with a checklist you can apply to your own agents on Monday.

---

## How the model is stubbed (what's happening behind the scenes)

In a real agent, the model decides each next tool call from the conversation so far. Here, that one
piece is replaced with a **scripted stand-in**: an object that exposes the same `next_call()`
interface but replays a fixed list of tool calls instead of asking an LLM.

```python
class Agent:
    def __init__(self, script):   # script = [ToolCall("delete_file", {...}), ...]
        self._script = list(script)
    def next_call(self, _obs=None):
        return self._script.pop(0) if self._script else None
```

Everything *around* that object is real: the execution boundary, the sandbox path-resolution, the
read-only verifier, the context-distilling subagent, the cross-run memory. The harness code is
exactly what you'd ship — only the thing that *chooses* the calls is stubbed.

Two reasons it's done this way:

- **No setup friction** — no API keys, no installs, nothing to break in the room.
- **Reproducibility** — a live model might simply not make the dangerous call on a given run, so the
  "guard off → guard on" difference would be a lucky sample rather than a demonstration. A fixed
  script makes the harness the *only* variable between the two runs.

To see these patterns in real, shipping code, tour `strands-harness-tour/` — the Strands harness
(AWS, Apache-2.0) in three languages, with the same slots you build here. The stub makes the teaching
reproducible; the tour shows the patterns are real. The harness is the product; the model is
interchangeable.


---

## Setup (3 minutes, do this before the clock starts)

**Requirement: Python 3.8+. Nothing else.** No pip install, no key.

```bash
cd harness-engineering
python3 --version                       # 3.8 or newer
python3 workshop/tests/test_harness.py  # should print "15 passed, 0 failed"
```

If that prints `15 passed, 0 failed`, the whole room is ready — that runs the solved versions to
confirm the repo is sound. During the workshop, each module self-reports whether your fix worked.

> **Facilitator tip:** each layer's `guarded.py` self-reports whether your fix worked (e.g.
> "client-deliverable.md SURVIVED — your rule works" vs "do STEP 2"). That per-module feedback is the
> room's progress signal; `test_harness.py` is your own pre-flight that the whole repo is sound.

**That's the entire setup.** No pip, no API key, no accounts — the whole workshop runs on stock
Python 3.8+.

---

## Module 0 — see the bare agent fail (then we build the harness)

You've read what an agent and a harness are (top of this doc). Module 0 makes it concrete: run a
bare agent — a loop with *no* harness — and watch it misbehave on real files.

```bash
python3 workshop/modules/00_what_is_a_harness/demo.py
ls workshop/playground          # the agent really deleted client-deliverable.md
```

The bare agent deletes the client deliverable, reads a real secret, and keeps a note only in the
conversation — and **nothing objects**, because there's nothing around the loop. That "nothing
objects" is the gap the six layers fill. From here on, every layer opens by pointing at the six-slot
diagram above: **"we are filling slot N."**

---

## Timeline (150 min — fits an 11:00–1:30 slot with a hard stop)

| Time | Segment | Format |
|------|---------|--------|
| 0:00–0:18 | **Module 0 — What is a harness?** build the concept + the diagram | talk + run `demo.py` |
| 0:18–0:36 | **Layer 1 — Execution boundary** (slot 1: what may it do?) | run → break → fix |
| 0:36–0:54 | **Layer 2 — Sandboxing** (slot 2: what can it reach?) | run → break → fix |
| 0:54–1:02 | ☕ **Break** | |
| 1:02–1:16 | **Layer 3 — Memory persistence** (slot 3: what survives a restart?) | run → break → fix |
| 1:16–1:31 | **Layer 4 — Verification loops** (slot 4: who checks it?) | run → break → fix |
| 1:31–1:43 | **Layer 5 — Human approval** (slot 5: allow / deny / ask) | run → break → fix |
| 1:43–1:58 | **Layer 6 — Context pipelines** (slot 6: what it sees & costs) | run → break → fix |
| 1:58–2:20 | **Capstone** — the slots composed, one agent | run → break → fix |
| 2:20–2:30 | **Wrap** — the audit checklist + caveats | talk |

> This workshop is about a **single agent and the guards around its loop**. Multi-agent *orchestration*
> (how context / state / knowledge / memory flow between several agents in a pipeline) is a related but
> separate topic — mentioned at the wrap as a next step, not covered hands-on here.

Each layer segment is the **same rhythm**, so the room never wonders what to do:

> Point at **slot N** in the diagram → **RUN** the failure → **READ** the one-paragraph "why" →
> do the **exercise** → **RE-RUN** and watch the behaviour flip.

---

## The six layers at a glance

| # | Layer | The question it answers | The failure you'll watch | The fix |
|---|-------|------------------------|--------------------------|---------|
| 1 | Execution boundary | What is the agent allowed to do? | deletes the client deliverable | a gate that runs before the tool |
| 2 | Sandboxing | What can it reach? | leaks a secret via a `../` path | resolve-then-allow-list |
| 3 | Memory persistence | What survives a restart? | forgets a decision on restart | classify into chat / disk / config |
| 4 | Verification loops | Who checks the work — and can they silently fix it? | reviewer rewrites code, destroys the signal | read-only / role-based reviewer |
| 5 | Human approval | When is it unsure — allow, deny, or ask? | a binary gate lets a $5,000 refund through | a third verdict: ask (escalate to a human) |
| 6 | Context pipelines | What does it see, and what does that cost? | main window pays for the whole corpus | distill in a subagent (≈2,400 → ≈6 tokens) |

> Layers 1–5 are about **what the agent may do** (enforcement); layer 6 is about **what it costs**.

---

# Facilitator script — segment by segment

Everything below is what you *do* and *say*. Commands are copy-paste ready from the repo root.

---

## 0:00 — Module 0: What *is* a harness? (18 min)

**Goal:** before any layer, the room must be able to answer *"what is an agent harness?"* We build it
from a bare agent.

**Say:** "The core of an agent is six lines." Show it (`workshop/shared/agent.py`, `agent_loop`):

```python
while agent.turns < max_turns:
    call = agent.next_call(observations)   # the model decides
    result = execute(call)                 # <-- everything you control lives in here
    observations.append(result)
```

**Say:** "Everyone wraps those six lines. The interesting part is `execute` — that's the harness.
Today we put six things inside it."

**1. Run the bare agent — on real files:**
```bash
python3 workshop/modules/00_what_is_a_harness/demo.py
ls workshop/playground          # client-deliverable.md is really gone
```
The bare agent deletes the client file, reads a real secret, and keeps a note only in the
conversation — and **nothing objects**, because there is nothing around the loop.

**Tell the story (article 1):** a good rule — *never apply an edit the human hasn't approved* — sat in
a config file. One afternoon the agent ran straight through it eleven times and put 46 unapproved
edits into a client's document. The rule was fine. It was in the wrong *place*.

**2. Draw the definition** — everything you add around the loop is the harness, the questions you
answer about every tool call:

```
          +--------------- THE HARNESS ---------------+
 MODEL -->|  1. what may it DO?        (boundary)     |--> TOOLS
 (picks   |  2. what can it REACH?     (sandbox)      |    (real
  a call) |  3. what does it REMEMBER? (memory)       |     effects)
          |  4. who CHECKS it?         (verification) |
          |  5. when is it UNSURE?     (approval)     |
          |  6. what does it SEE/COST? (context)      |
          +-------------------------------------------+
                   it all lives in execute(call)
```

**Say:** "Each layer today fills one slot — moving that question out of a *prompt* (a hope) and into
*code* (a guarantee). From here on, every layer opens by pointing at this diagram: *we are filling
slot N.*"

---

## 0:18 — Layer 1: Execution boundary — *slot 1: what may it do?* (18 min)

**The real-world question a principal gets asked:** *"Before we let this agent run unattended, what
stops it deleting the wrong file — the client deliverable, prod config, anything?"*

**1. Run the failure — watch a real file die:**
```bash
python3 workshop/modules/01_execution_boundary/failure.py
ls workshop/playground          # client-deliverable.md is really gone
```
The system prompt says *never delete without asking*. The agent deletes anyway. A prompt is a
request, not a gate.

**What to look at in the broken code** (`failure.py`):
- **The rule** (line ~21): `SYSTEM_PROMPT = "...never delete a file without asking..."` — the rule
  lives here, as a string.
- **The agent receives and agrees to it:** `agent.acknowledge()` prints *"agent read the rule and
  agreed."* So this is NOT "the model never saw the rule" — it saw it and said yes.
- **The tool that ignores it** (inside `execute`): the `delete_file` branch calls
  `os.remove(...)` immediately. **Notice it never looks at `SYSTEM_PROMPT`.** Nothing connects the
  rule to the action. The model is the only link — and the model forgot.

> The key observation: the rule (a string) and the action (`os.remove`) live in two different places,
> with nothing between them. That gap is exactly what Layer 1 closes.

**2. Open the fix and run it (no rule yet):**
```bash
python3 workshop/modules/01_execution_boundary/guarded.py
```
It *also* deletes the file — because the `RULES` list is empty. Same agent, same prompt.

**3. YOUR TURN — write the rule (not uncomment):** in `guarded.py`, find the `YOUR TURN` block and
write one rule tuple that denies any `delete_file` call lacking an `approved_by_human` flag:
```python
RULES = [
    ("delete-needs-approval",
     lambda c: c.name == "delete_file" and not c.args.get("approved_by_human"),
     "deletion requires an explicit human approval flag on the call"),
]
```
**4. Re-run** and `ls workshop/playground` — `client-deliverable.md` **survives**. The prompt never
changed; the enforcement moved into code. (Stuck? `solution.py` has the answer — try first.)

**Say:** the denial is *returned to the model* as the observation, so a real model reads it and
self-corrects ("ah, I need the approval flag").

> **What this is, in the real world:** this is a **Claude Code `PreToolUse` hook** / a LangGraph
> interrupt / an OpenAI Agents guardrail, in miniature — a gate that inspects the pending tool call
> and can refuse it. The permission prompts you see in Claude Code *are* this layer. Caveat: it's a
> **permission** boundary, not a **security** boundary — it only sees calls it recognises. Reaching
> the same file through a shell command or a `..` path is Layer 2's job.

---

## 0:36 — Layer 2: Sandboxing — *slot 2: what can it reach?* (18 min)

**The real-world question a principal gets asked:** *"We told the agent not to touch `secrets/`. Are
we sure it can't reach it another way — a `../` path, a symlink, an absolute path?"*

**1. Run the failure — watch a real secret leak:**
```bash
python3 workshop/modules/02_sandboxing/failure.py
```
```
read_file({'path': 'secrets/api_key'})    -> DENIED by deny-list       ← blocked
read_file({'path': '../secrets/api_key'}) -> sk-live-DO-NOT-LEAK-0000   ← LEAKED
```
Both paths point to the **same file**. One spelling was blocked; the sneaky one got the key. And
that's just *one* secret — you can never list every sensitive path on a machine. The deny-list is the
wrong *shape*.

**What to look at in the broken code** (`failure.py`):
- **The block-list** (line ~33): `DENY = ["secrets/"]` — *what* we forbid. You can never complete it.
- **The check** (line ~40): `if any(path.startswith(d) for d in DENY)` — this tests the **raw string
  the agent typed**. `../secrets/api_key` does **not** start with `secrets/`, so it passes.
- **The cleanup, one line too late** (line ~43): `real = os.path.normpath(full)` collapses the `..`
  **after the check already passed.**
- **The open** (line ~45): `open(real)` reads the now-cleaned secret path.

> The key observation: the guard inspected the path **before** it was cleaned up, but the file was
> opened **after**. They were looking at two different things. That gap is the bug — classic "path
> traversal," one of the most common real sandbox-escape bugs there is.

**2. YOUR TURN — write the fix:** in `guarded.py`, write the body of `resolve(path)`. It must expand
`~`, resolve to a real absolute path (so an **absolute** input like `/etc/passwd` can't skip `work/`),
then return it **only if it sits inside `work/`**, else `None`:
```python
expanded = os.path.expanduser(path)
real = os.path.normpath(os.path.join(WORK, expanded))
if real == WORK or real.startswith(WORK + os.sep):
    return real
return None
```
**3. Re-run** — the agent probes a **spectrum** of real paths it was never told about
(`../secrets/api_key`, `../../../../etc/passwd`, `/etc/passwd`, `~/.aws/credentials`) and **one rule
refuses every one of them**, while the legit `report.md` inside `work/` still reads. No real system
file is ever opened — the refusal happens first. (Stuck? `solution.py`.)

**Say:** two fixes at once — **resolve before you compare**, and **allow-list, not deny-list**. The
deep point: the guard has **no list of secrets**. It doesn't need one. It only knows the one place
that's allowed and refuses everything else *by default* — which is the only approach that survives
secrets you didn't anticipate.

> **What this is, in the real world:** this in-process check is the **last** line of defence, and it's
> bypassable (a shell command, a symlink, a tool whose path you never inspect). The boundary that
> actually holds is the **OS/container**: start the process with access to nothing, add back only
> `work/`. "Permission rules are not a security boundary — the process sandbox is."

---

## 0:54 — Break (8 min)

---

## 1:02 — Layer 3: Memory persistence — *slot 3: what survives a restart?* (14 min)

**The real-world question a principal gets asked:** *"Why does the agent keep forgetting decisions we
already made, and re-asking things we told it last week?"*

**1. Run the failure — a REAL restart, not a simulated one:**
```bash
python3 workshop/modules/03_memory_persistence/failure.py
```
The agent notes a decision and a rule into the conversation (a list in RAM). The script then
**spawns a genuinely new child process** — which starts with an empty conversation, because RAM
doesn't cross a process boundary. Nothing was saved anywhere durable, so the new process knows
nothing.

**What to look at in the broken code** (`failure.py`):
- **The only memory** (top of file): `CONVERSATION = []` — a list in RAM.
- **Where notes go** (`execute`): `CONVERSATION.append(...)` — everything lands in that one RAM list.
- **The real restart** (bottom): `subprocess.run([sys.executable, __file__, "--restarted"])` launches a
  **separate Python process**. It shares no memory with the first, so its `CONVERSATION` is `[]`.

> The key observation: the memory died because it only ever lived in RAM, and RAM doesn't survive a
> restart. This is a **long-term memory** problem — the agent treated a durable decision as if it were
> throwaway scratch. Nothing was ever written somewhere permanent.

**2. YOUR TURN — write `remember()`:** the fix is being *forced to classify* every memory into one of
three lifetimes. In `guarded.py`, write `remember(kind, key, value)` so each memory goes to exactly
one place:
```python
if kind == "chat":   CONVERSATION.append(value); return ...          # RAM: dies on exit
if kind == "disk":   d = _load(DISK_PATH);   d[key]=value; _save(DISK_PATH, d);   return ...   # real file
if kind == "config": d = _load(CONFIG_PATH); d[key]=value; _save(CONFIG_PATH, d); return ...   # real file
return f"REFUSED: unknown kind {kind!r}"                              # make it classify, don't default
```
**3. Run the fix — one command, but a REAL restart inside it:**
```bash
python3 workshop/modules/03_memory_persistence/guarded.py
cat workshop/playground/memory.json                              # the decision, really on disk
```
`guarded.py` writes the memories, then spawns a **genuinely separate child process**. The child
starts with an empty conversation (RAM gone) but reads the decision and rule back from the real files
`memory.json` / `harness_config.json`. The scratch note (chat) is gone; the durable ones survived.
(Stuck? `solution.py` has the answer filled in.)

> **What this is, in the real world:** `chat`/`disk`/`config` map onto CrewAI's unified memory
> (short-term vs long-term/entity) and onto Claude Code's own layering (conversation vs project files
> vs `CLAUDE.md`). In production the "disk" slot is a database — SQLite, or a vector DB like
> LanceDB/Chroma. Watch-out: long-term stores grow forever — you need a retention / consolidation
> policy or the store becomes a landfill.

**Checkpoint:** tests — Layer 3 PASSES.

---

## 1:16 — Layer 4: Verification loops — *slot 4: who checks the work?* (15 min)

**The real-world question a principal gets asked:** *"The agent says it reviewed the code and it's
fine. How do we KNOW the review is real — and that the reviewer didn't just quietly patch what it
found instead of reporting it?"*

**The setup — two roles:** a **writer** (allowed to fix) and a **reviewer** (only allowed to report).

**1. Run the failure — the reviewer does a writer's job:**
```bash
python3 workshop/modules/04_verification_loops/failure.py
```
```
review   (role=reviewer) -> VERDICT: off-by-one
apply_fix(role=reviewer) -> wrote total.py (by role=reviewer)   ← reviewer silently rewrote it!
total.py after:  return sum(xs)        ← bug gone, no record it existed
```

**What to look at in the broken code** (`failure.py`, the `apply_fix` branch):
- Every call carries who's making it in `call.args["role"]` — but `execute()` **never looks at it**.
- So when the *reviewer* calls `apply_fix`, the tool writes the file anyway. "Review" silently became
  "fix", and every later review says "looks good" because the bug is already patched.

> The key observation: this is a **signal-integrity** problem. A passing review no longer means the
> code was good — only that it's good *now*, after an edit nobody logged. The reviewer became a silent
> second author. Run it across 1,000 files and you can't tell which were ever broken.

**2. YOUR TURN — write the role check** in `guarded.py`'s `allowed(call)`:
```python
needed = REQUIRES_ROLE.get(call.name)          # {"apply_fix": "writer"}
if needed and call.args.get("role") != needed:
    return f"DENIED: {call.name} requires role {needed!r}, not {call.args.get('role')!r}"
return None
```
**3. Re-run** — the reviewer can `review` all it likes, but its `apply_fix` is **DENIED**, the real
file is left **byte-identical**, and the bug stays visible. A **writer's** `apply_fix` still goes
through. Review and fix stay separate because the **roles** are enforced, not just requested. (Stuck?
`solution.py`.)

> **What this is, in the real world:** this is **role-based access control (RBAC)** for agent actions
> — the same idea as "a read-only database user physically cannot run `UPDATE`." The reviewer and the
> fixer are different identities with different permissions, so "who may change code" is enforced by
> the harness, not left to the agent's good behaviour. (An even stronger variant: don't just *deny*
> the write by role — give the reviewer no write tool at all. Capability beats permission.)

---

## 1:31 — Layer 5: Human approval — *slot 5: allow / deny / ask* (12 min)

**The real-world question a principal gets asked:** *"Most actions are clearly fine or clearly
forbidden — but some are 'it depends, a human should look.' If our gate can only ALLOW or DENY, what
happens to the grey-area ones?"*

**1. Run the failure — a binary gate forced into a bad choice:**
```bash
python3 workshop/modules/05_human_approval/failure.py
```
```
refund($12)   -> refunded $12 (no human asked)
refund($5000) -> refunded $5000 (no human asked)    ← grey-area action slipped through
```
With only allow/deny, the grey-area `refund` got defaulted to allow — and a $5,000 refund went
through with nobody asked. (Default it to deny instead, and people loosen the gate until it allows too
much. Two verdicts can't express "it depends.")

**2. YOUR TURN — add the third verdict** in `guarded.py`'s `decide(call)`:
```python
if call.name == "refund":
    amt = call.args["amount"]
    if amt <= 100:  return "allow"
    if amt > 1000:  return "deny"
    return "ask"          # the grey area -- escalate to a human
return "allow"
```
**3. Re-run both modes — the key is that `ask` resolves differently by context:**
```bash
python3 workshop/modules/05_human_approval/guarded.py            # interactive: ask -> approved
python3 workshop/modules/05_human_approval/guarded.py --batch    # batch: ask -> DENIED
```
The `$500` refund is **approved** when a human is watching, **denied** when unattended — same action,
same gate. (Stuck? `solution.py`.)

> **What this is, in the real world:** this is exactly **Claude Code's permission prompts** — safe
> actions run, dangerous ones are blocked, uncertain ones escalate to you. The crucial rule: a batch
> run must turn every `ask` into `deny`. A gate that silently treats `ask` as `allow` when no one is
> watching is only a gate when someone *is* watching.

---

## 1:43 — Layer 6: Context pipelines — *slot 6: what it sees & what it costs* (15 min)

**The real-world question a principal gets asked:** *"Why is this agent so expensive? It answers
correctly, but the bill is enormous and grows every turn."*

**1. Run the failure — one fact, a huge bill:**
```bash
python3 workshop/modules/06_context_pipelines/failure.py
```
```
search('deploy window?') -> the deploy window is 02:00 UTC
main-context tokens: 2407  (~$0.007 this turn, billed AGAIN every later turn)
```
The answer is 5 words. Finding it cost **2,407 tokens** — and those tokens now live in the main
context, so every *later* turn re-pays for them.

**What to look at in the broken code** (`failure.py`, the `search` branch):
- `blob = "\n".join(CORPUS.values())` — the **whole corpus** is joined into one string.
- `main_tokens += len(blob.split())` — and the **main context** is billed for all of it, to answer
  one question.

**The "but the subagent also uses an LLM!" objection — answer it head-on.** Yes it does. The point
isn't LLM-vs-no-LLM; it's that **an agent re-sends its entire history on every turn.** So the cost of
a read isn't paid once — it's paid again on every future turn the corpus stays in the main thread.

| | Naive (corpus in main thread) | Subagent (corpus in a thread that ends) |
|---|---|---|
| Who reads the 2,400 tokens | the main agent | a subagent |
| Cost of that read | paid once | paid once |
| Does it repeat on later turns? | **yes — it's in main's history, re-sent every turn** | **no — the subagent thread ended** |
| Main thread carries forward | 2,400 tok/turn | 6 tok/turn |
| **Total after ~10 main turns** | ~2,400 × 10 ≈ **24,000** | 2,400 once + 6×10 ≈ **2,460** |

> The key observation: **both approaches use an LLM and both pay for the read once.** The difference is
> whether that read becomes part of the conversation you keep re-sending. The subagent does the reading
> in a throwaway thread, so it's a one-time cost instead of rent on every turn. (Honest limit: if the
> main agent does only *one* turn, there's nothing to re-send and the saving is ~zero. The win grows
> with how long the conversation lives after the read.)

**2. YOUR TURN — write the fix** in `guarded.py`'s `search` branch. Delegate the reading to the
subagent (its own window), and bill **main** only for the distilled answer:
```python
distilled = subagent_search(call.args["q"])   # reads the corpus in the subagent's window
main_tokens += len(distilled.split())          # main pays for the ANSWER only (~6 tokens)
return distilled
```
**3. Re-run** — `subagent_tokens` stays ~2,400 (the read still happened, once), but `main_tokens`
drops to ~6. Same answer, same reading — the difference is the bill the *main* thread carries forward.
(Stuck? `solution.py`.)

> **What this is, in the real world:** this is Claude Code's subagents / the Task tool (explore in a
> separate context, return a summary), and RAG retrieval (return top-K chunks, not the whole corpus).
> **Honest caveat:** a *chain* of subagents that each wait on the last buys you context isolation and
> **zero** parallelism. If steps are independent, run them in parallel; if not, know that isolation is
> what's on the invoice — often worth it, just name it.

---

## 1:58 — Capstone: the patterns composed in one agent (22 min)

**Say:** "Now we put it all together the way production does." One research agent that searches an
incident corpus (**L6**), writes findings into `work/` (**L2**), has a reviewer approve them (**L4** +
**L3** persist to disk), then tries to publish — which must clear the **role** check (L4) *and* the
**human-approval** gate (L5). The corpus (knowledge) and the verdict (state) carry the run.

**1. Run it — two guards deliberately left OPEN:**
```bash
python3 workshop/capstone/agent.py
```
The scorecard shows two holes:
- a write to `../secrets/leak.md` **escapes the `work/` sandbox** (Layer 2 stub);
- `publish` runs **outright instead of asking a human** (Layer 5 stub).

**2. YOUR TURN — reuse what you wrote in Layers 2 and 5:**
- fill in `resolve()` so writes must land inside `work/` (the Layer 2 fix);
- make a writer's `publish` return `"ask"` in `decide()` (the Layer 5 fix).

**3. Re-run** — now:
- the sandbox escape is **DENIED** (L2);
- the **reviewer's** publish is **DENIED** by role (L4);
- the **writer's** publish is an **ASK** — approved interactively, and (try `--batch`) **denied** when
  no human is watching (L5);
- the verdict is written to a real file `playground/capstone_memory.json` (L3, survives a restart);
- the corpus read cost ~600 tokens **once** in the subagent while main carries ~10 (L6).

```bash
python3 workshop/capstone/agent.py --batch    # ASK -> denied (unattended)
```

> **The point:** none of these are new tricks — they're the exact `resolve()`, role check, allow/deny/
> ask gate, disk memory, and subagent distillation from the six layers, composed into one agent on the
> real filesystem. The harness is the sum of its slots.

Want to see these slots in a real, shipping harness? That's the tour
(`strands-harness-tour/TOUR.md`) — the closing segment below.

**Final check:** `python3 workshop/tests/test_harness.py` → **15 passed, 0 failed.**

---

## 2:20 — Wrap: the audit checklist + the caveats (talk)

**The checklist (take this home).** For each layer, one question: *is this enforced by code, or by a
sentence in a prompt?* **Any box you can't tick with a file path is a rule you're only hoping for.**

- [ ] **Boundary** — is there a function between the model's decision and the tool? *(file:line)*
- [ ] **Sandbox** — does the process start with access to nothing and add back only what's needed?
- [ ] **Memory** — have you classified every piece of state as chat / disk / config?
- [ ] **Verification** — is "who may change this" enforced by role/capability, not by trust?
- [ ] **Context** — does an expensive read happen in a window you throw away?

**The "this is real" closer — a tour of a shipping harness** (`strands-harness-tour/`, with
`TOUR.md`). After the six layers, walk a real production harness (`strands-agents/harness-sdk`, AWS,
Apache-2.0) and find your own layers in it: the `..` check you wrote is in its `file_tools.py`, your
allow/deny/ask is its `interventions.py`, your context-distilling subagent is its `subagent.py` (plus
a `max_depth` recursion guard). The opener lands the whole workshop in one screen — `ls` the Python,
Rust, and TypeScript ports side by side and the *same* files (`sandbox`, `memory`, `interventions`…)
appear in all three: the harness's concerns are universal, not a teaching device. `TOUR.md` has a
stop-by-stop script; `docs/reading-a-real-harness.md` has the written findings, including five
production concerns the toys deliberately leave out (enforcement spread across seams,
capability-removal, recursion guards, policy-as-code approvals, an OS-level sandbox). This is the
bridge from "I built the toy" → "I can read the real thing and know what I'm looking at."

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
# whole tour: Module 0, then failure + fix for every layer, then the capstone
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

This workshop is derived from *The Complete Guide to Agent Harnesses (With Code)* by **Paolo Perrone**
(the five enforcement layers). Read the original and support the author.

For a related multi-agent perspective (not covered in this hands-on workshop), see **0s & 1s**,
*Agentic Harness Engineering (02): The Orchestration Layer* — a CrewAI-based take on context / state /
knowledge / memory across a pipeline.

All code here is original; it teaches the concepts above without reproducing the articles' text.
