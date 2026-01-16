import json
import os
from typing import Dict, Any, Optional

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")

def load_config() -> Dict[str, Any]:
    """Load configuration from config.json."""
    if not os.path.exists(CONFIG_PATH):
        return {}
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def save_config(config: Dict[str, Any]) -> None:
    """Save configuration to config.json."""
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"Error saving config: {e}")

def get_config_value(key: str, default: Any = None) -> Any:
    """Get a value from the config."""
    config = load_config()
    return config.get(key, default)

def update_config_value(key: str, value: Any) -> None:
    """Update a specific key in the config."""
    config = load_config()
    config[key] = value
    save_config(config)

def update_nested_config(key: str, subkey: str, value: Any) -> None:
    """Update a nested dictionary in the config (e.g., api_keys['zhipu'])."""
    config = load_config()
    if key not in config or not isinstance(config[key], dict):
        config[key] = {}
    config[key][subkey] = value
    save_config(config)
