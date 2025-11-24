"""Callback functions for the Dash application.

This module provides callback registration, input validation helpers,
state management utilities, and error handling decorators.
"""

from typing import Any, Callable, Dict, List, Optional, Tuple
from functools import wraps
import traceback

from dash import Input, Output, State, callback_context, no_update
from dash.exceptions import PreventUpdate

from src.utils.logger import get_logger


logger = get_logger(name="visualization.callbacks")


# Callback registry for tracking registered callbacks
_callback_registry: Dict[str, Dict[str, Any]] = {}


def register_callback(
    output: Any,
    inputs: List[Any],
    states: Optional[List[Any]] = None,
    prevent_initial_call: bool = False,
    callback_id: Optional[str] = None,
) -> Callable:
    """Decorator to register a callback with validation and error handling.
    
    Args:
        output: Output component(s) - can be single Output or list
        inputs: List of Input components
        states: Optional list of State components
        prevent_initial_call: Whether to prevent callback on initial page load
        callback_id: Optional identifier for tracking
        
    Returns:
        Decorated callback function
        
    Example:
        >>> @register_callback(
        ...     Output('output-div', 'children'),
        ...     [Input('input-slider', 'value')],
        ...     callback_id='update_output'
        ... )
        ... def update_output(value):
        ...     return f"Value: {value}"
    """
    def decorator(func: Callable) -> Callable:
        # Generate callback ID if not provided
        # Capture the callback_id from outer scope to avoid UnboundLocalError
        final_callback_id = callback_id if callback_id is not None else f"{func.__module__}.{func.__name__}"
        
        # Register callback metadata
        _callback_registry[final_callback_id] = {
            "function": func.__name__,
            "output": str(output),
            "inputs": [str(inp) for inp in inputs],
            "states": [str(st) for st in (states or [])],
        }
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                # Validate inputs
                validated_args = validate_callback_inputs(
                    func, args, inputs, states or []
                )
                
                # Call the original function
                result = func(*validated_args)
                
                logger.debug(f"Callback {final_callback_id} executed successfully")
                return result
                
            except PreventUpdate:
                # Re-raise PreventUpdate to stop callback execution
                raise
                
            except Exception as e:
                # Log error and return error message
                error_msg = f"Error in callback {final_callback_id}: {str(e)}"
                logger.error(error_msg)
                logger.debug(traceback.format_exc())
                
                # Return error message in appropriate format
                return format_error_output(output, error_msg)
        
        # Register with Dash
        from dash import callback
        
        callback_kwargs = {
            "output": output,
            "inputs": inputs,
            "prevent_initial_call": prevent_initial_call,
        }
        if states:
            callback_kwargs["state"] = states
        
        callback(**callback_kwargs)(wrapper)
        
        return wrapper
    
    return decorator


def validate_callback_inputs(
    func: Callable,
    args: Tuple,
    inputs: List[Any],
    states: List[Any],
) -> Tuple:
    """Validate callback inputs before execution.
    
    Args:
        func: Callback function
        args: Arguments passed to callback
        inputs: List of Input components
        states: List of State components
        
    Returns:
        Validated arguments tuple
        
    Raises:
        ValueError: If argument count doesn't match expected inputs
    """
    expected_count = len(inputs) + len(states)
    actual_count = len(args)
    
    if actual_count != expected_count:
        raise ValueError(
            f"Callback {func.__name__} expected {expected_count} arguments, "
            f"got {actual_count}"
        )
    
    return args


def format_error_output(output: Any, error_msg: str) -> Any:
    """Format error message for output component.
    
    Args:
        output: Output component
        error_msg: Error message string
        
    Returns:
        Formatted error output (string, dict, or list depending on output type)
    """
    # Handle single output
    if isinstance(output, Output):
        return f"Error: {error_msg}"
    
    # Handle multiple outputs
    if isinstance(output, list):
        return [f"Error: {error_msg}" for _ in output]
    
    return error_msg


def get_callback_context() -> Dict[str, Any]:
    """Get current callback context information.
    
    Returns:
        Dictionary with callback context information
        
    Note:
        This function can only be called from within a Dash callback context.
        If called outside a callback, returns default values indicating no trigger.
    """
    try:
        ctx = callback_context
        
        if not ctx.triggered:
            return {
                "triggered": False,
                "triggered_id": None,
                "triggered_prop_id": None,
                "triggered_value": None,
            }
        
        triggered = ctx.triggered[0]
        
        return {
            "triggered": True,
            "triggered_id": triggered["prop_id"].split(".")[0],
            "triggered_prop_id": triggered["prop_id"],
            "triggered_value": triggered["value"],
        }
    except Exception:
        # Called outside callback context - return default values
        return {
            "triggered": False,
            "triggered_id": None,
            "triggered_prop_id": None,
            "triggered_value": None,
        }


def debounce_callback(
    delay_ms: int = 500,
) -> Callable:
    """Decorator to debounce callback execution.
    
    Args:
        delay_ms: Delay in milliseconds
        
    Returns:
        Decorated callback function
        
    Note:
        This is a placeholder for future implementation. Actual debouncing
        should be handled at the component level (e.g., dcc.Interval) or
        using clientside callbacks.
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # For now, just call the function
            # In production, implement actual debouncing logic
            return func(*args, **kwargs)
        return wrapper
    return decorator


def throttle_callback(
    delay_ms: int = 100,
) -> Callable:
    """Decorator to throttle callback execution.
    
    Args:
        delay_ms: Minimum delay between executions in milliseconds
        
    Returns:
        Decorated callback function
        
    Note:
        This is a placeholder for future implementation. Actual throttling
        should be handled at the component level or using clientside callbacks.
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # For now, just call the function
            # In production, implement actual throttling logic
            return func(*args, **kwargs)
        return wrapper
    return decorator


def register_all_callbacks(app) -> None:
    """Register all callbacks for the application.
    
    This function should be called after creating the app to register
    all callback functions. Individual callback modules should import
    this and register their callbacks here.
    
    Args:
        app: Dash application instance
        
    Note:
        Actual callbacks are registered in separate modules and imported here.
    """
    logger.info("Registering application callbacks...")
    
    # Register network interaction callbacks
    from src.visualization.network_callbacks import register_network_callbacks
    register_network_callbacks(app)
    
    # Register time control callbacks
    from src.visualization.time_callbacks import register_time_callbacks
    register_time_callbacks(app)
    
    # Register comparison panel callbacks
    from src.visualization.comparison_callbacks import register_comparison_callbacks
    register_comparison_callbacks(app)
    
    # Register filter and control panel callbacks
    from src.visualization.filter_callbacks import register_filter_callbacks
    register_filter_callbacks(app)
    
    # Register legend panel callbacks
    from src.visualization.legend_callbacks import register_legend_callbacks
    register_legend_callbacks(app)
    
    # Register help modal callbacks
    from src.visualization.help_callbacks import register_help_callbacks
    register_help_callbacks(app)
    
    logger.info(f"Registered {len(_callback_registry)} callbacks")


def get_callback_registry() -> Dict[str, Dict[str, Any]]:
    """Get the callback registry.
    
    Returns:
        Dictionary mapping callback IDs to their metadata
    """
    return _callback_registry.copy()


def clear_callback_registry() -> None:
    """Clear the callback registry.
    
    Useful for testing or resetting state.
    """
    _callback_registry.clear()

