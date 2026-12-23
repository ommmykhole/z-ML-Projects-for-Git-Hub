# Olist Brazilian E-Commerce — End-to-End SQL Analytics

An end-to-end SQL analytics portfolio project analyzing **99,441+ orders** from the **Brazilian E-Commerce Public Dataset by Olist** (2016–2018). Built to answer practical business questions across revenue growth, product category performance, customer retention, delivery SLA impact on customer reviews, and financial reconciliation—while rigorously handling real-world SQL edge cases (fan-out joins, null propagation, duplicate reviews, and unmapped categories).

---

## Tech Stack & Workflow
- **Database:** MySQL (`olist_db`)
- **Ingestion:** Python (Pandas + SQLAlchemy) to load 7 normalized CSV tables into MySQL with indexing
- **Analysis:** Pure MySQL 8+ (CTEs, Window Functions, Aggregations, Reconciliation Checks)
- **Tables Used (7):** `orders`, `order_items`, `customers`, `payments`, `reviews`, `products`, `category_translation`

---

## Executive Summary & Key Findings

1. **Revenue Scale & Peak Month (`Q1`)**
   - Total delivered value reached **R$ 15,419,773.75** (`item_revenue`: **R$ 13,221,498.11** + freight).
   - **Peak month:** **November 2017** (Black Friday period) with **7,289 delivered orders** and **R$ 1,153,364.20** in total revenue (+53.55% MoM).
   - Steady run-rate throughout 2018 (~6,099–7,069 delivered orders/month; AOV typically **R$ 147–167**).

2. **Top Categories & Concentration (`Q2` & `Q4`)**
   - Top 5 categories by delivered item revenue: **health_beauty** (R$ 1.23M, **9.33%**), **watches_gifts** (R$ 1.17M, **8.82%**), **bed_bath_table** (R$ 1.02M, **7.74%**), **sports_leisure** (R$ 0.95M, **7.22%**), and **computers_accessories** (R$ 0.89M, **6.72%**).
   - The top 10 categories account for **~62.4%** of total delivered item revenue.
   - Regional preferences vary inside the Top 5 states: **SP** and **RS** are led by `bed_bath_table`, **RJ** by `watches_gifts`, **MG** by `health_beauty`, and **PR** by `sports_leisure`.

3. **Retention Challenge (`Q3`)**
   - Repeat purchase rates remain low across major markets: **SP** (**3.10%** across 39,156 unique customers), **RJ** (**3.25%**), **MG** (**2.89%**), **RS** (**3.04%**), and **PR** (**2.89%**).
   - Note: Correctly analyzed using `customer_unique_id` rather than `customer_id` (which is generated per order).

4. **Delivery Delays Severely Impact Reviews (`Q5`)**
   - **93.23%** of delivered orders arrived **Early/On-time**, earning an average review score of **4.29** and only **6.65%** 1-star reviews.
   - Just **1–3 days late** drops average rating by **1.00 full point** (**3.29** avg; **25.16%** 1-star).
   - **7+ days late** collapses average rating to **1.70** (**69.87%** 1-star reviews)—over **10x** higher 1-star rate than on-time deliveries.

5. **Logistics Bottleneck (`Bonus 1`)**
   - Average delivered order timeline is **12.50 calendar days**:
     - Purchase → Approval: **0.51 days**
     - Approval → Carrier Dispatch: **2.70 days**
     - **Carrier → Customer Delivery: 9.28 days (~74% of total delivery time)**
   - Primary optimization lever is last-mile/carrier transit time rather than payment approval.

6. **Items vs. Payments Reconciliation (`Q6`)**
   - Out of **96,478** delivered orders, **96,103 (99.61%)** matched within a `0.01` rounding tolerance (`missing_items_orders = 0`, `missing_payment_orders = 1`).
   - **375 orders (0.39%)** showed a discrepancy > R$ 0.01, resulting in a net difference of **+R$ 2,688.02** (`total_payment_value`: R$ 15,422,461.77 vs. `total_order_value`: R$ 15,419,773.75).

7. **Payment Mix (`Bonus 2`)**
   - Across all payment records: **Credit Card** dominates (**73.92%**, avg **3.51 installments**), followed by **Boleto** (**19.04%**), **Voucher** (**5.56%**), **Debit Card** (**1.47%**), and **not_defined** (3 rows, R$ 0.00).

---

## Data Quality Audit & Edge Cases Handled

| Check | Finding | How It Was Handled |
| --- | --- | --- |
| **Order Status Mix (`Audit 1`)** | 96,478 `delivered` (97.02%) out of 99,441 total orders | Filtered analytical queries (Q1–Q6, Bonus 1) to `order_status = 'delivered'` for consistency |
| **Missing Delivery Dates (`Audit 2`)** | 8 `delivered` orders have `NULL` `order_delivered_customer_date` | Excluded via `IS NOT NULL` in delivery/delay queries (`Q5`, `Bonus 1`) |
| **Early Partial Months (`Q1`)** | `2016-09` (1 order), `2016-12` (1 order), and missing `2016-11` gap | Documented clearly; `LAG()` compares consecutive *present* months, creating extreme early MoM % |
| **Unmapped Categories (`Q2`)** | 584 products (1,537 delivered items) have `NULL` category; 22 items untranslated | Used `LEFT JOIN` + `COALESCE(english, portuguese, 'uncategorized')` so zero revenue is dropped |
| **Customer ID Trap (`Q3`)** | `customer_id` is unique per order; **37** `customer_unique_id`s ordered across multiple states | Used `customer_unique_id` and ran a dedicated cross-state verification check |
| **Duplicate Reviews (`Q5`)** | **547** orders have >1 review row; some delivered orders have zero reviews | Pre-aggregated `reviews` at `order_id` grain and used `COUNT(avg_review_score)` as `one_star_pct` denominator |
| **Fan-Out Join Trap (`Q6`)** | Direct join of `order_items` × `payments` inflates totals on multi-item/multi-payment orders | Aggregated each table separately to `order_id` grain before `LEFT JOIN`ing onto `orders` |

---

## Repository Structure
```text
├── README.md
├── sql/
│   └── olist_analytics.sql
└── notebooks/
    └── load_olist_to_mysql.ipynb   # (Optional: Pandas -> MySQL ingestion)
```

---

## Resume-Ready Bullet Points
- **End-to-End SQL Analytics:** Built a MySQL analytics suite across 7 normalized Olist e-commerce tables (96,478 delivered orders; R$ 15.42M total value) using CTEs, window functions (`LAG`, `ROW_NUMBER`, `SUM OVER`), and defensive `NULL` handling.
- **Customer Experience & SLA Impact:** Quantified delivery delay impact across 96K+ orders, showing 1-star review rates jump **10.5x** (from **6.65%** on-time to **69.87%** at 7+ days late) and identifying carrier transit as **74%** (9.28 of 12.5 days) of total fulfillment time.
- **Financial Data Reconciliation:** Prevented multi-item/multi-payment fan-out traps by aggregating at `order_id` grain, reconciling **99.61%** of delivered orders within R$ 0.01 and isolating **375 mismatched orders** (+R$ 2,688.02 net diff) and 1 missing-payment anomaly.
- **Data Quality & Retention Insights:** Uncovered 584 uncategorized products, 547 multi-review orders, and 37 cross-state customers; analyzed repeat purchase rates using `customer_unique_id` across 27 states (SP peak at **3.10%** repeat rate across 39K+ customers).