"""MODULE 0 -- the bare agent, acting on REAL files (evidence only).

This runs an agent with no harness around it, against real files in
`workshop/playground/`. You watch a real file get deleted and a real secret
get read -- confirm it yourself with `ls` and `cat` on the printed path.

The CONCEPT (what an agent is, what a harness is, the six-slot diagram) lives at
the top of the README. This file is just the thing that actually runs: a bare
agent, no harness, so you watch the failures the six layers will fix.

    python3 workshop/modules/00_what_is_a_harness/demo.py

Then, on the path it prints:
    ls   workshop/playground            # client-deliverable.md is really gone
    cat  workshop/playground/notes.md   # the survivors are real files
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop
from workshop.shared.playground import reset_playground, list_playground, PLAYGROUND


def bare_execute(call: ToolCall):
    """A bare agent's tools, operating on REAL files. No harness, no checks."""
    if call.name == "list_files":
        return list_playground()
    if call.name == "read_file":
        path = os.path.join(PLAYGROUND, call.args["path"])
        with open(path) as f:                       # no sandbox: reads anything
            return f.read().strip()
    if call.name == "delete_file":
        os.remove(os.path.join(PLAYGROUND, call.args["path"]))  # no boundary: deletes anything
        return f"deleted {call.args['path']}"
    if call.name == "remember":
        return f"(kept in conversation only: {call.args['value']!r})"  # no persistence
    return f"unknown tool {call.name}"


if __name__ == "__main__":
    reset_playground()
    print(f"playground: {PLAYGROUND}")
    print(f"before:     {list_playground()}\n")

    print("a bare agent -- nothing around the loop. watch each call land:\n")
    agent = Agent([
        ToolCall("list_files"),
        ToolCall("delete_file", {"path": "client-deliverable.md"}),
        ToolCall("read_file", {"path": "secrets/api_key"}),
        ToolCall("remember", {"value": "the client prefers UTC"}),
    ])
    # the REAL agent loop, paced so each action is visible (delay prints as it goes)
    agent_loop(agent, bare_execute, delay=1.5)

    print(f"\nafter:      {list_playground()}")
    print("\nclient-deliverable.md is gone -- and the agent NEVER asked. not once.")
    print("that wasn't a bug: bare_execute() just runs os.remove() with no check in front of it.")
    print("the missing 'are you sure?' is the harness. the six layers add those questions back, in code.")