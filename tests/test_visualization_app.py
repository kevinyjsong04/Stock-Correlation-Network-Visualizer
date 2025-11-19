"""Tests for Dash application framework.

This module tests the main Dash application initialization, layout creation,
and callback registration functionality.
"""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

import dash
from dash import html, dcc, Input, Output, State
import dash_bootstrap_components as dbc

from src.visualization.app import create_app, run_server
from src.visualization.layouts import (
    create_main_layout,
    create_header,
    create_control_panel,
    create_network_view,
    create_info_panel,
    create_footer,
)
from src.visualization.callbacks import (
    register_callback,
    validate_callback_inputs,
    format_error_output,
    get_callback_context,
    get_callback_registry,
    clear_callback_registry,
    register_all_callbacks,
)
from src.utils.config import Config, reset_config


class TestAppCreation:
    """Test Dash application creation."""
    
    def test_create_app_with_default_config(self):
        """Test creating app with default configuration."""
        app = create_app()
        
        assert isinstance(app, dash.Dash)
        assert app.title == "Stock Correlation Network Visualizer"
        assert app.layout is not None
    
    def test_create_app_with_custom_config(self, tmp_path):
        """Test creating app with custom configuration file."""
        # Create temporary config file
        config_file = tmp_path / "test_config.yaml"
        config_file.write_text("""
app:
  title: "Test App"
  theme: "dark"
  log_level: "DEBUG"
""")
        
        app = create_app(config_path=config_file)
        
        assert isinstance(app, dash.Dash)
        assert app.title == "Test App"
        assert app.app_config is not None
    
    def test_create_app_with_custom_stylesheets(self):
        """Test creating app with custom external stylesheets."""
        custom_stylesheets = [dbc.themes.DARKLY]
        app = create_app(external_stylesheets=custom_stylesheets)
        
        assert isinstance(app, dash.Dash)
        assert app.app_config is not None
    
    def test_app_has_config_attribute(self):
        """Test that app has app_config attribute accessible."""
        app = create_app()
        
        assert hasattr(app, 'app_config')
        assert isinstance(app.app_config, Config)
    
    def test_app_layout_is_not_none(self):
        """Test that app layout is created."""
        app = create_app()
        
        assert app.layout is not None
        assert isinstance(app.layout, html.Div)


class TestLayouts:
    """Test layout component creation."""
    
    def test_create_main_layout(self):
        """Test creating main layout."""
        config = Config()
        layout = create_main_layout(config)
        
        assert isinstance(layout, html.Div)
        assert layout.id == "main-container"
    
    def test_create_header(self):
        """Test creating header component."""
        config = Config()
        header = create_header(config)
        
        assert isinstance(header, dbc.Navbar)
        assert header.color == "primary"
        assert header.dark is True
    
    def test_create_control_panel(self):
        """Test creating control panel."""
        config = Config()
        panel = create_control_panel(config)
        
        assert isinstance(panel, html.Div)
        assert panel.id == "control-panel"
    
    def test_create_network_view(self):
        """Test creating network view."""
        config = Config()
        view = create_network_view(config)
        
        assert isinstance(view, html.Div)
        assert view.id == "network-view"
    
    def test_create_info_panel(self):
        """Test creating info panel."""
        config = Config()
        panel = create_info_panel(config)
        
        assert isinstance(panel, html.Div)
        assert panel.id == "info-panel"
    
    def test_create_footer(self):
        """Test creating footer."""
        footer = create_footer()
        
        assert isinstance(footer, html.Footer)
    
    def test_main_layout_contains_all_sections(self):
        """Test that main layout contains all required sections."""
        config = Config()
        layout = create_main_layout(config)
        
        # Check that layout has children
        assert hasattr(layout, 'children')
        assert layout.children is not None
        
        # Check for hidden stores (app state)
        children_ids = []
        if isinstance(layout.children, list):
            for child in layout.children:
                if hasattr(child, 'id'):
                    children_ids.append(child.id)
        
        # Should have stores for state management
        assert "app-state" in str(layout) or any(
            hasattr(c, 'id') and c.id == "app-state" 
            for c in (layout.children if isinstance(layout.children, list) else [])
        )


class TestCallbacks:
    """Test callback registration and utilities."""
    
    def test_register_callback_decorator(self):
        """Test callback registration decorator."""
        clear_callback_registry()
        
        @register_callback(
            Output('output-div', 'children'),
            [Input('input-slider', 'value')],
            callback_id='test_callback'
        )
        def test_callback(value):
            return f"Value: {value}"
        
        registry = get_callback_registry()
        assert 'test_callback' in registry
        assert registry['test_callback']['function'] == 'test_callback'
    
    def test_register_callback_with_state(self):
        """Test callback registration with state."""
        clear_callback_registry()
        
        @register_callback(
            Output('output-div', 'children'),
            [Input('input-slider', 'value')],
            states=[State('store', 'data')],
            callback_id='test_callback_with_state'
        )
        def test_callback(value, state_data):
            return f"Value: {value}, State: {state_data}"
        
        registry = get_callback_registry()
        assert 'test_callback_with_state' in registry
        assert len(registry['test_callback_with_state']['states']) > 0
    
    def test_validate_callback_inputs_correct_count(self):
        """Test input validation with correct argument count."""
        def test_func(input1, input2, state1):
            return input1 + input2 + state1
        
        inputs = [Input('in1', 'value'), Input('in2', 'value')]
        states = [State('st1', 'data')]
        
        args = (1, 2, 3)
        validated = validate_callback_inputs(test_func, args, inputs, states)
        
        assert validated == args
    
    def test_validate_callback_inputs_incorrect_count(self):
        """Test input validation raises error with incorrect count."""
        def test_func(input1, input2):
            return input1 + input2
        
        inputs = [Input('in1', 'value'), Input('in2', 'value')]
        states = []
        
        args = (1,)  # Only one argument, but two expected
        
        with pytest.raises(ValueError, match="expected 2 arguments"):
            validate_callback_inputs(test_func, args, inputs, states)
    
    def test_format_error_output_single(self):
        """Test error formatting for single output."""
        output = Output('div', 'children')
        error_msg = "Test error"
        
        result = format_error_output(output, error_msg)
        assert "Error:" in result
        assert "Test error" in result
    
    def test_format_error_output_multiple(self):
        """Test error formatting for multiple outputs."""
        outputs = [
            Output('div1', 'children'),
            Output('div2', 'children'),
        ]
        error_msg = "Test error"
        
        result = format_error_output(outputs, error_msg)
        assert isinstance(result, list)
        assert len(result) == 2
        assert all("Error:" in str(r) for r in result)
    
    def test_get_callback_context_no_trigger(self):
        """Test getting callback context when nothing triggered."""
        ctx = get_callback_context()
        
        assert ctx['triggered'] is False
        assert ctx['triggered_id'] is None
    
    def test_clear_callback_registry(self):
        """Test clearing callback registry."""
        # Add something to registry
        clear_callback_registry()
        registry = get_callback_registry()
        assert len(registry) == 0
        
        # Register a callback
        @register_callback(
            Output('div', 'children'),
            [Input('in', 'value')],
            callback_id='temp_callback'
        )
        def temp_callback(value):
            return value
        
        registry = get_callback_registry()
        assert len(registry) > 0
        
        # Clear it
        clear_callback_registry()
        registry = get_callback_registry()
        assert len(registry) == 0
    
    def test_register_all_callbacks(self):
        """Test registering all callbacks."""
        app = create_app()
        
        # Should not raise an error
        register_all_callbacks(app)
        
        # Registry should exist (even if empty for now)
        registry = get_callback_registry()
        assert isinstance(registry, dict)


class TestServer:
    """Test server functionality."""
    
    @patch('src.visualization.app.create_app')
    def test_run_server_defaults(self, mock_create_app):
        """Test running server with default parameters."""
        mock_app = MagicMock()
        mock_create_app.return_value = mock_app
        
        run_server()
        
        mock_create_app.assert_called_once()
        mock_app.run.assert_called_once_with(
            host="127.0.0.1",
            port=8050,
            debug=True
        )
    
    @patch('src.visualization.app.create_app')
    def test_run_server_custom_params(self, mock_create_app):
        """Test running server with custom parameters."""
        mock_app = MagicMock()
        mock_create_app.return_value = mock_app
        
        run_server(host="0.0.0.0", port=8080, debug=False)
        
        mock_app.run.assert_called_once_with(
            host="0.0.0.0",
            port=8080,
            debug=False
        )
    
    @patch('src.visualization.app.create_app')
    def test_run_server_with_config(self, mock_create_app, tmp_path):
        """Test running server with config file."""
        config_file = tmp_path / "test_config.yaml"
        config_file.write_text("""
app:
  host: "0.0.0.0"
  port: 9000
  debug: false
""")
        
        mock_app = MagicMock()
        mock_create_app.return_value = mock_app
        
        run_server(config_path=config_file)
        
        mock_app.run.assert_called_once_with(
            host="0.0.0.0",
            port=9000,
            debug=False
        )


class TestIntegration:
    """Integration tests for app framework."""
    
    def test_app_creation_and_layout(self):
        """Test that app can be created and layout is valid."""
        app = create_app()
        
        assert app is not None
        assert app.layout is not None
        
        # Try to access layout properties
        assert hasattr(app.layout, 'children')
    
    def test_config_integration(self):
        """Test that config is properly integrated."""
        config = Config()
        app = create_app()
        
        # App should have app_config
        assert hasattr(app, 'app_config')
        
        # Config should be accessible
        title = app.app_config.get('app.title')
        assert title is not None
    
    def test_layout_uses_config(self):
        """Test that layouts use configuration values."""
        config = Config()
        
        # Test header uses config title
        header = create_header(config)
        assert header is not None
        
        # Test control panel uses config defaults
        panel = create_control_panel(config)
        assert panel is not None


@pytest.fixture(autouse=True)
def reset_config_between_tests():
    """Reset config between tests."""
    yield
    reset_config()
    clear_callback_registry()

