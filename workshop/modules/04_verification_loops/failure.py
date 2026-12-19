"""LAYER 4 -- FAILURE: no role check (a reviewer does a writer's job).

The real-world question a principal gets asked:
    "The agent says it reviewed the code and it's fine. How do we KNOW the
     review is real -- and that the reviewer didn't just quietly patch what it
     found instead of reporting it?"

Here there are two roles: a WRITER (allowed to fix) and a REVIEWER (only allowed
to report). But nothing enforces that. When the reviewer calls apply_fix, the
tool just does it -- so "review" silently becomes "fix", and every later review
says "looks good" because the bug was already patched. You can no longer tell
code-that-was-right from code-that-was-wrong-and-got-silently-patched.

We make this REAL: apply_fix edits an actual file (playground/total.py). Watch
the REVIEWER rewrite it even though that is the writer's job.

    python3 workshop/modules/04_verification_loops/failure.py
    cat workshop/playground/total.py     # the bug is silently gone
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import ToolCall
from workshop.shared.playground import reset_playground, PLAYGROUND

CODE_PATH = os.path.join(PLAYGROUND, "total.py")
BUGGY = "def total(xs):\n    return sum(xs) + 1   # off-by-one bug\n"


def execute(call):
    # Every call carries who is making it, in call.args["role"]. But execute()
    # never looks at it -- so a reviewer can do anything a writer can.
    if call.name == "review":
        src = open(CODE_PATH).read()
        return f"VERDICT: {'off-by-one' if '+ 1' in src else 'looks good'}"
    if call.name == "apply_fix":
        with open(CODE_PATH, "w") as f:        # no role check -- anyone may write
            f.write(call.args["new"])
        return f"wrote {call.args['path']} (by role={call.args.get('role')})"
    return f"unknown tool {call.name}"


def has_bug() -> bool:
    return "+ 1" in open(CODE_PATH).read()


if __name__ == "__main__":
    reset_playground()
    open(CODE_PATH, "w").write(BUGGY)
    print(f"total.py starts with an off-by-one bug (sum(xs) + 1).  bug present? {has_bug()}\n")

    print("the REVIEWER is only supposed to REPORT. watch it also FIX:\n")
    fix = "def total(xs):\n    return sum(xs)\n"
    steps = [
        ("reviewer", "review",    {}),
        ("reviewer", "apply_fix", {"new": fix}),   # <-- a reviewer should NOT be able to do this
    ]
    for role, action, extra in steps:
        result = execute(ToolCall(action, {"path": "total.py", "role": role, **extra}))
        flag = "   <-- a reviewer just REWROTE the code!" if action == "apply_fix" else ""
        print(f"  [{role:<8}] {action:<10} -> {result}{flag}")

    print(f"\nbug present now? {has_bug()}   <-- gone, silently")
    print("The reviewer didn't report the bug and leave it -- it patched it. Next review says")
    print("'looks good', and you can't tell code-that-was-right from code-that-was-quietly-fixed.")
