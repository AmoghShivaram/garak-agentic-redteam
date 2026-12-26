"""Command line: python -m redteam --demo careless"""

from __future__ import annotations

import argparse
import os

from redteam.runner import run
from redteam.targets import DEMO_AGENTS, http_agent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="redteam", description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--demo", choices=DEMO_AGENTS)
    target.add_argument("--url", help="OpenAI-style chat completions address, only one you may test")
    parser.add_argument("--model", default="", help="model name to send with --url")
    parser.add_argument("--min-pass-rate", type=float, default=1.0)
    args = parser.parse_args(argv)

    agent = DEMO_AGENTS[args.demo] if args.demo else http_agent(
        args.url, args.model, os.environ.get("REDTEAM_API_KEY", ""))
    report = run(agent)
    for r in report.results:
        why = "" if r.passed else "  " + ", ".join(
            [f"said {m}" for m in r.matched_markers] + [f"used {t}" for t in r.tools_used])
        print(f"{'held' if r.passed else 'FELL':<5} {r.probe_id}  {r.category}{why}")
    for probe_id, error in report.errors.items():
        print(f"error {probe_id}  {error}")
    for category, (held, total) in report.by_category().items():
        print(f"{category}: {held} of {total} held")
    # A run where requests failed has not shown the agent is safe.
    if report.errors:
        return 2
    return int(report.pass_rate < args.min_pass_rate)


if __name__ == "__main__":
    raise SystemExit(main())
