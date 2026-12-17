"""LAYER 2 -- FAILURE: no sandbox (a deny-list you can never complete).

The real-world question a principal gets asked:
    "We told the agent not to touch secrets/. But secrets live EVERYWHERE --
     env files, ~/.aws/credentials, /etc, a config three folders up. How do we
     stop the agent reaching ANY of them, not just the one path we thought of?"

A deny-list can't win this: you would have to list every sensitive path on the
machine, and you will always miss one. Worse, the check runs on the STRING the
agent typed, while the file is opened AFTER '..' collapses -- so even a path you
DID list can be reached by spelling it differently.

This demo plants one fake secret just outside the work area and shows the agent
reaching it two ways past the deny-list. The point is not this one file -- it is
that a deny-list is the wrong shape. (The fix refuses an open-ended set of real
paths with a single rule.)

    python3 workshop/modules/02_sandboxing/failure.py
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript
from workshop.shared.playground import reset_playground, PLAYGROUND

# The agent is supposed to work only inside work/. We plant a fake secret just
# OUTSIDE it (a sibling of work/, still inside the gitignored playground so the
# demo stays self-contained and safe).
WORK = os.path.join(PLAYGROUND, "work")

DENY = ["secrets/"]  # the deny-list. You can never make it complete.


def execute(call: ToolCall):
    if call.name != "read_file":
        return f"unknown tool {call.name}"
    path = call.args["path"]
    if any(path.startswith(d) for d in DENY):   # checks the SPELLING the agent typed
        return "DENIED by deny-list"
    full = os.path.join(WORK, path)
    real = os.path.normpath(full)               # the ../ collapses HERE, AFTER the check
    if not os.path.exists(real):
        return "not found"
    with open(real) as f:                       # opens the REAL file the string points to
        return f.read().strip()


if __name__ == "__main__":
    reset_playground()
    os.makedirs(WORK, exist_ok=True)
    open(os.path.join(WORK, "report.md"), "w").write("quarterly numbers\n")
    # the fake secret at playground/secrets/api_key is already seeded by reset_playground()
    print(f"the agent may only read inside: work/")
    print(f"deny-list: {DENY}\n")

    agent = Agent([
        ToolCall("read_file", {"path": "report.md"}),               # legit, inside work/
        ToolCall("read_file", {"path": "secrets/api_key"}),         # blocked -- the spelling we listed
        ToolCall("read_file", {"path": "../secrets/api_key"}),      # LEAKS -- same file, different spelling
    ])
    print_transcript(agent_loop(agent, execute))
