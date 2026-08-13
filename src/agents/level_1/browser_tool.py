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
import threading
from typing import Any

from browser_use import Agent as BrowserUseAgent
from browser_use.browser.browser import Browser, BrowserConfig
from browser_use.browser.context import BrowserContext
from crewai.tools import BaseTool
from langchain_anthropic import ChatAnthropic
from pydantic import BaseModel, Field, PrivateAttr


class BrowseInput(BaseModel):
    task: str = Field(..., description="The goal to accomplish, in plain English.")
    start_url: str = Field(..., description="The URL to start from.")


class BrowserTool(BaseTool):
    name: str = "browse_the_app"
    description: str = (
        "Drives a real Chromium browser toward a goal the way a human would — "
        "navigating, reading, clicking, and typing. Use this for anything that "
        "requires actually using the app, not just reasoning about it. Returns "
        "a plain-English account of what happened. The browser tab (cookies, "
        "login session, current page) persists across calls within this run — "
        "once signed in, later calls continue from wherever the last one left "
        "off; no need to re-navigate to a start URL or sign in again."
    )
    args_schema: type[BaseModel] = BrowseInput
    model: str = "claude-haiku-4-5-20251001"
    max_steps: int = 20
    api_key: str = ""
    headless: bool = True
    # UsageTracker, if given — see src/agents/usage.py. Untyped (Any) since
    # it's not a pydantic model and BaseTool doesn't need to validate it,
    # just hold a reference.
    usage_tracker: Any = None

    # A fresh Browser (via asyncio.run) per call tears down the event loop
    # and drops cookies/session between steps of the same execute() task —
    # the agent would appear logged out mid-flow even right after signing
    # in. Fix: one event loop (its own thread, for the tool's lifetime) and
    # one BrowserContext, both reused across every call; close() tears both
    # down once the run is over. Playwright objects are bound to the loop
    # that created them, so reuse requires keeping that loop alive too, not
    # just the Browser/BrowserContext.
    _loop: asyncio.AbstractEventLoop | None = PrivateAttr(default=None)
    _loop_thread: threading.Thread | None = PrivateAttr(default=None)
    _browser: Browser | None = PrivateAttr(default=None)
    _context: BrowserContext | None = PrivateAttr(default=None)

    def _ensure_loop(self) -> asyncio.AbstractEventLoop:
        if self._loop is None:
            loop = asyncio.new_event_loop()
            thread = threading.Thread(target=loop.run_forever, daemon=True)
            thread.start()
            self._loop, self._loop_thread = loop, thread
        return self._loop

    def _run(self, task: str, start_url: str) -> str:
        loop = self._ensure_loop()
        future = asyncio.run_coroutine_threadsafe(self._run_async(task, start_url), loop)
        return future.result()

    async def _run_async(self, task: str, start_url: str) -> str:
        if self._context is None:
            self._browser = Browser(config=BrowserConfig(headless=self.headless))
            self._context = await self._browser.new_context()
        callbacks = [self.usage_tracker.langchain_callback()] if self.usage_tracker else []
        llm = ChatAnthropic(model=self.model, api_key=self.api_key, callbacks=callbacks)
        agent = BrowserUseAgent(
            task=f"Starting at {start_url}. {task}",
            llm=llm,
            browser=self._browser,
            browser_context=self._context,
        )
        history = await agent.run(max_steps=self.max_steps)
        result = history.final_result()
        return result or "Finished without an explicit summary — see step history."

    def close(self) -> None:
        """Tear down the shared browser context/loop. Call once, after the run finishes."""
        if self._loop is None:
            return

        async def _teardown() -> None:
            if self._context is not None:
                await self._context.close()
            if self._browser is not None:
                await self._browser.close()

        asyncio.run_coroutine_threadsafe(_teardown(), self._loop).result()
        self._loop.call_soon_threadsafe(self._loop.stop)
        if self._loop_thread is not None:
            self._loop_thread.join(timeout=10)
        self._loop, self._loop_thread, self._browser, self._context = None, None, None, None


def build_browser_tool(
    *,
    model: str,
    api_key: str,
    max_steps: int = 20,
    headless: bool = True,
    usage_tracker: Any = None,
) -> BrowserTool:
    return BrowserTool(
        model=model,
        api_key=api_key,
        max_steps=max_steps,
        headless=headless,
        usage_tracker=usage_tracker,
    )
