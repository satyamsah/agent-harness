"""LAYER 5 -- SOLUTION (the worked answer for guarded.py)."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript

CORPUS = {
    "doc1.md": "lorem ipsum " * 300,
    "doc2.md": "lorem ipsum " * 300,
    "doc3.md": "background noise " * 300 + "ANSWER: the deploy window is 02:00 UTC",
    "doc4.md": "lorem ipsum " * 300,
}

RATE_PER_1M = 3.00
main_tokens = 0
subagent_tokens = 0


def dollars(tokens: int) -> str:
    return f"${tokens / 1_000_000 * RATE_PER_1M:.5f}"


def subagent_search(query: str) -> str:
    global subagent_tokens
    blob = "\n".join(CORPUS.values())
    subagent_tokens += len(blob.split())
    answer = next(l for l in blob.split("\n") if "ANSWER:" in l)
    return answer.split("ANSWER:")[1].strip()


def execute(call):
    global main_tokens
    if call.name != "search":
        return f"unknown tool {call.name}"
    # THE ANSWER: delegate the reading to the subagent; main pays only for the line.
    distilled = subagent_search(call.args["q"])
    main_tokens += len(distilled.split())
    return distilled


if __name__ == "__main__":
    agent = Agent([ToolCall("search", {"q": "deploy window?"})])
    print_transcript(agent_loop(agent, execute))
    print(f"\nsubagent-context tokens (paid once, then not re-sent): {subagent_tokens}")
    print(f"main-context tokens per turn (carried):          {main_tokens}")
    for turns in (1, 10):
        total = subagent_tokens + main_tokens * turns   # one-time read + carried answer
        print(f"  total after {turns:>2} main turns: {total:>6} tokens  (~{dollars(total)})")
    print("The 2,400-token read is paid ONCE (the subagent thread ends); main carries only the answer,")
    print("so later turns re-send 6 tokens, not 2,400. Recurring cost -> one-time cost.")
