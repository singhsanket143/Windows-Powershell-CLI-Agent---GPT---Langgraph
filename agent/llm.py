"""LLM wiring: turns a user prompt into a Windows CLI command via the OpenAI API."""

from __future__ import annotations

import json
import os
from typing import Tuple

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

SYSTEM_PROMPT = """You are an expert Windows system administrator.
Your job: translate the user's natural-language request into a SINGLE Windows CLI command.

Strict rules:
- Produce commands that run on Windows (cmd.exe or Windows PowerShell). NEVER produce
  Unix/Linux/macOS-only commands (no `ls`, `grep`, `cat`, `rm -rf`, `sudo`, `apt`, etc.).
- Prefer commands that also work under PowerShell Core (pwsh), since aliases like `dir`,
  `type`, `copy`, `del`, `echo`, `cls` and cmdlets like `Get-ChildItem`, `Get-Content`,
  `Select-String` behave consistently there.
- Return exactly ONE command (a single line). Do not chain unrelated commands.
- Do not wrap the command in markdown, backticks, or quotes.

Respond ONLY with a JSON object of the form:
{"command": "<the windows command>", "explanation": "<one short sentence>"}
"""


def get_llm() -> ChatOpenAI:
    """Create a ChatOpenAI client. Requires OPENAI_API_KEY in the environment."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Add it to your environment or a .env file."
        )
    return ChatOpenAI(model=MODEL_NAME, temperature=0, api_key=api_key)


def generate_command(prompt: str) -> Tuple[str, str]:
    """Ask the LLM for a Windows command. Returns (command, explanation)."""
    llm = get_llm()
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=prompt),
    ]
    response = llm.invoke(messages)
    content = (response.content or "").strip()

    command, explanation = _parse_response(content)
    return command, explanation


def _parse_response(content: str) -> Tuple[str, str]:
    """Parse the model's JSON reply, tolerating stray markdown fences."""
    cleaned = content.strip()
    if cleaned.startswith("```"):
        # Strip a ```json ... ``` fence if the model added one anyway.
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
        cleaned = cleaned.strip()

    try:
        data = json.loads(cleaned)
        command = str(data.get("command", "")).strip()
        explanation = str(data.get("explanation", "")).strip()
        if command:
            return command, explanation
    except json.JSONDecodeError:
        pass

    # Fallback: treat the whole reply as the command itself.
    return cleaned, ""
