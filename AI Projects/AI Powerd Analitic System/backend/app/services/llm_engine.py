import json
import os
import re
from dotenv import load_dotenv
from groq import Groq
from app.schemas import AutoInsights, QueryPlan

load_dotenv()

MODEL_NAME = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
BACKUP_MODEL = "openai/gpt-oss-120b"
client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def _clean_output(text: str) -> str:
    """Strips any reasoning <think> blocks so JSON and Markdown remain clean."""
    return re.sub(r"<think>.*?</think>", "", text or "", flags=re.DOTALL).strip()


def _chat_with_fallback(messages: list[dict], temperature: float, json_mode: bool = False) -> str:
    """Calls the primary Groq model and automatically falls back to the backup model on error."""
    kwargs = {"messages": messages, "temperature": temperature}
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    try:
        response = client.chat.completions.create(model=MODEL_NAME, **kwargs)
        return _clean_output(response.choices[0].message.content)
    except Exception:
        response = client.chat.completions.create(model=BACKUP_MODEL, **kwargs)
        return _clean_output(response.choices[0].message.content)


def generate_auto_insights(profile: dict) -> AutoInsights:
    """
    Generates initial dataset overview, key business insights, data quality warnings,
    and starter questions from the dataset metadata profile.
    """
    schema_json = json.dumps(AutoInsights.model_json_schema(), indent=2)
    prompt = f"""
    You are a senior business data analyst. Analyze the dataset profile below and generate
    clear, actionable insights for a business stakeholder.

    Dataset Profile:
    {json.dumps(profile, indent=2)}

    Return ONLY valid JSON matching this exact JSON Schema:
    {schema_json}

    Rules:
    - Rely strictly on the provided metrics and sample rows; do not guess or invent numbers.
    - Keep insights concise, practical, and easy to understand for a non-technical user.
    - Highlight any missing values, skewed distributions, or potential anomalies in data_warnings.
    """

    try:
        raw_json = _chat_with_fallback(
            messages=[
                {"role": "system", "content": "You are a precise data analyst that outputs strictly valid JSON."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            json_mode=True,
        )
        return AutoInsights.model_validate_json(raw_json)
    except Exception as e:
        cols = [c["column"] for c in profile.get("columns", [])]
        high_nulls = [
            f"{c['column']} ({c['null_percent']}% missing)"
            for c in profile.get("columns", [])
            if c.get("null_percent", 0) > 0
        ]
        return AutoInsights(
            summary=f"Dataset loaded successfully with {profile.get('total_rows', 0)} rows and {len(cols)} columns.",
            key_insights=[
                f"Detected columns: {', '.join(cols[:8])}.",
                "Dataset cleaned and stored in Parquet format for fast DuckDB SQL querying.",
            ],
            data_warnings=high_nulls or [f"AI auto-insights fallback triggered: {type(e).__name__}"],
            starter_questions=[
                f"Show the total count and breakdown by {cols[0]}" if cols else "Summarize this dataset",
                f"Show the top 5 records sorted by {cols[-1]}" if cols else "Show top 5 records",
            ],
        )


def create_query_plan(
    user_question: str,
    profile: dict,
    parquet_path: str,
    error_feedback: str = "",
) -> QueryPlan:
    """
    Translates a natural language user question into a read-only DuckDB SQL query
    and a structured chart configuration.
    """
    safe_path = parquet_path.replace("\\", "/")
    schema_json = json.dumps(QueryPlan.model_json_schema(), indent=2)
    retry_context = (
        f"\nNOTE: Your previous SQL query failed with this DuckDB error:\n{error_feedback}\n"
        "Fix the syntax, column names, or type casting and generate a valid query."
        if error_feedback
        else ""
    )

    prompt = f"""
    You are an expert DuckDB SQL engineer and data visualization specialist.
    User Question: "{user_question}"
    Target Parquet File Path: '{safe_path}'

    Dataset Schema & Sample Rows:
    {json.dumps(profile, indent=2)}
    {retry_context}

    Return ONLY valid JSON matching this exact JSON Schema:
    {schema_json}

    Strict Rules:
    1. Generate a valid, read-only DuckDB SQL query starting with SELECT or WITH.
    2. Always query directly from '{safe_path}' (e.g., SELECT col_a, SUM(col_b) AS total_b FROM '{safe_path}' GROUP BY col_a).
    3. Use exact column names from the Dataset Schema above. Wrap column names in double quotes if needed.
    4. Limit output rows to at most 25 using LIMIT 25 unless aggregating into fewer rows.
    5. Set needs_chart=True only when the result contains 2 or more rows and represents a comparison, trend, ranking, or distribution.
    6. Ensure x_col, y_col, and color_col match the exact output column aliases returned by your sql_query.
    """

    raw_json = _chat_with_fallback(
        messages=[
            {"role": "system", "content": "You are a DuckDB SQL and visualization planner that outputs strictly valid JSON."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
        json_mode=True,
    )
    return QueryPlan.model_validate_json(raw_json)


def write_grounded_answer(user_question: str, sql_query: str, result_rows: list[dict]) -> str:
    """
    Writes a clear, well-structured Markdown answer strictly grounded in the executed SQL results.
    """
    prompt = f"""
    You are a helpful business analytics assistant. Answer the user's question using ONLY
    the actual query results provided below.

    User Question: "{user_question}"
    Executed SQL Query: {sql_query}
    Actual Query Results (JSON):
    {json.dumps(result_rows[:25], indent=2)}

    Rules:
    - Use exact figures from the Actual Query Results; never estimate or hallucinate numbers.
    - Format numbers cleanly (e.g., commas for thousands, two decimal places for percentages/floats).
    - Use concise bullet points and bold text for key metrics.
    - If Actual Query Results is empty ([]), clearly state that no matching records were found.
    """

    return _chat_with_fallback(
        messages=[
            {"role": "system", "content": "You are a precise data analyst reporting exact figures in clean Markdown."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
        json_mode=False,
    )