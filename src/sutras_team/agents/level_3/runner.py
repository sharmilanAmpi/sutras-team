"""L3 runner — runs this level's role(s) (currently just QAAgent) through
the Role interface and combines the result into one JSON output under
reports/, matching the "Single Agent Output" shape from
docs/sample_outputs.md plus a `recommendation` field ("go"/"no-go") —
L3 is the only level whose documented output includes a release
decision (docs/how_it_works.md, README's "Output: Go/No-go"). Adding
another role to L3 later (Architect, Security per README) means adding
a file here and one more block in run(), not touching level_1/level_2.
"""

from __future__ import annotations

import threading
import time
from datetime import datetime, timezone
from typing import Any

from sutras_team.agents.level_3.qa import QAAgent

# L3's scope combines security checks with a full L1+L2 regression sweep
# and runs on Sonnet — the broadest and slowest of the three levels.
# Default chosen to comfortably cover a real run (plan + browser-driven
# execute + findings + self-assess) while still capping runaway cost;
# override via --max-execution-seconds or L3_MAX_EXECUTION_SECONDS (see
# .env.example).
DEFAULT_MAX_EXECUTION_SECONDS = 1200.0

_PHASES = ("plan", "execute", "findings", "self_assess")

# A single critical finding is a release blocker regardless of what else
# was found; anything less than critical is left for human judgment
# rather than auto-blocking on medium/low noise.
_BLOCKING_SEVERITY = "critical"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _recommendation(findings: list[dict[str, Any]]) -> str:
    if any(f.get("severity") == _BLOCKING_SEVERITY for f in findings):
        return "no-go"
    return "go"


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

    # A timed-out or errored run never reached findings(), so there's
    # nothing to base a release decision on — recommend "no-go" rather
    # than silently defaulting to "go" on an incomplete pass.
    recommendation = "no-go" if timed_out or "exc" in error else _recommendation(findings)

    summary: str
    if timed_out:
        summary = (
            f"L3-QA timed out after {max_execution_seconds:.0f}s "
            f"(in-flight phase: {in_flight or 'unknown'}); "
            f"{len(findings)} finding(s) captured before cutoff, "
            f"recommendation: {recommendation} (incomplete run) {cost_note}."
        )
    elif "exc" in error:
        summary = (
            f"L3-QA errored: {error['exc']!r}, "
            f"recommendation: {recommendation} (incomplete run) {cost_note}."
        )
    else:
        summary = (
            f"L3-QA found {len(findings)} finding(s); "
            f"quality {quality.get('quality_score')}/10; "
            f"recommendation: {recommendation} {cost_note}."
        )

    return {
        "level": 3,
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
        "recommendation": recommendation,
        "usage": usage,
        "summary": summary,
    }
