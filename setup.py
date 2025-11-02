"""
Setup configuration for Stock Correlation Network Visualizer.

This allows installing the package in development mode:
    pip install -e .

This makes the src/ modules importable without sys.path hacks.
"""

from setuptools import setup, find_packages

setup(
    name="stock-correlation-viz",
    version="0.1.0",
    description="Interactive visualization of stock correlation networks",
    author="Team 49",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        "pandas>=1.3.0",
        "numpy>=1.20.0",
        "matplotlib>=3.4.0",
        "seaborn>=0.11.0",
        "plotly>=5.0.0",
        "dash>=2.0.0",
        "dash-bootstrap-components>=1.0.0",
        "dash-cytoscape>=0.3.0",
        "networkx>=2.6.0",
        "scikit-learn>=0.24.0",
        "pyyaml>=5.4.0",
    ],
    extras_require={
        "dev": [
            "pytest>=6.2.0",
            "jupyter>=1.0.0",
            "jupyterlab>=3.0.0",
            "nbformat>=5.1.0",
        ]
    },
)

