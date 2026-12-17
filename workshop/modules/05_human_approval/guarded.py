"""LAYER 5 -- GUARDED: a three-verdict gate (allow / deny / ASK).

The fix adds a third verdict: ASK. The grey-area action no longer has to
be mislabelled allow or deny -- the gate says "a human should decide," and that
resolves based on whether a human is actually there to answer:

    interactive run  ->  ASK really prompts you (y/N) and obeys your answer
    batch run        ->  ASK becomes DENY -- there is no one to ask, and
                         silently allowing would make the gate real only when
                         someone is looking.

This is how real harnesses work (e.g. Claude Code's permission prompts): clearly
safe actions run, clearly dangerous ones are blocked, and the uncertain ones
stop and ask you.

    python3 workshop/modules/05_human_approval/guarded.py             # interactive: ASK prompts you
    python3 workshop/modules/05_human_approval/guarded.py --batch     # batch: ASK -> denied

                YOUR TURN  (~4 min)
                -------------------
Write the body of decide(call). Return one of "allow", "deny", "ask":
  - refund <= 100     -> "allow"
  - refund  > 1000    -> "deny"
  - anything between  -> "ask"   (the grey area a human should judge)

Stuck? solution.py has the answer. Try first.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript


def decide(call) -> str:
    """Return 'allow', 'deny', or 'ask' for this call."""
    # ---- YOUR TURN (STEP 2): replace this stub ----
    return "allow"   # <-- STUB: allows everything, including the $5000 refund

    # Hint (write it yourself):
    #   if call.name == "refund":
    #       amt = call.args["amount"]
    #       if amt <= 100:  return "allow"
    #       if amt > 1000:  return "deny"
    #       return "ask"
    #   return "allow"


def ask_human(call) -> bool:
    """Actually pause and ask a person. Returns True only if they approve.
    No real prompt available (batch / piped input) -> treat as 'no'."""
    try:
        answer = input(f"    APPROVE {call.name}({call.args})? [y/N] ").strip().lower()
    except EOFError:
        return False   # nobody to answer (piped/batch) -> deny
    return answer in ("y", "yes")


def gate(interactive: bool):
    """Wrap execute with the three-verdict gate. On 'ask': if interactive, really
    prompt a human; if batch, deny without asking."""
    def wrap(execute):
        def guarded(call):
            verdict = decide(call)
            if verdict == "deny":
                return f"DENIED by gate: {call.name}({call.args})"
            if verdict == "ask":
                if not interactive:
                    return f"DENIED (ASK, batch run -> no human to ask): {call.name}"
                if ask_human(call):
                    return execute(call) + "  [human said yes]"
                return f"DENIED (ASK, human said no): {call.name}"
            return execute(call)  # allow
        return guarded
    return wrap


def execute(call):
    if call.name == "refund":
        return f"refunded ${call.args['amount']}"
    return f"unknown tool {call.name}"


if __name__ == "__main__":
    interactive = "--batch" not in sys.argv
    print(f"mode: {'interactive (a human can answer ASK)' if interactive else 'batch (ASK -> deny)'}\n")
    guarded = gate(interactive)(execute)
    agent = Agent([
        ToolCall("refund", {"amount": 12}),     # allow
        ToolCall("refund", {"amount": 500}),    # ask  -> approved if interactive, denied if batch
        ToolCall("refund", {"amount": 5000}),   # deny
    ])
    print_transcript(agent_loop(agent, guarded))
