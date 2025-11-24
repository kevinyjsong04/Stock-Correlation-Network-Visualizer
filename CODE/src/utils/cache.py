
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

    def __init__(self, cache_dir: Union[str, Path] = 'data/cache'):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)


        self.correlation_dir = self.cache_dir / 'correlations'
        self.network_dir = self.cache_dir / 'networks'
        self.misc_dir = self.cache_dir / 'misc'

        for subdir in [self.correlation_dir, self.network_dir, self.misc_dir]:
            subdir.mkdir(exist_ok=True)

    def _generate_cache_key(self, **params) -> str:

        sorted_params = sorted(params.items())
        param_str = json.dumps(sorted_params, sort_keys=True, default=str)


        hash_obj = hashlib.sha256(param_str.encode())
        return hash_obj.hexdigest()[:16]

    def _get_cache_path(
        self,
        cache_type: str,
        cache_key: str,
        format: str = 'pkl'
    ) -> Path:
        if cache_type == 'correlation':
            base_dir = self.correlation_dir
        elif cache_type == 'network':
            base_dir = self.network_dir
        else:
            base_dir = self.misc_dir

        return base_dir / f"{cache_key}.{format}"

    def _get_metadata_path(self, cache_path: Path) -> Path:
        return cache_path.with_suffix('.meta.json')

    def save_correlation_matrix(
        self,
        corr_matrix: pd.DataFrame,
        cache_name: str,
        metadata: Optional[Dict] = None,
        format: str = 'parquet'
    ) -> Path:
        if format not in ['parquet', 'csv']:
            raise ValueError(f"Unsupported format: {format}")


        cache_key = f"{cache_name}_{self._generate_cache_key(shape=corr_matrix.shape)}"
        cache_path = self._get_cache_path('correlation', cache_key, format)


        if format == 'parquet':
            corr_matrix.to_parquet(cache_path)
        else:
            corr_matrix.to_csv(cache_path)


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

        if shape:
            cache_key = f"{cache_name}_{self._generate_cache_key(shape=shape)}"
        else:

            cache_key = cache_name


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

        cache_key = f"{cache_name}_{self._generate_cache_key(n_timestamps=len(rolling_corr))}"
        cache_dir = self.correlation_dir / cache_key
        cache_dir.mkdir(exist_ok=True)


        timestamps_saved = []
        for timestamp, corr_matrix in rolling_corr.items():

            ts_str = timestamp.strftime('%Y%m%d')
            file_path = cache_dir / f"corr_{ts_str}.parquet"
            corr_matrix.to_parquet(file_path)
            timestamps_saved.append(timestamp.isoformat())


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

        if n_timestamps:
            cache_key = f"{cache_name}_{self._generate_cache_key(n_timestamps=n_timestamps)}"
            cache_dir = self.correlation_dir / cache_key
        else:

            matches = list(self.correlation_dir.glob(f"{cache_name}_*"))
            if not matches:
                return None
            cache_dir = matches[0]

        if not cache_dir.exists() or not cache_dir.is_dir():
            return None


        meta_path = cache_dir / 'metadata.json'
        if not meta_path.exists():
            warnings.warn(f"Metadata not found for cache: {cache_name}")
            return None

        with open(meta_path, 'r') as f:
            meta = json.load(f)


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
        cache_key = f"{cache_name}_{self._generate_cache_key(type=type(obj).__name__)}"
        cache_path = self._get_cache_path(cache_type, cache_key, 'pkl')


        with open(cache_path, 'wb') as f:
            pickle.dump(obj, f)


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

        if cache_type == 'correlation':
            search_dir = self.correlation_dir
        elif cache_type == 'network':
            search_dir = self.network_dir
        else:
            search_dir = self.misc_dir


        for cache_path in search_dir.glob(f"{cache_name}_*.pkl"):
            with open(cache_path, 'rb') as f:
                return pickle.load(f)

        return None

    def list_caches(
        self,
        cache_type: Optional[str] = None
    ) -> List[Dict]:
        caches = []


        if cache_type == 'correlation':
            search_dirs = [self.correlation_dir]
        elif cache_type == 'network':
            search_dirs = [self.network_dir]
        elif cache_type == 'misc':
            search_dirs = [self.misc_dir]
        else:
            search_dirs = [self.correlation_dir, self.network_dir, self.misc_dir]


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
        deleted_count = 0


        caches = self.list_caches(cache_type)

        for cache in caches:

            if cache_name and cache['cache_name'] != cache_name:
                continue


            if older_than_days:
                created_at = datetime.fromisoformat(cache['created_at'])
                age_days = (datetime.now() - created_at).days
                if age_days < older_than_days:
                    continue


            cache_path = Path(cache['cache_path'])
            if cache_path.exists():
                cache_path.unlink()
                deleted_count += 1

            meta_path = Path(cache['cache_path'] + '.meta.json')
            if meta_path.exists():
                meta_path.unlink()

        return deleted_count

    def get_cache_size(self) -> Dict[str, float]:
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
            sizes[cache_type] = total_bytes / (1024 * 1024)

        sizes['total'] = sum(v for k, v in sizes.items() if k != 'total')

        return sizes