"""Translate the SQL Server (T-SQL) BikeStores scripts so they run on DuckDB.

The scripts in sql/source/ are kept exactly as published. Only the handful of
T-SQL constructs DuckDB does not accept are rewritten, at load time:

* ``GO`` batch separators, ``USE`` and ``SET IDENTITY_INSERT`` are dropped;
* ``IDENTITY (1, 1)`` columns become ``DEFAULT nextval(...)`` on a sequence,
  so rows inserted without an id (customers, stores) are numbered 1, 2, 3...
  exactly as SQL Server numbers them;
* compact ``'YYYYMMDD'`` date literals become ISO ``'YYYY-MM-DD'``;
* ``ON DELETE/UPDATE CASCADE | NO ACTION`` referential actions are removed
  (DuckDB enforces the foreign keys themselves, without cascading);
* foreign keys between the ``sales`` and ``production`` schemas are taken
  out of the DDL, because DuckDB only enforces foreign keys inside one
  schema. They are returned by :func:`cross_schema_foreign_keys` and checked
  as data-quality rules after the load instead;
* ``tinyint`` becomes ``TINYINT`` (same type, normalised spelling);
* the load script's one-``INSERT``-per-line batches, which rely on T-SQL
  accepting statements without semicolons, are split into statements.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)
_LINE_COMMENT = re.compile(r"--[^\n]*")
_IDENTITY = re.compile(r"\s+IDENTITY\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)", re.I)
_COMPACT_DATE = re.compile(r"'(\d{4})(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])'")
_REF_ACTIONS = re.compile(
    r"\s+ON\s+(DELETE|UPDATE)\s+(CASCADE|NO\s+ACTION|SET\s+NULL|SET\s+DEFAULT)", re.I
)
_DROP_LINES = re.compile(r"^\s*(GO|USE\s+\w+;?|SET\s+IDENTITY_INSERT\b.*)\s*$", re.I | re.M)


def _strip_comments(sql: str) -> str:
    sql = _BLOCK_COMMENT.sub("", sql)
    return _LINE_COMMENT.sub("", sql)


_CREATE_TABLE = re.compile(r"CREATE\s+TABLE\s+(\w+)\.(\w+)\s*\((.*?)\n\)", re.S | re.I)
_FOREIGN_KEY = re.compile(
    r",?\s*FOREIGN\s+KEY\s*\((\w+)\)\s*REFERENCES\s+(\w+)\.(\w+)\s*\((\w+)\)", re.I
)


@dataclass(frozen=True)
class ForeignKey:
    table: str  # schema-qualified child table
    column: str
    ref_table: str  # schema-qualified parent table
    ref_column: str


def _split_cross_schema_fks(sql: str) -> tuple[str, list[ForeignKey]]:
    removed: list[ForeignKey] = []

    def rewrite_table(m: re.Match) -> str:
        schema, table, body = m.group(1), m.group(2), m.group(3)

        def rewrite_fk(fk: re.Match) -> str:
            col, ref_schema, ref_table, ref_col = fk.groups()
            if ref_schema.lower() == schema.lower():
                return fk.group(0)
            removed.append(
                ForeignKey(f"{schema}.{table}", col, f"{ref_schema}.{ref_table}", ref_col)
            )
            return ""

        return f"CREATE TABLE {schema}.{table} ({_FOREIGN_KEY.sub(rewrite_fk, body)}\n)"

    return _CREATE_TABLE.sub(rewrite_table, sql), removed


def _identity_to_sequence(sql: str) -> str:
    """Give every IDENTITY column a sequence-backed default."""

    def rewrite_table(m: re.Match) -> str:
        schema, table, body = m.group(1), m.group(2), m.group(3)
        ident = _IDENTITY.search(body)
        if not ident:
            return m.group(0)
        seq = f"{schema}.seq_{table}"
        start, step = ident.groups()
        body = _IDENTITY.sub(f" DEFAULT nextval('{seq}')", body)
        return (
            f"CREATE SEQUENCE {seq} START {start} INCREMENT {step};\n"
            f"CREATE TABLE {schema}.{table} ({body}\n)"
        )

    return _CREATE_TABLE.sub(rewrite_table, sql)


def _normalise(sql: str) -> str:
    sql = sql.replace("\r\n", "\n")
    sql = _strip_comments(sql)
    sql = _DROP_LINES.sub("", sql)
    sql = _REF_ACTIONS.sub("", sql)
    sql = _COMPACT_DATE.sub(r"'\1-\2-\3'", sql)
    return sql


def cross_schema_foreign_keys(sql: str) -> list[ForeignKey]:
    """Foreign keys in a T-SQL DDL script that DuckDB cannot enforce."""
    return _split_cross_schema_fks(_normalise(sql))[1]


def tsql_to_duckdb(sql: str) -> list[str]:
    """Return DuckDB statements equivalent to a T-SQL script."""
    sql, _ = _split_cross_schema_fks(_normalise(sql))
    sql = _identity_to_sequence(sql)
    sql = re.sub(r"\btinyint\b", "TINYINT", sql, flags=re.I)
    # Every INSERT starts a new statement, whether or not the previous one
    # was terminated with a semicolon.
    sql = re.sub(r"(?m)^\s*INSERT\s+INTO\b", ";\nINSERT INTO", sql)
    return [s.strip() for s in sql.split(";") if s.strip()]
