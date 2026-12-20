from pydantic import BaseModel
from typing import List, Dict, Any

class KPISummary(BaseModel):
    total_net_revenue: float
    total_units_sold: int
    total_units_ordered: int
    avg_inventory: float
    avg_forecast_accuracy: float
    total_products: int

class RecommendationCard(BaseModel):
    title: str
    priority: str
    metric_proof: str
    action: str

class Page1Response(BaseModel):
    kpis: KPISummary
    monthly_trend: List[Dict[str, Any]]
    category_performance: List[Dict[str, Any]]
    price_comparison: List[Dict[str, Any]]
    discount_extremes: List[Dict[str, Any]]
    seasonality_sales: List[Dict[str, Any]]

class Page2Response(BaseModel):
    region_revenue: List[Dict[str, Any]]
    weather_category_heatmap: List[Dict[str, Any]]
    actual_vs_forecast: List[Dict[str, Any]]
    discount_impact: List[Dict[str, Any]]
    price_gap_sales: List[Dict[str, Any]]

class Page3Response(BaseModel):
    recommendations: List[RecommendationCard]