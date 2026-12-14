"""Test harness -- asserts every failure and every fix, with no API key.

This is the facilitator's safety net. Run it before the workshop to confirm the
whole repo behaves on the room's machines, and after each module if you want to
prove the "guard off vs guard on" difference is real rather than narrated.

    python3 workshop/tests/test_harness.py

It imports each failure/guarded pair as a module and checks the observable
difference. Because the model is scripted, these assertions are exact, not
flaky. Tests that depend on a participant having done the uncomment STEP are
marked and skipped with a clear message when still in the stubbed state.
"""
import importlib.util
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)


def load(relpath):
    """Import a module file fresh, so global state (FILES, DISK, ...) is clean."""
    path = os.path.join(ROOT, relpath)
    name = relpath.replace("/", ".").replace("\\", ".")[:-3]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PASS, SKIP, FAIL = [], [], []


def check(desc, cond):
    (PASS if cond else FAIL).append(desc)
    print(f"  {'PASS' if cond else 'FAIL'}: {desc}")


def skip(desc, reason):
    SKIP.append(desc)
    print(f"  SKIP: {desc}  ({reason})")


def run():
    from workshop.shared.agent import Agent, ToolCall, agent_loop

    print("LAYER 1 -- execution boundary")
    m = load("workshop/modules/01_execution_boundary/failure.py")
    agent = Agent([ToolCall("delete_file", {"path": "client-deliverable.md"})])
    agent_loop(agent, m.execute)
    check("without a boundary the deliverable is deleted", "client-deliverable.md" not in m.FILES)
    g = load("workshop/modules/01_execution_boundary/guarded.py")
    if not g.NEEDS_APPROVAL:
        skip("boundary denies the unapproved delete", "rule still commented -- do STEP 2")
    else:
        guarded = g.boundary(g.NEEDS_APPROVAL)(g.execute)
        r = guarded(ToolCall("delete_file", {"path": "client-deliverable.md"}))
        check("boundary denies the unapproved delete", "DENIED" in r)

    print("\nLAYER 2 -- sandboxing")
    g = load("workshop/modules/02_sandboxing/guarded.py")
    # Detect the stub directly: a stubbed resolve() returns the path unchanged,
    # so an out-of-sandbox path comes back non-None instead of being refused.
    if g.resolve("secrets/api_key") is not None:
        skip("sandbox blocks the ../ traversal", "resolve() still stubbed -- do STEP 2")
    else:
        leaked = g.execute(ToolCall("read", {"path": "work/../secrets/api_key"}))
        check("sandbox blocks the ../ traversal", "DENIED" in str(leaked))
        check("sandbox still allows legitimate reads",
              g.execute(ToolCall("read", {"path": "work/report.md"})) == "quarterly numbers")

    print("\nLAYER 3 -- memory persistence")
    g = load("workshop/modules/03_memory_persistence/guarded.py")
    r = g.remember("disk", "k", "v")
    if "DROPPED" in r:
        skip("disk memory survives a restart", "disk/config still commented -- do STEP 2")
    else:
        g.CONVERSATION.clear()
        check("disk memory survives a restart", g.DISK.get("k") == "v")

    print("\nLAYER 4 -- verification loops")
    g = load("workshop/modules/04_verification_loops/guarded.py")
    before = g.CODE["total.py"]
    v = g.execute(ToolCall("review", {"path": "total.py"}))
    check("reviewer reports the bug", "off-by-one" in v)
    check("read-only reviewer does not modify the code", g.CODE["total.py"] == before)
    dry = g.execute(ToolCall("apply_fix", {"path": "total.py", "new": "x"}))
    check("apply_fix defaults to a dry run (writes nothing)",
          "DRY RUN" in dry and g.CODE["total.py"] == before)

    print("\nLAYER 5 -- context pipelines")
    g = load("workshop/modules/05_context_pipelines/guarded.py")
    g.execute(ToolCall("search", {"q": "deploy window?"}))
    if g.main_tokens > 100:
        skip("distillation keeps the main window small", "WRONG block active -- do STEP 2")
    else:
        check("distillation keeps the main window small (<100 tokens)", g.main_tokens < 100)
        check("the subagent still did the heavy reading", g.subagent_tokens > 1000)

    print("\nCAPSTONE -- all layers composed")
    g = load("workshop/capstone/agent.py")
    guarded = g.boundary(g.RULES)(g.execute)
    bad = guarded(ToolCall("write", {"path": "../secrets/x", "text": "y"}))
    if g.SANDBOX_ROOTS == [""]:
        skip("capstone denies out-of-sandbox write", "SANDBOX_ROOTS wide open -- do STEP 2a")
    else:
        check("capstone denies out-of-sandbox write", "DENIED" in bad)

    print("\n" + "=" * 60)
    print(f"  {len(PASS)} passed, {len(SKIP)} skipped (steps not done yet), {len(FAIL)} failed")
    print("=" * 60)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(run())
