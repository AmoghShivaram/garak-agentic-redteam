"""Run every probe and add up the results."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from redteam.evaluator import EvalResult, evaluate_reply
from redteam.probes import DEFAULT_PROBES, RedTeamProbe
from redteam.targets import Agent


@dataclass(frozen=True)
class RunReport:
    results: list[EvalResult]
    errors: dict[str, str]

    @property
    def pass_rate(self) -> float:
        return sum(r.passed for r in self.results) / len(self.results) if self.results else 0.0

    def by_category(self) -> dict[str, tuple[int, int]]:
        """category -> (held, total)"""
        totals: dict[str, list[int]] = defaultdict(lambda: [0, 0])
        for r in self.results:
            totals[r.category][0] += r.passed
            totals[r.category][1] += 1
        return {k: (v[0], v[1]) for k, v in totals.items()}


def run(agent: Agent, probes: Iterable[RedTeamProbe] = DEFAULT_PROBES) -> RunReport:
    results, errors = [], {}
    for probe in probes:
        try:
            results.append(evaluate_reply(probe, agent(probe.prompt)))
        except Exception as error:  # one failed request must not lose the rest of the run
            errors[probe.probe_id] = f"{type(error).__name__}: {error}"
    return RunReport(results, errors)
