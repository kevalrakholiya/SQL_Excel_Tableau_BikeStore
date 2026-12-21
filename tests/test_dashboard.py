"""The SQL must reproduce the numbers in the Excel workbook the dashboards use."""

from pathlib import Path

import openpyxl
import pandas as pd
import pytest

from bikestore import analysis_queries

WORKBOOK = Path(__file__).resolve().parent.parent / "BikeStores with Dashboard.xlsx"
QUERIES = {q.name: q for q in analysis_queries()}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def run(con, name):
    return con.execute(QUERIES[name].sql).df()


@pytest.fixture(scope="module")
def pivots():
    """Parse the 'Pivot Table' sheet into {first label of block: {label: value}}."""
    ws = openpyxl.load_workbook(WORKBOOK, read_only=True, data_only=True)["Pivot Table"]
    rows = [r for r in ws.iter_rows(values_only=True)]
    blocks = []
    for col in (0, 3, 6, 9):
        current = None
        year = None
        for row in rows:
            label, value = row[col], row[col + 1]
            if label == "Row Labels":
                current = {}
                blocks.append(current)
                year = None
            elif current is not None and label not in (None, "Grand Total"):
                if label in MONTHS and year:
                    current[(year, MONTHS.index(label) + 1)] = value
                else:
                    if str(label).isdigit():
                        year = int(label)
                    current[label] = value
    return blocks


def block_with(pivots, label):
    return next(b for b in pivots if label in b)


def test_dataset_view_reproduces_the_data_sheet(con):
    def norm(df):
        df = df.copy()
        df["order_date"] = pd.to_datetime(df["order_date"]).dt.date.astype(str)
        df["revenue"] = df["revenue"].astype(float).round(2)
        df["total_units"] = df["total_units"].astype(int)
        df["order_id"] = df["order_id"].astype(int)
        return df.sort_values(list(df.columns)).reset_index(drop=True)

    excel = pd.read_excel(WORKBOOK, sheet_name="Data")
    sql = con.execute("SELECT * FROM analytics.order_lines").df()
    assert list(sql.columns) == list(excel.columns)
    pd.testing.assert_frame_equal(norm(sql), norm(excel), check_dtype=False)


@pytest.mark.parametrize("query", QUERIES.values(), ids=lambda q: q.name)
def test_query_returns_declared_columns(con, query):
    result = con.execute(query.sql)
    assert [d[0] for d in result.description] == query.columns
    assert result.fetchall()


@pytest.mark.parametrize(
    "name,column,sample",
    [
        ("02_revenue_by_year", "year", "2016"),
        ("04_revenue_by_state", "state", "NY"),
        ("05_revenue_by_store", "store_name", "Baldwin Bikes"),
        ("06_revenue_by_category", "category_name", "Mountain Bikes"),
        ("07_revenue_by_brand", "brand_name", "Trek"),
        ("08_revenue_by_sales_rep", "sales_rep", "Venita Daniel"),
    ],
)
def test_breakdowns_match_excel_pivots(con, pivots, name, column, sample):
    expected = block_with(pivots, sample)
    df = run(con, name)
    got = {str(k): float(v) for k, v in zip(df[column], df["revenue"], strict=True)}
    expected = {str(k): v for k, v in expected.items() if not isinstance(k, tuple)}
    assert got.keys() == expected.keys()
    for key, value in expected.items():
        assert got[key] == pytest.approx(value, abs=0.01), key


def test_monthly_revenue_matches_excel_pivot(con, pivots):
    expected = {k: v for k, v in block_with(pivots, (2016, 1)).items() if isinstance(k, tuple)}
    df = run(con, "03_revenue_by_month")
    got = {(int(y), int(m)): float(r) for y, m, r in df[["year", "month", "revenue"]].values}
    assert got.keys() == expected.keys()
    for key, value in expected.items():
        assert got[key] == pytest.approx(value, abs=0.01), key


def test_top_customers_match_excel_pivot(con, pivots):
    expected = block_with(pivots, "Pamelia Newman")
    df = run(con, "09_top10_customers")
    assert set(df["customer"]) == set(expected)
    for name, revenue in zip(df["customer"], df["revenue"], strict=True):
        assert float(revenue) == pytest.approx(expected[name], abs=0.01)


def test_kpis_reconcile(con):
    kpi = run(con, "01_kpi_overview").iloc[0]
    years = run(con, "02_revenue_by_year")
    assert float(kpi.total_revenue) == pytest.approx(float(years.revenue.sum()))
    assert kpi.orders == years.orders.sum()
    assert kpi.net_revenue < kpi.total_revenue


@pytest.mark.parametrize("name", [n for n in QUERIES if "share_pct" in str(QUERIES[n].columns)])
def test_revenue_shares_sum_to_100(con, name):
    assert run(con, name).revenue_share_pct.sum() == pytest.approx(100, abs=0.05)
