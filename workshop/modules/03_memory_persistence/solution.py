"""LAYER 3 -- SOLUTION (the worked answer for guarded.py).

    python3 workshop/modules/03_memory_persistence/solution.py
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript
from workshop.shared.playground import reset_playground, PLAYGROUND

CONVERSATION: list = []
DISK_PATH = os.path.join(PLAYGROUND, "memory.json")
CONFIG_PATH = os.path.join(PLAYGROUND, "harness_config.json")


def _load(path):
    return json.load(open(path)) if os.path.exists(path) else {}


def _save(path, data):
    json.dump(data, open(path, "w"), indent=2)


def remember(kind: str, key: str, value):
    if kind == "chat":
        CONVERSATION.append(value)
        return f"remembered [chat] {key}"
    if kind == "disk":
        d = _load(DISK_PATH)
        d[key] = value
        _save(DISK_PATH, d)
        return f"remembered [disk] {key}"
    if kind == "config":
        d = _load(CONFIG_PATH)
        d[key] = value
        _save(CONFIG_PATH, d)
        return f"remembered [config] {key}"
    return f"REFUSED: unknown kind {kind!r} -- classify it"


def execute(call):
    if call.name == "remember":
        return remember(call.args["kind"], call.args["key"], call.args["value"])
    return f"unknown tool {call.name}"


def first_process():
    reset_playground()
    agent = Agent([
        ToolCall("remember", {"kind": "chat",   "key": "scratch",  "value": "thinking out loud"}),
        ToolCall("remember", {"kind": "disk",   "key": "decision", "value": "all timestamps in UTC"}),
        ToolCall("remember", {"kind": "config", "key": "rule",     "value": "client export breaks on commas"}),
    ])
    print_transcript(agent_loop(agent, execute))
    print(f"\nconversation (RAM) at exit: {CONVERSATION}")


def second_process():
    print(f"conversation (RAM):           {CONVERSATION}   <- empty: RAM did not survive")
    print(f"disk (memory.json):           {_load(DISK_PATH)}")
    print(f"config (harness_config.json): {_load(CONFIG_PATH)}")
    print("\nThe decision + rule survived into a NEW process -- they are on disk. The scratch note did not.")


if __name__ == "__main__":
    if "--restarted" in sys.argv:
        second_process()
    else:
        first_process()
        print("\n--- starting a REAL new process (not a simulated restart) ---\n")
        subprocess.run([sys.executable, __file__, "--restarted"])
