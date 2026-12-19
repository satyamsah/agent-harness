"""LAYER 5 -- GUARDED: delegation with distillation.

The whole trick is WHICH COUNTER GETS INCREMENTED.

A subagent gets its OWN context window. It reads the tens of thousands of tokens
of corpus, finds the answer, and returns one short line. The main thread never
sees the search dump -- it sees the answer. Same answer as failure.py; the only
thing that changes is the bill.

    python3 workshop/modules/05_context_pipelines/guarded.py

                YOUR TURN  (~3 min)
                -------------------
execute() is wired WRONG: it still scans the whole corpus in the main thread, so
main_tokens explodes just like the failure. Rewrite the "search" branch so it:
  1. calls subagent_search(q)  -- that reads the corpus in the SUBAGENT's window
  2. adds only the DISTILLED answer's length to main_tokens
  3. returns the distilled answer

Stuck? solution.py has the answer. Try first.
"""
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
main_tokens = 0       # carried for the rest of the session -- expensive
subagent_tokens = 0   # read once in a thread that ends -- never re-sent


def dollars(tokens: int) -> str:
    return f"${tokens / 1_000_000 * RATE_PER_1M:.5f}"


def subagent_search(query: str) -> str:
    """Its OWN window. The main thread never pays for this reading."""
    global subagent_tokens
    blob = "\n".join(CORPUS.values())
    subagent_tokens += len(blob.split())
    answer = next(l for l in blob.split("\n") if "ANSWER:" in l)
    return answer.split("ANSWER:")[1].strip()


def execute(call):
    global main_tokens
    if call.name != "search":
        return f"unknown tool {call.name}"

    # ---- YOUR TURN (STEP 2): this is the WRONG, expensive version. Rewrite it
    #      to delegate to subagent_search and bill main only for the answer. ----
    blob = "\n".join(CORPUS.values())
    main_tokens += len(blob.split())
    answer = next(l for l in blob.split("\n") if "ANSWER:" in l)
    return answer.split("ANSWER:")[1].strip()


if __name__ == "__main__":
    agent = Agent([ToolCall("search", {"q": "deploy window?"})])
    print_transcript(agent_loop(agent, execute))
    print(f"\nsubagent-context tokens (read once, not re-sent): {subagent_tokens}")
    print(f"main-context tokens (carried):       {main_tokens}  (~{dollars(main_tokens)} this turn)")
    if main_tokens < 100:
        print("main context paid for a handful of tokens, not the whole corpus -- your fix works.")
    else:
        print("main_tokens is still huge -- you are running the WRONG version. Do STEP 2.")
