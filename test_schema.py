from data_loader import load_csv, get_schema

con = load_csv("sales.csv")
print(get_schema(con))