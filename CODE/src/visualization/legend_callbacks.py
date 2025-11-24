"""Callbacks for legend panel updates.

This module provides callbacks for dynamically updating the legend panel
based on current visual encoding settings and network state.
"""

from typing import Dict, Any, Optional
from dash import Input, Output, State
import pandas as pd

from src.visualization.legend_panel import create_legend_panel, create_empty_legend
from src.utils.logger import get_logger


logger = get_logger(name="visualization.legend_callbacks")


def register_legend_callbacks(app) -> None:
    """Register all legend-related callbacks.
    
    Args:
        app: Dash application instance
    """
    logger.info("Registered legend panel callbacks")
    
    @app.callback(
        Output("legend-content", "children"),
        [
            Input("node-color-selector", "value"),
            Input("node-size-selector", "value"),
            Input("edge-color-selector", "value"),
            Input("network-state", "data"),
            Input("app-state", "data"),
        ],
        prevent_initial_call=False,  # Allow initial call to populate legend
    )
    def update_legend(
        node_color: str,
        node_size: str,
        edge_color: str,
        network_state: Optional[Dict[str, Any]],
        app_state: Optional[Dict[str, Any]],
    ):
        """Update legend based on current visual encoding and network state.
        
        Args:
            node_color: Current node color encoding mode
            node_size: Current node size encoding mode
            edge_color: Current edge color encoding mode
            network_state: Current network state (contains node/edge data)
            app_state: Application state (contains node attributes)
            
        Returns:
            Updated legend content
        """
        try:
            # Log for debugging
            logger.debug(f"Legend update: network_state keys = {network_state.keys() if network_state else 'None'}")
            logger.debug(f"Legend update: node_count = {network_state.get('node_count', 0) if network_state else 0}")
            
            # If no network is loaded, show empty legend
            # Check both network_state and app_state for node information
            has_network = False
            if network_state and network_state.get("node_count", 0) > 0:
                has_network = True
            elif app_state and app_state.get("node_attributes"):
                has_network = True
            
            if not has_network:
                logger.debug("No network detected, showing empty legend")
                return create_empty_legend()
            
            # Extract color map and ranges from network state or app state
            color_map = None
            centrality_range = None
            size_range = None
            
            # Try to build color map for categorical encodings
            if node_color in ['sector', 'industry', 'community']:
                color_map = _extract_color_map(node_color, network_state, app_state)
            
            # Try to get centrality range for continuous color encodings
            elif node_color in ['degree', 'betweenness', 'eigenvector']:
                centrality_range = _extract_centrality_range(node_color, network_state, app_state)
            
            # Try to get size range
            if node_size != 'constant':
                size_range = _extract_size_range(node_size, network_state, app_state)
            
            # Create legend
            legend = create_legend_panel(
                node_color_mode=node_color,
                node_size_mode=node_size,
                edge_color_mode=edge_color,
                color_map=color_map,
                centrality_range=centrality_range,
                size_range=size_range,
            )
            
            return legend
            
        except Exception as e:
            logger.error(f"Error updating legend: {e}")
            return create_empty_legend()


def _extract_color_map(
    encoding_mode: str,
    network_state: Optional[Dict[str, Any]],
    app_state: Optional[Dict[str, Any]],
) -> Optional[Dict[str, str]]:
    """Extract color mapping from state for categorical encodings.
    
    Args:
        encoding_mode: 'sector', 'industry', or 'community'
        network_state: Current network state
        app_state: Application state
        
    Returns:
        Dictionary mapping categories to colors, or None
    """
    try:
        # Try to get node attributes from app_state or network_state
        node_attributes = None
        
        # Try app_state first
        if app_state and "node_attributes" in app_state:
            attr_data = app_state.get("node_attributes")
            if isinstance(attr_data, dict):
                node_attributes = pd.DataFrame(attr_data)
            elif isinstance(attr_data, pd.DataFrame):
                node_attributes = attr_data
        
        # If not in app_state, try network_state
        if node_attributes is None and network_state and "node_attributes" in network_state:
            attr_data = network_state.get("node_attributes")
            if isinstance(attr_data, dict):
                node_attributes = pd.DataFrame(attr_data)
            elif isinstance(attr_data, pd.DataFrame):
                node_attributes = attr_data
        
        if node_attributes is None or node_attributes.empty:
            logger.debug(f"No node attributes found for {encoding_mode}")
            return None
        
        # For sector/industry, extract unique values and assign colors
        if encoding_mode in ['sector', 'industry']:
            if encoding_mode not in node_attributes.columns:
                return None
            
            unique_values = node_attributes[encoding_mode].dropna().unique()
            
            # Use same colorblind-friendly palette as filter_callbacks (Wong 2011 + extended)
            colors = [
                '#E69F00',  # Orange
                '#56B4E9',  # Sky Blue
                '#009E73',  # Bluish Green
                '#F0E442',  # Yellow
                '#0072B2',  # Blue
                '#D55E00',  # Vermillion
                '#CC79A7',  # Reddish Purple
                '#999999',  # Gray
                '#661100',  # Dark Red
                '#6699CC',  # Light Blue
                '#882255',  # Purple
                '#44AA99',  # Teal
                '#DDCC77',  # Sand
                '#AA4499',  # Pink
                '#117733',  # Green
            ]
            
            color_map = {}
            for i, val in enumerate(sorted(unique_values)):
                color_map[str(val)] = colors[i % len(colors)]
            
            return color_map
        
        # For community, extract from stored color_map in network_state
        elif encoding_mode == 'community':
            # The color_map is pre-computed and stored in network_state by filter_callbacks
            if network_state and "color_map" in network_state:
                stored_color_map = network_state.get("color_map")
                if stored_color_map:
                    logger.debug(f"Using stored community color map with {len(stored_color_map)} communities")
                    return stored_color_map
            
            # Fallback: show placeholder legend
            logger.debug("No stored color map found, using placeholder")
            return {
                "Community 0": colors[0],
                "Community 1": colors[1],
                "Community 2": colors[2],
                "Community ...": colors[3],
            }
        
        return None
        
    except Exception as e:
        logger.warning(f"Could not extract color map: {e}")
        return None


def _extract_centrality_range(
    centrality_type: str,
    network_state: Optional[Dict[str, Any]],
    app_state: Optional[Dict[str, Any]],
) -> Optional[tuple]:
    """Extract centrality value range from state.
    
    Args:
        centrality_type: 'degree', 'betweenness', or 'eigenvector'
        network_state: Current network state
        app_state: Application state
        
    Returns:
        (min, max) tuple for centrality values, or None
    """
    try:
        # Try to compute centrality from correlation matrix
        if not network_state:
            logger.debug("No network_state available for centrality computation")
            return None
        
        # Get correlation matrix
        corr_dict = network_state.get("correlation_matrix")
        if not corr_dict:
            logger.debug("No correlation matrix in network_state")
            return None
        
        # Get node attributes
        node_attr_dict = network_state.get("node_attributes")
        if not node_attr_dict:
            logger.debug("No node attributes in network_state")
            return None
        
        # Reconstruct graph to compute centrality
        import pandas as pd
        import networkx as nx
        from src.analytics.network import correlation_to_graph
        
        corr_matrix = pd.DataFrame(corr_dict)
        node_attributes = pd.DataFrame(node_attr_dict)
        
        # Build graph with reasonable threshold (0.3) to compute centrality
        G = correlation_to_graph(
            corr_matrix,
            threshold=0.3,
            node_attributes=node_attributes,
        )
        
        if G is None or G.number_of_nodes() == 0:
            logger.debug("Empty graph after reconstruction")
            return None
        
        # Compute centrality
        centrality_values = {}
        if centrality_type == 'degree':
            centrality_values = dict(nx.degree_centrality(G))
        elif centrality_type == 'betweenness':
            centrality_values = dict(nx.betweenness_centrality(G))
        elif centrality_type == 'eigenvector':
            try:
                centrality_values = dict(nx.eigenvector_centrality(G, max_iter=100))
            except:
                logger.debug("Could not compute eigenvector centrality")
                return None
        
        if not centrality_values:
            logger.debug(f"No centrality values computed for {centrality_type}")
            return None
        
        values = list(centrality_values.values())
        min_val = min(values)
        max_val = max(values)
        
        logger.debug(f"Computed {centrality_type} range: ({min_val:.4f}, {max_val:.4f})")
        return (min_val, max_val)
        
    except Exception as e:
        logger.warning(f"Could not extract centrality range: {e}")
        return None


def _extract_size_range(
    size_mode: str,
    network_state: Optional[Dict[str, Any]],
    app_state: Optional[Dict[str, Any]],
) -> Optional[tuple]:
    """Extract size attribute range from state.
    
    Args:
        size_mode: 'market_cap', 'degree', 'betweenness', or 'eigenvector'
        network_state: Current network state
        app_state: Application state
        
    Returns:
        (min, max) tuple for size attribute, or None
    """
    try:
        # Try to extract from node attributes in app_state or network_state
        node_attributes = None
        
        # Try app_state first
        if app_state and "node_attributes" in app_state:
            attr_data = app_state.get("node_attributes")
            if isinstance(attr_data, dict):
                node_attributes = pd.DataFrame(attr_data)
            elif isinstance(attr_data, pd.DataFrame):
                node_attributes = attr_data
        
        # If not in app_state, try network_state
        if node_attributes is None and network_state and "node_attributes" in network_state:
            attr_data = network_state.get("node_attributes")
            if isinstance(attr_data, dict):
                node_attributes = pd.DataFrame(attr_data)
            elif isinstance(attr_data, pd.DataFrame):
                node_attributes = attr_data
        
        if node_attributes is None or node_attributes.empty:
            logger.debug(f"No node attributes found for size mode {size_mode}")
            return None
        
        # Extract range based on size mode
        if size_mode == 'market_cap' and 'market_cap' in node_attributes.columns:
            values = node_attributes['market_cap'].dropna()
            if len(values) > 0:
                return (float(values.min()), float(values.max()))
        
        # For centrality-based sizes, use default ranges
        default_ranges = {
            'degree': (0.0, 1.0),
            'betweenness': (0.0, 0.5),
            'eigenvector': (0.0, 1.0),
        }
        
        return default_ranges.get(size_mode)
        
    except Exception as e:
        logger.warning(f"Could not extract size range: {e}")
        return None

