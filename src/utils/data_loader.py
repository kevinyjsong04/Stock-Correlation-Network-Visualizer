"""Data loading utilities for easy access to processed stock data.

This module provides convenient functions to load processed data with optional
caching for improved performance.
"""

from pathlib import Path
from typing import Optional, List, Tuple
import pandas as pd
from datetime import datetime


class DataLoader:
    """Utility class for loading processed stock data."""
    
    def __init__(self, processed_data_dir: Path = Path("data/processed")):
        """Initialize the data loader.
        
        Args:
            processed_data_dir: Directory containing processed data files
        """
        self.processed_data_dir = Path(processed_data_dir)
        
        # Cache for loaded data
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
        """Load price data (wide format: dates × tickers).
        
        Args:
            tickers: Optional list of tickers to load (loads all if None)
            start_date: Optional start date (YYYY-MM-DD)
            end_date: Optional end date (YYYY-MM-DD)
            use_cache: Whether to use cached data if available
            
        Returns:
            DataFrame with dates as index and tickers as columns
        """
        # Load from cache or file
        if use_cache and self._prices_cache is not None:
            prices = self._prices_cache
        else:
            prices_file = self.processed_data_dir / "prices.parquet"
            prices = pd.read_parquet(prices_file)
            if use_cache:
                self._prices_cache = prices
        
        # Filter by tickers if specified
        if tickers is not None:
            available_tickers = [t for t in tickers if t in prices.columns]
            if len(available_tickers) < len(tickers):
                missing = set(tickers) - set(available_tickers)
                print(f"Warning: {len(missing)} tickers not found: {missing}")
            prices = prices[available_tickers]
        
        # Filter by date range if specified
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
        """Load price data with sector/industry metadata (long format).
        
        Args:
            tickers: Optional list of tickers to load
            start_date: Optional start date (YYYY-MM-DD)
            end_date: Optional end date (YYYY-MM-DD)
            use_cache: Whether to use cached data
            
        Returns:
            DataFrame in long format with metadata columns
        """
        # Load from cache or file
        if use_cache and self._prices_metadata_cache is not None:
            prices_meta = self._prices_metadata_cache
        else:
            meta_file = self.processed_data_dir / "prices_with_metadata.parquet"
            prices_meta = pd.read_parquet(meta_file)
            if use_cache:
                self._prices_metadata_cache = prices_meta
        
        # Filter by tickers if specified
        if tickers is not None:
            prices_meta = prices_meta[prices_meta['symbol'].isin(tickers)]
        
        # Filter by date range if specified
        if start_date is not None:
            prices_meta = prices_meta[prices_meta['date'] >= start_date]
        if end_date is not None:
            prices_meta = prices_meta[prices_meta['date'] <= end_date]
        
        return prices_meta
    
    def load_securities(self, use_cache: bool = True) -> pd.DataFrame:
        """Load securities metadata (company names, sectors, etc.).
        
        Args:
            use_cache: Whether to use cached data
            
        Returns:
            DataFrame with company metadata
        """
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
        """Get list of tickers filtered by sector.
        
        Args:
            sector: Sector name to filter (returns all if None)
            exclude_sectors: List of sectors to exclude
            
        Returns:
            List of ticker symbols
        """
        securities = self.load_securities()
        
        if sector is not None:
            securities = securities[securities['GICS Sector'] == sector]
        
        if exclude_sectors is not None:
            securities = securities[~securities['GICS Sector'].isin(exclude_sectors)]
        
        return securities['Ticker symbol'].tolist()
    
    def get_available_sectors(self) -> List[str]:
        """Get list of available sectors.
        
        Returns:
            List of sector names
        """
        securities = self.load_securities()
        return sorted(securities['GICS Sector'].unique().tolist())
    
    def get_date_range(self) -> Tuple[pd.Timestamp, pd.Timestamp]:
        """Get the available date range in the data.
        
        Returns:
            Tuple of (start_date, end_date)
        """
        prices = self.load_prices()
        return (prices.index[0], prices.index[-1])
    
    def get_data_summary(self) -> dict:
        """Get summary statistics about the loaded data.
        
        Returns:
            Dictionary with summary information
        """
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
        """Clear all cached data."""
        self._prices_cache = None
        self._prices_metadata_cache = None
        self._securities_cache = None


# Convenience functions for quick access
_default_loader = None


def get_loader(processed_data_dir: Path = Path("data/processed")) -> DataLoader:
    """Get or create the default data loader instance.
    
    Args:
        processed_data_dir: Directory containing processed data
        
    Returns:
        DataLoader instance
    """
    global _default_loader
    if _default_loader is None:
        _default_loader = DataLoader(processed_data_dir)
    return _default_loader


def load_prices(
    tickers: Optional[List[str]] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
) -> pd.DataFrame:
    """Quick function to load price data.
    
    Args:
        tickers: Optional list of tickers
        start_date: Optional start date (YYYY-MM-DD)
        end_date: Optional end date (YYYY-MM-DD)
        
    Returns:
        DataFrame with prices
    """
    loader = get_loader()
    return loader.load_prices(tickers, start_date, end_date)


def load_prices_by_sector(
    sector: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
) -> pd.DataFrame:
    """Quick function to load prices for a specific sector.
    
    Args:
        sector: Sector name
        start_date: Optional start date
        end_date: Optional end date
        
    Returns:
        DataFrame with prices for sector tickers
    """
    loader = get_loader()
    tickers = loader.get_tickers_by_sector(sector)
    return loader.load_prices(tickers, start_date, end_date)


def get_data_summary() -> dict:
    """Get summary of available data.
    
    Returns:
        Dictionary with summary information
    """
    loader = get_loader()
    return loader.get_data_summary()


if __name__ == "__main__":
    # Demo usage
    print("="*70)
    print("DATA LOADER DEMO")
    print("="*70)
    
    # Get summary
    print("\n📊 Data Summary:")
    summary = get_data_summary()
    for key, value in summary.items():
        print(f"  {key}: {value}")
    
    # Load all prices
    print("\n📈 Loading all prices...")
    prices = load_prices()
    print(f"  Shape: {prices.shape}")
    print(f"  Sample:\n{prices.iloc[:5, :5]}")
    
    # Load prices for a specific sector
    print("\n🏢 Loading prices for Information Technology sector...")
    tech_prices = load_prices_by_sector("Information Technology")
    print(f"  Shape: {tech_prices.shape}")
    print(f"  Sample:\n{tech_prices.iloc[:5, :5]}")
    
    # Load with date filter
    print("\n📅 Loading prices for 2015...")
    prices_2015 = load_prices(start_date="2015-01-01", end_date="2015-12-31")
    print(f"  Shape: {prices_2015.shape}")
    
    print("\n✓ Data loader demo complete!")

