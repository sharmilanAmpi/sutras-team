"""Best-effort token/cost tracking for a run.

Two separate client libraries hit the Anthropic account during one QA
run: crewai's Agent/Task calls go through litellm
(crewai/llm.py -> litellm.completion), and browser_use's own
step-by-step reasoning goes through langchain_anthropic directly. A
run's real spend is the sum of both, not just one, so this hooks into
both rather than trusting either alone.

Not authoritative — Anthropic's own usage dashboard
(console.anthropic.com) is ground truth, and cost here is computed
from litellm's static per-model pricing table, which can lag a brand
new model or drift from actual billing. Close enough to spot a run
burning unexpectedly much without checking billing after every run.
Every hook is best-effort: a pricing lookup miss or an unexpected
response shape drops that one entry rather than breaking the QA run
itself — observability failing should never take the test down with
it.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Any

import litellm
from langchain_core.callbacks import BaseCallbackHandler
from litellm.integrations.custom_logger import CustomLogger


@dataclass
class UsageTotals:
    requests: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def as_dict(self) -> dict[str, Any]:
        return {
            "requests": self.requests,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "cost_usd": round(self.cost_usd, 6),
        }


class UsageTracker:
    """One instance per run. Install it on litellm once (covers all of
    crewai's calls for that process) and hand its langchain callback to
    every ChatAnthropic instance browser_use creates; read `.snapshot()`
    once the run is over.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._totals = UsageTotals()

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return UsageTotals(**self._totals.__dict__).as_dict()

    def _record(self, *, prompt_tokens: int, completion_tokens: int, cost_usd: float) -> None:
        with self._lock:
            self._totals.requests += 1
            self._totals.prompt_tokens += prompt_tokens
            self._totals.completion_tokens += completion_tokens
            self._totals.cost_usd += cost_usd

    def install_litellm(self) -> None:
        """Registers a global litellm callback for this process. Safe to
        call once per run — crewai's LLM calls (litellm.completion under
        the hood) all fire it regardless of which Agent/Task made them.
        """
        tracker = self

        class _Logger(CustomLogger):
            def log_success_event(self, kwargs, response_obj, start_time, end_time) -> None:
                try:
                    usage = getattr(response_obj, "usage", None)
                    if usage is None:
                        return
                    prompt_tokens = getattr(usage, "prompt_tokens", 0) or 0
                    completion_tokens = getattr(usage, "completion_tokens", 0) or 0
                    try:
                        cost = litellm.completion_cost(
                            completion_response=response_obj, model=kwargs.get("model")
                        )
                    except Exception:
                        cost = 0.0
                    tracker._record(
                        prompt_tokens=prompt_tokens,
                        completion_tokens=completion_tokens,
                        cost_usd=cost or 0.0,
                    )
                except Exception:
                    pass  # observability must never break the run it's observing

        litellm.logging_callback_manager.add_litellm_callback(_Logger())

    def langchain_callback(self) -> BaseCallbackHandler:
        """A fresh callback handler to pass as `callbacks=[...]` to each
        ChatAnthropic instance browser_use creates (langchain calls don't
        go through litellm, so they need their own hook).
        """
        tracker = self

        class _Handler(BaseCallbackHandler):
            def on_llm_end(self, response, **kwargs) -> None:
                try:
                    model = (response.llm_output or {}).get("model", "") or (
                        "claude-haiku-4-5-20251001"
                    )
                    for generations in response.generations:
                        for gen in generations:
                            message = getattr(gen, "message", None)
                            usage = getattr(message, "usage_metadata", None) if message else None
                            if not usage:
                                continue
                            prompt_tokens = usage.get("input_tokens", 0) or 0
                            completion_tokens = usage.get("output_tokens", 0) or 0
                            try:
                                p_cost, c_cost = litellm.cost_per_token(
                                    model=model,
                                    prompt_tokens=prompt_tokens,
                                    completion_tokens=completion_tokens,
                                )
                                cost = p_cost + c_cost
                            except Exception:
                                cost = 0.0
                            tracker._record(
                                prompt_tokens=prompt_tokens,
                                completion_tokens=completion_tokens,
                                cost_usd=cost,
                            )
                except Exception:
                    pass  # observability must never break the run it's observing

        return _Handler()
