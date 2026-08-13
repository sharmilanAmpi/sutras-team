"""Loads L3's required-scenario checklist from config — the list of
scenarios QAAgent's plan prompt must explicitly account for.

Kept in YAML (config/level_3/qa_scope.yaml), not in the prompt strings
in qa.py, because it changes independently of *how* the agent should
think (that's qa.py's job, and stays stable): adding a new security
check to cover means adding one YAML entry, not touching qa.py.
Identical to level_1/level_2's scope.py aside from pointing at level_3's
own config file.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

DEFAULT_SCOPE_PATH = Path(__file__).resolve().parents[3] / "config" / "level_3" / "qa_scope.yaml"


def load_scenarios(path: Path = DEFAULT_SCOPE_PATH) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    data = yaml.safe_load(path.read_text()) or {}
    return data.get("scenarios", [])


def format_scenarios(scenarios: list[dict[str, Any]]) -> str:
    if not scenarios:
        return "(none configured — use your own judgment on security/comprehensive scope)"
    return "\n".join(f"- {s['id']}: {s['description']}" for s in scenarios)
