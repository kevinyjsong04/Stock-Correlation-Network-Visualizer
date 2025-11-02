"""
Tests for analytics modules (returns and correlation).
"""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path

from src.analytics.returns import (
    compute_log_returns,
    compute_simple_returns,
    validate_returns,
    returns_summary_statistics
)
from src.analytics.correlation import (
    compute_correlation_matrix,
    compute_rolling_correlation,
    pivot_returns,
    correlation_matrix_summary,
    filter_correlation_matrix,
    compute_pairwise_correlation
)


@pytest.fixture
def sample_prices():
    """Create sample price data for testing."""
    dates = pd.date_range('2020-01-01', periods=100, freq='D')
    tickers = ['AAPL', 'MSFT', 'GOOGL']
    
    data = []
    for ticker in tickers:
        # Generate realistic price series with some correlation
        np.random.seed(hash(ticker) % 2**32)
        returns = np.random.normal(0.001, 0.02, len(dates))
        prices = 100 * np.exp(np.cumsum(returns))
        
        for date, price in zip(dates, prices):
            data.append({
                'date': date,
                'symbol': ticker,
                'close': price,
                'volume': np.random.randint(1000000, 10000000)
            })
    
    return pd.DataFrame(data)


class TestReturns:
    """Test return calculation functions."""
    
    def test_compute_log_returns_basic(self, sample_prices):
        """Test basic log return computation."""
        returns = compute_log_returns(sample_prices, price_column='close', ticker_column='symbol')
        
        # Check output structure
        assert 'log_return' in returns.columns
        assert len(returns) == len(sample_prices)
        
        # Check that we have some valid returns
        valid_returns = returns['log_return'].dropna()
        assert len(valid_returns) > 0
        assert valid_returns.abs().max() < 1.0  # Daily returns should be < 100%
        
        # Check that each ticker has at least one NaN (first observation)
        nan_counts = returns.groupby('symbol')['log_return'].apply(lambda x: x.isna().sum())
        assert (nan_counts >= 1).all()  # At least one NaN per ticker
    
    def test_compute_simple_returns(self, sample_prices):
        """Test simple return computation."""
        returns = compute_simple_returns(sample_prices, price_column='close', ticker_column='symbol')
        
        assert 'simple_return' in returns.columns
        valid_returns = returns['simple_return'].dropna()
        assert len(valid_returns) > 0
    
    def test_validate_returns(self, sample_prices):
        """Test return validation."""
        returns = compute_log_returns(sample_prices, price_column='close', ticker_column='symbol')
        # validate_returns takes a Series, not DataFrame
        validated = validate_returns(returns['log_return'], max_abs_return=1.0, warn_threshold=0.5)
        
        # With normal data, should have few NaN values (suspicious returns are set to NaN)
        assert validated.isna().sum() < len(validated) * 0.05
    
    def test_returns_summary_statistics(self, sample_prices):
        """Test summary statistics computation."""
        returns = compute_log_returns(sample_prices, price_column='close', ticker_column='symbol')
        stats_df = returns_summary_statistics(returns, return_column='log_return')
        
        # Function returns a DataFrame with one row
        assert isinstance(stats_df, pd.DataFrame)
        assert len(stats_df) == 1
        
        # Convert to dict for easier testing
        stats = stats_df.iloc[0].to_dict()
        
        # Check all expected statistics are present
        expected_keys = ['mean', 'std', 'min', 'max', 'skewness', 'kurtosis', 'count']
        for key in expected_keys:
            assert key in stats
        
        # Check reasonable values
        assert -0.1 < stats['mean'] < 0.1  # Daily mean return should be small
        assert 0 < stats['std'] < 0.5  # Std should be positive and reasonable
        assert stats['count'] > 0


class TestCorrelation:
    """Test correlation computation functions."""
    
    def test_pivot_returns(self, sample_prices):
        """Test pivoting returns to wide format."""
        returns_long = compute_log_returns(sample_prices, price_column='close', ticker_column='symbol')
        returns_wide = pivot_returns(returns_long, ticker_column='symbol', date_column='date')
        
        # Check shape
        n_dates = sample_prices['date'].nunique()
        n_tickers = sample_prices['symbol'].nunique()
        assert returns_wide.shape == (n_dates, n_tickers)
        
        # Check columns are tickers
        assert set(returns_wide.columns) == set(sample_prices['symbol'].unique())
    
    def test_compute_correlation_matrix(self, sample_prices):
        """Test correlation matrix computation."""
        returns_long = compute_log_returns(sample_prices, price_column='close', ticker_column='symbol')
        returns_wide = pivot_returns(returns_long)
        
        corr = compute_correlation_matrix(returns_wide, method='pearson')
        
        # Check shape (square matrix)
        n_tickers = returns_wide.shape[1]
        assert corr.shape == (n_tickers, n_tickers)
        
        # Check symmetry
        assert np.allclose(corr.values, corr.values.T)
        
        # Check diagonal is 1
        assert np.allclose(np.diag(corr.values), 1.0)
        
        # Check range [-1, 1]
        assert corr.min().min() >= -1.0
        assert corr.max().max() <= 1.0
    
    def test_compute_rolling_correlation(self, sample_prices):
        """Test rolling correlation computation."""
        returns_long = compute_log_returns(sample_prices, price_column='close', ticker_column='symbol')
        returns_wide = pivot_returns(returns_long)
        
        window = 20
        rolling_corr = compute_rolling_correlation(
            returns_wide,
            window=window,
            method='pearson',
            show_progress=False
        )
        
        # Check output is dictionary
        assert isinstance(rolling_corr, dict)
        
        # Check we have correlation matrices
        assert len(rolling_corr) > 0
        
        # Check each matrix is valid (skip first one which might have all NaN due to insufficient data)
        valid_matrices = [corr for corr in rolling_corr.values() if not corr.isna().all().all()]
        assert len(valid_matrices) > 0
        
        for corr_matrix in valid_matrices:
            assert corr_matrix.shape == (returns_wide.shape[1], returns_wide.shape[1])
            # Check symmetry (ignoring NaN)
            assert np.allclose(corr_matrix.values, corr_matrix.values.T, equal_nan=True)
    
    def test_correlation_matrix_summary(self, sample_prices):
        """Test correlation summary statistics."""
        returns_long = compute_log_returns(sample_prices, price_column='close', ticker_column='symbol')
        returns_wide = pivot_returns(returns_long)
        corr = compute_correlation_matrix(returns_wide)
        
        summary = correlation_matrix_summary(corr, exclude_diagonal=True)
        
        # Check expected keys
        expected_keys = ['mean', 'median', 'std', 'min', 'max', 'n_pairs', 'n_positive', 'n_negative']
        for key in expected_keys:
            assert key in summary
        
        # Check reasonable values
        assert -1 <= summary['mean'] <= 1
        assert -1 <= summary['median'] <= 1
        assert 0 <= summary['std'] <= 2
        assert summary['n_pairs'] > 0
    
    def test_filter_correlation_matrix_threshold(self, sample_prices):
        """Test threshold filtering."""
        returns_long = compute_log_returns(sample_prices, price_column='close', ticker_column='symbol')
        returns_wide = pivot_returns(returns_long)
        corr = compute_correlation_matrix(returns_wide)
        
        threshold = 0.5
        filtered = filter_correlation_matrix(corr, threshold=threshold)
        
        # Check that weak correlations are zeroed (excluding diagonal which is 1.0)
        # Get off-diagonal elements
        off_diag_mask = ~np.eye(filtered.shape[0], dtype=bool)
        off_diag_values = filtered.values[off_diag_mask]
        non_zero_values = off_diag_values[off_diag_values != 0]
        
        # All non-zero off-diagonal values should meet threshold
        if len(non_zero_values) > 0:
            assert (np.abs(non_zero_values) >= threshold).all()
    
    def test_filter_correlation_matrix_topk(self, sample_prices):
        """Test top-k filtering."""
        returns_long = compute_log_returns(sample_prices, price_column='close', ticker_column='symbol')
        returns_wide = pivot_returns(returns_long)
        corr = compute_correlation_matrix(returns_wide)
        
        k = 2
        filtered = filter_correlation_matrix(corr, keep_strongest=k)
        
        # Check that each ticker has at most k non-zero correlations (excluding self)
        for ticker in filtered.columns:
            non_zero = (filtered[ticker].abs() > 0).sum() - 1  # Exclude diagonal
            assert non_zero <= k
    
    def test_compute_pairwise_correlation(self, sample_prices):
        """Test pairwise correlation computation."""
        returns_long = compute_log_returns(sample_prices, price_column='close', ticker_column='symbol')
        returns_wide = pivot_returns(returns_long)
        
        ticker1 = returns_wide.columns[0]
        ticker2 = returns_wide.columns[1]
        
        corr = compute_pairwise_correlation(returns_wide, ticker1, ticker2)
        
        # Check it's a scalar
        assert isinstance(corr, (float, np.floating))
        
        # Check range
        assert -1 <= corr <= 1


class TestEdgeCases:
    """Test edge cases and error handling."""
    
    def test_empty_dataframe(self):
        """Test handling of empty DataFrame."""
        empty_df = pd.DataFrame()
        
        with pytest.raises(ValueError):
            compute_correlation_matrix(empty_df)
    
    def test_insufficient_window(self, sample_prices):
        """Test rolling correlation with window larger than data."""
        returns_long = compute_log_returns(sample_prices, price_column='close', ticker_column='symbol')
        returns_wide = pivot_returns(returns_long)
        
        # Window larger than data
        with pytest.raises(ValueError):
            compute_rolling_correlation(
                returns_wide,
                window=len(returns_wide) + 10,
                show_progress=False
            )
    
    def test_missing_ticker(self, sample_prices):
        """Test pairwise correlation with missing ticker."""
        returns_long = compute_log_returns(sample_prices, price_column='close', ticker_column='symbol')
        returns_wide = pivot_returns(returns_long)
        
        with pytest.raises(ValueError):
            compute_pairwise_correlation(returns_wide, 'AAPL', 'INVALID')


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

