"""
Caching system for expensive computations (correlations, network snapshots).

This module provides efficient serialization and caching for correlation matrices
and other computationally expensive objects to speed up interactive exploration.
"""

import pandas as pd
import numpy as np
import pickle
import json
import hashlib
from pathlib import Path
from typing import Any, Dict, Optional, Union, List
from datetime import datetime
import warnings


class CacheManager:
    """
    Manages caching of correlation matrices and other expensive computations.
    
    Features:
    - Automatic cache key generation from parameters
    - Multiple serialization formats (pickle, parquet, json)
    - Cache expiration and invalidation
    - Metadata tracking (creation time, parameters, data shape)
    """
    
    def __init__(self, cache_dir: Union[str, Path] = 'data/cache'):
        """
        Initialize cache manager.
        
        Args:
            cache_dir: Directory to store cache files (created if doesn't exist)
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Subdirectories for different cache types
        self.correlation_dir = self.cache_dir / 'correlations'
        self.network_dir = self.cache_dir / 'networks'
        self.misc_dir = self.cache_dir / 'misc'
        
        for subdir in [self.correlation_dir, self.network_dir, self.misc_dir]:
            subdir.mkdir(exist_ok=True)
    
    def _generate_cache_key(self, **params) -> str:
        """
        Generate unique cache key from parameters.
        
        Args:
            **params: Any parameters that define the cached object
        
        Returns:
            Hex string hash of parameters
        """
        # Sort params for consistency
        sorted_params = sorted(params.items())
        param_str = json.dumps(sorted_params, sort_keys=True, default=str)
        
        # Generate hash
        hash_obj = hashlib.sha256(param_str.encode())
        return hash_obj.hexdigest()[:16]  # Use first 16 chars
    
    def _get_cache_path(
        self,
        cache_type: str,
        cache_key: str,
        format: str = 'pkl'
    ) -> Path:
        """Get full path for cache file."""
        if cache_type == 'correlation':
            base_dir = self.correlation_dir
        elif cache_type == 'network':
            base_dir = self.network_dir
        else:
            base_dir = self.misc_dir
        
        return base_dir / f"{cache_key}.{format}"
    
    def _get_metadata_path(self, cache_path: Path) -> Path:
        """Get path for metadata file."""
        return cache_path.with_suffix('.meta.json')
    
    def save_correlation_matrix(
        self,
        corr_matrix: pd.DataFrame,
        cache_name: str,
        metadata: Optional[Dict] = None,
        format: str = 'parquet'
    ) -> Path:
        """
        Save correlation matrix to cache.
        
        Args:
            corr_matrix: Correlation matrix to cache
            cache_name: Descriptive name for this cache
            metadata: Optional metadata (e.g., window size, date range)
            format: 'parquet' (fast, compact) or 'csv' (human-readable)
        
        Returns:
            Path to cached file
        """
        if format not in ['parquet', 'csv']:
            raise ValueError(f"Unsupported format: {format}")
        
        # Generate cache key
        cache_key = f"{cache_name}_{self._generate_cache_key(shape=corr_matrix.shape)}"
        cache_path = self._get_cache_path('correlation', cache_key, format)
        
        # Save correlation matrix
        if format == 'parquet':
            corr_matrix.to_parquet(cache_path)
        else:
            corr_matrix.to_csv(cache_path)
        
        # Save metadata
        meta = {
            'cache_name': cache_name,
            'created_at': datetime.now().isoformat(),
            'shape': corr_matrix.shape,
            'tickers': list(corr_matrix.columns),
            'format': format
        }
        if metadata:
            meta.update(metadata)
        
        meta_path = self._get_metadata_path(cache_path)
        with open(meta_path, 'w') as f:
            json.dump(meta, f, indent=2)
        
        return cache_path
    
    def load_correlation_matrix(
        self,
        cache_name: str,
        shape: Optional[tuple] = None
    ) -> Optional[pd.DataFrame]:
        """
        Load correlation matrix from cache.
        
        Args:
            cache_name: Name used when saving
            shape: Expected shape (optional, for validation)
        
        Returns:
            Correlation matrix or None if not found
        """
        # Try to find cache file
        if shape:
            cache_key = f"{cache_name}_{self._generate_cache_key(shape=shape)}"
        else:
            # Search for any file matching cache_name
            cache_key = cache_name
        
        # Try parquet first, then csv
        for format in ['parquet', 'csv']:
            cache_path = self._get_cache_path('correlation', cache_key, format)
            if cache_path.exists():
                if format == 'parquet':
                    return pd.read_parquet(cache_path)
                else:
                    return pd.read_csv(cache_path, index_col=0)
        
        return None
    
    def save_rolling_correlation(
        self,
        rolling_corr: Dict[pd.Timestamp, pd.DataFrame],
        cache_name: str,
        metadata: Optional[Dict] = None
    ) -> Path:
        """
        Save rolling correlation (dict of matrices) to cache.
        
        Args:
            rolling_corr: Dictionary mapping timestamps to correlation matrices
            cache_name: Descriptive name
            metadata: Optional metadata
        
        Returns:
            Path to cache directory
        """
        # Create subdirectory for this rolling correlation
        cache_key = f"{cache_name}_{self._generate_cache_key(n_timestamps=len(rolling_corr))}"
        cache_dir = self.correlation_dir / cache_key
        cache_dir.mkdir(exist_ok=True)
        
        # Save each timestamp's correlation matrix
        timestamps_saved = []
        for timestamp, corr_matrix in rolling_corr.items():
            # Use ISO format timestamp in filename
            ts_str = timestamp.strftime('%Y%m%d')
            file_path = cache_dir / f"corr_{ts_str}.parquet"
            corr_matrix.to_parquet(file_path)
            timestamps_saved.append(timestamp.isoformat())
        
        # Save metadata with timestamp index
        meta = {
            'cache_name': cache_name,
            'created_at': datetime.now().isoformat(),
            'n_timestamps': len(rolling_corr),
            'timestamps': timestamps_saved,
            'shape': list(rolling_corr.values())[0].shape if rolling_corr else None
        }
        if metadata:
            meta.update(metadata)
        
        meta_path = cache_dir / 'metadata.json'
        with open(meta_path, 'w') as f:
            json.dump(meta, f, indent=2)
        
        return cache_dir
    
    def load_rolling_correlation(
        self,
        cache_name: str,
        n_timestamps: Optional[int] = None
    ) -> Optional[Dict[pd.Timestamp, pd.DataFrame]]:
        """
        Load rolling correlation from cache.
        
        Args:
            cache_name: Name used when saving
            n_timestamps: Expected number of timestamps (optional)
        
        Returns:
            Dictionary of correlation matrices or None if not found
        """
        # Find cache directory - try exact match first, then glob
        if n_timestamps:
            cache_key = f"{cache_name}_{self._generate_cache_key(n_timestamps=n_timestamps)}"
            cache_dir = self.correlation_dir / cache_key
        else:
            # Search for any directory starting with cache_name
            matches = list(self.correlation_dir.glob(f"{cache_name}_*"))
            if not matches:
                return None
            cache_dir = matches[0]  # Use first match
        
        if not cache_dir.exists() or not cache_dir.is_dir():
            return None
        
        # Load metadata to get timestamps
        meta_path = cache_dir / 'metadata.json'
        if not meta_path.exists():
            warnings.warn(f"Metadata not found for cache: {cache_name}")
            return None
        
        with open(meta_path, 'r') as f:
            meta = json.load(f)
        
        # Load all correlation matrices
        rolling_corr = {}
        for timestamp_str in meta['timestamps']:
            timestamp = pd.Timestamp(timestamp_str)
            ts_str = timestamp.strftime('%Y%m%d')
            file_path = cache_dir / f"corr_{ts_str}.parquet"
            
            if file_path.exists():
                rolling_corr[timestamp] = pd.read_parquet(file_path)
        
        return rolling_corr
    
    def save_object(
        self,
        obj: Any,
        cache_name: str,
        cache_type: str = 'misc',
        metadata: Optional[Dict] = None
    ) -> Path:
        """
        Save arbitrary Python object to cache (using pickle).
        
        Args:
            obj: Any picklable Python object
            cache_name: Descriptive name
            cache_type: 'correlation', 'network', or 'misc'
            metadata: Optional metadata
        
        Returns:
            Path to cached file
        """
        cache_key = f"{cache_name}_{self._generate_cache_key(type=type(obj).__name__)}"
        cache_path = self._get_cache_path(cache_type, cache_key, 'pkl')
        
        # Save object
        with open(cache_path, 'wb') as f:
            pickle.dump(obj, f)
        
        # Save metadata
        meta = {
            'cache_name': cache_name,
            'created_at': datetime.now().isoformat(),
            'type': type(obj).__name__
        }
        if metadata:
            meta.update(metadata)
        
        meta_path = self._get_metadata_path(cache_path)
        with open(meta_path, 'w') as f:
            json.dump(meta, f, indent=2)
        
        return cache_path
    
    def load_object(
        self,
        cache_name: str,
        cache_type: str = 'misc'
    ) -> Optional[Any]:
        """
        Load arbitrary Python object from cache.
        
        Args:
            cache_name: Name used when saving
            cache_type: 'correlation', 'network', or 'misc'
        
        Returns:
            Cached object or None if not found
        """
        # Search for cache file
        if cache_type == 'correlation':
            search_dir = self.correlation_dir
        elif cache_type == 'network':
            search_dir = self.network_dir
        else:
            search_dir = self.misc_dir
        
        # Find files matching cache_name
        for cache_path in search_dir.glob(f"{cache_name}_*.pkl"):
            with open(cache_path, 'rb') as f:
                return pickle.load(f)
        
        return None
    
    def list_caches(
        self,
        cache_type: Optional[str] = None
    ) -> List[Dict]:
        """
        List all caches with metadata.
        
        Args:
            cache_type: Filter by type ('correlation', 'network', 'misc')
                        If None, list all
        
        Returns:
            List of metadata dictionaries
        """
        caches = []
        
        # Determine which directories to search
        if cache_type == 'correlation':
            search_dirs = [self.correlation_dir]
        elif cache_type == 'network':
            search_dirs = [self.network_dir]
        elif cache_type == 'misc':
            search_dirs = [self.misc_dir]
        else:
            search_dirs = [self.correlation_dir, self.network_dir, self.misc_dir]
        
        # Find all metadata files
        for search_dir in search_dirs:
            for meta_path in search_dir.glob('**/*.meta.json'):
                with open(meta_path, 'r') as f:
                    meta = json.load(f)
                    meta['cache_path'] = str(meta_path.with_suffix(''))
                    caches.append(meta)
        
        return caches
    
    def clear_cache(
        self,
        cache_name: Optional[str] = None,
        cache_type: Optional[str] = None,
        older_than_days: Optional[int] = None
    ) -> int:
        """
        Clear cache files.
        
        Args:
            cache_name: Clear specific cache (if None, clear all)
            cache_type: Filter by type ('correlation', 'network', 'misc')
            older_than_days: Only clear files older than this many days
        
        Returns:
            Number of files deleted
        """
        deleted_count = 0
        
        # List caches to delete
        caches = self.list_caches(cache_type)
        
        for cache in caches:
            # Filter by cache_name
            if cache_name and cache['cache_name'] != cache_name:
                continue
            
            # Filter by age
            if older_than_days:
                created_at = datetime.fromisoformat(cache['created_at'])
                age_days = (datetime.now() - created_at).days
                if age_days < older_than_days:
                    continue
            
            # Delete cache file and metadata
            cache_path = Path(cache['cache_path'])
            if cache_path.exists():
                cache_path.unlink()
                deleted_count += 1
            
            meta_path = Path(cache['cache_path'] + '.meta.json')
            if meta_path.exists():
                meta_path.unlink()
        
        return deleted_count
    
    def get_cache_size(self) -> Dict[str, float]:
        """
        Get total size of cache directory.
        
        Returns:
            Dictionary with sizes in MB for each cache type
        """
        sizes = {
            'correlation': 0.0,
            'network': 0.0,
            'misc': 0.0,
            'total': 0.0
        }
        
        for cache_type, cache_dir in [
            ('correlation', self.correlation_dir),
            ('network', self.network_dir),
            ('misc', self.misc_dir)
        ]:
            total_bytes = sum(f.stat().st_size for f in cache_dir.rglob('*') if f.is_file())
            sizes[cache_type] = total_bytes / (1024 * 1024)  # Convert to MB
        
        sizes['total'] = sum(v for k, v in sizes.items() if k != 'total')
        
        return sizes

