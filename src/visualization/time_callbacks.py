"""Time slider and temporal control callbacks.

This module provides callbacks for handling time navigation, animation,
and dynamic network updates based on selected time periods.
"""

from typing import List, Dict, Any, Optional
from dash import Input, Output, State, callback_context, no_update
from dash.exceptions import PreventUpdate
import pandas as pd
import networkx as nx

from src.visualization.callbacks import register_callback
from src.visualization.network_view import (
    graph_to_cytoscape_elements,
    apply_visual_encoding,
    generate_stylesheet,
    compute_layout,
    initialize_from_previous,
)
from src.utils.temporal_cache import TemporalCache, filter_timestamps_by_range
from src.utils.logger import get_logger


logger = get_logger(name="visualization.time_callbacks")


def _build_color_map(G: nx.Graph, color_mode: str) -> Dict[str, str]:
    """Build color map for categorical node color encodings.
    
    Args:
        G: NetworkX graph with node attributes
        color_mode: 'sector', 'industry', or 'community'
        
    Returns:
        Dictionary mapping category values to hex colors
    """
    # Colorblind-friendly palette (Wong 2011 + extended)
    colors = [
        '#E69F00',  # Orange
        '#56B4E9',  # Sky Blue
        '#009E73',  # Bluish Green
        '#F0E442',  # Yellow
        '#0072B2',  # Blue
        '#D55E00',  # Vermillion
        '#CC79A7',  # Reddish Purple
        '#999999',  # Gray
        '#661100',  # Dark Red
        '#6699CC',  # Light Blue
        '#882255',  # Purple
        '#44AA99',  # Teal
        '#DDCC77',  # Sand
        '#AA4499',  # Pink
        '#117733',  # Green
    ]
    
    # Extract unique values for the color mode
    unique_values = set()
    for node_id, node_data in G.nodes(data=True):
        if color_mode in node_data and node_data[color_mode] is not None:
            unique_values.add(str(node_data[color_mode]))
    
    # Create color mapping
    color_map = {}
    sorted_values = sorted(unique_values)
    for i, value in enumerate(sorted_values):
        color_map[value] = colors[i % len(colors)]
    
    logger.debug(f"Built color map for {color_mode}: {len(color_map)} categories")
    return color_map


# Global temporal cache instance (will be initialized by app)
_temporal_cache: Optional[TemporalCache] = None
_available_timestamps: List[pd.Timestamp] = []
_current_timestamp_index: int = 0
_animation_playing: bool = False
_correlation_matrices: Dict[pd.Timestamp, pd.DataFrame] = {}  # Store correlation matrices for filtering
_node_attributes: Optional[pd.DataFrame] = None  # Store node attributes for filtering


def initialize_temporal_cache(
    correlation_matrices: Dict[pd.Timestamp, pd.DataFrame],
    filter_method: str = "threshold",
    filter_params: Optional[Dict[str, Any]] = None,
    node_attributes: Optional[pd.DataFrame] = None,
) -> None:
    """Initialize temporal cache with correlation matrices.
    
    Args:
        correlation_matrices: Dictionary mapping timestamps to correlation matrices
        filter_method: Network filtering method
        filter_params: Parameters for filtering
        node_attributes: Optional node attributes DataFrame
    """
    global _temporal_cache, _available_timestamps, _correlation_matrices, _node_attributes
    
    # Store correlation matrices and node attributes for use by filter callbacks
    _correlation_matrices = correlation_matrices
    _node_attributes = node_attributes
    
    _temporal_cache = TemporalCache()
    _temporal_cache.precompute_networks(
        correlation_matrices,
        filter_method=filter_method,
        filter_params=filter_params,
        node_attributes=node_attributes,
        show_progress=True,
    )
    
    _available_timestamps = _temporal_cache.get_available_timestamps()
    logger.info(f"Initialized temporal cache with {len(_available_timestamps)} timestamps")


def register_time_callbacks(app) -> None:
    """Register all time-related callbacks.
    
    Args:
        app: Dash application instance
    """
    # Update time display when slider changes
    @app.callback(
        Output("time-display", "children"),
        Input("time-slider", "value"),
        prevent_initial_call=True,
    )
    def update_time_display(slider_value):
        """Update time display from slider value."""
        if not _available_timestamps:
            return "No data available"
        
        if slider_value is None or slider_value < 0 or slider_value >= len(_available_timestamps):
            return "Invalid date"
        
        timestamp = _available_timestamps[int(slider_value)]
        return timestamp.strftime("%Y-%m-%d")
    
    # Update network when timestamp changes
    @app.callback(
        [
            Output("cytoscape-network", "elements", allow_duplicate=True),
            Output("cytoscape-network", "stylesheet", allow_duplicate=True),
            Output("current-timestamp", "data"),
            Output("network-state", "data", allow_duplicate=True),
        ],
        [
            Input("time-slider", "value"),
            Input("date-range-picker", "start_date"),
            Input("date-range-picker", "end_date"),
        ],
        [
            State("app-state", "data"),
            State("current-timestamp", "data"),
        ],
        prevent_initial_call='initial_duplicate',  # Allow initial call AND duplicates
    )
    def update_network_for_timestamp(
        slider_value,
        start_date,
        end_date,
        app_state,
        current_timestamp,
    ):
        """Update network visualization for selected timestamp."""
        global _current_timestamp_index
        
        if not _available_timestamps or _temporal_cache is None:
            return [], [], None, {}
        
        # Filter timestamps by date range if specified
        filtered_timestamps = _available_timestamps
        if start_date or end_date:
            start_ts = pd.Timestamp(start_date) if start_date else None
            end_ts = pd.Timestamp(end_date) if end_date else None
            filtered_timestamps = filter_timestamps_by_range(
                _available_timestamps,
                start_date=start_ts,
                end_date=end_ts,
            )
        
        if not filtered_timestamps:
            return [], [], None, {}
        
        # Get timestamp from slider
        if slider_value is None:
            slider_value = 0
        
        # Map slider value to filtered timestamps
        if slider_value >= len(filtered_timestamps):
            slider_value = len(filtered_timestamps) - 1
        
        # Update global timestamp index
        _current_timestamp_index = int(slider_value)
        
        timestamp = filtered_timestamps[int(slider_value)]
        
        # Get network for this timestamp
        G = _temporal_cache.get_network(timestamp)
        if G is None:
            logger.warning(f"No network found for timestamp {timestamp}")
            return [], [], None, {}
        
        # Get correlation matrix for this timestamp
        corr_matrix = _correlation_matrices.get(timestamp)
        
        # Get visual encoding parameters from app state or config
        encoding_params = app_state.get("visual_encoding", {}) if app_state else {}
        if not encoding_params:
            # Use defaults from config
            from src.utils.config import get_config
            config = get_config()
            encoding_params = {
                "node_color": config.get("visualization.node_color", "community"),
                "node_size": config.get("visualization.node_size", "market_cap"),
                "edge_color": config.get("visualization.edge_color", "correlation_sign"),
                "edge_width_scale": config.get("visualization.edge_width_scale", 5.0),
                "node_size_range": config.get("visualization.node_size_range", [10, 50]),
                "colors": config.get("visualization.colors", {}),
            }
        
        # Convert graph to Cytoscape elements
        elements = graph_to_cytoscape_elements(G, visual_encoding=encoding_params)
        
        # Apply visual encoding
        elements = apply_visual_encoding(elements, encoding_params, G)
        
        # Initialize from previous timestamp for smooth transitions
        if current_timestamp:
            try:
                prev_ts = pd.Timestamp(current_timestamp)
                elements = initialize_from_previous(elements, prev_ts)
            except Exception as e:
                logger.debug(f"Could not initialize from previous timestamp: {e}")
        
        # Build color map for categorical encodings
        node_color_mode = encoding_params.get("node_color", "sector")
        color_map = None
        if node_color_mode in ["sector", "industry", "community"]:
            color_map = _build_color_map(G, node_color_mode)
        
        # Generate stylesheet
        stylesheet = generate_stylesheet(encoding_params, color_map)
        
        # Store correlation matrix and node info in network state for filter callbacks
        network_state = {
            "correlation_matrix": corr_matrix.to_dict() if corr_matrix is not None else {},
            "node_attributes": _node_attributes.to_dict() if _node_attributes is not None else {},
            "timestamp": timestamp.isoformat(),
            "node_count": G.number_of_nodes(),
            "edge_count": G.number_of_edges(),
            "color_map": color_map,  # Store color map for legend
        }
        
        logger.debug(f"Updated network for timestamp {timestamp}")
        
        return elements, stylesheet, timestamp.isoformat(), network_state
    
    # Update slider marks and range when date range changes
    @app.callback(
        [
            Output("time-slider", "min"),
            Output("time-slider", "max"),
            Output("time-slider", "marks"),
            Output("time-slider", "value"),
        ],
        [
            Input("date-range-picker", "start_date"),
            Input("date-range-picker", "end_date"),
        ],
        prevent_initial_call=True,
    )
    def update_slider_range(start_date, end_date):
        """Update slider range based on date picker."""
        if not _available_timestamps:
            return 0, 100, None, 0
        
        # Filter timestamps
        filtered_timestamps = filter_timestamps_by_range(
            _available_timestamps,
            start_date=pd.Timestamp(start_date) if start_date else None,
            end_date=pd.Timestamp(end_date) if end_date else None,
        )
        
        if not filtered_timestamps:
            return 0, 0, None, 0
        
        n_timestamps = len(filtered_timestamps)
        
        # Create marks for slider (show only 5 marks to avoid overlap)
        marks = {}
        
        # Always show first and last
        if n_timestamps > 0:
            marks[0] = filtered_timestamps[0].strftime("%Y-%m")
        if n_timestamps > 1:
            marks[n_timestamps - 1] = filtered_timestamps[-1].strftime("%Y-%m")
        
        # Add 3 intermediate marks for total of 5
        if n_timestamps > 4:
            step = n_timestamps // 4
            for i in range(1, 4):
                idx = i * step
                marks[idx] = filtered_timestamps[idx].strftime("%Y-%m")
        elif n_timestamps > 2:
            # For small datasets, just show midpoint
            mid_idx = n_timestamps // 2
            marks[mid_idx] = filtered_timestamps[mid_idx].strftime("%Y-%m")
        
        # Set initial value to middle
        initial_value = n_timestamps // 2
        
        return 0, max(0, n_timestamps - 1), marks, initial_value
    
    # Animation controls (play/pause, rewind, forward)
    @app.callback(
        [
            Output("animation-interval", "disabled"),
            Output("animation-interval", "interval"),
            Output("time-pause", "children"),
        ],
        [
            Input("time-pause", "n_clicks"),
            Input("time-rewind", "n_clicks"),
            Input("time-forward", "n_clicks"),
            Input("animation-speed", "value"),
        ],
        State("animation-interval", "disabled"),
        prevent_initial_call=True,
    )
    def control_animation(
        pause_clicks,
        rewind_clicks,
        forward_clicks,
        speed,
        is_paused,
    ):
        """Control animation playback."""
        global _animation_playing, _current_timestamp_index
        
        ctx = callback_context
        if not ctx.triggered:
            raise PreventUpdate
        
        triggered_id = ctx.triggered[0]["prop_id"].split(".")[0]
        
        # Calculate interval based on speed (base 1000ms, divided by speed)
        base_interval = 1000
        interval = int(base_interval / speed) if speed > 0 else base_interval
        
        if triggered_id == "time-pause":
            # Toggle play/pause
            _animation_playing = not _animation_playing
            button_text = "⏸" if _animation_playing else "▶"
            return not _animation_playing, interval, button_text
        
        elif triggered_id == "time-rewind":
            # Move to previous timestamp (but don't auto-play)
            if _current_timestamp_index > 0:
                _current_timestamp_index -= 1
            return True, interval, "⏸"  # Keep paused
        
        elif triggered_id == "time-forward":
            # Move to next timestamp (but don't auto-play)
            if _current_timestamp_index < len(_available_timestamps) - 1:
                _current_timestamp_index += 1
            return True, interval, "⏸"  # Keep paused
        
        elif triggered_id == "animation-speed":
            # Update speed but maintain play/pause state
            return not _animation_playing, interval, "⏸" if _animation_playing else "▶"
        
        raise PreventUpdate
    
    # Auto-advance slider during animation
    @app.callback(
        Output("time-slider", "value", allow_duplicate=True),
        Input("animation-interval", "n_intervals"),
        State("time-slider", "value"),
        State("time-slider", "max"),
        prevent_initial_call=True,
    )
    def auto_advance_timestamp(n_intervals, current_value, max_value):
        """Auto-advance timestamp during animation."""
        global _current_timestamp_index, _animation_playing
        
        if not _animation_playing:
            raise PreventUpdate
        
        if current_value is None:
            current_value = 0
        
        # Advance to next timestamp
        if current_value < max_value:
            new_value = current_value + 1
            _current_timestamp_index = int(new_value)
            return new_value
        else:
            # Reached end, stop animation
            _animation_playing = False
            raise PreventUpdate
    
    # Callback to initialize UI controls when data is loaded
    @app.callback(
        [
            Output("date-range-picker", "min_date_allowed"),
            Output("date-range-picker", "max_date_allowed"),
            Output("time-slider", "max", allow_duplicate=True),
            Output("time-slider", "marks", allow_duplicate=True),
        ],
        Input("app-state", "data"),
        prevent_initial_call='initial_duplicate',  # Allow initial call with duplicates
    )
    def initialize_ui_controls(app_state):
        """Initialize date picker and slider when data loads."""
        if not _available_timestamps:
            # No data loaded yet - return defaults
            return "2010-04-01", "2016-12-30", 85, {}
        
        # Set min and max to the actual data range
        min_date = _available_timestamps[0].date()
        max_date = _available_timestamps[-1].date()
        
        # Set slider max and create initial marks (show only 5 marks to avoid overlap)
        n_timestamps = len(_available_timestamps)
        marks = {}
        
        # Always show first and last
        marks[0] = _available_timestamps[0].strftime('%Y-%m')
        if n_timestamps > 1:
            marks[n_timestamps - 1] = _available_timestamps[-1].strftime('%Y-%m')
        
        # Add 3 intermediate marks for total of 5
        if n_timestamps > 4:
            step = n_timestamps // 4
            for i in range(1, 4):
                idx = i * step
                marks[idx] = _available_timestamps[idx].strftime('%Y-%m')
        elif n_timestamps > 2:
            # For small datasets, just show midpoint
            mid_idx = n_timestamps // 2
            marks[mid_idx] = _available_timestamps[mid_idx].strftime('%Y-%m')
        
        return min_date, max_date, n_timestamps - 1, marks
    
    # Callback to populate app-state with node attributes for sector filter
    @app.callback(
        Output("app-state", "data"),
        Input("time-slider", "max"),  # Trigger after slider is initialized
        prevent_initial_call=True,
    )
    def populate_app_state(slider_max):
        """Populate app-state with node attributes for sector filtering."""
        if _node_attributes is None:
            return {}
        
        # Convert node_attributes DataFrame to dict for storage
        app_state = {
            "node_attributes": _node_attributes.to_dict(),
        }
        
        logger.debug(f"Populated app-state with {len(_node_attributes)} node attributes")
        return app_state
    
    # Callback for quick year jump buttons
    @app.callback(
        [
            Output("date-range-picker", "start_date", allow_duplicate=True),
            Output("date-range-picker", "end_date", allow_duplicate=True),
        ],
        [
            Input("jump-2010", "n_clicks"),
            Input("jump-2011", "n_clicks"),
            Input("jump-2012", "n_clicks"),
            Input("jump-2013", "n_clicks"),
            Input("jump-2014", "n_clicks"),
            Input("jump-2015", "n_clicks"),
            Input("jump-2016", "n_clicks"),
            Input("jump-all", "n_clicks"),
        ],
        prevent_initial_call=True,
    )
    def jump_to_year(n2010, n2011, n2012, n2013, n2014, n2015, n2016, n_all):
        """Jump to a specific year when quick jump button is clicked."""
        ctx = callback_context
        if not ctx.triggered or not _available_timestamps:
            raise PreventUpdate
        
        # Get which button was clicked
        button_id = ctx.triggered[0]["prop_id"].split(".")[0]
        
        # Define year ranges
        year_ranges = {
            "jump-2010": ("2010-01-01", "2010-12-31"),
            "jump-2011": ("2011-01-01", "2011-12-31"),
            "jump-2012": ("2012-01-01", "2012-12-31"),
            "jump-2013": ("2013-01-01", "2013-12-31"),
            "jump-2014": ("2014-01-01", "2014-12-31"),
            "jump-2015": ("2015-01-01", "2015-12-31"),
            "jump-2016": ("2016-01-01", "2016-12-31"),
            "jump-all": (
                _available_timestamps[0].strftime("%Y-%m-%d"),
                _available_timestamps[-1].strftime("%Y-%m-%d")
            ),
        }
        
        if button_id in year_ranges:
            start, end = year_ranges[button_id]
            logger.info(f"Quick jump to: {start} - {end}")
            return start, end
        
        raise PreventUpdate
    
    logger.info("Registered time control callbacks")


def get_current_timestamp() -> Optional[pd.Timestamp]:
    """Get current selected timestamp.
    
    Returns:
        Current timestamp or None
    """
    global _current_timestamp_index, _available_timestamps
    
    if not _available_timestamps or _current_timestamp_index >= len(_available_timestamps):
        return None
    
    return _available_timestamps[_current_timestamp_index]


def set_timestamps(timestamps: List[pd.Timestamp]) -> None:
    """Set available timestamps (called when data is loaded).
    
    Args:
        timestamps: List of available timestamps
    """
    global _available_timestamps
    _available_timestamps = sorted(timestamps)
    logger.info(f"Set {len(_available_timestamps)} available timestamps")

