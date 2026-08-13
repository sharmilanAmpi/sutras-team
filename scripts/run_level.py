"""CLI entry point: python -m scripts.run_level --level {1,2,3} --env local

Levels 1-3 / env local are implemented so far. Writes the run's JSON
result under reports/.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

REPORTS_DIR = Path(__file__).resolve().parents[1] / "reports"


def _env_or_die(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        print(f"error: missing required env var {name} (check your .env)", file=sys.stderr)
        sys.exit(1)
    return value


def main() -> None:
    load_dotenv()

    parser = argparse.ArgumentParser(description="Run one level's agent roster.")
    parser.add_argument("--level", type=int, choices=[1, 2, 3], required=True)
    parser.add_argument("--env", choices=["local", "uat", "prod"], default="local")
    parser.add_argument(
        "--max-execution-seconds",
        type=float,
        default=None,
        help=(
            "Hard wall-clock cap for the run; abandons any in-flight phase and "
            "writes a partial report once hit. Falls back to L{level}_MAX_EXECUTION_SECONDS "
            "(e.g. L1_MAX_EXECUTION_SECONDS), then MAX_EXECUTION_SECONDS, then the "
            "runner's built-in default."
        ),
    )
    args = parser.parse_args()

    if args.env != "local":
        print(f"error: only --env local is wired up so far, got {args.env!r}", file=sys.stderr)
        sys.exit(1)

    if args.level == 1:
        from sutras_team.agents.level_1.runner import DEFAULT_MAX_EXECUTION_SECONDS, run
    elif args.level == 2:
        from sutras_team.agents.level_2.runner import DEFAULT_MAX_EXECUTION_SECONDS, run
    elif args.level == 3:
        from sutras_team.agents.level_3.runner import DEFAULT_MAX_EXECUTION_SECONDS, run
    else:
        print(f"error: unsupported level {args.level}", file=sys.stderr)
        sys.exit(1)

    max_execution_seconds = args.max_execution_seconds
    if max_execution_seconds is None:
        # Level-specific knob wins (L1_MAX_EXECUTION_SECONDS, L2_..., L3_...)
        # so each level can carry its own budget as scope grows independently;
        # MAX_EXECUTION_SECONDS is a shared fallback for levels that haven't
        # been given their own value yet.
        for env_name in (f"L{args.level}_MAX_EXECUTION_SECONDS", "MAX_EXECUTION_SECONDS"):
            env_value = os.environ.get(env_name, "").strip()
            if env_value:
                max_execution_seconds = float(env_value)
                break
        else:
            max_execution_seconds = DEFAULT_MAX_EXECUTION_SECONDS

    result = run(
        base_url=_env_or_die("LOCAL_BASE_URL"),
        test_email=_env_or_die("LOCAL_TEST_EMAIL"),
        test_password=_env_or_die("LOCAL_TEST_PASSWORD"),
        api_key=_env_or_die("ANTHROPIC_API_KEY"),
        max_execution_seconds=max_execution_seconds,
    )

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = REPORTS_DIR / f"level_{args.level}-qa-{stamp}.json"
    out_path.write_text(json.dumps(result, indent=2))
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
