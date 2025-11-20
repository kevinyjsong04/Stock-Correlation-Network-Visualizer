"""Comparison panel components for multi-stock analysis.

This module provides functions to create comparison visualizations including
fundamentals tables, normalized returns charts, and correlation heatmaps.
"""

from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np
from datetime import datetime
import plotly.graph_objects as go
import plotly.express as px
from dash import html, dcc
import dash_bootstrap_components as dbc

from src.utils.logger import get_logger


logger = get_logger(name="visualization.comparison_panel")


def create_fundamentals_table(
    tickers: List[str],
    data: pd.DataFrame,
    metadata: Optional[pd.DataFrame] = None,
) -> html.Div:
    """Create a table displaying key fundamental metrics for selected stocks.
    
    Args:
        tickers: List of ticker symbols to display
        data: DataFrame with price data (dates × tickers) or long format
        metadata: Optional DataFrame with sector/industry/metadata columns
        
    Returns:
        Div containing the fundamentals table
    """
    if not tickers:
        return html.Div("No stocks selected for comparison")
    
    # Extract available metrics
    metrics = []
    
    # Get latest prices if data is wide format (dates × tickers)
    if isinstance(data.index, pd.DatetimeIndex) and all(t in data.columns for t in tickers):
        latest_prices = {}
        for ticker in tickers:
            if ticker in data.columns:
                price_series = data[ticker].dropna()
                if len(price_series) > 0:
                    latest_prices[ticker] = price_series.iloc[-1]
        
        if latest_prices:
            metrics.append({
                "Metric": "Latest Price",
                **{ticker: f"${price:.2f}" if price else "N/A" 
                   for ticker, price in latest_prices.items()}
            })
    
    # Get metadata if available
    if metadata is not None:
        for ticker in tickers:
            ticker_meta = metadata[metadata.get('symbol', metadata.columns[0]) == ticker]
            if len(ticker_meta) > 0:
                row = ticker_meta.iloc[0]
                
                # Add sector if available
                if 'sector' in row:
                    sector_val = row['sector']
                    if 'Sector' not in [m['Metric'] for m in metrics]:
                        metrics.append({"Metric": "Sector", **{t: "" for t in tickers}})
                    metrics[-1][ticker] = str(sector_val) if pd.notna(sector_val) else "N/A"
                
                # Add industry if available
                if 'industry' in row:
                    industry_val = row['industry']
                    if 'Industry' not in [m['Metric'] for m in metrics]:
                        metrics.append({"Metric": "Industry", **{t: "" for t in tickers}})
                    metrics[-1][ticker] = str(industry_val) if pd.notna(industry_val) else "N/A"
                
                # Add market cap if available
                if 'market_cap' in row:
                    market_cap = row['market_cap']
                    if 'Market Cap' not in [m['Metric'] for m in metrics]:
                        metrics.append({"Metric": "Market Cap", **{t: "" for t in tickers}})
                    if pd.notna(market_cap):
                        if market_cap > 1000:
                            metrics[-1][ticker] = f"${market_cap/1000:.2f}B"
                        else:
                            metrics[-1][ticker] = f"${market_cap:.2f}M"
                    else:
                        metrics[-1][ticker] = "N/A"
    
    if not metrics:
        return html.Div("No fundamental data available")
    
    # Create table rows
    table_rows = []
    for metric_row in metrics:
        metric_name = metric_row.pop("Metric")
        cells = [html.Td(metric_name, className="metric-name")]
        for ticker in tickers:
            value = metric_row.get(ticker, "N/A")
            cells.append(html.Td(value, className="metric-value"))
        table_rows.append(html.Tr(cells))
    
    # Create table header
    header = html.Thead([
        html.Tr([
            html.Th("Metric", className="table-header"),
            *[html.Th(ticker, className="table-header") for ticker in tickers]
        ])
    ])
    
    # Create table body
    body = html.Tbody(table_rows)
    
    return html.Div(
        [
            dbc.Table(
                [header, body],
                bordered=True,
                hover=True,
                responsive=True,
                className="fundamentals-table",
            ),
        ],
        className="fundamentals-container",
    )


def create_returns_chart(
    tickers: List[str],
    returns: pd.DataFrame,
    rebase_date: Optional[str] = None,
    title: str = "Normalized Cumulative Returns",
) -> dcc.Graph:
    """Create a normalized cumulative returns chart for selected stocks.
    
    Args:
        tickers: List of ticker symbols to plot
        returns: DataFrame with returns (dates × tickers) or long format
        rebase_date: Optional date to normalize returns to 1.0 (YYYY-MM-DD).
                    If None, uses first available date for each ticker
        title: Chart title
        
    Returns:
        dcc.Graph component with the returns chart
    """
    if not tickers:
        return dcc.Graph(
            figure={
                "data": [],
                "layout": {
                    "title": title,
                    "xaxis": {"title": "Date"},
                    "yaxis": {"title": "Normalized Returns"},
                },
            }
        )
    
    # Prepare data for plotting
    fig = go.Figure()
    
    # Handle wide format (dates × tickers)
    if isinstance(returns.index, pd.DatetimeIndex):
        for ticker in tickers:
            if ticker not in returns.columns:
                continue
            
            # Get returns series
            returns_series = returns[ticker].dropna()
            if len(returns_series) == 0:
                continue
            
            # Compute cumulative returns
            cumulative = (1 + returns_series).cumprod()
            
            # Normalize to rebase_date or first date
            if rebase_date is not None:
                try:
                    rebase_ts = pd.Timestamp(rebase_date)
                    # Find nearest date - try exact match first
                    if rebase_ts in returns_series.index:
                        rebase_value = cumulative.loc[rebase_ts]
                        if rebase_value > 0:
                            cumulative = cumulative / rebase_value
                    else:
                        # Find closest date
                        time_diffs = abs(returns_series.index - rebase_ts)
                        closest_idx = time_diffs.idxmin()
                        rebase_value = cumulative.loc[closest_idx]
                        if rebase_value > 0:
                            cumulative = cumulative / rebase_value
                except (KeyError, IndexError, ValueError):
                    # If rebase_date not found, normalize to first value
                    if len(cumulative) > 0 and cumulative.iloc[0] > 0:
                        cumulative = cumulative / cumulative.iloc[0]
            else:
                # Normalize to first value
                if cumulative.iloc[0] > 0:
                    cumulative = cumulative / cumulative.iloc[0]
            
            # Add trace
            fig.add_trace(go.Scatter(
                x=cumulative.index,
                y=cumulative.values,
                mode='lines',
                name=ticker,
                hovertemplate=f"{ticker}<br>Date: %{{x}}<br>Returns: %{{y:.2f}}<extra></extra>",
            ))
    
    # Handle long format (with date and symbol columns)
    elif 'date' in returns.columns and 'symbol' in returns.columns:
        for ticker in tickers:
            ticker_data = returns[returns['symbol'] == ticker].copy()
            if len(ticker_data) == 0:
                continue
            
            # Sort by date
            ticker_data = ticker_data.sort_values('date')
            
            # Get returns column (could be 'log_return', 'simple_return', etc.)
            return_col = None
            for col in ['log_return', 'simple_return', 'return', 'returns']:
                if col in ticker_data.columns:
                    return_col = col
                    break
            
            if return_col is None:
                continue
            
            returns_series = ticker_data[return_col].dropna()
            if len(returns_series) == 0:
                continue
            
            # Compute cumulative returns
            if return_col == 'log_return':
                # For log returns: exp(cumsum)
                cumulative = np.exp(returns_series.cumsum())
            else:
                # For simple returns: (1 + r).cumprod()
                cumulative = (1 + returns_series).cumprod()
            
            # Normalize
            if rebase_date is not None:
                try:
                    rebase_mask = ticker_data['date'] <= pd.Timestamp(rebase_date)
                    if rebase_mask.any():
                        rebase_idx = rebase_mask.idxmax()
                        rebase_value = cumulative.loc[rebase_idx]
                        if rebase_value > 0:
                            cumulative = cumulative / rebase_value
                    else:
                        # If no date before rebase_date, normalize to first value
                        if len(cumulative) > 0 and cumulative.iloc[0] > 0:
                            cumulative = cumulative / cumulative.iloc[0]
                except (KeyError, IndexError, ValueError):
                    if len(cumulative) > 0 and cumulative.iloc[0] > 0:
                        cumulative = cumulative / cumulative.iloc[0]
            else:
                if len(cumulative) > 0 and cumulative.iloc[0] > 0:
                    cumulative = cumulative / cumulative.iloc[0]
            
            # Add trace
            dates = ticker_data.loc[cumulative.index, 'date']
            fig.add_trace(go.Scatter(
                x=dates,
                y=cumulative.values,
                mode='lines',
                name=ticker,
                hovertemplate=f"{ticker}<br>Date: %{{x}}<br>Returns: %{{y:.2f}}<extra></extra>",
            ))
    
    # Update layout
    fig.update_layout(
        title=title,
        xaxis_title="Date",
        yaxis_title="Normalized Returns",
        hovermode='x unified',
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
        height=400,
        margin=dict(l=50, r=50, t=50, b=50),
    )
    
    return dcc.Graph(figure=fig, id="returns-chart")


def create_correlation_heatmap(
    tickers: List[str],
    corr_matrix: pd.DataFrame,
    title: str = "Correlation Matrix",
) -> dcc.Graph:
    """Create a correlation heatmap for selected stocks.
    
    Args:
        tickers: List of ticker symbols
        corr_matrix: Correlation matrix (tickers × tickers)
        title: Chart title
        
    Returns:
        dcc.Graph component with the heatmap
    """
    if not tickers or len(tickers) < 2:
        return dcc.Graph(
            figure={
                "data": [],
                "layout": {
                    "title": title,
                },
            }
        )
    
    # Filter correlation matrix to selected tickers
    available_tickers = [t for t in tickers if t in corr_matrix.index and t in corr_matrix.columns]
    if len(available_tickers) < 2:
        return dcc.Graph(
            figure={
                "data": [],
                "layout": {
                    "title": title,
                    "annotations": [{"text": "Insufficient data for correlation matrix"}],
                },
            }
        )
    
    # Extract submatrix
    submatrix = corr_matrix.loc[available_tickers, available_tickers]
    
    # Create heatmap
    fig = go.Figure(data=go.Heatmap(
        z=submatrix.values,
        x=submatrix.columns,
        y=submatrix.index,
        colorscale='RdBu',
        zmid=0,
        zmin=-1,
        zmax=1,
        text=submatrix.values.round(2),
        texttemplate='%{text}',
        textfont={"size": 10},
        hovertemplate='%{y} vs %{x}<br>Correlation: %{z:.3f}<extra></extra>',
        colorbar=dict(title="Correlation"),
    ))
    
    fig.update_layout(
        title=title,
        xaxis_title="",
        yaxis_title="",
        height=400,
        margin=dict(l=100, r=50, t=50, b=100),
    )
    
    return dcc.Graph(figure=fig, id="correlation-heatmap")


def create_comparison_content(
    tickers: List[str],
    prices: Optional[pd.DataFrame] = None,
    returns: Optional[pd.DataFrame] = None,
    corr_matrix: Optional[pd.DataFrame] = None,
    metadata: Optional[pd.DataFrame] = None,
    rebase_date: Optional[str] = None,
) -> html.Div:
    """Create complete comparison panel content.
    
    Args:
        tickers: List of ticker symbols to compare
        prices: Optional price data (dates × tickers)
        returns: Optional returns data (dates × tickers or long format)
        corr_matrix: Optional correlation matrix (tickers × tickers)
        metadata: Optional metadata DataFrame
        rebase_date: Optional date to normalize returns
        
    Returns:
        Div containing all comparison components
    """
    if not tickers:
        return html.Div("Select stocks from the network to compare")
    
    components = []
    
    # Fundamentals table
    if prices is not None or metadata is not None:
        prices_data = prices if prices is not None else pd.DataFrame()
        fundamentals = create_fundamentals_table(tickers, prices_data, metadata)
        components.append(
            html.Div(
                [
                    html.H6("Fundamentals", className="comparison-section-title"),
                    fundamentals,
                ],
                className="comparison-section",
            )
        )
    
    # Returns chart
    if returns is not None:
        returns_chart = create_returns_chart(tickers, returns, rebase_date)
        components.append(
            html.Div(
                [
                    html.H6("Normalized Cumulative Returns", className="comparison-section-title"),
                    returns_chart,
                ],
                className="comparison-section",
            )
        )
    
    # Correlation heatmap
    if corr_matrix is not None and len(tickers) >= 2:
        heatmap = create_correlation_heatmap(tickers, corr_matrix)
        components.append(
            html.Div(
                [
                    html.H6("Correlation Matrix", className="comparison-section-title"),
                    heatmap,
                ],
                className="comparison-section",
            )
        )
    
    if not components:
        return html.Div(
            "Comparison data not available. Please ensure data is loaded.",
            className="comparison-empty",
        )
    
    return html.Div(components, className="comparison-content")

