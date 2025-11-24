
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Tuple

def detect_splits(
    prices_raw: pd.DataFrame,
    prices_adj: pd.DataFrame,
    change_threshold: float = 0.15
) -> pd.DataFrame:

    prices_raw = prices_raw.copy()
    prices_adj = prices_adj.copy()


    merged = prices_raw[['date', 'symbol', 'close']].merge(
        prices_adj[['date', 'symbol', 'close']],
        on=['date', 'symbol'],
        suffixes=('_raw', '_adj')
    )



    merged['split_factor'] = merged['close_raw'] / merged['close_adj']
    merged = merged.sort_values(['symbol', 'date'])


    merged['factor_prev'] = merged.groupby('symbol')['split_factor'].shift(1)
    merged['factor_change_ratio'] = (merged['split_factor'] / merged['factor_prev']).abs()


    threshold_low = 1.0 - change_threshold
    threshold_high = 1.0 + change_threshold

    merged['is_split'] = (
        ((merged['factor_change_ratio'] < threshold_low) |
         (merged['factor_change_ratio'] > threshold_high)) &
        merged['factor_prev'].notna()
    )


    splits = merged[merged['is_split']].copy()
    splits['split_ratio'] = splits['split_factor'] / splits['factor_prev']




    def round_to_common_split(ratio):
        if pd.isna(ratio):
            return ratio


        common_ratios = [

            1/2, 1/3, 2/3, 1/4, 3/4, 1/5, 2/5, 3/5, 4/5,
            1/6, 1/7, 1/10, 1/20, 1/40,

            2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 40, 50, 100
        ]


        closest_ratio = min(common_ratios, key=lambda x: abs(x - ratio))


        if abs(closest_ratio - ratio) / ratio < 0.10:
            return closest_ratio
        else:
            return ratio

    splits['split_ratio_clean'] = splits['split_ratio'].apply(round_to_common_split)



    splits = splits[
        (splits['split_ratio_clean'] < 0.85) | (splits['split_ratio_clean'] > 1.15)
    ].copy()


    return splits[['date', 'symbol', 'factor_prev', 'split_factor', 'split_ratio', 'split_ratio_clean']].reset_index(drop=True)

def backfill_shares_outstanding(
    fundamentals: pd.DataFrame,
    splits: pd.DataFrame,
    shares_column: str = 'Estimated Shares Outstanding',
    ticker_column: str = 'Ticker Symbol',
    date_column: str = 'Period Ending'
) -> pd.DataFrame:
    fundamentals = fundamentals.copy()


    fundamentals[date_column] = pd.to_datetime(fundamentals[date_column])
    splits['date'] = pd.to_datetime(splits['date'])


    fundamentals['Shares_Outstanding_Adjusted'] = np.nan


    for ticker in fundamentals[ticker_column].unique():
        ticker_fundamentals = fundamentals[fundamentals[ticker_column] == ticker].sort_values(date_column)
        ticker_splits = splits[splits['symbol'] == ticker].sort_values('date')


        valid_shares = ticker_fundamentals[
            ticker_fundamentals[shares_column].notna() &
            (ticker_fundamentals[shares_column] > 0)
        ]

        if len(valid_shares) == 0:

            continue


        most_recent_valid_idx = valid_shares.index[-1]
        most_recent_valid_date = valid_shares.loc[most_recent_valid_idx, date_column]
        most_recent_valid_shares = abs(valid_shares.loc[most_recent_valid_idx, shares_column])


        for idx in ticker_fundamentals.index:
            report_date = ticker_fundamentals.loc[idx, date_column]
            reported_shares = ticker_fundamentals.loc[idx, shares_column]


            if pd.notna(reported_shares) and reported_shares > 0:

                future_splits = ticker_splits[ticker_splits['date'] > report_date]

                if len(future_splits) == 0:

                    fundamentals.loc[idx, 'Shares_Outstanding_Adjusted'] = abs(reported_shares)
                else:

                    cumulative_adjustment = future_splits['split_ratio_clean'].prod()
                    adjusted_shares = abs(reported_shares) * cumulative_adjustment
                    fundamentals.loc[idx, 'Shares_Outstanding_Adjusted'] = adjusted_shares


            else:

                if report_date > most_recent_valid_date:

                    intervening_splits = ticker_splits[
                        (ticker_splits['date'] > most_recent_valid_date) &
                        (ticker_splits['date'] <= report_date)
                    ]
                    if len(intervening_splits) > 0:

                        cumulative_adjustment = 1.0 / intervening_splits['split_ratio_clean'].prod()
                        adjusted_shares = most_recent_valid_shares * cumulative_adjustment
                    else:

                        adjusted_shares = most_recent_valid_shares
                else:

                    future_splits = ticker_splits[ticker_splits['date'] > report_date]
                    if len(future_splits) > 0:
                        cumulative_adjustment = future_splits['split_ratio_clean'].prod()
                        adjusted_shares = most_recent_valid_shares * cumulative_adjustment
                    else:
                        adjusted_shares = most_recent_valid_shares

                fundamentals.loc[idx, 'Shares_Outstanding_Adjusted'] = abs(adjusted_shares)

    return fundamentals

def get_nearest_trading_day_price(
    fundamentals: pd.DataFrame,
    prices_raw: pd.DataFrame,
    ticker_column: str = 'Ticker Symbol',
    date_column: str = 'Period Ending',
    max_days_forward: int = 10
) -> pd.DataFrame:
    fundamentals = fundamentals.copy()
    fundamentals[date_column] = pd.to_datetime(fundamentals[date_column])

    prices_raw = prices_raw.copy()
    prices_raw['date'] = pd.to_datetime(prices_raw['date'], format='ISO8601').dt.normalize()


    fundamentals['close'] = np.nan
    fundamentals['price_date'] = pd.NaT
    fundamentals['days_offset'] = 0


    for idx, row in fundamentals.iterrows():
        ticker = row[ticker_column]
        target_date = pd.to_datetime(row[date_column]).normalize()


        ticker_prices = prices_raw[prices_raw['symbol'] == ticker].copy()
        if len(ticker_prices) == 0:
            continue


        exact_match = ticker_prices[ticker_prices['date'] == target_date]
        if len(exact_match) > 0:
            fundamentals.loc[idx, 'close'] = exact_match.iloc[0]['close']
            fundamentals.loc[idx, 'price_date'] = exact_match.iloc[0]['date']
            fundamentals.loc[idx, 'days_offset'] = 0
            continue


        for days in range(1, max_days_forward + 1):
            forward_date = target_date + pd.Timedelta(days=days)
            forward_match = ticker_prices[ticker_prices['date'] == forward_date]
            if len(forward_match) > 0:
                fundamentals.loc[idx, 'close'] = forward_match.iloc[0]['close']
                fundamentals.loc[idx, 'price_date'] = forward_match.iloc[0]['date']
                fundamentals.loc[idx, 'days_offset'] = days
                break


        if pd.isna(fundamentals.loc[idx, 'close']):
            for days in range(1, max_days_forward + 1):
                backward_date = target_date - pd.Timedelta(days=days)
                backward_match = ticker_prices[ticker_prices['date'] == backward_date]
                if len(backward_match) > 0:
                    fundamentals.loc[idx, 'close'] = backward_match.iloc[0]['close']
                    fundamentals.loc[idx, 'price_date'] = backward_match.iloc[0]['date']
                    fundamentals.loc[idx, 'days_offset'] = -days
                    break

    return fundamentals

def calculate_split_adjusted_market_cap(
    fundamentals_with_splits: pd.DataFrame,
    prices_raw: pd.DataFrame,
    ticker_column: str = 'Ticker Symbol',
    date_column: str = 'Period Ending',
    shares_column: str = 'Shares_Outstanding_Adjusted'
) -> pd.DataFrame:

    columns_to_drop = ['close', 'symbol_y', 'date', 'price_date', 'days_offset']
    fundamentals = fundamentals_with_splits.drop(
        columns=[col for col in columns_to_drop if col in fundamentals_with_splits.columns],
        errors='ignore'
    )


    fundamentals = get_nearest_trading_day_price(
        fundamentals,
        prices_raw,
        ticker_column=ticker_column,
        date_column=date_column
    )


    fundamentals['Market_Cap_Split_Adjusted_Millions'] = (
        fundamentals[shares_column] * fundamentals['close'] / 1e6
    )

    return fundamentals

def calculate_daily_market_cap(
    fundamentals_with_shares: pd.DataFrame,
    prices_raw: pd.DataFrame,
    ticker_column: str = 'Ticker Symbol',
    date_column: str = 'Period Ending',
    shares_column: str = 'Shares_Outstanding_Adjusted'
) -> pd.DataFrame:

    fundamentals_clean = fundamentals_with_shares[
        [ticker_column, date_column, shares_column]
    ].copy()

    fundamentals_clean = fundamentals_clean[
        fundamentals_clean[shares_column].notna() &
        (fundamentals_clean[shares_column] > 0)
    ]


    prices_clean = prices_raw[['date', 'symbol', 'close']].copy()
    prices_clean['date'] = pd.to_datetime(prices_clean['date'], format='ISO8601').dt.normalize()
    prices_clean = prices_clean.sort_values(['symbol', 'date'])


    daily_market_caps = []

    for ticker in fundamentals_clean[ticker_column].unique():
        ticker_fundamentals = fundamentals_clean[
            fundamentals_clean[ticker_column] == ticker
        ].sort_values(date_column)

        ticker_prices = prices_clean[prices_clean['symbol'] == ticker].copy()

        if len(ticker_prices) == 0:
            continue


        date_range = pd.date_range(
            start=ticker_prices['date'].min(),
            end=ticker_prices['date'].max(),
            freq='D'
        )


        ticker_daily = pd.DataFrame({'date': date_range})


        ticker_daily = ticker_daily.merge(
            ticker_prices[['date', 'close']],
            on='date',
            how='left'
        )


        ticker_daily['close'] = ticker_daily['close'].ffill()



        shares_timeline = ticker_fundamentals[[date_column, shares_column]].copy()
        shares_timeline.columns = ['date', 'shares']
        shares_timeline['date'] = pd.to_datetime(shares_timeline['date']).dt.normalize()


        ticker_daily = ticker_daily.merge(shares_timeline, on='date', how='left')
        ticker_daily['shares'] = ticker_daily['shares'].ffill().bfill()


        ticker_daily['market_cap_millions'] = (
            ticker_daily['shares'] * ticker_daily['close'] / 1e6
        )
        ticker_daily['ticker'] = ticker


        ticker_daily = ticker_daily[
            ticker_daily['shares'].notna() &
            ticker_daily['close'].notna()
        ]

        daily_market_caps.append(ticker_daily)


    if len(daily_market_caps) == 0:
        return pd.DataFrame()

    result = pd.concat(daily_market_caps, ignore_index=True)
    result = result[['date', 'ticker', 'shares', 'close', 'market_cap_millions']]
    result.columns = ['date', 'ticker', 'shares_outstanding', 'close', 'market_cap_millions']

    return result