"""LangGraph wiring for the Windows CLI agent.

Flow:
    generate -> safety -> (execute | blocked) -> END

The graph is compiled with a checkpointer and interrupts *before* the execute
node, so a caller can inspect the proposed command and confirm before it runs.
"""

from __future__ import annotations

import uuid

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from .nodes import (
    blocked_node,
    execute_node,
    generate_node,
    route_after_safety,
    safety_node,
)
from .state import AgentState


def build_graph():
    """Build and compile the agent graph (pauses before executing)."""
    workflow = StateGraph(AgentState)

    workflow.add_node("generate", generate_node)
    workflow.add_node("safety", safety_node)
    workflow.add_node("execute", execute_node)
    workflow.add_node("blocked", blocked_node)

    workflow.set_entry_point("generate")
    workflow.add_edge("generate", "safety")
    workflow.add_conditional_edges(
        "safety",
        route_after_safety,
        {"execute": "execute", "blocked": "blocked"},
    )
    workflow.add_edge("execute", END)
    workflow.add_edge("blocked", END)

    return workflow.compile(
        checkpointer=MemorySaver(),
        interrupt_before=["execute"],
    )


def new_thread_config() -> dict:
    """A fresh checkpointer thread id for one run."""
    return {"configurable": {"thread_id": str(uuid.uuid4())}}


def run_agent(prompt: str, auto: bool = True) -> AgentState:
    """Run the full pipeline for a single prompt.

    When auto is True the command is executed immediately after generation.
    """
    graph = build_graph()
    config = new_thread_config()
    graph.invoke({"prompt": prompt}, config)
    if auto:
        graph.invoke(None, config)
    return graph.get_state(config).values
