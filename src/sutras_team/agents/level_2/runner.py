"""L2 runner — runs this level's role(s) (currently just QAAgent) through
the Role interface and combines the result into one JSON output under
reports/, matching the "Single Agent Output" shape from
docs/sample_outputs.md. Adding another role to L2 later (Lead, Marketing,
PM per README) means adding a file here and one more block in run(), not
touching level_1 or level_3.
"""

from __future__ import annotations

import threading
import time
from datetime import datetime, timezone
from typing import Any

from sutras_team.agents.level_2.qa import QAAgent

# L2's scope is roughly 3x L1's (all features + edge cases + loopholes,
# vs. core paths only) and runs on Sonnet rather than Haiku — slower per
# call as well as more calls. Default chosen to comfortably cover a real
# run (plan + browser-driven execute + findings + self-assess) while
# still capping runaway cost; override via --max-execution-seconds or
# L2_MAX_EXECUTION_SECONDS (see .env.example).
DEFAULT_MAX_EXECUTION_SECONDS = 900.0

_PHASES = ("plan", "execute", "findings", "self_assess")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def run(
    *,
    base_url: str,
    test_email: str,
    test_password: str,
    api_key: str,
    max_execution_seconds: float = DEFAULT_MAX_EXECUTION_SECONDS,
) -> dict[str, Any]:
    agent = QAAgent(
        base_url=base_url,
        test_email=test_email,
        test_password=test_password,
        api_key=api_key,
    )

    started_at = _now_iso()
    t0 = time.monotonic()

    state: dict[str, Any] = {}
    error: dict[str, BaseException] = {}

    def _pipeline() -> None:
        try:
            state["plan"] = agent.plan()
            state["execution"] = agent.execute(state["plan"])
            state["findings"] = agent.findings(state["execution"])
            state["quality"] = agent.self_assess(state["findings"])
        except BaseException as exc:  # noqa: BLE001 — surfaced in the report, not raised
            error["exc"] = exc
        finally:
            # Runs even if we've already been abandoned by a timed-out
            # join() below — closes the shared browser session started in
            # execute() so it doesn't linger past this run.
            agent.close()

    # Runs as a daemon thread so a hung LLM/browser call can't block
    # process exit: once the deadline passes we stop waiting and write
    # whatever phases finished, and the process exits without waiting
    # for the thread — no further LLM calls or browser steps get
    # started, which is the point (safety/cost, not correctness of the
    # abandoned call).
    worker = threading.Thread(target=_pipeline, daemon=True)
    worker.start()
    worker.join(timeout=max_execution_seconds)
    timed_out = worker.is_alive()

    finished_at = _now_iso()
    duration_seconds = round(time.monotonic() - t0, 1)

    completed = [p for p in ("plan", "execution", "findings", "quality") if p in state]
    in_flight = _PHASES[len(completed)] if timed_out and len(completed) < len(_PHASES) else None

    findings = state.get("findings") or []
    quality = state.get("quality") or {}
    # Best-effort — safe to read even mid-run (a timed-out worker thread
    # may still be updating it), see src/sutras_team/agents/usage.py.
    usage = agent.usage()

    cost_note = f"(~${usage['cost_usd']:.4f}, {usage['total_tokens']} tokens)"

    summary: str
    if timed_out:
        summary = (
            f"L2-QA timed out after {max_execution_seconds:.0f}s "
            f"(in-flight phase: {in_flight or 'unknown'}); "
            f"{len(findings)} finding(s) captured before cutoff {cost_note}."
        )
    elif "exc" in error:
        summary = f"L2-QA errored: {error['exc']!r} {cost_note}"
    else:
        summary = (
            f"L2-QA found {len(findings)} finding(s); "
            f"quality {quality.get('quality_score')}/10 {cost_note}."
        )

    return {
        "level": 2,
        "role": "qa",
        "target": {"base_url": base_url, "test_email": test_email},
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_seconds": duration_seconds,
        "max_execution_seconds": max_execution_seconds,
        "timed_out": timed_out,
        "error": repr(error["exc"]) if "exc" in error else None,
        "planning_phase": state.get("plan"),
        "execution_phase": state.get("execution"),
        "findings": findings,
        "quality_assessment": quality,
        "usage": usage,
        "summary": summary,
    }
