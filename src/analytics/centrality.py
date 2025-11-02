"""
Node centrality measures for network analysis.

This module provides functions to compute various centrality metrics that
identify important nodes in correlation networks.
"""

import networkx as nx
import numpy as np
from typing import Dict, Optional, List, Tuple
import warnings


def compute_degree_centrality(
    G: nx.Graph,
    normalized: bool = True
) -> Dict[str, float]:
    """
    Compute degree centrality for all nodes.
    
    Degree centrality measures the number of connections a node has.
    In correlation networks, high degree indicates a stock that is
    correlated with many other stocks.
    
    Complexity: O(n) - Very fast, suitable for large networks
    
    Args:
        G: Input NetworkX graph
        normalized: If True, normalize by dividing by (n-1) where n is
                   the number of nodes. Normalized values are in [0, 1].
    
    Returns:
        Dictionary mapping node IDs to centrality values
        - Normalized: values in [0, 1]
        - Unnormalized: values are raw degree counts
    
    Examples:
        >>> G = correlation_to_graph(corr_matrix, threshold=0.5)
        >>> centrality = compute_degree_centrality(G)
        >>> 
        >>> # Find most connected stock
        >>> most_connected = max(centrality.items(), key=lambda x: x[1])
        >>> print(f"Most connected: {most_connected[0]} with centrality {most_connected[1]:.3f}")
    
    Notes:
        - For weighted networks, this counts connections regardless of weight
        - Use weighted degree if edge weights matter: sum(G[node][neighbor]['weight'])
        - Degree centrality is local (depends only on immediate neighbors)
    """
    if G.number_of_nodes() == 0:
        return {}
    
    # NetworkX degree_centrality returns normalized values by default
    if normalized:
        return nx.degree_centrality(G)
    else:
        # Return raw degree counts
        return dict(G.degree())


def compute_betweenness_centrality(
    G: nx.Graph,
    normalized: bool = True,
    k: Optional[int] = None,
    weight: Optional[str] = None
) -> Dict[str, float]:
    """
    Compute betweenness centrality for all nodes.
    
    Betweenness centrality measures how often a node appears on shortest
    paths between other nodes. In correlation networks, high betweenness
    indicates a stock that bridges different sectors or communities.
    
    Complexity: O(n³) for unweighted, O(n³ log n) for weighted
    Can be slow for large networks - use sampling (k parameter) for speed.
    
    Args:
        G: Input NetworkX graph
        normalized: If True, normalize to [0, 1] range
        k: Number of nodes to sample for approximation. If None, compute
           exactly for all nodes. For large graphs (n > 500), recommend
           k = 100-200 for reasonable approximation with much faster speed.
        weight: Edge attribute to use as weight. If None, all edges have
                weight 1. For correlation networks with distance transform,
                use 'weight' to consider correlation strength.
    
    Returns:
        Dictionary mapping node IDs to betweenness centrality values
        - Values represent fraction of shortest paths passing through node
        - Normalized: values in [0, 1]
        - Unnormalized: values are raw path counts
    
    Examples:
        >>> # Exact computation (slow for large graphs)
        >>> G = correlation_to_graph(corr_matrix, threshold=0.5)
        >>> centrality = compute_betweenness_centrality(G)
        >>> 
        >>> # Approximate computation (faster)
        >>> centrality_approx = compute_betweenness_centrality(G, k=100)
        >>> 
        >>> # Find bridge stocks
        >>> top_bridges = sorted(centrality.items(), key=lambda x: x[1], reverse=True)[:5]
        >>> print("Top bridge stocks:", [node for node, _ in top_bridges])
    
    Notes:
        - Betweenness is global (depends on entire network structure)
        - Nodes with high betweenness control information flow
        - In financial networks, these might be systemically important stocks
        - Sampling (k parameter) gives good approximation with much better speed
    """
    if G.number_of_nodes() == 0:
        return {}
    
    if G.number_of_edges() == 0:
        # All nodes have betweenness 0 if no edges
        return {node: 0.0 for node in G.nodes()}
    
    # Check if weight attribute exists if specified
    if weight is not None:
        sample_edge = list(G.edges(data=True))[0]
        if weight not in sample_edge[2]:
            raise ValueError(
                f"Weight attribute '{weight}' not found in edges. "
                f"Available attributes: {list(sample_edge[2].keys())}"
            )
    
    # Compute betweenness centrality
    if k is not None:
        # Approximate using sampling
        if k > G.number_of_nodes():
            warnings.warn(
                f"k={k} is larger than number of nodes ({G.number_of_nodes()}). "
                f"Using exact computation instead.",
                UserWarning
            )
            k = None
    
    if k is not None:
        # Sample k nodes for approximation
        centrality = nx.betweenness_centrality(
            G,
            k=k,
            normalized=normalized,
            weight=weight
        )
    else:
        # Exact computation
        centrality = nx.betweenness_centrality(
            G,
            normalized=normalized,
            weight=weight
        )
    
    return centrality


def compute_eigenvector_centrality(
    G: nx.Graph,
    max_iter: int = 100,
    tol: float = 1e-6,
    weight: Optional[str] = None
) -> Dict[str, float]:
    """
    Compute eigenvector centrality for all nodes.
    
    Eigenvector centrality measures a node's influence based on the
    importance of its neighbors. A node has high eigenvector centrality
    if it is connected to other high-centrality nodes.
    
    In correlation networks, high eigenvector centrality indicates stocks
    that are correlated with other influential stocks (e.g., large-cap
    stocks in same sector).
    
    Complexity: O(n²) per iteration, typically converges in 10-50 iterations
    
    Args:
        G: Input NetworkX graph (must be connected for convergence)
        max_iter: Maximum number of power iterations
        tol: Convergence tolerance
        weight: Edge attribute to use as weight. If None, all edges have
                weight 1. For correlation networks, use 'correlation' to
                weight by correlation strength.
    
    Returns:
        Dictionary mapping node IDs to eigenvector centrality values
        - Values are normalized such that sum of squares = 1
        - All values are non-negative
    
    Raises:
        NetworkXError: If graph has multiple components and algorithm
                      doesn't converge
    
    Examples:
        >>> G = correlation_to_graph(corr_matrix, threshold=0.5)
        >>> centrality = compute_eigenvector_centrality(G, weight='correlation')
        >>> 
        >>> # Find most influential stocks
        >>> top_influential = sorted(centrality.items(), key=lambda x: x[1], reverse=True)[:5]
        >>> print("Most influential:", [node for node, _ in top_influential])
    
    Notes:
        - Eigenvector centrality is global (depends on entire network)
        - Only defined for connected graphs or largest component
        - Related to PageRank (Google's ranking algorithm)
        - In financial networks, captures "influence" propagation
        - For disconnected graphs, computes for largest component
    """
    if G.number_of_nodes() == 0:
        return {}
    
    if G.number_of_edges() == 0:
        # Return uniform centrality for isolated nodes
        n = G.number_of_nodes()
        return {node: 1.0 / np.sqrt(n) for node in G.nodes()}
    
    # Check if weight attribute exists if specified
    if weight is not None:
        sample_edge = list(G.edges(data=True))[0]
        if weight not in sample_edge[2]:
            raise ValueError(
                f"Weight attribute '{weight}' not found in edges. "
                f"Available attributes: {list(sample_edge[2].keys())}"
            )
    
    # Handle disconnected graphs
    if not nx.is_connected(G):
        warnings.warn(
            "Graph is disconnected. Computing eigenvector centrality for largest component only. "
            "Other nodes will have centrality 0.",
            UserWarning
        )
        
        # Get largest component
        components = list(nx.connected_components(G))
        largest_component = max(components, key=len)
        G_component = G.subgraph(largest_component).copy()
        
        # Compute centrality for largest component
        try:
            centrality_component = nx.eigenvector_centrality(
                G_component,
                max_iter=max_iter,
                tol=tol,
                weight=weight
            )
        except nx.PowerIterationFailedConvergence as e:
            warnings.warn(
                f"Eigenvector centrality did not converge in {max_iter} iterations. "
                f"Returning degree centrality instead.",
                UserWarning
            )
            return compute_degree_centrality(G, normalized=True)
        
        # Set centrality to 0 for nodes not in largest component
        centrality = {node: 0.0 for node in G.nodes()}
        centrality.update(centrality_component)
        
        return centrality
    
    # Compute for connected graph
    try:
        centrality = nx.eigenvector_centrality(
            G,
            max_iter=max_iter,
            tol=tol,
            weight=weight
        )
    except nx.PowerIterationFailedConvergence as e:
        warnings.warn(
            f"Eigenvector centrality did not converge in {max_iter} iterations. "
            f"Returning degree centrality instead.",
            UserWarning
        )
        return compute_degree_centrality(G, normalized=True)
    
    return centrality


def compute_all_centralities(
    G: nx.Graph,
    weight: Optional[str] = None,
    betweenness_k: Optional[int] = None
) -> Dict[str, Dict[str, float]]:
    """
    Compute all centrality measures at once.
    
    Convenience function to compute degree, betweenness, and eigenvector
    centrality in one call.
    
    Args:
        G: Input NetworkX graph
        weight: Edge attribute to use for betweenness and eigenvector
        betweenness_k: Sample size for betweenness approximation
    
    Returns:
        Dictionary with keys 'degree', 'betweenness', 'eigenvector',
        each mapping to a dict of {node_id: centrality_value}
    
    Examples:
        >>> G = correlation_to_graph(corr_matrix, threshold=0.5)
        >>> centralities = compute_all_centralities(G, weight='weight', betweenness_k=100)
        >>> 
        >>> # Access specific centrality
        >>> degree = centralities['degree']
        >>> betweenness = centralities['betweenness']
        >>> eigenvector = centralities['eigenvector']
        >>> 
        >>> # Find node with highest average centrality
        >>> avg_centrality = {
        ...     node: np.mean([degree[node], betweenness[node], eigenvector[node]])
        ...     for node in G.nodes()
        ... }
        >>> most_central = max(avg_centrality.items(), key=lambda x: x[1])
    """
    centralities = {
        'degree': compute_degree_centrality(G, normalized=True),
        'betweenness': compute_betweenness_centrality(
            G, normalized=True, k=betweenness_k, weight=weight
        ),
        'eigenvector': compute_eigenvector_centrality(
            G, weight=weight
        )
    }
    
    return centralities


def get_top_nodes(
    centrality: Dict[str, float],
    n: int = 10
) -> List[Tuple[str, float]]:
    """
    Get top n nodes by centrality value.
    
    Args:
        centrality: Dictionary of {node_id: centrality_value}
        n: Number of top nodes to return
    
    Returns:
        List of (node_id, centrality_value) tuples, sorted descending
    
    Examples:
        >>> centrality = compute_degree_centrality(G)
        >>> top_10 = get_top_nodes(centrality, n=10)
        >>> print("Top 10 most connected stocks:")
        >>> for node, score in top_10:
        ...     print(f"  {node}: {score:.3f}")
    """
    return sorted(centrality.items(), key=lambda x: x[1], reverse=True)[:n]


def print_centrality_summary(
    G: nx.Graph,
    centralities: Dict[str, Dict[str, float]],
    n_top: int = 5,
    node_attributes: Optional[Dict[str, str]] = None
) -> None:
    """
    Print human-readable summary of centrality measures.
    
    Args:
        G: Input NetworkX graph
        centralities: Output from compute_all_centralities()
        n_top: Number of top nodes to show for each metric
        node_attributes: Optional dict to show node attributes (e.g., sector)
    
    Examples:
        >>> G = correlation_to_graph(corr_matrix, threshold=0.5, node_attributes=attributes)
        >>> centralities = compute_all_centralities(G)
        >>> print_centrality_summary(G, centralities, n_top=5)
    """
    print(f"\n{'='*70}")
    print(f"Network Centrality Analysis")
    print(f"{'='*70}")
    print(f"Network: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    print()
    
    for metric_name, centrality in centralities.items():
        print(f"{metric_name.upper()} CENTRALITY:")
        print(f"  Mean: {np.mean(list(centrality.values())):.4f}")
        print(f"  Std:  {np.std(list(centrality.values())):.4f}")
        print(f"  Max:  {np.max(list(centrality.values())):.4f}")
        print(f"  Min:  {np.min(list(centrality.values())):.4f}")
        print(f"\n  Top {n_top} nodes:")
        
        top_nodes = get_top_nodes(centrality, n=n_top)
        for i, (node, score) in enumerate(top_nodes, 1):
            # Show node attributes if available
            if node_attributes is not None and node in node_attributes:
                attr_str = f" ({node_attributes[node]})"
            elif G.nodes.get(node):
                # Try to get from graph node attributes
                node_data = G.nodes[node]
                if 'sector' in node_data:
                    attr_str = f" ({node_data['sector']})"
                else:
                    attr_str = ""
            else:
                attr_str = ""
            
            print(f"    {i}. {node}{attr_str}: {score:.4f}")
        print()
    
    print(f"{'='*70}\n")

