"""
Network-level statistics and metrics.

This module provides functions to compute comprehensive network-level
statistics for correlation networks.
"""

import networkx as nx
import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional
import warnings


def compute_network_stats(
    G: nx.Graph,
    weight: Optional[str] = None
) -> Dict[str, Any]:
    """
    Compute comprehensive network statistics.
    
    Calculates various structural properties of the network including
    density, clustering, path lengths, and assortativity.
    
    Complexity:
    - Density: O(1)
    - Clustering: O(n * d²) where d is average degree
    - Shortest paths: O(n³) for dense graphs, O(n² log n) for sparse
    - Diameter: O(n³) worst case
    - Assortativity: O(m) where m is number of edges
    
    Args:
        G: Input NetworkX graph
        weight: Edge attribute to use for weighted metrics. If None,
                treats all edges equally.
    
    Returns:
        Dictionary containing:
        - Basic properties:
          - n_nodes: Number of nodes
          - n_edges: Number of edges
          - density: Edge density (0 to 1)
        - Component structure:
          - n_components: Number of connected components
          - largest_component_size: Size of largest component
          - largest_component_fraction: Fraction of nodes in largest component
        - Clustering:
          - transitivity: Global clustering coefficient (0 to 1)
          - avg_clustering: Average local clustering coefficient
        - Path metrics (for largest component if disconnected):
          - avg_shortest_path: Average shortest path length
          - diameter: Maximum shortest path length
          - radius: Minimum eccentricity
        - Degree metrics:
          - avg_degree: Average node degree
          - degree_assortativity: Degree assortativity coefficient (-1 to 1)
    
    Examples:
        >>> G = correlation_to_graph(corr_matrix, threshold=0.5)
        >>> stats = compute_network_stats(G, weight='weight')
        >>> 
        >>> print(f"Density: {stats['density']:.3f}")
        >>> print(f"Clustering: {stats['transitivity']:.3f}")
        >>> print(f"Avg path length: {stats['avg_shortest_path']:.3f}")
    
    Notes:
        - For disconnected graphs, path metrics computed on largest component
        - Diameter and radius can be slow for large graphs
        - Assortativity measures mixing by degree (positive = high-degree nodes
          connect to other high-degree nodes)
    """
    stats = {}
    
    # Basic properties
    n_nodes = G.number_of_nodes()
    n_edges = G.number_of_edges()
    
    stats['n_nodes'] = n_nodes
    stats['n_edges'] = n_edges
    
    if n_nodes == 0:
        # Return minimal stats for empty graph
        return _empty_graph_stats()
    
    # Density
    stats['density'] = nx.density(G)
    
    # Component structure
    if nx.is_connected(G):
        stats['n_components'] = 1
        stats['largest_component_size'] = n_nodes
        stats['largest_component_fraction'] = 1.0
        G_largest = G
    else:
        components = list(nx.connected_components(G))
        stats['n_components'] = len(components)
        largest_component = max(components, key=len)
        stats['largest_component_size'] = len(largest_component)
        stats['largest_component_fraction'] = len(largest_component) / n_nodes
        G_largest = G.subgraph(largest_component).copy()
    
    # Clustering coefficients
    if n_edges > 0:
        stats['transitivity'] = nx.transitivity(G)
        stats['avg_clustering'] = nx.average_clustering(G, weight=weight)
    else:
        stats['transitivity'] = 0.0
        stats['avg_clustering'] = 0.0
    
    # Path metrics (computed on largest component)
    if G_largest.number_of_edges() > 0:
        try:
            stats['avg_shortest_path'] = nx.average_shortest_path_length(
                G_largest, weight=weight
            )
        except nx.NetworkXError:
            stats['avg_shortest_path'] = None
        
        try:
            stats['diameter'] = nx.diameter(G_largest)
            stats['radius'] = nx.radius(G_largest)
        except nx.NetworkXError:
            stats['diameter'] = None
            stats['radius'] = None
    else:
        stats['avg_shortest_path'] = None
        stats['diameter'] = None
        stats['radius'] = None
    
    # Degree statistics
    degrees = [d for _, d in G.degree()]
    stats['avg_degree'] = np.mean(degrees) if degrees else 0.0
    stats['min_degree'] = np.min(degrees) if degrees else 0
    stats['max_degree'] = np.max(degrees) if degrees else 0
    stats['std_degree'] = np.std(degrees) if degrees else 0.0
    
    # Degree assortativity
    if n_edges > 0:
        try:
            # Suppress numpy warnings for division by zero (happens when all degrees are equal)
            import warnings
            with warnings.catch_warnings():
                warnings.filterwarnings('ignore', 'invalid value encountered in scalar divide')
                assortativity = nx.degree_assortativity_coefficient(G)
            
            # Check if result is NaN (happens when degree variance is 0)
            if np.isnan(assortativity):
                stats['degree_assortativity'] = None
            else:
                stats['degree_assortativity'] = assortativity
        except (nx.NetworkXError, ZeroDivisionError):
            stats['degree_assortativity'] = None
    else:
        stats['degree_assortativity'] = None
    
    return stats


def _empty_graph_stats() -> Dict[str, Any]:
    """Return minimal stats for empty graph."""
    return {
        'n_nodes': 0,
        'n_edges': 0,
        'density': 0.0,
        'n_components': 0,
        'largest_component_size': 0,
        'largest_component_fraction': 0.0,
        'transitivity': 0.0,
        'avg_clustering': 0.0,
        'avg_shortest_path': None,
        'diameter': None,
        'radius': None,
        'avg_degree': 0.0,
        'min_degree': 0,
        'max_degree': 0,
        'std_degree': 0.0,
        'degree_assortativity': None
    }


def compute_temporal_metrics(
    graphs_over_time: Dict[Any, nx.Graph],
    weight: Optional[str] = None
) -> pd.DataFrame:
    """
    Compute network metrics over time.
    
    Tracks how network structure evolves across multiple time periods,
    useful for identifying regime changes and structural shifts.
    
    Args:
        graphs_over_time: Dictionary mapping timestamps to NetworkX graphs
                         e.g., {date: graph, ...}
        weight: Edge attribute to use for weighted metrics
    
    Returns:
        DataFrame with timestamps as index and metrics as columns:
        - All metrics from compute_network_stats()
        - One row per timestamp
        - Easy to plot for temporal analysis
    
    Examples:
        >>> # Create rolling correlation networks
        >>> rolling_corr = compute_rolling_correlation(returns, window=60)
        >>> graphs = {
        ...     ts: correlation_to_graph(corr, threshold=0.5)
        ...     for ts, corr in rolling_corr.items()
        ... }
        >>> 
        >>> # Compute temporal metrics
        >>> metrics_df = compute_temporal_metrics(graphs, weight='weight')
        >>> 
        >>> # Plot evolution
        >>> metrics_df[['density', 'transitivity', 'avg_shortest_path']].plot()
        >>> plt.title('Network Structure Evolution')
        >>> 
        >>> # Identify compression events
        >>> high_density = metrics_df[metrics_df['density'] > 0.5]
        >>> print(f"High density periods: {high_density.index.tolist()}")
    
    Notes:
        - Useful for detecting market stress (network compression)
        - Can identify regime changes in correlation structure
        - Computationally expensive for many timestamps or large graphs
        - Consider subsampling timestamps for exploratory analysis
    """
    if not graphs_over_time:
        return pd.DataFrame()
    
    # Compute stats for each timestamp
    temporal_stats = []
    timestamps = []
    
    for timestamp, G in graphs_over_time.items():
        stats = compute_network_stats(G, weight=weight)
        stats['timestamp'] = timestamp
        temporal_stats.append(stats)
        timestamps.append(timestamp)
    
    # Convert to DataFrame
    df = pd.DataFrame(temporal_stats)
    df = df.set_index('timestamp')
    
    # Sort by timestamp
    df = df.sort_index()
    
    return df


def detect_regime_changes(
    metrics_df: pd.DataFrame,
    metric: str = 'density',
    threshold: Optional[float] = None,
    percentile: float = 90
) -> List[Any]:
    """
    Detect periods of unusual network structure.
    
    Identifies timestamps where a metric exceeds a threshold, which can
    indicate structural regime changes (e.g., market stress, sector rotation).
    
    Args:
        metrics_df: Output from compute_temporal_metrics()
        metric: Name of metric to analyze (e.g., 'density', 'transitivity')
        threshold: Absolute threshold value. If None, uses percentile.
        percentile: Percentile threshold (0-100) if threshold is None
    
    Returns:
        List of timestamps where metric exceeds threshold
    
    Examples:
        >>> metrics_df = compute_temporal_metrics(graphs)
        >>> 
        >>> # Find high-density periods (network compression)
        >>> high_density_dates = detect_regime_changes(
        ...     metrics_df, metric='density', percentile=95
        ... )
        >>> print(f"Network compression events: {high_density_dates}")
        >>> 
        >>> # Find low-transitivity periods (weak clustering)
        >>> low_clustering_dates = detect_regime_changes(
        ...     metrics_df, metric='transitivity', threshold=0.2
        ... )
    
    Notes:
        - High density often indicates market stress (all stocks moving together)
        - Low transitivity might indicate sector rotation
        - Diameter changes can indicate network fragmentation
    """
    if metric not in metrics_df.columns:
        raise ValueError(
            f"Metric '{metric}' not found in DataFrame. "
            f"Available metrics: {metrics_df.columns.tolist()}"
        )
    
    # Determine threshold
    if threshold is None:
        threshold = np.percentile(metrics_df[metric].dropna(), percentile)
    
    # Find timestamps exceeding threshold
    regime_change_mask = metrics_df[metric] > threshold
    regime_change_timestamps = metrics_df[regime_change_mask].index.tolist()
    
    return regime_change_timestamps


def compare_network_states(
    G1: nx.Graph,
    G2: nx.Graph,
    weight: Optional[str] = None,
    labels: tuple = ('Network 1', 'Network 2')
) -> Dict[str, Dict[str, Any]]:
    """
    Compare statistics between two network states.
    
    Useful for comparing:
    - Same network at different times
    - Different filtering methods (threshold vs MST vs PMFG)
    - Different markets or sectors
    
    Args:
        G1: First NetworkX graph
        G2: Second NetworkX graph
        weight: Edge attribute to use for weighted metrics
        labels: Tuple of (label1, label2) for display
    
    Returns:
        Dictionary with keys for each network label, containing their stats
    
    Examples:
        >>> # Compare network before and after financial crisis
        >>> G_2007 = correlation_to_graph(corr_2007, threshold=0.5)
        >>> G_2008 = correlation_to_graph(corr_2008, threshold=0.5)
        >>> comparison = compare_network_states(
        ...     G_2007, G_2008, 
        ...     labels=('2007', '2008')
        ... )
        >>> 
        >>> print(f"Density 2007: {comparison['2007']['density']:.3f}")
        >>> print(f"Density 2008: {comparison['2008']['density']:.3f}")
    """
    stats1 = compute_network_stats(G1, weight=weight)
    stats2 = compute_network_stats(G2, weight=weight)
    
    return {
        labels[0]: stats1,
        labels[1]: stats2
    }


def print_network_comparison(
    comparison: Dict[str, Dict[str, Any]]
) -> None:
    """
    Print human-readable comparison of network statistics.
    
    Args:
        comparison: Output from compare_network_states()
    
    Examples:
        >>> comparison = compare_network_states(G1, G2, labels=('Before', 'After'))
        >>> print_network_comparison(comparison)
    """
    labels = list(comparison.keys())
    
    print(f"\n{'='*70}")
    print(f"Network Comparison: {labels[0]} vs {labels[1]}")
    print(f"{'='*70}\n")
    
    # Define metrics to display
    display_metrics = [
        ('n_nodes', 'Nodes'),
        ('n_edges', 'Edges'),
        ('density', 'Density'),
        ('n_components', 'Components'),
        ('transitivity', 'Transitivity'),
        ('avg_clustering', 'Avg Clustering'),
        ('avg_shortest_path', 'Avg Path Length'),
        ('diameter', 'Diameter'),
        ('avg_degree', 'Avg Degree'),
        ('degree_assortativity', 'Degree Assortativity')
    ]
    
    for metric_key, metric_name in display_metrics:
        val1 = comparison[labels[0]].get(metric_key)
        val2 = comparison[labels[1]].get(metric_key)
        
        # Format values
        if val1 is None:
            val1_str = "N/A"
        elif isinstance(val1, int):
            val1_str = f"{val1}"
        elif isinstance(val1, float):
            val1_str = f"{val1:.4f}"
        else:
            val1_str = str(val1)
        
        if val2 is None:
            val2_str = "N/A"
        elif isinstance(val2, int):
            val2_str = f"{val2}"
        elif isinstance(val2, float):
            val2_str = f"{val2:.4f}"
        else:
            val2_str = str(val2)
        
        # Calculate change if both values are numeric
        change_str = ""
        if val1 is not None and val2 is not None and not isinstance(val1, str):
            if val1 != 0:
                change_pct = ((val2 - val1) / val1) * 100
                change_str = f" ({change_pct:+.1f}%)"
        
        print(f"{metric_name:25s} {val1_str:12s} → {val2_str:12s}{change_str}")
    
    print(f"\n{'='*70}\n")


def compute_degree_distribution(
    G: nx.Graph
) -> pd.DataFrame:
    """
    Compute degree distribution of the network.
    
    Args:
        G: Input NetworkX graph
    
    Returns:
        DataFrame with columns:
        - degree: Degree value
        - count: Number of nodes with that degree
        - fraction: Fraction of nodes with that degree
    
    Examples:
        >>> G = correlation_to_graph(corr_matrix, threshold=0.5)
        >>> degree_dist = compute_degree_distribution(G)
        >>> 
        >>> # Plot degree distribution
        >>> degree_dist.plot(x='degree', y='fraction', kind='bar')
        >>> plt.title('Degree Distribution')
        >>> plt.xlabel('Degree')
        >>> plt.ylabel('Fraction of Nodes')
    """
    degrees = [d for _, d in G.degree()]
    
    if not degrees:
        return pd.DataFrame(columns=['degree', 'count', 'fraction'])
    
    # Count occurrences
    unique_degrees, counts = np.unique(degrees, return_counts=True)
    
    # Create DataFrame
    df = pd.DataFrame({
        'degree': unique_degrees,
        'count': counts,
        'fraction': counts / len(degrees)
    })
    
    return df


def print_metrics_summary(
    G: nx.Graph,
    weight: Optional[str] = None,
    name: str = "Network"
) -> None:
    """
    Print comprehensive summary of network metrics.
    
    Args:
        G: Input NetworkX graph
        weight: Edge attribute to use for weighted metrics
        name: Name of network for display
    
    Examples:
        >>> G = correlation_to_graph(corr_matrix, threshold=0.5)
        >>> print_metrics_summary(G, weight='weight', name="Stock Correlation Network")
    """
    stats = compute_network_stats(G, weight=weight)
    
    print(f"\n{'='*70}")
    print(f"{name} - Network Statistics")
    print(f"{'='*70}\n")
    
    print("BASIC PROPERTIES:")
    print(f"  Nodes: {stats['n_nodes']}")
    print(f"  Edges: {stats['n_edges']}")
    print(f"  Density: {stats['density']:.4f}")
    print()
    
    print("COMPONENT STRUCTURE:")
    print(f"  Components: {stats['n_components']}")
    print(f"  Largest component: {stats['largest_component_size']} nodes "
          f"({stats['largest_component_fraction']:.1%})")
    print()
    
    print("CLUSTERING:")
    print(f"  Transitivity (global): {stats['transitivity']:.4f}")
    print(f"  Avg clustering (local): {stats['avg_clustering']:.4f}")
    print()
    
    print("PATH METRICS:")
    if stats['avg_shortest_path'] is not None:
        print(f"  Avg shortest path: {stats['avg_shortest_path']:.4f}")
    else:
        print(f"  Avg shortest path: N/A (disconnected)")
    
    if stats['diameter'] is not None:
        print(f"  Diameter: {stats['diameter']}")
        print(f"  Radius: {stats['radius']}")
    else:
        print(f"  Diameter: N/A (disconnected or no edges)")
    print()
    
    print("DEGREE STATISTICS:")
    print(f"  Average: {stats['avg_degree']:.2f}")
    print(f"  Range: [{stats['min_degree']}, {stats['max_degree']}]")
    print(f"  Std dev: {stats['std_degree']:.2f}")
    
    if stats['degree_assortativity'] is not None:
        print(f"  Assortativity: {stats['degree_assortativity']:.4f}")
        if stats['degree_assortativity'] > 0:
            print(f"    → Assortative (high-degree connects to high-degree)")
        elif stats['degree_assortativity'] < 0:
            print(f"    → Disassortative (high-degree connects to low-degree)")
    else:
        print(f"  Assortativity: N/A")
    
    print(f"\n{'='*70}\n")
