
import networkx as nx
import numpy as np
from typing import Optional, Dict, Any, List, Tuple
import warnings

def extract_mst(
    G: nx.Graph,
    weight_attribute: str = 'weight',
    validate: bool = True
) -> nx.Graph:
    if G.number_of_nodes() == 0:
        raise ValueError("Cannot extract MST from empty graph")

    if G.number_of_edges() == 0:
        warnings.warn(
            "Graph has no edges. Returning graph with isolated nodes.",
            UserWarning
        )
        return G.copy()


    if not nx.is_connected(G):
        n_components = nx.number_connected_components(G)
        components = list(nx.connected_components(G))
        largest_component = max(components, key=len)

        warnings.warn(
            f"Graph has {n_components} connected components. "
            f"Extracting MST from largest component ({len(largest_component)} nodes).",
            UserWarning
        )


        G_component = G.subgraph(largest_component).copy()
    else:
        G_component = G


    if G_component.number_of_edges() > 0:
        sample_edge = list(G_component.edges(data=True))[0]
        if weight_attribute not in sample_edge[2]:
            raise ValueError(
                f"Weight attribute '{weight_attribute}' not found in edges. "
                f"Available attributes: {list(sample_edge[2].keys())}"
            )



    mst = nx.minimum_spanning_tree(G_component, weight=weight_attribute)


    if validate:
        _validate_mst(mst, G_component)

    return mst

def _validate_mst(mst: nx.Graph, original_graph: nx.Graph) -> None:
    n_nodes = mst.number_of_nodes()
    n_edges = mst.number_of_edges()


    expected_edges = n_nodes - 1
    if n_edges != expected_edges:
        raise AssertionError(
            f"MST should have exactly {expected_edges} edges for {n_nodes} nodes, "
            f"but has {n_edges} edges"
        )


    if not nx.is_connected(mst):
        n_components = nx.number_connected_components(mst)
        raise AssertionError(
            f"MST should be connected but has {n_components} components"
        )


    try:
        cycle = nx.find_cycle(mst)
        raise AssertionError(f"MST should have no cycles but found cycle: {cycle}")
    except nx.NetworkXNoCycle:

        pass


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


    sample_edge = list(G.edges(data=True))[0]
    if weight_attribute not in sample_edge[2]:
        raise ValueError(
            f"Weight attribute '{weight_attribute}' not found in edges. "
            f"Available attributes: {list(sample_edge[2].keys())}"
        )


    edges_sorted = sorted(
        G.edges(data=True),
        key=lambda x: x[2][weight_attribute]
    )


    pmfg = nx.Graph()
    pmfg.add_nodes_from(G.nodes(data=True))


    max_edges = 3 * (n_nodes - 2) if n_nodes >= 3 else n_nodes - 1


    for u, v, edge_data in edges_sorted:

        pmfg.add_edge(u, v, **edge_data)


        is_planar, _ = nx.check_planarity(pmfg)

        if not is_planar:

            pmfg.remove_edge(u, v)
        elif pmfg.number_of_edges() >= max_edges:

            break


    if validate:
        _validate_pmfg(pmfg, G, max_edges)

    return pmfg

def _validate_pmfg(pmfg: nx.Graph, original_graph: nx.Graph, max_edges: int) -> None:
    n_nodes = pmfg.number_of_nodes()
    n_edges = pmfg.number_of_edges()


    is_planar, _ = nx.check_planarity(pmfg)
    if not is_planar:
        raise AssertionError("PMFG must be planar")


    if n_edges > max_edges:
        raise AssertionError(
            f"PMFG should have at most {max_edges} edges for {n_nodes} nodes, "
            f"but has {n_edges} edges"
        )


    for u, v in pmfg.edges():
        if not original_graph.has_edge(u, v):
            raise AssertionError(
                f"PMFG edge ({u}, {v}) not found in original graph"
            )

def compare_backbones(
    G: nx.Graph,
    weight_attribute: str = 'weight'
) -> Dict[str, Any]:
    from src.analytics.network import get_network_statistics


    mst = extract_mst(G, weight_attribute=weight_attribute, validate=True)
    pmfg = extract_pmfg(G, weight_attribute=weight_attribute, validate=True)


    stats_original = get_network_statistics(G)
    stats_mst = get_network_statistics(mst)
    stats_pmfg = get_network_statistics(pmfg)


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