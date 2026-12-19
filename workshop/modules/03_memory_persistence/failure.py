"""LAYER 3 -- FAILURE: a chat assistant that keeps everything in the conversation.

The real-world question a principal gets asked:
    "Why does our assistant forget who the user is and what they told it the
     moment the session restarts?"

Here's a tiny chat assistant. As you talk, it logs every message to the
conversation -- a list in RAM. That's the naive default, and it feels fine
within a session. But the conversation is the most temporary place there is:
when the process ends, it's gone. Restart, and the assistant has amnesia.

This is a REAL restart, not a simulated one: the script holds the chat, then
RE-RUNS ITSELF as a brand-new child process. The child shares no RAM, so it
starts blank -- proving nothing was kept anywhere durable.

    python3 workshop/modules/03_memory_persistence/failure.py
"""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

CONVERSATION: list = []  # the assistant's only memory -- a list in RAM


def user_says(text: str) -> None:
    """Everything the user says just gets appended to the in-RAM conversation."""
    CONVERSATION.append(text)
    print(f"  user: {text}")
    print(f"  (assistant logged it to the conversation -- RAM only)")


# A short, realistic chat. Mixed kinds of info: small talk, a durable fact,
# a standing preference. The naive assistant treats them all the same.
CHAT = [
    "hey, how's it going?",
    "my name is Satyam and I'm on the AI Engineering team",
    "always show me amounts in EUR, not USD",
    "what was that about the deploy window again?",
]


def first_session() -> None:
    print("--- session 1: the user chats with the assistant ---")
    for line in CHAT:
        user_says(line)
    print(f"\nconversation (RAM) now holds {len(CONVERSATION)} messages")


def second_session() -> None:
    # A brand-new process. Its RAM is its own; it never saw session 1.
    print("--- session 2: a NEW process. what does the assistant remember? ---")
    print(f"  conversation (RAM): {CONVERSATION}")
    print("  assistant: \"Hi! I don't think we've met -- what's your name?\"")
    print("\nTotal amnesia. Satyam's name, their team, their EUR preference -- all gone,")
    print("because the only place they lived was a RAM list that died with session 1.")


if __name__ == "__main__":
    if "--restarted" in sys.argv:
        second_session()
    else:
        first_session()
        print("\n--- session 1 done. restarting as a REAL new process in 3s (not simulated) ---")
        time.sleep(3)
        print()
        subprocess.run([sys.executable, __file__, "--restarted"])
