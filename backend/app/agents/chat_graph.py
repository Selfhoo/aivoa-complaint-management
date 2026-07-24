"""
The chat assistant graph.

This is the "Ask me anything about this complaint" box from the reference
UI. It's a separate, tiny graph from the intake/analysis pipelines because
its job is different: free-form Q&A with conversational memory, rather than
a fixed data-processing pipeline.

Memory is provided by a LangGraph checkpointer keyed on `thread_id` - the
frontend generates one UUID per intake session / per complaint detail page
and sends it with every message, so the graph can recall earlier turns in
that conversation. `InMemorySaver` is process-local (memory is lost on
backend restart); swapping to a persistent checkpointer (e.g. Postgres) for
production is a one-line change - see README "Possible extensions".
"""
from __future__ import annotations

from typing import Annotated, Any, Optional, TypedDict

from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

try:  # LangGraph renamed MemorySaver -> InMemorySaver; support either.
    from langgraph.checkpoint.memory import InMemorySaver as _MemorySaverImpl
except ImportError:  # pragma: no cover
    from langgraph.checkpoint.memory import MemorySaver as _MemorySaverImpl

import app.llm.client as llm_client

BASE_SYSTEM_PROMPT = """You are the AI Complaint Intake Assistant embedded in \
a pharmaceutical manufacturer's Customer Complaint Management System (part of \
their Quality Management System for API & FDF manufacturing). You help the QA \
reviewer understand the complaint in front of them - answer questions about \
its fields, likely severity, root cause reasoning, or general QMS/complaint- \
handling process questions. Be concise and factual. If asked something you \
can't know from the given context, say so plainly rather than guessing. You \
are not providing regulatory or legal advice."""


class ChatState(TypedDict):
    messages: Annotated[list, add_messages]
    context: Optional[str]


def _chat_node(state: ChatState) -> dict:
    system_content = BASE_SYSTEM_PROMPT
    if state.get("context"):
        system_content += f"\n\nContext for this conversation:\n{state['context']}"

    llm = llm_client.get_fast_llm(temperature=0.4)
    response = llm.invoke([SystemMessage(content=system_content)] + state["messages"])
    return {"messages": [response]}


def build_chat_graph():
    builder = StateGraph(ChatState)
    builder.add_node("chat", _chat_node)
    builder.add_edge(START, "chat")
    builder.add_edge("chat", END)
    return builder.compile(checkpointer=_MemorySaverImpl())


chat_graph = build_chat_graph()


def run_chat(message: str, thread_id: str, context: Optional[str] = None) -> str:
    config: dict[str, Any] = {"configurable": {"thread_id": thread_id}}
    result = chat_graph.invoke(
        {"messages": [{"role": "user", "content": message}], "context": context},
        config=config,
    )
    last = result["messages"][-1]
    return last.content if isinstance(last.content, str) else str(last.content)
