# Stock Correlation Network Visualizer

Interactive visualization tool for exploring temporal relationships in stock market networks.

## DESCRIPTION

The Stock Correlation Network Visualizer is an interactive tool that allows users to explore how relationships between stocks evolve over time based on their price correlations. Using historical NYSE data, it computes rolling correlations and visualizes them as dynamic networks where stocks are nodes and correlations are edges. Key features include time navigation, network filtering (threshold, top-k, MST, PMFG), community detection, and a comparison panel for selected stocks.

In doing so, we demonstrate how interactive visualization can make complex financial data more accessible, helping users identify patterns like sector clustering and correlation compression during market stress.

## INSTALLATION

1. Navigate to the CODE directory:
   ```
   cd CODE
   ```

2. Set up the environment:
   ```
   bash scripts/setup_environment.sh
   ```

3. Activate the environment:
   ```
   conda activate stock-correlation-viz
   ```

4. Install the package:
   ```
   pip install -e .
   ```

## EXECUTION

1. Download the NYSE dataset from Kaggle (https://www.kaggle.com/datasets/dgawlik/nyse) and extract to `data/raw/`. Alternatively, if you have Kaggle API set up:
   ```
   bash scripts/download_data.sh
   ```

2. Preprocess the data:
   ```
   python scripts/prepare_viz_data.py
   ```

3. Launch the application:
   ```
   python scripts/run_app_with_data.py
   ```
   Or use the shell script:
   ```
   bash START_APP.sh
   ```

Open http://127.0.0.1:8050 in your browser. For a demo:
- Use the time slider to select a period (e.g., 2015).
- Apply MST filtering and community coloring.
- Select 2-3 nodes for correlation comparison.
