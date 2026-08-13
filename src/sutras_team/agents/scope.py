"""Loads a level's required-scenario checklist from config — the list
of scenarios QAAgent's plan prompt must explicitly account for.

Kept in YAML (config/level_N/qa_scope.yaml), not in the prompt strings
in each level's qa.py, because it changes independently of *how* the
agent should think (that's qa.py's job, and stays stable): adding a new
scenario to cover means adding one YAML entry, not touching qa.py.

Shared across all levels — only the YAML path differs per level, and
each qa.py already owns that as a small local constant (mirroring how
each qa.py also owns its own MODEL constant), so this module stays a
generic loader with no level-specific branching.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def load_scenarios(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    data = yaml.safe_load(path.read_text()) or {}
    return data.get("scenarios", [])


def format_scenarios(scenarios: list[dict[str, Any]]) -> str:
    if not scenarios:
        return "(none configured — use your own judgment on scope)"
    return "\n".join(f"- {s['id']}: {s['description']}" for s in scenarios)
