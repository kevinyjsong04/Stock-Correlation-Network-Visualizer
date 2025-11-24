"""Callbacks for help modal interactions.

This module provides callbacks for opening and closing the help modal.
"""

from dash import Input, Output, State
from src.utils.logger import get_logger


logger = get_logger(name="visualization.help_callbacks")


def register_help_callbacks(app) -> None:
    """Register all help-related callbacks.
    
    Args:
        app: Dash application instance
    """
    logger.info("Registered help modal callbacks")
    
    @app.callback(
        Output("help-modal", "is_open"),
        [
            Input("help-link", "n_clicks"),
            Input("close-help-modal", "n_clicks"),
        ],
        [State("help-modal", "is_open")],
        prevent_initial_call=True,
    )
    def toggle_help_modal(help_clicks, close_clicks, is_open):
        """Toggle help modal open/closed.
        
        Args:
            help_clicks: Number of clicks on help link
            close_clicks: Number of clicks on close button
            is_open: Current state of modal
            
        Returns:
            New state of modal (open/closed)
        """
        return not is_open

