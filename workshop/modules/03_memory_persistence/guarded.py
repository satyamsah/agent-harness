"""LAYER 3 -- GUARDED: three lifetimes, proven by a REAL restart in one command.

The fix is being FORCED to decide, per memory, which lifetime it has:
    chat   -> a RAM list            (dies when the process exits)
    disk   -> memory.json           (a real file -- survives)
    config -> harness_config.json   (a real file -- survives)

This runs the whole proof in ONE command, but the restart is REAL, not
simulated: the script writes the memories, then spawns a genuinely separate
child process. The child shares no RAM, so its conversation is empty -- yet it
reads the decision and rule straight back from the real files.

    python3 workshop/modules/03_memory_persistence/guarded.py
    cat workshop/playground/memory.json

                YOUR TURN  (~4 min)
                -------------------
Write the body of remember(kind, key, value) so each memory goes to exactly ONE
place based on `kind`. Stuck? solution.py has the answer.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript
from workshop.shared.playground import reset_playground, PLAYGROUND

CONVERSATION: list = []                                        # RAM: dies when the process exits
DISK_PATH = os.path.join(PLAYGROUND, "memory.json")            # real file: survives
CONFIG_PATH = os.path.join(PLAYGROUND, "harness_config.json")  # real file: survives


def _load(path):
    return json.load(open(path)) if os.path.exists(path) else {}


def _save(path, data):
    json.dump(data, open(path, "w"), indent=2)


def remember(kind: str, key: str, value):
    """Route a memory to exactly ONE lifetime based on `kind`."""
    # ---- YOUR TURN (STEP 2): replace this stub ----
    return f"DROPPED [{kind}] {key}: remember() not implemented yet"

    # Hints (write it yourself):
    #   if kind == "chat":   CONVERSATION.append(value); return f"remembered [chat] {key}"
    #   if kind == "disk":   d = _load(DISK_PATH);   d[key]=value; _save(DISK_PATH, d);   return ...
    #   if kind == "config": d = _load(CONFIG_PATH); d[key]=value; _save(CONFIG_PATH, d); return ...
    #   return f"REFUSED: unknown kind {kind!r} -- classify it"


def execute(call):
    if call.name == "remember":
        return remember(call.args["kind"], call.args["key"], call.args["value"])
    return f"unknown tool {call.name}"


def first_process():
    """Write the memories, then exit -- this process's RAM dies here."""
    reset_playground()
    agent = Agent([
        ToolCall("remember", {"kind": "chat",   "key": "scratch",  "value": "thinking out loud"}),
        ToolCall("remember", {"kind": "disk",   "key": "decision", "value": "all timestamps in UTC"}),
        ToolCall("remember", {"kind": "config", "key": "rule",     "value": "client export breaks on commas"}),
    ])
    print_transcript(agent_loop(agent, execute))
    print(f"\nconversation (RAM) at exit: {CONVERSATION}")


def second_process():
    """A brand-new process. Empty RAM; reads the real files back."""
    print(f"conversation (RAM):           {CONVERSATION}   <- empty: RAM did not survive")
    print(f"disk (memory.json):           {_load(DISK_PATH)}")
    print(f"config (harness_config.json): {_load(CONFIG_PATH)}")
    if _load(DISK_PATH).get("decision"):
        print("\nThe decision + rule survived into a NEW process -- they are on disk. Your fix works.")
    else:
        print("\nNothing survived -- remember() is still a stub. Do STEP 2.")


if __name__ == "__main__":
    if "--restarted" in sys.argv:
        second_process()
    else:
        first_process()
        print("\n--- starting a REAL new process (not a simulated restart) ---\n")
        subprocess.run([sys.executable, __file__, "--restarted"])
