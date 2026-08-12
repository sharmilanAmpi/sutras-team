# How It Works: Detailed Flow

This document explains how the agent feedback system works step-by-step.

---

## High-Level Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                   Sutra Application                          │
│            (Frontend | Backend | Database)                   │
└──────────────┬───────────────────────────────────────────────┘
               │
        ┌──────┴───────┐
        │   Shared     │
        │ Resources    │
        ├──────────────┤
        │ Product page │
        │ Docs         │
        │ Live app     │
        └──────┬───────┘
               │
     ┌─────────┼─────────┐
     │         │         │
┌────▼────┐ ┌─▼──────┐ ┌▼──────────┐
│   L1     │ │  L2    │ │   L3      │
│  Daily   │ │ Weekly │ │ On Demand │
│          │ │        │ │           │
│ QA       │ │ QA     │ │ QA        │
│ User     │ │ Lead   │ │ Architect │
│ PM       │ │ Mktg   │ │ Security  │
│          │ │ PM     │ │           │
└────┬─────┘ └─┬──────┘ └┬──────────┘
     │         │         │
     └────┬────┴────┬────┘
          │         │
    ┌─────▼──┐   ┌──▼──────┐
    │ Reports │   │ Supabase │
    │ (JSON)  │   │ Storage  │
    └─────────┘   └──────────┘
```

---

## Execution Timeline

### **Daily (L1)**

```
┌─ 09:00 UTC ────────────────────────────────┐
│ L1-QA starts                               │
│ - Reads plan                               │
│ - Tests signup (happy path)                │
│ - Tests create topic (happy path)          │
│ - Tests search (happy path)                │
│ - Logs decisions: "Skipped edge cases,     │
│                    only testing core"      │
│ - Reports: 3 blockers, 2 good things       │
│ - Tokens: 15K, Quality: 8.5                │
│ ✅ Finishes at 09:02                      │
└────────────────────────────────────────────┘

┌─ 09:03 UTC ────────────────────────────────┐
│ L1-RealUser starts                         │
│ - Reads product page                       │
│ - Thinks: "Am I confused?"                 │
│ - Reports: Headline unclear, CTA good      │
│ - Tokens: 12K, Quality: 7.8                │
│ ✅ Finishes at 09:04                      │
└────────────────────────────────────────────┘

┌─ 09:05 UTC ────────────────────────────────┐
│ L1-PM starts                               │
│ - Reads L1-QA findings                     │
│ - Reads L1-RealUser findings               │
│ - Scores by priority                       │
│ - Reports: P0 (signup broken), P1 (UX)    │
│ - Tokens: 10K, Quality: 8.2                │
│ ✅ Finishes at 09:06                      │
└────────────────────────────────────────────┘

┌─ 09:07 UTC ────────────────────────────────┐
│ L1 Report Generated                        │
│ - Top 5 findings                           │
│ - Total: 52K tokens, $0.78, 6 min         │
│ - Quality: 8.2/10                          │
│ - Stored in Supabase                       │
│ ✅ Complete                                │
└────────────────────────────────────────────┘

┌─ 09:08 UTC ────────────────────────────────┐
│ You get notification                       │
│ - "L1 Report: Signup broken (P0)"          │
│ - Review findings                          │
│ - Fix if critical                          │
└────────────────────────────────────────────┘
```

### **Weekly (L2)** - Wednesday 14:00 UTC

```
┌─ 14:00 UTC ────────────────────────────────────┐
│ L2-QA starts                                   │
│ - Plans: "Test all features + edge cases"      │
│ - Tests 5 features (create, edit, delete, etc) │
│ - For each: happy path + 3 edge cases          │
│ - Logs decisions: "Found race condition,       │
│   logged as bug"                               │
│ - Reports: 7 findings, some serious            │
│ - Tokens: 45K, Quality: 8.6                    │
│ ✅ Finishes at 14:12                          │
└────────────────────────────────────────────────┘

┌─ 14:13 UTC ────────────────────────────────────┐
│ L2-Lead starts                                 │
│ - Reviews code quality concerns                │
│ - Checks architecture                          │
│ - Reports: 2 tech debt items, 1 scaling risk  │
│ - Tokens: 35K, Quality: 8.4                    │
│ ✅ Finishes at 14:19                          │
└────────────────────────────────────────────────┘

┌─ 14:20 UTC ────────────────────────────────────┐
│ L2-Marketing starts                            │
│ - Reviews UX flows                             │
│ - Checks messaging in-app                      │
│ - Reports: Feature names confusing, UX flow OK │
│ - Tokens: 20K, Quality: 7.8                    │
│ ✅ Finishes at 14:23                          │
└────────────────────────────────────────────────┘

┌─ 14:24 UTC ────────────────────────────────────┐
│ L2-PM starts                                   │
│ - Reads all 3 agent findings                   │
│ - Synthesizes into priorities                  │
│ - Reports: "Focus on QA findings (bugs) before │
│   tech debt. UX fix can wait."                 │
│ - Tokens: 20K, Quality: 8.3                    │
│ ✅ Finishes at 14:27                          │
└────────────────────────────────────────────────┘

┌─ 14:28 UTC ────────────────────────────────────┐
│ L2 Report Generated                            │
│ - Top 5 findings across all agents             │
│ - Total: 120K tokens, $1.80, 28 min           │
│ - Quality: 8.3/10                              │
│ - Stored in Supabase                           │
│ ✅ Complete                                    │
└────────────────────────────────────────────────┘

┌─ 14:30 UTC ────────────────────────────────────┐
│ You get summary                                │
│ - Email: "L2 Deep Dive: Top 5 findings"        │
│ - Review in team meeting (Wednesday 3pm?)      │
│ - Use for sprint planning                      │
└────────────────────────────────────────────────┘
```

### **On Demand (L3)** - Before Major Release

```
┌─ Before Launch ─────────────────────────────┐
│ You decide: "Ready to release feature X?"   │
│ Run: python run_level.py --level 3 --env production
└─────────────────────────────────────────────┘

┌─ 10:00 UTC ─────────────────────────────────────┐
│ L3-QA (Security) starts                         │
│ - Plans: "Security audit + performance test"    │
│ - OWASP testing                                 │
│ - Load testing (100 concurrent users)           │
│ - Logs: "Found XSS in topic description"        │
│ - Reports: 1 critical, 2 high security issues   │
│ - Tokens: 60K, Quality: 9.1                     │
│ ✅ Finishes at 10:20                           │
└─────────────────────────────────────────────────┘

┌─ 10:21 UTC ─────────────────────────────────────┐
│ L3-Architect starts                             │
│ - Reviews system design                         │
│ - Scalability assessment                        │
│ - Logs: "Database queries will be bottleneck    │
│   at 10K users"                                 │
│ - Reports: 2 architectural concerns             │
│ - Tokens: 50K, Quality: 8.8                     │
│ ✅ Finishes at 10:35                           │
└─────────────────────────────────────────────────┘

┌─ 10:36 UTC ─────────────────────────────────────┐
│ L3-Security starts                              │
│ - Penetration testing                           │
│ - Dependency vulnerability scan                 │
│ - Reports: 0 critical, 1 medium (update deps)   │
│ - Tokens: 40K, Quality: 8.9                     │
│ ✅ Finishes at 10:45                           │
└─────────────────────────────────────────────────┘

┌─ 10:46 UTC ─────────────────────────────────────┐
│ L3 Report Generated                             │
│ - All critical issues: 1 XSS, 2 arch, 1 dep     │
│ - Total: 150K tokens, $2.25, 46 min            │
│ - Quality: 9.0/10                               │
│ - GO/NO-GO: "NO-GO. Fix XSS before launch."    │
│ - Stored in Supabase                            │
│ ✅ Complete                                     │
└─────────────────────────────────────────────────┘

┌─ 10:47 UTC ─────────────────────────────────────┐
│ You get decision                                │
│ - "L3 Review: NO-GO. 1 security issue"          │
│ - Fix: Apply security patch                     │
│ - Run L3 again tomorrow to revalidate           │
│ - Launch next day (after revalidation)          │
└─────────────────────────────────────────────────┘
```

---

## Single Agent Execution Flow

Here's what happens when ONE agent runs:

```
START: Agent receives task
│
├─ PLANNING PHASE
│  ├─ Read resources (product page, docs, live app)
│  ├─ Understand scope (core paths? all features? security?)
│  ├─ List constraints (what NOT to test)
│  ├─ Define success criteria ("Can user signup?")
│  └─ Output: Plan JSON with estimated tokens
│
├─ EXECUTION PHASE
│  ├─ Interact with resources
│  ├─ Test flows (signup, create, etc)
│  ├─ Log decisions: [
│  │    {time: "10:05", decision: "Test X", reasoning: "...", impact: "..."},
│  │    ...
│  │  ]
│  └─ Output: Decision log
│
├─ FINDING PHASE
│  ├─ Compile findings: [
│  │    {
│  │      title: "Signup broken on Safari",
│  │      severity: "critical",
│  │      reproduction_steps: ["1. Open Safari", "2. Go to signup", ...],
│  │      impact: "Blocks iOS users",
│  │      reasoning: "Event listener not compatible with WebKit"
│  │    },
│  │    ...
│  │  ]
│  └─ Output: Findings JSON
│
├─ QUALITY ASSESSMENT
│  ├─ Rate self (0-10): "Did I do real work?"
│  ├─ Feedback: "Found 3 real blockers with steps, not vague"
│  ├─ Cost: tokens_used × model_rate
│  └─ Output: Quality score + feedback + cost
│
└─ END: Return all outputs to aggregator
   Outputs:
   ├─ Planning JSON
   ├─ Execution log JSON
   ├─ Findings JSON (array)
   ├─ Quality score (0-10)
   ├─ Tokens used
   └─ Execution time
```

---

## Per-Level Report Generation

After all agents in a level complete:

```
START: Collect all agent outputs
│
├─ AGGREGATE PHASE
│  ├─ Combine all findings from all agents
│  ├─ Count: Total findings discovered
│  ├─ Sum tokens: Across all agents
│  ├─ Avg quality: All agent scores
│  └─ Tracking: By severity, by agent, by category
│
├─ RANKING PHASE
│  ├─ Score each finding:
│  │  impact_score = severity × (1 + business_impact)
│  ├─ Sort by impact_score
│  └─ Select top N (configurable, default 5)
│
├─ SYNTHESIS PHASE
│  ├─ Group findings by theme
│  ├─ Identify blockers vs. nice-to-have
│  ├─ Recommend focus areas
│  └─ Suggest next steps (for dev team)
│
├─ METRICS PHASE
│  ├─ Calculate cost per finding
│  ├─ Calculate quality trend
│  ├─ Calculate efficiency (findings/token)
│  └─ Compare to previous runs
│
├─ RECOMMENDATIONS PHASE
│  ├─ Should we keep this frequency?
│  ├─ Should we switch models?
│  ├─ Should we adjust scope?
│  └─ Next run configuration
│
└─ END: Output per-level report JSON
   ├─ Top N findings
   ├─ Metrics (tokens, cost, quality)
   ├─ Recommendations
   └─ Full report data
```

---

## Resource Usage

### **QA Agent Resources**

```
PLANNING:
├─ Reads product page
├─ Reads docs
└─ Creates plan based on scope

EXECUTION (L1):
├─ Uses live app (test account)
└─ Tests core paths only

EXECUTION (L2):
├─ Uses live app (test account)
├─ Uses docs (feature reference)
└─ Tests all features + edge cases

EXECUTION (L3):
├─ Uses live app (test account)
├─ Uses docs (security checklist)
├─ Uses live monitoring (if available)
└─ Tests security + performance + comprehensive
```

### **Real User Resources**

```
PLANNING:
├─ Reads product page
└─ Mentally preps: "I'm a new user"

EXECUTION:
├─ Uses ONLY product page (no live app)
├─ Tests: "Can I understand this?"
├─ Tests: "Can I find how to get started?"
└─ Tests: "Is onboarding clear?"

Output:
├─ UX friction findings
├─ Messaging clarity issues
└─ Onboarding feedback
```

### **Lead/Architect Resources**

```
PLANNING:
├─ Reads docs
├─ Reviews product roadmap (if available)
└─ Prepares architecture checklist

EXECUTION:
├─ Reviews code (through provided access)
├─ Analyzes design patterns
├─ Assesses scalability
└─ Checks long-term sustainability

Output:
├─ Architecture concerns
├─ Code quality feedback
├─ Technical debt identification
├─ Scalability assessment
```

---

## Environment-Specific Configuration

```yaml
# config/environments.yml

local:
  l1:
    enabled: true
    schedule: "manual"  # Run when testing
    model: "haiku"
  
  l3:
    enabled: true
    schedule: "manual"  # Run before you push
    model: "haiku"  # cheaper for local testing
  
  urls:
    product_page: "http://localhost:3000"
    docs: "http://localhost:8000"
    app: "http://localhost:5173"
  
  credentials:
    qa_test_email: "qa@localhost"
    qa_test_password: "${LOCAL_QA_PASSWORD}"

staging:
  l1:
    enabled: true
    schedule: "0 9 * * *"  # Daily 9am
    model: "haiku"
  
  l2:
    enabled: true
    schedule: "0 14 * * 3"  # Weekly Wed 2pm
    model: "sonnet"
  
  l3:
    enabled: true
    schedule: "manual"
    model: "sonnet"
  
  urls:
    product_page: "https://staging.sutras.dev"
    docs: "https://staging-docs.sutras.dev"
    app: "https://staging-app.sutras.dev"

production:
  l1:
    enabled: true
    schedule: "0 9 * * *"  # Daily 9am
    model: "haiku"
  
  l2:
    enabled: true
    schedule: "0 14 * * 3"  # Weekly Wed 2pm
    model: "sonnet"
  
  l3:
    enabled: false  # Manual only before releases
    schedule: null
    model: "opus"
  
  urls:
    product_page: "https://sutras.dev"
    docs: "https://docs.sutras.dev"
    app: "https://app.sutras.dev"
```

---

## How Agents Make Decisions

### **QA Agent Decision Example**

```
Agent thinks:
│
├─ "I'm supposed to test all features in L2"
├─ "I have 45 minutes"
├─ "There are 8 major features"
├─ "That's ~5 min per feature"
├─ "Not enough time for deep testing"
│
├─ DECISION: "Prioritize by complexity"
│  ├─ Test complex features first (harder to test)
│  ├─ Simpler features get less depth
│  ├─ Skip non-essential features if time runs out
│
├─ DECISION: "Edge cases first"
│  ├─ "Happy path is probably tested by E2E"
│  ├─ "Focus on edge cases E2E misses"
│  ├─ "Look for loopholes (can do X but not Y)"
│
└─ DECISION LOG: [
     {
       time: "10:05",
       decision: "Test edit flow first",
       reasoning: "Most complex. If broken, others might be too.",
       impact: "Found 2 blockers immediately"
     },
     {
       time: "10:10",
       decision: "Skip styling tests",
       reasoning: "Not a QA job, that's design review",
       impact: "Saves 5 minutes for core functionality"
     }
   ]
```

---

## Data Flow Through System

```
Agent Execution
  │
  ├─ Planning JSON
  │  └─ {agent, plan, scope, success_criteria, estimated_tokens}
  │
  ├─ Execution Log JSON
  │  └─ {decisions: [{time, decision, reasoning, impact}, ...]}
  │
  ├─ Findings JSON
  │  └─ {findings: [{id, title, severity, reproduction_steps, ...}, ...]}
  │
  ├─ Quality JSON
  │  └─ {quality_score, quality_feedback, tokens_used, cost_usd, time_minutes}
  │
  └─ Complete Agent Output
     │
     └─ Aggregator (per-level)
        │
        ├─ Combine all agents
        ├─ Rank findings
        ├─ Calculate metrics
        ├─ Generate recommendations
        │
        └─ Per-Level Report JSON
           │
           ├─ Top N findings
           ├─ Total metrics (tokens, cost, quality)
           ├─ Recommendations
           │
           └─ Store in Supabase
              │
              └─ Dashboard Aggregator (weekly)
                 │
                 ├─ Combine L1, L2, L3
                 ├─ Calculate trends
                 ├─ Show ROI
                 │
                 └─ Dashboard Report JSON
                    │
                    └─ Summary → You review
```

---

## Feedback Loop

```
Initial Run
  │
  └─ Review findings
     │
     ├─ "These are good, keep running"
     └─ OR "These are low quality, adjust"
        │
        └─ Modify configuration
           ├─ Change frequency (daily → 3x/week)
           ├─ Change model (haiku → sonnet)
           ├─ Change scope (core paths → all features)
           └─ Change prompts (more specific)
           │
           └─ Rerun
              │
              └─ Measure quality improvement
                 │
                 └─ Keep improvements that work
```

---

## Error Handling

```
If Agent Fails:
├─ Timeout: Agent takes > estimated_time
│  └─ Log warning, return partial results
├─ No findings: Agent doesn't find anything
│  └─ OK (app might be stable)
├─ Hallucination: Agent finds fake issues
│  └─ Human review catches this (quality score drops)
└─ Resource unavailable: Can't access app
   └─ Retry or manually investigate

If Level Fails:
├─ One agent fails: Others continue
├─ All agents fail: Manual retry
└─ Repeated failures: Check config, alert team

If System Fails:
├─ No findings for 3 days: Check agent config
├─ Quality score 0 for 2 runs: Rebuild prompts
├─ Costs skyrocket: Check token usage, reduce scope
└─ False positives increasing: Tighten quality criteria
```

---

Next: Read **[OUTPUTS.md](OUTPUTS.md)** to see what actual reports look like.