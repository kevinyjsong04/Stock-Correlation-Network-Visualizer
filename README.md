# Stock Correlation Network Visualizer

Interactive visualization tool for exploring temporal relationships in stock market networks.

## Project Overview

This project implements an interactive graph visualization system that reveals how relationships among publicly traded companies evolve over time. Each company is represented as a node, with edges indicating correlation strength based on rolling-window analysis of daily returns. The tool enables users to explore market structure dynamics, identify sector communities, detect cross-sector bridges, and analyze how correlations compress during market stress periods.

CSE 6242 Team 49: Florin Brunner, Erik Li, Kevin Song

## Features

### Core Analytics
- Rolling-window correlation engine: Compute log-return correlations over user-defined time windows
- Dynamic network filtering: Tunable correlation threshold or top-k edges per node
- Network backbone extraction: Optional MST (Minimum Spanning Tree) and PMFG (Planar Maximally Filtered Graph) overlays
- Community detection: Leiden algorithm for identifying market clusters
- Centrality metrics: Degree, eigenvector, and betweenness centrality to reveal anchors and bridges

### Interactive Visualization
- Time slider: Step through different market conditions and observe network evolution
- Multi-view comparison: Select multiple companies to compare fundamentals and cumulative returns
- Sector filtering: Focus on specific sectors or industries
- Visual encodings:
 - Node color: Sector, industry, or community membership
 - Node size: Market cap or selected fundamental
 - Edge thickness: Correlation strength
 - Edge color/style: Positive vs negative correlations

### Advanced Features
- Layout stabilization: Force-directed layouts with coordinate caching for temporal consistency
- Progressive rendering: Efficient handling of large networks with lazy edge rendering
- Matrix mini-views: Alternative dense representation for high-density subgraphs
- Normalized returns: Cumulative return curves rebased to 1.0 at selection time

## Installation

### Prerequisites

- Python 3.9 or higher (3.10 recommended)
- Conda (Anaconda or Miniconda) for environment management
- Git for version control
- At least 5GB free disk space for data and cache

### Setup

1. Clone the repository
 ```bash
 git clone https://github.com/yourusername/Stock-Correlation-Network-Visualizer.git
 cd Stock-Correlation-Network-Visualizer
 ```

2. Create and activate the conda environment
 ```bash
 conda env create -f environment.yml
 conda activate stock-correlation-viz
 ```

3. Install the package in development mode
 ```bash
 pip install -e .
 ```

4. Verify installation
 ```bash
 python -c "import pandas, numpy, networkx, dash; print('Dependencies installed')"
 ```

### Running the Application

Using the start script:
```bash
./START_APP.sh
```

Or manually:
```bash
python3 scripts/run_app_with_data_v2.py
```

Open your browser and navigate to: http://127.0.0.1:8050

To stop the server:
```bash
lsof -ti:8050 | xargs kill -9
```

## Usage

### Help System
Click "Help" in the header to access:
 - Filter methods explanations
 - Visual encodings reference
 - Time controls guide
 - Interaction instructions
 - Example workflows

### Dynamic Legend
Automatically updates based on current visual encoding settings. Shows node color meanings (sectors, communities, centrality scales), node size scale with min/max values, and edge color guide. Located in the info panel on the right.

### Network Filtering Methods
- Threshold: Show edges where |correlation| > threshold
- Top-K: Show K strongest connections per node
- MST: Minimum Spanning Tree (connects all nodes minimally)
- PMFG: Planar Maximally Filtered Graph (maximum planar connections)

### Time Controls
- Slider: Navigate through 86 time snapshots (2010-2016)
- Play/Pause: Animate through time
- Date Range: Filter to specific periods
- Jump buttons: Navigate directly to specific years

### Visual Encodings
- Node Color: Community, Sector, Industry, or Centrality
- Node Size: Market Cap, Degree, Betweenness, Eigenvector, or Constant
- Edge Color: Correlation sign or strength

### Interactions
- Click nodes to view company details
- Multi-select: Compare multiple stocks (Cmd/Ctrl+Click)
- Zoom/Pan to navigate the network
- Filter by sector to focus on specific industries

## Dataset

- 100 stocks (best data quality from 499 total)
- 86 time points (every 20 days from 2010-2016)
- 60-day correlation window (~3 months)
- 10 GICS sectors

## Data Setup

Optional if you want to work with raw data or regenerate preprocessed data.

1. Download the NYSE dataset from Kaggle
 ```bash
 bash scripts/download_data.sh
 ```

2. Kaggle API Setup (if needed)
 - Go to https://www.kaggle.com/account
 - Click "Create New API Token"
 - Move downloaded `kaggle.json` to `~/.kaggle/`
 - Run: `chmod 600 ~/.kaggle/kaggle.json`

3. Preprocess the data
 ```bash
 python scripts/prepare_viz_data.py
 ```

## Project Structure

```
Stock-Correlation-Network-Visualizer/
 data/
 raw/
 processed/
 cache/
 src/
 data/
 preprocess.py
 validation.py
 analytics/
 correlation.py
 network.py
 backbone.py
 community.py
 centrality.py
 metrics.py
 visualization/
 app.py
 layouts.py
 callbacks.py
 network_view.py
 comparison_panel.py
 utils/
 config.py
 logger.py
 cache.py
 tests/
 notebooks/
 docs/
 config/
 scripts/
 environment.yml
 requirements.txt
 README.md
```

## Common Commands

```bash
# Activate environment
conda activate stock-correlation-viz

# Run the application
python3 scripts/run_app_with_data_v2.py

# Run tests
pytest tests/

# Run Jupyter notebooks
jupyter lab

# Deactivate environment
conda deactivate
```

## Troubleshooting

### Nodes don't appear
1. Hard refresh browser: Cmd+Shift+R (Mac) or Ctrl+Shift+R (Windows)
2. Check browser console for errors (F12)
3. Restart the server

### Filtering not working
1. Verify data is loaded (check server logs)
2. Adjust the time slider
3. Restart the server

### Port 8050 in use
```bash
lsof -ti:8050 | xargs kill -9
```

### Environment creation fails
If conda environment creation fails:
```bash
pip install -r requirements.txt
```

### Import errors
Ensure environment is activated:
```bash
conda activate stock-correlation-viz
python -c "import sys; print(sys.prefix)"
```

## Testing

```bash
# All tests
pytest tests/

# Specific test module
pytest tests/test_correlation.py -v

# With coverage report
pytest tests/ --cov=src --cov-report=html
```

## Algorithms & Citations

- MST Extraction: Mantegna, R.N. (1999). Hierarchical structure in financial markets. *Eur. Phys. J. B* 11, 193-197.
- PMFG: Tumminello et al. (2005). A tool for filtering information in complex systems. *PNAS* 102(30):10421-10426.
- Community Detection (Leiden): Traag et al. (2019). From Louvain to Leiden. *Sci. Rep.* 9:5233.
- Force-Directed Layout: Jacomy et al. (2014). ForceAtlas2. *PLoS ONE* 9(6):e98679.

## Academic Context

This project is part of CSE 6242 (Data and Visual Analytics) at Georgia Tech. The objective is to demonstrate how interactive network visualization can make complex correlation dynamics in financial markets more legible and explorable, enabling rapid hypothesis generation about sector relationships, crisis dynamics, and structural regime shifts.

## Contributing

This is an academic project with a fixed team for Fall 2025. After course completion, we may open it for external contributions.

### Team Members
- Florin Brunner: Data pipeline, correlation engine
- Erik Li: Network analytics, community detection
- Kevin Song: Visualization, UI/UX

## Development

Iterative development approach:

1. Planning: Tasks broken into discrete units with clear milestones
2. Implementation: Maintain code quality and consistency throughout
3. Testing: Unit tests for all analytical components
4. Documentation: Keep docs synchronized with code changes
5. Review: Code review before merging to main

## Project Timeline

- Weeks 0-2: Planning and data preparation (complete)
- Weeks 2-4: Core engine development (complete)
- Weeks 4-5: UI implementation (complete)
- Weeks 6-7: Refinement and user study (in progress)
- Week 8: Final deliverables

## Known Limitations

- Performance degrades with networks over 1000 nodes without filtering
- Time-based layouts may show instability for highly volatile periods
- MST computation is O(E log V), may be slow for dense networks
- Browser rendering limits network visualization to approximately 2000 edges

## Resources

- Project Documentation: See `docs/` directory
- NetworkX Tutorial: https://networkx.org/documentation/stable/tutorial.html
- Dash Tutorial: https://dash.plotly.com/tutorial
- Pandas Documentation: https://pandas.pydata.org/docs/

## License

This project is developed for academic purposes. See `LICENSE` for details.

## Acknowledgments

- CSE 6242 Teaching Team for project guidance
- Dominik Gawlik and Kaggle for providing the NYSE dataset
- Dash/Plotly and Cytoscape.js teams for visualization frameworks

## Contact

For questions or issues, contact the team:
- Florin Brunner: florin.brunner@gatech.edu
- Erik Li: erik.li@gatech.edu 
- Kevin Song: ksong85@gatech.edu
