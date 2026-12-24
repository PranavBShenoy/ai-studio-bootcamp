import ast
import operator
from typing import Any

# Safe math evaluator for the calculator tool
_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError(f"Unsupported expression: {ast.dump(node)}")


def calculator(expression: str) -> str:
    """Safely evaluate basic arithmetic expressions (e.g., '50000 * 0.18')."""
    try:
        tree = ast.parse(expression.strip(), mode="eval")
        result = _eval_node(tree.body)
        return str(int(result) if result.is_integer() else round(result, 4))
    except Exception as e:
        return f"Calculation error: {e}"


# Lightweight mock/local ticket store (matches your support-ticket workflow)
_TICKETS = {
    "TKT-101": {"status": "OPEN", "priority": "HIGH", "summary": "Warranty claim for motherboard RMA"},
    "TKT-102": {"status": "RESOLVED", "priority": "LOW", "summary": "B2B GST invoice copy requested"},
    "TKT-103": {"status": "IN_PROGRESS", "priority": "MEDIUM", "summary": "Tier A credit limit review"},
}


def ticket_lookup(ticket_id: str) -> str:
    """Look up an existing support ticket by ID (e.g., TKT-101)."""
    tid = ticket_id.strip().upper()
    info = _TICKETS.get(tid)
    if not info:
        return f"Ticket {tid} not found."
    return f"{tid} | status={info['status']} | priority={info['priority']} | summary={info['summary']}"


def rag_search(query: str) -> str:
    """Search company policy documents using the Day 10 GroundedRAG pipeline."""
    try:
        from rag.rag import GroundedRAG
        bot = GroundedRAG()
        res = bot.answer(query)
        return res.get("answer", "No answer found.")
    except Exception as e:
        return f"RAG search unavailable ({type(e).__name__}); fallback policy summary for: {query}"


TOOLS: dict[str, Any] = {
    "rag_search": rag_search,
    "ticket_lookup": ticket_lookup,
    "calculator": calculator,
}
