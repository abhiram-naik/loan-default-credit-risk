"""Write the clean tables to CSV (for Power BI) and to a DuckDB file (for SQL)."""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from . import config

TABLE_ORDER = ["loans", "loan_scores"]


def write_csvs(tables: dict[str, pd.DataFrame], out_dir: Path = config.PROCESSED_DIR) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in TABLE_ORDER:
        if name in tables:
            tables[name].to_csv(out_dir / f"{name}.csv", index=False)


def read_loans(in_dir: Path = config.PROCESSED_DIR) -> pd.DataFrame:
    return pd.read_csv(in_dir / "loans.csv")


def build_warehouse(tables: dict[str, pd.DataFrame], path: Path | str = config.WAREHOUSE_PATH) -> duckdb.DuckDBPyConnection:
    """Create (or replace) a DuckDB database holding every table. Use ':memory:' for tests."""
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).unlink(missing_ok=True)
    con = duckdb.connect(str(path))
    for name in TABLE_ORDER:
        con.register("tmp_df", tables[name])
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM tmp_df")
        con.unregister("tmp_df")
    con.execute((config.SQL_DIR / "views.sql").read_text())
    return con
