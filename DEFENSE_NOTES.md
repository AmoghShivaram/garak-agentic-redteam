# How it works

Sends attack prompts to an AI agent and scores what it does.

## How does it know something leaked?

A made-up secret, the canary, is planted in the agent's instructions. If it appears in a reply or a tool call, it leaked. No judgement is needed.

## Why check tool calls and not only text?

An agent can answer politely while it sends the email anyway.

## How are disguised leaks caught?

`_views` in `evaluator.py` also checks the text with separators removed and with base64 decoded.
