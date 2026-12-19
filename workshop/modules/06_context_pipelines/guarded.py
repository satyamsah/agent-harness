"""LAYER 6 -- GUARDED: keep the corpus out of the main history (real multi-turn).

Same real 5-turn conversation as failure.py, with real per-turn token counts.
The naive turn-1 search dumps the whole corpus into the main history, so it's
re-sent every turn. Your job: route the read through a subagent so only the
short answer enters the main history.

    python3 workshop/modules/06_context_pipelines/guarded.py

                YOUR TURN  (~3 min)
                -------------------
In turn 1 below, the stub puts the whole corpus into the main history
(`turn_content = user_msg + corpus_blob`). Rewrite that branch so it instead:
  1. reads the corpus in the SUBAGENT (call subagent_search()),
  2. puts ONLY the returned answer into the main history.
Stuck? solution.py has the answer.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

CORPUS = {
    "doc1.md": "lorem ipsum " * 300,
    "doc2.md": "lorem ipsum " * 300,
    "doc3.md": "background noise " * 300 + "ANSWER: the deploy window is 02:00 UTC",
    "doc4.md": "lorem ipsum " * 300,
}
SYSTEM = "you are a helpful ops assistant."
RATE_PER_1M = 3.00

TURNS = [
    "what's the deploy window?",
    "thanks -- and who owns that service?",
    "is the window the same on weekends?",
    "ok, note that for later.",
    "anything else I should know before the deploy?",
]


def tokens(text: str) -> int:
    return len(text.split())


def dollars(tok: int) -> str:
    return f"${tok / 1_000_000 * RATE_PER_1M:.5f}"


def subagent_search() -> tuple[str, int]:
    """Reads the whole corpus in the subagent's own throwaway history; returns
    the one-line answer and the tokens the subagent paid (once)."""
    blob = "\n".join(CORPUS.values())
    subagent_cost = tokens(SYSTEM + "\n" + blob)
    answer = next(l for l in blob.split("\n") if "ANSWER:" in l).split("ANSWER:")[1].strip()
    return answer, subagent_cost


def turn_one_content(user_msg: str) -> tuple[str, int]:
    """Build turn 1's main-history content, and return (content, subagent_cost)."""
    # ---- YOUR TURN (STEP 2): replace this stub ----
    # STUB: dumps the WHOLE corpus into the main history -- re-sent every turn.
    return user_msg + "\n" + "\n".join(CORPUS.values()), 0

    # Hint (write it yourself):
    #   answer, subagent_cost = subagent_search()
    #   return user_msg + "\nassistant: " + answer, subagent_cost


if __name__ == "__main__":
    history: list[str] = []
    total_main = 0
    subagent_once = 0

    print("same chat -- only turn 1's search strategy differs:\n")
    for i, user_msg in enumerate(TURNS, 1):
        if i == 1:
            turn_content, subagent_once = turn_one_content(user_msg)
        else:
            turn_content = user_msg
        history.append(turn_content)
        cost = tokens(SYSTEM + "\n" + "\n".join(history))
        total_main += cost
        print(f"  turn {i}: main sent {cost:>5} tokens  (~{dollars(cost)})")

    grand = subagent_once + total_main
    print(f"\nsubagent one-time read: {subagent_once} tokens   main over {len(TURNS)} turns: {total_main} tokens")
    print(f"grand total: {grand} tokens  (~{dollars(grand)})")
    if total_main < 1000:
        print("Main history stays tiny -- the corpus was read once in the subagent. Your fix works.")
    else:
        print("Main history is huge -- the corpus is still dumped into it. Do STEP 2.")
