import sqlglot
from sqlglot import exp

ALLOWED_TABLES = {"tickets", "customers", "orders"}
MAX_LIMIT = 100


class UnsafeSQLError(ValueError):
    """Raised when generated SQL fails safety validation."""


def validate_sql(sql: str, dialect: str = "postgres") -> str:
    """Validate SQL: single statement, SELECT-only, allow-listed tables, LIMIT required."""
    raw = (sql or "").strip()
    if not raw:
        raise UnsafeSQLError("Empty SQL query.")

    try:
        statements = sqlglot.parse(raw, read=dialect)
    except Exception as e:
        raise UnsafeSQLError(f"SQL parse error: {e}") from e

    # 1. Single statement only (blocks stacked queries like `; DROP TABLE`)
    statements = [s for s in statements if s is not None]
    if len(statements) != 1:
        raise UnsafeSQLError(f"Expected 1 SQL statement, got {len(statements)}.")

    tree = statements[0]

    # 2. SELECT-only (rejects DROP, DELETE, UPDATE, INSERT, ALTER, etc.)
    if not isinstance(tree, exp.Select):
        raise UnsafeSQLError(f"Only SELECT is allowed; got {type(tree).__name__}.")

    # 3. Block dangerous nested statements (e.g., data-modifying CTEs)
    forbidden = (exp.Drop, exp.Delete, exp.Update, exp.Insert, exp.Alter, exp.Create, exp.Command)
    if tree.find(*forbidden):
        raise UnsafeSQLError("Query contains a forbidden write/DDL operation.")

    # 4. Table allow-list
    tables = {t.name.lower() for t in tree.find_all(exp.Table) if t.name}
    unknown = tables - ALLOWED_TABLES
    if unknown:
        raise UnsafeSQLError(f"Unknown or disallowed table(s): {sorted(unknown)}")

    # 5. LIMIT required and capped
    limit_node = tree.args.get("limit")
    if limit_node is None:
        raise UnsafeSQLError("Missing LIMIT clause.")

    try:
        limit_val = int(limit_node.expression.name)
    except Exception as e:
        raise UnsafeSQLError("LIMIT must be a positive integer literal.") from e

    if limit_val <= 0 or limit_val > MAX_LIMIT:
        raise UnsafeSQLError(f"LIMIT {limit_val} out of range (1..{MAX_LIMIT}).")

    return tree.sql(dialect=dialect)
