"""End-to-end pipeline: download -> clean -> validate -> WoE/IV + tests -> scorecard -> load -> SQL
-> cut-off + fairness -> charts -> findings.

Usage:
    python -m credit_risk.pipeline                   # full run (downloads the source once)
    python -m credit_risk.pipeline --from-processed  # skip download, use data/processed/loans.csv
"""
from __future__ import annotations

import argparse
import sys

from . import charts, config, extract, load, model, queries, report, stats, transform


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from-processed", action="store_true",
                        help="read data/processed/loans.csv instead of downloading the source file")
    args = parser.parse_args(argv)

    if args.from_processed:
        print("1/7 Reading data/processed/loans.csv")
        loans = load.read_loans()
    else:
        print("1/7 Downloading (checksum-verified) and decoding the source file")
        extract.download()
        loans = transform.clean(extract.read_raw())

    print("2/7 Validating")
    problems = transform.validate(loans)
    if problems:
        for p in problems:
            print(f"  FAIL: {p}")
        return 1
    print(f"  all checks passed ({len(loans):,} loans, {int(loans['is_default'].sum())} defaults)")

    print("3/7 Information value, WoE and significance tests")
    extra = {"factor_significance": stats.factor_significance(loans), "woe_by_group": stats.all_woe(loans)}

    print("4/7 Building and evaluating the scorecard")
    extra.update(model.evaluate(loans))
    scores = model.score_loans(loans)
    auc = extra["model_metrics"].set_index("metric").loc["test_roc_auc", "value"]
    print(f"  test ROC AUC {auc:.3f}")

    print("5/7 Writing processed CSVs and the DuckDB warehouse")
    tables = {"loans": loans, "loan_scores": scores}
    load.write_csvs(tables)
    con = load.build_warehouse(tables)

    print("6/7 Running SQL analysis, choosing the cut-off, fairness check")
    results = queries.run_all(con)
    cutoff = model.best_cutoff(results["14_cutoff_strategy"])
    extra["model_fairness_check"] = model.fairness_check(loans, scores, cutoff)
    config.TABLES_DIR.mkdir(parents=True, exist_ok=True)
    for name, df in extra.items():
        df.to_csv(config.TABLES_DIR / f"{name}.csv", index=False)
        results[name] = df
    print(f"  cost-optimal cut-off {cutoff}; {len(results)} tables -> {config.TABLES_DIR.relative_to(config.ROOT)}/")

    print("7/7 Charts and findings")
    paths = charts.make_all(results)
    report.write(results)
    print(f"  {len(paths)} charts -> {config.FIGURES_DIR.relative_to(config.ROOT)}/, reports/FINDINGS.md")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
