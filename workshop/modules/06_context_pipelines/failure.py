"""LAYER 6 -- FAILURE: no context pipeline (the whole corpus rides in the history).

The real-world question a principal gets asked:
    "Why is this agent so expensive? It answers correctly, but the bill grows
     every turn."

Because a real agent re-sends its ENTIRE conversation history to the model on
every turn -- that's how the APIs bill. So if a search dumps the whole corpus
into the main thread's history on turn 1, you pay for that corpus again on
turn 2, turn 3, ... for the rest of the conversation.

This does NOT fake the cost with a multiplication. It runs a real multi-turn
conversation, builds the exact input sent each turn (system + full history +
the new message), and counts the tokens actually sent. (Tokens are counted as
words -- the ratio is the point, not the unit.)

    python3 workshop/modules/06_context_pipelines/failure.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

# A corpus. Only one document answers the question.
CORPUS = {
    "doc1.md": "lorem ipsum " * 300,
    "doc2.md": "lorem ipsum " * 300,
    "doc3.md": "background noise " * 300 + "ANSWER: the deploy window is 02:00 UTC",
    "doc4.md": "lorem ipsum " * 300,
}
SYSTEM = "you are a helpful ops assistant."
RATE_PER_1M = 3.00

# A real conversation, as (user question, assistant answer) pairs. Turn 1's answer
# comes from searching the corpus; the rest are ordinary follow-ups.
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


def search_dumping_everything() -> str:
    """The naive tool: the whole corpus becomes part of the turn's content."""
    return "\n".join(CORPUS.values())


if __name__ == "__main__":
    history: list[str] = []          # everything said so far -- re-sent every turn
    total_billed = 0

    print("a real chat. each turn the model is sent: system + the ENTIRE history so far + the new message.")
    print("watch the per-turn bill climb as the history grows (and the corpus rides along the whole time):\n")

    for i, (question, answer) in enumerate(CHAT, 1):
        time.sleep(1.2)
        # turn 1 runs the search, which dumps the whole corpus into the history
        user_turn = question
        if i == 1:
            user_turn += "\n[tool: search -> " + search_dumping_everything() + "]"
        history.append("user: " + user_turn)
        history.append("assistant: " + answer)

        # the real input re-sent to the model THIS turn = system + everything so far
        sent = SYSTEM + "\n" + "\n".join(history)
        cost = tokens(sent)
        total_billed += cost

        print(f"  turn {i}")
        print(f"    user:      {question}")
        print(f"    assistant: {answer}")
        note = "  <- corpus dumped into history here" if i == 1 else "  <- still re-sending that corpus"
        print(f"    billed this turn: {cost:>5} tokens (~{dollars(cost)}){note}\n")

    print(f"total over {len(CHAT)} turns: {total_billed} tokens  (~{dollars(total_billed)})")
    print("The corpus was read ONCE (turn 1) but RE-SENT on every turn, because it lives in the history.")
