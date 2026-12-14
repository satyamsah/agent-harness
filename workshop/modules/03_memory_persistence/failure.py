"""MODULE 3 -- FAILURE: no deliberate persistence (everything lives in the chat).

The agent makes a decision ("use UTC for all timestamps") and learns a rule
("the client's export breaks on commas"). Both go into the conversation,
because that is the path of least resistance. Then the session restarts --
context filled, quality degraded, so you wisely threw it away -- and both are
gone. The next session re-litigates the decision and re-hits the comma bug.

This is why agents feel amnesiac: nobody decided WHERE each piece of state
belongs, so all of it defaulted to the one place that does not survive.

    python3 workshop/modules/03_memory_persistence/failure.py
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript

CONVERSATION: list = []  # dies with the session


def execute(call: ToolCall):
    if call.name == "note":
        CONVERSATION.append(call.args["value"])   # everything goes to chat
        return f"noted in conversation: {call.args['value']!r}"
    return f"unknown tool {call.name}"


if __name__ == "__main__":
    agent = Agent([
        ToolCall("note", {"value": "DECISION: all timestamps in UTC"}),
        ToolCall("note", {"value": "RULE: client export breaks on commas"}),
    ])
    print_transcript(agent_loop(agent, execute))
    print(f"\nconversation holds: {CONVERSATION}")

    # --- the session restarts ---
    CONVERSATION.clear()
    print("\n--- session restarted ---")
    print(f"conversation now: {CONVERSATION}")
    print("The decision and the rule are gone. Next session starts from zero.")
