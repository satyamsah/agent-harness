"""LAYER 6 -- SOLUTION: read the corpus in a subagent; only the answer rides the history.

Same real chat as failure.py, same real per-turn token counting -- the only
difference is that turn 1's search runs in a SUBAGENT whose history ends, so the
main thread's history carries only the short answer, not the whole corpus.

Nothing is faked: the per-turn numbers are the real size of what the main thread
re-sends each turn.

    python3 workshop/modules/06_context_pipelines/solution.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

CORPUS = {
    "doc1.md": "lorem ipsum " * 300,
    "doc2.md": "lorem ipsum " * 300,
    "doc3.md": "background noise " * 300 + "ANSWER: the deploy window is 02:00 UTC",
    "doc4.md": "lorem ipsum " * 300,
}
SYSTEM = "you are a helpful ops assistant."
RATE_PER_1M = 3.00

CHAT = [
    ("what's the deploy window?",                 "the deploy window is 02:00 UTC."),
    ("thanks -- who owns that service?",          "the platform team owns it."),
    ("is the window the same on weekends?",       "yes, 02:00 UTC every day."),
    ("ok, note that for later.",                  "noted."),
    ("anything else before the deploy?",          "drain traffic first, then deploy."),
]


def tokens(text: str) -> int:
    return len(text.split())


def dollars(tok: int) -> str:
    return f"${tok / 1_000_000 * RATE_PER_1M:.5f}"


def subagent_search() -> tuple[str, int]:
    """Reads the whole corpus in the subagent's own (throwaway) history; returns
    the one-line answer and the tokens the subagent paid -- once."""
    blob = "\n".join(CORPUS.values())
    subagent_cost = tokens(SYSTEM + "\n" + blob)
    answer = next(l for l in blob.split("\n") if "ANSWER:" in l).split("ANSWER:")[1].strip()
    return answer, subagent_cost


if __name__ == "__main__":
    history: list[str] = []
    total_main = 0
    subagent_once = 0

    print("same chat -- but turn 1's search runs in a subagent; only its answer joins the main history.")
    print("watch the per-turn main bill stay tiny even though the corpus was read:\n")

    for i, (question, answer) in enumerate(CHAT, 1):
        time.sleep(1.2)
        if i == 1:
            # the corpus is read in the subagent; only the short answer comes back to main
            found, subagent_once = subagent_search()
            answer = f"the deploy window is {found}." if "the deploy window" not in found else found
        history.append("user: " + question)
        history.append("assistant: " + answer)

        cost = tokens(SYSTEM + "\n" + "\n".join(history))
        total_main += cost
        print(f"  turn {i}")
        print(f"    user:      {question}")
        print(f"    assistant: {answer}")
        note = "  <- corpus read in subagent; only the answer joins main" if i == 1 else ""
        print(f"    main billed this turn: {cost:>3} tokens (~{dollars(cost)}){note}\n")

    grand = subagent_once + total_main
    print(f"subagent read the corpus ONCE: {subagent_once} tokens (~{dollars(subagent_once)}), then its history ended")
    print(f"main thread over {len(CHAT)} turns: {total_main} tokens (~{dollars(total_main)})")
    print(f"grand total: {grand} tokens  (~{dollars(grand)})   vs ~12,000 the naive way")
    print("The corpus is paid once, not re-sent every turn.")
