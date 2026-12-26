#   Welcome to Market Data and Risk Toolkit V1
#   Import the required modules for the toolkit to work, as seen in requirements.txt
#   You may as well run 'pip install -r requirements.txt'

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from datetime import datetime, timedelta, date
import yfinance as yf
import pandas as pd
import numpy as np
from tabulate import tabulate
import argparse
import math
import sys

#   main() carries all the sys.exit commands, via catching of exceptions in the try->except block.
#   It is also where all the callable functions run and where argparse is initiated.

def main():
    parser = argparse.ArgumentParser(prog='Market Data and Risk Toolkit V1', description='Market Data and Risk Toolkit V1: return, volatility, Sharpe ratio and maximum drawdown for one stock or ETF.')
    parser.add_argument('--tick', help='Market ticker symbol to be analysed. For example, \'SPY\'.', default=None)
    parser.add_argument('--stock_market', default='US', help='Stock market where the ticker is located. By default, US market is used unless otherwise specified')
    parser.add_argument('--start', type=date.fromisoformat, default=(datetime.today().date() - timedelta(days=365*5)), help='Starting date for market data. Default is 5 years before current day')
    parser.add_argument('--end', type=date.fromisoformat, default=datetime.today().date(), help='Ending date for market data. Default is current day')
    parser.add_argument(
        '--csv', default=None, help='Optional CSV command to load market data from a local CSV instead of downloading from yfinance. CSV must be in root directory of the project file'
                        )
    
    parser.add_argument(
        '--rf', default=0.04, help='Market risk-free rate used to calculate Sharpe Ratio. The default here is 0.04, but different stock markets have different values'
                        )

    parser.add_argument('--tradingdays', help='Number of trading days to be used in place of function defaults. If unsure, do not use')

    parser.add_argument('--chart', default='price_and_drawdown.png', help='File path and name to save the extracted plot. Saves to current folder by default')
    args = parser.parse_args()

#   Yahoo finance(yfinance) has a set of compatible countries based on the stock options and equities they offer data on.
#   At some point in the future, it may be wise to include such to allow country filtering, although I would not really know, since this is my first encounter

    yfinance_markets = [
    "AR", "AU", "AT", "BE", "BR", "CA", "CL", "CN", "CO",
    "CZ", "DK", "EG", "EE", "FI", "FR", "DE", "GR", "HK",
    "HU", "IS", "IN", "ID", "IE", "IL", "IT", "JP", "KW",
    "LV", "LT", "MY", "MX", "NL", "NZ", "NO", "PH", "PL",
    "PT", "QA", "RO", "SA", "SG", "ZA", "KR", "ES", "SE",
    "CH", "TW", "TH", "TR", "AE", "GB", "US", "VE", "VN",
    ]

    if args.end <= args.start:
        sys.exit('Start date must be before end date')

    if args.stock_market in yfinance_markets and args.csv is None and args.tick is not None:
        try:
            stock_data, skipped = load_prices(args.tick, args.start, args.end)
        except ValueError as e:
            sys.exit(str(e))
    elif args.csv is not None:
        try:
            stock_data, skipped = load_csv(path=args.csv, start=pd.Timestamp(args.start), end=pd.Timestamp(args.end), ticker=args.tick)        
        except ValueError as e:
            sys.exit(str(e))
      
    else:
        sys.exit('Please provide a valid stock market or CSV, and try to include a real ticker.')

    try:
        d_return = daily_returns(stock_data)
    except ValueError as e:
        sys.exit(str(e))
    print(f'\nSkipped {skipped} rows of market data\n')


    if args.tradingdays:
        trading_period = int(args.tradingdays)
    else:
        trading_period = 252

#   Why are there acronyms for Nigeria separately, you ask?
#   Well for starters, it's my country, so I do need to also work with their market data.
#   But the info online suggests that the NGX annual trading days are different.

    ann_return = annualised_return(d_return, periods=(250 if args.stock_market in ("NG", "NGN", "NGX") else trading_period))
    ann_vol = annualised_volatility(d_return, periods=(250 if args.stock_market in ("NG", "NGN", "NGX") else trading_period))

    r_f = float(args.rf)
    
    sharpe = sharpe_ratio(d_return, periods=(250 if args.stock_market in ("NG", "NGN", "NGX") else trading_period), rf=r_f)
    drdown = drawdown(stock_data)
    mddown, peak_date, trough_date = max_drawdown(stock_data, drdown)

    table = [
        ['Ticker', ticker:=(args.csv if args.tick==None else args.tick)],
        ['Start Date', stock_data.index[0]],
        ['End Date', stock_data.index[-1]],
        ['Number of Trading Days', f'{stock_data.size}'],
        ['Annualised Return', f'{ann_return*100:.2f}%'],
        ['Annualised Volatility', f'{ann_vol*100:.2f}%'],
        [f'Sharpe Ratio(risk free rate {r_f})', "undefined" if math.isnan(sharpe) else f'{sharpe:.2f}'],
        ['Maximum Drawdown', f'{mddown*100:.2f}%'],
        ['Peak Date', peak_date.date()],
        ['Trough Date', trough_date.date()],
    ]

    if stock_data.size < 60:
        print(f'''
        Warning: only {stock_data.size} trading days of data.
        Annualised figures from so short a period are unreliable;
        use at least 60 days, ideally 252 or more.'''
        )

    elif stock_data.size<252:
        print(f'''
        Warning: {stock_data.size} trading days of data (under one year).
        Annualised return and Sharpe ratio are extrapolated and may be misleading;
        volatility is still usable.'''
        )

    if (ann_vol, ann_return, mddown) == (0, 0, 0):
        print(f'''
        Warning: the price is unchanged at {stock_data.iloc[0]} across all {stock_data.size} trading days
        ({stock_data.index[0]} to {stock_data.index[-1]}). Return, volatility and drawdown are all 0
        and the Sharpe ratio is undefined. Check the input data.'''

        )

    elif math.isclose(ann_vol, 0, abs_tol=1e-12):
        print(f'''
        Warning: prices show zero volatility over {stock_data.index[0]} to {stock_data.index[-1]}
        (every daily return is identical). This is unusual for market data; check the input.
        Sharpe ratio is undefined.'''
        ) 


    print(tabulate(table, headers=[f'\nMarket Analysis of {ticker}']))


#   This part was especially hard. I will never enjoy Matplotlib. But it was more tiresome than complex

    fig, (axs1, axs2) = plt.subplots(2)

    fig.subplots_adjust(wspace=0.35, hspace=0.45, top=0.88)
    axs1.set_title('Price')
    axs1.plot(stock_data.dropna(inplace=False))
    axs2.set_title('Drawdown')
    axs2.plot(drdown, 'tab:orange')
    axs2.fill_between(drdown.index, drdown, alpha=0.7)
    axs2.annotate(
        f'Maximum\nDrawdown: {mddown:.2f}',
        xy=(trough_date, mddown), xycoords='data',
        xytext=(0.5, 0.5), textcoords='axes fraction',
        arrowprops=dict(arrowstyle="->", connectionstyle="arc3,rad=-0.3"), annotation_clip=False
    )
    plt.savefig(args.chart)
    plt.close()


#   Callable Functions-------------------------------------------------------------------------------------------------------------------------

#   By the way, Pandas is the worst library I have ever had to open documentation for(so far).
#   The documentation is hard to swallow and overloaded with functions, yet there are so few example cases for the ones I need the most.

#   load_prices() -> Downloads the market data from yfinance based on the provided ticker symbol.
#   Usually the country symbol does nothing here because the ticker already gets what you need
def load_prices(ticker, dstart, dend):
    try:
        datae = yf.download(tickers=ticker, start=dstart, end=dend, multi_level_index=False, auto_adjust=True, progress=False)
    except Exception:
        raise ValueError('Download failed for ticker. Check your connection, or use --csv FILE.')
    if datae.empty:
        raise ValueError('No data for ticker: the ticker may not exist, or there is no internet connection. Use --csv FILE to work offline.')
    data = datae.dropna()
    return (data['Close'], (len(datae) - len(data)))

#   load_csv() -> Opens a CSV file if called for in the command-line.
#   The point of the country and ticker symbol is for the cases where a CSV may cut accross an entire continent or a whole assortment of tickers.

def load_csv(path, start, end, ticker=None, close='Close', date='Date'):
    market_data = pd.read_csv(path)
    if market_data.empty:
        raise ValueError('CSV has no data rows.')
    if date not in market_data.columns or close not in market_data.columns:
        raise ValueError(f'CSV must have columns \'Date\' and \'Close\'; found: {market_data.columns}')

    market_data[date] = pd.to_datetime(market_data[date])
    
    market_data.drop_duplicates(subset=[date, close], inplace=True)
    market_bool = market_data.duplicated(subset=[date])
    if any(market_bool):
        raise ValueError('Duplicate date entries found with different prices. Please use a valid CSV.')    

    market_data.set_index(date, inplace=True)
    market_data.sort_index(inplace=True)
    market = market_data.loc[start:end]
    if market.empty:
        raise ValueError(f'No data between {start} and {end}; the file covers {market_data.index[0]} to {market_data.index[-1]}')
    if ticker is not None and 'ticker' in market.columns:
        ticker_market = market.loc[market['ticker']==ticker]
        market_series = ticker_market[close]
        market_series = pd.to_numeric(market_series, errors='coerce')
        market_series_drop = market_series.dropna()
        if market_series_drop.empty or market_series_drop.index.size<3:
            raise ValueError('Only 2 or less usable rows in CSV; at least 3 are needed.')
        return (market_series_drop, len(market_series) - len(market_series_drop))
    else:
        market_series = market[close]
        market_seri = pd.to_numeric(market_series, errors='coerce')
        market_seri.dropna(inplace=True)
        if market_seri.empty or market_seri.index.size<3:
            raise ValueError('Only 2 or less usable rows in CSV; at least 3 are needed.')
        skipped = len(market_series) - len(market_seri)
        return market_seri, skipped
    

# daily_returns() -> Calculates the percentage daily increment on the previous stock price, for each price.
# The first price usually has no returns value, so the rest of the metrics are computed on n-1 prices

def daily_returns(prices: pd.Series):
    prices.sort_index(inplace=True)
    if any(price<=0 for price in np.nditer(prices.values)):
        raise ValueError(f'Zero or negative price value at {prices.index[prices<=0]}. Prices must be positive')
    return_series = prices.pct_change()
    return return_series

#   annualised_return() -> Calculates the yearly return geometrically.
#   Done this way to account for compounding effect, which is a more realistic behaviour.

def annualised_return(returns:pd.Series, periods):
    returns.dropna(inplace=True)
    r_geo = (((1 + returns).prod())**(periods/returns.size)) - 1
    return r_geo



def annualised_volatility(returns:pd.Series, periods):
    std_ann = returns.std()*math.sqrt(periods)
    return std_ann

def sharpe_ratio(returns:pd.Series, periods, rf):
    rf_daily = ((1 + rf)**(1/periods)) - 1
    sd_vol = (returns - rf_daily).std()
    if math.isclose(sd_vol, 0, abs_tol=1e-12):
        return float('nan')
    else:
        sharpe = (((returns - rf_daily).mean())/sd_vol)*math.sqrt(periods)
        return sharpe

def drawdown(prices: pd.Series):
    ddt = (prices/(prices.cummax())) - 1
    ddt.dropna(inplace=True)
    return ddt

def max_drawdown(prices: pd.Series, d_t:pd.Series):
    mdd = d_t.min()
    pricemax = prices.cummax()
    pricemax.dropna(inplace=True)
    trough_date = d_t.iloc[::-1].idxmin()
    peak_val = pricemax.get(trough_date)
    peak_dates = prices[prices==peak_val]
    peak_date = peak_dates.iloc[::-1].idxmin()
    return (mdd, peak_date, trough_date)
    

if __name__ == "__main__":
    main()
