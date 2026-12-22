# Volatility-based SPY allocation

AD49F · Fall 2026 · Historical paper-trading study

**Team:** Altan Özözen, Özgür Tülüce and Ahmet Turgutalp

**Did varying the equity weight with SPY volatility improve the Sharpe ratio relative to a fixed allocation calibrated on historical exposure?** In 2020–2025 the dynamic strategy earned a Sharpe ratio of **0.735** versus **0.776** for the matched portfolio. The dynamic portfolio experienced a smaller maximum drawdown and earned a lower compound annual return.

| Portfolio | Final value | CAGR | Annual volatility | Sharpe | Max drawdown |
|---|---:|---:|---:|---:|---:|
| Dynamic | $16,124 | 8.29% | 11.82% | 0.735 | −20.59% |
| Matched fixed | $19,257 | 11.54% | 15.70% | 0.776 | −25.18% |
| 60/40 | $16,846 | 9.08% | 12.33% | 0.769 | −21.20% |
| SPY buy and hold | $22,883 | 14.79% | 20.74% | 0.771 | −33.72% |

Each portfolio starts with $10,000. The table includes 10 basis points per dollar bought or sold. The pre-specified Sharpe difference (dynamic minus matched) was −0.0415 using unrounded values. [Full results](results/metrics.csv)

![Daily portfolio values in USD, 2020–2025](results/nav.svg)

The chart and CSV files use the original Turkish labels. “Dinamik” means dynamic and “Eşleşmiş” means matched fixed.

## Reproduce the results

The final report cites [revision 2c2d96e](https://github.com/saydirman/ad49f-spy-volatility/tree/2c2d96e4af2650c46de939c866ff2d2bff1f3fec). Its first two commands reproduce all eight result files. We added the [independent check](https://github.com/saydirman/ad49f-spy-volatility/blob/7e29bdf6aaedf2d3290eb3b9baea5f7e1aaeba37/verify.py) in revision `7e29bdf`. Both revisions contain identical data, simulation code and results.

Use Python 3.9 or later with the standard library. Run these commands from the repository root in order.

```sh
python3 backtest.py
python3 extra.py
python3 verify.py
```

1. [backtest.py](backtest.py) writes the main results and validation log.
2. [extra.py](extra.py) checks the 20-day daily values against that run and writes the two exploratory tables for slides 7 and 8.
3. [verify.py](verify.py) independently recalculates the Sharpe ratio, annualized volatility and CAGR for all four test portfolios from [daily portfolio values](results/daily_nav.csv). It compares the 12 figures with [metrics.csv](results/metrics.csv) at 10 bp. You can run this check directly on the committed results.

The first two scripts read [the bundled data](data/SPY_IEF.csv) and write to [results](results/). To use the full class CSV, append the same quoted file path to the first two commands. Minor floating-point differences can occur across Python versions.

**Data source.** The AD49F class snapshot of 20 December 2026 attributes adjusted prices to Yahoo Finance. The included file preserves the date, SPY and IEF columns and all 5,778 observations from the original `etf_adj_close_matrix.csv`. The study uses **5,535 daily observations from 2 January 2004 through 31 December 2025** (slide 3). The remaining 243 rows are from 2026 and fall outside the study. The scripts sort dates, reject duplicate dates and invalid prices, and use the supplied trading calendar. Entire dates absent from the source would require an external calendar to detect. Adjusted prices include distributions and splits.

## Strategy and test design

The [original protocol](strategy.md) records the hypothesis and test rules. If high volatility persists, reducing equity exposure may limit losses enough to improve the Sharpe ratio. The risk is missing a rapid recovery.

At the last close of each month, compute the sample standard deviation of the latest 20 daily simple SPY returns using 21 closes. Multiply by the square root of 252 to obtain annualized volatility. Target SPY weight equals the smaller of 100% and 10% divided by volatility. At zero volatility the target is 100%. IEF receives the balance. The 10% parameter scales equity exposure. IEF also fluctuates, so portfolio volatility can exceed 10%.

- **Timing.** Value existing shares through the next trading day's close, then rebalance at that close. Share counts stay fixed between trades. Fractional shares are allowed. There is no leverage, short selling or final liquidation.
- **Periods.** 2004 supplies signal history. Development runs from 2005 through 2019. The historical test runs from 2020 through 2025. Each window starts independently in cash at the prior year-end close. The 2020 test uses the December 2019 signal.
- **Benchmarks.** Buy and hold SPY, rebalance monthly to 60% SPY and 40% IEF, or rebalance monthly to the development-period average daily SPY weight of 76.91%. The matched target stays fixed across all cost scenarios.
- **Costs.** The main case applies 5 bp commission plus 5 bp slippage on both buys and sells, including the first purchase. The code solves for portfolio value after fees before allocating shares. Scenarios cover 0, 5, 10, 25 and 50 bp per side.
- **Measures.** Sharpe uses the daily arithmetic mean divided by sample standard deviation, annualized by the square root of 252 with a zero risk-free rate. CAGR uses elapsed calendar days divided by 365.25. Drawdown tracks declines from the previous peak. Trading days and annual gross volume exclude initial purchases.

## Audit trail

| File | What to check |
|---|---|
| [Validation log](results/checks.txt) | Volatility calculation, trading delay, cash balance, future-price perturbation, benchmark calibration and zero-cost SPY |
| [Trade log](results/trades.csv) | Signal date, next close, weights, signed orders, fees and cash reconciliation at 10 bp |
| [Daily values](results/daily_nav.csv) | Independent development and test histories with realized SPY weights |
| [SPY targets](results/target.svg) | Monthly target allocation in the historical test |
| [Annual stress comparisons](results/stress.csv) | Returns and drawdowns within selected calendar years |
| [Window sensitivity](results/sensitivity.csv) | Dynamic results and matching benchmark for each lookback |

The stress years and alternative windows were selected after seeing the main result. They are exploratory. The 2008 comparison belongs to development, so it excludes the benchmark calibrated through 2019. For the 10-, 20-, 30- and 60-day windows, each fixed target uses its own development average. The primary strategy retains the 20-day window.

## Interpretation and limitations

The dynamic portfolio averaged 69.33% SPY in the test, while the matched portfolio averaged 77.05%. Exposure differences and timing both matter. The Sharpe gap was negative even at zero transaction costs. IEF carries interest-rate risk, and fixed trading costs omit variation in liquidity. The results cover one historical test period. We did not test statistical significance.

Using ETF histories avoids reconstructing the index from today's constituents. Choosing two ETFs that survived the full period may still introduce selection bias.

## Team contributions and AI use

Altan Özözen, Özgür Tülüce and Ahmet Turgutalp contributed equally across all stages of the project. We jointly designed the strategy, checked the data and calculations, interpreted the results, and prepared the report and presentation.

We recorded the original strategy in [commit 94e1d37](https://github.com/saydirman/ad49f-spy-volatility/commit/94e1d37e45cabadf71910bae0852201570ccbf2f) under the name AD49F. Codex made the initial code, analysis and README commits on the team's behalf.

We used Codex to reproduce the backtest, verify the calculations, analyze selected years and alternative volatility windows, and write the final report. We used Claude to prepare the presentation.
