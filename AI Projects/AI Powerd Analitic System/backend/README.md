# Shivnetra AI — Schema-Agnostic Dynamic Analytics Engine

An end-to-end, full-stack AI data analytics platform that ingests messy CSV, TSV, Excel files, or public Google Sheets, automatically cleans and normalizes them into Parquet format, and enables natural-language querying with self-healing DuckDB SQL and interactive Plotly visualizations.

---

## Key Capabilities

* **Hybrid Automated Data Cleaning (`ingestion.py`):** Automatically detects true header rows past title banners, strips currency symbols (`$`, `₹`) and formatting commas into numeric columns, removes trailing summary/total rows, normalizes column names to `snake_case`, and stores clean datasets in columnar `.parquet` format.
* **Privacy-First Metadata Profiling (`profiler.py`):** Uses DuckDB in-memory scans to extract column data types, null percentages, distinct counts, min/max ranges, and 3 sample rows—sending only a lightweight metadata profile to the LLM instead of raw client records.
* **Self-Healing Text-to-SQL Engine (`llm_engine.py` & `query_runner.py`):** Translates natural language questions into read-only (`SELECT` / `WITH`) DuckDB SQL queries enforced via Pydantic JSON schemas. If a generated query hits a DuckDB execution error, the error traceback is fed back to the LLM to automatically repair and re-run the query.
* **Crash-Free Dynamic Charts (`chart_builder.py`):** Generates interactive Plotly charts (Bar, Line, Pie, Scatter) aligned with the executed query output aliases.
* **Multi-Container Docker Architecture:** Orchestrates the FastAPI backend and Streamlit frontend cleanly via Docker Compose.

---

## System Architecture & Data Flow

1. **Ingestion & Cleaning:** Raw file (`.csv`, `.xlsx`, `.tsv`, or Google Sheet URL) is cleaned by Pandas and saved as `workspace/<session_id>/data.parquet`.
2. **Statistical Profiling:** DuckDB scans the Parquet file and builds a compact JSON schema profile.
3. **Automated Executive Insights:** Groq LLM (`qwen/qwen3.8-27b` primary, `openai/gpt-oss-120b` fallback) generates an executive summary, key business insights, data quality warnings, and starter questions.
4. **Natural Language Q&A:** User questions are converted into a validated `QueryPlan` (SQL + chart configuration), executed safely on DuckDB, visualized with Plotly, and summarized into grounded Markdown answers.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend API** | Python 3.12, FastAPI, Uvicorn, Pydantic |
| **Data & Query Engine** | DuckDB, Apache Parquet (`pyarrow`), Pandas, OpenPyXL |
| **AI & LLM Orchestration** | Groq API (`qwen/qwen3.8-27b`, `openai/gpt-oss-120b`) |
| **Frontend Dashboard** | Streamlit, Plotly |
| **Containerization** | Docker, Docker Compose |

---

## Project Structure

```text
AI Powerd Analitic System/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI endpoints & session cache
│   │   ├── schemas.py               # Pydantic structured output contracts
│   │   └── services/
│   │       ├── ingestion.py         # Hybrid cleaner & Parquet writer
│   │       ├── profiler.py          # DuckDB metadata & stats extractor
│   │       ├── llm_engine.py        # Groq prompts, fallback & grounding
│   │       ├── query_runner.py      # Read-only SQL guard & retry loop
│   │       └── chart_builder.py     # Dynamic Plotly figure generator
│   ├── .env.example                 # Environment variable template
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── app.py                       # Streamlit analytics dashboard
│   ├── Dockerfile
│   └── requirements.txt
├── docker-compose.yml               # Multi-container orchestration
├── .gitignore
└── README.md
```

---

## Quick Start (Docker Compose)

### 1. Configure Environment Variables
Create a `.env` file inside `backend/` using `backend/.env.example`:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=qwen/qwen3.8-27b
```

### 2. Build and Launch Containers
Run the following command from the project root directory:

```bash
docker compose up --build
```

* **Streamlit Dashboard:** `http://localhost:8501`
* **FastAPI Swagger Docs:** `http://localhost:8000/docs`

---

## Local Development Setup (Without Docker)

1. **Start Backend:**
   ```bash
   cd backend
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```

2. **Start Frontend (in a new terminal):**
   ```bash
   cd frontend
   pip install -r requirements.txt
   streamlit run app.py
   ```