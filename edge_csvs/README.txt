Edge-case CSVs for the Risk Toolkit V1. Columns: Date,Close (rename if your loader expects other names).
Run each with: python project.py --csv FILE

00_valid_baseline      300 normal days; should run cleanly (compare others against it)
01_empty               header only, no rows
02_one_price           fewer than 2 prices
03_two_prices          2 prices -> 1 return: fewer than 2 returns for volatility/Sharpe
04_zero_price          a 0 in the middle
05_negative_price      a negative price
06_unsorted_dates      rows shuffled; sort or reject
07_constant_price      100 identical prices: zero volatility (Sharpe), MDD 0
08_only_rises          strictly rising, rounded to cents: MDD 0, no trough (volatility small but NOT zero)
09_missing_prices      4 blank price cells (2 adjacent)
10_duplicate_dates     a repeated row, and one date repeated with a different price (999)
11_non_numeric_price   "N/A" and "abc" in the price column
12_wrong_columns       header is Day,Price instead of Date,Close
13_short_30_days       30 days: the under-60-days warning
14_multi_day_fall      peak day 2 (120), trough day 5 (90), MDD -0.25 over several days
15_constant_growth     100 days, unrounded 100 x 1.002^n: identical returns, volatility ~0 (Sharpe undefined)
