"""
Correlation computation engine for stock returns.

This module provides efficient computation of correlation matrices for stock returns,
including single-timestamp and rolling-window correlations.
"""

import pandas as pd
import numpy as np
from typing import Union, Optional, Literal, Dict, Tuple
import warnings
from tqdm import tqdm


def compute_correlation_matrix(
    returns: pd.DataFrame,
    method: Literal['pearson', 'spearman', 'kendall'] = 'pearson',
    min_periods: Optional[int] = None
) -> pd.DataFrame:
    """
    Compute correlation matrix for a set of return series.
    
    Args:
        returns: DataFrame with returns data
                 - If wide format: columns are tickers, index is dates
                 - If long format: use pivot_returns() first to convert
        method: Correlation method
                - 'pearson': Standard correlation (assumes linear relationship)
                - 'spearman': Rank correlation (robust to outliers)
                - 'kendall': Rank correlation (more robust but slower)
        min_periods: Minimum number of observations required per pair
                     If None, uses pandas default (all pairs must have data)
    
    Returns:
        Symmetric correlation matrix (DataFrame) with tickers as index and columns
        Values range from -1 (perfect negative correlation) to +1 (perfect positive)
    
    Raises:
        ValueError: If returns DataFrame is invalid
    
    Examples:
        >>> # Wide format returns
        >>> returns = pd.DataFrame({
        ...     'AAPL': [0.01, 0.02, -0.01],
        ...     'MSFT': [0.015, 0.018, -0.008]
        ... })
        >>> corr = compute_correlation_matrix(returns)
        >>> print(corr.loc['AAPL', 'MSFT'])  # Correlation between AAPL and MSFT
    """
    if returns.empty:
        raise ValueError("Returns DataFrame is empty")
    
    # Compute correlation
    corr_matrix = returns.corr(method=method, min_periods=min_periods)
    
    # Validate output
    if corr_matrix.isna().all().all():
        warnings.warn(
            "All correlations are NaN. Check that returns have sufficient overlapping data.",
            UserWarning
        )
    
    return corr_matrix


def compute_rolling_correlation(
    returns: pd.DataFrame,
    window: int,
    method: Literal['pearson', 'spearman'] = 'pearson',
    min_periods: Optional[int] = None,
    center: bool = False,
    show_progress: bool = True
) -> Dict[pd.Timestamp, pd.DataFrame]:
    """
    Compute rolling-window correlation matrices over time.
    
    For each time point, computes the correlation matrix using the previous
    'window' observations. This shows how correlations evolve over time.
    
    Args:
        returns: DataFrame with returns (wide format: columns=tickers, index=dates)
        window: Rolling window size in number of observations (e.g., 60 days)
        method: Correlation method ('pearson' or 'spearman')
                Note: 'kendall' not supported for rolling (too slow)
        min_periods: Minimum observations required (default: window)
        center: If True, window is centered (not typical for financial data)
        show_progress: If True, show progress bar for computation
    
    Returns:
        Dictionary mapping timestamps to correlation matrices
        {pd.Timestamp: pd.DataFrame (correlation matrix)}
        
        Only timestamps with sufficient data (>= min_periods) are included
    
    Performance:
        For 500 stocks with 1,000 time points and 60-day window:
        - Expected time: ~30-60 seconds
        - Memory: ~200 MB (stores all correlation matrices)
    
    Examples:
        >>> returns = pd.DataFrame(...)  # Daily returns for multiple stocks
        >>> rolling_corr = compute_rolling_correlation(returns, window=60)
        >>> # Access correlation matrix for specific date
        >>> corr_2015 = rolling_corr[pd.Timestamp('2015-06-30')]
    """
    if returns.empty:
        raise ValueError("Returns DataFrame is empty")
    
    if window < 2:
        raise ValueError(f"Window must be >= 2, got {window}")
    
    if method not in ['pearson', 'spearman']:
        raise ValueError(
            f"Method '{method}' not supported for rolling correlation. "
            f"Use 'pearson' or 'spearman'."
        )
    
    if min_periods is None:
        min_periods = window
    
    n_stocks = returns.shape[1]
    n_periods = returns.shape[0]
    
    if n_periods < min_periods:
        raise ValueError(
            f"Insufficient data: need {min_periods} periods, have {n_periods}"
        )
    
    # Dictionary to store correlation matrices
    correlation_matrices = {}
    
    # Get timestamps where we have sufficient data
    valid_timestamps = returns.index[window - 1:]
    
    # Progress bar
    if show_progress:
        pbar = tqdm(
            total=len(valid_timestamps),
            desc=f"Computing {window}-day rolling correlation",
            unit="window"
        )
    
    # Compute correlation for each window
    for i, timestamp in enumerate(valid_timestamps):
        # Get window of returns ending at this timestamp
        window_returns = returns.iloc[i:i + window]
        
        # Compute correlation for this window
        if len(window_returns) >= min_periods:
            corr_matrix = compute_correlation_matrix(
                window_returns,
                method=method,
                min_periods=min_periods
            )
            correlation_matrices[timestamp] = corr_matrix
        
        if show_progress:
            pbar.update(1)
    
    if show_progress:
        pbar.close()
    
    if len(correlation_matrices) == 0:
        warnings.warn(
            "No valid correlation matrices computed. Check window and min_periods settings.",
            UserWarning
        )
    
    return correlation_matrices


def pivot_returns(
    returns_long: pd.DataFrame,
    ticker_column: str = 'symbol',
    date_column: str = 'date',
    return_column: str = 'log_return'
) -> pd.DataFrame:
    """
    Convert returns from long format to wide format for correlation computation.
    
    Args:
        returns_long: DataFrame in long format with columns for ticker, date, and returns
        ticker_column: Name of column containing ticker symbols
        date_column: Name of column containing dates
        return_column: Name of column containing return values
    
    Returns:
        DataFrame in wide format: index=dates, columns=tickers, values=returns
    
    Examples:
        >>> # Long format
        >>> returns_long = pd.DataFrame({
        ...     'date': ['2020-01-01', '2020-01-01', '2020-01-02', '2020-01-02'],
        ...     'symbol': ['AAPL', 'MSFT', 'AAPL', 'MSFT'],
        ...     'log_return': [0.01, 0.015, 0.02, 0.018]
        ... })
        >>> returns_wide = pivot_returns(returns_long)
        >>> # Wide format: columns=['AAPL', 'MSFT'], index=dates
    """
    # Validate columns
    required_cols = [ticker_column, date_column, return_column]
    missing_cols = [col for col in required_cols if col not in returns_long.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    
    # Pivot to wide format
    returns_wide = returns_long.pivot(
        index=date_column,
        columns=ticker_column,
        values=return_column
    )
    
    # Sort by date
    returns_wide = returns_wide.sort_index()
    
    return returns_wide


def compute_pairwise_correlation(
    returns: pd.DataFrame,
    ticker1: str,
    ticker2: str,
    method: Literal['pearson', 'spearman', 'kendall'] = 'pearson'
) -> float:
    """
    Compute correlation between two specific tickers.
    
    Args:
        returns: DataFrame with returns (wide format)
        ticker1: First ticker symbol
        ticker2: Second ticker symbol
        method: Correlation method
    
    Returns:
        Correlation coefficient between -1 and 1
    
    Raises:
        ValueError: If either ticker not found
    """
    if ticker1 not in returns.columns:
        raise ValueError(f"Ticker '{ticker1}' not found in returns")
    if ticker2 not in returns.columns:
        raise ValueError(f"Ticker '{ticker2}' not found in returns")
    
    # Get returns for both tickers
    ret1 = returns[ticker1]
    ret2 = returns[ticker2]
    
    # Compute correlation
    corr = ret1.corr(ret2, method=method)
    
    return corr


def analyze_correlation_stability(
    rolling_corr: Dict[pd.Timestamp, pd.DataFrame],
    ticker1: str,
    ticker2: str
) -> pd.Series:
    """
    Analyze how correlation between two tickers evolves over time.
    
    Args:
        rolling_corr: Dictionary of rolling correlation matrices
        ticker1: First ticker
        ticker2: Second ticker
    
    Returns:
        Series with correlation values indexed by timestamp
    """
    correlation_series = {}
    
    for timestamp, corr_matrix in rolling_corr.items():
        if ticker1 in corr_matrix.index and ticker2 in corr_matrix.columns:
            correlation_series[timestamp] = corr_matrix.loc[ticker1, ticker2]
    
    return pd.Series(correlation_series).sort_index()


def filter_correlation_matrix(
    corr_matrix: pd.DataFrame,
    threshold: float = 0.0,
    keep_strongest: Optional[int] = None
) -> pd.DataFrame:
    """
    Filter correlation matrix to keep only strong correlations.
    
    Args:
        corr_matrix: Correlation matrix
        threshold: Minimum absolute correlation to keep (default: 0.0 keeps all)
        keep_strongest: If provided, keep only the N strongest correlations per ticker
    
    Returns:
        Filtered correlation matrix with weak correlations set to 0
    
    Examples:
        >>> corr = compute_correlation_matrix(returns)
        >>> # Keep only correlations > 0.5
        >>> strong_corr = filter_correlation_matrix(corr, threshold=0.5)
        >>> # Keep only top 10 correlations per ticker
        >>> top_corr = filter_correlation_matrix(corr, keep_strongest=10)
    """
    filtered = corr_matrix.copy()
    
    # Apply absolute threshold
    if threshold > 0:
        filtered = filtered.where(filtered.abs() >= threshold, 0.0)
    
    # Keep only strongest per ticker
    if keep_strongest is not None:
        for ticker in filtered.columns:
            # Get absolute correlations for this ticker (excluding self)
            abs_corr = filtered[ticker].abs()
            abs_corr[ticker] = 0  # Exclude self-correlation
            
            # Find threshold for top-k
            if len(abs_corr) > keep_strongest:
                threshold_value = abs_corr.nlargest(keep_strongest).iloc[-1]
                # Keep only values >= threshold
                mask = abs_corr < threshold_value
                filtered.loc[mask, ticker] = 0.0
                filtered.loc[ticker, mask] = 0.0  # Keep symmetric
    
    return filtered


def correlation_matrix_summary(
    corr_matrix: pd.DataFrame,
    exclude_diagonal: bool = True
) -> Dict[str, float]:
    """
    Compute summary statistics for a correlation matrix.
    
    Args:
        corr_matrix: Correlation matrix
        exclude_diagonal: If True, exclude self-correlations (always 1.0)
    
    Returns:
        Dictionary with summary statistics
    """
    # Get upper triangle (exclude diagonal if requested)
    if exclude_diagonal:
        mask = np.triu(np.ones_like(corr_matrix, dtype=bool), k=1)
    else:
        mask = np.triu(np.ones_like(corr_matrix, dtype=bool), k=0)
    
    # Extract correlation values
    correlations = corr_matrix.where(mask).stack()
    
    # Compute statistics
    summary = {
        'mean': correlations.mean(),
        'median': correlations.median(),
        'std': correlations.std(),
        'min': correlations.min(),
        'max': correlations.max(),
        'q25': correlations.quantile(0.25),
        'q75': correlations.quantile(0.75),
        'n_pairs': len(correlations),
        'n_positive': (correlations > 0).sum(),
        'n_negative': (correlations < 0).sum(),
        'pct_positive': 100 * (correlations > 0).sum() / len(correlations)
    }
    
    return summary

