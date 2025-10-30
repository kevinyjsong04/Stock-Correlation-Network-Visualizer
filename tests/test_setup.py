"""Basic tests to verify the environment setup."""

import pytest
import sys
from pathlib import Path


def test_python_version():
    """Test that Python version is 3.9 or higher."""
    assert sys.version_info >= (3, 9), "Python 3.9+ required"


def test_core_imports():
    """Test that core dependencies can be imported."""
    try:
        import pandas
        import numpy
        import scipy
        import networkx
        assert True
    except ImportError as e:
        pytest.fail(f"Failed to import core dependency: {e}")


def test_visualization_imports():
    """Test that visualization dependencies can be imported."""
    try:
        import dash
        import plotly
        import dash_cytoscape
        assert True
    except ImportError as e:
        pytest.fail(f"Failed to import visualization dependency: {e}")


def test_network_analysis_imports():
    """Test that network analysis dependencies can be imported."""
    try:
        import igraph
        import leidenalg
        assert True
    except ImportError as e:
        pytest.fail(f"Failed to import network analysis dependency: {e}")


def test_project_structure():
    """Test that expected directories exist."""
    project_root = Path(__file__).parent.parent
    
    expected_dirs = [
        "data",
        "data/raw",
        "data/processed",
        "data/cache",
        "src",
        "src/data",
        "src/analytics",
        "src/visualization",
        "src/utils",
        "tests",
        "notebooks",
        "config",
        "scripts",
    ]
    
    for dir_path in expected_dirs:
        full_path = project_root / dir_path
        assert full_path.exists(), f"Directory not found: {dir_path}"


def test_config_file_exists():
    """Test that default configuration file exists."""
    project_root = Path(__file__).parent.parent
    config_file = project_root / "config" / "default.yaml"
    assert config_file.exists(), "Default configuration file not found"


def test_config_loading():
    """Test that configuration can be loaded."""
    try:
        from src.utils.config import Config
        config = Config()
        assert config.get('app.title') is not None
    except Exception as e:
        pytest.fail(f"Failed to load configuration: {e}")


def test_logger_setup():
    """Test that logger can be initialized."""
    try:
        from src.utils.logger import get_logger
        logger = get_logger("test")
        logger.info("Test log message")
        assert True
    except Exception as e:
        pytest.fail(f"Failed to set up logger: {e}")


if __name__ == "__main__":
    # Run tests when script is executed directly
    pytest.main([__file__, "-v"])

