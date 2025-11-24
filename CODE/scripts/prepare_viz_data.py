#!/usr/bin/env python3

import sys
from pathlib import Path
import pandas as pd
import numpy as np
from tqdm import tqdm

sys.path.append(str(Path(__file__).parent.parent))

from src.utils.cache import CacheManager

def main():
 print("=" * 70)
 print("PREPARING VISUALIZATION DATA")
 print("=" * 70)

 cache = CacheManager(cache_dir=Path("data/cache"))

 print("\n Loading processed data...")
 prices = pd.read_parquet("data/processed/prices.parquet")
 securities = pd.read_csv("data/processed/securities.csv")
 print(f" Loaded: {prices.shape[0]} days × {prices.shape[1]} tickers")
 print(f" Date range: {prices.index[0]} to {prices.index[-1]}")

 completeness = prices.notna().sum() / len(prices)
 top_tickers = completeness.nlargest(100).index.tolist()
 prices_subset = prices[top_tickers]
 print(f" Using top {len(top_tickers)} stocks with best data coverage")

 print("\n Computing log returns...")

 returns = np.log(prices_subset / prices_subset.shift(1))
 returns = returns.dropna(how='all')
 print(f" Returns computed: {returns.shape}")

 print("\n Computing rolling correlations...")
 print(" (This may take a few minutes...)")

 window = 60
 step = 20

 timestamps = []
 correlations = {}

 for i in tqdm(range(window, len(returns), step), desc="Computing correlations"):

  window_returns = returns.iloc[i-window:i]

  if window_returns.notna().sum().min() < window * 0.8:
   continue

  corr_matrix = window_returns.corr(method='pearson')

  timestamp = returns.index[i]
  timestamps.append(timestamp)
  correlations[timestamp] = corr_matrix

 if not timestamps:
  print("\n[ERROR] No valid correlation windows found. Check data coverage and try again.")
  return

 print(f" Computed {len(correlations)} correlation matrices")
 print(f" Time points: {timestamps[0]} to {timestamps[-1]}")

 print("\n Caching correlation matrices...")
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
 print(f" Saved: {cache_file}")

 print("\n Saving metadata...")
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
  print(f" Saved: {metadata_file}")

 securities_subset = securities[securities['Ticker symbol'].isin(top_tickers)]
 securities_file = Path("data/cache/securities_subset.csv")
 securities_subset.to_csv(securities_file, index=False)
 print(f" Saved: {securities_file}")

 print("\n" + "=" * 70)
 print("[OK] VISUALIZATION DATA READY")
 print("=" * 70)
 print(f"\nGenerated data for visualization:")
 print(f" - {len(top_tickers)} stocks")
 print(f" - {len(timestamps)} time points")
 print(f" - Date range: {timestamps[0].date()} to {timestamps[-1].date()}")
 print(f" - Correlation window: {window} days")
 print(f"\nReady to visualize! Run:")
 print(f" python scripts/run_app_with_data.py")
 print(f" or bash START_APP.sh")
 print(f" Then open: http://127.0.0.1:8050")

if __name__ == "__main__":
 main()