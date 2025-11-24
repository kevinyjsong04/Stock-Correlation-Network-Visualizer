"""Network interaction callbacks for Cytoscape visualization.

This module provides callbacks for handling user interactions with the network
visualization, including node clicks, hovers, selections, and edge interactions.
"""

from typing import List, Dict, Any, Optional
from dash import Input, Output, State, callback_context, no_update
from dash.exceptions import PreventUpdate

from src.visualization.callbacks import register_callback
from src.utils.logger import get_logger


logger = get_logger(name="visualization.network_callbacks")


def register_network_callbacks(app) -> None:
    """Register all network-related callbacks.
    
    Args:
        app: Dash application instance
    """
    # Node click callback - show company details
    @app.callback(
        Output("selected-nodes-info", "children"),
        Input("cytoscape-network", "tapNodeData"),
        prevent_initial_call=True,
    )
    def display_node_info(node_data):
        """Display information about clicked node."""
        if node_data is None:
            return "No node selected"
        
        node_id = node_data.get("id", "Unknown")
        
        # Build info string from node data
        info_parts = [f"**{node_id}**"]
        
        if "sector" in node_data:
            info_parts.append(f"Sector: {node_data['sector']}")
        if "industry" in node_data:
            info_parts.append(f"Industry: {node_data['industry']}")
        if "market_cap" in node_data:
            market_cap = node_data["market_cap"]
            if market_cap > 1000:
                info_parts.append(f"Market Cap: ${market_cap/1000:.2f}B")
            else:
                info_parts.append(f"Market Cap: ${market_cap:.2f}M")
        if "community" in node_data:
            info_parts.append(f"Community: {node_data['community']}")
        
        return "\n".join(info_parts)
    
    # Node selection callback - update selected nodes store
    @app.callback(
        Output("selected-nodes", "data"),
        Input("cytoscape-network", "selectedNodeData"),
        State("selected-nodes", "data"),
        prevent_initial_call=True,
    )
    def update_selected_nodes(selected_nodes, current_selected):
        """Update selected nodes store for comparison panel."""
        if selected_nodes is None:
            return []
        
        # Limit to reasonable number (e.g., 10 nodes)
        max_selection = 10
        if len(selected_nodes) > max_selection:
            logger.warning(f"Selection limited to {max_selection} nodes")
            selected_nodes = selected_nodes[:max_selection]
        
        # Extract node IDs
        node_ids = [node.get("id") for node in selected_nodes if node.get("id")]
        
        return node_ids
    
    # Edge hover callback - show correlation value
    @app.callback(
        Output("network-metrics", "children"),
        Input("cytoscape-network", "mouseoverEdgeData"),
        State("network-metrics", "children"),
        prevent_initial_call=True,
    )
    def display_edge_info(edge_data, current_metrics):
        """Display correlation value on edge hover."""
        if edge_data is None:
            return current_metrics
        
        correlation = edge_data.get("correlation", "N/A")
        source = edge_data.get("source", "Unknown")
        target = edge_data.get("target", "Unknown")
        
        info = f"Edge: {source} ↔ {target}\nCorrelation: {correlation:.3f}" if isinstance(correlation, (int, float)) else f"Edge: {source} ↔ {target}\nCorrelation: {correlation}"
        
        return info
    
    # Network statistics update callback
    @app.callback(
        [
            Output("node-count", "children"),
            Output("edge-count", "children"),
            Output("density-value", "children"),
        ],
        Input("cytoscape-network", "elements"),
        prevent_initial_call=True,
    )
    def update_network_stats(elements):
        """Update network statistics bar."""
        if not elements:
            return "0", "0", "0.00"
        
        # Count nodes and edges
        nodes = [e for e in elements if "source" not in e.get("data", {})]
        edges = [e for e in elements if "source" in e.get("data", {})]
        
        n_nodes = len(nodes)
        n_edges = len(edges)
        
        # Calculate density (for undirected graph: 2E / (N*(N-1)))
        if n_nodes > 1:
            max_edges = n_nodes * (n_nodes - 1) / 2
            density = (2 * n_edges) / (n_nodes * (n_nodes - 1)) if max_edges > 0 else 0.0
        else:
            density = 0.0
        
        return str(n_nodes), str(n_edges), f"{density:.3f}"
    
    logger.info("Registered network interaction callbacks")


def create_node_tooltip(node_data: Dict[str, Any]) -> str:
    """Create tooltip text for a node.
    
    Args:
        node_data: Node data dictionary from Cytoscape
    
    Returns:
        Formatted tooltip string
    """
    if node_data is None:
        return ""
    
    parts = []
    node_id = node_data.get("id", "Unknown")
    parts.append(f"<b>{node_id}</b>")
    
    if "sector" in node_data:
        parts.append(f"Sector: {node_data['sector']}")
    if "market_cap" in node_data:
        market_cap = node_data["market_cap"]
        if market_cap > 1000:
            parts.append(f"Market Cap: ${market_cap/1000:.2f}B")
        else:
            parts.append(f"Market Cap: ${market_cap:.2f}M")
    
    return "<br>".join(parts)

