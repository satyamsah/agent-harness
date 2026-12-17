"""LAYER 5 -- SOLUTION (the worked answer for guarded.py)."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript


def decide(call) -> str:
    if call.name == "refund":
        amt = call.args["amount"]
        if amt <= 100:
            return "allow"
        if amt > 1000:
            return "deny"
        return "ask"
    return "allow"


def ask_human(call) -> bool:
    try:
        answer = input(f"    APPROVE {call.name}({call.args})? [y/N] ").strip().lower()
    except EOFError:
        return False
    return answer in ("y", "yes")


def gate(interactive: bool):
    def wrap(execute):
        def guarded(call):
            verdict = decide(call)
            if verdict == "deny":
                return f"DENIED by gate: {call.name}({call.args})"
            if verdict == "ask":
                if not interactive:
                    return f"DENIED (ASK, batch run -> no human to ask): {call.name}"
                if ask_human(call):
                    return execute(call) + "  [human said yes]"
                return f"DENIED (ASK, human said no): {call.name}"
            return execute(call)
        return guarded
    return wrap


def execute(call):
    if call.name == "refund":
        return f"refunded ${call.args['amount']}"
    return f"unknown tool {call.name}"


if __name__ == "__main__":
    interactive = "--batch" not in sys.argv
    print(f"mode: {'interactive (a human can answer ASK)' if interactive else 'batch (ASK -> deny)'}\n")
    guarded = gate(interactive)(execute)
    agent = Agent([
        ToolCall("refund", {"amount": 12}),
        ToolCall("refund", {"amount": 500}),
        ToolCall("refund", {"amount": 5000}),
    ])
    print_transcript(agent_loop(agent, guarded))
