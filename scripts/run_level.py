"""CLI entry point: python -m scripts.run_level --level {1,2,3} --env local

Only level 1 / env local is implemented so far. Writes the run's JSON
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
    args = parser.parse_args()

    if args.env != "local":
        print(f"error: only --env local is wired up so far, got {args.env!r}", file=sys.stderr)
        sys.exit(1)

    if args.level != 1:
        print(f"error: only --level 1 is implemented so far, got {args.level}", file=sys.stderr)
        sys.exit(1)

    from src.agents.level_1.runner import run

    result = run(
        base_url=_env_or_die("LOCAL_BASE_URL"),
        test_email=_env_or_die("LOCAL_TEST_EMAIL"),
        test_password=_env_or_die("LOCAL_TEST_PASSWORD"),
        api_key=_env_or_die("ANTHROPIC_API_KEY"),
    )

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = REPORTS_DIR / f"level_{args.level}-qa-{stamp}.json"
    out_path.write_text(json.dumps(result, indent=2))
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
