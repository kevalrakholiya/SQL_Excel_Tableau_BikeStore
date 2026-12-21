-- Revenue / Months
-- columns: year, month, month_name, revenue
SELECT
    year(ol.order_date)        AS year,
    month(ol.order_date)       AS month,
    monthname(ol.order_date)   AS month_name,
    sum(ol.revenue)            AS revenue
FROM analytics.order_lines AS ol
GROUP BY ALL
ORDER BY year, month;
