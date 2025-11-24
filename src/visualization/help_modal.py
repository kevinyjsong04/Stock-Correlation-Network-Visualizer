"""Help modal and tooltips for the application.

This module provides comprehensive help content, tutorials, and tooltips
to guide users through the application features.
"""

from typing import List
import dash_bootstrap_components as dbc
from dash import html


def create_help_modal() -> dbc.Modal:
    """Create comprehensive help modal with multiple sections.
    
    Returns:
        Modal component with help content
    """
    return dbc.Modal(
        [
            dbc.ModalHeader(dbc.ModalTitle("Stock Correlation Network Visualizer - Help")),
            dbc.ModalBody([
                # Quick Start
                _create_quick_start_section(),
                html.Hr(),
                
                # Filter Methods
                _create_filter_methods_section(),
                html.Hr(),
                
                # Visual Encodings
                _create_visual_encodings_section(),
                html.Hr(),
                
                # Time Controls
                _create_time_controls_section(),
                html.Hr(),
                
                # Interactions
                _create_interactions_section(),
                html.Hr(),
                
                # Example Workflows
                _create_workflows_section(),
            ]),
            dbc.ModalFooter(
                dbc.Button("Close", id="close-help-modal", className="ml-auto")
            ),
        ],
        id="help-modal",
        size="xl",
        scrollable=True,
    )


def _create_quick_start_section() -> html.Div:
    """Create quick start guide section."""
    return html.Div([
        html.H5("🚀 Quick Start", className="mb-3"),
        html.P([
            "Welcome to the Stock Correlation Network Visualizer! This tool helps you explore ",
            "how stocks are correlated over time using interactive network visualization."
        ]),
        html.Ul([
            html.Li("Nodes represent stocks (companies)"),
            html.Li("Edges represent correlations between stock returns"),
            html.Li("Use the time slider to navigate through time"),
            html.Li("Apply different filters to explore network structure"),
            html.Li("Click nodes to view details and compare multiple stocks"),
        ]),
    ])


def _create_filter_methods_section() -> html.Div:
    """Create filter methods explanation section."""
    return html.Div([
        html.H5("🔍 Filter Methods", className="mb-3"),
        html.P("Different ways to filter and visualize the correlation network:"),
        
        # Threshold
        html.H6("Threshold", className="mt-3"),
        html.P([
            html.Strong("What: "),
            "Shows edges where correlation strength exceeds a threshold.",
            html.Br(),
            html.Strong("When to use: "),
            "Exploring overall connectivity, finding strongly correlated stocks.",
            html.Br(),
            html.Strong("Example: "),
            "Set threshold to 0.7 to see only very strong correlations.",
        ]),
        
        # Top-K
        html.H6("Top-K per Node", className="mt-3"),
        html.P([
            html.Strong("What: "),
            "Shows the K strongest connections for each stock.",
            html.Br(),
            html.Strong("When to use: "),
            "Finding each stock's closest neighbors, comparing local connectivity.",
            html.Br(),
            html.Strong("Example: "),
            "Set K=3 to see each stock's top 3 correlations.",
        ]),
        
        # MST
        html.H6("MST (Minimum Spanning Tree)", className="mt-3"),
        html.P([
            html.Strong("What: "),
            "A tree structure connecting all stocks with minimum total distance (maximum correlation).",
            html.Br(),
            html.Strong("When to use: "),
            "Identifying hierarchical structure, finding backbone connections.",
            html.Br(),
            html.Strong("Properties: "),
            "Always has exactly N-1 edges for N stocks, no cycles.",
        ]),
        
        # PMFG
        html.H6("PMFG (Planar Maximally Filtered Graph)", className="mt-3"),
        html.P([
            html.Strong("What: "),
            "Maximum number of edges while maintaining planarity (can be drawn without edge crossings).",
            html.Br(),
            html.Strong("When to use: "),
            "Richer structure than MST while filtering noise.",
            html.Br(),
            html.Strong("Properties: "),
            "Contains MST, has ~3(N-2) edges, reveals clusters.",
        ]),
        
        # Backbone Overlays
        html.H6("Backbone Overlays", className="mt-3"),
        html.P([
            "Check ",
            html.Strong("MST Overlay"),
            " or ",
            html.Strong("PMFG Overlay"),
            " to highlight backbone structures on top of any filter method. ",
            "Backbone edges will appear with special styling (e.g., thicker, different color).",
        ]),
    ])


def _create_visual_encodings_section() -> html.Div:
    """Create visual encodings guide section."""
    return html.Div([
        html.H5("🎨 Visual Encodings", className="mb-3"),
        html.P("Customize how nodes and edges are displayed:"),
        
        # Node Color
        html.H6("Node Color", className="mt-3"),
        html.Ul([
            html.Li([html.Strong("Sector: "), "Color by GICS sector (e.g., Technology, Financials)"]),
            html.Li([html.Strong("Industry: "), "Color by GICS industry (more granular than sector)"]),
            html.Li([html.Strong("Community: "), "Color by detected communities (algorithmically found clusters)"]),
            html.Li([html.Strong("Degree: "), "Color by number of connections (gradient from low to high)"]),
            html.Li([html.Strong("Betweenness: "), "Color by bridge importance (how often a stock lies on shortest paths)"]),
            html.Li([html.Strong("Eigenvector: "), "Color by influence (well-connected to well-connected nodes)"]),
        ]),
        
        # Node Size
        html.H6("Node Size", className="mt-3"),
        html.Ul([
            html.Li([html.Strong("Market Cap: "), "Larger nodes = larger companies"]),
            html.Li([html.Strong("Degree: "), "Larger nodes = more connections"]),
            html.Li([html.Strong("Betweenness: "), "Larger nodes = more important bridges"]),
            html.Li([html.Strong("Eigenvector: "), "Larger nodes = more influential"]),
            html.Li([html.Strong("Constant: "), "All nodes same size"]),
        ]),
        
        # Edge Color
        html.H6("Edge Color", className="mt-3"),
        html.Ul([
            html.Li([html.Strong("Correlation Sign: "), html.Span("Blue = positive, ", style={"color": "#2196F3"}), 
                     html.Span("Red = negative", style={"color": "#F44336"})]),
            html.Li([html.Strong("Correlation Strength: "), "Darker = stronger, Lighter = weaker"]),
        ]),
    ])


def _create_time_controls_section() -> html.Div:
    """Create time controls guide section."""
    return html.Div([
        html.H5("⏱️ Time Controls", className="mb-3"),
        html.Ul([
            html.Li([
                html.Strong("Time Slider: "),
                "Drag to navigate through time. Network updates to show correlations at selected timestamp."
            ]),
            html.Li([
                html.Strong("Play/Pause (⏸/▶): "),
                "Animate through time automatically. Watch how network structure evolves."
            ]),
            html.Li([
                html.Strong("Step Forward/Back (⏭/⏮): "),
                "Move one time step at a time."
            ]),
            html.Li([
                html.Strong("Speed Slider: "),
                "Control animation speed (0.5x to 5x)."
            ]),
            html.Li([
                html.Strong("Date Range Picker: "),
                "Filter to specific time periods. Slider adjusts to selected range."
            ]),
        ]),
        html.Div([
            html.Strong("💡 Tip: "),
            "Use animation to spot regime changes (e.g., 2008 financial crisis, 2015 oil price collapse). ",
            "Look for sudden changes in network density or structure."
        ], className="alert alert-info mt-3"),
    ])


def _create_interactions_section() -> html.Div:
    """Create interactions guide section."""
    return html.Div([
        html.H5("🖱️ Interactions", className="mb-3"),
        html.Ul([
            html.Li([
                html.Strong("Click a node: "),
                "View company details (sector, market cap, ticker symbol)."
            ]),
            html.Li([
                html.Strong("Multi-select (Cmd/Ctrl+Click): "),
                "Select multiple nodes (up to 10) to compare stocks."
            ]),
            html.Li([
                html.Strong("Comparison Panel: "),
                "Opens automatically when multiple nodes selected. Shows:",
                html.Ul([
                    html.Li("Fundamental comparison table"),
                    html.Li("Normalized returns chart"),
                    html.Li("Correlation heatmap"),
                ]),
            ]),
            html.Li([
                html.Strong("Clear Selection: "),
                "Click 'Clear Selection' button in info panel."
            ]),
            html.Li([
                html.Strong("Zoom/Pan: "),
                "Scroll to zoom, click and drag to pan the network."
            ]),
            html.Li([
                html.Strong("Sector Filter: "),
                "Use dropdown to show only specific sectors."
            ]),
        ]),
    ])


def _create_workflows_section() -> html.Div:
    """Create example workflows section."""
    return html.Div([
        html.H5("📋 Example Workflows", className="mb-3"),
        
        # Workflow 1
        html.H6("1. Finding Diverging Correlations", className="mt-3"),
        html.Ol([
            html.Li("Filter by sector (e.g., 'Technology')"),
            html.Li("Set time slider to early period (e.g., 2010)"),
            html.Li("Note which stocks are strongly connected (set threshold high)"),
            html.Li("Move slider to later period (e.g., 2016)"),
            html.Li("Identify pairs that were connected but no longer are"),
        ]),
        
        # Workflow 2
        html.H6("2. Identifying Market Hubs", className="mt-3"),
        html.Ol([
            html.Li("Set filter to MST or PMFG"),
            html.Li("Set node color to 'Sector'"),
            html.Li("Set node size to 'Betweenness' or 'Degree'"),
            html.Li("Look for large nodes connecting multiple sectors (bridges)"),
            html.Li("Click to identify which companies serve as market hubs"),
        ]),
        
        # Workflow 3
        html.H6("3. Analyzing Temporal Patterns", className="mt-3"),
        html.Ol([
            html.Li("Set filter to 'Threshold' with moderate value (0.5-0.6)"),
            html.Li("Press Play to animate through time"),
            html.Li("Watch the network statistics (nodes, edges, density)"),
            html.Li("Pause when you see sudden changes"),
            html.Li("Investigate: Was there a market event? Which sectors changed?"),
        ]),
        
        # Workflow 4
        html.H6("4. Sector vs Community Comparison", className="mt-3"),
        html.Ol([
            html.Li("Set node color to 'Sector', note the sector groupings"),
            html.Li("Switch node color to 'Community'"),
            html.Li("Compare: Do algorithmic communities match sectors?"),
            html.Li("Look for anomalies: stocks in different community than sector"),
            html.Li("Click anomalous nodes to investigate why (business reasons?)"),
        ]),
        
        html.Div([
            html.Strong("🎯 Pro Tip: "),
            "Combine multiple filters! For example: Filter by sector + MST overlay + color by community. ",
            "This reveals whether sector-based communities have hierarchical structure."
        ], className="alert alert-success mt-3"),
    ])


def create_help_button() -> dbc.Button:
    """Create help button for header.
    
    Returns:
        Button component that opens help modal
    """
    return dbc.Button(
        "❓ Help",
        id="open-help-modal",
        color="info",
        size="sm",
        className="ml-2",
    )


def get_control_tooltips() -> dict:
    """Get dictionary of tooltips for all control components.
    
    Returns:
        Dictionary mapping component IDs to tooltip text
    """
    return {
        "filter-method": "Choose how to filter the network: threshold, top-k, MST, or PMFG",
        "correlation-threshold": "Show only edges with correlation above this value",
        "top-k-slider": "Show K strongest connections per node",
        "mst-overlay": "Highlight Minimum Spanning Tree on the network",
        "pmfg-overlay": "Highlight Planar Maximally Filtered Graph on the network",
        "node-color-selector": "Color nodes by sector, community, or centrality",
        "node-size-selector": "Size nodes by market cap, degree, or centrality",
        "edge-color-selector": "Color edges by correlation sign or strength",
        "sector-filter": "Show only selected sectors",
        "time-slider": "Navigate through time to see how correlations evolve",
        "play-pause": "Animate through time automatically",
        "speed-slider": "Control animation speed",
        "date-range-picker": "Filter to specific time period",
        "reset-button": "Reset all controls to default values",
    }

