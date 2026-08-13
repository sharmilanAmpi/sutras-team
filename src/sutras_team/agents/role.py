"""The contract every agent role implements, at every level.

Signatures only, no behavior — the same way a PHP interface only
declares method shapes. Mirrors the four phases from
docs/how_it_works.md ("Single Agent Execution Flow") one-for-one, so any
role (QA today; Real User/Lead/PM/... later) can be run the same way by
a level's runner.py regardless of what the role actually does.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class Role(ABC):
    """One agent's full run: plan, execute, report findings, self-assess."""

    @abstractmethod
    def plan(self) -> dict:
        """What this role will test/review and why; what it's explicitly skipping."""

    @abstractmethod
    def execute(self, plan: dict) -> dict:
        """Carry out the plan; return a decision log (what, why, impact)."""

    @abstractmethod
    def findings(self, execution: dict) -> list[dict]:
        """Structured findings: title, severity, reproduction steps, reasoning."""

    @abstractmethod
    def self_assess(self, findings: list[dict]) -> dict:
        """This role's own 0-10 quality score + feedback on this run."""
