# Running the Stock Correlation Network Visualizer

## Quick Start

```bash
cd /Users/erikli/Desktop/Stock-Correlation-Network-Visualizer
./START_APP.sh
```

Or manually:
```bash
cd /Users/erikli/Desktop/Stock-Correlation-Network-Visualizer
python3 scripts/run_app_with_data_v2.py
```

Then open: **http://127.0.0.1:8050**

## Stop the Server

```bash
lsof -ti:8050 | xargs kill -9
```

## Features

### 📚 Help System
- Click **"Help"** in the header to open the comprehensive help modal
- Includes:
  - Quick start guide
  - Detailed filter methods explanations
  - Visual encodings reference
  - Time controls guide
  - Interaction instructions
  - 4 example workflows for different analysis tasks

### 🎨 Dynamic Legend
- **Automatically updates** based on current visual encoding settings
- Shows:
  - Node color meanings (sectors, communities, centrality scales)
  - Node size scale with min/max values
  - Edge color guide (positive/negative, strength)
- Located in the info panel on the right

### Network Filtering Methods
- **Threshold**: Show edges where |correlation| > threshold
- **Top-K**: Show K strongest connections per node
- **MST**: Minimum Spanning Tree (connects all nodes minimally)
- **PMFG**: Planar Maximally Filtered Graph (maximum planar connections)

### Time Controls
- **Slider**: Navigate through 86 time snapshots (2010-2016)
- **Play/Pause**: Animate through time
- **Date Range**: Filter to specific periods

### Visual Encodings
- **Node Color**: Community, Sector, Industry, or Centrality
- **Node Size**: Market Cap, Degree, Betweenness, Eigenvector, or Constant
- **Edge Color**: Correlation sign or strength

### Interactions
- **Click nodes**: View company details
- **Multi-select**: Compare multiple stocks (Cmd/Ctrl+Click)
- **Zoom/Pan**: Navigate the network
- **Filter by sector**: Focus on specific industries

## Data

- **100 stocks** (best data quality from 499 total)
- **86 time points** (every 20 days from 2010-2016)
- **60-day correlation window** (~3 months)
- **10 GICS sectors**

## Troubleshooting

### Nodes don't show up
1. Hard refresh browser: Cmd+Shift+R (Mac) or Ctrl+Shift+R (Windows)
2. Check browser console for errors (F12)
3. Restart the server

### Filtering doesn't work
1. Make sure data is loaded (check server logs)
2. Try adjusting the time slider
3. Restart the server

### Port 8050 already in use
```bash
lsof -ti:8050 | xargs kill -9
```

## Server Logs

Check what's happening:
```bash
tail -f /tmp/viz_seamless.log
```

---

**Enjoy exploring stock correlations!** 📊


