# Market Data and Risk Toolkit V1

#### Video Demo: https://youtu.be/tCnMdFbl2KU

#### Description:

Market Data and Risk Toolkit V1 is a command-line program that takes the price history of a single stock or ETF, either downloaded from Yahoo Finance or loaded from a local CSV file, and reports the standard figures an investor uses to judge risk and return: annualised return, annualised volatility, the Sharpe ratio, and the maximum drawdown with the dates it started and ended. It prints them as a table and saves a two-panel chart of the price and its drawdown.

This is my final project for CS50's Introduction to Programming with Python (CS50P). It is deliberately limited to one ticker at a time; a second version will build on it with several assets, SQLite storage and an animated yield curve, importing this project's functions as a package.

This is also my first official python project of all time and also my first ever hand-coded project in all of computer programming. I have never self made a project in python or any programming language before this.

## Usage

```
pip install -r requirements.txt

python project.py --tick SPY
python project.py --tick SPY --start 2020-01-01 --end 2020-12-31
python project.py --csv prices.csv --rf 0.04 --chart my_chart.png
```

| Option | Meaning | Default |
| --- | --- | --- |
| `--tick` | Ticker to download, for example `SPY` | none |
| `--csv` | Load prices from a CSV file instead of downloading | none |
| `--start`, `--end` | Date range, written `YYYY-MM-DD` | last five years up to today |
| `--rf` | Annual risk-free rate as a decimal, used for the Sharpe ratio | `0.04` |
| `--stockmarket` | Market code; `NG`, `NGN` or `NGX` use 250 trading days a year  by default unless otherwise specified. Some years have 237, like 2025 for example. | `US` |
| `--tradingdays` | Override the number of trading days per year | `252` |
| `--chart` | File name for the saved chart | `price_and_drawdown.png` |

A CSV must have exactly two named columns, `Date` and `Close`, where `Close` is the **adjusted** closing price. Column names are case-sensitive. The tool cannot adjust prices itself, so the file should already account for dividends and splits. If the file also has a `ticker` column, `--tick` selects one ticker's rows.

## Files

- **`project.py`**: the whole program. `main()` parses the command line, loads the data, prints warnings and the table, and saves the chart. The other functions are:
  - `load_prices` and `load_csv` read and clean the data, and are the only functions that touch the network or the disk.
  - `daily_returns`, `annualised_return`, `annualised_volatility`, `sharpe_ratio`, `drawdown` and `max_drawdown` do the maths. They take a pandas Series and return a number or a Series.
- **`test_project.py`**: 27 pytest tests built from small hand-made price series, with answers worked out on paper beforehand. No test downloads anything.
- **`requirements.txt`**: the libraries the program needs: yfinance, pandas, numpy, matplotlib and tabulate (plus pytest for the tests).
- **`crosscheck.csv` and `crosscheck.xlsx`**: the independent spreadsheet check described under Validation.
- **`edge_csvs`**: a folder containing 15 edge case CSVs and one ideal CSV as control. 

## Design choices

**The maths never touches the network or the disk.** Every metric function is pure: it takes a Series and returns a result, with no printing and no file access. This makes each one testable with tiny inputs, and it is what lets version 2 import them unchanged. All errors are raised as `ValueError` (or `FileNotFoundError` for a missing file) inside the function that detects them, and caught in one place in `main()`, which exits with the message.

**Adjusted prices and simple returns.** Adjusted closes remove the artificial drops caused by dividends and splits, so returns computed from them are true total returns. I use simple daily returns, P(t) / P(t−1) − 1, throughout.

**Geometric annualised return.** I compound the daily returns and scale them to a year, rather than multiplying the average daily return by 252. The geometric figure is what an investor actually earned per year; the arithmetic one overstates it, more so when prices are volatile.

**Sample standard deviation.** Volatility uses the sample standard deviation (dividing by n − 1, the pandas default) multiplied by √252.

**Sharpe ratio from daily excess returns.** I convert the annual risk-free rate to a daily one, subtract it from each day's return, and divide the mean of those excess returns by their standard deviation, then scale by √252. This is the stricter of the two common definitions. Because it uses an arithmetic mean, it will not equal the table's annualised return divided by its volatility; the gap is small over long periods and large over short ones.

**Zero volatility returns NaN, not an error.** If every daily return is identical, the Sharpe ratio is undefined. Rather than stop the program, `sharpe_ratio` returns NaN, the table shows "undefined", and a warning is printed, so the other valid figures still appear. The check uses a small tolerance, because floating-point arithmetic rarely produces an exact zero.

**Strict, predictable input.** Column names must match exactly; I chose not to guess at alternatives. Exact duplicate rows are dropped, but the same date with two different prices is rejected, since there is no way to know which is right. Missing and non-numeric prices are skipped and counted. Prices of zero or below are rejected as corrupt data.

**Dates are sliced, not looked up.** The requested range is applied as a slice of a sorted date index, so start and end dates that fall on weekends or holidays, or outside the file, still work. The table shows the first and last dates actually used.

**Warnings rather than refusals for short data.** Fewer than 60 trading days, or fewer than 252, triggers a warning that annualised figures are unreliable, since there is no hard minimum beyond needing enough prices to compute anything.

The Nigerian market code uses a number of 250 because in the Nigerian Stock Exchange, we typically have 250 trading days.

## Validation

- **Spreadsheet cross-check:** 27 days of SPY prices were run through the tool and through spreadsheet formulas in `crosscheck.xlsx`. Return, volatility, Sharpe ratio and maximum drawdown agree to four decimal places.
- **Known event:** SPY over 2020 shows a maximum drawdown of −33.7% from 19 February to 23 March, matching the COVID-19 crash.
- **Sanity ranges:** over five years, SPY shows volatility of about 18% and a Sharpe ratio of about 0.4, both typical for a broad US index.

## Limitations

- Yahoo Finance data comes through yfinance, an unofficial library; its behaviour can change between versions, and Yahoo may revise adjusted history slightly over time.
- yfinance treats the end date as exclusive, so the last day of data is the trading day before `--end`.
- The default risk-free rate (0.04) is a fixed approximation; for accurate figures, pass the average 3-month Treasury bill rate for your period with `--rf`.
- Only one ticker is analysed per run.
- Anyone using this tool is actually required to edit the headings of their CSV files to match the tool. This is for simplicity purposes.
- Carried-forward prices create artificial zero-return days. For illiquid stocks, those days slightly understate volatility

## Future work (version 2)

Several tickers at once, weekly and monthly returns, a wealth index across assets, SQLite storage, and an animated yield curve, with this project imported as a package.

## Use of AI

I used Claude (Anthropic) as a supplement to the introductory finance background gained from online courses and for reviewing my completed code. test_project.py, and the first draft of this README were written with its help; the design and implementation of project.py are entirely my own.
