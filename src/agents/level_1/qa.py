"""L1 QA role — daily, core paths only. Signup/login, create one axiom
(a learned-today entry), search for it. No edge cases, no tags/topics/
skills management, no admin/curator flows, no waiting on the async AI
correction pipeline, no security/performance testing — those are later
levels' jobs. Scope per docs/how_it_works.md.
"""

from __future__ import annotations

from pathlib import Path

from crewai import Agent, Crew, LLM, Process, Task
from pydantic import BaseModel

from src.agents.level_1.browser_tool import build_browser_tool
from src.agents.level_1.scope import DEFAULT_SCOPE_PATH, format_scenarios, load_scenarios
from src.agents.role import Role
from src.agents.schemas import (
    ExecutionOutput,
    FindingsOutput,
    PlanOutput,
    QualityOutput,
)
from src.agents.usage import UsageTracker

BACKSTORY = (
    "A meticulous QA engineer testing Sutras, a personal knowledge-base "
    "app for micro-learning. Sutras already has an automated e2e suite "
    "(Playwright) that mechanically checks these paths pass or fail — "
    "that ground is already covered and re-proving it adds nothing. "
    "This role's value is the layer e2e can't provide: a QA/human read "
    "on top of pass/fail — is the primary action actually easy to "
    "notice, do labels/confirmations/empty states make sense to a "
    "first-time user, would a real person understand what just "
    "happened after each step. Signup is out of scope (it requires "
    "email verification this agent can't complete). Reports plainly "
    "what broke, what's confusing, or what doesn't make sense; doesn't "
    "pad findings to seem thorough."
)

GOAL = (
    "Confirm the core loop holds up to a QA/UX read, not just a "
    "pass/fail check the e2e suite already does: sign in with an "
    "existing account and explicitly cover this run's required "
    "scenarios (given to you in the planning step, and configurable "
    "independently of this prompt — plan around whatever's listed "
    "there, not what used to be there). For each, judge not just 'did "
    "it technically work' but 'would a real user find this clear, "
    "visible, and sensible.' Flag anything broken, confusing, or "
    "erroring. Skip everything not in scope."
)


class QAAgent(Role):
    """L1 QA, driving a real browser via CrewAI + browser-use."""

    def __init__(
        self,
        *,
        base_url: str,
        test_email: str,
        test_password: str,
        api_key: str,
        scope_path: Path = DEFAULT_SCOPE_PATH,
    ):
        self._base_url = base_url
        self._test_email = test_email
        self._test_password = test_password
        self._api_key = api_key
        self._scenarios_text = format_scenarios(load_scenarios(scope_path))
        # claude-sonnet-5 rejects CrewAI's ReAct-loop retry pattern (a
        # trailing assistant-role "try again" message — Anthropic calls
        # this "assistant message prefill" and claude-sonnet-5 disallows
        # it). Haiku 4.5 doesn't hit this, and matches L1's "cheap,
        # daily" intent anyway.
        self._llm = LLM(model="anthropic/claude-haiku-4-5-20251001", api_key=api_key)
        # One tracker for the whole run: install_litellm() is a global
        # hook (covers every crewai Task/Crew this agent kicks off below),
        # and the same instance goes to the browser tool so its separate
        # langchain_anthropic calls (browser_use's own step-by-step
        # reasoning) land in the same totals — see src/agents/usage.py.
        self._usage = UsageTracker()
        self._usage.install_litellm()
        self._browser_tool = build_browser_tool(
            model="claude-haiku-4-5-20251001",
            api_key=api_key,
            max_steps=20,
            usage_tracker=self._usage,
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
            f"You're about to QA-test Sutras at {self._base_url}, core "
            "paths only. Before touching anything, write your plan.\n\n"
            "Your plan MUST explicitly cover each of these required "
            "scenarios (this list is configured independently of this "
            "prompt and may change run to run — plan only around what's "
            "listed here, right now):\n"
            f"{self._scenarios_text}\n\n"
            "Ordered steps you'll take to cover them; the resources "
            "available to you (a real browser, an existing test "
            "account); what you're explicitly NOT testing today (signup "
            "— it requires email verification you can't complete, so "
            "it's out of scope, not a failure to report — edge cases, "
            "tags/topics/skills management beyond what's listed above, "
            "admin/curator flows, security, performance tuning); and "
            "your success criteria, one per required scenario plus 'no "
            "errors along the way.'"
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
            f"{self._test_password!r} — this account already exists, so "
            "only sign in with it. Do NOT attempt to sign up a new "
            "account: signup requires email verification you have no way "
            "to complete, so it will only get you stuck. If these "
            "credentials are rejected, stop and report that as a "
            "finding rather than trying to sign up instead. The "
            "browse_the_app tool keeps your session (cookies, current "
            "page) between calls within this task — once signed in, "
            "later calls continue from where the last one left off, so "
            "don't re-navigate to the start URL or sign in again unless "
            "you have evidence the session was actually lost. As you go, "
            "keep a decision log: what you decided to do, why, and what "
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
            "Based on this execution log and summary, report findings:\n"
            f"{execution}\n\n"
            "Two kinds are in scope. (1) Anything broken, erroring, or "
            "unexpected — hard failures. (2) A QA/UX read the e2e suite "
            "can't give: was the primary action (e.g. an 'Add axiom' "
            "button) actually easy to notice, not just technically "
            "clickable? Did labels, confirmations, and empty/error "
            "states make sense to a first-time user? Did each required "
            "scenario's outcome make sense, or did it just 'technically "
            "work' in a way that would confuse a real person? Use "
            "category 'ux' for the second kind — don't skip it just "
            "because nothing errored.\n\n"
            "For each: title, category (bug/performance/ux/"
            "incomplete_feature), severity (critical/high/medium/low), "
            "description, what you actually observed, impact, your "
            "reasoning for the severity, concrete reproduction steps, a "
            "suggested next step, and your confidence (0-1). It's fine to "
            "report zero findings if the core loop genuinely worked and "
            "held up to a QA read."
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

    def close(self) -> None:
        """Tear down the shared browser session. Call once, after a run finishes."""
        self._browser_tool.close()

    def usage(self) -> dict:
        """Best-effort token/cost totals across every phase run so far —
        safe to call anytime, including mid-run after a timeout abandons
        this agent (see src/agents/usage.py for what's tracked and why
        it's best-effort, not authoritative)."""
        return self._usage.snapshot()
