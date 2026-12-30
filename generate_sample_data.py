import random
import pandas as pd

random.seed(42)

products = {
    "Laptop": ("Electronics", 900),
    "Phone": ("Electronics", 600),
    "Headphones": ("Electronics", 120),
    "Desk": ("Furniture", 250),
    "Chair": ("Furniture", 150),
    "Notebook": ("Stationery", 5),
    "Pen Set": ("Stationery", 12),
}
regions = ["Dhaka", "Chattogram", "Sylhet", "Rajshahi", "Khulna"]
segments = ["Consumer", "Corporate", "Small Business"]
dates = pd.date_range("2025-01-01", "2026-09-30")

rows = []
for i in range(1, 1501):
    product = random.choice(list(products))
    category, base_price = products[product]
    qty = random.randint(1, 10)
    price = round(base_price * random.uniform(0.9, 1.1), 2)
    rows.append({
        "order_id": i,
        "order_date": random.choice(dates).strftime("%Y-%m-%d"),
        "region": random.choice(regions),
        "product": product,
        "category": category,
        "customer_segment": random.choice(segments),
        "quantity": qty,
        "unit_price": price,
        "revenue": round(qty * price, 2),
    })

pd.DataFrame(rows).to_csv("sales.csv", index=False)
print("Created sales.csv with", len(rows), "rows")