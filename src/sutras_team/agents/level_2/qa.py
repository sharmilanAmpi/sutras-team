"""L2 QA role — weekly, all features plus edge cases and loopholes.
L1 already covers the happy-path core loop daily; L2's job is what L1
explicitly skips: boundary conditions (empty/whitespace input, very
long input), state that should persist but might not (sessions, edits,
tag removal), and "can do X but not Y" asymmetries (create but can't
edit, add a tag but can't remove it). No security/performance testing —
that's L3's job. Scope per docs/how_it_works.md.
"""

from __future__ import annotations

from pathlib import Path

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.prebuilt import create_react_agent
from pydantic import BaseModel

from sutras_team.agents.browser_tool import build_browser_tool
from sutras_team.agents.role import Role
from sutras_team.agents.schemas import (
    ExecutionOutput,
    FindingsOutput,
    PlanOutput,
    QualityOutput,
)
from sutras_team.agents.scope import format_scenarios, load_scenarios
from sutras_team.agents.usage import PRICE_PER_TOKEN, Usage

DEFAULT_SCOPE_PATH = Path(__file__).resolve().parents[4] / "config" / "level_2" / "qa_scope.yaml"

# Sonnet, not Haiku (L1's model) — edge-case/loophole reasoning ("does
# this asymmetry actually matter, is this boundary condition handled
# right") benefits from the stronger model where L1's happy-path checks
# don't need it.
MODEL = "claude-sonnet-4-5-20250929"

BACKSTORY = (
    "A meticulous QA engineer testing Sutras, a personal knowledge-base "
    "app for micro-learning. Sutras already has an automated e2e suite "
    "(Playwright) that mechanically checks fixed paths pass or fail, "
    "and a daily L1-QA role that already covers the happy-path core "
    "loop (sign in, create, search). This role's value is what neither "
    "of those cover: edge cases, boundary conditions, and loopholes — "
    "does the app handle empty/whitespace input, very long input, "
    "concurrent state, or a feature you can do half of but not "
    "finish (e.g. create something but can't edit or delete it)? "
    "Reports plainly what broke, what's incomplete, or what doesn't "
    "make sense; doesn't pad findings to seem thorough, and doesn't "
    "re-report happy-path ground L1 already covers."
)

GOAL = (
    "Explicitly cover this run's required scenarios (given to you in "
    "the planning step, configurable independently of this prompt — "
    "plan around whatever's listed there, not what used to be there), "
    "each one an edge case, boundary condition, or loophole rather than "
    "a repeat of the happy path. For each, judge not just 'did it "
    "technically work' but 'is this actually finished' — a feature "
    "that lets you create something but not edit or delete it is a "
    "finding, even if creating it worked perfectly. Flag anything "
    "broken, confusing, silently failing, or asymmetric. Skip "
    "everything not in scope, including security and performance "
    "testing (later levels' jobs)."
)

# The persona/instructions every phase reasons under — a plain
# SystemMessage carries what a CrewAI Agent used to hold implicitly
# across all four phase calls.
SYSTEM_PROMPT = f"{BACKSTORY}\n\n{GOAL}"


class QAAgent(Role):
    """L2 QA, driving a real browser via LangGraph + browser-use."""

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
        self._usage = Usage(price_per_token=dict(PRICE_PER_TOKEN[MODEL]))
        self._model = ChatAnthropic(model=MODEL, api_key=api_key)
        self._browser_tool = build_browser_tool(model=MODEL, api_key=api_key, max_steps=20)
        # Only execute() needs a tool-calling loop (browse_the_app); plan/
        # findings/self_assess are single-shot structured reasoning with no
        # tools, so they call self._model directly — a graph would add
        # nothing there.
        self._react_agent = create_react_agent(
            model=self._model,
            tools=[self._browser_tool],
            prompt=SYSTEM_PROMPT,
            response_format=ExecutionOutput,
        )

    def _run_structured(self, *, description: str, output_model: type[BaseModel]) -> BaseModel:
        messages = [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=description)]
        result = self._model.with_structured_output(output_model, include_raw=True).invoke(
            messages
        )
        self._usage.add(result["raw"])
        return result["parsed"]

    def plan(self) -> dict:
        description = (
            f"You're about to QA-test Sutras at {self._base_url}, edge "
            "cases and loopholes across all features — not the happy "
            "path, that's covered daily by L1. Before touching "
            "anything, write your plan.\n\n"
            "Your plan MUST explicitly cover each of these required "
            "scenarios (this list is configured independently of this "
            "prompt and may change run to run — plan only around what's "
            "listed here, right now):\n"
            f"{self._scenarios_text}\n\n"
            "Ordered steps you'll take to cover them; the resources "
            "available to you (a real browser, an existing test "
            "account); what you're explicitly NOT testing today "
            "(signup — it requires email verification you can't "
            "complete, so it's out of scope, not a failure to report — "
            "security testing, performance/load testing, anything not "
            "listed above); and your success criteria, one per required "
            "scenario plus 'no errors along the way.'"
        )
        result = self._run_structured(description=description, output_model=PlanOutput)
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
        # recursion_limit bounds how many times this loop can call
        # browse_the_app, not browser_use's own internal step budget
        # (that's browse_the_app's own max_steps=20, unrelated). Higher
        # than L1's since L2's scope has roughly 3x the scenarios. The
        # real safety backstop against a hung run either way is
        # runner.py's wall-clock timeout, unaffected by this.
        result = self._react_agent.invoke(
            {"messages": [HumanMessage(content=description)]},
            config={"recursion_limit": 100},
        )
        self._usage.add_all(result["messages"])
        return result["structured_response"].model_dump()

    def findings(self, execution: dict) -> list[dict]:
        description = (
            "Based on this execution log and summary, report findings:\n"
            f"{execution}\n\n"
            "Two kinds are in scope. (1) Anything broken, erroring, "
            "silently failing, or unexpected — hard failures. (2) "
            "Incomplete or asymmetric features — you can do part of "
            "something but not the rest (create but not edit/delete, "
            "add but not remove), or a boundary/edge case that isn't "
            "handled cleanly (empty input accepted when it shouldn't be, "
            "no empty-state message, a duplicate silently allowed). Use "
            "category 'incomplete_feature' for the second kind — these "
            "matter even when nothing technically errored.\n\n"
            "For each: title, category (bug/performance/ux/"
            "incomplete_feature), severity (critical/high/medium/low), "
            "description, what you actually observed, impact, your "
            "reasoning for the severity, concrete reproduction steps, a "
            "suggested next step, and your confidence (0-1). It's fine to "
            "report zero findings if a scenario genuinely held up."
        )
        result = self._run_structured(description=description, output_model=FindingsOutput)
        return [f.model_dump() for f in result.findings]

    def self_assess(self, findings: list[dict]) -> dict:
        description = (
            f"Rate the quality of this run's findings, honestly:\n{findings}\n\n"
            "quality_score 0-10 (10 = real, well-reasoned findings with "
            "clear reproduction steps; low score = vague, padded, or "
            "unsubstantiated, or findings that just re-report L1's "
            "happy-path ground instead of genuine edge cases/loopholes). "
            "quality_feedback explaining the score. improvements_possible "
            "noting anything you'd have done differently with more time "
            "or budget."
        )
        result = self._run_structured(description=description, output_model=QualityOutput)
        return result.model_dump()

    def close(self) -> None:
        """Tear down the shared browser session. Call once, after a run finishes."""
        self._browser_tool.close()

    def usage(self) -> dict:
        """Best-effort token/cost totals across every phase run so far —
        safe to call anytime, including mid-run after a timeout abandons
        this agent (see src/sutras_team/agents/usage.py for what's tracked and why
        it's best-effort, not authoritative)."""
        return self._usage.as_dict()
