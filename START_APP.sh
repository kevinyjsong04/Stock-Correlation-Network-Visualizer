#!/bin/bash
# Quick start script for Stock Correlation Network Visualizer

echo "========================================================================"
echo "  STOCK CORRELATION NETWORK VISUALIZER"
echo "========================================================================"
echo ""

cd "$(dirname "$0")"

# Check if data exists
if [ ! -f "data/cache/viz_metadata.json" ]; then
    echo "❌ No cached data found!"
    echo ""
    echo "Please run data preparation first:"
    echo "  python3 scripts/prepare_viz_data.py"
    echo ""
    exit 1
fi

# Kill any existing server on port 8050
lsof -ti:8050 | xargs kill -9 2>/dev/null
sleep 1

echo "🚀 Starting visualization server..."
echo ""
python3 scripts/run_app_with_data_v2.py



