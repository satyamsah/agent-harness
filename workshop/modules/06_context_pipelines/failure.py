"""LAYER 5 -- FAILURE: no context pipeline (everything lands in the window).

The real-world question a principal gets asked:
    "Why is this agent so expensive? It answers correctly, but the bill is
     enormous and grows every turn."

Because the naive harness reads the WHOLE corpus into the main context window to
find one fact. It works -- the answer is right. But every one of those tokens is
now in the window, and you pay for them again on every later turn. This is where
the up-to-40x cost gap between harnesses comes from. Not accuracy. Cost.

We make the cost REAL: a running token + dollar counter. (Rate is a documented
assumption, not a live bill.)

    python3 workshop/modules/05_context_pipelines/failure.py
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript

# A corpus. Only one document actually answers the question.
CORPUS = {
    "doc1.md": "lorem ipsum " * 300,
    "doc2.md": "lorem ipsum " * 300,
    "doc3.md": "background noise " * 300 + "ANSWER: the deploy window is 02:00 UTC",
    "doc4.md": "lorem ipsum " * 300,
}

RATE_PER_1M = 3.00          # assume $3.00 per 1M input tokens (documented assumption)
main_tokens = 0             # what the MAIN thread pays for, turn after turn


def dollars(tokens: int) -> str:
    return f"${tokens / 1_000_000 * RATE_PER_1M:.5f}"


def execute(call):
    global main_tokens
    if call.name == "search":
        blob = "\n".join(CORPUS.values())            # dump the ENTIRE corpus into main
        main_tokens += len(blob.split())             # ...and pay for all of it, here
        answer = next(l for l in blob.split("\n") if "ANSWER:" in l)
        return answer.split("ANSWER:")[1].strip()
    return f"unknown tool {call.name}"


if __name__ == "__main__":
    agent = Agent([ToolCall("search", {"q": "deploy window?"})])
    print_transcript(agent_loop(agent, execute))
    print(f"\nmain-context tokens this turn: {main_tokens}  (~{dollars(main_tokens)})")
    # the corpus is now in the main thread, so it is re-sent on every later turn
    for turns in (1, 10):
        print(f"  carried over {turns:>2} main turns: {main_tokens * turns:>6} tokens  (~{dollars(main_tokens * turns)})")
