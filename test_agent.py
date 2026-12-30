from data_loader import load_csv, get_schema
from agent import ask

con = load_csv("sales.csv")
schema = get_schema(con)

questions = [
    "Which region has the highest revenue?",
    "Show monthly revenue for 2026",
    "Top 3 products by quantity sold in Dhaka",
    "Compare average order value across customer segments",
    "How many orders were placed in Antarctica?",
]

for q in questions:
    print("=" * 60)
    print("Q:", q)
    out = ask(con, schema, q)
    print("SQL:", out["sql"])
    print("Attempts:", out["attempts"])
    if out["error"]:
        print("FAILED:", out["error"])
    else:
        print(out["result"])
        print("\nEXPLANATION:", out["explanation"])