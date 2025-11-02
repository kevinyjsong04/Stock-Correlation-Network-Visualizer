"""
Return calculation utilities for stock price data.

This module provides functions to compute various types of returns from price data,
with proper handling of edge cases and missing data.
"""

import pandas as pd
import numpy as np
from typing import Union, Optional
import warnings


def compute_log_returns(
    prices: pd.DataFrame,
    price_column: str = 'close',
    ticker_column: Optional[str] = None,
    min_price: float = 0.01
) -> pd.DataFrame:
    """
    Compute log returns from price data: log(price_t / price_{t-1}).
    
    Log returns are preferred for financial analysis because:
    - They are time-additive: log(P_t/P_0) = sum(log(P_i/P_{i-1}))
    - They are approximately normally distributed
    - They handle compounding correctly
    
    Args:
        prices: DataFrame with price data
                If ticker_column is None: single time series with DatetimeIndex
                If ticker_column is provided: multi-ticker format with date column
        price_column: Name of column containing prices
        ticker_column: Optional name of column containing ticker symbols
                      If None, assumes single time series
        min_price: Minimum valid price (filters out zeros and near-zeros)
    
    Returns:
        DataFrame with log returns in the same format as input
        Returns column will be named 'log_return'
    
    Raises:
        ValueError: If price_column not found or if data is invalid
    
    Examples:
        >>> # Single time series
        >>> prices = pd.DataFrame({'close': [100, 102, 101]}, 
        ...                       index=pd.date_range('2020-01-01', periods=3))
        >>> returns = compute_log_returns(prices)
        
        >>> # Multi-ticker format
        >>> prices = pd.DataFrame({
        ...     'date': ['2020-01-01', '2020-01-02'] * 2,
        ...     'symbol': ['AAPL', 'AAPL', 'MSFT', 'MSFT'],
        ...     'close': [100, 102, 200, 205]
        ... })
        >>> returns = compute_log_returns(prices, ticker_column='symbol')
    """
    # Validate inputs
    if price_column not in prices.columns:
        raise ValueError(f"Price column '{price_column}' not found in DataFrame")
    
    if ticker_column and ticker_column not in prices.columns:
        raise ValueError(f"Ticker column '{ticker_column}' not found in DataFrame")
    
    # Create a copy to avoid modifying original
    df = prices.copy()
    
    # Filter out invalid prices
    invalid_mask = (df[price_column] <= min_price) | df[price_column].isna()
    n_invalid = invalid_mask.sum()
    if n_invalid > 0:
        warnings.warn(
            f"Found {n_invalid} prices <= {min_price} or NaN. "
            f"These will result in NaN returns.",
            UserWarning
        )
        df.loc[invalid_mask, price_column] = np.nan
    
    # Compute returns based on format
    if ticker_column is None:
        # Single time series - ensure sorted by index (date)
        df = df.sort_index()
        df['log_return'] = np.log(df[price_column] / df[price_column].shift(1))
    else:
        # Multi-ticker format - compute returns within each ticker
        # Ensure sorted by ticker and date
        if 'date' in df.columns:
            df = df.sort_values([ticker_column, 'date'])
        else:
            df = df.sort_values(ticker_column)
        
        # Compute returns within each group
        df['log_return'] = df.groupby(ticker_column)[price_column].transform(
            lambda x: np.log(x / x.shift(1))
        )
    
    return df


def compute_simple_returns(
    prices: pd.DataFrame,
    price_column: str = 'close',
    ticker_column: Optional[str] = None,
    min_price: float = 0.01
) -> pd.DataFrame:
    """
    Compute simple returns from price data: (price_t - price_{t-1}) / price_{t-1}.
    
    Simple returns are more intuitive but don't have the nice mathematical properties
    of log returns. Use log returns for most financial analysis.
    
    Args:
        prices: DataFrame with price data
        price_column: Name of column containing prices
        ticker_column: Optional name of column containing ticker symbols
        min_price: Minimum valid price (filters out zeros and near-zeros)
    
    Returns:
        DataFrame with simple returns in column 'simple_return'
    
    See Also:
        compute_log_returns: Preferred method for financial analysis
    """
    # Validate inputs
    if price_column not in prices.columns:
        raise ValueError(f"Price column '{price_column}' not found in DataFrame")
    
    if ticker_column and ticker_column not in prices.columns:
        raise ValueError(f"Ticker column '{ticker_column}' not found in DataFrame")
    
    # Create a copy
    df = prices.copy()
    
    # Filter out invalid prices
    invalid_mask = (df[price_column] <= min_price) | df[price_column].isna()
    n_invalid = invalid_mask.sum()
    if n_invalid > 0:
        warnings.warn(
            f"Found {n_invalid} prices <= {min_price} or NaN. "
            f"These will result in NaN returns.",
            UserWarning
        )
        df.loc[invalid_mask, price_column] = np.nan
    
    # Compute returns
    if ticker_column is None:
        df = df.sort_index()
        df['simple_return'] = df[price_column].pct_change()
    else:
        if 'date' in df.columns:
            df = df.sort_values([ticker_column, 'date'])
        else:
            df = df.sort_values(ticker_column)
        
        df['simple_return'] = df.groupby(ticker_column)[price_column].transform(
            lambda x: x.pct_change()
        )
    
    return df


def validate_returns(
    returns: pd.Series,
    max_abs_return: float = 1.0,
    warn_threshold: float = 0.5
) -> pd.Series:
    """
    Validate return data and flag suspicious values.
    
    Returns outside reasonable bounds often indicate data errors (e.g., stock splits
    not properly adjusted, data entry errors, or genuine extreme events).
    
    Args:
        returns: Series of returns (log or simple)
        max_abs_return: Maximum absolute return considered valid
                       Default 1.0 means 100% (log return) or 171% (simple return)
        warn_threshold: Threshold for warning about large returns
    
    Returns:
        Series with suspicious returns replaced by NaN
    
    Warnings:
        Issues warning if suspicious returns are found
    """
    # Check for extreme values
    extreme_mask = returns.abs() > max_abs_return
    n_extreme = extreme_mask.sum()
    
    if n_extreme > 0:
        warnings.warn(
            f"Found {n_extreme} returns with |return| > {max_abs_return}. "
            f"These may indicate data errors and will be set to NaN.",
            UserWarning
        )
        returns = returns.copy()
        returns[extreme_mask] = np.nan
    
    # Warn about large but not extreme returns
    large_mask = (returns.abs() > warn_threshold) & (returns.abs() <= max_abs_return)
    n_large = large_mask.sum()
    
    if n_large > 0:
        warnings.warn(
            f"Found {n_large} returns with {warn_threshold} < |return| <= {max_abs_return}. "
            f"These are kept but may warrant investigation.",
            UserWarning
        )
    
    return returns


def returns_summary_statistics(
    returns: Union[pd.Series, pd.DataFrame],
    return_column: str = 'log_return'
) -> pd.DataFrame:
    """
    Compute summary statistics for returns data.
    
    Args:
        returns: Series or DataFrame containing returns
        return_column: Name of return column if DataFrame provided
    
    Returns:
        DataFrame with summary statistics
    """
    if isinstance(returns, pd.DataFrame):
        if return_column not in returns.columns:
            raise ValueError(f"Return column '{return_column}' not found")
        ret = returns[return_column]
    else:
        ret = returns
    
    # Remove NaN for statistics
    ret_clean = ret.dropna()
    
    stats = {
        'count': len(ret_clean),
        'mean': ret_clean.mean(),
        'std': ret_clean.std(),
        'min': ret_clean.min(),
        'q25': ret_clean.quantile(0.25),
        'median': ret_clean.median(),
        'q75': ret_clean.quantile(0.75),
        'max': ret_clean.max(),
        'skewness': ret_clean.skew(),
        'kurtosis': ret_clean.kurtosis(),
        'missing': ret.isna().sum(),
        'missing_pct': 100 * ret.isna().sum() / len(ret)
    }
    
    return pd.DataFrame([stats])

