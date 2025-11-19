"""Tests for temporal cache module.

This module tests the temporal cache functionality for managing
network snapshots across different time points.
"""

import pytest
import pandas as pd
import networkx as nx
import numpy as np
from pathlib import Path
import tempfile
import shutil

from src.utils.temporal_cache import (
    TemporalCache,
    get_temporal_range,
    filter_timestamps_by_range,
)


class TestTemporalCache:
    """Test TemporalCache class."""
    
    def test_initialization(self):
        """Test cache initialization."""
        cache = TemporalCache()
        
        assert cache._snapshots == {}
        assert cache._metadata == {}
    
    def test_precompute_networks_threshold(self):
        """Test pre-computing networks with threshold filtering."""
        # Create sample correlation matrices
        timestamps = [
            pd.Timestamp("2020-01-01"),
            pd.Timestamp("2020-01-02"),
        ]
        
        correlation_matrices = {}
        for ts in timestamps:
            corr_matrix = pd.DataFrame(
                [[1.0, 0.7, 0.3], [0.7, 1.0, 0.5], [0.3, 0.5, 1.0]],
                index=["A", "B", "C"],
                columns=["A", "B", "C"],
            )
            correlation_matrices[ts] = corr_matrix
        
        cache = TemporalCache()
        networks = cache.precompute_networks(
            correlation_matrices,
            filter_method="threshold",
            filter_params={"threshold": 0.5},
            show_progress=False,
        )
        
        assert len(networks) == 2
        assert timestamps[0] in networks
        assert timestamps[1] in networks
        
        # Check that threshold filtering worked
        G = networks[timestamps[0]]
        assert G.number_of_nodes() == 3
        # Should have edges with |correlation| >= 0.5
        assert G.number_of_edges() >= 2  # At least A-B and B-C
    
    def test_precompute_networks_top_k(self):
        """Test pre-computing networks with top-k filtering."""
        timestamps = [pd.Timestamp("2020-01-01")]
        
        corr_matrix = pd.DataFrame(
            [[1.0, 0.9, 0.8, 0.1], [0.9, 1.0, 0.7, 0.2], [0.8, 0.7, 1.0, 0.3], [0.1, 0.2, 0.3, 1.0]],
            index=["A", "B", "C", "D"],
            columns=["A", "B", "C", "D"],
        )
        
        correlation_matrices = {timestamps[0]: corr_matrix}
        
        cache = TemporalCache()
        networks = cache.precompute_networks(
            correlation_matrices,
            filter_method="top_k",
            filter_params={"top_k": 2},
            show_progress=False,
        )
        
        G = networks[timestamps[0]]
        # Each node should have at most 2 edges (top-k)
        # But can be selected by others, so total edges can be more
        assert G.number_of_nodes() == 4
    
    def test_get_network(self):
        """Test retrieving network from cache."""
        cache = TemporalCache()
        
        # Add a network manually
        G = nx.Graph()
        G.add_edge("A", "B")
        timestamp = pd.Timestamp("2020-01-01")
        cache._snapshots[timestamp] = G
        
        retrieved = cache.get_network(timestamp)
        
        assert retrieved is not None
        assert retrieved.number_of_edges() == 1
    
    def test_get_network_not_found(self):
        """Test retrieving non-existent network."""
        cache = TemporalCache()
        
        timestamp = pd.Timestamp("2020-01-01")
        retrieved = cache.get_network(timestamp)
        
        assert retrieved is None
    
    def test_save_and_load_cache(self, tmp_path):
        """Test saving and loading cache."""
        cache = TemporalCache(cache_dir=tmp_path)
        
        # Add some networks
        G1 = nx.Graph()
        G1.add_edge("A", "B")
        G2 = nx.Graph()
        G2.add_edge("C", "D")
        
        timestamp1 = pd.Timestamp("2020-01-01")
        timestamp2 = pd.Timestamp("2020-01-02")
        
        cache._snapshots[timestamp1] = G1
        cache._snapshots[timestamp2] = G2
        cache._metadata[timestamp1] = {"n_nodes": 2, "n_edges": 1}
        cache._metadata[timestamp2] = {"n_nodes": 2, "n_edges": 1}
        
        # Save cache
        cache.save_cache("test_cache")
        
        # Create new cache and load
        new_cache = TemporalCache(cache_dir=tmp_path)
        loaded_count = new_cache.load_cache("test_cache")
        
        assert loaded_count == 2
        assert timestamp1 in new_cache._snapshots
        assert timestamp2 in new_cache._snapshots
        assert new_cache._snapshots[timestamp1].number_of_edges() == 1
    
    def test_get_available_timestamps(self):
        """Test getting available timestamps."""
        cache = TemporalCache()
        
        timestamps = [
            pd.Timestamp("2020-01-02"),
            pd.Timestamp("2020-01-01"),
            pd.Timestamp("2020-01-03"),
        ]
        
        for ts in timestamps:
            cache._snapshots[ts] = nx.Graph()
        
        available = cache.get_available_timestamps()
        
        assert len(available) == 3
        assert available == sorted(timestamps)  # Should be sorted
    
    def test_get_metadata(self):
        """Test getting metadata for timestamp."""
        cache = TemporalCache()
        
        timestamp = pd.Timestamp("2020-01-01")
        metadata = {"n_nodes": 5, "n_edges": 10}
        cache._metadata[timestamp] = metadata
        
        retrieved = cache.get_metadata(timestamp)
        
        assert retrieved == metadata
    
    def test_clear_cache(self):
        """Test clearing cache."""
        cache = TemporalCache()
        
        cache._snapshots[pd.Timestamp("2020-01-01")] = nx.Graph()
        cache._metadata[pd.Timestamp("2020-01-01")] = {}
        
        cache.clear_cache()
        
        assert len(cache._snapshots) == 0
        assert len(cache._metadata) == 0


class TestTemporalUtilities:
    """Test temporal utility functions."""
    
    def test_get_temporal_range(self):
        """Test getting temporal range."""
        timestamps = [
            pd.Timestamp("2020-01-03"),
            pd.Timestamp("2020-01-01"),
            pd.Timestamp("2020-01-02"),
        ]
        
        start, end = get_temporal_range(timestamps)
        
        assert start == pd.Timestamp("2020-01-01")
        assert end == pd.Timestamp("2020-01-03")
    
    def test_get_temporal_range_empty(self):
        """Test getting range from empty list."""
        with pytest.raises(ValueError, match="Empty timestamp list"):
            get_temporal_range([])
    
    def test_filter_timestamps_by_range(self):
        """Test filtering timestamps by date range."""
        timestamps = [
            pd.Timestamp("2020-01-01"),
            pd.Timestamp("2020-01-15"),
            pd.Timestamp("2020-02-01"),
            pd.Timestamp("2020-02-15"),
            pd.Timestamp("2020-03-01"),
        ]
        
        # Filter by start date
        filtered = filter_timestamps_by_range(
            timestamps,
            start_date=pd.Timestamp("2020-02-01"),
        )
        assert len(filtered) == 3
        assert all(ts >= pd.Timestamp("2020-02-01") for ts in filtered)
        
        # Filter by end date
        filtered = filter_timestamps_by_range(
            timestamps,
            end_date=pd.Timestamp("2020-02-01"),
        )
        assert len(filtered) == 3
        assert all(ts <= pd.Timestamp("2020-02-01") for ts in filtered)
        
        # Filter by both
        filtered = filter_timestamps_by_range(
            timestamps,
            start_date=pd.Timestamp("2020-01-15"),
            end_date=pd.Timestamp("2020-02-15"),
        )
        assert len(filtered) == 3
        assert all(
            pd.Timestamp("2020-01-15") <= ts <= pd.Timestamp("2020-02-15")
            for ts in filtered
        )
    
    def test_filter_timestamps_no_filter(self):
        """Test filtering with no date range (returns all)."""
        timestamps = [
            pd.Timestamp("2020-01-01"),
            pd.Timestamp("2020-01-02"),
        ]
        
        filtered = filter_timestamps_by_range(timestamps)
        
        assert len(filtered) == 2
        assert filtered == timestamps


class TestIntegration:
    """Integration tests for temporal cache."""
    
    def test_full_workflow(self):
        """Test complete workflow from correlation matrices to cached networks."""
        # Create correlation matrices
        timestamps = [
            pd.Timestamp("2020-01-01"),
            pd.Timestamp("2020-01-02"),
        ]
        
        correlation_matrices = {}
        for ts in timestamps:
            corr_matrix = pd.DataFrame(
                [[1.0, 0.8], [0.8, 1.0]],
                index=["A", "B"],
                columns=["A", "B"],
            )
            correlation_matrices[ts] = corr_matrix
        
        # Pre-compute networks
        cache = TemporalCache()
        networks = cache.precompute_networks(
            correlation_matrices,
            filter_method="threshold",
            filter_params={"threshold": 0.5},
            show_progress=False,
        )
        
        # Verify networks
        assert len(networks) == 2
        
        # Get available timestamps
        available = cache.get_available_timestamps()
        assert len(available) == 2
        
        # Get network for specific timestamp
        G = cache.get_network(timestamps[0])
        assert G is not None
        assert G.number_of_nodes() == 2
        
        # Get metadata
        metadata = cache.get_metadata(timestamps[0])
        assert metadata is not None
        assert "n_nodes" in metadata

