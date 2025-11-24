
from pathlib import Path
from typing import Optional, Tuple
import pandas as pd
import numpy as np
from datetime import datetime

class DataPreprocessor:

 def __init__(
  self,
  raw_data_dir: Path = Path("data/raw"),
  processed_data_dir: Path = Path("data/processed"),
  min_trading_days: int = 252
  ):
   self.raw_data_dir = Path(raw_data_dir)
   self.processed_data_dir = Path(processed_data_dir)
   self.min_trading_days = min_trading_days

 self.processed_data_dir.mkdir(parents=True, exist_ok=True)

 self.prices = None
 self.securities = None
 self.fundamentals = None

 print(f"DataPreprocessor initialized")
 print(f" Raw data: {self.raw_data_dir}")
 print(f" Processed data: {self.processed_data_dir}")
 print(f" Min trading days: {self.min_trading_days}")

 def load_raw_data(self) -> None:
  print("\n Loading raw data files...")

 prices_file = self.raw_data_dir / "prices-split-adjusted.csv"
 self.prices = pd.read_csv(prices_file)
 self.prices['date'] = pd.to_datetime(self.prices['date'])
 print(f" Prices: {self.prices.shape}")

 securities_file = self.raw_data_dir / "securities.csv"
 self.securities = pd.read_csv(securities_file)
 print(f" Securities: {self.securities.shape}")

 fundamentals_file = self.raw_data_dir / "fundamentals.csv"
 if fundamentals_file.exists():
  self.fundamentals = pd.read_csv(fundamentals_file)
  print(f" Fundamentals: {self.fundamentals.shape}")

 def filter_tickers(self) -> pd.DataFrame:
  print(f"\n Filtering tickers (min {self.min_trading_days} trading days)...")

 ticker_coverage = self.prices.groupby('symbol').agg({
 'date': ['count', 'min', 'max']
 })
 ticker_coverage.columns = ['total_days', 'first_date', 'last_date']

 valid_tickers = ticker_coverage[
 ticker_coverage['total_days'] >= self.min_trading_days
 ].index.tolist()

 removed_tickers = ticker_coverage[
 ticker_coverage['total_days'] < self.min_trading_days
 ]

 print(f" Original tickers: {len(ticker_coverage)}")
 print(f" Valid tickers: {len(valid_tickers)}")
 print(f" Removed tickers: {len(removed_tickers)}")

 self.prices = self.prices[self.prices['symbol'].isin(valid_tickers)]

 return ticker_coverage

 def align_time_series(self) -> Tuple[pd.Timestamp, pd.Timestamp]:
  print(f"\n Aligning time series...")

 dates_per_day = self.prices.groupby('date')['symbol'].count()

 max_tickers = dates_per_day.max()
 threshold = max_tickers * 0.8
 valid_dates = dates_per_day[dates_per_day >= threshold].index

 if len(valid_dates) == 0:

 start_date = self.prices['date'].min()
 end_date = self.prices['date'].max()
 else:
  start_date = valid_dates.min()
  end_date = valid_dates.max()

 self.prices = self.prices[
 (self.prices['date'] >= start_date) &
 (self.prices['date'] <= end_date)
 ]

 print(f" Date range: {start_date.date()} to {end_date.date()}")
 print(f" Trading days: {self.prices['date'].nunique()}")
 print(f" Total records: {len(self.prices)}")

 return start_date, end_date

 def add_sector_information(self) -> None:
  print(f"\n Adding sector information...")

 self.prices = self.prices.merge(
 self.securities[[
 'Ticker symbol',
 'Security',
 'GICS Sector',
 'GICS Sub Industry'
 ]],
 left_on='symbol',
 right_on='Ticker symbol',
 how='left'
 )

 self.prices = self.prices.drop(columns=['Ticker symbol'])

 missing_sectors = self.prices['GICS Sector'].isnull().sum()
 if missing_sectors > 0:
  print(f" [WARNING] Warning: {missing_sectors} records missing sector info")

 print(f" Sector information added")
 print(f" Unique sectors: {self.prices['GICS Sector'].nunique()}")

 def create_pivot_table(self) -> pd.DataFrame:
  print(f"\n Creating pivot table (wide format)...")

 prices_wide = self.prices.pivot(
 index='date',
 columns='symbol',
 values='close'
 )

 prices_wide = prices_wide.sort_index()

 print(f" Shape: {prices_wide.shape}")
 print(f" Date range: {prices_wide.index[0].date()} to {prices_wide.index[-1].date()}")

 missing_pct = (prices_wide.isnull().sum() / len(prices_wide) * 100)
 if missing_pct.max() > 5:
  print(f" [WARNING] Warning: Some tickers have >{missing_pct.max():.1f}% missing data")

 return prices_wide

 def save_processed_data(
  self,
  prices_wide: pd.DataFrame,
  ticker_coverage: pd.DataFrame
  ) -> None:
   print(f"\n Saving processed data...")

 prices_file = self.processed_data_dir / "prices.parquet"
 prices_wide.to_parquet(prices_file)
 print(f" Saved: {prices_file}")

 prices_long_file = self.processed_data_dir / "prices_with_metadata.parquet"
 self.prices.to_parquet(prices_long_file, index=False)
 print(f" Saved: {prices_long_file}")

 coverage_file = self.processed_data_dir / "ticker_coverage.csv"
 ticker_coverage.to_csv(coverage_file)
 print(f" Saved: {coverage_file}")

 securities_file = self.processed_data_dir / "securities.csv"
 self.securities.to_csv(securities_file, index=False)
 print(f" Saved: {securities_file}")

 if self.fundamentals is not None:
  fundamentals_file = self.processed_data_dir / "fundamentals.csv"
  self.fundamentals.to_csv(fundamentals_file, index=False)
  print(f" Saved: {fundamentals_file}")

 def run(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
  print("="*70)
  print("STARTING DATA PREPROCESSING PIPELINE")
  print("="*70)

 self.load_raw_data()

 ticker_coverage = self.filter_tickers()

 start_date, end_date = self.align_time_series()

 self.add_sector_information()

 prices_wide = self.create_pivot_table()

 self.save_processed_data(prices_wide, ticker_coverage)

 print("\n" + "="*70)
 print("[OK] PREPROCESSING COMPLETE")
 print("="*70)
 print(f"\nProcessed data saved to: {self.processed_data_dir}")
 print(f" - prices.parquet: {prices_wide.shape[0]} days × {prices_wide.shape[1]} tickers")
 print(f" - prices_with_metadata.parquet: Long format with sectors")
 print(f" - ticker_coverage.csv: Coverage statistics")
 print(f" - securities.csv: Company metadata")

 return prices_wide, ticker_coverage

def main():
 import argparse

 parser = argparse.ArgumentParser(description="Preprocess NYSE stock data")
 parser.add_argument(
 "--input",
 type=str,
 default="data/raw",
 help="Input directory with raw CSV files"
 )
 parser.add_argument(
 "--output",
 type=str,
 default="data/processed",
 help="Output directory for processed data"
 )
 parser.add_argument(
 "--min-days",
 type=int,
 default=252,
 help="Minimum trading days required per ticker"
 )

 args = parser.parse_args()

 preprocessor = DataPreprocessor(
 raw_data_dir=Path(args.input),
 processed_data_dir=Path(args.output),
 min_trading_days=args.min_days
 )

 prices_wide, ticker_coverage = preprocessor.run()

 print("\n Preprocessing complete! Next steps:")
 print(" 1. Run validation: python src/data/validation.py")
 print(" 2. Explore processed data in Jupyter")
 print(" 3. Start correlation analysis")

if __name__ == "__main__":
 main()