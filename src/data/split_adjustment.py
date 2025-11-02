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
    
    For each stock, we start with the most recent known shares outstanding
    and work backwards, adjusting for splits.
    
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
    
    # Initialize adjusted shares as the reported shares
    fundamentals['Shares_Outstanding_Adjusted'] = fundamentals[shares_column].abs()
    
    # Process each stock
    for ticker in fundamentals[ticker_column].unique():
        ticker_fundamentals = fundamentals[fundamentals[ticker_column] == ticker].sort_values(date_column)
        ticker_splits = splits[splits['symbol'] == ticker].sort_values('date')
        
        if len(ticker_splits) == 0:
            # No splits for this stock
            continue
        
        # Get most recent reported shares outstanding
        most_recent_idx = ticker_fundamentals.index[-1]
        most_recent_date = ticker_fundamentals.loc[most_recent_idx, date_column]
        most_recent_shares = ticker_fundamentals.loc[most_recent_idx, shares_column]
        
        if pd.isna(most_recent_shares) or most_recent_shares <= 0:
            continue
        
        # Work backwards from most recent date
        # For each historical reporting date, adjust shares for all splits that occurred AFTER that date
        for idx in ticker_fundamentals.index:
            report_date = ticker_fundamentals.loc[idx, date_column]
            
            # Find all splits that occurred AFTER this reporting date
            future_splits = ticker_splits[ticker_splits['date'] > report_date]
            
            if len(future_splits) == 0:
                # No future splits, use most recent shares
                fundamentals.loc[idx, 'Shares_Outstanding_Adjusted'] = abs(most_recent_shares)
            else:
                # Adjust shares for all future splits using the cleaned ratios
                # When working BACKWARDS in time, we multiply by the split ratio
                #
                # Example: 7-for-1 split (ratio = 1/7 = 0.142857)
                # - After split: 7B shares (most recent)
                # - Before split: 7B * 0.142857 = 1B shares (historical)
                #
                # This is correct because:
                # - Forward split ratio < 1.0 means shares INCREASED
                # - So historical (before) had FEWER shares
                # - multiply by ratio < 1.0 gives smaller number ✓
                cumulative_adjustment = future_splits['split_ratio_clean'].prod()
                adjusted_shares = most_recent_shares * cumulative_adjustment
                fundamentals.loc[idx, 'Shares_Outstanding_Adjusted'] = abs(adjusted_shares)
    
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
    
    Args:
        fundamentals_with_splits: DataFrame with split-adjusted shares outstanding
        prices_raw: DataFrame with non-adjusted prices
        ticker_column: Name of ticker symbol column in fundamentals
        date_column: Name of date column in fundamentals
        shares_column: Name of adjusted shares outstanding column
    
    Returns:
        DataFrame with additional column 'Market_Cap_Split_Adjusted_Millions'
    """
    fundamentals = fundamentals_with_splits.copy()
    
    # Ensure dates are datetime
    fundamentals[date_column] = pd.to_datetime(fundamentals[date_column])
    fundamentals['date'] = fundamentals[date_column].dt.normalize()
    
    prices_raw = prices_raw.copy()
    prices_raw['date'] = pd.to_datetime(prices_raw['date'], format='ISO8601').dt.normalize()
    
    # Merge with prices to get closing price on period ending date
    # Drop existing close column if it exists to avoid conflicts
    if 'close' in fundamentals.columns:
        fundamentals = fundamentals.drop(columns=['close'])
    if 'symbol_y' in fundamentals.columns:
        fundamentals = fundamentals.drop(columns=['symbol_y'])
    
    fundamentals = fundamentals.merge(
        prices_raw[['symbol', 'date', 'close']],
        left_on=[ticker_column, 'date'],
        right_on=['symbol', 'date'],
        how='left',
        suffixes=('', '_price')
    )
    
    # Calculate market cap (in millions)
    fundamentals['Market_Cap_Split_Adjusted_Millions'] = (
        fundamentals[shares_column] * fundamentals['close'] / 1e6
    )
    
    return fundamentals

