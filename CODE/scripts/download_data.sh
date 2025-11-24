#!/bin/bash
# Script to download NYSE dataset from Kaggle

set -e  # Exit on error

echo "Stock Correlation Network Visualizer - Data Download Script"
echo "============================================================"
echo ""

# Check if Kaggle API is installed
if ! command -v kaggle &> /dev/null; then
    echo "Error: Kaggle CLI not found. Please install it with:"
    echo "  pip install kaggle"
    exit 1
fi

# Check if Kaggle credentials are configured
if [ ! -f "$HOME/.kaggle/kaggle.json" ]; then
    echo "Error: Kaggle credentials not found."
    echo ""
    echo "To set up Kaggle API:"
    echo "  1. Go to https://www.kaggle.com/account"
    echo "  2. Click 'Create New API Token'"
    echo "  3. Move the downloaded kaggle.json to ~/.kaggle/"
    echo "  4. Run: chmod 600 ~/.kaggle/kaggle.json"
    exit 1
fi

# Create data directory if it doesn't exist
mkdir -p data/raw

# Download NYSE dataset
echo "Downloading NYSE dataset from Kaggle..."
kaggle datasets download -d dgawlik/nyse -p data/raw/ --unzip

echo ""
echo "Download complete!"
echo ""
echo "Data files are in: data/raw/"
echo ""
echo "Next steps:"
echo "  1. Explore the data: jupyter lab notebooks/01_data_exploration.ipynb"
echo "  2. Preprocess the data: python src/data/preprocess.py"
echo "  3. Validate the data: python src/data/validation.py"

