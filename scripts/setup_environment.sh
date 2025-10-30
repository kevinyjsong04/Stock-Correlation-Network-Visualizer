#!/bin/bash
# Setup script for Stock Correlation Network Visualizer

set -e  # Exit on error

echo "Stock Correlation Network Visualizer - Environment Setup"
echo "========================================================"
echo ""

# Check if conda is installed
if ! command -v conda &> /dev/null; then
    echo "Error: Conda not found. Please install Anaconda or Miniconda first."
    echo "  Download: https://docs.conda.io/en/latest/miniconda.html"
    exit 1
fi

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"

echo "Project root: $PROJECT_ROOT"
echo ""

# Navigate to project root
cd "$PROJECT_ROOT"

# Check if environment already exists
if conda env list | grep -q "stock-correlation-viz"; then
    echo "Environment 'stock-correlation-viz' already exists."
    read -p "Do you want to remove and recreate it? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "Removing existing environment..."
        conda env remove -n stock-correlation-viz -y
    else
        echo "Skipping environment creation. Using existing environment."
        echo ""
        echo "To activate the environment, run:"
        echo "  conda activate stock-correlation-viz"
        exit 0
    fi
fi

# Create conda environment
echo "Creating conda environment from environment.yml..."
conda env create -f environment.yml

echo ""
echo "✓ Environment created successfully!"
echo ""
echo "Next steps:"
echo "  1. Activate the environment:"
echo "       conda activate stock-correlation-viz"
echo ""
echo "  2. Verify installation:"
echo "       python -c 'import pandas, numpy, networkx, dash; print(\"All dependencies installed!\"'"
echo ""
echo "  3. Download data:"
echo "       bash scripts/download_data.sh"
echo ""
echo "  4. Start exploring:"
echo "       jupyter lab"
echo ""

