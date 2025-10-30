"""Configuration management utilities.

This module provides functions to load and validate configuration settings
from YAML files with support for overrides and environment variables.
"""

from pathlib import Path
from typing import Any, Dict, Optional
import yaml
import os


class Config:
    """Configuration manager for the Stock Correlation Network Visualizer."""
    
    def __init__(self, config_path: Optional[Path] = None):
        """Initialize configuration from YAML file.
        
        Args:
            config_path: Path to configuration file. If None, uses default.yaml
        """
        if config_path is None:
            # Default to config/default.yaml relative to project root
            project_root = Path(__file__).parent.parent.parent
            config_path = project_root / "config" / "default.yaml"
        
        self.config_path = Path(config_path)
        self._config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file.
        
        Returns:
            Dictionary containing configuration settings
            
        Raises:
            FileNotFoundError: If configuration file doesn't exist
            yaml.YAMLError: If configuration file is invalid
        """
        if not self.config_path.exists():
            raise FileNotFoundError(
                f"Configuration file not found: {self.config_path}"
            )
        
        with open(self.config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Apply environment variable overrides
        config = self._apply_env_overrides(config)
        
        return config
    
    def _apply_env_overrides(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Apply environment variable overrides to configuration.
        
        Environment variables should be prefixed with SCNV_ (Stock Correlation
        Network Visualizer) and use double underscores for nested keys.
        
        Example:
            SCNV_APP__PORT=8080 overrides config['app']['port']
        
        Args:
            config: Configuration dictionary
            
        Returns:
            Updated configuration with environment overrides applied
        """
        prefix = "SCNV_"
        
        for key, value in os.environ.items():
            if not key.startswith(prefix):
                continue
            
            # Remove prefix and split by double underscore
            key_path = key[len(prefix):].lower().split("__")
            
            # Navigate to the nested key
            current = config
            for part in key_path[:-1]:
                if part not in current:
                    current[part] = {}
                current = current[part]
            
            # Set the value (attempt type conversion)
            try:
                # Try to parse as number or boolean
                if value.lower() in ('true', 'false'):
                    current[key_path[-1]] = value.lower() == 'true'
                elif value.replace('.', '', 1).isdigit():
                    current[key_path[-1]] = float(value) if '.' in value else int(value)
                else:
                    current[key_path[-1]] = value
            except (ValueError, AttributeError):
                current[key_path[-1]] = value
        
        return config
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """Get configuration value using dot notation.
        
        Args:
            key_path: Key path using dots (e.g., 'app.port')
            default: Default value if key not found
            
        Returns:
            Configuration value or default
            
        Example:
            >>> config = Config()
            >>> config.get('app.port')
            8050
            >>> config.get('app.nonexistent', 'default_value')
            'default_value'
        """
        keys = key_path.split('.')
        current = self._config
        
        for key in keys:
            if not isinstance(current, dict) or key not in current:
                return default
            current = current[key]
        
        return current
    
    def set(self, key_path: str, value: Any) -> None:
        """Set configuration value using dot notation.
        
        Args:
            key_path: Key path using dots (e.g., 'app.port')
            value: Value to set
        """
        keys = key_path.split('.')
        current = self._config
        
        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        
        current[keys[-1]] = value
    
    def to_dict(self) -> Dict[str, Any]:
        """Get entire configuration as dictionary.
        
        Returns:
            Configuration dictionary
        """
        return self._config.copy()
    
    def save(self, path: Optional[Path] = None) -> None:
        """Save configuration to YAML file.
        
        Args:
            path: Path to save configuration. If None, overwrites original.
        """
        if path is None:
            path = self.config_path
        
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, 'w') as f:
            yaml.dump(self._config, f, default_flow_style=False, sort_keys=False)


# Global configuration instance
_config: Optional[Config] = None


def get_config(config_path: Optional[Path] = None) -> Config:
    """Get global configuration instance (singleton pattern).
    
    Args:
        config_path: Path to configuration file (only used on first call)
        
    Returns:
        Configuration instance
    """
    global _config
    
    if _config is None:
        _config = Config(config_path)
    
    return _config


def reset_config() -> None:
    """Reset global configuration instance.
    
    Useful for testing or reloading configuration.
    """
    global _config
    _config = None

