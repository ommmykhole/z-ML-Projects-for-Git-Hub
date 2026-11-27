from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class AutoInsights(BaseModel):
    """Structured schema for automated initial dataset insights."""

    summary: str = Field(
        description="A concise 2-3 sentence overview describing what the dataset represents."
    )
    key_insights: List[str] = Field(
        description="4-5 actionable business trends, patterns, or notable findings from the data."
    )
    data_warnings: List[str] = Field(
        description="Alerts regarding missing values, duplicates, or potential data quality issues."
    )
    starter_questions: List[str] = Field(
        description="3 relevant analytical questions a business user can ask about this dataset."
    )


class QueryPlan(BaseModel):
    """Structured schema for translating natural language queries into DuckDB SQL and chart configs."""

    sql_query: str = Field(
        description="A valid, read-only DuckDB SQL query referencing the target Parquet file."
    )
    needs_chart: bool = Field(
        description="Set to True if the query result has 2 or more rows and benefits from visualization."
    )
    chart_type: Optional[Literal["bar", "line", "pie", "scatter"]] = Field(
        default=None,
        description="The optimal chart type based on the data structure."
    )
    x_col: Optional[str] = Field(
        default=None,
        description="Exact column name from the SQL output to map to the X-axis (or labels for pie)."
    )
    y_col: Optional[str] = Field(
        default=None,
        description="Exact column name from the SQL output to map to the Y-axis (or values for pie)."
    )
    color_col: Optional[str] = Field(
        default=None,
        description="Optional column name from the SQL output for color grouping/segmentation."
    )
    chart_title: Optional[str] = Field(
        default=None,
        description="A clear, descriptive title for the generated chart."
    )