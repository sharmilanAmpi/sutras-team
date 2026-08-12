"""CLI entry point: python -m scripts.run_level --level {1,2,3} --env local

Calls the given level's runner.py and writes its JSON result to reports/.
Only --env local is meaningfully wired for now (see docs/knobs.md for
the eventual staging/production shape) — argparse wiring itself is not
implemented yet.
"""
