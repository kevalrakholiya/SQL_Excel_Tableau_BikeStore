import shutil

import pytest

from bikestore import DataQualityError, build_database, run_quality_checks
from bikestore.warehouse import SOURCE_DIR

# Row counts published with the BikeStores sample database.
EXPECTED_ROWS = {
    "production.brands": 9,
    "production.categories": 7,
    "production.products": 321,
    "production.stocks": 939,
    "sales.customers": 1445,
    "sales.stores": 3,
    "sales.staffs": 10,
    "sales.orders": 1615,
    "sales.order_items": 4722,
}


@pytest.mark.parametrize("table,rows", EXPECTED_ROWS.items())
def test_every_table_is_fully_loaded(con, table, rows):
    assert con.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == rows


def test_identity_columns_number_rows_like_sql_server(con):
    stores = con.execute("SELECT store_id, store_name FROM sales.stores ORDER BY 1").fetchall()
    assert stores == [(1, "Santa Cruz Bikes"), (2, "Baldwin Bikes"), (3, "Rowlett Bikes")]
    first = con.execute("SELECT first_name, last_name FROM sales.customers WHERE customer_id = 1")
    assert first.fetchone() == ("Debra", "Burks")


def test_all_quality_checks_pass(con):
    results = run_quality_checks(con)
    assert results and not any(results.values()), results


def test_orphan_order_line_is_caught(tmp_path):
    src = tmp_path / "source"
    shutil.copytree(SOURCE_DIR, src)
    with open(src / "load_data.sql", "a", encoding="utf-8") as f:
        f.write(
            "\nINSERT INTO sales.order_items(order_id, item_id, product_id, quantity, "
            "list_price,discount) VALUES(1,99,99999,1,10.00,0)\n"
        )
    with pytest.raises(DataQualityError, match="order_items.product_id"):
        build_database(source_dir=src)
