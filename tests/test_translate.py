from bikestore.translate import cross_schema_foreign_keys, tsql_to_duckdb

DDL = """
CREATE SCHEMA sales;
go
CREATE TABLE sales.stores (
\tstore_id INT IDENTITY (1, 1) PRIMARY KEY,
\tstore_name VARCHAR (255) NOT NULL
);
CREATE TABLE sales.orders (
\torder_id INT IDENTITY (1, 1) PRIMARY KEY,
\tstatus tinyint NOT NULL,
\tstore_id INT NOT NULL,
\tproduct_id INT NOT NULL,
\tFOREIGN KEY (store_id) REFERENCES sales.stores (store_id) ON DELETE CASCADE ON UPDATE CASCADE,
\tFOREIGN KEY (product_id) REFERENCES production.products (product_id) ON DELETE NO ACTION
);
"""


def test_batch_separators_and_identity_are_translated():
    sql = "\n".join(tsql_to_duckdb(DDL))
    assert "go" not in sql.split()
    assert "IDENTITY" not in sql
    assert "CREATE SEQUENCE sales.seq_stores START 1 INCREMENT 1" in sql
    assert "DEFAULT nextval('sales.seq_stores')" in sql
    assert "CASCADE" not in sql and "NO ACTION" not in sql


def test_same_schema_foreign_keys_are_kept_cross_schema_removed():
    sql = "\n".join(tsql_to_duckdb(DDL))
    assert "REFERENCES sales.stores (store_id)" in sql
    assert "production.products" not in sql
    (fk,) = cross_schema_foreign_keys(DDL)
    assert (fk.table, fk.column, fk.ref_table, fk.ref_column) == (
        "sales.orders",
        "product_id",
        "production.products",
        "product_id",
    )


def test_inserts_without_semicolons_become_separate_statements():
    script = (
        "use BikeStores;\r\nSET IDENTITY_INSERT sales.orders ON;\r\n"
        "INSERT INTO t(a,d) VALUES(1,'20160101')\r\n"
        "INSERT INTO t(a,d) VALUES(2,'20161231')\r\n"
        "SET IDENTITY_INSERT sales.orders OFF;\r\n"
    )
    assert tsql_to_duckdb(script) == [
        "INSERT INTO t(a,d) VALUES(1,'2016-01-01')",
        "INSERT INTO t(a,d) VALUES(2,'2016-12-31')",
    ]
