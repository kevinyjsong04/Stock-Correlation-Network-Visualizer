"""
Tests for backbone extraction module (MST and PMFG).
"""

import pytest
import pandas as pd
import numpy as np
import networkx as nx

from src.analytics.network import correlation_to_graph
from src.analytics.backbone import (
    extract_mst,
    extract_pmfg,
    compare_backbones,
    print_backbone_comparison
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
    """Create sample graph with distance transform."""
    return correlation_to_graph(
        sample_corr_matrix,
        threshold=0.0,  # Include all edges
        distance_transform=True
    )


class TestExtractMST:
    """Test extract_mst function."""
    
    def test_basic_mst_extraction(self, sample_graph):
        """Test basic MST extraction."""
        mst = extract_mst(sample_graph, weight_attribute='weight')
        
        n_nodes = sample_graph.number_of_nodes()
        
        # MST should have exactly n-1 edges
        assert mst.number_of_edges() == n_nodes - 1
        
        # MST should have same nodes as original
        assert mst.number_of_nodes() == n_nodes
        assert set(mst.nodes()) == set(sample_graph.nodes())
    
    def test_mst_is_connected(self, sample_graph):
        """Test that MST is connected."""
        mst = extract_mst(sample_graph, weight_attribute='weight')
        
        assert nx.is_connected(mst)
    
    def test_mst_has_no_cycles(self, sample_graph):
        """Test that MST has no cycles (is a tree)."""
        mst = extract_mst(sample_graph, weight_attribute='weight')
        
        # Should raise NetworkXNoCycle if no cycles exist
        with pytest.raises(nx.NetworkXNoCycle):
            nx.find_cycle(mst)
    
    def test_mst_is_subgraph(self, sample_graph):
        """Test that MST is a subgraph of original."""
        mst = extract_mst(sample_graph, weight_attribute='weight')
        
        # All MST edges should exist in original graph
        for u, v in mst.edges():
            assert sample_graph.has_edge(u, v)
    
    def test_mst_preserves_attributes(self, sample_corr_matrix):
        """Test that MST preserves node and edge attributes."""
        # Create graph with attributes
        attributes = pd.DataFrame({
            'sector': ['Tech', 'Tech', 'Tech', 'Consumer', 'Auto'],
            'market_cap': [2500, 2000, 1500, 1800, 800]
        }, index=sample_corr_matrix.index)
        
        G = correlation_to_graph(
            sample_corr_matrix,
            threshold=0.0,
            node_attributes=attributes,
            distance_transform=True
        )
        
        mst = extract_mst(G, weight_attribute='weight')
        
        # Check node attributes preserved
        for node in mst.nodes():
            assert 'sector' in mst.nodes[node]
            assert 'market_cap' in mst.nodes[node]
            assert mst.nodes[node]['sector'] == G.nodes[node]['sector']
        
        # Check edge attributes preserved
        for u, v in mst.edges():
            assert 'correlation' in mst[u][v]
            assert 'weight' in mst[u][v]
            assert mst[u][v]['correlation'] == G[u][v]['correlation']
    
    def test_mst_with_validation(self, sample_graph):
        """Test MST extraction with validation enabled."""
        # Should not raise any errors
        mst = extract_mst(sample_graph, weight_attribute='weight', validate=True)
        
        assert mst.number_of_edges() == sample_graph.number_of_nodes() - 1
    
    def test_mst_without_validation(self, sample_graph):
        """Test MST extraction with validation disabled."""
        mst = extract_mst(sample_graph, weight_attribute='weight', validate=False)
        
        # Should still produce valid MST
        assert mst.number_of_edges() == sample_graph.number_of_nodes() - 1


class TestExtractPMFG:
    """Test extract_pmfg function."""
    
    def test_basic_pmfg_extraction(self, sample_graph):
        """Test basic PMFG extraction."""
        pmfg = extract_pmfg(sample_graph, weight_attribute='weight')
        
        n_nodes = sample_graph.number_of_nodes()
        max_edges = 3 * (n_nodes - 2)
        
        # PMFG should have at most 3(n-2) edges
        assert pmfg.number_of_edges() <= max_edges
        
        # PMFG should have same nodes as original
        assert pmfg.number_of_nodes() == n_nodes
        assert set(pmfg.nodes()) == set(sample_graph.nodes())
    
    def test_pmfg_is_planar(self, sample_graph):
        """Test that PMFG is planar."""
        pmfg = extract_pmfg(sample_graph, weight_attribute='weight')
        
        is_planar, _ = nx.check_planarity(pmfg)
        assert is_planar
    
    def test_pmfg_contains_mst(self, sample_graph):
        """Test that PMFG contains all MST edges (PMFG ⊇ MST)."""
        mst = extract_mst(sample_graph, weight_attribute='weight')
        pmfg = extract_pmfg(sample_graph, weight_attribute='weight')
        
        # All MST edges should be in PMFG (PMFG is denser)
        mst_edges = set(mst.edges())
        pmfg_edges = set(pmfg.edges())
        
        # Check both (u,v) and (v,u) since edges are undirected
        for u, v in mst_edges:
            assert (u, v) in pmfg_edges or (v, u) in pmfg_edges
    
    def test_pmfg_has_more_edges_than_mst(self, sample_graph):
        """Test that PMFG has more edges than MST (for sufficient nodes)."""
        mst = extract_mst(sample_graph, weight_attribute='weight')
        pmfg = extract_pmfg(sample_graph, weight_attribute='weight')
        
        # PMFG should have at least as many edges as MST
        assert pmfg.number_of_edges() >= mst.number_of_edges()
        
        # For 5 nodes, PMFG can have up to 3*(5-2)=9 edges, MST has 4 edges
        # So PMFG should have more edges
        assert pmfg.number_of_edges() > mst.number_of_edges()
    
    def test_pmfg_is_subgraph(self, sample_graph):
        """Test that PMFG is a subgraph of original."""
        pmfg = extract_pmfg(sample_graph, weight_attribute='weight')
        
        # All PMFG edges should exist in original graph
        for u, v in pmfg.edges():
            assert sample_graph.has_edge(u, v)
    
    def test_pmfg_preserves_attributes(self, sample_corr_matrix):
        """Test that PMFG preserves node and edge attributes."""
        attributes = pd.DataFrame({
            'sector': ['Tech', 'Tech', 'Tech', 'Consumer', 'Auto'],
            'market_cap': [2500, 2000, 1500, 1800, 800]
        }, index=sample_corr_matrix.index)
        
        G = correlation_to_graph(
            sample_corr_matrix,
            threshold=0.0,
            node_attributes=attributes,
            distance_transform=True
        )
        
        pmfg = extract_pmfg(G, weight_attribute='weight')
        
        # Check node attributes preserved
        for node in pmfg.nodes():
            assert 'sector' in pmfg.nodes[node]
            assert pmfg.nodes[node]['sector'] == G.nodes[node]['sector']
        
        # Check edge attributes preserved
        for u, v in pmfg.edges():
            assert 'correlation' in pmfg[u][v]
            assert 'weight' in pmfg[u][v]
    
    def test_pmfg_with_validation(self, sample_graph):
        """Test PMFG extraction with validation enabled."""
        pmfg = extract_pmfg(sample_graph, weight_attribute='weight', validate=True)
        
        # Should not raise errors and should be planar
        is_planar, _ = nx.check_planarity(pmfg)
        assert is_planar


class TestEdgeCases:
    """Test edge cases and error handling."""
    
    def test_mst_empty_graph(self):
        """Test MST extraction from empty graph."""
        G = nx.Graph()
        
        with pytest.raises(ValueError, match="Cannot extract MST from empty graph"):
            extract_mst(G)
    
    def test_pmfg_empty_graph(self):
        """Test PMFG extraction from empty graph."""
        G = nx.Graph()
        
        with pytest.raises(ValueError, match="Cannot extract PMFG from empty graph"):
            extract_pmfg(G)
    
    def test_mst_graph_with_no_edges(self):
        """Test MST extraction from graph with nodes but no edges."""
        G = nx.Graph()
        G.add_nodes_from(['A', 'B', 'C'])
        
        with pytest.warns(UserWarning, match="Graph has no edges"):
            mst = extract_mst(G)
        
        assert mst.number_of_nodes() == 3
        assert mst.number_of_edges() == 0
    
    def test_pmfg_graph_with_no_edges(self):
        """Test PMFG extraction from graph with nodes but no edges."""
        G = nx.Graph()
        G.add_nodes_from(['A', 'B', 'C'])
        
        with pytest.warns(UserWarning, match="Graph has no edges"):
            pmfg = extract_pmfg(G)
        
        assert pmfg.number_of_nodes() == 3
        assert pmfg.number_of_edges() == 0
    
    def test_mst_disconnected_graph(self, sample_corr_matrix):
        """Test MST extraction from disconnected graph."""
        # Create disconnected graph with high threshold
        G = correlation_to_graph(
            sample_corr_matrix,
            threshold=0.9,  # Very high threshold
            distance_transform=True
        )
        
        # Might be disconnected with random correlations
        if not nx.is_connected(G) and G.number_of_edges() > 0:
            with pytest.warns(UserWarning, match="connected components"):
                mst = extract_mst(G)
            
            # MST should be extracted from largest component
            assert mst.number_of_edges() > 0
    
    def test_pmfg_small_graph(self):
        """Test PMFG extraction from very small graph."""
        G = nx.Graph()
        G.add_nodes_from(['A', 'B'])
        G.add_edge('A', 'B', weight=1.0)
        
        with pytest.warns(UserWarning, match="PMFG requires at least 3 nodes"):
            pmfg = extract_pmfg(G)
        
        # Should return copy of original
        assert pmfg.number_of_nodes() == 2
    
    def test_mst_missing_weight_attribute(self, sample_graph):
        """Test MST with non-existent weight attribute."""
        with pytest.raises(ValueError, match="Weight attribute .* not found"):
            extract_mst(sample_graph, weight_attribute='nonexistent')
    
    def test_pmfg_missing_weight_attribute(self, sample_graph):
        """Test PMFG with non-existent weight attribute."""
        with pytest.raises(ValueError, match="Weight attribute .* not found"):
            extract_pmfg(sample_graph, weight_attribute='nonexistent')
    
    def test_mst_single_node(self):
        """Test MST with single node graph."""
        G = nx.Graph()
        G.add_node('A')
        
        with pytest.warns(UserWarning):
            mst = extract_mst(G)
        
        assert mst.number_of_nodes() == 1
        assert mst.number_of_edges() == 0


class TestCompareBackbones:
    """Test compare_backbones and print_backbone_comparison functions."""
    
    def test_compare_backbones_basic(self, sample_graph):
        """Test basic backbone comparison."""
        comparison = compare_backbones(sample_graph, weight_attribute='weight')
        
        # Check that all three networks are compared
        assert 'original' in comparison
        assert 'mst' in comparison
        assert 'pmfg' in comparison
        
        # Check that statistics are computed
        for key in ['original', 'mst', 'pmfg']:
            stats = comparison[key]
            assert 'n_nodes' in stats
            assert 'n_edges' in stats
            assert 'density' in stats
            assert 'avg_weight' in stats
    
    def test_compare_backbones_edge_counts(self, sample_graph):
        """Test that edge counts follow expected relationship."""
        comparison = compare_backbones(sample_graph, weight_attribute='weight')
        
        n_original = comparison['original']['n_edges']
        n_mst = comparison['mst']['n_edges']
        n_pmfg = comparison['pmfg']['n_edges']
        
        # Relationship: MST <= PMFG <= Original
        assert n_mst <= n_pmfg <= n_original
    
    def test_compare_backbones_weight_statistics(self, sample_graph):
        """Test that weight statistics are computed correctly."""
        comparison = compare_backbones(sample_graph, weight_attribute='weight')
        
        for key in ['original', 'mst', 'pmfg']:
            stats = comparison[key]
            
            if stats['n_edges'] > 0:
                assert stats['avg_weight'] is not None
                assert stats['std_weight'] is not None
                assert stats['min_weight'] is not None
                assert stats['max_weight'] is not None
                assert stats['min_weight'] <= stats['avg_weight'] <= stats['max_weight']
    
    def test_print_backbone_comparison(self, sample_graph, capsys):
        """Test that backbone comparison prints without error."""
        print_backbone_comparison(
            sample_graph,
            weight_attribute='weight',
            name="Test Network"
        )
        
        captured = capsys.readouterr()
        assert "Test Network" in captured.out
        assert "Original Network" in captured.out
        assert "Minimum Spanning Tree (MST)" in captured.out
        assert "Planar Maximally Filtered Graph (PMFG)" in captured.out
        assert "Nodes:" in captured.out
        assert "Edges:" in captured.out


class TestIntegration:
    """Integration tests for backbone extraction."""
    
    def test_full_backbone_workflow(self, sample_corr_matrix):
        """Test complete workflow: correlation -> graph -> MST & PMFG."""
        # Step 1: Create graph
        G = correlation_to_graph(
            sample_corr_matrix,
            threshold=0.0,
            distance_transform=True
        )
        
        # Step 2: Extract MST
        mst = extract_mst(G, weight_attribute='weight', validate=True)
        
        # Step 3: Extract PMFG
        pmfg = extract_pmfg(G, weight_attribute='weight', validate=True)
        
        # Step 4: Compare
        comparison = compare_backbones(G, weight_attribute='weight')
        
        # Verify workflow completed successfully
        assert mst.number_of_edges() == G.number_of_nodes() - 1
        assert pmfg.number_of_edges() >= mst.number_of_edges()
        assert comparison['mst']['n_edges'] == mst.number_of_edges()
        assert comparison['pmfg']['n_edges'] == pmfg.number_of_edges()
    
    def test_backbone_extraction_with_filtering(self, sample_corr_matrix):
        """Test backbone extraction after threshold filtering."""
        # Create filtered graph
        G = correlation_to_graph(
            sample_corr_matrix,
            threshold=0.1,
            distance_transform=True
        )
        
        if G.number_of_edges() > 0:
            # Extract backbones
            mst = extract_mst(G, weight_attribute='weight')
            pmfg = extract_pmfg(G, weight_attribute='weight')
            
            # Verify properties
            assert mst.number_of_edges() <= G.number_of_edges()
            assert pmfg.number_of_edges() <= G.number_of_edges()
    
    def test_mst_selects_strongest_connections(self, sample_graph):
        """Test that MST selects strongest connections (lowest distances)."""
        mst = extract_mst(sample_graph, weight_attribute='weight')
        
        # Get MST edge weights
        mst_weights = [data['weight'] for _, _, data in mst.edges(data=True)]
        
        # MST should select edges with low weights (high correlations)
        avg_mst_weight = np.mean(mst_weights)
        
        # Get all edge weights
        all_weights = [data['weight'] for _, _, data in sample_graph.edges(data=True)]
        avg_all_weight = np.mean(all_weights)
        
        # MST average weight should be less than or equal to overall average
        # (MST selects strongest = lowest distance = lowest weight)
        assert avg_mst_weight <= avg_all_weight
    
    def test_pmfg_preserves_more_structure(self, sample_graph):
        """Test that PMFG preserves more structure than MST."""
        mst = extract_mst(sample_graph, weight_attribute='weight')
        pmfg = extract_pmfg(sample_graph, weight_attribute='weight')
        
        # PMFG should have more edges (more structure)
        assert pmfg.number_of_edges() > mst.number_of_edges()
        
        # PMFG should have higher density
        mst_density = nx.density(mst)
        pmfg_density = nx.density(pmfg)
        assert pmfg_density > mst_density


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

