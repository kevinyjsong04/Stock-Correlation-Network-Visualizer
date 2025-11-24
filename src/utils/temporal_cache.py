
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

    def __init__(
        self,
        cache_dir: Optional[Path] = None,
        cache_format: str = "pickle",
    ):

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

                    G_full = correlation_to_graph(
                        corr_matrix,
                        threshold=0.0,
                        node_attributes=node_attributes,
                    )
                    G = extract_mst(G_full)

                elif filter_method == "pmfg":

                    G_full = correlation_to_graph(
                        corr_matrix,
                        threshold=0.0,
                        node_attributes=node_attributes,
                    )
                    G = extract_pmfg(G_full)

                else:
                    raise ValueError(f"Unknown filter method: {filter_method}")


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

                            for i, node in enumerate(G.nodes()):
                                G.nodes[node]['community'] = str(i)
                    except ImportError:

                        logger.debug("Community detection libraries not available")
                        for node in G.nodes():
                            G.nodes[node]['community'] = "0"
                    except Exception as e:

                        logger.debug(f"Error in community detection: {e}")
                        for node in G.nodes():
                            G.nodes[node]['community'] = "0"

                networks[timestamp] = G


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

        if timestamp in self._snapshots:
            return self._snapshots[timestamp]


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
        if not self._snapshots:
            logger.warning("No networks to cache")
            return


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


        return None

    def get_available_timestamps(self) -> List[pd.Timestamp]:
        return sorted(self._snapshots.keys())

    def get_metadata(self, timestamp: pd.Timestamp) -> Optional[Dict[str, Any]]:
        return self._metadata.get(timestamp)

    def clear_cache(self) -> None:
        self._snapshots.clear()
        self._metadata.clear()
        logger.info("Cleared temporal cache")

def get_temporal_range(
    timestamps: List[pd.Timestamp],
) -> Tuple[pd.Timestamp, pd.Timestamp]:
    if not timestamps:
        raise ValueError("Empty timestamp list")

    sorted_timestamps = sorted(timestamps)
    return sorted_timestamps[0], sorted_timestamps[-1]

def filter_timestamps_by_range(
    timestamps: List[pd.Timestamp],
    start_date: Optional[pd.Timestamp] = None,
    end_date: Optional[pd.Timestamp] = None,
) -> List[pd.Timestamp]:
    filtered = timestamps

    if start_date is not None:
        filtered = [ts for ts in filtered if ts >= start_date]

    if end_date is not None:
        filtered = [ts for ts in filtered if ts <= end_date]

    return filtered