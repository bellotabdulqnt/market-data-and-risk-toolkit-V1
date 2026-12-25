import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import yfinance as yf
import pandas as pd
import numpy as np
from tabulate import tabulate
import argparse
import math
import sys

def main():
    parser = argparse.ArgumentParser(prog='Market Data and Risk Toolkit V1')
    parser.add_argument('tick', help='Market ticker symbol to be analysed. For example, \'SPY\'.')
    parser.add_argument('--stock_market', default='US', help='Stock market where the ticker is located. By default, US market is used unless otherwise specified')
    parser.add_argument('--start', default=(datetime.today().date() - timedelta(days=365*5)), help='Starting date for market data. Default is 5 years before current day')
    parser.add_argument('--end', default=datetime.today().date(), help='Ending date for market data. Default is current day')
    parser.add_argument(
        '--csv', default=None, help='Optional CSV command to load market data from a local CSV instead of downloading from yfinance. CSV must be in root directory of the project file'
                        )
    
    parser.add_argument(
        '--rf', default=0.04, help='Market risk-free rate used to calculate Sharpe Ratio. The default here is 0.04, but different stock markets have different values'
                        )

    parser.add_argument('--chart', default='price_and_drawdown.png', help='File path and name to save the extracted plot. Saves to current folder by default')
    args = parser.parse_args()

    yfinance_markets = [
    "AR", "AU", "AT", "BE", "BR", "CA", "CL", "CN", "CO",
    "CZ", "DK", "EG", "EE", "FI", "FR", "DE", "GR", "HK",
    "HU", "IS", "IN", "ID", "IE", "IL", "IT", "JP", "KW",
    "LV", "LT", "MY", "MX", "NL", "NZ", "NO", "PH", "PL",
    "PT", "QA", "RO", "SA", "SG", "ZA", "KR", "ES", "SE",
    "CH", "TW", "TH", "TR", "AE", "GB", "US", "VE", "VN",
    ]

    if args.stock_market in yfinance_markets and args.csv == None and args.tick != None:
        stock_data = load_prices(args.tick, args.start, args.end)
    elif args.stock_market==('NGN' or 'NGX' or 'NG') and args.csv != None:
        stock_data = load_csv(path=args.csv, start=args.start, end=args.end, ticker=args.tick, close='adj_close', date='date')
    elif args.csv!=None:
        stock_data = load_csv(path=args.csv, start=args.start, end=args.end, ticker=args.tick)        
    else:
        sys.exit('Please provide a valid stock market or CSV, and try to include a real ticker.')
    d_return = daily_returns(stock_data)
    ann_return = annualised_return(d_return, periods=(250 if args.stock_market==('NGN' or 'NGX' or 'NG') else 252))
    ann_vol = annualised_volatility(d_return, periods=(250 if args.stock_market==('NGN' or 'NGX' or 'NG') else 252))
    sharpe = sharpe_ratio(d_return, periods=(250 if args.stock_market==('NGN' or 'NGX' or 'NG') else 252))
    drdown = drawdown(stock_data)
    mddown = max_drawdown(stock_data, drdown)

    table = [
        ['Ticker', args.tick],
        ['Start Date', args.start],
        ['End Date', args.end],
        ['Number of Trading Days', f'{d_return.size} trading days.'],
        ['Annualised Return', f'{ann_return*100:.2f}%'],
        ['Annualised Volatility', ann_vol],
        [f'Sharpe Ratio(risk free rate {0.0})', sharpe],
        ['Maximum Drawdown', mddown[0]],
        ['Peak Date', mddown[1]],
        ['Trough Date', mddown[2]],
    ]

    print(tabulate(table, headers=[f'\nMarket Analysis of {args.tick}']))

    fig, axs = plt.subplots(2)
    fig.subplots_adjust(wspace=0.35, hspace=0.45, top=0.88)
    axs[0].set_title('Price')
    axs[0].plot(stock_data.dropna(inplace=False))
    axs[1].set_title('Dropdown')
    axs[1].plot(drdown, 'tab:orange')
    plt.savefig(args.chart)
    plt.close()



    



def load_prices(ticker, dstart, dend):
    data = yf.download(tickers=ticker, start=dstart, end=dend, multi_level_index=False, auto_adjust=True, progress=False)
    return data['Close']

def load_csv(path, start, end, ticker=None, close='Close', date='Date'):
    market_data = pd.read_csv(path)
    market = market_data.loc[start:end]
    if ticker != None:
        ticker_market = market.loc[[market['ticker']==ticker]]
        ticker_market.set_index(date, inplace=True)
        market_series = ticker_market[close]
        return market_series
    else:
        market.set_index(date, inplace=True)
        return market[close]
    

def daily_returns(prices: pd.Series):
    prices.dropna(inplace=True)
    return_series = prices.pct_change()
    return return_series


def annualised_return(returns:pd.Series, periods=252):
    returns.dropna(inplace=True)
    r_geo = (((1 + returns).prod())**(periods/returns.size)) - 1
    return r_geo

def annualised_volatility(returns:pd.Series, periods=252):
    std_ann = returns.std()*math.sqrt(periods)
    return std_ann

def sharpe_ratio(returns:pd.Series, rf=0.0, periods=252):
    rf_daily = ((1 + rf)**(1/periods)) - 1
    sharpe = (((returns - rf_daily).mean())/((returns - rf_daily).std()))*math.sqrt(periods)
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
