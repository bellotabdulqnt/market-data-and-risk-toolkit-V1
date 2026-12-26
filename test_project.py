# Tests for project.py (Market Data and Risk Toolkit V1).
# Written with the help of Claude (Anthropic), an AI assistant, as permitted
# for the CS50P final project; the functions under test are my own.
import math

import pandas as pd
import pytest

from project import (
    annualised_return,
    annualised_volatility,
    daily_returns,
    drawdown,
    load_csv,
    max_drawdown,
    sharpe_ratio,
)


def series(values, start="2024-01-02"):
    """A price Series on consecutive business days, built by hand."""
    index = pd.bdate_range(start, periods=len(values), name="Date")
    return pd.Series(values, index=index, dtype=float, name="Close")


# daily_returns -------------------------------------------------------------

def test_daily_returns():
    returns = daily_returns(series([100, 110, 99])).dropna()
    assert returns.tolist() == pytest.approx([0.10, -0.10])


def test_daily_returns_sorts_dates():
    prices = series([100, 110, 99])
    shuffled = prices.iloc[[2, 0, 1]].copy()
    returns = daily_returns(shuffled).dropna()
    assert returns.tolist() == pytest.approx([0.10, -0.10])


@pytest.mark.parametrize("bad", [[100, 0, 105], [100, -5, 105]])
def test_daily_returns_rejects_non_positive_prices(bad):
    with pytest.raises(ValueError):
        daily_returns(series(bad))


# annualised_return ---------------------------------------------------------

def test_annualised_return():
    # 252 equal daily returns that double the price give exactly +100%
    step = 2 ** (1 / 252) - 1
    returns = pd.Series([step] * 252)
    assert annualised_return(returns, periods=252) == pytest.approx(1.0)


def test_annualised_return_round_trip_is_zero():
    returns = daily_returns(series([100, 120, 90, 100]))
    assert annualised_return(returns, periods=252) == pytest.approx(0.0, abs=1e-12)


# annualised_volatility -----------------------------------------------------

def test_annualised_volatility_constant_return_is_zero():
    returns = pd.Series([0.002] * 50)
    assert annualised_volatility(returns, periods=252) == pytest.approx(0.0, abs=1e-12)


def test_annualised_volatility():
    # sample std of [0.1, -0.1] is sqrt(0.02); scaled by sqrt(252)
    returns = pd.Series([0.1, -0.1])
    expected = math.sqrt(0.02) * math.sqrt(252)
    assert annualised_volatility(returns, periods=252) == pytest.approx(expected)


# sharpe_ratio --------------------------------------------------------------

def test_sharpe_ratio():
    returns = pd.Series([0.01, -0.005, 0.02, 0.0, 0.015])
    expected = returns.mean() / returns.std() * math.sqrt(252)
    assert sharpe_ratio(returns, periods=252, rf=0.0) == pytest.approx(expected)


def test_sharpe_ratio_positive_rf_is_smaller():
    returns = pd.Series([0.01, -0.005, 0.02, 0.0, 0.015])
    assert sharpe_ratio(returns, periods=252, rf=0.04) < sharpe_ratio(returns, periods=252, rf=0.0)


def test_sharpe_ratio_flat_prices_is_nan():
    returns = daily_returns(series([100.0] * 30)).dropna()
    assert math.isnan(sharpe_ratio(returns, periods=252, rf=0.04))


def test_sharpe_ratio_constant_growth_is_nan():
    returns = daily_returns(series([100 * 1.002 ** i for i in range(100)])).dropna()
    assert math.isnan(sharpe_ratio(returns, periods=252, rf=0.04))


# drawdown and max_drawdown -------------------------------------------------

def test_drawdown():
    d = drawdown(series([100, 120, 90, 130]))
    assert d.tolist() == pytest.approx([0.0, 0.0, -0.25, 0.0])


def test_drawdown_never_positive():
    d = drawdown(series([100, 95, 110, 105, 120, 80, 90]))
    assert (d <= 0).all()


def test_max_drawdown():
    prices = series([100, 120, 90, 130])
    depth, peak, trough = max_drawdown(prices, drawdown(prices))
    assert depth == pytest.approx(-0.25)
    assert peak == prices.index[1]
    assert trough == prices.index[2]


def test_max_drawdown_multi_day_fall():
    # The peak is not the day before the trough
    prices = series([100, 120, 110, 95, 90, 98, 104, 115, 121, 125])
    depth, peak, trough = max_drawdown(prices, drawdown(prices))
    assert depth == pytest.approx(-0.25)
    assert peak == prices.index[1]
    assert trough == prices.index[4]


def test_max_drawdown_only_rises_is_zero():
    prices = series([100, 101, 105, 110])
    depth, _, _ = max_drawdown(prices, drawdown(prices))
    assert depth == pytest.approx(0.0)


# load_csv (local files only, no downloads) ---------------------------------

def write_csv(tmp_path, text):
    path = tmp_path / "prices.csv"
    path.write_text(text)
    return path


ALL = (pd.Timestamp("2000-01-01"), pd.Timestamp("2030-01-01"))


def test_load_csv(tmp_path):
    path = write_csv(tmp_path, "Date,Close\n2024-01-02,100\n2024-01-03,101\n2024-01-04,102\n")
    prices, skipped = load_csv(path, *ALL)
    assert prices.tolist() == [100, 101, 102]
    assert skipped == 0


def test_load_csv_skips_missing_prices(tmp_path):
    text = "Date,Close\n2024-01-02,100\n2024-01-03,\n2024-01-04,102\n2024-01-05,103\n2024-01-08,104\n"
    prices, skipped = load_csv(write_csv(tmp_path, text), *ALL)
    assert len(prices) == 4
    assert skipped == 1


def test_load_csv_slices_by_date_range(tmp_path):
    rows = "".join(f"2024-01-{d:02d},{100 + d}\n" for d in (2, 3, 4, 5, 8, 9, 10))
    path = write_csv(tmp_path, "Date,Close\n" + rows)
    # Start on a Saturday: slicing begins on the next trading day
    prices, _ = load_csv(path, pd.Timestamp("2024-01-06"), pd.Timestamp("2024-01-10"))
    assert prices.index[0] == pd.Timestamp("2024-01-08")
    assert len(prices) == 3


@pytest.mark.parametrize(
    "text",
    [
        "Date,Close\n",                                              # no rows
        "Day,Price\n2024-01-02,100\n2024-01-03,101\n2024-01-04,102\n",  # wrong columns
        "Date,Close\n2024-01-02,100\n2024-01-03,101\n",               # too few prices
        "Date,Close\n2024-01-02,100\n2024-01-03,101\n2024-01-03,999\n2024-01-04,102\n",  # conflicting dates
    ],
)
def test_load_csv_rejects_bad_files(tmp_path, text):
    with pytest.raises(ValueError):
        load_csv(write_csv(tmp_path, text), *ALL)


def test_load_csv_rejects_range_outside_file(tmp_path):
    path = write_csv(tmp_path, "Date,Close\n2024-01-02,100\n2024-01-03,101\n2024-01-04,102\n")
    with pytest.raises(ValueError):
        load_csv(path, pd.Timestamp("2025-01-01"), pd.Timestamp("2025-02-01"))


MULTI = (
    "Date,ticker,Close\n"
    "2024-01-02,A,100\n2024-01-02,B,50\n"
    "2024-01-03,A,101\n2024-01-03,B,51\n"
    "2024-01-04,A,102\n2024-01-04,B,52\n"
)


def test_load_csv_filters_by_ticker(tmp_path):
    prices, _ = load_csv(write_csv(tmp_path, MULTI), *ALL, ticker="A")
    assert prices.tolist() == [100, 101, 102]


def test_load_csv_rejects_missing_ticker(tmp_path):
    with pytest.raises(ValueError):
        load_csv(write_csv(tmp_path, MULTI), *ALL, ticker="Z")