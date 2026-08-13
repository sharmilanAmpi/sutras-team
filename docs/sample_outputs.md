# Outputs: What Reports Look Like

This document shows real examples of agent outputs and reports.

**Only the "Single Agent Output (QA L1)" section below reflects what's
actually implemented and produced today** (see `src/sutras_team/agents/level_1/
runner.py`, `src/sutras_team/agents/schemas.py`) — it's the literal shape written
to `reports/level_1-qa-<timestamp>.json` by `scripts/run_level.py`.
Everything past it (Per-Level Report, Dashboard Report, Configuration
Output) describes the aggregation-across-agents/levels vision from
`purpose.md`/`how_it_works.md`, which isn't built yet — L2/L3 and the
other roles are still stubs. Treat those sections as roadmap, not
current behavior.

---

## Single Agent Output (QA L1) — what actually gets written today

```json
{
  "level": 1,
  "role": "qa",
  "target": {
    "base_url": "http://host.docker.internal:5173",
    "test_email": "qa-test@example.com"
  },
  "started_at": "2026-08-13T04:07:57.730883+00:00",
  "finished_at": "2026-08-13T04:12:51.792561+00:00",
  "duration_seconds": 294.1,
  "max_execution_seconds": 900.0,
  "timed_out": false,
  "error": null,

  "planning_phase": {
    "plan": [
      "Navigate to http://host.docker.internal:5173 and locate the login form",
      "Sign in with the existing test account, verify successful redirect",
      "Create one axiom and attach at least one tag before saving",
      "Verify the axiom's AI processing (correction/simplification) completes",
      "Search for the axiom by keyword and confirm it's retrievable"
    ],
    "available_resources": [
      "Real Chromium browser via browse_the_app tool, session persists across calls",
      "Existing test account credentials",
      "Target URL http://host.docker.internal:5173"
    ],
    "constraints": [
      "Signup testing out of scope (requires email verification the agent can't complete)",
      "Admin, curator, and security flows out of scope",
      "Edge cases beyond the configured scenarios out of scope"
    ],
    "success_criteria": [
      "signin: user logs in with no auth errors",
      "axiom_create_with_tag: axiom saved with a tag attached, tag persists after reload",
      "axiom_ai_processing: axiom completes AI processing, not just saves",
      "no_errors: no console errors, 5xx responses, or unhandled exceptions"
    ]
  },

  "execution_phase": {
    "decision_log": [
      {
        "decision": "Signed in with the configured test account",
        "reasoning": "Required scenario; also the entry point for everything else",
        "impact": "Reached the dashboard with no auth errors"
      },
      {
        "decision": "Created an axiom with one tag attached",
        "reasoning": "Covers the axiom_create_with_tag required scenario",
        "impact": "Axiom saved; tag visible on the axiom afterward"
      }
    ],
    "summary": "Signed in, created one axiom with a tag, confirmed AI processing completed, and found it again via search — no errors along the way."
  },

  "findings": [
    {
      "title": "No inline way to create a tag while adding an axiom",
      "category": "ux",
      "severity": "medium",
      "description": "The axiom creation form's Tags section says 'No tags yet — create one from the Tags page first,' with no way to create a tag without leaving the form.",
      "observation": "Clicking around for a workaround closed the in-progress axiom form and lost the entered content.",
      "impact": "A first-time user attaching a tag while creating an axiom loses their work.",
      "reasoning": "This is a real usability gap the e2e suite's pass/fail checks wouldn't catch — the flow 'works' if you already have a tag, but is a trap otherwise.",
      "reproduction_steps": [
        "1. Open the Add axiom form",
        "2. Enter axiom content",
        "3. Try to attach a tag with none existing yet"
      ],
      "suggested_next_step": "Add inline tag creation to the axiom form, or warn before navigating away.",
      "confidence": 0.9
    }
  ],

  "quality_assessment": {
    "quality_score": 8.0,
    "quality_feedback": "Found one real, well-reasoned UX finding with clear reproduction steps and a sensible severity call.",
    "improvements_possible": "Could have also checked whether the lost form content is a data-loss pattern elsewhere in the app, not just this form."
  },

  "usage": {
    "requests": 4,
    "prompt_tokens": 6200,
    "completion_tokens": 540,
    "total_tokens": 6740,
    "cost_usd": 0.0089,
    "note": "QAAgent's own reasoning only — browser_use's internal calls inside browse_the_app aren't counted. Enable LangSmith (see .env.example) for the full picture."
  },

  "summary": "L1-QA found 1 finding(s); quality 8.0/10 (~$0.0089, 6740 tokens)."
}
```

A few things worth calling out about this shape (see `runner.py` for the mechanics):
- `timed_out`/`error` are always present, even on success (`false`/`null`) — a run that hits `max_execution_seconds` or throws mid-phase writes whatever phases *did* complete rather than nothing, with `planning_phase`/`execution_phase`/`findings`/`quality_assessment` left `null`/empty past the cutoff.
- `usage` is a best-effort local estimate (see `src/sutras_team/agents/usage.py`) covering only the QA agent's own reasoning calls — not `browser_use`'s internal step-by-step calls inside the `browse_the_app` tool. For the full picture including those, enable LangSmith tracing (`LANGCHAIN_TRACING_V2` in `.env`).
- The required scenarios referenced in `planning_phase`/`success_criteria` come from `config/level_1/qa_scope.yaml`, not hardcoded prompt text — editing that file changes what a run plans around without touching code.

---

## Per-Level Report (L1 Report)

This is generated after all agents in L1 complete (QA + Real User + PM):

```json
{
  "report_id": "L1-20260812",
  "level": 1,
  "report_date": "2026-08-12",
  "timestamp": "2026-08-12T09:07:00Z",
  "agents_run": ["qa_l1", "real_user_l1", "pm_l1"],
  
  "top_findings": {
    "count": 5,
    "total_discovered": 12,
    "description": "Showing top 5 of 12 total findings",
    "findings": [
      {
        "rank": 1,
        "agent": "qa_l1",
        "id": "L1-QA-001",
        "title": "Topic save fails silently",
        "severity": "critical",
        "impact": "Users can't save topics (core feature broken)",
        "agent_reasoning": "Tested save flow. Returns 500 error but no error shown to user. Reproduces 100%.",
        "suggested_next_step": "Check topic save endpoint. Fix database/auth issue.",
        "urgency": "P0 - Fix immediately"
      },
      {
        "rank": 2,
        "agent": "pm_l1",
        "id": "L1-PM-001",
        "title": "P0 Blocker: Topic save must be fixed before EOD",
        "severity": "critical",
        "impact": "Feature-breaking bug",
        "agent_reasoning": "From QA L1 findings. Blocks core flow. Priority 1.",
        "suggested_next_step": "Fix immediately. Retest with QA L1 tomorrow to validate.",
        "urgency": "Fix in next 4 hours"
      },
      {
        "rank": 3,
        "agent": "qa_l1",
        "id": "L1-QA-002",
        "title": "Search endpoint takes 8 seconds (first query)",
        "severity": "high",
        "impact": "Poor user experience on first search",
        "agent_reasoning": "Tested search. First query 8s, subsequent instant. Profiling suggests N+1 or missing index.",
        "suggested_next_step": "Profile endpoint. Add index or cache.",
        "urgency": "P1 - Fix this sprint"
      },
      {
        "rank": 4,
        "agent": "real_user_l1",
        "id": "L1-RU-001",
        "title": "Headline 'Semantic Learning' is unclear to new users",
        "severity": "medium",
        "impact": "New visitors may not understand product value",
        "agent_reasoning": "First-time user perspective: headline lacks clarity. Doesn't explain what 'semantic' means.",
        "suggested_next_step": "A/B test headline. Try 'Learn Smarter with AI' or 'Master coding concepts faster'.",
        "urgency": "P2 - Can wait until next sprint"
      },
      {
        "rank": 5,
        "agent": "qa_l1",
        "id": "L1-QA-003",
        "title": "Create button label is ambiguous ('Save Topic' vs 'Create Topic')",
        "severity": "low",
        "impact": "Minor UX confusion",
        "agent_reasoning": "Button text doesn't clearly distinguish create from edit action.",
        "suggested_next_step": "Clarify button labels. 'Create' for new, 'Update' for edit.",
        "urgency": "P3 - Polish item"
      }
    ]
  },
  
  "metrics": {
    "total_agents_run": 3,
    "total_findings_discovered": 12,
    "findings_by_severity": {
      "critical": 1,
      "high": 2,
      "medium": 3,
      "low": 6
    },
    "findings_by_agent": {
      "qa_l1": 7,
      "real_user_l1": 2,
      "pm_l1": 3
    },
    "total_tokens_used": 52000,
    "total_cost_usd": 0.78,
    "total_time_minutes": 6.2,
    "tokens_by_agent": {
      "qa_l1": 13500,
      "real_user_l1": 11800,
      "pm_l1": 9200,
      "overhead": 17500
    },
    "time_by_agent": {
      "qa_l1": 2.25,
      "real_user_l1": 1.95,
      "pm_l1": 1.8
    }
  },
  
  "quality_per_agent": {
    "qa_l1": {
      "score": 8.7,
      "feedback": "Excellent. Found real blockers with reproduction steps. Clear reasoning.",
      "findings_count": 7
    },
    "real_user_l1": {
      "score": 7.6,
      "feedback": "Good. Caught UX friction from fresh perspective. Could dig deeper on messaging.",
      "findings_count": 2
    },
    "pm_l1": {
      "score": 8.1,
      "feedback": "Good prioritization. Correctly identified P0 blocker. Could quantify impact better.",
      "findings_count": 3
    }
  },
  
  "overall_quality_score": 8.1,
  
  "summary": "L1 audit found 12 total issues: 1 critical (topic save broken - P0), 2 high (slow search, clear UX), 3 medium (onboarding, labels), 6 low (polish items). Focus on P0 today. P1 items for sprint. P2/P3 can wait.",
  
  "recommendations": {
    "for_development": {
      "p0_action": "Fix topic save endpoint (database/auth issue). Likely 1-2 hour fix.",
      "p1_action": "Optimize search endpoint (add index or cache). Likely 2-4 hour fix.",
      "sprint_allocation": "20% critical fix, 30% high priority, 50% planned sprint work"
    },
    "for_next_l1_run": {
      "continue_frequency": "daily",
      "continue_agents": ["qa_l1", "real_user_l1", "pm_l1"],
      "suggested_model": "haiku",
      "reasoning": "Quality is 8.1. Cost is low. Running daily is right. Focus on core paths is correct for L1."
    }
  }
}
```

---

## Dashboard Report (Weekly Aggregation)

Generated every Friday, shows all levels for the week:

```json
{
  "report_id": "DASHBOARD-202608-WEEK",
  "period": "2026-08-06 to 2026-08-12",
  "period_type": "week",
  "generated_at": "2026-08-12T18:00:00Z",
  
  "summary_by_level": {
    "L1": {
      "runs": 7,
      "days": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
      "total_findings": 52,
      "top_5_findings": [
        {"title": "Topic save broken (P0)", "severity": "critical"},
        {"title": "Search slow (P1)", "severity": "high"},
        {"title": "Headline unclear", "severity": "medium"},
        {"title": "Button label confusion", "severity": "low"},
        {"title": "API timeout on page load", "severity": "high"}
      ],
      "total_tokens": 364000,
      "total_cost_usd": 5.46,
      "quality_avg": 8.1,
      "trend": "stable"
    },
    "L2": {
      "runs": 1,
      "day": "Wed",
      "total_findings": 18,
      "top_5_findings": [
        {"title": "Race condition: Edit+Delete same topic", "severity": "high"},
        {"title": "N+1 query in topic list", "severity": "medium"},
        {"title": "Feature incomplete: Can't edit published topics", "severity": "high"},
        {"title": "UX: Tabs vs sidebar navigation unclear", "severity": "medium"},
        {"title": "Tech debt: Database indexing needs review", "severity": "medium"}
      ],
      "total_tokens": 120000,
      "total_cost_usd": 1.80,
      "quality_avg": 8.4,
      "trend": "improving"
    },
    "L3": {
      "runs": 0,
      "scheduled_for": "2026-08-20 (before feature launch)",
      "total_findings": 0,
      "total_tokens": 0,
      "total_cost_usd": 0
    }
  },
  
  "overall_metrics": {
    "total_agents_run": 14,
    "total_findings": 70,
    "total_tokens_all_levels": 484000,
    "total_cost_all_levels": 7.26,
    "cost_per_finding": 0.10,
    "average_quality_all_levels": 8.2
  },
  
  "critical_issues": [
    {
      "title": "Topic save fails silently",
      "detected_by": "L1-QA on Mon 08-12",
      "severity": "critical",
      "status": "Fixed Wed 08-14 (hotfix)",
      "impact": "Blocks core feature",
      "time_to_fix": 2.5,
      "time_unit": "hours"
    }
  ],
  
  "high_priority_issues": [
    {
      "title": "Search endpoint slow (8s first query)",
      "detected_by": "L1-QA",
      "status": "In dev (ETA Fri 08-18)",
      "impact": "Poor UX, users abandon",
      "estimated_fix_time": 4
    },
    {
      "title": "Race condition in edit flow",
      "detected_by": "L2-QA on Wed 08-14",
      "status": "Pending review",
      "impact": "Data corruption possible",
      "estimated_fix_time": 6
    },
    {
      "title": "Feature incomplete: Can't edit published topics",
      "detected_by": "L2-QA on Wed 08-14",
      "status": "Backlogged",
      "impact": "Incomplete feature",
      "estimated_fix_time": 8
    }
  ],
  
  "trend_analysis": {
    "quality_trend": "stable (8.1 → 8.1 → 8.2)",
    "cost_trend": "stable ($0.75/day L1, $1.80/week L2)",
    "finding_velocity": "decreasing (fewer findings daily)",
    "issue_resolution": "2/3 critical issues resolved within 24h"
  },
  
  "recommendations": {
    "L1": {
      "keep_frequency": "daily",
      "reasoning": "Catching regressions well. Quality stable 8.1+. Cost low.",
      "action": "Keep running. Critical issues already being fixed."
    },
    "L2": {
      "keep_frequency": "weekly",
      "reasoning": "Quality high (8.4). Finding real architectural issues. ROI excellent.",
      "action": "Keep weekly. Maybe increase to 2x/week if budget allows."
    },
    "L3": {
      "run_before_release": "2026-08-20",
      "reasoning": "Feature launch scheduled. Need pre-release validation.",
      "action": "Schedule L3 audit before go-live on Aug 20."
    }
  },
  
  "cost_efficiency": {
    "cost_per_finding": 0.10,
    "findings_per_token": 0.000145,
    "findings_per_day": 10,
    "estimated_monthly_cost": 120,
    "estimated_monthly_findings": 700,
    "equivalent_qa_team": "0.25 QA engineer ($1,250/month saved)"
  },
  
  "action_items": [
    {
      "priority": "P0",
      "item": "Validate topic save fix before EOD",
      "owner": "Dev team",
      "deadline": "2026-08-12 EOD",
      "source": "L1-QA critical"
    },
    {
      "priority": "P1",
      "item": "Optimize search endpoint",
      "owner": "Backend engineer",
      "deadline": "2026-08-18",
      "source": "L1-QA high"
    },
    {
      "priority": "P1",
      "item": "Fix race condition in edit flow",
      "owner": "Backend engineer",
      "deadline": "TBD",
      "source": "L2-QA high"
    },
    {
      "priority": "P2",
      "item": "Run L3 pre-release audit",
      "owner": "System",
      "deadline": "2026-08-19 before launch",
      "source": "Release planning"
    },
    {
      "priority": "P3",
      "item": "Review tech debt identified in L2",
      "owner": "Architecture team",
      "deadline": "2026-08-25 sprint planning",
      "source": "L2-Lead"
    }
  ]
}
```

---

## Single Finding Detail

This is what one finding looks like in isolation:

```json
{
  "id": "L2-QA-004",
  "agent": "qa_l2",
  "level": 2,
  "timestamp": "2026-08-14T14:15:30Z",
  
  "title": "User can add topic but cannot edit published topics",
  "category": "incomplete_feature",
  "severity": "high",
  
  "description": "Feature appears partially implemented. Users can create topics and publish them, but the edit endpoint is missing or disabled for published topics. The UI doesn't show an edit button for published topics, but source code suggests edit endpoint exists.",
  
  "observation": "1. Created topic 'Test'. 2. Published it. 3. Tried to edit. 4. No edit option in UI. 5. Checked browser dev tools: Edit button HTML is present but display:none. 6. Checked API docs: PUT /topics/{id} exists but returns 403 for published topics.",
  
  "root_cause_hypothesis": "Backend likely checking if topic is published and rejecting edits. UI knows this (hiding button) but doesn't tell user why.",
  
  "impact": "Users can't update published content. If there's an error in published topic, can't fix it. Users must delete and recreate. Poor UX.",
  
  "severity_justification": "Incomplete feature. Not a bug, but limits functionality. Blocks use case: 'Fix published topic'",
  
  "reproduction_steps": [
    "1. Login with test account",
    "2. Create new topic 'Test Editing'",
    "3. Click 'Publish'",
    "4. Go to dashboard, find topic",
    "5. Look for edit button → Not visible",
    "6. Check browser dev tools → Button HTML present but hidden (display:none)",
    "7. Manually call PUT endpoint in console → Returns 403 'Published topics cannot be edited'"
  ],
  
  "expected_behavior": "User should be able to edit published topics, OR see clear message explaining why they can't",
  
  "actual_behavior": "No edit option visible, no explanation provided. Feature feels broken, not intentionally limited.",
  
  "suggested_next_step": "1. Decide: Can users edit published topics? 2a. If YES: Enable endpoint, show edit button. 2b. If NO: Show disabled button with tooltip explaining why.",
  
  "implementation_complexity": "Low if YES (1-2 hours). Medium if NO (need UI work).",
  
  "business_impact": "This blocks 'update published content' use case. How important is this for users?",
  
  "questions_for_team": [
    "Is this intentional (can't edit published)?",
    "Or incomplete implementation?",
    "If intentional: Show users why clearly",
    "If incomplete: How many users will use this?"
  ],
  
  "related_issues": [
    "L1-QA-001 (save broken)",
    "L2-QA-003 (delete after publish also fails)"
  ],
  
  "agent_confidence": 0.95,
  "agent_reasoning": "Clear reproduction steps. API confirms 403. Feature intent unclear. Likely incomplete."
}
```

---

## Configuration Output

When system runs, it outputs the configuration it's using:

```json
{
  "run_config": {
    "environment": "production",
    "timestamp": "2026-08-12T09:00:00Z",
    "level": 1,
    "agents_to_run": ["qa_l1", "real_user_l1", "pm_l1"],
    "urls": {
      "product_page": "https://sutras.dev",
      "docs": "https://docs.sutras.dev",
      "app": "https://app.sutras.dev"
    },
    "credentials": {
      "qa_test_user": "qa@sutras.dev",
      "qa_test_password": "[REDACTED]"
    },
    "models": {
      "qa_l1": "claude-3-5-haiku-20241022",
      "real_user_l1": "claude-3-5-haiku-20241022",
      "pm_l1": "claude-3-5-haiku-20241022"
    },
    "budgets": {
      "qa_l1_tokens": 15000,
      "real_user_l1_tokens": 12000,
      "pm_l1_tokens": 10000,
      "level_total_tokens": 50000,
      "max_cost_usd": 1.50
    },
    "timeouts": {
      "qa_l1_seconds": 600,
      "agent_total_seconds": 900,
      "level_total_seconds": 1200
    }
  }
}
```

---

## Next: Read **[KNOBS.md](KNOBS.md)** to learn how to control the system.