-- Revenue / Sales Rep
-- columns: sales_rep, revenue, total_units, revenue_share_pct
SELECT
    ol.sales_rep                AS sales_rep,
    sum(ol.revenue)      AS revenue,
    sum(ol.total_units)::BIGINT AS total_units,
    round(100 * sum(ol.revenue) / sum(sum(ol.revenue)) OVER (), 2) AS revenue_share_pct
FROM analytics.order_lines AS ol
GROUP BY ol.sales_rep
ORDER BY revenue DESC;
