-- Top 10 Customers
-- columns: customer, state, orders, revenue
-- Grouped by customer name, as in the Tableau "Top 10 Customers" sheet.
SELECT
    ol.customers                 AS customer,
    any_value(ol.state)          AS state,
    count(DISTINCT ol.order_id)  AS orders,
    sum(ol.revenue)              AS revenue
FROM analytics.order_lines AS ol
GROUP BY ol.customers
ORDER BY revenue DESC, customer
LIMIT 10;
