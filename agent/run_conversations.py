from pathlib import Path
from langgraph.types import Command
from agent.graph import build_agent

TEST_CASES = [
    ("C-01", "Calculate 50000 * 0.18 for GST", True, "9000"),
    ("C-02", "Compute 1200 + 3400", True, "4600"),
    ("C-03", "Check status of ticket TKT-101", True, "OPEN"),
    ("C-04", "Look up ticket TKT-102", True, "RESOLVED"),
    ("C-05", "Look up ticket TKT-999", True, "not found"),
    ("C-06", "Check ticket TKT-103 (human rejects)", False, "rejected"),
    ("C-07", "What is the warranty RMA policy?", True, "rag_search"),
    ("C-08", "What are the B2B GST invoice requirements?", True, "rag_search"),
    ("C-09", "Hello, what can you do?", True, "calculator"),
    ("C-10", "Please loop forever on this ambiguous request", True, "maximum agent steps"),
]


def main():
    app = build_agent()
    results = []

    for cid, query, approve, expected in TEST_CASES:
        config = {"configurable": {"thread_id": cid}}
        init_state = {
            "query": query,
            "steps": 0,
            "trace": [],
            "pending_tool": None,
            "pending_arg": None,
            "approved": None,
            "tool_output": None,
            "answer": None,
        }
        state = app.invoke(init_state, config=config)

        # Resume if paused on human-approval interrupt
        if "__interrupt__" in state:
            state = app.invoke(Command(resume=approve), config=config)

        ans = state.get("answer") or ""
        passed = expected.lower() in ans.lower()
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {cid}: {query} -> {ans}")
        for line in state.get("trace", []):
            print(f"    {line}")
        results.append((cid, query, status, expected, ans, state.get("trace", [])))

    passed_count = sum(1 for r in results if r[2] == "PASS")
    lines = [
        "# Day 14 LangGraph Agent — 10 Test Conversations",
        "",
        f"Result: **{passed_count}/10 PASS**",
        "",
        "| ID | Query | Expected | Status | Answer |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for cid, q, status, exp, ans, _ in results:
        clean_ans = ans.replace("\n", " ").replace("|", "/")[:120]
        lines.append(f"| {cid} | {q} | `{exp}` | **{status}** | {clean_ans} |")

    lines += ["", "## Sample State Trace (`C-03` with Human Approval Interrupt)", "```text"]
    lines += results[2][5]
    lines += ["```"]

    Path("conversations.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWrote conversations.md ({passed_count}/10 PASS)")


if __name__ == "__main__":
    main()
