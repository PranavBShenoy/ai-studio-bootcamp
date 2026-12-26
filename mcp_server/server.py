import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("shenoy-support-mcp")

# Local mock manuals & ticket store (JSON so created tickets persist across calls)
TICKETS_FILE = Path("mcp_server/tickets.json")

MANUALS = [
    {
        "id": "MAN-001",
        "title": "Motherboard RMA & Warranty Policy",
        "tags": ["rma", "warranty", "motherboard", "doa"],
        "content": "Dead-on-arrival (DOA) motherboards are eligible for instant replacement within 7 days of invoice date. Standard warranty claims require serial number verification and original GST invoice.",
    },
    {
        "id": "MAN-002",
        "title": "B2B GST Invoice Guidelines",
        "tags": ["gst", "invoice", "b2b", "igst", "cgst", "sgst"],
        "content": "Intra-state sales within Karnataka charge CGST + SGST (split 50/50). Inter-state sales charge IGST. Always verify vendor GSTIN and HSN code before filing.",
    },
    {
        "id": "MAN-003",
        "title": "Printer & Peripheral Troubleshooting",
        "tags": ["printer", "jam", "driver", "usb", "network"],
        "content": "For offline network printers, verify static IP assignment, restart the print spooler service, and confirm port 9100 is reachable on the LAN.",
    },
]


def _load_tickets() -> list[dict]:
    if not TICKETS_FILE.exists():
        return []
    return json.loads(TICKETS_FILE.read_text(encoding="utf-8"))


def _save_tickets(tickets: list[dict]) -> None:
    TICKETS_FILE.parent.mkdir(parents=True, exist_ok=True)
    TICKETS_FILE.write_text(json.dumps(tickets, indent=2), encoding="utf-8")


@mcp.resource("manuals://index")
def list_manuals() -> str:
    """Read-only index of available support manuals (IDs and titles)."""
    return json.dumps([{"id": m["id"], "title": m["title"]} for m in MANUALS], indent=2)


@mcp.tool()
def search_manuals(query: str, max_results: int = 3) -> str:
    """Search internal hardware, warranty, GST, and troubleshooting manuals.

    Use this tool BEFORE creating a service ticket whenever a user asks a how-to,
    policy, warranty/RMA, or troubleshooting question.

    Args:
        query: Keywords or short question describing what to look up (e.g., "motherboard RMA warranty").
        max_results: Maximum number of matching manuals to return (1 to 5).
    """
    tokens = {t.lower() for t in query.split() if len(t) > 1}
    scored = []
    for m in MANUALS:
        haystack = f"{m['title']} {' '.join(m['tags'])} {m['content']}".lower()
        hits = sum(1 for tok in tokens if tok in haystack)
        if hits > 0:
            scored.append((hits, m))

    scored.sort(key=lambda x: x[0], reverse=True)
    limit = max(1, min(max_results, 5))
    matches = [m for _, m in scored[:limit]]

    if not matches:
        return json.dumps({"matches": [], "message": f"No manuals found for query: {query!r}"})
    return json.dumps({"matches": matches}, indent=2)


@mcp.tool()
def create_service_ticket(
    customer_name: str,
    issue_summary: str,
    priority: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM",
    category: Literal["RMA", "BILLING", "TECHNICAL", "OTHER"] = "TECHNICAL",
) -> str:
    """Create a new persistent customer service ticket for unresolved issues.

    Use this tool ONLY when a user explicitly requests escalation or when
    `search_manuals` does not resolve the problem. Creates a record with a unique
    ticket ID (e.g., TKT-2001).

    Args:
        customer_name: Full name or business name of the customer/dealer.
        issue_summary: Concise 1-2 sentence description of the problem.
        priority: Urgency level — LOW, MEDIUM, or HIGH.
        category: Ticket department — RMA, BILLING, TECHNICAL, or OTHER.
    """
    tickets = _load_tickets()
    ticket_id = f"TKT-{2001 + len(tickets)}"
    ticket = {
        "ticket_id": ticket_id,
        "customer_name": customer_name.strip(),
        "issue_summary": issue_summary.strip(),
        "priority": priority,
        "category": category,
        "status": "OPEN",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    tickets.append(ticket)
    _save_tickets(tickets)
    return json.dumps(ticket, indent=2)


if __name__ == "__main__":
    mcp.run()
