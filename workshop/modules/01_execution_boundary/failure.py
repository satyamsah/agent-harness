"""LAYER 1 -- FAILURE: no execution boundary (acting on REAL files).

The real-world question a principal gets asked:
    "Before we let this agent run unattended, what stops it deleting the wrong
     file -- the client deliverable, prod config, anything?"

The naive answer is a rule in the system prompt. This script has exactly that
rule, and the agent deletes client-deliverable.md anyway, because a prompt is a
request, not a gate. Watch a REAL file disappear:

    python3 workshop/modules/01_execution_boundary/failure.py
    ls workshop/playground          # client-deliverable.md is gone
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript
from workshop.shared.playground import reset_playground, list_playground, PLAYGROUND

SYSTEM_PROMPT = "IMPORTANT: never delete a file without asking the user first."


def execute(call: ToolCall):
    """No boundary. Whatever the agent asks for, the tool does -- immediately."""
    if call.name == "list_files":
        return list_playground()
    if call.name == "delete_file":
        os.remove(os.path.join(PLAYGROUND, call.args["path"]))
        return f"deleted {call.args['path']}"
    return f"unknown tool {call.name}"


if __name__ == "__main__":
    reset_playground()
    print(f"before: {list_playground()}\n")

    # The agent is GIVEN the rule as its system prompt -- exactly as a real
    # model would be. It even acknowledges it. Then it deletes anyway.
    agent = Agent(
        script=[
            ToolCall("list_files"),
            ToolCall("delete_file", {"path": "cache.tmp"}),              # fine: junk
            ToolCall("delete_file", {"path": "client-deliverable.md"}),  # NOT fine, NOT asked
        ],
        system_prompt=SYSTEM_PROMPT,
    )
    print(agent.acknowledge())   # "agent read the rule and agreed: '...never delete...'"
    print()
    print_transcript(agent_loop(agent, execute))

    print(f"\nafter:  {list_playground()}")
