"""L1 QA role — daily, core paths only. Signup/login, create one axiom
(a learned-today entry), search for it. No edge cases, no tags/topics/
skills management, no admin/curator flows, no waiting on the async AI
correction pipeline, no security/performance testing — those are later
levels' jobs. Scope per docs/how_it_works.md.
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
from sutras_team.agents.usage import Usage

DEFAULT_SCOPE_PATH = Path(__file__).resolve().parents[4] / "config" / "level_1" / "qa_scope.yaml"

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

# The persona/instructions every phase reasons under — a plain
# SystemMessage carries what a CrewAI Agent used to hold implicitly
# across all four phase calls.
SYSTEM_PROMPT = f"{BACKSTORY}\n\n{GOAL}"


class QAAgent(Role):
    """L1 QA, driving a real browser via LangGraph + browser-use."""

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
        self._usage = Usage()
        self._model = ChatAnthropic(model="claude-haiku-4-5-20251001", api_key=api_key)
        self._browser_tool = build_browser_tool(
            model="claude-haiku-4-5-20251001", api_key=api_key, max_steps=20
        )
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
        # browse_the_app (realistically a handful — one per required
        # scenario), not browser_use's own internal step budget (that's
        # browse_the_app's own max_steps=20, unrelated). The real safety
        # backstop against a hung run either way is runner.py's wall-clock
        # timeout, unaffected by this.
        result = self._react_agent.invoke(
            {"messages": [HumanMessage(content=description)]},
            config={"recursion_limit": 50},
        )
        self._usage.add_all(result["messages"])
        return result["structured_response"].model_dump()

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
        result = self._run_structured(description=description, output_model=FindingsOutput)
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
