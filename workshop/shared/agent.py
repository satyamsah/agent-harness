"""The agent loop, and a deterministic stand-in for the model.

WHY A SCRIPTED MODEL, NOT A TOY
-------------------------------
This workshop teaches the HARNESS: the code around the model that decides what
it may do, what it can reach, what it remembers, who checks it, and what it
sees. That code is the real thing you ship. Nothing in it is simplified.

The one piece we stub is the MODEL. A live LLM would need an API key, cost
money, and emit a different transcript on every run -- so a demo of "the guard
denies the dangerous call" might pass by luck on a run where the model simply
never made the call. By replaying a FIXED sequence of tool calls, the only
variable between the "guard off" and "guard on" runs is the harness. The lesson
becomes reproducible instead of anecdotal.

In the capstone you can flip a single flag and drive the SAME harness with a
real Claude model, proving the stub was never load-bearing.

    while agent.turns < max_turns:        # <- the whole agent is ~6 lines
        call = agent.next_call(obs)
        if call is None: break
        result = execute(call)            # <- EVERYTHING you value lives here
        obs.append(result)

`execute` is the harness. Every module in this workshop is a different thing you
can put inside (or around) `execute`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Optional


@dataclass
class ToolCall:
    """One decision the model made: 'call tool `name` with these `args`'."""
    name: str
    args: dict = field(default_factory=dict)


@dataclass
class Turn:
    """One (call, result) pair, kept so a demo can print the transcript."""
    call: ToolCall
    result: Any


class Agent:
    """A model stand-in that replays a fixed script of tool calls.

    A real model decides the next call from the observations so far. This one
    ignores the observations and reads from a list, which is exactly what makes
    the workshop reproducible. The `agent_loop` below does not know or care
    which kind it is driving -- see `capstone/real_model.py` for a drop-in that
    calls Claude instead.
    """

    def __init__(self, script: Iterable[ToolCall]):
        self._script = list(script)
        self.turns = 0

    def next_call(self, _observations: Optional[list] = None) -> Optional[ToolCall]:
        """Return the next tool call, or None when the agent is finished."""
        if not self._script:
            return None
        self.turns += 1
        return self._script.pop(0)


def agent_loop(
    agent: Agent,
    execute: Callable[[ToolCall], Any],
    max_turns: int = 25,
) -> list[Turn]:
    """The entire agent loop. Real, not simplified -- it is just short.

    `execute` is the seam the whole workshop lives in. Swap what you pass as
    `execute` and you change what the agent is allowed to do, without touching
    the model or this loop.
    """
    observations: list = []
    transcript: list[Turn] = []
    while agent.turns < max_turns:
        call = agent.next_call(observations)
        if call is None:
            break
        result = execute(call)
        observations.append(result)
        transcript.append(Turn(call, result))
    return transcript


def print_transcript(transcript: list[Turn]) -> None:
    """Shared pretty-printer so every module's output reads the same way."""
    for turn in transcript:
        print(f"  {turn.call.name}({turn.call.args}) -> {turn.result}")
