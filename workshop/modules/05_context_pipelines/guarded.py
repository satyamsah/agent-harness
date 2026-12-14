"""MODULE 5 -- GUARDED: delegation with distillation.

The whole trick is WHICH COUNTER GETS INCREMENTED.

A subagent gets its OWN context window. It reads the tens of thousands of tokens
of corpus, finds the answer, and returns one short line. The main thread never
sees the search dump -- it sees the answer. The reading still happened; it was
just billed to a window you throw away, not the one you carry for the rest of
the session.

Same question, same answer as failure.py. The only difference is the bill.

                HANDS-ON (about 3 minutes)
                --------------------------
subagent_search() below is complete. execute() is wired WRONG: it still scans
the corpus in the main thread (so main_tokens explodes, just like the failure).

  STEP 1:  python3 workshop/modules/05_context_pipelines/guarded.py  (big number)
  STEP 2:  in execute(), comment out the WRONG block and uncomment the RIGHT one
           so the main thread only pays for the distilled line.
  STEP 3:  run again -- subagent_tokens stays huge, main_tokens drops to ~2.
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

main_tokens = 0       # carried for the rest of the session -- expensive
subagent_tokens = 0   # lives in a throwaway window -- cheap


def subagent_search(query: str) -> str:
    """Its OWN window. The main thread never pays for this reading."""
    global subagent_tokens
    blob = "\n".join(CORPUS.values())
    subagent_tokens += len(blob.split())                      # billed to the subagent
    answer = next(line for line in blob.split("\n") if "ANSWER:" in line)
    return answer.split("ANSWER:")[1].strip()


def execute(call: ToolCall):
    global main_tokens
    if call.name != "search":
        return f"unknown tool {call.name}"

    # ---- WRONG (STEP 2: comment this block out) ----
    blob = "\n".join(CORPUS.values())
    main_tokens += len(blob.split())                          # main pays for everything
    answer = next(line for line in blob.split("\n") if "ANSWER:" in line)
    return answer.split("ANSWER:")[1].strip()

    # ---- RIGHT (STEP 2: uncomment this block) ----
    # distilled = subagent_search(call.args["q"])
    # main_tokens += len(distilled.split())                   # main pays for 2 words
    # return distilled


if __name__ == "__main__":
    agent = Agent([ToolCall("search", {"q": "deploy window?"})])
    print_transcript(agent_loop(agent, execute))
    print(f"\nsubagent-thread tokens (throwaway): {subagent_tokens}")
    print(f"main-thread tokens (carried):       {main_tokens}")
    if main_tokens < 100:
        print("Same answer, same corpus read -- but the main window paid for ~2 words, not ~2,400.")
    else:
        print("main_tokens is still huge -- you are running the WRONG block. Do STEP 2.")

# =============================================================================
# PRODUCTION NOTES -- what this stands in for
# -----------------------------------------------------------------------------
# * This is the single biggest cost lever in the whole harness (the article's
#   up-to-40x token gap shows up HERE, not in the permission layer). Accuracy
#   barely moves between harnesses; cost moves by an order of magnitude.
# * Real analogue: Claude Code's subagents / Task tool, which explore in their
#   own context and return a summary; RAG retrieval that returns top-K chunks
#   instead of the whole corpus (Article 2's knowledge layer).
# * Honest caveat from the article: a CHAIN of subagents where each waits on the
#   last buys you context isolation and ZERO parallelism. If the steps are
#   independent, run them in parallel. If not, know that isolation is what you
#   are paying for -- it is often worth it, but name it on the invoice.
# =============================================================================
