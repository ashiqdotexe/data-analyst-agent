import json
import os
import uuid
from fastapi.responses import FileResponse
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent import ask
from chart import make_chart
from data_loader import get_schema, load_csv

UPLOAD_DIR = "uploads"
MAX_UPLOAD_MB = 20
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI(title="Data Analyst Agent")

# Lets a browser frontend call the API later
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory store: dataset_id -> {connection, schema, filename}
# (Fine for a project. A real product would use a database.)
DATASETS = {}


@app.get("/health")
def health():
    return {"status": "ok", "datasets": list(DATASETS.keys())}

@app.on_event("startup")
def load_demo_dataset():
    """If sales.csv exists, register it as dataset 'demo' for quick testing."""
    if os.path.exists("sales.csv"):
        con = load_csv("sales.csv")
        DATASETS["demo"] = {
            "con": con,
            "schema": get_schema(con),
            "filename": "sales.csv",
        }


class AskRequest(BaseModel):
    dataset_id: str
    question: str


def get_dataset(dataset_id: str) -> dict:
    ds = DATASETS.get(dataset_id)
    if ds is None:
        raise HTTPException(status_code=404, detail="Dataset not found. Upload a CSV first.")
    return ds


@app.get("/")
def home():
    return FileResponse("index.html")


@app.post("/upload")
def upload_csv(file: UploadFile = File(...)):
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a .csv file.")

    content = file.file.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File is larger than {MAX_UPLOAD_MB} MB.")

    dataset_id = uuid.uuid4().hex[:8]
    path = os.path.join(UPLOAD_DIR, f"{dataset_id}.csv")
    with open(path, "wb") as f:
        f.write(content)

    try:
        con = load_csv(path)
        schema = get_schema(con)
    except Exception as e:
        os.remove(path)
        raise HTTPException(status_code=400, detail=f"Could not read this CSV: {e}")

    DATASETS[dataset_id] = {"con": con, "schema": schema, "filename": file.filename}
    return {"dataset_id": dataset_id, "filename": file.filename, "schema": schema}


@app.get("/datasets/{dataset_id}/schema")
def dataset_schema(dataset_id: str):
    ds = get_dataset(dataset_id)
    return {"dataset_id": dataset_id, "filename": ds["filename"], "schema": ds["schema"]}


@app.post("/ask")
def ask_question(req: AskRequest):
    ds = get_dataset(req.dataset_id)

    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question is empty.")

    # A cursor gives each request its own connection to the same data
    con = ds["con"].cursor()
    out = ask(con, ds["schema"], question)

    if out["error"]:
        return {
            "question": question,
            "sql": out["sql"],
            "attempts": out["attempts"],
            "error": out["error"],
            "explanation": None,
            "columns": [],
            "rows": [],
            "chart": None,
        }

    result = out["result"]
    fig = make_chart(result, title=question)

    return {
        "question": question,
        "sql": out["sql"],
        "attempts": out["attempts"],
        "error": None,
        "explanation": out["explanation"],
        "columns": list(result.columns),
        "rows": json.loads(result.to_json(orient="records", date_format="iso")),
        "chart": json.loads(fig.to_json()) if fig else None,
    }