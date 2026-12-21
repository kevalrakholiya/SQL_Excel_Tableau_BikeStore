-- Dashboard dataset: the order-line extract behind the Excel pivots and the
-- Tableau workbook (the "Data" sheet of "BikeStores with Dashboard.xlsx").
--
-- Grain: one row per order and product. Revenue is gross of discount
-- (quantity x list price), matching the figures shown on the dashboards.

CREATE SCHEMA IF NOT EXISTS analytics;

CREATE OR REPLACE VIEW analytics.order_lines AS
SELECT
    o.order_id,
    c.first_name || ' ' || c.last_name           AS customers,
    c.city,
    c.state,
    o.order_date,
    sum(i.quantity)                              AS total_units,
    sum(i.quantity * i.list_price)               AS revenue,
    p.product_name,
    cat.category_name,
    b.brand_name,
    s.store_name,
    st.first_name || ' ' || st.last_name         AS sales_rep
FROM sales.orders           AS o
JOIN sales.customers        AS c   ON c.customer_id = o.customer_id
JOIN sales.order_items      AS i   ON i.order_id = o.order_id
JOIN production.products    AS p   ON p.product_id = i.product_id
JOIN production.categories  AS cat ON cat.category_id = p.category_id
JOIN production.brands      AS b   ON b.brand_id = p.brand_id
JOIN sales.stores           AS s   ON s.store_id = o.store_id
JOIN sales.staffs           AS st  ON st.staff_id = o.staff_id
GROUP BY
    o.order_id, c.first_name, c.last_name, c.city, c.state, o.order_date,
    p.product_name, cat.category_name, b.brand_name, s.store_name,
    st.first_name, st.last_name;
