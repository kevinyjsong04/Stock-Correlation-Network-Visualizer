
from pathlib import Path
from typing import Any, Dict, Optional
import yaml
import os

class Config:

    def __init__(self, config_path: Optional[Path] = None):
        if config_path is None:

            project_root = Path(__file__).parent.parent.parent
            config_path = project_root / "config" / "default.yaml"

        self.config_path = Path(config_path)
        self._config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        if not self.config_path.exists():
            raise FileNotFoundError(
                f"Configuration file not found: {self.config_path}"
            )

        with open(self.config_path, 'r') as f:
            config = yaml.safe_load(f)


        config = self._apply_env_overrides(config)

        return config

    def _apply_env_overrides(self, config: Dict[str, Any]) -> Dict[str, Any]:
        prefix = "SCNV_"

        for key, value in os.environ.items():
            if not key.startswith(prefix):
                continue


            key_path = key[len(prefix):].lower().split("__")


            current = config
            for part in key_path[:-1]:
                if part not in current:
                    current[part] = {}
                current = current[part]


            try:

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
        keys = key_path.split('.')
        current = self._config

        for key in keys:
            if not isinstance(current, dict) or key not in current:
                return default
            current = current[key]

        return current

    def set(self, key_path: str, value: Any) -> None:
        keys = key_path.split('.')
        current = self._config

        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]

        current[keys[-1]] = value

    def to_dict(self) -> Dict[str, Any]:
        return self._config.copy()

    def save(self, path: Optional[Path] = None) -> None:
        if path is None:
            path = self.config_path

        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, 'w') as f:
            yaml.dump(self._config, f, default_flow_style=False, sort_keys=False)


_config: Optional[Config] = None

def get_config(config_path: Optional[Path] = None) -> Config:
    global _config

    if _config is None:
        _config = Config(config_path)

    return _config

def reset_config() -> None:
    global _config
    _config = None