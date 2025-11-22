#!/usr/bin/env python3
"""Launch the visualization app with cached data loaded."""

import json
from pathlib import Path
import pandas as pd

print("=" * 70)
print("LOADING CACHED DATA FOR VISUALIZATION")
print("=" * 70)

# Load metadata
metadata_file = Path("data/cache/viz_metadata.json")
if not metadata_file.exists():
    print("❌ Error: No cached data found!")
    print("   Run: python scripts/prepare_viz_data.py")
    exit(1)

with open(metadata_file) as f:
    metadata = json.load(f)

print(f"\n✓ Found cached data:")
print(f"  - {metadata['n_tickers']} stocks")
print(f"  - {metadata['n_timestamps']} time points")
print(f"  - Date range: {metadata['date_range'][0]} to {metadata['date_range'][1]}")
print(f"  - Correlation window: {metadata['window']} days")

# Load securities metadata
securities_file = Path("data/cache/securities_subset.csv")
securities = pd.read_csv(securities_file)
print(f"\n✓ Loaded securities metadata: {len(securities)} companies")
print(f"  Sectors: {securities['GICS Sector'].nunique()}")

# Load the cached correlation matrices using CacheManager
print("\n📊 Loading correlation matrices...")
from src.utils.cache import CacheManager

cache_manager = CacheManager(cache_dir=Path("data/cache"))
correlations = cache_manager.load_rolling_correlation(
    cache_name='viz_rolling_correlation'
)

if correlations is None:
    print("❌ Error: Could not load correlation matrices from cache!")
    exit(1)

print(f"  ✓ Loaded {len(correlations)} correlation matrices")

# Now create the app and initialize it with data
print("\n" + "=" * 70)
print("INITIALIZING VISUALIZATION APP WITH DATA")
print("=" * 70)

from src.visualization.app import create_app
from src.visualization.time_callbacks import initialize_temporal_cache

# Create app
app = create_app()

# Initialize temporal cache with the correlation data
print("\n🔄 Initializing temporal cache...")
node_attributes = securities.rename(columns={
    'Ticker symbol': 'symbol',
    'GICS Sector': 'sector',
    'GICS Sub Industry': 'industry'
}).set_index('symbol')

initialize_temporal_cache(
    correlation_matrices=correlations,
    filter_method='threshold',
    filter_params={'threshold': 0.5},
    node_attributes=node_attributes
)

print("✓ Temporal cache initialized")

# Start the server
print("\n" + "=" * 70)
print("STARTING SERVER")
print("=" * 70)
print("\n🚀 Server starting...")
print("   Open your browser to: http://127.0.0.1:8050")
print("   Press Ctrl+C to stop the server")
print()

app.run(host="127.0.0.1", port=8050, debug=True)

