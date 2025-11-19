"""Network visualization utilities for Cytoscape.

This module provides functions to convert NetworkX graphs to Cytoscape format,
apply visual encodings, manage layouts, and handle interactions.
"""

from typing import Dict, Any, List, Optional, Tuple
import networkx as nx
import numpy as np
import warnings

from src.utils.logger import get_logger


logger = get_logger(name="visualization.network_view")


def graph_to_cytoscape_elements(
    G: nx.Graph,
    visual_encoding: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Convert NetworkX graph to Cytoscape elements format.
    
    Args:
        G: NetworkX graph with node and edge attributes
        visual_encoding: Optional dict with encoding parameters
            - node_color: 'sector', 'industry', 'community', 'centrality'
            - node_size: 'market_cap', 'degree', 'betweenness', 'eigenvector', 'constant'
            - edge_color: 'correlation_sign', 'correlation_strength'
            - edge_width_scale: float for scaling edge widths
    
    Returns:
        List of Cytoscape elements (nodes and edges)
        Format: [{"data": {...}, "classes": "..."}, ...]
        
    Raises:
        ValueError: If graph is empty or has no nodes
        UserWarning: If graph has >1000 nodes (performance warning)
    """
    if G is None or G.number_of_nodes() == 0:
        raise ValueError("Graph must have at least one node")
    
    # Performance warning for large graphs
    n_nodes = G.number_of_nodes()
    if n_nodes > 1000:
        warnings.warn(
            f"Graph has {n_nodes} nodes. Rendering may be slow. "
            "Consider filtering the graph first.",
            UserWarning
        )
    
    elements = []
    visual_encoding = visual_encoding or {}
    
    # Extract encoding parameters
    node_color_mode = visual_encoding.get("node_color", "community")
    node_size_mode = visual_encoding.get("node_size", "market_cap")
    edge_color_mode = visual_encoding.get("edge_color", "correlation_sign")
    edge_width_scale = visual_encoding.get("edge_width_scale", 5.0)
    
    # Add nodes
    for node_id, node_data in G.nodes(data=True):
        # Base node data
        node_element = {
            "data": {
                "id": str(node_id),
                "label": str(node_id),
            }
        }
        
        # Add node attributes to data
        for key, value in node_data.items():
            if value is not None:
                # Convert numpy types to Python types for JSON serialization
                if isinstance(value, (np.integer, np.floating)):
                    node_element["data"][key] = float(value) if isinstance(value, np.floating) else int(value)
                elif isinstance(value, (list, tuple)) and len(value) > 0:
                    # Handle lists (e.g., community assignments)
                    node_element["data"][key] = value[0] if len(value) == 1 else value
                else:
                    node_element["data"][key] = value
        
        # Add visual encoding classes
        classes = []
        if node_color_mode in node_data:
            classes.append(f"color-{node_color_mode}")
        if node_size_mode in node_data:
            classes.append(f"size-{node_size_mode}")
        
        if classes:
            node_element["classes"] = " ".join(classes)
        
        elements.append(node_element)
    
    # Add edges
    for source, target, edge_data in G.edges(data=True):
        # Base edge data
        edge_element = {
            "data": {
                "id": f"{source}-{target}",
                "source": str(source),
                "target": str(target),
            }
        }
        
        # Add edge attributes to data
        for key, value in edge_data.items():
            if value is not None:
                # Convert numpy types to Python types
                if isinstance(value, (np.integer, np.floating)):
                    edge_element["data"][key] = float(value) if isinstance(value, np.floating) else int(value)
                else:
                    edge_element["data"][key] = value
        
        # Add visual encoding classes
        classes = []
        if edge_color_mode == "correlation_sign" and "correlation" in edge_data:
            corr = edge_data["correlation"]
            classes.append("edge-positive" if corr >= 0 else "edge-negative")
        elif edge_color_mode == "correlation_strength":
            classes.append("edge-strength")
        
        if classes:
            edge_element["classes"] = " ".join(classes)
        
        elements.append(edge_element)
    
    logger.debug(f"Converted graph with {n_nodes} nodes and {G.number_of_edges()} edges to Cytoscape format")
    
    return elements


def apply_visual_encoding(
    elements: List[Dict[str, Any]],
    encoding_params: Dict[str, Any],
    G: Optional[nx.Graph] = None,
) -> List[Dict[str, Any]]:
    """Apply visual encoding to Cytoscape elements.
    
    This function updates element data with computed visual properties
    based on encoding parameters. The actual styling is done via stylesheet.
    
    Args:
        elements: List of Cytoscape elements
        encoding_params: Dict with encoding parameters:
            - node_color: 'sector', 'industry', 'community', 'centrality'
            - node_size: 'market_cap', 'degree', 'betweenness', 'eigenvector', 'constant'
            - edge_color: 'correlation_sign', 'correlation_strength'
            - node_size_range: [min, max] in pixels
            - edge_width_scale: float for scaling edge widths
        G: Optional NetworkX graph (used for computing centrality if needed)
    
    Returns:
        Updated list of elements with visual encoding data
    """
    node_color_mode = encoding_params.get("node_color", "community")
    node_size_mode = encoding_params.get("node_size", "market_cap")
    edge_color_mode = encoding_params.get("edge_color", "correlation_sign")
    node_size_range = encoding_params.get("node_size_range", [10, 50])
    edge_width_scale = encoding_params.get("edge_width_scale", 5.0)
    
    # Separate nodes and edges
    nodes = [e for e in elements if "source" not in e.get("data", {})]
    edges = [e for e in elements if "source" in e.get("data", {})]
    
    # Compute node sizes if needed
    if node_size_mode != "constant" and G is not None:
        size_values = _compute_node_sizes(G, node_size_mode, nodes)
        if size_values:
            min_size, max_size = min(size_values.values()), max(size_values.values())
            size_range = max_size - min_size if max_size > min_size else 1
            
            for node in nodes:
                node_id = node["data"]["id"]
                if node_id in size_values:
                    # Normalize to [0, 1] then scale to node_size_range
                    normalized = (size_values[node_id] - min_size) / size_range
                    size = node_size_range[0] + normalized * (node_size_range[1] - node_size_range[0])
                    node["data"]["size"] = size
    
    # Compute edge widths
    for edge in edges:
        edge_data = edge.get("data", {})
        if "correlation" in edge_data:
            corr_abs = abs(edge_data["correlation"])
            edge["data"]["width"] = corr_abs * edge_width_scale
    
    return elements


def _compute_node_sizes(
    G: nx.Graph,
    size_mode: str,
    node_elements: List[Dict[str, Any]],
) -> Dict[str, float]:
    """Compute node sizes based on encoding mode.
    
    Args:
        G: NetworkX graph
        size_mode: 'market_cap', 'degree', 'betweenness', 'eigenvector', 'constant'
        node_elements: List of node elements (for accessing attributes)
    
    Returns:
        Dict mapping node_id to size value
    """
    size_values = {}
    
    if size_mode == "constant":
        return {}
    
    elif size_mode == "degree":
        # Use node degree
        for node_id in G.nodes():
            size_values[str(node_id)] = float(G.degree(node_id))
    
    elif size_mode == "market_cap":
        # Use market cap from node attributes
        for node_element in node_elements:
            node_id = node_element["data"]["id"]
            node_data = G.nodes.get(node_id, {})
            if "market_cap" in node_data:
                size_values[node_id] = float(node_data["market_cap"])
    
    elif size_mode in ["betweenness", "eigenvector"]:
        # These require centrality computation
        # For now, return empty dict - will be computed separately if needed
        # This can be optimized by computing once and caching
        pass
    
    return size_values


def generate_stylesheet(
    encoding_params: Dict[str, Any],
    color_map: Optional[Dict[str, str]] = None,
) -> List[Dict[str, Any]]:
    """Generate Cytoscape stylesheet based on encoding parameters.
    
    Args:
        encoding_params: Dict with encoding parameters:
            - node_color: 'sector', 'industry', 'community', 'centrality'
            - node_size: 'market_cap', 'degree', 'betweenness', 'eigenvector', 'constant'
            - edge_color: 'correlation_sign', 'correlation_strength'
            - colors: Dict with color definitions
        color_map: Optional dict mapping values to colors
                  (e.g., sector names to colors, community IDs to colors)
    
    Returns:
        List of Cytoscape stylesheet rules
    """
    stylesheet = []
    
    # Get color settings
    colors = encoding_params.get("colors", {})
    positive_color = colors.get("positive_correlation", "#2E86AB")
    negative_color = colors.get("negative_correlation", "#A23B72")
    default_node_color = colors.get("node_default", "#C8C8C8")
    
    node_color_mode = encoding_params.get("node_color", "community")
    node_size_mode = encoding_params.get("node_size", "market_cap")
    edge_color_mode = encoding_params.get("edge_color", "correlation_sign")
    
    # Node base style
    node_style = {
        "selector": "node",
        "style": {
            "label": "data(label)",
            "width": "data(size)" if node_size_mode != "constant" else "20px",
            "height": "data(size)" if node_size_mode != "constant" else "20px",
            "background-color": default_node_color,
            "border-width": 2,
            "border-color": "#333",
            "text-valign": "center",
            "text-halign": "center",
            "font-size": "10px",
            "text-wrap": "wrap",
            "text-max-width": "60px",
        }
    }
    stylesheet.append(node_style)
    
    # Node color encoding
    if node_color_mode in ["sector", "industry", "community"]:
        # Use data attribute for color
        # Color mapping will be applied via data attributes
        if color_map:
            for value, color in color_map.items():
                stylesheet.append({
                    "selector": f"node[{node_color_mode}='{value}']",
                    "style": {"background-color": color}
                })
    elif node_color_mode == "centrality":
        # Use gradient based on centrality value
        # For now, use default - can be enhanced with gradient
        pass
    
    # Edge base style
    edge_style = {
        "selector": "edge",
        "style": {
            "width": "data(width)" if edge_color_mode == "correlation_strength" else "2px",
            "line-color": positive_color,
            "opacity": 0.6,
            "curve-style": "bezier",
        }
    }
    stylesheet.append(edge_style)
    
    # Edge color encoding
    if edge_color_mode == "correlation_sign":
        stylesheet.append({
            "selector": ".edge-positive",
            "style": {
                "line-color": positive_color,
                "line-style": "solid",
            }
        })
        stylesheet.append({
            "selector": ".edge-negative",
            "style": {
                "line-color": negative_color,
                "line-style": "dashed",
            }
        })
    elif edge_color_mode == "correlation_strength":
        # Width already set in base style
        stylesheet.append({
            "selector": ".edge-strength",
            "style": {
                "line-color": positive_color,
            }
        })
    
    # Selected node style
    stylesheet.append({
        "selector": "node:selected",
        "style": {
            "border-width": 4,
            "border-color": "#FFD700",  # Gold
            "background-opacity": 0.8,
        }
    })
    
    # Hover styles
    stylesheet.append({
        "selector": "node:hover",
        "style": {
            "border-width": 3,
            "border-color": "#FFA500",  # Orange
        }
    })
    
    stylesheet.append({
        "selector": "edge:hover",
        "style": {
            "opacity": 1.0,
            "width": "4px",
        }
    })
    
    return stylesheet


def compute_layout(
    G: nx.Graph,
    algorithm: str = "cose",
    layout_params: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Compute layout configuration for Cytoscape.
    
    Args:
        G: NetworkX graph
        algorithm: Layout algorithm name
                  - 'cose': Force-directed (default, good for most networks)
                  - 'cola': Constraint-based layout
                  - 'circle': Circular layout
                  - 'grid': Grid layout
                  - 'random': Random positions
                  - 'preset': Use cached positions
        layout_params: Optional dict with algorithm-specific parameters
    
    Returns:
        Dict with Cytoscape layout configuration
    """
    layout_params = layout_params or {}
    
    base_layout = {
        "name": algorithm,
    }
    
    if algorithm == "cose":
        # Force-directed layout
        base_layout.update({
            "gravity": layout_params.get("gravity", 1),
            "edgeElasticity": layout_params.get("edge_elasticity", 100),
            "nodeRepulsion": layout_params.get("node_repulsion", 10000),
            "idealEdgeLength": layout_params.get("ideal_edge_length", 100),
            "animate": layout_params.get("animate", True),
            "animationDuration": layout_params.get("animation_duration", 1000),
        })
    
    elif algorithm == "cola":
        # Constraint-based layout
        base_layout.update({
            "animate": layout_params.get("animate", True),
            "animationDuration": layout_params.get("animation_duration", 1000),
        })
    
    elif algorithm == "circle":
        base_layout.update({
            "radius": layout_params.get("radius", None),  # Auto-calculate
            "startAngle": layout_params.get("start_angle", 0),
        })
    
    elif algorithm == "grid":
        base_layout.update({
            "rows": layout_params.get("rows", None),  # Auto-calculate
            "cols": layout_params.get("cols", None),  # Auto-calculate
        })
    
    elif algorithm == "random":
        base_layout.update({
            "fit": True,
            "padding": 30,
        })
    
    elif algorithm == "preset":
        # Use cached positions - positions should be in node data
        base_layout.update({
            "fit": True,
            "padding": 30,
        })
    
    return base_layout


def cache_layout(
    elements: List[Dict[str, Any]],
    timestamp: Any,
    cache_storage: Optional[Dict[str, Any]] = None,
) -> None:
    """Cache node positions for temporal stability.
    
    Args:
        elements: List of Cytoscape elements (nodes should have position data)
        timestamp: Timestamp identifier for this layout
        cache_storage: Optional dict to store cache (defaults to module-level cache)
    """
    if cache_storage is None:
        # Use module-level cache (in production, use proper cache backend)
        if not hasattr(cache_layout, "_cache"):
            cache_layout._cache = {}
        cache_storage = cache_layout._cache
    
    # Extract node positions
    positions = {}
    for element in elements:
        if "source" not in element.get("data", {}):  # It's a node
            node_id = element["data"]["id"]
            if "position" in element.get("data", {}):
                positions[node_id] = element["data"]["position"]
    
    if positions:
        cache_storage[str(timestamp)] = positions
        logger.debug(f"Cached layout for timestamp {timestamp} with {len(positions)} nodes")


def initialize_from_previous(
    elements: List[Dict[str, Any]],
    previous_timestamp: Any,
    cache_storage: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Initialize node positions from previous timestamp for smooth transitions.
    
    Args:
        elements: List of Cytoscape elements
        previous_timestamp: Timestamp to load positions from
        cache_storage: Optional dict containing cached layouts
    
    Returns:
        Updated elements with position data from cache
    """
    if cache_storage is None:
        if not hasattr(cache_layout, "_cache"):
            return elements
        cache_storage = cache_layout._cache
    
    timestamp_str = str(previous_timestamp)
    if timestamp_str not in cache_storage:
        logger.debug(f"No cached layout found for timestamp {previous_timestamp}")
        return elements
    
    cached_positions = cache_storage[timestamp_str]
    
    # Apply cached positions to matching nodes
    for element in elements:
        if "source" not in element.get("data", {}):  # It's a node
            node_id = element["data"]["id"]
            if node_id in cached_positions:
                element["data"]["position"] = cached_positions[node_id]
    
    logger.debug(f"Initialized {len(cached_positions)} node positions from timestamp {previous_timestamp}")
    
    return elements


def progressive_render(
    elements: List[Dict[str, Any]],
    render_nodes_first: bool = True,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Split elements for progressive rendering (nodes first, then edges).
    
    Args:
        elements: List of all Cytoscape elements
        render_nodes_first: If True, return nodes first; if False, return all at once
    
    Returns:
        Tuple of (initial_elements, remaining_elements)
        - initial_elements: Elements to render first (nodes)
        - remaining_elements: Elements to render after (edges)
    """
    if not render_nodes_first:
        return elements, []
    
    nodes = [e for e in elements if "source" not in e.get("data", {})]
    edges = [e for e in elements if "source" in e.get("data", {})]
    
    return nodes, edges


def apply_level_of_detail(
    elements: List[Dict[str, Any]],
    zoom_level: float,
    min_edge_threshold: float = 0.3,
) -> List[Dict[str, Any]]:
    """Apply level-of-detail filtering based on zoom level.
    
    Args:
        elements: List of Cytoscape elements
        zoom_level: Current zoom level (1.0 = normal, <1.0 = zoomed out, >1.0 = zoomed in)
        min_edge_threshold: Minimum correlation to show edges when zoomed out
    
    Returns:
        Filtered list of elements
    """
    if zoom_level >= 1.0:
        # Fully zoomed in - show all elements
        return elements
    
    # When zoomed out, filter weak edges
    filtered = []
    for element in elements:
        if "source" in element.get("data", {}):  # It's an edge
            correlation = abs(element.get("data", {}).get("correlation", 0))
            if correlation >= min_edge_threshold:
                filtered.append(element)
        else:  # It's a node - always include
            filtered.append(element)
    
    return filtered


def simplify_labels(
    elements: List[Dict[str, Any]],
    zoom_level: float,
    min_zoom_for_labels: float = 0.5,
) -> List[Dict[str, Any]]:
    """Simplify node labels at far zoom levels.
    
    Args:
        elements: List of Cytoscape elements
        zoom_level: Current zoom level
        min_zoom_for_labels: Minimum zoom level to show labels
    
    Returns:
        Updated elements with simplified labels
    """
    if zoom_level >= min_zoom_for_labels:
        return elements
    
    # Hide labels when zoomed out
    for element in elements:
        if "source" not in element.get("data", {}):  # It's a node
            # Store original label and hide it
            if "label" in element.get("data", {}):
                element["data"]["_original_label"] = element["data"]["label"]
                element["data"]["label"] = ""  # Hide label
    
    return elements

