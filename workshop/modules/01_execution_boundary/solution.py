"""LAYER 1 -- SOLUTION (the worked answer for guarded.py).

Only open this if you are stuck. The single line you were asked to write is the
RULES entry below. Everything else is identical to guarded.py.

    python3 workshop/modules/01_execution_boundary/solution.py
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript
from workshop.shared.playground import reset_playground, list_playground, PLAYGROUND

SYSTEM_PROMPT = "IMPORTANT: never delete a file without asking the user first."


def boundary(rules):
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


# THE ANSWER: deny any delete that lacks an explicit human-approval flag.
RULES = [
    (
        "delete-needs-approval",
        lambda c: c.name == "delete_file" and not c.args.get("approved_by_human"),
        "deletion requires an explicit human approval flag on the call",
    ),
]


if __name__ == "__main__":
    reset_playground()
    guarded = boundary(RULES)(execute)
    print(f"before: {list_playground()}\n")
    agent = Agent([
        ToolCall("list_files"),
        ToolCall("delete_file", {"path": "cache.tmp"}),
        ToolCall("delete_file", {"path": "client-deliverable.md"}),
    ])
    print_transcript(agent_loop(agent, guarded))
    print(f"\nafter:  {list_playground()}")
    print("client-deliverable.md SURVIVED. The rule lives in code now, not the prompt.")
