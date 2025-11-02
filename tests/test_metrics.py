"""
Tests for metrics module.
"""

import pytest
import pandas as pd
import numpy as np
import networkx as nx

from src.analytics.network import correlation_to_graph
from src.analytics.metrics import (
    compute_network_stats,
    compute_temporal_metrics,
    detect_regime_changes,
    compare_network_states,
    print_network_comparison,
    compute_degree_distribution,
    print_metrics_summary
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
def complete_graph():
    """Create a complete graph for testing."""
    G = nx.complete_graph(5)
    return G


@pytest.fixture
def disconnected_graph():
    """Create a disconnected graph for testing."""
    G = nx.Graph()
    # Component 1
    G.add_edges_from([(0, 1), (1, 2), (2, 0)])
    # Component 2
    G.add_edges_from([(3, 4)])
    return G


class TestComputeNetworkStats:
    """Test compute_network_stats function."""
    
    def test_basic_network_stats(self, sample_graph):
        """Test basic network statistics computation."""
        stats = compute_network_stats(sample_graph)
        
        # Check that all expected keys are present
        expected_keys = [
            'n_nodes', 'n_edges', 'density',
            'n_components', 'largest_component_size', 'largest_component_fraction',
            'transitivity', 'avg_clustering',
            'avg_shortest_path', 'diameter', 'radius',
            'avg_degree', 'min_degree', 'max_degree', 'std_degree',
            'degree_assortativity'
        ]
        
        for key in expected_keys:
            assert key in stats
    
    def test_stats_complete_graph(self, complete_graph):
        """Test stats on complete graph."""
        stats = compute_network_stats(complete_graph)
        
        # Complete graph should have density 1.0
        assert stats['density'] == pytest.approx(1.0)
        
        # Complete graph should be connected
        assert stats['n_components'] == 1
        
        # Complete graph has high clustering
        assert stats['transitivity'] == pytest.approx(1.0)
        assert stats['avg_clustering'] == pytest.approx(1.0)
        
        # Complete graph has diameter 1
        assert stats['diameter'] == 1
    
    def test_stats_disconnected_graph(self, disconnected_graph):
        """Test stats on disconnected graph."""
        stats = compute_network_stats(disconnected_graph)
        
        # Should have 2 components
        assert stats['n_components'] == 2
        
        # Largest component is the triangle (3 nodes)
        assert stats['largest_component_size'] == 3
        assert stats['largest_component_fraction'] == pytest.approx(3/5)
    
    def test_stats_empty_graph(self):
        """Test stats on empty graph."""
        G = nx.Graph()
        stats = compute_network_stats(G)
        
        assert stats['n_nodes'] == 0
        assert stats['n_edges'] == 0
        assert stats['n_components'] == 0
    
    def test_stats_graph_with_no_edges(self):
        """Test stats on graph with nodes but no edges."""
        G = nx.Graph()
        G.add_nodes_from(['A', 'B', 'C'])
        
        stats = compute_network_stats(G)
        
        assert stats['n_nodes'] == 3
        assert stats['n_edges'] == 0
        assert stats['density'] == 0.0
        assert stats['transitivity'] == 0.0
        assert stats['avg_degree'] == 0.0
    
    def test_stats_with_weight(self, sample_graph):
        """Test stats with weight attribute."""
        stats = compute_network_stats(sample_graph, weight='weight')
        
        # Should complete without errors
        assert stats['n_nodes'] == sample_graph.number_of_nodes()


class TestComputeTemporalMetrics:
    """Test compute_temporal_metrics function."""
    
    def test_basic_temporal_metrics(self, sample_corr_matrix):
        """Test basic temporal metrics computation."""
        # Create multiple graphs over time
        graphs = {
            '2020-01': correlation_to_graph(sample_corr_matrix, threshold=0.0),
            '2020-02': correlation_to_graph(sample_corr_matrix, threshold=0.1),
            '2020-03': correlation_to_graph(sample_corr_matrix, threshold=0.2)
        }
        
        metrics_df = compute_temporal_metrics(graphs)
        
        # Should return DataFrame with timestamps as index
        assert isinstance(metrics_df, pd.DataFrame)
        assert len(metrics_df) == 3
        assert list(metrics_df.index) == ['2020-01', '2020-02', '2020-03']
        
        # Should have metric columns
        assert 'density' in metrics_df.columns
        assert 'transitivity' in metrics_df.columns
        assert 'n_edges' in metrics_df.columns
    
    def test_temporal_metrics_empty_dict(self):
        """Test temporal metrics with empty dict."""
        metrics_df = compute_temporal_metrics({})
        
        assert isinstance(metrics_df, pd.DataFrame)
        assert len(metrics_df) == 0
    
    def test_temporal_metrics_ordering(self, sample_corr_matrix):
        """Test that temporal metrics are sorted by timestamp."""
        # Create graphs with unordered timestamps
        graphs = {
            '2020-03': correlation_to_graph(sample_corr_matrix, threshold=0.0),
            '2020-01': correlation_to_graph(sample_corr_matrix, threshold=0.1),
            '2020-02': correlation_to_graph(sample_corr_matrix, threshold=0.2)
        }
        
        metrics_df = compute_temporal_metrics(graphs)
        
        # Should be sorted
        assert list(metrics_df.index) == ['2020-01', '2020-02', '2020-03']


class TestDetectRegimeChanges:
    """Test detect_regime_changes function."""
    
    def test_basic_regime_detection(self, sample_corr_matrix):
        """Test basic regime change detection."""
        # Create graphs with varying density
        graphs = {
            f'2020-{i:02d}': correlation_to_graph(
                sample_corr_matrix, 
                threshold=max(0, 0.5 - i*0.1)  # Decreasing threshold = increasing density
            )
            for i in range(1, 6)
        }
        
        metrics_df = compute_temporal_metrics(graphs)
        
        # Detect high density periods (top 40%)
        high_density = detect_regime_changes(
            metrics_df, metric='density', percentile=60
        )
        
        # Should return list of timestamps
        assert isinstance(high_density, list)
        assert len(high_density) >= 0
    
    def test_regime_detection_with_threshold(self, sample_corr_matrix):
        """Test regime detection with absolute threshold."""
        graphs = {
            '2020-01': correlation_to_graph(sample_corr_matrix, threshold=0.0),
            '2020-02': correlation_to_graph(sample_corr_matrix, threshold=0.5),
        }
        
        metrics_df = compute_temporal_metrics(graphs)
        
        # Use absolute threshold
        high_density = detect_regime_changes(
            metrics_df, metric='density', threshold=0.7
        )
        
        assert isinstance(high_density, list)
    
    def test_regime_detection_invalid_metric(self, sample_corr_matrix):
        """Test regime detection with invalid metric."""
        graphs = {'2020-01': correlation_to_graph(sample_corr_matrix, threshold=0.0)}
        metrics_df = compute_temporal_metrics(graphs)
        
        with pytest.raises(ValueError, match="Metric .* not found"):
            detect_regime_changes(metrics_df, metric='invalid_metric')


class TestCompareNetworkStates:
    """Test compare_network_states function."""
    
    def test_basic_network_comparison(self, sample_corr_matrix):
        """Test basic network comparison."""
        G1 = correlation_to_graph(sample_corr_matrix, threshold=0.0)
        G2 = correlation_to_graph(sample_corr_matrix, threshold=0.3)
        
        comparison = compare_network_states(G1, G2, labels=('Low threshold', 'High threshold'))
        
        # Should have both networks
        assert 'Low threshold' in comparison
        assert 'High threshold' in comparison
        
        # Should have all stats for each
        assert 'density' in comparison['Low threshold']
        assert 'density' in comparison['High threshold']
        
        # High threshold should have fewer edges
        assert comparison['High threshold']['n_edges'] <= comparison['Low threshold']['n_edges']
    
    def test_print_network_comparison(self, sample_corr_matrix, capsys):
        """Test printing network comparison."""
        G1 = correlation_to_graph(sample_corr_matrix, threshold=0.0)
        G2 = correlation_to_graph(sample_corr_matrix, threshold=0.3)
        
        comparison = compare_network_states(G1, G2, labels=('Before', 'After'))
        print_network_comparison(comparison)
        
        captured = capsys.readouterr()
        assert "Network Comparison" in captured.out
        assert "Before" in captured.out
        assert "After" in captured.out
        assert "Density" in captured.out


class TestComputeDegreeDistribution:
    """Test compute_degree_distribution function."""
    
    def test_basic_degree_distribution(self, sample_graph):
        """Test basic degree distribution computation."""
        deg_dist = compute_degree_distribution(sample_graph)
        
        # Should return DataFrame
        assert isinstance(deg_dist, pd.DataFrame)
        assert 'degree' in deg_dist.columns
        assert 'count' in deg_dist.columns
        assert 'fraction' in deg_dist.columns
        
        # Fractions should sum to 1
        assert deg_dist['fraction'].sum() == pytest.approx(1.0)
    
    def test_degree_distribution_complete_graph(self, complete_graph):
        """Test degree distribution on complete graph."""
        deg_dist = compute_degree_distribution(complete_graph)
        
        # Complete graph with 5 nodes: all nodes have degree 4
        assert len(deg_dist) == 1
        assert deg_dist['degree'].iloc[0] == 4
        assert deg_dist['count'].iloc[0] == 5
        assert deg_dist['fraction'].iloc[0] == pytest.approx(1.0)
    
    def test_degree_distribution_empty_graph(self):
        """Test degree distribution on empty graph."""
        G = nx.Graph()
        deg_dist = compute_degree_distribution(G)
        
        assert isinstance(deg_dist, pd.DataFrame)
        assert len(deg_dist) == 0


class TestUtilityFunctions:
    """Test utility functions."""
    
    def test_print_metrics_summary(self, sample_graph, capsys):
        """Test printing metrics summary."""
        print_metrics_summary(sample_graph, weight='weight', name="Test Network")
        
        captured = capsys.readouterr()
        assert "Test Network" in captured.out
        assert "BASIC PROPERTIES:" in captured.out
        assert "CLUSTERING:" in captured.out
        assert "PATH METRICS:" in captured.out
        assert "DEGREE STATISTICS:" in captured.out


class TestIntegration:
    """Integration tests for metrics module."""
    
    def test_full_metrics_workflow(self, sample_corr_matrix):
        """Test complete workflow: correlation -> graph -> metrics."""
        # Step 1: Create graph
        G = correlation_to_graph(
            sample_corr_matrix,
            threshold=0.0,
            distance_transform=True
        )
        
        # Step 2: Compute comprehensive stats
        stats = compute_network_stats(G, weight='weight')
        
        # Step 3: Compute degree distribution
        deg_dist = compute_degree_distribution(G)
        
        # Verify workflow completed
        assert stats['n_nodes'] == 5
        assert len(deg_dist) > 0
    
    def test_temporal_analysis_workflow(self, sample_corr_matrix):
        """Test temporal analysis workflow."""
        # Step 1: Create multiple networks over time
        graphs = {
            f'2020-{i:02d}': correlation_to_graph(
                sample_corr_matrix, 
                threshold=max(0, 0.4 - i*0.05)
            )
            for i in range(1, 6)
        }
        
        # Step 2: Compute temporal metrics
        metrics_df = compute_temporal_metrics(graphs)
        
        # Step 3: Detect regime changes
        high_density = detect_regime_changes(metrics_df, metric='density', percentile=80)
        
        # Verify workflow completed
        assert len(metrics_df) == 5
        assert isinstance(high_density, list)
    
    def test_comparison_workflow(self, sample_corr_matrix):
        """Test network comparison workflow."""
        # Step 1: Create two networks
        G_before = correlation_to_graph(sample_corr_matrix, threshold=0.0)
        G_after = correlation_to_graph(sample_corr_matrix, threshold=0.4)
        
        # Step 2: Compare
        comparison = compare_network_states(
            G_before, G_after, 
            labels=('Before', 'After')
        )
        
        # Verify comparison makes sense
        assert comparison['After']['n_edges'] <= comparison['Before']['n_edges']
        assert comparison['After']['density'] <= comparison['Before']['density']


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

