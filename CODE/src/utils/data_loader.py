
from pathlib import Path
from typing import Optional, List, Tuple
import pandas as pd
from datetime import datetime

class DataLoader:

 def __init__(self, processed_data_dir: Path = Path("data/processed")):
  self.processed_data_dir = Path(processed_data_dir)

 self._prices_cache = None
 self._prices_metadata_cache = None
 self._securities_cache = None

 def load_prices(
  self,
  tickers: Optional[List[str]] = None,
  start_date: Optional[str] = None,
  end_date: Optional[str] = None,
  use_cache: bool = True
  ) -> pd.DataFrame:

 if use_cache and self._prices_cache is not None:
  prices = self._prices_cache
  else:
   prices_file = self.processed_data_dir / "prices.parquet"
   prices = pd.read_parquet(prices_file)
   if use_cache:
    self._prices_cache = prices

 if tickers is not None:
  available_tickers = [t for t in tickers if t in prices.columns]
  if len(available_tickers) < len(tickers):
   missing = set(tickers) - set(available_tickers)
   print(f"Warning: {len(missing)} tickers not found: {missing}")
   prices = prices[available_tickers]

 if start_date is not None:
  prices = prices[prices.index >= start_date]
  if end_date is not None:
   prices = prices[prices.index <= end_date]

 return prices

 def load_prices_with_metadata(
  self,
  tickers: Optional[List[str]] = None,
  start_date: Optional[str] = None,
  end_date: Optional[str] = None,
  use_cache: bool = True
  ) -> pd.DataFrame:

 if use_cache and self._prices_metadata_cache is not None:
  prices_meta = self._prices_metadata_cache
  else:
   meta_file = self.processed_data_dir / "prices_with_metadata.parquet"
   prices_meta = pd.read_parquet(meta_file)
   if use_cache:
    self._prices_metadata_cache = prices_meta

 if tickers is not None:
  prices_meta = prices_meta[prices_meta['symbol'].isin(tickers)]

 if start_date is not None:
  prices_meta = prices_meta[prices_meta['date'] >= start_date]
  if end_date is not None:
   prices_meta = prices_meta[prices_meta['date'] <= end_date]

 return prices_meta

 def load_securities(self, use_cache: bool = True) -> pd.DataFrame:
  if use_cache and self._securities_cache is not None:
   return self._securities_cache

 securities_file = self.processed_data_dir / "securities.csv"
 securities = pd.read_csv(securities_file)

 if use_cache:
  self._securities_cache = securities

 return securities

 def get_tickers_by_sector(
  self,
  sector: Optional[str] = None,
  exclude_sectors: Optional[List[str]] = None
  ) -> List[str]:
   securities = self.load_securities()

 if sector is not None:
  securities = securities[securities['GICS Sector'] == sector]

 if exclude_sectors is not None:
  securities = securities[~securities['GICS Sector'].isin(exclude_sectors)]

 return securities['Ticker symbol'].tolist()

 def get_available_sectors(self) -> List[str]:
  securities = self.load_securities()
  return sorted(securities['GICS Sector'].unique().tolist())

 def get_date_range(self) -> Tuple[pd.Timestamp, pd.Timestamp]:
  prices = self.load_prices()
  return (prices.index[0], prices.index[-1])

 def get_data_summary(self) -> dict:
  prices = self.load_prices()
  securities = self.load_securities()
  start_date, end_date = self.get_date_range()

 return {
 'n_tickers': len(prices.columns),
 'n_trading_days': len(prices),
 'date_range': (str(start_date.date()), str(end_date.date())),
 'sectors': self.get_available_sectors(),
 'n_sectors': len(self.get_available_sectors()),
 'missing_data_pct': float(prices.isnull().sum().sum() / prices.size * 100)
 }

 def clear_cache(self) -> None:
  self._prices_cache = None
  self._prices_metadata_cache = None
  self._securities_cache = None

_default_loader = None

def get_loader(processed_data_dir: Path = Path("data/processed")) -> DataLoader:
 global _default_loader
 if _default_loader is None:
  _default_loader = DataLoader(processed_data_dir)
  return _default_loader

def load_prices(
 tickers: Optional[List[str]] = None,
 start_date: Optional[str] = None,
 end_date: Optional[str] = None
) -> pd.DataFrame:
 loader = get_loader()
 return loader.load_prices(tickers, start_date, end_date)

def load_prices_by_sector(
 sector: str,
 start_date: Optional[str] = None,
 end_date: Optional[str] = None
) -> pd.DataFrame:
 loader = get_loader()
 tickers = loader.get_tickers_by_sector(sector)
 return loader.load_prices(tickers, start_date, end_date)

def get_data_summary() -> dict:
 loader = get_loader()
 return loader.get_data_summary()

if __name__ == "__main__":

 print("="*70)
 print("DATA LOADER DEMO")
 print("="*70)

 print("\n Data Summary:")
 summary = get_data_summary()
 for key, value in summary.items():
  print(f" {key}: {value}")

 print("\n Loading all prices...")
 prices = load_prices()
 print(f" Shape: {prices.shape}")
 print(f" Sample:\n{prices.iloc[:5, :5]}")

 print("\n Loading prices for Information Technology sector...")
 tech_prices = load_prices_by_sector("Information Technology")
 print(f" Shape: {tech_prices.shape}")
 print(f" Sample:\n{tech_prices.iloc[:5, :5]}")

 print("\n Loading prices for 2015...")
 prices_2015 = load_prices(start_date="2015-01-01", end_date="2015-12-31")
 print(f" Shape: {prices_2015.shape}")

 print("\n Data loader demo complete!")