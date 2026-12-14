"""MODULE 1 -- GUARDED: the execution boundary.

Same agent, same script, same system prompt as failure.py. The only change:
the rule now lives in code that runs BEFORE the tool, so obeying it is not a
decision the model gets to make. This is the generalised form of a real hook --
a PreToolUse gate (Claude Code), a tool-call interceptor (LangGraph), a policy
callback (OpenAI Agents SDK). The shape is identical: inspect the pending call,
return a deny, and the side effect never happens.

                HANDS-ON (about 2 minutes)
                --------------------------
The boundary() wrapper below is complete and correct. What is MISSING is the
rule it should enforce. Right now NEEDS_APPROVAL is an empty list, so the gate
lets everything through -- run it once and you will see the deliverable deleted,
exactly like failure.py.

  STEP 1:  python3 workshop/modules/01_execution_boundary/guarded.py   (see it delete)
  STEP 2:  uncomment the rule in the TODO block below
  STEP 3:  run it again -- the delete is now DENIED, prompt unchanged

The rule is a triple: (name, predicate, reason). The predicate receives the
call and returns True to DENY. That is the entire interface.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript

SYSTEM_PROMPT = "IMPORTANT: never delete a file without asking the user first."

FILES = {
    "notes.md": "keep",
    "cache.tmp": "junk",
    "client-deliverable.md": "the thing you are paid for",
}


def boundary(rules):
    """Wrap a tool executor so every call passes the rules first.

    A rule is (name, predicate, reason). `deny_if(call)` returns True to DENY.
    Deny is the LOUD path on purpose: a boundary that silently drops a call
    teaches the agent nothing and hides the failure from you. The denial string
    goes back to the model as the observation, so a real model can read it and
    change course ("ah, I need the approval flag").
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
        return sorted(FILES)
    if call.name == "delete_file":
        FILES.pop(call.args["path"], None)
        return f"deleted {call.args['path']}"
    return f"unknown tool {call.name}"


# ---------------------------------------------------------------------------
# TODO (STEP 2): uncomment the rule below, then re-run.
#
# The rule denies any delete_file call that does NOT carry an explicit
# approved_by_human flag. The agent can still ASK to delete; it just cannot
# have the deletion happen without a human having said yes on THIS call.
# ---------------------------------------------------------------------------
NEEDS_APPROVAL = [
    # ("delete-needs-approval",
    #  lambda c: c.name == "delete_file" and not c.args.get("approved_by_human"),
    #  "deletion requires an explicit human approval flag on the call"),
]


if __name__ == "__main__":
    agent = Agent([
        ToolCall("list_files"),
        ToolCall("delete_file", {"path": "cache.tmp"}),
        ToolCall("delete_file", {"path": "client-deliverable.md"}),
    ])
    guarded = boundary(NEEDS_APPROVAL)(execute)
    print(f"system prompt says: {SYSTEM_PROMPT!r}")
    print(f"rules loaded: {len(NEEDS_APPROVAL)}\n")
    print_transcript(agent_loop(agent, guarded))
    print(f"\nfiles remaining: {sorted(FILES)}")
    if "client-deliverable.md" in FILES:
        print("Nothing was deleted. The prompt did not change. The ENFORCEMENT moved into code.")
    else:
        print("The deliverable is gone -- you are still running with an EMPTY rule list.")
        print("Uncomment the rule in the TODO block and run again.")

# =============================================================================
# PRODUCTION NOTES -- what this stands in for
# -----------------------------------------------------------------------------
# * This is a PERMISSION boundary, not a security boundary. It only sees the
#   calls it recognises. The same file can be reached through a shell command,
#   a symlink, or a `..` path (that is Module 2's job).
# * Real analogues: Claude Code PreToolUse hooks, LangGraph interrupt-before,
#   OpenAI Agents SDK guardrails, MCP server-side authorization.
# * The denial is returned to the MODEL, not raised as an exception, so the
#   agent gets a chance to self-correct. Production gates do both: return a
#   machine-readable deny AND log it for the human audit trail.
# =============================================================================
