# Knobs: How to Control & Optimize

This document explains how to adjust the system based on results.

**Implementation status**: most of this document describes the target
design (per-environment YAML config, scheduling, notifications, etc.)
and isn't built yet — only L1's QA role exists. Two knobs below **are**
real today, marked "✅ Implemented (L1)" with the actual mechanism
(env vars / a config file), not the YAML shown in this doc's original
sketch: **Knob 3 (Scope)** and **Knob 6 (Time Budgets)**. Everything
else in this document is still roadmap.

---

## Core Configuration

### Environment-Specific Config

```yaml
# config/environments.yml

local:
  # Local development - run agents manually
  l1:
    enabled: true
    schedule: "manual"  # Don't auto-run, you'll run manually
    model: "haiku"      # Cheap for testing
    
  l2:
    enabled: false      # Don't run L2 locally, too slow
    
  l3:
    enabled: true
    schedule: "manual"  # Run before pushing to staging
    model: "haiku"      # Cheap for local testing
  
  urls:
    product_page: "http://localhost:3000"
    docs: "http://localhost:8000"
    app: "http://localhost:5173"

staging:
  # Staging/QA environment - runs on schedule
  l1:
    enabled: true
    schedule: "0 9 * * *"      # Daily 9am UTC
    model: "haiku"             # Cheap daily runs
    top_n_findings: 5          # Show top 5
    
  l2:
    enabled: true
    schedule: "0 14 * * 3"     # Weekly Wed 2pm UTC
    model: "sonnet"            # More thorough
    top_n_findings: 5
    
  l3:
    enabled: true
    schedule: "manual"         # Manual before releases
    model: "sonnet"
    top_n_findings: 10         # Show more for L3

production:
  # Production - runs for monitoring
  l1:
    enabled: true
    schedule: "0 9 * * *"      # Daily 9am UTC
    model: "haiku"
    top_n_findings: 5
    
  l2:
    enabled: true
    schedule: "0 14 * * 3"     # Weekly Wed 2pm UTC
    model: "sonnet"
    top_n_findings: 5
    
  l3:
    enabled: false             # Manual only
    schedule: null
    model: "opus"
```

---

## Knob 1: Frequency

**What**: How often each level runs

**How to adjust**:

```yaml
# Increase frequency (more feedback)
l1:
  schedule: "0 9,15,21 * * *"  # 3x daily (9am, 3pm, 9pm)
  
# Decrease frequency (save cost)
l1:
  schedule: "0 9 * * 1,3,5"    # 3x per week (Mon, Wed, Fri)

# Weekly options
l2:
  schedule: "0 14 * * 1"       # Monday only
  schedule: "0 14 * * 1,3,5"   # Mon/Wed/Fri (more frequent)
  schedule: "0 14 * * 3"       # Wednesday only (current)

# On-demand (manual)
l3:
  schedule: "manual"           # No auto-run
```

**When to adjust**:

```
Finding same issue multiple times?
  → Decrease frequency (run less often)
  → L1: daily → every 2 days

Not finding issues regularly?
  → App is stable (good!)
  → Can decrease frequency
  → L1: daily → 3x per week

Want more feedback?
  → Increase frequency
  → L1: daily → 3x daily

Costs too high?
  → Decrease frequency
  → L2: weekly → bi-weekly
```

---

## Knob 2: Model Selection

**What**: Which Claude model to use (affects quality and cost)

**Models Available**:

| Model | Cost | Speed | Quality | Best For |
|-------|------|-------|---------|----------|
| Haiku | $0.0005/1K tokens | ⚡ Fast (30s) | ⭐⭐ Basic | Daily L1 |
| Sonnet | $0.015/1K tokens | ⚡⚡ (60s) | ⭐⭐⭐ Good | L2, complex L3 |
| Opus | $0.03/1K tokens | ⚡⚡⚡ (90s) | ⭐⭐⭐⭐ Excellent | L3, deep analysis |

**How to adjust**:

```yaml
l1:
  model: "claude-3-5-haiku-20241022"      # Default (cheap)
  # or
  model: "claude-3-5-sonnet-20241022"     # If L1 quality is low

l2:
  model: "claude-3-5-sonnet-20241022"     # Default (balanced)
  # or
  model: "claude-3-5-haiku-20241022"      # If costs high (quality warning)

l3:
  model: "claude-3-5-sonnet-20241022"     # Default
  # or
  model: "claude-3-5-opus-20250805"       # For ultimate quality
```

**When to adjust**:

```
Quality score < 7 consistently?
  → Switch to more expensive model
  → L1: Haiku → Sonnet (cost +30x but quality might improve)
  
Quality score >= 8.5?
  → Switch to cheaper model
  → L2: Sonnet → Haiku (save 30x cost, monitor quality)
  
Agents hallucinating?
  → Switch to more expensive model
  → Add more context to prompts (see PROMPTS section)
  
Costs exceeding budget?
  → Switch to cheaper model
  → Reduce scope (test less)
  → Reduce frequency (run less often)
```

**Cost Examples**:

```
L1 (15K tokens):
  Haiku:   15K × $0.0005 = $0.0075
  Sonnet:  15K × $0.015  = $0.225
  Opus:    15K × $0.03   = $0.45
  
Daily:
  Haiku:   $0.0075 × 7 = $0.05/week = $0.22/month
  Sonnet:  $0.225 × 7  = $1.57/week = $6.89/month
  Opus:    $0.45 × 7   = $3.15/week = $13.78/month
```

---

## Knob 3: Scope

**What**: What each agent tests (breadth and depth)

> **✅ Implemented (L1)**: for real, this is `config/level_1/
> qa_scope.yaml` — a flat list of required scenarios (`id` +
> `description`), not the per-feature `happy_path_only`/`skip` flags
> sketched below. `src/sutras_team/agents/level_1/scope.py` loads it and folds it
> into the QA agent's planning prompt (see `src/sutras_team/agents/level_1/qa.py`),
> so the agent's plan explicitly covers whatever's currently listed.
> Add/remove a scenario by editing the YAML file — no prompt or code
> changes needed. Current L1 scenarios: `signin`, `onboarding`,
> `axiom_create_with_tag`, `axiom_ai_processing`.

**QA L1 Scope** (aspirational shape, not the real file):

```yaml
qa_l1:
  scope: "core_paths_only"
  
  test:
    - signup: "happy_path_only"
    - create: "happy_path_only"
    - search: "happy_path_only"
    - edit: "skip"              # L2 only
    - delete: "skip"            # L2 only
    - edge_cases: "skip"        # L2 only
    - performance: "flag_only"  # Only flag if >10s
    - security: "skip"          # L3 only
```

**QA L2 Scope**:

```yaml
qa_l2:
  scope: "all_features_plus_edge_cases"
  
  test:
    - all_features: "yes"
    - edge_cases: "yes"         # Nulls, empty, boundary
    - loopholes: "yes"          # Can do X but not Y?
    - permissions: "yes"        # Can user do this?
    - concurrent: "yes"         # 2 users same thing?
    - performance: "yes"        # Measure actual times
    - security: "skip"          # L3 only
```

**How to adjust**:

```yaml
# Expand L1 scope (test more, but slower)
qa_l1:
  test:
    - signup: "happy_path_only"
    - create: "happy_path_only"
    - search: "happy_path_only"
    - edit: "happy_path_only"   # Added
    - delete: "happy_path_only" # Added

# Contract L2 scope (test less, faster)
qa_l2:
  test:
    - all_features: "yes"
    - edge_cases: "critical_only"  # Skip non-critical
    - loopholes: "yes"
    - permissions: "skip"          # Skip
    - concurrent: "skip"           # Skip

# Focus L2 on specific areas
qa_l2:
  focus: ["topic_management", "search", "permissions"]
  skip: ["ui_cosmetics", "animations"]
```

**When to adjust**:

```
Finding too many edge case issues?
  → Expand L1 scope to include edge cases
  → Let L1 catch them, don't wait for L2

Not finding any issues?
  → Contract scope (tests are probably redundant)
  → Focus on unknown areas instead

Want to focus on specific feature?
  → Add "focus" list
  → Agents will prioritize those areas
  
Too slow?
  → Contract scope
  → Skip non-critical areas
  → Reduce edge cases tested
```

---

## Knob 4: Top N Findings

**What**: How many findings to show in reports

**How to adjust**:

```yaml
l1:
  top_n_findings: 3    # Show only top 3 (default 5)

l2:
  top_n_findings: 10   # Show top 10 (default 5)

l3:
  top_n_findings: 0    # Show ALL findings (no limit)
```

**When to adjust**:

```
Too much noise (too many findings)?
  → Reduce top_n
  → L1: 5 → 3
  → Show only most critical

Want more detailed view?
  → Increase top_n
  → L2: 5 → 10
  → L3: 0 (show all)

Only care about critical?
  → Set top_n to 1
  → Only show severity: critical
```

---

## Knob 5: Quality Thresholds

**What**: Minimum quality score to accept finding

**How to adjust**:

```yaml
quality:
  min_score_to_report: 6.0      # Default
  
  # Stricter
  min_score_to_report: 8.0      # Only high-quality findings
  
  # Looser
  min_score_to_report: 5.0      # Show even lower quality
```

**How it works**:

```
Agent reports finding with quality_score: 7.2
  vs
min_score_to_report: 8.0
  → Finding is NOT shown (too low quality)

Agent reports finding with quality_score: 8.5
  vs
min_score_to_report: 8.0
  → Finding IS shown (meets threshold)
```

**When to adjust**:

```
Too many false positives (hallucinations)?
  → Increase threshold
  → quality: min_score 6.0 → 8.0
  → Only show high-confidence findings

Legit findings being filtered?
  → Decrease threshold
  → quality: min_score 6.0 → 5.0
  → Accept more findings even if lower confidence
```

---

## Knob 6: Time Budgets

**What**: How long agents have to run

> **✅ Implemented (L1)**: for real, this is a hard wall-clock cutoff,
> not a soft budget — `L1_MAX_EXECUTION_SECONDS` (falling back to
> `MAX_EXECUTION_SECONDS`) in `.env`, read by `scripts/run_level.py`
> and enforced in `src/sutras_team/agents/level_1/runner.py`. If it's hit mid-run,
> whatever phase is in-flight is abandoned and a partial report is
> written (`timed_out: true`, see `docs/sample_outputs.md`) rather than
> the run continuing indefinitely. `L2_MAX_EXECUTION_SECONDS`/
> `L3_MAX_EXECUTION_SECONDS` are already reserved in `.env.example` for
> when those levels exist. There's no separate YAML config file for
> this (unlike the aspirational shape below) — it's plain env vars.

**How to adjust** (aspirational shape, not the real mechanism):

```yaml
timeouts:
  qa_l1: 180      # 3 minutes for QA L1
  qa_l2: 900      # 15 minutes for QA L2
  qa_l3: 1200     # 20 minutes for QA L3
  
  # Tighter (faster runs)
  qa_l1: 120      # 2 minutes (less thorough)
  
  # Looser (more thorough)
  qa_l2: 1200     # 20 minutes (more thorough)
```

**When to adjust**:

```
Agents running too slow?
  → Reduce timeout
  → qa_l2: 900 → 600 (15 min → 10 min)
  → Forces prioritization

Want more thorough testing?
  → Increase timeout
  → qa_l2: 900 → 1200 (15 min → 20 min)
  → Agents have more time for edge cases

CI/CD pipeline timing?
  → Adjust to fit your pipeline
  → qa_l1: 180 (fits in 5-min gate)
  → qa_l2: 900 (separate workflow)
```

---

## Knob 7: Token Budgets

**What**: How many tokens agents can spend

**How to adjust**:

```yaml
tokens:
  qa_l1: 15000      # 15K tokens
  qa_l2: 45000      # 45K tokens
  qa_l3: 60000      # 60K tokens
  
  # Budget-conscious
  qa_l1: 10000      # 10K (30% reduction)
  qa_l2: 30000      # 30K (30% reduction)
  
  # Thorough
  qa_l1: 20000      # 20K (more analysis)
  qa_l2: 60000      # 60K (comprehensive)
```

**When to adjust**:

```
Costs too high?
  → Reduce token budgets
  → qa_l2: 45K → 30K (saves $0.225/run)
  → But monitor quality (might drop)

Quality too low?
  → Increase token budgets
  → Agents have more tokens for reasoning
  → But costs increase

Trying new model?
  → Increase budget temporarily
  → Sonnet (new) might need more tokens than Haiku
  → Monitor efficiency: findings per token
```

---

## Knob 8: Agent Prompts

**What**: The instructions given to agents

**How to adjust**:

Located in `config/prompts/`:

```
config/
├── prompts/
│   ├── qa_l1.md       # "Test core paths: signup, create, search"
│   ├── qa_l2.md       # "Test all features + edge cases"
│   ├── qa_l3.md       # "Security audit + performance"
│   ├── real_user.md   # "Fresh perspective, new user POV"
│   ├── lead.md        # "Architecture review"
│   ├── marketing.md   # "UX flow clarity"
│   └── pm.md          # "Prioritize findings"
```

**How to customize**:

```markdown
# qa_l1.md (existing)
You are a QA engineer testing core paths only.
Focus on:
1. Signup flow (can user register?)
2. Create topic (can user create?)
3. Search (does search work?)

Skip edge cases (L2 tests those)
```

```markdown
# qa_l1.md (customized for Sutra)
You are a QA engineer testing Sutra's core learning flows.
Focus on:
1. Signup with email (can user register?)
2. Create topic from skill (can user create topic?)
3. Add axiom to topic (can user learn something?)
4. Search topics by keyword (does search work?)

Skip: Publishing, sharing, complex queries (L2 tests those)
Measure: Response times (flag if >5s)
```

**When to adjust**:

```
Agents missing important areas?
  → Add to prompt
  → qa_l1: "Also check error messages"

Agents testing irrelevant areas?
  → Remove from prompt
  → qa_l2: "Skip styling tests (not QA job)"

Hallucinating/being vague?
  → Make prompt more specific
  → Instead: "Test search"
  → Better: "Search for 'Python' in topics. Record: (1) Response time, (2) Results count, (3) Any errors"

Want agents to focus on specific concern?
  → Highlight in prompt
  → qa_l2: "PRIORITY: Look for race conditions in topic editing"
```

---

## Knob 9: Notification Thresholds

**What**: When you get alerted

**How to adjust**:

```yaml
notifications:
  # Alert on critical findings
  alert_on_severity: "critical"
  
  # Alert only on P0 items
  alert_on_priority: "p0"
  
  # Alert if quality score is too low
  alert_if_quality_below: 6.0
  
  # Alert if costs exceed budget
  alert_if_cost_exceeds: 5.0  # dollars

# Examples:
notifications:
  on_critical: true          # Alert on any critical
  on_p0_blocker: true        # Alert on blockers
  on_quality_drop: true      # Alert if quality decreases
  on_budget_exceeded: true   # Alert if over budget
  daily_summary: "9:15am"    # Daily summary email
  weekly_summary: "fri 5pm"  # Weekly summary email
```

**When to adjust**:

```
Too many notifications?
  → Increase thresholds
  → Alert on critical+high only (not medium)
  → Quiet mode for low severity

Not getting notified?
  → Decrease thresholds
  → Alert on medium+high (not just critical)

Want specific focus?
  → Set custom alerts
  → alert_on_security: true
  → alert_on_performance: true
  → ignore_ux_issues: true
```

---

## Knob 10: Report Output

**What**: Where and how reports are stored/displayed

**How to adjust**:

```yaml
output:
  # Store in Supabase (default)
  storage: "supabase"
  
  # Also export to files
  export:
    format: "json"          # or "markdown", "html"
    directory: "./reports"
    include_decision_log: true   # Verbose
    include_full_findings: true  # All findings
  
  # Slack notifications
  slack:
    enabled: true
    channel: "#qa-reports"
    on_severity: "critical"  # Only critical
    
  # Email summaries
  email:
    enabled: true
    recipients: ["you@example.com", "team@example.com"]
    daily_summary: true
    weekly_digest: true
```

**When to adjust**:

```
Want to share with team?
  → Enable Slack/email
  → Set channel and recipients

Want full details?
  → include_decision_log: true
  → include_full_findings: true

Want lightweight reports?
  → include_decision_log: false
  → top_n_findings: 3 (only top findings)

Need compliance logs?
  → export: format: "html"
  → Keep audit trail
  → All reports stored and dated
```

---

## Decision Tree: Optimizing the System

```
START: Your agent system is running
│
├─ MEASURE QUALITY
│  └─ Check quality_score from latest report
│     ├─ score >= 8.5? → Go to COST OPTIMIZATION
│     ├─ score 7-8.5?  → Go to FINE TUNING
│     └─ score < 7?    → Go to QUALITY IMPROVEMENT
│
├─ QUALITY IMPROVEMENT (score < 7)
│  ├─ Switch model
│  │  └─ haiku → sonnet (costs more, better quality)
│  │
│  ├─ Expand scope
│  │  └─ If agents rushing, give more time/tokens
│  │
│  ├─ Improve prompts
│  │  └─ Make instructions more specific
│  │
│  └─ Check data sources
│     └─ Can agents access what they need?
│
├─ FINE TUNING (score 7-8.5)
│  └─ System is working. Small tweaks:
│     ├─ Narrow scope to save time?
│     ├─ Increase frequency for more feedback?
│     └─ Adjust top_n_findings to surface right issues?
│
├─ COST OPTIMIZATION (score >= 8.5)
│  ├─ Switch to cheaper model?
│  │  └─ sonnet → haiku (monitor quality)
│  │
│  ├─ Reduce frequency?
│  │  └─ daily → 3x/week
│  │
│  ├─ Reduce scope?
│  │  └─ Skip non-critical areas
│  │
│  └─ Reduce token budget?
│     └─ Monitor: findings per token
│
├─ MEASURE IMPACT
│  └─ After changes, measure:
│     ├─ Did quality improve? (if that was goal)
│     ├─ Did costs decrease? (if that was goal)
│     └─ Did findings still matter?
│
└─ REPEAT
   Every week, revisit and optimize
```

---

## Common Scenarios

### **Scenario 1: "My costs are too high"**

```yaml
Current: $1/day (L1 Sonnet) + $3/week (L2 Sonnet)

Action 1: Switch L1 to Haiku
  l1:
    model: "haiku"  # was sonnet
  Result: $0.05/day + $3/week = ~$25/month (was $40)
  Monitor: Quality should stay 8+

Action 2: If quality drops, reduce scope instead
  qa_l1:
    scope: "critical_paths_only"  # skip some tests
  Result: Runs faster, uses fewer tokens

Action 3: Run L2 every 2 weeks instead of weekly
  l2:
    schedule: "0 14 * * 3"  # was weekly
    schedule: "0 14 * * 1,3,5"  # was 3x/week
    → Saves 50% on L2 costs
```

### **Scenario 2: "I'm not trusting the findings"**

```yaml
Current: Quality score 6.2 (too low)

Action 1: Increase token budget
  qa_l1:
    tokens: 15000  # was 10000
    → More reasoning, better quality

Action 2: Use better model
  qa_l1:
    model: "sonnet"  # was haiku
    → Sonnet is smarter, higher quality

Action 3: Improve prompts
  Edit qa_l1.md to be more specific about:
    - What success looks like
    - What to prioritize
    - What NOT to test

Action 4: Decrease top_n_findings
  top_n_findings: 3  # was 5
  → Only show highest-confidence findings
```

### **Scenario 3: "I want more feedback but can't afford it"**

```yaml
Current: Daily L1 only, cost $0.75/day

Action 1: Keep L1, add L2 with cheap model
  l2:
    enabled: true
    schedule: "0 14 * * 3"  # Weekly
    model: "haiku"  # Cheaper than sonnet
    tokens: 30000   # Reduced from 45000
  Cost: +$0.20/week (~$1/month)

Action 2: Use spot sampling for L3
  l3:
    schedule: "manual"
    frequency: "before big releases only"
  Cost: ~$2/release (2x/month)

Total: $0.75/day + $1.80/week + $4/month
     = ~$40-50/month
```

### **Scenario 4: "I want to focus on one area (security, performance, etc)"**

```yaml
Current: Generic testing

Action 1: Customize L2 prompts
  Edit qa_l2.md:
    - Remove: styling, animations, cosmetics
    - Add: "FOCUS: Security testing (input validation, auth, data)"

Action 2: Add L3 security agent
  # L3 already has security agent
  # Make sure it runs before any data feature launches

Action 3: Alert on security findings only
  notifications:
    alert_on_category: "security"  # only security
    alert_on_severity: "high"      # high and above
```

---

## Monitoring & Metrics

**Track over time**:

```
Weekly:
├─ Average quality score per agent
├─ Finding count per level
├─ Cost per finding
├─ Issues fixed vs. reported
└─ User-reported issues (should decrease)

Monthly:
├─ Trend analysis (quality improving?)
├─ ROI (cost vs. value)
├─ Model performance (haiku vs. sonnet)
├─ Frequency effectiveness (daily vs. 3x/week)
└─ Agent reliability (which agent most accurate?)
```

**Dashboard query**:

```sql
-- Weekly trend
SELECT 
  DATE(timestamp) as date,
  level,
  AVG(quality_score) as quality_avg,
  SUM(tokens_actual) as tokens_total,
  COUNT(*) as runs
FROM agent_runs
WHERE timestamp > now() - interval '30 days'
GROUP BY DATE(timestamp), level
ORDER BY date DESC;
```

---

## When to Revisit Configuration

- **Weekly**: Check quality score. Adjust if <7 or >8.5.
- **Monthly**: Full ROI analysis. Cost per finding still good?
- **After releases**: Validate agents found issues before users reported them.
- **On budget changes**: Can increase/decrease frequency/models.
- **On product changes**: Update prompts to focus on new features.

---

Next: See **[DEPLOYMENT.md](DEPLOYMENT.md)** for running in CI/CD.