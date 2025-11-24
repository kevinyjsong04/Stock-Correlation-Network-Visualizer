"""Layout components for the Dash application.

This module defines the UI layout structure including the main container,
control panel, network view, comparison panel, and legend/info panels.
"""

from typing import Dict, Any, Optional

from dash import html, dcc
import dash_bootstrap_components as dbc
import dash_cytoscape as cyto

from src.utils.config import Config
from src.visualization.help_modal import create_help_modal


def create_main_layout(config: Config) -> html.Div:
    """Create the main application layout.
    
    Args:
        config: Configuration instance
        
    Returns:
        Main layout Div component
    """
    return html.Div(
        id="main-container",
        children=[
            # Header
            create_header(config),
            
            # Main content area
            dbc.Container(
                fluid=True,
                children=[
                    dbc.Row(
                        [
                            # Left sidebar: Control panel
                            dbc.Col(
                                create_control_panel(config),
                                width=3,
                                className="sidebar",
                            ),
                            # Center: Network visualization
                            dbc.Col(
                                create_network_view(config),
                                width=7,
                                className="main-view",
                            ),
                            # Right sidebar: Info and comparison
                            dbc.Col(
                                create_info_panel(config),
                                width=2,
                                className="sidebar",
                            ),
                        ],
                        className="g-0",
                    ),
                ],
                className="main-content",
            ),
            
            # Footer
            create_footer(),
            
            # Help Modal
            create_help_modal(),
            
            # Hidden divs for storing app state
            dcc.Store(id="app-state", data={}),
            dcc.Store(id="network-state", data={}),
            dcc.Store(id="selected-nodes", data=[]),
            dcc.Store(id="current-timestamp", data=None),
        ],
        className="app-container",
    )


def create_header(config: Config) -> html.Div:
    """Create the application header.
    
    Args:
        config: Configuration instance
        
    Returns:
        Header Div component
    """
    title = config.get("app.title", "Stock Correlation Network Visualizer")
    
    return dbc.Navbar(
        dbc.Container(
            [
                dbc.NavbarBrand(title, className="ms-2"),
                dbc.Nav(
                    [
                        dbc.NavItem(
                            dbc.NavLink("About", href="#", id="about-link")
                        ),
                        dbc.NavItem(
                            dbc.NavLink("Help", href="#", id="help-link")
                        ),
                    ],
                    className="ms-auto",
                    navbar=True,
                ),
            ],
            fluid=True,
        ),
        color="primary",
        dark=True,
        className="app-header",
    )


def create_control_panel(config: Config) -> html.Div:
    """Create the control panel with filters and settings.
    
    Args:
        config: Configuration instance
        
    Returns:
        Control panel Div component
    """
    # Get default values from config
    default_threshold = config.get("network.threshold.default", 0.5)
    default_top_k = config.get("network.top_k.default", 10)
    default_window = config.get("correlation.window", 60)
    
    return html.Div(
        id="control-panel",
        children=[
            html.H5("Controls", className="panel-title"),
            
            # Time slider section
            html.Div(
                [
                    html.Label("Time Period", className="control-label"),
                    
                    # Date range selector
                    html.Div(
                        [
                            html.Label("Date Range", className="control-label-small"),
                            dcc.DatePickerRange(
                                id="date-range-picker",
                                start_date=None,
                                end_date=None,
                                min_date_allowed="2010-04-01",  # Will be updated by callback based on actual data
                                max_date_allowed="2016-12-30",  # Will be updated by callback based on actual data
                                display_format="YYYY-MM-DD",
                                className="date-picker",
                            ),
                        ],
                        className="date-range-control",
                    ),
                    
                    # Time slider with date marks
                    dcc.Slider(
                        id="time-slider",
                        min=0,
                        max=85,  # Will be updated dynamically based on actual data
                        value=0,  # Start at first timestamp
                        marks=None,  # Will be populated dynamically from available dates
                        tooltip={"placement": "bottom", "always_visible": True},
                        updatemode="drag",  # Update while dragging
                    ),
                    
                    # Current time display
                    html.Div(
                        [
                            html.Span("Current: ", className="time-label"),
                            html.Span(id="time-display", children="No date selected", className="time-display"),
                        ],
                        className="time-display-container",
                    ),
                    
                    # Animation controls
                    dbc.ButtonGroup(
                        [
                            dbc.Button("⏮", id="time-rewind", size="sm", title="Previous"),
                            dbc.Button("⏸", id="time-pause", size="sm", title="Play/Pause"),
                            dbc.Button("⏭", id="time-forward", size="sm", title="Next"),
                        ],
                        className="time-controls",
                    ),
                    
                    # Animation speed control
                    html.Div(
                        [
                            html.Label("Animation Speed", className="control-label-small"),
                            dcc.Slider(
                                id="animation-speed",
                                min=0.5,
                                max=5.0,
                                step=0.5,
                                value=1.0,
                                marks={
                                    0.5: "0.5x",
                                    1.0: "1x",
                                    2.0: "2x",
                                    5.0: "5x",
                                },
                                tooltip={"placement": "bottom", "always_visible": False},
                            ),
                        ],
                        className="speed-control",
                    ),
                    
                    # Animation interval (hidden, used by dcc.Interval)
                    dcc.Interval(
                        id="animation-interval",
                        interval=1000,  # 1 second default (will be adjusted by speed)
                        disabled=True,  # Start paused
                        n_intervals=0,
                    ),
                ],
                className="control-section",
            ),
            
            # Network filtering section
            html.Div(
                [
                    html.Label("Network Filtering", className="control-label"),
                    
                    # Filter method selector
                    dcc.RadioItems(
                        id="filter-method",
                        options=[
                            {"label": "Threshold", "value": "threshold"},
                            {"label": "Top-K", "value": "top_k"},
                            {"label": "MST", "value": "mst"},
                            {"label": "PMFG", "value": "pmfg"},
                        ],
                        value=config.get("network.default_filter", "threshold"),
                        className="filter-method-selector",
                    ),
                    
                    # Threshold slider
                    html.Div(
                        [
                            html.Label("Correlation Threshold", className="control-label"),
                            dcc.Slider(
                                id="correlation-threshold",
                                min=config.get("network.threshold.min", 0.0),
                                max=config.get("network.threshold.max", 1.0),
                                step=config.get("network.threshold.step", 0.05),
                                value=default_threshold,
                                marks={
                                    0.0: "0.0",
                                    0.5: "0.5",
                                    1.0: "1.0",
                                },
                                tooltip={"placement": "bottom", "always_visible": True},
                            ),
                        ],
                        id="threshold-controls",
                        className="filter-controls",
                    ),
                    
                    # Top-K selector
                    html.Div(
                        [
                            html.Label("Top-K Edges per Node", className="control-label"),
                            dcc.Slider(
                                id="top-k-slider",
                                min=config.get("network.top_k.min", 1),
                                max=config.get("network.top_k.max", 50),
                                step=config.get("network.top_k.step", 1),
                                value=default_top_k,
                                marks={
                                    1: "1",
                                    10: "10",
                                    50: "50",
                                },
                                tooltip={"placement": "bottom", "always_visible": True},
                            ),
                        ],
                        id="top-k-controls",
                        className="filter-controls",
                        style={"display": "none"},
                    ),
                    
                    # Backbone checkboxes
                    html.Div(
                        [
                            dbc.Checklist(
                                id="backbone-overlay",
                                options=[
                                    {"label": "Show MST", "value": "mst"},
                                    {"label": "Show PMFG", "value": "pmfg"},
                                ],
                                value=[],
                                className="backbone-checkboxes",
                            ),
                        ],
                        id="backbone-controls",
                        className="filter-controls",
                        style={"display": "none"},
                    ),
                ],
                className="control-section",
            ),
            
            # Visual encoding section
            html.Div(
                [
                    html.Label("Visual Encoding", className="control-label"),
                    
                    # Node color selector
                    html.Div(
                        [
                            html.Label("Node Color", className="control-label-small"),
                            dcc.Dropdown(
                                id="node-color-selector",
                                options=[
                                    {"label": "Sector", "value": "sector"},
                                    {"label": "Industry", "value": "industry"},
                                    {"label": "Community", "value": "community"},
                                    {"label": "Degree", "value": "degree"},
                                    {"label": "Betweenness", "value": "betweenness"},
                                    {"label": "Eigenvector", "value": "eigenvector"},
                                ],
                                value=config.get("visualization.node_color", "sector"),
                                clearable=False,
                            ),
                        ],
                        className="encoding-control",
                    ),
                    
                    # Node size selector
                    html.Div(
                        [
                            html.Label("Node Size", className="control-label-small"),
                            dcc.Dropdown(
                                id="node-size-selector",
                                options=[
                                    {"label": "Market Cap", "value": "market_cap"},
                                    {"label": "Degree", "value": "degree"},
                                    {"label": "Betweenness", "value": "betweenness"},
                                    {"label": "Eigenvector", "value": "eigenvector"},
                                    {"label": "Constant", "value": "constant"},
                                ],
                                value=config.get("visualization.node_size", "market_cap"),
                                clearable=False,
                            ),
                        ],
                        className="encoding-control",
                    ),
                    
                    # Edge color selector
                    html.Div(
                        [
                            html.Label("Edge Color", className="control-label-small"),
                            dcc.Dropdown(
                                id="edge-color-selector",
                                options=[
                                    {"label": "Correlation Sign", "value": "correlation_sign"},
                                    {"label": "Correlation Strength", "value": "correlation_strength"},
                                ],
                                value=config.get("visualization.edge_color", "correlation_sign"),
                                clearable=False,
                            ),
                        ],
                        className="encoding-control",
                    ),
                ],
                className="control-section",
            ),
            
            # Sector filter
            html.Div(
                [
                    html.Label("Sector Filter", className="control-label"),
                    dcc.Dropdown(
                        id="sector-filter",
                        options=[],  # Will be populated from data
                        value=None,
                        multi=True,
                        placeholder="Select sectors...",
                    ),
                ],
                className="control-section",
            ),
            
            # Reset button
            dbc.Button(
                "Reset View",
                id="reset-button",
                color="secondary",
                className="reset-button",
            ),
        ],
        className="control-panel",
    )


def create_network_view(config: Config) -> html.Div:
    """Create the main network visualization view.
    
    Args:
        config: Configuration instance
        
    Returns:
        Network view Div component
    """
    return html.Div(
        id="network-view",
        children=[
            # Network statistics bar
            html.Div(
                id="network-stats-bar",
                children=[
                    html.Span("Nodes: ", className="stat-label"),
                    html.Span(id="node-count", children="0", className="stat-value"),
                    html.Span(" | ", className="stat-separator"),
                    html.Span("Edges: ", className="stat-label"),
                    html.Span(id="edge-count", children="0", className="stat-value"),
                    html.Span(" | ", className="stat-separator"),
                    html.Span("Density: ", className="stat-label"),
                    html.Span(id="density-value", children="0.00", className="stat-value"),
                ],
                className="network-stats-bar",
            ),
            
            # Cytoscape network visualization
            html.Div(
                [
                    dcc.Loading(
                        id="network-loading",
                        type="default",
                        children=[
                            cyto.Cytoscape(
                                id="cytoscape-network",
                                layout={"name": config.get("visualization.layout_algorithm", "cose")},
                                style={"width": "100%", "height": "600px"},
                                elements=[],
                                stylesheet=[],
                            ),
                        ],
                    ),
                ],
                className="network-container",
            ),
            
            # Network metrics display
            html.Div(
                id="network-metrics",
                className="network-metrics",
                children=[
                    html.H6("Network Metrics"),
                    html.Div(id="metrics-content", children="No network loaded"),
                ],
            ),
        ],
        className="network-view",
    )


def create_info_panel(config: Config) -> html.Div:
    """Create the info panel with legend and comparison view.
    
    Args:
        config: Configuration instance
        
    Returns:
        Info panel Div component
    """
    return html.Div(
        id="info-panel",
        children=[
            # Legend section
            html.Div(
                [
                    html.H6("Legend", className="panel-title"),
                    html.Div(id="legend-content", className="legend-content"),
                ],
                className="info-section",
            ),
            
            # Selected nodes info
            html.Div(
                [
                    html.H6("Selected Nodes", className="panel-title"),
                    dbc.Button(
                        "Clear Selection",
                        id="clear-selection",
                        size="sm",
                        color="secondary",
                        className="clear-button",
                        style={"marginBottom": "10px"},
                    ),
                    html.Div(id="selected-nodes-info", children="No nodes selected"),
                ],
                className="info-section",
            ),
            
            # Comparison panel (hidden by default)
            html.Div(
                [
                    html.H6("Comparison", className="panel-title"),
                    dbc.Button(
                        "Close",
                        id="close-comparison",
                        size="sm",
                        className="close-button",
                    ),
                    html.Div(id="comparison-content", children="Select nodes to compare"),
                ],
                id="comparison-panel",
                className="info-section comparison-panel",
                style={"display": "none"},
            ),
        ],
        className="info-panel",
    )


def create_footer() -> html.Div:
    """Create the application footer.
    
    Returns:
        Footer Div component
    """
    return html.Footer(
        html.Div(
            [
                html.P(
                    "Stock Correlation Network Visualizer | CSE 6242 Team 49",
                    className="footer-text",
                ),
            ],
            className="footer-content",
        ),
        className="app-footer",
    )

