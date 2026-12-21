-- Revenue / Year
-- columns: year, revenue, orders
SELECT
    year(ol.order_date)          AS year,
    sum(ol.revenue)              AS revenue,
    count(DISTINCT ol.order_id)  AS orders
FROM analytics.order_lines AS ol
GROUP BY year(ol.order_date)
ORDER BY year;
