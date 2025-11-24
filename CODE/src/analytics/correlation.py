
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
    if returns.empty:
        raise ValueError("Returns DataFrame is empty")


    corr_matrix = returns.corr(method=method, min_periods=min_periods)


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


    correlation_matrices = {}


    valid_timestamps = returns.index[window - 1:]


    if show_progress:
        pbar = tqdm(
            total=len(valid_timestamps),
            desc=f"Computing {window}-day rolling correlation",
            unit="window"
        )


    for i, timestamp in enumerate(valid_timestamps):

        window_returns = returns.iloc[i:i + window]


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

    required_cols = [ticker_column, date_column, return_column]
    missing_cols = [col for col in required_cols if col not in returns_long.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")


    returns_wide = returns_long.pivot(
        index=date_column,
        columns=ticker_column,
        values=return_column
    )


    returns_wide = returns_wide.sort_index()

    return returns_wide

def compute_pairwise_correlation(
    returns: pd.DataFrame,
    ticker1: str,
    ticker2: str,
    method: Literal['pearson', 'spearman', 'kendall'] = 'pearson'
) -> float:
    if ticker1 not in returns.columns:
        raise ValueError(f"Ticker '{ticker1}' not found in returns")
    if ticker2 not in returns.columns:
        raise ValueError(f"Ticker '{ticker2}' not found in returns")


    ret1 = returns[ticker1]
    ret2 = returns[ticker2]


    corr = ret1.corr(ret2, method=method)

    return corr

def analyze_correlation_stability(
    rolling_corr: Dict[pd.Timestamp, pd.DataFrame],
    ticker1: str,
    ticker2: str
) -> pd.Series:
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
    filtered = corr_matrix.copy()


    if threshold > 0:
        filtered = filtered.where(filtered.abs() >= threshold, 0.0)


    if keep_strongest is not None:
        for ticker in filtered.columns:

            abs_corr = filtered[ticker].abs()
            abs_corr[ticker] = 0


            if len(abs_corr) > keep_strongest:
                threshold_value = abs_corr.nlargest(keep_strongest).iloc[-1]

                mask = abs_corr < threshold_value
                filtered.loc[mask, ticker] = 0.0
                filtered.loc[ticker, mask] = 0.0

    return filtered

def correlation_matrix_summary(
    corr_matrix: pd.DataFrame,
    exclude_diagonal: bool = True
) -> Dict[str, float]:

    if exclude_diagonal:
        mask = np.triu(np.ones_like(corr_matrix, dtype=bool), k=1)
    else:
        mask = np.triu(np.ones_like(corr_matrix, dtype=bool), k=0)


    correlations = corr_matrix.where(mask).stack()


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