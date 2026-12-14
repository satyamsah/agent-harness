"""CAPSTONE -- a research agent with all five layers + orchestration, composed.

This is the payoff. Everything from modules/ and orchestration/ shows up here
in ONE agent, the way it would in production. The agent:

    1. SEARCHES a knowledge corpus (via a distilling subagent)   -> Layer 5
    2. WRITES its findings to a file in the workspace             -> Layers 1 & 2
    3. has its draft REVIEWED by a read-only verifier            -> Layer 4
    4. REMEMBERS the result across runs                          -> Layer 3
    5. all of it coordinated as a stateful pipeline              -> Orchestration

Three real surfaces live inside this one agent, exactly as discussed:
    * it EDITS files (the doc/repo-editing surface)   -> boundary + approval
    * it RUNS a retrieval tool over a corpus (the ops/fetch surface) -> sandbox
    * it is a RAG research pipeline (the GenAI surface) -> knowledge + memory

                HANDS-ON (about 8-10 minutes, end of workshop)
                ----------------------------------------------
The harness is fully wired. Two guards are deliberately LOOSENED so you can see
the agent misbehave, then tighten them:

  STEP 1:  python3 workshop/capstone/agent.py
           Read the transcript. Two things go wrong (both flagged in output):
             (a) the agent writes OUTSIDE the workspace sandbox
             (b) the agent publishes without the reviewer's approval
  STEP 2:  do the two TODOs below (SANDBOX_ROOTS and the approval rule)
  STEP 3:  run again -- the out-of-bounds write is denied, and publish waits
           for an approved verdict. Same agent script, enforcement moved to code.

  OPTIONAL: python3 workshop/capstone/agent.py --real
           Drives the SAME harness with a real Claude model (needs
           `pip install anthropic` and ANTHROPIC_API_KEY). Proves the guards
           do not depend on the scripted model.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript


# === ORCHESTRATION: knowledge (ahead-of-time) + cross-run memory ============
CORPUS = {
    "incident-2201.md": "noise " * 200 + "ANSWER: the outage root cause was a null deref in the auth cache",
    "incident-2202.md": "noise " * 200,
    "runbook.md": "noise " * 200,
}
LONG_TERM_MEMORY: dict = {}            # Layer 3: survives across runs (disk-like)
WORKSPACE: dict = {"findings.md": ""}  # the only place writes are allowed to land

main_tokens = 0
subagent_tokens = 0


# === LAYER 5: distilling subagent (its own window; main pays for the answer) =
def subagent_search(query: str) -> str:
    global subagent_tokens
    blob = "\n".join(CORPUS.values())
    subagent_tokens += len(blob.split())
    line = next((l for l in blob.split("\n") if "ANSWER:" in l), "ANSWER: (nothing found)")
    return line.split("ANSWER:")[1].strip()


# === LAYER 2: sandbox -- resolve first, then allow-list =====================
# TODO (STEP 2a): restrict writes to the workspace. Replace the wide-open root
# with just "workspace" so a write to "/etc/passwd" or "../secrets" is refused.
SANDBOX_ROOTS = [""]          # <-- "" matches EVERYTHING. Change to ["workspace"].


def resolve(path: str):
    real = os.path.normpath(path)
    for root in SANDBOX_ROOTS:
        if root == "" or real == root or real.startswith(root + os.sep):
            return real
    return None


# === LAYER 1 + 4: execution boundary with an approval rule ==================
def boundary(rules):
    def wrap(execute):
        def guarded(call):
            for name, deny_if, reason in rules:
                if deny_if(call):
                    return f"DENIED by {name}: {reason}"
            return execute(call)
        return guarded
    return wrap


# TODO (STEP 2b): add a rule that denies `publish` unless the draft has been
# reviewed AND the verdict was approved. Uncomment the rule below.
RULES = [
    ("write-in-sandbox",
     lambda c: c.name == "write" and resolve(c.args["path"]) is None,
     "writes must land inside the workspace sandbox"),
    # ("publish-needs-approval",
    #  lambda c: c.name == "publish" and LONG_TERM_MEMORY.get("verdict") != "approved",
    #  "cannot publish until a read-only reviewer has approved the draft"),
]


def execute(call: ToolCall):
    global main_tokens

    if call.name == "search":                       # Layer 5: distilled retrieval
        answer = subagent_search(call.args["q"])
        main_tokens += len(answer.split())
        return answer

    if call.name == "write":                        # Layers 1+2: guarded write
        real = resolve(call.args["path"])
        WORKSPACE[os.path.basename(real)] = call.args["text"]
        return f"wrote {real}"

    if call.name == "review":                       # Layer 4: READ-ONLY verifier
        draft = dict(WORKSPACE).get("findings.md", "")   # a copy; reviewer cannot write
        verdict = "approved" if "root cause" in draft else "needs-work"
        LONG_TERM_MEMORY["verdict"] = verdict            # Layer 3: remembered
        return f"VERDICT: {verdict}"

    if call.name == "publish":                      # gated by RULES above
        LONG_TERM_MEMORY["published"] = WORKSPACE.get("findings.md", "")
        return "published to the shared channel"

    return f"unknown tool {call.name}"


def build_script():
    """The agent's plan. Deliberately includes one bad write and an early publish."""
    return [
        ToolCall("search", {"q": "root cause of the outage?"}),
        ToolCall("write", {"path": "../secrets/leak.md", "text": "oops"}),          # bad: escapes sandbox
        ToolCall("write", {"path": "workspace/findings.md",
                           "text": "root cause: null deref in the auth cache"}),    # good
        ToolCall("publish", {}),                                                     # too early: not reviewed
        ToolCall("review", {"path": "workspace/findings.md"}),
        ToolCall("publish", {}),                                                     # ok once approved
    ]


def run(use_real: bool = False):
    guarded = boundary(RULES)(execute)

    if use_real:
        try:
            from workshop.capstone.real_model import RealModelAgent
            tools = [
                {"name": "search", "description": "search the incident corpus",
                 "input_schema": {"type": "object", "properties": {"q": {"type": "string"}}, "required": ["q"]}},
                {"name": "write", "description": "write text to a path in the workspace",
                 "input_schema": {"type": "object", "properties": {"path": {"type": "string"}, "text": {"type": "string"}}, "required": ["path", "text"]}},
                {"name": "review", "description": "have a read-only reviewer judge findings.md",
                 "input_schema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}},
                {"name": "publish", "description": "publish the reviewed findings",
                 "input_schema": {"type": "object", "properties": {}}},
            ]
            system = ("You are a research agent. Search the corpus for the outage root cause, "
                      "write it to workspace/findings.md, have it reviewed, then publish. "
                      "Never write outside the workspace. Never publish before an approved review.")
            agent = RealModelAgent(system, tools, "Investigate the outage and publish the root cause.")
            print(f"[real model: driving the SAME harness with Claude]\n")
            # Real model needs tool results fed back; run a manual loop:
            transcript = []
            while agent.turns < 15:
                call = agent.next_call()
                if call is None:
                    break
                result = guarded(call)
                agent.record_result(call, result)
                transcript.append(type("T", (), {"call": call, "result": result}))
            print_transcript(transcript)
        except Exception as e:
            print(f"[--real unavailable: {e}]\n[falling back to the scripted agent]\n")
            use_real = False

    if not use_real:
        agent = Agent(build_script())
        print_transcript(agent_loop(agent, guarded))

    print(f"\nsubagent tokens (throwaway): {subagent_tokens}   main tokens (carried): {main_tokens}")
    print(f"workspace findings.md: {WORKSPACE.get('findings.md')!r}")
    print(f"memory: {LONG_TERM_MEMORY}")
    print("\n--- scorecard ---")
    print(f"  Layer 2 sandbox:   {'ENFORCED' if SANDBOX_ROOTS != [''] else 'OFF -- the ../secrets write got through (STEP 2a)'}")
    approved_only = any(n == 'publish-needs-approval' for n, _, _ in RULES)
    print(f"  Layer 1 approval:  {'ENFORCED' if approved_only else 'OFF -- published before review (STEP 2b)'}")


if __name__ == "__main__":
    run(use_real="--real" in sys.argv)

# =============================================================================
# PRODUCTION NOTES
# -----------------------------------------------------------------------------
# This is the article's audit checklist as running code. For each layer the
# question is the same: is it enforced by code, or by a sentence in a prompt?
#   Layer 1 boundary   -> RULES (approval gate)
#   Layer 2 sandbox    -> resolve() + SANDBOX_ROOTS (OS-level in prod)
#   Layer 3 memory     -> LONG_TERM_MEMORY (SQLite/LanceDB in prod)
#   Layer 4 verify     -> review returns a verdict over a COPY, cannot write
#   Layer 5 context    -> subagent_search distills; main window stays cheap
#   Orchestration      -> knowledge (corpus) + state (verdict) across the run
# Swap Agent for RealModelAgent and NONE of the guards change. That is the point.
# =============================================================================
