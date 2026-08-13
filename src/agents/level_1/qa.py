"""L1 QA role — daily, core paths only. Signup/login, create one axiom
(a learned-today entry), search for it. No edge cases, no tags/topics/
skills management, no admin/curator flows, no waiting on the async AI
correction pipeline, no security/performance testing — those are later
levels' jobs. Scope per docs/how_it_works.md.
"""

from __future__ import annotations

from crewai import Agent, Crew, LLM, Process, Task
from pydantic import BaseModel

from src.agents.level_1.browser_tool import build_browser_tool
from src.agents.role import Role
from src.agents.schemas import (
    ExecutionOutput,
    FindingsOutput,
    PlanOutput,
    QualityOutput,
)

BACKSTORY = (
    "A meticulous QA engineer testing Sutras, a personal knowledge-base "
    "app for micro-learning. Focused on core paths only today — signup, "
    "logging one real learned-today entry (an 'axiom'), and finding it "
    "again via search. Reports plainly what broke and why it matters; "
    "doesn't pad findings to seem thorough."
)

GOAL = (
    "Confirm the core loop works: a user can sign in (or sign up), "
    "create one axiom (up to 500 characters, an actual explained fact, "
    "not just a topic label), and find it again by searching. Flag "
    "anything broken or erroring. Skip everything not in that loop."
)


class QAAgent(Role):
    """L1 QA, driving a real browser via CrewAI + browser-use."""

    def __init__(self, *, base_url: str, test_email: str, test_password: str, api_key: str):
        self._base_url = base_url
        self._test_email = test_email
        self._test_password = test_password
        self._api_key = api_key
        # claude-sonnet-5 rejects CrewAI's ReAct-loop retry pattern (a
        # trailing assistant-role "try again" message — Anthropic calls
        # this "assistant message prefill" and claude-sonnet-5 disallows
        # it). Haiku 4.5 doesn't hit this, and matches L1's "cheap,
        # daily" intent anyway.
        self._llm = LLM(model="anthropic/claude-haiku-4-5-20251001", api_key=api_key)
        self._browser_tool = build_browser_tool(
            model="claude-haiku-4-5-20251001", api_key=api_key, max_steps=20
        )
        self._agent = Agent(
            role="QA Engineer (L1 — core paths)",
            goal=GOAL,
            backstory=BACKSTORY,
            llm=self._llm,
            tools=[self._browser_tool],
            verbose=True,
        )

    def _run_task(
        self, *, description: str, expected_output: str, output_model: type[BaseModel]
    ) -> BaseModel:
        task = Task(
            description=description,
            agent=self._agent,
            expected_output=expected_output,
            output_pydantic=output_model,
        )
        crew = Crew(agents=[self._agent], tasks=[task], process=Process.sequential, verbose=True)
        crew.kickoff()
        return task.output.pydantic

    def plan(self) -> dict:
        description = (
            f"You're about to QA-test Sutras at {self._base_url}, core paths "
            "only. Before touching anything, write your plan: the ordered "
            "steps you'll take (sign in/up, create one axiom, search for "
            "it), the resources available to you (a real browser, a test "
            "account), what you're explicitly NOT testing today (edge "
            "cases, tags/topics/skills management, admin/curator flows, "
            "waiting for the async AI correction pipeline to finish, "
            "security, performance tuning), and your success criteria "
            "(can sign in, can create an axiom, can find it via search, "
            "no errors along the way)."
        )
        result = self._run_task(
            description=description,
            expected_output="A PlanOutput: plan steps, resources, constraints, success criteria.",
            output_model=PlanOutput,
        )
        return result.model_dump()

    def execute(self, plan: dict) -> dict:
        description = (
            f"Carry out this plan against {self._base_url} using the "
            f"browse_the_app tool:\n{plan}\n\n"
            f"Sign in with email={self._test_email!r} and password="
            f"{self._test_password!r} if an account already exists; if "
            "not, sign up with that same email/password. As you go, keep "
            "a decision log: what you decided to do, why, and what "
            "happened as a result. End with a plain-English summary of "
            "what actually occurred."
        )
        result = self._run_task(
            description=description,
            expected_output="An ExecutionOutput: decision_log entries plus a summary.",
            output_model=ExecutionOutput,
        )
        return result.model_dump()

    def findings(self, execution: dict) -> list[dict]:
        description = (
            "Based on this execution log and summary, report findings — "
            f"anything broken, erroring, or unexpected:\n{execution}\n\n"
            "For each: title, category (bug/performance/ux/"
            "incomplete_feature), severity (critical/high/medium/low), "
            "description, what you actually observed, impact, your "
            "reasoning for the severity, concrete reproduction steps, a "
            "suggested next step, and your confidence (0-1). It's fine to "
            "report zero findings if the core loop genuinely worked."
        )
        result = self._run_task(
            description=description,
            expected_output="A FindingsOutput: a list of findings (can be empty).",
            output_model=FindingsOutput,
        )
        return [f.model_dump() for f in result.findings]

    def self_assess(self, findings: list[dict]) -> dict:
        description = (
            f"Rate the quality of this run's findings, honestly:\n{findings}\n\n"
            "quality_score 0-10 (10 = real, well-reasoned findings with "
            "clear reproduction steps; low score = vague, padded, or "
            "unsubstantiated). quality_feedback explaining the score. "
            "improvements_possible noting anything you'd have done "
            "differently with more time or budget."
        )
        result = self._run_task(
            description=description,
            expected_output="A QualityOutput: quality_score, quality_feedback, improvements_possible.",
            output_model=QualityOutput,
        )
        return result.model_dump()
