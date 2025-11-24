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
            # If no network is loaded, show empty legend
            if not network_state or network_state.get("node_count", 0) == 0:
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
        # Try to get node attributes
        node_attributes = None
        if app_state and "node_attributes" in app_state:
            attr_data = app_state.get("node_attributes")
            if isinstance(attr_data, dict):
                node_attributes = pd.DataFrame(attr_data)
            elif isinstance(attr_data, pd.DataFrame):
                node_attributes = attr_data
        
        if node_attributes is None or node_attributes.empty:
            return None
        
        # For sector/industry, extract unique values and assign colors
        if encoding_mode in ['sector', 'industry']:
            if encoding_mode not in node_attributes.columns:
                return None
            
            unique_values = node_attributes[encoding_mode].dropna().unique()
            
            # Use a colorblind-friendly palette
            colors = [
                '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
                '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf',
                '#aec7e8', '#ffbb78', '#98df8a', '#ff9896', '#c5b0d5',
            ]
            
            color_map = {}
            for i, val in enumerate(sorted(unique_values)):
                color_map[str(val)] = colors[i % len(colors)]
            
            return color_map
        
        # For community, would need to extract from network
        # This is more complex and may require accessing the graph
        elif encoding_mode == 'community':
            # Placeholder - would need to implement community color extraction
            logger.debug("Community color map not yet implemented")
            return None
        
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
        # Centrality values would typically be computed on-the-fly or stored
        # For now, use reasonable default ranges
        
        default_ranges = {
            'degree': (0.0, 1.0),
            'betweenness': (0.0, 0.5),
            'eigenvector': (0.0, 1.0),
        }
        
        return default_ranges.get(centrality_type)
        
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
        # Try to extract from node attributes
        node_attributes = None
        if app_state and "node_attributes" in app_state:
            attr_data = app_state.get("node_attributes")
            if isinstance(attr_data, dict):
                node_attributes = pd.DataFrame(attr_data)
            elif isinstance(attr_data, pd.DataFrame):
                node_attributes = attr_data
        
        if node_attributes is None or node_attributes.empty:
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

