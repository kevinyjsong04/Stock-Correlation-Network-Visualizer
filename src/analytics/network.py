"""
Network construction from correlation matrices.

This module provides functions to convert correlation matrices into network graphs
with various filtering methods (threshold, top-k, etc.).
"""

import pandas as pd
import numpy as np
import networkx as nx
from typing import Optional, Dict, Any, List, Tuple, Union
import warnings


def correlation_to_graph(
    corr_matrix: pd.DataFrame,
    threshold: Optional[float] = None,
    top_k: Optional[int] = None,
    node_attributes: Optional[pd.DataFrame] = None,
    distance_transform: bool = True,
    include_negative: bool = True
) -> nx.Graph:
    """
    Convert correlation matrix to a NetworkX graph.
    
    Creates an undirected weighted graph where:
    - Nodes represent stocks/assets
    - Edges represent correlations above threshold or within top-k
    - Edge weights represent correlation strength (or transformed distance)
    
    Args:
        corr_matrix: Symmetric correlation matrix (DataFrame)
                     Index and columns should be ticker symbols
        threshold: Optional minimum absolute correlation to include edge
                   e.g., threshold=0.5 keeps only |corr| >= 0.5
                   If None and top_k is None, includes all edges
        top_k: Optional number of strongest connections to keep per node
               If specified, keeps k highest absolute correlations per node
               Cannot be used together with threshold
        node_attributes: Optional DataFrame with node metadata
                        Index should match corr_matrix (ticker symbols)
                        Columns become node attributes (sector, market_cap, etc.)
        distance_transform: If True, applies distance transform for edge weights:
                           distance = sqrt(2 * (1 - correlation))
                           This is commonly used for MST extraction
                           If False, uses raw correlation as edge weight
        include_negative: If True, keeps negative correlations
                         If False, filters out negative correlations
    
    Returns:
        NetworkX Graph with:
        - Nodes labeled by ticker symbol
        - Node attributes from node_attributes DataFrame
        - Edge attribute 'correlation': original correlation value
        - Edge attribute 'weight': distance (if distance_transform=True) 
                                   or abs(correlation) (if False)
        - Edge attribute 'sign': +1 for positive, -1 for negative correlations
    
    Raises:
        ValueError: If corr_matrix is invalid or if both threshold and top_k specified
    
    Examples:
        >>> # Basic network with threshold
        >>> G = correlation_to_graph(corr_matrix, threshold=0.5)
        >>> print(f"Nodes: {G.number_of_nodes()}, Edges: {G.number_of_edges()}")
        
        >>> # With node attributes (sector, market cap)
        >>> attributes = pd.DataFrame({
        ...     'sector': {'AAPL': 'Technology', 'MSFT': 'Technology'},
        ...     'market_cap': {'AAPL': 2500, 'MSFT': 2000}
        ... })
        >>> G = correlation_to_graph(corr_matrix, threshold=0.3, node_attributes=attributes)
        >>> print(G.nodes['AAPL']['sector'])
    """
    # Input validation
    if corr_matrix.empty:
        raise ValueError("Correlation matrix is empty")
    
    if not corr_matrix.index.equals(corr_matrix.columns):
        raise ValueError("Correlation matrix must be symmetric (index must equal columns)")
    
    if threshold is not None and top_k is not None:
        raise ValueError("Cannot specify both threshold and top_k. Choose one filtering method.")
    
    if threshold is not None and not (0 <= threshold <= 1):
        raise ValueError(f"Threshold must be between 0 and 1, got {threshold}")
    
    if top_k is not None and top_k < 1:
        raise ValueError(f"top_k must be >= 1, got {top_k}")
    
    # Check for NaN values
    n_nan = corr_matrix.isna().sum().sum()
    if n_nan > 0:
        warnings.warn(
            f"Correlation matrix contains {n_nan} NaN values. "
            f"These will be ignored when creating edges.",
            UserWarning
        )
    
    # Initialize graph
    G = nx.Graph()
    
    # Add nodes
    tickers = corr_matrix.index.tolist()
    G.add_nodes_from(tickers)
    
    # Add node attributes if provided
    if node_attributes is not None:
        for ticker in tickers:
            if ticker in node_attributes.index:
                attrs = node_attributes.loc[ticker].to_dict()
                # Handle NaN values in attributes
                attrs = {k: (None if pd.isna(v) else v) for k, v in attrs.items()}
                G.nodes[ticker].update(attrs)
    
    # Build edge list based on filtering method
    edges_to_add = []
    
    if top_k is not None:
        # Top-k filtering: keep k strongest connections per node
        edges_to_add = _select_top_k_edges(corr_matrix, top_k, include_negative)
    else:
        # Threshold filtering (or all edges if threshold is None)
        edges_to_add = _select_threshold_edges(corr_matrix, threshold, include_negative)
    
    # Add edges with attributes
    for ticker1, ticker2, correlation in edges_to_add:
        # Skip self-loops
        if ticker1 == ticker2:
            continue
        
        # Skip if correlation is NaN
        if pd.isna(correlation):
            continue
        
        # Compute edge weight
        if distance_transform:
            # Distance metric: d = sqrt(2(1 - corr))
            # For corr = 1: d = 0 (identical)
            # For corr = 0: d = sqrt(2) ≈ 1.41
            # For corr = -1: d = 2 (opposite)
            distance = np.sqrt(2 * (1 - correlation))
            weight = distance
        else:
            # Use absolute correlation as weight
            weight = abs(correlation)
        
        # Determine sign
        sign = 1 if correlation >= 0 else -1
        
        # Add edge with attributes
        G.add_edge(
            ticker1,
            ticker2,
            correlation=correlation,
            weight=weight,
            sign=sign
        )
    
    # Report statistics
    if G.number_of_edges() == 0:
        warnings.warn(
            "Graph has no edges. Consider lowering threshold or increasing top_k.",
            UserWarning
        )
    
    return G


def _select_threshold_edges(
    corr_matrix: pd.DataFrame,
    threshold: Optional[float],
    include_negative: bool
) -> List[Tuple[str, str, float]]:
    """
    Select edges based on correlation threshold.
    
    Args:
        corr_matrix: Correlation matrix
        threshold: Minimum absolute correlation (None means include all)
        include_negative: Whether to include negative correlations
    
    Returns:
        List of (ticker1, ticker2, correlation) tuples
    """
    edges = []
    tickers = corr_matrix.index.tolist()
    
    # Iterate over upper triangle (avoid duplicates and self-loops)
    for i, ticker1 in enumerate(tickers):
        for ticker2 in tickers[i+1:]:
            corr = corr_matrix.loc[ticker1, ticker2]
            
            # Skip NaN
            if pd.isna(corr):
                continue
            
            # Apply filters
            if not include_negative and corr < 0:
                continue
            
            if threshold is not None and abs(corr) < threshold:
                continue
            
            edges.append((ticker1, ticker2, corr))
    
    return edges


def _select_top_k_edges(
    corr_matrix: pd.DataFrame,
    top_k: int,
    include_negative: bool
) -> List[Tuple[str, str, float]]:
    """
    Select top-k strongest edges per node.
    
    For each node, keeps the k edges with highest absolute correlation.
    This ensures every node has approximately k connections (degree ≈ k).
    
    Args:
        corr_matrix: Correlation matrix
        top_k: Number of strongest edges to keep per node
        include_negative: Whether to include negative correlations
    
    Returns:
        List of (ticker1, ticker2, correlation) tuples
    """
    selected_edges = set()  # Use set to avoid duplicates
    tickers = corr_matrix.index.tolist()
    
    for ticker in tickers:
        # Get all correlations for this ticker
        correlations = corr_matrix.loc[ticker].copy()
        
        # Remove self-correlation
        correlations = correlations.drop(ticker, errors='ignore')
        
        # Filter negatives if requested
        if not include_negative:
            correlations = correlations[correlations >= 0]
        
        # Drop NaN values
        correlations = correlations.dropna()
        
        # Sort by absolute value and take top k
        abs_sorted = correlations.abs().sort_values(ascending=False)
        top_k_tickers = abs_sorted.head(top_k).index.tolist()
        
        # Add edges (use tuple sorting to ensure consistent ordering)
        for other_ticker in top_k_tickers:
            edge = tuple(sorted([ticker, other_ticker]))  # Sort to avoid (A,B) and (B,A)
            corr = correlations[other_ticker]
            selected_edges.add((*edge, corr))
    
    return list(selected_edges)


def filter_top_k_per_node(
    G: nx.Graph,
    k: int,
    weight_attribute: str = 'weight',
    ascending: bool = True
) -> nx.Graph:
    """
    Filter graph to keep only top-k edges per node.
    
    Creates a new graph where each node retains only its k strongest connections.
    Useful for reducing graph density while maintaining local structure.
    
    Args:
        G: Input NetworkX graph
        k: Number of edges to keep per node
        weight_attribute: Edge attribute to use for ranking
                         Default 'weight' (use 'correlation' for correlation-based ranking)
        ascending: If True, keeps k lowest weights (useful for distance metrics)
                   If False, keeps k highest weights (useful for correlation metrics)
    
    Returns:
        New NetworkX graph with filtered edges
        
    Raises:
        ValueError: If k < 1 or if weight_attribute doesn't exist
    
    Examples:
        >>> # Keep 5 strongest correlations per stock
        >>> G_filtered = filter_top_k_per_node(G, k=5, weight_attribute='correlation', ascending=False)
        
        >>> # Keep 5 nearest neighbors (smallest distances)
        >>> G_filtered = filter_top_k_per_node(G, k=5, weight_attribute='weight', ascending=True)
    """
    if k < 1:
        raise ValueError(f"k must be >= 1, got {k}")
    
    if G.number_of_nodes() == 0:
        warnings.warn("Input graph is empty", UserWarning)
        return G.copy()
    
    # Check that weight attribute exists
    if G.number_of_edges() > 0:
        sample_edge = list(G.edges(data=True))[0]
        if weight_attribute not in sample_edge[2]:
            raise ValueError(f"Weight attribute '{weight_attribute}' not found in edges")
    
    # Create new graph
    G_filtered = nx.Graph()
    G_filtered.add_nodes_from(G.nodes(data=True))
    
    # For each node, select top-k edges
    edges_to_add = set()
    
    for node in G.nodes():
        # Get all edges incident to this node
        edges = []
        for neighbor in G.neighbors(node):
            edge_data = G[node][neighbor]
            weight = edge_data.get(weight_attribute, 0)
            edges.append((neighbor, weight, edge_data))
        
        # Sort by weight and take top k
        edges.sort(key=lambda x: x[1], reverse=not ascending)
        top_k_edges = edges[:k]
        
        # Add to set (use tuple sorting for consistency)
        for neighbor, weight, edge_data in top_k_edges:
            edge_tuple = tuple(sorted([node, neighbor]))
            edges_to_add.add((edge_tuple, frozenset(edge_data.items())))
    
    # Add selected edges to filtered graph
    for (node1, node2), edge_data_items in edges_to_add:
        edge_data = dict(edge_data_items)
        G_filtered.add_edge(node1, node2, **edge_data)
    
    return G_filtered


def get_network_statistics(G: nx.Graph) -> Dict[str, Any]:
    """
    Compute comprehensive statistics for a network.
    
    Args:
        G: NetworkX graph
    
    Returns:
        Dictionary with network statistics:
        - n_nodes: Number of nodes
        - n_edges: Number of edges
        - density: Edge density (fraction of possible edges present)
        - n_components: Number of connected components
        - largest_component_size: Size of largest connected component
        - avg_degree: Average node degree
        - avg_clustering: Average clustering coefficient
        - has_self_loops: Whether graph contains self-loops
    
    Examples:
        >>> stats = get_network_statistics(G)
        >>> print(f"Density: {stats['density']:.3f}")
        >>> print(f"Components: {stats['n_components']}")
    """
    stats = {}
    
    # Basic statistics
    stats['n_nodes'] = G.number_of_nodes()
    stats['n_edges'] = G.number_of_edges()
    
    if stats['n_nodes'] > 1:
        stats['density'] = nx.density(G)
    else:
        stats['density'] = 0.0
    
    # Component analysis
    components = list(nx.connected_components(G))
    stats['n_components'] = len(components)
    
    if components:
        stats['largest_component_size'] = len(max(components, key=len))
        stats['largest_component_fraction'] = stats['largest_component_size'] / stats['n_nodes']
    else:
        stats['largest_component_size'] = 0
        stats['largest_component_fraction'] = 0.0
    
    # Degree statistics
    if stats['n_nodes'] > 0:
        degrees = [d for n, d in G.degree()]
        stats['avg_degree'] = np.mean(degrees)
        stats['max_degree'] = np.max(degrees)
        stats['min_degree'] = np.min(degrees)
    else:
        stats['avg_degree'] = 0
        stats['max_degree'] = 0
        stats['min_degree'] = 0
    
    # Clustering coefficient (can be slow for large graphs)
    if stats['n_nodes'] > 0 and stats['n_edges'] > 0:
        try:
            stats['avg_clustering'] = nx.average_clustering(G)
        except:
            stats['avg_clustering'] = None
    else:
        stats['avg_clustering'] = 0.0
    
    # Check for self-loops
    stats['has_self_loops'] = nx.number_of_selfloops(G) > 0
    
    return stats


def print_network_summary(G: nx.Graph, name: str = "Network") -> None:
    """
    Print a human-readable summary of network statistics.
    
    Args:
        G: NetworkX graph
        name: Name of the network for display
    
    Examples:
        >>> print_network_summary(G, "Correlation Network (threshold=0.5)")
    """
    stats = get_network_statistics(G)
    
    print(f"\n{'='*60}")
    print(f"{name} Summary")
    print(f"{'='*60}")
    print(f"Nodes: {stats['n_nodes']}")
    print(f"Edges: {stats['n_edges']}")
    print(f"Density: {stats['density']:.4f}")
    print(f"Average degree: {stats['avg_degree']:.2f}")
    print(f"Connected components: {stats['n_components']}")
    print(f"Largest component: {stats['largest_component_size']} nodes "
          f"({stats['largest_component_fraction']:.1%})")
    print(f"Average clustering: {stats['avg_clustering']:.4f}" if stats['avg_clustering'] is not None else "Average clustering: N/A")
    print(f"Self-loops: {'Yes' if stats['has_self_loops'] else 'No'}")
    print(f"{'='*60}\n")

