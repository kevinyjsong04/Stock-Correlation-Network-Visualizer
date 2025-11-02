"""
Network backbone extraction algorithms (MST and PMFG).

This module implements algorithms to extract the essential structure from
dense correlation networks by identifying the most significant connections.
"""

import networkx as nx
import numpy as np
from typing import Optional, Dict, Any, List, Tuple
import warnings


def extract_mst(
    G: nx.Graph,
    weight_attribute: str = 'weight',
    validate: bool = True
) -> nx.Graph:
    """
    Extract Minimum Spanning Tree (MST) from a correlation network.
    
    The MST identifies the most significant n-1 edges that connect all nodes
    while minimizing total distance. For correlation networks, use distance-
    transformed weights: d = sqrt(2(1 - corr)).
    
    This is useful for:
    - Identifying the backbone structure of correlation networks
    - Reducing network complexity while preserving key relationships
    - Visualizing hierarchical market structure
    - Finding the strongest connections that maintain connectivity
    
    References:
        Mantegna, R.N. (1999). "Hierarchical structure in financial markets."
        European Physical Journal B, 11, 193-197.
    
    Args:
        G: Input NetworkX graph (should be connected for meaningful MST)
        weight_attribute: Edge attribute to use as distance/weight
                         For correlation graphs with distance transform,
                         use 'weight' (default). Smaller = closer/stronger.
        validate: If True, validates MST properties (n-1 edges, connected)
    
    Returns:
        NetworkX Graph containing only MST edges
        - Same nodes as input graph
        - Exactly n-1 edges (for connected graph)
        - All node attributes preserved
        - All edge attributes preserved for selected edges
    
    Raises:
        ValueError: If graph is empty or has multiple components (with warning)
    
    Examples:
        >>> # Create correlation network with distance transform
        >>> G = correlation_to_graph(corr_matrix, threshold=0.0, distance_transform=True)
        >>> 
        >>> # Extract MST using distance weights
        >>> mst = extract_mst(G, weight_attribute='weight')
        >>> print(f"Original edges: {G.number_of_edges()}, MST edges: {mst.number_of_edges()}")
        >>> 
        >>> # Verify tree properties
        >>> assert mst.number_of_edges() == mst.number_of_nodes() - 1
        >>> assert nx.is_connected(mst)
    
    Notes:
        - Uses Kruskal's algorithm (NetworkX default) which is efficient: O(E log E)
        - For disconnected graphs, extracts MST of largest component with warning
        - MST is unique if all edge weights are distinct
        - For correlation networks, MUST use distance-transformed weights
        - The MST preserves the most significant connections while maintaining connectivity
    """
    if G.number_of_nodes() == 0:
        raise ValueError("Cannot extract MST from empty graph")
    
    if G.number_of_edges() == 0:
        warnings.warn(
            "Graph has no edges. Returning graph with isolated nodes.",
            UserWarning
        )
        return G.copy()
    
    # Check if graph is connected
    if not nx.is_connected(G):
        n_components = nx.number_connected_components(G)
        components = list(nx.connected_components(G))
        largest_component = max(components, key=len)
        
        warnings.warn(
            f"Graph has {n_components} connected components. "
            f"Extracting MST from largest component ({len(largest_component)} nodes).",
            UserWarning
        )
        
        # Work with largest component
        G_component = G.subgraph(largest_component).copy()
    else:
        G_component = G
    
    # Verify weight attribute exists
    if G_component.number_of_edges() > 0:
        sample_edge = list(G_component.edges(data=True))[0]
        if weight_attribute not in sample_edge[2]:
            raise ValueError(
                f"Weight attribute '{weight_attribute}' not found in edges. "
                f"Available attributes: {list(sample_edge[2].keys())}"
            )
    
    # Extract MST using Kruskal's algorithm
    # NetworkX minimum_spanning_tree uses edge weight directly
    mst = nx.minimum_spanning_tree(G_component, weight=weight_attribute)
    
    # Validate MST properties if requested
    if validate:
        _validate_mst(mst, G_component)
    
    return mst


def _validate_mst(mst: nx.Graph, original_graph: nx.Graph) -> None:
    """
    Validate that extracted MST has correct properties.
    
    Args:
        mst: Extracted minimum spanning tree
        original_graph: Original graph (should be connected)
    
    Raises:
        AssertionError: If MST properties are violated
    """
    n_nodes = mst.number_of_nodes()
    n_edges = mst.number_of_edges()
    
    # Property 1: MST should have exactly n-1 edges
    expected_edges = n_nodes - 1
    if n_edges != expected_edges:
        raise AssertionError(
            f"MST should have exactly {expected_edges} edges for {n_nodes} nodes, "
            f"but has {n_edges} edges"
        )
    
    # Property 2: MST should be connected (if original was connected)
    if not nx.is_connected(mst):
        n_components = nx.number_connected_components(mst)
        raise AssertionError(
            f"MST should be connected but has {n_components} components"
        )
    
    # Property 3: MST should have no cycles (is a tree)
    try:
        cycle = nx.find_cycle(mst)
        raise AssertionError(f"MST should have no cycles but found cycle: {cycle}")
    except nx.NetworkXNoCycle:
        # This is expected - MST should have no cycles
        pass
    
    # Property 4: MST should be a subgraph of original
    for u, v in mst.edges():
        if not original_graph.has_edge(u, v):
            raise AssertionError(
                f"MST edge ({u}, {v}) not found in original graph"
            )


def extract_pmfg(
    G: nx.Graph,
    weight_attribute: str = 'weight',
    validate: bool = True
) -> nx.Graph:
    """
    Extract Planar Maximally Filtered Graph (PMFG) from a correlation network.
    
    The PMFG iteratively adds edges in order of increasing distance (decreasing
    correlation) while maintaining planarity. For n nodes, a planar graph can
    have at most 3(n-2) edges, which is denser than MST (n-1 edges) but still
    reduces network complexity significantly.
    
    The PMFG preserves more structural information than MST while maintaining
    topological clarity through planarity constraint.
    
    References:
        Tumminello, M., Aste, T., Di Matteo, T., & Mantegna, R.N. (2005).
        "A tool for filtering information in complex systems."
        Proceedings of the National Academy of Sciences, 102(30), 10421-10426.
    
    Args:
        G: Input NetworkX graph
        weight_attribute: Edge attribute to use as distance (smaller = stronger)
        validate: If True, validates PMFG properties (planarity, edge count)
    
    Returns:
        NetworkX Graph containing PMFG edges
        - Same nodes as input graph
        - Up to 3(n-2) edges (for n >= 3)
        - Planar graph structure
        - All node and edge attributes preserved
    
    Raises:
        ValueError: If graph is empty or has insufficient nodes
    
    Examples:
        >>> # Create correlation network
        >>> G = correlation_to_graph(corr_matrix, threshold=0.0, distance_transform=True)
        >>> 
        >>> # Extract PMFG
        >>> pmfg = extract_pmfg(G, weight_attribute='weight')
        >>> 
        >>> # Compare with MST
        >>> mst = extract_mst(G, weight_attribute='weight')
        >>> print(f"MST edges: {mst.number_of_edges()}")
        >>> print(f"PMFG edges: {pmfg.number_of_edges()}")
        >>> print(f"Original edges: {G.number_of_edges()}")
    
    Notes:
        - Algorithm: Iteratively add edges while maintaining planarity
        - Complexity: O(E * n) where E is edges tested, n is nodes
        - PMFG contains the MST as a subgraph
        - For small graphs (n < 4), PMFG may equal MST
        - Planarity checking can be slow for very large graphs (n > 1000)
    """
    if G.number_of_nodes() == 0:
        raise ValueError("Cannot extract PMFG from empty graph")
    
    n_nodes = G.number_of_nodes()
    
    if n_nodes < 3:
        warnings.warn(
            f"PMFG requires at least 3 nodes, graph has {n_nodes}. Returning copy.",
            UserWarning
        )
        return G.copy()
    
    if G.number_of_edges() == 0:
        warnings.warn(
            "Graph has no edges. Returning empty graph.",
            UserWarning
        )
        return G.copy()
    
    # Verify weight attribute exists
    sample_edge = list(G.edges(data=True))[0]
    if weight_attribute not in sample_edge[2]:
        raise ValueError(
            f"Weight attribute '{weight_attribute}' not found in edges. "
            f"Available attributes: {list(sample_edge[2].keys())}"
        )
    
    # Sort edges by weight (ascending = increasing distance = decreasing correlation)
    edges_sorted = sorted(
        G.edges(data=True),
        key=lambda x: x[2][weight_attribute]
    )
    
    # Initialize PMFG with nodes (no edges yet)
    pmfg = nx.Graph()
    pmfg.add_nodes_from(G.nodes(data=True))
    
    # Maximum edges for planar graph with n nodes
    max_edges = 3 * (n_nodes - 2) if n_nodes >= 3 else n_nodes - 1
    
    # Iteratively add edges while maintaining planarity
    for u, v, edge_data in edges_sorted:
        # Try adding edge
        pmfg.add_edge(u, v, **edge_data)
        
        # Check if graph is still planar
        is_planar, _ = nx.check_planarity(pmfg)
        
        if not is_planar:
            # Remove edge if it violates planarity
            pmfg.remove_edge(u, v)
        elif pmfg.number_of_edges() >= max_edges:
            # Stop if we've reached maximum planar edges
            break
    
    # Validate PMFG properties if requested
    if validate:
        _validate_pmfg(pmfg, G, max_edges)
    
    return pmfg


def _validate_pmfg(pmfg: nx.Graph, original_graph: nx.Graph, max_edges: int) -> None:
    """
    Validate that extracted PMFG has correct properties.
    
    Args:
        pmfg: Extracted planar maximally filtered graph
        original_graph: Original graph
        max_edges: Maximum edges for planar graph (3(n-2))
    
    Raises:
        AssertionError: If PMFG properties are violated
    """
    n_nodes = pmfg.number_of_nodes()
    n_edges = pmfg.number_of_edges()
    
    # Property 1: PMFG should be planar
    is_planar, _ = nx.check_planarity(pmfg)
    if not is_planar:
        raise AssertionError("PMFG must be planar")
    
    # Property 2: PMFG should have at most 3(n-2) edges
    if n_edges > max_edges:
        raise AssertionError(
            f"PMFG should have at most {max_edges} edges for {n_nodes} nodes, "
            f"but has {n_edges} edges"
        )
    
    # Property 3: PMFG should be a subgraph of original
    for u, v in pmfg.edges():
        if not original_graph.has_edge(u, v):
            raise AssertionError(
                f"PMFG edge ({u}, {v}) not found in original graph"
            )


def compare_backbones(
    G: nx.Graph,
    weight_attribute: str = 'weight'
) -> Dict[str, Any]:
    """
    Extract and compare MST, PMFG, and original network statistics.
    
    Useful for understanding how much structure is preserved by different
    backbone extraction methods.
    
    Args:
        G: Input NetworkX graph
        weight_attribute: Edge attribute to use as distance
    
    Returns:
        Dictionary with statistics for original, MST, and PMFG:
        - n_nodes: Number of nodes
        - n_edges: Number of edges
        - density: Edge density
        - avg_weight: Average edge weight
        - std_weight: Standard deviation of edge weights
    
    Examples:
        >>> G = correlation_to_graph(corr_matrix, threshold=0.3, distance_transform=True)
        >>> comparison = compare_backbones(G, weight_attribute='weight')
        >>> 
        >>> print(f"Original: {comparison['original']['n_edges']} edges")
        >>> print(f"MST: {comparison['mst']['n_edges']} edges")
        >>> print(f"PMFG: {comparison['pmfg']['n_edges']} edges")
    """
    from src.analytics.network import get_network_statistics
    
    # Extract backbones
    mst = extract_mst(G, weight_attribute=weight_attribute, validate=True)
    pmfg = extract_pmfg(G, weight_attribute=weight_attribute, validate=True)
    
    # Compute statistics for each
    stats_original = get_network_statistics(G)
    stats_mst = get_network_statistics(mst)
    stats_pmfg = get_network_statistics(pmfg)
    
    # Add weight statistics
    for graph, stats in [(G, stats_original), (mst, stats_mst), (pmfg, stats_pmfg)]:
        if graph.number_of_edges() > 0:
            weights = [data[weight_attribute] for _, _, data in graph.edges(data=True)]
            stats['avg_weight'] = np.mean(weights)
            stats['std_weight'] = np.std(weights)
            stats['min_weight'] = np.min(weights)
            stats['max_weight'] = np.max(weights)
        else:
            stats['avg_weight'] = None
            stats['std_weight'] = None
            stats['min_weight'] = None
            stats['max_weight'] = None
    
    return {
        'original': stats_original,
        'mst': stats_mst,
        'pmfg': stats_pmfg
    }


def print_backbone_comparison(
    G: nx.Graph,
    weight_attribute: str = 'weight',
    name: str = "Network"
) -> None:
    """
    Print human-readable comparison of backbone extraction methods.
    
    Args:
        G: Input NetworkX graph
        weight_attribute: Edge attribute to use as distance
        name: Name of the network for display
    
    Examples:
        >>> G = correlation_to_graph(corr_matrix, threshold=0.3, distance_transform=True)
        >>> print_backbone_comparison(G, weight_attribute='weight', name="Stock Correlation Network")
    """
    comparison = compare_backbones(G, weight_attribute=weight_attribute)
    
    print(f"\n{'='*70}")
    print(f"{name} - Backbone Comparison")
    print(f"{'='*70}")
    
    for graph_type in ['original', 'mst', 'pmfg']:
        stats = comparison[graph_type]
        title = {
            'original': 'Original Network',
            'mst': 'Minimum Spanning Tree (MST)',
            'pmfg': 'Planar Maximally Filtered Graph (PMFG)'
        }[graph_type]
        
        print(f"\n{title}:")
        print(f"  Nodes: {stats['n_nodes']}")
        print(f"  Edges: {stats['n_edges']}")
        print(f"  Density: {stats['density']:.4f}")
        
        if stats['avg_weight'] is not None:
            print(f"  Avg weight: {stats['avg_weight']:.4f}")
            print(f"  Weight range: [{stats['min_weight']:.4f}, {stats['max_weight']:.4f}]")
        
        if stats['n_edges'] > 0:
            retention = stats['n_edges'] / comparison['original']['n_edges'] * 100
            print(f"  Edge retention: {retention:.1f}%")
    
    print(f"{'='*70}\n")

