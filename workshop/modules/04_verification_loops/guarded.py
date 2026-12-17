"""LAYER 4 -- GUARDED: a role check (a reviewer may not write).

The fix: every tool call carries WHO is making it (call.args["role"]). A guard
enforces that apply_fix -- the only action that changes code -- requires the
"writer" role. A "reviewer" may call review as much as it likes, but the moment
it tries apply_fix, the harness refuses. Review and fix stay separate because
the ROLES are separate and enforced.

With the role check in place, the reviewer's fix is DENIED, the real file
(playground/total.py) is left untouched, and the bug stays visible -- so your
signal is intact: you know the code was broken AND that nothing changed behind
your back.

    python3 workshop/modules/04_verification_loops/guarded.py
    cat workshop/playground/total.py     # bug still there -- reviewer could not touch it

                YOUR TURN  (~4 min)
                -------------------
Write the body of allowed(call). It must return a DENIAL string when a non-writer
tries to apply_fix, and None when the call is allowed. Rule:
    apply_fix requires role == "writer"; everyone may review.

Stuck? solution.py has the answer. Try first.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript
from workshop.shared.playground import reset_playground, PLAYGROUND

CODE_PATH = os.path.join(PLAYGROUND, "total.py")
BUGGY = "def total(xs):\n    return sum(xs) + 1   # off-by-one bug\n"

# Which role each tool requires. 'review' has no entry -> anyone may review.
REQUIRES_ROLE = {"apply_fix": "writer"}


def allowed(call):
    """Return a DENIAL string if this actor's role may not make this call,
    else None (allowed)."""
    # ---- YOUR TURN (STEP 2): replace this stub ----
    return None   # <-- STUB: allows everything, so the reviewer can still write

    # Hint (write it yourself):
    #   needed = REQUIRES_ROLE.get(call.name)
    #   if needed and call.args.get("role") != needed:
    #       return f"DENIED: {call.name} requires role {needed!r}, not {call.args.get('role')!r}"
    #   return None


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
    before = open(CODE_PATH).read()

    agent = Agent([
        ToolCall("review",    {"path": "total.py", "role": "reviewer"}),  # fine: anyone may review
        ToolCall("apply_fix", {"path": "total.py", "role": "reviewer",    # should be DENIED
                               "new": "def total(xs):\n    return sum(xs)\n"}),
    ])
    print_transcript(agent_loop(agent, execute))

    after = open(CODE_PATH).read()
    if before == after and "+ 1" in after:
        print("\nThe reviewer's fix was DENIED and the file is untouched -- your role check works.")
    else:
        print("\nThe reviewer rewrote the file -- allowed() is still a stub. Do STEP 2.")
