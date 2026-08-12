"""L2 QA role — weekly, all features plus edge cases and loopholes (nulls,
boundary conditions, concurrent access, "can do X but not Y"). Scope per
docs/how_it_works.md.
"""

from __future__ import annotations

from src.agents.role import Role

PROMPT = "TODO: write the L2 QA prompt (all features + edge cases + loopholes)."


class QAAgent(Role):
    pass
