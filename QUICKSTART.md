# Quick Start Guide

This guide will get you up and running with the Stock Correlation Network Visualizer in under 10 minutes.

## Prerequisites

- Git
- Conda (Anaconda or Miniconda)
- At least 5GB free disk space

## Installation (5 minutes)

### 1. Clone and Navigate

```bash
git clone https://github.com/yourusername/Stock-Correlation-Network-Visualizer.git
cd Stock-Correlation-Network-Visualizer
```

### 2. Automated Setup

```bash
bash scripts/setup_environment.sh
```

This script will:
- Create a conda environment called `stock-correlation-viz`
- Install all dependencies from `environment.yml`
- Verify the installation

### 3. Activate Environment

```bash
conda activate stock-correlation-viz
```

### 4. Verify Installation

```bash
# Quick test
python -c "import pandas, numpy, networkx, dash; print('✅ All dependencies installed!')"

# Or run full test suite
pytest tests/test_setup.py -v
```

## Getting Started (5 minutes)

### Option 1: Explore with Jupyter

```bash
jupyter lab notebooks/00_getting_started.ipynb
```

This notebook will walk you through:
- Verifying your setup
- Loading configuration
- Creating a simple correlation network
- Visualizing the network

### Option 2: Download Real Data

```bash
# Requires Kaggle API setup (see below)
bash scripts/download_data.sh
```

#### Kaggle API Setup
1. Go to https://www.kaggle.com/account
2. Click "Create New API Token"
3. Move downloaded `kaggle.json` to `~/.kaggle/`
4. Run: `chmod 600 ~/.kaggle/kaggle.json`

## Project Structure

```
Stock-Correlation-Network-Visualizer/
├── src/                    # Source code
│   ├── data/              # Data acquisition and preprocessing
│   ├── analytics/         # Correlation and network analysis
│   ├── visualization/     # Dash app and UI components
│   └── utils/             # Configuration and logging
├── data/                  # Data storage (not in git)
│   ├── raw/              # Original datasets
│   ├── processed/        # Cleaned data
│   └── cache/            # Pre-computed results
├── tests/                 # Unit and integration tests
├── notebooks/             # Jupyter notebooks for exploration
├── config/                # Configuration files
├── scripts/               # Utility scripts
└── docs/                  # Documentation
```

## Next Steps

1. **Explore the data**: `jupyter lab notebooks/01_data_exploration.ipynb`
2. **Read the docs**: Check `DEVELOPMENT_PLAN.md` for roadmap
3. **Start developing**: See `CONTRIBUTING.md` for guidelines
4. **Run tests**: `pytest tests/ -v`

## Common Commands

```bash
# Activate environment
conda activate stock-correlation-viz

# Run tests
pytest tests/

# Format code
black src/ tests/

# Check code style
flake8 src/ tests/

# Run Jupyter
jupyter lab

# Deactivate environment
conda deactivate
```

## Troubleshooting

### Environment Creation Fails

If conda environment creation fails:
```bash
# Use pip instead
pip install -r requirements.txt
```

### Import Errors

If you get import errors:
```bash
# Make sure environment is activated
conda activate stock-correlation-viz

# Verify installation
python -c "import sys; print(sys.prefix)"
```

### Kaggle API Not Working

If Kaggle download fails:
1. Verify `~/.kaggle/kaggle.json` exists
2. Check permissions: `chmod 600 ~/.kaggle/kaggle.json`
3. Test manually: `kaggle datasets list`

## Getting Help

- Check [README.md](README.md) for detailed documentation
- Read [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines  
- Review [DEVELOPMENT_PLAN.md](DEVELOPMENT_PLAN.md) for current status
- See [.cursorrules](.cursorrules) for coding standards

## Resources

- **Project Documentation**: See `docs/` directory
- **NetworkX Tutorial**: https://networkx.org/documentation/stable/tutorial.html
- **Dash Tutorial**: https://dash.plotly.com/tutorial
- **Pandas Docs**: https://pandas.pydata.org/docs/

---

**Ready to start?** Open `notebooks/00_getting_started.ipynb` and begin exploring! 🚀

