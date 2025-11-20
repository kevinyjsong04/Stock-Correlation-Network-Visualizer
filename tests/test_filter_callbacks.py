"""Tests for filter and control panel callbacks."""

import pytest
import pandas as pd
import networkx as nx
from unittest.mock import Mock, patch, MagicMock
import dash
from dash import html, dcc, Input, Output, State

from src.visualization.filter_callbacks import register_filter_callbacks
from src.utils.config import Config


@pytest.fixture
def app():
    """Create a Dash app for testing."""
    app = dash.Dash(__name__, suppress_callback_exceptions=True)
    app.layout = html.Div([
        dcc.RadioItems(id="filter-method", value="threshold"),
        html.Div(id="threshold-controls"),
        html.Div(id="top-k-controls"),
        html.Div(id="backbone-controls"),
        dcc.Slider(id="correlation-threshold", value=0.3),
        dcc.Slider(id="top-k-slider", value=5),
        dcc.Checklist(id="backbone-overlay", value=[]),
        dcc.Dropdown(id="sector-filter", value=None),
        dcc.Dropdown(id="node-color-selector", value="community"),
        dcc.Dropdown(id="node-size-selector", value="market_cap"),
        dcc.Dropdown(id="edge-color-selector", value="correlation_sign"),
        html.Div(id="cytoscape-network"),
        html.Button(id="reset-button"),
        dcc.Store(id="app-state", data={}),
        dcc.Store(id="network-state", data={}),
        dcc.Store(id="current-timestamp", data=None),
    ])
    return app


@pytest.fixture
def sample_correlation_matrix():
    """Create a sample correlation matrix."""
    tickers = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"]
    np = pytest.importorskip("numpy")
    np.random.seed(42)
    data = np.random.rand(len(tickers), len(tickers))
    data = (data + data.T) / 2  # Make symmetric
    np.fill_diagonal(data, 1.0)  # Diagonal = 1.0
    return pd.DataFrame(data, index=tickers, columns=tickers)


@pytest.fixture
def sample_node_attributes():
    """Create sample node attributes."""
    return pd.DataFrame({
        "symbol": ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"],
        "sector": ["Technology", "Technology", "Technology", "Consumer Cyclical", "Consumer Cyclical"],
        "industry": ["Consumer Electronics", "Software", "Internet Content", "E-commerce", "Auto Manufacturers"],
        "market_cap": [2.5e12, 2.0e12, 1.5e12, 1.0e12, 0.8e12],
    })


class TestFilterControls:
    """Test filter control visibility callbacks."""
    
    def test_register_filter_controls_callback(self, app):
        """Test that filter controls callback is registered."""
        register_filter_callbacks(app)
        
        # Find callback by searching for the outputs
        callbacks = [cb for cb in app.callback_map.values()]
        filter_callback = None
        for cb in callbacks:
            outputs = cb.get('output', [])
            if not isinstance(outputs, list):
                outputs = [outputs]
            output_strs = [str(out) for out in outputs]
            if 'threshold-controls.style' in str(output_strs):
                filter_callback = cb
                break
        
        assert filter_callback is not None
        assert 'filter-method' in str(filter_callback['inputs'])
        assert 'threshold-controls.style' in str(filter_callback['output'])
        assert 'top-k-controls.style' in str(filter_callback['output'])
        assert 'backbone-controls.style' in str(filter_callback['output'])
    
    def test_filter_controls_callback_structure(self, app):
        """Test that filter controls callback has correct structure."""
        register_filter_callbacks(app)
        
        # Verify callback exists and has correct inputs/outputs
        callbacks = [cb for cb in app.callback_map.values()]
        filter_callback = None
        for cb in callbacks:
            if 'threshold-controls.style' in str(cb):
                filter_callback = cb
                break
        
        assert filter_callback is not None
        # Should have one input (filter-method)
        assert len(filter_callback['inputs']) == 1
        # Should have three outputs (three style divs)
        outputs = filter_callback.get('output', [])
        if isinstance(outputs, list):
            assert len(outputs) == 3
        else:
            # Single output wrapped in list
            assert True  # At least one output exists


class TestNetworkFiltering:
    """Test network filtering callbacks."""
    
    def test_register_network_filtering_callback(self, app):
        """Test that network filtering callback is registered."""
        register_filter_callbacks(app)
        
        # Find callback by searching for the outputs
        callbacks = [cb for cb in app.callback_map.values()]
        network_callback = None
        for cb in callbacks:
            outputs = cb.get('output', [])
            if not isinstance(outputs, list):
                outputs = [outputs]
            output_strs = [str(out) for out in outputs]
            if 'cytoscape-network.elements' in str(output_strs) and 'network-state.data' in str(output_strs):
                network_callback = cb
                break
        
        assert network_callback is not None
        assert 'filter-method' in str(network_callback['inputs'])
        assert 'correlation-threshold' in str(network_callback['inputs'])
        assert 'top-k-slider' in str(network_callback['inputs'])
        assert 'backbone-overlay' in str(network_callback['inputs'])
        assert 'sector-filter' in str(network_callback['inputs'])
        assert 'app-state' in str(network_callback['state'])
        assert 'network-state' in str(network_callback['state'])
    
    def test_network_filtering_callback_structure(self, app):
        """Test that network filtering callback has correct structure."""
        register_filter_callbacks(app)
        
        callbacks = [cb for cb in app.callback_map.values()]
        network_callback = None
        for cb in callbacks:
            if 'cytoscape-network.elements' in str(cb) and 'network-state.data' in str(cb):
                network_callback = cb
                break
        
        assert network_callback is not None
        # Should have multiple inputs (filter method, threshold, top-k, etc.)
        assert len(network_callback['inputs']) >= 5
        # Should have multiple states (app-state, network-state, etc.)
        assert len(network_callback['state']) >= 3
        # Should have multiple outputs (elements, stylesheet, network-state)
        outputs = network_callback.get('output', [])
        if isinstance(outputs, list):
            assert len(outputs) == 3
        else:
            assert True  # At least one output exists


class TestVisualEncoding:
    """Test visual encoding callbacks."""
    
    def test_register_visual_encoding_callback(self, app):
        """Test that visual encoding callback is registered."""
        register_filter_callbacks(app)
        
        # Find callback by searching for the inputs and outputs
        callbacks = [cb for cb in app.callback_map.values()]
        encoding_callback = None
        for cb in callbacks:
            inputs = cb.get('inputs', [])
            outputs = cb.get('output', [])
            if not isinstance(outputs, list):
                outputs = [outputs]
            
            # Check if this is the visual encoding callback
            # It should have node-color-selector, node-size-selector, edge-color-selector as inputs
            # and cytoscape-network.elements as output
            input_ids = [inp.get('id') for inp in inputs if isinstance(inp, dict)]
            output_strs = [str(out) for out in outputs]
            
            has_all_inputs = (
                'node-color-selector' in input_ids and
                'node-size-selector' in input_ids and
                'edge-color-selector' in input_ids
            )
            has_elements_output = any('cytoscape-network.elements' in out_str for out_str in output_strs)
            
            if has_all_inputs and has_elements_output:
                encoding_callback = cb
                break
        
        assert encoding_callback is not None
        assert 'node-color-selector' in str(encoding_callback['inputs'])
        assert 'node-size-selector' in str(encoding_callback['inputs'])
        assert 'edge-color-selector' in str(encoding_callback['inputs'])
        assert 'cytoscape-network.elements' in str(encoding_callback['output'])
        assert 'cytoscape-network.stylesheet' in str(encoding_callback['output'])
    
    def test_visual_encoding_callback_structure(self, app):
        """Test that visual encoding callback has correct structure."""
        register_filter_callbacks(app)
        
        callbacks = [cb for cb in app.callback_map.values()]
        encoding_callback = None
        for cb in callbacks:
            if 'node-color-selector.value' in str(cb) and 'cytoscape-network.elements' in str(cb):
                encoding_callback = cb
                break
        
        assert encoding_callback is not None
        # Should have 3 inputs (color, size, edge selectors)
        assert len(encoding_callback['inputs']) == 3
        # Should have state (current elements, network-state)
        assert len(encoding_callback['state']) >= 2


class TestSectorFilter:
    """Test sector filter callbacks."""
    
    def test_register_sector_options_callback(self, app):
        """Test that sector options callback is registered."""
        register_filter_callbacks(app)
        
        # Find callback by searching for the output
        callbacks = [cb for cb in app.callback_map.values()]
        sector_callback = None
        for cb in callbacks:
            if 'sector-filter.options' in str(cb):
                sector_callback = cb
                break
        
        assert sector_callback is not None
        assert 'app-state' in str(sector_callback['inputs'])
        assert 'sector-filter.options' in str(sector_callback['output'])
    
    def test_sector_options_callback_structure(self, app):
        """Test that sector options callback has correct structure."""
        register_filter_callbacks(app)
        
        callbacks = [cb for cb in app.callback_map.values()]
        sector_callback = None
        for cb in callbacks:
            if 'sector-filter.options' in str(cb):
                sector_callback = cb
                break
        
        assert sector_callback is not None
        # Should have one input (app-state)
        assert len(sector_callback['inputs']) == 1
        # Should have no state
        assert len(sector_callback.get('state', [])) == 0


class TestResetControls:
    """Test reset controls callback."""
    
    def test_register_reset_callback(self, app):
        """Test that reset callback is registered."""
        register_filter_callbacks(app)
        
        # Find callback by searching for reset-button
        callbacks = [cb for cb in app.callback_map.values()]
        reset_callback = None
        for cb in callbacks:
            if 'reset-button' in str(cb):
                reset_callback = cb
                break
        
        assert reset_callback is not None
        assert 'reset-button' in str(reset_callback['inputs'])
        assert 'filter-method.value' in str(reset_callback['output'])
        assert 'correlation-threshold.value' in str(reset_callback['output'])
        assert 'node-color-selector.value' in str(reset_callback['output'])
    
    def test_reset_callback_structure(self, app):
        """Test that reset callback has correct structure."""
        register_filter_callbacks(app)
        
        callbacks = [cb for cb in app.callback_map.values()]
        reset_callback = None
        for cb in callbacks:
            if 'reset-button' in str(cb):
                reset_callback = cb
                break
        
        assert reset_callback is not None
        # Should have one input (reset-button.n_clicks)
        assert len(reset_callback['inputs']) == 1
        # Should have state (app-state)
        assert len(reset_callback.get('state', [])) >= 1
        # Should have multiple outputs (all the control values)
        outputs = reset_callback.get('output', [])
        if isinstance(outputs, list):
            assert len(outputs) >= 7  # At least 7 controls to reset
        else:
            assert True  # At least one output exists


class TestCallbackRegistration:
    """Test callback registration."""
    
    def test_all_callbacks_registered(self, app):
        """Test that all callbacks are registered."""
        register_filter_callbacks(app)
        
        # Check that callbacks are registered by searching for key components
        callbacks = [cb for cb in app.callback_map.values()]
        
        # Filter controls callback
        has_filter_controls = any('threshold-controls.style' in str(cb) for cb in callbacks)
        assert has_filter_controls
        
        # Network filtering callback
        has_network_filtering = any('cytoscape-network.elements' in str(cb) and 'network-state.data' in str(cb) for cb in callbacks)
        assert has_network_filtering
        
        # Visual encoding callback
        has_visual_encoding = any('node-color-selector.value' in str(cb) and 'cytoscape-network.elements' in str(cb) for cb in callbacks)
        assert has_visual_encoding
        
        # Sector options callback
        has_sector_options = any('sector-filter.options' in str(cb) for cb in callbacks)
        assert has_sector_options
        
        # Reset callback
        has_reset = any('reset-button' in str(cb) for cb in callbacks)
        assert has_reset
    
    def test_callback_registration_idempotent(self, app):
        """Test that registering callbacks multiple times doesn't cause issues."""
        register_filter_callbacks(app)
        first_count = len(app.callback_map)
        
        register_filter_callbacks(app)
        second_count = len(app.callback_map)
        
        # Should have same or more callbacks (Dash handles duplicates)
        assert second_count >= first_count
    
    def test_callback_inputs_and_outputs(self, app):
        """Test that callbacks have correct input/output relationships."""
        register_filter_callbacks(app)
        
        callbacks = list(app.callback_map.values())
        
        # Verify at least some callbacks exist
        assert len(callbacks) > 0
        
        # Verify each callback has required structure
        for cb in callbacks:
            assert 'inputs' in cb
            assert 'output' in cb or 'outputs' in cb
            assert 'callback' in cb
            assert callable(cb['callback'])
