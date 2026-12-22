"""Recalculate the four test portfolios' metrics from saved daily values (slide 10)."""

import csv
import math
from datetime import date
from pathlib import Path


RESULTS = Path(__file__).resolve().parent / "results"
PORTFOLIOS = ("Dinamik", "Eşleşmiş", "60/40", "SPY")


def main_case(filename):
    with (RESULTS / filename).open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            if row["period"] == "2020-2025" and row["bp"] == "10":
                yield row


def recalculate(values, years):
    # Include the first purchase cost by starting at the prior year's cash balance.
    returns = [(end - start) / start for start, end in zip(values, values[1:])]
    mean = math.fsum(returns) / len(returns)
    variance = math.fsum((r - mean) ** 2 for r in returns) / (len(returns) - 1)
    volatility = math.sqrt(252 * variance)
    return {
        "sharpe": 252 * mean / volatility,
        "volatility": volatility,
        "cagr": math.expm1(math.log(values[-1] / values[0]) / years),
    }


def main():
    summaries = list(main_case("metrics.csv"))
    if sorted(row["strategy"] for row in summaries) != sorted(PORTFOLIOS):
        raise ValueError("Expected one 10 bp summary per test portfolio.")

    paths = {name: [] for name in PORTFOLIOS}
    for row in main_case("daily_nav.csv"):
        paths[row["strategy"]].append((date.fromisoformat(row["date"]), float(row["nav"])))

    calendar = [day for day, _ in paths["SPY"]]
    if calendar != sorted(set(calendar)) or len(calendar) < 3:
        raise ValueError("Missing, duplicated or unordered daily observations.")
    years = (calendar[-1] - calendar[0]).days / 365.25
    for row in summaries:
        name = row["strategy"]
        dates, values = zip(*paths[name])
        if list(dates) != calendar or len(values) != int(row["days"]) + 1:
            raise ValueError(f"{name}: inconsistent test calendar.")
        if dates[0] != date(2019, 12, 31) or dates[-1] != date(2025, 12, 31) or values[0] != 10_000:
            raise ValueError(f"{name}: unexpected test dates or opening balance.")
        metrics = recalculate(values, years)
        for key, actual in metrics.items():
            if not math.isclose(actual, float(row[key]), abs_tol=1e-10, rel_tol=1e-10):
                raise ValueError(f"{name}: {key} is {actual}, expected {row[key]}.")
        print(f"{name:10}  Sharpe {metrics['sharpe']:.3f}  "
              f"Volatility {metrics['volatility']:.2%}  CAGR {metrics['cagr']:.2%}")


if __name__ == "__main__":
    main()
