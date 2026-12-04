"""Run every SQL file in sql/analysis/ and save each result as a CSV table."""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from . import config

ANALYSIS_DIR = config.SQL_DIR / "analysis"


def query_files(directory: Path = ANALYSIS_DIR) -> list[Path]:
    return sorted(directory.glob("*.sql"))


def run_query(con: duckdb.DuckDBPyConnection, path: Path) -> pd.DataFrame:
    return con.execute(path.read_text()).df()


def run_all(con: duckdb.DuckDBPyConnection, out_dir: Path | None = config.TABLES_DIR) -> dict[str, pd.DataFrame]:
    """Return {query_name: result}. Query name is the file name without '.sql'."""
    results = {}
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
    for path in query_files():
        df = run_query(con, path)
        results[path.stem] = df
        if out_dir is not None:
            df.to_csv(out_dir / f"{path.stem}.csv", index=False)
    return results
