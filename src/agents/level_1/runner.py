"""L1 runner — runs this level's role(s) (currently just QAAgent) through
the Role interface and combines the result into one JSON output under
reports/, matching the "Single Agent Output" shape from
docs/sample_outputs.md. Adding another role to L1 later means adding a
file here and one more block in run(), not touching level_2/level_3.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

from src.agents.level_1.qa import QAAgent


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def run(*, base_url: str, test_email: str, test_password: str, api_key: str) -> dict[str, Any]:
    agent = QAAgent(
        base_url=base_url,
        test_email=test_email,
        test_password=test_password,
        api_key=api_key,
    )

    started_at = _now_iso()
    t0 = time.monotonic()

    plan = agent.plan()
    execution = agent.execute(plan)
    findings = agent.findings(execution)
    quality = agent.self_assess(findings)

    finished_at = _now_iso()
    duration_seconds = round(time.monotonic() - t0, 1)

    return {
        "level": 1,
        "role": "qa",
        "target": {"base_url": base_url, "test_email": test_email},
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_seconds": duration_seconds,
        "planning_phase": plan,
        "execution_phase": execution,
        "findings": findings,
        "quality_assessment": quality,
        "summary": (
            f"L1-QA found {len(findings)} finding(s); "
            f"quality {quality.get('quality_score')}/10."
        ),
    }
