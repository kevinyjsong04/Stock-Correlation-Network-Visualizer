"""Comparison panel callbacks for multi-stock analysis.

This module provides callbacks for managing the comparison panel visibility,
updating comparison content, and handling user interactions.
"""

from typing import List, Dict, Any, Optional
from dash import Input, Output, State, callback_context, no_update
from dash.exceptions import PreventUpdate
import pandas as pd

from src.visualization.callbacks import register_callback
from src.visualization.comparison_panel import create_comparison_content
from src.utils.logger import get_logger


logger = get_logger(name="visualization.comparison_callbacks")


def register_comparison_callbacks(app) -> None:
    """Register all comparison panel callbacks.
    
    Args:
        app: Dash application instance
    """
    # Show/hide comparison panel based on selection
    @app.callback(
        [
            Output("comparison-panel", "style"),
            Output("comparison-content", "children"),
        ],
        [
            Input("selected-nodes", "data"),
            Input("close-comparison", "n_clicks"),
        ],
        [
            State("app-state", "data"),
            State("network-state", "data"),
            State("current-timestamp", "data"),
        ],
        prevent_initial_call=True,
    )
    def update_comparison_panel(
        selected_nodes: List[str],
        close_clicks: Optional[int],
        app_state: Dict[str, Any],
        network_state: Dict[str, Any],
        current_timestamp: Optional[str],
    ):
        """Update comparison panel visibility and content based on selection.
        
        Args:
            selected_nodes: List of selected node IDs (tickers)
            close_clicks: Number of times close button was clicked
            app_state: Application state dictionary
            network_state: Network state dictionary
            current_timestamp: Current timestamp string
            
        Returns:
            Tuple of (panel style dict, panel content)
        """
        ctx = callback_context
        if not ctx.triggered:
            raise PreventUpdate
        
        trigger_id = ctx.triggered[0]["prop_id"].split(".")[0]
        
        # Handle close button
        if trigger_id == "close-comparison":
            return {"display": "none"}, "Select nodes to compare"
        
        # Handle selection
        if trigger_id == "selected-nodes":
            if not selected_nodes or len(selected_nodes) == 0:
                return {"display": "none"}, "Select nodes to compare"
            
            # Get data from app state or network state
            # Try to get prices, returns, and correlation matrix
            prices = None
            returns = None
            corr_matrix = None
            metadata = None
            
            # Get prices from app_state
            if app_state and "prices" in app_state:
                prices_data = app_state.get("prices")
                if isinstance(prices_data, pd.DataFrame):
                    prices = prices_data
                elif isinstance(prices_data, dict):
                    # Might be serialized DataFrame
                    try:
                        prices = pd.DataFrame(prices_data)
                    except Exception as e:
                        logger.warning(f"Could not parse prices data: {e}")
            
            # Get returns from app_state
            if app_state and "returns" in app_state:
                returns_data = app_state.get("returns")
                if isinstance(returns_data, pd.DataFrame):
                    returns = returns_data
                elif isinstance(returns_data, dict):
                    try:
                        returns = pd.DataFrame(returns_data)
                    except Exception as e:
                        logger.warning(f"Could not parse returns data: {e}")
            
            # Get correlation matrix from network_state or app_state
            if network_state and "correlation_matrix" in network_state:
                corr_data = network_state.get("correlation_matrix")
                if isinstance(corr_data, pd.DataFrame):
                    corr_matrix = corr_data
                elif isinstance(corr_data, dict):
                    try:
                        corr_matrix = pd.DataFrame(corr_data)
                    except Exception as e:
                        logger.warning(f"Could not parse correlation matrix: {e}")
            elif app_state and "correlation_matrix" in app_state:
                corr_data = app_state.get("correlation_matrix")
                if isinstance(corr_data, pd.DataFrame):
                    corr_matrix = corr_data
                elif isinstance(corr_data, dict):
                    try:
                        corr_matrix = pd.DataFrame(corr_data)
                    except Exception as e:
                        logger.warning(f"Could not parse correlation matrix: {e}")
            
            # Get metadata from app_state
            if app_state and "metadata" in app_state:
                metadata_data = app_state.get("metadata")
                if isinstance(metadata_data, pd.DataFrame):
                    metadata = metadata_data
                elif isinstance(metadata_data, dict):
                    try:
                        metadata = pd.DataFrame(metadata_data)
                    except Exception as e:
                        logger.warning(f"Could not parse metadata: {e}")
            
            # Use current timestamp as rebase date if available
            rebase_date = current_timestamp
            
            # Create comparison content
            content = create_comparison_content(
                tickers=selected_nodes,
                prices=prices,
                returns=returns,
                corr_matrix=corr_matrix,
                metadata=metadata,
                rebase_date=rebase_date,
            )
            
            return {"display": "block"}, content
        
        raise PreventUpdate
    
    # Clear selection callback (optional - can be triggered by button)
    @app.callback(
        Output("selected-nodes", "data", allow_duplicate=True),
        Input("clear-selection", "n_clicks"),
        prevent_initial_call=True,
    )
    def clear_selection(clear_clicks: Optional[int]):
        """Clear selected nodes.
        
        Args:
            clear_clicks: Number of times clear button was clicked
            
        Returns:
            Empty list
        """
        if clear_clicks is None or clear_clicks == 0:
            raise PreventUpdate
        
        logger.info("Selection cleared by user")
        return []
    
    logger.info("Registered comparison panel callbacks")

