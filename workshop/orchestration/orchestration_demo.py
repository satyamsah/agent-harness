"""ORCHESTRATION LAYER -- context, state, knowledge, memory (Article 2).

The five layers in modules/ are about ENFORCEMENT -- what the agent may do.
The orchestration layer is about INFORMATION -- what flows between agents in a
multi-step workflow, and how long each piece lives. Article 2 uses CrewAI's
unified memory system as its reference. This file is a dependency-free model of
the same four ideas, so you can watch them behave without installing CrewAI.

The running example is a 3-agent pipeline: researcher -> writer -> reviewer.

    FOUR LIFETIMES, FOUR SCOPES
    ---------------------------
    CONTEXT   : per-AGENT chat with the LLM. Temporary. Dies when the stage ends.
    STATE     : per-WORKFLOW execution status. Who ran, who's next, how far.
                Saved before a human approval, restored after. (CrewAI: SQLite.)
    KNOWLEDGE : ahead-of-time data, fetched BEFORE the run, chunked + embedded,
                retrieved per stage via RAG. (CrewAI: ChromaDB/Qdrant.)
    MEMORY    : just-in-time data the run PRODUCES, persisted across runs.
                short-term (this run) + long-term/user/entity (forever).
                (CrewAI: LanceDB.)

                HANDS-ON (about 4 minutes)
                --------------------------
  STEP 1:  python3 workshop/orchestration/orchestration_demo.py
           Read the labelled output: watch context get wiped between stages
           while state, knowledge, and long-term memory persist.
  STEP 2:  find the TODO in run_stage() and uncomment the long-term memory
           write, then run again -- the reviewer's verdict now survives into a
           "next run" section at the bottom.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))


# --- KNOWLEDGE: fetched ahead of time, available to every stage (read-only) ---
KNOWLEDGE = {
    "style-guide": "Prefer short sentences. Metric units. No jargon.",
    "prior-fact": "The product launched in 2024.",
}


# --- MEMORY: survives across runs. Seeded from a pretend previous run. --------
LONG_TERM_MEMORY = {
    "what-worked": "simplified explanation scored 9/10; jargon version scored 5/10",
}


def rag_retrieve(task: str) -> str:
    """Stand-in for embed-the-task -> search-the-vector-DB -> top-K chunks.

    Real CrewAI rewrites the task as a query, embeds it, searches Chroma/Qdrant.
    Here we keyword-match so it runs with no vector DB. The SHAPE is the point:
    knowledge enters the agent's context window just before the stage runs.
    """
    hits = [v for k, v in KNOWLEDGE.items() if any(w in v.lower() for w in task.lower().split())]
    return " | ".join(hits) if hits else "(no relevant knowledge retrieved)"


def run_stage(stage: str, task: str, state: dict, prior_output: str) -> str:
    """Run one agent. CONTEXT is built fresh here and dies when we return."""
    # CONTEXT = per-agent, temporary. Rebuilt every stage from four sources.
    context = {
        "global": "pipeline: researcher -> writer -> reviewer",   # workflow shape
        "local": f"you are the {stage}. task: {task}",            # identity + task
        "io": f"input from previous stage: {prior_output!r}",     # short-term memory in
        "knowledge": rag_retrieve(task),                          # RAG, ahead-of-time data
        "memory": LONG_TERM_MEMORY.get("what-worked", ""),        # cross-run memory
    }

    # The "LLM call" -- scripted, deterministic. Produces this stage's output.
    output = f"[{stage}] used knowledge={context['knowledge']!r}"

    # STATE = per-workflow, updated as each stage completes.
    state["completed"].append(stage)
    state["current"] = None

    # TODO (STEP 2): persist the reviewer's verdict to long-term memory so the
    # NEXT run starts knowing what worked. Uncomment the two lines below.
    # if stage == "reviewer":
    #     LONG_TERM_MEMORY["last-verdict"] = output

    # CONTEXT dies here -- nothing about `context` is returned or stored.
    return output


def main():
    pipeline = [
        ("researcher", "find the launch year"),
        ("writer", "write a short metric-friendly summary"),
        ("reviewer", "check against the style-guide"),
    ]
    state = {"agents": [s for s, _ in pipeline], "completed": [], "current": None}

    print("KNOWLEDGE (ahead-of-time, read-only):")
    for k, v in KNOWLEDGE.items():
        print(f"    {k}: {v}")
    print(f"\nLONG-TERM MEMORY at start (from a previous run): {LONG_TERM_MEMORY}\n")

    prior = "(none)"
    for stage, task in pipeline:
        state["current"] = stage
        print(f"--- stage: {stage} | workflow state.completed={state['completed']} ---")
        prior = run_stage(stage, task, state, prior)
        print(f"    output: {prior}")
        print(f"    context after stage: WIPED (per-agent, temporary)\n")

    print(f"FINAL workflow STATE: {state}")
    print(f"LONG-TERM MEMORY after run: {LONG_TERM_MEMORY}")
    if "last-verdict" in LONG_TERM_MEMORY:
        print("\n>>> NEXT RUN would start already knowing the last verdict. Memory persisted.")
    else:
        print("\n(STEP 2 not done yet: the verdict was NOT saved, so the next run forgets it.)")


if __name__ == "__main__":
    main()

# =============================================================================
# PRODUCTION NOTES -- mapping to CrewAI (Article 2's reference framework)
# -----------------------------------------------------------------------------
# context   -> abstracted Python variable; wiped on pause/finish; CrewAI can
#              REPLAY from a checkpoint so it is not truly lost.
# state     -> SQLite by default (swap for Postgres); temporary unless you ask
#              CrewAI to persist it; saved before HITL approval, restored after.
# knowledge -> parsed/chunked/embedded into ChromaDB (moving to Qdrant);
#              retrieved per stage by rewriting the task as a query (RAG).
# memory    -> LanceDB; short-term (this run) + long-term/user/entity (forever,
#              no TTL). A "memory extraction pipeline" runs after each task when
#              memory=True; facts with cosine similarity > 0.85 are consolidated.
# WATCH-OUT -> long-term stores grow forever. Production needs a retention /
#              forget() policy or the vector DB becomes a landfill.
# =============================================================================
