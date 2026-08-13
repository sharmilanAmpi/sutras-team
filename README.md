# Sutra Agent Feedback System

**Continuous autonomous product feedback through multiple AI perspectives.**

A **level-based multi-agent system** that runs LLM agents to audit your product from multiple angles — QA, a fresh-eyes real user, prioritization, and more — at increasing depth depending on how much confidence you need.

Unlike E2E tests or traditional QA, this system runs **continuously**, **shows reasoning**, and **accumulates insights** over time.

---

## Quick Start

**Status**: The QA role is implemented and runs end-to-end at all three
levels — a LangGraph agent (`langgraph.prebuilt.create_react_agent`)
drives a real Chromium browser (via `browser_use`) against your local
sutras instance, plans/executes/reports findings/self-assesses, and
writes a JSON report. L1 covers core paths (Haiku), L2 covers edge
cases/loopholes (Sonnet), L3 covers security-relevant behavior plus a
comprehensive sweep and adds a go/no-go recommendation (Sonnet). The
other roles (Real User/Lead/Marketing/Architect/Security/PM) are still
stubs — see `src/sutras_team/agents/`. Only local env is wired; Supabase-backed
storage is future work.

```bash
# 1. Configure
cp .env.example .env
# Fill in ANTHROPIC_API_KEY and your local sutras test account.
# Also worth reviewing:
#   - L1_MAX_EXECUTION_SECONDS — hard wall-clock cap per run; the
#     in-flight phase is abandoned and a partial report written if hit
#   - config/level_1/qa_scope.yaml — the required scenarios L1 must
#     explicitly plan around (edit this file to add/remove scope, no
#     prompt/code changes needed)
#   - LANGCHAIN_TRACING_V2 / LANGCHAIN_API_KEY — optional, gives a full
#     call-by-call trace in LangSmith (smith.langchain.com), including
#     calls the report's own usage estimate can't see (see below)

# 2. Build the image (Docker-based, see Dockerfile/docker-compose.yml)
make build

# 3. Run L1 against your local sutras instance
docker compose run --rm agents python -m scripts.run_level --level 1 --env local

# 4. View results — each report includes findings, a self-assessed
# quality score, and a best-effort token/cost usage estimate
cat reports/*.json
```

---

## What This Is

**A continuous feedback system that:**
- ✅ Runs multiple AI perspectives simultaneously
- ✅ Logs every decision with reasoning
- ✅ Measures quality and cost of findings
- ✅ Works locally and in production

**NOT:**
- ❌ A replacement for E2E tests
- ❌ A replacement for human QA
- ❌ A magic box that tests everything
- ❌ Meant to be unreviewed automation

---

## The Problem It Solves

E2E tests are great at **regression detection** (known paths).
They're terrible at **discovery** (unknown issues, user perspectives).

Manual QA catches discovery but is:
- Expensive (pay humans 24/7)
- Slow (batch testing, not continuous)
- Inconsistent (depends on tester)
- One perspective (doesn't see from multiple angles)

**This system provides:**
- 24/7 monitoring with LLM agents
- Multiple perspectives (real user, QA, leadership)
- Continuous feedback (not batch)
- Reasoning shown (not just "here are findings")
- Cost-effective (cheaper than human QA for first-pass)

---

## How It Works

1. **Planning Phase**
   - Agent documents what it will test
   - Lists available resources and constraints
   - Sets success criteria

2. **Execution Phase**
   - Agent interacts with the application
   - Logs decisions during execution
   - Explains why it chose to test/skip certain areas

3. **Findings Phase**
   - Agent reports issues found
   - Provides reproduction steps
   - Explains why it matters
   - Suggests next steps

4. **Quality Scoring**
   - Each agent rates its own quality (0-10)
   - Helps you filter low-quality runs

---

## Levels: escalating depth, not a fixed schedule

Three levels, each auditing more of the product than the last. How
often each one actually runs is a deployment decision (see
`docs/knobs.md`), not something the system fixes for you — the point
of separate levels is that a quick daily pass and a thorough
pre-release pass have different jobs, not that they run on a specific
clock. Cost and time are tracked closely per run though, so the numbers
below are real, worth knowing, and easy to change (they're config, not
hardcoded).

**Level 1 — fast and cheap.** Core paths only: can you sign in, create
something, find it again. Runs on Haiku, capped at 5 minutes
wall-clock (`L1_MAX_EXECUTION_SECONDS`). A typical run is a few cents —
e.g. ~15K tokens ≈ $0.03 at Haiku's rates.
_E.g.: "Signup button broken on Safari" → fix before business hours._

**Level 2 — moderate depth.** Everything L1 covers, plus edge cases,
boundary conditions, and "can do X but not Y" loopholes. Runs on
Sonnet — deeper reasoning for judgment calls like "does this asymmetry
actually matter" — capped at 15 minutes. Costs more per run than L1
(stronger model, more ground covered): roughly tens of cents for a
~45K-token run.
_E.g.: "User can add a topic but can't edit it" → incomplete feature._

**Level 3 — deep and thorough.** Security-relevant behavior (input
sanitization, session/auth boundaries, authorization) plus a full
regression sweep combining L1 and L2's scope, ending in a go/no-go call
for release. Also Sonnet, capped at 20 minutes — the broadest scope of
the three, so the highest per-run cost: roughly $0.50 for a
~75K-token run.
_E.g.: "Auth token stored insecurely" → compliance issue, blocks release._

The token/cost figures above are illustrative, not a price list — actual
numbers depend on your `qa_scope.yaml` and how much a run finds to
investigate. Every report includes the real numbers for that run (see
`src/sutras_team/agents/usage.py`).

---

## The Agents

Each level runs one or more agent "roles" — LLM agents given a specific
job and perspective, not just a generic prompt to "test the app." A few
examples of what that looks like in practice:

**QA Agent** — the only role implemented today, and the one that
actually drives a real browser against your app. Its job scales with
the level it runs at: at L1 it only checks the happy path; at L2 it
goes looking for edge cases and loopholes; at L3 it adds
security-relevant checks and a final combined sweep before release.
Same role, same reasoning style, deliberately narrower or wider scope
depending on how much confidence you need before it runs.

**Real User Agent** — a different *kind* of perspective, not just a
different depth. Instead of trying to break anything, it looks at the
product the way someone opening it for the first time would: is it
obvious what this does, is the primary action easy to find, does
onboarding actually explain anything. It's the check that catches a
feature being "working" and still being confusing.

**PM Agent** — doesn't touch the app at all. Its input is every other
agent's findings from that run, and its job is to turn a pile of
individual observations into a short, prioritized list: what's
actually urgent, what's a nice-to-have, what needs a human judgment
call before anyone acts on it. This is what keeps a multi-agent run
from just dumping more raw output on you than a human QA report would.

The rest of the roster (Lead, Marketing, Architect, Security) follows
the same idea — a distinct perspective, given only the resources
relevant to its job — but isn't implemented yet; see
`src/sutras_team/agents/` for what's real today.

---

## Key Concepts

### **Planning Phase**
Before finding anything, agents document:
- What they will test
- What resources they have
- What they're NOT testing and why
- Success criteria

This is visible in the report so you can validate scope.

### **Decision Log**
During execution, agents log:
- What they decided to test
- Why they made that decision
- Impact of the decision

Example:
```json
{
  "time": "10:05:15",
  "decision": "Test concurrent editing",
  "reasoning": "Two users often work on same axiom. Race condition risk is real.",
  "impact": "Found data corruption issue"
}
```

### **Quality Score**
Each agent rates itself 0-10:
- 10: Found real issues with full reproduction steps, reasoning clear
- 5: Mix of real and vague findings, some reasoning
- 1: Vague observations, no reasoning, phone-it-in

This helps you filter low-quality runs and understand agent reliability.

### **Cost Tracking**
Every report includes a best-effort token/cost estimate per run (see
`src/sutras_team/agents/usage.py`) — deeper levels use a stronger model
(Sonnet) and cover more ground, so they cost more per run than L1's
Haiku-based pass. Treat the number in each report as the source of
truth rather than a fixed price list here, since it depends on your
actual scope config and how much a run finds to investigate.

---

## Not a Silver Bullet

This system:
- ✅ Complements E2E tests
- ✅ Augments human QA
- ✅ Provides continuous feedback
- ✅ Shows reasoning for findings
- ✅ Helps prioritize work

This system:
- ❌ Doesn't replace E2E tests
- ❌ Doesn't replace human judgment
- ❌ Won't catch issues you're not looking for
- ❌ Can hallucinate (agents can be wrong)
- ❌ Requires human review before action

---

## Quick Links

- **[purpose.md](docs/purpose.md)** — Why this instead of just E2E tests
- **[how_it_works.md](docs/how_it_works.md)** — How it works, with diagrams
- **[sample_outputs.md](docs/sample_outputs.md)** — What reports look like (JSON examples)
- **[knobs.md](docs/knobs.md)** — How to tune the system

---

## FAQ

**Q: Will this replace my E2E tests?**
A: No. Use both. E2E tests catch regressions in known paths. This catches discovery issues and perspective gaps.

**Q: Can the agents be wrong?**
A: Yes. They can hallucinate. Always have a human review before acting.

**Q: What if my product is too simple?**
A: L1 might find nothing most runs (that's a good sign). L2 will still surface edge cases worth knowing about.

**Q: What if costs are too high?**
A: Switch to cheaper models. Reduce how often a level runs. Narrow scope in its `qa_scope.yaml`. Measure cost per finding (each report includes it) and optimize from there.

---

## Support

- **Issues**: Check `docs/knobs.md` for common problems
- **Questions**: See FAQ above
- **Bugs**: Report in GitHub issues
