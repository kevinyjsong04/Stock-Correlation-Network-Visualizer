"""
Community detection algorithms for network analysis.

This module provides functions to detect communities in correlation networks
using the Leiden algorithm and evaluate community quality.
"""

import networkx as nx
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
import warnings

# Try to import community detection libraries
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
    """
    Detect communities using the Leiden algorithm.
    
    The Leiden algorithm is an improved version of the Louvain method that
    guarantees well-connected communities and faster convergence.
    
    For correlation networks, communities represent groups of stocks that
    move together more strongly than with stocks in other communities.
    
    References:
        Traag, V.A., Waltman, L. & van Eck, N.J. (2019).
        "From Louvain to Leiden: guaranteeing well-connected communities."
        Scientific Reports, 9, 5233.
    
    Args:
        G: Input NetworkX graph
        resolution: Resolution parameter (higher = more communities)
                   Default 1.0. Try 0.5-2.0 for different granularities.
        weight_attribute: Edge attribute to use as weight. For correlation
                         networks, use 'correlation' to weight by correlation
                         strength. If None, uses unweighted.
        n_iterations: Number of iterations for refinement (default: 2)
        seed: Random seed for reproducibility
    
    Returns:
        Dictionary mapping node IDs to community IDs (0-indexed integers)
    
    Raises:
        ImportError: If leidenalg or igraph not installed
        ValueError: If graph is empty or has no edges
    
    Examples:
        >>> G = correlation_to_graph(corr_matrix, threshold=0.5)
        >>> communities = detect_communities_leiden(G, resolution=1.0)
        >>> 
        >>> # Analyze communities
        >>> n_communities = len(set(communities.values()))
        >>> print(f"Found {n_communities} communities")
        >>> 
        >>> # Try different resolutions
        >>> communities_fine = detect_communities_leiden(G, resolution=2.0)  # More communities
        >>> communities_coarse = detect_communities_leiden(G, resolution=0.5)  # Fewer communities
    
    Notes:
        - Leiden is faster and more accurate than Louvain
        - For weighted networks, use positive weights (correlations work well)
        - Resolution parameter controls community size vs number trade-off
        - Results may vary slightly across runs (use seed for reproducibility)
        - Runtime: typically O(n log n) for sparse networks
    """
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
    
    # Convert NetworkX graph to igraph
    G_ig, node_mapping = _networkx_to_igraph(G, weight_attribute=weight_attribute)
    
    # Set up partition type (CPM is recommended for weighted graphs)
    if weight_attribute is not None and G_ig.es['weight']:
        # Use CPM (Constant Potts Model) for weighted graphs
        partition = la.find_partition(
            G_ig,
            la.CPMVertexPartition,
            weights='weight',
            resolution_parameter=resolution,
            n_iterations=n_iterations,
            seed=seed
        )
    else:
        # Use RBC (Reichardt-Bornholdt's Constant) for unweighted
        partition = la.find_partition(
            G_ig,
            la.RBConfigurationVertexPartition,
            resolution_parameter=resolution,
            n_iterations=n_iterations,
            seed=seed
        )
    
    # Convert back to NetworkX node IDs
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
    """
    Convert NetworkX graph to igraph format.
    
    Args:
        G: NetworkX graph
        weight_attribute: Edge attribute to use as weight
    
    Returns:
        Tuple of (igraph.Graph, node_mapping)
        - node_mapping: list mapping igraph indices to NetworkX node IDs
    """
    # Create node mapping (igraph uses integer indices)
    node_mapping = list(G.nodes())
    node_to_idx = {node: idx for idx, node in enumerate(node_mapping)}
    
    # Create edge list with integer indices
    edges = [(node_to_idx[u], node_to_idx[v]) for u, v in G.edges()]
    
    # Create igraph graph
    G_ig = ig.Graph(n=len(node_mapping), edges=edges, directed=False)
    
    # Add weights if specified
    if weight_attribute is not None:
        weights = []
        for u, v in G.edges():
            weight = G[u][v].get(weight_attribute, 1.0)
            # Ensure positive weights for community detection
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
    """
    Compute modularity Q of a community partition.
    
    Modularity measures the strength of division of a network into communities.
    Values range from -0.5 to 1.0:
    - Q > 0.3: Strong community structure
    - Q > 0.5: Very strong community structure
    - Q < 0: Worse than random
    
    Args:
        G: NetworkX graph
        communities: Dictionary mapping node IDs to community IDs
        weight: Edge attribute to use as weight
    
    Returns:
        Modularity Q value
    
    Examples:
        >>> communities = detect_communities_leiden(G)
        >>> modularity = compute_modularity(G, communities, weight='correlation')
        >>> print(f"Modularity Q = {modularity:.3f}")
    
    Notes:
        - Higher modularity indicates stronger community structure
        - Modularity has resolution limit (may miss small communities)
        - Weighted modularity accounts for edge importance
    """
    if G.number_of_nodes() == 0:
        return 0.0
    
    if G.number_of_edges() == 0:
        return 0.0
    
    # Convert communities dict to list of sets (NetworkX format)
    community_sets = {}
    for node, comm_id in communities.items():
        if comm_id not in community_sets:
            community_sets[comm_id] = set()
        community_sets[comm_id].add(node)
    
    community_list = list(community_sets.values())
    
    # Compute modularity using NetworkX
    modularity = nx.community.modularity(G, community_list, weight=weight)
    
    return modularity


def compute_nmi(
    communities1: Dict[str, int],
    communities2: Dict[str, int]
) -> float:
    """
    Compute Normalized Mutual Information (NMI) between two partitions.
    
    NMI measures similarity between two community assignments:
    - NMI = 1.0: Perfect agreement
    - NMI = 0.0: No better than random
    - Higher values indicate more similar partitions
    
    Useful for:
    - Comparing detected communities with known sectors
    - Measuring community stability over time
    - Evaluating different detection methods
    
    Args:
        communities1: First community assignment
        communities2: Second community assignment (e.g., ground truth sectors)
    
    Returns:
        NMI value between 0 and 1
    
    Examples:
        >>> # Compare with known sectors
        >>> communities = detect_communities_leiden(G)
        >>> sectors = {node: G.nodes[node]['sector'] for node in G.nodes()}
        >>> nmi = compute_nmi(communities, sectors)
        >>> print(f"NMI with sectors: {nmi:.3f}")
        >>> 
        >>> # Track stability over time
        >>> communities_t1 = detect_communities_leiden(G_t1)
        >>> communities_t2 = detect_communities_leiden(G_t2)
        >>> stability = compute_nmi(communities_t1, communities_t2)
    
    Notes:
        - NMI is symmetric: NMI(A, B) = NMI(B, A)
        - NMI corrects for chance agreement
        - Works even if partitions have different numbers of communities
    """
    from sklearn.metrics import normalized_mutual_info_score
    
    # Get common nodes
    common_nodes = set(communities1.keys()) & set(communities2.keys())
    
    if len(common_nodes) == 0:
        return 0.0
    
    # Create aligned arrays
    labels1 = [communities1[node] for node in common_nodes]
    labels2 = [communities2[node] for node in common_nodes]
    
    # Compute NMI
    nmi = normalized_mutual_info_score(labels1, labels2, average_method='arithmetic')
    
    return nmi


def compute_sector_alignment(
    communities: Dict[str, int],
    sectors: Dict[str, str]
) -> Dict[str, Any]:
    """
    Compute alignment between detected communities and known sectors.
    
    Analyzes how well detected communities correspond to actual market sectors.
    Useful for validating that community detection captures real structure.
    
    Args:
        communities: Detected community assignments
        sectors: Known sector assignments (e.g., GICS sectors)
    
    Returns:
        Dictionary containing:
        - nmi: Normalized Mutual Information with sectors
        - purity: Average purity of communities
        - dominant_sector_per_community: Most common sector in each community
        - community_sector_distribution: Distribution of sectors per community
    
    Examples:
        >>> communities = detect_communities_leiden(G)
        >>> sectors = {node: G.nodes[node]['sector'] for node in G.nodes()}
        >>> alignment = compute_sector_alignment(communities, sectors)
        >>> 
        >>> print(f"NMI with sectors: {alignment['nmi']:.3f}")
        >>> print(f"Average purity: {alignment['purity']:.3f}")
        >>> print("Dominant sectors per community:")
        >>> for comm_id, sector in alignment['dominant_sector_per_community'].items():
        ...     print(f"  Community {comm_id}: {sector}")
    
    Notes:
        - High NMI (>0.5) suggests communities capture sector structure
        - High purity means communities are sector-homogeneous
        - Lower values suggest communities capture other factors (correlations, etc.)
    """
    # Compute NMI
    nmi = compute_nmi(communities, sectors)
    
    # Get common nodes
    common_nodes = set(communities.keys()) & set(sectors.keys())
    
    # Group nodes by community
    community_members = {}
    for node in common_nodes:
        comm_id = communities[node]
        if comm_id not in community_members:
            community_members[comm_id] = []
        community_members[comm_id].append(node)
    
    # Analyze each community
    dominant_sector = {}
    sector_distribution = {}
    purities = []
    
    for comm_id, members in community_members.items():
        # Count sectors in this community
        sector_counts = {}
        for node in members:
            sector = sectors[node]
            sector_counts[sector] = sector_counts.get(sector, 0) + 1
        
        # Find dominant sector
        dominant = max(sector_counts.items(), key=lambda x: x[1])
        dominant_sector[comm_id] = dominant[0]
        
        # Compute purity (fraction belonging to dominant sector)
        purity = dominant[1] / len(members)
        purities.append(purity)
        
        # Store distribution
        sector_distribution[comm_id] = sector_counts
    
    # Average purity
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
    """
    Compute stability of communities between two time periods.
    
    Measures how much community structure persists over time using NMI.
    High stability suggests persistent market structure.
    
    Args:
        communities_t1: Community assignments at time t1
        communities_t2: Community assignments at time t2
    
    Returns:
        NMI value indicating stability (0 = no persistence, 1 = perfect persistence)
    
    Examples:
        >>> # Detect communities at two time points
        >>> G_2015 = correlation_to_graph(corr_2015, threshold=0.5)
        >>> G_2016 = correlation_to_graph(corr_2016, threshold=0.5)
        >>> 
        >>> communities_2015 = detect_communities_leiden(G_2015)
        >>> communities_2016 = detect_communities_leiden(G_2016)
        >>> 
        >>> stability = compute_community_stability(communities_2015, communities_2016)
        >>> print(f"Community stability: {stability:.3f}")
    
    Notes:
        - Useful for identifying regime changes
        - Low stability may indicate market stress or structural shifts
        - Consider using same resolution parameter for both time periods
    """
    return compute_nmi(communities_t1, communities_t2)


def characterize_communities(
    G: nx.Graph,
    communities: Dict[str, int],
    node_attributes: Optional[pd.DataFrame] = None
) -> pd.DataFrame:
    """
    Generate comprehensive characterization of detected communities.
    
    Analyzes size, composition, and properties of each community to
    understand what the communities represent.
    
    Args:
        G: NetworkX graph
        communities: Community assignments
        node_attributes: Optional DataFrame with node attributes (sector, market cap, etc.)
                        Index should be node IDs
    
    Returns:
        DataFrame with one row per community containing:
        - size: Number of nodes
        - internal_edges: Edges within community
        - external_edges: Edges to other communities
        - internal_density: Density of internal edges
        - avg_degree: Average degree of nodes in community
        - If node_attributes provided:
          - dominant_sector: Most common sector
          - avg_market_cap: Average market cap
          - Other attribute summaries
    
    Examples:
        >>> communities = detect_communities_leiden(G)
        >>> 
        >>> # Basic characterization
        >>> char = characterize_communities(G, communities)
        >>> print(char[['size', 'internal_density', 'avg_degree']])
        >>> 
        >>> # With node attributes
        >>> attributes = pd.DataFrame({
        ...     'sector': [G.nodes[n]['sector'] for n in G.nodes()],
        ...     'market_cap': [G.nodes[n]['market_cap'] for n in G.nodes()]
        ... }, index=G.nodes())
        >>> char = characterize_communities(G, communities, attributes)
        >>> print(char[['size', 'dominant_sector', 'avg_market_cap']])
    """
    # Group nodes by community
    community_members = {}
    for node, comm_id in communities.items():
        if comm_id not in community_members:
            community_members[comm_id] = []
        community_members[comm_id].append(node)
    
    # Analyze each community
    results = []
    
    for comm_id, members in community_members.items():
        # Create subgraph for this community
        subgraph = G.subgraph(members)
        
        # Count internal and external edges
        internal_edges = subgraph.number_of_edges()
        external_edges = 0
        for node in members:
            for neighbor in G.neighbors(node):
                if neighbor not in members:
                    external_edges += 1
        external_edges = external_edges // 2  # Each edge counted twice
        
        # Compute internal density
        n = len(members)
        max_internal_edges = n * (n - 1) / 2 if n > 1 else 0
        internal_density = internal_edges / max_internal_edges if max_internal_edges > 0 else 0
        
        # Average degree within community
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
        
        # Add node attribute summaries if provided
        if node_attributes is not None:
            # Filter to community members
            comm_attrs = node_attributes.loc[node_attributes.index.isin(members)]
            
            for col in comm_attrs.columns:
                if comm_attrs[col].dtype == 'object':
                    # Categorical: find most common
                    if len(comm_attrs) > 0:
                        mode_val = comm_attrs[col].mode()
                        result[f'dominant_{col}'] = mode_val.iloc[0] if len(mode_val) > 0 else None
                else:
                    # Numerical: compute average
                    result[f'avg_{col}'] = comm_attrs[col].mean()
        
        results.append(result)
    
    # Create DataFrame
    df = pd.DataFrame(results)
    df = df.sort_values('size', ascending=False)
    
    return df


def print_community_summary(
    G: nx.Graph,
    communities: Dict[str, int],
    node_attributes: Optional[pd.DataFrame] = None,
    top_n: int = 10
) -> None:
    """
    Print human-readable summary of detected communities.
    
    Args:
        G: NetworkX graph
        communities: Community assignments
        node_attributes: Optional node attributes DataFrame
        top_n: Number of largest communities to display
    
    Examples:
        >>> communities = detect_communities_leiden(G)
        >>> print_community_summary(G, communities, node_attributes=attributes, top_n=5)
    """
    # Characterize communities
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
    
    # Display columns to show
    display_cols = ['community_id', 'size', 'internal_density', 'avg_degree']
    if node_attributes is not None:
        for col in node_attributes.columns:
            if col in ['sector', 'industry']:
                display_cols.append(f'dominant_{col}')
            elif col in ['market_cap', 'volume']:
                display_cols.append(f'avg_{col}')
    
    # Filter to available columns
    display_cols = [col for col in display_cols if col in char.columns]
    
    # Show top communities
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

