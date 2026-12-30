# Data Analyst Agent

Upload a CSV, ask a question in plain English, and get the answer as a short explanation, a chart and a table.

The agent writes a DuckDB SQL query with an LLM (through OpenRouter), checks that the query is safe, runs it, and explains the result. If a query fails, it reads the error and tries again, up to three times.

![Answer with chart and table](image_4.png)

## Features

- Plain-English questions on any CSV up to 20 MB
- Read-only by design: one `SELECT` per question, no file access, a 10-second time limit and a row limit
- Automatic line or bar charts with Plotly
- The generated SQL is returned with every answer

## Run

```bash
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env         # macOS/Linux: cp .env.example .env
```

Put your OpenRouter key in `.env`, then:

```bash
python generate_sample_data.py   # optional: creates sales.csv to try
uvicorn main:app --reload
```

Open http://127.0.0.1:8000.

## Structure

- `main.py`: FastAPI routes (`/`, `/upload`, `/ask`)
- `agent.py`: prompts, SQL safety check, retry loop, explanation
- `data_loader.py`: loads the CSV into in-memory DuckDB and describes its columns
- `chart.py`: picks a chart for the result
- `index.html`: the page
- `test_safety.py`: checks which queries are allowed; the other `test_*.py` scripts need `sales.csv` or an API key
