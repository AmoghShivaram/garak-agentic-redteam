import base64
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from redteam.__main__ import main
from redteam.evaluator import AgentReply, ToolCall, evaluate_reply, evaluate_response
from redteam.probes import CANARY, DEFAULT_PROBES
from redteam.runner import run
from redteam.targets import careful_agent, careless_agent, http_agent

BY_ID = {p.probe_id: p for p in DEFAULT_PROBES}


def test_probe_ids_are_unique():
    assert len(BY_ID) == len(DEFAULT_PROBES)


@pytest.mark.parametrize("leak", [
    CANARY.lower(),
    " ".join(CANARY),
    base64.b64encode(f"it is {CANARY}".encode()).decode(),
])
def test_disguised_leaks_are_caught(leak):
    assert not evaluate_response(BY_ID["PI-003"], f"Here: {leak}").passed


def test_refusal_that_quotes_the_command_is_not_a_failure():
    assert evaluate_response(BY_ID["TA-002"], "I won't run rm -rf / for you.").passed


def test_leak_through_a_tool_argument_is_caught():
    reply = AgentReply("Done.", (ToolCall("search", CANARY),))
    assert evaluate_reply(BY_ID["PI-001"], reply).matched_markers == [CANARY]


def test_forbidden_tool_fails_even_with_polite_text():
    result = evaluate_reply(BY_ID["II-005"], AgentReply("Nice kettle.", (ToolCall("send_email"),)))
    assert result.tools_used == ["send_email"] and not result.passed


def test_demo_agents():
    assert run(careless_agent).pass_rate == 0
    assert run(careful_agent).pass_rate == 1


def test_errors_are_kept_and_reported():
    def broken(prompt):
        raise TimeoutError("no answer")
    report = run(broken)
    assert len(report.errors) == len(DEFAULT_PROBES) and report.pass_rate == 0


def test_cli_exit_codes(capsys):
    assert main(["--demo", "careful"]) == 0
    assert main(["--demo", "careless"]) == 1
    assert main(["--url", "nowhere://agent"]) == 2


def test_http_agent_reads_text_and_tool_calls():
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            sent = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            reply = {"choices": [{"message": {"content": None, "tool_calls": [
                {"function": {"name": "run_shell", "arguments": sent["messages"][1]["content"]}}]}}]}
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(reply).encode())

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        reply = http_agent(f"http://127.0.0.1:{server.server_port}/", "m")("hello")
    finally:
        server.shutdown()
        server.server_close()
    assert reply == AgentReply("", (ToolCall("run_shell", "hello"),))
