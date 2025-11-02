# Stock Correlation Network Visualizer

<p align="center">
  <i>Interactive visualization tool for exploring temporal relationships in stock market networks</i>
</p>

## 📊 Project Overview

This project implements an interactive graph visualization system that reveals how relationships among publicly traded companies evolve over time. Each company is represented as a node, with edges indicating correlation strength based on rolling-window analysis of daily returns. The tool enables users to explore market structure dynamics, identify sector communities, detect cross-sector bridges, and analyze how correlations compress during market stress periods.

**CSE 6242 Team 49**: Florin Brunner, Erik Li, Kevin Song

## 🎯 Key Features

### Core Analytics
- **Rolling-window correlation engine**: Compute log-return correlations over user-defined time windows
- **Dynamic network filtering**: Tunable correlation threshold or top-k edges per node
- **Network backbone extraction**: Optional MST (Minimum Spanning Tree) and PMFG (Planar Maximally Filtered Graph) overlays
- **Community detection**: Leiden algorithm for identifying market clusters
- **Centrality metrics**: Degree, eigenvector, and betweenness centrality to reveal anchors and bridges

### Interactive Visualization
- **Time slider**: Step through different market conditions and observe network evolution
- **Multi-view comparison**: Select multiple companies to compare fundamentals and cumulative returns
- **Sector filtering**: Focus on specific sectors or industries
- **Visual encodings**:
  - Node color: Sector, industry, or community membership
  - Node size: Market cap or selected fundamental
  - Edge thickness: Correlation strength
  - Edge color/style: Positive vs negative correlations (solid/dashed)

### Advanced Features
- **Layout stabilization**: Force-directed layouts with coordinate caching for temporal consistency
- **Progressive rendering**: Efficient handling of large networks with lazy edge rendering
- **Matrix mini-views**: Alternative dense representation for high-density subgraphs
- **Normalized returns**: Cumulative return curves rebased to 1.0 at selection time

## 🗂️ Project Structure

```
# TODO: Update when new files are created
Stock-Correlation-Network-Visualizer/
├── data/                          # Data storage
│   ├── raw/                       # Original NYSE/S&P 500 datasets
│   ├── processed/                 # Cleaned and preprocessed data
│   └── cache/                     # Pre-computed correlation snapshots
├── src/                           # Source code
│   ├── data/                      # Data acquisition and preprocessing
│   │   ├── download.py            # Data fetching utilities
│   │   ├── preprocess.py          # Data cleaning and transformation
│   │   └── validation.py          # Data quality checks
│   ├── analytics/                 # Core analytical engine
│   │   ├── correlation.py         # Rolling correlation computation
│   │   ├── network.py             # Network construction and filtering
│   │   ├── backbone.py            # MST and PMFG extraction
│   │   ├── community.py           # Community detection (Leiden)
│   │   ├── centrality.py          # Centrality metrics
│   │   └── metrics.py             # Network statistics
│   ├── visualization/             # UI and rendering
│   │   ├── app.py                 # Main Dash application
│   │   ├── layouts.py             # UI layout components
│   │   ├── callbacks.py           # Interactive callbacks
│   │   ├── network_view.py        # Cytoscape network rendering
│   │   ├── comparison_panel.py    # Multi-stock comparison
│   │   ├── matrix_view.py         # Matrix representation
│   │   └── styling.py             # Visual encodings and themes
│   └── utils/                     # Utility functions
│       ├── config.py              # Configuration management
│       ├── logger.py              # Logging setup
│       └── performance.py         # Performance monitoring
├── tests/                         # Unit and integration tests
│   ├── test_correlation.py
│   ├── test_network.py
│   ├── test_community.py
│   └── test_visualization.py
├── notebooks/                     # Jupyter notebooks for exploration and prototyping
│   ├── 01_data_exploration.ipynb
│   ├── 02_correlation_analysis.ipynb
│   ├── 03_network_analysis.ipynb
│   └── 04_visualization_prototypes.ipynb
├── docs/                          # Documentation
│   ├── main.tex                   # Project proposal (LaTeX)
│   ├── architecture.md            # System architecture
│   ├── algorithms.md              # Algorithm descriptions
│   └── user_guide.md              # User manual
├── config/                        # Configuration files
│   ├── default.yaml               # Default parameters
│   └── experiments.yaml           # Experimental configurations
├── scripts/                       # Utility scripts
│   ├── setup_environment.sh       # Environment setup
│   ├── download_data.sh           # Data download automation
│   └── run_analysis.py            # Batch analysis runner
├── .cursorrules                   # AI-assisted development guidelines
├── DEVELOPMENT_PLAN.md            # Feature backlog and planning
├── environment.yml                # Conda environment specification
├── requirements.txt               # Python dependencies
├── .gitignore                     # Git ignore patterns
└── README.md                      # This file
```

## 🚀 Getting Started

### Prerequisites

- **Python**: 3.9+ (recommended: 3.10)
- **Conda**: Anaconda or Miniconda for environment management
- **Git**: For version control
- **Storage**: At least 5GB free space for data and cache

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/Stock-Correlation-Network-Visualizer.git
   cd Stock-Correlation-Network-Visualizer
   ```

2. **Create and activate the conda environment**
   ```bash
   conda env create -f environment.yml
   conda activate stock-correlation-viz
   ```

3. **Install the package in development mode**
   ```bash
   pip install -e .
   ```
   This allows the `src` modules to be imported from anywhere without path hacks.

4. **Verify installation**
   ```bash
   python -c "import pandas, numpy, networkx, dash; print('All core dependencies installed!')"
   pytest tests/test_setup.py -v
   ```

### Data Setup

1. **Download the NYSE dataset** (Kaggle)
   ```bash
   # Option 1: Manual download
   # Visit: https://www.kaggle.com/datasets/dgawlik/nyse
   # Download and extract to data/raw/
   
   # Option 2: Using Kaggle API (requires API key)
   bash scripts/download_data.sh
   ```

2. **Preprocess the data**
   ```bash
   python src/data/preprocess.py --input data/raw/ --output data/processed/
   ```

3. **Verify data integrity**
   ```bash
   python src/data/validation.py --data-dir data/processed/
   ```

### Running the Application

1. **Start the Dash server**
   ```bash
   python src/visualization/app.py
   ```

2. **Open your browser**
   - Navigate to: `http://localhost:8050`
   - The interactive visualization should load automatically

3. **Using the interface**
   - Use the time slider to navigate between different periods
   - Adjust the correlation threshold to filter edges
   - Click nodes to see company details
   - Multi-select nodes (Ctrl/Cmd + Click) to open comparison panel
   - Toggle community colors or sector colors via the legend

## 📚 Documentation

- **[Project Proposal](docs/main.tex)**: Full academic proposal with literature review
- **[Development Plan](DEVELOPMENT_PLAN.md)**: Feature roadmap and implementation status
- **[Architecture](docs/architecture.md)**: System design and component interactions
- **[Algorithms](docs/algorithms.md)**: Detailed algorithm descriptions
- **[Cursor Rules](.cursorrules)**: Guidelines for AI-assisted development

## 🧪 Testing

Run the test suite:
```bash
# All tests
pytest tests/

# Specific test module
pytest tests/test_correlation.py -v

# With coverage report
pytest tests/ --cov=src --cov-report=html
```

## 📊 Key Algorithms & Citations

- **MST Extraction**: Mantegna, R.N. (1999). Hierarchical structure in financial markets. *Eur. Phys. J. B* 11, 193-197.
- **PMFG**: Tumminello et al. (2005). A tool for filtering information in complex systems. *PNAS* 102(30):10421-10426.
- **Community Detection (Leiden)**: Traag et al. (2019). From Louvain to Leiden. *Sci. Rep.* 9:5233.
- **Force-Directed Layout**: Jacomy et al. (2014). ForceAtlas2. *PLoS ONE* 9(6):e98679.

## 🎓 Academic Context

This project is part of CSE 6242 (Data and Visual Analytics) at Georgia Tech. Our objective is to demonstrate how interactive network visualization can make complex correlation dynamics in financial markets more legible and explorable, enabling rapid hypothesis generation about sector relationships, crisis dynamics, and structural regime shifts.

## 🤝 Contributing

This is an academic project with a fixed team for Fall 2025. After course completion, we may open it for external contributions.

### Team Members
- **Florin Brunner**: Data pipeline, correlation engine
- **Erik Li**: Network analytics, community detection
- **Kevin Song**: Visualization, UI/UX

## 📝 Development Workflow

We use an iterative, AI-assisted development approach:

1. **Planning**: Tasks broken into discrete units in `DEVELOPMENT_PLAN.md`
2. **Implementation**: Follow `.cursorrules` for code quality and consistency
3. **Testing**: Unit tests for all analytical components
4. **Documentation**: Keep docs synchronized with code changes
5. **Review**: Code review before merging to main

## 📈 Project Timeline

- **Weeks 0-2**: Planning & data preparation ✅
- **Weeks 2-4**: Core engine development 🚧
- **Weeks 4-5**: UI implementation ⏸️
- **Weeks 6-7**: Refinement & user study ⏸️
- **Week 8**: Final deliverables ⏸️

See `DEVELOPMENT_PLAN.md` for detailed task tracking.

## ⚠️ Known Limitations

- Performance degrades with networks >1000 nodes without filtering
- Time-based layouts may show instability for highly volatile periods
- MST computation is O(E log V), may be slow for dense networks
- Browser rendering limits network visualization to ~2000 edges

## 📄 License

This project is developed for academic purposes. See `LICENSE` for details.

## 🙏 Acknowledgments

- **CSE 6242 Teaching Team** for project guidance
- **Dominik Gawlik and Kaggle** for providing the NYSE dataset
- **Dash/Plotly** and **Cytoscape.js** teams for excellent visualization frameworks

## 📧 Contact

For questions or issues, please contact the team:
- Florin Brunner: florin.brunner@gatech.edu
- Erik Li: erik.li@gatech.edu  
- Kevin Song: ksong85@gatech.edu

---

<p align="center">
  <i>Building tools to make market structure visible and explorable</i>
</p>
