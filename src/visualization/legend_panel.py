"""Legend panel for network visualization.

This module provides dynamic legend components that update based on the current
visual encoding settings (node color, node size, edge color).
"""

from typing import Dict, Any, Optional, List
import dash_bootstrap_components as dbc
from dash import html, dcc
import plotly.graph_objects as go
import numpy as np


def create_node_color_legend(
    encoding_mode: str,
    color_map: Optional[Dict[str, str]] = None,
    centrality_range: Optional[tuple] = None,
) -> html.Div:
    """Create legend for node color encoding.
    
    Args:
        encoding_mode: One of 'sector', 'industry', 'community', 'degree',
                      'betweenness', 'eigenvector'
        color_map: Dictionary mapping categories to colors (for categorical encodings)
        centrality_range: (min, max) tuple for continuous encodings
        
    Returns:
        Div containing the color legend
    """
    if encoding_mode in ['sector', 'industry', 'community']:
        # Categorical color legend
        if color_map is None or len(color_map) == 0:
            return html.Div("No color mapping available", className="text-muted small")
        
        legend_items = []
        for category, color in sorted(color_map.items())[:10]:  # Show max 10 categories
            legend_items.append(
                html.Div([
                    html.Span(
                        "●",
                        style={
                            "color": color,
                            "fontSize": "20px",
                            "marginRight": "8px",
                        }
                    ),
                    html.Span(category, className="small"),
                ], style={"marginBottom": "4px"})
            )
        
        if len(color_map) > 10:
            legend_items.append(
                html.Div(f"... and {len(color_map) - 10} more", className="text-muted small")
            )
        
        return html.Div(legend_items)
    
    elif encoding_mode in ['degree', 'betweenness', 'eigenvector']:
        # Continuous color legend (gradient)
        if centrality_range is None:
            return html.Div("No centrality data available", className="text-muted small")
        
        min_val, max_val = centrality_range
        
        # Create a gradient bar
        gradient_fig = go.Figure()
        gradient_fig.add_trace(go.Scatter(
            x=[0, 1],
            y=[0, 0],
            mode='markers',
            marker=dict(
                size=30,
                color=[min_val, max_val],
                colorscale='Viridis',
                showscale=True,
                colorbar=dict(
                    title="Centrality",
                    titleside="right",
                    tickmode="linear",
                    tick0=min_val,
                    dtick=(max_val - min_val) / 4,
                    len=0.5,
                    thickness=15,
                ),
            ),
            showlegend=False,
        ))
        
        gradient_fig.update_layout(
            height=100,
            margin=dict(l=0, r=0, t=0, b=0),
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
        )
        
        return html.Div([
            html.Div(f"Low ({min_val:.3f})", className="small text-muted"),
            dcc.Graph(figure=gradient_fig, config={'displayModeBar': False}),
            html.Div(f"High ({max_val:.3f})", className="small text-muted text-right"),
        ])
    
    else:
        return html.Div(f"Unknown encoding: {encoding_mode}", className="text-muted small")


def create_node_size_legend(
    encoding_mode: str,
    value_range: Optional[tuple] = None,
) -> html.Div:
    """Create legend for node size encoding.
    
    Args:
        encoding_mode: One of 'market_cap', 'degree', 'betweenness',
                      'eigenvector', 'constant'
        value_range: (min, max) tuple for the attribute being visualized
        
    Returns:
        Div containing the size legend
    """
    if encoding_mode == 'constant':
        return html.Div([
            html.Span("All nodes have equal size", className="small text-muted"),
        ])
    
    if value_range is None:
        return html.Div("No size data available", className="text-muted small")
    
    min_val, max_val = value_range
    
    # Create visual representation of size scale
    size_items = []
    sizes = [10, 15, 20, 25, 30]  # Visual sizes
    labels = [
        f"Small ({min_val:.2f})",
        "",
        "Medium",
        "",
        f"Large ({max_val:.2f})",
    ]
    
    for size, label in zip(sizes, labels):
        size_items.append(
            html.Div([
                html.Span(
                    "●",
                    style={
                        "fontSize": f"{size}px",
                        "marginRight": "8px",
                        "color": "#999",
                    }
                ),
                html.Span(label, className="small") if label else None,
            ], style={"marginBottom": "2px"})
        )
    
    # Add attribute name
    attr_names = {
        'market_cap': 'Market Cap',
        'degree': 'Degree Centrality',
        'betweenness': 'Betweenness Centrality',
        'eigenvector': 'Eigenvector Centrality',
    }
    attr_name = attr_names.get(encoding_mode, encoding_mode.title())
    
    return html.Div([
        html.Div(f"Size = {attr_name}", className="small font-weight-bold mb-2"),
        html.Div(size_items),
    ])


def create_edge_color_legend(encoding_mode: str) -> html.Div:
    """Create legend for edge color encoding.
    
    Args:
        encoding_mode: One of 'correlation_sign', 'correlation_strength'
        
    Returns:
        Div containing the edge color legend
    """
    if encoding_mode == 'correlation_sign':
        return html.Div([
            html.Div([
                html.Span(
                    "—",
                    style={
                        "color": "#2196F3",  # Blue
                        "fontSize": "20px",
                        "fontWeight": "bold",
                        "marginRight": "8px",
                    }
                ),
                html.Span("Positive correlation", className="small"),
            ], style={"marginBottom": "4px"}),
            html.Div([
                html.Span(
                    "—",
                    style={
                        "color": "#F44336",  # Red
                        "fontSize": "20px",
                        "fontWeight": "bold",
                        "marginRight": "8px",
                    }
                ),
                html.Span("Negative correlation", className="small"),
            ]),
        ])
    
    elif encoding_mode == 'correlation_strength':
        return html.Div([
            html.Div([
                html.Span(
                    "—",
                    style={
                        "color": "#0D47A1",  # Dark blue
                        "fontSize": "20px",
                        "fontWeight": "bold",
                        "marginRight": "8px",
                    }
                ),
                html.Span("Strong (|corr| → 1)", className="small"),
            ], style={"marginBottom": "4px"}),
            html.Div([
                html.Span(
                    "—",
                    style={
                        "color": "#42A5F5",  # Medium blue
                        "fontSize": "20px",
                        "fontWeight": "bold",
                        "marginRight": "8px",
                    }
                ),
                html.Span("Medium (|corr| ≈ 0.5)", className="small"),
            ], style={"marginBottom": "4px"}),
            html.Div([
                html.Span(
                    "—",
                    style={
                        "color": "#E0E0E0",  # Light gray
                        "fontSize": "20px",
                        "fontWeight": "bold",
                        "marginRight": "8px",
                    }
                ),
                html.Span("Weak (|corr| → 0)", className="small"),
            ]),
        ])
    
    else:
        return html.Div(f"Unknown encoding: {encoding_mode}", className="text-muted small")


def create_legend_panel(
    node_color_mode: str = 'sector',
    node_size_mode: str = 'degree',
    edge_color_mode: str = 'correlation_sign',
    color_map: Optional[Dict[str, str]] = None,
    centrality_range: Optional[tuple] = None,
    size_range: Optional[tuple] = None,
) -> html.Div:
    """Create complete legend panel with all encoding information.
    
    Args:
        node_color_mode: Current node color encoding
        node_size_mode: Current node size encoding
        edge_color_mode: Current edge color encoding
        color_map: Color mapping for categorical encodings
        centrality_range: Range for centrality-based color encoding
        size_range: Range for size attribute
        
    Returns:
        Div containing the complete legend
    """
    return html.Div([
        # Title
        html.H6("Legend", className="mb-3"),
        
        # Node Color Legend
        html.Div([
            html.Div("Node Color", className="small font-weight-bold text-muted mb-2"),
            create_node_color_legend(node_color_mode, color_map, centrality_range),
        ], className="mb-3"),
        
        # Node Size Legend
        html.Div([
            html.Div("Node Size", className="small font-weight-bold text-muted mb-2"),
            create_node_size_legend(node_size_mode, size_range),
        ], className="mb-3"),
        
        # Edge Color Legend
        html.Div([
            html.Div("Edge Color", className="small font-weight-bold text-muted mb-2"),
            create_edge_color_legend(edge_color_mode),
        ], className="mb-3"),
        
    ], style={
        "padding": "15px",
        "backgroundColor": "#f8f9fa",
        "borderRadius": "5px",
        "border": "1px solid #dee2e6",
    })


def create_empty_legend() -> html.Div:
    """Create empty legend placeholder when no network is loaded.
    
    Returns:
        Div with placeholder message
    """
    return html.Div([
        html.H6("Legend", className="mb-3"),
        html.Div(
            "Load a network to see the legend",
            className="text-muted small text-center",
            style={"padding": "20px"}
        ),
    ], style={
        "padding": "15px",
        "backgroundColor": "#f8f9fa",
        "borderRadius": "5px",
        "border": "1px solid #dee2e6",
    })

