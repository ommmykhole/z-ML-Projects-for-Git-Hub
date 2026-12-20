import duckdb
from typing import Optional

CSV_PATH = "retail_store_inventory (1).csv"

# In-memory DuckDB connection
con = duckdb.connect(database=":memory:")

# Cleaned View create karaycha (Ekda startup la)
con.execute(f"""
    CREATE OR REPLACE VIEW retail_clean AS
    SELECT
        CAST("Date" AS DATE) AS dt,
        EXTRACT(YEAR FROM CAST("Date" AS DATE)) AS year,
        EXTRACT(MONTH FROM CAST("Date" AS DATE)) AS month_num,
        STRFTIME(CAST("Date" AS DATE), '%B') AS month_name,
        "Store ID" AS store_id,
        "Product ID" AS product_id,
        "Category" AS category,
        "Region" AS region,
        "Inventory Level" AS inventory_level,
        "Units Sold" AS units_sold,
        "Units Ordered" AS units_ordered,
        GREATEST("Demand Forecast", 0) AS demand_forecast,
        "Price" AS price,
        "Discount" AS discount,
        "Weather Condition" AS weather,
        "Holiday/Promotion" AS is_promo,
        "Competitor Pricing" AS comp_price,
        "Seasonality" AS seasonality,
        ("Price" * (1 - "Discount" / 100.0) * "Units Sold") AS net_revenue,
        ("Price" - "Competitor Pricing") AS price_gap,
        CASE 
            WHEN "Units Sold" > 0 
            THEN (1 - ABS("Units Sold" - GREATEST("Demand Forecast", 0)) / "Units Sold") * 100
            ELSE NULL 
        END AS forecast_accuracy
    FROM read_csv_auto('{CSV_PATH}')
    WHERE EXTRACT(YEAR FROM CAST("Date" AS DATE)) < 2024
""")


def build_where_clause(year: Optional[int], region: Optional[str], category: Optional[str]):
    conditions = ["1=1"]
    params = []
    if year:
        conditions.append("year = ?")
        params.append(year)
    if region and region != "All":
        conditions.append("region = ?")
        params.append(region)
    if category and category != "All":
        conditions.append("category = ?")
        params.append(category)
    return " AND ".join(conditions), params


def fetch_dicts(query: str, params: list):
    rel = con.execute(query, params)
    cols = [desc[0] for desc in rel.description]
    return [dict(zip(cols, row)) for row in rel.fetchall()]


def get_filter_options():
    years = [r[0] for r in con.execute("SELECT DISTINCT year FROM retail_clean ORDER BY year").fetchall()]
    regions = [r[0] for r in con.execute("SELECT DISTINCT region FROM retail_clean ORDER BY region").fetchall()]
    categories = [r[0] for r in con.execute("SELECT DISTINCT category FROM retail_clean ORDER BY category").fetchall()]
    return {"years": years, "regions": regions, "categories": categories}


def get_page1_data(year: Optional[int], region: Optional[str], category: Optional[str]):
    where, params = build_where_clause(year, region, category)

    # 1. KPIs
    kpi_row = fetch_dicts(f"""
        SELECT
            ROUND(SUM(net_revenue), 2) AS total_net_revenue,
            CAST(SUM(units_sold) AS BIGINT) AS total_units_sold,
            CAST(SUM(units_ordered) AS BIGINT) AS total_units_ordered,
            ROUND(AVG(inventory_level), 2) AS avg_inventory,
            ROUND(AVG(forecast_accuracy), 2) AS avg_forecast_accuracy,
            COUNT(DISTINCT product_id) AS total_products
        FROM retail_clean WHERE {where}
    """, params)[0]

    # 2. Monthly Trend (2022 vs 2023)
    monthly_trend = fetch_dicts(f"""
        SELECT year, month_num, month_name, SUM(units_sold) AS units_sold, ROUND(SUM(net_revenue), 2) AS net_revenue
        FROM retail_clean WHERE {where}
        GROUP BY year, month_num, month_name
        ORDER BY year, month_num
    """, params)

    # 3. Category Performance
    category_perf = fetch_dicts(f"""
        SELECT category, SUM(units_sold) AS units_sold, ROUND(SUM(net_revenue), 2) AS net_revenue
        FROM retail_clean WHERE {where}
        GROUP BY category ORDER BY net_revenue DESC
    """, params)

    # 4. Avg Price vs Competitor Price
    price_comp = fetch_dicts(f"""
        SELECT category, ROUND(AVG(price), 2) AS avg_price, ROUND(AVG(comp_price), 2) AS avg_comp_price
        FROM retail_clean WHERE {where}
        GROUP BY category ORDER BY avg_price DESC
    """, params)

    # 5. Top 5 High & Bottom 5 Low Discount Products
    discount_extremes = fetch_dicts(f"""
        WITH prod_disc AS (
            SELECT product_id, ROUND(AVG(discount), 2) AS avg_discount
            FROM retail_clean WHERE {where}
            GROUP BY product_id
        )
        (SELECT product_id, avg_discount, 'High Discount' AS group_type FROM prod_disc ORDER BY avg_discount DESC LIMIT 5)
        UNION ALL
        (SELECT product_id, avg_discount, 'Low Discount' AS group_type FROM prod_disc ORDER BY avg_discount ASC LIMIT 5)
    """, params)

    # 6. Seasonality Sales
    seasonality = fetch_dicts(f"""
        SELECT seasonality, SUM(units_sold) AS units_sold, ROUND(SUM(net_revenue), 2) AS net_revenue
        FROM retail_clean WHERE {where}
        GROUP BY seasonality ORDER BY units_sold DESC
    """, params)

    return {
        "kpis": kpi_row,
        "monthly_trend": monthly_trend,
        "category_performance": category_perf,
        "price_comparison": price_comp,
        "discount_extremes": discount_extremes,
        "seasonality_sales": seasonality,
    }


def get_page2_data(year: Optional[int], region: Optional[str], category: Optional[str]):
    where, params = build_where_clause(year, region, category)

    # 1. Region-wise Net Revenue
    region_rev = fetch_dicts(f"""
        SELECT region, ROUND(SUM(net_revenue), 2) AS net_revenue, SUM(units_sold) AS units_sold
        FROM retail_clean WHERE {where}
        GROUP BY region ORDER BY net_revenue DESC
    """, params)

    # 2. Category x Weather Heatmap
    heatmap = fetch_dicts(f"""
        SELECT category, weather, SUM(units_sold) AS units_sold
        FROM retail_clean WHERE {where}
        GROUP BY category, weather
    """, params)

    # 3. Actual vs Demand Forecast
    forecast = fetch_dicts(f"""
        SELECT category, SUM(units_sold) AS actual_units, ROUND(SUM(demand_forecast), 2) AS forecast_units,
               ROUND(AVG(forecast_accuracy), 2) AS accuracy_pct
        FROM retail_clean WHERE {where}
        GROUP BY category ORDER BY accuracy_pct DESC
    """, params)

    # 4. Discount Slab vs Net Revenue & Units
    discount_impact = fetch_dicts(f"""
        SELECT discount, SUM(units_sold) AS units_sold, ROUND(SUM(net_revenue), 2) AS net_revenue
        FROM retail_clean WHERE {where}
        GROUP BY discount ORDER BY discount ASC
    """, params)

    # 5. Competitor Price Gap vs Avg Sales
    price_gap = fetch_dicts(f"""
        SELECT
            CASE
                WHEN price_gap < -2.5 THEN 'Much Cheaper (<-2.5)'
                WHEN price_gap < 0 THEN 'Slightly Cheaper (-2.5 to 0)'
                WHEN price_gap <= 2.5 THEN 'Slightly Expensive (0 to 2.5)'
                ELSE 'Much Expensive (>2.5)'
            END AS gap_bucket,
            ROUND(AVG(units_sold), 2) AS avg_units_sold
        FROM retail_clean WHERE {where}
        GROUP BY gap_bucket
    """, params)

    return {
        "region_revenue": region_rev,
        "weather_category_heatmap": heatmap,
        "actual_vs_forecast": forecast,
        "discount_impact": discount_impact,
        "price_gap_sales": price_gap,
    }


def get_page3_recommendations(year: Optional[int], region: Optional[str], category: Optional[str]):
    where, params = build_where_clause(year, region, category)

    # Dynamic metrics fetch karayche
    promo_stats = fetch_dicts(f"""
        SELECT is_promo, ROUND(AVG(units_sold), 2) AS avg_sales
        FROM retail_clean WHERE {where} GROUP BY is_promo
    """, params)
    promo_map = {row["is_promo"]: row["avg_sales"] for row in promo_stats}
    normal_avg = promo_map.get(0, 1)
    promo_avg = promo_map.get(1, 0)
    promo_lift = round(((promo_avg - normal_avg) / normal_avg) * 100, 2) if normal_avg else 0

    worst_prod = fetch_dicts(f"""
        SELECT product_id, ROUND(AVG(forecast_accuracy), 2) AS acc
        FROM retail_clean WHERE {where}
        GROUP BY product_id ORDER BY acc ASC LIMIT 1
    """, params)[0]

    top_weather = fetch_dicts(f"""
        SELECT weather, category, SUM(units_sold) AS sales
        FROM retail_clean WHERE {where}
        GROUP BY weather, category ORDER BY sales DESC LIMIT 1
    """, params)[0]

    recommendations = [
        {
            "title": "Close Flat High-Discount Strategy",
            "priority": "High Impact",
            "metric_proof": "0% vs 20% discount shows minimal volume lift but cuts Net Revenue directly.",
            "action": "Shift flat 15–20% discounts to 0–5% tiers to protect profit margins."
        },
        {
            "title": "Audit Holiday & Promotion Budget",
            "priority": "High Impact",
            "metric_proof": f"Promo Sales Lift: {promo_lift}% (Normal: {normal_avg} vs Promo: {promo_avg} avg units).",
            "action": "Stop blanket holiday discounts; reallocate budget to targeted bundle offers."
        },
        {
            "title": "Avoid Competitor Price Wars",
            "priority": "Medium Impact",
            "metric_proof": "Near-zero correlation between Competitor Price Gap and Units Sold.",
            "action": "Match or price slightly above competitors instead of cutting prices unnecessarily."
        },
        {
            "title": "Weather-Based Stock Placement",
            "priority": "Medium Impact",
            "metric_proof": f"Top Weather-Category Combo: {top_weather['category']} during {top_weather['weather']} weather ({top_weather['sales']} units).",
            "action": "Pre-position inventory and front-store displays using local 7-day weather forecasts."
        },
        {
            "title": "Recalibrate Low-Accuracy Forecast Models",
            "priority": "High Impact",
            "metric_proof": f"Lowest Forecast Accuracy: {worst_prod['product_id']} at {worst_prod['acc']}%.",
            "action": f"Maintain extra safety stock for {worst_prod['product_id']} and bottom-5 products to prevent stockouts."
        }
    ]
    return {"recommendations": recommendations}