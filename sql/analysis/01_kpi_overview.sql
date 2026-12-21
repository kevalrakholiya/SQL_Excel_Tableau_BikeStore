-- Headline KPIs for the executive dashboard
-- columns: total_revenue, net_revenue, total_units, orders, customers, avg_order_value
-- Revenue is gross (as on the dashboard); net_revenue applies line discounts.
SELECT
    sum(ol.revenue)                                     AS total_revenue,
    (SELECT round(sum(quantity * list_price * (1 - discount)), 2)
       FROM sales.order_items)                          AS net_revenue,
    sum(ol.total_units)::BIGINT                         AS total_units,
    count(DISTINCT ol.order_id)                         AS orders,
    (SELECT count(DISTINCT customer_id) FROM sales.orders) AS customers,
    round(sum(ol.revenue) / count(DISTINCT ol.order_id), 2) AS avg_order_value
FROM analytics.order_lines AS ol;
