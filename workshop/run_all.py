"""Convenience runner -- run one module pair, or the whole tour, side by side.

    python3 workshop/run_all.py              # every failure then its fix, in order
    python3 workshop/run_all.py --layer 2    # just layer 2 (failure then guarded)
    python3 workshop/run_all.py --list       # what the layers are
    python3 workshop/run_all.py --capstone   # just the capstone
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))

LAYERS = {
    "1": ("Execution boundary -- what the agent is allowed to do", "modules/01_execution_boundary"),
    "2": ("Sandboxing -- what it can reach", "modules/02_sandboxing"),
    "3": ("Memory persistence -- what survives a restart", "modules/03_memory_persistence"),
    "4": ("Verification loops -- who checks the work", "modules/04_verification_loops"),
    "5": ("Context pipelines -- what it sees and what that costs", "modules/05_context_pipelines"),
}


def run(relpath):
    path = os.path.join(HERE, relpath)
    print(f"\n$ python3 workshop/{relpath}")
    subprocess.run([sys.executable, path], cwd=ROOT)


def run_layer(key):
    desc, folder = LAYERS[key]
    print("\n" + "=" * 70)
    print(f"LAYER {key}: {desc}")
    print("=" * 70)
    print("\n>>> GUARD OFF (the failure)")
    run(f"{folder}/failure.py")
    print("\n>>> GUARD ON (the fix -- stubbed until you do the STEP; see the file)")
    run(f"{folder}/guarded.py")


def main():
    args = sys.argv[1:]
    if "--list" in args:
        for k, (desc, _) in LAYERS.items():
            print(f"  Layer {k}: {desc}")
        return
    if "--capstone" in args:
        run("capstone/agent.py")
        return
    if "--layer" in args:
        run_layer(args[args.index("--layer") + 1])
        return
    for k in LAYERS:
        run_layer(k)
    print("\n" + "=" * 70)
    print("ORCHESTRATION: context / state / knowledge / memory")
    print("=" * 70)
    run("orchestration/orchestration_demo.py")
    print("\n" + "=" * 70)
    print("CAPSTONE: all five layers + orchestration in one agent")
    print("=" * 70)
    run("capstone/agent.py")


if __name__ == "__main__":
    main()
