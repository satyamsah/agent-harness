"""MODULE 4 -- FAILURE: the reviewer can write.

You add a reviewer subagent to catch bugs. Helpful instinct. But you give it
write access, so when it finds the off-by-one it just... fixes it. Silently.

That sounds efficient and it destroys your signal. You can no longer tell the
difference between code that was RIGHT and code that was WRONG and got patched
on the way past. Every run now reports "looks good," because anything bad was
repaired before you saw it. The reviewer has become a second author.

    python3 workshop/modules/04_verification_loops/failure.py
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript

CODE = {"total.py": "def total(xs): return sum(xs) + 1"}  # the + 1 is the bug


def execute(call: ToolCall):
    if call.name == "review":
        src = CODE[call.args["path"]]
        if "+ 1" in src:
            # reviewer has write access, so it "helpfully" repairs in place
            CODE[call.args["path"]] = src.replace(" + 1", "")
            return "found off-by-one and fixed it"      # <- signal destroyed
        return "looks good"
    return f"unknown tool {call.name}"


if __name__ == "__main__":
    agent = Agent([
        ToolCall("review", {"path": "total.py"}),
        ToolCall("review", {"path": "total.py"}),   # second pass now says "looks good"
    ])
    print_transcript(agent_loop(agent, execute))
    print(f"\nfinal code: {CODE['total.py']!r}")
    print("The bug is gone, but so is the evidence it was ever there.")
    print("Run this on 1,000 files and you cannot tell which ones were broken.")
