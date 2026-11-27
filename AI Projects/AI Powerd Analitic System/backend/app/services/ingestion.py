import os
import re
import uuid
import numpy as np
import pandas as pd


def auto_clean_dataframe(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """
    Automatically cleans messy tabular data by detecting headers, removing summary rows,
    sanitizing column names, parsing currency strings into numbers, and dropping duplicates.
    """
    logs: list[str] = []
    df = raw_df.copy()

    # 1. Drop completely empty rows and columns
    df = df.dropna(how="all").dropna(axis=1, how="all").reset_index(drop=True)

    if df.empty:
        raise ValueError("The uploaded file contains no valid data.")

    # 2. Detect the true header row within the first 15 rows
    best_header_idx = 0
    max_score = -1
    for i in range(min(15, len(df))):
        row_vals = df.iloc[i].dropna().astype(str).tolist()
        score = len(set(v.strip() for v in row_vals if not v.replace(".", "").isdigit()))
        if score > max_score:
            max_score = score
            best_header_idx = i

    df.columns = df.iloc[best_header_idx].astype(str).str.strip()
    df = df.iloc[best_header_idx + 1:].reset_index(drop=True)
    if best_header_idx > 0:
        logs.append(f"Skipped {best_header_idx} top title/blank rows and detected the main header.")

    # 3. Sanitize column names to be SQL-friendly
    clean_cols: list[str] = []
    seen: dict[str, int] = {}
    for idx, col in enumerate(df.columns):
        base = re.sub(r"[^a-zA-Z0-9]+", "_", str(col).strip().lower()).strip("_")
        if not base or base.startswith("unnamed") or base == "nan":
            base = f"col_{idx}"
        if base in seen:
            seen[base] += 1
            base = f"{base}_{seen[base]}"
        else:
            seen[base] = 0
        clean_cols.append(base)
    df.columns = clean_cols

    # 4. Remove bottom summary rows (e.g., 'Total', 'Grand Total', 'Sub Total')
    first_col = df.iloc[:, 0].astype(str).str.lower().str.strip()
    total_mask = first_col.str.contains(r"^(grand\s*)?total$|^sub\s*total$", regex=True, na=False)
    if total_mask.any():
        removed = int(total_mask.sum())
        df = df.loc[~total_mask].reset_index(drop=True)
        logs.append(f"Removed {removed} summary/total row(s) to prevent double-counting.")

    # 5. Normalize null tokens and cast currency/formatted strings into numeric columns
    null_tokens = {"-", "--", "n/a", "na", "nil", "null", "none", "", "nan", "<na>"}
    for col in df.columns:
        if pd.api.types.is_string_dtype(df[col]) or df[col].dtype == "object":
            series = df[col].astype("object").apply(
                lambda x: np.nan if pd.isna(x) or str(x).strip().lower() in null_tokens else str(x).strip()
            )
            df[col] = series

            non_null = series.dropna().astype(str)
            if len(non_null) > 0:
                cleaned_num = non_null.str.replace(r"[₹$,]|rs\.?|/-", "", case=False, regex=True).str.strip()
                converted = pd.to_numeric(cleaned_num, errors="coerce")
                if (converted.notna().sum() / len(non_null)) >= 0.80:
                    full_cleaned = (
                        series.fillna("")
                        .astype(str)
                        .str.replace(r"[₹$,]|rs\.?|/-", "", case=False, regex=True)
                        .str.strip()
                    )
                    df[col] = pd.to_numeric(full_cleaned, errors="coerce")
                    logs.append(f"Converted '{col}' from formatted text/currency into a numeric column.")

    # 6. Remove exact duplicate rows
    dups = int(df.duplicated().sum())
    if dups > 0:
        df = df.drop_duplicates().reset_index(drop=True)
        logs.append(f"Removed {dups} exact duplicate row(s).")

    return df, logs


def ingest_file(file_path: str, filename: str, workspace_dir: str = "workspace") -> dict:
    """Loads a CSV or Excel file, cleans it, and persists it as a Parquet dataset."""
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".csv":
        raw_df = pd.read_csv(file_path, header=None)
    elif ext in {".xlsx", ".xls"}:
        raw_df = pd.read_excel(file_path, header=None)
    else:
        raise ValueError("Unsupported file format. Please upload a .csv, .xlsx, or .xls file.")

    clean_df, cleaning_logs = auto_clean_dataframe(raw_df)
    session_id = str(uuid.uuid4())[:8]
    session_path = os.path.join(workspace_dir, session_id)
    os.makedirs(session_path, exist_ok=True)

    parquet_path = os.path.join(session_path, "data.parquet")
    clean_df.to_parquet(parquet_path, index=False)

    return {
        "session_id": session_id,
        "parquet_path": parquet_path,
        "rows": len(clean_df),
        "columns": list(clean_df.columns),
        "cleaning_logs": cleaning_logs,
    }


def ingest_google_sheet(sheet_url: str, workspace_dir: str = "workspace") -> dict:
    """Fetches a public Google Sheet via CSV export, cleans it, and saves it as Parquet."""
    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", sheet_url)
    if not match:
        raise ValueError("Invalid Google Sheets URL provided.")

    sheet_id = match.group(1)
    gid_match = re.search(r"gid=(\d+)", sheet_url)
    gid = gid_match.group(1) if gid_match else "0"
    csv_export_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"

    raw_df = pd.read_csv(csv_export_url, header=None)
    clean_df, cleaning_logs = auto_clean_dataframe(raw_df)

    session_id = str(uuid.uuid4())[:8]
    session_path = os.path.join(workspace_dir, session_id)
    os.makedirs(session_path, exist_ok=True)

    parquet_path = os.path.join(session_path, "data.parquet")
    clean_df.to_parquet(parquet_path, index=False)

    return {
        "session_id": session_id,
        "parquet_path": parquet_path,
        "rows": len(clean_df),
        "columns": list(clean_df.columns),
        "cleaning_logs": cleaning_logs,
    }