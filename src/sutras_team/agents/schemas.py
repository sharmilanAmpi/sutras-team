"""Structured shapes for what a Role's four methods return.

Part of the interface, not any one role's behavior: these are the
concrete types behind Role.plan()/execute()/findings()/self_assess()'s
`dict` return values, matching the JSON shapes in
docs/sample_outputs.md. Every role, at every level, produces these same
shapes — CrewAI's `output_pydantic` is used to constrain the LLM to them
directly rather than parsing free text.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Severity = Literal["critical", "high", "medium", "low"]


class PlanOutput(BaseModel):
    plan: list[str] = Field(description="Ordered steps this run will take.")
    available_resources: list[str]
    constraints: list[str] = Field(description="What this run is explicitly NOT doing, and why.")
    success_criteria: list[str]


class DecisionLogEntry(BaseModel):
    decision: str
    reasoning: str
    impact: str


class ExecutionOutput(BaseModel):
    decision_log: list[DecisionLogEntry]
    summary: str = Field(description="What actually happened, in plain English.")


class Finding(BaseModel):
    title: str
    category: str = Field(description="e.g. 'bug', 'performance', 'ux', 'incomplete_feature'.")
    severity: Severity
    description: str
    observation: str = Field(description="What was actually seen, concretely.")
    impact: str
    reasoning: str = Field(description="Why this matters / why it was flagged at this severity.")
    reproduction_steps: list[str]
    suggested_next_step: str
    confidence: float = Field(ge=0.0, le=1.0)


class FindingsOutput(BaseModel):
    findings: list[Finding]


class QualityOutput(BaseModel):
    quality_score: float = Field(ge=0.0, le=10.0)
    quality_feedback: str
    improvements_possible: str
