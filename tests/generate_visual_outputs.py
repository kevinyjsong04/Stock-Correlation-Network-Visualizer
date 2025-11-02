"""
Generate visual outputs for manual inspection.

This script runs key analyses and saves plots to tests/outputs/ for review.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.graph_objects as go
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# Import our modules
from src.analytics.returns import compute_log_returns, returns_summary_statistics
from src.analytics.correlation import (
    compute_correlation_matrix,
    compute_rolling_correlation,
    pivot_returns,
    correlation_matrix_summary,
    filter_correlation_matrix
)
from src.utils.cache import CacheManager

# Setup
OUTPUT_DIR = Path('tests/outputs')
OUTPUT_DIR.mkdir(exist_ok=True)

DATA_RAW = Path('data/raw')
ANALYSIS_START = pd.Timestamp('2016-01-01')
ANALYSIS_END = pd.Timestamp('2016-12-31')

print("="*80)
print("GENERATING VISUAL OUTPUTS FOR REVIEW")
print("="*80)

# Load data
print("\n1. Loading data...")
prices = pd.read_csv(DATA_RAW / 'prices-split-adjusted.csv')
prices['date'] = pd.to_datetime(prices['date'])
prices = prices[(prices['date'] >= ANALYSIS_START) & (prices['date'] <= ANALYSIS_END)]

# Filter to top 50 stocks by volume
top_tickers = prices.groupby('symbol')['volume'].mean().nlargest(50).index.tolist()
prices_filtered = prices[prices['symbol'].isin(top_tickers)].copy()

print(f"✓ Loaded {len(prices_filtered)} records for {len(top_tickers)} stocks")

# Compute returns
print("\n2. Computing returns...")
returns_long = compute_log_returns(prices_filtered, price_column='close', ticker_column='symbol')
returns_wide = pivot_returns(returns_long)

print(f"✓ Computed returns: {returns_wide.shape}")

# Return distribution
print("\n3. Generating return distribution plot...")
fig, axes = plt.subplots(1, 2, figsize=(14, 5))

# Histogram
all_returns = returns_wide.values.flatten()
all_returns = all_returns[~np.isnan(all_returns)]

axes[0].hist(all_returns, bins=50, edgecolor='black', alpha=0.7, color='steelblue')
axes[0].axvline(np.mean(all_returns), color='red', linestyle='--', 
                label=f'Mean: {np.mean(all_returns):.4f}')
axes[0].set_xlabel('Log Return')
axes[0].set_ylabel('Frequency')
axes[0].set_title('Distribution of Daily Log Returns (Top 50 Stocks, 2016)')
axes[0].legend()
axes[0].grid(alpha=0.3)

# Q-Q plot
from scipy import stats
stats.probplot(all_returns, dist="norm", plot=axes[1])
axes[1].set_title('Q-Q Plot (Normal Distribution)')
axes[1].grid(alpha=0.3)

plt.tight_layout()
plt.savefig(OUTPUT_DIR / '01_return_distribution.png', dpi=150, bbox_inches='tight')
print(f"✓ Saved: {OUTPUT_DIR / '01_return_distribution.png'}")
plt.close()

# Correlation matrix
print("\n4. Computing and visualizing correlation matrix...")
corr_matrix = compute_correlation_matrix(returns_wide, method='pearson')

fig, axes = plt.subplots(1, 2, figsize=(16, 7))

# Full heatmap (sample)
sample_size = min(30, len(corr_matrix))
corr_sample = corr_matrix.iloc[:sample_size, :sample_size]

sns.heatmap(corr_sample, cmap='RdBu_r', center=0, vmin=-0.5, vmax=1.0,
            square=True, linewidths=0.5, cbar_kws={'label': 'Correlation'},
            ax=axes[0], xticklabels=True, yticklabels=True)
axes[0].set_title(f'Correlation Matrix (First {sample_size} Stocks)')

# Correlation distribution
mask = np.triu(np.ones_like(corr_matrix, dtype=bool), k=1)
correlations = corr_matrix.where(mask).stack()

axes[1].hist(correlations, bins=50, edgecolor='black', alpha=0.7, color='darkgreen')
summary = correlation_matrix_summary(corr_matrix)
axes[1].axvline(summary['mean'], color='red', linestyle='--', 
                label=f"Mean: {summary['mean']:.3f}")
axes[1].axvline(summary['median'], color='orange', linestyle='--',
                label=f"Median: {summary['median']:.3f}")
axes[1].set_xlabel('Correlation')
axes[1].set_ylabel('Frequency')
axes[1].set_title(f'Distribution of Pairwise Correlations ({len(top_tickers)} stocks)')
axes[1].legend()
axes[1].grid(alpha=0.3)

plt.tight_layout()
plt.savefig(OUTPUT_DIR / '02_correlation_analysis.png', dpi=150, bbox_inches='tight')
print(f"✓ Saved: {OUTPUT_DIR / '02_correlation_analysis.png'}")
plt.close()

# Rolling correlation
print("\n5. Computing rolling correlation...")
cache = CacheManager(cache_dir='data/cache')
cache_name = 'test_rolling_50stocks_60day'

rolling_corr = cache.load_rolling_correlation(cache_name)
if rolling_corr is None:
    print("   Computing (not cached)...")
    rolling_corr = compute_rolling_correlation(
        returns_wide,
        window=60,
        method='pearson',
        show_progress=True
    )
    cache.save_rolling_correlation(rolling_corr, cache_name)
else:
    print("   ✓ Loaded from cache")

# Analyze evolution
timestamps = sorted(rolling_corr.keys())
mean_corr = [correlation_matrix_summary(rolling_corr[ts])['mean'] for ts in timestamps]
median_corr = [correlation_matrix_summary(rolling_corr[ts])['median'] for ts in timestamps]
std_corr = [correlation_matrix_summary(rolling_corr[ts])['std'] for ts in timestamps]

fig, ax = plt.subplots(figsize=(14, 6))

ax.plot(timestamps, mean_corr, linewidth=2, label='Mean Correlation', color='darkblue')
ax.plot(timestamps, median_corr, linewidth=2, label='Median Correlation', 
        color='orange', linestyle='--')

# Shaded region for std
ax.fill_between(timestamps,
                 np.array(mean_corr) - np.array(std_corr),
                 np.array(mean_corr) + np.array(std_corr),
                 alpha=0.2, color='darkblue', label='±1 Std Dev')

ax.set_xlabel('Date')
ax.set_ylabel('Correlation')
ax.set_title('Evolution of Market Correlation Over Time (60-day rolling window)')
ax.legend()
ax.grid(alpha=0.3)

plt.tight_layout()
plt.savefig(OUTPUT_DIR / '03_rolling_correlation.png', dpi=150, bbox_inches='tight')
print(f"✓ Saved: {OUTPUT_DIR / '03_rolling_correlation.png'}")
plt.close()

# Filtered correlation matrices
print("\n6. Generating filtered correlation matrices...")
fig, axes = plt.subplots(1, 3, figsize=(18, 5))

# Threshold 0.5
filtered_05 = filter_correlation_matrix(corr_matrix, threshold=0.5)
sample_05 = filtered_05.iloc[:sample_size, :sample_size]

sns.heatmap(sample_05, cmap='RdBu_r', center=0, vmin=-0.5, vmax=1.0,
            square=True, linewidths=0.5, cbar_kws={'label': 'Correlation'},
            ax=axes[0])
axes[0].set_title(f'Threshold ≥ 0.5\n({(filtered_05.abs() > 0).sum().sum() - len(filtered_05)} edges)')

# Top-10 per ticker
filtered_top10 = filter_correlation_matrix(corr_matrix, keep_strongest=10)
sample_top10 = filtered_top10.iloc[:sample_size, :sample_size]

sns.heatmap(sample_top10, cmap='RdBu_r', center=0, vmin=-0.5, vmax=1.0,
            square=True, linewidths=0.5, cbar_kws={'label': 'Correlation'},
            ax=axes[1])
axes[1].set_title(f'Top 10 per Ticker\n({(filtered_top10.abs() > 0).sum().sum() - len(filtered_top10)} edges)')

# Top-5 per ticker
filtered_top5 = filter_correlation_matrix(corr_matrix, keep_strongest=5)
sample_top5 = filtered_top5.iloc[:sample_size, :sample_size]

sns.heatmap(sample_top5, cmap='RdBu_r', center=0, vmin=-0.5, vmax=1.0,
            square=True, linewidths=0.5, cbar_kws={'label': 'Correlation'},
            ax=axes[2])
axes[2].set_title(f'Top 5 per Ticker\n({(filtered_top5.abs() > 0).sum().sum() - len(filtered_top5)} edges)')

plt.tight_layout()
plt.savefig(OUTPUT_DIR / '04_filtered_correlations.png', dpi=150, bbox_inches='tight')
print(f"✓ Saved: {OUTPUT_DIR / '04_filtered_correlations.png'}")
plt.close()

# Summary statistics
print("\n7. Generating summary report...")
summary_text = f"""
CORRELATION ANALYSIS SUMMARY
{'='*60}

Data Period: {ANALYSIS_START.date()} to {ANALYSIS_END.date()}
Stocks Analyzed: {len(top_tickers)}
Trading Days: {returns_wide.shape[0]}

RETURN STATISTICS:
  Mean:     {np.mean(all_returns):.6f}
  Std Dev:  {np.std(all_returns):.6f}
  Min:      {np.min(all_returns):.6f}
  Max:      {np.max(all_returns):.6f}
  Skewness: {stats.skew(all_returns):.6f}
  Kurtosis: {stats.kurtosis(all_returns):.6f}

CORRELATION STATISTICS:
  Mean:     {summary['mean']:.4f}
  Median:   {summary['median']:.4f}
  Std Dev:  {summary['std']:.4f}
  Min:      {summary['min']:.4f}
  Max:      {summary['max']:.4f}
  Q25:      {summary['q25']:.4f}
  Q75:      {summary['q75']:.4f}

  Total Pairs:     {summary['n_pairs']}
  Positive Corr:   {summary['n_positive']} ({summary['pct_positive']:.1f}%)
  Negative Corr:   {summary['n_negative']}

ROLLING CORRELATION (60-day window):
  Time Points:     {len(rolling_corr)}
  Mean Range:      [{min(mean_corr):.4f}, {max(mean_corr):.4f}]
  Median Range:    [{min(median_corr):.4f}, {max(median_corr):.4f}]

FILTERED NETWORKS:
  Threshold 0.5:   {(filtered_05.abs() > 0).sum().sum() - len(filtered_05)} edges
  Top-10/ticker:   {(filtered_top10.abs() > 0).sum().sum() - len(filtered_top10)} edges
  Top-5/ticker:    {(filtered_top5.abs() > 0).sum().sum() - len(filtered_top5)} edges

{'='*60}
"""

with open(OUTPUT_DIR / '00_summary.txt', 'w') as f:
    f.write(summary_text)

print(summary_text)
print(f"✓ Saved: {OUTPUT_DIR / '00_summary.txt'}")

print("\n" + "="*80)
print("✅ ALL VISUAL OUTPUTS GENERATED SUCCESSFULLY!")
print(f"📁 Output directory: {OUTPUT_DIR.absolute()}")
print("="*80)

