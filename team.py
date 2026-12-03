"""
team.py — LangGraph multi-agent graph + CLI runner.

CLI:
    python team.py "how much is an oil change?"
    python team.py "book an AC service next week"
"""
from __future__ import annotations

import logging
import sys

from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, END

from agents import (
    GraphState, supervisor_node, route, fallback_node,
    service_node, booking_node, inventory_node,
    support_node, operations_node, retention_node,
)

log = logging.getLogger(__name__)


def build_graph():
    g = StateGraph(GraphState)
    g.add_node("supervisor", supervisor_node)
    g.add_node("service",    service_node)
    g.add_node("booking",    booking_node)
    g.add_node("inventory",  inventory_node)
    g.add_node("support",    support_node)
    g.add_node("operations", operations_node)
    g.add_node("retention",  retention_node)
    g.add_node("fallback",   fallback_node)

    g.set_entry_point("supervisor")
    g.add_conditional_edges("supervisor", route, {
        "service":   "service",
        "booking":   "booking",
        "inventory": "inventory",
        "faq":       "support",
        "progress":  "operations",
        "fallback":  "fallback",
    })

    for node in ("service", "booking", "inventory", "support",
                 "operations", "fallback"):
        g.add_edge(node, END)
    g.add_edge("retention", END)  # retention is invoked directly, not via supervisor
    return g.compile()


_compiled = None


def get_graph():
    global _compiled
    if _compiled is None:
        _compiled = build_graph()
        log.info("LangGraph compiled: supervisor + 6 agents")
    return _compiled


def run_agent(user_text: str, telegram_id: int = 0) -> dict:
    graph = get_graph()
    state: GraphState = {
        "messages": [HumanMessage(content=user_text)],
        "intent": "",
        "reply": "",
        "telegram_id": telegram_id,
    }
    final = graph.invoke(state)
    return {"intent": final.get("intent", ""), "reply": final.get("reply", "")}


if __name__ == "__main__":
    from logging_config import setup_logging
    setup_logging()
    if len(sys.argv) < 2:
        print('Usage: python team.py "your question here"')
        sys.exit(1)
    question = " ".join(sys.argv[1:])
    result = run_agent(question)
    print("\n" + "=" * 60)
    print(f"Q: {question}")
    print(f"intent → {result['intent']}")
    print(f"A: {result['reply']}")
    print("=" * 60)