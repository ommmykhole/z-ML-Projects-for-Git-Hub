import pandas as pd
import plotly.express as px
from app.schemas import QueryPlan


def create_dynamic_chart(result_rows: list[dict], plan: QueryPlan) -> str | None:
    """
    Builds a Plotly visualization from SQL query results using the structured QueryPlan
    and returns the serialized Plotly JSON string, or None if no chart is applicable.
    """
    if not plan.needs_chart or not result_rows or len(result_rows) < 2:
        return None

    df = pd.DataFrame(result_rows)

    if not plan.x_col or not plan.y_col:
        return None
    if plan.x_col not in df.columns or plan.y_col not in df.columns:
        return None

    color_col = (
        plan.color_col
        if (plan.color_col and plan.color_col in df.columns)
        else None
    )

    if plan.chart_type == "bar":
        fig = px.bar(
            df,
            x=plan.x_col,
            y=plan.y_col,
            color=color_col,
            title=plan.chart_title,
        )
    elif plan.chart_type == "line":
        fig = px.line(
            df,
            x=plan.x_col,
            y=plan.y_col,
            color=color_col,
            title=plan.chart_title,
            markers=True,
        )
    elif plan.chart_type == "pie":
        fig = px.pie(
            df,
            names=plan.x_col,
            values=plan.y_col,
            title=plan.chart_title,
        )
    elif plan.chart_type == "scatter":
        fig = px.scatter(
            df,
            x=plan.x_col,
            y=plan.y_col,
            color=color_col,
            title=plan.chart_title,
        )
    else:
        return None

    fig.update_layout(
        template="plotly_dark",
        margin=dict(l=20, r=20, t=45, b=20),
    )
    return fig.to_json()