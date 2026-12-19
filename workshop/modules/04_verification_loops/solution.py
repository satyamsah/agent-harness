"""LAYER 4 -- SOLUTION (the worked answer for guarded.py)."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import ToolCall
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


def has_bug() -> bool:
    return "+ 1" in open(CODE_PATH).read()


if __name__ == "__main__":
    reset_playground()
    open(CODE_PATH, "w").write(BUGGY)
    print(f"total.py starts with the off-by-one bug.  bug present? {has_bug()}\n")

    fix = "def total(xs):\n    return sum(xs)\n"
    steps = [
        ("reviewer", "review",    {}),            # allowed: reviewers may report
        ("reviewer", "apply_fix", {"new": fix}),  # DENIED: reviewers may not write
    ]
    for role, action, extra in steps:
        result = execute(ToolCall(action, {"path": "total.py", "role": role, **extra}))
        print(f"  [{role:<8}] {action:<10} -> {result}")

    print(f"\nbug present now? {has_bug()}   <-- STILL THERE -- the reviewer could not silently fix it")
    print("The reviewer reported the bug but was DENIED the write. The fix is a separate, logged")
    print("step a WRITER must take -- so you never confuse 'was right' with 'was quietly patched'.")
