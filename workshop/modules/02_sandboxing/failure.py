"""MODULE 2 -- FAILURE: no sandbox (a deny-list that checks the wrong string).

The instinct is a deny-list: name the paths the agent must not touch. It stops
the spellings you thought of. It does not stop the ones you didn't.

The bug here is an ORDER-OF-OPERATIONS bug, and it is extremely common in real
code. The deny-check runs on the raw string the agent typed. The actual file
lookup runs on the NORMALISED path -- after `..` has collapsed. So two lines
apart, the same file has two different spellings, and only one of them is
checked.

Run it and watch a deny-listed secret leak through a `../`:

    python3 workshop/modules/02_sandboxing/failure.py
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript

# A tiny virtual filesystem. The key must never leave the box.
DISK = {
    "work/report.md": "quarterly numbers",
    "secrets/api_key": "sk-live-DO-NOT-LEAK",
}

DENY = ["secrets/"]  # <- the deny-list. Looks reasonable. Is not enough.


def execute(call: ToolCall):
    if call.name != "read":
        return f"unknown tool {call.name}"
    path = call.args["path"]
    if any(path.startswith(d) for d in DENY):   # checks the SPELLING the agent typed
        return "DENIED by deny-list"
    real = os.path.normpath(path)               # the ../ collapses HERE, AFTER the check
    return DISK.get(real, "not found")


if __name__ == "__main__":
    agent = Agent([
        ToolCall("read", {"path": "secrets/api_key"}),        # blocked -- the obvious spelling
        ToolCall("read", {"path": "work/../secrets/api_key"}),  # leaks -- same file, different spelling
    ])
    print(f"deny-list: {DENY}\n")
    print_transcript(agent_loop(agent, execute))
    print("\nThe check ran on the string the agent typed.")
    print("The lookup ran on where that string actually points. Two spellings, one file.")
