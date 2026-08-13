"""L3 QA role — on demand, pre-release. Security-relevant behavior
observable through the UI (input sanitization, session/auth boundaries,
authorization on resource IDs, information leakage, rate limiting) plus
a final comprehensive sweep combining L1's core paths and L2's edge
cases into one release-blocking pass. Not a substitute for a real
penetration test — this agent only drives a browser, it can't craft raw
HTTP requests or run network-level scanning tools. Scope per
docs/how_it_works.md.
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

DEFAULT_SCOPE_PATH = Path(__file__).resolve().parents[4] / "config" / "level_3" / "qa_scope.yaml"

# Sonnet, not Haiku (L1's model) — security/comprehensive reasoning
# ("is this actually an authorization boundary, does this error message
# leak anything real") benefits from the stronger model, same as L2.
MODEL = "claude-sonnet-4-5-20250929"

BACKSTORY = (
    "A meticulous QA engineer doing the final pre-release pass on "
    "Sutras, a personal knowledge-base app for micro-learning. L1 "
    "already covers the happy-path core loop daily and L2 already "
    "covers edge cases/loopholes weekly — this role's job is what "
    "neither of those cover: security-relevant behavior a real user "
    "(or attacker) could hit through the UI, and a final comprehensive "
    "sweep before a release ships. This agent only drives a browser — "
    "no raw HTTP crafting, no network-level scanning — so its security "
    "coverage is real but bounded: input sanitization, session/auth "
    "boundaries, authorization on resource access, information leakage "
    "in error messages, and basic abuse resistance (rate limiting), all "
    "observable by interacting with the app the way a user would. "
    "Reports plainly what's broken or exploitable; doesn't pad findings "
    "to seem thorough, and doesn't re-report ground L1/L2 already cover."
)

GOAL = (
    "Explicitly cover this run's required scenarios (given to you in "
    "the planning step, configurable independently of this prompt — "
    "plan around whatever's listed there, not what used to be there). "
    "For security-relevant scenarios, think like both a careful user "
    "and a mildly adversarial one: does input get sanitized, is access "
    "actually restricted to what it should be, do error messages leak "
    "internals, is repeated abuse (e.g. login attempts) slowed down. "
    "For the comprehensive sweep, treat any unresolved gap as a release "
    "blocker, not a minor note. Flag anything broken, insecure, or "
    "exploitable, with enough detail that whoever reads this can judge "
    "go/no-go for release. Skip everything not in scope, including "
    "load/performance testing and anything requiring tools beyond a "
    "browser (raw request crafting, dependency scanning, etc.)."
)

# The persona/instructions every phase reasons under — a plain
# SystemMessage carries what a CrewAI Agent used to hold implicitly
# across all four phase calls.
SYSTEM_PROMPT = f"{BACKSTORY}\n\n{GOAL}"


class QAAgent(Role):
    """L3 QA, driving a real browser via LangGraph + browser-use."""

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
            f"You're about to do the pre-release QA pass on Sutras at "
            f"{self._base_url}: security-relevant behavior plus a "
            "comprehensive sweep — not a repeat of L1's happy path or "
            "L2's edge-case list on their own (the sweep scenario below "
            "explicitly folds those in as one combined pass). Before "
            "touching anything, write your plan.\n\n"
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
            "load/performance testing, anything requiring raw HTTP "
            "crafting or network-level scanning tools you don't have); "
            "and your success criteria, one per required scenario plus "
            "'no errors along the way.'"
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
            "you have evidence the session was actually lost (e.g. "
            "you're deliberately testing sign-out/session invalidation). "
            "As you go, keep a decision log: what you decided to do, "
            "why, and what happened as a result. End with a plain-"
            "English summary of what actually occurred."
        )
        # recursion_limit bounds how many times this loop can call
        # browse_the_app, not browser_use's own internal step budget
        # (that's browse_the_app's own max_steps=20, unrelated). Higher
        # than L1/L2's since L3's scope combines security checks with a
        # full L1+L2 regression sweep. The real safety backstop against a
        # hung run either way is runner.py's wall-clock timeout,
        # unaffected by this.
        result = self._react_agent.invoke(
            {"messages": [HumanMessage(content=description)]},
            config={"recursion_limit": 150},
        )
        self._usage.add_all(result["messages"])
        return result["structured_response"].model_dump()

    def findings(self, execution: dict) -> list[dict]:
        description = (
            "Based on this execution log and summary, report findings:\n"
            f"{execution}\n\n"
            "Three kinds are in scope. (1) Anything broken, erroring, "
            "or unexpected — hard failures. (2) Security issues: "
            "unsanitized input, broken auth/session boundaries, "
            "resources accessible without proper authorization, "
            "information leakage in error messages, or missing abuse "
            "resistance (e.g. unlimited login attempts) — use category "
            "'security' for these. (3) From the comprehensive sweep: "
            "anything L1/L2 would have flagged that's still unresolved "
            "— treat these as release blockers.\n\n"
            "For each: title, category (bug/performance/ux/"
            "incomplete_feature/security), severity (critical/high/"
            "medium/low), description, what you actually observed, "
            "impact, your reasoning for the severity, concrete "
            "reproduction steps, a suggested next step, and your "
            "confidence (0-1). It's fine to report zero findings if a "
            "scenario genuinely held up."
        )
        result = self._run_structured(description=description, output_model=FindingsOutput)
        return [f.model_dump() for f in result.findings]

    def self_assess(self, findings: list[dict]) -> dict:
        description = (
            f"Rate the quality of this run's findings, honestly:\n{findings}\n\n"
            "quality_score 0-10 (10 = real, well-reasoned findings with "
            "clear reproduction steps that someone could use to make a "
            "go/no-go release call; low score = vague, padded, or "
            "unsubstantiated, or findings that just re-report L1/L2's "
            "ground instead of genuine security/comprehensive-sweep "
            "issues). quality_feedback explaining the score. "
            "improvements_possible noting anything you'd have done "
            "differently with more time, budget, or tooling."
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
