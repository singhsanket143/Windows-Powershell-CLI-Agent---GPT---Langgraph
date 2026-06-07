"""LangGraph node functions."""

from __future__ import annotations

from .executor import run_command
from .llm import generate_command
from .safety import screen_command
from .state import AgentState


def generate_node(state: AgentState) -> AgentState:
    """Turn the user prompt into a Windows CLI command."""
    command, explanation = generate_command(state["prompt"])
    return {"command": command, "explanation": explanation}


def safety_node(state: AgentState) -> AgentState:
    """Screen the generated command for obviously destructive operations."""
    is_safe, reason = screen_command(state.get("command", ""))
    return {"is_safe": is_safe, "safety_reason": reason}


def execute_node(state: AgentState) -> AgentState:
    """Execute the command and capture its output."""
    if not state.get("is_safe", False):
        return {
            "executed": False,
            "stdout": "",
            "stderr": "Execution blocked by safety screen: "
            + state.get("safety_reason", "unknown reason"),
            "exit_code": None,
        }

    result = run_command(state["command"])
    return {
        "executed": True,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "exit_code": result.exit_code,
    }


def route_after_safety(state: AgentState) -> str:
    """Decide whether to execute or skip based on the safety screen."""
    return "execute" if state.get("is_safe", False) else "blocked"


def blocked_node(state: AgentState) -> AgentState:
    """Terminal node for commands that fail the safety screen."""
    return {
        "executed": False,
        "stdout": "",
        "stderr": "Execution blocked by safety screen: "
        + state.get("safety_reason", "unknown reason"),
        "exit_code": None,
    }
