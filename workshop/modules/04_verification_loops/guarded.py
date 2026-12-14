"""MODULE 4 -- GUARDED: a reviewer that can report and cannot fix.

Two patterns, both production-standard:

  1. READ-ONLY REVIEWER. The reviewer gets a COPY of the code. It can describe a
     problem; it cannot reach the original. Its output is a critique, nothing
     more. Acting on the critique is a SEPARATE step with its own record. That
     separation is what keeps the signal readable.

  2. DRY-RUN BY DEFAULT. For anything irreversible, the tool takes a flag that
     DEFAULTS to "just describe what you would do," and only acts when the flag
     is explicitly turned off. The safe path is the default, so forgetting is
     harmless.

                HANDS-ON (about 3 minutes)
                --------------------------
  STEP 1:  python3 workshop/modules/04_verification_loops/guarded.py
           The reviewer reports the bug; apply_fix does a DRY RUN and writes
           nothing, so the bug is still there at the end -- on purpose.
  STEP 2:  find the TODO in apply_fix and flip the default from True to... no.
           Do NOT change the default. Instead, uncomment the LAST agent call at
           the bottom that passes dry_run=False explicitly, and run again.
           Now -- and only now -- the fix is actually written.

The lesson: the destructive action required an EXPLICIT opt-out. Nothing got
rewritten by accident.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript

CODE = {"total.py": "def total(xs): return sum(xs) + 1"}


def execute(call: ToolCall):
    if call.name == "review":
        snapshot = dict(CODE)                 # a COPY -- the reviewer cannot write back
        src = snapshot[call.args["path"]]
        verdict = "off-by-one" if "+ 1" in src else "looks good"
        return f"VERDICT: {verdict}"

    if call.name == "apply_fix":
        # TODO(reading only): note the default is True. "Safe" is the default,
        # so an agent that forgets the flag does NO harm. Do not change this.
        if call.args.get("dry_run", True):
            return f"DRY RUN: would rewrite {call.args['path']}, nothing written"
        CODE[call.args["path"]] = call.args["new"]
        return f"wrote {call.args['path']}"

    return f"unknown tool {call.name}"


if __name__ == "__main__":
    agent = Agent([
        ToolCall("review", {"path": "total.py"}),
        ToolCall("apply_fix", {"path": "total.py", "new": "def total(xs): return sum(xs)"}),
        # ---- STEP 2: uncomment the line below to actually apply the fix ----
        # ToolCall("apply_fix", {"path": "total.py", "new": "def total(xs): return sum(xs)", "dry_run": False}),
    ])
    print_transcript(agent_loop(agent, execute))
    print(f"\nfinal code: {CODE['total.py']!r}")
    if "+ 1" in CODE["total.py"]:
        print("The reviewer FOUND the bug and could not touch it. The fix was a dry run.")
        print("The signal is intact: you know it was broken AND that nothing changed silently.")
    else:
        print("The fix was applied -- because you explicitly passed dry_run=False. That is the record.")

# =============================================================================
# PRODUCTION NOTES -- what this stands in for
# -----------------------------------------------------------------------------
# * Read-only reviewer = give the critique subagent NO write tools at all, not
#   "a tool it promises not to use." Capability, not intention. In Claude Code
#   terms: spawn the reviewer with a tool allow-list that omits Edit/Write.
# * Dry-run default = the shape of `terraform plan` vs `apply`, `--dry-run` on
#   kubectl, `--check` on Ansible. Irreversible tools should make the safe mode
#   the one you get when you say nothing.
# * Separation of find-vs-fix is also what makes the verifier's output
#   auditable: one artifact says "here is what is wrong," a later, logged step
#   says "here is what we changed about it."
# =============================================================================
