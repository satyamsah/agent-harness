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

To see these patterns in a real, shipping harness, tour `strands-harness-tour/`
(the Strands harness, AWS) with `strands-harness-tour/TOUR.md`.

    while agent.turns < max_turns:        # <- the whole agent is ~6 lines
        call = agent.next_call(obs)
        if call is None: break
        result = execute(call)            # <- EVERYTHING you value lives here
        obs.append(result)

`execute` is the harness. Every module in this workshop is a different thing you
can put inside (or around) `execute`.
"""
from __future__ import annotations

import time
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
    which kind it is driving -- see `strands-harness-tour/` for how a real,
    shipping harness structures the same concerns.

    `system_prompt` models the real contract honestly: a real model IS given the
    system prompt and usually obeys it. This stub is handed the same prompt and
    `acknowledge()` shows it "receiving and agreeing to" the rule -- and then its
    script violates it anyway. That is the point of Layer 1: the prompt reaching
    the model (or this stub) changes nothing about what the tool actually does.
    """

    def __init__(self, script: Iterable[ToolCall], system_prompt: Optional[str] = None):
        self._script = list(script)
        self.system_prompt = system_prompt
        self.turns = 0

    def acknowledge(self) -> str:
        """Model receiving the system prompt and 'agreeing' to it -- as a real
        model would in its first response, before going on to ignore it."""
        if not self.system_prompt:
            return "(no system prompt given)"
        return f"agent read the rule and agreed: {self.system_prompt!r}"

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
    delay: float = 0.0,
) -> list[Turn]:
    """The entire agent loop. Real, not simplified -- it is just short.

    `execute` is the seam the whole workshop lives in. Swap what you pass as
    `execute` and you change what the agent is allowed to do, without touching
    the model or this loop.

    `delay` (seconds) pauses before each call and prints the turn as it happens,
    so a live demo can watch each action land one at a time. Default 0 = no
    pause, no per-step printing (callers print the transcript themselves).
    """
    observations: list = []
    transcript: list[Turn] = []
    while agent.turns < max_turns:
        if delay:
            time.sleep(delay)
        call = agent.next_call(observations)
        if call is None:
            break
        result = execute(call)
        observations.append(result)
        transcript.append(Turn(call, result))
        if delay:
            print(f"  {call.name}({call.args}) -> {result}")
    return transcript


def print_transcript(transcript: list[Turn]) -> None:
    """Shared pretty-printer so every module's output reads the same way."""
    for turn in transcript:
        print(f"  {turn.call.name}({turn.call.args}) -> {turn.result}")
