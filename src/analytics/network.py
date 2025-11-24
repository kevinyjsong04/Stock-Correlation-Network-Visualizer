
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


    n_nan = corr_matrix.isna().sum().sum()
    if n_nan > 0:
        warnings.warn(
            f"Correlation matrix contains {n_nan} NaN values. "
            f"These will be ignored when creating edges.",
            UserWarning
        )


    G = nx.Graph()


    tickers = corr_matrix.index.tolist()
    G.add_nodes_from(tickers)


    if node_attributes is not None:
        for ticker in tickers:
            if ticker in node_attributes.index:
                attrs = node_attributes.loc[ticker].to_dict()

                attrs = {k: (None if pd.isna(v) else v) for k, v in attrs.items()}
                G.nodes[ticker].update(attrs)


    edges_to_add = []

    if top_k is not None:

        edges_to_add = _select_top_k_edges(corr_matrix, top_k, include_negative)
    else:

        edges_to_add = _select_threshold_edges(corr_matrix, threshold, include_negative)


    for ticker1, ticker2, correlation in edges_to_add:

        if ticker1 == ticker2:
            continue


        if pd.isna(correlation):
            continue


        if distance_transform:




            distance = np.sqrt(2 * (1 - correlation))
            weight = distance
        else:

            weight = abs(correlation)


        sign = 1 if correlation >= 0 else -1


        G.add_edge(
            ticker1,
            ticker2,
            correlation=correlation,
            weight=weight,
            sign=sign
        )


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
    edges = []
    tickers = corr_matrix.index.tolist()


    for i, ticker1 in enumerate(tickers):
        for ticker2 in tickers[i+1:]:
            corr = corr_matrix.loc[ticker1, ticker2]


            if pd.isna(corr):
                continue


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
    selected_edges = set()
    tickers = corr_matrix.index.tolist()

    for ticker in tickers:

        correlations = corr_matrix.loc[ticker].copy()


        correlations = correlations.drop(ticker, errors='ignore')


        if not include_negative:
            correlations = correlations[correlations >= 0]


        correlations = correlations.dropna()


        abs_sorted = correlations.abs().sort_values(ascending=False)
        top_k_tickers = abs_sorted.head(top_k).index.tolist()


        for other_ticker in top_k_tickers:
            edge = tuple(sorted([ticker, other_ticker]))
            corr = correlations[other_ticker]
            selected_edges.add((*edge, corr))

    return list(selected_edges)

def filter_top_k_per_node(
    G: nx.Graph,
    k: int,
    weight_attribute: str = 'weight',
    ascending: bool = True
) -> nx.Graph:
    if k < 1:
        raise ValueError(f"k must be >= 1, got {k}")

    if G.number_of_nodes() == 0:
        warnings.warn("Input graph is empty", UserWarning)
        return G.copy()


    if G.number_of_edges() > 0:
        sample_edge = list(G.edges(data=True))[0]
        if weight_attribute not in sample_edge[2]:
            raise ValueError(f"Weight attribute '{weight_attribute}' not found in edges")


    G_filtered = nx.Graph()
    G_filtered.add_nodes_from(G.nodes(data=True))


    edges_to_add = set()

    for node in G.nodes():

        edges = []
        for neighbor in G.neighbors(node):
            edge_data = G[node][neighbor]
            weight = edge_data.get(weight_attribute, 0)
            edges.append((neighbor, weight, edge_data))


        edges.sort(key=lambda x: x[1], reverse=not ascending)
        top_k_edges = edges[:k]


        for neighbor, weight, edge_data in top_k_edges:
            edge_tuple = tuple(sorted([node, neighbor]))
            edges_to_add.add((edge_tuple, frozenset(edge_data.items())))


    for (node1, node2), edge_data_items in edges_to_add:
        edge_data = dict(edge_data_items)
        G_filtered.add_edge(node1, node2, **edge_data)

    return G_filtered

def get_network_statistics(G: nx.Graph) -> Dict[str, Any]:
    stats = {}


    stats['n_nodes'] = G.number_of_nodes()
    stats['n_edges'] = G.number_of_edges()

    if stats['n_nodes'] > 1:
        stats['density'] = nx.density(G)
    else:
        stats['density'] = 0.0


    components = list(nx.connected_components(G))
    stats['n_components'] = len(components)

    if components:
        stats['largest_component_size'] = len(max(components, key=len))
        stats['largest_component_fraction'] = stats['largest_component_size'] / stats['n_nodes']
    else:
        stats['largest_component_size'] = 0
        stats['largest_component_fraction'] = 0.0


    if stats['n_nodes'] > 0:
        degrees = [d for n, d in G.degree()]
        stats['avg_degree'] = np.mean(degrees)
        stats['max_degree'] = np.max(degrees)
        stats['min_degree'] = np.min(degrees)
    else:
        stats['avg_degree'] = 0
        stats['max_degree'] = 0
        stats['min_degree'] = 0


    if stats['n_nodes'] > 0 and stats['n_edges'] > 0:
        try:
            stats['avg_clustering'] = nx.average_clustering(G)
        except:
            stats['avg_clustering'] = None
    else:
        stats['avg_clustering'] = 0.0


    stats['has_self_loops'] = nx.number_of_selfloops(G) > 0

    return stats

def print_network_summary(G: nx.Graph, name: str = "Network") -> None:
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