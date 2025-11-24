
import networkx as nx
import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional
import warnings

def compute_network_stats(
    G: nx.Graph,
    weight: Optional[str] = None
) -> Dict[str, Any]:
    stats = {}


    n_nodes = G.number_of_nodes()
    n_edges = G.number_of_edges()

    stats['n_nodes'] = n_nodes
    stats['n_edges'] = n_edges

    if n_nodes == 0:

        return _empty_graph_stats()


    stats['density'] = nx.density(G)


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


    if n_edges > 0:
        stats['transitivity'] = nx.transitivity(G)
        stats['avg_clustering'] = nx.average_clustering(G, weight=weight)
    else:
        stats['transitivity'] = 0.0
        stats['avg_clustering'] = 0.0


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


    degrees = [d for _, d in G.degree()]
    stats['avg_degree'] = np.mean(degrees) if degrees else 0.0
    stats['min_degree'] = np.min(degrees) if degrees else 0
    stats['max_degree'] = np.max(degrees) if degrees else 0
    stats['std_degree'] = np.std(degrees) if degrees else 0.0


    if n_edges > 0:
        try:

            import warnings
            with warnings.catch_warnings():
                warnings.filterwarnings('ignore', 'invalid value encountered in scalar divide')
                assortativity = nx.degree_assortativity_coefficient(G)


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
    if not graphs_over_time:
        return pd.DataFrame()


    temporal_stats = []
    timestamps = []

    for timestamp, G in graphs_over_time.items():
        stats = compute_network_stats(G, weight=weight)
        stats['timestamp'] = timestamp
        temporal_stats.append(stats)
        timestamps.append(timestamp)


    df = pd.DataFrame(temporal_stats)
    df = df.set_index('timestamp')


    df = df.sort_index()

    return df

def detect_regime_changes(
    metrics_df: pd.DataFrame,
    metric: str = 'density',
    threshold: Optional[float] = None,
    percentile: float = 90
) -> List[Any]:
    if metric not in metrics_df.columns:
        raise ValueError(
            f"Metric '{metric}' not found in DataFrame. "
            f"Available metrics: {metrics_df.columns.tolist()}"
        )


    if threshold is None:
        threshold = np.percentile(metrics_df[metric].dropna(), percentile)


    regime_change_mask = metrics_df[metric] > threshold
    regime_change_timestamps = metrics_df[regime_change_mask].index.tolist()

    return regime_change_timestamps

def compare_network_states(
    G1: nx.Graph,
    G2: nx.Graph,
    weight: Optional[str] = None,
    labels: tuple = ('Network 1', 'Network 2')
) -> Dict[str, Dict[str, Any]]:
    stats1 = compute_network_stats(G1, weight=weight)
    stats2 = compute_network_stats(G2, weight=weight)

    return {
        labels[0]: stats1,
        labels[1]: stats2
    }

def print_network_comparison(
    comparison: Dict[str, Dict[str, Any]]
) -> None:
    labels = list(comparison.keys())

    print(f"\n{'='*70}")
    print(f"Network Comparison: {labels[0]} vs {labels[1]}")
    print(f"{'='*70}\n")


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
    degrees = [d for _, d in G.degree()]

    if not degrees:
        return pd.DataFrame(columns=['degree', 'count', 'fraction'])


    unique_degrees, counts = np.unique(degrees, return_counts=True)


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