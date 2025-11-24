"""Temporal cache for network snapshots.

This module provides utilities for pre-computing, caching, and managing
network snapshots across different time points for temporal visualization.
"""

from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import pandas as pd
import networkx as nx
import pickle
import warnings
from datetime import datetime

from src.utils.logger import get_logger
from src.utils.cache import CacheManager


logger = get_logger(name="utils.temporal_cache")


class TemporalCache:
    """Manages cached network snapshots across time points."""
    
    def __init__(
        self,
        cache_dir: Optional[Path] = None,
        cache_format: str = "pickle",
    ):
        """Initialize temporal cache.
        
        Args:
            cache_dir: Directory for cache storage. If None, uses default cache.
            cache_format: Cache format ('pickle', 'parquet', 'json')
        """
        # CacheManager expects a string/Path, not None - use default if None
        if cache_dir is None:
            cache_dir_str = "data/cache"
        else:
            cache_dir_str = str(cache_dir) if isinstance(cache_dir, Path) else cache_dir
        self.cache_manager = CacheManager(cache_dir_str)
        self.cache_format = cache_format
        self._snapshots: Dict[pd.Timestamp, nx.Graph] = {}
        self._metadata: Dict[pd.Timestamp, Dict[str, Any]] = {}
    
    def precompute_networks(
        self,
        correlation_matrices: Dict[pd.Timestamp, pd.DataFrame],
        filter_method: str = "threshold",
        filter_params: Optional[Dict[str, Any]] = None,
        node_attributes: Optional[pd.DataFrame] = None,
        show_progress: bool = True,
    ) -> Dict[pd.Timestamp, nx.Graph]:
        """Pre-compute network snapshots for all time points.
        
        Args:
            correlation_matrices: Dictionary mapping timestamps to correlation matrices
            filter_method: Network filtering method ('threshold', 'top_k', 'mst', 'pmfg')
            filter_params: Parameters for filtering (e.g., {'threshold': 0.5})
            node_attributes: Optional DataFrame with node metadata
            show_progress: If True, show progress bar
        
        Returns:
            Dictionary mapping timestamps to NetworkX graphs
        """
        from src.analytics.network import correlation_to_graph
        from src.analytics.backbone import extract_mst, extract_pmfg
        from src.analytics.community import detect_communities_leiden
        
        filter_params = filter_params or {}
        networks = {}
        
        timestamps = sorted(correlation_matrices.keys())
        
        if show_progress:
            from tqdm import tqdm
            pbar = tqdm(total=len(timestamps), desc="Pre-computing networks")
        
        for timestamp in timestamps:
            corr_matrix = correlation_matrices[timestamp]
            
            try:
                if filter_method == "threshold":
                    threshold = filter_params.get("threshold", 0.5)
                    G = correlation_to_graph(
                        corr_matrix,
                        threshold=threshold,
                        node_attributes=node_attributes,
                    )
                
                elif filter_method == "top_k":
                    top_k = filter_params.get("top_k", 10)
                    G = correlation_to_graph(
                        corr_matrix,
                        top_k=top_k,
                        node_attributes=node_attributes,
                    )
                
                elif filter_method == "mst":
                    # Create full graph first, then extract MST
                    G_full = correlation_to_graph(
                        corr_matrix,
                        threshold=0.0,  # Include all edges for MST
                        node_attributes=node_attributes,
                    )
                    G = extract_mst(G_full)
                
                elif filter_method == "pmfg":
                    # Create full graph first, then extract PMFG
                    G_full = correlation_to_graph(
                        corr_matrix,
                        threshold=0.0,  # Include all edges for PMFG
                        node_attributes=node_attributes,
                    )
                    G = extract_pmfg(G_full)
                
                else:
                    raise ValueError(f"Unknown filter method: {filter_method}")
                
                # Detect communities and add to node attributes
                if G is not None and G.number_of_nodes() > 0:
                    try:
                        if G.number_of_edges() > 0:
                            communities = detect_communities_leiden(
                                G,
                                resolution=1.0,
                                weight_attribute='correlation',
                                seed=42
                            )
                            for node, comm_id in communities.items():
                                G.nodes[node]['community'] = str(comm_id)
                        else:
                            # No edges - each node is its own community
                            for i, node in enumerate(G.nodes()):
                                G.nodes[node]['community'] = str(i)
                    except ImportError:
                        # Libraries not available - assign all to community 0
                        logger.debug("Community detection libraries not available")
                        for node in G.nodes():
                            G.nodes[node]['community'] = "0"
                    except Exception as e:
                        # Error in community detection - assign all to community 0
                        logger.debug(f"Error in community detection: {e}")
                        for node in G.nodes():
                            G.nodes[node]['community'] = "0"
                
                networks[timestamp] = G
                
                # Store metadata
                self._metadata[timestamp] = {
                    "n_nodes": G.number_of_nodes(),
                    "n_edges": G.number_of_edges(),
                    "filter_method": filter_method,
                    "filter_params": filter_params,
                }
                
            except Exception as e:
                logger.warning(f"Failed to compute network for {timestamp}: {e}")
                continue
            
            if show_progress:
                pbar.update(1)
        
        if show_progress:
            pbar.close()
        
        self._snapshots.update(networks)
        logger.info(f"Pre-computed {len(networks)} network snapshots")
        
        return networks
    
    def get_network(
        self,
        timestamp: pd.Timestamp,
        use_cache: bool = True,
    ) -> Optional[nx.Graph]:
        """Get network for a specific timestamp.
        
        Args:
            timestamp: Timestamp to retrieve
            use_cache: If True, check cache first
        
        Returns:
            NetworkX graph or None if not found
        """
        # Check in-memory cache first
        if timestamp in self._snapshots:
            return self._snapshots[timestamp]
        
        # Check disk cache if enabled
        if use_cache:
            cached = self._load_from_cache(timestamp)
            if cached is not None:
                self._snapshots[timestamp] = cached
                return cached
        
        return None
    
    def save_cache(
        self,
        cache_name: str = "temporal_networks",
    ) -> None:
        """Save all cached networks to disk.
        
        Args:
            cache_name: Name for the cache file
        """
        if not self._snapshots:
            logger.warning("No networks to cache")
            return
        
        # Use the network_dir directly from cache_manager
        cache_path = self.cache_manager.network_dir / f"{cache_name}.pkl"
        
        cache_data = {
            "snapshots": self._snapshots,
            "metadata": self._metadata,
            "created": datetime.now().isoformat(),
        }
        
        with open(cache_path, "wb") as f:
            pickle.dump(cache_data, f)
        
        logger.info(f"Saved {len(self._snapshots)} networks to {cache_path}")
    
    def load_cache(
        self,
        cache_name: str = "temporal_networks",
    ) -> int:
        """Load cached networks from disk.
        
        Args:
            cache_name: Name of the cache file
        
        Returns:
            Number of networks loaded
        """
        cache_path = self.cache_manager.network_dir / f"{cache_name}.pkl"
        
        if not cache_path.exists():
            logger.warning(f"Cache file not found: {cache_path}")
            return 0
        
        try:
            with open(cache_path, "rb") as f:
                cache_data = pickle.load(f)
            
            self._snapshots = cache_data.get("snapshots", {})
            self._metadata = cache_data.get("metadata", {})
            
            logger.info(f"Loaded {len(self._snapshots)} networks from cache")
            return len(self._snapshots)
        
        except Exception as e:
            logger.error(f"Failed to load cache: {e}")
            return 0
    
    def _load_from_cache(self, timestamp: pd.Timestamp) -> Optional[nx.Graph]:
        """Load a single network from cache (internal method)."""
        # For now, this is a placeholder
        # In production, could implement lazy loading from disk
        return None
    
    def get_available_timestamps(self) -> List[pd.Timestamp]:
        """Get list of available timestamps.
        
        Returns:
            Sorted list of timestamps
        """
        return sorted(self._snapshots.keys())
    
    def get_metadata(self, timestamp: pd.Timestamp) -> Optional[Dict[str, Any]]:
        """Get metadata for a specific timestamp.
        
        Args:
            timestamp: Timestamp to query
        
        Returns:
            Metadata dictionary or None
        """
        return self._metadata.get(timestamp)
    
    def clear_cache(self) -> None:
        """Clear all cached networks."""
        self._snapshots.clear()
        self._metadata.clear()
        logger.info("Cleared temporal cache")


def get_temporal_range(
    timestamps: List[pd.Timestamp],
) -> Tuple[pd.Timestamp, pd.Timestamp]:
    """Get start and end timestamps from a list.
    
    Args:
        timestamps: List of timestamps
    
    Returns:
        Tuple of (start_date, end_date)
    """
    if not timestamps:
        raise ValueError("Empty timestamp list")
    
    sorted_timestamps = sorted(timestamps)
    return sorted_timestamps[0], sorted_timestamps[-1]


def filter_timestamps_by_range(
    timestamps: List[pd.Timestamp],
    start_date: Optional[pd.Timestamp] = None,
    end_date: Optional[pd.Timestamp] = None,
) -> List[pd.Timestamp]:
    """Filter timestamps by date range.
    
    Args:
        timestamps: List of timestamps
        start_date: Optional start date (inclusive)
        end_date: Optional end date (inclusive)
    
    Returns:
        Filtered list of timestamps
    """
    filtered = timestamps
    
    if start_date is not None:
        filtered = [ts for ts in filtered if ts >= start_date]
    
    if end_date is not None:
        filtered = [ts for ts in filtered if ts <= end_date]
    
    return filtered

