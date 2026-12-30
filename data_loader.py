import duckdb


def load_csv(path: str, table: str = "data"):
    """Load a CSV into an in-memory DuckDB table and return the connection."""
    con = duckdb.connect(database=":memory:")
    safe_path = path.replace("\\", "/").replace("'", "''")
    con.execute(f"CREATE TABLE {table} AS SELECT * FROM read_csv_auto('{safe_path}')")
    con.execute("SET enable_external_access = false")
    con.execute("SET lock_configuration = true")
    return con
   


def get_schema(con, table: str = "data", n_samples: int = 3) -> str:
    """Describe the table (columns, types, example values) as text for the LLM."""
    row_count = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    columns = con.execute(f"DESCRIBE {table}").fetchall()

    lines = [f"Table: {table} ({row_count} rows)", "Columns:"]
    for col in columns:
        name, dtype = col[0], col[1]
        samples = con.execute(
            f'SELECT DISTINCT "{name}" FROM {table} '
            f'WHERE "{name}" IS NOT NULL LIMIT {n_samples}'
        ).fetchall()
        examples = ", ".join(str(s[0]) for s in samples)
        lines.append(f"- {name} ({dtype}), e.g. {examples}")
    return "\n".join(lines)