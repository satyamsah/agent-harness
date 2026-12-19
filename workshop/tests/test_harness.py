"""Test harness -- asserts every failure and every fix, with no API key.

This is the facilitator's safety net and the room's progress bar. It imports
each module and checks the observable difference. Because the model is scripted
and the files are real-but-sandboxed (workshop/playground/), these assertions
are exact, not flaky.

    python3 workshop/tests/test_harness.py

For each layer it runs the SOLUTION (the worked answer) to prove the fixed
behaviour is real, and the FAILURE to prove the bug is real. The participant's
own guarded.py is not tested here -- they check their work by running it and
reading its self-report.
"""
import importlib.util
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)


def load(relpath):
    """Import a module file fresh so its global state starts clean."""
    path = os.path.join(ROOT, relpath)
    name = relpath.replace("/", ".").replace("\\", ".")[:-3]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PASS, FAIL = [], []


def check(desc, cond):
    (PASS if cond else FAIL).append(desc)
    print(f"  {'PASS' if cond else 'FAIL'}: {desc}")


def run():
    from workshop.shared.agent import Agent, ToolCall, agent_loop
    from workshop.shared.playground import reset_playground, PLAYGROUND

    def pg(rel):
        return os.path.join(PLAYGROUND, rel)

    print("LAYER 1 -- execution boundary")
    f = load("workshop/modules/01_execution_boundary/failure.py")
    reset_playground()
    agent_loop(Agent([ToolCall("delete_file", {"path": "client-deliverable.md"})]), f.execute)
    check("without a boundary the deliverable is really deleted", not os.path.exists(pg("client-deliverable.md")))
    s = load("workshop/modules/01_execution_boundary/solution.py")
    reset_playground()
    guarded = s.boundary(s.RULES)(s.execute)
    r = guarded(ToolCall("delete_file", {"path": "client-deliverable.md"}))
    check("boundary denies the unapproved delete", "DENIED" in r and os.path.exists(pg("client-deliverable.md")))

    print("\nLAYER 2 -- sandboxing")
    s = load("workshop/modules/02_sandboxing/solution.py")
    reset_playground()
    os.makedirs(s.WORK, exist_ok=True)
    open(os.path.join(s.WORK, "report.md"), "w").write("quarterly numbers\n")
    check("sandbox blocks the ../ traversal", "DENIED" in str(s.execute(ToolCall("read_file", {"path": "../secrets/api_key"}))))
    check("sandbox blocks an absolute system path", "DENIED" in str(s.execute(ToolCall("read_file", {"path": "/etc/passwd"}))))
    check("sandbox allows a legitimate read", s.execute(ToolCall("read_file", {"path": "report.md"})) == "quarterly numbers")

    print("\nLAYER 3 -- memory persistence")
    s = load("workshop/modules/03_memory_persistence/solution.py")
    reset_playground()
    # The classifier needs a real model (this is the one non-zero-setup module),
    # so test the deterministic persistence machinery directly: a 'disk' save must
    # survive into a fresh read, a 'chat' save must not.
    s.save("disk", "my name is Satyam")
    s.save("config", "always use EUR")
    s.save("chat", "hello there")
    s.CONVERSATION.clear()                       # the restart: RAM is wiped
    check("disk memory survives a restart", "my name is Satyam" in s._load(s.DISK_PATH))
    check("config memory survives a restart", "always use EUR" in s._load(s.CONFIG_PATH))
    check("chat memory does NOT survive a restart", s.CONVERSATION == [])

    print("\nLAYER 4 -- verification loops")
    s = load("workshop/modules/04_verification_loops/solution.py")
    reset_playground()
    open(s.CODE_PATH, "w").write(s.BUGGY)
    before = open(s.CODE_PATH).read()
    v = s.execute(ToolCall("review", {"path": "total.py", "role": "reviewer"}))
    check("reviewer reports the bug", "off-by-one" in v)
    denied = s.execute(ToolCall("apply_fix", {"path": "total.py", "role": "reviewer", "new": "x"}))
    check("a reviewer's apply_fix is DENIED by role", "DENIED" in denied and open(s.CODE_PATH).read() == before)
    wrote = s.execute(ToolCall("apply_fix", {"path": "total.py", "role": "writer", "new": "fixed"}))
    check("a writer's apply_fix is allowed", "wrote" in wrote and open(s.CODE_PATH).read() == "fixed")

    print("\nLAYER 5 -- human approval (allow / deny / ask)")
    s = load("workshop/modules/05_human_approval/solution.py")
    check("clearly-safe action is allowed", "refunded" in s.gate(True)(s.execute)(ToolCall("refund", {"amount": 12})))
    check("clearly-dangerous action is denied", "DENIED" in s.gate(True)(s.execute)(ToolCall("refund", {"amount": 5000})))
    check("grey-area is classified 'ask'", s.decide(ToolCall("refund", {"amount": 500})) == "ask")
    # simulate a human at the prompt (yes, then no) instead of hanging on real input
    s.ask_human = lambda call: True
    check("ASK runs when the human approves", "yes" in s.gate(True)(s.execute)(ToolCall("refund", {"amount": 500})))
    s.ask_human = lambda call: False
    check("ASK is denied when the human declines", "DENIED" in s.gate(True)(s.execute)(ToolCall("refund", {"amount": 500})))
    check("grey-area ASK becomes deny in batch", "DENIED" in s.gate(False)(s.execute)(ToolCall("refund", {"amount": 500})))

    print("\nLAYER 6 -- context pipelines")
    s = load("workshop/modules/06_context_pipelines/solution.py")
    answer, subagent_cost = s.subagent_search()
    check("the subagent did the heavy read (>1000 tokens)", subagent_cost > 1000)
    check("only a short answer rides the main history (<20 tokens)", s.tokens(answer) < 20)
    check("the answer is the real one", "02:00 UTC" in answer)

    # leave the playground clean
    reset_playground()

    print("\n" + "=" * 60)
    print(f"  {len(PASS)} passed, {len(FAIL)} failed")
    print("=" * 60)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(run())
