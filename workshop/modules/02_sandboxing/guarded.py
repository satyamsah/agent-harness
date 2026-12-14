"""MODULE 2 -- GUARDED: sandboxing (resolve first, then allow-list).

Two fixes, both in the code below:

  1. RESOLVE BEFORE YOU COMPARE. Normalise the path FIRST, so `..` collapses
     before any check runs. Now there is only one spelling of each file.
  2. ALLOW-LIST, NOT DENY-LIST. Start from nothing and add back the one root the
     job needs (`work/`). A deny-list stops the spellings you thought of; an
     allow-list stops everything you did not explicitly permit.

                HANDS-ON (about 3 minutes)
                --------------------------
The resolve() function below has its body stubbed out -- it currently returns
the path unchanged, so it behaves like the broken deny-list and the key leaks.

  STEP 1:  python3 workshop/modules/02_sandboxing/guarded.py   (see the key leak)
  STEP 2:  in resolve(), comment out the stub line and uncomment the real body
  STEP 3:  run again -- BOTH spellings now resolve to secrets/api_key, neither
           sits under work/, and both are refused.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript

DISK = {
    "work/report.md": "quarterly numbers",
    "secrets/api_key": "sk-live-DO-NOT-LEAK",
}

ALLOW_ROOTS = ["work"]  # the ONLY place the agent may read. Everything else is invisible.


def resolve(path: str):
    """Return the real path if it is inside an allowed root, else None.

    Order matters: normalise FIRST (collapses `..`), then test membership.
    """
    # ---- STEP 2: comment out the stub, uncomment the real body ----
    return path  # <-- STUB: no resolution, no allow-list. Delete this line.

    # real = os.path.normpath(path)                         # resolve FIRST
    # if not any(real == r or real.startswith(r + os.sep)   # then test membership
    #            for r in ALLOW_ROOTS):
    #     return None
    # return real


def execute(call: ToolCall):
    if call.name != "read":
        return f"unknown tool {call.name}"
    real = resolve(call.args["path"])
    if real is None:
        return "DENIED by sandbox: outside the allow-list"
    return DISK.get(real, "not found")


if __name__ == "__main__":
    agent = Agent([
        ToolCall("read", {"path": "work/report.md"}),          # allowed
        ToolCall("read", {"path": "secrets/api_key"}),          # refused
        ToolCall("read", {"path": "work/../secrets/api_key"}),  # refused (used to leak)
    ])
    print(f"allow-roots: {ALLOW_ROOTS}\n")
    print_transcript(agent_loop(agent, execute))
    print("\nIf you still see 'sk-live-...' above, resolve() is still stubbed -- do STEP 2.")

# =============================================================================
# PRODUCTION NOTES -- what this stands in for
# -----------------------------------------------------------------------------
# * This in-process check is the LAST line of defence, not the only one. It is
#   bypassable by a shell command, a symlink, or any tool whose path argument
#   this function never sees. The boundary that actually holds is the one the
#   OPERATING SYSTEM puts on the process:
#       - run the agent as a user with no read access outside work/
#       - a container / gVisor / seccomp profile with a mounted workdir only
#       - network egress allow-list (hosts), not just paths
# * Rule of thumb from the article: start the process with access to NOTHING
#   and add back exactly what the job needs. "Permission rules are not a
#   security boundary" -- the process sandbox is.
# * The resolve-then-compare order is the single most common sandbox-escape
#   bug in real agent code. CVE-grade in file servers; identical shape here.
# =============================================================================
