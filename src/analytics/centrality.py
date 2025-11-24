
import networkx as nx
import numpy as np
from typing import Dict, Optional, List, Tuple
import warnings

def compute_degree_centrality(
    G: nx.Graph,
    normalized: bool = True
) -> Dict[str, float]:
    if G.number_of_nodes() == 0:
        return {}


    if normalized:
        return nx.degree_centrality(G)
    else:

        return dict(G.degree())

def compute_betweenness_centrality(
    G: nx.Graph,
    normalized: bool = True,
    k: Optional[int] = None,
    weight: Optional[str] = None
) -> Dict[str, float]:
    if G.number_of_nodes() == 0:
        return {}

    if G.number_of_edges() == 0:

        return {node: 0.0 for node in G.nodes()}


    if weight is not None:
        sample_edge = list(G.edges(data=True))[0]
        if weight not in sample_edge[2]:
            raise ValueError(
                f"Weight attribute '{weight}' not found in edges. "
                f"Available attributes: {list(sample_edge[2].keys())}"
            )


    if k is not None:

        if k > G.number_of_nodes():
            warnings.warn(
                f"k={k} is larger than number of nodes ({G.number_of_nodes()}). "
                f"Using exact computation instead.",
                UserWarning
            )
            k = None

    if k is not None:

        centrality = nx.betweenness_centrality(
            G,
            k=k,
            normalized=normalized,
            weight=weight
        )
    else:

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
    if G.number_of_nodes() == 0:
        return {}

    if G.number_of_edges() == 0:

        n = G.number_of_nodes()
        return {node: 1.0 / np.sqrt(n) for node in G.nodes()}


    if weight is not None:
        sample_edge = list(G.edges(data=True))[0]
        if weight not in sample_edge[2]:
            raise ValueError(
                f"Weight attribute '{weight}' not found in edges. "
                f"Available attributes: {list(sample_edge[2].keys())}"
            )


    if not nx.is_connected(G):
        warnings.warn(
            "Graph is disconnected. Computing eigenvector centrality for largest component only. "
            "Other nodes will have centrality 0.",
            UserWarning
        )


        components = list(nx.connected_components(G))
        largest_component = max(components, key=len)
        G_component = G.subgraph(largest_component).copy()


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


        centrality = {node: 0.0 for node in G.nodes()}
        centrality.update(centrality_component)

        return centrality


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
    return sorted(centrality.items(), key=lambda x: x[1], reverse=True)[:n]

def print_centrality_summary(
    G: nx.Graph,
    centralities: Dict[str, Dict[str, float]],
    n_top: int = 5,
    node_attributes: Optional[Dict[str, str]] = None
) -> None:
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

            if node_attributes is not None and node in node_attributes:
                attr_str = f" ({node_attributes[node]})"
            elif G.nodes.get(node):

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