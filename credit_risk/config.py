"""Paths, dataset source and fixed settings. Everything is relative to the repo root."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
WAREHOUSE_PATH = DATA_DIR / "warehouse.duckdb"

SQL_DIR = ROOT / "sql"
REPORTS_DIR = ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
TABLES_DIR = REPORTS_DIR / "tables"

# Source: "South German Credit" (UCI Machine Learning Repository, datasets 522 and 573), the
# corrected version of the widely used Statlog German Credit data (Groemping, 2019).
# Licence: CC BY 4.0 (see data/README.md). The UCI file SouthGermanCredit.asc is read from a
# public mirror pinned to one commit, and its SHA-256 is checked, so every number is reproducible.
SOURCE_COMMIT = "b6212b6ac4b83e79a0e21353b0c563c4d37dac8c"
SOURCE_URL = (
    "https://raw.githubusercontent.com/aws-samples/"
    "amazon-sagemaker-credit-risk-prediction-explainability-bias-detection/"
    f"{SOURCE_COMMIT}/bias-mitigation/data/SouthGermanCredit.asc"
)
SOURCE_SHA256 = "5f363343f356ca38a0236baab849e472846399b2176ccc5bd686483dd8a7562f"
RAW_FILE = RAW_DIR / "SouthGermanCredit.asc"

# Model settings (fixed so results are reproducible).
RANDOM_STATE = 42
TEST_SIZE = 0.25
CV_FOLDS = 5

# Scorecard scaling: 500 points = even odds (1 good : 1 bad); every 20 points doubles the odds of
# being a good loan ("points to double the odds", PDO).
BASE_SCORE = 500
PDO = 20

# Cost matrix published with the original German credit data: approving a loan that goes bad
# costs 5, rejecting a loan that would have been repaid costs 1.
COST_BAD_APPROVED = 5
COST_GOOD_REJECTED = 1
