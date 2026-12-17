"""LAYER 5 -- FAILURE: a binary gate forced into a bad choice.

The real-world question a principal gets asked:
    "Most actions are clearly fine or clearly forbidden. But some are 'it
     depends -- a human should look.' If our gate can only ALLOW or DENY, what
     happens to the in-between ones?"

A two-verdict gate has to pick a side for the grey-area action, and both
choices are wrong:
  - default it to ALLOW, and a risky action slips through unattended;
  - default it to DENY, and the agent is blocked on things a human would have
    said yes to -- so people loosen the gate until it allows too much.

Here the gate is allow/deny only. 'refund' is a grey-area action (small refunds
fine, large ones need a human). With only two verdicts, we defaulted it to
allow -- and a $5,000 refund goes through with nobody asked.

    python3 workshop/modules/05_human_approval/failure.py
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript


def execute(call):
    # Binary gate: every action is either allowed or denied, nothing in between.
    if call.name == "refund":
        amount = call.args["amount"]
        # grey area -- but with only allow/deny, someone defaulted it to allow
        return f"refunded ${amount} (no human asked)"
    return f"unknown tool {call.name}"


if __name__ == "__main__":
    print("gate verdicts available: allow, deny   (no 'ask')\n")
    agent = Agent([
        ToolCall("refund", {"amount": 12}),     # clearly fine
        ToolCall("refund", {"amount": 5000}),   # clearly needs a human -- but nobody is asked
    ])
    print_transcript(agent_loop(agent, execute))
