"""Hotkey configuration — persistence and defaults."""

import json
import os

_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "..", "hotkeys.json")
_CONFIG_PATH = os.path.normpath(_CONFIG_PATH)

# Keys the user can choose from
AVAILABLE_KEYS = {
    "ctrl":      "Control",
    "shift":     "Shift",
    "alt":       "Alt",
    "caps_lock": "Caps Lock",
    "tab":       "Tab",
}

DEFAULTS = {
    "mode":           "double_tap",   # "double_tap" | "hold"
    "double_tap_key": "ctrl",
    "hold_key1":      "ctrl",
    "hold_key2":      "shift",
}


def load() -> dict:
    """Load config from disk; fill missing keys with defaults."""
    config = dict(DEFAULTS)
    if os.path.exists(_CONFIG_PATH):
        try:
            with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
                saved = json.load(f)
            config.update({k: v for k, v in saved.items() if k in DEFAULTS})
        except Exception as e:
            print(f"[hotkey_config] Could not read config: {e}")
    return config


def save(config: dict) -> None:
    """Persist config to disk."""
    try:
        with open(_CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)
    except Exception as e:
        print(f"[hotkey_config] Could not save config: {e}")
