"""LAYER 3 -- FAILURE: no deliberate persistence (everything lives in the chat).

The real-world question a principal gets asked:
    "Why does the agent keep forgetting decisions we already made, and re-asking
     things we told it last week?"

Because its only memory is the conversation -- a list in RAM -- and RAM does not
survive the process ending. A decision ("use UTC") and a hard-won rule go into
the chat, and both vanish on the next run.

This is a REAL restart, not a simulated one: the script writes to RAM, then
RE-RUNS ITSELF as a brand-new child process. The child shares no RAM with the
parent, so it starts empty -- proving nothing was persisted anywhere.

    python3 workshop/modules/03_memory_persistence/failure.py
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript

CONVERSATION: list = []  # the agent's only memory -- a list in RAM


def execute(call):
    if call.name == "note":
        CONVERSATION.append(call.args["value"])
        return f"noted in conversation: {call.args['value']!r}"
    return f"unknown tool {call.name}"


def first_run():
    agent = Agent([
        ToolCall("note", {"value": "DECISION: all timestamps in UTC"}),
        ToolCall("note", {"value": "RULE: client export breaks on commas"}),
    ])
    print_transcript(agent_loop(agent, execute))
    print(f"\nconversation (RAM) holds: {CONVERSATION}")


def second_run():
    # A genuinely new process. It never ran first_run(); its RAM is its own.
    print(f"conversation (RAM) in the NEW process: {CONVERSATION}")
    print("Empty. Nothing was written anywhere durable, so the new process starts from zero.")


if __name__ == "__main__":
    if "--restarted" in sys.argv:
        second_run()
    else:
        first_run()
        print("\n--- starting a REAL new process (not a simulated restart) ---")
        subprocess.run([sys.executable, __file__, "--restarted"])
