"""
Tests for centrality module.
"""

import pytest
import pandas as pd
import numpy as np
import networkx as nx

from src.analytics.network import correlation_to_graph
from src.analytics.centrality import (
    compute_degree_centrality,
    compute_betweenness_centrality,
    compute_eigenvector_centrality,
    compute_all_centralities,
    get_top_nodes,
    print_centrality_summary
)


@pytest.fixture
def sample_corr_matrix():
    """Create sample correlation matrix for testing."""
    np.random.seed(42)
    tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA']
    random_returns = np.random.randn(5, 100)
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
        distance_transform=True
    )


@pytest.fixture
def star_graph():
    """Create a star graph for testing (center node has highest centrality)."""
    G = nx.star_graph(5)  # 6 nodes: center connected to 5 others
    return G


@pytest.fixture
def path_graph():
    """Create a path graph for testing (middle nodes have higher betweenness)."""
    G = nx.path_graph(6)  # Linear chain of 6 nodes
    return G


class TestDegreeCentrality:
    """Test compute_degree_centrality function."""
    
    def test_basic_degree_centrality(self, sample_graph):
        """Test basic degree centrality computation."""
        centrality = compute_degree_centrality(sample_graph, normalized=True)
        
        # Should return dict with all nodes
        assert len(centrality) == sample_graph.number_of_nodes()
        assert set(centrality.keys()) == set(sample_graph.nodes())
        
        # Values should be in [0, 1] for normalized
        assert all(0 <= v <= 1 for v in centrality.values())
    
    def test_degree_centrality_unnormalized(self, sample_graph):
        """Test unnormalized degree centrality."""
        centrality = compute_degree_centrality(sample_graph, normalized=False)
        
        # Values should be integer degree counts
        assert all(isinstance(v, int) for v in centrality.values())
        assert all(v >= 0 for v in centrality.values())
    
    def test_degree_centrality_star_graph(self, star_graph):
        """Test degree centrality on star graph."""
        centrality = compute_degree_centrality(star_graph, normalized=True)
        
        # Center node (0) should have highest centrality
        assert centrality[0] == max(centrality.values())
        
        # Outer nodes should all have same centrality
        outer_centralities = [centrality[i] for i in range(1, 6)]
        assert len(set(outer_centralities)) == 1
    
    def test_degree_centrality_empty_graph(self):
        """Test degree centrality on empty graph."""
        G = nx.Graph()
        centrality = compute_degree_centrality(G)
        
        assert centrality == {}


class TestBetweennessCentrality:
    """Test compute_betweenness_centrality function."""
    
    def test_basic_betweenness_centrality(self, sample_graph):
        """Test basic betweenness centrality computation."""
        centrality = compute_betweenness_centrality(sample_graph, normalized=True)
        
        # Should return dict with all nodes
        assert len(centrality) == sample_graph.number_of_nodes()
        assert set(centrality.keys()) == set(sample_graph.nodes())
        
        # Values should be in [0, 1] for normalized
        assert all(0 <= v <= 1 for v in centrality.values())
    
    def test_betweenness_with_sampling(self, sample_graph):
        """Test betweenness centrality with sampling."""
        centrality_exact = compute_betweenness_centrality(sample_graph, k=None)
        centrality_approx = compute_betweenness_centrality(sample_graph, k=3)
        
        # Both should have same nodes
        assert set(centrality_exact.keys()) == set(centrality_approx.keys())
        
        # Approximate should be close to exact (may vary due to sampling)
        # Just check that it runs without error for now
        assert len(centrality_approx) > 0
    
    def test_betweenness_path_graph(self, path_graph):
        """Test betweenness centrality on path graph."""
        centrality = compute_betweenness_centrality(path_graph, normalized=True)
        
        # Middle nodes should have higher betweenness
        # Node 2 and 3 should have highest betweenness
        middle_nodes = [2, 3]
        end_nodes = [0, 5]
        
        avg_middle = np.mean([centrality[i] for i in middle_nodes])
        avg_end = np.mean([centrality[i] for i in end_nodes])
        
        assert avg_middle > avg_end
    
    def test_betweenness_empty_graph(self):
        """Test betweenness centrality on empty graph."""
        G = nx.Graph()
        centrality = compute_betweenness_centrality(G)
        
        assert centrality == {}
    
    def test_betweenness_graph_with_no_edges(self):
        """Test betweenness on graph with nodes but no edges."""
        G = nx.Graph()
        G.add_nodes_from(['A', 'B', 'C'])
        
        centrality = compute_betweenness_centrality(G)
        
        # All nodes should have betweenness 0
        assert all(v == 0.0 for v in centrality.values())
    
    def test_betweenness_with_weight(self, sample_graph):
        """Test betweenness with weight attribute."""
        centrality = compute_betweenness_centrality(
            sample_graph, normalized=True, weight='weight'
        )
        
        assert len(centrality) == sample_graph.number_of_nodes()
    
    def test_betweenness_missing_weight_attribute(self, sample_graph):
        """Test betweenness with non-existent weight attribute."""
        with pytest.raises(ValueError, match="Weight attribute .* not found"):
            compute_betweenness_centrality(sample_graph, weight='nonexistent')


class TestEigenvectorCentrality:
    """Test compute_eigenvector_centrality function."""
    
    def test_basic_eigenvector_centrality(self, sample_graph):
        """Test basic eigenvector centrality computation."""
        centrality = compute_eigenvector_centrality(sample_graph)
        
        # Should return dict with all nodes
        assert len(centrality) == sample_graph.number_of_nodes()
        assert set(centrality.keys()) == set(sample_graph.nodes())
        
        # Values should be non-negative
        assert all(v >= 0 for v in centrality.values())
    
    def test_eigenvector_star_graph(self, star_graph):
        """Test eigenvector centrality on star graph."""
        centrality = compute_eigenvector_centrality(star_graph)
        
        # Center node should have highest centrality
        assert centrality[0] == max(centrality.values())
    
    def test_eigenvector_empty_graph(self):
        """Test eigenvector centrality on empty graph."""
        G = nx.Graph()
        centrality = compute_eigenvector_centrality(G)
        
        assert centrality == {}
    
    def test_eigenvector_graph_with_no_edges(self):
        """Test eigenvector on graph with nodes but no edges."""
        G = nx.Graph()
        G.add_nodes_from(['A', 'B', 'C'])
        
        centrality = compute_eigenvector_centrality(G)
        
        # All nodes should have equal centrality (uniform)
        values = list(centrality.values())
        assert len(set([round(v, 6) for v in values])) == 1
    
    def test_eigenvector_disconnected_graph(self, sample_corr_matrix):
        """Test eigenvector on disconnected graph."""
        # Create potentially disconnected graph with high threshold
        G = correlation_to_graph(sample_corr_matrix, threshold=0.8)
        
        if not nx.is_connected(G) and G.number_of_edges() > 0:
            with pytest.warns(UserWarning, match="disconnected"):
                centrality = compute_eigenvector_centrality(G)
            
            # Should still return values for all nodes
            assert len(centrality) == G.number_of_nodes()
    
    def test_eigenvector_with_weight(self, sample_graph):
        """Test eigenvector with weight attribute."""
        centrality = compute_eigenvector_centrality(sample_graph, weight='weight')
        
        assert len(centrality) == sample_graph.number_of_nodes()
    
    def test_eigenvector_missing_weight_attribute(self, sample_graph):
        """Test eigenvector with non-existent weight attribute."""
        with pytest.raises(ValueError, match="Weight attribute .* not found"):
            compute_eigenvector_centrality(sample_graph, weight='nonexistent')


class TestComputeAllCentralities:
    """Test compute_all_centralities function."""
    
    def test_compute_all_centralities(self, sample_graph):
        """Test computing all centralities at once."""
        centralities = compute_all_centralities(sample_graph)
        
        # Should have all three types
        assert 'degree' in centralities
        assert 'betweenness' in centralities
        assert 'eigenvector' in centralities
        
        # Each should have all nodes
        for cent_type, cent_dict in centralities.items():
            assert len(cent_dict) == sample_graph.number_of_nodes()
            assert set(cent_dict.keys()) == set(sample_graph.nodes())
    
    def test_compute_all_centralities_with_weight(self, sample_graph):
        """Test computing all centralities with weight."""
        centralities = compute_all_centralities(
            sample_graph, weight='weight', betweenness_k=3
        )
        
        assert len(centralities) == 3
        assert all(len(c) == sample_graph.number_of_nodes() for c in centralities.values())


class TestUtilityFunctions:
    """Test utility functions."""
    
    def test_get_top_nodes(self, sample_graph):
        """Test getting top nodes by centrality."""
        centrality = compute_degree_centrality(sample_graph)
        top_nodes = get_top_nodes(centrality, n=3)
        
        # Should return list of tuples
        assert isinstance(top_nodes, list)
        assert len(top_nodes) == 3
        assert all(isinstance(item, tuple) for item in top_nodes)
        assert all(len(item) == 2 for item in top_nodes)
        
        # Should be sorted descending
        values = [v for _, v in top_nodes]
        assert values == sorted(values, reverse=True)
    
    def test_get_top_nodes_more_than_available(self, sample_graph):
        """Test getting more top nodes than available."""
        centrality = compute_degree_centrality(sample_graph)
        top_nodes = get_top_nodes(centrality, n=100)
        
        # Should return all nodes
        assert len(top_nodes) == sample_graph.number_of_nodes()
    
    def test_print_centrality_summary(self, sample_graph, capsys):
        """Test printing centrality summary."""
        centralities = compute_all_centralities(sample_graph)
        
        print_centrality_summary(sample_graph, centralities, n_top=3)
        
        captured = capsys.readouterr()
        assert "Network Centrality Analysis" in captured.out
        assert "DEGREE CENTRALITY:" in captured.out
        assert "BETWEENNESS CENTRALITY:" in captured.out
        assert "EIGENVECTOR CENTRALITY:" in captured.out
        assert "Top 3 nodes:" in captured.out


class TestIntegration:
    """Integration tests for centrality module."""
    
    def test_full_centrality_workflow(self, sample_corr_matrix):
        """Test complete workflow: correlation -> graph -> centralities."""
        # Step 1: Create graph
        G = correlation_to_graph(
            sample_corr_matrix,
            threshold=0.0,
            distance_transform=True
        )
        
        # Step 2: Compute all centralities
        centralities = compute_all_centralities(G, weight='weight')
        
        # Step 3: Get top nodes for each metric
        top_degree = get_top_nodes(centralities['degree'], n=2)
        top_betweenness = get_top_nodes(centralities['betweenness'], n=2)
        top_eigenvector = get_top_nodes(centralities['eigenvector'], n=2)
        
        # Verify workflow completed
        assert len(top_degree) == 2
        assert len(top_betweenness) == 2
        assert len(top_eigenvector) == 2
    
    def test_centrality_rankings_consistency(self, star_graph):
        """Test that centrality rankings make sense for known structure."""
        centralities = compute_all_centralities(star_graph)
        
        # For star graph, center node (0) should have highest degree
        assert max(centralities['degree'], key=centralities['degree'].get) == 0
        
        # Center should also have high betweenness (all paths go through it)
        assert max(centralities['betweenness'], key=centralities['betweenness'].get) == 0
        
        # Center should have highest eigenvector centrality
        assert max(centralities['eigenvector'], key=centralities['eigenvector'].get) == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

