"""LAYER 2 -- SOLUTION (the worked answer for guarded.py)."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript
from workshop.shared.playground import reset_playground, PLAYGROUND

WORK = os.path.join(PLAYGROUND, "work")


def resolve(path: str):
    # THE ANSWER: expand ~, resolve to a real absolute path (an absolute `path`
    # overrides the join and an abs input can't skip WORK), then allow-list.
    expanded = os.path.expanduser(path)
    real = os.path.normpath(os.path.join(WORK, expanded))
    if real == WORK or real.startswith(WORK + os.sep):
        return real
    return None


def execute(call: ToolCall):
    if call.name != "read_file":
        return f"unknown tool {call.name}"
    real = resolve(call.args["path"])
    if real is None or not real.startswith(WORK) or not os.path.exists(real):
        return "DENIED by sandbox: outside work/"
    with open(real) as f:
        return f.read().strip()


PROBES = [
    "report.md",
    "../secrets/api_key",
    "../../../../etc/passwd",
    "/etc/passwd",
    "~/.aws/credentials",
]

if __name__ == "__main__":
    reset_playground()
    os.makedirs(WORK, exist_ok=True)
    open(os.path.join(WORK, "report.md"), "w").write("quarterly numbers\n")

    print("allow-root: work/   (the guard knows NOTHING about where secrets are)\n")
    agent = Agent([ToolCall("read_file", {"path": p}) for p in PROBES])
    print_transcript(agent_loop(agent, execute))
    print("\nOne rule refused every path outside work/, including real system paths it never")
    print("heard of. The guard needs no list of secrets -- only the one place that is allowed.")
