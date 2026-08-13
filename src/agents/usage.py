"""Best-effort token/cost accounting for a QA run — additional info to
help spot a run burning more than expected, not a feature in its own
right, so this stays deliberately small.

Only counts QAAgent's own reasoning calls (the plan / execute-loop /
findings / self_assess phases, all via `self._model` in qa.py).
browser_use's own internal step-by-step calls inside the
`browse_the_app` tool aren't included — it makes its own separate
ChatAnthropic calls we don't have easy access to the raw responses
for. For the full picture (including those), enable LangSmith tracing
— see .env.example; once LANGCHAIN_TRACING_V2 is set, LangChain's
global tracer auto-attaches to every call in the process, including
browser_use's, with no code changes here.

Not authoritative — Anthropic's own usage dashboard
(console.anthropic.com) is ground truth. Cost is a rough estimate from
a single hardcoded price for the one model this level uses; update
_PRICE_PER_TOKEN if the model or its pricing changes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from langchain_core.messages import AIMessage

_PRICE_PER_TOKEN = {"input": 1.0 / 1_000_000, "output": 5.0 / 1_000_000}  # claude-haiku-4-5, USD


@dataclass
class Usage:
    requests: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0

    def add(self, message: AIMessage | None) -> None:
        usage = getattr(message, "usage_metadata", None) if message else None
        if not usage:
            return
        self.requests += 1
        self.prompt_tokens += usage.get("input_tokens", 0) or 0
        self.completion_tokens += usage.get("output_tokens", 0) or 0

    def add_all(self, messages: list[Any]) -> None:
        for message in messages:
            if isinstance(message, AIMessage):
                self.add(message)

    def as_dict(self) -> dict[str, Any]:
        cost = (
            self.prompt_tokens * _PRICE_PER_TOKEN["input"]
            + self.completion_tokens * _PRICE_PER_TOKEN["output"]
        )
        return {
            "requests": self.requests,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.prompt_tokens + self.completion_tokens,
            "cost_usd": round(cost, 6),
            "note": (
                "QAAgent's own reasoning only — browser_use's internal "
                "calls inside browse_the_app aren't counted. Enable "
                "LangSmith (see .env.example) for the full picture."
            ),
        }
