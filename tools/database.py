import json
from shared.db import get_connection


# ── Helpers ───────────────────────────────────────────────────────────────────

def _rows_to_table(rows: list[dict]) -> str:
    """Format a list of dicts as a readable ASCII table."""
    if not rows:
        return "No records found."

    headers = list(rows[0].keys())
    col_widths = {h: len(str(h)) for h in headers}

    for row in rows:
        for h in headers:
            col_widths[h] = max(col_widths[h], len(str(row.get(h, ""))))

    separator = "+" + "+".join("-" * (col_widths[h] + 2) for h in headers) + "+"
    header_row = "|" + "|".join(f" {h:<{col_widths[h]}} " for h in headers) + "|"

    lines = [separator, header_row, separator]
    for row in rows:
        line = "|" + "|".join(
            f" {str(row.get(h, '')):<{col_widths[h]}} " for h in headers
        ) + "|"
        lines.append(line)
    lines.append(separator)

    return "\n".join(lines)


# ── Tools ─────────────────────────────────────────────────────────────────────

def list_tables() -> str:
    """
    List all tables in the database with their columns and types.
    Use this first to understand the schema before querying.
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                table_name,
                column_name,
                data_type,
                is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'public'
            ORDER BY table_name, ordinal_position
        """)
        rows = cursor.fetchall()

        if not rows:
            return "No tables found in the database."

        # Group by table
        tables = {}
        for row in rows:
            table = row["table_name"]
            if table not in tables:
                tables[table] = []
            tables[table].append(
                f"  {row['column_name']} ({row['data_type']}"
                f"{', nullable' if row['is_nullable'] == 'YES' else ''})"
            )

        output = "Database tables:\n\n"
        for table_name, columns in tables.items():
            output += f"TABLE: {table_name}\n"
            output += "\n".join(columns)
            output += "\n\n"

        return output

    finally:
        conn.close()


def run_query(sql: str) -> str:
    """
    Execute a SELECT query and return results as a formatted table.
    Only SELECT statements are allowed — no INSERT, UPDATE, DELETE.

    Args:
        sql: A valid PostgreSQL SELECT statement

    Returns:
        Formatted table of results or an error message
    """
    # Safety check — only allow SELECT
    sql_clean = sql.strip().upper()
    if not sql_clean.startswith("SELECT"):
        return (
            "Error: run_query only accepts SELECT statements. "
            "Use insert_record or update_record for writes."
        )

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql)
        rows = cursor.fetchall()

        # Convert RealDictRow to plain dicts
        rows = [dict(row) for row in rows]

        count = len(rows)
        table = _rows_to_table(rows)

        return f"Query returned {count} row(s):\n\n{table}"

    except Exception as e:
        return f"Query error: {str(e)}"
    finally:
        conn.close()


def insert_record(table: str, data: dict) -> str:
    """
    Insert a new record into a table.

    Args:
        table: Table name (clients, payments, support_tickets)
        data:  Dict of column names to values

    Returns:
        Success message with the new record's ID, or an error
    """
    allowed_tables = ["clients", "payments", "support_tickets"]
    if table not in allowed_tables:
        return f"Error: table '{table}' is not allowed. Choose from: {allowed_tables}"

    if not data:
        return "Error: data dict is empty — nothing to insert."

    conn = get_connection()
    try:
        columns = list(data.keys())
        values = list(data.values())
        placeholders = ", ".join(["%s"] * len(values))
        col_names = ", ".join(columns)

        sql = (
            f"INSERT INTO {table} ({col_names}) "
            f"VALUES ({placeholders}) "
            f"RETURNING id"
        )

        cursor = conn.cursor()
        cursor.execute(sql, values)
        new_id = cursor.fetchone()["id"]
        conn.commit()

        return (
            f"Successfully inserted record into '{table}'.\n"
            f"New record ID: {new_id}\n"
            f"Data: {json.dumps(data, default=str)}"
        )

    except Exception as e:
        conn.rollback()
        return f"Insert error: {str(e)}"
    finally:
        conn.close()


def update_record(table: str, record_id: int, data: dict) -> str:
    """
    Update an existing record by ID.

    Args:
        table:     Table name (clients, payments, support_tickets)
        record_id: The ID of the record to update
        data:      Dict of column names to new values

    Returns:
        Success message or an error
    """
    allowed_tables = ["clients", "payments", "support_tickets"]
    if table not in allowed_tables:
        return f"Error: table '{table}' is not allowed. Choose from: {allowed_tables}"

    if not data:
        return "Error: data dict is empty — nothing to update."

    conn = get_connection()
    try:
        set_clauses = ", ".join([f"{col} = %s" for col in data.keys()])
        values = list(data.values()) + [record_id]

        sql = f"UPDATE {table} SET {set_clauses} WHERE id = %s RETURNING id"

        cursor = conn.cursor()
        cursor.execute(sql, values)
        result = cursor.fetchone()

        if not result:
            return f"No record found in '{table}' with ID {record_id}."

        conn.commit()
        return (
            f"Successfully updated record {record_id} in '{table}'.\n"
            f"Changes: {json.dumps(data, default=str)}"
        )

    except Exception as e:
        conn.rollback()
        return f"Update error: {str(e)}"
    finally:
        conn.close()