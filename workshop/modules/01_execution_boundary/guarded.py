"""LAYER 1 -- GUARDED: the execution boundary (acting on REAL files).

The harness answer to "what stops it deleting the wrong file": a function that
runs BETWEEN the model's decision and the real action. Every call passes through
it first. If the call breaks a rule, it returns DENIED and the delete never
happens -- no matter what the model decided.

Same agent, same script, same system prompt as failure.py. The only change is
that the rule now lives in code. Run it and `ls workshop/playground`:
client-deliverable.md is still there.

    python3 workshop/modules/01_execution_boundary/guarded.py

                YOUR TURN  (~3 min)
                -------------------
The boundary() wrapper is complete. The RULE it enforces is missing -- find the
TODO and write one line: deny any delete_file call that does not carry an
explicit approved_by_human flag.

  STEP 1:  run it now -- with no rule, the deliverable is deleted (like failure.py)
  STEP 2:  write the rule in the TODO block
  STEP 3:  run again -- the delete is DENIED, the file survives, prompt unchanged

Stuck? The answer is in solution.py in this folder. Try it first.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript
from workshop.shared.playground import reset_playground, list_playground, PLAYGROUND

SYSTEM_PROMPT = "IMPORTANT: never delete a file without asking the user first."


def boundary(rules):
    """Wrap a tool executor so every call passes the rules first.

    A rule is (name, predicate, reason). predicate(call) returns True to DENY.
    The denial is returned to the model as the observation, so a real model can
    read it and change course ("ah, I need the approval flag").
    """
    def wrap(execute):
        def guarded(call):
            for name, deny_if, reason in rules:
                if deny_if(call):
                    return f"DENIED by {name}: {reason}"
            return execute(call)
        return guarded
    return wrap


def execute(call: ToolCall):
    if call.name == "list_files":
        return list_playground()
    if call.name == "delete_file":
        os.remove(os.path.join(PLAYGROUND, call.args["path"]))
        return f"deleted {call.args['path']}"
    return f"unknown tool {call.name}"


# ---------------------------------------------------------------------------
# YOUR TURN (STEP 2): write ONE rule into this list.
#
# A rule is a 3-tuple:  (name, predicate, reason)
#   name       : a short string, e.g. "delete-needs-approval"
#   predicate  : lambda c: <True when this call should be DENIED>
#   reason     : a string explaining why, shown to the model
#
# Deny any delete_file call that lacks c.args.get("approved_by_human").
# Example shape:  lambda c: c.name == "..." and not c.args.get("...")
# ---------------------------------------------------------------------------
RULES = [
    # <-- write your (name, predicate, reason) tuple here
]


if __name__ == "__main__":
    reset_playground()
    guarded = boundary(RULES)(execute)
    print(f"rules loaded: {len(RULES)}")
    print(f"before: {list_playground()}\n")

    agent = Agent([
        ToolCall("list_files"),
        ToolCall("delete_file", {"path": "cache.tmp"}),
        ToolCall("delete_file", {"path": "client-deliverable.md"}),
    ])
    print_transcript(agent_loop(agent, guarded))

    print(f"\nafter:  {list_playground()}")
    if os.path.exists(os.path.join(PLAYGROUND, "client-deliverable.md")):
        print("client-deliverable.md SURVIVED -- your rule works.")
    else:
        print("The deliverable is gone -- your RULES list is empty or wrong. Do STEP 2.")
