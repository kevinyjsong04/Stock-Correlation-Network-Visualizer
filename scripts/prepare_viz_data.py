#!/usr/bin/env python3
"""Prepare data for visualization app.

This script:
1. Loads processed price data
2. Computes rolling correlations
3. Constructs networks for key time points
4. Caches everything for fast app loading
"""

from pathlib import Path
import pandas as pd
import numpy as np
from tqdm import tqdm

from src.utils.cache import CacheManager

def main():
    print("=" * 70)
    print("PREPARING VISUALIZATION DATA")
    print("=" * 70)
    
    # Initialize cache manager
    cache = CacheManager(cache_dir=Path("data/cache"))
    
    # Load processed price data
    print("\n📂 Loading processed data...")
    prices = pd.read_parquet("data/processed/prices.parquet")
    securities = pd.read_csv("data/processed/securities.csv")
    print(f"  ✓ Loaded: {prices.shape[0]} days × {prices.shape[1]} tickers")
    print(f"  ✓ Date range: {prices.index[0]} to {prices.index[-1]}")
    
    # For demo purposes, use a subset of stocks to speed up computation
    # Select top 100 stocks by data completeness
    completeness = prices.notna().sum() / len(prices)
    top_tickers = completeness.nlargest(100).index.tolist()
    prices_subset = prices[top_tickers]
    print(f"  ✓ Using top {len(top_tickers)} stocks with best data coverage")
    
    # Compute log returns directly from wide-format data
    print("\n📈 Computing log returns...")
    # log(price_t / price_{t-1}) for each ticker
    returns = np.log(prices_subset / prices_subset.shift(1))
    returns = returns.dropna(how='all')  # Remove first row (all NaN)
    print(f"  ✓ Returns computed: {returns.shape}")
    
    # Compute rolling correlations (60-day window, every 20 days)
    print("\n🔄 Computing rolling correlations...")
    print("  (This may take a few minutes...)")
    
    window = 60  # 60 trading days (~3 months)
    step = 20    # Compute every 20 days for performance
    
    timestamps = []
    correlations = {}
    
    for i in tqdm(range(window, len(returns), step), desc="Computing correlations"):
        # Get window of returns
        window_returns = returns.iloc[i-window:i]
        
        # Skip if too much missing data
        if window_returns.notna().sum().min() < window * 0.8:
            continue
        
        # Compute correlation
        corr_matrix = window_returns.corr(method='pearson')
        
        # Store with timestamp
        timestamp = returns.index[i]
        timestamps.append(timestamp)
        correlations[timestamp] = corr_matrix
    
    print(f"  ✓ Computed {len(correlations)} correlation matrices")
    print(f"  ✓ Time points: {timestamps[0]} to {timestamps[-1]}")
    
    # Save rolling correlations
    print("\n💾 Caching correlation matrices...")
    cache_file = cache.save_rolling_correlation(
        rolling_corr=correlations,
        cache_name='viz_rolling_correlation',
        metadata={
            'n_tickers': len(top_tickers),
            'n_timestamps': len(timestamps),
            'step': step,
            'window': window,
            'method': 'pearson',
            'tickers': top_tickers
        }
    )
    print(f"  ✓ Saved: {cache_file}")
    
    # Save metadata for the app
    print("\n💾 Saving metadata...")
    metadata = {
        'tickers': top_tickers,
        'timestamps': [str(t) for t in timestamps],
        'window': window,
        'step': step,
        'n_tickers': len(top_tickers),
        'n_timestamps': len(timestamps),
        'date_range': [str(timestamps[0]), str(timestamps[-1])]
    }
    
    import json
    metadata_file = Path("data/cache/viz_metadata.json")
    with open(metadata_file, 'w') as f:
        json.dump(metadata, f, indent=2)
    print(f"  ✓ Saved: {metadata_file}")
    
    # Save securities metadata for the selected tickers
    securities_subset = securities[securities['Ticker symbol'].isin(top_tickers)]
    securities_file = Path("data/cache/securities_subset.csv")
    securities_subset.to_csv(securities_file, index=False)
    print(f"  ✓ Saved: {securities_file}")
    
    print("\n" + "=" * 70)
    print("✅ VISUALIZATION DATA READY")
    print("=" * 70)
    print(f"\nGenerated data for visualization:")
    print(f"  - {len(top_tickers)} stocks")
    print(f"  - {len(timestamps)} time points")
    print(f"  - Date range: {timestamps[0].date()} to {timestamps[-1].date()}")
    print(f"  - Correlation window: {window} days")
    print(f"\nReady to visualize! Run:")
    print(f"  python src/visualization/app.py")
    print(f"  Then open: http://127.0.0.1:8050")

if __name__ == "__main__":
    main()

