"""Filter and control panel callbacks for network filtering and visual encoding.

This module provides callbacks for handling network filtering (threshold, top-k,
MST, PMFG), visual encoding changes (node color, size, edge color), sector
filtering, and control panel interactions.
"""

from typing import List, Dict, Any, Optional, Tuple
from dash import Input, Output, State, callback_context, no_update
from dash.exceptions import PreventUpdate
import pandas as pd
import networkx as nx

from src.visualization.callbacks import register_callback
from src.visualization.network_view import (
    graph_to_cytoscape_elements,
    apply_visual_encoding,
    generate_stylesheet,
    compute_layout,
)
from src.analytics.network import correlation_to_graph, filter_top_k_per_node
from src.analytics.backbone import extract_mst, extract_pmfg
from src.analytics.community import detect_communities_leiden
from src.utils.logger import get_logger

# Import to access global state from time_callbacks
from src.visualization import time_callbacks

logger = get_logger(name="visualization.filter_callbacks")


def _build_color_map(G: nx.Graph, color_mode: str) -> Dict[str, str]:
    """Build color map for categorical node color encodings.
    
    Args:
        G: NetworkX graph with node attributes
        color_mode: 'sector', 'industry', or 'community'
        
    Returns:
        Dictionary mapping category values to hex colors
    """
    # Colorblind-friendly palette (Wong 2011 + extended)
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
    
    # Extract unique values for the color mode
    unique_values = set()
    for node_id, node_data in G.nodes(data=True):
        if color_mode in node_data and node_data[color_mode] is not None:
            unique_values.add(str(node_data[color_mode]))
    
    # Create color mapping
    color_map = {}
    sorted_values = sorted(unique_values)
    for i, value in enumerate(sorted_values):
        color_map[value] = colors[i % len(colors)]
    
    logger.debug(f"Built color map for {color_mode}: {len(color_map)} categories")
    return color_map


def _apply_community_detection(G: nx.Graph) -> None:
    """Apply community detection to graph and store results in node attributes.
    
    Uses Leiden algorithm to detect communities. Falls back gracefully if
    the required libraries are not installed.
    
    Args:
        G: NetworkX graph (modified in-place to add 'community' attribute)
    """
    if G is None or G.number_of_nodes() == 0:
        logger.debug("Empty graph, skipping community detection")
        return
    
    if G.number_of_edges() == 0:
        logger.debug("Graph has no edges, assigning each node to its own community")
        for i, node in enumerate(G.nodes()):
            G.nodes[node]['community'] = str(i)
        return
    
    try:
        # Detect communities using Leiden algorithm with correlation weights
        logger.debug(f"Detecting communities on graph with {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
        communities = detect_communities_leiden(
            G, 
            resolution=1.0,
            weight_attribute='correlation',  # Use correlation as edge weight
            seed=42  # For reproducibility
        )
        
        # Assign community IDs to nodes
        for node, comm_id in communities.items():
            G.nodes[node]['community'] = str(comm_id)
        
        n_communities = len(set(communities.values()))
        logger.info(f"Detected {n_communities} communities")
        
    except ImportError as e:
        logger.warning(f"Community detection libraries not available: {e}")
        logger.warning("Install with: pip install leidenalg python-igraph")
        # Assign all nodes to community 0 as fallback
        for node in G.nodes():
            G.nodes[node]['community'] = "0"
    except Exception as e:
        logger.error(f"Error during community detection: {e}")
        # Assign all nodes to community 0 as fallback
        for node in G.nodes():
            G.nodes[node]['community'] = "0"


def register_filter_callbacks(app) -> None:
    """Register all filter and control panel callbacks.
    
    Args:
        app: Dash application instance
    """
    # Show/hide controls based on filter method
    @app.callback(
        [
            Output("threshold-controls", "style"),
            Output("top-k-controls", "style"),
            Output("backbone-controls", "style"),
        ],
        Input("filter-method", "value"),
        prevent_initial_call=True,
    )
    def update_filter_controls(filter_method: str):
        """Show/hide filter controls based on selected method.
        
        Args:
            filter_method: Selected filter method ('threshold', 'top_k', 'mst', 'pmfg')
            
        Returns:
            Tuple of style dictionaries for each control section
        """
        if filter_method == "threshold":
            return {"display": "block"}, {"display": "none"}, {"display": "none"}
        elif filter_method == "top_k":
            return {"display": "none"}, {"display": "block"}, {"display": "none"}
        elif filter_method in ["mst", "pmfg"]:
            return {"display": "none"}, {"display": "none"}, {"display": "block"}
        else:
            return {"display": "none"}, {"display": "none"}, {"display": "none"}
    
    # Update network based on filter parameters
    @app.callback(
        [
            Output("cytoscape-network", "elements"),
            Output("cytoscape-network", "stylesheet"),
            Output("network-state", "data"),
        ],
        [
            Input("filter-method", "value"),
            Input("correlation-threshold", "value"),
            Input("top-k-slider", "value"),
            Input("backbone-overlay", "value"),
            Input("sector-filter", "value"),
        ],
        [
            State("app-state", "data"),
            State("network-state", "data"),
            State("current-timestamp", "data"),
            State("node-color-selector", "value"),
            State("node-size-selector", "value"),
            State("edge-color-selector", "value"),
        ],
        prevent_initial_call=True,
    )
    def update_network_filtering(
        filter_method: str,
        threshold: float,
        top_k: int,
        backbone_overlay: List[str],
        sector_filter: Optional[List[str]],
        app_state: Dict[str, Any],
        network_state: Dict[str, Any],
        current_timestamp: Optional[str],
        node_color: str,
        node_size: str,
        edge_color: str,
    ):
        """Update network based on filter parameters.
        
        Args:
            filter_method: Filter method ('threshold', 'top_k', 'mst', 'pmfg')
            threshold: Correlation threshold value
            top_k: Top-k edges per node
            backbone_overlay: List of backbone overlays ('mst', 'pmfg')
            sector_filter: List of selected sectors to filter
            app_state: Application state dictionary
            network_state: Network state dictionary
            current_timestamp: Current timestamp string
            node_color: Node color encoding mode
            node_size: Node size encoding mode
            edge_color: Edge color encoding mode
            
        Returns:
            Tuple of (elements, stylesheet, updated_network_state)
        """
        ctx = callback_context
        if not ctx.triggered:
            raise PreventUpdate
        
        # Get correlation matrix from network_state, app_state, or global state
        corr_matrix = None
        timestamp_str = current_timestamp  # Don't overwrite the passed timestamp
        
        # Try network_state first
        if network_state and "correlation_matrix" in network_state:
            corr_data = network_state.get("correlation_matrix")
            if network_state.get("timestamp"):
                timestamp_str = network_state.get("timestamp")
            if isinstance(corr_data, pd.DataFrame):
                corr_matrix = corr_data
            elif isinstance(corr_data, dict):
                try:
                    corr_matrix = pd.DataFrame(corr_data)
                except Exception as e:
                    logger.warning(f"Could not parse correlation matrix: {e}")
        
        # Try app_state if not in network_state
        if corr_matrix is None and app_state and "correlation_matrix" in app_state:
            corr_data = app_state.get("correlation_matrix")
            if isinstance(corr_data, pd.DataFrame):
                corr_matrix = corr_data
            elif isinstance(corr_data, dict):
                try:
                    corr_matrix = pd.DataFrame(corr_data)
                except Exception as e:
                    logger.warning(f"Could not parse correlation matrix: {e}")
        
        # Fall back to global state from time_callbacks
        if corr_matrix is None:
            if hasattr(time_callbacks, '_correlation_matrices') and time_callbacks._correlation_matrices:
                # Get the current timestamp from time_callbacks
                if hasattr(time_callbacks, '_available_timestamps') and time_callbacks._available_timestamps:
                    if hasattr(time_callbacks, '_current_timestamp_index'):
                        idx = time_callbacks._current_timestamp_index
                        if 0 <= idx < len(time_callbacks._available_timestamps):
                            timestamp = time_callbacks._available_timestamps[idx]
                            corr_matrix = time_callbacks._correlation_matrices.get(timestamp)
                            timestamp_str = timestamp.isoformat()
                            logger.info(f"Retrieved correlation matrix from global state for timestamp {timestamp}")
        
        if corr_matrix is None or corr_matrix.empty:
            logger.warning("No correlation matrix available")
            return [], [], {}
        
        # Get node attributes from network_state, app_state, or global state
        node_attributes = None
        
        # Try network_state first
        if network_state and "node_attributes" in network_state:
            attr_data = network_state.get("node_attributes")
            if isinstance(attr_data, pd.DataFrame):
                node_attributes = attr_data
            elif isinstance(attr_data, dict):
                try:
                    node_attributes = pd.DataFrame(attr_data)
                except Exception as e:
                    logger.warning(f"Could not parse node attributes from network_state: {e}")
        
        # Try app_state if not in network_state
        if node_attributes is None and app_state and "node_attributes" in app_state:
            attr_data = app_state.get("node_attributes")
            if isinstance(attr_data, pd.DataFrame):
                node_attributes = attr_data
            elif isinstance(attr_data, dict):
                try:
                    node_attributes = pd.DataFrame(attr_data)
                except Exception as e:
                    logger.warning(f"Could not parse node attributes from app_state: {e}")
        
        # Fall back to global state from time_callbacks
        if node_attributes is None:
            if hasattr(time_callbacks, '_node_attributes') and time_callbacks._node_attributes is not None:
                node_attributes = time_callbacks._node_attributes
                logger.info("Retrieved node attributes from global state")
        
        # Build filter parameters
        filter_params = {}
        if filter_method == "threshold":
            filter_params["threshold"] = threshold
        elif filter_method == "top_k":
            filter_params["top_k"] = top_k
        
        # Determine threshold for base graph construction
        # For MST/PMFG, we need the full graph (threshold=None)
        # For threshold method, use specified threshold
        # For top-k, start with full graph then filter
        if filter_method in ["mst", "pmfg", "top_k"]:
            base_threshold = None  # Get full graph
        else:
            base_threshold = filter_params.get("threshold", 0.5)
        
        # Construct base network
        try:
            logger.info(f"Building network with filter_method={filter_method}, base_threshold={base_threshold}")
            G = correlation_to_graph(
                corr_matrix,
                threshold=base_threshold,
                node_attributes=node_attributes,
            )
            logger.info(f"Base graph created: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
            
            # Apply top-k filtering if needed
            if filter_method == "top_k":
                if top_k is None or top_k < 1:
                    logger.warning(f"Invalid top_k value: {top_k}, using default k=3")
                    top_k = 3
                logger.info(f"Applying top-k filtering (k={top_k})")
                G = filter_top_k_per_node(G, k=top_k, weight_attribute="correlation", ascending=False)
                logger.info(f"After top-k: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
            
            # Apply backbone extraction if needed
            if filter_method == "mst":
                logger.info("Extracting MST...")
                G = extract_mst(G, weight_attribute="weight")  # Use 'weight' which has distance transform
                logger.info(f"After MST: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
            elif filter_method == "pmfg":
                logger.info("Extracting PMFG...")
                G = extract_pmfg(G, weight_attribute="weight")  # Use 'weight' which has distance transform
                logger.info(f"After PMFG: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
            
            # Apply backbone overlays if requested
            if backbone_overlay:
                base_G = G.copy()
                overlay_edges = set()
                
                if "mst" in backbone_overlay:
                    try:
                        mst_G = extract_mst(base_G, weight_attribute="weight")
                        overlay_edges.update(mst_G.edges())
                    except Exception as e:
                        logger.warning(f"Could not extract MST overlay: {e}")
                
                if "pmfg" in backbone_overlay:
                    try:
                        pmfg_G = extract_pmfg(base_G, weight_attribute="weight")
                        overlay_edges.update(pmfg_G.edges())
                    except Exception as e:
                        logger.warning(f"Could not extract PMFG overlay: {e}")
                
                # Mark overlay edges
                for u, v in G.edges():
                    if (u, v) in overlay_edges or (v, u) in overlay_edges:
                        G[u][v]["is_backbone"] = True
                    else:
                        G[u][v]["is_backbone"] = False
            
            # Apply sector filter if specified
            if sector_filter and node_attributes is not None:
                logger.info(f"Applying sector filter: {sector_filter}")
                
                # Get sectors for nodes - handle different DataFrame formats
                if "sector" in node_attributes.columns:
                    # Check if index contains the node IDs
                    if node_attributes.index.name == 'symbol' or 'symbol' not in node_attributes.columns:
                        # Index is the symbol column
                        filtered_nodes = node_attributes[
                            node_attributes["sector"].isin(sector_filter)
                        ].index.tolist()
                    else:
                        # Symbol is a regular column
                        filtered_nodes = node_attributes[
                            node_attributes["sector"].isin(sector_filter)
                        ]["symbol"].tolist()
                    
                    logger.info(f"Filtered to {len(filtered_nodes)} nodes in sectors: {sector_filter}")
                    
                    # Filter graph to only include nodes in selected sectors
                    nodes_to_remove = [n for n in G.nodes() if n not in filtered_nodes]
                    G.remove_nodes_from(nodes_to_remove)
                    
                    logger.info(f"After sector filter: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
            
            # Detect communities and add to node attributes
            _apply_community_detection(G)
            
            # Apply visual encoding
            encoding_params = {
                "node_color": node_color,
                "node_size": node_size,
                "edge_color": edge_color,
            }
            
            # Convert to Cytoscape elements
            elements = graph_to_cytoscape_elements(G, encoding_params)
            elements = apply_visual_encoding(elements, encoding_params, G)
            
            # Build color map for categorical encodings
            color_map = None
            if node_color in ["sector", "industry", "community"]:
                color_map = _build_color_map(G, node_color)
            
            # Generate stylesheet
            stylesheet = generate_stylesheet(encoding_params, color_map)
            
            # Update network state
            updated_state = {
                "correlation_matrix": corr_matrix.to_dict() if isinstance(corr_matrix, pd.DataFrame) else corr_matrix,
                "node_attributes": node_attributes.to_dict() if isinstance(node_attributes, pd.DataFrame) else {},
                "filter_method": filter_method,
                "filter_params": filter_params,
                "node_count": G.number_of_nodes(),
                "edge_count": G.number_of_edges(),
                "timestamp": timestamp_str,
                "color_map": color_map,  # Store color map for legend
            }
            
            logger.info(
                f"Updated network: {G.number_of_nodes()} nodes, "
                f"{G.number_of_edges()} edges (method: {filter_method})"
            )
            
            return elements, stylesheet, updated_state
            
        except Exception as e:
            logger.error(f"Error updating network filtering: {e}", exc_info=True)
            return [], [], {}
    
    # Update visual encoding only (without rebuilding network)
    @app.callback(
        [
            Output("cytoscape-network", "elements", allow_duplicate=True),
            Output("cytoscape-network", "stylesheet", allow_duplicate=True),
        ],
        [
            Input("node-color-selector", "value"),
            Input("node-size-selector", "value"),
            Input("edge-color-selector", "value"),
        ],
        [
            State("cytoscape-network", "elements"),
            State("network-state", "data"),
        ],
        prevent_initial_call=True,
    )
    def update_visual_encoding(
        node_color: str,
        node_size: str,
        edge_color: str,
        current_elements: List[Dict[str, Any]],
        network_state: Dict[str, Any],
    ):
        """Update visual encoding without rebuilding network.
        
        Args:
            node_color: Node color encoding mode
            node_size: Node size encoding mode
            edge_color: Edge color encoding mode
            current_elements: Current Cytoscape elements
            network_state: Network state dictionary
            
        Returns:
            Tuple of (updated_elements, updated_stylesheet)
        """
        if not current_elements:
            raise PreventUpdate
        
        # Reconstruct graph from elements to get full data
        # First add all nodes, then edges
        G = nx.Graph()
        for element in current_elements:
            data = element.get("data", {})
            if "source" not in data:
                # Node - add first
                node_attrs = {k: v for k, v in data.items() if k != "id"}
                G.add_node(data["id"], **node_attrs)
        
        # Then add edges
        for element in current_elements:
            data = element.get("data", {})
            if "source" in data:
                # Edge
                edge_attrs = {k: v for k, v in data.items() if k not in ["id", "source", "target"]}
                if data["source"] in G and data["target"] in G:
                    G.add_edge(data["source"], data["target"], **edge_attrs)
        
        # Apply new visual encoding
        encoding_params = {
            "node_color": node_color,
            "node_size": node_size,
            "edge_color": edge_color,
        }
        
        # Rebuild elements with new encoding
        elements = graph_to_cytoscape_elements(G, encoding_params)
        elements = apply_visual_encoding(elements, encoding_params, G)
        
        # Build color map for categorical encodings
        color_map = None
        if node_color in ["sector", "industry", "community"]:
            color_map = _build_color_map(G, node_color)
        
        # Generate new stylesheet
        stylesheet = generate_stylesheet(encoding_params, color_map)
        
        logger.debug(f"Updated visual encoding: color={node_color}, size={node_size}, edge={edge_color}")
        
        return elements, stylesheet
    
    # Update sector filter options from data
    @app.callback(
        Output("sector-filter", "options"),
        Input("app-state", "data"),
        prevent_initial_call=False,  # Allow initial call to populate options
    )
    def update_sector_options(app_state: Dict[str, Any]):
        """Update sector filter dropdown options from app state.
        
        Args:
            app_state: Application state dictionary
            
        Returns:
            List of sector options for dropdown
        """
        if not app_state:
            return []
        
        # Get node attributes
        node_attributes = None
        if "node_attributes" in app_state:
            attr_data = app_state.get("node_attributes")
            if isinstance(attr_data, pd.DataFrame):
                node_attributes = attr_data
            elif isinstance(attr_data, dict):
                try:
                    node_attributes = pd.DataFrame(attr_data)
                except Exception:
                    pass
        
        if node_attributes is None or "sector" not in node_attributes.columns:
            logger.debug("No node_attributes or sector column found")
            return []
        
        # Get unique sectors
        sectors = node_attributes["sector"].dropna().unique().tolist()
        sectors = sorted([s for s in sectors if s])  # Remove empty strings
        
        logger.info(f"Found {len(sectors)} unique sectors: {sectors}")
        
        return [{"label": sector, "value": sector} for sector in sectors]
    
    # Reset all controls to defaults
    @app.callback(
        [
            Output("filter-method", "value", allow_duplicate=True),
            Output("correlation-threshold", "value", allow_duplicate=True),
            Output("top-k-slider", "value", allow_duplicate=True),
            Output("backbone-overlay", "value", allow_duplicate=True),
            Output("node-color-selector", "value", allow_duplicate=True),
            Output("node-size-selector", "value", allow_duplicate=True),
            Output("edge-color-selector", "value", allow_duplicate=True),
            Output("sector-filter", "value", allow_duplicate=True),
        ],
        Input("reset-button", "n_clicks"),
        [
            State("app-state", "data"),
        ],
        prevent_initial_call=True,
    )
    def reset_controls(
        reset_clicks: Optional[int],
        app_state: Dict[str, Any],
    ):
        """Reset all controls to default values.
        
        Args:
            reset_clicks: Number of times reset button was clicked
            app_state: Application state dictionary
            
        Returns:
            Tuple of default values for all controls
        """
        if reset_clicks is None or reset_clicks == 0:
            raise PreventUpdate
        
        # Get defaults from app_state if available, otherwise use hardcoded defaults
        default_filter = "threshold"
        default_threshold = 0.3
        default_top_k = 5
        default_node_color = "community"
        default_node_size = "market_cap"
        default_edge_color = "correlation_sign"
        default_backbone = []
        default_sector = None
        
        # Try to get defaults from app_state if config is stored there
        if app_state and "config" in app_state:
            config = app_state.get("config")
            if isinstance(config, dict):
                default_filter = config.get("network", {}).get("default_filter", default_filter)
                default_threshold = config.get("network", {}).get("threshold", {}).get("default", default_threshold)
                default_top_k = config.get("network", {}).get("top_k", {}).get("default", default_top_k)
                default_node_color = config.get("visualization", {}).get("node_color", default_node_color)
                default_node_size = config.get("visualization", {}).get("node_size", default_node_size)
                default_edge_color = config.get("visualization", {}).get("edge_color", default_edge_color)
        
        logger.info("Reset all controls to defaults")
        
        return (
            default_filter,
            default_threshold,
            default_top_k,
            default_backbone,
            default_node_color,
            default_node_size,
            default_edge_color,
            default_sector,
        )
    
    logger.info("Registered filter and control panel callbacks")

