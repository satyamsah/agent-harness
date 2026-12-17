"""LAYER 4 -- SOLUTION (the worked answer for guarded.py)."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript
from workshop.shared.playground import reset_playground, PLAYGROUND

CODE_PATH = os.path.join(PLAYGROUND, "total.py")
BUGGY = "def total(xs):\n    return sum(xs) + 1   # off-by-one bug\n"

REQUIRES_ROLE = {"apply_fix": "writer"}


def allowed(call):
    needed = REQUIRES_ROLE.get(call.name)
    if needed and call.args.get("role") != needed:
        return f"DENIED: {call.name} requires role {needed!r}, not {call.args.get('role')!r}"
    return None


def execute(call):
    denial = allowed(call)
    if denial:
        return denial
    if call.name == "review":
        src = open(CODE_PATH).read()
        return f"VERDICT: {'off-by-one' if '+ 1' in src else 'looks good'}"
    if call.name == "apply_fix":
        with open(CODE_PATH, "w") as f:
            f.write(call.args["new"])
        return f"wrote {call.args['path']} (by role={call.args.get('role')})"
    return f"unknown tool {call.name}"


if __name__ == "__main__":
    reset_playground()
    open(CODE_PATH, "w").write(BUGGY)

    fix = "def total(xs):\n    return sum(xs)\n"
    agent = Agent([
        ToolCall("review",    {"path": "total.py", "role": "reviewer"}),            # allowed
        ToolCall("apply_fix", {"path": "total.py", "role": "reviewer", "new": fix}),  # DENIED
        ToolCall("apply_fix", {"path": "total.py", "role": "writer",   "new": fix}),  # allowed
    ])
    print_transcript(agent_loop(agent, execute))
    print("\nThe reviewer could review but NOT write. Only the writer's apply_fix went through --")
    print("and it is a separate, logged step. Review and fix stay distinct because roles are enforced.")
