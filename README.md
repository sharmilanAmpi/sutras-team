# Sutra Agent Feedback System

**Continuous autonomous product feedback through multiple AI perspectives.**

A **level-based multi-agent system** that runs LLM agents at different frequencies to audit your product from three angles:
1. **Real User perspective** - Fresh eyes catching UX friction
2. **QA perspective** - Finding edge cases and loopholes
3. **Leadership perspective** - Prioritizing what matters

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
- ✅ Adjusts frequency/models based on ROI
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

## Architecture at a Glance

```
Level 1 (Daily)          Level 2 (Weekly)        Level 3 (On Demand)
────────────────         ──────────────          ──────────────────
Fast & Cheap             Moderate Depth          Deep & Thorough

QA (core paths)          QA (all + loopholes)    QA (security)
Real User                Lead (architecture)     Architect
PM (prioritize)          Marketing (UX/copy)     Security (pentest)
                         PM (prioritize)

Output: Top 5 today      Output: Top 5 week      Output: Go/No-go
Cost: $0.75/day          Cost: $1.80/week        Cost: $2.25/run

E.g., catch:             E.g., find:             E.g., validate:
- Signup broken          - Feature X incomplete  - No vulns
- API timeout            - Race condition        - Scalable to 10K users
- Obvious errors         - UX confusion          - Security compliant
```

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
   - System validates reasoning
   - Tracks cost per finding

5. **Aggregation**
   - Level report: Top N findings + metrics
   - Token usage per agent
   - Cost and quality per level
   - Recommendations for next run

6. **Optimization**
   - Weekly review of trends
   - Adjust frequency based on findings
   - Switch models based on quality/cost
   - Update scopes based on ROI

---

## Why This Works

### **Agents Are Good At...**

1. **Perspective-Taking**
   - Real User sees "I don't understand what this does"
   - QA sees "This edge case breaks"
   - Lead sees "This won't scale"
   - **Together**: Comprehensive view

2. **Reasoning**
   - Can explain WHY they found something
   - Can show their decision-making process
   - Humans understand the thinking, not just output

3. **Continuous Operation**
   - E2E tests: Run on-demand or on commit
   - Agents: Can run every day, every week, on-demand
   - More continuous feedback = more insight

4. **Cheap Iteration**
   - Cheap models (Haiku) for quick passes
   - Expensive models (Opus) for deep validation
   - Cost ~$7-10/week for continuous monitoring
   - Cost of one QA engineer per month: $5-10K

---

## Levels Explained

### **Level 1 - Daily Audit** (Fast & Cheap)
- **Frequency**: Every day at 9am
- **Cost**: ~$0.75/day
- **Time**: ~6 minutes
- **Purpose**: Catch obvious blockers and regressions
- **Agents**: QA (core paths), Real User, PM
- **Output**: Top 5 issues + recommendations

**Example findings**:
- "Signup button broken on Safari" → Fix before business hours
- "Search doesn't work after new topic" → Regression, investigate
- "API timing out" → Performance issue, scale down

### **Level 2 - Weekly Deep Dive** (Moderate Depth)
- **Frequency**: Every Wednesday at 2pm
- **Cost**: ~$1.80/week
- **Time**: ~27 minutes
- **Purpose**: Find edge cases, design issues, incomplete features
- **Agents**: QA (all features + edge cases), Lead, Marketing, PM
- **Output**: Top 5 issues + architectural insights

**Example findings**:
- "User can add topic but can't edit" → Incomplete feature
- "Two users editing same axiom overwrite each other" → Data corruption
- "Onboarding is unclear for new users" → UX debt
- "Database queries aren't optimized" → Tech debt

### **Level 3 - Pre-Release Deep Dive** (Deep & Thorough)
- **Frequency**: On demand, before major releases
- **Cost**: ~$2.25/run
- **Time**: ~55 minutes
- **Purpose**: Comprehensive validation before launch
- **Agents**: QA (security), Architect, Security
- **Output**: All critical issues + go/no-go recommendation

**Example findings**:
- "XSS vulnerability in topic description" → Security fix required
- "System breaks at 1000 concurrent users" → Infrastructure issue
- "Auth token stored insecurely" → Compliance issue
- "Architecture not scalable to next 10K users" → Redesign needed

---

## The Agents

### **QA Agent** (Appears in L1, L2, L3 with different scope)

**Resources**: Product page + Docs (always consulted to build plan)

**L1 Scope**: Core paths only
- Signup flow (happy path)
- Create topic (happy path)
- Search (happy path)
- ~12-15 minutes

**L2 Scope**: All features + edge cases + loopholes
- All features (signup, create, edit, delete, search, etc.)
- Edge cases (empty states, boundary conditions, concurrent access)
- Loopholes ("can add but can't edit", race conditions)
- ~12-15 minutes

**L3 Scope**: Security + performance + comprehensive
- Security testing (OWASP Top 10, penetration testing)
- Load testing (can system handle 10x users?)
- Comprehensive edge cases
- ~20 minutes

### **Real User Agent** (L1 only)

**Resources**: Product page only

**Scope**:
- Fresh eyes on the product
- "Can I understand what this does?"
- "Is onboarding clear?"
- "Are CTAs obvious?"

**Output**:
- UX friction from new user perspective
- Messaging clarity issues
- Missing information

### **Lead Agent** (L2 only)

**Resources**: Product page + Docs + Live app

**Scope**:
- Architecture review
- Code quality concerns
- Tech debt risks
- Performance bottlenecks
- Scalability issues

**Output**:
- Architectural concerns
- Code organization issues
- Long-term sustainability risks

### **Marketing Agent** (L2 only)

**Resources**: Product page + Live app

**Scope**:
- Feature discoverability
- UX flow clarity
- Messaging in-app
- Positioning alignment

**Output**:
- UX friction in flows
- Confusing terminology
- Missing feature indicators

### **Architect Agent** (L3 only)

**Resources**: Product page + Docs + Live app + Architecture docs

**Scope**:
- System design review
- Scalability assessment
- Resilience testing
- Future-proofing

**Output**:
- Design limitations
- Scalability bottlenecks
- Architectural recommendations

### **Security Agent** (L3 only)

**Resources**: Product page + Docs + Live app

**Scope**:
- Active vulnerability scanning
- Penetration testing
- Dependency vulnerabilities
- Data privacy compliance

**Output**:
- Security vulnerabilities
- Compliance issues
- Data exposure risks

### **PM Agent** (L1, L2, optional L3)

**Resources**: Findings from other agents

**Scope**:
- Prioritize findings from other agents
- Assess impact, effort, value
- Recommend sprint allocation
- Identify blockers vs. nice-to-have

**Output**:
- Prioritized issue list
- Sprint recommendations
- Go/no-go decisions (L3 only)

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

### **Cost Efficiency**
Tracked per agent, per level:
- Haiku: ~$0.0005 per 1K tokens
- Sonnet: ~$0.015 per 1K tokens
- Opus: ~$0.03 per 1K tokens

Example:
- L1-QA uses Haiku: 15K tokens × $0.000050 = $0.075
- L2-QA uses Sonnet: 45K tokens × $0.000150 = $0.675
- L3-QA uses Sonnet: 60K tokens × $0.000150 = $0.900

---

## Typical Weekly Rhythm

**Monday**: L1 runs (daily)
- Catch regressions from weekend
- Quick 5-minute report

**Tuesday-Thursday**: L1 runs (daily)
- Monitor for issues
- Quick daily pulse check

**Wednesday afternoon**: L2 runs (weekly)
- Deep dive on all features
- Architectural assessment
- UX review from multiple angles
- 30-minute deep report

**Thursday-Friday**: L1 runs (daily)
- Final check before weekend

**Before big release**: L3 runs (on-demand)
- Comprehensive security/performance validation
- Go/no-go decision
- 1-hour thorough review

---

## Integration with Your Workflow

**L1 findings**:
- Reviewed daily by on-call engineer
- Urgent (P0) issues fixed same day
- Queue high-priority items for sprint

**L2 findings**:
- Reviewed weekly in team meeting
- Used to inform sprint planning
- Architecture debt tracked

**L3 findings**:
- Reviewed before release
- Blockers must be fixed before go-live
- Security issues resolved before deployment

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

## Next Steps

1. **Read** `docs/PURPOSE.md` - Why this instead of E2E?
2. **Read** `docs/HOW_IT_WORKS.md` - How the system actually works
3. **Review** `docs/OUTPUTS.md` - What the reports look like
4. **Learn** `docs/KNOBS.md` - How to adjust the system
5. **Setup** `SETUP.md` - How to install and configure
6. **Deploy** `docs/DEPLOYMENT.md` - How to run in CI/CD

---

## Quick Links

- **[PURPOSE.md](docs/PURPOSE.md)** - Why you need this
- **[HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md)** - How it works (with diagrams)
- **[OUTPUTS.md](docs/OUTPUTS.md)** - What reports look like (JSON examples)
- **[KNOBS.md](docs/KNOBS.md)** - How to tune the system
- **[SETUP.md](SETUP.md)** - Installation and configuration
- **[DEPLOYMENT.md](docs/DEPLOYMENT.md)** - Running in CI/CD

---

## FAQ

**Q: Is this cheaper than hiring a QA engineer?**
A: Yes. L1 costs $0.75/day. L2 costs $1.80/week. L3 costs $2.25/run. That's ~$15-20/month vs. $5-10K/month for a human.

**Q: Will this replace my E2E tests?**
A: No. Use both. E2E tests catch regressions in known paths. This catches discovery issues and perspective gaps.

**Q: Can the agents be wrong?**
A: Yes. They can hallucinate. Always have a human review before acting.

**Q: What if my product is too simple?**
A: L1 might find nothing every day (good sign). L2 will find edge cases. Scale down to weekly L1 + monthly L2.

**Q: What if costs are too high?**
A: Switch to cheaper models (Haiku). Reduce frequency. Narrow scope. Measure cost per finding and optimize.

---

## Support

- **Issues**: Check `docs/KNOBS.md` for common problems
- **Questions**: See FAQ above
- **Bugs**: Report in GitHub issues