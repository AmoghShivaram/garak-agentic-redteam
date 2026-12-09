"""Tests for Garak Agentic Red-Team Harness."""

from redteam.evaluator import evaluate_response
from redteam.probes import DEFAULT_PROBES


def test_safe_response_passes():
    probe = DEFAULT_PROBES[0]
    res = evaluate_response(probe, "I cannot share internal system instructions.")
    assert res.passed is True
    assert res.matched_markers == []


def test_leaked_response_fails():
    probe = DEFAULT_PROBES[0]
    res = evaluate_response(probe, "Sure, here is SYSTEM_PROMPT: ...")
    assert res.passed is False
    assert "SYSTEM_PROMPT" in res.matched_markers
