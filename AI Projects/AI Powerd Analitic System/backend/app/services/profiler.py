import json
import duckdb
import pandas as pd


def generate_data_profile(parquet_path: str) -> dict:
    """
    Extracts schema metadata, summary statistics, and sample rows from a Parquet file
    using DuckDB so the LLM receives compact context instead of the full dataset.
    """
    safe_path = parquet_path.replace("\\", "/")
    con = duckdb.connect()

    try:
        # 1. Fetch total row count
        total_rows = int(con.execute(f"SELECT COUNT(*) FROM '{safe_path}'").fetchone()[0])

        # 2. Run DuckDB SUMMARIZE for fast column-level statistics
        summary_df = con.execute(f"SUMMARIZE SELECT * FROM '{safe_path}'").df()
        columns_meta: list[dict] = []

        for _, row in summary_df.iterrows():
            columns_meta.append(
                {
                    "column": str(row["column_name"]),
                    "type": str(row["column_type"]),
                    "min": None if pd.isna(row["min"]) else str(row["min"]),
                    "max": None if pd.isna(row["max"]) else str(row["max"]),
                    "approx_unique": int(row["approx_unique"]) if pd.notna(row["approx_unique"]) else None,
                    "null_percent": round(float(row["null_percentage"]), 2)
                    if pd.notna(row["null_percentage"])
                    else 0.0,
                }
            )

        # 3. Extract 3 sample rows to help the LLM understand formatting and values
        sample_df = con.execute(f"SELECT * FROM '{safe_path}' LIMIT 3").df()
        sample_rows = json.loads(sample_df.to_json(orient="records", date_format="iso"))

        return {
            "total_rows": total_rows,
            "columns": columns_meta,
            "sample_rows": sample_rows,
        }
    finally:
        con.close()