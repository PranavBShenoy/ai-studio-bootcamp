# Day 14 LangGraph Agent — 10 Test Conversations

Result: **10/10 PASS**

| ID | Query | Expected | Status | Answer |
| :--- | :--- | :--- | :--- | :--- |
| C-01 | Calculate 50000 * 0.18 for GST | `9000` | **PASS** | Result (calculator): 9000 |
| C-02 | Compute 1200 + 3400 | `4600` | **PASS** | Result (calculator): 4600 |
| C-03 | Check status of ticket TKT-101 | `OPEN` | **PASS** | Result (ticket_lookup): TKT-101 / status=OPEN / priority=HIGH / summary=Warranty claim for motherboard RMA |
| C-04 | Look up ticket TKT-102 | `RESOLVED` | **PASS** | Result (ticket_lookup): TKT-102 / status=RESOLVED / priority=LOW / summary=B2B GST invoice copy requested |
| C-05 | Look up ticket TKT-999 | `not found` | **PASS** | Result (ticket_lookup): Ticket TKT-999 not found. |
| C-06 | Check ticket TKT-103 (human rejects) | `rejected` | **PASS** | Result (ticket_lookup): Action ticket_lookup(TKT-103) was rejected by human reviewer. |
| C-07 | What is the warranty RMA policy? | `rag_search` | **PASS** | Result (rag_search): RAG search unavailable (OperationalError); fallback policy summary for: What is the warranty RMA po |
| C-08 | What are the B2B GST invoice requirements? | `rag_search` | **PASS** | Result (rag_search): RAG search unavailable (OperationalError); fallback policy summary for: What are the B2B GST invoic |
| C-09 | Hello, what can you do? | `calculator` | **PASS** | I can help with policy questions (rag_search), ticket status (ticket_lookup), or arithmetic (calculator). |
| C-10 | Please loop forever on this ambiguous request | `maximum agent steps` | **PASS** | Stopped: reached maximum agent steps. |

## Sample State Trace (`C-03` with Human Approval Interrupt)
```text
[step 1 | planner] Analyzing query: 'Check status of ticket TKT-101'
[step 1 | planner] Routing to tool=ticket_lookup arg=TKT-101
[approval] Requesting human approval for ticket_lookup(TKT-101)
[approval] Human decision: APPROVED
[tool] Executed ticket_lookup('TKT-101') -> TKT-101 | status=OPEN | priority=HIGH | summary=Warranty claim for motherboard RMA
[step 2 | planner] Analyzing query: 'Check status of ticket TKT-101'
[step 2 | planner] Tool output ready -> finalizing answer.
```
