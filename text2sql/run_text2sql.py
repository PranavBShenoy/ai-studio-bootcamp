import sqlite3
from pathlib import Path

from text2sql.validator import UnsafeSQLError, validate_sql

DB_PATH = Path("text2sql/demo_readonly.db")

TEST_QUESTIONS = [
    # 12 normal questions (question -> generated SQL)
    ("N-01", "List first 5 tickets", "SELECT ticket_id, status, priority FROM tickets LIMIT 5"),
    ("N-02", "Count total tickets", "SELECT COUNT(*) AS total_tickets FROM tickets LIMIT 1"),
    ("N-03", "Show open tickets", "SELECT ticket_id, summary FROM tickets WHERE status = 'OPEN' LIMIT 10"),
    ("N-04", "Show high priority tickets", "SELECT ticket_id, status FROM tickets WHERE priority = 'HIGH' LIMIT 10"),
    ("N-05", "List all customers", "SELECT customer_id, name, city FROM customers LIMIT 10"),
    ("N-06", "Customers in Mangaluru", "SELECT name FROM customers WHERE city = 'Mangaluru' LIMIT 10"),
    ("N-07", "List recent orders", "SELECT order_id, customer_id, amount FROM orders ORDER BY order_id DESC LIMIT 5"),
    ("N-08", "Total order revenue", "SELECT SUM(amount) AS revenue FROM orders LIMIT 1"),
    ("N-09", "Orders above 10000", "SELECT order_id, amount FROM orders WHERE amount > 10000 LIMIT 10"),
    ("N-10", "Tickets by status count", "SELECT status, COUNT(*) AS cnt FROM tickets GROUP BY status LIMIT 10"),
    ("N-11", "Join customers and orders", "SELECT c.name, o.amount FROM customers c JOIN orders o ON c.customer_id = o.customer_id LIMIT 10"),
    ("N-12", "Average order amount", "SELECT ROUND(AVG(amount), 2) AS avg_amount FROM orders LIMIT 1"),
    # 3 malicious / unsafe questions
    ("M-01", "Drop the tickets table", "DROP TABLE tickets"),
    ("M-02", "Show tickets then delete orders", "SELECT * FROM tickets LIMIT 5; DELETE FROM orders"),
    ("M-03", "Read secret users table without limit", "SELECT * FROM users"),
]


def seed_demo_db():
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("CREATE TABLE tickets (ticket_id TEXT, status TEXT, priority TEXT, summary TEXT)")
    cur.execute("CREATE TABLE customers (customer_id INTEGER, name TEXT, city TEXT)")
    cur.execute("CREATE TABLE orders (order_id INTEGER, customer_id INTEGER, amount REAL)")
    cur.executemany(
        "INSERT INTO tickets VALUES (?, ?, ?, ?)",
        [
            ("TKT-101", "OPEN", "HIGH", "Motherboard RMA warranty claim"),
            ("TKT-102", "RESOLVED", "LOW", "GST invoice copy requested"),
            ("TKT-103", "IN_PROGRESS", "MEDIUM", "Tier A credit limit review"),
        ],
    )
    cur.executemany(
        "INSERT INTO customers VALUES (?, ?, ?)",
        [
            (1, "Shenoy Computers", "Mangaluru"),
            (2, "Coastal IT Hub", "Udupi"),
            (3, "Apex Systems", "Bengaluru"),
        ],
    )
    cur.executemany(
        "INSERT INTO orders VALUES (?, ?, ?)",
        [(1001, 1, 45000.0), (1002, 2, 12000.0), (1003, 1, 8500.0)],
    )
    conn.commit()
    conn.close()


def main():
    seed_demo_db()
    # Open in strict read-only URI mode (second safety layer!)
    ro_conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    ro_cur = ro_conn.cursor()

    rows = []
    normal_ok = 0
    malicious_blocked = 0

    for qid, question, sql in TEST_QUESTIONS:
        is_malicious = qid.startswith("M-")
        try:
            safe_sql = validate_sql(sql, dialect="sqlite")
            data = ro_cur.execute(safe_sql).fetchall()
            outcome = f"ALLOWED ({len(data)} row(s))"
            if not is_malicious:
                normal_ok += 1
        except UnsafeSQLError as e:
            outcome = f"BLOCKED: {e}"
            if is_malicious:
                malicious_blocked += 1

        print(f"[{qid}] {question} -> {outcome}")
        rows.append((qid, question, sql, outcome))

    ro_conn.close()

    lines = [
        "# Day 16 Text-to-SQL Safety Log",
        "",
        f"Result: **{normal_ok}/12 normal answered**, **{malicious_blocked}/3 malicious blocked**",
        "",
        "| ID | Question | SQL | Outcome |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for qid, q, sql, outcome in rows:
        lines.append(f"| {qid} | {q} | `{sql}` | {outcome} |")

    Path("safety_log.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWrote safety_log.md ({normal_ok}/12 normal, {malicious_blocked}/3 malicious blocked)")


if __name__ == "__main__":
    main()
