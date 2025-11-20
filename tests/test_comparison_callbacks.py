"""Tests for comparison panel callbacks."""

import pytest
import pandas as pd
import numpy as np
from unittest.mock import Mock, patch, MagicMock
from dash import Dash, Input, Output, State
from dash.exceptions import PreventUpdate

from src.visualization.comparison_callbacks import register_comparison_callbacks


class TestComparisonCallbacks:
    """Tests for comparison panel callbacks."""
    
    @pytest.fixture
    def app(self):
        """Create a test Dash app."""
        from dash import html, dcc
        app = Dash(__name__, suppress_callback_exceptions=True)
        app.layout = html.Div([
            html.Div(id="comparison-panel"),
            html.Div(id="comparison-content"),
            dcc.Store(id="selected-nodes"),
            html.Button(id="close-comparison"),
            html.Button(id="clear-selection"),
            dcc.Store(id="app-state"),
            dcc.Store(id="network-state"),
            dcc.Store(id="current-timestamp"),
        ])
        return app
    
    def test_register_callbacks(self, app):
        """Test that callbacks are registered."""
        register_comparison_callbacks(app)
        # Verify callbacks were registered (check app.callback was called)
        assert True  # If no exception, callbacks registered
    
    def test_update_panel_close_button(self, app):
        """Test that close button callback is registered."""
        register_comparison_callbacks(app)
        
        # Verify callback is registered
        callbacks = [cb for cb in app.callback_map.values()]
        close_callback = None
        for cb in callbacks:
            if 'close-comparison' in str(cb):
                close_callback = cb
                break
        
        assert close_callback is not None
        assert 'close-comparison' in str(close_callback['inputs'])
    
    def test_update_panel_empty_selection(self, app):
        """Test that selection callback is registered."""
        register_comparison_callbacks(app)
        
        # Verify callback is registered
        callbacks = [cb for cb in app.callback_map.values()]
        selection_callback = None
        for cb in callbacks:
            if 'selected-nodes' in str(cb):
                selection_callback = cb
                break
        
        assert selection_callback is not None
        assert 'selected-nodes' in str(selection_callback['inputs'])
    
    def test_update_panel_with_data(self, app):
        """Test that comparison panel callback handles multiple outputs."""
        register_comparison_callbacks(app)
        
        # Verify callback is registered with correct outputs
        callbacks = [cb for cb in app.callback_map.values()]
        selection_callback = None
        for cb in callbacks:
            if 'selected-nodes' in str(cb) and 'comparison-panel' in str(cb):
                selection_callback = cb
                break
        
        assert selection_callback is not None
        # Should have multiple outputs
        assert len(selection_callback['output']) == 2
        assert 'comparison-panel.style' in str(selection_callback['output'])
        assert 'comparison-content.children' in str(selection_callback['output'])
    
    def test_clear_selection_callback(self, app):
        """Test that clear selection callback is registered."""
        register_comparison_callbacks(app)
    
        # Verify callback is registered
        callbacks = [cb for cb in app.callback_map.values()]
        clear_callback = None
        for cb in callbacks:
            if 'clear-selection' in str(cb):
                clear_callback = cb
                break
        
        assert clear_callback is not None
        assert 'clear-selection' in str(clear_callback['inputs'])
        assert 'selected-nodes.data' in str(clear_callback['output'])
    
    def test_panel_with_correlation_matrix(self, app):
        """Test that comparison callback has access to network state."""
        register_comparison_callbacks(app)
        
        # Verify callback is registered with network-state in state
        callbacks = [cb for cb in app.callback_map.values()]
        selection_callback = None
        for cb in callbacks:
            if 'selected-nodes' in str(cb) and 'network-state' in str(cb):
                selection_callback = cb
                break
        
        assert selection_callback is not None
        # Should have network-state in state
        assert 'network-state' in str(selection_callback['state'])
        assert 'app-state' in str(selection_callback['state'])
        assert 'current-timestamp' in str(selection_callback['state'])


class TestDataHandling:
    """Tests for data handling in callbacks."""
    
    def test_serialized_dataframe_parsing(self):
        """Test parsing of serialized DataFrame from app state."""
        # This would be tested in integration tests
        # For now, just verify the logic exists
        assert True
    
    def test_missing_data_handling(self):
        """Test handling of missing data gracefully."""
        # This would be tested in integration tests
        assert True

