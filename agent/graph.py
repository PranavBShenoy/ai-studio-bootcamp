import re
from typing import Any, Literal, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from agent.tools import TOOLS

MAX_STEPS = 5


class AgentState(TypedDict):
    query: str
    steps: int
    trace: list[str]
    pending_tool: str | None
    pending_arg: str | None
    approved: bool | None
    tool_output: str | None
    answer: str | None


def planner_node(state: AgentState) -> dict[str, Any]:
    steps = state["steps"] + 1
    q = state["query"].strip()
    trace = list(state["trace"])
    trace.append(f"[step {steps} | planner] Analyzing query: {q!r}")

    if steps > MAX_STEPS:
        trace.append(f"[step {steps} | planner] Reached MAX_STEPS={MAX_STEPS}, stopping loop.")
        return {"steps": steps, "trace": trace, "pending_tool": None, "answer": "Stopped: reached maximum agent steps."}

    # Already ran a tool -> finalize response
    if state.get("tool_output") is not None:
        trace.append(f"[step {steps} | planner] Tool output ready -> finalizing answer.")
        return {
            "steps": steps,
            "trace": trace,
            "pending_tool": None,
            "answer": f"Result ({state['pending_tool']}): {state['tool_output']}",
        }

    ql = q.lower()

    # 1. Ticket lookup (e.g., TKT-101)
    m_tkt = re.search(r"tkt-\d+", ql)
    if m_tkt or ("ticket" in ql and any(ch.isdigit() for ch in ql)):
        tid = m_tkt.group(0).upper() if m_tkt else "TKT-101"
        trace.append(f"[step {steps} | planner] Routing to tool=ticket_lookup arg={tid}")
        return {"steps": steps, "trace": trace, "pending_tool": "ticket_lookup", "pending_arg": tid}

    # 2. Calculator (explicit arithmetic)
    m_calc = re.search(r"(\d+(?:\.\d+)?\s*[\+\-\*\/]\s*\d+(?:\.\d+)?(?:\s*[\+\-\*\/]\s*\d+(?:\.\d+)?)*)", q)
    if m_calc and any(w in ql for w in ("calculate", "compute", "what is", "gst", "total", "math", "+", "-", "*", "/")):
        expr = m_calc.group(1)
        trace.append(f"[step {steps} | planner] Routing to tool=calculator arg={expr!r}")
        return {"steps": steps, "trace": trace, "pending_tool": "calculator", "pending_arg": expr}

    # 3. Ambiguous / loop guard test
    if "loop forever" in ql:
        trace.append(f"[step {steps} | planner] Ambiguous query; looping until MAX_STEPS.")
        return {"steps": steps, "trace": trace, "pending_tool": "none", "pending_arg": None}

    # 4. Default: policy / RAG search
    if any(w in ql for w in ("policy", "warranty", "rma", "invoice", "gst", "credit", "payment", "tier", "refund", "b2b")):
        trace.append(f"[step {steps} | planner] Routing to tool=rag_search arg={q!r}")
        return {"steps": steps, "trace": trace, "pending_tool": "rag_search", "pending_arg": q}

    trace.append(f"[step {steps} | planner] No tool needed -> direct answer.")
    return {
        "steps": steps,
        "trace": trace,
        "pending_tool": None,
        "answer": "I can help with policy questions (rag_search), ticket status (ticket_lookup), or arithmetic (calculator).",
    }


def approval_node(state: AgentState) -> dict[str, Any]:
    """Pause for human approval before calling sensitive/external lookup tools."""
    trace = list(state["trace"])
    tool = state.get("pending_tool")
    arg = state.get("pending_arg")
    if tool == "ticket_lookup":
        trace.append(f"[approval] Requesting human approval for {tool}({arg})")
        decision = interrupt({"action": tool, "arg": arg, "prompt": f"Approve {tool}({arg})?"})
        approved = bool(decision)
        trace.append(f"[approval] Human decision: {'APPROVED' if approved else 'REJECTED'}")
        return {"trace": trace, "approved": approved}
    return {"trace": trace, "approved": True}


def tool_node(state: AgentState) -> dict[str, Any]:
    trace = list(state["trace"])
    tool_name = state.get("pending_tool")
    arg = state.get("pending_arg") or ""

    if tool_name == "none":
        trace.append("[tool] No-op (loop guard test)")
        return {"trace": trace}

    if state.get("approved") is False:
        trace.append(f"[tool] Skipped {tool_name}({arg}) due to human rejection.")
        return {"trace": trace, "tool_output": f"Action {tool_name}({arg}) was rejected by human reviewer."}

    fn = TOOLS[tool_name]
    out = fn(arg)
    trace.append(f"[tool] Executed {tool_name}({arg!r}) -> {out[:120]}")
    return {"trace": trace, "tool_output": out}


def route_after_planner(state: AgentState) -> Literal["approval", "end"]:
    if state.get("answer") is not None:
        return "end"
    if state.get("pending_tool"):
        return "approval"
    return "end"


def build_agent():
    g = StateGraph(AgentState)
    g.add_node("planner", planner_node)
    g.add_node("approval", approval_node)
    g.add_node("tool", tool_node)

    g.add_edge(START, "planner")
    g.add_conditional_edges("planner", route_after_planner, {"approval": "approval", "end": END})
    g.add_edge("approval", "tool")
    g.add_edge("tool", "planner")

    checkpointer = MemorySaver()
    return g.compile(checkpointer=checkpointer)
