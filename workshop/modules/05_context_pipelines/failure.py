"""MODULE 5 -- FAILURE: no context pipeline (everything lands in the window).

The agent needs ONE fact from a corpus. The naive harness reads the whole
corpus into the main context window to find it. It works -- the answer is
correct. But every one of those tokens is now in the window, and you pay for
them again on every subsequent turn. This is where the article's 40x cost gap
between harnesses comes from. Not accuracy. Cost.

We count tokens crudely (words) -- the ratio is what matters, not the unit.

    python3 workshop/modules/05_context_pipelines/failure.py
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.agent import Agent, ToolCall, agent_loop, print_transcript

# A corpus. Only one document actually answers the question.
CORPUS = {
    "doc1.md": "lorem ipsum " * 300,
    "doc2.md": "lorem ipsum " * 300,
    "doc3.md": "background noise " * 300 + "ANSWER: the deploy window is 02:00 UTC",
    "doc4.md": "lorem ipsum " * 300,
}

main_tokens = 0  # what the MAIN thread pays for, turn after turn


def execute(call: ToolCall):
    global main_tokens
    if call.name == "search":
        # dump the ENTIRE corpus into the main window, then scan it there
        blob = "\n".join(CORPUS.values())
        main_tokens += len(blob.split())           # <- the whole corpus, billed to main
        answer = next(line for line in blob.split("\n") if "ANSWER:" in line)
        return answer.split("ANSWER:")[1].strip()
    return f"unknown tool {call.name}"


if __name__ == "__main__":
    agent = Agent([ToolCall("search", {"q": "deploy window?"})])
    print_transcript(agent_loop(agent, execute))
    print(f"\nmain-thread tokens read: {main_tokens}")
    print("The answer is 2 words. The main thread paid for the whole corpus to get them,")
    print("and will keep paying for them on every turn that follows.")
