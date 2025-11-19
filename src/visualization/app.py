"""Main Dash application for Stock Correlation Network Visualizer.

This module initializes the Dash application with theme, routing, and server
configuration. It serves as the entry point for the interactive visualization.
"""

from pathlib import Path
from typing import Optional
import logging

import dash
from dash import html
import dash_bootstrap_components as dbc

from src.utils.config import get_config
from src.utils.logger import setup_logger
from src.visualization.layouts import create_main_layout


logger = setup_logger(name="visualization.app")


def create_app(
    config_path: Optional[Path] = None,
    external_stylesheets: Optional[list] = None,
) -> dash.Dash:
    """Create and configure the Dash application.
    
    Args:
        config_path: Optional path to configuration file. If None, uses default.
        external_stylesheets: Optional list of external stylesheets. If None,
            uses Bootstrap theme from config.
    
    Returns:
        Configured Dash application instance
        
    Example:
        >>> app = create_app()
        >>> app.run_server(debug=True)
    """
    # Load configuration
    config = get_config(config_path)
    
    # Get app settings from config
    app_title = config.get("app.title", "Stock Correlation Network Visualizer")
    theme = config.get("app.theme", "light")
    log_level = config.get("app.log_level", "INFO")
    
    # Update logger level
    logger.setLevel(getattr(logger, log_level.upper(), logging.INFO))
    
    # Set up external stylesheets
    if external_stylesheets is None:
        # Use Bootstrap theme based on config
        if theme == "dark":
            external_stylesheets = [dbc.themes.DARKLY]
        else:
            external_stylesheets = [dbc.themes.BOOTSTRAP]
    
    # Initialize Dash app
    app = dash.Dash(
        __name__,
        external_stylesheets=external_stylesheets,
        suppress_callback_exceptions=True,  # Allow dynamic callbacks
        title=app_title,
    )
    
    # Store our custom config in app for access in callbacks
    # Use a different attribute name to avoid conflict with Dash's app.config
    app.app_config = config
    
    # Create main layout
    app.layout = create_main_layout(config)
    
    # Register callbacks
    from src.visualization.callbacks import register_all_callbacks
    register_all_callbacks(app)
    
    logger.info(f"Dash application initialized: {app_title}")
    logger.info(f"Theme: {theme}, Log level: {log_level}")
    
    return app


def run_server(
    host: str = "127.0.0.1",
    port: int = 8050,
    debug: bool = True,
    config_path: Optional[Path] = None,
) -> None:
    """Run the Dash application server.
    
    Args:
        host: Server host address
        port: Server port number
        debug: Enable debug mode (auto-reload on code changes)
        config_path: Optional path to configuration file
        
    Example:
        >>> run_server(host="0.0.0.0", port=8080, debug=False)
    """
    # Load config if provided
    if config_path is not None:
        config = get_config(config_path)
        host = config.get("app.host", host)
        port = config.get("app.port", port)
        debug = config.get("app.debug", debug)
    
    # Create app
    app = create_app(config_path=config_path)
    
    # Run server
    logger.info(f"Starting server on http://{host}:{port}")
    logger.info(f"Debug mode: {debug}")
    
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    # Entry point for running the app directly
    import sys
    
    # Allow config path from command line
    config_path = None
    if len(sys.argv) > 1:
        config_path = Path(sys.argv[1])
    
    run_server()

