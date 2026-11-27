import json
import os
import pandas as pd
import plotly.io as pio
import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="Shivnetra AI Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize session state variables
if "session_data" not in st.session_state:
    st.session_state.session_data = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


def reset_session(new_session_data: dict) -> None:
    """Stores newly ingested dataset metadata and clears prior chat history."""
    st.session_state.session_data = new_session_data
    st.session_state.chat_history = []
    st.session_state.pending_question = None


def handle_api_error(response: requests.Response) -> str:
    """Extracts a clean error message from a failed FastAPI response."""
    try:
        return response.json().get("detail", response.text)
    except Exception:
        return response.text


def ask_backend(question: str) -> None:
    """Sends a natural language question to FastAPI and appends the response to chat history."""
    session_id = st.session_state.session_data["session_id"]
    st.session_state.chat_history.append({"role": "user", "content": question})

    with st.spinner("Analyzing data and generating insights..."):
        try:
            resp = requests.post(
                f"{API_BASE_URL}/ask",
                json={"session_id": session_id, "question": question},
                timeout=90,
            )
            if resp.status_code == 200:
                payload = resp.json()
                st.session_state.chat_history.append(
                    {
                        "role": "assistant",
                        "content": payload.get("answer_markdown", ""),
                        "sql_query": payload.get("sql_query"),
                        "chart_json": payload.get("chart_json"),
                        "data_table": payload.get("data_table", []),
                    }
                )
            else:
                st.session_state.chat_history.append(
                    {
                        "role": "assistant",
                        "content": f"**Query Error:** {handle_api_error(resp)}",
                    }
                )
        except requests.exceptions.ConnectionError:
            st.session_state.chat_history.append(
                {
                    "role": "assistant",
                    "content": "**Connection Error:** Unable to reach the backend server at `http://127.0.0.1:8000`.",
                }
            )


# --- SIDEBAR: DATA INGESTION ---
with st.sidebar:
    st.title("📊 Shivnetra AI")
    st.caption("Schema-Agnostic Dynamic Analytics Engine")
    st.divider()

    source_type = st.radio(
        "Select Data Source",
        options=["Upload File (CSV / Excel)", "Public Google Sheet URL"],
    )

    if source_type == "Upload File (CSV / Excel)":
        uploaded_file = st.file_uploader(
            "Choose a dataset",
            type=["csv", "tsv", "xlsx", "xls", "xlsm"],
        )
        if st.button("Analyze Uploaded File", type="primary", width="stretch"):
            if uploaded_file is None:
                st.warning("Please select a file first.")
            else:
                with st.spinner("Cleaning data and generating AI insights..."):
                    try:
                        files = {
                            "file": (
                                uploaded_file.name,
                                uploaded_file.getvalue(),
                                uploaded_file.type or "application/octet-stream",
                            )
                        }
                        resp = requests.post(f"{API_BASE_URL}/upload", files=files, timeout=90)
                        if resp.status_code == 200:
                            reset_session(resp.json())
                            st.success("Dataset processed successfully!")
                            st.rerun()
                        else:
                            st.error(handle_api_error(resp))
                    except requests.exceptions.ConnectionError:
                        st.error("Backend offline. Start FastAPI on port 8000 first.")
    else:
        sheet_url = st.text_input(
            "Google Sheet URL",
            placeholder="https://docs.google.com/spreadsheets/d/...",
        )
        if st.button("Connect Google Sheet", type="primary", width="stretch"):
            if not sheet_url.strip():
                st.warning("Please enter a valid Google Sheet URL.")
            else:
                with st.spinner("Fetching sheet and generating AI insights..."):
                    try:
                        resp = requests.post(
                            f"{API_BASE_URL}/connect-gsheet",
                            json={"sheet_url": sheet_url.strip()},
                            timeout=90,
                        )
                        if resp.status_code == 200:
                            reset_session(resp.json())
                            st.success("Google Sheet connected!")
                            st.rerun()
                        else:
                            st.error(handle_api_error(resp))
                    except requests.exceptions.ConnectionError:
                        st.error("Backend offline. Start FastAPI on port 8000 first.")

    # Active session status in sidebar
    if st.session_state.session_data:
        st.divider()
        meta = st.session_state.session_data
        st.markdown(f"**Active Session:** `{meta['session_id']}`")
        st.markdown(f"**Clean Rows:** `{meta['rows']:,}` | **Columns:** `{len(meta['columns'])}`")
        with st.expander("View Cleaned Columns"):
            st.write(meta["columns"])


# --- MAIN WORKSPACE ---
if not st.session_state.session_data:
    st.header("Dynamic AI Data Analyst")
    st.info(
        "Upload any CSV/Excel file or connect a public Google Sheet from the left sidebar "
        "to automatically clean your data, extract business insights, and ask questions in plain English."
    )
else:
    meta = st.session_state.session_data
    insights = meta.get("insights", {})

    # Top KPI Strip
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Clean Rows", f"{meta['rows']:,}")
    col2.metric("Detected Columns", len(meta["columns"]))
    col3.metric("Auto-Cleaning Actions", len(meta.get("cleaning_logs", [])))

    # Automated Dataset Overview & Insights
    with st.expander("Automated Dataset Overview & Key Insights", expanded=True):
        st.markdown(f"**Executive Summary:** {insights.get('summary', '')}")

        left_col, right_col = st.columns(2)
        with left_col:
            st.markdown("#### Key Business Insights")
            for item in insights.get("key_insights", []):
                st.markdown(f"- {item}")

        with right_col:
            st.markdown("#### Data Quality & Cleaning Alerts")
            for warn in insights.get("data_warnings", []):
                st.markdown(f"- ⚠️ {warn}")
            for log in meta.get("cleaning_logs", []):
                st.markdown(f"- ✅ {log}")

    # One-Click Starter Questions
    starter_qs = insights.get("starter_questions", [])
    if starter_qs:
        st.markdown("#### Suggested Questions")
        q_cols = st.columns(len(starter_qs))
        for idx, sq in enumerate(starter_qs):
            if q_cols[idx].button(sq, key=f"starter_{idx}", width="stretch"):
                st.session_state.pending_question = sq

    st.divider()
    st.subheader("Ask Your Data")

    # Render Chat History
    for msg_idx, msg in enumerate(st.session_state.chat_history):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

            if msg.get("chart_json"):
                fig = pio.from_json(msg["chart_json"])
                st.plotly_chart(fig, width="stretch", key=f"chart_{msg_idx}")

            if msg.get("sql_query") or msg.get("data_table"):
                with st.expander("View Executed SQL & Underlying Data"):
                    if msg.get("sql_query"):
                        st.code(msg["sql_query"], language="sql")
                    if msg.get("data_table"):
                        st.dataframe(pd.DataFrame(msg["data_table"]), width="stretch")

    # Handle Starter Question Click or Chat Input
    user_prompt = st.chat_input("Ask any analytical question about your dataset...")
    active_question = st.session_state.pending_question or user_prompt

    if active_question:
        st.session_state.pending_question = None
        ask_backend(active_question)
        st.rerun()