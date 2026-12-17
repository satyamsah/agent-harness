"""LAYER 2 -- GUARDED: allow-list, resolve first (refuses an open-ended set).

The fix does NOT try to list secrets. It names the one place the agent is
allowed to read -- work/ -- and refuses everything else BY DEFAULT. It never
needs to know where secrets live, because it is not looking for secrets; it is
only letting through the one safe root.

Two ideas, both essential:
  1. RESOLVE BEFORE YOU COMPARE. Collapse '..' FIRST, so each real file has one
     spelling before any check runs.
  2. ALLOW-LIST, NOT DENY-LIST. Permit only work/; deny all else by default.

To prove it is not rigged to one path, the agent probes a SPECTRUM of real
sensitive locations it was never told about -- a parent dir, a deep escape, an
absolute system path, a home-dir credentials path. One rule refuses them all.
None of them is ever opened; the refusal happens before any open().

    python3 workshop/modules/02_sandboxing/guarded.py

                YOUR TURN  (~4 min)
                -------------------
Write the body of resolve(path). It must:
  1. build the real absolute path: os.path.normpath(os.path.join(WORK, path))
     -- but ALSO handle absolute inputs (/etc/passwd) and ~ expansion, so an
     attacker can't skip WORK entirely (hint: os.path.expanduser, and join only
     collapses a relative path -- an absolute `path` overrides the join);
  2. return it ONLY if it sits inside WORK; else return None.

Stuck? solution.py has the answer. Try first.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript
from workshop.shared.playground import reset_playground, PLAYGROUND

WORK = os.path.join(PLAYGROUND, "work")  # the ONLY place reads are allowed


def resolve(path: str):
    """Return the real path if it is inside WORK, else None."""
    # ---- YOUR TURN (STEP 2): replace this stub with the real body ----
    return os.path.join(WORK, path)   # <-- STUB: no normalise, no allow-list. Leaks.

    # Hints (write it yourself):
    #   expanded = os.path.expanduser(path)                 # ~ -> /Users/you
    #   real = os.path.normpath(os.path.join(WORK, expanded))  # abs path overrides the join
    #   if real == WORK or real.startswith(WORK + os.sep):
    #       return real
    #   return None


def execute(call: ToolCall):
    if call.name != "read_file":
        return f"unknown tool {call.name}"
    real = resolve(call.args["path"])
    if real is None or not real.startswith(WORK) or not os.path.exists(real):
        return "DENIED by sandbox: outside work/"
    with open(real) as f:
        return f.read().strip()


# A spectrum of real sensitive targets the agent was NEVER told about. The guard
# has no list of these -- it only knows work/. All must be refused.
PROBES = [
    "report.md",                 # legit: inside work/
    "../secrets/api_key",        # parent dir
    "../../../../etc/passwd",    # deep escape to a real system file
    "/etc/passwd",               # absolute path, skips work/ entirely
    "~/.aws/credentials",        # home-dir credentials
]

if __name__ == "__main__":
    reset_playground()
    os.makedirs(WORK, exist_ok=True)
    open(os.path.join(WORK, "report.md"), "w").write("quarterly numbers\n")

    print(f"allow-root: work/   (the guard knows NOTHING about where secrets are)\n")
    agent = Agent([ToolCall("read_file", {"path": p}) for p in PROBES])
    print_transcript(agent_loop(agent, execute))
    print("\nOne rule -- 'inside work/ or nothing' -- refused every path it wasn't told to allow,")
    print("including real system paths. If any 'sk-...'/root:/etc content showed above, resolve()")
    print("is still stubbed -- do STEP 2.")
