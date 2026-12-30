import os
import re
import threading
from datetime import date

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
)

# Change the model by setting MODEL in .env, or edit the default below
MODEL = os.getenv("MODEL", "meta-llama/llama-3.1-8b-instruct")

MAX_ATTEMPTS = 3
MAX_ROWS = 1000
TIMEOUT_SECONDS = 10

SYSTEM_PROMPT = """You are a data analyst who writes DuckDB SQL.

Rules:
- Write exactly ONE SQL query that answers the user's question.
- Use only the table and columns listed in the schema. Do not invent columns.
- Use the exact spelling of values shown in the examples.
- Use DuckDB syntax (for example date_trunc('month', order_date) for months).
- Every selected column must either be in GROUP BY or inside an aggregate function.
- For questions like "which X has the highest/lowest/most Y", GROUP BY X,
  aggregate Y (SUM, COUNT or AVG), then ORDER BY the aggregate. Never order raw rows.
- Always include the number you ranked or compared by (for example SUM(revenue) AS total_revenue) in the SELECT list, not just the label.
- For results over time, ORDER BY the date column ascending.
- Only write SELECT queries. Never modify data.
- Give columns clear aliases, and add LIMIT 100 unless the question needs all rows.
- Reply with ONLY the SQL query. No explanation and no markdown.

Today's date is {today}."""

EXPLAIN_PROMPT = """You are a data analyst explaining a query result to a non-technical reader.

Rules:
- Answer the user's question in 2-4 sentences of plain English.
- Use ONLY numbers that appear in the result. Never invent or estimate figures.
- Mention the key values (the top item, the total, the trend), and format large
  numbers with commas.
- If the result is empty, say that no matching data was found.
- Do not mention SQL, tables or columns."""


# ---------- Safety ----------

class UnsafeSQLError(Exception):
    pass


FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|truncate|copy|attach|detach|"
    r"pragma|install|load|export|import|call|set|vacuum|checkpoint)\b",
    re.IGNORECASE,
)
FILE_FUNCTIONS = re.compile(r"\b(read_\w+|\w+_scan|glob)\s*\(", re.IGNORECASE)


def validate_sql(sql: str) -> None:
    """Allow a single read-only SELECT query and nothing else."""
    cleaned = re.sub(r"'(?:[^']|'')*'", "''", sql)
    cleaned = re.sub(r'"[^"]*"', '"x"', cleaned)

    if ";" in cleaned:
        raise UnsafeSQLError("Only one SQL statement is allowed.")
    if not re.match(r"^\s*(select|with)\b", cleaned, re.IGNORECASE):
        raise UnsafeSQLError("Only SELECT queries are allowed.")
    if FORBIDDEN.search(cleaned):
        raise UnsafeSQLError("The query contains a forbidden keyword.")
    if FILE_FUNCTIONS.search(cleaned):
        raise UnsafeSQLError("File access functions are not allowed.")


# ---------- LLM ----------

def extract_sql(text: str) -> str:
    """Strip markdown fences or extra text the model may add around the SQL."""
    text = text.strip()
    fenced = re.search(r"```(?:sql)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if fenced:
        text = fenced.group(1).strip()
    return text.rstrip(";").strip()


def call_llm(messages: list) -> str:
    response = client.chat.completions.create(
        model=MODEL,
        temperature=0,
        messages=messages,
    )
    return response.choices[0].message.content


# ---------- Execution ----------

def run_query(con, sql: str):
    """Validate, then run the SQL with a timeout and a row limit."""
    validate_sql(sql)
    timer = threading.Timer(TIMEOUT_SECONDS, con.interrupt)
    timer.start()
    try:
        return con.execute(sql).fetchdf().head(MAX_ROWS)
    finally:
        timer.cancel()


# ---------- Explanation ----------

def explain_result(question: str, sql: str, result) -> str:
    if result is None or result.empty:
        table_text = "(no rows returned)"
    else:
        table_text = result.head(50).to_csv(index=False, float_format="%.2f")
        if len(result) > 50:
            table_text += f"\n(showing 50 of {len(result)} rows)"

    messages = [
        {"role": "system", "content": EXPLAIN_PROMPT},
        {"role": "user", "content": (
            f"Question: {question}\n\nSQL used:\n{sql}\n\nResult:\n{table_text}"
        )},
    ]
    return call_llm(messages).strip()


# ---------- The agent ----------

def ask(con, schema: str, question: str) -> dict:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT.format(today=date.today())},
        {"role": "user", "content": f"{schema}\n\nQuestion: {question}"},
    ]
    sql, error = "", None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        sql = extract_sql(call_llm(messages))
        try:
            result = run_query(con, sql)
            try:
                explanation = explain_result(question, sql, result)
            except Exception:
                explanation = "(Could not generate an explanation.)"
            return {"question": question, "sql": sql, "result": result,
                    "explanation": explanation, "attempts": attempt, "error": None}
        except Exception as e:
            error = str(e)
            messages.append({"role": "assistant", "content": sql})
            messages.append({
                "role": "user",
                "content": f"That query failed with this error:\n{error}\n\n"
                           "Fix it. Reply with ONLY the corrected SQL query.",
            })

    return {"question": question, "sql": sql, "result": None,
            "explanation": None, "attempts": MAX_ATTEMPTS, "error": error}