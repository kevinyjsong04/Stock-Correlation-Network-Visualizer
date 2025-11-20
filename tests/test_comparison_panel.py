"""Tests for comparison panel components."""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from dash import html, dcc

from src.visualization.comparison_panel import (
    create_fundamentals_table,
    create_returns_chart,
    create_correlation_heatmap,
    create_comparison_content,
)


class TestFundamentalsTable:
    """Tests for fundamentals table creation."""
    
    def test_empty_tickers(self):
        """Test with empty ticker list."""
        result = create_fundamentals_table([], pd.DataFrame())
        assert isinstance(result, html.Div)
        assert "No stocks selected" in str(result.children)
    
    def test_basic_fundamentals_wide_format(self):
        """Test fundamentals table with wide format price data."""
        dates = pd.date_range('2020-01-01', periods=10, freq='D')
        prices = pd.DataFrame({
            'AAPL': np.random.randn(10).cumsum() + 100,
            'MSFT': np.random.randn(10).cumsum() + 200,
        }, index=dates)
        
        result = create_fundamentals_table(['AAPL', 'MSFT'], prices)
        assert isinstance(result, html.Div)
        assert hasattr(result.children, '__iter__')
    
    def test_fundamentals_with_metadata(self):
        """Test fundamentals table with metadata."""
        dates = pd.date_range('2020-01-01', periods=10, freq='D')
        prices = pd.DataFrame({
            'AAPL': np.random.randn(10).cumsum() + 100,
        }, index=dates)
        
        metadata = pd.DataFrame({
            'symbol': ['AAPL'],
            'sector': ['Technology'],
            'industry': ['Consumer Electronics'],
            'market_cap': [2500.0],  # $2.5B
        })
        
        result = create_fundamentals_table(['AAPL'], prices, metadata)
        assert isinstance(result, html.Div)
    
    def test_fundamentals_missing_ticker(self):
        """Test with ticker not in data."""
        dates = pd.date_range('2020-01-01', periods=10, freq='D')
        prices = pd.DataFrame({
            'AAPL': np.random.randn(10).cumsum() + 100,
        }, index=dates)
        
        result = create_fundamentals_table(['AAPL', 'MSFT'], prices)
        assert isinstance(result, html.Div)
    
    def test_fundamentals_no_data(self):
        """Test with no data available."""
        result = create_fundamentals_table(['AAPL'], pd.DataFrame())
        assert isinstance(result, html.Div)
        assert "No fundamental data" in str(result.children)


class TestReturnsChart:
    """Tests for returns chart creation."""
    
    def test_empty_tickers(self):
        """Test with empty ticker list."""
        result = create_returns_chart([], pd.DataFrame())
        assert isinstance(result, dcc.Graph)
        assert result.figure['data'] == []
    
    def test_returns_wide_format(self):
        """Test returns chart with wide format data."""
        dates = pd.date_range('2020-01-01', periods=100, freq='D')
        returns = pd.DataFrame({
            'AAPL': np.random.randn(100) * 0.02,
            'MSFT': np.random.randn(100) * 0.02,
        }, index=dates)
        
        result = create_returns_chart(['AAPL', 'MSFT'], returns)
        assert isinstance(result, dcc.Graph)
        assert len(result.figure['data']) == 2
    
    def test_returns_with_rebase_date(self):
        """Test returns chart with rebase date."""
        dates = pd.date_range('2020-01-01', periods=100, freq='D')
        returns = pd.DataFrame({
            'AAPL': np.random.randn(100) * 0.02,
        }, index=dates)
        
        rebase_date = '2020-01-15'
        result = create_returns_chart(['AAPL'], returns, rebase_date=rebase_date)
        assert isinstance(result, dcc.Graph)
        assert len(result.figure['data']) == 1
    
    def test_returns_long_format(self):
        """Test returns chart with long format data."""
        dates = pd.date_range('2020-01-01', periods=100, freq='D')
        returns_long = pd.DataFrame({
            'date': dates.tolist() * 2,
            'symbol': ['AAPL'] * 100 + ['MSFT'] * 100,
            'log_return': np.random.randn(200) * 0.02,
        })
        
        result = create_returns_chart(['AAPL', 'MSFT'], returns_long)
        assert isinstance(result, dcc.Graph)
        assert len(result.figure['data']) == 2
    
    def test_returns_missing_ticker(self):
        """Test with ticker not in data."""
        dates = pd.date_range('2020-01-01', periods=100, freq='D')
        returns = pd.DataFrame({
            'AAPL': np.random.randn(100) * 0.02,
        }, index=dates)
        
        result = create_returns_chart(['AAPL', 'MSFT'], returns)
        assert isinstance(result, dcc.Graph)
        assert len(result.figure['data']) == 1
    
    def test_returns_empty_data(self):
        """Test with empty returns data."""
        returns = pd.DataFrame()
        result = create_returns_chart(['AAPL'], returns)
        assert isinstance(result, dcc.Graph)


class TestCorrelationHeatmap:
    """Tests for correlation heatmap creation."""
    
    def test_empty_tickers(self):
        """Test with empty ticker list."""
        corr_matrix = pd.DataFrame()
        result = create_correlation_heatmap([], corr_matrix)
        assert isinstance(result, dcc.Graph)
    
    def test_single_ticker(self):
        """Test with single ticker (should not create heatmap)."""
        corr_matrix = pd.DataFrame({'AAPL': [1.0]}, index=['AAPL'])
        result = create_correlation_heatmap(['AAPL'], corr_matrix)
        assert isinstance(result, dcc.Graph)
    
    def test_basic_heatmap(self):
        """Test basic correlation heatmap."""
        tickers = ['AAPL', 'MSFT', 'GOOGL']
        corr_matrix = pd.DataFrame(
            np.random.rand(3, 3),
            index=tickers,
            columns=tickers
        )
        # Make symmetric
        corr_matrix = (corr_matrix + corr_matrix.T) / 2
        np.fill_diagonal(corr_matrix.values, 1.0)
        
        result = create_correlation_heatmap(tickers, corr_matrix)
        assert isinstance(result, dcc.Graph)
        assert 'heatmap' in str(result.figure['data'][0]['type']).lower()
    
    def test_heatmap_missing_ticker(self):
        """Test with ticker not in correlation matrix."""
        tickers = ['AAPL', 'MSFT']
        corr_matrix = pd.DataFrame(
            [[1.0, 0.5], [0.5, 1.0]],
            index=['AAPL', 'GOOGL'],
            columns=['AAPL', 'GOOGL']
        )
        
        result = create_correlation_heatmap(tickers, corr_matrix)
        assert isinstance(result, dcc.Graph)
    
    def test_heatmap_insufficient_data(self):
        """Test with insufficient tickers in matrix."""
        tickers = ['AAPL', 'MSFT']
        corr_matrix = pd.DataFrame({'AAPL': [1.0]}, index=['AAPL'])
        
        result = create_correlation_heatmap(tickers, corr_matrix)
        assert isinstance(result, dcc.Graph)


class TestComparisonContent:
    """Tests for complete comparison content."""
    
    def test_empty_tickers(self):
        """Test with empty ticker list."""
        result = create_comparison_content([])
        assert isinstance(result, html.Div)
        assert "Select stocks" in str(result.children)
    
    def test_with_prices_only(self):
        """Test with only price data."""
        dates = pd.date_range('2020-01-01', periods=10, freq='D')
        prices = pd.DataFrame({
            'AAPL': np.random.randn(10).cumsum() + 100,
        }, index=dates)
        
        result = create_comparison_content(['AAPL'], prices=prices)
        assert isinstance(result, html.Div)
    
    def test_with_returns_only(self):
        """Test with only returns data."""
        dates = pd.date_range('2020-01-01', periods=100, freq='D')
        returns = pd.DataFrame({
            'AAPL': np.random.randn(100) * 0.02,
        }, index=dates)
        
        result = create_comparison_content(['AAPL'], returns=returns)
        assert isinstance(result, html.Div)
    
    def test_with_correlation_only(self):
        """Test with only correlation matrix."""
        tickers = ['AAPL', 'MSFT']
        corr_matrix = pd.DataFrame(
            [[1.0, 0.5], [0.5, 1.0]],
            index=tickers,
            columns=tickers
        )
        
        result = create_comparison_content(tickers, corr_matrix=corr_matrix)
        assert isinstance(result, html.Div)
    
    def test_with_all_data(self):
        """Test with all data types."""
        dates = pd.date_range('2020-01-01', periods=100, freq='D')
        prices = pd.DataFrame({
            'AAPL': np.random.randn(100).cumsum() + 100,
            'MSFT': np.random.randn(100).cumsum() + 200,
        }, index=dates)
        
        returns = pd.DataFrame({
            'AAPL': np.random.randn(100) * 0.02,
            'MSFT': np.random.randn(100) * 0.02,
        }, index=dates)
        
        tickers = ['AAPL', 'MSFT']
        corr_matrix = pd.DataFrame(
            [[1.0, 0.5], [0.5, 1.0]],
            index=tickers,
            columns=tickers
        )
        
        metadata = pd.DataFrame({
            'symbol': tickers,
            'sector': ['Technology', 'Technology'],
            'market_cap': [2500.0, 1800.0],
        })
        
        result = create_comparison_content(
            tickers,
            prices=prices,
            returns=returns,
            corr_matrix=corr_matrix,
            metadata=metadata,
        )
        assert isinstance(result, html.Div)
        # Should have multiple sections
        assert len(result.children) >= 2
    
    def test_with_rebase_date(self):
        """Test with rebase date specified."""
        dates = pd.date_range('2020-01-01', periods=100, freq='D')
        returns = pd.DataFrame({
            'AAPL': np.random.randn(100) * 0.02,
        }, index=dates)
        
        result = create_comparison_content(
            ['AAPL'],
            returns=returns,
            rebase_date='2020-01-15',
        )
        assert isinstance(result, html.Div)
    
    def test_no_data_available(self):
        """Test with no data provided."""
        result = create_comparison_content(['AAPL'])
        assert isinstance(result, html.Div)
        assert "not available" in str(result.children)


class TestIntegration:
    """Integration tests for comparison panel."""
    
    def test_full_workflow(self):
        """Test complete workflow with realistic data."""
        # Create sample data
        dates = pd.date_range('2020-01-01', periods=252, freq='D')  # ~1 year
        tickers = ['AAPL', 'MSFT', 'GOOGL']
        
        # Prices
        prices = pd.DataFrame(
            np.random.randn(252, 3).cumsum(axis=0) + 100,
            index=dates,
            columns=tickers
        )
        
        # Returns
        returns = prices.pct_change().dropna()
        
        # Correlation matrix
        corr_matrix = returns.corr()
        
        # Metadata
        metadata = pd.DataFrame({
            'symbol': tickers,
            'sector': ['Technology'] * 3,
            'industry': ['Consumer Electronics', 'Software', 'Internet'],
            'market_cap': [2500.0, 1800.0, 1200.0],
        })
        
        # Create all components
        fundamentals = create_fundamentals_table(tickers, prices, metadata)
        returns_chart = create_returns_chart(tickers, returns)
        heatmap = create_correlation_heatmap(tickers, corr_matrix)
        content = create_comparison_content(
            tickers,
            prices=prices,
            returns=returns,
            corr_matrix=corr_matrix,
            metadata=metadata,
        )
        
        # Verify all components created
        assert isinstance(fundamentals, html.Div)
        assert isinstance(returns_chart, dcc.Graph)
        assert isinstance(heatmap, dcc.Graph)
        assert isinstance(content, html.Div)
        
        # Verify content has multiple sections
        assert len(content.children) >= 3

