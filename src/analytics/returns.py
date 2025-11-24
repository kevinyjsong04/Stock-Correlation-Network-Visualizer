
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

    if price_column not in prices.columns:
        raise ValueError(f"Price column '{price_column}' not found in DataFrame")

    if ticker_column and ticker_column not in prices.columns:
        raise ValueError(f"Ticker column '{ticker_column}' not found in DataFrame")


    df = prices.copy()


    invalid_mask = (df[price_column] <= min_price) | df[price_column].isna()
    n_invalid = invalid_mask.sum()
    if n_invalid > 0:
        warnings.warn(
            f"Found {n_invalid} prices <= {min_price} or NaN. "
            f"These will result in NaN returns.",
            UserWarning
        )
        df.loc[invalid_mask, price_column] = np.nan


    if ticker_column is None:

        df = df.sort_index()
        df['log_return'] = np.log(df[price_column] / df[price_column].shift(1))
    else:


        if 'date' in df.columns:
            df = df.sort_values([ticker_column, 'date'])
        else:
            df = df.sort_values(ticker_column)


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

    if price_column not in prices.columns:
        raise ValueError(f"Price column '{price_column}' not found in DataFrame")

    if ticker_column and ticker_column not in prices.columns:
        raise ValueError(f"Ticker column '{ticker_column}' not found in DataFrame")


    df = prices.copy()


    invalid_mask = (df[price_column] <= min_price) | df[price_column].isna()
    n_invalid = invalid_mask.sum()
    if n_invalid > 0:
        warnings.warn(
            f"Found {n_invalid} prices <= {min_price} or NaN. "
            f"These will result in NaN returns.",
            UserWarning
        )
        df.loc[invalid_mask, price_column] = np.nan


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
    if isinstance(returns, pd.DataFrame):
        if return_column not in returns.columns:
            raise ValueError(f"Return column '{return_column}' not found")
        ret = returns[return_column]
    else:
        ret = returns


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