import pandas as pd

from credit_risk import config, report


def test_strip_sort_prefix():
    assert report.strip("2. Below 0 DM") == "Below 0 DM"
    assert report.strip("Car (new)") == "Car (new)"


def test_render_from_committed_tables_is_stable():
    """Rendering FINDINGS.md from the saved tables gives exactly the committed file."""
    results = {p.stem: pd.read_csv(p, keep_default_na=False, na_values=[""])
               for p in sorted(config.TABLES_DIR.glob("*.csv"))}
    expected = (config.REPORTS_DIR / "FINDINGS.md").read_text(encoding="utf-8")
    assert report.render(results) == expected
