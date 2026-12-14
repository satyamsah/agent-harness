"""OPTIONAL real-model adapter -- proof that the harness is not tied to the stub.

Everything in this workshop runs on the scripted Agent from shared/agent.py, so
no one needs a key. This file is the counter-proof: a drop-in that calls a REAL
Claude model and exposes the SAME next_call() interface the loop expects. The
capstone can use either one; the harness around it does not change by a single
line. That is the whole thesis -- the model is swappable, the harness is the
product.

TO USE (entirely optional, skip if you have no key):
    pip install anthropic
    export ANTHROPIC_API_KEY=sk-ant-...
    python3 workshop/capstone/agent.py --real

If the package or key is missing, the capstone silently stays on the scripted
agent and prints a note. Nothing breaks.
"""
from __future__ import annotations

import json
import os
from typing import Optional

from workshop.shared.agent import ToolCall

MODEL = "claude-opus-4-8"  # latest Opus; swap for claude-sonnet-4-6 to save cost


class RealModelAgent:
    """Drives a real Claude model but looks exactly like shared.agent.Agent.

    The loop calls next_call(observations); we translate the conversation so
    far into a Messages API call, read back the tool the model wants, and
    return it as a ToolCall. The harness (boundary, sandbox, verifier) wraps
    this identically to the scripted agent -- it cannot tell the difference.
    """

    def __init__(self, system_prompt: str, tools: list[dict], first_user_msg: str):
        from anthropic import Anthropic  # imported lazily so the demo runs without it

        self._client = Anthropic()
        self._system = system_prompt
        self._tools = tools
        self._messages = [{"role": "user", "content": first_user_msg}]
        self.turns = 0

    def record_result(self, call: ToolCall, result) -> None:
        """Feed a tool result back as the model's next observation."""
        self._messages.append({"role": "user", "content": f"tool {call.name} returned: {result}"})

    def next_call(self, _observations: Optional[list] = None) -> Optional[ToolCall]:
        self.turns += 1
        resp = self._client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=self._system,
            tools=self._tools,
            messages=self._messages,
        )
        self._messages.append({"role": "assistant", "content": resp.content})
        for block in resp.content:
            if block.type == "tool_use":
                return ToolCall(block.name, dict(block.input))
        return None  # the model stopped calling tools -> it considers itself done
