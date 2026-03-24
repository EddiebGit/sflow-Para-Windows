"""Global hotkey listener — config-driven, supports hot reload."""

import time
from pynput import keyboard
from PyQt6.QtCore import QObject, pyqtSignal

import core.hotkey_config as hotkey_config
from config import DOUBLE_TAP_INTERVAL

# Map config key-id → pynput Key objects
_KEY_MAP: dict[str, tuple] = {
    "ctrl":      (keyboard.Key.ctrl_l, keyboard.Key.ctrl_r),
    "shift":     (keyboard.Key.shift, keyboard.Key.shift_l, keyboard.Key.shift_r),
    "alt":       (keyboard.Key.alt, keyboard.Key.alt_l, keyboard.Key.alt_r),
    "caps_lock": (keyboard.Key.caps_lock,),
    "tab":       (keyboard.Key.tab,),
}


def _is_key(key, key_id: str) -> bool:
    return key in _KEY_MAP.get(key_id, ())


class HotkeyListener(QObject):
    """Global hotkey listener — mode and keys loaded from hotkeys.json.

    Modes:
        double_tap  — tap a key twice to start; once to stop (hands-free)
        hold        — hold two keys together; release to stop
    """

    pressed = pyqtSignal()
    released = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._listener: keyboard.Listener | None = None
        self._config: dict = {}
        self._reset_state()

    # ── Public API ───────────────────────────────────────────────────────────

    def start(self):
        self._config = hotkey_config.load()
        self._reset_state()
        self._launch_listener()

    def stop(self):
        self._stop_listener()

    def reload_config(self, config: dict | None = None):
        """Apply new config immediately without restarting the app."""
        self._stop_listener()
        self._config = config if config is not None else hotkey_config.load()
        self._reset_state()
        self._launch_listener()
        print(f"[hotkey] Reloaded — mode={self._config['mode']}")

    # ── Internal ─────────────────────────────────────────────────────────────

    def _reset_state(self):
        self._key1_held = False   # primary key (or hold key 1)
        self._key2_held = False   # hold key 2
        self._recording = False
        self._hands_free = False
        # double-tap state
        self._last_press = 0.0
        self._tap_count = 0
        self._used_with_other = False

    def _launch_listener(self):
        self._listener = keyboard.Listener(
            on_press=self._on_press,
            on_release=self._on_release,
        )
        self._listener.daemon = True
        self._listener.start()

    def _stop_listener(self):
        if self._listener:
            self._listener.stop()
            self._listener = None

    # ── Event handlers ───────────────────────────────────────────────────────

    def _on_press(self, key):
        mode = self._config.get("mode", "double_tap")

        if mode == "double_tap":
            self._handle_dt_press(key)
        else:
            self._handle_hold_press(key)

    def _on_release(self, key):
        mode = self._config.get("mode", "double_tap")

        if mode == "double_tap":
            self._handle_dt_release(key)
        else:
            self._handle_hold_release(key)

    # ── Double-tap mode ──────────────────────────────────────────────────────

    def _handle_dt_press(self, key):
        key_id = self._config.get("double_tap_key", "ctrl")
        is_primary = _is_key(key, key_id)

        if is_primary:
            self._used_with_other = False
            now = time.time()

            # Stop if already in hands-free recording
            if self._hands_free and self._recording:
                self._hands_free = False
                self._recording = False
                self.released.emit()
                return

            # Double-tap detection
            if now - self._last_press < DOUBLE_TAP_INTERVAL:
                self._tap_count += 1
            else:
                self._tap_count = 1
            self._last_press = now

            if self._tap_count >= 2 and not self._recording:
                self._tap_count = 0
                self._hands_free = True
                self._recording = True
                self.pressed.emit()

        else:
            # Another key pressed while primary held — cancel tap sequence
            if self._key1_held:
                self._used_with_other = True
                self._tap_count = 0

        self._key1_held = is_primary or (self._key1_held and not is_primary)

    def _handle_dt_release(self, key):
        key_id = self._config.get("double_tap_key", "ctrl")
        if _is_key(key, key_id):
            self._key1_held = False
            if self._used_with_other:
                self._used_with_other = False
                self._tap_count = 0

    # ── Hold mode ────────────────────────────────────────────────────────────

    def _handle_hold_press(self, key):
        k1 = self._config.get("hold_key1", "ctrl")
        k2 = self._config.get("hold_key2", "shift")

        if _is_key(key, k1):
            self._key1_held = True
        if _is_key(key, k2):
            self._key2_held = True

        if self._key1_held and self._key2_held and not self._recording:
            self._recording = True
            self.pressed.emit()

    def _handle_hold_release(self, key):
        k1 = self._config.get("hold_key1", "ctrl")
        k2 = self._config.get("hold_key2", "shift")

        if _is_key(key, k1):
            self._key1_held = False
        if _is_key(key, k2):
            self._key2_held = False

        # Stop recording when either key is released
        if self._recording and not (self._key1_held and self._key2_held):
            self._recording = False
            self.released.emit()
