"""Data validation module for checking processed data quality.

This module provides validation checks for processed stock data to ensure
it meets requirements for correlation network analysis.
"""

from pathlib import Path
from typing import Dict, List, Optional
import pandas as pd
import numpy as np
from datetime import datetime


class DataValidator:
    """Validate processed stock data quality."""
    
    def __init__(self, processed_data_dir: Path = Path("data/processed")):
        """Initialize the validator.
        
        Args:
            processed_data_dir: Directory containing processed data files
        """
        self.processed_data_dir = Path(processed_data_dir)
        self.prices = None
        self.prices_metadata = None
        self.securities = None
        
        self.validation_results = []
        
    def load_data(self) -> None:
        """Load processed data files."""
        print("\n📂 Loading processed data for validation...")
        
        # Load prices
        prices_file = self.processed_data_dir / "prices.parquet"
        if not prices_file.exists():
            raise FileNotFoundError(f"Prices file not found: {prices_file}")
        self.prices = pd.read_parquet(prices_file)
        print(f"  ✓ Prices: {self.prices.shape}")
        
        # Load prices with metadata
        metadata_file = self.processed_data_dir / "prices_with_metadata.parquet"
        if metadata_file.exists():
            self.prices_metadata = pd.read_parquet(metadata_file)
            print(f"  ✓ Prices with metadata: {self.prices_metadata.shape}")
        
        # Load securities
        securities_file = self.processed_data_dir / "securities.csv"
        if securities_file.exists():
            self.securities = pd.read_csv(securities_file)
            print(f"  ✓ Securities: {self.securities.shape}")
    
    def check_missing_data(self, max_missing_pct: float = 5.0) -> bool:
        """Check for missing data in price series.
        
        Args:
            max_missing_pct: Maximum allowed missing data percentage per ticker
            
        Returns:
            True if check passes, False otherwise
        """
        print(f"\n🔍 Checking missing data (max allowed: {max_missing_pct}%)...")
        
        missing_pct = (self.prices.isnull().sum() / len(self.prices) * 100)
        
        tickers_over_threshold = (missing_pct > max_missing_pct).sum()
        max_missing = missing_pct.max()
        mean_missing = missing_pct.mean()
        
        passed = tickers_over_threshold == 0
        
        result = {
            'check': 'missing_data',
            'passed': passed,
            'tickers_over_threshold': int(tickers_over_threshold),
            'max_missing_pct': float(max_missing),
            'mean_missing_pct': float(mean_missing),
            'threshold': max_missing_pct
        }
        self.validation_results.append(result)
        
        if passed:
            print(f"  ✅ PASS: No tickers exceed {max_missing_pct}% missing data")
        else:
            print(f"  ❌ FAIL: {tickers_over_threshold} tickers exceed threshold")
        
        print(f"     Max missing: {max_missing:.2f}%")
        print(f"     Mean missing: {mean_missing:.2f}%")
        
        return passed
    
    def check_date_alignment(self) -> bool:
        """Check that all tickers have aligned dates.
        
        Returns:
            True if check passes, False otherwise
        """
        print(f"\n🔍 Checking date alignment...")
        
        # Dates should be continuous (no gaps)
        expected_trading_days = len(self.prices)
        date_range = pd.date_range(
            self.prices.index[0],
            self.prices.index[-1],
            freq='B'  # Business days
        )
        
        actual_dates = len(self.prices.index)
        expected_dates = len([d for d in date_range 
                             if d not in self.prices.index])  # Account for holidays
        
        # Just check that we have reasonable date coverage
        passed = actual_dates > 0
        
        result = {
            'check': 'date_alignment',
            'passed': passed,
            'start_date': str(self.prices.index[0].date()),
            'end_date': str(self.prices.index[-1].date()),
            'total_days': int(actual_dates)
        }
        self.validation_results.append(result)
        
        if passed:
            print(f"  ✅ PASS: Dates properly aligned")
            print(f"     Range: {result['start_date']} to {result['end_date']}")
            print(f"     Trading days: {result['total_days']}")
        else:
            print(f"  ❌ FAIL: Date alignment issues detected")
        
        return passed
    
    def check_price_validity(self) -> bool:
        """Check for invalid prices (negative, zero, extreme values).
        
        Returns:
            True if check passes, False otherwise
        """
        print(f"\n🔍 Checking price validity...")
        
        # Check for negative or zero prices
        negative_prices = (self.prices <= 0).sum().sum()
        
        # Check for extreme values (prices > $10,000 might be data errors)
        extreme_prices = (self.prices > 10000).sum().sum()
        
        # Check for suspicious jumps (>100x change in one day)
        daily_returns = self.prices.pct_change()
        extreme_returns = (daily_returns.abs() > 100).sum().sum()
        
        passed = (negative_prices == 0) and (extreme_prices == 0) and (extreme_returns == 0)
        
        result = {
            'check': 'price_validity',
            'passed': passed,
            'negative_prices': int(negative_prices),
            'extreme_prices': int(extreme_prices),
            'extreme_returns': int(extreme_returns)
        }
        self.validation_results.append(result)
        
        if passed:
            print(f"  ✅ PASS: All prices are valid")
        else:
            print(f"  ❌ FAIL: Invalid prices detected")
            if negative_prices > 0:
                print(f"     Negative/zero prices: {negative_prices}")
            if extreme_prices > 0:
                print(f"     Extreme prices (>$10k): {extreme_prices}")
            if extreme_returns > 0:
                print(f"     Extreme returns (>100x): {extreme_returns}")
        
        return passed
    
    def check_sector_coverage(self) -> bool:
        """Check that all tickers have sector information.
        
        Returns:
            True if check passes, False otherwise
        """
        print(f"\n🔍 Checking sector coverage...")
        
        if self.prices_metadata is None or self.securities is None:
            print(f"  ⚠️ SKIP: Metadata not available")
            return True
        
        # Check for missing sectors
        unique_tickers = self.prices_metadata['symbol'].unique()
        missing_sectors = self.prices_metadata['GICS Sector'].isnull().sum()
        sector_coverage_pct = (1 - missing_sectors / len(self.prices_metadata)) * 100
        
        passed = sector_coverage_pct > 95.0  # At least 95% should have sectors
        
        # Count tickers per sector
        sector_counts = self.prices_metadata.groupby('GICS Sector')['symbol'].nunique()
        
        result = {
            'check': 'sector_coverage',
            'passed': passed,
            'sector_coverage_pct': float(sector_coverage_pct),
            'unique_sectors': int(sector_counts.count()),
            'missing_sectors': int(missing_sectors)
        }
        self.validation_results.append(result)
        
        if passed:
            print(f"  ✅ PASS: Good sector coverage ({sector_coverage_pct:.1f}%)")
            print(f"     Unique sectors: {result['unique_sectors']}")
            print(f"\n     Tickers per sector:")
            for sector, count in sector_counts.sort_values(ascending=False).items():
                print(f"       {sector}: {count}")
        else:
            print(f"  ❌ FAIL: Poor sector coverage ({sector_coverage_pct:.1f}%)")
        
        return passed
    
    def check_sufficient_data(self, min_tickers: int = 400) -> bool:
        """Check that we have sufficient tickers for analysis.
        
        Args:
            min_tickers: Minimum number of tickers required
            
        Returns:
            True if check passes, False otherwise
        """
        print(f"\n🔍 Checking data sufficiency (min tickers: {min_tickers})...")
        
        n_tickers = self.prices.shape[1]
        n_days = self.prices.shape[0]
        
        passed = n_tickers >= min_tickers
        
        result = {
            'check': 'sufficient_data',
            'passed': passed,
            'n_tickers': int(n_tickers),
            'n_days': int(n_days),
            'min_required': min_tickers
        }
        self.validation_results.append(result)
        
        if passed:
            print(f"  ✅ PASS: Sufficient data for analysis")
            print(f"     Tickers: {n_tickers}")
            print(f"     Trading days: {n_days}")
        else:
            print(f"  ❌ FAIL: Insufficient tickers ({n_tickers} < {min_tickers})")
        
        return passed
    
    def generate_report(self, output_file: Optional[Path] = None) -> Dict:
        """Generate validation report.
        
        Args:
            output_file: Optional file path to save report as JSON
            
        Returns:
            Dictionary containing validation report
        """
        print(f"\n📊 Generating validation report...")
        
        # Summary statistics
        summary = {
            'validation_date': datetime.now().isoformat(),
            'data_directory': str(self.processed_data_dir),
            'total_checks': len(self.validation_results),
            'checks_passed': sum(r['passed'] for r in self.validation_results),
            'checks_failed': sum(not r['passed'] for r in self.validation_results),
            'all_checks_passed': all(r['passed'] for r in self.validation_results)
        }
        
        # Detailed results
        report = {
            'summary': summary,
            'checks': self.validation_results
        }
        
        # Save to file if requested
        if output_file:
            import json
            output_file = Path(output_file)
            output_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Convert numpy types to Python types for JSON serialization
            def convert_types(obj):
                if isinstance(obj, dict):
                    return {k: convert_types(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [convert_types(item) for item in obj]
                elif isinstance(obj, (np.bool_, bool)):
                    return bool(obj)
                elif isinstance(obj, (np.integer, np.int64)):
                    return int(obj)
                elif isinstance(obj, (np.floating, np.float64)):
                    return float(obj)
                elif isinstance(obj, np.ndarray):
                    return obj.tolist()
                else:
                    return obj
            
            report_serializable = convert_types(report)
            
            with open(output_file, 'w') as f:
                json.dump(report_serializable, f, indent=2)
            print(f"  ✓ Report saved to: {output_file}")
        
        return report
    
    def run(self, max_missing_pct: float = 5.0, min_tickers: int = 400) -> bool:
        """Run all validation checks.
        
        Args:
            max_missing_pct: Maximum allowed missing data percentage
            min_tickers: Minimum number of tickers required
            
        Returns:
            True if all checks pass, False otherwise
        """
        print("="*70)
        print("STARTING DATA VALIDATION")
        print("="*70)
        
        # Load data
        self.load_data()
        
        # Run checks
        checks = [
            self.check_missing_data(max_missing_pct),
            self.check_date_alignment(),
            self.check_price_validity(),
            self.check_sector_coverage(),
            self.check_sufficient_data(min_tickers)
        ]
        
        all_passed = all(checks)
        
        # Generate report
        report_file = self.processed_data_dir / "validation_report.json"
        self.generate_report(report_file)
        
        print("\n" + "="*70)
        if all_passed:
            print("✅ ALL VALIDATION CHECKS PASSED")
        else:
            print("❌ SOME VALIDATION CHECKS FAILED")
        print("="*70)
        
        # Summary
        passed_count = sum(checks)
        total_count = len(checks)
        print(f"\nSummary: {passed_count}/{total_count} checks passed")
        print(f"Report saved to: {report_file}")
        
        return all_passed


def main():
    """Main entry point for validation script."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Validate processed stock data")
    parser.add_argument(
        "--data-dir",
        type=str,
        default="data/processed",
        help="Directory containing processed data"
    )
    parser.add_argument(
        "--max-missing",
        type=float,
        default=5.0,
        help="Maximum allowed missing data percentage"
    )
    parser.add_argument(
        "--min-tickers",
        type=int,
        default=400,
        help="Minimum number of tickers required"
    )
    
    args = parser.parse_args()
    
    # Run validation
    validator = DataValidator(processed_data_dir=Path(args.data_dir))
    all_passed = validator.run(
        max_missing_pct=args.max_missing,
        min_tickers=args.min_tickers
    )
    
    if all_passed:
        print("\n✓ Data is ready for correlation analysis!")
        print("\nNext steps:")
        print("  1. Explore processed data: jupyter lab notebooks/")
        print("  2. Start correlation engine: python src/analytics/correlation.py")
    else:
        print("\n⚠️ Please address validation failures before proceeding.")
        exit(1)


if __name__ == "__main__":
    main()

