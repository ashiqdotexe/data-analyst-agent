import os
import webbrowser

from data_loader import load_csv, get_schema
from agent import ask
from chart import make_chart

con = load_csv("sales.csv")
schema = get_schema(con)

questions = [
    "Which region has the highest revenue?",
    "Show monthly revenue for 2026",
    "Total revenue by product category",
    "What is the total revenue?",
]

for i, q in enumerate(questions, start=1):
    print("=" * 60)
    print("Q:", q)
    out = ask(con, schema, q)

    if out["error"]:
        print("FAILED:", out["error"])
        continue

    print("SQL:", out["sql"])
    print(out["result"])

    fig = make_chart(out["result"], title=q)
    if fig is None:
        print("-> No chart for this result")
    else:
        path = os.path.abspath(f"chart_{i}.html")
        fig.write_html(path)
        print("-> Chart saved:", path)
        webbrowser.open("file://" + path)   