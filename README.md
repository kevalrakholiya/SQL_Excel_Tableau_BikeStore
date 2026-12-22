# 🚴 BikeStore Data Visualization (SQL, Excel, Tableau)

[![CI](https://github.com/kevalrakholiya/SQL_Excel_Tableau_BikeStore/actions/workflows/ci.yml/badge.svg)](https://github.com/kevalrakholiya/SQL_Excel_Tableau_BikeStore/actions/workflows/ci.yml)

A data visualization project leveraging **SQL, Excel, and Tableau** to analyze BikeStore sales data and deliver actionable insights for business decision-making.

---

## 📊 Overview

This project focuses on transforming raw sales data into meaningful insights through structured querying and interactive visualizations. The dashboard enables stakeholders to monitor performance, identify trends, and make data-driven decisions across multiple business dimensions.

---

## 🎯 Objectives

- Provide a clear view of **revenue performance**
- Enable analysis across **time, geography, and product categories**
- Support **management decision-making** with interactive dashboards
- Identify **top-performing products, regions, and sales representatives**

---

## 📈 Key Features

- **Revenue Analysis:** Track revenue trends by year and month  
- **Geographical Insights:** Analyze sales performance by state  
- **Product-Level Analysis:** Evaluate revenue by category and brand  
- **Sales Performance:** Monitor salesperson contributions  
- **Customer Insights:** Identify top customers by revenue  

---

## 🖼️ Dashboard

![BikeStore executive dashboard](<Dashboard 1.jpg>)

---

## 🏗️ Architecture

The source database is the **BikeStores** SQL Server sample (`SQL Database.zip`, unpacked in [`sql/source/`](sql/source)). One SQL extract joins its nine tables into an order-line dataset that feeds both the Excel pivots and the Tableau workbook. The whole flow also runs locally on **DuckDB**, so every dashboard number can be rebuilt and tested.

```mermaid
flowchart LR
    subgraph SRC[SQL Server scripts · sql/source]
        C[create_objects.sql]
        L[load_data.sql<br/>9,069 INSERTs]
    end
    T[bikestore.translate<br/>T-SQL → DuckDB]
    subgraph DB[DuckDB]
        P[(production<br/>brands · categories<br/>products · stocks)]
        S[(sales<br/>customers · stores · staffs<br/>orders · order_items)]
        V[[analytics.order_lines]]
    end
    Q{{11 data-quality checks}}
    A[9 dashboard queries<br/>sql/analysis]
    X[Excel pivots]
    TB[Tableau dashboard]
    C --> T
    L --> T
    T --> P
    T --> S
    P --> V
    S --> V
    V --> Q --> A
    V --> X
    V --> TB
```

**Running SQL Server scripts on DuckDB.** The published scripts are kept unchanged. At load time, [`bikestore/translate.py`](bikestore/translate.py) rewrites the few T-SQL constructs DuckDB does not accept:
- `GO`, `USE` and `SET IDENTITY_INSERT` lines are dropped.
- `IDENTITY(1,1)` columns become sequence defaults, so customers and stores get the same ids as on SQL Server.
- `'YYYYMMDD'` date literals become ISO dates.
- Batches of INSERTs without semicolons are split into separate statements.

DuckDB cannot enforce foreign keys across schemas, so the two `sales` ↔ `production` keys are checked as data-quality rules after the load instead.

**Data-quality checks** ([`bikestore/warehouse.py`](bikestore/warehouse.py)):
- both cross-schema foreign keys resolve;
- every order has at least one line;
- quantities and prices are positive, and discounts are between 0 and 1;
- required and ship dates are not before the order date;
- completed orders have a ship date;
- order status codes are valid;
- stock quantities are not negative.

---

## 📊 Dashboard Pages and the SQL Behind Them

| Dashboard sheet | Query | Result |
|---|---|---|
| KPI cards | [`01_kpi_overview.sql`](sql/analysis/01_kpi_overview.sql) | $8,578,988.88 revenue · 7,078 units · 1,615 orders · 1,445 customers · $5,312 average order |
| Revenue / Year | [`02_revenue_by_year.sql`](sql/analysis/02_revenue_by_year.sql) | 2016: $2.71M · 2017: $3.85M · 2018: $2.02M |
| Revenue / Months | [`03_revenue_by_month.sql`](sql/analysis/03_revenue_by_month.sql) | monthly trend, Jan 2016 – Dec 2018 |
| Revenue / State | [`04_revenue_by_state.sql`](sql/analysis/04_revenue_by_state.sql) | NY 67.9% · CA 20.9% · TX 11.2% |
| Revenue / Store | [`05_revenue_by_store.sql`](sql/analysis/05_revenue_by_store.sql) | Baldwin Bikes leads with $5.83M |
| Revenue / Category | [`06_revenue_by_category.sql`](sql/analysis/06_revenue_by_category.sql) | Mountain Bikes 35.3% · Road Bikes 21.6% |
| Revenue / Brand | [`07_revenue_by_brand.sql`](sql/analysis/07_revenue_by_brand.sql) | Trek 59.8% · Electra 15.7% · Surly 12.4% |
| Revenue / Sales Rep | [`08_revenue_by_sales_rep.sql`](sql/analysis/08_revenue_by_sales_rep.sql) | Marcelene Boyer and Venita Daniel bring in 67.9% together |
| Top 10 Customers | [`09_top10_customers.sql`](sql/analysis/09_top10_customers.sql) | Pamelia Newman tops the list at $37,801.84 |

The dataset behind every sheet is [`sql/views/01_dashboard_dataset.sql`](sql/views/01_dashboard_dataset.sql). The tests prove it reproduces the workbook's `Data` sheet row for row (4,722 rows), and that each query above matches the workbook's pivot tables to the cent.

Revenue follows the dashboard's definition: quantity × list price, before discounts. With line discounts applied, net revenue is $7,689,116.56.

---

## 🔎 Insights

- **One store carries the business.** Baldwin Bikes (NY) brings in 67.9% of revenue, 3.3× Santa Cruz and 6× Rowlett.
- **Trek dominates the mix.** It earns 59.8% of revenue from 26% of units sold. Electra sells the most units (2,612) but at a much lower price point.
- **Mountain and road bikes earn 57% of revenue.** Cruisers and children's bikes sell in volume but contribute far less.
- **Sales are concentrated in two people.** Two reps account for two thirds of revenue, which is a key-person risk.
- **2018 is a partial year.** The last completed order is dated 31 Mar 2018, and all 12 orders placed after April 2018 were rejected. The 2018 drop reflects the extract, not demand.

---

## 🛠️ Tech Stack

- **SQL:** Data extraction, transformation and querying (SQL Server source, DuckDB locally)
- **Python:** T-SQL → DuckDB translation, loader and data-quality checks
- **Excel:** Data cleaning, pivot tables and executive dashboard
- **Tableau:** Interactive dashboard and visualization
- **Quality:** pytest, ruff, GitHub Actions CI

---

## 🗂️ Project Structure

```text
SQL_Excel_Tableau_BikeStore/
├── sql/
│   ├── source/                    # SQL Server scripts from "SQL Database.zip"
│   ├── views/01_dashboard_dataset.sql
│   └── analysis/                  # one query per dashboard sheet
├── bikestore/                     # translate, build, checks and report CLI
├── tests/                         # translation, load and Excel reconciliation tests
├── BikeStores with Dashboard.xlsx # data sheet, pivots and Excel dashboard
├── Tableau Dashboard.twbx         # Tableau workbook
├── Dashboard 1.jpg
└── SQL Database.zip               # original download
```

---

## ⚡ Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

python -m bikestore build                  # load the SQL Server scripts into build/bikestores.duckdb
python -m bikestore report                 # print every dashboard query
python -m bikestore report --export out/   # ...or write one CSV per query
```

To use SQL Server instead, run `sql/source/create_objects.sql` and then `sql/source/load_data.sql`. The queries in `sql/analysis/` are written for DuckDB, and porting them to T-SQL takes small, mechanical changes:

| DuckDB | T-SQL |
|---|---|
| `\|\|` | `CONCAT` |
| `::BIGINT` | `CAST(... AS BIGINT)` |
| `monthname` | `DATENAME(month, ...)` |
| `LIMIT 10` | `TOP 10` |
| `any_value` | `MAX` |
| `GROUP BY ALL` | explicit columns |

---

## ✅ Testing

```bash
pytest -q     # 39 tests
ruff check .
```

The tests cover:
- the T-SQL translation rules;
- full-table row counts and SQL Server–style identity numbering;
- all data-quality checks, plus one that injects an orphan order line to show it is caught;
- reconciliation of the SQL output with the Excel `Data` sheet and every pivot table, to the cent.

CI runs the same steps on every push.

---

## 🚀 Business Impact

- Improved visibility into **sales performance and trends**  
- Enabled faster and more informed **strategic decision-making**  
- Simplified complex datasets into **intuitive visual insights**  

---

## 📌 Conclusion

This project demonstrates the ability to combine **data engineering, analysis, and visualization** to create a comprehensive BI solution that supports real-world business needs.

---

## Author

**Keval Rakholiya**: designed and built this project end to end, from data preparation and modeling through testing, CI and documentation.

[Portfolio](https://kevalrakholiya.com) · [LinkedIn](https://www.linkedin.com/in/kevalrakholiya/) · [GitHub](https://github.com/kevalrakholiya)
