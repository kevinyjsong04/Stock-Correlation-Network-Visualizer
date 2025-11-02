"""
Split Detection and Shares Outstanding Backfill

This module detects stock splits by comparing adjusted and non-adjusted prices,
then backfills shares outstanding to get accurate point-in-time estimates.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Tuple


def detect_splits(
    prices_raw: pd.DataFrame,
    prices_adj: pd.DataFrame,
    change_threshold: float = 0.15
) -> pd.DataFrame:
    """
    Detect stock splits by comparing raw and split-adjusted prices.
    
    Stock splits typically occur in clean ratios (2:1, 3:1, 3:2, 4:1, 5:1, 7:1, 10:1, etc.)
    This function filters out noise from dividends and rounding errors.
    
    Args:
        prices_raw: DataFrame with non-adjusted prices (columns: date, symbol, close)
        prices_adj: DataFrame with split-adjusted prices (columns: date, symbol, close)
        change_threshold: Minimum percentage change to consider a split (default 15%)
    
    Returns:
        DataFrame with detected splits (columns: date, symbol, split_factor, split_ratio, split_ratio_clean)
        split_ratio < 1.0 indicates forward split (e.g., 2-for-1 split = 0.5)
        split_ratio > 1.0 indicates reverse split (e.g., 1-for-10 split = 10.0)
    """
    # Ensure dates are normalized
    prices_raw = prices_raw.copy()
    prices_adj = prices_adj.copy()
    
    # Merge on date and symbol
    merged = prices_raw[['date', 'symbol', 'close']].merge(
        prices_adj[['date', 'symbol', 'close']],
        on=['date', 'symbol'],
        suffixes=('_raw', '_adj')
    )
    
    # Calculate split adjustment factor (cumulative)
    # This is the ratio that when multiplied by adj price gives raw price
    merged['split_factor'] = merged['close_raw'] / merged['close_adj']
    merged = merged.sort_values(['symbol', 'date'])
    
    # Detect when split_factor changes significantly
    merged['factor_prev'] = merged.groupby('symbol')['split_factor'].shift(1)
    merged['factor_change_ratio'] = (merged['split_factor'] / merged['factor_prev']).abs()
    
    # A "real" split is when the ratio changes by more than threshold
    threshold_low = 1.0 - change_threshold
    threshold_high = 1.0 + change_threshold
    
    merged['is_split'] = (
        ((merged['factor_change_ratio'] < threshold_low) | 
         (merged['factor_change_ratio'] > threshold_high)) &
        merged['factor_prev'].notna()
    )
    
    # Extract splits
    splits = merged[merged['is_split']].copy()
    splits['split_ratio'] = splits['split_factor'] / splits['factor_prev']
    
    # Round to nearest common split ratio
    # Common forward splits: 1/2, 1/3, 2/3, 1/4, 1/5, 1/7, 1/10
    # Common reverse splits: 2, 3, 4, 5, 10, 20
    def round_to_common_split(ratio):
        """Round split ratio to nearest common split ratio."""
        if pd.isna(ratio):
            return ratio
        
        # Common split ratios (both forward and reverse)
        common_ratios = [
            # Forward splits (< 1.0)
            1/2, 1/3, 2/3, 1/4, 3/4, 1/5, 2/5, 3/5, 4/5,
            1/6, 1/7, 1/10, 1/20, 1/40,
            # Reverse splits (> 1.0)
            2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 40, 50, 100
        ]
        
        # Find closest common ratio
        closest_ratio = min(common_ratios, key=lambda x: abs(x - ratio))
        
        # Only use if within 10% of a common ratio
        if abs(closest_ratio - ratio) / ratio < 0.10:
            return closest_ratio
        else:
            return ratio
    
    splits['split_ratio_clean'] = splits['split_ratio'].apply(round_to_common_split)
    
    # Filter out ratios that are too close to 1.0 (likely not real splits)
    # Keep only if split_ratio_clean differs from 1.0 by more than 15%
    splits = splits[
        (splits['split_ratio_clean'] < 0.85) | (splits['split_ratio_clean'] > 1.15)
    ].copy()
    
    # Return relevant columns
    return splits[['date', 'symbol', 'factor_prev', 'split_factor', 'split_ratio', 'split_ratio_clean']].reset_index(drop=True)


def backfill_shares_outstanding(
    fundamentals: pd.DataFrame,
    splits: pd.DataFrame,
    shares_column: str = 'Estimated Shares Outstanding',
    ticker_column: str = 'Ticker Symbol',
    date_column: str = 'Period Ending'
) -> pd.DataFrame:
    """
    Backfill shares outstanding to account for stock splits.
    Also forward-fills missing shares outstanding from the most recent valid value.
    
    For each stock, we start with the most recent known shares outstanding
    and work backwards, adjusting for splits. For records with missing shares,
    we forward-fill from the most recent valid value (accounting for splits).
    
    Args:
        fundamentals: DataFrame with annual fundamentals data
        splits: DataFrame with detected splits (from detect_splits)
        shares_column: Name of shares outstanding column
        ticker_column: Name of ticker symbol column
        date_column: Name of date column
    
    Returns:
        DataFrame with additional column 'Shares_Outstanding_Adjusted' containing
        split-adjusted point-in-time shares outstanding estimates
    """
    fundamentals = fundamentals.copy()
    
    # Ensure dates are datetime
    fundamentals[date_column] = pd.to_datetime(fundamentals[date_column])
    splits['date'] = pd.to_datetime(splits['date'])
    
    # Initialize adjusted shares as NaN (we'll fill them in)
    fundamentals['Shares_Outstanding_Adjusted'] = np.nan
    
    # Process each stock
    for ticker in fundamentals[ticker_column].unique():
        ticker_fundamentals = fundamentals[fundamentals[ticker_column] == ticker].sort_values(date_column)
        ticker_splits = splits[splits['symbol'] == ticker].sort_values('date')
        
        # Find the most recent VALID (non-NaN, non-zero) shares outstanding
        valid_shares = ticker_fundamentals[
            ticker_fundamentals[shares_column].notna() & 
            (ticker_fundamentals[shares_column] > 0)
        ]
        
        if len(valid_shares) == 0:
            # No valid shares data for this ticker at all - skip
            continue
        
        # Get most recent valid shares
        most_recent_valid_idx = valid_shares.index[-1]
        most_recent_valid_date = valid_shares.loc[most_recent_valid_idx, date_column]
        most_recent_valid_shares = abs(valid_shares.loc[most_recent_valid_idx, shares_column])
        
        # Work through ALL dates for this ticker (both before and after most recent valid)
        for idx in ticker_fundamentals.index:
            report_date = ticker_fundamentals.loc[idx, date_column]
            reported_shares = ticker_fundamentals.loc[idx, shares_column]
            
            # If this record has valid reported shares, use those (adjusted for future splits)
            if pd.notna(reported_shares) and reported_shares > 0:
                # Find all splits that occurred AFTER this reporting date
                future_splits = ticker_splits[ticker_splits['date'] > report_date]
                
                if len(future_splits) == 0:
                    # No future splits, use reported shares
                    fundamentals.loc[idx, 'Shares_Outstanding_Adjusted'] = abs(reported_shares)
                else:
                    # Adjust for future splits
                    cumulative_adjustment = future_splits['split_ratio_clean'].prod()
                    adjusted_shares = abs(reported_shares) * cumulative_adjustment
                    fundamentals.loc[idx, 'Shares_Outstanding_Adjusted'] = adjusted_shares
            
            # If shares are missing, forward-fill from most recent valid (adjusted for splits)
            else:
                # Find splits between most recent valid date and this date
                if report_date > most_recent_valid_date:
                    # This date is AFTER most recent valid - forward-fill with split adjustment
                    intervening_splits = ticker_splits[
                        (ticker_splits['date'] > most_recent_valid_date) & 
                        (ticker_splits['date'] <= report_date)
                    ]
                    if len(intervening_splits) > 0:
                        # Apply splits in forward direction (inverse of backfill)
                        cumulative_adjustment = 1.0 / intervening_splits['split_ratio_clean'].prod()
                        adjusted_shares = most_recent_valid_shares * cumulative_adjustment
                    else:
                        # No splits - just use most recent value
                        adjusted_shares = most_recent_valid_shares
                else:
                    # This date is BEFORE most recent valid - backfill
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
    """
    Find the nearest trading day price for each fundamental record.
    
    Many fiscal year-end dates fall on weekends or holidays when markets are closed.
    This function finds the closest actual trading day price (looking forward first,
    then backward if needed).
    
    Args:
        fundamentals: DataFrame with fundamental data
        prices_raw: DataFrame with non-adjusted prices
        ticker_column: Name of ticker symbol column in fundamentals
        date_column: Name of date column in fundamentals
        max_days_forward: Maximum days to look forward for a price
    
    Returns:
        DataFrame with 'close' and 'price_date' columns added
    """
    fundamentals = fundamentals.copy()
    fundamentals[date_column] = pd.to_datetime(fundamentals[date_column])
    
    prices_raw = prices_raw.copy()
    prices_raw['date'] = pd.to_datetime(prices_raw['date'], format='ISO8601').dt.normalize()
    
    # Initialize result columns
    fundamentals['close'] = np.nan
    fundamentals['price_date'] = pd.NaT
    fundamentals['days_offset'] = 0
    
    # For each row, find the nearest trading day price
    for idx, row in fundamentals.iterrows():
        ticker = row[ticker_column]
        target_date = pd.to_datetime(row[date_column]).normalize()
        
        # Get all prices for this ticker
        ticker_prices = prices_raw[prices_raw['symbol'] == ticker].copy()
        if len(ticker_prices) == 0:
            continue
        
        # Try to find exact match first
        exact_match = ticker_prices[ticker_prices['date'] == target_date]
        if len(exact_match) > 0:
            fundamentals.loc[idx, 'close'] = exact_match.iloc[0]['close']
            fundamentals.loc[idx, 'price_date'] = exact_match.iloc[0]['date']
            fundamentals.loc[idx, 'days_offset'] = 0
            continue
        
        # Look forward for up to max_days_forward
        for days in range(1, max_days_forward + 1):
            forward_date = target_date + pd.Timedelta(days=days)
            forward_match = ticker_prices[ticker_prices['date'] == forward_date]
            if len(forward_match) > 0:
                fundamentals.loc[idx, 'close'] = forward_match.iloc[0]['close']
                fundamentals.loc[idx, 'price_date'] = forward_match.iloc[0]['date']
                fundamentals.loc[idx, 'days_offset'] = days
                break
        
        # If still not found, look backward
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
    """
    Calculate market cap using split-adjusted shares outstanding and raw prices.
    
    Uses nearest trading day price matching to handle fiscal year-ends that fall
    on weekends or holidays.
    
    Args:
        fundamentals_with_splits: DataFrame with split-adjusted shares outstanding
        prices_raw: DataFrame with non-adjusted prices
        ticker_column: Name of ticker symbol column in fundamentals
        date_column: Name of date column in fundamentals
        shares_column: Name of adjusted shares outstanding column
    
    Returns:
        DataFrame with additional column 'Market_Cap_Split_Adjusted_Millions'
    """
    # Drop existing columns that might conflict
    columns_to_drop = ['close', 'symbol_y', 'date', 'price_date', 'days_offset']
    fundamentals = fundamentals_with_splits.drop(
        columns=[col for col in columns_to_drop if col in fundamentals_with_splits.columns],
        errors='ignore'
    )
    
    # Find nearest trading day prices
    fundamentals = get_nearest_trading_day_price(
        fundamentals,
        prices_raw,
        ticker_column=ticker_column,
        date_column=date_column
    )
    
    # Calculate market cap (in millions)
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
    """
    Calculate daily market cap by forward-filling shares outstanding between reporting dates.
    
    This gives a continuous daily market cap estimate by:
    1. For each stock, forward-fill shares outstanding from last known reporting date
    2. Multiply by daily closing price
    3. Aggregate across all stocks for total market cap time series
    
    Args:
        fundamentals_with_shares: DataFrame with shares outstanding (from backfill_shares_outstanding)
        prices_raw: DataFrame with daily non-adjusted prices
        ticker_column: Name of ticker column in fundamentals
        date_column: Name of date column in fundamentals
        shares_column: Name of shares outstanding column
    
    Returns:
        DataFrame with columns: ['date', 'ticker', 'shares_outstanding', 'close', 'market_cap_millions']
        One row per ticker per trading day
    """
    # Get relevant columns from fundamentals
    fundamentals_clean = fundamentals_with_shares[
        [ticker_column, date_column, shares_column]
    ].copy()
    
    fundamentals_clean = fundamentals_clean[
        fundamentals_clean[shares_column].notna() & 
        (fundamentals_clean[shares_column] > 0)
    ]
    
    # Prepare prices
    prices_clean = prices_raw[['date', 'symbol', 'close']].copy()
    prices_clean['date'] = pd.to_datetime(prices_clean['date'], format='ISO8601').dt.normalize()
    prices_clean = prices_clean.sort_values(['symbol', 'date'])
    
    # For each ticker, create a daily time series
    daily_market_caps = []
    
    for ticker in fundamentals_clean[ticker_column].unique():
        ticker_fundamentals = fundamentals_clean[
            fundamentals_clean[ticker_column] == ticker
        ].sort_values(date_column)
        
        ticker_prices = prices_clean[prices_clean['symbol'] == ticker].copy()
        
        if len(ticker_prices) == 0:
            continue
        
        # Create a complete date range for this ticker
        date_range = pd.date_range(
            start=ticker_prices['date'].min(),
            end=ticker_prices['date'].max(),
            freq='D'
        )
        
        # Create DataFrame with all dates
        ticker_daily = pd.DataFrame({'date': date_range})
        
        # Merge with prices (this will have NaN for weekends/holidays)
        ticker_daily = ticker_daily.merge(
            ticker_prices[['date', 'close']],
            on='date',
            how='left'
        )
        
        # Forward-fill prices for weekends/holidays
        ticker_daily['close'] = ticker_daily['close'].ffill()
        
        # Add shares outstanding from fundamentals and forward-fill
        # First, create a shares timeline from fundamentals
        shares_timeline = ticker_fundamentals[[date_column, shares_column]].copy()
        shares_timeline.columns = ['date', 'shares']
        shares_timeline['date'] = pd.to_datetime(shares_timeline['date']).dt.normalize()
        
        # Merge and forward-fill (and backward-fill for dates before first reporting)
        ticker_daily = ticker_daily.merge(shares_timeline, on='date', how='left')
        ticker_daily['shares'] = ticker_daily['shares'].ffill().bfill()  # Forward then backward fill
        
        # Calculate daily market cap
        ticker_daily['market_cap_millions'] = (
            ticker_daily['shares'] * ticker_daily['close'] / 1e6
        )
        ticker_daily['ticker'] = ticker
        
        # Keep only rows with valid data
        ticker_daily = ticker_daily[
            ticker_daily['shares'].notna() & 
            ticker_daily['close'].notna()
        ]
        
        daily_market_caps.append(ticker_daily)
    
    # Combine all tickers
    if len(daily_market_caps) == 0:
        return pd.DataFrame()
    
    result = pd.concat(daily_market_caps, ignore_index=True)
    result = result[['date', 'ticker', 'shares', 'close', 'market_cap_millions']]
    result.columns = ['date', 'ticker', 'shares_outstanding', 'close', 'market_cap_millions']
    
    return result

