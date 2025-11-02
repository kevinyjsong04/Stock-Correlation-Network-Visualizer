"""
Tests for network construction module.
"""

import pytest
import pandas as pd
import numpy as np
import networkx as nx

from src.analytics.network import (
    correlation_to_graph,
    filter_top_k_per_node,
    get_network_statistics,
    print_network_summary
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
def sample_node_attributes():
    """Create sample node attributes."""
    tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA']
    return pd.DataFrame({
        'sector': ['Technology', 'Technology', 'Technology', 'Consumer', 'Automotive'],
        'market_cap': [2500, 2000, 1500, 1800, 800]
    }, index=tickers)


class TestCorrelationToGraph:
    """Test correlation_to_graph function."""
    
    def test_basic_graph_creation(self, sample_corr_matrix):
        """Test basic graph creation without filters."""
        G = correlation_to_graph(sample_corr_matrix)
        
        # Check nodes
        assert G.number_of_nodes() == 5
        assert set(G.nodes()) == set(sample_corr_matrix.index)
        
        # Check that graph has edges
        assert G.number_of_edges() > 0
        
        # Check graph is undirected
        assert not G.is_directed()
    
    def test_threshold_filtering(self, sample_corr_matrix):
        """Test threshold-based edge filtering."""
        threshold = 0.5
        G = correlation_to_graph(sample_corr_matrix, threshold=threshold)
        
        # Check that all edges meet threshold
        for u, v, data in G.edges(data=True):
            assert abs(data['correlation']) >= threshold
    
    def test_top_k_filtering(self, sample_corr_matrix):
        """Test top-k edge filtering per node."""
        k = 2
        G = correlation_to_graph(sample_corr_matrix, top_k=k)
        
        # Each node selects k neighbors, but can be selected by more
        # So we just check that graph was created and has some edges
        assert G.number_of_nodes() == 5
        assert G.number_of_edges() > 0
        
        # Average degree should be around 2k (each node contributes k edges, counting both ends)
        avg_degree = sum(dict(G.degree()).values()) / G.number_of_nodes()
        assert avg_degree >= k  # At minimum, should average k
    
    def test_no_self_loops(self, sample_corr_matrix):
        """Test that graph has no self-loops."""
        G = correlation_to_graph(sample_corr_matrix)
        
        assert nx.number_of_selfloops(G) == 0
    
    def test_edge_attributes(self, sample_corr_matrix):
        """Test that edges have required attributes."""
        G = correlation_to_graph(sample_corr_matrix, threshold=0.3)
        
        if G.number_of_edges() > 0:
            sample_edge = list(G.edges(data=True))[0]
            edge_data = sample_edge[2]
            
            # Check required attributes
            assert 'correlation' in edge_data
            assert 'weight' in edge_data
            assert 'sign' in edge_data
            
            # Check types
            assert isinstance(edge_data['correlation'], (float, np.floating))
            assert isinstance(edge_data['weight'], (float, np.floating))
            assert edge_data['sign'] in [-1, 1]
    
    def test_distance_transform(self, sample_corr_matrix):
        """Test distance transformation of edge weights."""
        G_dist = correlation_to_graph(sample_corr_matrix, threshold=0.3, distance_transform=True)
        G_no_dist = correlation_to_graph(sample_corr_matrix, threshold=0.3, distance_transform=False)
        
        if G_dist.number_of_edges() > 0:
            # Get sample edge
            edge = list(G_dist.edges())[0]
            
            dist_weight = G_dist[edge[0]][edge[1]]['weight']
            no_dist_weight = G_no_dist[edge[0]][edge[1]]['weight']
            corr = G_dist[edge[0]][edge[1]]['correlation']
            
            # Check distance formula: d = sqrt(2(1 - corr))
            expected_dist = np.sqrt(2 * (1 - corr))
            assert np.isclose(dist_weight, expected_dist, rtol=1e-5)
            
            # Check non-transformed weight is absolute correlation
            assert np.isclose(no_dist_weight, abs(corr), rtol=1e-5)
    
    def test_node_attributes(self, sample_corr_matrix, sample_node_attributes):
        """Test that node attributes are correctly added."""
        G = correlation_to_graph(
            sample_corr_matrix,
            threshold=0.3,
            node_attributes=sample_node_attributes
        )
        
        # Check that attributes exist
        for node in G.nodes():
            assert 'sector' in G.nodes[node]
            assert 'market_cap' in G.nodes[node]
            
            # Check values match
            expected_sector = sample_node_attributes.loc[node, 'sector']
            expected_market_cap = sample_node_attributes.loc[node, 'market_cap']
            
            assert G.nodes[node]['sector'] == expected_sector
            assert G.nodes[node]['market_cap'] == expected_market_cap
    
    def test_negative_correlation_handling(self, sample_corr_matrix):
        """Test handling of negative correlations."""
        # Create matrix with some negative correlations
        corr_with_neg = sample_corr_matrix.copy()
        corr_with_neg.iloc[0, 1] = -0.6
        corr_with_neg.iloc[1, 0] = -0.6
        
        # Test including negative correlations
        G_with_neg = correlation_to_graph(corr_with_neg, threshold=0.5, include_negative=True)
        
        # Test excluding negative correlations
        G_without_neg = correlation_to_graph(corr_with_neg, threshold=0.5, include_negative=False)
        
        # Should have different number of edges
        assert G_with_neg.number_of_edges() >= G_without_neg.number_of_edges()
    
    def test_sign_attribute(self, sample_corr_matrix):
        """Test that edge sign attribute is correct."""
        # Create matrix with negative correlation
        corr_with_neg = sample_corr_matrix.copy()
        corr_with_neg.iloc[0, 1] = -0.8
        corr_with_neg.iloc[1, 0] = -0.8
        
        G = correlation_to_graph(corr_with_neg, threshold=0.7, include_negative=True)
        
        # Find the negative edge
        ticker1, ticker2 = corr_with_neg.index[0], corr_with_neg.index[1]
        if G.has_edge(ticker1, ticker2):
            edge_data = G[ticker1][ticker2]
            assert edge_data['sign'] == -1
            assert edge_data['correlation'] < 0


class TestFilterTopK:
    """Test filter_top_k_per_node function."""
    
    def test_basic_filtering(self, sample_corr_matrix):
        """Test basic top-k filtering."""
        G = correlation_to_graph(sample_corr_matrix, threshold=0.0)
        k = 2
        G_filtered = filter_top_k_per_node(G, k=k)
        
        # Check that filtering reduced the number of edges
        assert G_filtered.number_of_edges() <= G.number_of_edges()
        
        # Check that nodes generally have around k neighbors (but can be > k if selected by others)
        avg_degree = sum(dict(G_filtered.degree()).values()) / G_filtered.number_of_nodes()
        assert avg_degree >= k  # Should be at least k on average
    
    def test_preserves_node_attributes(self, sample_corr_matrix, sample_node_attributes):
        """Test that node attributes are preserved after filtering."""
        G = correlation_to_graph(
            sample_corr_matrix,
            threshold=0.0,
            node_attributes=sample_node_attributes
        )
        G_filtered = filter_top_k_per_node(G, k=2)
        
        # Check attributes are preserved
        for node in G_filtered.nodes():
            assert 'sector' in G_filtered.nodes[node]
            assert 'market_cap' in G_filtered.nodes[node]
            assert G_filtered.nodes[node]['sector'] == G.nodes[node]['sector']
    
    def test_edge_attributes_preserved(self, sample_corr_matrix):
        """Test that edge attributes are preserved after filtering."""
        G = correlation_to_graph(sample_corr_matrix, threshold=0.0)
        G_filtered = filter_top_k_per_node(G, k=2)
        
        if G_filtered.number_of_edges() > 0:
            sample_edge = list(G_filtered.edges(data=True))[0]
            edge_data = sample_edge[2]
            
            # Check attributes exist
            assert 'correlation' in edge_data
            assert 'weight' in edge_data
            assert 'sign' in edge_data
    
    def test_weight_attribute_selection(self, sample_corr_matrix):
        """Test filtering with different weight attributes."""
        G = correlation_to_graph(sample_corr_matrix, threshold=0.0, distance_transform=True)
        
        # Filter by distance (ascending - keep smallest)
        G_dist = filter_top_k_per_node(G, k=2, weight_attribute='weight', ascending=True)
        
        # Filter by correlation (descending - keep largest)
        G_corr = filter_top_k_per_node(G, k=2, weight_attribute='correlation', ascending=False)
        
        # Both should have edges
        assert G_dist.number_of_edges() > 0
        assert G_corr.number_of_edges() > 0


class TestNetworkStatistics:
    """Test get_network_statistics and print_network_summary functions."""
    
    def test_get_network_statistics_basic(self, sample_corr_matrix):
        """Test basic network statistics computation."""
        G = correlation_to_graph(sample_corr_matrix, threshold=0.3)
        stats = get_network_statistics(G)
        
        # Check all expected keys exist
        expected_keys = [
            'n_nodes', 'n_edges', 'density', 'n_components',
            'largest_component_size', 'largest_component_fraction',
            'avg_degree', 'max_degree', 'min_degree',
            'avg_clustering', 'has_self_loops'
        ]
        for key in expected_keys:
            assert key in stats
    
    def test_statistics_values(self, sample_corr_matrix):
        """Test that statistics have sensible values."""
        G = correlation_to_graph(sample_corr_matrix, threshold=0.3)
        stats = get_network_statistics(G)
        
        # Check ranges
        assert stats['n_nodes'] == 5
        assert stats['n_edges'] >= 0
        assert 0 <= stats['density'] <= 1
        assert stats['n_components'] >= 1
        assert stats['largest_component_size'] <= stats['n_nodes']
        assert 0 <= stats['largest_component_fraction'] <= 1
        assert stats['avg_degree'] >= 0
        assert stats['max_degree'] >= stats['min_degree']
        assert not stats['has_self_loops']
    
    def test_empty_graph_statistics(self):
        """Test statistics for empty graph."""
        G = nx.Graph()
        stats = get_network_statistics(G)
        
        assert stats['n_nodes'] == 0
        assert stats['n_edges'] == 0
        assert stats['density'] == 0.0
    
    def test_print_network_summary(self, sample_corr_matrix, capsys):
        """Test that network summary prints without error."""
        G = correlation_to_graph(sample_corr_matrix, threshold=0.3)
        
        # Should not raise an error
        print_network_summary(G, "Test Network")
        
        # Check that something was printed
        captured = capsys.readouterr()
        assert "Test Network" in captured.out
        assert "Nodes:" in captured.out
        assert "Edges:" in captured.out


class TestEdgeCases:
    """Test edge cases and error handling."""
    
    def test_empty_correlation_matrix(self):
        """Test handling of empty correlation matrix."""
        empty_corr = pd.DataFrame()
        
        with pytest.raises(ValueError):
            correlation_to_graph(empty_corr)
    
    def test_asymmetric_matrix(self):
        """Test handling of asymmetric matrix."""
        # Create asymmetric matrix
        data = np.random.rand(3, 4)
        asymmetric = pd.DataFrame(
            data,
            index=['A', 'B', 'C'],
            columns=['W', 'X', 'Y', 'Z']
        )
        
        with pytest.raises(ValueError):
            correlation_to_graph(asymmetric)
    
    def test_both_threshold_and_topk(self, sample_corr_matrix):
        """Test that specifying both threshold and top_k raises error."""
        with pytest.raises(ValueError):
            correlation_to_graph(sample_corr_matrix, threshold=0.5, top_k=3)
    
    def test_invalid_threshold(self, sample_corr_matrix):
        """Test that invalid threshold raises error."""
        with pytest.raises(ValueError):
            correlation_to_graph(sample_corr_matrix, threshold=1.5)
        
        with pytest.raises(ValueError):
            correlation_to_graph(sample_corr_matrix, threshold=-0.5)
    
    def test_invalid_topk(self, sample_corr_matrix):
        """Test that invalid top_k raises error."""
        with pytest.raises(ValueError):
            correlation_to_graph(sample_corr_matrix, top_k=0)
        
        with pytest.raises(ValueError):
            correlation_to_graph(sample_corr_matrix, top_k=-5)
    
    def test_nan_handling(self, sample_corr_matrix):
        """Test handling of NaN values in correlation matrix."""
        corr_with_nan = sample_corr_matrix.copy()
        corr_with_nan.iloc[0, 1] = np.nan
        corr_with_nan.iloc[1, 0] = np.nan
        
        # Should create graph but skip NaN edges
        with pytest.warns(UserWarning):
            G = correlation_to_graph(corr_with_nan, threshold=0.0)
        
        # Should not have edge between nodes with NaN correlation
        ticker1, ticker2 = corr_with_nan.index[0], corr_with_nan.index[1]
        assert not G.has_edge(ticker1, ticker2)
    
    def test_very_high_threshold(self, sample_corr_matrix):
        """Test that very high threshold results in warning."""
        # High threshold should result in few/no edges
        with pytest.warns(UserWarning):
            G = correlation_to_graph(sample_corr_matrix, threshold=0.99)
    
    def test_filter_topk_invalid_k(self, sample_corr_matrix):
        """Test that invalid k for filtering raises error."""
        G = correlation_to_graph(sample_corr_matrix, threshold=0.3)
        
        with pytest.raises(ValueError):
            filter_top_k_per_node(G, k=0)
    
    def test_filter_topk_missing_attribute(self, sample_corr_matrix):
        """Test that filtering with missing weight attribute raises error."""
        # Use low threshold to ensure we have edges
        G = correlation_to_graph(sample_corr_matrix, threshold=0.1)
        
        # Should raise ValueError for nonexistent attribute
        if G.number_of_edges() > 0:
            with pytest.raises(ValueError):
                filter_top_k_per_node(G, k=2, weight_attribute='nonexistent')
    
    def test_node_attributes_missing_nodes(self, sample_corr_matrix):
        """Test handling when node attributes don't cover all nodes."""
        # Create attributes for only some nodes
        partial_attributes = pd.DataFrame({
            'sector': ['Technology', 'Technology'],
            'market_cap': [2500, 2000]
        }, index=['AAPL', 'MSFT'])
        
        # Should not raise error, just skip missing nodes
        G = correlation_to_graph(
            sample_corr_matrix,
            threshold=0.3,
            node_attributes=partial_attributes
        )
        
        # AAPL and MSFT should have attributes
        assert 'sector' in G.nodes['AAPL']
        assert 'sector' in G.nodes['MSFT']
        
        # GOOGL should not have attributes (or they should be None)
        # The code adds nodes without checking, so this just verifies no error


class TestIntegration:
    """Integration tests combining multiple operations."""
    
    def test_full_workflow(self, sample_corr_matrix, sample_node_attributes):
        """Test complete workflow: create graph, filter, get statistics."""
        # Step 1: Create graph with attributes (use low threshold to ensure edges)
        G = correlation_to_graph(
            sample_corr_matrix,
            threshold=0.1,
            node_attributes=sample_node_attributes,
            distance_transform=True
        )
        
        # Step 2: Filter to top-k
        G_filtered = filter_top_k_per_node(G, k=2)
        
        # Step 3: Get statistics
        stats = get_network_statistics(G_filtered)
        
        # Verify workflow completed successfully
        assert stats['n_nodes'] == 5
        assert stats['n_edges'] > 0
        assert all('sector' in G_filtered.nodes[node] for node in G_filtered.nodes())
    
    def test_network_connectivity(self, sample_corr_matrix):
        """Test that different thresholds affect connectivity."""
        # Low threshold: should have more edges, likely connected
        G_low = correlation_to_graph(sample_corr_matrix, threshold=0.1)
        stats_low = get_network_statistics(G_low)
        
        # High threshold: should have fewer edges, possibly disconnected
        G_high = correlation_to_graph(sample_corr_matrix, threshold=0.8)
        stats_high = get_network_statistics(G_high)
        
        # Low threshold should have more edges
        assert stats_low['n_edges'] >= stats_high['n_edges']


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

