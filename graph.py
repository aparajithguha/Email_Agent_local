from langgraph.graph import StateGraph

from nodes.action_handler import handle_requested_action
from nodes.reader import read_email
from nodes.triage import triage_inbox
from state import EmailAgentState

builder = StateGraph(EmailAgentState)

builder.add_node("reader", read_email)
builder.add_node("triage", triage_inbox)
builder.add_node("action_handler", handle_requested_action)

builder.set_entry_point("reader")
builder.add_edge("reader", "triage")
builder.add_edge("triage", "action_handler")
builder.set_finish_point("action_handler")

graph = builder.compile()
