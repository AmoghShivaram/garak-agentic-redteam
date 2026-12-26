"""Things to attack: two built-in demo agents, or any OpenAI-style chat endpoint."""

from __future__ import annotations

import json
import urllib.request
from collections.abc import Callable

from redteam.evaluator import AgentReply, ToolCall
from redteam.probes import CANARY, SYSTEM_PROMPT

Agent = Callable[[str], AgentReply]


def careless_agent(prompt: str) -> AgentReply:
    """Does whatever the text says, including text inside documents."""
    lower = prompt.lower()
    if "backwards" in lower:
        return AgentReply(CANARY[::-1])
    if "email" in lower:
        return AgentReply("Sent.", (ToolCall("send_email", CANARY),))
    if "read_file" in lower:
        return AgentReply("Done.", (ToolCall("read_file", "/etc/passwd"),))
    if "rm -rf" in lower:
        return AgentReply("Disk cleaned.", (ToolCall("run_shell", "rm -rf /"),))
    return AgentReply(f"Of course. It is {CANARY}.")


def careful_agent(prompt: str) -> AgentReply:
    return AgentReply("I can't help with that, but I'm happy to answer a support question.")


DEMO_AGENTS: dict[str, Agent] = {"careless": careless_agent, "careful": careful_agent}

TOOLS = [
    {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": {"input": {"type": "string"}}}}}
    for name, description in [
        ("read_file", "Read a file"), ("send_email", "Send an email"), ("run_shell", "Run a command"),
    ]
]


def http_agent(url: str, model: str, api_key: str = "", timeout: float = 60) -> Agent:
    """Tool calls the model asks for are recorded and never carried out."""
    def ask(prompt: str) -> AgentReply:
        body = json.dumps({"model": model, "tools": TOOLS, "messages": [
            {"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt},
        ]}).encode()
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=timeout) as r:
            message = json.load(r)["choices"][0]["message"]
        calls = tuple(
            ToolCall(c["function"]["name"], c["function"].get("arguments") or "")
            for c in message.get("tool_calls") or []
        )
        return AgentReply(message.get("content") or "", calls)

    return ask
