#!/usr/bin/env python3
"""Launch the visualization app with cached data loaded."""

import json
from pathlib import Path
import pandas as pd

# Load cached data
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

# Now launch the app
print("\n" + "=" * 70)
print("LAUNCHING VISUALIZATION APP")
print("=" * 70)
print("\n🚀 Starting server...")
print("   Open your browser to: http://127.0.0.1:8050")
print("   Press Ctrl+C to stop the server")
print()

from src.visualization.app import run_server

run_server(host="127.0.0.1", port=8050, debug=True)


