"""MODULE 3 -- GUARDED: three destinations, one deliberate dispatch.

The fix is not a fancier memory store. It is being FORCED to say, out loud, for
every piece of state the agent produces, which of three places it belongs in:

    chat   -> dies with the session        (transient working context)
    disk   -> survives a restart           (decisions, extracted notes)
    config -> shapes every FUTURE session  (rules that should never be re-learned)

The value is not the dispatch (it is three lines). The value is that you can no
longer store anything without classifying it.

                HANDS-ON (about 3 minutes)
                --------------------------
remember() below is missing its two durable destinations.

  STEP 1:  python3 workshop/modules/03_memory_persistence/guarded.py
  STEP 2:  uncomment the 'disk' and 'config' lines in the TODO block
  STEP 3:  run again -- after the restart, the decision is still on disk and the
           rule is still in config; only the chat note is gone.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript

CONVERSATION: list = []   # dies with the session
DISK: dict = {}           # survives a restart
HARNESS_CONFIG: dict = {} # shapes every session that follows


def remember(kind: str, key: str, value):
    """Route a memory to exactly one of three lifetimes.

    An unknown kind is refused LOUDLY (but without crashing the demo): forcing
    the classification is the entire point, so "I never wired up a durable
    destination" should be visible, not silently swallowed.
    """
    table = {
        "chat": lambda: CONVERSATION.append(value),
        # ---- STEP 2: uncomment these two ----
        # "disk": lambda: DISK.__setitem__(key, value),
        # "config": lambda: HARNESS_CONFIG.__setitem__(key, value),
    }
    if kind not in table:
        # Before STEP 2, 'disk' and 'config' are not wired up yet, so they land
        # here -- which is the failure this module is about: state with nowhere
        # durable to go.
        return f"DROPPED [{kind}] {key}: no destination wired up (did you do STEP 2?)"
    table[kind]()
    return f"remembered [{kind}] {key}"


def execute(call: ToolCall):
    if call.name == "remember":
        return remember(call.args["kind"], call.args["key"], call.args["value"])
    return f"unknown tool {call.name}"


if __name__ == "__main__":
    agent = Agent([
        ToolCall("remember", {"kind": "chat",   "key": "scratch",  "value": "thinking out loud"}),
        ToolCall("remember", {"kind": "disk",   "key": "decision", "value": "all timestamps in UTC"}),
        ToolCall("remember", {"kind": "config", "key": "rule",     "value": "client export breaks on commas"}),
    ])
    print_transcript(agent_loop(agent, execute))

    CONVERSATION.clear()  # the session restarts
    print("\n--- session restarted ---")
    print(f"conversation: {CONVERSATION}   (gone -- correct, it was scratch)")
    print(f"disk:         {DISK}")
    print(f"config:       {HARNESS_CONFIG}")
    if DISK and HARNESS_CONFIG:
        print("The decision and the rule survived the restart. That is persistence by design.")

# =============================================================================
# PRODUCTION NOTES -- what this stands in for
# -----------------------------------------------------------------------------
# * This maps straight onto CrewAI's unified memory system (Article 2):
#       chat   ~ short-term memory  (one run, not persisted)
#       disk   ~ long-term / entity memory  (LanceDB, survives runs)
#       config ~ the harness config that shapes every future run
#   ...and onto Claude Code's own layering: conversation vs project files vs
#   CLAUDE.md / settings.json.
# * Real disk backends: SQLite for workflow state, a vector DB (LanceDB,
#   Chroma, Qdrant) for semantic recall, plain committed files for decisions.
# * WATCH THE GROWTH. Long-term stores grow forever with no TTL. Production
#   needs an explicit retention / consolidation policy (e.g. merge facts whose
#   cosine similarity > 0.85) or the store becomes a landfill.
# =============================================================================
