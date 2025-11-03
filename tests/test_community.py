"""
Tests for community detection module.
"""

import pytest
import pandas as pd
import numpy as np
import networkx as nx

from src.analytics.network import correlation_to_graph

# Try to import community module
try:
    from src.analytics.community import (
        detect_communities_leiden,
        compute_modularity,
        compute_nmi,
        compute_sector_alignment,
        compute_community_stability,
        characterize_communities,
        print_community_summary,
        LEIDEN_AVAILABLE
    )
    TESTS_CAN_RUN = LEIDEN_AVAILABLE
except ImportError:
    TESTS_CAN_RUN = False

# Skip all tests if leidenalg not available
pytestmark = pytest.mark.skipif(
    not TESTS_CAN_RUN,
    reason="leidenalg and/or python-igraph not installed"
)


@pytest.fixture
def sample_corr_matrix():
    """Create sample correlation matrix for testing."""
    np.random.seed(42)
    tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'JPM', 'BAC', 'WFC', 'GS', 'C']
    random_returns = np.random.randn(10, 100)
    corr_matrix = pd.DataFrame(
        np.corrcoef(random_returns),
        index=tickers,
        columns=tickers
    )
    return corr_matrix


@pytest.fixture
def sample_graph(sample_corr_matrix):
    """Create sample graph for testing."""
    return correlation_to_graph(
        sample_corr_matrix,
        threshold=0.0,
        distance_transform=False
    )


@pytest.fixture
def karate_club_graph():
    """Zachary's karate club graph - classic community detection test case."""
    return nx.karate_club_graph()


@pytest.fixture
def known_community_graph():
    """Create graph with known community structure for testing."""
    # Two dense communities connected by few edges
    G = nx.Graph()
    
    # Community 1: nodes 0-4
    for i in range(5):
        for j in range(i+1, 5):
            G.add_edge(i, j, correlation=0.8)
    
    # Community 2: nodes 5-9
    for i in range(5, 10):
        for j in range(i+1, 10):
            G.add_edge(i, j, correlation=0.8)
    
    # Inter-community edges (sparse)
    G.add_edge(2, 7, correlation=0.2)
    G.add_edge(4, 5, correlation=0.2)
    
    return G


class TestDetectCommunitiesLeiden:
    """Test detect_communities_leiden function."""
    
    def test_basic_detection(self, sample_graph):
        """Test basic community detection."""
        communities = detect_communities_leiden(sample_graph, resolution=1.0)
        
        # Should return dict with all nodes
        assert isinstance(communities, dict)
        assert len(communities) == sample_graph.number_of_nodes()
        assert set(communities.keys()) == set(sample_graph.nodes())
        
        # Community IDs should be non-negative integers
        assert all(isinstance(c, int) and c >= 0 for c in communities.values())
    
    def test_karate_club(self, karate_club_graph):
        """Test on Zachary's karate club graph."""
        communities = detect_communities_leiden(karate_club_graph, resolution=1.0, seed=42)
        
        # Should find at least 2 communities
        n_communities = len(set(communities.values()))
        assert n_communities >= 2
        
        # Should cover all nodes
        assert len(communities) == karate_club_graph.number_of_nodes()
    
    def test_known_structure(self, known_community_graph):
        """Test detection on graph with known community structure."""
        communities = detect_communities_leiden(known_community_graph, resolution=1.0, seed=42)
        
        # Should find 2 communities
        n_communities = len(set(communities.values()))
        assert n_communities == 2
        
        # Check that known communities are mostly together
        comm_0_4 = [communities[i] for i in range(5)]
        comm_5_9 = [communities[i] for i in range(5, 10)]
        
        # Most nodes in 0-4 should be in same community
        from collections import Counter
        counts_1 = Counter(comm_0_4)
        assert max(counts_1.values()) >= 4  # At least 4/5 in same community
        
        # Most nodes in 5-9 should be in same community
        counts_2 = Counter(comm_5_9)
        assert max(counts_2.values()) >= 4
    
    def test_resolution_parameter(self, sample_graph):
        """Test that resolution parameter affects number of communities."""
        # Lower resolution = fewer communities
        communities_low = detect_communities_leiden(sample_graph, resolution=0.5, seed=42)
        n_low = len(set(communities_low.values()))
        
        # Higher resolution = more communities
        communities_high = detect_communities_leiden(sample_graph, resolution=2.0, seed=42)
        n_high = len(set(communities_high.values()))
        
        # Higher resolution should generally produce more communities
        # (not guaranteed for all graphs, but should hold for most)
        assert n_high >= n_low
    
    def test_weighted_detection(self, sample_graph):
        """Test community detection with edge weights."""
        communities = detect_communities_leiden(
            sample_graph, 
            resolution=1.0,
            weight_attribute='correlation',
            seed=42
        )
        
        assert len(communities) == sample_graph.number_of_nodes()
    
    def test_empty_graph(self):
        """Test community detection on empty graph."""
        G = nx.Graph()
        
        with pytest.raises(ValueError, match="Cannot detect communities in empty graph"):
            detect_communities_leiden(G)
    
    def test_graph_with_no_edges(self):
        """Test community detection on graph with nodes but no edges."""
        G = nx.Graph()
        G.add_nodes_from(['A', 'B', 'C'])
        
        with pytest.warns(UserWarning, match="Graph has no edges"):
            communities = detect_communities_leiden(G)
        
        # Each node should be its own community
        assert len(set(communities.values())) == 3
    
    def test_reproducibility(self, sample_graph):
        """Test that same seed gives same results."""
        comm1 = detect_communities_leiden(sample_graph, resolution=1.0, seed=42)
        comm2 = detect_communities_leiden(sample_graph, resolution=1.0, seed=42)
        
        # Should be identical
        assert comm1 == comm2


class TestComputeModularity:
    """Test compute_modularity function."""
    
    def test_basic_modularity(self, known_community_graph):
        """Test modularity computation on known structure."""
        # Detect communities
        communities = detect_communities_leiden(known_community_graph, seed=42)
        
        # Compute modularity
        modularity = compute_modularity(known_community_graph, communities)
        
        # Should be positive and reasonable
        assert 0 < modularity < 1
        assert modularity > 0.3  # Strong community structure
    
    def test_perfect_communities(self):
        """Test modularity on perfect communities (no inter-community edges)."""
        G = nx.Graph()
        
        # Two separate cliques
        G.add_edges_from([(i, j) for i in range(5) for j in range(i+1, 5)])
        G.add_edges_from([(i, j) for i in range(5, 10) for j in range(i+1, 10)])
        
        communities = {i: 0 for i in range(5)}
        communities.update({i: 1 for i in range(5, 10)})
        
        modularity = compute_modularity(G, communities)
        
        # Should have high modularity
        assert modularity > 0.4
    
    def test_random_partition(self, sample_graph):
        """Test that random partition has low modularity."""
        # Random community assignment
        np.random.seed(42)
        communities = {node: np.random.randint(0, 3) for node in sample_graph.nodes()}
        
        modularity = compute_modularity(sample_graph, communities)
        
        # Should be low (possibly negative)
        assert modularity < 0.5
    
    def test_modularity_empty_graph(self):
        """Test modularity on empty graph."""
        G = nx.Graph()
        communities = {}
        
        modularity = compute_modularity(G, communities)
        assert modularity == 0.0


class TestComputeNMI:
    """Test compute_nmi function."""
    
    def test_identical_partitions(self, sample_graph):
        """Test NMI of identical partitions."""
        communities = detect_communities_leiden(sample_graph, seed=42)
        
        nmi = compute_nmi(communities, communities)
        
        # Should be 1.0 (perfect agreement)
        assert nmi == pytest.approx(1.0, abs=1e-6)
    
    def test_different_partitions(self, sample_graph):
        """Test NMI of different partitions."""
        comm1 = detect_communities_leiden(sample_graph, resolution=0.5, seed=42)
        comm2 = detect_communities_leiden(sample_graph, resolution=2.0, seed=43)
        
        nmi = compute_nmi(comm1, comm2)
        
        # Should be between 0 and 1
        assert 0 <= nmi <= 1
    
    def test_random_partitions(self):
        """Test NMI of random partitions."""
        np.random.seed(42)
        nodes = list(range(100))
        comm1 = {node: np.random.randint(0, 5) for node in nodes}
        comm2 = {node: np.random.randint(0, 5) for node in nodes}
        
        nmi = compute_nmi(comm1, comm2)
        
        # Should be low but positive
        assert 0 <= nmi < 0.5
    
    def test_nmi_symmetry(self, sample_graph):
        """Test that NMI is symmetric."""
        comm1 = detect_communities_leiden(sample_graph, resolution=0.5, seed=42)
        comm2 = detect_communities_leiden(sample_graph, resolution=2.0, seed=43)
        
        nmi_12 = compute_nmi(comm1, comm2)
        nmi_21 = compute_nmi(comm2, comm1)
        
        assert nmi_12 == pytest.approx(nmi_21, abs=1e-6)


class TestComputeSectorAlignment:
    """Test compute_sector_alignment function."""
    
    def test_perfect_alignment(self, known_community_graph):
        """Test sector alignment with perfect match."""
        # Communities match sectors perfectly
        communities = {i: 0 for i in range(5)}
        communities.update({i: 1 for i in range(5, 10)})
        
        sectors = {i: 'Tech' for i in range(5)}
        sectors.update({i: 'Finance' for i in range(5, 10)})
        
        alignment = compute_sector_alignment(communities, sectors)
        
        # Should have perfect NMI and purity
        assert alignment['nmi'] == pytest.approx(1.0, abs=1e-6)
        assert alignment['purity'] == pytest.approx(1.0, abs=1e-6)
        assert alignment['dominant_sector_per_community'][0] == 'Tech'
        assert alignment['dominant_sector_per_community'][1] == 'Finance'
    
    def test_partial_alignment(self):
        """Test sector alignment with partial match."""
        # 8 tech nodes, 2 finance nodes
        communities = {f'node_{i}': 0 for i in range(10)}
        
        sectors = {f'node_{i}': 'Tech' for i in range(8)}
        sectors.update({f'node_{i}': 'Finance' for i in range(8, 10)})
        
        alignment = compute_sector_alignment(communities, sectors)
        
        # Should have high purity (80%)
        assert alignment['purity'] == pytest.approx(0.8, abs=0.01)
        assert alignment['dominant_sector_per_community'][0] == 'Tech'
    
    def test_random_alignment(self):
        """Test sector alignment with random assignment."""
        np.random.seed(42)
        nodes = [f'node_{i}' for i in range(100)]
        communities = {node: np.random.randint(0, 5) for node in nodes}
        sectors = {node: np.random.choice(['Tech', 'Finance', 'Energy', 'Healthcare', 'Consumer']) 
                   for node in nodes}
        
        alignment = compute_sector_alignment(communities, sectors)
        
        # Should have low NMI and purity
        assert 0 <= alignment['nmi'] < 0.5
        assert 0 <= alignment['purity'] < 0.7


class TestCommunityStability:
    """Test compute_community_stability function."""
    
    def test_identical_communities(self, sample_graph):
        """Test stability of identical communities."""
        comm1 = detect_communities_leiden(sample_graph, seed=42)
        comm2 = detect_communities_leiden(sample_graph, seed=42)
        
        stability = compute_community_stability(comm1, comm2)
        
        # Should be 1.0 (perfect stability)
        assert stability == pytest.approx(1.0, abs=1e-6)
    
    def test_different_communities(self, sample_graph):
        """Test stability of different communities."""
        comm1 = detect_communities_leiden(sample_graph, resolution=0.5, seed=42)
        comm2 = detect_communities_leiden(sample_graph, resolution=2.0, seed=43)
        
        stability = compute_community_stability(comm1, comm2)
        
        # Should be between 0 and 1
        assert 0 <= stability <= 1


class TestCharacterizeCommunities:
    """Test characterize_communities function."""
    
    def test_basic_characterization(self, known_community_graph):
        """Test basic community characterization."""
        communities = detect_communities_leiden(known_community_graph, seed=42)
        
        char = characterize_communities(known_community_graph, communities)
        
        # Should return DataFrame
        assert isinstance(char, pd.DataFrame)
        
        # Should have expected columns
        assert 'community_id' in char.columns
        assert 'size' in char.columns
        assert 'internal_edges' in char.columns
        assert 'external_edges' in char.columns
        assert 'internal_density' in char.columns
        assert 'avg_degree' in char.columns
        
        # Should have one row per community
        n_communities = len(set(communities.values()))
        assert len(char) == n_communities
    
    def test_characterization_with_attributes(self, sample_graph):
        """Test characterization with node attributes."""
        communities = detect_communities_leiden(sample_graph, seed=42)
        
        # Create node attributes
        attributes = pd.DataFrame({
            'sector': ['Tech'] * 5 + ['Finance'] * 5,
            'market_cap': np.random.rand(10) * 1000
        }, index=sample_graph.nodes())
        
        char = characterize_communities(sample_graph, communities, attributes)
        
        # Should have attribute columns
        assert 'dominant_sector' in char.columns
        assert 'avg_market_cap' in char.columns
    
    def test_sorted_by_size(self, sample_graph):
        """Test that communities are sorted by size."""
        communities = detect_communities_leiden(sample_graph, seed=42)
        char = characterize_communities(sample_graph, communities)
        
        # Should be sorted descending by size
        assert char['size'].is_monotonic_decreasing


class TestPrintCommunitySummary:
    """Test print_community_summary function."""
    
    def test_basic_print(self, sample_graph, capsys):
        """Test basic community summary printing."""
        communities = detect_communities_leiden(sample_graph, seed=42)
        
        print_community_summary(sample_graph, communities, top_n=5)
        
        captured = capsys.readouterr()
        assert "Community Detection Summary" in captured.out
        assert "Total communities:" in captured.out
        assert "Total nodes:" in captured.out
    
    def test_print_with_attributes(self, sample_graph, capsys):
        """Test printing with node attributes."""
        communities = detect_communities_leiden(sample_graph, seed=42)
        
        attributes = pd.DataFrame({
            'sector': ['Tech'] * 5 + ['Finance'] * 5,
            'market_cap': np.random.rand(10) * 1000
        }, index=sample_graph.nodes())
        
        print_community_summary(sample_graph, communities, attributes, top_n=3)
        
        captured = capsys.readouterr()
        assert "Dominant sector:" in captured.out
        assert "Avg market cap:" in captured.out


class TestIntegration:
    """Integration tests for community detection."""
    
    def test_full_workflow(self, sample_corr_matrix):
        """Test complete workflow: correlation -> graph -> communities -> analysis."""
        # Step 1: Create graph
        G = correlation_to_graph(sample_corr_matrix, threshold=0.3)
        
        # Step 2: Detect communities
        communities = detect_communities_leiden(G, resolution=1.0, seed=42)
        
        # Step 3: Compute metrics
        modularity = compute_modularity(G, communities)
        
        # Step 4: Characterize communities
        char = characterize_communities(G, communities)
        
        # Verify workflow completed
        assert len(communities) == G.number_of_nodes()
        assert 0 <= modularity <= 1
        assert len(char) > 0
    
    def test_compare_with_sectors(self, sample_graph):
        """Test comparing detected communities with known sectors."""
        # Add sector attributes to graph
        sectors = {node: 'Tech' if i < 5 else 'Finance' 
                   for i, node in enumerate(sample_graph.nodes())}
        
        # Detect communities
        communities = detect_communities_leiden(sample_graph, seed=42)
        
        # Compare with sectors
        alignment = compute_sector_alignment(communities, sectors)
        
        # Should have some alignment
        assert 0 <= alignment['nmi'] <= 1
        assert 0 <= alignment['purity'] <= 1


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

