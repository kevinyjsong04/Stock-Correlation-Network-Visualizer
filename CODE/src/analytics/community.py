
import networkx as nx
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
import warnings


try:
    import igraph as ig
    import leidenalg as la
    LEIDEN_AVAILABLE = True
except ImportError:
    LEIDEN_AVAILABLE = False
    warnings.warn(
        "leidenalg and/or igraph not installed. "
        "Install with: pip install leidenalg python-igraph",
        ImportWarning
    )

def detect_communities_leiden(
    G: nx.Graph,
    resolution: float = 1.0,
    weight_attribute: Optional[str] = None,
    n_iterations: int = 2,
    seed: Optional[int] = None
) -> Dict[str, int]:
    if not LEIDEN_AVAILABLE:
        raise ImportError(
            "leidenalg and python-igraph are required for community detection. "
            "Install with: pip install leidenalg python-igraph"
        )

    if G.number_of_nodes() == 0:
        raise ValueError("Cannot detect communities in empty graph")

    if G.number_of_edges() == 0:
        warnings.warn(
            "Graph has no edges. Each node will be its own community.",
            UserWarning
        )
        return {node: i for i, node in enumerate(G.nodes())}


    G_ig, node_mapping = _networkx_to_igraph(G, weight_attribute=weight_attribute)


    if weight_attribute is not None and G_ig.es['weight']:

        partition = la.find_partition(
            G_ig,
            la.CPMVertexPartition,
            weights='weight',
            resolution_parameter=resolution,
            n_iterations=n_iterations,
            seed=seed
        )
    else:

        partition = la.find_partition(
            G_ig,
            la.RBConfigurationVertexPartition,
            resolution_parameter=resolution,
            n_iterations=n_iterations,
            seed=seed
        )


    communities = {}
    for community_id, members in enumerate(partition):
        for node_idx in members:
            node_id = node_mapping[node_idx]
            communities[node_id] = community_id

    return communities

def _networkx_to_igraph(
    G: nx.Graph,
    weight_attribute: Optional[str] = None
) -> Tuple[Any, List[Any]]:

    node_mapping = list(G.nodes())
    node_to_idx = {node: idx for idx, node in enumerate(node_mapping)}


    edges = [(node_to_idx[u], node_to_idx[v]) for u, v in G.edges()]


    G_ig = ig.Graph(n=len(node_mapping), edges=edges, directed=False)


    if weight_attribute is not None:
        weights = []
        for u, v in G.edges():
            weight = G[u][v].get(weight_attribute, 1.0)

            if weight < 0:
                warnings.warn(
                    f"Negative weight found for edge ({u}, {v}). "
                    f"Using absolute value for community detection.",
                    UserWarning
                )
                weight = abs(weight)
            weights.append(weight)
        G_ig.es['weight'] = weights

    return G_ig, node_mapping

def compute_modularity(
    G: nx.Graph,
    communities: Dict[str, int],
    weight: Optional[str] = None
) -> float:
    if G.number_of_nodes() == 0:
        return 0.0

    if G.number_of_edges() == 0:
        return 0.0


    community_sets = {}
    for node, comm_id in communities.items():
        if comm_id not in community_sets:
            community_sets[comm_id] = set()
        community_sets[comm_id].add(node)

    community_list = list(community_sets.values())


    modularity = nx.community.modularity(G, community_list, weight=weight)

    return modularity

def compute_nmi(
    communities1: Dict[str, int],
    communities2: Dict[str, int]
) -> float:
    from sklearn.metrics import normalized_mutual_info_score


    common_nodes = set(communities1.keys()) & set(communities2.keys())

    if len(common_nodes) == 0:
        return 0.0


    labels1 = [communities1[node] for node in common_nodes]
    labels2 = [communities2[node] for node in common_nodes]


    nmi = normalized_mutual_info_score(labels1, labels2, average_method='arithmetic')

    return nmi

def compute_sector_alignment(
    communities: Dict[str, int],
    sectors: Dict[str, str]
) -> Dict[str, Any]:

    nmi = compute_nmi(communities, sectors)


    common_nodes = set(communities.keys()) & set(sectors.keys())


    community_members = {}
    for node in common_nodes:
        comm_id = communities[node]
        if comm_id not in community_members:
            community_members[comm_id] = []
        community_members[comm_id].append(node)


    dominant_sector = {}
    sector_distribution = {}
    purities = []

    for comm_id, members in community_members.items():

        sector_counts = {}
        for node in members:
            sector = sectors[node]
            sector_counts[sector] = sector_counts.get(sector, 0) + 1


        dominant = max(sector_counts.items(), key=lambda x: x[1])
        dominant_sector[comm_id] = dominant[0]


        purity = dominant[1] / len(members)
        purities.append(purity)


        sector_distribution[comm_id] = sector_counts


    avg_purity = np.mean(purities) if purities else 0.0

    return {
        'nmi': nmi,
        'purity': avg_purity,
        'dominant_sector_per_community': dominant_sector,
        'community_sector_distribution': sector_distribution
    }

def compute_community_stability(
    communities_t1: Dict[str, int],
    communities_t2: Dict[str, int]
) -> float:
    return compute_nmi(communities_t1, communities_t2)

def characterize_communities(
    G: nx.Graph,
    communities: Dict[str, int],
    node_attributes: Optional[pd.DataFrame] = None
) -> pd.DataFrame:

    community_members = {}
    for node, comm_id in communities.items():
        if comm_id not in community_members:
            community_members[comm_id] = []
        community_members[comm_id].append(node)


    results = []

    for comm_id, members in community_members.items():

        subgraph = G.subgraph(members)


        internal_edges = subgraph.number_of_edges()
        external_edges = 0
        for node in members:
            for neighbor in G.neighbors(node):
                if neighbor not in members:
                    external_edges += 1
        external_edges = external_edges // 2


        n = len(members)
        max_internal_edges = n * (n - 1) / 2 if n > 1 else 0
        internal_density = internal_edges / max_internal_edges if max_internal_edges > 0 else 0


        degrees = [subgraph.degree(node) for node in members]
        avg_degree = np.mean(degrees) if degrees else 0

        result = {
            'community_id': comm_id,
            'size': n,
            'internal_edges': internal_edges,
            'external_edges': external_edges,
            'internal_density': internal_density,
            'avg_degree': avg_degree
        }


        if node_attributes is not None:

            comm_attrs = node_attributes.loc[node_attributes.index.isin(members)]

            for col in comm_attrs.columns:
                if comm_attrs[col].dtype == 'object':

                    if len(comm_attrs) > 0:
                        mode_val = comm_attrs[col].mode()
                        result[f'dominant_{col}'] = mode_val.iloc[0] if len(mode_val) > 0 else None
                else:

                    result[f'avg_{col}'] = comm_attrs[col].mean()

        results.append(result)


    df = pd.DataFrame(results)
    df = df.sort_values('size', ascending=False)

    return df

def print_community_summary(
    G: nx.Graph,
    communities: Dict[str, int],
    node_attributes: Optional[pd.DataFrame] = None,
    top_n: int = 10
) -> None:

    char = characterize_communities(G, communities, node_attributes)

    n_communities = len(char)
    total_nodes = G.number_of_nodes()

    print(f"\n{'='*70}")
    print(f"Community Detection Summary")
    print(f"{'='*70}")
    print(f"Total communities: {n_communities}")
    print(f"Total nodes: {total_nodes}")
    print(f"Average community size: {char['size'].mean():.1f}")
    print(f"Largest community: {char['size'].max()} nodes")
    print(f"Smallest community: {char['size'].min()} nodes")
    print()

    print(f"Top {min(top_n, len(char))} communities by size:")
    print()


    display_cols = ['community_id', 'size', 'internal_density', 'avg_degree']
    if node_attributes is not None:
        for col in node_attributes.columns:
            if col in ['sector', 'industry']:
                display_cols.append(f'dominant_{col}')
            elif col in ['market_cap', 'volume']:
                display_cols.append(f'avg_{col}')


    display_cols = [col for col in display_cols if col in char.columns]


    top_communities = char.head(top_n)
    for _, row in top_communities.iterrows():
        print(f"Community {int(row['community_id'])}:")
        print(f"  Size: {int(row['size'])} nodes")
        print(f"  Internal density: {row['internal_density']:.3f}")
        print(f"  Avg degree: {row['avg_degree']:.2f}")

        if 'dominant_sector' in row:
            print(f"  Dominant sector: {row['dominant_sector']}")
        if 'avg_market_cap' in row and not np.isnan(row['avg_market_cap']):
            print(f"  Avg market cap: ${row['avg_market_cap']:.2f}M")
        print()

    print(f"{'='*70}\n")