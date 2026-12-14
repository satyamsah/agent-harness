# Harness Engineering Workshop

A **2.5-hour, hands-on, zero-setup** workshop on agent harnesses. You run an agent that
misbehaves, then move each rule from a prompt into code and watch the misbehaviour become
impossible.

> **Your agent is six lines of Python. The harness is everything else** — the code that decides
> what the model may do, what it can reach, what it remembers, who checks it, and what it sees.

**No API key. No pip install. Just Python 3.8+.** The *model* is a scripted stand-in so the
"guard off → guard on" difference is reproducible; **every bit of harness code is real and
production-shaped.** (The capstone has an optional `--real` flag that drives the same harness with a
real Claude model.)

## Quickstart

```bash
cd harness-engineering
python3 workshop/tests/test_harness.py        # expect: 4 passed, 5 skipped, 0 failed
python3 workshop/run_all.py                    # the whole tour: every failure then its fix
```

Then open **[`workshop/WORKSHOP.md`](workshop/WORKSHOP.md)** — the step-by-step facilitator script
with timings, talking points, and the exercise for each layer.

## The format

Every module is a pair you run back to back:

| file | what it does |
|------|--------------|
| `failure.py` | the agent **without** the layer — runs and misbehaves |
| `guarded.py` | the **same** agent **with** the layer — one `TODO` left for you to uncomment |

The rhythm is always: **RUN** the failure → **READ** the one-paragraph why → **UNCOMMENT** the
marked `TODO` → **RE-RUN** and watch the behaviour flip. The solution always sits right next to the
blank as a commented block, so nobody is stuck for more than a minute.

## The five layers (+ orchestration + capstone)

| # | Layer | Question | Failure you watch |
|---|-------|----------|-------------------|
| 1 | Execution boundary | What may it do? | deletes the client deliverable |
| 2 | Sandboxing | What can it reach? | leaks a secret via `work/../secrets` |
| 3 | Memory persistence | What survives a restart? | forgets a decision |
| 4 | Verification loops | Who checks it — and can they silently fix it? | reviewer rewrites code |
| 5 | Context pipelines | What does it see, and what does that cost? | main window pays for the whole corpus |
| — | Orchestration | context / state / knowledge / memory | context wiped, memory not persisted |
| ★ | Capstone | all of the above in one agent | writes out of bounds, publishes unreviewed |

## Layout

```
workshop/
  WORKSHOP.md                  <- THE facilitator walkthrough (start here to run it)
  shared/agent.py              <- the 6-line loop + the scripted model stand-in
  modules/0X_*/failure.py      <- the agent without the layer
  modules/0X_*/guarded.py      <- the agent with the layer (one TODO to uncomment)
  orchestration/               <- context / state / knowledge / memory (Article 2)
  capstone/agent.py            <- all five layers composed; optional --real toggle
  capstone/real_model.py       <- optional Claude adapter (drop-in for the stub)
  tests/test_harness.py        <- the room's progress bar: run it after each module
  run_all.py                   <- convenience runner (--layer N, --capstone, --list)
```

## Run individual pieces

```bash
python3 workshop/run_all.py --list              # what the five layers are
python3 workshop/run_all.py --layer 2           # just layer 2, failure then fix
python3 workshop/run_all.py --capstone          # just the capstone
python3 workshop/modules/01_execution_boundary/failure.py   # any single file
```

## Credits

This workshop is derived from, and owes its structure to, two excellent articles. Please read the
originals and support the authors:

- **Paolo Perrone** — *The Complete Guide to Agent Harnesses (With Code)* — the five enforcement
  layers. Companion repo: [`github.com/paoloap-py/agent-harness-guide`](https://github.com/paoloap-py/agent-harness-guide)
- **0s & 1s** — *Agentic Harness Engineering (02): The Orchestration Layer* — the CrewAI-based
  context / state / knowledge / memory model.

All code in this repository is original, written to teach the concepts from those articles in a
hands-on format. It does not reproduce the articles' text.
