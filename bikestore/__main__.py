"""Command line: python -m bikestore {build,report}."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bikestore.warehouse import ROOT, analysis_queries, build_database, run_quality_checks

DEFAULT_DB = ROOT / "build" / "bikestores.duckdb"
TABLES = [
    "production.brands",
    "production.categories",
    "production.products",
    "production.stocks",
    "sales.customers",
    "sales.stores",
    "sales.staffs",
    "sales.orders",
    "sales.order_items",
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bikestore", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_build = sub.add_parser("build", help="load the SQL Server scripts into DuckDB")
    p_build.add_argument("--db", type=Path, default=DEFAULT_DB)
    p_report = sub.add_parser("report", help="run every query in sql/analysis")
    p_report.add_argument("--db", type=Path, default=DEFAULT_DB)
    p_report.add_argument("--export", type=Path, help="write one CSV per query here")
    args = parser.parse_args(argv)

    if args.command == "build":
        args.db.parent.mkdir(parents=True, exist_ok=True)
        try:
            con = build_database(args.db, check=False)
        except Exception as exc:
            print(f"build failed: {exc}", file=sys.stderr)
            return 1
        for table in TABLES:
            n = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            print(f"  {table:<22} {n:>6} rows")
        results = run_quality_checks(con)
        con.close()
        print("data quality:")
        for name, bad in results.items():
            status = "PASS" if bad == 0 else "FAIL"
            print(f"  [{status}] {name}" + (f" ({bad} rows)" if bad else ""))
        if any(results.values()):
            print("build failed: data-quality checks did not pass", file=sys.stderr)
            return 1
        print(f"wrote {args.db}")
        return 0

    import duckdb

    if not args.db.exists():
        print(f"{args.db} not found; run `python -m bikestore build` first", file=sys.stderr)
        return 1
    con = duckdb.connect(str(args.db), read_only=True)
    if args.export:
        args.export.mkdir(parents=True, exist_ok=True)
    for q in analysis_queries():
        df = con.execute(q.sql).df()
        print(f"\n== {q.name}: {q.title}\n{df.to_string(index=False)}")
        if args.export:
            df.to_csv(args.export / f"{q.name}.csv", index=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
