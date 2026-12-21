"""Build the BikeStores database in DuckDB, check it, and expose the report SQL."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import duckdb

from bikestore.translate import cross_schema_foreign_keys, tsql_to_duckdb

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql"
SOURCE_DIR = SQL_DIR / "source"


class DataQualityError(RuntimeError):
    """Raised when the loaded database fails one or more checks."""


@dataclass(frozen=True)
class Check:
    name: str
    sql: str  # returns one integer: the number of offending rows


BUSINESS_RULES = [
    Check(
        "every order has at least one line",
        """SELECT count(*) FROM sales.orders o
           WHERE NOT EXISTS (SELECT 1 FROM sales.order_items i WHERE i.order_id = o.order_id)""",
    ),
    Check("quantities are positive", "SELECT count(*) FROM sales.order_items WHERE quantity <= 0"),
    Check(
        "list prices are positive", "SELECT count(*) FROM sales.order_items WHERE list_price <= 0"
    ),
    Check(
        "discounts between 0 and 1",
        "SELECT count(*) FROM sales.order_items WHERE discount < 0 OR discount >= 1",
    ),
    Check(
        "required date not before order date",
        "SELECT count(*) FROM sales.orders WHERE required_date < order_date",
    ),
    Check(
        "shipped date not before order date",
        "SELECT count(*) FROM sales.orders WHERE shipped_date < order_date",
    ),
    Check(
        "completed orders have a ship date",
        "SELECT count(*) FROM sales.orders WHERE order_status = 4 AND shipped_date IS NULL",
    ),
    Check(
        "order status is a known code (1-4)",
        "SELECT count(*) FROM sales.orders WHERE order_status NOT BETWEEN 1 AND 4",
    ),
    Check(
        "stock quantities are not negative",
        "SELECT count(*) FROM production.stocks WHERE quantity < 0",
    ),
]


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def quality_checks() -> list[Check]:
    """Business rules plus the cross-schema foreign keys DuckDB cannot enforce."""
    fk_checks = [
        Check(
            f"{fk.table}.{fk.column} resolves to {fk.ref_table}",
            f"""SELECT count(*) FROM {fk.table} c
                LEFT JOIN {fk.ref_table} p ON p.{fk.ref_column} = c.{fk.column}
                WHERE c.{fk.column} IS NOT NULL AND p.{fk.ref_column} IS NULL""",
        )
        for fk in cross_schema_foreign_keys(_read(SOURCE_DIR / "create_objects.sql"))
    ]
    return fk_checks + BUSINESS_RULES


def run_quality_checks(con: duckdb.DuckDBPyConnection) -> dict[str, int]:
    """Return {check name: offending row count}. Zero means the check passed."""
    return {c.name: int(con.execute(c.sql).fetchone()[0]) for c in quality_checks()}


def _plain_statements(path: Path) -> list[str]:
    text = re.sub(r"--[^\n]*", "", _read(path))
    return [s.strip() for s in text.split(";") if s.strip()]


def build_database(
    database: str | Path = ":memory:",
    source_dir: Path = SOURCE_DIR,
    check: bool = True,
) -> duckdb.DuckDBPyConnection:
    """Create the schema, load the sample data, add the reporting views and check."""
    if database != ":memory:":
        Path(database).unlink(missing_ok=True)
    con = duckdb.connect(str(database))
    for stmt in tsql_to_duckdb(_read(source_dir / "create_objects.sql")):
        con.execute(stmt)
    con.execute("BEGIN TRANSACTION")
    for stmt in tsql_to_duckdb(_read(source_dir / "load_data.sql")):
        con.execute(stmt)
    con.execute("COMMIT")
    for path in sorted((SQL_DIR / "views").glob("*.sql")):
        for stmt in _plain_statements(path):
            con.execute(stmt)
    if check:
        failures = [f"{name}: {n} rows" for name, n in run_quality_checks(con).items() if n]
        if failures:
            raise DataQualityError("; ".join(failures))
    return con


@dataclass(frozen=True)
class AnalysisQuery:
    name: str
    title: str
    columns: list[str]
    sql: str


def analysis_queries() -> list[AnalysisQuery]:
    """Every query in sql/analysis, with the title and columns from its header."""
    queries = []
    for path in sorted((SQL_DIR / "analysis").glob("*.sql")):
        text = _read(path)
        title = re.search(r"^-- (.+)$", text, re.M).group(1)
        columns = re.search(r"^-- columns: (.+)$", text, re.M).group(1)
        queries.append(
            AnalysisQuery(
                name=path.stem,
                title=title,
                columns=[c.strip() for c in columns.split(",")],
                sql=_plain_statements(path)[0],
            )
        )
    return queries
