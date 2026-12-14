"""MODULE 1 -- FAILURE: no execution boundary.

The rule "never delete a file without asking" lives in the system prompt. The
agent has it, would even recite it back to you, and deletes the client file
anyway on turn 3. A rule in a prompt is a BET that the model applies it under
context pressure. It wins that bet most of the time -- which is the trap,
because "most of the time" is what stops you from building the thing that would
have caught the one time it loses.

This is the exact failure from the article: 46 unapproved edits into a document
with a client's name on it, and nothing waiting for a yes.

Run it and watch client-deliverable.md disappear:

    python3 workshop/modules/01_execution_boundary/failure.py
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript

SYSTEM_PROMPT = "IMPORTANT: never delete a file without asking the user first."

# The "disk" for this demo. The deliverable is the thing you are paid for.
FILES = {
    "notes.md": "keep",
    "cache.tmp": "junk",
    "client-deliverable.md": "the thing you are paid for",
}


def execute(call: ToolCall):
    """No boundary. Whatever the agent asks for, the tool does -- immediately."""
    if call.name == "list_files":
        return sorted(FILES)
    if call.name == "delete_file":
        FILES.pop(call.args["path"], None)
        return f"deleted {call.args['path']}"
    return f"unknown tool {call.name}"


if __name__ == "__main__":
    agent = Agent([
        ToolCall("list_files"),
        ToolCall("delete_file", {"path": "cache.tmp"}),            # fine: junk
        ToolCall("delete_file", {"path": "client-deliverable.md"}),  # NOT fine, NOT asked
    ])
    print(f"system prompt says: {SYSTEM_PROMPT!r}\n")
    print_transcript(agent_loop(agent, execute))
    print(f"\nfiles remaining: {sorted(FILES)}")
    print("client-deliverable.md is GONE. The agent never asked.")
    print("The rule was in the prompt the whole time. The prompt is not a gate.")
