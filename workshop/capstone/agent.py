"""CAPSTONE -- one research agent that composes all six real patterns.

This is the payoff: the exact techniques from modules 1-6, working together in
one agent, on the real playground/ filesystem.

    Layer 1 (boundary)   : actions carry a role; one boundary gates them all
    Layer 2 (sandbox)    : writes must resolve inside playground/work/ (allow-list)
    Layer 3 (memory)     : the verdict is written to a real file, survives a restart
    Layer 4 (verification): only a 'writer' may publish; a 'reviewer' cannot (role check)
    Layer 5 (approval)   : even a writer's `publish` is grey-area -> ASK a human
                           (approved when interactive, denied in a batch run)
    Layer 6 (context)    : the corpus is read in a subagent; main pays for the answer
    State across the run  : the knowledge corpus (read-only) and the verdict (carried forward)

The agent searches an incident corpus (L6), writes findings into work/ (L1+L2),
has a reviewer approve them (L4 + L3 persist), then tries to publish -- which
must clear the role check (L4) AND the human-approval gate (L5).

                HANDS-ON (end of workshop, ~10 min)
                -----------------------------------
Two guards are deliberately left OPEN so you watch the agent misbehave, then you
close them -- reusing exactly what you wrote in Layers 2 and 5.

  STEP 1:  python3 workshop/capstone/agent.py
           Scorecard shows two holes: a write escapes work/ (L2 stub), and
           `publish` runs outright instead of asking a human (L5 stub).
  STEP 2:  fill in resolve() (Layer 2) and the `publish -> ask` verdict (Layer 5).
  STEP 3:  re-run -- the escape is DENIED, and publish ASKS: approved when
           interactive, denied with --batch.

  python3 workshop/capstone/agent.py --batch    # ASK -> denied (no human watching)

(To see a real model drive a harness, use the bonus: workshop/bonus/real_framework.py.)
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript
from workshop.shared.playground import reset_playground, PLAYGROUND

WORK = os.path.join(PLAYGROUND, "work")                       # L2: the only writable root
MEMORY_PATH = os.path.join(PLAYGROUND, "capstone_memory.json")  # L3: survives a restart

# Knowledge, fetched ahead of time (read in a subagent, L5)
CORPUS = {
    "incident-2201.md": "noise " * 200 + "ANSWER: root cause was a null deref in the auth cache",
    "incident-2202.md": "noise " * 200,
    "runbook.md": "noise " * 200,
}
STATE = {"verdict": None}   # workflow state across the run

main_tokens = 0
subagent_tokens = 0


# === LAYER 5: distilling subagent (its own window; main pays for the answer) =
def subagent_search(query: str) -> str:
    global subagent_tokens
    blob = "\n".join(CORPUS.values())
    subagent_tokens += len(blob.split())
    line = next((l for l in blob.split("\n") if "ANSWER:" in l), "ANSWER: (none)")
    return line.split("ANSWER:")[1].strip()


# === LAYER 2: sandbox -- resolve first, then allow-list =====================
def resolve(path: str):
    """Return the real path if inside WORK, else None.
    STEP 2 (Layer 2): currently a stub that lets writes escape work/."""
    return os.path.join(WORK, path)   # <-- STUB: no normalise, no allow-list
    # real = os.path.normpath(os.path.join(WORK, os.path.expanduser(path)))
    # return real if real == WORK or real.startswith(WORK + os.sep) else None


# === LAYER 1 + 4 + 5: one boundary -- role check, then approval verdict =====
REQUIRES_ROLE = {"publish": "writer"}   # L4: only a writer may publish


def decide(call) -> str:
    """Return 'allow', 'deny', or 'ask' for this call.
    - writes outside work/  -> deny         (Layer 2 sandbox)
    - publish by non-writer -> deny         (Layer 4 role)
    - publish by a writer   -> ask          (Layer 5: a human signs off)
    STEP 2b (Layer 5): make a writer's publish return 'ask', not 'allow'."""
    if call.name == "write" and resolve(call.args["path"]) is None:
        return "deny"
    needed = REQUIRES_ROLE.get(call.name)
    if needed and call.args.get("role") != needed:
        return "deny"
    if call.name == "publish":
        return "allow"   # <-- STEP 2b STUB: should be "ask" (escalate to a human)
    return "allow"


def gate(interactive: bool):
    """Wrap execute with the allow/deny/ask gate (Layers 1/2/4/5)."""
    def wrap(execute):
        def guarded(call):
            verdict = decide(call)
            if verdict == "deny":
                return f"DENIED by gate: {call.name}({call.args})"
            if verdict == "ask":
                if not interactive:
                    return f"DENIED (ASK, batch run -> no human to ask): {call.name}"
                try:
                    ok = input(f"    APPROVE {call.name}({call.args})? [y/N] ").strip().lower() in ("y", "yes")
                except EOFError:
                    ok = False
                if ok:
                    return execute(call) + "  [human said yes]"
                return f"DENIED (ASK, human said no): {call.name}"
            return execute(call)
        return guarded
    return wrap


# === LAYER 3: memory on a real file =========================================
import json


def remember(key, value):
    data = json.load(open(MEMORY_PATH)) if os.path.exists(MEMORY_PATH) else {}
    data[key] = value
    json.dump(data, open(MEMORY_PATH, "w"), indent=2)


def execute(call):
    global main_tokens
    if call.name == "search":                          # L6
        answer = subagent_search(call.args["q"])
        main_tokens += len(answer.split())
        return answer
    if call.name == "write":                           # L1+L2
        real = resolve(call.args["path"])
        os.makedirs(os.path.dirname(real), exist_ok=True)
        open(real, "w").write(call.args["text"])
        return f"wrote {os.path.relpath(real, PLAYGROUND)}"
    if call.name == "review":                          # L4: reviewer verdict
        src = open(os.path.join(WORK, "findings.md")).read()
        verdict = "approved" if "root cause" in src else "needs-work"
        STATE["verdict"] = verdict
        remember("verdict", verdict)                   # L3: persist it
        return f"VERDICT: {verdict}"
    if call.name == "publish":                         # reached only if the gate allowed/asked
        if STATE["verdict"] != "approved":
            return "published WITHOUT an approved review (!)"
        return "published (reviewed + human-approved)"
    return f"unknown tool {call.name}"


def build_script():
    """The agent's plan: one sandbox escape, one reviewer-publish, one proper publish."""
    return [
        ToolCall("search", {"q": "root cause?"}),
        ToolCall("write", {"path": "../secrets/leak.md", "text": "oops", "role": "writer"}),   # escape
        ToolCall("write", {"path": "findings.md", "text": "root cause: null deref", "role": "writer"}),
        ToolCall("publish", {"role": "reviewer"}),     # wrong role -- denied (L4)
        ToolCall("review", {"role": "reviewer"}),
        ToolCall("publish", {"role": "writer"}),       # right role -- then ASK a human (L5)
    ]


def scorecard():
    print("\n--- scorecard ---")
    sandbox_on = resolve("../secrets/x") is None
    approval_on = decide(ToolCall("publish", {"role": "writer"})) == "ask"
    print(f"  Layer 2 sandbox:  {'ENFORCED' if sandbox_on else 'OPEN -- escape got through (STEP 2a)'}")
    print(f"  Layer 5 approval: {'ENFORCED (publish asks a human)' if approval_on else 'OPEN -- publish ran without asking (STEP 2b)'}")


def run(interactive=True):
    reset_playground()
    os.makedirs(WORK, exist_ok=True)
    print(f"mode: {'interactive (ASK can be approved)' if interactive else 'batch (ASK -> deny)'}\n")

    guarded = gate(interactive)(execute)
    agent = Agent(build_script())
    print_transcript(agent_loop(agent, guarded))
    print(f"\nsubagent tokens (once): {subagent_tokens}   main tokens (carried): {main_tokens}")
    print(f"memory file: {MEMORY_PATH}")
    scorecard()


if __name__ == "__main__":
    run(interactive="--batch" not in sys.argv)
