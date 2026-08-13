"""A CrewAI Tool that lets QAAgent actually use the app in a real
browser during execute() — Chromium via Playwright, with an LLM (not a
fixed script) deciding each click/type. This is what makes it "real QA"
rather than an API smoke test: it sees the frontend the way a person
using the UI would, which sutras/e2e's Playwright suite (fixed,
scripted assertions) is not built to do.

Scoped to level_1 for now, not shared — level_2/level_3 get their own
copy when we get to them, per this project's "each level is
independent" structure.
"""

from __future__ import annotations

import asyncio

from browser_use import Agent as BrowserUseAgent
from browser_use.browser.browser import Browser, BrowserConfig
from crewai.tools import BaseTool
from langchain_anthropic import ChatAnthropic
from pydantic import BaseModel, Field


class BrowseInput(BaseModel):
    task: str = Field(..., description="The goal to accomplish, in plain English.")
    start_url: str = Field(..., description="The URL to start from.")


class BrowserTool(BaseTool):
    name: str = "browse_the_app"
    description: str = (
        "Drives a real Chromium browser toward a goal the way a human would — "
        "navigating, reading, clicking, and typing. Use this for anything that "
        "requires actually using the app, not just reasoning about it. Returns "
        "a plain-English account of what happened."
    )
    args_schema: type[BaseModel] = BrowseInput
    model: str = "claude-haiku-4-5-20251001"
    max_steps: int = 20
    api_key: str = ""
    headless: bool = True

    def _run(self, task: str, start_url: str) -> str:
        return asyncio.run(self._run_async(task, start_url))

    async def _run_async(self, task: str, start_url: str) -> str:
        llm = ChatAnthropic(model=self.model, api_key=self.api_key)
        browser = Browser(config=BrowserConfig(headless=self.headless))
        try:
            agent = BrowserUseAgent(
                task=f"Starting at {start_url}. {task}",
                llm=llm,
                browser=browser,
            )
            history = await agent.run(max_steps=self.max_steps)
            result = history.final_result()
            return result or "Finished without an explicit summary — see step history."
        finally:
            await browser.close()


def build_browser_tool(
    *, model: str, api_key: str, max_steps: int = 20, headless: bool = True
) -> BrowserTool:
    return BrowserTool(model=model, api_key=api_key, max_steps=max_steps, headless=headless)
