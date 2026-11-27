import json
import re
import duckdb
from app.schemas import QueryPlan
from app.services.llm_engine import create_query_plan

FORBIDDEN_SQL_PATTERN = re.compile(
    r"\b(DROP|DELETE|INSERT|UPDATE|ALTER|CREATE|TRUNCATE|ATTACH|DETACH|COPY|EXPORT|IMPORT|INSTALL|LOAD)\b",
    re.IGNORECASE,
)


def validate_sql(sql: str) -> str:
    """Validates that the generated SQL query is strictly read-only."""
    cleaned = sql.strip().rstrip(";")
    upper_sql = cleaned.upper()

    if not (upper_sql.startswith("SELECT") or upper_sql.startswith("WITH")):
        raise ValueError("Only read-only SELECT or WITH SQL queries are permitted.")

    if FORBIDDEN_SQL_PATTERN.search(cleaned):
        raise ValueError("Unsafe SQL operation detected and blocked.")

    return cleaned


def run_duckdb_query(sql: str) -> list[dict]:
    """Executes a validated read-only SQL query in DuckDB and returns JSON-safe records."""
    safe_sql = validate_sql(sql)
    con = duckdb.connect()
    try:
        result_df = con.execute(safe_sql).df()
        return json.loads(result_df.to_json(orient="records", date_format="iso"))
    finally:
        con.close()


def execute_smart_query(
    user_question: str,
    profile: dict,
    parquet_path: str,
) -> tuple[QueryPlan, list[dict]]:
    """
    Plans and executes a natural language query against the Parquet dataset,
    with a single automatic self-healing retry if DuckDB raises an execution error.
    """
    plan = create_query_plan(user_question, profile, parquet_path)
    try:
        rows = run_duckdb_query(plan.sql_query)
        return plan, rows
    except Exception as first_error:
        fixed_plan = create_query_plan(
            user_question=user_question,
            profile=profile,
            parquet_path=parquet_path,
            error_feedback=str(first_error),
        )
        rows = run_duckdb_query(fixed_plan.sql_query)
        return fixed_plan, rows