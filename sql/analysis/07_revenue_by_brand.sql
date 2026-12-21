-- Revenue / Brand
-- columns: brand_name, revenue, total_units, revenue_share_pct
SELECT
    ol.brand_name                AS brand_name,
    sum(ol.revenue)      AS revenue,
    sum(ol.total_units)::BIGINT AS total_units,
    round(100 * sum(ol.revenue) / sum(sum(ol.revenue)) OVER (), 2) AS revenue_share_pct
FROM analytics.order_lines AS ol
GROUP BY ol.brand_name
ORDER BY revenue DESC;
