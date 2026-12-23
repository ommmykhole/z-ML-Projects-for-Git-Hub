-- =============================================================================
-- Olist Brazilian E-Commerce SQL Analytics Project
-- Database: MySQL 8+ (olist_db)
-- Author: Om Khole (GitHub: OmmmyKhole)
-- Dataset: Brazilian E-Commerce Public Dataset by Olist (7 normalized tables)
--
-- Scope & Conventions:
--   * Revenue, category, retention, delivery, and reconciliation queries filter
--     to order_status = 'delivered' for metric consistency across analyses.
--   * Bonus 2 (Payment Methods) scans all payment records across all order
--     statuses to audit payment types (including 3 'not_defined' rows).
--   * Money columns loaded via Pandas default to DOUBLE; production schemas
--     should use DECIMAL(10, 2) to eliminate floating-point drift.
--   * Comments use ANSI '-- ' syntax for cross-database portability.
-- =============================================================================

USE olist_db;

-- =============================================================================
-- 0. SCHEMA INSPECTION & DATA QUALITY AUDITS
-- =============================================================================

-- 0.1 Schema Summary (tables, column counts, and ordered column names)
SELECT
    TABLE_NAME AS table_name,
    COUNT(*) AS total_columns,
    GROUP_CONCAT(COLUMN_NAME ORDER BY ORDINAL_POSITION SEPARATOR ', ') AS column_names
FROM information_schema.columns
WHERE TABLE_SCHEMA = 'olist_db'
GROUP BY TABLE_NAME
ORDER BY TABLE_NAME;

-- Audit 1: Order Status Distribution (99,441 total orders; 96,478 delivered = 97.02%)
SELECT
    order_status,
    COUNT(*) AS total_orders,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS percentage_share
FROM orders
GROUP BY order_status
ORDER BY total_orders DESC;

-- Audit 2: Delivered Orders Missing Customer Delivery Timestamp (Result: 8 orders)
SELECT
    COUNT(*) AS invalid_delivered_orders
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NULL;


-- =============================================================================
-- Q1. MONTHLY REVENUE, ORDER VOLUME, AOV & MoM GROWTH (DELIVERED ORDERS)
-- Note: 2016-11 is absent from delivered orders (gap in LAG window between
-- 2016-10 and 2016-12), and 2016-09/2016-12 contain only 1 order each.
-- =============================================================================
WITH monthly_data AS (
    SELECT
        DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS order_month,
        COUNT(DISTINCT o.order_id) AS total_orders,
        SUM(COALESCE(oi.price, 0)) AS item_revenue,
        SUM(COALESCE(oi.freight_value, 0)) AS freight_revenue,
        SUM(COALESCE(oi.price, 0) + COALESCE(oi.freight_value, 0)) AS total_revenue
    FROM orders o
    JOIN order_items oi
        ON o.order_id = oi.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m')
),
monthly_lag AS (
    SELECT
        order_month,
        total_orders,
        item_revenue,
        freight_revenue,
        total_revenue,
        LAG(total_revenue) OVER (ORDER BY order_month) AS previous_revenue
    FROM monthly_data
)
SELECT
    order_month,
    total_orders,
    ROUND(item_revenue, 2) AS item_revenue,
    ROUND(freight_revenue, 2) AS freight_revenue,
    ROUND(total_revenue, 2) AS total_revenue,
    ROUND(total_revenue / NULLIF(total_orders, 0), 2) AS aov,
    ROUND(
        (total_revenue - previous_revenue) * 100.0 / NULLIF(previous_revenue, 0),
        2
    ) AS mom_growth_pct
FROM monthly_lag
ORDER BY order_month;


-- =============================================================================
-- Q2. TOP 10 ENGLISH PRODUCT CATEGORIES BY ITEM REVENUE (DELIVERED ORDERS)
-- Note: LEFT JOIN preserves all delivered items (total matches Q1 item_revenue:
-- R$ 13,221,498.11). COALESCE falls back to Portuguese name before 'uncategorized'.
-- Window share is calculated BEFORE LIMIT 10 so denominator stays complete.
-- =============================================================================
WITH category_data AS (
    SELECT
        COALESCE(
            ct.product_category_name_english,
            p.product_category_name,
            'uncategorized'
        ) AS category_english,
        COUNT(DISTINCT o.order_id) AS total_orders,
        COUNT(*) AS total_items_sold,
        SUM(COALESCE(oi.price, 0)) AS item_revenue
    FROM orders o
    JOIN order_items oi
        ON o.order_id = oi.order_id
    LEFT JOIN products p
        ON oi.product_id = p.product_id
    LEFT JOIN category_translation ct
        ON p.product_category_name = ct.product_category_name
    WHERE o.order_status = 'delivered'
    GROUP BY
        COALESCE(
            ct.product_category_name_english,
            p.product_category_name,
            'uncategorized'
        )
),
category_share AS (
    SELECT
        category_english,
        total_orders,
        total_items_sold,
        item_revenue AS raw_item_revenue,
        ROUND(item_revenue, 2) AS item_revenue,
        ROUND(
            item_revenue * 100.0 / NULLIF(SUM(item_revenue) OVER (), 0),
            2
        ) AS revenue_share_pct
    FROM category_data
)
SELECT
    category_english,
    total_orders,
    total_items_sold,
    item_revenue,
    revenue_share_pct
FROM category_share
ORDER BY raw_item_revenue DESC, category_english ASC
LIMIT 10;

-- Q2 Audit: Unmapped & Untranslated Categories + Item Revenue Reconciliation
SELECT
    COUNT(DISTINCT CASE WHEN p.product_category_name IS NULL THEN oi.product_id END) AS null_cat_products,
    SUM(CASE WHEN p.product_category_name IS NULL THEN 1 ELSE 0 END) AS null_cat_items,
    SUM(
        CASE
            WHEN p.product_category_name IS NOT NULL
             AND ct.product_category_name_english IS NULL
            THEN 1
            ELSE 0
        END
    ) AS untranslated_items,
    ROUND(SUM(COALESCE(oi.price, 0)), 2) AS total_item_revenue_check
FROM orders o
JOIN order_items oi
    ON o.order_id = oi.order_id
LEFT JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
WHERE o.order_status = 'delivered';


-- =============================================================================
-- Q3. STATE-WISE UNIQUE CUSTOMERS & REPEAT CUSTOMER RATE (DELIVERED ORDERS)
-- Note: Uses customer_unique_id (NOT customer_id, which changes per order).
-- =============================================================================
WITH customer_data AS (
    SELECT
        c.customer_unique_id,
        c.customer_state,
        COUNT(DISTINCT o.order_id) AS delivered_orders
    FROM orders o
    JOIN customers c
        ON o.customer_id = c.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id, c.customer_state
)
SELECT
    customer_state,
    COUNT(DISTINCT customer_unique_id) AS total_unique_customers,
    SUM(delivered_orders) AS total_delivered_orders,
    SUM(CASE WHEN delivered_orders > 1 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(
        SUM(CASE WHEN delivered_orders > 1 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(DISTINCT customer_unique_id), 0),
        2
    ) AS repeat_customer_rate_pct
FROM customer_data
GROUP BY customer_state
ORDER BY total_unique_customers DESC, customer_state ASC;

-- Q3 Audit: Cross-State Customers Check (Result: 37 customers ordered from >1 state)
SELECT
    COUNT(*) AS cross_state_customers
FROM (
    SELECT c.customer_unique_id
    FROM orders o
    JOIN customers c
        ON o.customer_id = c.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
    HAVING COUNT(DISTINCT c.customer_state) > 1
) AS cross_state_sub;


-- =============================================================================
-- Q4. TOP 3 ENGLISH CATEGORIES IN TOP 5 STATES BY ITEM REVENUE
-- Optimized single-pass base scan: aggregates state x category once, then
-- derives top_states from that CTE to avoid rescanning orders/order_items.
-- =============================================================================
WITH category_data AS (
    SELECT
        c.customer_state,
        COALESCE(
            ct.product_category_name_english,
            p.product_category_name,
            'uncategorized'
        ) AS category_english,
        COUNT(DISTINCT o.order_id) AS total_orders,
        SUM(COALESCE(oi.price, 0)) AS item_revenue
    FROM orders o
    JOIN customers c
        ON o.customer_id = c.customer_id
    JOIN order_items oi
        ON o.order_id = oi.order_id
    LEFT JOIN products p
        ON oi.product_id = p.product_id
    LEFT JOIN category_translation ct
        ON p.product_category_name = ct.product_category_name
    WHERE o.order_status = 'delivered'
    GROUP BY
        c.customer_state,
        COALESCE(
            ct.product_category_name_english,
            p.product_category_name,
            'uncategorized'
        )
),
top_states AS (
    SELECT
        customer_state,
        SUM(item_revenue) AS state_total_revenue
    FROM category_data
    GROUP BY customer_state
    ORDER BY state_total_revenue DESC, customer_state ASC
    LIMIT 5
),
ranked_categories AS (
    SELECT
        cd.customer_state,
        cd.category_english,
        cd.total_orders,
        cd.item_revenue,
        ts.state_total_revenue,
        ROW_NUMBER() OVER (
            PARTITION BY cd.customer_state
            ORDER BY cd.item_revenue DESC, cd.category_english ASC
        ) AS category_rank
    FROM category_data cd
    INNER JOIN top_states ts
        ON cd.customer_state = ts.customer_state
)
SELECT
    customer_state,
    category_rank,
    category_english,
    total_orders,
    ROUND(item_revenue, 2) AS item_revenue,
    ROUND(item_revenue * 100.0 / NULLIF(state_total_revenue, 0), 2) AS state_share_pct
FROM ranked_categories
WHERE category_rank <= 3
ORDER BY state_total_revenue DESC, customer_state ASC, category_rank ASC;


-- =============================================================================
-- Q5. DELIVERY DELAY BUCKETS VS. REVIEW SCORE & 1-STAR RATE
-- Metric definitions:
--   * avg_review_score = mean of order-level average review scores.
--   * one_star_pct     = % of REVIEWED orders with at least one 1-star review.
--   * delay_days       = calendar day difference via DATEDIFF(delivered, estimated).
-- =============================================================================

-- Q5 Audit: Multi-Review Orders Check (Result: 547 orders have >1 review row)
SELECT
    COUNT(*) AS multi_review_orders
FROM (
    SELECT order_id
    FROM reviews
    GROUP BY order_id
    HAVING COUNT(*) > 1
) AS dup_reviews;

WITH review_data AS (
    SELECT
        order_id,
        AVG(review_score) AS avg_review_score,
        MIN(review_score) AS min_review_score
    FROM reviews
    GROUP BY order_id
),
delay_calc AS (
    SELECT
        o.order_id,
        DATEDIFF(
            o.order_delivered_customer_date,
            o.order_estimated_delivery_date
        ) AS delay_days,
        r.avg_review_score,
        r.min_review_score
    FROM orders o
    LEFT JOIN review_data r
        ON o.order_id = r.order_id
    WHERE o.order_status = 'delivered'
      AND o.order_delivered_customer_date IS NOT NULL
      AND o.order_estimated_delivery_date IS NOT NULL
),
delivery_data AS (
    SELECT
        order_id,
        CASE
            WHEN delay_days <= 0 THEN 'Early/On-time'
            WHEN delay_days BETWEEN 1 AND 3 THEN '1-3 Days Late'
            WHEN delay_days BETWEEN 4 AND 7 THEN '4-7 Days Late'
            ELSE '7+ Days Late'
        END AS delivery_bucket,
        avg_review_score,
        min_review_score
    FROM delay_calc
),
bucket_data AS (
    SELECT
        delivery_bucket,
        COUNT(*) AS total_orders,
        COUNT(avg_review_score) AS reviewed_orders,
        AVG(avg_review_score) AS avg_review_score,
        SUM(CASE WHEN min_review_score = 1 THEN 1 ELSE 0 END) AS one_star_orders
    FROM delivery_data
    GROUP BY delivery_bucket
)
SELECT
    delivery_bucket,
    total_orders,
    reviewed_orders,
    ROUND(total_orders * 100.0 / SUM(total_orders) OVER (), 2) AS order_share_pct,
    ROUND(avg_review_score, 2) AS avg_review_score,
    ROUND(one_star_orders * 100.0 / NULLIF(reviewed_orders, 0), 2) AS one_star_pct
FROM bucket_data
ORDER BY
    CASE delivery_bucket
        WHEN 'Early/On-time' THEN 1
        WHEN '1-3 Days Late' THEN 2
        WHEN '4-7 Days Late' THEN 3
        WHEN '7+ Days Late' THEN 4
    END;


-- =============================================================================
-- Q6. ORDER ITEMS VS. PAYMENTS RECONCILIATION (FAN-OUT TRAP PREVENTION)
-- Aggregates order_items and payments separately at order_id grain before
-- joining onto delivered orders spine. Uses +/- 0.01 rounding tolerance and
-- excludes double-missing rows from matched_orders.
-- =============================================================================
WITH items_agg AS (
    SELECT
        order_id,
        SUM(COALESCE(price, 0) + COALESCE(freight_value, 0)) AS order_value
    FROM order_items
    GROUP BY order_id
),
payments_agg AS (
    SELECT
        order_id,
        SUM(COALESCE(payment_value, 0)) AS payment_value
    FROM payments
    GROUP BY order_id
),
order_data AS (
    SELECT
        o.order_id,
        CASE WHEN i.order_id IS NULL THEN 1 ELSE 0 END AS missing_items,
        CASE WHEN p.order_id IS NULL THEN 1 ELSE 0 END AS missing_payment,
        COALESCE(i.order_value, 0) AS item_value,
        COALESCE(p.payment_value, 0) AS paid_value
    FROM orders o
    LEFT JOIN items_agg i
        ON o.order_id = i.order_id
    LEFT JOIN payments_agg p
        ON o.order_id = p.order_id
    WHERE o.order_status = 'delivered'
),
final_data AS (
    SELECT
        missing_items,
        missing_payment,
        item_value,
        paid_value,
        paid_value - item_value AS diff
    FROM order_data
)
SELECT
    COUNT(*) AS total_delivered_orders,
    SUM(
        CASE
            WHEN ABS(diff) <= 0.01
             AND missing_items = 0
             AND missing_payment = 0
            THEN 1
            ELSE 0
        END
    ) AS matched_orders,
    SUM(CASE WHEN ABS(diff) > 0.01 THEN 1 ELSE 0 END) AS mismatched_orders,
    ROUND(
        SUM(CASE WHEN ABS(diff) > 0.01 THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(*), 0),
        2
    ) AS mismatch_pct,
    SUM(missing_items) AS missing_items_orders,
    SUM(missing_payment) AS missing_payment_orders,
    ROUND(SUM(item_value), 2) AS total_order_value,
    ROUND(SUM(paid_value), 2) AS total_payment_value,
    ROUND(SUM(diff), 2) AS net_diff
FROM final_data;

-- Q6 Diagnostic: Top 10 Largest Item-vs-Payment Discrepancies (Delivered Orders)
SELECT
    o.order_id,
    COALESCE(i.item_rows, 0) AS item_rows,
    COALESCE(p.payment_rows, 0) AS payment_rows,
    ROUND(COALESCE(i.order_value, 0), 2) AS item_value,
    ROUND(COALESCE(p.payment_value, 0), 2) AS paid_value,
    ROUND(COALESCE(p.payment_value, 0) - COALESCE(i.order_value, 0), 2) AS diff
FROM orders o
LEFT JOIN (
    SELECT
        order_id,
        COUNT(*) AS item_rows,
        SUM(COALESCE(price, 0) + COALESCE(freight_value, 0)) AS order_value
    FROM order_items
    GROUP BY order_id
) AS i
    ON o.order_id = i.order_id
LEFT JOIN (
    SELECT
        order_id,
        COUNT(*) AS payment_rows,
        SUM(COALESCE(payment_value, 0)) AS payment_value
    FROM payments
    GROUP BY order_id
) AS p
    ON o.order_id = p.order_id
WHERE o.order_status = 'delivered'
  AND ABS(COALESCE(p.payment_value, 0) - COALESCE(i.order_value, 0)) > 0.01
ORDER BY ABS(COALESCE(p.payment_value, 0) - COALESCE(i.order_value, 0)) DESC
LIMIT 10;


-- =============================================================================
-- BONUS 1. DELIVERY PIPELINE BOTTLENECK SPLIT (CALENDAR-DAY AVERAGES)
-- Note: DATEDIFF ignores time-of-day components; stage averages sum to 12.49
-- vs 12.50 total due to per-column rounding.
-- =============================================================================
SELECT
    ROUND(AVG(DATEDIFF(order_approved_at, order_purchase_timestamp)), 2) AS avg_purchase_to_approval_days,
    ROUND(AVG(DATEDIFF(order_delivered_carrier_date, order_approved_at)), 2) AS avg_approval_to_carrier_days,
    ROUND(AVG(DATEDIFF(order_delivered_customer_date, order_delivered_carrier_date)), 2) AS avg_carrier_to_customer_days,
    ROUND(AVG(DATEDIFF(order_delivered_customer_date, order_purchase_timestamp)), 2) AS avg_total_delivery_days
FROM orders
WHERE order_status = 'delivered'
  AND order_purchase_timestamp IS NOT NULL
  AND order_approved_at IS NOT NULL
  AND order_delivered_carrier_date IS NOT NULL
  AND order_delivered_customer_date IS NOT NULL;


-- =============================================================================
-- BONUS 2. PAYMENT METHODS & INSTALLMENT BEHAVIOR (ALL ORDER STATUSES)
-- Note: No payment_type filter applied so 'not_defined' rows (n = 3) remain
-- visible in the audit. Scans all 103,886 payment records (R$ 16,008,872.12).
-- =============================================================================
SELECT
    COALESCE(payment_type, 'NULL') AS payment_type,
    COUNT(*) AS total_payments,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS payment_share_pct,
    ROUND(SUM(COALESCE(payment_value, 0)), 2) AS total_payment_value,
    ROUND(AVG(payment_installments), 2) AS avg_installments
FROM payments
GROUP BY COALESCE(payment_type, 'NULL')
ORDER BY total_payments DESC;


