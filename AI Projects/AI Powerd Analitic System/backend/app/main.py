import json
import os
import shutil
import tempfile
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.services.chart_builder import create_dynamic_chart
from app.services.ingestion import ingest_file, ingest_google_sheet
from app.services.llm_engine import generate_auto_insights, write_grounded_answer
from app.services.profiler import generate_data_profile
from app.services.query_runner import execute_smart_query

app = FastAPI(
    title="AI-Powered Dynamic Analytics Engine",
    description="Schema-agnostic analytics API supporting CSV, Excel, and Google Sheets with DuckDB and Gemini.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

WORKSPACE_DIR = "workspace"
os.makedirs(WORKSPACE_DIR, exist_ok=True)


class GSheetRequest(BaseModel):
    sheet_url: str


class AskRequest(BaseModel):
    session_id: str
    question: str


def _finalize_session(ingest_meta: dict) -> dict:
    """Profiles the ingested Parquet dataset, generates AI insights, and caches session artifacts."""
    session_id = ingest_meta["session_id"]
    parquet_path = ingest_meta["parquet_path"]
    session_dir = os.path.join(WORKSPACE_DIR, session_id)

    profile = generate_data_profile(parquet_path)
    insights = generate_auto_insights(profile)
    insights_dict = insights.model_dump()

    with open(os.path.join(session_dir, "profile.json"), "w", encoding="utf-8") as f:
        json.dump(profile, f, indent=2)

    with open(os.path.join(session_dir, "insights.json"), "w", encoding="utf-8") as f:
        json.dump(insights_dict, f, indent=2)

    metadata = {
        "session_id": session_id,
        "rows": ingest_meta["rows"],
        "columns": ingest_meta["columns"],
        "cleaning_logs": ingest_meta["cleaning_logs"],
        "insights": insights_dict,
    }
    with open(os.path.join(session_dir, "session_meta.json"), "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    return metadata


@app.get("/")
def health_check():
    """Verifies that the FastAPI analytics server is running."""
    return {"status": "online", "service": "AI-Powered Dynamic Analytics Engine"}


@app.post("/upload")
async def upload_dataset(file: UploadFile = File(...)):
    """Accepts a CSV or Excel file, cleans it, profiles it, and returns automated insights."""
    suffix = os.path.splitext(file.filename or "")[1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        ingest_meta = ingest_file(tmp_path, file.filename or "data.csv", WORKSPACE_DIR)
        return _finalize_session(ingest_meta)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@app.post("/connect-gsheet")
def connect_google_sheet(payload: GSheetRequest):
    """Fetches a public Google Sheet, cleans it, profiles it, and returns automated insights."""
    try:
        ingest_meta = ingest_google_sheet(payload.sheet_url, WORKSPACE_DIR)
        return _finalize_session(ingest_meta)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/session/{session_id}")
def get_session(session_id: str):
    """Retrieves cached session metadata and auto-insights without re-running LLM calls."""
    meta_path = os.path.join(WORKSPACE_DIR, session_id, "session_meta.json")
    if not os.path.exists(meta_path):
        raise HTTPException(status_code=404, detail="Session not found. Please upload a dataset first.")

    with open(meta_path, "r", encoding="utf-8") as f:
        return json.load(f)


@app.post("/ask")
def ask_data(payload: AskRequest):
    """Executes a natural language analytical question and returns grounded text, SQL, and chart JSON."""
    session_dir = os.path.join(WORKSPACE_DIR, payload.session_id)
    parquet_path = os.path.join(session_dir, "data.parquet")
    profile_path = os.path.join(session_dir, "profile.json")

    if not os.path.exists(parquet_path) or not os.path.exists(profile_path):
        raise HTTPException(status_code=404, detail="Session not found. Please upload a dataset first.")

    try:
        with open(profile_path, "r", encoding="utf-8") as f:
            profile = json.load(f)

        plan, result_rows = execute_smart_query(payload.question, profile, parquet_path)
        chart_json = create_dynamic_chart(result_rows, plan)
        answer_md = write_grounded_answer(payload.question, plan.sql_query, result_rows)

        return {
            "answer_markdown": answer_md,
            "sql_query": plan.sql_query,
            "chart_json": chart_json,
            "data_table": result_rows,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))