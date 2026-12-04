"""Static PNG charts for the README, built from the SQL and model result tables."""
from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from . import config  # noqa: E402

BLUE, RED, GREY = "#257de0", "#d6423f", "#b9c2cc"
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "figure.dpi": 110,
    "savefig.dpi": 160,
    "font.size": 10,
    "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED,
    "axes.titlecolor": TEXT,
    "axes.titlesize": 12.5,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "legend.frameon": False,
})


def _save(fig, out_dir: Path, name: str) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.png"
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path


def _strip(label: str) -> str:
    """'2. Below 0 DM' -> 'Below 0 DM' (drop the sort prefix)."""
    head, _, tail = label.partition(". ")
    return tail if head.isdigit() and tail else label


def _rate_bars(ax, labels, rates, counts, overall: float) -> None:
    """Vertical default-rate bars; bars above the average are red, the rest blue."""
    colors = [RED if r > overall else BLUE for r in rates]
    ax.bar(labels, rates, color=colors, width=0.6, edgecolor="white", linewidth=2)
    for i, (r, n) in enumerate(zip(rates, counts)):
        ax.text(i, r + 0.8, f"{r:.0f}%\n(n={n})", ha="center", va="bottom", color=TEXT, fontsize=8.5)
    ax.axhline(overall, color=MUTED, lw=1, ls="--")
    ax.text(-0.45, overall + 0.8, f"all loans {overall:.0f}%", ha="left", color=MUTED, fontsize=8,
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
    ax.set_ylim(0, max(rates) * 1.25)
    ax.xaxis.grid(False)
    ax.set_ylabel("Default rate (%)")


def breakdown(df: pd.DataFrame, col: str, overall: float, title: str, name: str, out_dir: Path,
              wrap: int = 16) -> Path:
    import textwrap
    labels = ["\n".join(textwrap.wrap(_strip(v), wrap)) for v in df[col]]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    _rate_bars(ax, labels, list(df["default_rate_pct"]), list(df["loans"]), overall)
    ax.tick_params(axis="x", labelsize=8.5)
    ax.set_title(title)
    return _save(fig, out_dir, name)


def information_value(df: pd.DataFrame, protected: list[str], out_dir: Path) -> Path:
    d = df.iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 6))
    colors = [GREY if f in protected else (BLUE if iv >= 0.02 else "#dde3ea")
              for f, iv in zip(d["factor"], d["information_value"])]
    ax.barh(d["label"], d["information_value"], color=colors, height=0.6, edgecolor="white", linewidth=1)
    for i, (v, f) in enumerate(zip(d["information_value"], d["factor"])):
        tag = "  (protected: not used)" if f in protected else ""
        ax.text(v + 0.006, i, f"{v:.2f}{tag}", va="center", fontsize=8, color=TEXT)
    for x in (0.02, 0.1, 0.3):
        ax.axvline(x, color=MUTED, lw=0.8, ls=":")
    ax.set_xlabel("Information Value (how well each factor separates defaults from repaid loans).\n"
                  "Dotted lines: 0.02 useful, 0.1 medium, 0.3 strong. Grey = protected, not used in the model")
    ax.set_xlim(0, d["information_value"].max() * 1.3)
    ax.yaxis.grid(False)
    ax.tick_params(axis="y", labelsize=8.5)
    ax.set_title("Checking account is by far the strongest signal;\n"
                 "credit history, savings, duration and purpose follow")
    return _save(fig, out_dir, "04_information_value")


def scorecard(card: pd.DataFrame, coefs: pd.DataFrame, out_dir: Path) -> Path:
    """Points range per feature: how many score points separate its best and worst group."""
    d = coefs.iloc[::-1]
    best = card.loc[card.groupby("feature")["points"].idxmax()].set_index("feature")["value"]
    worst = card.loc[card.groupby("feature")["points"].idxmin()].set_index("feature")["value"]
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.barh(d["label"], d["points_range"], color=BLUE, height=0.6, edgecolor="white", linewidth=1)
    for i, r in enumerate(d.itertuples()):
        ax.text(r.points_range + 0.6, i, f"{r.points_range} pts   worst: {_strip(worst[r.feature])}  |  "
                f"best: {_strip(best[r.feature])}", va="center", fontsize=7.5, color=TEXT)
    ax.set_xlim(0, d["points_range"].max() * 2.6)
    ax.set_xlabel("Score points between the worst and best group of each feature (20 points = odds x2)")
    ax.yaxis.grid(False)
    ax.tick_params(axis="y", labelsize=8.5)
    ax.set_title("The scorecard: what moves an applicant's score most")
    return _save(fig, out_dir, "05_scorecard_points")


def gains(df: pd.DataFrame, out_dir: Path) -> Path:
    x = [0] + [d * 10 for d in df["risk_decile"]]
    y = [0] + list(df["cumulative_default_capture_pct"])
    fig, ax = plt.subplots(figsize=(6.5, 4.4))
    ax.plot(x, y, color=BLUE, lw=2, marker="o", ms=5, label="Scorecard (out-of-fold scores)")
    ax.plot([0, 100], [0, 100], color=GREY, lw=1.5, ls="--", label="Random order")
    top3 = df.set_index("risk_decile").loc[3, "cumulative_default_capture_pct"]
    ax.annotate(f"riskiest 30% of loans\ncontain {top3:.0f}% of defaults", xy=(30, top3), xytext=(42, top3 - 25),
                arrowprops={"arrowstyle": "-", "color": MUTED}, color=TEXT, fontsize=9)
    ax.set_xlabel("Loans reviewed, riskiest first (%)")
    ax.set_ylabel("Defaults reached (%)")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 102)
    ax.legend(loc="lower right")
    ax.set_title("Cumulative gains: the scorecard finds defaults\nmuch faster than random")
    return _save(fig, out_dir, "06_model_gains")


def risk_grades(df: pd.DataFrame, out_dir: Path) -> Path:
    x = range(len(df))
    w = 0.38
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.bar([i - w / 2 for i in x], df["avg_pd_sample_pct"], width=w, color=GREY, edgecolor="white",
           linewidth=2, label="Predicted (out-of-fold)")
    ax.bar([i + w / 2 for i in x], df["actual_default_rate_pct"], width=w, color=BLUE, edgecolor="white",
           linewidth=2, label="Actual")
    for i, r in enumerate(df.itertuples()):
        ax.text(i + w / 2, r.actual_default_rate_pct + 1, f"{r.actual_default_rate_pct:.0f}%", ha="center",
                fontsize=8.5, color=TEXT)
    ax.set_xticks(list(x), [f"{r.risk_grade}\n{r.min_score}-{r.max_score}" for r in df.itertuples()])
    ax.set_xlabel("Risk grade and score range (A = safest 20% of loans)")
    ax.set_ylabel("Default rate in the sample (%)")
    ax.xaxis.grid(False)
    ax.legend(loc="upper left")
    e, a = df.iloc[-1]["actual_default_rate_pct"], df.iloc[0]["actual_default_rate_pct"]
    ax.set_title(f"Grades are well calibrated: grade E defaults at {e:.0f}%, grade A at {a:.0f}%")
    return _save(fig, out_dir, "07_risk_grades")


def cutoff_strategy(df: pd.DataFrame, out_dir: Path) -> Path:
    fig, ax = plt.subplots(figsize=(8, 4.4))
    ax.plot(df["cutoff"], df["cost_per_100_sample"], color=RED, lw=2, label="Sample mix (30% defaults)")
    ax.plot(df["cutoff"], df["cost_per_100_population"], color=BLUE, lw=2, label="Bank's real mix (about 5% defaults)")
    for col, color in [("cost_per_100_sample", RED), ("cost_per_100_population", BLUE)]:
        b = df.sort_values([col, "cutoff"], kind="stable").iloc[0]
        rate = b["approval_rate_sample_pct"] if col == "cost_per_100_sample" else b["approval_rate_population_pct"]
        ax.scatter([b["cutoff"]], [b[col]], color=color, s=60, zorder=3)
        ax.annotate(f"best cut-off {int(b['cutoff'])}\napproves {rate:.0f}%", xy=(b["cutoff"], b[col]),
                    xytext=(b["cutoff"] + (6 if col == "cost_per_100_sample" else -4), b[col] + 22),
                    arrowprops={"arrowstyle": "-", "color": MUTED}, fontsize=8.5, color=TEXT,
                    ha="left" if col == "cost_per_100_sample" else "center")
    ax.set_xlabel("Approval cut-off (approve when score >= cut-off)")
    ax.set_ylabel("Expected cost per 100 applicants\n(bad loan approved = 5, good loan rejected = 1)")
    ax.set_ylim(0, df["cost_per_100_sample"].max() * 1.1)
    ax.legend(loc="center left", bbox_to_anchor=(0.01, 0.45))
    ax.set_title("Judged on the over-sampled data, the bank should reject most applicants;\n"
                 "at the real default rate the best cut-off rejects few")
    return _save(fig, out_dir, "08_cutoff_strategy")


def fairness(df: pd.DataFrame, out_dir: Path) -> Path:
    d = df[df["attribute"] == "age_band"]
    fig, ax = plt.subplots(figsize=(7.5, 4))
    x = range(len(d))
    w = 0.38
    ax.bar([i - w / 2 for i in x], d["actual_default_rate_pct"], width=w, color=GREY, edgecolor="white",
           linewidth=2, label="Actual default rate")
    ax.bar([i + w / 2 for i in x], d["good_borrowers_rejected_pct"], width=w, color=RED, edgecolor="white",
           linewidth=2, label="Good borrowers the cut-off would reject")
    for i, r in enumerate(d.itertuples()):
        ax.text(i + w / 2, r.good_borrowers_rejected_pct + 0.8, f"{r.good_borrowers_rejected_pct:.0f}%",
                ha="center", fontsize=8.5, color=TEXT)
        ax.text(i - w / 2, r.actual_default_rate_pct + 0.8, f"{r.actual_default_rate_pct:.0f}%",
                ha="center", fontsize=8.5, color=MUTED)
    ax.set_xticks(list(x), [f"{v}\n(n={n})" for v, n in zip(d["value"], d["loans"])])
    ax.set_ylabel("%")
    ax.set_ylim(0, d["actual_default_rate_pct"].max() * 1.25)
    ax.set_xlabel("Age band (age is NOT a model input)")
    ax.xaxis.grid(False)
    ax.legend(loc="upper right")
    ax.set_title(f"Fairness check at cut-off {int(d['cutoff'].iloc[0])}: young applicants who repaid\n"
                 "are turned away more often than older ones")
    return _save(fig, out_dir, "09_fairness_by_age")


def make_all(results: dict[str, pd.DataFrame], out_dir: Path = config.FIGURES_DIR) -> list[Path]:
    from .model import PROTECTED
    overall = float(results["01_portfolio_kpis"]["default_rate_pct"].iloc[0])
    return [
        breakdown(results["02_default_by_checking_account"], "checking_account", overall,
                  "Applicants without a checking account default 4x as often\nas those with a healthy one",
                  "01_default_by_checking_account", out_dir),
        breakdown(results["03_default_by_credit_history"], "credit_history", overall,
                  "Past repayment behaviour predicts future behaviour", "02_default_by_credit_history", out_dir),
        breakdown(results["05_default_by_duration"], "duration_band", overall,
                  "The longer the loan, the higher the default rate", "03_default_by_duration", out_dir),
        information_value(results["factor_significance"], PROTECTED, out_dir),
        scorecard(results["scorecard_points"], results["model_coefficients"], out_dir),
        gains(results["12_model_lift_by_decile"], out_dir),
        risk_grades(results["13_risk_grade_summary"], out_dir),
        cutoff_strategy(results["14_cutoff_strategy"], out_dir),
        fairness(results["model_fairness_check"], out_dir),
    ]
