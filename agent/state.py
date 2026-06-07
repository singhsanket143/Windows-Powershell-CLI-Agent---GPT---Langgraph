"""Shared state passed between graph nodes."""

from __future__ import annotations

from typing import Optional, TypedDict


class AgentState(TypedDict, total=False):
    """State that flows through the LangGraph pipeline.

    Attributes:
        prompt: The natural-language request from the user.
        command: The Windows CLI command produced by the LLM.
        explanation: A short, human-readable description of what the command does.
        is_safe: Whether the command passed the safety screen.
        safety_reason: Why a command was flagged as unsafe (if it was).
        stdout: Captured standard output of the executed command.
        stderr: Captured standard error of the executed command.
        exit_code: Process exit code (None if not executed).
        executed: Whether the command was actually run.
    """

    prompt: str
    command: str
    explanation: str
    is_safe: bool
    safety_reason: str
    stdout: str
    stderr: str
    exit_code: Optional[int]
    executed: bool
